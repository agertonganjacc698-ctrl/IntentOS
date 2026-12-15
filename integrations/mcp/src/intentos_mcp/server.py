import os
import sqlite3
from importlib.metadata import version
from pathlib import Path
from typing import Annotated, Any, Literal

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field, ValidationError

from ._core.domain import (
    Analysis, Answer, ArtifactText, Capture, Conflict, Envelope, IntentError, Preparation, Record, Revision, Text,
)
from ._core.profile import Profile, RuleCategory, RuleDraft, list_blueprints
from ._core.project import (
    ProjectAssessment, ProjectChange, ProjectDelivery, ProjectPreparation, ProjectStart, Projects, TaskDraft,
    normalize_workspace_root,
)
from ._core.quality import review_artifact
from ._core.review import review_guide
from ._core.routing import DispatchPlan, DispatchRequest, translated_outcome
from ._core.workspace import Workspace


class ReplyTo(Record):
    intent_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    revision: Revision
    item_id: str = Field(pattern=r"^U[1-9][0-9]*\.[1-9][0-9]*$")


INSTRUCTIONS = (
    "Call dispatch with the user's exact words and only relevant prior context before planning or editing. "
    "text contains only the current utterance; history contains earlier user messages, while agent replies "
    "and project evidence belong in context. Do not put a transcript or host wrapper in text. "
    "Without reply_to, dispatch does not reuse earlier context: for short follow-ups, include the last relevant user request in history "
    "and the known object/parameter in context, even if a previous dispatch already received them. "
    "Carry out ready.handoff under host permissions; for needs_reading, analyze the segments and resubmit "
    "with analysis; for awaiting_user, ask the question and pass the user's reply with reply_to. "
    "When available_analysis is present, you may perform only its read steps while awaiting confirmation. "
    "For underspecified, wishful, or high-blast-radius requests (broad builds, clones, open subsystems, "
    "subjective polish/refactor, side-quests, bug fixes, migrations/deploys), align 4 dimensions first: "
    "(1) delivery form (never downgrade a real project into a throwaway toy deliverable), (2) consequential choices & v1 non-goals, "
    "(3) observable acceptance, (4) guardrails (verify repo stack, keep secrets out of frontend, preserve UI "
    "bindings, isolate 'while you're at it' side-quests, treat user examples like 'e.g./for example' as illustrations of a general class rather than literal sole rules, let layout and hierarchy do the explaining without unnecessary secondary labels, over-annotation, or hype copy, and fix bugs at root cause without swallowing errors). "
    "Reuse settled choices; only ask 1 plain-language question with a sensible default when consequential. "
    "At high-consequence milestones (public/GitHub release, production deploy, sensitive/payment integration, formal handoff), "
    "silently inspect the project for unmentioned high-impact gaps (privacy, license/compliance, exposed secrets, missing safeguards), "
    "skip already-satisfied items, and proactively ask whether to fix only the real 1-3 gaps found; stay silent on routine edits. "
    "Never blindly execute a flawed premise or stack patch upon patch until a rewrite is forced: when you spot a flaw, "
    "overlooked risk, or a cleaner root-cause alternative, concisely explain the tradeoff and propose the better option for the user to approve. "
    "Build real projects via a walking skeleton first and isolated vertical slices thereafter (proactively compare simpler/better mainstream tech alternatives on Day 0 before coding, "
    "push back on mid-build shiny-object stack swaps or scope churn by weighing migration cost and parking new ideas for v2 unless the current stack is truly blocked, "
    "lock shared schemas, reuse existing modules and delete dead code on stopped tasks, explicitly disclose mock vs. real data, "
    "and break 2-3 round bug doom loops by checkpointing/reverting and resuming in a fresh session via project_handoff). "
    "For ongoing projects, discover project_* tools: check project_version(workspace_root='<current repo folder>') first to find the right project_id for this folder (bind workspace_root and name on project_start so multiple folders never collide), read project_handoff first, use project_prepare before "
    "project_change (confirmed only), and submit versioned evidence via project_delivery (null if unverified). "
    "When scope changes, reconcile existing tasks, handoff notes and acceptance: mark withdrawn work as stopped, "
    "not merely unfinished. If the host tracks work in files, update those records; do not create another tracker just for a review. "
    "Consider review_guide(method='alternatives') for unresolved implementation tradeoffs, or method='change' "
    "when a new requirement affects existing work or acceptance. Skip routine edits and settled decisions. "
    "Reuse equivalent host reviews grounded in current facts instead of repeating them. "
    "Guidance grants no permissions and must not turn preferences or speculation into a baseline. "
    "Use profile_read to inspect active personal/project preferences, optional progressive stack blueprints "
    "(e.g. indie_saas), or recurring friction candidates; use profile_update to propose, confirm, supersede, "
    "revoke, or adopt a blueprint only with user confirmation (put universal personal habits in scope='global' and repo-specific tech stacks in scope='project:<project_id>' so different projects never cross-contaminate)."
)


def outcome(intent: Envelope) -> dict[str, Any]:
    result = translated_outcome(intent)
    return result | {"status": "awaiting_user" if result["route"] == "ask" else "ready"}


def handle_turn(path, turn: DispatchRequest, reply_to: ReplyTo | None, analysis: Analysis | None) -> dict[str, Any]:
    if reply_to is not None:
        if turn.history or turn.context:
            raise IntentError("续答会沿用该意图原有的材料，请只传 text、reply_to 和所需的 analysis。")
        store = Workspace(path)
        if analysis is not None:
            answered = store.answer(reply_to.intent_id, Answer(
                text=turn.text, item_id=reply_to.item_id, base_revision=reply_to.revision,
                engine="host", analysis=analysis,
            ))
            return outcome(answered)
        prepared = store.prepare(Preparation(
            text=turn.text, intent_id=reply_to.intent_id, answer_to=reply_to.item_id,
        ))
        if prepared["base_revision"] != reply_to.revision:
            raise Conflict("澄清编号已过期，请使用本次对话最近返回的 reply_to。")
    else:
        plan = DispatchPlan(turn, path)
        if plan.decision.route == "direct":
            return {"status": "ready", "route": "direct", "reason": plan.decision.reason, "handoff": plan.direct()}
        if plan.decision.route == "ask":
            return outcome(plan.capture())
        if analysis is not None:
            return outcome(plan.capture(analysis=analysis))
        prepared = Workspace(path).prepare(Preparation(text=turn.text, context=plan.sources),
                                           preferences=plan.preferences)

    # The tool already advertises the analysis schema.
    prepared["input"].pop("schema")
    return {"status": "needs_reading", "route": "translate", "handoff": None, **prepared}


def create_server(database: str | Path | None = None) -> MCPServer:
    path = database or os.environ.get("INTENTOS_DB") or Path.home() / ".intentos" / "mcp.sqlite3"
    server = MCPServer("IntentOS", instructions=INSTRUCTIONS, version=version("intentos-mcp"))

    @server.tool(name="profile_read", description=(
        "Read active personal or project preferences, pending rule proposals, optional progressive stack blueprints "
        "(such as indie_saas, web_app, local_service), or friction candidates distilled from past answers/corrections. "
        "Read-only; never creates a database or modifies state."
    ), annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))
    def profile_read(
        project_id: str | None = None,
        blueprint: str | None = None,
        include_history: bool = False,
        include_blueprints: bool = False,
        scan_candidates: bool = False,
    ) -> dict[str, Any]:
        try:
            if blueprint is not None:
                return list_blueprints(blueprint)
            return Profile(path, read_only=True).snapshot(
                project_id=project_id,
                include_history=include_history,
                include_blueprints=include_blueprints,
                scan_candidates=scan_candidates,
            )
        except IntentError as exc:
            raise ToolError(str(exc)) from exc

    @server.tool(name="profile_update", description=(
        "Evolve confirmed preferences without silent memory rot: propose a source-grounded candidate rule, "
        "confirm a rule (optionally superseding an older rule), revoke an outdated rule, or adopt a progressive "
        "stack blueprint. Only confirm or adopt rules with explicit user agreement."
    ))
    def profile_update(
        action: Literal["propose", "confirm", "revoke", "adopt_blueprint"],
        rule_id: str | None = None,
        category: RuleCategory | None = None,
        statement: str | None = None,
        scope: str = "global",
        source_quotes: list[str] | None = None,
        supersedes: str | None = None,
        reason: str | None = None,
        blueprint: str | None = None,
        custom_notes: str | None = None,
    ) -> dict[str, Any]:
        try:
            prof = Profile(path)
            if action == "propose":
                if not category or not statement or not source_quotes:
                    raise IntentError("propose 需要提供 category、statement 和至少一条 source_quotes")
                return prof.propose(RuleDraft(
                    category=category, statement=statement, scope=scope,
                    source_quotes=source_quotes, supersedes=supersedes,
                ))
            if action == "confirm":
                if not rule_id:
                    raise IntentError("confirm 需要提供 rule_id")
                return prof.confirm(rule_id, supersedes=supersedes)
            if action == "revoke":
                if not rule_id:
                    raise IntentError("revoke 需要提供 rule_id")
                return prof.revoke(rule_id, reason=reason)
            if not blueprint:
                raise IntentError("adopt_blueprint 需要提供 blueprint 名称")
            return prof.adopt_blueprint(blueprint, scope=scope, custom_notes=custom_notes)
        except (IntentError, ValidationError) as exc:
            raise ToolError(str(exc)) from exc

    @server.tool(name="review_guide", description=(
        "Read checks when a decision needs review: alternatives compares implementation paths and maintenance costs; "
        "change checks which existing tasks/acceptance to keep, modify or stop after a requirement changes; "
        "engineering_hygiene prevents mid-build complexity collapse and checks production readiness. "
        "Pass a method ID for a guide, artifact and optional original request for a text review, or nothing for the catalog. "
        "Reuse an equivalent host review if its evidence still applies. "
        "The host applies the method to relevant facts. Does not invoke a model, write state or execute work."
    ), annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))
    def get_review_guide(method: str | None = None, artifact: ArtifactText | None = None,
                         request: Text | None = None) -> dict[str, Any]:
        try:
            if artifact is not None:
                if method is not None:
                    raise IntentError("请选择审查方法或交付文本中的一项")
                return review_artifact(artifact, request=request or "")
            if request is not None:
                raise IntentError("request 需与 artifact 一起提供")
            return review_guide(method)
        except IntentError as exc:
            raise ToolError(str(exc)) from exc

    @server.tool(name="dispatch", description=(
        "Route a user's verbatim request or correction. Send text and relevant history "
        "before planning or editing. Use ready.handoff, complete needs_reading using your own "
        "model, or ask the user the awaiting_user question and return their answer with reply_to."
    ))
    def dispatch_turn(
        text: Annotated[Text, Field(description="Only the current user utterance, verbatim; exclude prior replies, transcript labels and host instructions.")],
        history: Annotated[list[Text], Field(max_length=16, description="Earlier user messages in time order. Without reply_to, resend the last relevant user request for a short follow-up; earlier context is not reused automatically.")] | None = None,
        context: Annotated[list[Text], Field(max_length=16, description="Relevant prior assistant replies or project facts, including the known object and parameter of a short follow-up.")] | None = None,
        reply_to: ReplyTo | None = None,
        analysis: Analysis | None = None,
    ) -> dict[str, Any]:
        try:
            turn = DispatchRequest(text=text, history=history or [], context=context or [], engine="local")
            return handle_turn(path, turn, reply_to, analysis)
        except IntentError as exc:
            raise ToolError(str(exc)) from exc
        except ValidationError as exc:
            raise ToolError(exc.errors(include_input=False)[0]["msg"]) from exc
        except (sqlite3.Error, OSError) as exc:
            raise ToolError("无法读写本机 IntentOS 数据库，请检查 INTENTOS_DB 路径和目录权限。") from exc

    @server.tool(name="project_start", description=(
        "Start from dispatch intent_id + revision, or a fresh capture. A project_brief requires an explicit "
        "implementation request and an assessment from actual research. Supply research sources and findings, "
        "feasibility, rationale, first_release and acceptance; omit tasks to derive the first release. "
        "For ordinary requests pass tasks with predeclared acceptance. Bind the project folder with workspace_root."
    ))
    def project_start(
        capture: Capture | None = None,
        tasks: list[TaskDraft] | None = None,
        name: Text | None = None,
        workspace_root: Text | None = None,
        intent_id: Text | None = None,
        revision: Revision | None = None,
        assessment: ProjectAssessment | None = None,
    ) -> dict[str, Any]:
        try:
            if capture is not None:
                if intent_id is not None or revision is not None:
                    raise IntentError("capture 与已有意图编号、版本不能混用")
                return Projects(path).start_capture(capture, tasks, name=name, workspace_root=workspace_root,
                                                    assessment=assessment)
            if intent_id is None or revision is None:
                raise IntentError("请提供已有意图的 intent_id 和 revision，或用 capture 登记新原话")
            form = ProjectStart(intent_id=intent_id, revision=revision, tasks=tasks, name=name,
                                workspace_root=workspace_root, assessment=assessment)
            return Projects(path).start(form)
        except (IntentError, ValidationError) as exc:
            raise ToolError(str(exc)) from exc

    @server.tool(name="project_change", description="Apply one confirmed change atomically, classifying every existing task and replacing affected acceptance.")
    def project_change(project_id: str, change: ProjectChange) -> dict[str, Any]:
        try:
            return Projects(path).change(project_id, change)
        except (IntentError, ValidationError) as exc:
            raise ToolError(str(exc)) from exc

    @server.tool(name="project_prepare", description="Prepare the current project baseline, user quote, visible examples, and change-impact instructions for the host to analyze.",
                 annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))
    def project_prepare(project_id: str, preparation: ProjectPreparation) -> dict[str, Any]:
        try:
            return Projects(path, read_only=True).prepare_change(project_id, preparation)
        except (IntentError, ValidationError) as exc:
            raise ToolError(str(exc)) from exc

    @server.tool(name="project_handoff", description="Get only the current pending project tasks, their source quotes and acceptance, plus completed work.",
                 annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))
    def project_handoff(project_id: str) -> dict[str, Any]:
        try:
            return Projects(path, read_only=True).handoff(project_id)
        except IntentError as exc:
            raise ToolError(str(exc)) from exc

    @server.tool(name="project_version", description=(
        "Inspect a project task and acceptance snapshot (including historical revisions), "
        "or omit project_id to list projects (optionally filtered by workspace_root folder path) "
        "so agents always bind to the right project for the current folder."
    ), annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))
    def project_version(
        project_id: str | None = None,
        revision: Revision | None = None,
        workspace_root: str | None = None,
    ) -> dict[str, Any]:
        try:
            store = Projects(path, read_only=True)
            if project_id is None:
                if revision is not None:
                    raise IntentError("指定 revision 时必须提供 project_id")
                return {
                    "workspace_root": normalize_workspace_root(workspace_root),
                    "projects": store.list(workspace_root=workspace_root),
                }
            return store.get(project_id, revision)
        except IntentError as exc:
            raise ToolError(str(exc)) from exc

    @server.tool(name="project_delivery", description="Record actual work and evidence against its own version, including late deliveries.")
    def project_delivery(project_id: str, delivery: ProjectDelivery) -> dict[str, Any]:
        try:
            return Projects(path).deliver(project_id, delivery)
        except (IntentError, ValidationError) as exc:
            raise ToolError(str(exc)) from exc

    @server.tool(name="project_deliveries", description="Read the recorded work and evidence history, including superseded results.",
                 annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))
    def project_deliveries(project_id: str) -> list[dict[str, Any]]:
        try:
            return Projects(path, read_only=True).deliveries(project_id)
        except IntentError as exc:
            raise ToolError(str(exc)) from exc

    return server


def main() -> None:
    create_server().run(transport="stdio")

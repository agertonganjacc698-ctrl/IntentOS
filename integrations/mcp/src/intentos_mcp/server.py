import os
import sqlite3
from pathlib import Path
from typing import Annotated, Any

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field, ValidationError

from ._core.domain import Analysis, Answer, Capture, Conflict, Envelope, IntentError, Preparation, Record, Revision, Text
from ._core.handoff import task_packet
from ._core.project import ProjectChange, ProjectDelivery, ProjectPreparation, ProjectStart, Projects, TaskDraft
from ._core.review import review_guide
from ._core.routing import DispatchRequest, decide, dispatch
from ._core.workspace import Workspace


class ReplyTo(Record):
    intent_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    revision: Revision
    item_id: str = Field(pattern=r"^U[1-9][0-9]*\.[1-9][0-9]*$")


INSTRUCTIONS = (
    "Use dispatch for the user's requests and changes of mind before acting. "
    "Pass their exact words and only relevant preceding material from this conversation. "
    "A ready handoff is for you to carry out under the user's and host's permissions. "
    "For needs_reading, interpret the supplied segments yourself and call dispatch again with the "
    "same arguments plus analysis. For awaiting_user, ask the question in the current chat and wait. "
    "Pass their actual answer as text with the returned reply_to. A new or superseding request "
    "starts a fresh dispatch with the relevant history. "
    "Whenever a request is underspecified or wishful across any domain (broad builds or 'clone of X', "
    "open-ended subsystems like auth/payments/deployment, subjective wishes like 'make it better/faster/refactor', "
    "'while you are at it' side-quests, bug fixes, or high-blast-radius migrations/deploys), "
    "check four alignment dimensions before acting: (1) delivery form & engineering level "
    "(prototype vs. maintainable project—never silently dump a throwaway single HTML/script), "
    "(2) consequential architecture/provider choices and explicit v1 non-goals, "
    "(3) observable acceptance criteria, and (4) non-regression & security guardrails "
    "(verify actual repo stack first, keep secrets out of frontend, preserve existing UI event bindings, "
    "isolate vague side-quests as exploration, and fix bugs at root cause without empty try/catch or @ts-ignore hacks). "
    "Reuse established decisions and available evidence; use reasonable defaults for reversible details. "
    "Only when a consequential choice remains unresolved, ask one plain-language question paired with "
    "a sensible default recommendation instead of framework jargon, "
    "then lock confirmed decisions into project_start. "
    "For an ongoing project, discover the project tools and their schemas with tools/list. "
    "Read the current handoff before acting; use the prepare result and schema to assess changes "
    "against that version, and ask the user when a choice is unresolved. Submit only confirmed "
    "changes. Use your own execution tools and host permissions; return work and evidence for "
    "each predeclared criterion, with null when unverified. Late work keeps its original version. "
    "When an assumption, tradeoff, diagnosis or verification needs review, discover review_guide and "
    "load only the relevant method. Apply it to the current facts using your own capabilities; "
    "routine clear tasks need no review call. Guidance is not a new requirement or permission, "
    "and it must not turn a user's preference into a disputed fact or speculation into a baseline."
)


def outcome(intent: Envelope) -> dict[str, Any]:
    if intent.pending:
        item = intent.pending[0]
        return {"status": "awaiting_user", "route": "ask", "question": item.question, "handoff": None,
                "reply_to": {"intent_id": intent.id, "revision": intent.revision, "item_id": item.id}}
    return {"status": "ready", "route": "translate", "handoff": task_packet(intent)}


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
        decision = decide(turn.text, turn.history, turn.context)
        if decision.route == "direct":
            return {"status": "ready", "route": "direct", "reason": decision.reason,
                    "handoff": dispatch(turn)["handoff"]}
        store = Workspace(path)
        sources = [*turn.history, *turn.context]
        if decision.route == "ask":
            captured = store.capture(Capture(text=turn.text, context=sources), routing_question=decision.question)
            return outcome(captured)
        if analysis is not None:
            translated = store.capture(
                Capture(text=turn.text, context=sources, engine="host", analysis=analysis),
                recheck_context=decision.history_refs[-1] if decision.verify_feedback else None,
            )
            return outcome(translated)
        prepared = store.prepare(Preparation(text=turn.text, context=sources))

    # The MCP tool already advertises the analysis schema to the host.
    prepared["input"].pop("schema")
    return {"status": "needs_reading", "route": "translate", "handoff": None, **prepared}


def create_server(database: str | Path | None = None) -> MCPServer:
    path = database or os.environ.get("INTENTOS_DB") or Path.home() / ".intentos" / "mcp.sqlite3"
    server = MCPServer("IntentOS", instructions=INSTRUCTIONS, version="0.2.0")

    @server.tool(name="review_guide", description=(
        "Read on-demand review guidance for requirements, alternatives, metrics, coordination, diagnosis, "
        "change, outcomes, explanation, interview, retrospective, prototype, incremental changes, or interaction. "
        "Omit method to discover IDs and applicability; provide one ID to load its checks. "
        "The host applies the method to relevant facts. Does not invoke a model, write state or execute work."
    ), annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))
    def get_review_guide(method: str | None = None) -> dict[str, Any]:
        try:
            return review_guide(method)
        except IntentError as exc:
            raise ToolError(str(exc)) from exc

    @server.tool(name="dispatch", description=(
        "Route a user's verbatim request or correction. Send text and relevant history "
        "before planning or editing. Use ready.handoff, complete needs_reading using your own "
        "model, or ask the user the awaiting_user question and return their answer with reply_to."
    ))
    def dispatch_turn(
        text: Text,
        history: Annotated[list[Text], Field(max_length=16, description="Earlier user messages in time order.")] | None = None,
        context: Annotated[list[Text], Field(max_length=16, description="Relevant prior assistant replies or project facts.")] | None = None,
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

    @server.tool(name="project_start", description="Create a project baseline from a confirmed intent and its tasks and predeclared acceptance.")
    def project_start(capture: Capture, tasks: list[TaskDraft]) -> dict[str, Any]:
        try:
            store = Projects(path)
            intent = store.workspace.capture(capture)
            return store.start(ProjectStart(intent_id=intent.id, revision=intent.revision, tasks=tasks))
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

    @server.tool(name="project_version", description="Inspect a project task and acceptance snapshot, including historical revisions.",
                 annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))
    def project_version(project_id: str, revision: Revision | None = None) -> dict[str, Any]:
        try:
            return Projects(path, read_only=True).get(project_id, revision)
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

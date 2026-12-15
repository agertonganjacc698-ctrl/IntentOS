from functools import lru_cache
from importlib.metadata import version
from pathlib import Path

from fastapi import FastAPI, Query, Request
from fastapi.responses import JSONResponse

from .domain import (
    Answer, ArtifactText, Capture, Conflict, Delivery, IntentError, Missing, ModelUnavailable, Preparation,
    Record, Replacement, Text,
)
from .handoff import task_packet
from .profile import Profile, RuleDraft, Scope, list_blueprints
from .project import ProjectChange, ProjectDelivery, ProjectPreparation, ProjectStart, Projects, normalize_workspace_root
from .quality import review_artifact
from .review import review_guide
from .routing import DispatchRequest, dispatch
from .workspace import Workspace


class RuleConfirm(Record):
    supersedes: str | None = None


class RuleRevoke(Record):
    reason: str | None = None


class BlueprintAdopt(Record):
    scope: Scope = "global"
    custom_notes: str | None = None


class ArtifactReview(Record):
    text: ArtifactText
    request: Text | None = None


def create_app(database: str | Path | None = None) -> FastAPI:
    app = FastAPI(title="IntentOS", version=version("intentos"), description=(
        "宿主无关的意图、个人偏好进化与项目任务交接。先读取当前版本与生效偏好；对新原话准备变更并由宿主判断影响，"
        "只有已确认且无需用户选择时才提交。执行者使用自己的工具，逐项交回证据；"
        "无法验证的结果为 null，旧版本交付按原版本记录。权限由宿主管理。"
    ))

    @app.get("/", tags=["discovery"])
    def discover():
        return {"service": "IntentOS", "version": app.version, "openapi": "/openapi.json",
                "review_methods": "/v1/review-methods",
                "artifact_review": "/v1/artifact-review",
                "profile": "/v1/profile",
                "blueprints": "/v1/profile/blueprints",
                "instructions": "依据 OpenAPI 发现项目、偏好与审查接口；获取当前交接后再执行。"
                "新消息先准备变更，关键歧义询问用户，确认后按基线版本提交。"
                "用自己的工具执行，交付时逐项附实际证据，未知结果填 null；"
                "旧交付保留原版本，宿主自行管理权限。"
                "存在影响结果的审查问题时，按需读取 review_methods 目录及相关方法；简单任务无需加载。"
                "反复出现的纠偏或技术栈选择可经用户确认后沉淀为个人/项目规则。"}

    @lru_cache(maxsize=1)
    def store() -> Workspace:
        return Workspace(database)

    @app.exception_handler(IntentError)
    async def intent_error(request: Request, exc: IntentError):
        code = 404 if isinstance(exc, Missing) else 409 if isinstance(exc, Conflict) else 422
        return JSONResponse({"detail": str(exc)}, status_code=code)

    @app.exception_handler(ModelUnavailable)
    async def model_error(request: Request, exc: ModelUnavailable):
        return JSONResponse({"detail": str(exc)}, status_code=502)

    @app.post("/v1/prepare")
    def prepare(form: Preparation):
        return store().prepare(form)

    @app.get("/v1/review-methods", tags=["review"])
    def review_methods():
        return review_guide()

    @app.get("/v1/review-methods/{method}", tags=["review"])
    def review_method(method: str):
        return review_guide(method)

    @app.post("/v1/artifact-review", tags=["review"])
    def check_artifact(form: ArtifactReview):
        return review_artifact(form.text, request=form.request or "")

    @app.get("/v1/profile", tags=["profile"])
    def get_profile(
        project_id: str | None = None,
        include_history: bool = False,
        include_blueprints: bool = False,
        scan_candidates: bool = False,
    ):
        return Profile(database, read_only=True).snapshot(
            project_id=project_id,
            include_history=include_history,
            include_blueprints=include_blueprints,
            scan_candidates=scan_candidates,
        )

    @app.get("/v1/profile/blueprints", tags=["profile"])
    def get_blueprints(name: str | None = None):
        return list_blueprints(name)

    @app.post("/v1/profile/rules", status_code=201, tags=["profile"])
    def propose_rule(form: RuleDraft):
        return Profile(database).propose(form)

    @app.post("/v1/profile/rules/{rule_id}/confirm", tags=["profile"])
    def confirm_rule(rule_id: str, form: RuleConfirm | None = None):
        return Profile(database).confirm(rule_id, supersedes=form.supersedes if form else None)

    @app.post("/v1/profile/rules/{rule_id}/revoke", tags=["profile"])
    def revoke_rule(rule_id: str, form: RuleRevoke | None = None):
        return Profile(database).revoke(rule_id, reason=form.reason if form else None)

    @app.post("/v1/profile/blueprints/{name}/adopt", status_code=201, tags=["profile"])
    def adopt_blueprint(name: str, form: BlueprintAdopt | None = None):
        form = form or BlueprintAdopt()
        return Profile(database).adopt_blueprint(name, scope=form.scope, custom_notes=form.custom_notes)

    @app.post("/v1/dispatch")
    def dispatch_turn(form: DispatchRequest):
        return dispatch(form, database)

    @app.post("/v1/intents", status_code=201)
    def capture(form: Capture):
        return store().capture(form).view()

    @app.get("/v1/intents/{intent_id}")
    def view(intent_id: str, revision: int | None = Query(default=None, ge=1)):
        return store().get(intent_id, revision).view()

    @app.post("/v1/intents/{intent_id}/answers")
    def answer(intent_id: str, form: Answer):
        return store().answer(intent_id, form).view()

    @app.post("/v1/intents/{intent_id}/corrections")
    def correct(intent_id: str, form: Replacement):
        return store().correct(intent_id, form).view()

    @app.post("/v1/intents/{intent_id}/proposals", status_code=201)
    def propose(intent_id: str, form: Replacement):
        return store().propose(intent_id, form)

    @app.post("/v1/intents/{intent_id}/proposals/{proposal_id}/approve")
    def approve(intent_id: str, proposal_id: str):
        return store().approve(intent_id, proposal_id).view()

    @app.get("/v1/intents/{intent_id}/handoff")
    def handoff(intent_id: str):
        return task_packet(store().get(intent_id))

    @app.post("/v1/intents/{intent_id}/verifications", status_code=201)
    def verify(intent_id: str, form: Delivery):
        return store().verify(intent_id, form)

    @app.get("/v1/intents/{intent_id}/history")
    def history(intent_id: str):
        return store().history(intent_id)

    @app.get("/v1/projects")
    def list_projects(workspace_root: str | None = None):
        return {
            "workspace_root": normalize_workspace_root(workspace_root),
            "projects": Projects(database, read_only=True).list(workspace_root=workspace_root),
        }

    @app.post("/v1/projects", status_code=201)
    def start_project(form: ProjectStart):
        return Projects(database).start(form)

    @app.get("/v1/projects/{project_id}")
    def project_version(project_id: str, revision: int | None = Query(default=None, ge=1)):
        return Projects(database).get(project_id, revision)

    @app.post("/v1/projects/{project_id}/changes")
    def change_project(project_id: str, form: ProjectChange):
        return Projects(database).change(project_id, form)

    @app.post("/v1/projects/{project_id}/prepare")
    def prepare_project_change(project_id: str, form: ProjectPreparation):
        return Projects(database).prepare_change(project_id, form)

    @app.get("/v1/projects/{project_id}/handoff")
    def project_handoff(project_id: str):
        return Projects(database).handoff(project_id)

    @app.post("/v1/projects/{project_id}/deliveries", status_code=201)
    def project_delivery(project_id: str, form: ProjectDelivery):
        return Projects(database).deliver(project_id, form)

    @app.get("/v1/projects/{project_id}/deliveries")
    def project_deliveries(project_id: str):
        return Projects(database).deliveries(project_id)

    return app


app = create_app()

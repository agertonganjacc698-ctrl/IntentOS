"""Versioned project work built on the existing intent snapshots."""

import hashlib
import json
import os
import re
from typing import Annotated, Literal
from uuid import uuid4

from pydantic import Field, StrictBool, StringConstraints, field_validator, model_validator

from .domain import BOUNDARY_KINDS, Capture, Conflict, Envelope, IntentError, Kind, Missing, Record, Replacement, Revision, Text
from .profile import Profile
from .project_handoff import project_packet
from .quality import review_artifact
from .translate import is_mid_build_pivot, segment_items
from .wishes import project_brief
from .workspace import Workspace


def normalize_workspace_root(path: str | None) -> str | None:
    if path is None:
        return None
    cleaned = path.strip()
    if not cleaned:
        return None
    return os.path.normpath(os.path.expanduser(cleaned))


PROJECT_CHANGE_INSTRUCTIONS = """你是项目宿主，根据当前用户原话、当前项目版本和可见样例判断变更。
已确认且无关键歧义时，输出符合 change_schema 的 ProjectChange JSON，可直接交给 project_change；
不要调用工具。base_revision 和 change.base_revision 都使用旧项目 revision；change.text 原样复制当前原话，
change.engine 为 host。change.analysis.readings 必须逐一包含 new_segments 的 id 和原样 quote，分别提供
kind、interpretation；限制和未解决问题也必须保留。需要用户选择时填写 question 并停止，临时想法不改基线。
可由项目代码或给定样例查明的事实，交给执行者核实；不要把现有材料能确定的事实当作用户偏好追问。
change_type 使用 requirement（新要求）、supplement（补充）或 correction（纠错）；change.replaces 是被取代的旧片段 ID。
readings 的 context_refs 只能引用旧上下文或保留的旧条目；不要引用本次 replaces 删除的条目，变更依据会另行保存。
仅已确认变更填写 confirmed=true。所有现有有效任务必须各出现一次影响：continue（保持任务和验收）、
modify（提供同 ID 的新版任务）或 stop。仅在新增独立工作时填写 add_tasks。不要把已完成任务当作未做。
本轮每个新增行动必须出现在新增或修改任务的 source_ids 中。只补充限制时可以继续不冲突的任务。acceptance 写 id、description、origin 和 source_ids。
用户没有指定的样式、尺寸或阈值标记 host；用户条件引用原话并标记 user。验收事先可观察；
若旧意图已有文本验收且修改或停止任务，change.checks 必须明确给出新版本的 contains 和 excludes，即使都为空。
交付时逐项提供实测证据，明确区分模拟数据与真实链路（禁止用假数据把真实数据或上线条件标成 passed=true），不能观察的条件保留未验证。只有方案选择确实影响决策时才比较替代方案。
若发现用户提出的做法本身有误、遗漏关键前提，或正在反复叠补丁使结构越来越重，不要一味顺从推进：
先在回复中指出问题、代价与更简洁根治的替代方案，等待用户拍板后再提交变更。
若用户在中途因看到新技术或新项目要求临时换栈或硬塞大功能，先对比当前方案是否真的卡死、迁移代价与破坏面；
默认建议先按现有技术栈跑通首版闭环，把新灵感以 {"status":"no_change"} 留作下一阶段实验，不盲目半路拆地基。
涉及共享数据结构或接口契约改动时先核查下游影响；任务标为 stop 时提醒清理遗留死代码，避免代码沉积。
变更范围外的模块和约束保持有效，用户明确要求的新增或删除不受“保持原样”限制。
需要用户决定时返回 {"status":"awaiting_user","question":"..."}，不要调用 project_change。
仅记录或评估临时想法而无需用户决定时返回 {"status":"no_change","reason":"..."}，不要改变基线或阻塞其他已授权工作。"""


class Criterion(Record):
    id: Text
    description: Text
    origin: Literal["user", "host"]
    source_ids: list[str] = Field(default_factory=list)


class TaskDraft(Record):
    id: Text
    description: Text
    source_ids: list[str] = Field(min_length=1)
    acceptance: list[Criterion] = Field(min_length=1)


class Impact(Record):
    task_id: str
    action: Literal["continue", "modify", "stop"]
    task: TaskDraft | None = None

    @model_validator(mode="after")
    def valid_action(self):
        if (self.action == "modify") != (self.task is not None):
            raise ValueError("只有修改任务需要提供新的任务内容")
        if self.task and self.task.id != self.task_id:
            raise ValueError("修改任务须保留原任务编号")
        return self


Nonblank = Annotated[Text, StringConstraints(strip_whitespace=True)]


class Finding(Record):
    source: Nonblank
    finding: Nonblank


class ProjectAssessment(Record):
    research: list[Finding] = Field(min_length=1, max_length=30)
    feasible: StrictBool | None
    rationale: Nonblank
    first_release: Nonblank | None = None
    acceptance: list[Nonblank] = Field(default_factory=list, max_length=30)

    @model_validator(mode="after")
    def testable_release(self):
        if self.feasible and not (self.first_release and self.acceptance):
            raise ValueError("请给出首版范围和可观察的验收条件")
        return self


class ProjectStart(Record):
    intent_id: str
    revision: Revision
    tasks: list[TaskDraft] | None = Field(default=None, min_length=1)
    assessment: ProjectAssessment | None = None
    name: Text | None = None
    workspace_root: Text | None = None

    @field_validator("workspace_root")
    @classmethod
    def clean_workspace_root(cls, value: str | None) -> str | None:
        return normalize_workspace_root(value)


class ProjectPreparation(Record):
    text: Text
    visible_examples: list[Text] = Field(default_factory=list, max_length=16)


class ProjectChange(Record):
    base_revision: Revision
    change_type: Literal["requirement", "supplement", "correction"]
    confirmed: Literal[True]
    change: Replacement
    impacts: list[Impact]
    add_tasks: list[TaskDraft] = Field(default_factory=list)

    @field_validator("confirmed", mode="before")
    @classmethod
    def explicit_confirmation(cls, value):
        if value is not True:
            raise ValueError("确认变更需要布尔值 true")
        return value


class Evidence(Record):
    criterion_id: str
    passed: StrictBool | None
    evidence: Text


class ProjectDelivery(Record):
    revision: Revision
    task_id: str
    work: Text
    results: list[Evidence] = Field(min_length=1)


class Projects:
    def __init__(self, database=None, *, read_only=False):
        self.workspace = Workspace(database, read_only=read_only)
        if read_only:
            return
        with self.workspace.connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS project_versions (
                    project TEXT NOT NULL, rev INTEGER NOT NULL, snapshot TEXT NOT NULL,
                    PRIMARY KEY(project, rev)
                );
                CREATE TABLE IF NOT EXISTS project_deliveries (
                    id TEXT PRIMARY KEY, project TEXT NOT NULL, rev INTEGER NOT NULL,
                    task TEXT NOT NULL, generation INTEGER NOT NULL, receipt TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS projects_by_intent
                    ON project_versions(json_extract(snapshot, '$.intent_id'));
                CREATE INDEX IF NOT EXISTS deliveries_by_generation
                    ON project_deliveries(project, task, generation, rev);
            """)

    @staticmethod
    def _read(conn, project_id, revision=None):
        if revision is None:
            row = conn.execute("SELECT snapshot FROM project_versions WHERE project=? ORDER BY rev DESC LIMIT 1",
                               (project_id,)).fetchone()
        else:
            row = conn.execute("SELECT snapshot FROM project_versions WHERE project=? AND rev=?",
                               (project_id, revision)).fetchone()
        if row is None:
            raise Missing("未找到该项目或版本")
        return json.loads(row["snapshot"])

    @staticmethod
    def _save(conn, project):
        conn.execute("INSERT INTO project_versions VALUES (?, ?, ?)",
                     (project["project_id"], project["revision"], json.dumps(project, ensure_ascii=False)))

    @staticmethod
    def _validate_tasks(tasks, intent):
        ids = [task.id for task in tasks]
        if len(ids) != len(set(ids)):
            raise IntentError("任务编号不能重复")
        scope = intent.action_scope
        for task in tasks:
            if not set(task.source_ids) <= scope.sources:
                raise IntentError("任务来源必须指向当前有效的意图片段")
            if not scope.permits(task.source_ids):
                raise IntentError("任务必须有不受限制的已确认行动或目标作为来源")
            checks = [check.id for check in task.acceptance]
            if len(checks) != len(set(checks)):
                raise IntentError("同一任务的验收编号不能重复")
            for check in task.acceptance:
                if not set(check.source_ids) <= scope.sources or (check.origin == "user" and not check.source_ids):
                    raise IntentError("验收来源无效；用户条件必须引用当前原话")

    @staticmethod
    def _require_coverage(tasks: list[TaskDraft], required: set[str]) -> None:
        assigned = {source for task in tasks for source in task.source_ids}
        missing = required - assigned
        if missing:
            raise IntentError("以下行动缺少对应的新增或修改任务：" + "、".join(sorted(missing)))

    @staticmethod
    def _ready(intent, *, allow_record=False):
        if intent.pending:
            raise Conflict("存在需要用户选择的歧义：" + intent.pending[0].question)
        if intent.mode != "task" and not (allow_record and intent.mode in {"record", "analysis"}):
            raise Conflict("该意图尚无已确认的执行任务")

    def start(self, form: ProjectStart):
        with self.workspace.connection(write=True) as conn:
            self.workspace._guard_base(conn, form.intent_id, form.revision)
            self.workspace._guard_project(conn, form.intent_id)
            intent = self.workspace._read(conn, form.intent_id, form.revision)
            return self._start(conn, intent, form)

    def start_capture(self, capture: Capture, tasks: list[TaskDraft] | None = None, *, name: str | None = None,
                      workspace_root: str | None = None, assessment: ProjectAssessment | None = None):
        # Inference may be slow. Only hold a write lock for the two snapshots.
        intent = self.workspace.build_capture(capture)
        form = ProjectStart(intent_id=intent.id, revision=intent.revision, tasks=tasks,
                            name=name, workspace_root=workspace_root, assessment=assessment)
        with self.workspace.connection(write=True) as conn:
            self.workspace._save(conn, intent)
            return self._start(conn, intent, form)

    @staticmethod
    def _initial_tasks(intent: Envelope, form: ProjectStart) -> list[TaskDraft]:
        brief = project_brief(intent)
        assessment = form.assessment
        if not brief:
            if assessment:
                raise IntentError("该意图没有新建项目的请求，无法套用首版评估")
            if not form.tasks:
                raise IntentError("请提供任务及其验收条件")
            return form.tasks
        project_ids = set(brief["source_ids"])
        if not brief["implementation_requested"]:
            if assessment or not form.tasks or any(project_ids.intersection(t.source_ids) for t in form.tasks):
                raise Conflict("该项目只需调研和评估，尚未要求实施")
            return form.tasks
        if not assessment:
            raise Conflict("建项前请提交调研来源、发现、可行性评估、首版范围和验收条件")
        if assessment.feasible is not True:
            raise Conflict("尚无可行方案，保留在评估阶段")
        sources = project_ids & intent.request_ids
        if not sources:
            raise Conflict("缺少有效的首版实施请求")
        if form.tasks:
            deferred = {i.id for i in intent.active_items if i.kind in {Kind.LATER, Kind.EXPLORATION, Kind.HYPOTHESIS}}
            if any(deferred.intersection(task.source_ids) for task in form.tasks):
                raise IntentError("待讨论、延期和假设不能列为实施依据")
            criteria = {c.description for t in form.tasks if sources.intersection(t.source_ids)
                        for c in t.acceptance}
            if not criteria.issuperset(assessment.acceptance):
                raise IntentError("自定义任务的验收条件须覆盖首版评估列出的验收原文")
            return form.tasks
        goals = [i for i in intent.active_items if i.project_role == "goal" and i.id in sources and not i.answered_by]
        if len(goals) > 1:
            raise IntentError("多个项目目标需要分别提供任务和验收条件")
        return [TaskDraft(
            id="first-release", description=assessment.first_release,
            source_ids=[i.id for i in intent.active_items if i.id in sources],
            acceptance=[Criterion(id=f"check-{n}", description=description, origin="host")
                        for n, description in enumerate(assessment.acceptance, 1)],
        )]

    def _start(self, conn, intent: Envelope, form: ProjectStart):
        self._ready(intent)
        tasks = self._initial_tasks(intent, form)
        self._validate_tasks(tasks, intent)
        self._require_coverage(tasks, intent.request_ids)
        project = {"project_id": uuid4().hex, "intent_id": intent.id, "revision": intent.revision,
                   "change_type": "baseline", "impacts": [],
                   "tasks": [t.model_dump() | {"generation": intent.revision, "active": True}
                             for t in tasks]}
        if form.assessment:
            project["assessment"] = form.assessment.model_dump() | {"intent_id": intent.id, "revision": intent.revision}
        if form.name is not None:
            project["name"] = form.name
        if form.workspace_root is not None:
            project["workspace_root"] = form.workspace_root
        self._save(conn, project)
        return project

    def change(self, project_id: str, form: ProjectChange):
        if form.base_revision != form.change.base_revision:
            raise IntentError("项目和意图的基础版本必须相同")
        with self.workspace.connection() as conn:
            old = self._read(conn, project_id)
        if old["revision"] != form.base_revision:
            raise Conflict("项目版本已变化，请重新读取交接")
        old_intent = self.workspace.get(old["intent_id"], form.base_revision)
        if (any(old_intent.checks.model_dump().values()) and form.change.checks is None and
                any(impact.action in {"modify", "stop"} for impact in form.impacts)):
            raise IntentError("旧意图存在文本验收，请明确提供新版本的 change.checks")
        event = "correction" if form.change_type == "correction" else "change"
        candidate = self.workspace._revision(old["intent_id"], form.change, event)
        stopping_all = bool(form.impacts) and all(i.action == "stop" for i in form.impacts) and not form.add_tasks
        self._ready(candidate, allow_record=stopping_all)
        added_items = [item for item in candidate.active_items if item.turn == candidate.revision]
        new_sources = candidate.action_scope.actionable.intersection(item.id for item in added_items)
        if not new_sources and not any(i.kind in BOUNDARY_KINDS for i in added_items):
            raise Conflict("临时想法或待讨论内容不能自动改变项目基线")
        previous = {t["id"]: t for t in old["tasks"] if t["active"]}
        actions = [impact.task_id for impact in form.impacts]
        if len(actions) != len(set(actions)) or set(actions) != set(previous):
            raise IntentError("必须逐一标明所有有效任务继续、修改或停止")
        new_drafts = [i.task for i in form.impacts if i.task] + form.add_tasks
        continued = [TaskDraft.model_validate({k: previous[i.task_id][k] for k in TaskDraft.model_fields})
                     for i in form.impacts if i.action == "continue"]
        self._validate_tasks(continued + new_drafts, candidate)
        all_ids = {t["id"] for t in old["tasks"]}
        if any(t.id in all_ids for t in form.add_tasks):
            raise IntentError("新增任务编号已使用")
        if any(not new_sources.intersection(task.source_ids) for task in new_drafts):
            raise IntentError("新增或修改的任务必须引用本次用户原话")
        # A stop instruction consumes the replaced source of a stopped task.
        # It cannot stand in for an unrelated new action in the same turn.
        retired = {src for i in form.impacts if i.action == "stop" for src in previous[i.task_id]["source_ids"]}
        stops = {i.id for i in added_items if re.match(r"^(?:请|先)?(?:停止|取消|撤回|放弃|stop\b|cancel\b)", i.quote, re.I)
                 and retired.intersection(form.change.replaces)}
        self._require_coverage(new_drafts, (candidate.request_ids & new_sources) - stops)
        old_quotes = {item.id: item.quote for item in old_intent.active_items}
        next_tasks = [t for t in old["tasks"] if not t["active"]]
        impact_rows = []
        for impact in form.impacts:
            before = previous[impact.task_id]
            if impact.action == "continue":
                after = before
            elif impact.action == "stop":
                after = before | {"active": False}
            else:
                after = impact.task.model_dump() | {"generation": candidate.revision, "active": True}
            next_tasks.append(after)
            impact_rows.append({"task_id": impact.task_id, "action": impact.action,
                                "before": before, "after": after,
                                "basis": {"previous": {key: old_quotes[key] for key in before["source_ids"]},
                                          "change": form.change.text}})
        next_tasks += [t.model_dump() | {"generation": candidate.revision, "active": True} for t in form.add_tasks]
        project = {"project_id": project_id, "intent_id": old["intent_id"], "revision": candidate.revision,
                   "change_type": form.change_type, "impacts": impact_rows, "tasks": next_tasks,
                   "change_quote": form.change.text,
                   "change_sources": [{"id": i.id, "quote": i.quote} for i in added_items]}
        if old.get("name") is not None:
            project["name"] = old["name"]
        if old.get("workspace_root") is not None:
            project["workspace_root"] = old["workspace_root"]
        with self.workspace.connection(write=True) as conn:
            if self._read(conn, project_id)["revision"] != form.base_revision:
                raise Conflict("项目版本已变化，请重新读取交接")
            self.workspace._guard_base(conn, old["intent_id"], form.base_revision)
            self.workspace._save(conn, candidate)
            self._save(conn, project)
        return project

    def get(self, project_id: str, revision=None):
        with self.workspace.connection() as conn:
            return self._read(conn, project_id, revision)

    def list(self, *, workspace_root: str | None = None) -> list[dict]:
        if not self.workspace.path.exists():
            return []
        target = normalize_workspace_root(workspace_root)
        with self.workspace.connection() as conn:
            has_table = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='project_versions'"
            ).fetchone()
            if not has_table:
                return []
            rows = conn.execute(
                "SELECT pv.snapshot FROM project_versions pv "
                "INNER JOIN (SELECT project, MAX(rev) AS max_rev FROM project_versions GROUP BY project) latest "
                "ON pv.project = latest.project AND pv.rev = latest.max_rev "
                "ORDER BY pv.rowid DESC"
            ).fetchall()
        results = []
        for row in rows:
            snap = json.loads(row["snapshot"])
            root = normalize_workspace_root(snap.get("workspace_root"))
            if target is not None and root != target:
                continue
            results.append({
                "project_id": snap["project_id"],
                "name": snap.get("name"),
                "workspace_root": root,
                "revision": snap["revision"],
                "active_tasks": sum(1 for t in snap["tasks"] if t["active"]),
                "intent_id": snap["intent_id"],
            })
        return results

    def prepare_change(self, project_id: str, form: ProjectPreparation):
        with self.workspace.connection() as conn:
            conn.execute("BEGIN")
            project = self._read(conn, project_id)
            intent = self.workspace._read(conn, project["intent_id"])
            if intent.revision != project["revision"]:
                raise Conflict("意图已单独更新，项目需要先协调版本")
        handoff = self.handoff(project_id)
        if handoff["revision"] != project["revision"]:
            raise Conflict("项目版本已变化，请重新准备变更")
        prepared = {"instruction": PROJECT_CHANGE_INSTRUCTIONS, "change_schema": ProjectChange.model_json_schema(),
                    "input": {"current_quote": form.text,
                              "new_segments": [i.model_dump() for i in segment_items(form.text, intent.revision + 1, intent.context)],
                              "old_project": project, "old_quotes": {i.id: i.quote for i in intent.active_items},
                              "old_context": {f"C{n}": text for n, text in enumerate(intent.context, 1)},
                              "old_intent_checks": intent.checks.model_dump(),
                              "current_handoff": handoff, "visible_examples": form.visible_examples}}
        if is_mid_build_pivot(form.text, intent.context):
            prepared["pivot_warning"] = (
                "检测到中途更换技术栈或引入新方案信号：不要盲目顺从迁移！先核实当前方案是否真的卡死、"
                "列出受影响模块与返工代价，默认建议先跑通首版闭环，把新灵感以 status='no_change' 暂存到下一阶段。"
            )
        return prepared

    def handoff(self, project_id: str):
        with self.workspace.connection() as conn:
            conn.execute("BEGIN")
            project = self._read(conn, project_id)
            intent = self.workspace._read(conn, project["intent_id"])
            if intent.revision != project["revision"]:
                raise Conflict("意图已单独更新，项目交接需要先协调版本")
            self._ready(intent, allow_record=True)
            receipts, modified = self._task_history(conn, project)
        preferences = Profile(self.workspace.path, read_only=True).preferences(project_id)
        return project_packet(project, intent, receipts, modified, preferences)

    @staticmethod
    def _task_history(conn, project):
        # Two observations per active generation suffice for both the latest
        # result and the consecutive-failure rule. The full ledger stays intact.
        active = [(t["id"], t["generation"]) for t in project["tasks"] if t["active"]]
        rows = conn.execute("""
            SELECT d.receipt FROM json_each(?) AS task
            JOIN project_deliveries AS d ON d.rowid IN (
                SELECT rowid FROM project_deliveries
                WHERE project=? AND task=json_extract(task.value, '$[0]')
                  AND generation=json_extract(task.value, '$[1]')
                ORDER BY rev DESC, rowid DESC LIMIT 2
            )
            ORDER BY d.rev DESC, d.rowid DESC
        """, (json.dumps(active), project["project_id"]))
        recent = {}
        for row in rows:
            receipt = json.loads(row["receipt"])
            recent.setdefault(receipt["task_id"], []).append(receipt)

        # Generation is the revision where the task was added or modified.
        # Inspect that revision's recorded decision, including for older databases.
        generations = {generation for _, generation in active if generation > 1}
        modified = set()
        if generations:
            impacts = conn.execute("""
                SELECT json_extract(impact.value, '$.task_id') AS task
                FROM project_versions v, json_each(v.snapshot, '$.impacts') AS impact
                WHERE v.project=? AND v.rev IN (SELECT value FROM json_each(?))
                  AND json_extract(impact.value, '$.action')='modify'
            """, (project["project_id"], json.dumps(sorted(generations))))
            modified = {row["task"] for row in impacts}
        return recent, modified

    def deliver(self, project_id: str, form: ProjectDelivery):
        if not form.work.strip() or any(not r.evidence.strip() for r in form.results):
            raise IntentError("交付事实和验收证据不能为空")
        with self.workspace.connection(write=True) as conn:
            version = self._read(conn, project_id, form.revision)
            current = self._read(conn, project_id)
            current_intent = self.workspace._read(conn, current["intent_id"])
            task = next((t for t in version["tasks"] if t["id"] == form.task_id and t["active"]), None)
            if not task:
                raise Missing("该版本没有这个有效任务")
            ids = [r.criterion_id for r in form.results]
            if len(ids) != len(set(ids)) or set(ids) != {c["id"] for c in task["acceptance"]}:
                raise IntentError("实际证据必须逐一对应该版本事先登记的验收条件")
            latest = next((t for t in current["tasks"] if t["id"] == task["id"] and t["active"]), None)
            applies = bool(latest and latest["generation"] == task["generation"] and
                           current_intent.revision == current["revision"])
            origin = current_intent if form.revision == current_intent.revision else self.workspace._read(
                conn, version["intent_id"], form.revision)
            sources = set(task["source_ids"])
            quotes = [i.quote for i in origin.active_items if i.id in sources or i.kind in BOUNDARY_KINDS]
            request = "\n".join([task["description"], *quotes])
            receipt = {"delivery_id": uuid4().hex, "project_id": project_id, "revision": form.revision,
                       "current_revision": current["revision"], "current_intent_revision": current_intent.revision,
                       "task_id": task["id"], "generation": task["generation"],
                       "stale": form.revision != current_intent.revision,
                       "applies_to_current_task": applies, "work": form.work,
                       "work_sha256": hashlib.sha256(form.work.encode()).hexdigest(),
                       "artifact_review": review_artifact(form.work, request=request),
                       "results": [r.model_dump() for r in form.results],
                       "all_passed": all(r.passed is True for r in form.results)}
            conn.execute("INSERT INTO project_deliveries VALUES (?, ?, ?, ?, ?, ?)",
                         (receipt["delivery_id"], project_id, form.revision, task["id"], task["generation"],
                          json.dumps(receipt, ensure_ascii=False)))
        return receipt

    def deliveries(self, project_id: str):
        with self.workspace.connection() as conn:
            self._read(conn, project_id)
            return [json.loads(row["receipt"]) for row in conn.execute(
                "SELECT receipt FROM project_deliveries WHERE project=? ORDER BY rowid", (project_id,))]

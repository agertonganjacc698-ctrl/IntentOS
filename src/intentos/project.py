"""Versioned project work built on the existing intent snapshots."""

import hashlib
import json
import os
from typing import Literal
from uuid import uuid4

from pydantic import Field, field_validator, model_validator

from .domain import Conflict, IntentError, Kind, Missing, Record, Replacement, Revision, Text
from .profile import Profile
from .translate import is_mid_build_pivot, segment_items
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
新版任务的 source_ids 包含本轮行动原话片段 ID；acceptance 写 id、description、origin 和 source_ids。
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


class ProjectStart(Record):
    intent_id: str
    revision: Revision
    tasks: list[TaskDraft] = Field(min_length=1)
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


class Evidence(Record):
    criterion_id: str
    passed: bool | None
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
        sources = {item.id for item in intent.items}
        actionable = {item.id for item in intent.items if item.kind in
                      {Kind.ACTION, Kind.REQUIREMENT, Kind.PRIORITY, Kind.GOAL}} - intent.held_actions
        for task in tasks:
            if not set(task.source_ids) <= sources:
                raise IntentError("任务来源必须指向当前有效的意图片段")
            if not actionable.intersection(task.source_ids):
                raise IntentError("任务必须有不受限制的已确认行动或目标作为来源")
            checks = [check.id for check in task.acceptance]
            if len(checks) != len(set(checks)):
                raise IntentError("同一任务的验收编号不能重复")
            for check in task.acceptance:
                if not set(check.source_ids) <= sources or (check.origin == "user" and not check.source_ids):
                    raise IntentError("验收来源无效；用户条件必须引用当前原话")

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
            self._ready(intent)
            self._validate_tasks(form.tasks, intent)
            project = {"project_id": uuid4().hex, "intent_id": intent.id, "revision": intent.revision,
                       "change_type": "baseline", "impacts": [],
                       "tasks": [t.model_dump() | {"generation": intent.revision, "active": True}
                                 for t in form.tasks]}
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
        added_items = [item for item in candidate.items if item.turn == candidate.revision]
        permitted = {Kind.ACTION, Kind.REQUIREMENT, Kind.PRIORITY, Kind.GOAL}
        if any(i.action == "stop" for i in form.impacts):
            permitted.add(Kind.CONSTRAINT)
        if not any(item.kind in permitted for item in added_items):
            raise Conflict("临时想法或待讨论内容不能自动改变项目基线")
        previous = {t["id"]: t for t in old["tasks"] if t["active"]}
        actions = [impact.task_id for impact in form.impacts]
        if len(actions) != len(set(actions)) or set(actions) != set(previous):
            raise IntentError("必须逐一标明所有有效任务继续、修改或停止")
        new_drafts = [i.task for i in form.impacts if i.task] + form.add_tasks
        self._validate_tasks(new_drafts, candidate)
        all_ids = {t["id"] for t in old["tasks"]}
        if any(t.id in all_ids for t in form.add_tasks):
            raise IntentError("新增任务编号已使用")
        new_sources = {item.id for item in added_items if item.kind in
                       {Kind.ACTION, Kind.REQUIREMENT, Kind.PRIORITY, Kind.GOAL}} - candidate.held_actions
        if any(not new_sources.intersection(task.source_ids) for task in new_drafts):
            raise IntentError("新增或修改的任务必须引用本次用户原话")
        old_quotes = {item.id: item.quote for item in old_intent.items}
        next_tasks = [t for t in old["tasks"] if not t["active"]]
        impact_rows = []
        for impact in form.impacts:
            before = previous[impact.task_id]
            if impact.action == "continue":
                self._validate_tasks([TaskDraft.model_validate({k: before[k] for k in TaskDraft.model_fields})], candidate)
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
                              "old_project": project, "old_quotes": {i.id: i.quote for i in intent.items},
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
            self._ready(intent, allow_record=not any(t["active"] for t in project["tasks"]))
            receipts = [json.loads(r["receipt"]) for r in conn.execute(
                "SELECT receipt FROM project_deliveries WHERE project=? ORDER BY rowid", (project_id,))]
        sources = {item.id: item.quote for item in intent.items}
        items = {item.id: item for item in intent.items}
        pending, completed = [], []
        for task in project["tasks"]:
            if not task["active"]:
                continue
            matches = [r for r in receipts if r["task_id"] == task["id"] and
                       r["generation"] == task["generation"]]
            # A delayed older-version receipt cannot supersede evidence already
            # recorded against a newer version of the same unchanged task.
            latest = max(enumerate(matches), key=lambda pair: (pair[1]["revision"], pair[0]))[1] if matches else None
            if latest and latest["all_passed"]:
                completed.append({"task_id": task["id"], "work": latest["work"],
                                  "description": task["description"],
                                  "delivery_revision": latest["revision"],
                                  "acceptance_results": [{"criterion_id": r["criterion_id"], "passed": r["passed"],
                                                          "evidence": r["evidence"],
                                                          "origin": next(c["origin"] for c in task["acceptance"]
                                                                         if c["id"] == r["criterion_id"])}
                                                         for r in latest["results"]]})
            else:
                ids = set(task["source_ids"]) | {key for check in task["acceptance"] for key in check["source_ids"]}
                source_items = [items[key] for key in sorted(ids)]
                refs = {ref for item in source_items for ref in item.context_refs}
                referenced_quotes = {key: sources[key] for key in sorted(refs) if key in sources}
                referenced_context = {ref: intent.context[int(ref[1:]) - 1] for ref in sorted(refs)
                                      if ref.startswith("C") and ref[1:].isdigit() and
                                      1 <= int(ref[1:]) <= len(intent.context)}
                evidence = [{"source_id": item.id, "check": item.evidence_check}
                            for item in source_items if item.evidence_check]
                pending.append(task | {"sources": {key: sources[key] for key in sorted(ids)},
                                       "referenced_quotes": referenced_quotes, "context": referenced_context,
                                       "evidence_checks": evidence, "latest_delivery": latest})
        boundaries = [{"id": i.id, "quote": i.quote} for i in intent.items
                      if i.kind in {Kind.CONSTRAINT, Kind.READ_ONLY, Kind.CONDITION}]
        active_prefs = [
            {"id": r["id"], "scope": r["scope"], "category": r["category"], "statement": r["statement"]}
            for r in Profile(self.workspace.path, read_only=True).active_rules(project_id)
        ]
        repeated_edits = [t["id"] for t in pending if t["generation"] >= 2]
        circuit_breaker = [
            t["id"]
            for t in pending
            if sum(1 for r in receipts if r["task_id"] == t["id"] and not r["all_passed"]) >= 2
        ]
        scope_churn_watch = intent.revision >= 4 and len(pending) > 0
        hygiene_guidance = (
            "本交接已浓缩全部当前待办、有效红线与最新验收。建议按垂直切片一次只跑通并实测验证 1 个端到端闭环"
            "（区分假数据与真实链路、不擅改共享数据结构、优先复用并清理死代码）；每完成 1 个切片或会话变长时，"
            "建议新开干净会话并读取本 project_handoff 续接。高影响修改前先留 Git 检查点。"
        )
        if repeated_edits:
            hygiene_guidance += (
                f" 注意：任务 {', '.join(repeated_edits)} 已历经多轮修订，动手前先审视是否正在层层叠补丁；"
                "若有更简洁的根治方案或原思路存在结构缺陷，先向用户提醒再实施。"
            )
        if circuit_breaker:
            hygiene_guidance += (
                f" 熔断提醒：任务 {', '.join(circuit_breaker)} 已多次交付未通过，请立刻停止在当前污染上下文中继续叠补丁！"
                "先回滚或保留检查点、用最小复现定位根因，或向用户提出更简洁的替代方案确认后，再新开干净会话续接。"
            )
        if scope_churn_watch:
            hygiene_guidance += (
                " 范围频繁变轨提醒：当前项目已连续经历多轮需求/方案变更且仍有未完成切片，建议先冻结首版范围、"
                "把现有核心闭环跑通上线，将新看到的想法或技术暂存至下一阶段清单，避免项目越改越重而烂尾。"
            )
        packet = {
            "project_id": project_id, "intent_id": intent.id, "revision": intent.revision,
            "assignment": "仅执行下列当前待完成任务，按事先条件提供实测证据；完成工作不得视为新范围的验收。"
                          "明确区分模拟数据与真实链路，禁止用假数据冒充真实功能通过。"
                          "已完成工作保留原交付报告；后续核验以各项最新证据为准。"
                          "若发现做法本身有误或存在更简单根治的方案，先指出代价与更优方案供用户决定，不要盲目叠补丁。",
            "tasks": pending, "completed_work": completed, "boundaries": boundaries, "grants": [],
            "context_hygiene": {
                "fresh_session_ready": True,
                "patch_stacking_watch": repeated_edits,
                "circuit_breaker": circuit_breaker,
                "scope_churn_watch": scope_churn_watch,
                "guidance": hygiene_guidance,
            },
        }
        if project.get("name") is not None:
            packet["name"] = project["name"]
        if project.get("workspace_root") is not None:
            packet["workspace_root"] = project["workspace_root"]
        if active_prefs:
            packet["active_preferences"] = active_prefs
        return packet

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
            receipt = {"delivery_id": uuid4().hex, "project_id": project_id, "revision": form.revision,
                       "current_revision": current["revision"], "current_intent_revision": current_intent.revision,
                       "task_id": task["id"], "generation": task["generation"],
                       "stale": form.revision != current_intent.revision,
                       "applies_to_current_task": applies, "work": form.work,
                       "work_sha256": hashlib.sha256(form.work.encode()).hexdigest(),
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

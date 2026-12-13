import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

from .domain import (
    Answer, Capture, Conflict, Delivery, Envelope, IntentError, Item, Kind, Missing, Preference, Preparation, Replacement, Turn,
    active_items,
)
from .handoff import check_delivery
from .translate import UNSPECIFIED_DELIVERY, UNRESOLVED_FEEDBACK, extract, segment_items, simple_context_read


class Workspace:
    def __init__(self, database: str | Path | None = None, *, read_only: bool = False):
        self.path = Path(database or os.getenv("INTENTOS_DB") or ".intentos/workspace.sqlite3").expanduser()
        self._read_only = read_only
        if read_only:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS versions (
                    intent TEXT NOT NULL, rev INTEGER NOT NULL, snapshot TEXT NOT NULL,
                    PRIMARY KEY(intent, rev)
                );
                CREATE TABLE IF NOT EXISTS proposals (
                    id TEXT PRIMARY KEY, intent TEXT NOT NULL, base INTEGER NOT NULL,
                    candidate TEXT NOT NULL, applied INTEGER
                );
                CREATE TABLE IF NOT EXISTS verifications (
                    id TEXT PRIMARY KEY, intent TEXT NOT NULL, rev INTEGER NOT NULL,
                    report TEXT NOT NULL
                );
            """)

    @contextmanager
    def connection(self, *, write: bool = False):
        database = f"{self.path.absolute().as_uri()}?mode=ro" if self._read_only else self.path
        conn = sqlite3.connect(database, timeout=10, uri=self._read_only)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                if write:
                    conn.execute("BEGIN IMMEDIATE")
                yield conn
        finally:
            conn.close()

    @staticmethod
    def _read(conn, intent_id: str, revision: int | None = None) -> Envelope:
        if revision is None:
            row = conn.execute("SELECT snapshot FROM versions WHERE intent=? ORDER BY rev DESC LIMIT 1",
                               (intent_id,)).fetchone()
        else:
            row = conn.execute("SELECT snapshot FROM versions WHERE intent=? AND rev=?",
                               (intent_id, revision)).fetchone()
        if not row:
            raise Missing("未找到该意图或版本")
        return Envelope.model_validate_json(row["snapshot"])

    @staticmethod
    def _guard_base(conn, intent_id: str, base: int) -> None:
        latest = conn.execute("SELECT MAX(rev) FROM versions WHERE intent=?", (intent_id,)).fetchone()[0]
        if latest != base:
            raise Conflict(f"当前版本为 {latest}，请求基于 {base}，请重新查看最新意图")

    @staticmethod
    def _guard_project(conn, intent_id: str) -> None:
        table = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='project_versions'").fetchone()
        if table and conn.execute("SELECT 1 FROM project_versions WHERE json_extract(snapshot, '$.intent_id')=? LIMIT 1",
                                  (intent_id,)).fetchone():
            raise Conflict("该意图已纳入项目，请通过项目变更同步任务与验收")

    @staticmethod
    def _save(conn, envelope: Envelope) -> None:
        conn.execute("INSERT INTO versions VALUES (?, ?, ?)",
                     (envelope.id, envelope.revision, envelope.model_dump_json()))

    def get(self, intent_id: str, revision: int | None = None) -> Envelope:
        with self.connection() as conn:
            return self._read(conn, intent_id, revision)

    def capture(self, form: Capture, *, on_model_response=None, recheck_context: int | None = None,
                routing_question: str | None = None, preferences: list[Preference] | tuple[Preference, ...] = ()) -> Envelope:
        envelope = self.build_capture(form, on_model_response=on_model_response, recheck_context=recheck_context,
                                      routing_question=routing_question, preferences=preferences)
        with self.connection(write=True) as conn:
            self._save(conn, envelope)
        return envelope

    @staticmethod
    def build_capture(form: Capture, *, on_model_response=None, recheck_context: int | None = None,
                routing_question: str | None = None, preferences: list[Preference] | tuple[Preference, ...] = ()) -> Envelope:
        if any(not text.strip() for text in form.context):
            raise IntentError("上下文不能只有空白")
        if recheck_context is not None and not 1 <= recheck_context <= len(form.context):
            raise IntentError("复核来源必须指向已提供的历史消息")
        quick = form.engine == "model" and simple_context_read(form.text, form.context)
        engine = "local" if quick else form.engine
        items = extract(form.text, 1, form.context, [], engine, analysis=form.analysis,
                        on_model_response=on_model_response, preferences=preferences)
        if routing_question:
            items[0].question = routing_question
        if recheck_context is not None:
            for item in items:
                if not UNRESOLVED_FEEDBACK.search(item.quote) or item.kind not in {
                    Kind.FEEDBACK, Kind.UNKNOWN, Kind.ANALYSIS, Kind.ACTION,
                }:
                    continue
                if item.kind == Kind.UNKNOWN and item.question == UNSPECIFIED_DELIVERY:
                    item.question = None
                if item.kind in {Kind.FEEDBACK, Kind.UNKNOWN}:
                    item.kind = Kind.ANALYSIS
                ref = f"C{recheck_context}"
                if ref not in item.context_refs:
                    item.context_refs.append(ref)
                item.evidence_check = " ".join(filter(None, [item.evidence_check,
                    "先复现用户仍看到的现象，并对照上轮要求和当前实现。只修有依据的差异，"
                    "复现资料不足时说明缺少哪项观察。历史答复中的参数用于核对。"]))
                break
        turn = Turn(number=1, text=form.text, event="capture", engine=engine,
                    route="context_read" if quick else None)
        return Envelope(id=uuid4().hex, revision=1, context=form.context, checks=form.checks,
                        turns=[turn], items=items, active_preferences=list(preferences))

    @staticmethod
    def _related(current: Envelope, targets: list[str], event: str) -> tuple[list[Item], Item | None]:
        active = {item.id: item for item in current.items}
        if len(set(targets)) != len(targets) or not set(targets) <= active.keys():
            raise IntentError("目标条目重复或不在当前意图中")
        if event == "answer":
            reply_to = active[targets[0]]
            if reply_to not in current.pending:
                raise Conflict("该条目没有待回答的问题")
            return current.items, reply_to
        if event == "correction" and not targets:
            raise IntentError("更正需要指明要替换的条目")
        # A reading grounded in a superseded answer must not survive it.
        obsolete = set(targets)
        kept = []
        for item in current.items:
            if item.id in obsolete or obsolete.intersection(item.context_refs):
                obsolete.add(item.id)
            else:
                kept.append(item)
        for item in kept:
            if item.answered_by and not any(child.turn == item.answered_by and item.id in child.context_refs
                                            for child in kept):
                item.answered_by = None
                item.withdrawn = False
        return kept, None

    def prepare(self, form: Preparation, *, preferences: list[Preference] | tuple[Preference, ...] = ()) -> dict:
        from .model import PROMPT, material
        if form.answer_to and form.replaces:
            raise IntentError("请选择回答问题或替换条目中的一种操作")
        context, previous, reply_to, base = form.context, [], None, 0
        if form.intent_id:
            if context:
                raise IntentError("后续轮次沿用当前意图的上下文")
            current = self.get(form.intent_id)
            context, base = current.context, current.revision
            preferences = current.active_preferences
            targets = [form.answer_to] if form.answer_to else form.replaces
            previous, reply_to = self._related(current, targets, "answer" if form.answer_to else "change")
        elif form.answer_to or form.replaces:
            raise IntentError("准备后续轮次时需要提供意图编号")
        items = segment_items(form.text, base + 1, context, preferences)
        payload = material(items, form.text, context, active_items(previous), reply_to)
        if preferences:
            payload["active_preferences"] = [p.model_dump() for p in preferences]
        return {"instruction": PROMPT, "base_revision": base, "input": payload}

    def _revision(self, intent_id: str, form: Answer | Replacement, event: str) -> Envelope:
        current = self.get(intent_id)
        if current.revision != form.base_revision:
            raise Conflict(f"当前版本为 {current.revision}，请重新查看最新意图")
        targets = [form.item_id] if isinstance(form, Answer) else form.replaces
        kept, reply_to = self._related(current, targets, event)
        revision = current.revision + 1
        added = extract(form.text, revision, current.context, active_items(kept), form.engine, reply_to, form.analysis,
                        preferences=current.active_preferences)
        turn = Turn(number=revision, text=form.text, event=event, engine=form.engine, targets=targets)
        checks = form.checks if isinstance(form, Replacement) and form.checks is not None else current.checks
        return Envelope(id=intent_id, revision=revision, context=current.context, checks=checks,
                        turns=[*current.turns, turn], items=[*kept, *added], active_preferences=current.active_preferences)

    def _advance(self, intent_id: str, form: Answer | Replacement, event: str) -> Envelope:
        candidate = self._revision(intent_id, form, event)
        with self.connection(write=True) as conn:
            self._guard_base(conn, intent_id, form.base_revision)
            self._guard_project(conn, intent_id)
            self._save(conn, candidate)
        return candidate

    def answer(self, intent_id: str, form: Answer) -> Envelope:
        return self._advance(intent_id, form, "answer")

    def correct(self, intent_id: str, form: Replacement) -> Envelope:
        return self._advance(intent_id, form, "correction")

    def propose(self, intent_id: str, form: Replacement) -> dict:
        candidate = self._revision(intent_id, form, "change")
        proposal = uuid4().hex
        with self.connection(write=True) as conn:
            self._guard_base(conn, intent_id, form.base_revision)
            conn.execute("INSERT INTO proposals(id, intent, base, candidate) VALUES (?, ?, ?, ?)",
                         (proposal, intent_id, form.base_revision, candidate.model_dump_json()))
        return {"proposal_id": proposal, "intent_id": intent_id, "base_revision": form.base_revision,
                "status": "pending", "replaces": form.replaces,
                "checks": candidate.checks.model_dump(),
                "added": [i.model_dump() for i in candidate.items if i.turn == candidate.revision]}

    def approve(self, intent_id: str, proposal_id: str) -> Envelope:
        with self.connection(write=True) as conn:
            row = conn.execute("SELECT * FROM proposals WHERE id=? AND intent=?",
                               (proposal_id, intent_id)).fetchone()
            if not row:
                raise Missing("未找到该意图的变更提案")
            if row["applied"] is not None:
                return self._read(conn, intent_id, row["applied"])
            self._guard_base(conn, intent_id, row["base"])
            self._guard_project(conn, intent_id)
            candidate = Envelope.model_validate_json(row["candidate"])
            self._save(conn, candidate)
            conn.execute("UPDATE proposals SET applied=? WHERE id=?", (candidate.revision, proposal_id))
            return candidate

    def verify(self, intent_id: str, delivery: Delivery) -> dict:
        with self.connection(write=True) as conn:
            report = check_delivery(self._read(conn, intent_id), delivery)
            report["verification_id"] = uuid4().hex
            conn.execute("INSERT INTO verifications VALUES (?, ?, ?, ?)",
                         (report["verification_id"], intent_id, delivery.revision, json.dumps(report)))
        return report

    def history(self, intent_id: str) -> dict:
        with self.connection() as conn:
            conn.execute("BEGIN")
            current = self._read(conn, intent_id)
            proposals = conn.execute("SELECT * FROM proposals WHERE intent=? ORDER BY rowid",
                                     (intent_id,)).fetchall()
            reports = conn.execute("SELECT report FROM verifications WHERE intent=? ORDER BY rowid",
                                   (intent_id,)).fetchall()
        changes = []
        for row in proposals:
            candidate = Envelope.model_validate_json(row["candidate"])
            state = "applied" if row["applied"] else "pending" if row["base"] == current.revision else "stale"
            changes.append({"proposal_id": row["id"], "base_revision": row["base"], "applied": row["applied"],
                            "status": state, "change": candidate.turns[-1].model_dump(),
                            "checks": candidate.checks.model_dump()})
        return {"intent_id": intent_id, "revision": current.revision, "turns": [t.model_dump() for t in current.turns],
                "proposals": changes,
                "verifications": [json.loads(row["report"]) for row in reports]}

"""Source-grounded preference evolution loop and progressive stack blueprints."""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Literal

from pydantic import AfterValidator, Field

from .domain import Conflict, IntentError, Missing, Preference, Record, Text
from .workspace import Workspace

RuleCategory = Literal["stack", "boundary", "style", "workflow", "vocabulary"]
RuleStatus = Literal["proposed", "active", "superseded", "revoked"]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


BLUEPRINTS: dict[str, dict] = {
    "indie_saas": {
        "name": "indie_saas",
        "title": "现代 AI SaaS 渐进式全栈蓝图",
        "summary": "按阶段渐进解锁商业化 SaaS 组件，MVP 先跑通核心闭环，有真实需求或流量再接入后续服务。",
        "stages": {
            "stage_0_mvp": {
                "title": "MVP 骨架闭环（先打通 1 条端到端真链路并可部署）",
                "stack": {
                    "version_control": "GitHub",
                    "coding_agent": "Codex / Claude Code / Cursor",
                    "deployment": "Vercel",
                    "backend_and_db": "Supabase (PostgreSQL)",
                },
            },
            "stage_1_commercial": {
                "title": "商业化按需解锁（用到哪项再加哪项）",
                "stack": {
                    "auth": "Clerk（或直接沿用 Supabase Auth）",
                    "payments": "Stripe",
                    "email": "Resend",
                    "cache_and_rate_limit": "Upstash Redis",
                    "domain_and_dns": "Namecheap + Cloudflare DNS",
                },
            },
            "stage_2_ai_and_ops": {
                "title": "AI 检索与线上运维（有真实流量后启用）",
                "stack": {
                    "vector_db": "Supabase pgvector（规模增长后再迁 Pinecone）",
                    "analytics": "PostHog",
                    "error_tracking": "Sentry",
                },
            },
        },
        "guardrails": [
            "MVP 阶段仅启用 Stage 0，先打通最小可运行骨架（真页面→真接口→真数据→真实部署通道），再按垂直切片逐个叠加功能，禁止先横向铺满所有表、接口和页面再联调。",
            "明确区分模拟数据与真实数据，禁止用假数据冒充真实链路通过验收；共享数据结构与接口契约改动前须核对下游影响。",
            "所有 API Key 与密钥只走环境变量且提供 .env.example，严禁硬编码 localhost、将密钥写入前端或提交入库；数据库启用行级权限（如 RLS）与服务端鉴权。",
            "正式工程使用可维护的项目脚手架与版本控制，优先复用现有模块并及时清理废弃代码，避免一次性玩具实现或代码沉积。",
        ],
    },
    "web_app": {
        "name": "web_app",
        "title": "现代 Web 工程蓝图",
        "summary": "面向需要持续迭代的浏览器应用，默认采用可维护的组件化工程结构。",
        "stages": {
            "stage_0_mvp": {
                "title": "前端工程基线",
                "stack": {
                    "version_control": "GitHub",
                    "frontend": "Next.js 或 Vite + React + TypeScript + Tailwind CSS",
                },
            },
            "stage_1_backend": {
                "title": "数据与接口按需接入",
                "stack": {
                    "backend": "Supabase 或 FastAPI + PostgreSQL",
                    "deployment": "Vercel / Cloudflare Pages",
                },
            },
        },
        "guardrails": [
            "除非用户明确要求一次性演示原型，否则采用标准工程结构，先跑通最小骨架再按垂直切片逐个叠加功能。",
            "界面改版不得破坏既有事件绑定、API 调用与状态流；明确标注模拟数据与真实接口边界。",
        ],
    },
    "local_service": {
        "name": "local_service",
        "title": "本地优先工具 / API 服务蓝图",
        "summary": "面向 CLI、本地工具、MCP 服务或轻量后端 API，优先本地可运行与可测试。",
        "stages": {
            "stage_0_mvp": {
                "title": "本地核心",
                "stack": {
                    "version_control": "GitHub",
                    "runtime": "Python (uv + FastAPI / CLI) 或 TypeScript (Node + pnpm)",
                    "storage": "SQLite",
                },
            },
            "stage_1_production": {
                "title": "团队与线上扩展",
                "stack": {
                    "database": "PostgreSQL",
                    "ci_and_container": "GitHub Actions + Docker",
                },
            },
        },
        "guardrails": [
            "先打通最小端到端核心链路并配齐自动化测试门禁，再按垂直切片扩展，不引入无依据的分布式复杂度。",
        ],
    },
}


def list_blueprints(name: str | None = None) -> dict:
    if name is None:
        return {
            "note": "蓝图为可选参考默认，按阶段渐进引入，可随时覆盖为个人或团队专属栈。",
            "blueprints": [
                {"name": key, "title": value["title"], "summary": value["summary"]}
                for key, value in BLUEPRINTS.items()
            ],
        }
    if name not in BLUEPRINTS:
        raise Missing(f"未找到技术栈蓝图：{name}")
    return deepcopy(BLUEPRINTS[name])


def normalize_scope(value: str) -> str:
    cleaned = value.strip()
    if cleaned == "global" or (cleaned.startswith("project:") and cleaned.removeprefix("project:").strip()):
        return cleaned
    raise IntentError("scope 须为 'global' 或 'project:<project_id>'")


Scope = Annotated[str, AfterValidator(normalize_scope)]


class RuleDraft(Record):
    category: RuleCategory
    statement: Text
    scope: Scope = "global"
    source_quotes: list[Text] = Field(min_length=1, max_length=8)
    supersedes: str | None = None


class Rule(Record):
    id: str
    scope: str
    category: RuleCategory
    statement: str
    status: RuleStatus
    source_quotes: list[str]
    supersedes: str | None = None
    reason: str | None = None
    created_at: str
    updated_at: str


class Profile:
    """SQLite-backed versioned preferences and optional blueprints."""

    def __init__(self, path: str | Path | None = None, *, read_only: bool = False):
        self.workspace = Workspace(path, read_only=read_only)
        self.path = self.workspace.path
        self.read_only = read_only

    def _ensure_table(self, conn: sqlite3.Connection) -> None:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS profile_rules ("
            "seq INTEGER PRIMARY KEY AUTOINCREMENT, "
            "id TEXT UNIQUE NOT NULL, "
            "scope TEXT NOT NULL, "
            "category TEXT NOT NULL, "
            "statement TEXT NOT NULL, "
            "status TEXT NOT NULL, "
            "source_quotes TEXT NOT NULL, "
            "supersedes TEXT, "
            "reason TEXT, "
            "created_at TEXT NOT NULL, "
            "updated_at TEXT NOT NULL)"
        )

    @staticmethod
    def _has_table(conn: sqlite3.Connection) -> bool:
        row = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='profile_rules'"
        ).fetchone()
        return row is not None

    @staticmethod
    def _row_to_rule(row: sqlite3.Row) -> Rule:
        return Rule(
            id=row["id"],
            scope=row["scope"],
            category=row["category"],
            statement=row["statement"],
            status=row["status"],
            source_quotes=json.loads(row["source_quotes"]),
            supersedes=row["supersedes"],
            reason=row["reason"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _next_id(self, conn: sqlite3.Connection) -> str:
        row = conn.execute("SELECT COALESCE(MAX(seq), 0) + 1 AS nxt FROM profile_rules").fetchone()
        return f"R{row['nxt']}"

    @staticmethod
    def _replacement(conn, rule_id: str, scope: str, category: str):
        old = conn.execute("SELECT scope, category, status FROM profile_rules WHERE id=?", (rule_id,)).fetchone()
        if old is None:
            raise Missing(f"待替代的规则不存在：{rule_id}")
        if old["scope"] != scope or old["category"] != category:
            raise Conflict("只能替代同一作用域、同一类别的规则")
        if old["status"] != "active":
            raise Conflict("待替代规则已不再生效，请重新查看当前规则")

    def propose(self, draft: RuleDraft) -> dict:
        if self.read_only:
            raise IntentError("只读连接不能写入偏好规则")
        now = _now()
        with self.workspace.connection(write=True) as conn:
            self._ensure_table(conn)
            if draft.supersedes:
                self._replacement(conn, draft.supersedes, draft.scope, draft.category)
            rule_id = self._next_id(conn)
            conn.execute(
                "INSERT INTO profile_rules (id, scope, category, statement, status, source_quotes, supersedes, reason, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, 'proposed', ?, ?, NULL, ?, ?)",
                (rule_id, draft.scope, draft.category, draft.statement,
                 json.dumps(draft.source_quotes, ensure_ascii=False), draft.supersedes, now, now),
            )
            row = conn.execute("SELECT * FROM profile_rules WHERE id=?", (rule_id,)).fetchone()
        return self._row_to_rule(row).model_dump()

    def confirm(self, rule_id: str, supersedes: str | None = None) -> dict:
        if self.read_only:
            raise IntentError("只读连接不能确认偏好规则")
        now = _now()
        with self.workspace.connection(write=True) as conn:
            self._ensure_table(conn)
            row = conn.execute("SELECT * FROM profile_rules WHERE id=?", (rule_id,)).fetchone()
            if not row:
                raise Missing(f"未找到规则：{rule_id}")
            if row["status"] == "revoked":
                raise Conflict(f"规则 {rule_id} 已作废，如需重新启用请新建提案")
            if row["status"] == "superseded":
                raise Conflict(f"规则 {rule_id} 已被新版替代")
            if row["status"] == "active":
                if supersedes is not None and supersedes != row["supersedes"]:
                    raise Conflict("已生效规则不能重新指定替代对象，请创建新提案")
                return self._row_to_rule(row).model_dump()
            target_old = supersedes or row["supersedes"]
            if target_old:
                if target_old == rule_id:
                    raise IntentError("规则不能替代自身")
                self._replacement(conn, target_old, row["scope"], row["category"])
                conn.execute(
                    "UPDATE profile_rules SET status='superseded', reason=?, updated_at=? WHERE id=?",
                    (f"已被 {rule_id} 替代", now, target_old),
                )
            conn.execute(
                "UPDATE profile_rules SET status='active', supersedes=?, updated_at=? WHERE id=?",
                (target_old, now, rule_id),
            )
            updated = conn.execute("SELECT * FROM profile_rules WHERE id=?", (rule_id,)).fetchone()
        return self._row_to_rule(updated).model_dump()

    def revoke(self, rule_id: str, reason: str | None = None) -> dict:
        if self.read_only:
            raise IntentError("只读连接不能作废偏好规则")
        now = _now()
        with self.workspace.connection(write=True) as conn:
            self._ensure_table(conn)
            row = conn.execute("SELECT * FROM profile_rules WHERE id=?", (rule_id,)).fetchone()
            if not row:
                raise Missing(f"未找到规则：{rule_id}")
            conn.execute(
                "UPDATE profile_rules SET status='revoked', reason=?, updated_at=? WHERE id=?",
                ((reason or "用户主动撤销").strip(), now, rule_id),
            )
            updated = conn.execute("SELECT * FROM profile_rules WHERE id=?", (rule_id,)).fetchone()
        return self._row_to_rule(updated).model_dump()

    def adopt_blueprint(self, name: str, *, scope: str = "global", custom_notes: str | None = None) -> dict:
        if self.read_only:
            raise IntentError("只读连接不能写入蓝图偏好")
        blueprint = list_blueprints(name)
        scope = normalize_scope(scope)
        stage_summaries = []
        for stage_key, stage in blueprint["stages"].items():
            items = " / ".join(stage["stack"].values())
            stage_summaries.append(f"{stage['title']}：{items}")
        statement = f"默认采用 {blueprint['title']}（{name}）——" + "；".join(stage_summaries)
        statement += "。使用边界：" + "；".join(blueprint["guardrails"])
        statement += "。这是一项默认偏好；当前明确要求与既有项目约束优先，不增加实施或外发授权。"
        if custom_notes and custom_notes.strip():
            statement += f"。补充约定：{custom_notes.strip()}"
        now = _now()
        with self.workspace.connection(write=True) as conn:
            self._ensure_table(conn)
            existing = conn.execute(
                "SELECT id FROM profile_rules WHERE scope=? AND category='stack' AND status='active' ORDER BY seq DESC LIMIT 1",
                (scope,),
            ).fetchone()
            old_id = existing["id"] if existing else None
            rule_id = self._next_id(conn)
            if old_id:
                conn.execute(
                    "UPDATE profile_rules SET status='superseded', reason=?, updated_at=? WHERE id=?",
                    (f"已切换为 {rule_id}（{name}）", now, old_id),
                )
            quotes = [f"用户显式采纳技术栈蓝图：{name}"]
            if custom_notes and custom_notes.strip():
                quotes.append(custom_notes.strip())
            conn.execute(
                "INSERT INTO profile_rules (id, scope, category, statement, status, source_quotes, supersedes, reason, created_at, updated_at) "
                "VALUES (?, ?, 'stack', ?, 'active', ?, ?, NULL, ?, ?)",
                (rule_id, scope, statement, json.dumps(quotes, ensure_ascii=False), old_id, now, now),
            )
            row = conn.execute("SELECT * FROM profile_rules WHERE id=?", (rule_id,)).fetchone()
        return {"rule": self._row_to_rule(row).model_dump(), "blueprint": blueprint}

    def list_rules(self, *, scope: str | None = None, status: RuleStatus | None = None) -> list[dict]:
        if not self.path.exists():
            return []
        with self.workspace.connection() as conn:
            if not self._has_table(conn):
                return []
            clauses, params = [], []
            if scope:
                clauses.append("scope=?")
                params.append(scope)
            if status:
                clauses.append("status=?")
                params.append(status)
            where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
            rows = conn.execute(f"SELECT * FROM profile_rules{where} ORDER BY seq ASC", params).fetchall()
            return [self._row_to_rule(row).model_dump() for row in rows]

    def active_rules(self, project_id: str | None = None) -> list[dict]:
        if not self.path.exists():
            return []
        scopes = ["global"] + ([f"project:{project_id}"] if project_id else [])
        placeholders = ",".join("?" for _ in scopes)
        with self.workspace.connection() as conn:
            if not self._has_table(conn):
                return []
            rows = conn.execute(
                f"SELECT * FROM profile_rules WHERE status='active' AND scope IN ({placeholders}) ORDER BY seq ASC",
                scopes,
            ).fetchall()
            return [self._row_to_rule(row).model_dump() for row in rows]

    def preferences(self, project_id: str | None = None) -> list[Preference]:
        return [Preference.model_validate({key: r[key] for key in Preference.model_fields})
                for r in self.active_rules(project_id)]

    def active_statements(self, project_id: str | None = None) -> list[str]:
        return [row["statement"] for row in self.active_rules(project_id)]

    def scan_candidates(self, limit: int = 5, *, project_id: str | None = None) -> list[dict]:
        """Distill grounded habit candidates from real historical friction (answers, corrections, repeated constraints)."""
        if not self.path.exists():
            return []
        with self.workspace.connection() as conn:
            has_versions = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='versions'"
            ).fetchone()
            if not has_versions:
                return []
            intent_ids = None
            if project_id is not None:
                has_projects = conn.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='project_versions'"
                ).fetchone()
                if not has_projects:
                    return []
                intent_ids = {r[0] for r in conn.execute(
                    "SELECT DISTINCT json_extract(snapshot, '$.intent_id') FROM project_versions WHERE project=?",
                    (project_id,),
                )}
            rows = conn.execute(
                "SELECT v.intent, v.snapshot FROM versions v "
                "INNER JOIN (SELECT intent, MAX(rev) AS max_rev FROM versions GROUP BY intent) latest "
                "ON v.intent = latest.intent AND v.rev = latest.max_rev"
            ).fetchall()
            existing_statements = set()
            if self._has_table(conn):
                for r in conn.execute("SELECT scope, statement, source_quotes FROM profile_rules WHERE status IN ('proposed','active')"):
                    if project_id is not None and r["scope"] not in {"global", f"project:{project_id}"}:
                        continue
                    existing_statements.add(r["statement"])
                    for q in json.loads(r["source_quotes"]):
                        existing_statements.add(q)

        friction_quotes: Counter[str] = Counter()
        quote_meta: dict[str, dict] = {}
        for row in rows:
            if intent_ids is not None and row["intent"] not in intent_ids:
                continue
            snap = json.loads(row["snapshot"])
            turns = snap.get("turns", [])
            items = snap.get("items", [])
            # Corrections and answers represent direct user friction worth remembering.
            for turn in turns:
                event = turn.get("event")
                text = (turn.get("text") or "").strip()
                if event in {"answer", "correction"} and len(text) >= 6 and text not in existing_statements:
                    friction_quotes[text] += 2
                    quote_meta.setdefault(text, {"signal": event, "category": "workflow" if event == "answer" else "boundary"})
            # Repeated constraints across intents indicate durable boundaries.
            for item in items:
                quote = (item.get("quote") or "").strip()
                kind = item.get("kind")
                if kind in {"constraint", "preference", "requirement"} and len(quote) >= 6 and quote not in existing_statements:
                    friction_quotes[quote] += 1
                    quote_meta.setdefault(quote, {"signal": kind, "category": "boundary" if kind == "constraint" else "style"})

        candidates = []
        for quote, score in friction_quotes.most_common(limit):
            if score < 2:
                continue
            meta = quote_meta[quote]
            candidates.append({
                "suggested_category": meta["category"],
                "suggested_scope": f"project:{project_id}" if project_id is not None else "global",
                "statement": quote,
                "source_quotes": [quote],
                "signal": meta["signal"],
                "frequency_score": score,
                "note": "从真实澄清、纠偏或高频约束中发现；须经用户确认后才会成为生效规则。",
            })
        return candidates

    def snapshot(
        self,
        *,
        project_id: str | None = None,
        include_history: bool = False,
        include_blueprints: bool = False,
        scan_candidates: bool = False,
    ) -> dict:
        data: dict = {
            "active_rules": self.active_rules(project_id),
            "pending_proposals": self.list_rules(status="proposed"),
        }
        if include_history:
            data["all_rules"] = self.list_rules()
        if project_id is not None:
            scopes = {"global", f"project:{project_id}"}
            for key in ("pending_proposals", "all_rules"):
                if key in data:
                    data[key] = [r for r in data[key] if r["scope"] in scopes]
        if include_blueprints:
            data["blueprints"] = list_blueprints()["blueprints"]
        if scan_candidates:
            data["friction_candidates"] = self.scan_candidates(project_id=project_id)
        return data

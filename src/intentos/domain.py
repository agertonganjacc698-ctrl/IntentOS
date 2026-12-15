import re
from dataclasses import dataclass
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

from .operations import ACTION, CODE_TARGET, FILE_TARGET, OPERATION, WRITE, mentions_target, protected_target


Text = Annotated[str, StringConstraints(min_length=1, max_length=16_000)]
ArtifactText = Annotated[str, StringConstraints(min_length=1, max_length=1_000_000)]
Revision = Annotated[int, Field(ge=1)]
Engine = Literal["local", "model", "host"]
ProjectRole = Literal["goal", "capability", "audience", "first_release"]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid")


class IntentError(ValueError):
    """An input or proposed operation violates the intent contract."""


class Missing(IntentError):
    pass


class Conflict(IntentError):
    pass


class ModelUnavailable(RuntimeError):
    pass


class InvalidModelReading(ModelUnavailable):
    pass


class Kind(StrEnum):
    GOAL = "goal"
    CAPABILITY = "capability"
    ANALYSIS = "analysis"
    ACTION = "action"
    PRIORITY = "priority"
    REQUIREMENT = "requirement"
    PREFERENCE = "preference"
    CONSTRAINT = "constraint"
    READ_ONLY = "read_only"
    EXPLORATION = "exploration"
    METHOD = "method"
    LATER = "later"
    HYPOTHESIS = "hypothesis"
    CONDITION = "condition"
    FEEDBACK = "feedback"
    UNKNOWN = "unknown"


LABELS = {
    Kind.CAPABILITY: "预期能力",
    Kind.GOAL: "目标", Kind.ANALYSIS: "分析请求", Kind.ACTION: "行动请求",
    Kind.PRIORITY: "当前优先项", Kind.REQUIREMENT: "硬性要求", Kind.PREFERENCE: "偏好",
    Kind.CONSTRAINT: "限制", Kind.READ_ONLY: "只读边界", Kind.EXPLORATION: "待讨论",
    Kind.METHOD: "用户提出的办法", Kind.LATER: "延期项", Kind.HYPOTHESIS: "待证实的猜测",
    Kind.CONDITION: "条件要求", Kind.FEEDBACK: "用户反馈", Kind.UNKNOWN: "待理解",
}


class Checks(Record):
    contains: list[Text] = Field(default_factory=list, max_length=30)
    excludes: list[Text] = Field(default_factory=list, max_length=30)

    @field_validator("contains", "excludes")
    @classmethod
    def meaningful(cls, values):
        if any(not v.strip() for v in values):
            raise ValueError("验收片段不能为空白")
        return list(dict.fromkeys(values))

    @model_validator(mode="after")
    def consistent_terms(self):
        if any(forbidden in required for forbidden in self.excludes for required in self.contains):
            raise ValueError("文字验收条件互相冲突")
        return self


class Reading(Record):
    id: str
    quote: str
    kind: Kind
    interpretation: str = Field(min_length=1, max_length=1000)
    context_refs: list[str] = Field(default_factory=list)
    question: str | None = Field(default=None, max_length=500)
    evidence_check: str | None = Field(default=None, max_length=500, description="交给执行者从现有材料核实的具体事实")
    project_role: ProjectRole | None = Field(default=None, description="新项目设想的目标、预期能力、用户或首版范围。只描述产品，不授权实施。")


class Analysis(Record):
    readings: list[Reading]
    requested_steps: list[str] = Field(default_factory=list, description="本轮明确要求按顺序完成的操作片段 ID")


class Utterance(Record):
    text: Text
    engine: Engine = "local"
    analysis: Analysis | None = None

    @model_validator(mode="after")
    def check_engine(self):
        if (self.engine == "host") != (self.analysis is not None):
            raise ValueError("host 模式需提供宿主的 analysis，其他模式自行生成解释")
        return self


class Capture(Utterance):
    context: list[Text] = Field(default_factory=list, max_length=16)
    checks: Checks = Field(default_factory=Checks)


class Preparation(Record):
    text: Text
    context: list[Text] = Field(default_factory=list, max_length=16)
    intent_id: str | None = None
    answer_to: str | None = None
    replaces: list[str] = Field(default_factory=list, max_length=64)


class FollowUp(Utterance):
    base_revision: Revision


class Replacement(FollowUp):
    replaces: list[str] = Field(default_factory=list, max_length=64)
    checks: Checks | None = None


class Answer(FollowUp):
    item_id: str


class Turn(Record):
    number: Revision
    text: str
    event: Literal["capture", "answer", "correction", "change"]
    engine: Engine
    targets: list[str] = Field(default_factory=list)
    route: Literal["context_read"] | None = None


TASK_KINDS = frozenset({Kind.ACTION, Kind.REQUIREMENT, Kind.PRIORITY, Kind.GOAL})
BOUNDARY_KINDS = frozenset({Kind.CONSTRAINT, Kind.READ_ONLY, Kind.CONDITION})

class Item(Record):
    id: str
    turn: Revision
    start: int
    end: int
    quote: str
    kind: Kind
    step_number: int | None = Field(default=None, ge=1)
    boundary_scope: Literal["analysis_only", "code", "files"] | None = None
    question: str | None = None
    evidence_check: str | None = None
    question_impact: Literal["scope", "deliverable", "authorization"] = "deliverable"
    answered_by: int | None = None
    withdrawn: bool = False
    # A model's reading stays separate from the user's verbatim quote.
    interpretation: str | None = None
    context_refs: list[str] = Field(default_factory=list)
    project_role: ProjectRole | Literal["implementation", "hold"] | None = None

    @property
    def requests_operation(self) -> bool:
        return self.kind == Kind.ACTION or (self.kind in TASK_KINDS and
               bool(WRITE.search(self.quote) or re.search(ACTION, self.quote, re.I) or re.search(OPERATION, self.quote, re.I)))

    def conflicts_with(self, limits: set[str], targets: set[str]) -> bool:
        if self.kind not in TASK_KINDS or not (limits or targets):
            return False
        if "analysis_only" in limits:
            return self.requests_operation or self.kind != Kind.GOAL
        if limits and self.project_role in {"goal", "implementation"}:
            return True
        if not WRITE.search(self.quote):
            return False
        if limits and (CODE_TARGET.search(self.quote) or ("files" in limits and FILE_TARGET.search(self.quote))):
            return True
        return any(mentions_target(self.quote, target) for target in targets)


class Preference(Record):
    id: str
    scope: str
    category: str
    statement: str


def active_items(items: list[Item]) -> list[Item]:
    # Keep the audit trail in the snapshot. Retired requests and their
    # clarifications must not become instructions for unrelated work.
    retired = {item.id for item in items if item.withdrawn}
    if not retired:
        return items
    active = []
    for item in items:
        if item.id in retired or (item.kind != Kind.ANALYSIS and retired.intersection(item.context_refs)):
            retired.add(item.id)
        else:
            active.append(item)
    return active


@dataclass(frozen=True)
class ActionScope:
    sources: set[str]
    actionable: set[str]
    held: set[str]

    def permits(self, ids: list[str]) -> bool:
        return bool(self.actionable.intersection(ids) and not self.held.intersection(ids)
                    and self.sources.issuperset(ids))


class Envelope(Record):
    schema_version: Literal["1.0"] = "1.0"
    id: str
    revision: Revision
    context: list[str]
    checks: Checks
    turns: list[Turn]
    items: list[Item]
    active_preferences: list[Preference] = Field(default_factory=list)

    @property
    def active_items(self) -> list[Item]:
        return active_items(self.items)

    @property
    def pending(self) -> list[Item]:
        held = self.held_actions
        pending = [i for i in self.active_items if i.question and i.answered_by is None and i.id not in held]
        return sorted(pending, key=lambda item: item.question_impact == "deliverable")

    @property
    def action_scope(self) -> ActionScope:
        active = self.active_items
        limits = {i.boundary_scope or "analysis_only" for i in active if i.kind == Kind.READ_ONLY}
        targets = {name for i in active if i.kind == Kind.CONSTRAINT and (name := protected_target(i.quote))}
        held = {i.id for i in active if i.conflicts_with(limits, targets)}
        if any(i.project_role == "hold" for i in active):
            held.update(i.id for i in active if i.project_role in {"goal", "implementation"} and i.kind in TASK_KINDS)
        eligible = {i.id for i in active if i.kind in TASK_KINDS} - held
        return ActionScope({i.id for i in active}, eligible, held)

    @property
    def held_actions(self) -> set[str]:
        return self.action_scope.held

    @property
    def request_ids(self) -> set[str]:
        # Clarifications ground the original request. A bare answer such as a
        # page name does not create another task of its own.
        answers = {t.number for t in self.turns if t.event == "answer"}
        return self.action_scope.actionable - {i.id for i in self.active_items if i.turn in answers and i.kind == Kind.GOAL}

    @property
    def mode(self) -> Literal["clarify", "analysis", "task", "record"]:
        if self.pending:
            return "clarify"
        kinds = {item.kind for item in self.active_items}
        if kinds <= {Kind.LATER, Kind.FEEDBACK, Kind.PREFERENCE, Kind.CONSTRAINT}:
            return "record"
        allowed = self.action_scope.actionable
        requests = [i for i in self.active_items if i.id in allowed]
        if any(i.requests_operation for i in requests):
            return "task"
        if kinds & {Kind.READ_ONLY, Kind.ANALYSIS}:
            return "analysis"
        return "task" if any(i.kind in {Kind.REQUIREMENT, Kind.PRIORITY} for i in requests) else "analysis"

    def view(self) -> dict:
        return self.model_dump() | {
            "mode": self.mode,
            "next_question": self.pending[0].model_dump() if self.pending else None,
        }


class Delivery(Record):
    revision: Revision
    text: ArtifactText

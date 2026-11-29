import re
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator


Text = Annotated[str, StringConstraints(min_length=1, max_length=16_000)]
Revision = Annotated[int, Field(ge=1)]
Engine = Literal["local", "model", "host"]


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
    question_impact: Literal["scope", "deliverable"] = "deliverable"
    answered_by: int | None = None
    # A model's reading stays separate from the user's verbatim quote.
    interpretation: str | None = None
    context_refs: list[str] = Field(default_factory=list)


class Envelope(Record):
    schema_version: Literal["1.0"] = "1.0"
    id: str
    revision: Revision
    context: list[str]
    checks: Checks
    turns: list[Turn]
    items: list[Item]

    @property
    def pending(self) -> list[Item]:
        pending = [item for item in self.items if item.question and item.answered_by is None]
        return sorted(pending, key=lambda item: item.question_impact != "scope")

    @property
    def held_actions(self) -> set[str]:
        boundaries = {item.boundary_scope or "analysis_only" for item in self.items if item.kind == Kind.READ_ONLY}
        if not boundaries:
            return set()
        code_edit = (r"(?:修改|修复|更新|编辑|重构|改动|删除|实现|替换|改写).{0,18}"
                     r"(?:代码|源码|组件|函数|脚本|依赖|接口|程序)|(?:写|改)(?:一[个段份])?(?:代码|脚本)"
                     r"|\b(?:edit|change|update|modify|refactor|fix)\b.{0,18}\b(?:code|component|function|script)\b")
        file_edit = r"保存到|写入|落盘|覆盖|导出到|(?:修改|删除|编辑|更新).{0,12}文件|\b(?:edit|modify|delete|overwrite)\b.{0,15}\bfiles?\b"
        held = set()
        for item in self.items:
            if item.kind != Kind.ACTION:
                continue
            if ("analysis_only" in boundaries or re.search(code_edit, item.quote, re.I)
                    or ("files" in boundaries and re.search(file_edit, item.quote, re.I))):
                held.add(item.id)
        return held

    @property
    def mode(self) -> Literal["clarify", "analysis", "task", "record"]:
        if self.pending:
            return "clarify"
        kinds = {item.kind for item in self.items}
        if kinds <= {Kind.LATER, Kind.FEEDBACK, Kind.PREFERENCE, Kind.CONSTRAINT}:
            return "record"
        actions = {item.id for item in self.items if item.kind == Kind.ACTION}
        if kinds & {Kind.READ_ONLY, Kind.ANALYSIS} and not (actions - self.held_actions):
            return "analysis"
        return "task" if kinds & {Kind.ACTION, Kind.REQUIREMENT, Kind.PRIORITY} else "analysis"

    def view(self) -> dict:
        return self.model_dump() | {
            "mode": self.mode,
            "next_question": self.pending[0].model_dump() if self.pending else None,
        }


class Delivery(Record):
    revision: Revision
    text: Annotated[str, StringConstraints(min_length=1, max_length=1_000_000)]

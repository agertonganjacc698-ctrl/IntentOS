"""Choose the handoff using only the user's current text and preceding messages."""

import re
from collections.abc import Sequence
from typing import Literal

from pydantic import Field, model_validator

from .domain import TASK_KINDS, Analysis, Capture, Envelope, Kind, Preference, Record, Text
from .handoff import available_analysis, task_packet
from .operations import OPERATION
from .profile import Profile
from .translate import (
    CLARITY_DESIGN_REQUEST, CONDITIONAL, EXAMPLE_MARKER, EXPLORE, NEGATIVE, PROACTIVE_MILESTONE,
    UNDECIDED, UNRESOLVED_FEEDBACK, is_error_fix, is_side_quest, matches, segment_items,
)
from .workspace import Workspace
from .wishes import RECORD_ONLY, order_research


class DispatchRequest(Record):
    text: Text
    history: list[Text] = Field(default_factory=list, max_length=16, description="按时间顺序排列的先前用户消息")
    context: list[Text] = Field(default_factory=list, max_length=16, description="此前展示的答复、项目材料或约束")
    engine: Literal["local", "model"] = "model"

    @model_validator(mode="after")
    def valid_material(self):
        material = [*self.history, *self.context]
        if len(material) > 16 or any(not s.strip() for s in [self.text, *material]):
            raise ValueError("消息和材料须有正文，历史和项目材料合计最多 16 条")
        return self


class Decision(Record):
    route: Literal["direct", "translate", "ask"]
    reason: str
    history_refs: list[int] = Field(default_factory=list, description="引用第几条历史用户消息，从 1 开始")
    question: str | None = None
    verify_feedback: bool = False


_VALUE = r"[-+]?\d+(?:\.\d+)?\s*(?:px|%|ms|s|秒|毫秒|像素|行|个|字|倍|分钟)?"
_SETTING = r"(?:改(?:成|为)|调(?:整)?(?:到|至|为|成)|设(?:置)?(?:成|为)|换成|set\s+to)"
VALUE_ONLY = re.compile(rf"^(?:请|再|还是|那就|就)?\s*{_SETTING}\s*{_VALUE}$", re.I)
NAMED_VALUE = re.compile(rf"^(.+?)\s*{_SETTING}\s*{_VALUE}$", re.I)
MULTIPLE = re.compile(r"[，、,；;\n]|和|或者|以及|还有|\band\b|\bor\b", re.I)
CORRECTION = re.compile(r"我说错了|我刚才说错了|我指的是|不是.{1,45}[，,].{0,15}(?:是|应该|改为)|I meant", re.I)
CHANGE = re.compile(r"改|调|增|删|移|换|缩|放大|优化|修|固定|导出|更新|显示|隐藏|实现|统一|设置|添加|\b(?:fix|change|set|add|update)\b", re.I)
BARE_REFERENCE = re.compile(r"^(?:请|就|先)?(?:用|改|处理|做|换成)?(?:之前)?(?:那个|上次那个|原来那个|之前那个|它|照旧)(?:吧|就行|方案)?$", re.I)
ACT_NOW = re.compile(r"(?:现在|马上|直接|开始|请)(?:就|开始)?(?:实施|实现|执行|开发|发送|发布|部署|切换|上线)")
UNSPECIFIED_EDIT = re.compile(r"(?:哪里|哪儿|哪些地方|哪块).{0,10}(?:优化|调整|完善|改进)(?:一下|下)(?:吧|呢)?$")
EXPLICIT_DELIVERY = re.compile(r"分析|检查|评估|看看|给.{0,4}建议|指出|告诉我|直接改|请实现|先讨论")
PEER_COMPARISON = re.compile(r"(?:比|和|跟)(?:起)?(?:其他|其它|其余|别的|别人)|compared (?:with|to) (?:the )?other", re.I)
PARAMETER = re.compile(r"宽|高|间距|距离|大小|尺寸|字号|行数|条数|数量|比例|价格|时长|时间|容量|上限|下限|阈值|透明度|半径|速度|行距|边距|width|height|limit|size|count|timeout", re.I)
PRIOR_CHANGE = re.compile(r"已(?:经|经按|按)?(?:修|改|调|撤回|移|放大|缩小|完成)|从.{0,12}(?:改|调|降|增)(?:到|为)|→")
IMITATE = re.compile(r"按照|照着|参照|跟.{1,20}一样|同样的操作|like the previous", re.I)
NAMED_EXAMPLE = re.compile(r"(?:按照|照着|参照)\s*([^，。！？、\s]{2,24}?)(?:的)?(?:这种|那种|这个|那个|一样的)(?:操作|交互|样式|方式|做法)")
EXAMPLE_CONTENT = re.compile(r"显示|展开|选中|排列|布局|折叠|分组|呈现|依次|步骤|预览|点击|样式")


def _known_parameter(subject: str, context: Sequence[str]) -> bool:
    if PARAMETER.search(subject):
        return True
    name = re.sub(r"^(?:请|把|将|再|这个|那个|把这个|把那个)+", "", subject).strip()
    for source in reversed(context):
        if name and name in source and PARAMETER.search(source):
            choices = re.split(r"还是|或者|或是|\bor\b", source, flags=re.I)
            return sum(bool(PARAMETER.search(choice)) for choice in choices) == 1
    return False


def _recent_setting(history, context):
    for index in range(len(history) - 1, -1, -1):
        previous = history[index].strip().rstrip("。.!！ ")
        if VALUE_ONLY.fullmatch(previous):
            continue
        match = NAMED_VALUE.fullmatch(previous)
        if (match and _known_parameter(match[1], context)
                and not MULTIPLE.search(match[1]) and not BARE_REFERENCE.fullmatch(match[1].strip())
                and not any(matches(p, previous) for p in (NEGATIVE, EXPLORE, CONDITIONAL))):
            return index + 1
        break
    return None


def _overlaps(left, right):
    # A repeated phrase provides a source for the follow-up. Recent unrelated work is not a reference.
    subject = UNRESOLVED_FEEDBACK.split(left, maxsplit=1)[0].strip(" ，,")
    terms = re.findall(r"[\u3400-\u9fff]{2,}|[A-Za-z][\w.-]+", (subject or left).lower())
    return any((term in right.lower() if term.isascii() else
                any(term[i:i+2] in right for i in range(len(term)-1))) for term in terms)


def decide(text: str, history: Sequence[str] = (), context: Sequence[str] = (),
           *, preferences: Sequence[Preference] = ()) -> Decision:
    body = text.strip().rstrip("。.!！?？ ")
    last = history[-1] if history else ""
    if VALUE_ONLY.fullmatch(body):
        ref = _recent_setting(history, context)
        if ref:
            return Decision(route="direct", reason="上一项数值调整只有一个目标，可沿用该对象和参数。", history_refs=[ref])
        if not context:
            return Decision(route="ask", reason="数值明确，缺少唯一的调整对象。", question=f"“{body}”指哪个对象的哪项参数？")
        return Decision(route="translate", reason="需要结合已给出的材料确认数值属于哪个对象。")
    if BARE_REFERENCE.fullmatch(body) and not (history or context):
        return Decision(route="ask", reason="当前没有可以定位这个指代的材料。", question="你指的是哪个对象或哪一个方案？")
    segments = segment_items(text, 1, [*history, *context], preferences)
    pieces = [item.quote for item in segments]
    if any(item.question_impact == "authorization" for item in segments):
        return Decision(route="translate", reason="本轮有需要单独确认的操作。")
    kinds = {item.kind for item in segments}
    if Kind.READ_ONLY in kinds or (Kind.CONSTRAINT in kinds and kinds & TASK_KINDS):
        return Decision(route="translate", reason="需要逐项核对修改请求与只读边界。")
    if any(item.project_role == "goal" for item in segments) or order_research(segments):
        return Decision(route="translate", reason="区分项目目标、调研评估和本轮允许的实施范围。")
    if RECORD_ONLY.search(body):
        if any(CHANGE.search(part) and not RECORD_ONLY.search(part)
               and not UNRESOLVED_FEEDBACK.search(part) for part in pieces):
            return Decision(route="translate", reason="需要区分只记录的反馈与另行要求的修改。")
        return Decision(route="direct", reason="本轮已明确只记录反馈。")
    conditional = any(matches(CONDITIONAL, part) for part in pieces)
    if conditional or (matches(EXPLORE, body) and (len(pieces)>1 or CHANGE.search(body))):
        return Decision(route="translate", reason="交付需要区分候选想法、条件与已要求的行动。")
    if UNDECIDED.search(body) and ACT_NOW.search(body) and not re.search(r"先别|不要|只讨论|暂缓",body):
        return Decision(route="ask", reason="立即执行所需的选择仍由用户决定。",
                        question="你希望按哪个选项执行？我可以等你选定再交接。")
    if UNSPECIFIED_EDIT.search(body) and not EXPLICIT_DELIVERY.search(body) and not CHANGE.search(last):
        return Decision(route="ask", reason="这句话既能读成征求建议，也能读成要求动手，交付不同。",
                        question="你想先看优化建议，还是让我直接修改这个地方？")
    if len(pieces) >= 2 and any(is_side_quest(part) for part in pieces):
        return Decision(route="translate",
                        reason="包含“顺便/顺手”附带的宽泛改动，需将主任务与待确认的顺带想法拆分，防止代码漂移。")
    if any(item.question for item in segments) and not IMITATE.search(body):
        return Decision(route="translate", reason="部分请求仍有影响交付的选择，需要逐项核对。")
    if is_error_fix(body) and not RECORD_ONLY.search(body):
        return Decision(route="translate",
                        reason="报错修复需先复现定位根因并验证，禁止吞错或硬编码特例敷衍。")
    if matches(EXAMPLE_MARKER, body) and not RECORD_ONLY.search(body):
        return Decision(route="translate",
                        reason="原话包含“比如/例如”等举例说明，需提炼背后的通用规则，避免对单个案例过拟合。")
    if matches(CLARITY_DESIGN_REQUEST, body) and not RECORD_ONLY.search(body):
        return Decision(route="translate",
                        reason="涉及可读性或表达优化，需依靠结构与层级传递信息，避免过度注释与浮夸营销口吻。")
    if matches(PROACTIVE_MILESTONE, body) and not RECORD_ONLY.search(body):
        return Decision(route="translate",
                        reason="涉及公开发布、上线部署或敏感集成等关键里程碑，需先静默巡检明显缺口并提醒用户确认。")
    if (last and UNRESOLVED_FEEDBACK.search(body) and CHANGE.search(last) and _overlaps(body,last)
            and not RECORD_ONLY.search(last) and not matches(EXPLORE,last)):
        return Decision(route="translate", reason="用户报告上一项改动未显现，需要先核对实际效果。",
                        history_refs=[len(history)], verify_feedback=True)
    if CORRECTION.search(body) and last and len(pieces) <= 3:
        if any(PRIOR_CHANGE.search(src) for src in context) and not matches(NEGATIVE, last):
            return Decision(route="translate", reason="更正涉及前面已经处理过的对象，需要承接原任务并核实旧改动。",
                            history_refs=[len(history)])
        return Decision(route="direct", reason="用户已更正所指对象，沿用前一轮的任务和行动边界。",
                        history_refs=[len(history)])
    if PEER_COMPARISON.search(body) and re.search(r"为什么|怎么|不对|看起来|why", body, re.I):
        return Decision(route="translate", reason="用户点名了异常对象，其他对象用于比较，需先查明差异和改动范围。")
    if IMITATE.search(body):
        example = NAMED_EXAMPLE.search(body)
        if example and len(pieces) == 1 and not matches(NEGATIVE, body):
            sources = [s for s in context if example[1] in s and EXAMPLE_CONTENT.search(s)]
            if len(sources) == 1:
                return Decision(route="direct", reason="用户点名的样例及其操作说明已提供，可直接按原话实施。",
                                history_refs=[len(history)] if last else [])
        return Decision(route="translate", reason="实施取决于用户已见过的样例，需要对照样例和当前实现。",
                        history_refs=[len(history)] if last else [])
    setting = NAMED_VALUE.fullmatch(body)
    if setting and not _known_parameter(setting[1], [*history, *context]):
        if not re.search(r"[a-z%秒毫像素行个字倍分]$", body, re.I):
            return Decision(route="ask", reason="给出了对象和数值，还需要确定参数。",
                            question=f"“{setting[1].strip()}”的哪项参数要改到这个数值？")
    if len(pieces)>=4 or (len(pieces)>1 and re.search(r"先别|不要|只讨论|别动|以后再|暂缓",body)):
        return Decision(route="translate", reason="同一消息里有多个要求或当轮边界，需要逐项保留。")
    if BARE_REFERENCE.fullmatch(body):
        return Decision(route="translate", reason="需要从前文辨认用户选择的对象。")
    if CHANGE.search(body) or matches(OPERATION,body) or re.search(r"为什么|怎么|检查|阅读|看看|评估|是否|解释|核对|\b(?:why|read|check|review)\b",body,re.I):
        return Decision(route="direct", reason="执行 Agent 可以使用原话和现有项目直接处理这项请求。")
    return Decision(route="translate", reason="当前交付方式尚不清楚，需要结合上下文解释原话。")


class DispatchPlan:
    """One snapshot of the request, routing decision and applicable defaults."""

    def __init__(self, request: DispatchRequest, database=None):
        self.request = request
        self.database = database
        self.preferences = Profile(database, read_only=True).preferences()
        self.sources = [*request.history, *request.context]
        self.decision = decide(request.text, request.history, request.context,
                               preferences=self.preferences)

    def direct(self) -> dict:
        packet = self.request.model_dump(exclude={"engine"}) | {"grants": []}
        if not VALUE_ONLY.fullmatch(self.request.text.strip().rstrip("。.!！?？ ")) and not RECORD_ONLY.search(self.request.text):
            from .quality import delivery_review
            packet["delivery_review"] = delivery_review(self.request.text)
        if self.preferences:
            packet["active_preferences"] = [p.model_dump() for p in self.preferences]
        return packet

    def capture(self, *, analysis: Analysis | None = None, on_model_response=None) -> Envelope:
        decision = self.decision
        form = Capture(text=self.request.text, context=self.sources, analysis=analysis,
                       engine="host" if analysis else self.request.engine)
        return Workspace(self.database).capture(
            form, on_model_response=on_model_response, preferences=self.preferences,
            routing_question=decision.question,
            recheck_context=decision.history_refs[-1] if decision.verify_feedback else None)


def translated_outcome(intent: Envelope) -> dict:
    if not intent.pending:
        return {"route": "translate", "handoff": task_packet(intent)}
    item = intent.pending[0]
    result = {"route": "ask", "question": item.question, "handoff": None,
              "reply_to": {"intent_id": intent.id, "revision": intent.revision, "item_id": item.id}}
    if packet := available_analysis(intent):
        result["available_analysis"] = packet
    return result


def dispatch(request: DispatchRequest, database=None, *, on_model_response=None) -> dict:
    plan = DispatchPlan(request, database)
    decision = plan.decision
    response = decision.model_dump() | request.model_dump(exclude={"engine"}) | {"handoff": None, "intent_id": None}
    if decision.route == "ask":
        return response
    if decision.route == "direct":
        response["handoff"] = plan.direct()
        return response
    intent = plan.capture(on_model_response=on_model_response)
    response["intent_id"] = intent.id
    response.update(translated_outcome(intent))
    return response

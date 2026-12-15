"""Recognise a product idea separately from a request to implement it."""

import re
from collections.abc import Sequence

from .domain import BOUNDARY_KINDS, Envelope, Item, Kind, ProjectRole
from .operations import HIGH_BLAST_RADIUS


# Restrict the verb to the request and the product noun to its object. A quoted
# button named “新建项目” and an article about building an app are not projects.
_PREFIX = (r"(?:(?:请|麻烦|可以|帮我|给我|给我们|你|我|我们|也|还|打算|需要|想要?|希望|许个愿|准备|要是|能不能|"
           r"能否|能|要|先|再|后|然后|随后|最后|接着|直接|现在|开始|正式|来|让你|请你|替我|试着)\s*){0,8}")
_PRODUCT = (r"小程序|工具箱|小?工具|助手|应用(?:程序)?|前端|后端|网站|网页|官网|系统|平台|软件|产品|知识库|客服|博客|后台|"
            r"大屏|商城|工作流|自动化|机器人|插件|客户端|程序|账本|看板|项目|东西|app|agent|bot")
_VERB = r"(?:做|写|搭建?|开发|建|创建|制作|实现|生成|弄|搞|设计|有|(?:需要|想要?|要)(?=一[个套款]|个))(?:出来|出)?"
_CLASSIFIER = r"(?:一[个套款]|个|款)"
_REQUEST = re.compile(rf"^{_PREFIX}(?:[为给用].{{1,32}}?)?(?P<verb>{_VERB}){_CLASSIFIER}?\s*(?P<object>.+)", re.I)
_PROJECT = re.compile(
    rf"(?P<subject>[^，,。；;？！!?\n]{{0,72}}?)(?P<product>{_PRODUCT})"
    r"(?=$|[ ，。！？,!?]|能|可|让|用来|把|来|给|帮助?|主要|支持|自动|需要|用于|每天|比如|例如|试试|先|只|就好|咋样|怎么样|吧|吗|呢)",
    re.I,
)
_ENGLISH = re.compile(
    r"^(?:please )?(?:build|create|make|develop|i wish i had|i(?:'d like| want| need))\s+(?:me\s+)?(?:an?\s+)?"
    r"(?P<subject>(?:[\w-]+\s+){0,7}?)(?P<product>app|frontend|backend|website|tool|application|platform|dashboard|workflow|bot|agent)\b",
    re.I,
)
_GENERIC = re.compile(r"(?:电商|自动化|web|手机|移动端|移动|智能|简单|全新|小型|个人|新|好用|基础|普通|好看|轻量|功能齐全|个|一款|一个|类似|最简单|的|\s)*", re.I)
FOLLOWUP = re.compile(
    r"(?:(?:那就|就|请|直接|继续|开始)*按(?:刚才|前面|之前|上次)(?:提到|说|讨论)?的?(?:那[个款套]|这[个款套])?"
    r"(?:项目|想法|方案)?(?:开始)?(?:做|动手|实现|开发)|就做刚才那个|(?:现在|可以|那就)?开始(?:做|开发|实施|动手))(?:吧|就行)?"
)
ACKNOWLEDGEMENT = re.compile(r"我?(?:确认|同意|可以|好|好的|就这样|继续)(?:开始|执行|实施|开发|动手|做)?(?:吧)?")
RECORD_ONLY = re.compile(r"(?:只(?:是)?|先)记(?:录|下|一下)|记一下就好|不用处理|不用排查|只做记录|just (?:log|record)", re.I)
RESEARCH = re.compile(r"^(?:然后|随后|之后|你|请|帮我|需要|要|先|做|一下|和|与|并|再|进行)*(?:调研|调查|评估|研究|考察|分析可行性)|^(?:first )?(?:research|evaluate|assess)\b", re.I)
IMPLEMENT = re.compile(r"^(?:再|之后|然后|接着|随后|最后|后|才|现在|直接|开始)+(?:正式|着手|帮我|去|把|进行)*(?:动手|落地|做|写|搞|搭|开发|动工|开工|实现|实施|编写|改|修)|^(?:请|帮我|给我)(?:实现|开发|做出来|动手)(?:吧)?$|^then (?:build|implement|develop|create)\b", re.I)
HOLD = re.compile(
    r"(?:等|待|经|需)(?:我|我方|用户)(?:确认|同意|拍板|批准|点头)(?:后|了|才|再|$)"
    r"|(?:先问我|先征求我(?:的)?意见)(?:后|再|才|$)"
    r"|(?:我|我方|用户)(?:确认|同意|拍板|批准|点头)(?:后|了)?(?:再|才)"
    r"|(?:别|不要|暂不|先不|不用)(?:开始|急着|直接)?(?:动手|动工|写代码|(?:开发|实施|实现|做)(?:了|吧)?$)"
    r"|(?:之后|再|再来)决定(?:是否|要不要|做不做)|(?:待|等).{1,18}(?:再|才)决定"
    r"|(?:只|仅)(?:做|作|看|出|给|用于)?(?:调研|评估|讨论|分析|方案)|wait for (?:my )?(?:approval|confirmation)|research only", re.I,
)
_STUDY = re.compile(r"(?:先|能不能)(?:帮我)?(?:看|调研|评估|分析)|可行|是否值得|值不值得|能不能做|能否做|有没有可能|有什么建议|(?:怎么|如何)(?:做|实现|开发)|可以吗|先给.{0,4}方案|^先?(?:调研|调查|评估|分析|研究)|\b(?:feasible|possible|should we|could we|can we|evaluate|research)\b", re.I)
_WANT = re.compile(r"^(?:我|我们|最近|一直|就|很|真|还)*(?:想|打算|希望|准备|要是|如果|有没有|许.{0,3}愿|能不能|能否|需要|要不要)|\bi (?:wish|want|need|would like)\b|i'd like", re.I)
_DETAIL = re.compile(
    r"^(?:它|能|可以|让|用来|用于|希望|支持|实现|主要|用户|输入|一键|把|上传|在|按|每天|每周|自动|打开|选择|扫描|拍照|记录|"
    r"看到|展示|统计|导入|导出|还能|只要|只做|需要?|允许|提供|添加|生成|整理|显示|要能|为)|^.{1,12}(?:能|可以|后|时).+"
)
_AUDIENCE = re.compile(r"^(?:面向|方便|供|给|用户是|使用者|适合|专门给|主要给|服务于|目标用户|给谁用)")
_FIRST = re.compile(r"^(?:第一版|初版|首版|首期|一期|第一期|v1\b|mvp\b|先只做|只做|先做|先实现)", re.I)
_SKIPPED = {Kind.LATER, Kind.CONSTRAINT, Kind.CONDITION, Kind.HYPOTHESIS, Kind.EXPLORATION, Kind.PREFERENCE}


def project_match(text: str) -> re.Match | None:
    request = _REQUEST.match(text)
    if not request:
        return _ENGLISH.match(text)
    if request["verb"] == "有" and not _WANT.search(text):
        return None
    obj = request["object"]
    if re.search(r"^(?:关于|如何|一篇|一份|一下|现有|当前|这个|已有|原有)|(?:教程|文章|文案|演讲稿|报告|计划书|说明书)$", obj):
        return None
    match = _PROJECT.match(obj)
    if match and match["product"] == "项目" and re.search(r"(?:做|写|开发|建|搭|弄|搞)$", match["subject"]):
        return None
    return match


def _has_goal(match: re.Match) -> bool:
    suffix = match.string[match.end():].strip()
    return (not _GENERIC.fullmatch(match["subject"]) or match["product"] == "账本" or
            bool(re.match(r"(?:能|可(?!行)|让|给|用来|帮助?|把|来|用于|自动|主要|支持|记录|每天|to |for |that |which ).+", suffix, re.I)))


LATER = (
    r"(?:以后|后面|后续|回头|明年|明天|日后|将来|改天|有空|晚点|下[个一]?(?:月|周|年|版本?|阶段|期))(?:再|才|考虑|可以|做)"
    r"|(?:先|暂时)?(?:搁着|放一边|搁置|缓一缓|停一下|暂缓|暂停|放一放)"
    r"|(?<=.)(?:先|暂时|暂)不(?:做|开发|实现)$|later\b|next (?:version|release)|backlog"
)
_DEFER = re.compile(LATER, re.I)
_APPROVAL = r"(?:确认|同意|批准|审批|审核|拍板|签字|签批|授权|定了|点头|回复|答复|反馈|表态|说可以|允许)"
_ACTOR = r"(?:我们?|我方|用户|客户|老板|负责人|团队|人工|对方|领导)"
_WAIT = re.compile(
    r"(?:请|先)?(?:等(?:待|到)?|待)(?:我|老板|负责人|团队|人工|领导)"
    rf"|(?:等(?:待|到)?|待|经|需|如果|只有)[^，,。！？!?；;\n]{{0,18}}?{_APPROVAL}"
    rf"|{_ACTOR}(?:这边|那边|本人)?{_APPROVAL}"
    rf"|{_APPROVAL}[^，,。！？!?；;\n]{{0,12}}?(?:再|才)"
    rf"|(?:先)?(?:问(?:问|下|一下)?{_ACTOR}|征求|征询|请示)"
    r"|(?:先)?(?:让我|给我).{0,10}(?:过目|看看方案|看方案|审核|看一下方案)"
    r"|先等(?:一等|一下|等)?|等待(?:$|审批|许可|指示)|待定"
)
_DECISION = re.compile(
    rf"(?:再|来|后|才)决定|(?:我|我们)?(?:还|尚)?(?:没(?:有)?|未)(?:想好|确定|决定|{_APPROVAL})"
    r"|(?:我)?没说.{0,10}做|(?:预算|资金|资源|时间).{0,8}(?:够|到位|允许)"
    r"|(?:先别|暂时别|先不|不要)(?:动手|写代码|开工|开始)|(?:等|待).{1,18}再说"
)
_GENERIC_TOPIC = r"(?:(?:本|该|这|那|整个|这个|那个|全部|所有|核心|主要|首版|第一版|新|的){0,4}(?:功能|模块|项目|工具|应用|系统|需求|开发|工作|事|产品))"
_FEATURE = re.compile(
    r"(?:功能|模块|按钮|页面|接口|入口|组件|选项|提醒|通知|导出|导入|分享|同步|统计|支付|付款|收款|登录|注册|"
    r"搜索|上云|邮件|打印|报表|换班|筛选|排序|备份|推送|上传|下载|订阅|评论|权限)$"
)
_DATA_ACTION = r"(?:处理|编辑|修改|检查|转换|导入|导出|上传|下载|识别|归档|打印|同步|备份|分享|生成|合并|整理|筛选)"
_PRODUCT_OPERATION = re.compile(
    rf"(?:批量|一键|多文件|自动){_DATA_ACTION}"
    rf"|(?:批量|自动|一键)?{_DATA_ACTION}(?:日程|记录|数据|文件|文本|文案|图片|账单|报表|表格|订单|任务|名单|清单)"
)
_AFTER_APPROVAL = re.compile(r"(?:再|才|后|就)(?:可以|能|去|开始)?(?:接入|加入|添加|开发|做|上线|加|实现|启用|支持)(.+)$")
_ASSESSMENT = (r"(?:先|如果|若)?(?:(?:确认|评估)?(?:方案)?(?:可行|没问题)|(?:评估|调研|分析|研究|看)(?:完|后|通过)"
    r"(?:方案|结果|报告)?)(?:的话)?(?:就|再|才)(?:可以)?(?:开始|做|开发|动手|实施)")
_FEASIBLE = re.compile(rf"^{_ASSESSMENT}(?:开发|实施|做|动手|吧)?$")
PROJECT_TRANSITION = rf"(?:{_GENERIC_TOPIC})?(?:{_WAIT.pattern}|{_DECISION.pattern}|{LATER}|{_ASSESSMENT})"
_HISTORY_LIMIT = re.compile(r"^(?:(?:第一版|首版|首期|本轮|这次|先|暂时|也|请))*(?:不|别|禁止|避免|无须|无需|保留|沿用|不能)")
_HISTORY_INTRO = re.compile(
    r"^\s*请?(?:用\s*IntentOS\s*)?先?评估(?:一下)?(?:下面|以下|这个)的?(?:想法|需求)\s*[，,。:：；;\n]\s*", re.I,
)


def _named_feature(text: str) -> bool:
    if re.fullmatch(_GENERIC_TOPIC, text) or RESEARCH.match(text):
        return False
    return bool(_FEATURE.search(text) or _PRODUCT_OPERATION.fullmatch(text))


def _control(quote: str) -> tuple[Kind, bool] | None:
    """A named feature outside the timing phrase limits its scope to that feature."""
    if _FEASIBLE.match(quote):
        return Kind.CONDITION, False
    for pattern, kind in ((_WAIT, Kind.CONDITION), (_DEFER, Kind.LATER), (_DECISION, Kind.CONDITION)):
        match = pattern.search(quote)
        if not match:
            continue
        before = quote[:match.start()].strip()
        # An approval object belongs to the decision. Only a separate feature
        # topic or the object of a subsequent implementation verb narrows scope.
        action = _AFTER_APPROVAL.search(quote[match.start():])
        if _named_feature(before) or (action and _named_feature(action[1].strip())):
            return Kind.LATER, False
        return kind, True
    return None


def project_controls(items: list[Item], *, continuing: bool = False) -> None:
    """Apply decisions before the capability pass, including answers to a prior request."""
    waiting = False
    for item in items:
        if item.question_impact == "authorization" or project_match(item.quote):
            continue
        control = _control(item.quote)
        if control:
            kind, blocked = control
            if item.kind != Kind.READ_ONLY or not blocked:
                item.kind = kind
            if blocked:
                item.project_role = "hold"
                waiting = True
            item.question = None
        elif waiting and re.match(r"^(?:之后|然后|后|再|才能?|就|方可)", item.quote):
            item.kind, item.project_role, item.question = Kind.CONDITION, "hold", None
        elif continuing and RESEARCH.match(item.quote):
            if not any(IMPLEMENT.match(i.quote) or _FEASIBLE.match(i.quote) for i in items):
                item.kind, item.project_role = Kind.ANALYSIS, "hold"


_CHOOSE_PROJECT = "你想先做哪个项目？"
_CHOOSE_SCOPE = "这次想先实现哪些功能？"


def _history(source: str) -> tuple[str, dict[str, list[str]]] | str:
    """Return a resumable goal with its boundaries, or the missing decision."""
    body = _HISTORY_INTRO.sub("", source)
    parts = [part.strip() for part in re.split(r"[，,。！？!?；;\n]", body) if part.strip()]
    if not parts or not (match := project_match(parts[0])):
        return _CHOOSE_PROJECT
    if (re.search(r"还是|或者|两个方案|二选一", source)
            or any(project_match(part) for part in parts[1:])):
        return _CHOOSE_PROJECT
    if RECORD_ONLY.search(source) or re.search(HIGH_BLAST_RADIUS, source, re.I):
        return _CHOOSE_SCOPE
    details = {}
    for part in parts[1:]:
        control = _control(part)
        if control:
            kind, blocked = control
            if blocked:
                # The current speaker cannot confirm on behalf of a third party.
                if _WAIT.search(part):
                    actors = re.findall(_ACTOR, part)
                    if actors == ["我"] and re.search(rf"我(?:这边|本人)?{_APPROVAL}", part):
                        continue
                    if len(actors) > 1 or re.search(r"一起|共同|我[和与跟]", part):
                        return "需要共同确认的各方给出了什么答复？"
                    if actors and actors[0] != "我":
                        return f"{actors[0]}对开工的答复是什么？"
                    return "此前约定的确认结果是什么？"
                return "之前约定先暂停，现在打算从哪一步开始？"
            field = "deferred" if kind == Kind.LATER else "constraints"
        elif HOLD.search(part) or re.search(r"(?:别|不)(?:(?:动|写|改)(?:代码|文件)|开发$)", part):
            if re.search(r"调研|评估|分析", part):
                return "之前约定先做调研和评估，这次想先实现哪些功能？"
            return _CHOOSE_SCOPE
        elif _HISTORY_LIMIT.match(part):
            field = "constraints"
        elif role := _detail_role(part):
            field = _FIELDS[role]
        else:
            continue
        details.setdefault(field, []).append(part)
    if not (_has_goal(match) or "capabilities" in details or "first_release" in details):
        return "第一版要帮谁完成哪件事？"
    return parts[0], details


def _resolve_reference(item: Item, context: Sequence[str]) -> None:
    candidates = [(index, source) for index, source in enumerate(context, 1)
                  if project_match(_HISTORY_INTRO.sub("", source))]
    item.kind, item.question = Kind.UNKNOWN, _CHOOSE_PROJECT
    if len(candidates) == 1:
        index, source = candidates[0]
        history = _history(source)
        if isinstance(history, str):
            item.question = history
        else:
            item.context_refs = [f"C{index}"]
            item.project_role = "goal"
            item.kind, item.question = Kind.ACTION, None


_FIELDS = {"capability": "capabilities", "audience": "audience", "first_release": "first_release"}


def _detail_role(quote: str) -> ProjectRole | None:
    if _FIRST.match(quote):
        return "first_release"
    if _AUDIENCE.match(quote):
        return "audience"
    if _DETAIL.search(quote):
        return "capability"
    return None


def classify_projects(items: list[Item], context: Sequence[str], generic_question: str) -> None:
    """Resolve scope once from the full utterance. Product features are not agent commands."""
    if any(project_match(i.quote) or FOLLOWUP.fullmatch(i.quote) for i in items):
        project_controls(items)
    active = [i for i in items if i.kind not in _SKIPPED and i.question_impact == "deliverable"]
    heads, details, studies = {}, {}, set()
    for i in active:
        if FOLLOWUP.fullmatch(i.quote) and (len(active) == 1 or all(
                other.id == i.id or ACKNOWLEDGEMENT.fullmatch(other.quote) for other in active)):
            _resolve_reference(i, context)
            for other in active:
                if other.id != i.id:
                    other.kind = Kind.FEEDBACK
        elif match := project_match(i.quote):
            heads[i.id] = _has_goal(match)
        elif re.match(rf"^(?:我)?(?:要是能.{{2,60}}就好|希望(?:有个)?(?:{_PRODUCT})能.+)", i.quote):
            heads[i.id] = True
        elif _STUDY.search(i.quote) and i.kind not in {Kind.READ_ONLY, Kind.ANALYSIS}:
            studies.add(i.id)
        elif i.kind not in {Kind.READ_ONLY, Kind.ANALYSIS} and not IMPLEMENT.match(i.quote):
            if role := _detail_role(i.quote):
                details[i.id] = role
    if not heads and any(_STUDY.search(i.quote) or
                         i.id in details and re.search(r"(?:后|时|就能|就可以).+", i.quote) for i in active):
        # An input/output example can identify an unnamed product, e.g. “做个清单，勾选后归档”.
        for i in active:
            if i.id not in details and re.fullmatch(rf"{_PREFIX}(?:做|开发|搭|搞|弄){_CLASSIFIER}[\w-]{{2,20}}", i.quote):
                heads[i.id] = True
    if not heads:
        return

    record = any(RECORD_ONLY.search(i.quote) for i in items)
    hold = any(i.kind == Kind.READ_ONLY or i.project_role == "hold" for i in items)
    implement = (any(IMPLEMENT.match(i.quote) and i.kind in {Kind.ACTION, Kind.GOAL} for i in active)
                 or any(_FEASIBLE.match(i.quote) for i in items))
    study = any(_STUDY.search(i.quote) for i in active)
    preface = any(re.match(r"^(?:我)?(?:许.{0,3}愿|有个想法|只是个想法)", i.quote) for i in active)
    for item in active:
        if record and (item.id in heads or item.id in details or RECORD_ONLY.search(item.quote)):
            item.kind, item.question = Kind.LATER, None
        elif item.id in studies and item.id not in heads:
            item.kind, item.question = Kind.ANALYSIS, None
        elif item.id not in heads and item.kind == Kind.ACTION and IMPLEMENT.match(item.quote):
            item.project_role = "implementation"
        elif item.id in details:
            item.kind, item.question = Kind.CAPABILITY, None
            item.project_role = details[item.id]
        elif item.id in heads:
            wish = _WANT.search(item.quote) and not re.match(r"^(?:我)?(?:想|希望)(?:让你|请你|帮我|给我)", item.quote)
            item.project_role = "goal"
            if item.kind != Kind.READ_ONLY:
                item.kind = Kind.ANALYSIS if hold or (not implement and (study or wish or preface)) else Kind.ACTION
            if item.question == generic_question and (heads[item.id] or details or study and not implement or hold):
                item.question = None


def apply_project_role(item: Item, role: ProjectRole) -> None:
    """Host readings can surface an implicit wish but cannot supply an imperative."""
    if item.kind in _SKIPPED or item.kind == Kind.READ_ONLY or item.question_impact != "deliverable":
        return
    item.project_role = role
    if role != "goal":
        item.kind = Kind.CAPABILITY
    elif item.kind != Kind.ACTION or _WANT.search(item.quote):
        item.kind = Kind.ANALYSIS


def order_research(items: list[Item]) -> bool:
    discovery = [i for i in items if i.kind == Kind.ANALYSIS and RESEARCH.search(i.quote)]
    actions = [i for i in items if i.kind == Kind.ACTION]
    if not discovery or not any(IMPLEMENT.match(i.quote) for i in actions):
        return False
    for item in items:
        item.step_number = None
    for n, item in enumerate([*discovery, *actions], 1):
        item.step_number = n
    return True


def project_brief(intent: Envelope) -> dict | None:
    items = intent.active_items
    goals = {i.id for i in items if i.project_role == "goal" and i.kind not in _SKIPPED}
    if not goals or intent.mode in {"clarify", "record"}:
        return None
    ids, quotes, details = [], [], {}
    for item in items:
        if item.id in goals:
            if FOLLOWUP.fullmatch(item.quote) and item.context_refs:
                ref = item.context_refs[0]
                previous = _history(intent.context[int(ref[1:]) - 1]) if ref.startswith("C") else None
                if isinstance(previous, tuple):
                    goal, inherited = previous
                    quotes.append(goal)
                    for key, values in inherited.items():
                        details.setdefault(key, []).extend(values)
            else:
                quotes.append(item.quote)
        elif item.kind in BOUNDARY_KINDS:
            details.setdefault("constraints", []).append(item.quote)
        elif item.kind == Kind.LATER:
            details.setdefault("deferred", []).append(item.quote)
        elif item.project_role in _FIELDS:
            details.setdefault(_FIELDS[item.project_role], []).append(item.quote)
        elif item.kind == Kind.CAPABILITY:
            details.setdefault("capabilities", []).append(item.quote)
        elif item.project_role != "implementation" and not (item.kind == Kind.ANALYSIS and RESEARCH.match(item.quote)):
            continue
        ids.append(item.id)
    return {"goal": "，".join(quotes), "source_ids": ids,
            "implementation_requested": intent.mode == "task" and
            any(i.kind == Kind.ACTION and i.id in goals and i.id in intent.request_ids for i in items), **details}

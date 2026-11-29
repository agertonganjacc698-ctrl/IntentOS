import re
from collections.abc import Iterator

from .domain import Analysis, Engine, IntentError, Item, Kind
from .model import material, request_readings


# Offsets always index the user's original string, including across a conditional.
SEPARATOR = re.compile(
    r"[，,。！？!?；;\n]+|\.(?=\s|$)|"
    r"(?:(?<=一下)|(?<=方案)|(?<=看看)|(?<=原因)|(?<=现状)|(?<=怎么弄)|(?<=就行))"
    r"(?=(?:但(?:是)?|不过)?(?:别动|别改|不要再|只分析|以后再|顺便问))"
)
CONDITIONAL = r"^(?:如果|假如|只有|只要|除非|若|当.+时|if\b|unless\b|when\b)"
READ_ONLY = (
    r"(?:别|不要|不用|禁止|无需|不许|不能|先不|暂不|不)(?:直接|实际|去|再)?"
    r"(?:动|改动?|修改|更改|写|编辑|碰)(?:任何|我的|现有|源码|项目的|项目)?(?:代码|文件|源码)"
    r"|(?:只|仅)(?:做|要|需要|给|提)?(?:看(?:看)?|阅读|通读|分析|评估|调研|审查|出方案|方案|建议|讨论)"
    r"|read.only|(?:do not|don't|no|without) (?:edit|modify|change|touch|writ)"
)
NEGATIVE = r"^(?:(?:但(?:是)?|不过|这次|本轮|请|先|也|尽量|务必|一定|暂时|暂且|千万|再))*\s*(?:别|不要|不用|不可|禁止|避免|不能|不得|不加|不删|不改|不发布|无需|no\b|avoid\b|do not\b|don't\b)"
EXPLORE = r"要不要|是否(?:值得|考虑|要|加|做|需要)|能否考虑|考虑一下|考虑是否|可不可以考虑|what if|should we|maybe (?:we|add)|whether to"
LATER = r"(?:以后|后面|回头|下[个一]?(?:版本?|期|阶段)|将来|后续|改天|有空)(?:再|考虑|可以|做)|先搁置|暂缓|later\b|next (?:version|release)|backlog"
GUESS = r"^(?:我(?:猜|怀疑|估计|觉得可能)|可能是|大概是|是不是|会不会是|也许是|i (?:guess|suspect)|maybe .+ is)"
PREFERENCE = r"最好|尽量|我比较喜欢|我倾向|优先考虑|prefer\b|ideally"
ANALYZE = r"分析|看看|看下|看一下|检查|对比|比较|评估|解释|调研|调查|查一下|给.{0,6}方案|给.{0,6}建议|梳理|review\b|inspect\b|analy[sz]e\b|compare\b|explain\b"
ANALYSIS_REQUEST = r"^(?:(?:(?:你|请|帮我|先|你先|请先)\s*)*(?:检查|看看|阅读|通读|读一下|评估|解释|调查|比较|分析)|(?:please\s+)?(?:read|review)\b)"
LEADING_LINK = re.compile(r"^(?:\[[^\]\n]+\]\([^\s)]+\)\s*)+")
SIMPLE_READ = re.compile(
    r"(?:(?:请|帮我|麻烦|先)\s*)*(?:阅读|通读|读一下)\s*(?:这[个份篇本]?|该|上述|附件中?的?|所附的?)"
    r"[\w《》· -]{0,32}(?:规划|计划|报告|文档|说明|方案|材料|记录|摘要|文章|附件)"
    r"|(?:please\s+)?read\s+(?:this|the attached|the above)\s+[\w -]{0,32}"
    r"(?:plan|report|document|proposal|article|brief)", re.I)
SEQUENCE = r"^(?:然后|之后|接着|随后|最后|下一步|再(?:把|将|去|做|写|发|提|整|核|汇)|then\b|next\b|finally\b)"
OPERATION = r"^(?:(?:先|然后|再|接着|随后|最后|请|去|给我)\s*)*(?:(?:把|将).{1,32})?(?:提取|提炼|下载|克隆|汇总|归档|排版|核对|打包|整理|起草|编写|提交|发布)"
ACTION = r"修好|修复|修改|编辑|重构|改写|起草|撰写|实现|执行|写(?:出|入|一份|一段|个|代码)|做一个|搭建|开发|更新|导出|生成|整理成|翻译|改(?:成|为|一下|回去)|加(?:入|上)|添加|创建|删除|帮我.{0,8}(?:改|做|写|修)|\b(?:fix|build|write|create|update|export|translate|summari[sz]e|implement|add)\b"
AUTO = r"全自动|完全自动|fully automatic"
BOUNDED_SCOPE = r"(?:仅|只)(?:限于|自动|生成|发送|覆盖|读取|分析)|(?:发布|执行|上线)前.{0,6}确认|(?:人工|手动)确认|only (?:draft|generate|read)|manual approval"
SPEED = r"快(?:一点儿?|一些|点儿?)?(?:吧|可以吗)?$"
REFERENT = r"(?:那个|上次的|之前那个|照旧|原来那个|that one|the previous one)"
BROAD_BUILD = (
    r"(?:(?:我)?(?:要|想|打算|准备|需要|希望)|帮我|给我|请)?\s*"
    r"(?:做|写|搭|搭建|开发|建|创建|生成|弄|搞)(?:一个|一套|个|款)?\s*"
    r"(?:[\u4e00-\u9fffA-Za-z0-9]{0,8}?)?"
    r"(?:app|应用|前端|后端|网站|网页|官网|系统|平台|小程序|软件|产品|web\s*应用|web\s*项目)"
    r"|\b(?:build|create|make|develop)\s+(?:me\s+)?(?:an?\s+)?(?:\w+\s+)?(?:app|frontend|backend|website|web\s*app|application|platform)\b"
)
CONCRETE_DELIVERY = (
    r"\b(?:react|vue|next\.?js|nuxt|svelte|angular|vite|typescript|tailwind|flutter|react\s*native"
    r"|swiftui?|kotlin|electron|tauri|fastapi|django|flask|express|nest\.?js|uni-?app|html|spa|ssr|cli|mcp)\b"
    r"|单文件|演示原型|正式工程|工程结构|脚手架|现有项目|当前项目|这个仓库|现有代码"
    r"|(?:浏览器|网页端|移动端|手机端|桌面端|iOS|Android|微信小程序).{0,16}(?:登录|注册|搜索|列表|首页|看板|接口|数据库|数据)"
)
WISHFUL_QUALITY = (
    r"(?:弄|改|做|调|设计|优化|美化|润色|提升|升级)(?:得|的)?(?:更|再)?(?:高级|好看|美观|精致|大气|现代|专业|清爽|舒服|顺手|优雅|酷炫|洋气|像样)(?:一点儿?|一些|点儿?|些)?"
    r"|(?:整体|全面|顺便|帮我|请)?(?:优化|美化|润色|升级|重做)(?:一下|下)(?:这个|当前|整个)?(?:体验|视觉|界面|页面|前端|样式|风格|效果)?$"
    r"|\b(?:make\s+(?:it|this(?:\s+\w+)?|the\s+\w+)\s+(?:look\s+)?(?:better|cleaner|nicer|more\s+modern|more\s+polished)|polish\s+(?:this|the)\s+(?:ui|page|design|frontend))\b"
)
CONCRETE_EDIT_SIGNAL = (
    r"按钮|输入框|标题|字号|高度|宽度|间距|边距|颜色|对齐|排序|分组|分页|搜索框|限流|鉴权|接口|字段|报错|崩溃|异常|弹窗|下拉|菜单|列表|图标|气泡|右侧|左侧|顶部|底部|\d+\s*(?:px|%|ms|s|秒|行|个)"
    r"|按照|照着|参照|参考|类似|风格如下|样例|示例"
)
BROAD_BUILD_QUESTION = (
    "你是想先看一个快速演示原型，还是要做成可长期迭代的正式工程？"
    "主要在什么端用（浏览器 / 手机 / 小程序），第一步最想先跑通哪个核心功能？"
)
WISHFUL_EDIT_QUESTION = (
    "你最想改善哪一块（比如排版布局、配色字体、信息层次还是操作步骤），"
    "或者有没有想参考的页面风格？"
)


def is_broad_build(text: str, sources: list[str] | tuple[str, ...] = ()) -> bool:
    if not matches(BROAD_BUILD, text):
        return False
    if matches(READ_ONLY, text) or matches(ANALYSIS_REQUEST, text) or matches(EXPLORE, text):
        return False
    if matches(CONCRETE_DELIVERY, text) or any(matches(CONCRETE_DELIVERY, src) for src in sources):
        return False
    return True


def is_wishful_edit(text: str, sources: list[str] | tuple[str, ...] = ()) -> bool:
    if not matches(WISHFUL_QUALITY, text):
        return False
    if matches(READ_ONLY, text) or matches(ANALYSIS_REQUEST, text) or matches(EXPLORE, text):
        return False
    if matches(CONCRETE_EDIT_SIGNAL, text):
        return False
    if any(matches(r"参考|样例|示例|风格要求|设计规范|配色|排版", src) for src in sources):
        return False
    return True


def matches(pattern: str, text: str) -> bool:
    return re.search(pattern, text, flags=re.IGNORECASE) is not None


UNRESOLVED_FEEDBACK = re.compile(r"还是没|依然没|仍(?:然)?(?:没|未)|还没|没有|没生效|未生效|没变|still (?:not|doesn't|isn't)", re.I)
UNSPECIFIED_DELIVERY = "这次希望处理哪个问题，交付什么结果？"


def simple_context_read(text: str, context: list[str]) -> bool:
    if not context or any(not c.strip() for c in context):
        return False
    # Only bypass semantic reference resolution for supplied document material.
    # A preference or an earlier mention of the document is insufficient.
    document_header = (r"原文节选|(?:报告|文档|材料|方案|规划|文章|说明)(?:摘录|节选|内容|正文|摘要|[：:])"
                       r"|(?:excerpt|document text|report summary|attachment)\s*[:\n]|(?m:^#{1,4}\s+\S)")
    if not any(matches(document_header, source[:300]) for source in context):
        return False
    body = LEADING_LINK.sub("", text.strip()).rstrip("。.!！ \t")
    extra = r"然后|之后|并|再|顺便|如果|不要|别|仅|只|是否|怎么|以及|之前|写|改|做|提交|生成|给出|给我|\band\b|\bthen\b|\bonly\b"
    return not matches(extra, body) and SIMPLE_READ.fullmatch(body) is not None


def spans(text: str) -> Iterator[tuple[int, int]]:
    start = 0
    pieces = []
    for separator in SEPARATOR.finditer(text):
        if start < separator.start():
            pieces.append((start, separator.start()))
        start = separator.end()
    pieces.append((start, len(text)))
    cleaned = []
    trim = " \t\r\n“”「」‘’\""
    for left, right in pieces:
        part = text[left:right]
        if part.strip(trim):
            first = left + len(part) - len(part.lstrip(trim))
            last = left + len(part.rstrip(trim))
            cleaned.append((first, last))
    index = 0
    while index < len(cleaned):
        left, right = cleaned[index]
        head = text[left:right]
        if index + 1 < len(cleaned) and matches(CONDITIONAL, head) and not matches(r".+(?:就|才|那么|则)|\bthen\b", head):
            next_left, next_right = cleaned[index + 1]
            if matches(r"^[\s,，]+$", text[right:next_left]):
                right = next_right
                index += 1
                if index + 1 < len(cleaned):
                    alt_left, alt_right = cleaned[index + 1]
                    if matches(r"^(?:否则|不然|else\b|otherwise\b)", text[alt_left:alt_right]):
                        right = alt_right
                        index += 1
        yield left, right
        index += 1


def baseline(quote: str, context: list[str]) -> tuple[Kind, str | None]:
    quote = LEADING_LINK.sub("", quote)
    if matches(CONDITIONAL, quote):
        return Kind.CONDITION, None
    # Modality scopes over the suggested action inside it.
    if matches(GUESS, quote):
        return Kind.HYPOTHESIS, None
    if matches(NEGATIVE, quote):
        return (Kind.READ_ONLY if matches(READ_ONLY, quote) else Kind.CONSTRAINT), None
    if matches(r"^(?:(?:这次|本轮|先|请))*[只仅]", quote) and matches(READ_ONLY, quote):
        return Kind.READ_ONLY, None
    if matches(LATER, quote):
        return Kind.LATER, None
    if matches(ANALYSIS_REQUEST, quote) and not matches(r"(?:并|然后|再|后)(?:把.+?)?(?:修|改|执行|实现|发布|写|生成|整理|提交)", quote):
        return Kind.ANALYSIS, None
    if matches(EXPLORE, quote):
        return Kind.EXPLORATION, None
    if matches(r"^(?:最好|我倾向|ideally\b|i prefer\b)", quote):
        return Kind.PREFERENCE, None
    if matches(READ_ONLY, quote):
        return Kind.READ_ONLY, None
    if matches(AUTO, quote) and not matches(BOUNDED_SCOPE, quote):
        return Kind.GOAL, "自动化到哪一步结束？请说明哪些动作可以自动做，哪些需要你决定。"
    if matches(SPEED, quote) and not matches(r"响应|加载|耗时|操作步骤|开发速度|秒|毫秒", quote):
        return Kind.GOAL, "你希望缩短响应时间、操作步骤，还是完成这项工作的时间？"
    if matches(REFERENT, quote) and not any(matches(r"指的是|当前对象|讨论对象|上一版是|上次用的", c) for c in context):
        return Kind.UNKNOWN, "这句话指向哪个对象或之前的哪个版本？"
    if is_broad_build(quote, context):
        return Kind.GOAL, BROAD_BUILD_QUESTION
    if is_wishful_edit(quote, context):
        return Kind.GOAL, WISHFUL_EDIT_QUESTION
    if matches(PREFERENCE, quote):
        return Kind.PREFERENCE, None
    if matches(r"必须|务必|一定要|至少|不能少于|\bmust\b|\brequired\b", quote):
        return Kind.REQUIREMENT, None
    if matches(r"^(?:请|你)?先(?:把|将|处理|解决|做好|显示|展示|搞定|修好)|\bfirst priority\b", quote):
        return Kind.PRIORITY, None
    if matches(r"我的(?:方案|办法)|建议(?:用|采用)|独立(?:的)?数据库|separate databases?", quote):
        return Kind.METHOD, None
    if matches(ACTION, quote) or matches(OPERATION, quote):
        return Kind.ACTION, None
    if matches(ANALYZE, quote):
        return Kind.ANALYSIS, None
    if matches(r"我(?:就)?想|目标是|希望|为了|要解决的是|我(?:刚才)?说的是|我的意思是|i want|\bgoal\b", quote):
        return Kind.GOAL, None
    if matches(r"太.{1,6}了|现在|目前|感觉|我觉得|当前|很乱|currently|feels\b", quote):
        return Kind.FEEDBACK, None
    return Kind.UNKNOWN, None


PROTECTED = {
    Kind.READ_ONLY, Kind.CONSTRAINT, Kind.EXPLORATION, Kind.LATER, Kind.HYPOTHESIS,
    Kind.CONDITION, Kind.PREFERENCE, Kind.ANALYSIS, Kind.PRIORITY, Kind.REQUIREMENT, Kind.METHOD,
}


def apply_readings(items: list[Item], draft: Analysis, sources: dict) -> None:
    by_id = {row.id: row for row in draft.readings}
    if len(draft.readings) != len(items) or by_id.keys() != {item.id for item in items}:
        raise IntentError("模型遗漏、重复或增加了原话片段")
    ordered = draft.requested_steps
    if len(set(ordered)) != len(ordered) or not set(ordered) <= by_id.keys():
        raise IntentError("模型返回了重复或无出处的步骤编号")
    for item in items:
        row = by_id[item.id]
        if row.quote != item.quote or any(ref not in sources for ref in row.context_refs):
            raise IntentError("模型返回了无法追溯的原话或上下文编号")
        protected = item.kind in PROTECTED
        if protected and item.kind != row.kind:
            continue
        # An imperative embedded in an acknowledged sequence is a requested
        # operation. Suggested techniques and tentative branches retain their roles.
        sequential_action = item.id in ordered and row.kind == Kind.METHOD and matches(OPERATION, item.quote)
        item.kind = Kind.ACTION if sequential_action else row.kind
        item.interpretation = None if protected else row.interpretation
        item.context_refs = row.context_refs
        item.evidence_check = (row.evidence_check or "").strip() or None
        question = (row.question or "").strip()
        if question:
            item.question = question
        elif row.context_refs:
            if item.question_impact != "scope" or any(matches(BOUNDED_SCOPE, sources[ref]) for ref in row.context_refs):
                item.question = None
    assign_steps(items, ordered)


STEP_KINDS = {Kind.ANALYSIS, Kind.ACTION, Kind.PRIORITY, Kind.GOAL, Kind.REQUIREMENT}


def assign_steps(items: list[Item], ordered: list[str]) -> None:
    by_id = {item.id: item for item in items}
    steps = [by_id[key] for key in ordered if by_id[key].kind in STEP_KINDS]
    if len(steps) < 2:
        return
    forward = any(matches(SEQUENCE, LEADING_LINK.sub("", item.quote)) for item in steps)
    relative = any(matches(r"之前|之后才|在.+前|before\b|only after\b", item.quote) for item in steps)
    if not (forward or relative):
        return
    if forward and not relative:
        steps.sort(key=lambda item: item.start)
    for position, item in enumerate(steps, 1):
        item.step_number = position


def segment_items(text: str, turn: int, context: list[str]) -> list[Item]:
    items = []
    for index, (start, end) in enumerate(spans(text), start=1):
        quote = text[start:end]
        kind, question = baseline(quote, context)
        items.append(Item(id=f"U{turn}.{index}", turn=turn, start=start, end=end,
                          quote=quote, kind=kind, question=question,
                          question_impact="scope" if matches(AUTO, quote) else "deliverable"))
    if not items:
        raise IntentError("请提供包含实际内容的原话")
    return items


def extract(text: str, turn: int, context: list[str], previous: list[Item], engine: Engine,
            reply_to: Item | None = None, analysis: Analysis | None = None, on_model_response=None) -> list[Item]:
    items = segment_items(text, turn, context)
    if engine in {"model", "host"}:
        payload = material(items, text, context, previous, reply_to)
        draft = analysis if analysis is not None else request_readings(payload, on_model_response)
        apply_readings(items, draft, payload["context"])
    elif any(matches(SEQUENCE, item.quote) for item in items):
        assign_steps(items, [item.id for item in items if item.kind in {Kind.ACTION, Kind.ANALYSIS, Kind.PRIORITY}])
    for item in items:
        if item.kind == Kind.READ_ONLY:
            if matches(r"(?:只|仅)(?:做|给|要)?(?:看|分析|评估|调研|审查|讨论|建议|方案)|analysis only", item.quote):
                item.boundary_scope = "analysis_only"
            elif matches(r"代码|源码|\bcode\b", item.quote):
                item.boundary_scope = "code"
            elif matches(r"文件|\bfiles?\b", item.quote):
                item.boundary_scope = "files"
            else:
                item.boundary_scope = "analysis_only"
    if reply_to:
        for item in items:
            if matches(r"^(?:不知道|我不知道|不清楚|没想好|还没想好|不确定|unsure|i don't know)$", item.quote):
                item.kind = Kind.UNKNOWN
                continue
            if item.kind == Kind.UNKNOWN and not item.question:
                item.kind = Kind.GOAL
            if reply_to.id not in item.context_refs:
                item.context_refs.append(reply_to.id)
    elif all(item.kind == Kind.UNKNOWN and not item.question for item in items):
        items[0].question = UNSPECIFIED_DELIVERY
    if not reply_to and all(i.kind in {Kind.METHOD, Kind.FEEDBACK} for i in [*previous, *items]):
        for item in items:
            if item.kind == Kind.METHOD and not item.question:
                item.question = "这个办法要解决什么问题？目标会影响方案比较。"
                break
    return items

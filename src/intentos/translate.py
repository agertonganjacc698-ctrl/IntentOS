import re
from collections.abc import Iterator, Sequence

from .domain import Analysis, Engine, IntentError, Item, Kind, Preference
from .model import material, request_readings
from .operations import ACTION, CONFIRM_EXECUTION, HIGH_BLAST_RADIUS, OPERATION, PREVIEW, protected_target
from .wishes import (
    ACKNOWLEDGEMENT, FOLLOWUP, HOLD, IMPLEMENT, LATER, PROJECT_TRANSITION, RESEARCH, apply_project_role, classify_projects, order_research,
    project_controls, project_match,
)


# Offsets always index the user's original string, including across a conditional.
SEPARATOR = re.compile(
    r"[，,。！？!?；;\n]+|\.(?=\s|$)|"
    r"、(?=(?:先|再|让|调研|评估|修复|实现|需要|禁止|不要|别|然后|并且|最后|等我))|"
    rf"(?P<project>(?=先(?:做|进行)?(?:调研|调查|评估|研究)|{PROJECT_TRANSITION}))|"
    r"(?P<link>然后|接着|随后|最后再|(?<=调研)(?:和|与|并)?(?=评估))|"
    r"(?<!以)(?P<phase>后?再|后)(?=调研|评估|帮我|开发|做|动手|开工|实施|实现|写|开始|改|修)|"
    r"(?P<risk>"
    rf"(?:并且?|之后|后|再|和|\b(?:then|and)\s+)(?=(?:(?:把|将).{{1,24}}?)?(?:{HIGH_BLAST_RADIUS})))|"
    r"(?:(?<=一下)|(?<=方案)|(?<=看看)|(?<=原因)|(?<=现状)|(?<=怎么弄)|(?<=就行))"
    r"(?=(?:但(?:是)?|不过)?(?:别动|别改|不要再|只分析|以后再|顺便问))", re.I
)
CONDITIONAL = r"^(?:如果|假如|只有|只要|除非|若|当.+时|(?:没问题|可行|合适|通过|可用)(?:的话)?(?:再|才|就)|if\b|unless\b|when\b)"
READ_ONLY = (
    r"(?:别|不要|不用|禁止|无需|不许|不能|先不|暂不|不)(?:直接|实际|去|再)?"
    r"(?:动|改动?|修改|更改|写入?|编辑|碰)(?:任何|我的|现有|源码|项目的|项目)?(?:代码|文件|源码)"
    r"|(?:只|仅)(?:做|要|需要|给|提)?(?:看(?:看)?|阅读|通读|分析|评估|调研|审查|出方案|方案|建议|讨论)"
    rf"|{HOLD.pattern}"
    r"|read.only|(?:do not|don't|no|without) (?:edit|modify|change|touch|writ)"
)
NEGATIVE = r"^(?:(?:但(?:是)?|不过|这次|本轮|请|先|也|尽量|务必|一定|暂时|暂且|千万|再|首版|第一版|首期|一期))*\s*(?:(?:我|我们)?不(?:想|希望|打算|准备|需要)|别|不要|不用|不可|禁止|避免|不能|不得|不做|不加|不删|不改|不发|不必|不登录|不联网|不上云|不收集|不接入|不收费|不保存|无需|no\b|avoid\b|do not\b|don't\b)"
EXPLORE = r"要不要|是否(?:值得|考虑|要|加|做|需要)|能否考虑|考虑一下|考虑是否|可不可以考虑|what if|should we|maybe (?:we|add)|whether to"
GUESS = r"^(?:我(?:猜|怀疑|估计|觉得可能)|可能是|大概是|是不是|会不会是|也许是|i (?:guess|suspect)|maybe .+ is)"
PREFERENCE = r"最好|尽量|我比较喜欢|我倾向|优先考虑|prefer\b|ideally"
ANALYZE = r"分析|看看|看下|看一下|检查|对比|比较|评估|解释|调研|调查|查一下|给.{0,6}方案|给.{0,6}建议|梳理|review\b|inspect\b|analy[sz]e\b|compare\b|explain\b"
ANALYSIS_REQUEST = (
    r"^(?:(?:(?:你|请|帮我|先|你先|请先)\s*)*(?:检查|核查|审查|审计|看看|阅读|通读|读一下|评估|解释|调查|比较|分析|为什么|为何)"
    r"|(?:please\s+)?(?:read|review|inspect|check|evaluate|why)\b)"
    r"|(?:哪些|那些|哪一[些项]|哪[里个些]|什么|是否|有没必要).{0,24}(?:值得|适合|应该|建议|有必要)"
    r"|值不值得|该不该|\b(?:what|which)\b.{0,48}\b(?:worth|should)\b"
)
LEADING_LINK = re.compile(r"^(?:\[[^\]\n]+\]\([^\s)]+\)\s*)+")
SIMPLE_READ = re.compile(
    r"(?:(?:请|帮我|麻烦|先)\s*)*(?:阅读|通读|读一下)\s*(?:这[个份篇本]?|该|上述|附件中?的?|所附的?)"
    r"[\w《》· -]{0,32}(?:规划|计划|报告|文档|说明|方案|材料|记录|摘要|文章|附件)"
    r"|(?:please\s+)?read\s+(?:this|the attached|the above)\s+[\w -]{0,32}"
    r"(?:plan|report|document|proposal|article|brief)", re.I)
SEQUENCE = r"^(?:然后|之后|接着|随后|最后|下一步|再(?:把|将|去|做|写|发|提|整|核|汇)|then\b|next\b|finally\b)"
AUTO = r"全自动|完全自动|fully automatic"
BOUNDED_SCOPE = r"(?:仅|只)(?:限于|自动|生成|发送|覆盖|读取|分析)|(?:发布|执行|上线)前.{0,6}确认|(?:人工|手动)确认|only (?:draft|generate|read)|manual approval"
SPEED = r"快(?:一点儿?|一些|点儿?)?(?:吧|可以吗)?$"
REFERENT = r"(?:那个|上次的|之前那个|照旧|原来那个|that one|the previous one)"
CLONE_WISH = (
    r"(?:(?:我)?(?:要|想|打算|准备|需要)|帮我|给我|请)?\s*(?:做|写|搭|开发|仿|仿写|复制|复刻)(?:一个|一套|个|款)?\s*"
    r"(?:类似|像|仿照|对标|参考)\s*[\u4e00-\u9fffA-Za-z0-9·_-]{2,16}(?:那样|一样)?的?(?:产品|应用|网站|系统|平台|软件|app|小程序|商城|工具)?"
    r"|\b(?:build|create|make)\s+(?:a\s+|an\s+)?(?:clone\s+of\s+\w+|\w+\s+clone|(?:app|site|product)\s+like\s+\w+)\b"
)
MVP_SCOPED = r"只包含|只做|仅包含|仅做|第一版不|首版不|不要.{1,12}(?:登录|支付|后台|评论)|MVP|非目标|不做"
SIDE_QUEST = (
    r"^(?:并(?:且)?|然后|再|也)?\s*(?:顺便|顺手|趁机|一并)\s*(?:把.+?)?"
    r"(?:优化|重构|整理|清理|美化|润色|改一下|调一下|升级|完善|重写|重做|修一下|处理一下)"
)
ERROR_FIX = (
    r"(?:报错|出错|崩溃|异常|闪退|卡死|白屏|\b500\b|\b404\b|\b403\b|TypeError|ReferenceError|SyntaxError|ValueError|KeyError|AttributeError|Exception|Traceback|Error:|ERR_|TS\d{4}|build\s+failed).{0,100}(?:修|解决|处理|搞定|排查|fix|resolve)"
    r"|(?:修|修复|修好|解决)(?:一下|下)?(?:这个|那个|上面的?|下面的?)?(?:报错|错误日志|异常|崩溃|故障|crash|failure)"
)
ANTI_FAKE_FIX_CHECK = (
    "先复现并定位根本原因，严禁使用空 try/catch 吞错、@ts-ignore/type:ignore 压制"
    "或硬编码特例敷衍；修复后必须提供实测验证结果。"
)
STACK_CHECK = (
    "动手前先核查当前仓库真实依赖与技术栈配置（如 package.json / pyproject.toml），"
    "严禁盲猜框架或数据库；如涉及外部密钥或鉴权，密钥只走环境变量不进前端，并补齐异常与加载兜底。"
)
DAY0_TECH_COMPARE_CHECK = (
    "核查现有依赖。有实质取舍时比较主流替代方案的成本与限制。"
    "涉及鉴权时，密钥留在服务端，验证加载和失败状态。"
)
MID_BUILD_PIVOT = (
    r"(?:换成|改用|切换(?:成|到|为)|迁移(?:到|至)|重写(?:成|为)|替换(?:成|为)|改成用)\s*"
    r"(?:[\u4e00-\u9fffA-Za-z0-9._+-]{0,20}(?:框架|数据库|引擎|技术栈|方案|类库|工具库|架构|前端|后端|服务)|"
    r"(?:react|vue|next\.?js|nuxt|svelte|angular|vite|astro|remix|tailwind|shadcn|prisma|drizzle|"
    r"supabase|firebase|postgres(?:ql)?|mysql|mongodb|sqlite|redis|fastapi|django|flask|express|nest\.?js|"
    r"golang|rust|python|typescript|clerk|auth0|stripe|langchain|langgraph|llamaindex|crewai|autogen|dify|n8n|docker|k8s)\b)"
    r"|(?:刚?(?:看到|学到|刷到|发现|听说)(?:一个|个|了)?[\u4e00-\u9fffA-Za-z0-9·_-]{0,12}(?:技术|框架|项目|工具|类库|方案|架构|插件|功能))"
    r".{0,24}(?:换|改|加|接|迁|重写|用上|集成|引入|替换)"
    r"|\b(?:switch|migrate|rewrite|convert|replace)\b.{1,32}\b(?:to|with|in)\s+"
    r"(?:react|vue|next\.?js|svelte|tailwind|supabase|firebase|postgres(?:ql)?|mongodb|fastapi|django|rust|go|typescript|clerk|prisma|drizzle|langchain|langgraph)\b"
)
CONFIRMED_PIVOT = r"已确认(?:切换|迁移|更换|改用)|旧方案确实(?:不行|卡死|跑不通)|按迁移计划|必须切换|非换不可"
UI_PRESERVE_CHECK = (
    "视觉调整不得破坏现有交互事件绑定、API 调用与状态流；"
    "交付前核对关键交互仍可正常工作。"
)
EXAMPLE_MARKER = r"(?:就)?比如|举个例子|例如|好比|譬如|像.{1,16}这种|\b(?:for\s+example|e\.g\.|such\s+as)\b"
EXAMPLE_OVERFIT_CHECK = (
    "原话中的“比如/例如”仅为具体举例，不是唯一适用范围；"
    "请提炼并处理背后的一类通用问题或原则，严禁把单个例子写死成全部规则。"
)
CLARITY_DESIGN_REQUEST = (
    r"(?:让|使)?(?:用户|小白|新人|大家|读者)?(?:更|更好|容易|一眼)?(?:看懂|理解|易懂|易读|好懂)"
    r"|(?:排版|文案|设计|界面|文档|说明|简介|图表|页面).{0,10}(?:更|再)?(?:清晰|清楚|易懂|好懂|简洁|直观|克制)"
    r"|\b(?:easier\s+to\s+understand|more\s+readable|clearer\s+(?:layout|ui|copy|docs))\b"
)
CONCISE_LAYOUT_CHECK = (
    "优先通过结构、层级与留白传递信息（Let the layout do the explaining），"
    "避免添加多余的次级标签、重复注释或解释性副文案；保持克制直接的语调，不要为了显得易懂而使用浮夸营销口吻。"
)
PROACTIVE_MILESTONE = (
    r"(?:发布|推送|开源)(?:到|至)?\s*github|公开仓库|发布开源|发(?:一个|布)?\s*release"
    r"|打包发布|正式交付|准备发版|准备上线|开放给(?:外部)?用户|对外发布"
    r"|部署(?:到)?(?:生产|线上)|发布(?:到)?(?:生产|线上)|存(?:储)?用户(?:数据|隐私|信息)|接入?(?:第三方|外部)\s*api|配置\s*api\s*key"
    r"|\b(?:publish\s+to\s+github|open.?source\s+release|deploy\s+to\s+prod|go\s+live|ready\s+to\s+ship|integrate\s+(?:payments?|billing|external\s+api))\b"
)
PROACTIVE_AUDIT_CHECK = (
    "本轮属于高后果里程碑。动手前先用宿主工具静默巡检当前项目，自主发现用户未提及但可能导致"
    "事故或无法上线的明显缺陷（隐私泄露、许可合规、硬编码 localhost 或前端密钥暴露、缺失服务端鉴权/数据库权限规则、"
    "假数据冒充真实链路或生产构建未过）；已达标项不打扰，只列出真实存在的 1–3 个高影响缺口，询问用户是否一并补齐后再推进。"
)
OPEN_CAPABILITY = (
    r"(?:(?:我)?(?:要|想|需要)|帮我|给我|请)?\s*"
    r"(?:加|加上|添加|增加|做|接入|接|实现|支持|搞|弄|配置|搭|完成|打通|集成|部署)(?:一个|一套|个|一下|下)?\s*"
    r"(?:[\u4e00-\u9fffA-Za-z0-9]{0,6}?)?"
    r"(?:登录|注册|鉴权|认证|权限|权限管理|支付|计费|订阅|通知|推送|消息队列|定时任务|全文搜索|搜索系统|导出|导入|文件上传|缓存|数据库|国际化|多语言|多租户|统计|监控|告警|埋点|部署|上线|持续集成|自动化测试|备份|数据同步|大模型|智能体|工作流)"
    r"|\b(?:add|integrate|implement|set\s+up|deploy)\s+(?:a\s+|an\s+)?(?:auth|authentication|login|rbac|permissions?|payments?|billing|subscriptions?|notifications?|search|export|import|caching|database|i18n|multi-?tenancy|monitoring|ci/cd|deployment|rag|workflow)\b"
)
WISHFUL_QUALITY = (
    r"(?:弄|改|做|调|设计|优化|美化|润色|提升|升级|重构|整理|清理)(?:得|的)?(?:更|再)?(?:高级|好看|美观|精致|大气|现代|专业|清爽|舒服|顺手|优雅|酷炫|洋气|像样|流畅|稳定|安全|智能|好用|简洁|清晰)(?:一点儿?|一些|点儿?|些)?"
    r"|(?:整体|全面|顺便|帮我|请)?(?:优化|美化|润色|升级|重构|整理|清理|重做|提升|改善|增强)(?:一下|下)?\s*(?:这个|当前|整个|现有)?(?:体验|视觉|界面|页面|前端|样式|风格|效果|性能|速度|安全|安全性|稳定性|代码|结构|架构|模块|项目|流程)?$"
    r"|\b(?:make\s+(?:it|this(?:\s+\w+)?|the\s+\w+)\s+(?:look\s+|feel\s+|run\s+)?(?:better|cleaner|nicer|faster|safer|smarter|more\s+modern|more\s+polished|more\s+secure)|(?:polish|optimize|refactor|improve|clean\s+up)\s+(?:this|the)\s+(?:ui|page|design|frontend|code|module|architecture|performance|security|app))\b"
)
VAGUE_PROBLEM = (
    r"^(?:请|帮我|给我|你)?\s*(?:修|修复|修好|改|解决|处理|调|看看并修好)(?:一下|下)?\s*"
    r"(?:这个|那个|当前|这里的?|这块的?)?(?:问题|bug|毛病|故障|异常|报错|这里|这块|它)(?:吧|呗)?$"
    r"|^(?:please\s+)?(?:fix|solve|handle)\s+(?:this|the)\s+(?:bug|issue|problem|error)$"
)
CONCRETE_DELIVERY = (
    r"\b(?:react|vue|next\.?js|nuxt|svelte|angular|vite|typescript|tailwind|flutter|react\s*native"
    r"|swiftui?|kotlin|electron|tauri|fastapi|django|flask|express|nest\.?js|uni-?app|html|spa|ssr|cli|mcp"
    r"|stripe|paypal|oauth2?|oidc|jwt|saml|postgres(?:ql)?|mysql|sqlite|mongodb|redis|kafka|rabbitmq"
    r"|docker|k8s|kubernetes|vercel|cloudflare|github\s*actions|aws|s3|csv|xlsx|excel|pdf|json|graphql|grpc)\b"
    r"|单文件|演示原型|正式工程|工程结构|脚手架|微信支付|支付宝|短信验证码|邮箱登录|单点登录|定时每"
    r"|(?:浏览器|网页端|移动端|手机端|桌面端|iOS|Android|微信小程序).{0,16}(?:登录|注册|搜索|列表|首页|看板|接口|数据库|数据)"
)
CONCRETE_LOCATOR = (
    r"(?:/[a-zA-Z0-9._-]+){2,}|\b[\w-]+\.(?:py|ts|tsx|js|jsx|go|rs|java|css|html|sql|ya?ml|json|md)\b|`[^`]+`"
    r"|\d+\s*(?:px|%|ms|s|秒|分钟|小时|次|行|个|MB|GB|req/min|qps)"
)
CONCRETE_EDIT_SIGNAL = (
    r"按钮|输入框|标题|字号|高度|宽度|间距|边距|颜色|对齐|排序|分组|分页|搜索框|限流|接口|字段|报错信息|弹窗|下拉|菜单|列表|图标|气泡|右侧|左侧|顶部|底部"
    r"|按照|照着|参照|参考|类似|风格如下|样例|示例|设计规范"
)

UNDERSPECIFIED_QUESTIONS = {
    "clone_wish": "第一版最想保留参考产品的哪项功能？",
    "greenfield_build": "第一版要帮谁完成哪件事？",
    "open_capability": "最先要支持哪种使用场景？",
    "mid_build_pivot": (
        "中途更换技术栈或临时引入新学到的方案，很容易牵动既有结构、留下兼容坑和死代码。"
        "当前方案是否真的卡死无法推进？建议先按现有技术栈跑通首版闭环，把这项新技术/灵感记入下一阶段清单；"
        "若确认现在必须切换，请先由我列出迁移代价、受影响模块和旧代码清理范围后再动工。"
    ),
    "wishful_quality": (
        "你最想解决哪一块的具体问题（比如排版风格、性能瓶颈、安全边界或代码结构），"
        "有没有参考样例，改动时有哪些不能破坏的范围？"
    ),
    "vague_problem": (
        "具体是哪一块出现了什么现象（比如报错信息、触发步骤或预期结果），"
        "我先定位原因再确认改动方案？"
    ),
}


def is_side_quest(text: str) -> bool:
    return matches(SIDE_QUEST, text.strip())


def is_error_fix(text: str) -> bool:
    if matches(READ_ONLY, text) or matches(ANALYSIS_REQUEST, text):
        return False
    return matches(ERROR_FIX, text)


def is_mid_build_pivot(text: str, sources: list[str] | tuple[str, ...] = ()) -> bool:
    if matches(READ_ONLY, text) or matches(ANALYSIS_REQUEST, text) or matches(EXPLORE, text):
        return False
    pool = (text, *sources)
    return matches(MID_BUILD_PIVOT, text) and not any(matches(CONFIRMED_PIVOT, src) for src in pool)


def underspecification(text: str, sources: Sequence[str] = (), utterance: str = "",
                       *, stack_defaults: Sequence[str] = ()) -> tuple[str, str] | None:
    if matches(READ_ONLY, text) or matches(ANALYSIS_REQUEST, text) or matches(EXPLORE, text):
        return None
    pool = (text, utterance, *sources) if utterance else (text, *sources)
    if matches(MID_BUILD_PIVOT, text) and not any(matches(CONFIRMED_PIVOT, src) for src in pool):
        return "mid_build_pivot", UNDERSPECIFIED_QUESTIONS["mid_build_pivot"]
    if matches(VAGUE_PROBLEM, text.strip()) and not sources and not (utterance and is_error_fix(utterance)):
        return "vague_problem", UNDERSPECIFIED_QUESTIONS["vague_problem"]
    if matches(CLONE_WISH, text) and not any(matches(MVP_SCOPED, src) for src in pool):
        return "clone_wish", UNDERSPECIFIED_QUESTIONS["clone_wish"]
    has_locator = any(matches(CONCRETE_LOCATOR, src) for src in (text, utterance) if src)
    has_delivery = any(matches(CONCRETE_DELIVERY, src) for src in pool)
    if (project_match(text) and not has_delivery and not has_locator
            and not any(matches(CONCRETE_DELIVERY, src) for src in stack_defaults)):
        if not any(matches(r"现有项目|当前仓库|这个仓库|现有代码", src) for src in pool):
            return "greenfield_build", UNDERSPECIFIED_QUESTIONS["greenfield_build"]
    if matches(OPEN_CAPABILITY, text) and not has_delivery and not has_locator:
        if not any(matches(r"方案|规则|协议|规范|接口|渠道|服务商|架构|流程如下", src) for src in pool):
            return "open_capability", UNDERSPECIFIED_QUESTIONS["open_capability"]
    if matches(WISHFUL_QUALITY, text) and not has_locator and not matches(CONCRETE_EDIT_SIGNAL, text):
        if not any(matches(r"参考|样例|示例|风格要求|设计规范|配色|排版|指标|瓶颈|重构目标", src) for src in sources):
            return "wishful_quality", UNDERSPECIFIED_QUESTIONS["wishful_quality"]
    return None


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
        if separator.lastgroup == "project" and not project_match(text[start:separator.start()].strip()):
            continue
        if separator.lastgroup == "phase":
            head = text[start:separator.start()].strip()
            if not RESEARCH.match(head) or HOLD.search(head):
                continue
        if start < separator.start():
            pieces.append((start, separator.start()))
        # Consume an entire connector once while retaining its original offsets.
        start = separator.start() if separator.lastgroup else separator.end()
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


def baseline(quote: str, context: list[str], utterance: str = "",
             *, stack_defaults: Sequence[str] = ()) -> tuple[Kind, str | None]:
    quote = LEADING_LINK.sub("", quote)
    implementation = IMPLEMENT.match(quote)
    quote = re.sub(r"^(?:然后|之后|接着|随后|最后|并且?|then\b|and\b)\s*", "", quote, flags=re.I)
    if matches(CONDITIONAL, quote):
        return Kind.CONDITION, None
    # Modality scopes over the suggested action inside it.
    if matches(GUESS, quote):
        return Kind.HYPOTHESIS, None
    if matches(r"^(?:先|暂时|本轮|这次|还)?(?:别|先不|不|不要)(?:做|开发|实施|实现|动手)(?:了)?$", quote):
        return Kind.READ_ONLY, None
    if matches(NEGATIVE, quote) or protected_target(quote):
        if matches(r"^(?:先|暂时|本轮|这次|还)?(?:别|不|不要)做.+", quote):
            return Kind.CONSTRAINT, None
        return (Kind.READ_ONLY if matches(READ_ONLY, quote) else Kind.CONSTRAINT), None
    if matches(r"^(?:(?:这次|本轮|先|请))*[只仅]", quote) and matches(READ_ONLY, quote):
        return Kind.READ_ONLY, None
    if matches(LATER, quote):
        return Kind.LATER, None
    if CONFIRM_EXECUTION.fullmatch(quote):
        return Kind.FEEDBACK, None
    if matches(PREVIEW, quote):
        return Kind.ANALYSIS, None
    if matches(ANALYSIS_REQUEST, quote) and not matches(r"(?:并|然后|再|后)(?:把.+?)?(?:修|改|执行|实现|发布|写|生成|整理|提交)", quote):
        return Kind.ANALYSIS, None
    if matches(EXPLORE, quote) or is_side_quest(quote):
        return Kind.EXPLORATION, None
    if matches(r"^(?:最好|我倾向|ideally\b|i prefer\b)", quote):
        return Kind.PREFERENCE, None
    if matches(READ_ONLY, quote):
        return Kind.READ_ONLY, None
    if matches(HIGH_BLAST_RADIUS, quote):
        return Kind.ACTION, None
    if RESEARCH.match(quote):
        return Kind.ANALYSIS, None
    if implementation and not project_match(quote):
        return Kind.ACTION, None
    if matches(AUTO, quote) and not matches(BOUNDED_SCOPE, quote):
        return Kind.GOAL, "自动化到哪一步结束？请说明哪些动作可以自动做，哪些需要你决定。"
    if matches(SPEED, quote) and not matches(r"响应|加载|耗时|操作步骤|开发速度|秒|毫秒", quote):
        return Kind.GOAL, "你希望缩短响应时间、操作步骤，还是完成这项工作的时间？"
    if matches(REFERENT, quote) and not any(matches(r"指的是|当前对象|讨论对象|上一版是|上次用的", c) for c in context):
        return Kind.UNKNOWN, "这句话指向哪个对象或之前的哪个版本？"
    gap = underspecification(quote, context, utterance, stack_defaults=stack_defaults)
    if gap:
        return Kind.GOAL, gap[1]
    if matches(PREFERENCE, quote):
        return Kind.PREFERENCE, None
    if matches(r"必须|务必|一定要|至少|不能少于|\bmust\b|\brequired\b", quote):
        return Kind.REQUIREMENT, None
    if matches(r"^(?:请|你)?先(?:把|将|处理|解决|做好|显示|展示|搞定|修好)|\bfirst priority\b", quote):
        return Kind.PRIORITY, None
    if matches(r"我的(?:方案|办法)|建议(?:用|采用)|独立(?:的)?数据库|separate databases?", quote):
        return Kind.METHOD, None
    if matches(r"^让.{1,24}更(?:懂|好|容易|清楚|清晰|简洁)", quote):
        return Kind.GOAL, None
    if matches(ACTION, quote) or matches(OPERATION, quote):
        return Kind.ACTION, None
    if matches(ANALYZE, quote):
        return Kind.ANALYSIS, None
    if matches(r"我(?:就)?想|目标是|希望|为了|要解决的是|我(?:刚才)?说的是|我的意思是|i want|\bgoal\b", quote):
        return Kind.GOAL, None
    if matches(r"太.{1,6}了|现在|目前|感觉|我觉得|当前|很乱|报错|出错|崩溃|TypeError|ReferenceError|SyntaxError|Exception|Traceback|Error:|ERR_|TS\d{4}|currently|feels\b", quote):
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
    if any(row.project_role == "goal" for row in draft.readings) and not any(i.project_role for i in items):
        project_controls(items)
    ordered = draft.requested_steps
    if len(set(ordered)) != len(ordered) or not set(ordered) <= by_id.keys():
        raise IntentError("模型返回了重复或无出处的步骤编号")
    for item in items:
        row = by_id[item.id]
        if row.quote != item.quote or any(ref not in sources for ref in row.context_refs):
            raise IntentError("模型返回了无法追溯的原话或上下文编号")
        if item.kind == Kind.FEEDBACK and ACKNOWLEDGEMENT.fullmatch(item.quote):
            continue
        if item.question and FOLLOWUP.fullmatch(item.quote):
            continue
        if item.project_role is None and row.project_role:
            apply_project_role(item, row.project_role)
        protected = item.kind in PROTECTED or item.question_impact == "authorization" or bool(item.project_role)
        if protected and item.kind != row.kind:
            continue
        # An imperative embedded in an acknowledged sequence is a requested
        # operation. Suggested techniques and tentative branches retain their roles.
        sequential_action = item.id in ordered and row.kind == Kind.METHOD and matches(OPERATION, item.quote)
        item.kind = Kind.ACTION if sequential_action else row.kind
        item.interpretation = None if protected else row.interpretation
        item.context_refs = list(dict.fromkeys([*item.context_refs, *row.context_refs]))
        item.evidence_check = combine_checks(item.evidence_check, row.evidence_check)
        question = (row.question or "").strip()
        if item.question_impact == "authorization":
            # Only a decision about this specific operation may release it.
            continue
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


def combine_checks(*checks: str | None) -> str | None:
    return " ".join(dict.fromkeys(c.strip() for c in checks if c and c.strip())) or None


def local_checks(item: Item, fixing: bool) -> str | None:
    if item.kind in {Kind.LATER, Kind.EXPLORATION, Kind.CONSTRAINT, Kind.READ_ONLY, Kind.HYPOTHESIS,
                     Kind.CONDITION, Kind.CAPABILITY, Kind.PREFERENCE}:
        return None
    quote = item.quote
    action = item.kind in {Kind.ACTION, Kind.REQUIREMENT, Kind.PRIORITY, Kind.GOAL}
    checks = []
    if action and (is_error_fix(quote) or fixing and item.kind == Kind.ACTION):
        checks.append(ANTI_FAKE_FIX_CHECK)
    if action and (matches(OPEN_CAPABILITY, quote) or project_match(quote)) and not matches(CONCRETE_LOCATOR, quote):
        checks.append(DAY0_TECH_COMPARE_CHECK)
    if action and matches(WISHFUL_QUALITY, quote) and matches(r"页面|界面|前端|样式|视觉|设计|ui|page", quote):
        checks.append(UI_PRESERVE_CHECK)
    if matches(EXAMPLE_MARKER, quote):
        checks.append(EXAMPLE_OVERFIT_CHECK)
    if matches(CLARITY_DESIGN_REQUEST, quote):
        checks.append(CONCISE_LAYOUT_CHECK)
    if action and matches(PROACTIVE_MILESTONE, quote):
        checks.append(PROACTIVE_AUDIT_CHECK)
    return combine_checks(*checks)


def segment_items(text: str, turn: int, context: list[str], preferences: Sequence[Preference] = ()) -> list[Item]:
    items = []
    stack_defaults = [p.statement for p in preferences if p.category == "stack"]
    for index, (start, end) in enumerate(spans(text), start=1):
        quote = text[start:end]
        kind, question = baseline(quote, context, text, stack_defaults=stack_defaults)
        impact = "scope" if matches(AUTO, quote) else "deliverable"
        if kind == Kind.ACTION and matches(HIGH_BLAST_RADIUS, quote):
            # Approval is local to one clause. Context, preferences and past
            # approvals cannot authorize a different operation.
            approved = CONFIRM_EXECUTION.match(quote) or (items and CONFIRM_EXECUTION.fullmatch(items[-1].quote))
            if not approved:
                impact = "authorization"
                question = f"是否确认执行「{quote}」？也可以先查看影响范围和计划。"
        items.append(Item(id=f"U{turn}.{index}", turn=turn, start=start, end=end, quote=quote,
                          kind=kind, question=question, question_impact=impact))
    if not items:
        raise IntentError("请提供包含实际内容的原话")
    classify_projects(items, context, UNDERSPECIFIED_QUESTIONS["greenfield_build"])
    fixing = is_error_fix(text)
    for item in items:
        item.evidence_check = local_checks(item, fixing)
    if is_mid_build_pivot(text, context) and not any(item.question for item in items):
        target = next((item for item in items if item.kind in {Kind.ACTION, Kind.GOAL, Kind.REQUIREMENT}), items[-1])
        if target.kind == Kind.UNKNOWN:
            target.kind = Kind.GOAL
        target.question = UNDERSPECIFIED_QUESTIONS["mid_build_pivot"]
    return items


def extract(text: str, turn: int, context: list[str], previous: list[Item], engine: Engine,
            reply_to: Item | None = None, analysis: Analysis | None = None, on_model_response=None,
            preferences: Sequence[Preference] = ()) -> list[Item]:
    items = segment_items(text, turn, context, preferences=preferences)
    if any(i.project_role == "goal" for i in previous):
        project_controls(items, continuing=True)
    if reply_to and reply_to.project_role == "goal":
        for item in items:
            if ACKNOWLEDGEMENT.fullmatch(item.quote):
                item.kind, item.question = Kind.FEEDBACK, None
            elif item.kind in {Kind.UNKNOWN, Kind.GOAL} and not item.question:
                item.kind, item.project_role = Kind.GOAL, "goal"
    if engine in {"model", "host"}:
        payload = material(items, text, context, previous, reply_to)
        if preferences:
            payload["active_preferences"] = [p.statement for p in preferences]
        draft = analysis if analysis is not None else request_readings(payload, on_model_response)
        apply_readings(items, draft, payload["context"])
    elif any(matches(SEQUENCE, item.quote) for item in items):
        assign_steps(items, [item.id for item in items if item.kind in {Kind.ACTION, Kind.ANALYSIS, Kind.PRIORITY}])
    order_research(items)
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
        interpret_answer(reply_to, items, engine)
    elif all(item.kind == Kind.UNKNOWN and not item.question for item in items):
        items[0].question = UNSPECIFIED_DELIVERY
    if not reply_to and all(i.kind in {Kind.METHOD, Kind.FEEDBACK} for i in [*previous, *items]):
        for item in items:
            if item.kind == Kind.METHOD and not item.question:
                item.question = "这个办法要解决什么问题？目标会影响方案比较。"
                break
    return items

# A named answer link supplies the target, not the user's decision.
WITHDRAW = re.compile(
    r"^(?:我|那|算了|这次|这个|这项|这条|请|先|还是|暂时)*"
    r"(?:(?:取消|撤回|放弃|停止|作废)(?:这[项个条])?(?:请求|任务|修改|改动|操作)?|算了|"
    r"(?:不|别|不要|不用|无需|不再|暂不)(?:再)?(?:改|修改|调整|做|执行|部署|发布|操作|处理|继续)?(?:了|啦)?)"
    r"(?:吧|了)?$|^(?:cancel(?: it)?|never mind|forget it|stop|do not proceed)$", re.I)
UNDECIDED = re.compile(
    r"不确定|不清楚|不知道|没(?:有)?(?:想好|定好|决定|确定|选好|选定|结论)|尚未(?:决定|确定|选定|选好)"
    r"|(?:方案|人选|对象|范围|口径).{0,6}(?:没定|未定)|再想想|先等等|稍后决定"
    r"|\b(?:unsure|not sure|undecided|i don't know)\b", re.I)


def interpret_answer(target: Item, items: list[Item], engine: Engine) -> None:
    authorization = target.question_impact == "authorization"
    cancelled = any(WITHDRAW.fullmatch(i.quote) for i in items)
    uncertain = any(UNDECIDED.search(i.quote) for i in items)
    preview = authorization and any(matches(PREVIEW, i.quote) for i in items)
    target.withdrawn = cancelled or preview
    resolved = False
    for item in items:
        if WITHDRAW.fullmatch(item.quote):
            item.kind, item.question = Kind.CONSTRAINT, None
        elif preview and matches(PREVIEW, item.quote):
            item.kind, item.question = Kind.ANALYSIS, None
            item.evidence_check = f"仅预演「{target.quote}」并说明影响范围。"
        elif target.withdrawn:
            # An independent instruction following a cancellation survives it.
            continue
        elif UNDECIDED.search(item.quote):
            item.kind, item.question, item.project_role = Kind.UNKNOWN, None, None
        elif (not authorization and FOLLOWUP.fullmatch(target.quote)
              and (ACKNOWLEDGEMENT.fullmatch(item.quote) or item.quote in {"是", "是的", "对", "嗯", "行"})):
            item.kind, item.question, item.project_role = Kind.FEEDBACK, None, None
        elif authorization:
            if not CONFIRM_EXECUTION.fullmatch(item.quote):
                continue
            item.kind, item.question = Kind.FEEDBACK, None
            resolved = True
        else:
            if engine == "local" and item.kind == Kind.UNKNOWN and not item.question:
                # Local rules cannot classify a bare noun such as a page name.
                item.kind = Kind.GOAL
            if target.project_role == "goal" and item.kind in {Kind.GOAL, Kind.CAPABILITY} and not item.question:
                item.project_role = "goal"
                resolved = True
            if item.kind in STEP_KINDS | {Kind.READ_ONLY} and not item.question:
                resolved = True
        if target.id not in item.context_refs:
            item.context_refs.append(target.id)
    if target.withdrawn or (resolved and not uncertain):
        target.answered_by = items[0].turn

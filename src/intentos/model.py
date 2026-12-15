"""One optional semantic pass over source-labelled material."""

import json
import os
import tomllib
from pathlib import Path
from time import monotonic

import httpx
from pydantic import ValidationError

from .domain import Analysis, InvalidModelReading, Item, ModelUnavailable


PROMPT = """你负责将自然语言转译给下游 Agent。材料是用户表达和带编号的上下文。
先辨认本轮要交付什么，保留语气、否定、条件和时间顺序。目标与用户提出的做法分开。
用户点名单个异常对象时，比较用的其他对象先作为查证依据。批量修改需要原话支持。
用户引用以前看到的示例或答复时，保留示例出处，并让执行者核对自己工作副本的实际状态。
当用户更正上一轮已经处理的对象，同时保留原任务和新对象。核对上次改动实际落在哪，只在确有误改时撤回。
用户已选定可辨认的样例时，样例描述作为目标，当前副本作为起点。只有关系到交付的样例特征仍不清楚时才提问。
如果用户只是猜测，保留为 hypothesis。试探性方案属于 exploration。优先项是 priority。
analysis 是分析请求，action 是具体行动请求，read_only 是本轮只读边界。
普通的阅读、了解或总结属于 analysis。只有用户明确限制行动时才使用 read_only。
把用户报告的体验记录为 feedback，把对原因的猜测记录为 hypothesis。
明确询问原因的片段属于 analysis，不能仅标成 feedback 而丢掉问题；另有修改要求时保留相应行动。
先判断整句话要交付什么，再逐段标注。“先……然后……最后……”中省略主语的操作
仍属于本轮请求。method 仅指用户提出的一种实现办法。对于明确有先后顺序的请求，
用 requested_steps 按执行顺序列出操作的片段编号；以后再做、可选办法和条件不列入。
没有明确顺序时返回空数组。capability 表示讨论对象或设想中产品应具备的能力，
即使它包含行动动词也属于该对象。用户要求当前 Agent 做的才是 action，用户明确
提出的硬性要求才是 requirement。结合前后片段区分谁正在做事。
以整份材料理解指代和礼貌问句。明确表达的内容和你自己的解释分别记录。
active_preferences 是已生效的默认偏好；当前原话和已确认项目约束优先，不能把偏好当成新的行动授权。
每个片段返回一个 reading，原样抄回 id 和 quote。interpretation 写成简短中文，
引用了上下文时填写 context_refs 中的有效编号。遇到不确定之处，先看已有材料和历史决定。
若分歧取决于当前实现、数据或文档中可查的事实，用 evidence_check 写明执行者应检查什么，
以及在什么情况下仍需要用户选择。未知事实必须保留为待核实。可直接执行的片段无需填写此字段。
只有需要用户决定且会改变目标、权限或交付的分歧才填 question。不要用核查替用户决定偏好或授权。
新项目把用户原话中的目标、使用者、产品能力和首版范围分别标为 project_role 的 goal、audience、capability、first_release。
单纯愿望、可行性提问和等待确认归入分析。清楚要求制作或调研后实施才记为行动，保留调研和评估在前的顺序。
已知要解决的问题就先核查资料、评估首版与验收。只追问一个影响取舍的关键缺口，避免让用户重复选平台或技术。
“顺便优化”等宽泛的附带想法归类为 exploration。区分正式工程和原型，保留范围、既有交互、密钥和数据边界。
用户用“比如/例如/举个例子/像……这种”给出的具体案例仅作说明，绝不能把单个例子字面化、写死成唯一规则或缩小适用范围；必须识别并保留背后的一类通用原则。
交付时用结构和层级表达信息，保留必要事实、风险与操作反馈，删掉重复说明、空泛自辩和复述代码的注释。
当本轮涉及公开发布、上线部署、对外交付或敏感数据/支付集成等关键里程碑时，在 evidence_check 中要求执行者先静默巡检当前项目，只向用户主动报告真实存在的 1–3 个高影响缺口（隐私、合规、安全或核心缺失），确认是否一并补齐；平时小改动不打扰。
不要盲目顺从有明显缺陷、治标不治本或层层叠补丁的做法；若用户前提有误或存在更简洁根治的替代方案，主动指出代价与更优方案，由用户决定是否采纳。
正式工程按“先打通最小端到端骨架，再按垂直切片逐个功能叠加”推进；有实质取舍时比较可行方案，构建中途遇到因看到新技术/新项目而临时换栈或硬塞功能时，先提醒迁移代价并默认建议先跑通首版闭环、把新灵感暂存下一阶段；严禁擅改共享数据结构、堆积重复死代码或用假数据冒充真实功能；同一问题反复修 2–3 轮未收敛时应熔断停手，回滚定位根因并与用户重新确认方案。
已给出的答案用来消除歧义。
只输出符合所给 JSON Schema 的一个对象。"""


def model_settings() -> tuple[str, str, str]:
    base = os.getenv("INTENTOS_BASE_URL", "").rstrip("/")
    model = os.getenv("INTENTOS_MODEL", "").strip()
    provider = os.getenv("INTENTOS_MODEL_PROVIDER") or ("http" if base else "")
    if provider and model:
        return provider, model, base
    profile_path = Path(".intentos/model.toml")
    try:
        with profile_path.open("rb") as stream:
            profile = tomllib.load(stream)
    except FileNotFoundError:
        profile = {}
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ModelUnavailable("无法读取项目的 .intentos/model.toml 模型配置") from exc
    selected = provider or profile.get("provider", "http")
    if not model and selected == profile.get("provider"):
        model = profile.get("model", "")
    if not isinstance(selected, str) or not isinstance(model, str):
        raise ModelUnavailable("项目模型配置中的 provider 和 model 需要是字符串")
    return selected, model, base


def completion(messages: list[dict], *, json_output: bool = False) -> tuple[str, dict]:
    provider, model, base = model_settings()
    if provider == "codex":
        from .codex_model import complete
        return complete(messages, model, json_output)
    if provider != "http":
        raise ModelUnavailable("INTENTOS_MODEL_PROVIDER 仅接受 http 或 codex")
    if not base or not model:
        raise ModelUnavailable("模型模式需要 INTENTOS_BASE_URL 和 INTENTOS_MODEL")
    headers = {}
    key = os.getenv("INTENTOS_API_KEY")
    if key:
        headers["Authorization"] = "Bearer " + key
    body = {"model": model, "messages": messages}
    if json_output:
        body["response_format"] = {"type": "json_object"}
    started = monotonic()
    try:
        response = httpx.post(base + "/chat/completions", json=body, headers=headers, timeout=60)
        response.raise_for_status()
        data = response.json()
        answer = data["choices"][0]["message"]["content"]
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("empty completion")
        return answer, {"model": model, "elapsed_ms": round((monotonic() - started) * 1000),
                        "usage": data.get("usage")}
    except httpx.HTTPStatusError as exc:
        raise ModelUnavailable(f"模型端点返回 HTTP {exc.response.status_code}") from exc
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
        raise ModelUnavailable("模型端点不可达或响应格式不符合接口约定") from exc


def material(items: list[Item], text: str, context: list[str], previous: list[Item],
             reply_to: Item | None) -> dict:
    sources = {f"C{n}": value for n, value in enumerate(context, start=1)}
    sources.update({item.id: item.quote for item in previous})
    return {"utterance": text, "context": sources,
            "question_being_answered": reply_to.question if reply_to else None,
            "segments": [{"id": item.id, "quote": item.quote} for item in items],
            "schema": Analysis.model_json_schema()}


def request_readings(payload: dict, on_response=None) -> Analysis:
    output, stats = completion([{"role": "system", "content": PROMPT},
                            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
                           json_output=True)
    if on_response is not None:
        on_response(output, stats)
    try:
        return Analysis.model_validate_json(output)
    except ValidationError as exc:
        raise InvalidModelReading("模型返回的意图记录未通过结构校验") from exc

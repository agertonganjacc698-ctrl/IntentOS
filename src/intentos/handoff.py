import hashlib

from .domain import Conflict, Delivery, Envelope, IntentError, Kind, LABELS


GROUPS = {
    "本轮目标与请求": {Kind.GOAL, Kind.ANALYSIS, Kind.ACTION, Kind.PRIORITY, Kind.REQUIREMENT},
    "讨论对象的预期能力": {Kind.CAPABILITY},
    "必须保留的边界": {Kind.CONSTRAINT, Kind.READ_ONLY, Kind.CONDITION},
    "用户偏好": {Kind.PREFERENCE},
    "待讨论的办法与延期项": {Kind.EXPLORATION, Kind.METHOD, Kind.LATER},
    "背景、猜测与未明信息": {Kind.FEEDBACK, Kind.HYPOTHESIS, Kind.UNKNOWN},
}


def task_packet(intent: Envelope) -> dict:
    if intent.pending:
        raise Conflict("交接前请先回答 " + intent.pending[0].id + "：" + intent.pending[0].question)
    mode = intent.mode
    instructions = {
        "analysis": "给出本轮的分析、结论或方案，遵守下列行动边界。",
        "task": (
            "根据本轮目标交付结果，具体工具权限由执行宿主判断。"
            "若发现当前做法本身有缺陷、遗漏关键风险、正在层层叠补丁导致结构变重，"
            "或存在明显更简单根治的替代方案，先简要对比代价与更优解提醒用户决定，不要盲目顺从硬写。"
        ),
        "record": "保存这项反馈、偏好或后续事项，当前没有待执行的任务。",
    }
    groups = {label: [item.model_dump() for item in intent.items if item.kind in kinds]
              for label, kinds in GROUPS.items()}
    held_ids = intent.held_actions
    if held_ids:
        goals = groups["本轮目标与请求"]
        groups["本轮目标与请求"] = [row for row in goals if row["id"] not in held_ids]
        groups["受本轮只读边界限制的行动"] = [row for row in goals if row["id"] in held_ids]
    steps_by_turn = {}
    for item in intent.items:
        if item.step_number is not None and item.id not in held_ids:
            steps_by_turn.setdefault(item.turn, []).append(item)
    requested_sequences = [
        [item.id for item in sorted(steps, key=lambda s: s.step_number)]
        for steps in steps_by_turn.values() if len(steps) >= 2
    ]
    review = []
    for kind, instruction in (
        (Kind.HYPOTHESIS, "先核实相关事实与来源，再寻找能支持或推翻猜测的证据；未证实的原因保持未知。"),
        (Kind.METHOD, "方案选择影响结果时，检查前提，比较满足同一目标的较简单路径及代价；找不到就说明，允许原方案成立。"),
        (Kind.EXPLORATION, "按需说明候选想法的收益、成本及与当前目标的关系；未确认不加入任务，也不阻塞无关的已授权工作。"),
    ):
        refs = [item.id for item in intent.items if item.kind == kind]
        if refs:
            review.append({"source_ids": refs, "instruction": instruction})
    packet = {
        "intent_id": intent.id, "revision": intent.revision, "mode": intent.mode,
        "assignment": instructions[mode],
        "grants": [],
        "context": {f"C{n}": value for n, value in enumerate(intent.context, start=1)},
        "groups": groups,
        "requested_sequences": requested_sequences,
        "review": review,
        "checks": intent.checks.model_dump(),
        "acceptance": "交付时说明满足了哪些目标和约束，提供可复核的结果并列出尚未证实的判断。",
    }
    evidence = [{"source_id": item.id, "check": item.evidence_check} for item in intent.items if item.evidence_check]
    if evidence:
        packet["evidence_checks"] = evidence
        packet["evidence_instruction"] = ("在本轮边界内先查阅材料，给出能复核的依据。证据能确定行为时继续。"
                                          "仍有影响交付的选择时，请用户在执行相关动作前决定。")
    return packet


def markdown(packet: dict) -> str:
    lines = [f"# Agent 任务 · {packet['intent_id']} / v{packet['revision']}", "", packet["assignment"]]
    if packet["context"]:
        lines += ["", "## 已提供的上下文", ""]
        lines += [f"- [{key}] {value}" for key, value in packet["context"].items()]
    if packet.get("requested_sequences"):
        lines += ["", "## 用户要求的步骤顺序", ""]
        lines += [" → ".join(sequence) for sequence in packet["requested_sequences"]]
    for title, items in packet["groups"].items():
        if items:
            lines += ["", f"## {title}", ""]
            for item in items:
                lines.append(f"- [{item['id']}] {LABELS[item['kind']]} · {item['quote']}")
                if item["interpretation"]:
                    lines.append("  模型解读 · " + item["interpretation"])
                if item["context_refs"]:
                    lines.append("  依据 · " + "、".join(item["context_refs"]))
    if packet["review"]:
        lines += ["", "## 需要判断的问题", ""]
        lines += [f"- [{', '.join(row['source_ids'])}] {row['instruction']}" for row in packet["review"]]
    if packet.get("evidence_checks"):
        lines += ["", "## 执行前核实", "", packet["evidence_instruction"], ""]
        lines += [f"- [{row['source_id']}] {row['check']}" for row in packet["evidence_checks"]]
    lines += ["", "## 验收", "", packet["acceptance"]]
    if any(packet["checks"].values()):
        lines.append("")
    for term in packet["checks"]["contains"]:
        lines.append(f"- 交付文本须包含「{term}」")
    for term in packet["checks"]["excludes"]:
        lines.append(f"- 交付文本须避开「{term}」")
    return "\n".join(lines)


def check_delivery(intent: Envelope, delivery: Delivery) -> dict:
    if delivery.revision != intent.revision:
        raise Conflict("任务包已过期，请使用当前意图版本")
    if intent.pending:
        raise Conflict("需要先澄清当前意图")
    if intent.mode == "record":
        raise Conflict("当前仅记录后续事项，尚无待验收任务")
    if not delivery.text.strip():
        raise IntentError("交付物不能为空白")
    results = []
    for rule, terms in intent.checks.model_dump().items():
        for term in terms:
            found = term in delivery.text
            results.append({"rule": rule, "term": term, "passed": found if rule == "contains" else not found})
    status = "needs_review"
    if results:
        status = "checks_passed" if all(r["passed"] for r in results) else "checks_failed"
    return {"intent_id": intent.id, "revision": intent.revision, "status": status,
            "artifact_sha256": hashlib.sha256(delivery.text.encode("utf-8")).hexdigest(),
            "checks": results, "semantic_review": "pending"}

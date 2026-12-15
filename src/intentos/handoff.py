import hashlib
import re

from .domain import BOUNDARY_KINDS, TASK_KINDS, Conflict, Delivery, Envelope, Kind, LABELS
from .quality import delivery_review, review_artifact, review_context
from .wishes import project_brief


GROUPS = {
    "本轮目标与请求": TASK_KINDS | {Kind.ANALYSIS},
    "讨论对象的预期能力": {Kind.CAPABILITY},
    "必须保留的边界": BOUNDARY_KINDS,
    "用户偏好": {Kind.PREFERENCE},
    "待讨论的办法与延期项": {Kind.EXPLORATION, Kind.METHOD, Kind.LATER},
    "背景、猜测与未明信息": {Kind.FEEDBACK, Kind.HYPOTHESIS, Kind.UNKNOWN},
}


def _project_plan(brief: dict) -> dict:
    focus = (brief.get("first_release") or brief.get("capabilities") or [brief["goal"]])[0]
    if change := re.fullmatch(r"(.{1,64}?)(?:就能|即可|就可以)(.{1,64})", focus):
        proposal = f"先验证「{change[1]} → {change[2]}」，用正常和异常样例各核对一次结果。"
    else:
        subject = re.sub(r"^(?:请|帮我|给我|我想|能不能)?(?:做|开发|搭建|写)(?:一个|个|一款)", "", focus)
        proposal = f"选取「{subject}」的一个典型场景，列出起始条件、关键操作和可观察结果。"
    phases = [
        {"id": "research", "instruction": "调研目标用户的实际场景、已有方案与项目限制，逐条记录来源和发现。"},
        {"id": "assessment", "instruction": "评估可行性、替代方案和代价，说明取舍、首版范围和可观察的验收条件。"},
    ]
    if brief["implementation_requested"]:
        phases.extend([
            {"id": "implementation", "instruction": "方案可行且关键选择已定后，提交 project_start(intent_id, revision, assessment)，按建项返回的待办实施。"},
            {"id": "verification", "instruction": "按首版验收条件逐项实测，标明证据与未验证项。"},
        ])
    return brief | {"phases": phases, "first_slice_proposal": proposal}


def available_analysis(intent: Envelope) -> dict | None:
    """Expose only read steps that precede the first unresolved or mutating step."""
    first = next((i for i in intent.active_items if i.question and i.answered_by is None), None)
    if not first or first.question_impact != "authorization":
        return None
    selected = []
    for item in intent.active_items:
        if item is first or item.kind in TASK_KINDS:
            break
        if item.kind == Kind.ANALYSIS:
            selected.append(item)
    if not selected:
        return None
    limits = [i for i in intent.active_items if i.kind in BOUNDARY_KINDS and not i.question]
    return task_packet(intent.model_copy(update={"items": selected + limits}))


def task_packet(intent: Envelope) -> dict:
    if intent.pending:
        raise Conflict("交接前请先回答 " + intent.pending[0].id + "：" + intent.pending[0].question)
    items = intent.active_items
    mode = intent.mode
    instructions = {
        "analysis": "给出本轮的分析、结论或方案，遵守下列行动边界。",
        "task": "在宿主权限内交付本轮目标。发现关键风险或更简单的根治方案时，说明取舍，只把影响结果的选择交给用户。",
        "record": "保存这项反馈、偏好或后续事项，当前没有待执行的任务。",
    }
    groups = {label: [item.model_dump() for item in items if item.kind in kinds]
              for label, kinds in GROUPS.items()}
    held_ids = intent.held_actions
    if held_ids:
        goals = groups["本轮目标与请求"]
        groups["本轮目标与请求"] = [row for row in goals if row["id"] not in held_ids]
        groups["受本轮只读边界限制的行动"] = [row for row in goals if row["id"] in held_ids]
    steps_by_turn = {}
    for item in items:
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
        refs = [item.id for item in items if item.kind == kind]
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
    if intent.active_preferences:
        packet["active_preferences"] = [p.model_dump() for p in intent.active_preferences]
    if mode == "record":
        return packet
    packet["delivery_review"] = delivery_review(review_context(i for i in items if i.id not in held_ids))
    if brief := project_brief(intent):
        packet["project_brief"] = _project_plan(brief)
        packet["assignment"] = ("新项目先调研和评估，建项成功后再实施。工具权限由宿主判断。"
                                if brief["implementation_requested"] else "新项目只调研和评估，交付可行性结论与依据。")
        if intent.request_ids.difference(brief["source_ids"]):
            packet["assignment"] += "其他独立任务按原话和现有权限继续。"
    evidence = [{"source_id": item.id, "check": item.evidence_check} for item in items
                if item.evidence_check and item.id not in held_ids
                and item.kind not in {Kind.LATER, Kind.EXPLORATION, Kind.HYPOTHESIS}]
    if evidence:
        packet["evidence_checks"] = evidence
        packet["evidence_instruction"] = "在本轮边界内核实材料，给出可复查的依据。只询问影响交付的未决选择。"
    return packet


def markdown(packet: dict) -> str:
    lines = [f"# Agent 任务 · {packet['intent_id']} / v{packet['revision']}", "", packet["assignment"]]
    if packet["context"]:
        lines += ["", "## 已提供的上下文", ""]
        lines += [f"- [{key}] {value}" for key, value in packet["context"].items()]
    if packet.get("active_preferences"):
        lines += ["", "## 默认偏好（以本轮原话为准）", ""]
        lines += [f"- {pref['statement']}" for pref in packet["active_preferences"]]
    if packet.get("requested_sequences"):
        lines += ["", "## 用户要求的步骤顺序", ""]
        lines += [" → ".join(sequence) for sequence in packet["requested_sequences"]]
    if brief := packet.get("project_brief"):
        lines += ["", "## 项目建议", "", brief["first_slice_proposal"], ""]
        lines += [f"{n}. {phase['instruction']}" for n, phase in enumerate(brief["phases"], 1)]
    for title, items in packet["groups"].items():
        if items:
            lines += ["", f"## {title}", ""]
            for item in items:
                lines.append(f"- [{item['id']}] {LABELS[item['kind']]} · {item['quote']}")
                if item["interpretation"] and item["interpretation"] != item["quote"]:
                    lines.append("  模型解读 · " + item["interpretation"])
                if item["context_refs"]:
                    lines.append("  依据 · " + "、".join(item["context_refs"]))
    if packet["review"]:
        lines += ["", "## 需要判断的问题", ""]
        lines += [f"- [{', '.join(row['source_ids'])}] {row['instruction']}" for row in packet["review"]]
    if packet.get("evidence_checks"):
        lines += ["", "## 执行前核实", "", packet["evidence_instruction"], ""]
        lines += [f"- [{row['source_id']}] {row['check']}" for row in packet["evidence_checks"]]
    if packet["mode"] == "record":
        return "\n".join(lines)
    lines += ["", "## 验收", "", packet["acceptance"]]
    lines += [f"- {check}" for check in packet.get("delivery_review", [])]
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
    held = intent.held_actions
    request = review_context(i for i in intent.active_items if i.id not in held)
    report = review_artifact(delivery.text, request=request)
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
            "artifact_review": report,
            "checks": results, "semantic_review": "pending"}

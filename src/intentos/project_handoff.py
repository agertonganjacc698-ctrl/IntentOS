"""Project the current tasks, their sources and the latest relevant evidence."""

from .domain import BOUNDARY_KINDS, Envelope, Preference


def source_material(intent: Envelope, items: dict, ids: set[str]) -> dict:
    """Follow source links once, including checks on earlier referenced items."""
    seen, queue = set(ids), list(ids)
    while queue:
        item = items[queue.pop()]
        refs = set(item.context_refs)
        if item.answered_by:
            refs.update(child.id for child in items.values()
                        if child.turn == item.answered_by and item.id in child.context_refs)
        for ref in refs:
            if ref not in seen:
                seen.add(ref)
                if ref in items:
                    queue.append(ref)
    return {
        "referenced_quotes": {key: items[key].quote for key in sorted(seen - ids) if key in items},
        "context": {f"C{n}": value for n, value in enumerate(intent.context, 1) if f"C{n}" in seen},
        "evidence_checks": [{"source_id": key, "check": items[key].evidence_check}
                            for key in sorted(seen & items.keys()) if items[key].evidence_check],
    }


def _failed(receipt: dict) -> bool:
    return any(result["passed"] is False for result in receipt["results"])


def _guidance(edited: list[str], failures: list[str], churn: bool) -> str:
    guidance = ["逐项交付并验证。新会话可读取 project_handoff 续接。"]
    if edited:
        guidance.append(f"任务 {', '.join(edited)} 已修改，动手前复核改动原因，避免层层叠补丁。")
    if failures:
        guidance.append(f"熔断提醒，任务 {', '.join(failures)} 当前代次连续两次有明确失败项。"
                        "先复现失败、定位根因，再修改并复测。")
    if churn:
        guidance.append("范围频繁变轨提醒，先核对本轮目标和待办，再决定新增范围。")
    return " ".join(guidance)


def project_packet(project: dict, intent: Envelope, receipts: dict[str, list[dict]],
                   modified: set[str], preferences: list[Preference]) -> dict:
    circuit_breaker = []
    items = {item.id: item for item in intent.active_items}
    scope = intent.action_scope
    pending, completed, held = [], [], []
    for task in project["tasks"]:
        if not task["active"]:
            continue
        recent = receipts.get(task["id"], [])
        latest = recent[0] if recent else None
        if latest and latest["all_passed"]:
            origins = {c["id"]: c["origin"] for c in task["acceptance"]}
            completed.append({
                "task_id": task["id"], "work": latest["work"], "description": task["description"],
                "delivery_revision": latest["revision"],
                "acceptance_results": [result | {"origin": origins[result["criterion_id"]]}
                                       for result in latest["results"]],
            })
        elif not scope.permits(task["source_ids"]):
            # Older snapshots can contain tasks that fail today's source rules.
            held.append({"id": task["id"], "source_ids": task["source_ids"]})
        else:
            if len(recent) == 2 and all(_failed(r) for r in recent):
                circuit_breaker.append(task["id"])
            ids = set(task["source_ids"]) | {key for check in task["acceptance"] for key in check["source_ids"]}
            pending.append(task | {"sources": {key: items[key].quote for key in sorted(ids)},
                                   "latest_delivery": latest} | source_material(intent, items, ids))
    boundaries = []
    for item in items.values():
        if item.kind in BOUNDARY_KINDS:
            boundary = {"id": item.id, "quote": item.quote}
            if item.context_refs or item.evidence_check:
                boundary["context_refs"] = item.context_refs
                boundary.update(source_material(intent, items, {item.id}))
            boundaries.append(boundary)
    repeated_edits = [t["id"] for t in pending if t["id"] in modified]
    scope_churn_watch = intent.revision >= 4 and bool(pending)
    packet = {
        "project_id": project["project_id"], "intent_id": intent.id, "revision": intent.revision,
        "assignment": "仅执行待办任务，逐项提供实测证据，区分模拟数据与真实链路。"
                      "旧交付只覆盖原验收范围。遇到反复失败先定位根因，避免盲目叠补丁。",
        "tasks": pending, "completed_work": completed, "boundaries": boundaries, "grants": [],
        "context_hygiene": {
            "fresh_session_ready": True,
            "patch_stacking_watch": repeated_edits,
            "circuit_breaker": circuit_breaker,
            "scope_churn_watch": scope_churn_watch,
            "guidance": _guidance(repeated_edits, circuit_breaker, scope_churn_watch),
        },
    }
    if held:
        packet["held_tasks"] = held
    for field in ("name", "workspace_root"):
        if field in project:
            packet[field] = project[field]
    if preferences:
        packet["active_preferences"] = [pref.model_dump() for pref in preferences]
    return packet

"""Text inference through the locally authenticated Codex CLI."""

import json
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic

from .domain import ModelUnavailable


def complete(messages: list[dict], model: str, json_output: bool) -> tuple[str, dict]:
    if not model:
        raise ModelUnavailable("Codex 模式需要通过 INTENTOS_MODEL 指定模型")
    if [m["role"] for m in messages] != ["system", "user"]:
        raise ModelUnavailable("Codex 文本接口需要一条指导消息和一条输入消息")
    instructions = "只根据传入的材料作答，不调用工具。\n" + messages[0]["content"]
    if json_output:
        instructions += "\n最终回复为一个合法 JSON 对象，不带代码围栏。"
    command = ["codex", "exec", "--ignore-user-config", "--ephemeral", "--skip-git-repo-check",
               "--sandbox", "read-only", "--color", "never", "--json", "--model", model]
    for setting in ('approval_policy="never"', 'model_reasoning_effort="low"', 'web_search="disabled"',
                    "features.apps=false", "features.plugins=false", "features.shell_tool=false",
                    "features.unified_exec=false", "features.multi_agent=false", "project_doc_max_bytes=0"):
        command.extend(["-c", setting])
    command.extend(["-c", "developer_instructions=" + json.dumps(instructions, ensure_ascii=False), "-"])
    started = monotonic()
    try:
        with TemporaryDirectory(prefix="intentos-inference-") as directory:
            run = subprocess.run(command, cwd=directory, input=messages[1]["content"],
                                 capture_output=True, text=True, timeout=180)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ModelUnavailable("无法运行 Codex 文本调用，或调用已超时") from exc
    answer, usage = "", None
    for line in run.stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        item = event.get("item") or {}
        if event.get("type") in {"item.started", "item.completed"}:
            if item.get("type") not in {"agent_message", "reasoning"}:
                raise ModelUnavailable("Codex 返回了文本推理以外的动作，已作废本次输出")
            if event.get("type") == "item.completed" and item.get("type") == "agent_message":
                answer = item.get("text", "")
        if event.get("type") == "turn.completed":
            usage = event.get("usage")
    if run.returncode or usage is None or not answer.strip():
        raise ModelUnavailable("Codex 未完成文本调用，请检查 codex login status、模型名和可用额度")
    return answer, {"provider": "codex", "model": model, "reasoning_effort": "low",
                    "elapsed_ms": round(1000 * (monotonic() - started)), "usage": usage}

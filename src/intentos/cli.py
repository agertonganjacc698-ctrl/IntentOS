import argparse
import json
import sqlite3
import sys
from pathlib import Path

from pydantic import ValidationError

from .domain import (
    Analysis, Answer, Capture, Checks, Delivery, Envelope, IntentError, LABELS, ModelUnavailable,
    Preparation, Replacement,
)
from .handoff import markdown, task_packet
from .routing import DispatchRequest, dispatch
from .workspace import Workspace


def parser() -> argparse.ArgumentParser:
    main = argparse.ArgumentParser(prog="intentos", description="把自然语言转译成可追溯的 Agent 任务")
    main.add_argument("--db", help="SQLite 文件，默认使用当前目录下的 .intentos/workspace.sqlite3")
    commands = main.add_subparsers(dest="command", required=True)
    auto = commands.add_parser("dispatch", help="按本轮原话和前文直接交接、转译或澄清")
    auto.add_argument("text")
    auto.add_argument("--history", action="append", default=[], help="此前的用户原话，按先后顺序重复提供")
    auto.add_argument("--context", action="append", default=[], help="此前展示的答复或相关项目材料")
    auto.add_argument("--engine", choices=("local", "model"), default="model", help="需要转译时使用的引擎")
    auto.add_argument("--json", action="store_true")
    capture = commands.add_parser("translate", help="记录原话并转译")
    prepare = commands.add_parser("prepare", help="向当前聊天宿主导出可填写的语义转译请求")
    prepare.add_argument("text")
    prepare.add_argument("--context", action="append", default=[])
    prepare.add_argument("--id")
    prepare.add_argument("--answer-to")
    prepare.add_argument("--replace", action="append", default=[])
    capture.add_argument("text")
    capture.add_argument("--context", action="append", default=[], help="已知上下文，可重复")
    capture.add_argument("--contains", action="append", default=[], help="交付文本必须包含，可重复")
    capture.add_argument("--excludes", action="append", default=[], help="交付文本必须避开，可重复")
    show = commands.add_parser("show", help="查看当前意图或一个旧版本")
    show.add_argument("id")
    show.add_argument("--revision", type=int)
    diff = commands.add_parser("diff", help="按条目 ID 对比两个版本")
    diff.add_argument("id")
    diff.add_argument("--from", dest="from_revision", type=int, help="起始版本号，默认终点的上一版，0 表示空基线")
    diff.add_argument("--to", dest="to_revision", type=int, help="终点版本号，默认最新版")
    diff.add_argument("--json", action="store_true", help="输出 JSON")
    answer = commands.add_parser("answer", help="回答当前歧义")
    answer.add_argument("--item", required=True)
    correct = commands.add_parser("correct", help="更正对指定条目的理解")
    propose = commands.add_parser("propose", help="提出范围变更")
    for command in (correct, propose):
        command.add_argument("--replace", action="append", default=[], required=command is correct)
        command.add_argument("--checks", type=Path, help="可选，替换该版本的验收条件 JSON")
    for command in (answer, correct, propose):
        command.add_argument("id")
        command.add_argument("text")
        command.add_argument("--base", type=int, required=True, help="正在修订的版本号")
    for command in (capture, answer, correct, propose):
        engine = command.add_mutually_exclusive_group()
        engine.add_argument("--engine", choices=("local", "model"), default="local")
        engine.add_argument("--reading", type=Path, help="导入聊天宿主返回的 readings JSON 文件")
    approve = commands.add_parser("approve", help="将原基础版本上的提案应用为新版本")
    approve.add_argument("id")
    approve.add_argument("proposal")
    handoff = commands.add_parser("handoff", help="导出 Agent 任务包")
    handoff.add_argument("id")
    for command in (capture, answer, correct, show, handoff, approve):
        command.add_argument("--json", action="store_true", help="输出 JSON")
    history = commands.add_parser("history", help="读取原始轮次、提案和核对记录")
    history.add_argument("id")
    verify = commands.add_parser("verify", help="按预设条件核对 UTF-8 文本文件")
    verify.add_argument("id")
    verify.add_argument("--revision", required=True, type=int)
    verify.add_argument("--file", required=True, type=Path)
    commands.add_parser("schema", help="输出 Intent Envelope 的 JSON Schema")
    serve = commands.add_parser("serve", help="在本机启动 HTTP API")
    serve.add_argument("--port", type=int, default=8765)
    return main


def dump(data) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False))


def display(intent: Envelope, as_json: bool) -> None:
    if as_json:
        dump(intent.view())
        return
    modes = {"analysis": "分析交接", "task": "任务交接", "clarify": "等待澄清", "record": "仅记录"}
    print(f"{intent.id}  v{intent.revision}  {modes[intent.mode]}")
    for item in intent.items:
        print(f"  {item.id}  {LABELS[item.kind]} · {item.quote}")
        if item.evidence_check:
            print(f"    待核实 · {item.evidence_check}")
    if intent.pending:
        item = intent.pending[0]
        print(f"\n{item.id}  {item.question}")


def revision_diff(store: Workspace, intent_id: str, from_revision: int | None, to_revision: int | None) -> dict:
    latest = store.get(intent_id)
    if to_revision is None:
        to_revision = latest.revision
    if not 1 <= to_revision <= latest.revision:
        raise IntentError(f"终点版本必须在 1 到 {latest.revision} 之间")
    if from_revision is None:
        from_revision = to_revision - 1
    if not 0 <= from_revision <= to_revision:
        raise IntentError(f"起始版本必须在 0 到 {to_revision} 之间")

    end = latest if to_revision == latest.revision else store.get(intent_id, to_revision)
    end_ids = [item.id for item in end.items]
    start_ids = end_ids if from_revision == to_revision else []
    if 0 < from_revision < to_revision:
        start_ids = [item.id for item in store.get(intent_id, from_revision).items]
    start_set, end_set = set(start_ids), set(end_ids)
    return {
        "from_revision": from_revision,
        "to_revision": to_revision,
        "added": [item_id for item_id in end_ids if item_id not in start_set],
        "removed": [item_id for item_id in start_ids if item_id not in end_set],
        "kept": [item_id for item_id in end_ids if item_id in start_set],
    }


def main(argv=None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "dispatch":
            result = dispatch(DispatchRequest(text=args.text, history=args.history, context=args.context,
                                              engine=args.engine), args.db)
            if args.json:
                dump(result)
            elif result["route"] == "ask":
                print(result["question"])
            elif result["route"] == "translate":
                print(markdown(result["handoff"]))
            else:
                print(result["text"])
                for context in [*result["history"], *result["context"]]:
                    print(f"  已有上下文 · {context}")
            return 0
        if args.command == "schema":
            dump(Envelope.model_json_schema())
            return 0
        if args.command == "serve":
            import uvicorn
            from .api import create_app
            uvicorn.run(create_app(args.db), host="127.0.0.1", port=args.port)
            return 0
        if args.command == "diff":
            try:
                diff = revision_diff(Workspace(args.db, read_only=True), args.id, args.from_revision, args.to_revision)
            except sqlite3.Error as exc:
                raise IntentError(str(exc)) from exc
            if args.json:
                dump(diff)
            else:
                print(f"版本 {diff['from_revision']} → {diff['to_revision']}")
                print(f"新增 {len(diff['added'])} 项，移除 {len(diff['removed'])} 项，保留 {len(diff['kept'])} 项")
            return 0
        store = Workspace(args.db)
        if args.command in {"translate", "answer", "correct", "propose"}:
            analysis = Analysis.model_validate_json(args.reading.read_text(encoding="utf-8")) if args.reading else None
            engine = "host" if analysis is not None else args.engine
        match args.command:
            case "prepare":
                dump(store.prepare(Preparation(text=args.text, context=args.context, intent_id=args.id,
                                               answer_to=args.answer_to, replaces=args.replace)))
                return 0
            case "translate":
                checks = Checks(contains=args.contains, excludes=args.excludes)
                intent = store.capture(Capture(text=args.text, context=args.context,
                                               checks=checks, engine=engine, analysis=analysis))
            case "show":
                intent = store.get(args.id, args.revision)
            case "answer":
                intent = store.answer(args.id, Answer(base_revision=args.base, text=args.text,
                                                      engine=engine, analysis=analysis, item_id=args.item))
            case "correct" | "propose":
                form = Replacement(base_revision=args.base, text=args.text, engine=engine,
                                   analysis=analysis, replaces=args.replace,
                                   checks=Checks.model_validate_json(args.checks.read_text(encoding="utf-8"))
                                   if args.checks else None)
                if args.command == "propose":
                    dump(store.propose(args.id, form))
                    return 0
                intent = store.correct(args.id, form)
            case "approve":
                intent = store.approve(args.id, args.proposal)
            case "handoff":
                packet = task_packet(store.get(args.id))
                if args.json:
                    dump(packet)
                else:
                    print(markdown(packet))
                return 0
            case "history":
                dump(store.history(args.id))
                return 0
            case "verify":
                with args.file.open(encoding="utf-8", newline="") as artifact:
                    text = artifact.read(1_000_001)
                report = store.verify(args.id, Delivery(revision=args.revision, text=text))
                dump(report)
                return int(report["status"] == "checks_failed")
        display(intent, args.json)
    except (IntentError, ModelUnavailable, ValidationError, OSError, UnicodeError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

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
from .profile import Profile, RuleDraft, list_blueprints
from .project import ProjectAssessment, ProjectStart, Projects
from .quality import review_artifact
from .review import review_guide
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
    review = commands.add_parser("review", help="查看审查方法或直接检查交付文本")
    review.add_argument("method", nargs="?", help="方法 ID；省略时列出全部方法目录")
    review.add_argument("--file", type=Path, help="只读检查 UTF-8 交付文本")
    review.add_argument("--request", help="生成这份交付物的原话")
    review.add_argument("--json", action="store_true", help="输出 JSON")
    profile = commands.add_parser("profile", help="管理个人/项目长期偏好、渐进式技术栈蓝图与纠偏候选")
    profile_sub = profile.add_subparsers(dest="profile_action", required=True)
    p_list = profile_sub.add_parser("list", help="查看生效规则与历史")
    p_list.add_argument("--project", help="可选项目 ID")
    p_list.add_argument("--all", action="store_true", help="包含历史已替代与已作废规则")
    p_list.add_argument("--json", action="store_true")
    p_bp = profile_sub.add_parser("blueprints", help="查看可选渐进式技术栈蓝图")
    p_bp.add_argument("name", nargs="?", help="蓝图名，例如 indie_saas")
    p_bp.add_argument("--json", action="store_true")
    p_adopt = profile_sub.add_parser("adopt", help="采纳一套渐进式技术栈蓝图")
    p_adopt.add_argument("name")
    p_adopt.add_argument("--scope", default="global")
    p_adopt.add_argument("--notes", help="补充个人约定")
    p_adopt.add_argument("--json", action="store_true")
    p_prop = profile_sub.add_parser("propose", help="提议一条带原话出处的候选长期规则")
    p_prop.add_argument("statement")
    p_prop.add_argument("--category", choices=("stack", "boundary", "style", "workflow", "vocabulary"), required=True)
    p_prop.add_argument("--source", action="append", required=True, help="原话出处，可重复")
    p_prop.add_argument("--scope", default="global")
    p_prop.add_argument("--supersedes", help="可选，替代旧规则 ID")
    p_prop.add_argument("--json", action="store_true")
    p_conf = profile_sub.add_parser("confirm", help="确认并激活一条候选规则")
    p_conf.add_argument("rule_id")
    p_conf.add_argument("--supersedes", help="可选，替代旧规则 ID")
    p_conf.add_argument("--json", action="store_true")
    p_rev = profile_sub.add_parser("revoke", help="作废一条不再适用的规则")
    p_rev.add_argument("rule_id")
    p_rev.add_argument("--reason")
    p_rev.add_argument("--json", action="store_true")
    p_scan = profile_sub.add_parser("scan", help="扫描历史澄清与纠偏记录，提取可沉淀的候选习惯")
    p_scan.add_argument("--json", action="store_true")
    projects = commands.add_parser("projects", help="列出当前库中的项目，可按工作区文件夹路径过滤")
    projects.add_argument("--workspace", help="可选，按绑定的项目文件夹路径过滤")
    projects.add_argument("--json", action="store_true")
    start = commands.add_parser("project-start", help="根据本轮意图和调研评估登记首版任务")
    start.add_argument("id", help="已交接的意图编号")
    start.add_argument("--revision", type=int, required=True)
    start.add_argument("--assessment", type=Path, required=True, help="宿主填写的调研评估 JSON 文件")
    start.add_argument("--name")
    start.add_argument("--workspace")
    start.add_argument("--json", action="store_true")
    current = commands.add_parser("project-handoff", help="查看项目当前任务和验收")
    current.add_argument("id", help="项目编号")
    current.add_argument("--json", action="store_true", help="输出完整交接 JSON")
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
                if result.get("available_analysis"):
                    print(markdown(result["available_analysis"]))
                if reply := result.get("reply_to"):
                    print(f"{reply['intent_id']}  v{reply['revision']}  {reply['item_id']}")
                print(result["question"])
            elif result["route"] == "translate":
                print(markdown(result["handoff"]))
            else:
                print(result["text"])
                for context in [*result["history"], *result["context"]]:
                    print(f"  已有上下文 · {context}")
                for preference in result["handoff"].get("active_preferences", []):
                    print(f"  已确认偏好 · {preference['statement']}")
            return 0
        if args.command == "schema":
            dump(Envelope.model_json_schema())
            return 0
        if args.command == "review":
            if args.file:
                if args.method:
                    raise IntentError("请选择审查方法或 --file 交付文本中的一项")
                with args.file.open(encoding="utf-8", newline="") as artifact:
                    report = review_artifact(artifact.read(1_000_001), request=args.request or "")
                if args.json:
                    dump(report)
                else:
                    for issue in report["findings"]:
                        print(f"第 {issue['line']} 行 · {issue['reason']} {issue['suggestion']}")
                    if report["truncated"]:
                        print("已达到本次提示上限。")
                    if not report["findings"]:
                        print("未发现明显重复。")
                return 0
            if args.request is not None:
                raise IntentError("--request 需与 --file 一起使用")
            guide = review_guide(args.method)
            if args.json:
                dump(guide)
            elif "methods" in guide:
                print(guide["instruction"])
                for row in guide["methods"]:
                    print(f"  {row['id']:<14} {row['title']} · {row['when']}")
            else:
                print(f"{guide['id']} · {guide['title']}\n{guide['when']}")
                for step in guide["checks"]:
                    print(f"  - {step}")
            return 0
        if args.command == "profile":
            action = args.profile_action
            if action == "blueprints":
                data = list_blueprints(args.name)
                if args.json:
                    dump(data)
                elif "blueprints" in data:
                    print(data["note"])
                    for bp in data["blueprints"]:
                        print(f"  {bp['name']:<14} {bp['title']} · {bp['summary']}")
                else:
                    print(f"{data['name']} · {data['title']}\n{data['summary']}")
                    for stage in data["stages"].values():
                        print(f"\n[{stage['title']}]")
                        for role, tech in stage["stack"].items():
                            print(f"  - {role}: {tech}")
                    if data.get("guardrails"):
                        print("\n使用边界")
                        for boundary in data["guardrails"]:
                            print(f"  - {boundary}")
                return 0
            if action in {"list", "scan"}:
                prof = Profile(args.db, read_only=True)
                data = (prof.scan_candidates() if action == "scan" else
                        prof.snapshot(project_id=args.project, include_history=args.all))
                dump(data)
                return 0
            prof = Profile(args.db)
            if action == "adopt":
                dump(prof.adopt_blueprint(args.name, scope=args.scope, custom_notes=args.notes))
            elif action == "propose":
                dump(prof.propose(RuleDraft(category=args.category, statement=args.statement,
                                            scope=args.scope, source_quotes=args.source,
                                            supersedes=args.supersedes)))
            elif action == "confirm":
                dump(prof.confirm(args.rule_id, supersedes=args.supersedes))
            elif action == "revoke":
                dump(prof.revoke(args.rule_id, reason=args.reason))
            return 0
        if args.command == "project-start":
            assessment = ProjectAssessment.model_validate_json(args.assessment.read_text(encoding="utf-8"))
            form = ProjectStart(intent_id=args.id, revision=args.revision, assessment=assessment,
                                name=args.name, workspace_root=args.workspace)
            project = Projects(args.db).start(form)
            if args.json:
                dump(project)
            else:
                print(f"{project['project_id']}  v{project['revision']}  {assessment.first_release}")
            return 0
        if args.command == "project-handoff":
            packet = Projects(args.db, read_only=True).handoff(args.id)
            if args.json:
                dump(packet)
            else:
                print(f"{packet['project_id']}  v{packet['revision']}  {packet.get('name', '')}".rstrip())
                for task in packet["tasks"]:
                    print(f"{task['id']} · {task['description']}")
                    for check in task["acceptance"]:
                        print(f"  {check['id']} · {check['description']}")
                brief = packet.get("project_brief", {})
                limits = [item["quote"] for item in packet["boundaries"]]
                limits.extend(brief.get("constraints", []))
                for limit in dict.fromkeys(limits):
                    print(f"限制 · {limit}")
                for later in dict.fromkeys(brief.get("deferred", [])):
                    print(f"延期 · {later}")
                for held in packet.get("held_tasks", []):
                    print(f"暂停 · {held['id']}")
                if not packet["tasks"]:
                    print("当前没有可执行的待办。")
            return 0
        if args.command == "projects":
            rows = Projects(args.db, read_only=True).list(workspace_root=args.workspace)
            if args.json:
                dump(rows)
            elif not rows:
                print("暂无匹配的项目。")
            else:
                for row in rows:
                    label = row["name"] or "(未命名)"
                    folder = row["workspace_root"] or "(未绑定目录)"
                    print(f"  {row['project_id']}  v{row['revision']}  {label}  [{folder}]  active={row['active_tasks']}")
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
    except (IntentError, ModelUnavailable, ValidationError, OSError, UnicodeError, sqlite3.Error) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

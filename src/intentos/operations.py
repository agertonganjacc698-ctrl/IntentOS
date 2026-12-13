"""Language signals for requested operations, their targets and confirmation."""

import re


OPERATION = r"^(?:(?:先|然后|再|接着|随后|最后|请|去|给我)\s*)*(?:(?:把|将).{1,32})?(?:提取|提炼|下载|克隆|汇总|归档|排版|核对|打包|整理|起草|编写|提交|发布)"
ACTION = r"修好|修复|修改|编辑|重构|改写|起草|撰写|实现|执行|写(?:出|入|一份|一段|个|代码)|做一个|搭(?:建)?|开发|更新|导出|生成|整理成|翻译|改(?:成|为|一下|回去|造)|加(?:入|上)|添加|创建|删除|接入|集成|部署|配置|美化|润色|调整|弄(?:得|成|一下|高|好)?|帮我.{0,16}(?:改|做|写|修|接|弄|配|搭)|\b(?:fix|build|write|create|update|export|translate|summari[sz]e|implement|add|integrate|deploy|polish|refactor)\b"

HIGH_BLAST_RADIUS = (
    r"数据库迁移|跑(?:一下)?迁移|删(?:除|掉)(?:旧)?表|清空(?:生产|测试|线上)?(?:数据库|数据表)|(?:数据库|数据表)(?:全部)?清空|批量(?:重构|替换|删除|修改)|全(?:项目|仓库|库)(?:重构|替换|改造)"
    r"|(?:发布|部署)(?:到|至)?(?:生产|线上)|直接(?:上线|部署|发布)|强制推送|\b(?:drop\s+table|force\s+push|reset\s+--hard|db\s+migrate|production\s+deploy|deploy\s+to\s+production)\b"
)
CONFIRM_EXECUTION = re.compile(
    r"(?:我|用户)?(?:已(?:经)?)?(?:确认执行|同意执行|批准执行|按计划执行|按已确认的计划执行)"
    r"|(?:I )?(?:approve|confirm) execution", re.I)
PREVIEW = r"^(?:请|先|只|仅|做|用)*(?:出方案|看计划|给方案|预演|模拟|dry[- ]?run)|\bdry[- ]run\s+only\b"

# The subject may precede the verb. Identify the write and target separately
# so modality ("must", "first") never changes the effect of an operation.
WRITE = re.compile(
    r"改|修复|更新|编辑|重构|删除|实现|替换|写|新增|创建|移除|添加|调整|覆盖|清空|保存|落盘|导出到"
    r"|\b(?:edit|change|update|modify|refactor|fix|delete|remove|overwrite|write|save|create|replace)\b", re.I)
CODE_TARGET = re.compile(
    r"代码|源码|组件|函数|脚本|依赖|接口|程序|\b(?:code|components?|functions?|scripts?)\b"
    r"|\.(?:py|tsx?|jsx?|[cm]js|vue|svelte|go|rs|java|c|cpp|h|swift|rb|sh|css|html|sql)(?![a-z0-9])", re.I)
FILE_TARGET = re.compile(
    r"文件|目录|保存到|写入|落盘|覆盖|导出到|\bfiles?\b|[/\\][\w.-]+|[\w-]+\.[a-z][a-z0-9]{0,14}(?![a-z0-9])", re.I)


_NO_EDIT = r"(?:别|不要|禁止|不能|先不|暂不|不许|不得|无需|不)(?:再|去)?(?:动|改动?|修改|更改|编辑|碰)"
_TARGET_LIMIT = re.compile(
    rf"^(?:但(?:是)?|请|先|本轮|这次|暂时)*(?:{_NO_EDIT}\s*(?P<after>.+?)|(?P<before>.+?)\s*{_NO_EDIT})(?:了|吧)?$"
)


def protected_target(quote: str) -> str | None:
    match = _TARGET_LIMIT.fullmatch(quote)
    if match:
        return (match["after"] or match["before"]).strip(" \t`'\"「」“”")
    return None


def mentions_target(quote: str, target: str) -> bool:
    # Keep a file's base name distinct from prefixes such as myapp.py.
    if target.isascii():
        return bool(re.search(rf"(?<![a-z0-9_.-]){re.escape(target)}(?![a-z0-9_.-])", quote, re.I))
    return target in quote

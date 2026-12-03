"""计划文本格式的解析与保存。

格式与 NekoClick 1.x 兼容：操作以空格分隔，每个操作形如 ``cl(100,200)``。
额外支持：
- 换行、制表符等任意空白；
- 参数内的空格（``cl(100, 200)``）；
- 以 ``#`` 开头的行内注释；
- 命令字大小写不敏感。
"""

from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path

from .model import MAX_OPERATIONS, Operation, OperationError, Plan

__all__ = [
    "PlanFormatError",
    "dumps",
    "loads",
    "save",
    "load",
    "PLAN_FILE_TYPES",
]

PLAN_FILE_TYPES = (
    ("NekoClick 计划", "*.txt"),
    ("所有文件", "*.*"),
)

# 命令字 + 括号参数；参数内不允许再出现括号
_OPERATION_RE = re.compile(r"([A-Za-z]{2})\s*\(\s*([^()]*?)\s*\)")


class PlanFormatError(ValueError):
    """计划文本无法解析。"""


def _strip_comments(text: str) -> str:
    """去掉 ``#`` 到行尾的注释（计划文本中不会出现 #）。"""
    return "\n".join(line.split("#", 1)[0] for line in text.splitlines())


def loads(text: str) -> Plan:
    """把计划文本解析为 :class:`Plan`。"""
    if text is None:
        raise PlanFormatError("计划内容为空")
    cleaned = _strip_comments(text)
    matches = list(_OPERATION_RE.finditer(cleaned))
    if not matches:
        if cleaned.strip():
            raise PlanFormatError("没有识别到任何操作，请检查格式，例如 cl(100,200)")
        raise PlanFormatError("计划内容为空")

    # 检查括号外的残余字符，帮助用户定位拼写错误
    consumed = 0
    for match in matches:
        gap = cleaned[consumed : match.start()].strip()
        if gap:
            raise PlanFormatError(f"无法识别的内容：{gap[:30]!r}")
        consumed = match.end()
    trailing = cleaned[consumed:].strip()
    if trailing:
        raise PlanFormatError(f"无法识别的内容：{trailing[:30]!r}")

    if len(matches) > MAX_OPERATIONS:
        raise PlanFormatError(f"操作数量超过上限（{MAX_OPERATIONS}）")

    plan = Plan()
    for index, match in enumerate(matches, start=1):
        command = match.group(1)
        raw_arguments = match.group(2)
        arguments = raw_arguments.split(",") if raw_arguments.strip() else []
        try:
            operation = Operation.from_text(command, arguments)
        except OperationError as exc:
            raise PlanFormatError(f"第 {index} 个操作 “{match.group(0)}”：{exc}") from exc
        plan.operations.append(operation)
    return plan


def dumps(plan: Plan) -> str:
    """把计划序列化为单行文本（末尾不含换行）。"""
    return plan.to_text()


def save(plan: Plan, path: str | Path) -> Path:
    """原子地保存计划到文件，返回实际路径。"""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = dumps(plan) + "\n"
    handle, temp_name = tempfile.mkstemp(
        prefix="plan-", suffix=".tmp", dir=str(target.parent)
    )
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
        os.replace(temp_name, target)
    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise
    return target


def load(path: str | Path) -> Plan:
    """读取并解析计划文件。"""
    target = Path(path)
    try:
        text = target.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        text = target.read_text(encoding="gbk", errors="replace")
    except OSError as exc:
        raise PlanFormatError(f"无法读取文件：{exc}") from exc
    return loads(text)

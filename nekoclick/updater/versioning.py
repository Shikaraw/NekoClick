"""语义化版本解析与比较。

支持 ``0.1.0``、``v0.1.0``、``1.2.3-beta.1`` 这类常见标签形式；
预发布版本永远小于同号正式版本。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import total_ordering

_VERSION_RE = re.compile(
    r"^[vV]?(?P<major>\d+)(?:\.(?P<minor>\d+))?(?:\.(?P<patch>\d+))?"
    r"(?:-(?P<pre>[0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?$"
)


class InvalidVersion(ValueError):
    """无法解析的版本号。"""


@total_ordering
@dataclass(frozen=True)
class Version:
    major: int
    minor: int = 0
    patch: int = 0
    pre: tuple[str, ...] = ()

    def __str__(self) -> str:
        base = f"{self.major}.{self.minor}.{self.patch}"
        return base + (f"-{'.'.join(self.pre)}" if self.pre else "")

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Version):
            return NotImplemented
        return (self.major, self.minor, self.patch, self.pre) == (
            other.major,
            other.minor,
            other.patch,
            other.pre,
        )

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Version):
            return NotImplemented
        if (self.major, self.minor, self.patch) != (
            other.major,
            other.minor,
            other.patch,
        ):
            return (self.major, self.minor, self.patch) < (
                other.major,
                other.minor,
                other.patch,
            )
        return _compare_prerelease(self.pre, other.pre)


def _compare_prerelease(left: tuple[str, ...], right: tuple[str, ...]) -> bool:
    """left < right 吗？（遵循 SemVer 的预发布比较规则）"""
    if not left and not right:
        return False
    if not left:  # 正式版 > 任何预发布
        return False
    if not right:
        return True
    for a, b in zip(left, right, strict=False):
        if a == b:
            continue
        a_num, b_num = a.isdigit(), b.isdigit()
        if a_num and b_num:
            return int(a) < int(b)
        if a_num != b_num:
            return a_num  # 数字标识符优先级低于字母
        return a < b
    return len(left) < len(right)


def parse_version(text: str) -> Version:
    """解析版本号，失败抛出 :class:`InvalidVersion`。"""
    if text is None:
        raise InvalidVersion("版本号为空")
    match = _VERSION_RE.match(str(text).strip())
    if not match:
        raise InvalidVersion(f"无法解析版本号：{text!r}")
    pre_raw = match.group("pre")
    pre = tuple(part for part in (pre_raw or "").split(".") if part)
    return Version(
        int(match.group("major")),
        int(match.group("minor") or 0),
        int(match.group("patch") or 0),
        pre,
    )


def normalize_version(text: str) -> str:
    """去掉前缀 v 并规范化，例如 ``v0.1.0`` -> ``0.1.0``。"""
    return str(parse_version(text))


def is_newer(candidate: str, current: str) -> bool:
    """candidate 是否比 current 更新。"""
    return parse_version(candidate) > parse_version(current)

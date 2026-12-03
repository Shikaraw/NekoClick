"""NekoClick 版本与应用元信息（唯一事实来源）。

打包脚本、更新检查、关于窗口都从这里读取版本号，避免多处硬编码不一致。
"""

from __future__ import annotations

APP_NAME = "NekoClick"
APP_DESCRIPTION = "轻量级自动鼠标点击器"

# 语义化版本：发布时只改这里，并同步 CHANGELOG.md / 打 tag
__version__ = "0.1.0"

# GitHub 仓库（同时用于更新检查与发布页）
GITHUB_OWNER = "Shikaraw"
GITHUB_REPO = f"{GITHUB_OWNER}/{APP_NAME}"
GITHUB_URL = f"https://github.com/{GITHUB_REPO}"
RELEASES_URL = f"{GITHUB_URL}/releases"
LATEST_RELEASE_PAGE = f"{RELEASES_URL}/latest"
UPDATE_MANIFEST_URL = (
    f"https://raw.githubusercontent.com/{GITHUB_REPO}/main/update/version.json"
)

# 发布资源命名约定（CI 与更新器共用）
WINDOWS_ASSET_PREFIX = "NekoClick-Setup-"
ANDROID_ASSET_PREFIX = "NekoClick-"

# 版权信息
COPYRIGHT = "Copyright (c) 2026 Shikaraw"
LICENSE_NAME = "GPL-3.0"


def version_tuple() -> tuple[int, ...]:
    """返回可用于 Windows 文件版本资源的整数元组，例如 (0, 1, 0, 0)。"""
    parts: list[int] = []
    for chunk in __version__.split("-")[0].split("."):
        digits = "".join(ch for ch in chunk if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    while len(parts) < 4:
        parts.append(0)
    return tuple(parts[:4])

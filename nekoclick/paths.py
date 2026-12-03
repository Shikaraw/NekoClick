"""应用数据目录与资源定位。

开发环境与 PyInstaller 冻结环境的资源路径不同，统一由本模块处理；
同时支持 ``NEKOCLICK_HOME`` 环境变量重定向数据目录（测试用）。
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

APP_DIR_NAME = "NekoClick"


def app_data_dir() -> Path:
    """返回可写的用户数据目录（Windows 下为 %APPDATA%\\NekoClick）。"""
    override = os.environ.get("NEKOCLICK_HOME")
    if override:
        return Path(override).expanduser()

    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        base = str(Path.home() / "Library" / "Application Support")
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / APP_DIR_NAME


def ensure_app_data_dir() -> Path:
    path = app_data_dir()
    path.mkdir(parents=True, exist_ok=True)
    return path


def settings_path() -> Path:
    return app_data_dir() / "settings.json"


def log_path() -> Path:
    return app_data_dir() / "nekoclick.log"


def update_cache_dir() -> Path:
    path = app_data_dir() / "updates"
    path.mkdir(parents=True, exist_ok=True)
    return path


def resource_path(name: str) -> Path:
    """定位随程序分发的资源文件（图标等）。"""
    candidates: list[Path] = []
    frozen_root = getattr(sys, "_MEIPASS", None)
    if frozen_root:
        candidates.append(Path(frozen_root) / "nekoclick" / "resources" / name)
        candidates.append(Path(frozen_root) / "resources" / name)
    here = Path(__file__).resolve().parent
    candidates.append(here / "resources" / name)
    candidates.append(here.parent / "assets" / name)
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return candidates[0]

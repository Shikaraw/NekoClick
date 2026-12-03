"""安装包启动与运行环境判断。"""

from __future__ import annotations

import os
import subprocess
import sys
import webbrowser
from pathlib import Path

from ..paths import update_cache_dir


def is_frozen() -> bool:
    """是否运行在 PyInstaller 打包后的安装版中。"""
    return bool(getattr(sys, "frozen", False))


def supports_self_update() -> bool:
    """开发环境下不自动覆盖自身，只提供发布页跳转。"""
    return is_frozen()


def update_dir() -> Path:
    return update_cache_dir()


def launch_installer(path: str | Path) -> None:
    """静默启动下载好的安装程序，并在安装完成后自行退出。

    Inno Setup 支持的命令行参数：
    ``/SILENT`` 不显示向导，``/CLOSEAPPLICATIONS`` 关闭占用文件的程序，
    ``/NORESTART`` 禁止自动重启系统。
    """
    installer = Path(path)
    if not installer.is_file():
        raise FileNotFoundError(f"安装程序不存在：{installer}")
    with installer.open("rb") as stream:
        if stream.read(2) != b"MZ":
            raise ValueError("下载的文件不是有效的 Windows 可执行文件")
    subprocess.Popen(
        [
            str(installer),
            "/SILENT",
            "/SUPPRESSMSGBOXES",
            "/CLOSEAPPLICATIONS",
            "/NORESTART",
        ],
        close_fds=True,
        cwd=str(installer.parent),
    )


def open_release_page(url: str) -> None:
    webbrowser.open(url, new=2)


def executable_path() -> Path:
    """当前可执行文件（打包后）或项目根目录（开发时）。"""
    if is_frozen():
        return Path(sys.executable)
    return Path(__file__).resolve().parents[2]


def current_platform() -> str:
    return "windows" if os.name == "nt" else sys.platform

"""更新提示对话框：展示版本说明、下载进度与安装入口。"""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from collections.abc import Callable
from pathlib import Path
from tkinter import messagebox, ttk

from ..ui import theme
from ..ui.dialogs import _BaseDialog
from ..ui.widgets import HoverButton
from ..version import __version__
from .client import AssetDownloader, CheckResult, DownloadCancelled
from .installer import (
    launch_installer,
    open_release_page,
    supports_self_update,
    update_dir,
)

_MB = 1024 * 1024


class UpdateDialog(_BaseDialog):
    """发现新版本后的交互窗口。

    - 展示当前/最新版本与更新说明；
    - 下载安装包（带进度、可取消、校验 SHA-256）；
    - 安装完成后退出应用。
    """

    def __init__(
        self,
        parent: tk.Misc,
        result: CheckResult,
        *,
        on_quit: Callable[[], None] | None = None,
    ):
        super().__init__(parent, "检查更新", 600, 560)
        self.result = result
        self.release = result.release
        self.asset = result.asset
        self._on_quit = on_quit
        self._queue: queue.Queue = queue.Queue()
        self._cancel = threading.Event()
        self._downloaded: Path | None = None
        self._thread: threading.Thread | None = None
        self._state = "idle"
        self._build()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # -- UI ----------------------------------------------------------------
    def _build(self) -> None:
        release = self.release
        assert release is not None

        header = tk.Frame(self, bg=theme.BG)
        header.pack(fill="x", padx=26, pady=(20, 6))
        tk.Label(
            header,
            text="发现新版本",
            bg=theme.BG,
            fg=theme.TEXT,
            font=theme.ui_font(16, True),
            anchor="w",
        ).pack(fill="x")
        direction = f"v{__version__}  →  v{release.version}"
        tk.Label(
            header,
            text=direction,
            bg=theme.BG,
            fg=theme.ACCENT,
            font=theme.mono_font(11, True),
            anchor="w",
        ).pack(fill="x", pady=(4, 0))
        tk.Label(
            header,
            text=f"来源：{release.source}",
            bg=theme.BG,
            fg=theme.TEXT_FAINT,
            font=theme.ui_font(8),
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

        notes_frame = tk.Frame(self, bg=theme.BORDER, padx=1, pady=1)
        notes_frame.pack(fill="both", expand=True, padx=26, pady=8)
        notes = tk.Text(
            notes_frame,
            wrap="word",
            font=theme.ui_font(9),
            bg=theme.CARD,
            fg=theme.TEXT,
            relief="flat",
            padx=14,
            pady=10,
            height=12,
            spacing3=3,
        )
        scrollbar = ttk.Scrollbar(
            notes_frame, orient="vertical", command=notes.yview, style="Neko.TScrollbar"
        )
        notes.configure(yscrollcommand=scrollbar.set)
        notes.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        content = (release.notes or "").strip() or "该版本未提供更新说明。"
        notes.insert("1.0", content)
        notes.configure(state="disabled")

        self._progress = ttk.Progressbar(
            self,
            orient="horizontal",
            mode="determinate",
            maximum=100,
            style="Neko.Horizontal.TProgressbar",
            length=548,
        )
        self._progress.pack(fill="x", padx=26, pady=(4, 2))

        self._status = tk.Label(
            self,
            text=self._idle_status(),
            bg=theme.BG,
            fg=theme.TEXT_MUTED,
            font=theme.ui_font(9),
            anchor="w",
        )
        self._status.pack(fill="x", padx=26)

        buttons = tk.Frame(self, bg=theme.BG)
        buttons.pack(fill="x", padx=26, pady=(12, 20))
        self._install_button = HoverButton(
            buttons,
            "下载并安装" if self.asset else "打开发布页",
            self._primary_action,
            kind="primary",
        )
        self._install_button.pack(side="left")
        HoverButton(
            buttons, "打开发布页", self._open_page, kind="ghost", bold=False
        ).pack(side="left", padx=8)
        HoverButton(buttons, "稍后", self._on_close, kind="ghost", bold=False).pack(
            side="right"
        )

        if self.asset is None:
            self._install_button.set_text("打开发布页")
        elif not supports_self_update():
            self._status.configure(
                text="当前为源码运行，自动安装仅对安装版生效；可下载后手动安装。",
                fg=theme.WARNING,
            )

    def _idle_status(self) -> str:
        if self.asset is None:
            return "该版本没有适用于 Windows 的安装包，请前往发布页查看。"
        size = f"（{self.asset.size / _MB:.1f} MB）" if self.asset.size else ""
        return f"安装包：{self.asset.name}{size}"

    # -- 行为 --------------------------------------------------------------
    def _primary_action(self) -> None:
        if self._state == "ready" and self._downloaded is not None:
            self._install_downloaded()
            return
        if self.asset is None:
            self._open_page()
            return
        if self._state == "downloading":
            return
        if not supports_self_update():
            # 源码环境：仍允许下载，但提示手动安装
            pass
        self._start_download()

    def _open_page(self) -> None:
        if self.release is not None:
            open_release_page(self.release.page_url)

    def _start_download(self) -> None:
        if self.asset is None:
            return
        self._state = "downloading"
        self._cancel.clear()
        self._install_button.set_enabled(False)
        self._install_button.set_text("正在下载…")
        self._status.configure(text="正在连接下载地址…", fg=theme.TEXT_MUTED)
        self._progress["value"] = 0
        destination = update_dir() / _safe_name(self.asset.name)
        self._thread = threading.Thread(
            target=self._download_worker, args=(destination,), daemon=True
        )
        self._thread.start()
        self.after(80, self._poll)

    def _download_worker(self, destination: Path) -> None:
        assert self.asset is not None
        downloader = AssetDownloader(timeout=30)

        def progress(received: int, total: int | None) -> None:
            self._queue.put(("progress", received, total))

        try:
            path = downloader.download(
                self.asset, destination, progress=progress, cancel=self._cancel
            )
            self._queue.put(("done", path))
        except DownloadCancelled:
            self._queue.put(("cancelled",))
        except Exception as exc:  # noqa: BLE001 - 用户需要看到原因
            self._queue.put(("error", str(exc)))

    def _poll(self) -> None:
        if not self.winfo_exists():
            return
        finished = False
        while True:
            try:
                message = self._queue.get_nowait()
            except queue.Empty:
                break
            kind = message[0]
            if kind == "progress":
                _, received, total = message
                if total:
                    self._progress["value"] = min(100, received * 100 / total)
                    self._status.configure(
                        text=f"正在下载… {received / _MB:.1f} / {total / _MB:.1f} MB",
                        fg=theme.TEXT_MUTED,
                    )
                else:
                    self._status.configure(
                        text=f"正在下载… {received / _MB:.1f} MB", fg=theme.TEXT_MUTED
                    )
            elif kind == "done":
                _, path = message
                finished = True
                self._on_download_done(Path(path))
            elif kind == "cancelled":
                finished = True
                self._state = "idle"
                self._status.configure(text="下载已取消", fg=theme.TEXT_MUTED)
                self._install_button.set_enabled(True)
                self._install_button.set_text("下载并安装")
            elif kind == "error":
                finished = True
                _, text = message
                self._state = "idle"
                self._progress["value"] = 0
                self._status.configure(text=f"下载失败：{text[:160]}", fg=theme.DANGER)
                self._install_button.set_enabled(True)
                self._install_button.set_text("重试下载")
        if not finished and self._state == "downloading":
            self.after(80, self._poll)

    def _on_download_done(self, path: Path) -> None:
        self._downloaded = path
        self._state = "ready"
        self._progress["value"] = 100
        self._status.configure(text=f"下载完成：{path.name}", fg=theme.SUCCESS)
        self._install_button.set_enabled(True)
        if supports_self_update():
            self._install_button.set_text("立即安装")
            self._ask_install()
        else:
            self._install_button.set_text("下载完成（源码版需手动安装）")
            messagebox.showinfo(
                "下载完成",
                f"安装包已保存到：\n{path}\n\n源码运行模式下不会自动安装，"
                "请手动运行该安装程序。",
                parent=self,
            )

    def _ask_install(self) -> None:
        if self._downloaded is None:
            return
        if messagebox.askyesno(
            "安装更新",
            f"安装包已下载完成：\n{self._downloaded.name}\n\n"
            "是否立即安装？安装程序会关闭 NekoClick 并在完成后重新启动。",
            parent=self,
        ):
            self._install_downloaded()

    def _install_downloaded(self) -> None:
        if self._downloaded is None:
            return
        try:
            launch_installer(self._downloaded)
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("无法启动安装程序", str(exc), parent=self)
            self._status.configure(text=f"无法启动安装程序：{exc}", fg=theme.DANGER)
            return
        if self._on_quit is not None:
            self._on_quit()

    def _on_close(self) -> None:
        if self._state == "downloading":
            self._cancel.set()
            self._status.configure(text="正在取消下载…", fg=theme.TEXT_MUTED)
            self._install_button.set_enabled(False)
            self.after(300, self._force_close)
            return
        super().close()

    def _force_close(self) -> None:
        self._state = "closed"
        super().close()


def _safe_name(name: str) -> str:
    cleaned = "".join(ch for ch in name if ch.isalnum() or ch in "._-+")
    return cleaned or "NekoClick-update.exe"

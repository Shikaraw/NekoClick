"""用户设置：读写、校验与恢复默认。

设置保存在 ``%APPDATA%\\NekoClick\\settings.json``。读取时对缺失字段、类型错误
和越界值都做了容错，避免用户手动改坏配置文件后程序无法启动。
"""

from __future__ import annotations

import json
import os
import tempfile
import time
from dataclasses import asdict, dataclass, fields, replace
from pathlib import Path
from typing import Any

from .paths import settings_path

# 数值边界（同时用于 UI 校验与加载时的钳制）
MIN_STILL_SECONDS = 0.1
MAX_STILL_SECONDS = 30.0
MIN_INTERVAL_SECONDS = 0.0
MAX_INTERVAL_SECONDS = 10.0
MIN_MOVE_SECONDS = 0.0
MAX_MOVE_SECONDS = 5.0
MIN_REPEAT = 1
MAX_REPEAT = 9999

UPDATE_SOURCES = ("auto", "official", "mirror")
UPDATE_SOURCE_LABELS = {
    "auto": "自动（GitHub 直连 + 镜像回退）",
    "official": "仅 GitHub 官方",
    "mirror": "仅镜像加速",
}

# 自动检查更新的最小间隔（秒）
AUTO_CHECK_INTERVAL = 24 * 60 * 60


@dataclass
class Settings:
    """可持久化的用户设置。"""

    capture_still_seconds: float = 1.0
    operation_interval: float = 0.3
    move_duration: float = 0.2
    repeat_count: int = 1
    auto_check_updates: bool = True
    update_source: str = "auto"
    failsafe: bool = True
    last_update_check: float = 0.0
    skipped_version: str = ""
    overlay_enabled: bool = True  # 保留给桌面端托盘/悬浮入口（当前未启用）

    def copy(self) -> Settings:
        return replace(self)

    def validate(self) -> Settings:
        """返回一份钳制到合法范围的新设置对象。"""
        data = asdict(self)
        data["capture_still_seconds"] = _clamp(
            _as_float(data.get("capture_still_seconds"), 1.0),
            MIN_STILL_SECONDS,
            MAX_STILL_SECONDS,
        )
        data["operation_interval"] = _clamp(
            _as_float(data.get("operation_interval"), 0.3),
            MIN_INTERVAL_SECONDS,
            MAX_INTERVAL_SECONDS,
        )
        data["move_duration"] = _clamp(
            _as_float(data.get("move_duration"), 0.2),
            MIN_MOVE_SECONDS,
            MAX_MOVE_SECONDS,
        )
        data["repeat_count"] = int(
            _clamp(_as_int(data.get("repeat_count"), 1), MIN_REPEAT, MAX_REPEAT)
        )
        data["auto_check_updates"] = _as_bool(data.get("auto_check_updates"), True)
        data["failsafe"] = _as_bool(data.get("failsafe"), True)
        data["overlay_enabled"] = _as_bool(data.get("overlay_enabled"), True)
        source = str(data.get("update_source") or "auto").lower()
        data["update_source"] = source if source in UPDATE_SOURCES else "auto"
        data["last_update_check"] = max(
            0.0, _as_float(data.get("last_update_check"), 0.0)
        )
        data["skipped_version"] = str(data.get("skipped_version") or "")[:32]
        return Settings(**{f.name: data[f.name] for f in fields(Settings)})

    def auto_check_due(self, now: float | None = None) -> bool:
        if not self.auto_check_updates:
            return False
        now = time.time() if now is None else now
        return (now - self.last_update_check) >= AUTO_CHECK_INTERVAL


def default_settings() -> Settings:
    return Settings().validate()


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _as_float(value: Any, fallback: float) -> float:
    try:
        if isinstance(value, bool):
            raise TypeError
        return float(value)
    except (TypeError, ValueError):
        return fallback


def _as_int(value: Any, fallback: int) -> int:
    try:
        if isinstance(value, bool):
            raise TypeError
        return int(value)
    except (TypeError, ValueError):
        return fallback


def _as_bool(value: Any, fallback: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return fallback


def load_settings(path: Path | None = None) -> Settings:
    """读取设置；文件不存在或损坏时返回默认值，绝不抛异常。"""
    target = Path(path) if path is not None else settings_path()
    if not target.is_file():
        return default_settings()
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default_settings()
    if not isinstance(raw, dict):
        return default_settings()

    known = {f.name for f in fields(Settings)}
    data = {key: value for key, value in raw.items() if key in known}
    try:
        return Settings(**data).validate()
    except TypeError:
        return default_settings()


def save_settings(settings: Settings, path: Path | None = None) -> None:
    """原子写入设置 JSON，避免中途崩溃导致文件损坏。"""
    target = Path(path) if path is not None else settings_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(asdict(settings.validate()), ensure_ascii=False, indent=2)
    handle, temp_name = tempfile.mkstemp(
        prefix="settings-", suffix=".tmp", dir=str(target.parent)
    )
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(payload + "\n")
        os.replace(temp_name, target)
    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def reset_settings() -> Settings:
    return default_settings()

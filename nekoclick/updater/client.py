"""更新检查与安装包下载。

对外只暴露两个类：
- :class:`UpdateChecker`：多源探测最新版本，返回最高版本及其资产；
- :class:`AssetDownloader`：按“原始地址 -> 镜像”顺序下载，校验大小与 SHA-256。
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
import time
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from ..version import GITHUB_REPO, __version__
from .sources import (
    ReleaseAsset,
    ReleaseInfo,
    SourceError,
    build_sources,
    download_urls,
)
from .versioning import InvalidVersion, Version, parse_version

MAX_JSON_BYTES = 2 * 1024 * 1024

#: 进度回调：(已下载字节, 总字节或 None)
ProgressCallback = Callable[[int, int | None], None]

USER_AGENT = f"NekoClick/{__version__} (+https://github.com/{GITHUB_REPO})"


class UpdateError(RuntimeError):
    """更新检查或下载失败。"""


class DownloadCancelled(UpdateError):
    """用户取消了下载。"""


def fetch_json(url: str, timeout: float) -> Mapping:
    """抓取 JSON（标准库实现，支持 HTTPS）。"""
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/vnd.github+json, application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = response.read(MAX_JSON_BYTES)
    payload = json.loads(data.decode("utf-8", errors="replace"))
    if not isinstance(payload, Mapping):
        raise UpdateError("响应格式不是 JSON 对象")
    return payload


@dataclass
class CheckResult:
    """一次检查的结果。"""

    current_version: str
    release: ReleaseInfo | None = None
    update_available: bool = False
    asset: ReleaseAsset | None = None
    errors: list[tuple[str, str]] = field(default_factory=list)
    elapsed: float = 0.0

    @property
    def latest_version(self) -> str | None:
        return self.release.version if self.release else None

    def summary(self) -> str:
        if self.release is None:
            return "无法检查更新：所有更新源都不可用"
        if self.update_available:
            return f"发现新版本 v{self.release.version}（当前 v{self.current_version}）"
        return f"已是最新版本 v{self.current_version}"


class UpdateChecker:
    """依次尝试多个更新源，取版本号最高者。"""

    def __init__(
        self,
        current_version: str = __version__,
        *,
        repo: str = GITHUB_REPO,
        platform: str = "windows",
        mode: str = "auto",
        sources: list | None = None,
        timeout: float = 8.0,
        fetcher: Callable[[str, float], Mapping] = fetch_json,
    ) -> None:
        self.current_version = current_version
        self.platform = platform
        self.sources = sources if sources is not None else build_sources(mode, repo)
        self.timeout = timeout
        self._fetcher = fetcher

    def check(self, *, include_prerelease: bool = False) -> CheckResult:
        started = time.perf_counter()
        result = CheckResult(current_version=self.current_version)
        best: tuple[Version, ReleaseInfo] | None = None

        try:
            current = parse_version(self.current_version)
        except InvalidVersion:
            current = Version(0, 0, 0)

        for source in self.sources:
            try:
                release = source.fetch(self._fetcher, self.timeout)
            except (SourceError, OSError, ValueError, TypeError) as exc:
                result.errors.append((source.name, _short_error(exc)))
                continue
            except Exception as exc:  # 防御：任何源都不应让检查崩溃
                result.errors.append((source.name, _short_error(exc)))
                continue

            try:
                parsed = parse_version(release.version)
            except InvalidVersion:
                result.errors.append((source.name, f"版本号无效：{release.version}"))
                continue
            if parsed.pre and not include_prerelease:
                continue
            if best is None or parsed > best[0]:
                best = (parsed, release)

        result.elapsed = time.perf_counter() - started
        if best is None:
            return result

        version, release = best
        result.release = release
        result.asset = release.asset_for(self.platform)
        result.update_available = version > current
        return result


def _short_error(exc: BaseException) -> str:
    text = str(exc).strip() or exc.__class__.__name__
    if len(text) > 220:
        text = text[:217] + "..."
    return text


class AssetDownloader:
    """下载发布资产并做完整性校验。"""

    def __init__(
        self,
        *,
        timeout: float = 30.0,
        chunk_size: int = 64 * 1024,
        opener: Callable[[urllib.request.Request, float], object] | None = None,
    ) -> None:
        self.timeout = timeout
        self.chunk_size = chunk_size
        self._opener = opener or _open_url

    def download(
        self,
        asset: ReleaseAsset,
        destination: str | Path,
        *,
        progress: ProgressCallback | None = None,
        cancel=None,
    ) -> Path:
        """下载到 destination；失败会自动尝试镜像地址。"""
        target = Path(destination)
        target.parent.mkdir(parents=True, exist_ok=True)
        errors: list[str] = []
        urls = download_urls(asset)
        if not urls:
            raise UpdateError("更新资产缺少下载地址")

        for url in urls:
            if cancel is not None and _cancelled(cancel):
                raise DownloadCancelled("下载已取消")
            try:
                return self._download_one(url, target, asset, progress, cancel)
            except DownloadCancelled:
                raise
            except Exception as exc:
                errors.append(f"{_host_of(url)}：{_short_error(exc)}")

        detail = "\n".join(f"- {item}" for item in errors[:5])
        raise UpdateError(f"所有下载地址均失败：\n{detail}")

    # -- 内部 --------------------------------------------------------------
    def _download_one(
        self,
        url: str,
        target: Path,
        asset: ReleaseAsset,
        progress: ProgressCallback | None,
        cancel,
    ) -> Path:
        request = urllib.request.Request(
            url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"}
        )
        handle, temp_name = tempfile.mkstemp(
            prefix=target.stem + "-", suffix=".part", dir=str(target.parent)
        )
        received = 0
        digest = hashlib.sha256()
        try:
            with os.fdopen(handle, "wb") as stream:
                with self._opener(request, self.timeout) as response:
                    total = _content_length(response)
                    if total is None:
                        total = asset.size
                    while True:
                        if cancel is not None and _cancelled(cancel):
                            raise DownloadCancelled("下载已取消")
                        chunk = response.read(self.chunk_size)
                        if not chunk:
                            break
                        stream.write(chunk)
                        digest.update(chunk)
                        received += len(chunk)
                        if progress is not None:
                            progress(received, total)
            if asset.size is not None and received != asset.size:
                raise UpdateError(
                    f"文件大小不符（期望 {asset.size} 字节，实际 {received} 字节）"
                )
            if asset.sha256:
                actual = digest.hexdigest()
                if actual.lower() != asset.sha256.lower():
                    raise UpdateError(
                        f"SHA-256 校验失败（期望 {asset.sha256[:12]}…，实际 {actual[:12]}…）"
                    )
            os.replace(temp_name, target)
            return target
        except BaseException:
            try:
                os.unlink(temp_name)
            except OSError:
                pass
            raise


def _open_url(request: urllib.request.Request, timeout: float):
    return urllib.request.urlopen(request, timeout=timeout)


def _content_length(response) -> int | None:
    headers = getattr(response, "headers", None)
    if headers is None:
        return None
    value = headers.get("Content-Length")
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _cancelled(cancel) -> bool:
    if cancel is None:
        return False
    if hasattr(cancel, "is_set"):
        return bool(cancel.is_set())
    return bool(cancel())


def _host_of(url: str) -> str:
    try:
        return urllib.parse.urlsplit(url).netloc or url
    except Exception:
        return url

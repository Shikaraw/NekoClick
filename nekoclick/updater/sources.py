"""更新源：GitHub Release API 与仓库内静态清单，均支持镜像回退。

更新检查不依赖任何 SDK，只用标准库 urllib，便于打包与审计。
每个源返回统一的 :class:`ReleaseInfo`，由 :class:`UpdateChecker` 取最高版本。
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from ..version import (
    ANDROID_ASSET_PREFIX,
    GITHUB_REPO,
    UPDATE_MANIFEST_URL,
    WINDOWS_ASSET_PREFIX,
)
from .versioning import InvalidVersion, normalize_version

#: 抓取 JSON 的函数签名（url, timeout）-> dict
JsonFetcher = Callable[[str, float], Mapping]


class SourceError(RuntimeError):
    """某个更新源不可用。"""


@dataclass(frozen=True)
class ReleaseAsset:
    name: str
    url: str
    size: int | None = None
    sha256: str | None = None


@dataclass(frozen=True)
class ReleaseInfo:
    version: str
    notes: str
    page_url: str
    source: str
    assets: dict[str, ReleaseAsset] = field(default_factory=dict)

    def asset_for(self, platform: str) -> ReleaseAsset | None:
        return self.assets.get(platform)


def _platform_for_asset(name: str) -> str | None:
    lowered = name.lower()
    if lowered.startswith(WINDOWS_ASSET_PREFIX.lower()) and lowered.endswith(".exe"):
        return "windows"
    if lowered.startswith(ANDROID_ASSET_PREFIX.lower()) and lowered.endswith(".apk"):
        return "android"
    if lowered.endswith("android.apk"):
        return "android"
    return None


def _parse_digest(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    text = value.strip().lower()
    if text.startswith("sha256:"):
        text = text[len("sha256:") :]
    if len(text) == 64 and all(ch in "0123456789abcdef" for ch in text):
        return text
    return None


class GitHubReleaseSource:
    """GitHub Releases API（可指向 gh-proxy 镜像地址）。"""

    def __init__(self, repo: str = GITHUB_REPO, *, api_base: str = "https://api.github.com", label: str = "GitHub API") -> None:
        self.repo = repo
        self.api_base = api_base.rstrip("/")
        self.label = label

    @property
    def name(self) -> str:
        return self.label

    @property
    def url(self) -> str:
        return f"{self.api_base}/repos/{self.repo}/releases/latest"

    def fetch(self, fetch_json: JsonFetcher, timeout: float) -> ReleaseInfo:
        try:
            payload = fetch_json(self.url, timeout)
        except Exception as exc:
            raise SourceError(str(exc) or type(exc).__name__) from exc

        if not isinstance(payload, Mapping):
            raise SourceError("响应不是 JSON 对象")
        tag = payload.get("tag_name")
        if not tag:
            raise SourceError("响应缺少 tag_name")
        try:
            version = normalize_version(str(tag))
        except InvalidVersion as exc:
            raise SourceError(str(exc)) from exc

        assets: dict[str, ReleaseAsset] = {}
        raw_assets = payload.get("assets") or []
        if isinstance(raw_assets, list):
            for item in raw_assets:
                if not isinstance(item, Mapping):
                    continue
                name = str(item.get("name") or "")
                url = str(item.get("browser_download_url") or "")
                if not name or not url:
                    continue
                platform = _platform_for_asset(name)
                if platform is None or platform in assets:
                    continue
                size = item.get("size")
                assets[platform] = ReleaseAsset(
                    name=name,
                    url=url,
                    size=int(size) if isinstance(size, (int, float)) else None,
                    sha256=_parse_digest(item.get("digest")),
                )

        return ReleaseInfo(
            version=version,
            notes=str(payload.get("body") or ""),
            page_url=str(payload.get("html_url") or f"https://github.com/{self.repo}/releases"),
            source=self.name,
            assets=assets,
        )


class ManifestSource:
    """仓库内的静态清单（jsDelivr / Raw / gh-proxy Raw）。"""

    def __init__(self, url: str = UPDATE_MANIFEST_URL, *, label: str = "静态清单") -> None:
        self.manifest_url = url
        self.label = label

    @property
    def name(self) -> str:
        return self.label

    def fetch(self, fetch_json: JsonFetcher, timeout: float) -> ReleaseInfo:
        try:
            payload = fetch_json(self.manifest_url, timeout)
        except Exception as exc:
            raise SourceError(str(exc) or type(exc).__name__) from exc

        if not isinstance(payload, Mapping):
            raise SourceError("响应不是 JSON 对象")
        raw_version = payload.get("version")
        if not raw_version:
            raise SourceError("清单缺少 version 字段")
        try:
            version = normalize_version(str(raw_version))
        except InvalidVersion as exc:
            raise SourceError(str(exc)) from exc

        assets: dict[str, ReleaseAsset] = {}
        raw_assets = payload.get("assets") or {}
        if isinstance(raw_assets, Mapping):
            for platform in ("windows", "android"):
                item = raw_assets.get(platform)
                if not isinstance(item, Mapping):
                    continue
                url = str(item.get("url") or "")
                name = str(item.get("name") or "")
                if not url:
                    continue
                size = item.get("size")
                assets[platform] = ReleaseAsset(
                    name=name or url.rsplit("/", 1)[-1],
                    url=url,
                    size=int(size) if isinstance(size, (int, float)) else None,
                    sha256=_parse_digest(item.get("sha256")),
                )

        return ReleaseInfo(
            version=version,
            notes=str(payload.get("notes") or ""),
            page_url=str(payload.get("page_url") or f"https://github.com/{GITHUB_REPO}/releases"),
            source=self.name,
            assets=assets,
        )


def mirror_urls(url: str) -> list[str]:
    """为一个 GitHub 地址生成镜像候选（保持顺序、去重）。"""
    candidates: list[str] = []
    if url.startswith("https://github.com/"):
        candidates.append("https://gh-proxy.com/" + url)
        candidates.append("https://ghfast.top/" + url)
    elif url.startswith("https://raw.githubusercontent.com/"):
        candidates.append("https://gh-proxy.com/" + url)
        candidates.append("https://ghfast.top/" + url)
        candidates.append("https://cdn.jsdelivr.net/" + _jsdelivr_path(url))
    elif url.startswith("https://api.github.com/"):
        # gh-proxy 支持 API 代理；ghfast 不支持 API，故不生成
        candidates.append("https://gh-proxy.com/" + url)
    seen: set[str] = set()
    unique: list[str] = []
    for candidate in candidates:
        if candidate not in seen and candidate != url:
            seen.add(candidate)
            unique.append(candidate)
    return unique


def _jsdelivr_path(raw_url: str) -> str:
    """raw.githubusercontent.com/<owner>/<repo>/<branch>/<path> -> gh/<owner>/<repo>@<branch>/<path>"""
    remainder = raw_url[len("https://raw.githubusercontent.com/") :]
    parts = remainder.split("/")
    if len(parts) < 4:
        return ""
    owner, repo, branch = parts[0], parts[1], parts[2]
    path = "/".join(parts[3:])
    return f"gh/{owner}/{repo}@{branch}/{path}"


def download_urls(asset: ReleaseAsset) -> list[str]:
    """资产下载候选：优先镜像（国内网络更稳），原始地址兜底。"""
    urls = mirror_urls(asset.url)
    urls.append(asset.url)
    return [url for url in urls if url]


def build_sources(mode: str = "auto", repo: str = GITHUB_REPO) -> list:
    """按用户偏好构建有序更新源列表。"""
    official = [
        GitHubReleaseSource(repo, label="GitHub API"),
        ManifestSource(
            f"https://raw.githubusercontent.com/{repo}/main/update/version.json",
            label="GitHub Raw 清单",
        ),
    ]
    mirrors = [
        GitHubReleaseSource(
            repo,
            api_base="https://gh-proxy.com/https://api.github.com",
            label="gh-proxy API 镜像",
        ),
        ManifestSource(
            f"https://cdn.jsdelivr.net/gh/{repo}@main/update/version.json",
            label="jsDelivr 清单镜像",
        ),
        ManifestSource(
            f"https://gh-proxy.com/https://raw.githubusercontent.com/{repo}/main/update/version.json",
            label="gh-proxy 清单镜像",
        ),
    ]
    if mode == "official":
        return official
    if mode == "mirror":
        return mirrors
    # auto：镜像优先，直连兜底（国内网络更常见的实际顺序）
    return [mirrors[0], mirrors[1], mirrors[2], official[0], official[1]]

"""自动更新子系统。

模块结构：
- :mod:`.versioning`：语义化版本解析与比较；
- :mod:`.sources`：GitHub Release API / 静态清单 / 镜像地址构造；
- :mod:`.client`：多源检查与带校验的下载；
- :mod:`.installer`：启动安装程序；
- :mod:`.dialog`：Tk 对话框（仅 UI 使用）。
"""

from .client import (
    AssetDownloader,
    CheckResult,
    DownloadCancelled,
    UpdateChecker,
    UpdateError,
    fetch_json,
)
from .installer import (
    current_platform,
    is_frozen,
    launch_installer,
    open_release_page,
    supports_self_update,
    update_dir,
)
from .sources import (
    GitHubReleaseSource,
    ManifestSource,
    ReleaseAsset,
    ReleaseInfo,
    SourceError,
    build_sources,
    download_urls,
    mirror_urls,
)
from .versioning import InvalidVersion, Version, is_newer, normalize_version, parse_version

__all__ = [
    "AssetDownloader",
    "CheckResult",
    "DownloadCancelled",
    "UpdateChecker",
    "UpdateError",
    "fetch_json",
    "current_platform",
    "is_frozen",
    "launch_installer",
    "open_release_page",
    "supports_self_update",
    "update_dir",
    "GitHubReleaseSource",
    "ManifestSource",
    "ReleaseAsset",
    "ReleaseInfo",
    "SourceError",
    "build_sources",
    "download_urls",
    "mirror_urls",
    "InvalidVersion",
    "Version",
    "is_newer",
    "normalize_version",
    "parse_version",
]

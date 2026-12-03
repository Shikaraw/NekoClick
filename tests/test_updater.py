"""更新子系统测试：版本比较、多源检查、镜像回退与下载校验。"""

from __future__ import annotations

import hashlib
import io
import threading
import urllib.error
import urllib.request

import pytest

from nekoclick.updater.client import (
    AssetDownloader,
    DownloadCancelled,
    UpdateChecker,
    UpdateError,
)
from nekoclick.updater.sources import (
    GitHubReleaseSource,
    ManifestSource,
    ReleaseAsset,
    build_sources,
    download_urls,
    mirror_urls,
)
from nekoclick.updater.versioning import (
    InvalidVersion,
    is_newer,
    normalize_version,
    parse_version,
)

# ---------------------------------------------------------------------------
# 版本比较
# ---------------------------------------------------------------------------


def test_parse_version_variants():
    assert str(parse_version("v0.1.0")) == "0.1.0"
    assert str(parse_version("1.2.3")) == "1.2.3"
    assert str(parse_version("1.2")) == "1.2.0"
    assert str(parse_version("1.2.3-beta.1")) == "1.2.3-beta.1"
    assert str(parse_version("1.2.3+build5")) == "1.2.3"


@pytest.mark.parametrize("bad", ["", "abc", "1.2.3.4", "v", "1..2"])
def test_parse_version_invalid(bad):
    with pytest.raises(InvalidVersion):
        parse_version(bad)


def test_version_ordering():
    assert parse_version("0.1.1") > parse_version("0.1.0")
    assert parse_version("1.0.0") > parse_version("0.99.99")
    assert parse_version("1.0.0") > parse_version("1.0.0-rc.1")
    assert parse_version("1.0.0-beta.2") > parse_version("1.0.0-beta.1")
    assert parse_version("1.0.0-alpha") < parse_version("1.0.0-beta")
    assert parse_version("1.0.0-1") < parse_version("1.0.0-alpha")
    assert parse_version("1.0.0-rc.10") > parse_version("1.0.0-rc.9")


def test_is_newer_and_normalize():
    assert is_newer("v0.2.0", "0.1.0")
    assert not is_newer("0.1.0", "0.1.0")
    assert not is_newer("0.0.9", "0.1.0")
    assert normalize_version("v1.2.3") == "1.2.3"


# ---------------------------------------------------------------------------
# 源与镜像
# ---------------------------------------------------------------------------


def test_mirror_urls_for_releases():
    urls = mirror_urls(
        "https://github.com/Shikaraw/NekoClick/releases/download/v0.1.0/x.exe"
    )
    assert urls[0].startswith("https://gh-proxy.com/https://github.com/")
    assert any("ghfast.top" in url for url in urls)
    assert len(urls) == len(set(urls))


def test_mirror_urls_for_api_only_gh_proxy():
    urls = mirror_urls("https://api.github.com/repos/Shikaraw/NekoClick/releases/latest")
    assert urls == [
        "https://gh-proxy.com/https://api.github.com/repos/Shikaraw/NekoClick/releases/latest"
    ]


def test_mirror_urls_unknown_host():
    assert mirror_urls("https://example.com/file.zip") == []


def test_download_urls_prefer_mirror_with_original_fallback():
    asset = ReleaseAsset(
        name="x.exe",
        url="https://github.com/Shikaraw/NekoClick/releases/download/v0.1.0/x.exe",
    )
    urls = download_urls(asset)
    assert urls[0].startswith("https://gh-proxy.com/https://github.com/")
    assert urls[-1] == asset.url
    assert len(urls) >= 3


def test_build_sources_modes():
    auto = build_sources("auto")
    official = build_sources("official")
    mirror = build_sources("mirror")
    assert len(auto) == 5
    assert len(official) == 2
    assert len(mirror) == 3
    assert {source.name for source in official} >= {"GitHub API", "GitHub Raw 清单"}


def test_github_source_parsing():
    payload = {
        "tag_name": "v0.2.0",
        "body": "更新说明",
        "html_url": "https://github.com/Shikaraw/NekoClick/releases/tag/v0.2.0",
        "assets": [
            {
                "name": "NekoClick-Setup-0.2.0.exe",
                "browser_download_url": "https://github.com/x/setup.exe",
                "size": 13,
                "digest": "sha256:" + "a" * 64,
            },
            {
                "name": "NekoClick-0.2.0-android.apk",
                "browser_download_url": "https://github.com/x/app.apk",
                "size": 14,
            },
            {"name": "notes.txt", "browser_download_url": "https://github.com/x/notes.txt"},
        ],
    }

    def fetcher(url, timeout):
        assert url.endswith("/repos/Shikaraw/NekoClick/releases/latest")
        return payload

    release = GitHubReleaseSource().fetch(fetcher, 5)
    assert release.version == "0.2.0"
    assert release.notes == "更新说明"
    assert release.asset_for("windows").name == "NekoClick-Setup-0.2.0.exe"
    assert release.asset_for("windows").sha256 == "a" * 64
    assert release.asset_for("android").size == 14
    assert release.source == "GitHub API"


def test_github_source_requires_tag():
    def fetcher(url, timeout):
        return {"assets": []}

    with pytest.raises(Exception, match="tag_name"):
        GitHubReleaseSource().fetch(fetcher, 5)


def test_manifest_source_parsing():
    payload = {
        "version": "0.3.0",
        "notes": "清单说明",
        "page_url": "https://github.com/Shikaraw/NekoClick/releases/tag/v0.3.0",
        "assets": {
            "windows": {
                "name": "NekoClick-Setup-0.3.0.exe",
                "url": "https://github.com/x/s.exe",
                "size": 100,
                "sha256": "b" * 64,
            },
            "android": {
                "name": "NekoClick-0.3.0-android.apk",
                "url": "https://github.com/x/a.apk",
            },
        },
    }

    def fetcher(url, timeout):
        return payload

    release = ManifestSource("https://example.com/v.json", label="测试清单").fetch(
        fetcher, 5
    )
    assert release.version == "0.3.0"
    assert release.assets["windows"].sha256 == "b" * 64
    assert release.assets["android"].name.endswith(".apk")


# ---------------------------------------------------------------------------
# 更新检查
# ---------------------------------------------------------------------------


def make_release(version, platform="windows", notes=""):
    payload = {
        "tag_name": f"v{version}",
        "body": notes,
        "html_url": "https://github.com/Shikaraw/NekoClick/releases",
        "assets": [
            {
                "name": f"NekoClick-Setup-{version}.exe",
                "browser_download_url": "https://github.com/x/setup.exe",
                "size": 10,
            },
            {
                "name": f"NekoClick-{version}-android.apk",
                "browser_download_url": "https://github.com/x/app.apk",
                "size": 20,
            },
        ],
    }
    return payload


def test_checker_picks_highest_version():
    responses = {
        "https://mirror1/repos/Shikaraw/NekoClick/releases/latest": make_release("0.2.0"),
        "https://mirror2/repos/Shikaraw/NekoClick/releases/latest": make_release("0.3.0"),
    }
    sources = [
        GitHubReleaseSource(api_base="https://mirror1", label="m1"),
        GitHubReleaseSource(api_base="https://mirror2", label="m2"),
    ]

    def fetcher(url, timeout):
        return responses[url]

    checker = UpdateChecker("0.1.0", sources=sources, fetcher=fetcher)
    result = checker.check()
    assert result.release.version == "0.3.0"
    assert result.update_available is True
    assert result.asset is not None
    assert result.asset.name == "NekoClick-Setup-0.3.0.exe"
    assert result.errors == []


def test_checker_reports_no_update():
    sources = [GitHubReleaseSource(api_base="https://m1")]
    checker = UpdateChecker(
        "0.3.0", sources=sources, fetcher=lambda url, timeout: make_release("0.3.0")
    )
    result = checker.check()
    assert result.update_available is False
    assert "已是最新版本" in result.summary()


def test_checker_collects_source_errors():
    def fetcher(url, timeout):
        if "bad" in url:
            raise urllib.error.URLError("网络不可达")
        return make_release("0.2.0")

    sources = [
        GitHubReleaseSource(api_base="https://bad", label="坏源"),
        GitHubReleaseSource(api_base="https://good", label="好源"),
    ]
    result = UpdateChecker("0.1.0", sources=sources, fetcher=fetcher).check()
    assert result.update_available is True
    assert result.errors[0][0] == "坏源"
    assert "网络不可达" in result.errors[0][1]


def test_checker_all_sources_fail():
    def fetcher(url, timeout):
        raise OSError("断网")

    sources = [GitHubReleaseSource(api_base="https://a", label="a")]
    result = UpdateChecker("0.1.0", sources=sources, fetcher=fetcher).check()
    assert result.release is None
    assert result.update_available is False
    assert "无法检查更新" in result.summary()


def test_checker_skips_prerelease_by_default():
    payload = make_release("0.2.0-beta.1")
    sources = [GitHubReleaseSource(api_base="https://a")]
    checker = UpdateChecker(
        "0.1.0", sources=sources, fetcher=lambda url, timeout: payload
    )
    assert checker.check().release is None
    assert checker.check(include_prerelease=True).release.version == "0.2.0-beta.1"


def test_checker_android_platform_asset():
    sources = [GitHubReleaseSource(api_base="https://a")]
    checker = UpdateChecker(
        "0.1.0",
        sources=sources,
        platform="android",
        fetcher=lambda url, timeout: make_release("0.2.0"),
    )
    assert checker.check().asset.name.endswith(".apk")


# ---------------------------------------------------------------------------
# 下载
# ---------------------------------------------------------------------------


class FakeResponse:
    def __init__(self, data: bytes, content_length=True):
        self._stream = io.BytesIO(data)
        self.headers = {"Content-Length": str(len(data))} if content_length else {}

    def read(self, size=-1):
        return self._stream.read(size)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def make_opener(responses):
    calls = []

    def opener(request, timeout):
        url = request.full_url
        calls.append(url)
        entry = responses.get(url)
        if isinstance(entry, Exception):
            raise entry
        if entry is None:
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
        return FakeResponse(entry)

    return opener, calls


def test_download_uses_fallback_mirror(tmp_path):
    data = b"installer-bytes"
    asset = ReleaseAsset(
        name="NekoClick-Setup-0.1.0.exe",
        url="https://github.com/Shikaraw/NekoClick/releases/download/v0.1.0/x.exe",
        size=len(data),
        sha256=hashlib.sha256(data).hexdigest(),
    )
    mirror = download_urls(asset)[0]
    opener, calls = make_opener({mirror: data})
    destination = tmp_path / "setup.exe"
    result = AssetDownloader(opener=opener).download(asset, destination)
    assert result == destination
    assert destination.read_bytes() == data
    assert mirror in calls


def test_download_rejects_bad_checksum(tmp_path):
    data = b"corrupted!"
    asset = ReleaseAsset(
        name="x.exe",
        url="https://github.com/a/b/releases/download/v1/x.exe",
        size=len(data),
        sha256="0" * 64,
    )
    opener, _ = make_opener({asset.url: data})
    with pytest.raises(UpdateError, match="SHA-256"):
        AssetDownloader(opener=opener).download(asset, tmp_path / "x.exe")
    assert not (tmp_path / "x.exe").exists()


def test_download_rejects_bad_size(tmp_path):
    data = b"12345"
    asset = ReleaseAsset(
        name="x.exe",
        url="https://github.com/a/b/releases/download/v1/x.exe",
        size=99,
    )
    opener, _ = make_opener({asset.url: data})
    with pytest.raises(UpdateError, match="大小不符"):
        AssetDownloader(opener=opener).download(asset, tmp_path / "x.exe")


def test_download_all_fail(tmp_path):
    asset = ReleaseAsset(
        name="x.exe", url="https://github.com/a/b/releases/download/v1/x.exe"
    )
    opener, _ = make_opener({})
    with pytest.raises(UpdateError, match="所有下载地址均失败"):
        AssetDownloader(opener=opener).download(asset, tmp_path / "x.exe")


def test_download_progress_and_cancel(tmp_path):
    data = b"x" * 200000
    asset = ReleaseAsset(
        name="x.exe", url="https://github.com/a/b/releases/download/v1/x.exe"
    )
    opener, _ = make_opener({asset.url: data})
    seen = []

    cancel = threading.Event()

    def progress(received, total):
        seen.append((received, total))
        if received >= 65536:
            cancel.set()

    with pytest.raises(DownloadCancelled):
        AssetDownloader(opener=opener, chunk_size=16384).download(
            asset, tmp_path / "x.exe", progress=progress, cancel=cancel
        )
    assert seen
    assert not (tmp_path / "x.exe").exists()


def test_download_progress_total_known(tmp_path):
    data = b"abc" * 1000
    asset = ReleaseAsset(
        name="x.bin", url="https://github.com/a/b/releases/download/v1/x.bin", size=len(data)
    )
    opener, _ = make_opener({asset.url: data})
    seen = []
    AssetDownloader(opener=opener).download(
        asset, tmp_path / "x.bin", progress=lambda r, t: seen.append((r, t))
    )
    assert seen[-1][0] == len(data)
    assert seen[-1][1] == len(data)

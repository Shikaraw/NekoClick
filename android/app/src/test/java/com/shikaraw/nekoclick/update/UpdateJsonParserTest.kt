package com.shikaraw.nekoclick.update

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class UpdateJsonParserTest {

    @Test
    fun parsesGitHubReleaseAndFindsAndroidApk() {
        val body = """
            {
              "tag_name": "v0.2.0",
              "body": "修复若干问题\n新增深色模式",
              "html_url": "https://github.com/Shikaraw/NekoClick/releases/tag/v0.2.0",
              "assets": [
                {
                  "name": "NekoClick-0.2.0-windows.zip",
                  "browser_download_url": "https://example.com/NekoClick-0.2.0-windows.zip",
                  "size": 123
                },
                {
                  "name": "NekoClick-0.2.0-android.apk",
                  "browser_download_url": "https://example.com/NekoClick-0.2.0-android.apk",
                  "size": 456789
                }
              ]
            }
        """.trimIndent()

        val info = UpdateJsonParser.parse(body, UpdateSource.GITHUB_API)
        assertNotNull(info)
        assertEquals("0.2.0", info!!.version)
        assertEquals("修复若干问题\n新增深色模式", info.notes)
        assertEquals("https://github.com/Shikaraw/NekoClick/releases/tag/v0.2.0", info.pageUrl)
        assertEquals("NekoClick-0.2.0-android.apk", info.apkName)
        assertEquals("https://example.com/NekoClick-0.2.0-android.apk", info.apkUrl)
        assertEquals(456789L, info.apkSize)
        assertNull(info.apkSha256)
        assertEquals(UpdateSource.GITHUB_API, info.source)
    }

    @Test
    fun gitHubReleaseWithoutAndroidAssetStillParses() {
        val body = """
            {
              "tag_name": "v1.0.0",
              "body": "",
              "html_url": "https://github.com/Shikaraw/NekoClick/releases/tag/v1.0.0",
              "assets": []
            }
        """.trimIndent()

        val info = UpdateJsonParser.parse(body, UpdateSource.GITHUB_API_PROXY)
        assertNotNull(info)
        assertEquals("1.0.0", info!!.version)
        assertNull(info.apkUrl)
        assertNull(info.apkName)
    }

    @Test
    fun parsesRepositoryManifest() {
        val sha = "a".repeat(64)
        val body = """
            {
              "version": "1.2.3-beta.1",
              "notes": "测试版",
              "page_url": "https://github.com/Shikaraw/NekoClick/releases/tag/v1.2.3-beta.1",
              "assets": {
                "android": {
                  "name": "NekoClick-1.2.3-beta.1-android.apk",
                  "url": "https://example.com/NekoClick-1.2.3-beta.1-android.apk",
                  "size": 998877,
                  "sha256": "$sha"
                }
              }
            }
        """.trimIndent()

        val info = UpdateJsonParser.parse(body, UpdateSource.JSDELIVR)
        assertNotNull(info)
        assertEquals("1.2.3-beta.1", info!!.version)
        assertEquals("测试版", info.notes)
        assertEquals("NekoClick-1.2.3-beta.1-android.apk", info.apkName)
        assertEquals(998877L, info.apkSize)
        assertEquals(sha, info.apkSha256)
        assertEquals(UpdateSource.JSDELIVR, info.source)
    }

    @Test
    fun manifestWithoutAndroidAssetIsAllowed() {
        val body = """
            {
              "version": "2.0.0",
              "notes": "hello"
            }
        """.trimIndent()

        val info = UpdateJsonParser.parse(body, UpdateSource.RAW)
        assertNotNull(info)
        assertEquals("2.0.0", info!!.version)
        assertNull(info.apkUrl)
        assertEquals(UpdateSource.RELEASES_PAGE, info.pageUrl)
    }

    @Test
    fun rejectsInvalidVersion() {
        assertNull(
            UpdateJsonParser.parse(
                """{"tag_name":"nightly","body":"","html_url":"https://example.com"}""",
                UpdateSource.GITHUB_API
            )
        )
        assertNull(
            UpdateJsonParser.parse(
                """{"version":"not-semver","notes":"x"}""",
                UpdateSource.RAW
            )
        )
    }

    @Test
    fun resolvesRelativeManifestAssetUrl() {
        val body = """
            {
              "version": "1.0.0",
              "page_url": "https://example.com/releases/tag/v1.0.0",
              "assets": {
                "android": {
                  "name": "NekoClick-1.0.0-android.apk",
                  "url": "downloads/NekoClick-1.0.0-android.apk"
                }
              }
            }
        """.trimIndent()

        val info = UpdateJsonParser.parse(body, UpdateSource.JSDELIVR)
        assertNotNull(info)
        assertEquals(
            "https://example.com/releases/tag/downloads/NekoClick-1.0.0-android.apk",
            info!!.apkUrl
        )
    }

    @Test
    fun updateSourcesKeepRequiredOrder() {
        assertEquals(5, UpdateSource.ordered.size)
        assertEquals(
            "https://gh-proxy.com/https://api.github.com/repos/Shikaraw/NekoClick/releases/latest",
            UpdateSource.ordered[0].url
        )
        assertEquals(
            "https://cdn.jsdelivr.net/gh/Shikaraw/NekoClick@main/update/version.json",
            UpdateSource.ordered[1].url
        )
        assertEquals(
            "https://gh-proxy.com/https://raw.githubusercontent.com/Shikaraw/NekoClick/main/update/version.json",
            UpdateSource.ordered[2].url
        )
        assertEquals(
            "https://api.github.com/repos/Shikaraw/NekoClick/releases/latest",
            UpdateSource.ordered[3].url
        )
        assertEquals(
            "https://raw.githubusercontent.com/Shikaraw/NekoClick/main/update/version.json",
            UpdateSource.ordered[4].url
        )
        assertTrue(UpdateSource.ordered.all { it.url.startsWith("https://") })
    }
}

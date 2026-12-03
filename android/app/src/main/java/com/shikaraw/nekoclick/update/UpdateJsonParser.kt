package com.shikaraw.nekoclick.update

import java.net.URI
import java.util.Locale
import org.json.JSONObject

/**
 * 同时解析两种更新描述格式：
 * - GitHub Release（tag_name / body / html_url / assets）
 * - 仓库内版本清单（version / notes / page_url / assets.android）
 */
object UpdateJsonParser {

    private val ANDROID_APK_NAME = Regex("^NekoClick-.*-android\\.apk$", RegexOption.IGNORE_CASE)
    private val SHA256 = Regex("^[0-9a-fA-F]{64}$")

    fun parse(body: String, source: UpdateSource): UpdateInfo? {
        val root = JSONObject(body)
        return if (root.has("tag_name")) {
            parseGitHubRelease(root, source)
        } else {
            parseManifest(root, source)
        }
    }

    private fun parseGitHubRelease(root: JSONObject, source: UpdateSource): UpdateInfo? {
        val version = VersionComparator.normalize(root.optString("tag_name", "")) ?: return null
        val notes = root.optString("body", "").trim()
        val pageUrl = root.optString("html_url", "")
            .takeIf { it.isNotBlank() }
            ?: UpdateSource.RELEASES_PAGE

        var apkName: String? = null
        var apkUrl: String? = null
        var apkSize: Long? = null

        val assets = root.optJSONArray("assets")
        if (assets != null) {
            for (index in 0 until assets.length()) {
                val asset = assets.optJSONObject(index) ?: continue
                val name = asset.optString("name", "")
                if (!ANDROID_APK_NAME.matches(name)) continue
                val url = asset.optString("browser_download_url", "")
                    .takeIf { it.isNotBlank() } ?: continue
                apkName = name
                apkUrl = resolveUrl(pageUrl, url)
                apkSize = asset.optLong("size", 0L).takeIf { it > 0L }
                break
            }
        }

        return UpdateInfo(
            version = version,
            notes = notes,
            pageUrl = pageUrl,
            apkName = apkName,
            apkUrl = apkUrl,
            apkSize = apkSize,
            apkSha256 = null,
            source = source
        )
    }

    private fun parseManifest(root: JSONObject, source: UpdateSource): UpdateInfo? {
        val version = VersionComparator.normalize(root.optString("version", "")) ?: return null
        val notes = root.optString("notes", "").trim()
        val pageUrl = root.optString("page_url", "")
            .takeIf { it.isNotBlank() }
            ?: UpdateSource.RELEASES_PAGE

        var apkName: String? = null
        var apkUrl: String? = null
        var apkSize: Long? = null
        var apkSha256: String? = null

        val android = root.optJSONObject("assets")?.optJSONObject("android")
        if (android != null) {
            val rawUrl = android.optString("url", "")
            if (rawUrl.isNotBlank()) {
                apkUrl = resolveUrl(pageUrl, rawUrl)
                apkName = android.optString("name", "")
                    .takeIf { it.isNotBlank() }
                    ?: "NekoClick-$version-android.apk"
                apkSize = android.optLong("size", 0L).takeIf { it > 0L }
                apkSha256 = android.optString("sha256", "")
                    .takeIf { SHA256.matches(it) }
                    ?.lowercase(Locale.US)
            }
        }

        return UpdateInfo(
            version = version,
            notes = notes,
            pageUrl = pageUrl,
            apkName = apkName,
            apkUrl = apkUrl,
            apkSize = apkSize,
            apkSha256 = apkSha256,
            source = source
        )
    }

    private fun resolveUrl(base: String, candidate: String): String {
        if (candidate.isBlank()) return ""
        val lower = candidate.lowercase(Locale.US)
        if (lower.startsWith("https://") || lower.startsWith("http://")) return candidate
        return try {
            URI(base).resolve(candidate).toString()
        } catch (_: Exception) {
            ""
        }
    }
}

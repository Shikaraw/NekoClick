package com.shikaraw.nekoclick.update

import androidx.annotation.StringRes
import com.shikaraw.nekoclick.R

/**
 * 与桌面端一致的更新源顺序：镜像优先，官方源作为兜底。每个源单独 8 秒超时。
 */
enum class UpdateSource(
    val url: String,
    @StringRes val labelRes: Int
) {
    GITHUB_API_PROXY(
        url = "https://gh-proxy.com/https://api.github.com/repos/Shikaraw/NekoClick/releases/latest",
        labelRes = R.string.update_source_github_api_proxy
    ),
    JSDELIVR(
        url = "https://cdn.jsdelivr.net/gh/Shikaraw/NekoClick@main/update/version.json",
        labelRes = R.string.update_source_jsdelivr
    ),
    RAW_PROXY(
        url = "https://gh-proxy.com/https://raw.githubusercontent.com/Shikaraw/NekoClick/main/update/version.json",
        labelRes = R.string.update_source_raw_proxy
    ),
    GITHUB_API(
        url = "https://api.github.com/repos/Shikaraw/NekoClick/releases/latest",
        labelRes = R.string.update_source_github_api
    ),
    RAW(
        url = "https://raw.githubusercontent.com/Shikaraw/NekoClick/main/update/version.json",
        labelRes = R.string.update_source_raw
    );

    companion object {
        const val TIMEOUT_MS = 8000
        const val RELEASES_PAGE = "https://github.com/Shikaraw/NekoClick/releases"

        val ordered: List<UpdateSource> = entries
    }
}

data class UpdateInfo(
    val version: String,
    val notes: String,
    val pageUrl: String,
    val apkName: String? = null,
    val apkUrl: String? = null,
    val apkSize: Long? = null,
    val apkSha256: String? = null,
    val source: UpdateSource? = null
)

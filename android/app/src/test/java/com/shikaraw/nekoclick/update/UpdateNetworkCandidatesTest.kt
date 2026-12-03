package com.shikaraw.nekoclick.update

import org.junit.Assert.assertEquals
import org.junit.Test

class UpdateNetworkCandidatesTest {

    private val githubAsset =
        "https://github.com/Shikaraw/NekoClick/releases/download/v0.2.0/NekoClick-0.2.0-android.apk"

    @Test
    fun githubAssetTriesDirectThenTwoMirrors() {
        assertEquals(
            listOf(
                githubAsset,
                "https://gh-proxy.com/$githubAsset",
                "https://ghfast.top/$githubAsset"
            ),
            UpdateNetwork.downloadCandidates(githubAsset)
        )
    }

    @Test
    fun nonGitHubUrlHasNoMirrorCandidates() {
        val url = "https://cdn.jsdelivr.net/gh/Shikaraw/NekoClick@main/NekoClick.apk"
        assertEquals(listOf(url), UpdateNetwork.downloadCandidates(url))
    }

    @Test
    fun lookalikeHostIsNotMirrored() {
        val url = "https://github.com.evil.example/NekoClick.apk"
        assertEquals(listOf(url), UpdateNetwork.downloadCandidates(url))
    }
}

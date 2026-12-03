package com.shikaraw.nekoclick.update

import android.content.Context
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.net.HttpURLConnection
import java.net.SocketTimeoutException
import java.net.URL
import java.security.MessageDigest
import java.util.Locale
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.withContext

enum class UpdateFailureKind {
    HTTPS,
    TIMEOUT,
    NETWORK,
    HTTP,
    PARSE,
    SIZE,
    HASH,
    IO
}

class UpdateNetworkException(
    val kind: UpdateFailureKind,
    val httpCode: Int = 0
) : Exception(kind.name)

/**
 * 更新检查与安装包下载的网络层。仅允许 HTTPS，所有连接都设置超时。
 */
object UpdateNetwork {

    private const val USER_AGENT = "NekoClick-Android/0.1.0 (+https://github.com/Shikaraw/NekoClick)"
    private const val MAX_BODY_BYTES = 2 * 1024 * 1024
    private const val DOWNLOAD_CONNECT_TIMEOUT_MS = 15000
    private const val DOWNLOAD_READ_TIMEOUT_MS = 30000

    fun fetch(url: String, timeoutMs: Int): String {
        requireHttps(url)
        val connection = openConnection(url)
        try {
            connection.connectTimeout = timeoutMs
            connection.readTimeout = timeoutMs
            connection.requestMethod = "GET"
            connection.instanceFollowRedirects = true
            connection.useCaches = false
            connection.setRequestProperty("User-Agent", USER_AGENT)
            connection.setRequestProperty(
                "Accept",
                "application/vnd.github+json, application/json, */*"
            )
            connection.setRequestProperty("Cache-Control", "no-cache")

            val code = connection.responseCode
            if (code !in 200..299) {
                throw UpdateNetworkException(UpdateFailureKind.HTTP, code)
            }
            if (!connection.url.protocol.equals("https", ignoreCase = true)) {
                throw UpdateNetworkException(UpdateFailureKind.HTTPS)
            }
            val bytes = connection.inputStream.use { readLimited(it) }
            return String(bytes, Charsets.UTF_8)
        } catch (exception: SocketTimeoutException) {
            throw UpdateNetworkException(UpdateFailureKind.TIMEOUT)
        } catch (exception: UpdateNetworkException) {
            throw exception
        } catch (exception: IOException) {
            throw UpdateNetworkException(UpdateFailureKind.NETWORK)
        } catch (exception: Exception) {
            if (exception is CancellationException) throw exception
            throw UpdateNetworkException(UpdateFailureKind.NETWORK)
        } finally {
            connection.disconnect()
        }
    }

    suspend fun download(
        context: Context,
        info: UpdateInfo,
        onProgress: (Float) -> Unit
    ): File = withContext(Dispatchers.IO) {
        val apkUrl = info.apkUrl?.takeIf { it.isNotBlank() }?.trim()
            ?: throw UpdateNetworkException(UpdateFailureKind.IO)
        requireHttps(apkUrl)

        val directory = File(context.cacheDir, "updates")
        if (!directory.exists() && !directory.mkdirs()) {
            throw UpdateNetworkException(UpdateFailureKind.IO)
        }
        val target = File(directory, safeFileName(info))
        val temporary = File(directory, target.name + ".part")

        // GitHub 直连经常不可用。先尝试原始地址，再尝试两个镜像；每个候选都
        // 重新下载并完整校验，进度从 0 开始，全部失败才把主源错误抛给 UI。
        val candidates = downloadCandidates(apkUrl)
        var firstFailure: UpdateNetworkException? = null
        for (candidate in candidates) {
            currentCoroutineContext().ensureActive()
            onProgress(0f)
            temporary.delete()
            try {
                return@withContext downloadFrom(
                    url = candidate,
                    info = info,
                    temporary = temporary,
                    target = target,
                    onProgress = onProgress
                )
            } catch (exception: CancellationException) {
                temporary.delete()
                throw exception
            } catch (exception: UpdateNetworkException) {
                temporary.delete()
                if (firstFailure == null) firstFailure = exception
            } catch (exception: Exception) {
                temporary.delete()
                if (exception is CancellationException) throw exception
                if (firstFailure == null) {
                    firstFailure = UpdateNetworkException(UpdateFailureKind.IO)
                }
            }
        }
        throw firstFailure ?: UpdateNetworkException(UpdateFailureKind.NETWORK)
    }

    /**
     * 依次尝试的下载地址。只有 GitHub 官方 asset 地址才追加镜像，
     * 避免把任意 URL 拼到代理域名后面。
     */
    internal fun downloadCandidates(apkUrl: String): List<String> {
        val candidates = ArrayList<String>(3)
        candidates += apkUrl
        if (apkUrl.startsWith("https://github.com/", ignoreCase = true)) {
            candidates += "https://gh-proxy.com/$apkUrl"
            candidates += "https://ghfast.top/$apkUrl"
        }
        return candidates
    }

    private suspend fun downloadFrom(
        url: String,
        info: UpdateInfo,
        temporary: File,
        target: File,
        onProgress: (Float) -> Unit
    ): File {
        val connection = openConnection(url)
        var completed = false
        try {
            connection.connectTimeout = DOWNLOAD_CONNECT_TIMEOUT_MS
            connection.readTimeout = DOWNLOAD_READ_TIMEOUT_MS
            connection.requestMethod = "GET"
            connection.instanceFollowRedirects = true
            connection.useCaches = false
            connection.setRequestProperty("User-Agent", USER_AGENT)
            connection.setRequestProperty("Accept", "application/octet-stream, */*")

            val code = connection.responseCode
            if (code !in 200..299) {
                throw UpdateNetworkException(UpdateFailureKind.HTTP, code)
            }
            if (!connection.url.protocol.equals("https", ignoreCase = true)) {
                throw UpdateNetworkException(UpdateFailureKind.HTTPS)
            }

            val declaredLength = connection.contentLengthLong
            val expectedLength = info.apkSize?.takeIf { it > 0L } ?: declaredLength.takeIf { it > 0L }
            var downloaded = 0L
            var lastPercent = -1

            connection.inputStream.use { input ->
                FileOutputStream(temporary).use { output ->
                    val buffer = ByteArray(64 * 1024)
                    while (true) {
                        currentCoroutineContext().ensureActive()
                        val read = input.read(buffer)
                        if (read < 0) break
                        output.write(buffer, 0, read)
                        downloaded += read

                        if (expectedLength != null && expectedLength > 0L) {
                            val percent = (downloaded * 100L / expectedLength).toInt()
                                .coerceIn(0, 100)
                            if (percent != lastPercent) {
                                lastPercent = percent
                                onProgress(percent / 100f)
                            }
                        }
                    }
                    output.flush()
                }
            }

            // 防止重定向把下载降级到明文 HTTP；读取结束后再检查一次最终 URL。
            if (!connection.url.protocol.equals("https", ignoreCase = true)) {
                throw UpdateNetworkException(UpdateFailureKind.HTTPS)
            }
            if (declaredLength > 0L && downloaded != declaredLength) {
                throw UpdateNetworkException(UpdateFailureKind.SIZE)
            }
            if (expectedLength != null && downloaded != expectedLength) {
                throw UpdateNetworkException(UpdateFailureKind.SIZE)
            }
            if (info.apkSha256 != null) {
                val actual = sha256(temporary)
                if (!actual.equals(info.apkSha256, ignoreCase = true)) {
                    throw UpdateNetworkException(UpdateFailureKind.HASH)
                }
            }

            if (target.exists() && !target.delete()) {
                throw UpdateNetworkException(UpdateFailureKind.IO)
            }
            if (!temporary.renameTo(target)) {
                throw UpdateNetworkException(UpdateFailureKind.IO)
            }
            completed = true
            onProgress(1f)
            return target
        } catch (exception: CancellationException) {
            throw exception
        } catch (exception: SocketTimeoutException) {
            throw UpdateNetworkException(UpdateFailureKind.TIMEOUT)
        } catch (exception: UpdateNetworkException) {
            throw exception
        } catch (exception: IOException) {
            throw UpdateNetworkException(UpdateFailureKind.NETWORK)
        } catch (exception: Exception) {
            throw UpdateNetworkException(UpdateFailureKind.IO)
        } finally {
            if (!completed) {
                temporary.delete()
            }
            try {
                connection.disconnect()
            } catch (_: Exception) {
                // 忽略清理阶段的异常，保留原始下载结果。
            }
        }
    }

    private fun openConnection(url: String): HttpURLConnection {
        return try {
            URL(url).openConnection() as HttpURLConnection
        } catch (exception: Exception) {
            throw UpdateNetworkException(UpdateFailureKind.NETWORK)
        }
    }

    private fun requireHttps(url: String) {
        if (!url.lowercase(Locale.US).startsWith("https://")) {
            throw UpdateNetworkException(UpdateFailureKind.HTTPS)
        }
    }

    private fun readLimited(input: java.io.InputStream): ByteArray {
        val output = ByteArrayOutputStream()
        val buffer = ByteArray(8 * 1024)
        var total = 0
        while (true) {
            val read = input.read(buffer)
            if (read < 0) break
            total += read
            if (total > MAX_BODY_BYTES) {
                throw UpdateNetworkException(UpdateFailureKind.PARSE)
            }
            output.write(buffer, 0, read)
        }
        return output.toByteArray()
    }

    private fun safeFileName(info: UpdateInfo): String {
        val raw = info.apkName?.takeIf { it.isNotBlank() }
            ?: "NekoClick-${info.version}-android.apk"
        val leaf = raw.substringAfterLast('/')
        val sanitized = leaf.replace(Regex("[^A-Za-z0-9._-]"), "_").trim('.', '_')
        val stem = if (sanitized.lowercase(Locale.US).endsWith(".apk")) {
            sanitized.substring(0, sanitized.length - 4)
        } else {
            sanitized
        }.take(80)
        return if (stem.isBlank()) "nekoclick-update.apk" else "$stem.apk"
    }

    private fun sha256(file: File): String {
        val digest = MessageDigest.getInstance("SHA-256")
        file.inputStream().use { input ->
            val buffer = ByteArray(64 * 1024)
            while (true) {
                val read = input.read(buffer)
                if (read < 0) break
                digest.update(buffer, 0, read)
            }
        }
        return digest.digest().joinToString("") { byte ->
            val value = byte.toInt() and 0xFF
            value.toString(16).padStart(2, '0')
        }
    }
}

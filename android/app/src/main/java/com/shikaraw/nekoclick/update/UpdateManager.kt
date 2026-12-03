package com.shikaraw.nekoclick.update

import android.content.Context
import android.widget.Toast
import com.shikaraw.nekoclick.R
import java.io.File
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

data class UpdateUiState(
    val checking: Boolean = false,
    val available: UpdateInfo? = null,
    val downloadInProgress: Boolean = false,
    val progress: Float = 0f,
    val downloadedFile: File? = null,
    val downloadError: String? = null,
    val checkError: String? = null,
    val upToDateVersion: String? = null
) {
    val showingDialog: Boolean
        get() = available != null || downloadInProgress || downloadedFile != null
}

/**
 * 全局更新状态。使用独立的 Application 级协程作用域，旋转屏幕或
 * 离开 Activity 时下载不会中断。
 */
object UpdateManager {

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    private val _state = MutableStateFlow(UpdateUiState())
    val state: StateFlow<UpdateUiState> = _state.asStateFlow()

    private var checkJob: Job? = null
    private var downloadJob: Job? = null

    fun check(context: Context, currentVersion: String, isAuto: Boolean) {
        if (checkJob?.isActive == true || downloadJob?.isActive == true) return
        val appContext = context.applicationContext
        _state.value = UpdateUiState(checking = true)

        checkJob = scope.launch {
            val failures = mutableListOf<Pair<UpdateSource, String>>()
            val successes = mutableListOf<UpdateInfo>()

            try {
                for (source in UpdateSource.ordered) {
                    ensureActive()
                    try {
                        val info = withContext(Dispatchers.IO) {
                            val body = UpdateNetwork.fetch(source.url, UpdateSource.TIMEOUT_MS)
                            UpdateJsonParser.parse(body, source)
                        }
                        ensureActive()
                        if (info == null) {
                            failures += source to appContext.getString(R.string.update_source_error_parse)
                        } else {
                            successes += info
                        }
                    } catch (exception: CancellationException) {
                        throw exception
                    } catch (exception: UpdateNetworkException) {
                        failures += source to describeFetchFailure(appContext, exception)
                    } catch (exception: Exception) {
                        failures += source to appContext.getString(R.string.update_source_error_parse)
                    }
                }

                ensureActive()
                if (successes.isEmpty()) {
                    _state.update {
                        it.copy(
                            checking = false,
                            checkError = if (isAuto) null else appContext.getString(
                                R.string.update_check_failed_message,
                                formatFailures(appContext, failures)
                            )
                        )
                    }
                    if (isAuto) {
                        Toast.makeText(
                            appContext,
                            R.string.update_auto_check_failed,
                            Toast.LENGTH_SHORT
                        ).show()
                    }
                    return@launch
                }

                val newest = successes.maxWithOrNull { left, right ->
                    VersionComparator.compare(left.version, right.version)
                } ?: return@launch

                val withApk = successes.firstOrNull {
                    VersionComparator.compare(it.version, newest.version) == 0 &&
                        !it.apkUrl.isNullOrBlank()
                } ?: newest

                if (VersionComparator.isNewer(withApk.version, currentVersion)) {
                    _state.update {
                        it.copy(checking = false, available = withApk)
                    }
                } else {
                    _state.update {
                        it.copy(checking = false, upToDateVersion = withApk.version)
                    }
                }
            } catch (exception: CancellationException) {
                _state.update { it.copy(checking = false) }
                throw exception
            }
        }
    }

    fun cancelCheck() {
        checkJob?.cancel()
        checkJob = null
        _state.update { it.copy(checking = false) }
    }

    fun download(context: Context, info: UpdateInfo) {
        if (downloadJob?.isActive == true) return
        if (info.apkUrl.isNullOrBlank()) return
        val appContext = context.applicationContext
        _state.update {
            it.copy(
                downloadInProgress = true,
                progress = 0f,
                downloadedFile = null,
                downloadError = null
            )
        }

        downloadJob = scope.launch {
            try {
                val file = UpdateNetwork.download(appContext, info) { value ->
                    _state.update { current ->
                        if (current.downloadInProgress) current.copy(progress = value) else current
                    }
                }
                _state.update {
                    it.copy(
                        downloadInProgress = false,
                        progress = 1f,
                        downloadedFile = file
                    )
                }
            } catch (exception: CancellationException) {
                _state.update {
                    it.copy(downloadInProgress = false, progress = 0f)
                }
                throw exception
            } catch (exception: UpdateNetworkException) {
                _state.update {
                    it.copy(
                        downloadInProgress = false,
                        progress = 0f,
                        downloadError = appContext.getString(
                            R.string.update_download_failed,
                            describeDownloadFailure(appContext, exception)
                        )
                    )
                }
            } catch (exception: Exception) {
                _state.update {
                    it.copy(
                        downloadInProgress = false,
                        progress = 0f,
                        downloadError = appContext.getString(
                            R.string.update_download_failed,
                            appContext.getString(R.string.update_source_error_network)
                        )
                    )
                }
            }
        }
    }

    fun cancelDownload() {
        downloadJob?.cancel()
        downloadJob = null
        _state.update { it.copy(downloadInProgress = false, progress = 0f) }
    }

    fun dismissAvailable() {
        val file = _state.value.downloadedFile
        _state.update {
            it.copy(
                available = null,
                downloadedFile = null,
                downloadInProgress = false,
                progress = 0f,
                downloadError = null
            )
        }
        if (file != null) {
            runCatching { file.delete() }
        }
    }

    fun installConsumed() {
        _state.update {
            it.copy(
                available = null,
                downloadedFile = null,
                downloadInProgress = false,
                progress = 0f,
                downloadError = null
            )
        }
    }

    fun clearDownloadedFile() {
        _state.update { it.copy(downloadedFile = null) }
    }

    fun clearCheckError() {
        _state.update { it.copy(checkError = null) }
    }

    fun clearUpToDate() {
        _state.update { it.copy(upToDateVersion = null) }
    }

    fun clearDownloadError() {
        _state.update { it.copy(downloadError = null) }
    }

    private fun describeFetchFailure(context: Context, exception: UpdateNetworkException): String =
        when (exception.kind) {
            UpdateFailureKind.HTTPS -> context.getString(R.string.update_source_error_https)
            UpdateFailureKind.TIMEOUT -> context.getString(R.string.update_source_error_timeout)
            UpdateFailureKind.HTTP ->
                context.getString(R.string.update_source_error_http, exception.httpCode)
            UpdateFailureKind.NETWORK -> context.getString(R.string.update_source_error_network)
            UpdateFailureKind.PARSE -> context.getString(R.string.update_source_error_parse)
            UpdateFailureKind.SIZE -> context.getString(R.string.update_source_error_parse)
            UpdateFailureKind.HASH -> context.getString(R.string.update_source_error_parse)
            UpdateFailureKind.IO -> context.getString(R.string.update_source_error_network)
        }

    private fun describeDownloadFailure(
        context: Context,
        exception: UpdateNetworkException
    ): String = when (exception.kind) {
        UpdateFailureKind.HTTPS -> context.getString(R.string.update_download_error_https)
        UpdateFailureKind.HTTP ->
            context.getString(R.string.update_download_error_http, exception.httpCode)
        UpdateFailureKind.TIMEOUT -> context.getString(R.string.update_source_error_timeout)
        UpdateFailureKind.NETWORK -> context.getString(R.string.update_source_error_network)
        UpdateFailureKind.SIZE -> context.getString(R.string.update_download_error_size)
        UpdateFailureKind.HASH -> context.getString(R.string.update_verify_failed)
        UpdateFailureKind.PARSE -> context.getString(R.string.update_source_error_parse)
        UpdateFailureKind.IO -> context.getString(R.string.update_source_error_network)
    }

    private fun formatFailures(
        context: Context,
        failures: List<Pair<UpdateSource, String>>
    ): String = failures.joinToString(separator = "\n") { (source, reason) ->
        context.getString(
            R.string.update_source_failure,
            context.getString(source.labelRes),
            reason
        )
    }
}

package com.shikaraw.nekoclick.ui

import android.content.Intent
import android.content.res.Configuration
import android.net.Uri
import android.os.Bundle
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.platform.LocalContext
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsControllerCompat
import com.shikaraw.nekoclick.BuildConfig
import com.shikaraw.nekoclick.R
import com.shikaraw.nekoclick.model.AppPreferences
import com.shikaraw.nekoclick.update.ApkInstaller
import com.shikaraw.nekoclick.update.InstallOutcome
import com.shikaraw.nekoclick.update.UpdateManager
import java.io.File
import java.util.Locale

class MainActivity : ComponentActivity() {

    private lateinit var preferences: AppPreferences
    private var pendingApk: File? = null

    private var manualCheckActive by mutableStateOf(false)
    private var showInstallPermission by mutableStateOf(false)
    private var installError by mutableStateOf<String?>(null)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        preferences = AppPreferences(this)

        WindowCompat.setDecorFitsSystemWindows(window, false)
        val insetsController = WindowInsetsControllerCompat(window, window.decorView)
        insetsController.isAppearanceLightStatusBars = false
        val nightMode = (resources.configuration.uiMode and Configuration.UI_MODE_NIGHT_MASK) ==
            Configuration.UI_MODE_NIGHT_YES
        insetsController.isAppearanceLightNavigationBars = !nightMode

        setContent {
            NekoClickTheme {
                LaunchedEffect(Unit) {
                    val now = System.currentTimeMillis()
                    val lastCheck = preferences.lastUpdateCheckMs
                    val due = lastCheck <= 0L || now < lastCheck ||
                        now - lastCheck >= AppPreferences.UPDATE_CHECK_INTERVAL_MS
                    if (preferences.autoCheckUpdates && due) {
                        preferences.lastUpdateCheckMs = now
                        UpdateManager.check(applicationContext, BuildConfig.VERSION_NAME, true)
                    }
                }

                MainScreen(
                    preferences = preferences,
                    versionName = BuildConfig.VERSION_NAME,
                    onCheckUpdates = ::requestUpdateCheck,
                    onExit = { finish() }
                )

                UpdateHost(
                    manualCheck = manualCheckActive,
                    onManualCheckFinished = { manualCheckActive = false },
                    onCheckRequested = ::requestUpdateCheck,
                    onInstallRequested = ::requestInstall,
                    onOpenPage = ::openReleasePage,
                    onLater = {
                        pendingApk = null
                        showInstallPermission = false
                        UpdateManager.dismissAvailable()
                    }
                )

                if (showInstallPermission) {
                    InstallPermissionDialog(
                        onGoSettings = {
                            showInstallPermission = false
                            val opened = ApkInstaller.openUnknownSourcesSettings(this@MainActivity)
                            if (!opened) {
                                installError = getString(R.string.toast_open_settings_failed)
                            }
                        },
                        onDismiss = {
                            showInstallPermission = false
                            pendingApk = null
                        }
                    )
                }

                installError?.let { message ->
                    InstallErrorDialog(
                        message = message,
                        onDismiss = { installError = null }
                    )
                }
            }
        }
    }

    override fun onResume() {
        super.onResume()
        val file = pendingApk ?: return
        if (ApkInstaller.canInstall(this)) {
            pendingApk = null
            requestInstall(file)
        }
    }

    private fun requestUpdateCheck() {
        val current = UpdateManager.state.value
        if (current.checking || current.downloadInProgress) return
        manualCheckActive = true
        UpdateManager.check(this, BuildConfig.VERSION_NAME, false)
    }

    private fun requestInstall(file: File) {
        when (val outcome = ApkInstaller.install(this, file)) {
            InstallOutcome.LAUNCHED -> {
                pendingApk = null
                showInstallPermission = false
                UpdateManager.installConsumed()
                Toast.makeText(
                    this,
                    R.string.update_install_started,
                    Toast.LENGTH_SHORT
                ).show()
            }

            InstallOutcome.NO_PERMISSION -> {
                pendingApk = file
                showInstallPermission = true
            }

            InstallOutcome.FILE_MISSING -> {
                UpdateManager.clearDownloadedFile()
                installError = getString(R.string.update_install_file_missing)
            }

            InstallOutcome.NO_HANDLER -> {
                installError = getString(
                    R.string.update_install_failed,
                    getString(R.string.update_installer_unavailable)
                )
            }
        }
    }

    private fun openReleasePage(url: String) {
        if (!url.lowercase(Locale.US).startsWith("https://")) {
            Toast.makeText(this, R.string.update_open_page_failed, Toast.LENGTH_SHORT).show()
            return
        }
        try {
            startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)))
        } catch (_: Exception) {
            Toast.makeText(this, R.string.update_open_page_failed, Toast.LENGTH_SHORT).show()
        }
    }
}

@Composable
private fun UpdateHost(
    manualCheck: Boolean,
    onManualCheckFinished: () -> Unit,
    onCheckRequested: () -> Unit,
    onInstallRequested: (File) -> Unit,
    onOpenPage: (String) -> Unit,
    onLater: () -> Unit
) {
    val context = LocalContext.current
    val state by UpdateManager.state.collectAsState()

    LaunchedEffect(state.checking) {
        if (!state.checking) onManualCheckFinished()
    }

    LaunchedEffect(state.upToDateVersion) {
        val version = state.upToDateVersion ?: return@LaunchedEffect
        Toast.makeText(
            context,
            context.getString(R.string.update_up_to_date, version),
            Toast.LENGTH_SHORT
        ).show()
        UpdateManager.clearUpToDate()
    }

    LaunchedEffect(state.downloadedFile) {
        val file = state.downloadedFile ?: return@LaunchedEffect
        onInstallRequested(file)
    }

    if (state.checking && manualCheck) {
        UpdateCheckingDialog(
            onCancel = {
                UpdateManager.cancelCheck()
                onManualCheckFinished()
            }
        )
    }

    val checkError = state.checkError
    if (checkError != null) {
        UpdateCheckErrorDialog(
            message = checkError,
            onRetry = {
                UpdateManager.clearCheckError()
                onCheckRequested()
            },
            onDismiss = { UpdateManager.clearCheckError() }
        )
    }

    val available = state.available
    if (available != null) {
        UpdateAvailableDialog(
            info = available,
            downloadInProgress = state.downloadInProgress,
            progress = state.progress,
            downloadedFile = state.downloadedFile,
            downloadError = state.downloadError,
            onDownload = { UpdateManager.download(context, available) },
            onCancelDownload = {
                UpdateManager.cancelDownload()
                Toast.makeText(
                    context,
                    R.string.update_download_cancelled,
                    Toast.LENGTH_SHORT
                ).show()
            },
            onInstall = { state.downloadedFile?.let(onInstallRequested) },
            onOpenPage = { onOpenPage(available.pageUrl) },
            onLater = onLater
        )
    }
}

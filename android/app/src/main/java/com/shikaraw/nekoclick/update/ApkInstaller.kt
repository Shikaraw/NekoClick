package com.shikaraw.nekoclick.update

import android.content.Context
import android.content.Intent
import android.net.Uri
import android.provider.Settings
import androidx.core.content.FileProvider
import java.io.File

enum class InstallOutcome {
    LAUNCHED,
    NO_PERMISSION,
    FILE_MISSING,
    NO_HANDLER
}

/**
 * 通过 FileProvider 把下载好的 APK 交给系统安装器。
 */
object ApkInstaller {

    fun canInstall(context: Context): Boolean =
        context.packageManager.canRequestPackageInstalls()

    fun openUnknownSourcesSettings(context: Context): Boolean {
        val packageUri = Uri.parse("package:${context.packageName}")
        val primary = Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, packageUri)
        if (startSafely(context, primary)) return true

        val fallback = Intent(Settings.ACTION_MANAGE_APPLICATIONS_SETTINGS)
        return startSafely(context, fallback)
    }

    fun install(context: Context, file: File): InstallOutcome {
        if (!file.exists() || file.length() == 0L) return InstallOutcome.FILE_MISSING
        if (!canInstall(context)) return InstallOutcome.NO_PERMISSION

        val uri = try {
            FileProvider.getUriForFile(
                context,
                "${context.packageName}.fileprovider",
                file
            )
        } catch (_: Exception) {
            return InstallOutcome.NO_HANDLER
        }

        val intent = Intent(Intent.ACTION_VIEW).apply {
            setDataAndType(uri, "application/vnd.android.package-archive")
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        }

        return try {
            context.startActivity(intent)
            InstallOutcome.LAUNCHED
        } catch (_: Exception) {
            InstallOutcome.NO_HANDLER
        }
    }

    private fun startSafely(context: Context, intent: Intent): Boolean {
        return try {
            if (context !is android.app.Activity) {
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            context.startActivity(intent)
            true
        } catch (_: Exception) {
            false
        }
    }
}

package com.shikaraw.nekoclick.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import com.shikaraw.nekoclick.R
import com.shikaraw.nekoclick.update.UpdateInfo
import java.io.File
import kotlin.math.roundToInt

@Composable
fun UpdateCheckingDialog(onCancel: () -> Unit) {
    AlertDialog(
        onDismissRequest = {},
        title = { Text(stringResource(R.string.update_check_title)) },
        text = {
            Row(
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(14.dp)
            ) {
                CircularProgressIndicator(
                    modifier = Modifier.size(24.dp),
                    strokeWidth = 2.5.dp
                )
                Text(stringResource(R.string.update_checking))
            }
        },
        confirmButton = {
            TextButton(onClick = onCancel) {
                Text(stringResource(R.string.update_check_cancel))
            }
        }
    )
}

@Composable
fun UpdateAvailableDialog(
    info: UpdateInfo,
    downloadInProgress: Boolean,
    progress: Float,
    downloadedFile: File?,
    downloadError: String?,
    onDownload: () -> Unit,
    onCancelDownload: () -> Unit,
    onInstall: () -> Unit,
    onOpenPage: () -> Unit,
    onLater: () -> Unit
) {
    AlertDialog(
        onDismissRequest = {
            if (!downloadInProgress) onLater()
        },
        title = {
            Text(stringResource(R.string.update_available_title, "v${info.version}"))
        },
        text = {
            Column(
                modifier = Modifier
                    .heightIn(max = 440.dp)
                    .verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Text(
                    text = stringResource(R.string.update_notes_title),
                    style = MaterialTheme.typography.titleSmall
                )
                Text(
                    text = info.notes.ifBlank { stringResource(R.string.update_notes_empty) },
                    style = MaterialTheme.typography.bodySmall
                )

                if (info.apkUrl.isNullOrBlank()) {
                    Text(
                        text = stringResource(R.string.update_no_apk),
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.error
                    )
                }

                if (downloadInProgress) {
                    Spacer(modifier = Modifier.height(4.dp))
                    LinearProgressIndicator(
                        progress = { progress.coerceIn(0f, 1f) },
                        modifier = Modifier.fillMaxWidth()
                    )
                    Text(
                        text = if (progress <= 0f) {
                            stringResource(R.string.update_download_starting)
                        } else {
                            stringResource(
                                R.string.update_downloading,
                                (progress.coerceIn(0f, 1f) * 100f).roundToInt()
                            )
                        },
                        style = MaterialTheme.typography.bodySmall
                    )
                }

                if (downloadedFile != null) {
                    Text(
                        text = stringResource(R.string.update_downloaded_ready),
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.primary
                    )
                }

                if (downloadError != null) {
                    Text(
                        text = downloadError,
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.error
                    )
                }
            }
        },
        confirmButton = {
            when {
                downloadInProgress -> TextButton(onClick = onCancelDownload) {
                    Text(stringResource(R.string.update_download_cancel))
                }

                downloadedFile != null -> Button(onClick = onInstall) {
                    Text(stringResource(R.string.update_install))
                }

                else -> Button(
                    onClick = onDownload,
                    enabled = !info.apkUrl.isNullOrBlank()
                ) {
                    Text(stringResource(R.string.update_download_install))
                }
            }
        },
        dismissButton = {
            Row(verticalAlignment = Alignment.CenterVertically) {
                TextButton(onClick = onOpenPage) {
                    Text(stringResource(R.string.update_open_release))
                }
                TextButton(
                    onClick = onLater,
                    enabled = !downloadInProgress
                ) {
                    Text(stringResource(R.string.update_later))
                }
            }
        }
    )
}

@Composable
fun UpdateCheckErrorDialog(
    message: String,
    onRetry: () -> Unit,
    onDismiss: () -> Unit
) {
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(stringResource(R.string.update_check_failed_title)) },
        text = {
            Column(
                modifier = Modifier
                    .heightIn(max = 420.dp)
                    .verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                Text(text = message, style = MaterialTheme.typography.bodySmall)
            }
        },
        confirmButton = {
            TextButton(onClick = onRetry) {
                Text(stringResource(R.string.action_retry))
            }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) {
                Text(stringResource(R.string.update_dialog_close))
            }
        }
    )
}

@Composable
fun InstallPermissionDialog(
    onGoSettings: () -> Unit,
    onDismiss: () -> Unit
) {
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(stringResource(R.string.update_install_permission_title)) },
        text = { Text(stringResource(R.string.update_install_permission_message)) },
        confirmButton = {
            Button(onClick = onGoSettings) {
                Text(stringResource(R.string.update_install_permission_go))
            }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) {
                Text(stringResource(R.string.update_install_permission_cancel))
            }
        }
    )
}

@Composable
fun InstallErrorDialog(
    message: String,
    onDismiss: () -> Unit
) {
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(stringResource(R.string.update_install_failed_title)) },
        text = { Text(message) },
        confirmButton = {
            TextButton(onClick = onDismiss) {
                Text(stringResource(R.string.action_ok))
            }
        }
    )
}

package com.shikaraw.nekoclick.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import com.shikaraw.nekoclick.R
import com.shikaraw.nekoclick.model.AppPreferences
import com.shikaraw.nekoclick.model.OperationDraft
import kotlin.math.roundToLong

@Composable
fun SettingsDialog(
    preferences: AppPreferences,
    overlayEnabled: Boolean,
    onOverlayEnabledChange: (Boolean) -> Unit,
    onDismiss: () -> Unit
) {
    var autoCheck by remember { mutableStateOf(preferences.autoCheckUpdates) }
    val context = LocalContext.current
    var intervalText by remember {
        mutableStateOf(OperationDraft.formatDelaySeconds(preferences.operationIntervalMs))
    }
    var longPressText by remember { mutableStateOf(preferences.longPressMs.toString()) }

    val intervalSeconds = intervalText.trim().toDoubleOrNull()
    val intervalValid = intervalSeconds != null && intervalSeconds.isFinite() &&
        intervalSeconds >= 0.0 && intervalSeconds <= 60.0
    val longPressValue = longPressText.trim().toLongOrNull()
    val longPressValid = longPressValue != null && longPressValue in 100L..10000L

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(stringResource(R.string.settings_title)) },
        text = {
            Column(
                modifier = Modifier
                    .heightIn(max = 480.dp)
                    .verticalScroll(rememberScrollState())
                    .padding(top = 4.dp),
                verticalArrangement = Arrangement.spacedBy(18.dp)
            ) {
                SettingSwitchRow(
                    title = stringResource(R.string.settings_overlay),
                    description = stringResource(R.string.settings_overlay_desc),
                    checked = overlayEnabled,
                    onCheckedChange = onOverlayEnabledChange
                )

                SettingSwitchRow(
                    title = stringResource(R.string.settings_auto_check),
                    description = stringResource(R.string.settings_auto_check_desc),
                    checked = autoCheck,
                    onCheckedChange = {
                        autoCheck = it
                        preferences.autoCheckUpdates = it
                    }
                )

                NumericSetting(
                    title = stringResource(R.string.settings_interval),
                    description = stringResource(R.string.settings_interval_desc),
                    value = intervalText,
                    isError = !intervalValid,
                    errorText = stringResource(R.string.settings_invalid_interval),
                    decimal = true,
                    onValueChange = { raw ->
                        intervalText = raw
                        val seconds = raw.trim().toDoubleOrNull()
                        if (seconds != null && seconds.isFinite() && seconds >= 0.0 && seconds <= 60.0) {
                            preferences.operationIntervalMs = (seconds * 1000.0).roundToLong()
                        }
                    }
                )

                NumericSetting(
                    title = stringResource(R.string.settings_long_press),
                    description = stringResource(R.string.settings_long_press_desc),
                    value = longPressText,
                    isError = !longPressValid,
                    errorText = stringResource(R.string.settings_invalid_long_press),
                    decimal = false,
                    onValueChange = { raw ->
                        longPressText = raw
                        val millis = raw.trim().toLongOrNull()
                        if (millis != null && millis in 100L..10000L) {
                            preferences.longPressMs = millis
                        }
                    }
                )

                TextButton(
                    onClick = {
                        preferences.resetToDefaults()
                        autoCheck = preferences.autoCheckUpdates
                        intervalText = OperationDraft.formatDelaySeconds(preferences.operationIntervalMs)
                        longPressText = preferences.longPressMs.toString()
                        android.widget.Toast.makeText(
                            context,
                            R.string.settings_defaults_restored,
                            android.widget.Toast.LENGTH_SHORT
                        ).show()
                    }
                ) {
                    Text(stringResource(R.string.settings_reset))
                }
            }
        },
        confirmButton = {
            TextButton(onClick = onDismiss) {
                Text(stringResource(R.string.settings_done))
            }
        }
    )
}

@Composable
private fun SettingSwitchRow(
    title: String,
    description: String,
    checked: Boolean,
    onCheckedChange: (Boolean) -> Unit
) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        Column(modifier = Modifier.weight(1f)) {
            Text(text = title, style = MaterialTheme.typography.titleSmall)
            Text(
                text = description,
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
        }
        Switch(checked = checked, onCheckedChange = onCheckedChange)
    }
}

@Composable
private fun NumericSetting(
    title: String,
    description: String,
    value: String,
    isError: Boolean,
    errorText: String,
    decimal: Boolean,
    onValueChange: (String) -> Unit
) {
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text(text = title, style = MaterialTheme.typography.titleSmall)
        OutlinedTextField(
            value = value,
            onValueChange = { raw ->
                val filtered = raw.filter { character ->
                    character.isDigit() || (decimal && character == '.')
                }.take(12)
                val dotCount = filtered.count { it == '.' }
                if (dotCount <= 1) {
                    onValueChange(filtered)
                }
            },
            singleLine = true,
            isError = isError,
            supportingText = {
                Text(if (isError) errorText else description)
            },
            keyboardOptions = KeyboardOptions(
                keyboardType = if (decimal) KeyboardType.Decimal else KeyboardType.Number
            ),
            modifier = Modifier.fillMaxWidth()
        )
    }
}

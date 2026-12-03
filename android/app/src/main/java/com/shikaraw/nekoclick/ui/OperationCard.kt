package com.shikaraw.nekoclick.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ArrowDropDown
import androidx.compose.material.icons.filled.ContentCopy
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.KeyboardArrowDown
import androidx.compose.material.icons.filled.KeyboardArrowUp
import androidx.compose.material.icons.filled.MyLocation
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedCard
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import com.shikaraw.nekoclick.R
import com.shikaraw.nekoclick.model.OpType
import com.shikaraw.nekoclick.model.OperationDraft

@Composable
fun OperationCard(
    index: Int,
    operation: OperationDraft,
    enabled: Boolean,
    canMoveUp: Boolean,
    canMoveDown: Boolean,
    onOperationChange: (OperationDraft) -> Unit,
    onMoveUp: () -> Unit,
    onMoveDown: () -> Unit,
    onDuplicate: () -> Unit,
    onDelete: () -> Unit,
    onPickPoint: (Int) -> Unit
) {
    OutlinedCard(modifier = Modifier.fillMaxWidth()) {
        Column(
            modifier = Modifier.padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(
                    text = stringResource(R.string.step_number, index + 1),
                    style = MaterialTheme.typography.titleSmall,
                    color = MaterialTheme.colorScheme.primary,
                    modifier = Modifier.weight(1f)
                )
                CompactIconButton(
                    icon = Icons.Filled.KeyboardArrowUp,
                    contentDescription = stringResource(R.string.action_move_up),
                    enabled = enabled && canMoveUp,
                    onClick = onMoveUp
                )
                CompactIconButton(
                    icon = Icons.Filled.KeyboardArrowDown,
                    contentDescription = stringResource(R.string.action_move_down),
                    enabled = enabled && canMoveDown,
                    onClick = onMoveDown
                )
                CompactIconButton(
                    icon = Icons.Filled.ContentCopy,
                    contentDescription = stringResource(R.string.action_duplicate),
                    enabled = enabled,
                    onClick = onDuplicate
                )
                CompactIconButton(
                    icon = Icons.Filled.Delete,
                    contentDescription = stringResource(R.string.action_delete),
                    enabled = enabled,
                    onClick = onDelete
                )
            }

            OperationTypeButton(
                operation = operation,
                enabled = enabled,
                onOperationChange = onOperationChange
            )

            when (operation.type) {
                OpType.CLICK, OpType.DOUBLE_CLICK, OpType.LONG_PRESS -> {
                    Row(
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        ParameterField(
                            value = operation.x1,
                            onValueChange = { onOperationChange(operation.copy(x1 = it)) },
                            label = stringResource(R.string.param_x),
                            enabled = enabled,
                            modifier = Modifier.weight(1f)
                        )
                        ParameterField(
                            value = operation.y1,
                            onValueChange = { onOperationChange(operation.copy(y1 = it)) },
                            label = stringResource(R.string.param_y),
                            enabled = enabled,
                            modifier = Modifier.weight(1f)
                        )
                        PickButton(
                            text = stringResource(R.string.action_pick),
                            contentDescription = stringResource(R.string.action_pick),
                            enabled = enabled,
                            onClick = { onPickPoint(0) }
                        )
                    }
                }

                OpType.SWIPE -> {
                    Row(
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        ParameterField(
                            value = operation.x1,
                            onValueChange = { onOperationChange(operation.copy(x1 = it)) },
                            label = stringResource(R.string.param_start_x),
                            enabled = enabled,
                            modifier = Modifier.weight(1f)
                        )
                        ParameterField(
                            value = operation.y1,
                            onValueChange = { onOperationChange(operation.copy(y1 = it)) },
                            label = stringResource(R.string.param_start_y),
                            enabled = enabled,
                            modifier = Modifier.weight(1f)
                        )
                        PickButton(
                            text = stringResource(R.string.point_start),
                            contentDescription = stringResource(R.string.action_pick_start),
                            enabled = enabled,
                            onClick = { onPickPoint(0) }
                        )
                    }
                    Row(
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        ParameterField(
                            value = operation.x2,
                            onValueChange = { onOperationChange(operation.copy(x2 = it)) },
                            label = stringResource(R.string.param_end_x),
                            enabled = enabled,
                            modifier = Modifier.weight(1f)
                        )
                        ParameterField(
                            value = operation.y2,
                            onValueChange = { onOperationChange(operation.copy(y2 = it)) },
                            label = stringResource(R.string.param_end_y),
                            enabled = enabled,
                            modifier = Modifier.weight(1f)
                        )
                        PickButton(
                            text = stringResource(R.string.point_end),
                            contentDescription = stringResource(R.string.action_pick_end),
                            enabled = enabled,
                            onClick = { onPickPoint(1) }
                        )
                    }
                    ParameterField(
                        value = operation.duration,
                        onValueChange = { onOperationChange(operation.copy(duration = it)) },
                        label = stringResource(R.string.param_swipe_duration),
                        enabled = enabled,
                        modifier = Modifier.fillMaxWidth()
                    )
                }

                OpType.DELAY -> {
                    ParameterField(
                        value = operation.duration,
                        onValueChange = { onOperationChange(operation.copy(duration = it)) },
                        label = stringResource(R.string.param_delay_seconds),
                        enabled = enabled,
                        decimal = true,
                        modifier = Modifier.fillMaxWidth()
                    )
                }

                OpType.BACK, OpType.HOME, OpType.RECENTS -> {
                    Text(
                        text = stringResource(R.string.op_no_parameters),
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                }
            }
        }
    }
}

@Composable
private fun OperationTypeButton(
    operation: OperationDraft,
    enabled: Boolean,
    onOperationChange: (OperationDraft) -> Unit
) {
    var expanded by remember { mutableStateOf(false) }
    LaunchedEffect(enabled) {
        if (!enabled) expanded = false
    }

    Box(modifier = Modifier.fillMaxWidth()) {
        OutlinedButton(
            onClick = { if (enabled) expanded = true },
            enabled = enabled,
            modifier = Modifier.fillMaxWidth(),
            contentPadding = PaddingValues(horizontal = 14.dp, vertical = 10.dp)
        ) {
            Text(
                text = stringResource(opLabelRes(operation.type)),
                modifier = Modifier.weight(1f),
                textAlign = TextAlign.Start
            )
            Icon(
                imageVector = Icons.Filled.ArrowDropDown,
                contentDescription = null
            )
        }
        DropdownMenu(
            expanded = expanded,
            onDismissRequest = { expanded = false }
        ) {
            OpType.entries.forEach { type ->
                DropdownMenuItem(
                    text = { Text(stringResource(opLabelRes(type))) },
                    onClick = {
                        expanded = false
                        onOperationChange(operation.withType(type))
                    }
                )
            }
        }
    }
}

@Composable
private fun ParameterField(
    value: String,
    onValueChange: (String) -> Unit,
    label: String,
    enabled: Boolean,
    modifier: Modifier = Modifier,
    decimal: Boolean = false
) {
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
        label = { Text(label) },
        singleLine = true,
        enabled = enabled,
        keyboardOptions = KeyboardOptions(
            keyboardType = if (decimal) KeyboardType.Decimal else KeyboardType.Number
        ),
        modifier = modifier
    )
}

@Composable
private fun PickButton(
    text: String,
    contentDescription: String,
    enabled: Boolean,
    onClick: () -> Unit
) {
    OutlinedButton(
        onClick = onClick,
        enabled = enabled,
        contentPadding = PaddingValues(horizontal = 10.dp),
        modifier = Modifier.height(56.dp)
    ) {
        Icon(
            imageVector = Icons.Filled.MyLocation,
            contentDescription = contentDescription,
            modifier = Modifier.size(18.dp)
        )
        Spacer(modifier = Modifier.width(4.dp))
        Text(text = text, style = MaterialTheme.typography.labelMedium)
    }
}

@Composable
private fun CompactIconButton(
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    contentDescription: String,
    enabled: Boolean,
    onClick: () -> Unit
) {
    IconButton(
        onClick = onClick,
        enabled = enabled,
        modifier = Modifier.size(36.dp)
    ) {
        Icon(
            imageVector = icon,
            contentDescription = contentDescription,
            modifier = Modifier.size(20.dp)
        )
    }
}

package com.shikaraw.nekoclick.ui

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.provider.Settings
import android.widget.Toast
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.Info
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedCard
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import com.shikaraw.nekoclick.R
import com.shikaraw.nekoclick.model.AppPreferences
import com.shikaraw.nekoclick.model.OpType
import com.shikaraw.nekoclick.model.Operation
import com.shikaraw.nekoclick.model.OperationDraft
import com.shikaraw.nekoclick.model.PlanDocument
import com.shikaraw.nekoclick.model.PlanRepository
import com.shikaraw.nekoclick.model.PlanTextFormatter
import com.shikaraw.nekoclick.model.PlanTextParser
import com.shikaraw.nekoclick.model.ParseIssue
import com.shikaraw.nekoclick.model.ParseIssueKind
import com.shikaraw.nekoclick.service.ClickAccessibilityService
import com.shikaraw.nekoclick.service.ExecutionState
import java.util.Locale
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

private data class PickTarget(val uid: Long, val point: Int)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun MainScreen(
    preferences: AppPreferences,
    versionName: String,
    onCheckUpdates: () -> Unit,
    onExit: () -> Unit
) {
    val context = LocalContext.current
    val repository = remember { PlanRepository(context) }
    val initial = remember { repository.load() }

    var planName by rememberSaveable { mutableStateOf(initial.name) }
    val operations = remember {
        mutableStateListOf<OperationDraft>().apply { addAll(initial.operations) }
    }
    var repeatText by rememberSaveable { mutableStateOf(preferences.lastRepeatCount.toString()) }
    var overlayEnabled by remember { mutableStateOf(preferences.overlayEnabled) }
    var settingsOpen by rememberSaveable { mutableStateOf(false) }
    var aboutOpen by rememberSaveable { mutableStateOf(false) }
    var serviceDialogOpen by remember { mutableStateOf(false) }
    var clearDialogOpen by remember { mutableStateOf(false) }
    var leaveDialogOpen by remember { mutableStateOf(false) }
    var errorDialog by remember { mutableStateOf<Pair<String, String>?>(null) }
    var pendingPick by remember { mutableStateOf<PickTarget?>(null) }
    var pendingExportText by remember { mutableStateOf<String?>(null) }
    var dismissedCompletionId by rememberSaveable { mutableStateOf(-1L) }
    var addMenuExpanded by remember { mutableStateOf(false) }
    var settingsOverlayEnabled by remember { mutableStateOf(preferences.overlayEnabled) }

    val snackbarHostState = remember { SnackbarHostState() }
    val scope = rememberCoroutineScope()
    val listState = rememberLazyListState()

    val connected by ClickAccessibilityService.connected.collectAsState()
    val overlayVisible by ClickAccessibilityService.overlayVisible.collectAsState()
    val runState by ExecutionState.state.collectAsState()
    val isRunning = runState.running

    val document = PlanDocument(planName, operations.toList())
    LaunchedEffect(document) {
        repository.save(document)
    }

    val showSnackbar: (String) -> Unit = { message ->
        scope.launch { snackbarHostState.showSnackbar(message) }
    }

    fun openAccessibilitySettings() {
        try {
            context.startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))
        } catch (_: Exception) {
            showSnackbar(context.getString(R.string.toast_open_settings_failed))
        }
    }

    fun setOverlayEnabled(enabled: Boolean) {
        overlayEnabled = enabled
        settingsOverlayEnabled = enabled
        preferences.overlayEnabled = enabled
        val service = ClickAccessibilityService.instance
        if (service == null) {
            Toast.makeText(context, R.string.toast_overlay_waiting, Toast.LENGTH_SHORT).show()
        } else {
            service.setOverlayEnabled(enabled)
            Toast.makeText(
                context,
                if (enabled) R.string.toast_overlay_enabled else R.string.toast_overlay_disabled,
                Toast.LENGTH_SHORT
            ).show()
        }
    }

    fun updateOperation(index: Int, operation: OperationDraft) {
        if (!isRunning && index in operations.indices) {
            operations[index] = operation
        }
    }

    fun moveOperation(index: Int, offset: Int) {
        if (isRunning || index !in operations.indices) return
        val target = index + offset
        if (target !in operations.indices) return
        val operation = operations.removeAt(index)
        operations.add(target, operation)
    }

    fun duplicateOperation(index: Int) {
        if (isRunning || index !in operations.indices) return
        val source = operations[index]
        operations.add(index + 1, source.copy(uid = OperationDraft.newUid()))
    }

    fun deleteOperation(index: Int) {
        if (isRunning || index !in operations.indices) return
        operations.removeAt(index)
    }

    fun addOperation(type: OpType) {
        if (isRunning) return
        operations.add(OperationDraft(type = type))
        scope.launch {
            delay(120)
            runCatching { listState.animateScrollToItem(3 + operations.lastIndex) }
        }
    }

    val pickLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.StartActivityForResult()
    ) { result ->
        val target = pendingPick
        pendingPick = null
        if (target == null || result.resultCode != Activity.RESULT_OK) return@rememberLauncherForActivityResult
        val data = result.data ?: return@rememberLauncherForActivityResult
        val x = data.getIntExtra(PickPointActivity.EXTRA_X, -1)
        val y = data.getIntExtra(PickPointActivity.EXTRA_Y, -1)
        if (x < 0 || y < 0) return@rememberLauncherForActivityResult
        val index = operations.indexOfFirst { it.uid == target.uid }
        if (index < 0) return@rememberLauncherForActivityResult
        val current = operations[index]
        operations[index] = if (target.point == 0) {
            current.copy(x1 = x.toString(), y1 = y.toString())
        } else {
            current.copy(x2 = x.toString(), y2 = y.toString())
        }
    }

    fun launchPicker(uid: Long, point: Int) {
        pendingPick = PickTarget(uid, point)
        try {
            pickLauncher.launch(Intent(context, PickPointActivity::class.java))
        } catch (_: Exception) {
            pendingPick = null
            showSnackbar(context.getString(R.string.pick_point_unavailable))
        }
    }

    val importLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.OpenDocument()
    ) { uri ->
        if (uri == null) return@rememberLauncherForActivityResult
        scope.launch {
            var text: String? = null
            var failure: Throwable? = null
            withContext(Dispatchers.IO) {
                try {
                    text = context.contentResolver.openInputStream(uri)?.use { input ->
                        input.bufferedReader(Charsets.UTF_8).readText()
                    }
                } catch (throwable: Throwable) {
                    failure = throwable
                }
            }
            val readFailure = failure
            if (readFailure != null) {
                errorDialog = context.getString(R.string.import_failed_title) to
                    context.getString(
                        R.string.import_read_failed,
                        readFailure.message ?: readFailure.javaClass.simpleName
                    )
                return@launch
            }
            val content = text.orEmpty()
            if (content.isBlank()) {
                errorDialog = context.getString(R.string.import_failed_title) to
                    context.getString(R.string.import_empty)
                return@launch
            }
            val parsed = PlanTextParser.parse(content)
            if (parsed.errors.isNotEmpty()) {
                val details = parsed.errors.take(8).mapIndexed { index, issue ->
                    context.getString(
                        R.string.parse_issue_line,
                        index + 1,
                        describeParseIssue(context, issue)
                    )
                }.joinToString("\n")
                errorDialog = context.getString(R.string.import_failed_title) to
                    context.getString(R.string.import_parse_failed) + "\n\n" + details
                return@launch
            }
            if (parsed.operations.isEmpty()) {
                errorDialog = context.getString(R.string.import_failed_title) to
                    context.getString(R.string.import_empty)
                return@launch
            }

            operations.clear()
            parsed.operations.forEach { operations.add(OperationDraft.fromOperation(it)) }
            val skipped = parsed.warnings.mapNotNull { it.operation?.uppercase(Locale.US) ?: it.token }
                .distinct()
            if (skipped.isEmpty()) {
                showSnackbar(
                    context.getString(R.string.import_success, parsed.operations.size)
                )
            } else {
                showSnackbar(
                    context.getString(
                        R.string.import_success_skipped,
                        parsed.operations.size,
                        skipped.joinToString(context.getString(R.string.list_separator))
                    )
                )
            }
        }
    }

    val exportLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.CreateDocument("text/plain")
    ) { uri ->
        val payload = pendingExportText
        pendingExportText = null
        if (uri == null || payload == null) return@rememberLauncherForActivityResult
        scope.launch {
            var failure: String? = null
            withContext(Dispatchers.IO) {
                try {
                    val output = context.contentResolver.openOutputStream(uri)
                        ?: throw IllegalStateException("null output stream")
                    output.use { stream ->
                        stream.write(payload.toByteArray(Charsets.UTF_8))
                    }
                } catch (throwable: Throwable) {
                    failure = throwable.message ?: throwable.javaClass.simpleName
                }
            }
            val error = failure
            if (error == null) {
                showSnackbar(context.getString(R.string.export_success))
            } else {
                showSnackbar(context.getString(R.string.export_failed, error))
            }
        }
    }

    fun exportPlan() {
        if (isRunning) return
        val canonical = ArrayList<Operation>(operations.size)
        for ((index, draft) in operations.withIndex()) {
            val operation = draft.toOperationOrNull()
            if (operation == null) {
                errorDialog = context.getString(R.string.export_invalid_title) to
                    context.getString(
                        R.string.export_invalid_message,
                        index + 1,
                        context.getString(opLabelRes(draft.type))
                    )
                return
            }
            canonical += operation
        }
        if (canonical.isEmpty()) {
            errorDialog = context.getString(R.string.cannot_execute_title) to
                context.getString(R.string.toast_plan_empty)
            return
        }
        pendingExportText = PlanTextFormatter.format(canonical)
        val baseName = planName.ifBlank { context.getString(R.string.plan_default_name) }
            .replace(Regex("[\\\\/:*?\"<>|]"), "_")
            .take(40)
        exportLauncher.launch("$baseName.txt")
    }

    fun executePlan() {
        if (isRunning) return
        val repeat = repeatText.trim().toIntOrNull()?.takeIf { it in 1..9999 }
        if (repeat == null) {
            errorDialog = context.getString(R.string.cannot_execute_title) to
                context.getString(R.string.invalid_repeat_count)
            return
        }
        if (operations.isEmpty()) {
            errorDialog = context.getString(R.string.cannot_execute_title) to
                context.getString(R.string.toast_plan_empty)
            return
        }
        val canonical = ArrayList<Operation>(operations.size)
        for ((index, draft) in operations.withIndex()) {
            val operation = draft.toOperationOrNull()
            if (operation == null) {
                errorDialog = context.getString(R.string.cannot_execute_title) to
                    context.getString(
                        R.string.validation_incomplete,
                        index + 1,
                        context.getString(opLabelRes(draft.type))
                    )
                return
            }
            canonical += operation
        }
        val service = ClickAccessibilityService.instance
        if (service == null) {
            serviceDialogOpen = true
            return
        }
        val started = service.startExecution(
            operations = canonical,
            repeatCount = repeat,
            intervalMs = preferences.operationIntervalMs,
            longPressMs = preferences.longPressMs
        )
        if (started) {
            preferences.lastRepeatCount = repeat
        } else if (!ExecutionState.state.value.running) {
            showSnackbar(context.getString(R.string.toast_service_not_connected))
        }
    }

    fun stopPlan() {
        ClickAccessibilityService.instance?.stopExecution()
        showSnackbar(context.getString(R.string.toast_execution_stopped))
    }

    BackHandler(enabled = isRunning && !leaveDialogOpen) {
        leaveDialogOpen = true
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = {
                    Row(verticalAlignment = Alignment.Bottom) {
                        Text(
                            text = stringResource(R.string.app_name),
                            fontWeight = FontWeight.Bold
                        )
                        Spacer(modifier = Modifier.width(8.dp))
                        Text(
                            text = stringResource(R.string.app_version, versionName),
                            fontSize = 12.sp,
                            color = Color.White.copy(alpha = 0.78f)
                        )
                    }
                },
                actions = {
                    IconButton(onClick = onCheckUpdates) {
                        Icon(
                            imageVector = Icons.Filled.Refresh,
                            contentDescription = stringResource(R.string.action_check_update)
                        )
                    }
                    IconButton(onClick = { settingsOpen = true }) {
                        Icon(
                            imageVector = Icons.Filled.Settings,
                            contentDescription = stringResource(R.string.action_settings)
                        )
                    }
                    IconButton(onClick = { aboutOpen = true }) {
                        Icon(
                            imageVector = Icons.Filled.Info,
                            contentDescription = stringResource(R.string.action_about)
                        )
                    }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = NekoBlue,
                    titleContentColor = Color.White,
                    actionIconContentColor = Color.White
                )
            )
        },
        bottomBar = {
            ExecutionBar(
                repeatText = repeatText,
                onRepeatChange = { raw ->
                    repeatText = raw.filter { it.isDigit() }.take(4)
                },
                runState = runState,
                onExecute = ::executePlan,
                onStop = ::stopPlan
            )
        },
        snackbarHost = { SnackbarHost(hostState = snackbarHostState) }
    ) { innerPadding ->
        LazyColumn(
            state = listState,
            modifier = Modifier
                .fillMaxSize()
                .padding(innerPadding),
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            item(key = "service") {
                ServiceStatusCard(
                    connected = connected,
                    onOpenSettings = ::openAccessibilitySettings
                )
            }

            item(key = "overlay") {
                OverlayCard(
                    connected = connected,
                    overlayVisible = overlayVisible,
                    overlayEnabled = overlayEnabled,
                    onOverlayEnabledChange = ::setOverlayEnabled
                )
            }

            item(key = "plan") {
                PlanHeaderCard(
                    planName = planName,
                    operationCount = operations.size,
                    enabled = !isRunning,
                    onPlanNameChange = { planName = it.take(60) },
                    onImport = {
                        importLauncher.launch(
                            arrayOf("text/plain", "application/octet-stream")
                        )
                    },
                    onExport = ::exportPlan,
                    onClear = { clearDialogOpen = true }
                )
            }

            if (operations.isEmpty()) {
                item(key = "empty") {
                    EmptyPlanCard()
                }
            }

            itemsIndexed(
                items = operations,
                key = { _, operation -> operation.uid }
            ) { index, operation ->
                OperationCard(
                    index = index,
                    operation = operation,
                    enabled = !isRunning,
                    canMoveUp = index > 0,
                    canMoveDown = index < operations.lastIndex,
                    onOperationChange = { updated -> updateOperation(index, updated) },
                    onMoveUp = { moveOperation(index, -1) },
                    onMoveDown = { moveOperation(index, 1) },
                    onDuplicate = { duplicateOperation(index) },
                    onDelete = { deleteOperation(index) },
                    onPickPoint = { point -> launchPicker(operation.uid, point) }
                )
            }

            item(key = "add") {
                Box(modifier = Modifier.fillMaxWidth()) {
                    OutlinedButton(
                        onClick = { if (!isRunning) addMenuExpanded = true },
                        enabled = !isRunning,
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Icon(
                            imageVector = Icons.Filled.Add,
                            contentDescription = null,
                            modifier = Modifier.size(20.dp)
                        )
                        Spacer(modifier = Modifier.width(8.dp))
                        Text(stringResource(R.string.plan_add_operation))
                    }
                    DropdownMenu(
                        expanded = addMenuExpanded,
                        onDismissRequest = { addMenuExpanded = false }
                    ) {
                        OpType.entries.forEach { type ->
                            DropdownMenuItem(
                                text = { Text(stringResource(opLabelRes(type))) },
                                onClick = {
                                    addMenuExpanded = false
                                    addOperation(type)
                                }
                            )
                        }
                    }
                }
            }
        }
    }

    if (settingsOpen) {
        SettingsDialog(
            preferences = preferences,
            overlayEnabled = settingsOverlayEnabled,
            onOverlayEnabledChange = ::setOverlayEnabled,
            onDismiss = { settingsOpen = false }
        )
    }

    if (aboutOpen) {
        AboutDialog(
            versionName = versionName,
            onDismiss = { aboutOpen = false }
        )
    }

    if (serviceDialogOpen) {
        AlertDialog(
            onDismissRequest = { serviceDialogOpen = false },
            title = { Text(stringResource(R.string.accessibility_disconnected_title)) },
            text = { Text(stringResource(R.string.accessibility_disconnected_desc)) },
            confirmButton = {
                Button(
                    onClick = {
                        serviceDialogOpen = false
                        openAccessibilitySettings()
                    }
                ) {
                    Text(stringResource(R.string.accessibility_open_settings))
                }
            },
            dismissButton = {
                TextButton(onClick = { serviceDialogOpen = false }) {
                    Text(stringResource(R.string.action_cancel))
                }
            }
        )
    }

    if (clearDialogOpen) {
        AlertDialog(
            onDismissRequest = { clearDialogOpen = false },
            title = { Text(stringResource(R.string.plan_clear_confirm_title)) },
            text = { Text(stringResource(R.string.plan_clear_confirm_message)) },
            confirmButton = {
                TextButton(
                    onClick = {
                        operations.clear()
                        clearDialogOpen = false
                    }
                ) {
                    Text(
                        text = stringResource(R.string.plan_clear_confirm_action),
                        color = MaterialTheme.colorScheme.error
                    )
                }
            },
            dismissButton = {
                TextButton(onClick = { clearDialogOpen = false }) {
                    Text(stringResource(R.string.action_cancel))
                }
            }
        )
    }

    val currentError = errorDialog
    if (currentError != null) {
        AlertDialog(
            onDismissRequest = { errorDialog = null },
            title = { Text(currentError.first) },
            text = {
                Column(
                    modifier = Modifier
                        .heightIn(max = 420.dp)
                        .verticalScroll(rememberScrollState())
                ) {
                    Text(currentError.second)
                }
            },
            confirmButton = {
                TextButton(onClick = { errorDialog = null }) {
                    Text(stringResource(R.string.action_ok))
                }
            }
        )
    }

    val completion = runState.completion
    if (completion != null && completion.id != dismissedCompletionId) {
        AlertDialog(
            onDismissRequest = {
                dismissedCompletionId = completion.id
                ExecutionState.clearCompletion()
            },
            title = {
                Text(
                    stringResource(
                        if (completion.cancelled) {
                            R.string.completion_stopped_title
                        } else {
                            R.string.completion_title
                        }
                    )
                )
            },
            text = {
                Column(
                    modifier = Modifier
                        .heightIn(max = 360.dp)
                        .verticalScroll(rememberScrollState())
                ) {
                    Text(
                        stringResource(
                            R.string.completion_summary,
                            completion.success,
                            completion.failed
                        )
                    )
                    if (completion.errors.isNotEmpty()) {
                        Spacer(modifier = Modifier.height(12.dp))
                        Text(
                            text = stringResource(R.string.completion_errors_title),
                            style = MaterialTheme.typography.titleSmall
                        )
                        completion.errors.take(8).forEach { error ->
                            Text(
                                text = stringResource(R.string.completion_error_item, error),
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.error
                            )
                        }
                    }
                }
            },
            confirmButton = {
                TextButton(
                    onClick = {
                        dismissedCompletionId = completion.id
                        ExecutionState.clearCompletion()
                    }
                ) {
                    Text(stringResource(R.string.completion_ok))
                }
            }
        )
    }

    if (leaveDialogOpen) {
        Dialog(onDismissRequest = { leaveDialogOpen = false }) {
            Surface(
                shape = MaterialTheme.shapes.extraLarge,
                color = MaterialTheme.colorScheme.surface,
                tonalElevation = 6.dp
            ) {
                Column(
                    modifier = Modifier.padding(24.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Text(
                        text = stringResource(R.string.leave_running_title),
                        style = MaterialTheme.typography.headlineSmall
                    )
                    Text(
                        text = stringResource(R.string.leave_running_message),
                        style = MaterialTheme.typography.bodyMedium
                    )
                    Spacer(modifier = Modifier.height(4.dp))
                    Button(
                        onClick = { leaveDialogOpen = false },
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Text(stringResource(R.string.leave_running_stay))
                    }
                    TextButton(
                        onClick = {
                            leaveDialogOpen = false
                            onExit()
                        },
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Text(stringResource(R.string.leave_running_background))
                    }
                    TextButton(
                        onClick = {
                            stopPlan()
                            leaveDialogOpen = false
                            onExit()
                        },
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Text(
                            text = stringResource(R.string.leave_running_stop),
                            color = MaterialTheme.colorScheme.error
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun ServiceStatusCard(
    connected: Boolean,
    onOpenSettings: () -> Unit
) {
    val containerColor = if (connected) {
        MaterialTheme.colorScheme.primaryContainer
    } else {
        MaterialTheme.colorScheme.errorContainer
    }
    val contentColor = if (connected) {
        MaterialTheme.colorScheme.onPrimaryContainer
    } else {
        MaterialTheme.colorScheme.onErrorContainer
    }

    Card(
        colors = CardDefaults.cardColors(
            containerColor = containerColor,
            contentColor = contentColor
        ),
        modifier = Modifier.fillMaxWidth()
    ) {
        Column(
            modifier = Modifier.padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Icon(
                    imageVector = if (connected) Icons.Filled.CheckCircle else Icons.Filled.Warning,
                    contentDescription = null,
                    modifier = Modifier.size(22.dp)
                )
                Spacer(modifier = Modifier.width(8.dp))
                Text(
                    text = stringResource(
                        if (connected) {
                            R.string.accessibility_connected_title
                        } else {
                            R.string.accessibility_disconnected_title
                        }
                    ),
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.SemiBold
                )
            }
            Text(
                text = stringResource(
                    if (connected) {
                        R.string.accessibility_connected_desc
                    } else {
                        R.string.accessibility_disconnected_desc
                    }
                ),
                style = MaterialTheme.typography.bodySmall
            )
            TextButton(onClick = onOpenSettings) {
                Text(
                    stringResource(
                        if (connected) {
                            R.string.accessibility_open_system_settings
                        } else {
                            R.string.accessibility_open_settings
                        }
                    )
                )
            }
        }
    }
}

@Composable
private fun OverlayCard(
    connected: Boolean,
    overlayVisible: Boolean,
    overlayEnabled: Boolean,
    onOverlayEnabledChange: (Boolean) -> Unit
) {
    OutlinedCard(modifier = Modifier.fillMaxWidth()) {
        Row(
            modifier = Modifier.padding(16.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Column(modifier = Modifier.weight(1f)) {
                Text(
                    text = stringResource(R.string.overlay_title),
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.SemiBold
                )
                Text(
                    text = stringResource(R.string.overlay_desc),
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
                Text(
                    text = stringResource(
                        when {
                            !connected -> R.string.overlay_requires_accessibility
                            overlayVisible -> R.string.overlay_enabled
                            else -> R.string.overlay_disabled
                        }
                    ),
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.primary
                )
            }
            Switch(
                checked = overlayEnabled,
                onCheckedChange = onOverlayEnabledChange
            )
        }
    }
}

@Composable
private fun PlanHeaderCard(
    planName: String,
    operationCount: Int,
    enabled: Boolean,
    onPlanNameChange: (String) -> Unit,
    onImport: () -> Unit,
    onExport: () -> Unit,
    onClear: () -> Unit
) {
    OutlinedCard(modifier = Modifier.fillMaxWidth()) {
        Column(
            modifier = Modifier.padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(
                    text = stringResource(R.string.plan_section_title),
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.SemiBold,
                    modifier = Modifier.weight(1f)
                )
                Text(
                    text = stringResource(R.string.plan_operations_count, operationCount),
                    style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
            }
            OutlinedTextField(
                value = planName,
                onValueChange = onPlanNameChange,
                label = { Text(stringResource(R.string.plan_name_label)) },
                placeholder = { Text(stringResource(R.string.plan_name_placeholder)) },
                singleLine = true,
                enabled = enabled,
                modifier = Modifier.fillMaxWidth()
            )
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(
                    onClick = onImport,
                    enabled = enabled,
                    modifier = Modifier.weight(1f)
                ) {
                    Text(stringResource(R.string.plan_import))
                }
                OutlinedButton(
                    onClick = onExport,
                    enabled = enabled,
                    modifier = Modifier.weight(1f)
                ) {
                    Text(stringResource(R.string.plan_export))
                }
                OutlinedButton(
                    onClick = onClear,
                    enabled = enabled,
                    modifier = Modifier.weight(1f)
                ) {
                    Text(stringResource(R.string.plan_clear))
                }
            }
            if (!enabled) {
                Text(
                    text = stringResource(R.string.plan_running_lock),
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.error
                )
            }
        }
    }
}

@Composable
private fun EmptyPlanCard() {
    OutlinedCard(modifier = Modifier.fillMaxWidth()) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(24.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            Text(
                text = stringResource(R.string.plan_empty_title),
                style = MaterialTheme.typography.titleMedium
            )
            Text(
                text = stringResource(R.string.plan_empty_message),
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                textAlign = TextAlign.Center
            )
        }
    }
}

@Composable
private fun ExecutionBar(
    repeatText: String,
    onRepeatChange: (String) -> Unit,
    runState: com.shikaraw.nekoclick.service.ExecutionRunState,
    onExecute: () -> Unit,
    onStop: () -> Unit
) {
    Surface(
        color = MaterialTheme.colorScheme.surface,
        tonalElevation = 3.dp,
        shadowElevation = 8.dp
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .navigationBarsPadding()
                .padding(horizontal = 16.dp, vertical = 10.dp)
        ) {
            Row(
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                OutlinedTextField(
                    value = repeatText,
                    onValueChange = onRepeatChange,
                    label = { Text(stringResource(R.string.repeat_count_label)) },
                    singleLine = true,
                    enabled = !runState.running,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                    modifier = Modifier.width(96.dp)
                )

                Column(modifier = Modifier.weight(1f)) {
                    Text(
                        text = stringResource(
                            when {
                                runState.stopping -> R.string.stopping
                                runState.running -> R.string.status_running
                                else -> R.string.status_ready
                            }
                        ),
                        style = MaterialTheme.typography.labelLarge,
                        color = if (runState.running) {
                            MaterialTheme.colorScheme.primary
                        } else {
                            MaterialTheme.colorScheme.onSurfaceVariant
                        }
                    )
                    if (runState.running) {
                        Text(
                            text = stringResource(
                                R.string.status_step,
                                runState.step,
                                runState.totalSteps
                            ),
                            style = MaterialTheme.typography.bodySmall
                        )
                        if (runState.operationLabel.isNotBlank()) {
                            Text(
                                text = stringResource(
                                    R.string.status_current_operation,
                                    runState.operationLabel
                                ),
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant
                            )
                        }
                        if (runState.totalRounds > 1) {
                            Text(
                                text = stringResource(
                                    R.string.status_round,
                                    runState.round,
                                    runState.totalRounds
                                ),
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant
                            )
                        }
                    } else {
                        Text(
                            text = stringResource(R.string.status_idle_hint),
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }

                if (runState.running) {
                    Button(
                        onClick = onStop,
                        enabled = !runState.stopping,
                        colors = ButtonDefaults.buttonColors(
                            containerColor = MaterialTheme.colorScheme.error,
                            contentColor = MaterialTheme.colorScheme.onError
                        )
                    ) {
                        Text(
                            stringResource(
                                if (runState.stopping) R.string.stopping else R.string.stop
                            )
                        )
                    }
                } else {
                    Button(onClick = onExecute) {
                        Icon(
                            imageVector = Icons.Filled.PlayArrow,
                            contentDescription = null,
                            modifier = Modifier.size(20.dp)
                        )
                        Spacer(modifier = Modifier.width(4.dp))
                        Text(stringResource(R.string.execute))
                    }
                }
            }

            if (runState.running) {
                LinearProgressIndicator(
                    progress = {
                        if (runState.totalSteps > 0) {
                            runState.step.toFloat() / runState.totalSteps.toFloat()
                        } else {
                            0f
                        }
                    },
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(top = 8.dp)
                )
            }
        }
    }
}

private fun describeParseIssue(context: Context, issue: ParseIssue): String = when (issue.kind) {
    ParseIssueKind.EMPTY_INPUT -> context.getString(R.string.parse_error_empty)
    ParseIssueKind.MALFORMED -> context.getString(R.string.parse_error_malformed, issue.token)
    ParseIssueKind.UNKNOWN_OPERATION -> context.getString(
        R.string.parse_error_unknown_operation,
        issue.operation ?: issue.token
    )
    ParseIssueKind.ARGUMENT_COUNT -> context.getString(
        R.string.parse_error_argument_count,
        issue.operation ?: "",
        issue.expected,
        issue.actual
    )
    ParseIssueKind.INVALID_ARGUMENT -> context.getString(
        R.string.parse_error_invalid_argument,
        issue.operation ?: "",
        issue.argument ?: issue.token
    )
    ParseIssueKind.UNSUPPORTED_OPERATION -> context.getString(
        R.string.parse_issue_unsupported,
        issue.operation ?: issue.token
    )
}

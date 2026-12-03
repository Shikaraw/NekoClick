package com.shikaraw.nekoclick.service

import android.accessibilityservice.AccessibilityService
import android.accessibilityservice.AccessibilityService.GestureResultCallback
import android.accessibilityservice.GestureDescription
import android.content.res.Configuration
import android.graphics.Path
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import android.util.Log
import android.view.accessibility.AccessibilityEvent
import android.widget.Toast
import androidx.annotation.StringRes
import com.shikaraw.nekoclick.R
import com.shikaraw.nekoclick.model.AppPreferences
import com.shikaraw.nekoclick.model.OpType
import com.shikaraw.nekoclick.model.Operation
import com.shikaraw.nekoclick.model.PlanRepository
import com.shikaraw.nekoclick.overlay.OverlayController
import com.shikaraw.nekoclick.ui.opLabelRes
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.RejectedExecutionException
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

/**
 * NekoClick 的无障碍服务：用 dispatchGesture 执行点击 / 长按 / 滑动，
 * 用 performGlobalAction 执行返回 / 主页 / 最近任务。
 *
 * 服务只负责“执行计划”，不会读取窗口内容（canRetrieveWindowContent=false），
 * 也不会采集任何数据。
 */
class ClickAccessibilityService : AccessibilityService() {

    companion object {
        private const val TAG = "NekoClickService"
        private const val CLICK_DURATION_MS = 40L
        private const val DOUBLE_CLICK_GAP_MS = 90L
        private const val GESTURE_TIMEOUT_EXTRA_MS = 3000L
        private const val GLOBAL_ACTION_TIMEOUT_MS = 2000L
        private const val GLOBAL_ACTION_SETTLE_MS = 120L

        @Volatile
        var instance: ClickAccessibilityService? = null
            private set

        val isConnected: Boolean
            get() = instance != null

        private val _connected = MutableStateFlow(false)
        val connected: StateFlow<Boolean> = _connected.asStateFlow()

        private val _overlayVisible = MutableStateFlow(false)
        val overlayVisible: StateFlow<Boolean> = _overlayVisible.asStateFlow()
    }

    private lateinit var preferences: AppPreferences
    private lateinit var repository: PlanRepository

    private val mainHandler = Handler(Looper.getMainLooper())
    private val executor = Executors.newSingleThreadExecutor { runnable ->
        Thread(runnable, "NekoClick-Executor").apply { isDaemon = true }
    }
    private val cancelled = AtomicBoolean(false)
    private val startLock = Any()

    @Volatile
    private var running = false

    @Volatile
    private var destroyed = false

    @Volatile
    private var overlayController: OverlayController? = null
    override fun onCreate() {
        super.onCreate()
        preferences = AppPreferences(this)
        repository = PlanRepository(this)
    }

    override fun onServiceConnected() {
        super.onServiceConnected()
        instance = this
        _connected.value = true
        if (preferences.overlayEnabled) {
            showOverlay()
        }
        renderOverlay()
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        // 不读取窗口内容，因此不需要处理任何事件。
    }

    override fun onInterrupt() {
        stopExecution()
    }

    override fun onConfigurationChanged(newConfig: Configuration) {
        super.onConfigurationChanged(newConfig)
        overlayController?.clampToScreen()
    }

    override fun onDestroy() {
        destroyed = true
        cancelled.set(true)
        overlayController?.hide()
        overlayController = null
        _overlayVisible.value = false
        executor.shutdownNow()
        if (instance === this) {
            instance = null
        }
        _connected.value = false
        ExecutionState.reset()
        super.onDestroy()
    }

    // ---------------------------------------------------------------------
    // 供 UI / 悬浮窗调用
    // ---------------------------------------------------------------------

    fun startExecution(
        operations: List<Operation>,
        repeatCount: Int,
        intervalMs: Long,
        longPressMs: Long
    ): Boolean {
        if (destroyed || operations.isEmpty()) return false

        val safeRepeat = repeatCount.coerceIn(1, 9999)
        val safeInterval = intervalMs.coerceIn(
            AppPreferences.MIN_INTERVAL_MS,
            AppPreferences.MAX_INTERVAL_MS
        )
        val safeLongPress = longPressMs.coerceIn(
            AppPreferences.MIN_LONG_PRESS_MS,
            AppPreferences.MAX_LONG_PRESS_MS
        )

        synchronized(startLock) {
            if (running) return false
            running = true
        }

        cancelled.set(false)
        val runId = ExecutionState.nextRunId()
        val totalSteps = operations.size * safeRepeat
        ExecutionState.update {
            ExecutionRunState(
                running = true,
                totalSteps = totalSteps,
                totalRounds = safeRepeat,
                runId = runId
            )
        }
        renderOverlay()

        val snapshot = ArrayList(operations)
        return try {
            executor.execute {
                executePlan(snapshot, safeRepeat, safeInterval, safeLongPress, runId)
            }
            true
        } catch (exception: RejectedExecutionException) {
            running = false
            ExecutionState.update { it.copy(running = false) }
            renderOverlay()
            false
        }
    }

    fun stopExecution() {
        if (!ExecutionState.state.value.running) return
        cancelled.set(true)
        ExecutionState.update { it.copy(stopping = true) }
        renderOverlay()
    }

    fun setOverlayEnabled(enabled: Boolean) {
        preferences.overlayEnabled = enabled
        mainHandler.post {
            if (destroyed) return@post
            if (enabled) {
                if (_connected.value) {
                    showOverlay()
                } else {
                    _overlayVisible.value = false
                }
            } else {
                hideOverlay()
            }
        }
    }

    private fun showOverlay() {
        val controller = overlayController ?: OverlayController(
            service = this,
            preferences = preferences,
            onClick = { toggleFromOverlay() },
            onVisibilityChanged = { visible -> _overlayVisible.value = visible }
        ).also { overlayController = it }
        controller.show()
        _overlayVisible.value = controller.isShowing
        controller.render(ExecutionState.state.value)
    }

    private fun hideOverlay() {
        overlayController?.hide()
        _overlayVisible.value = false
    }

    private fun toggleFromOverlay() {
        if (ExecutionState.state.value.running) {
            stopExecution()
            return
        }

        val document = repository.load()
        if (document.operations.isEmpty()) {
            toastRes(R.string.toast_plan_empty)
            return
        }

        val operations = ArrayList<Operation>(document.operations.size)
        for ((index, draft) in document.operations.withIndex()) {
            val operation = draft.toOperationOrNull()
            if (operation == null) {
                toastText(
                    getString(
                        R.string.toast_plan_invalid,
                        index + 1,
                        getString(opLabelRes(draft.type))
                    )
                )
                return
            }
            operations += operation
        }

        startExecution(
            operations = operations,
            repeatCount = preferences.lastRepeatCount,
            intervalMs = preferences.operationIntervalMs,
            longPressMs = preferences.longPressMs
        )
    }

    // ---------------------------------------------------------------------
    // 执行线程
    // ---------------------------------------------------------------------

    private fun executePlan(
        operations: List<Operation>,
        repeatCount: Int,
        intervalMs: Long,
        longPressMs: Long,
        runId: Long
    ) {
        var success = 0
        var failed = 0
        val errors = mutableListOf<String>()
        var stopped = false

        try {
            planLoop@ for (round in 0 until repeatCount) {
                for (index in operations.indices) {
                    if (cancelled.get()) {
                        stopped = true
                        break@planLoop
                    }
                    val operation = operations[index]
                    val step = round * operations.size + index + 1
                    val label = getString(opLabelRes(operation.type))
                    ExecutionState.update {
                        it.copy(
                            running = true,
                            stopping = false,
                            step = step,
                            operationLabel = label,
                            round = round + 1,
                            runId = runId
                        )
                    }
                    renderOverlay()

                    try {
                        executeOperation(operation, longPressMs)
                        success++
                    } catch (exception: InterruptedException) {
                        Thread.currentThread().interrupt()
                        stopped = true
                        break@planLoop
                    } catch (exception: StepFailure) {
                        failed++
                        errors += getString(
                            R.string.execution_step_failed,
                            step,
                            getString(exception.messageRes)
                        )
                    } catch (throwable: Throwable) {
                        failed++
                        errors += getString(
                            R.string.execution_step_failed,
                            step,
                            getString(R.string.error_unknown)
                        )
                        Log.e(TAG, "operation failed", throwable)
                    }

                    if (cancelled.get()) {
                        stopped = true
                        break@planLoop
                    }
                    if (!sleepInterruptible(intervalMs)) {
                        stopped = true
                        break@planLoop
                    }
                }
            }
        } catch (throwable: Throwable) {
            Log.e(TAG, "unexpected execution failure", throwable)
            if (throwable is InterruptedException) {
                Thread.currentThread().interrupt()
            }
            stopped = true
        } finally {
            running = false
            val wasCancelled = stopped || cancelled.get()
            if (!destroyed) {
                val completion = ExecutionCompletion(
                    id = runId,
                    success = success,
                    failed = failed,
                    cancelled = wasCancelled,
                    errors = errors
                )
                ExecutionState.update {
                    it.copy(
                        running = false,
                        stopping = false,
                        step = 0,
                        operationLabel = "",
                        completion = completion
                    )
                }
                renderOverlay()
            }
        }
    }

    private fun executeOperation(operation: Operation, longPressMs: Long) {
        when (operation.type) {
            OpType.CLICK -> {
                ensureOnScreen(operation.x1 to operation.y1)
                tap(operation.x1, operation.y1)
            }

            OpType.DOUBLE_CLICK -> {
                ensureOnScreen(operation.x1 to operation.y1)
                tap(operation.x1, operation.y1)
                if (!sleepInterruptible(DOUBLE_CLICK_GAP_MS)) {
                    throw InterruptedException()
                }
                tap(operation.x1, operation.y1)
            }

            OpType.LONG_PRESS -> {
                ensureOnScreen(operation.x1 to operation.y1)
                val duration = if (operation.durationMs > 0) {
                    operation.durationMs
                } else {
                    longPressMs
                }
                press(operation.x1, operation.y1, duration)
            }

            OpType.SWIPE -> {
                ensureOnScreen(
                    operation.x1 to operation.y1,
                    operation.x2 to operation.y2
                )
                swipe(
                    operation.x1,
                    operation.y1,
                    operation.x2,
                    operation.y2,
                    operation.durationMs
                )
            }

            OpType.DELAY -> {
                if (!sleepInterruptible(operation.durationMs)) {
                    throw InterruptedException()
                }
            }

            OpType.BACK -> performGlobal(AccessibilityService.GLOBAL_ACTION_BACK)
            OpType.HOME -> performGlobal(AccessibilityService.GLOBAL_ACTION_HOME)
            OpType.RECENTS -> performGlobal(AccessibilityService.GLOBAL_ACTION_RECENTS)
        }
    }

    private fun tap(x: Int, y: Int) {
        val path = Path().apply { moveTo(x.toFloat(), y.toFloat()) }
        val gesture = GestureDescription.Builder()
            .addStroke(
                GestureDescription.StrokeDescription(path, 0L, CLICK_DURATION_MS)
            )
            .build()
        dispatchGestureChecked(gesture, CLICK_DURATION_MS + GESTURE_TIMEOUT_EXTRA_MS)
    }

    private fun press(x: Int, y: Int, durationMs: Long) {
        val duration = durationMs.coerceAtLeast(1L)
        val path = Path().apply { moveTo(x.toFloat(), y.toFloat()) }
        val gesture = GestureDescription.Builder()
            .addStroke(GestureDescription.StrokeDescription(path, 0L, duration))
            .build()
        dispatchGestureChecked(gesture, duration + GESTURE_TIMEOUT_EXTRA_MS)
    }

    private fun swipe(x1: Int, y1: Int, x2: Int, y2: Int, durationMs: Long) {
        val duration = durationMs.coerceAtLeast(1L)
        val path = Path().apply {
            moveTo(x1.toFloat(), y1.toFloat())
            lineTo(x2.toFloat(), y2.toFloat())
        }
        val gesture = GestureDescription.Builder()
            .addStroke(GestureDescription.StrokeDescription(path, 0L, duration))
            .build()
        dispatchGestureChecked(gesture, duration + GESTURE_TIMEOUT_EXTRA_MS)
    }

    private fun performGlobal(action: Int) {
        val latch = CountDownLatch(1)
        val accepted = AtomicBoolean(false)
        mainHandler.post {
            accepted.set(
                try {
                    performGlobalAction(action)
                } catch (throwable: Throwable) {
                    Log.e(TAG, "performGlobalAction failed", throwable)
                    false
                }
            )
            latch.countDown()
        }

        try {
            if (!latch.await(GLOBAL_ACTION_TIMEOUT_MS, TimeUnit.MILLISECONDS)) {
                accepted.set(false)
            }
        } catch (exception: InterruptedException) {
            Thread.currentThread().interrupt()
            throw InterruptedException()
        }

        if (cancelled.get()) throw InterruptedException()
        if (!accepted.get()) throw StepFailure(R.string.error_global_action_failed)
        if (!sleepInterruptible(GLOBAL_ACTION_SETTLE_MS)) throw InterruptedException()
    }

    private fun dispatchGestureChecked(description: GestureDescription, timeoutMs: Long) {
        when (dispatchGestureBlocking(description, timeoutMs)) {
            GestureOutcome.COMPLETED -> Unit
            GestureOutcome.INTERRUPTED -> throw InterruptedException()
            GestureOutcome.TIMEOUT -> throw StepFailure(R.string.error_gesture_timeout)
            GestureOutcome.CANCELLED -> throw StepFailure(R.string.error_gesture_cancelled)
            GestureOutcome.DISPATCH_FAILED -> throw StepFailure(R.string.error_gesture_failed)
        }
    }

    private fun dispatchGestureBlocking(
        description: GestureDescription,
        timeoutMs: Long
    ): GestureOutcome {
        val latch = CountDownLatch(1)
        val completed = AtomicBoolean(false)
        val dispatched = AtomicBoolean(true)

        mainHandler.post {
            if (destroyed) {
                dispatched.set(false)
                latch.countDown()
                return@post
            }
            val accepted = try {
                dispatchGesture(
                    description,
                    object : GestureResultCallback() {
                        override fun onCompleted(gestureDescription: GestureDescription?) {
                            completed.set(true)
                            latch.countDown()
                        }

                        override fun onCancelled(gestureDescription: GestureDescription?) {
                            completed.set(false)
                            latch.countDown()
                        }
                    },
                    null
                )
            } catch (throwable: Throwable) {
                Log.e(TAG, "dispatchGesture failed", throwable)
                false
            }
            if (!accepted) {
                dispatched.set(false)
                latch.countDown()
            }
        }

        val deadline = SystemClock.uptimeMillis() + timeoutMs
        while (true) {
            if (cancelled.get()) {
                return GestureOutcome.INTERRUPTED
            }
            val remaining = deadline - SystemClock.uptimeMillis()
            if (remaining <= 0L) {
                return GestureOutcome.TIMEOUT
            }
            try {
                if (latch.await(minOf(remaining, 100L), TimeUnit.MILLISECONDS)) {
                    break
                }
            } catch (exception: InterruptedException) {
                Thread.currentThread().interrupt()
                return GestureOutcome.INTERRUPTED
            }
        }

        return when {
            !dispatched.get() -> GestureOutcome.DISPATCH_FAILED
            completed.get() -> GestureOutcome.COMPLETED
            else -> GestureOutcome.CANCELLED
        }
    }

    private fun ensureOnScreen(vararg points: Pair<Int, Int>) {
        val metrics = resources.displayMetrics
        for ((x, y) in points) {
            if (x < 0 || y < 0 || x >= metrics.widthPixels || y >= metrics.heightPixels) {
                throw StepFailure(R.string.error_coordinate_out_of_bounds)
            }
        }
    }

    /** 分片睡眠，便于及时响应停止请求。 */
    private fun sleepInterruptible(milliseconds: Long): Boolean {
        var remaining = milliseconds
        while (remaining > 0L) {
            if (cancelled.get()) return false
            val chunk = minOf(remaining, 50L)
            try {
                Thread.sleep(chunk)
            } catch (exception: InterruptedException) {
                Thread.currentThread().interrupt()
                return false
            }
            remaining -= chunk
        }
        return !cancelled.get()
    }

    private fun renderOverlay() {
        val controller = overlayController ?: return
        if (destroyed) return
        val snapshot = ExecutionState.state.value
        mainHandler.post {
            if (!destroyed) controller.render(snapshot)
        }
    }

    private fun toastRes(@StringRes resId: Int) {
        mainHandler.post {
            if (!destroyed) {
                Toast.makeText(this, resId, Toast.LENGTH_SHORT).show()
            }
        }
    }

    private fun toastText(text: String) {
        mainHandler.post {
            if (!destroyed) {
                Toast.makeText(this, text, Toast.LENGTH_SHORT).show()
            }
        }
    }

    private class StepFailure(@StringRes val messageRes: Int) : Exception()

    private enum class GestureOutcome {
        COMPLETED,
        CANCELLED,
        TIMEOUT,
        DISPATCH_FAILED,
        INTERRUPTED
    }
}

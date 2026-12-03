package com.shikaraw.nekoclick.service

import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import java.util.concurrent.atomic.AtomicLong

data class ExecutionCompletion(
    val id: Long,
    val success: Int,
    val failed: Int,
    val cancelled: Boolean,
    val errors: List<String>
)

data class ExecutionRunState(
    val running: Boolean = false,
    val stopping: Boolean = false,
    val step: Int = 0,
    val totalSteps: Int = 0,
    val round: Int = 1,
    val totalRounds: Int = 1,
    val operationLabel: String = "",
    val completion: ExecutionCompletion? = null,
    val runId: Long = 0L
)

/**
 * 无障碍服务与 UI / 悬浮窗共享的执行状态。服务在后台线程更新，
 * Compose 通过 collectAsState 订阅。
 */
object ExecutionState {

    private val _state = MutableStateFlow(ExecutionRunState())
    val state: StateFlow<ExecutionRunState> = _state.asStateFlow()

    private val runIdCounter = AtomicLong(0L)

    fun nextRunId(): Long = runIdCounter.incrementAndGet()

    fun update(transform: (ExecutionRunState) -> ExecutionRunState) {
        _state.update(transform)
    }

    fun reset() {
        _state.value = ExecutionRunState()
    }

    fun clearCompletion() {
        _state.update { it.copy(completion = null) }
    }
}

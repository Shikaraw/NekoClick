package com.shikaraw.nekoclick.model

import java.util.Locale
import java.util.concurrent.atomic.AtomicLong
import kotlin.math.roundToLong

/**
 * 编辑器中的一行操作。参数以字符串保存，既能保留用户输入过程中的中间状态，
 * 也能原样持久化到 SharedPreferences。
 *
 * 执行或导出前调用 [toOperationOrNull] 做完整校验。
 */
data class OperationDraft(
    val uid: Long = newUid(),
    val type: OpType = OpType.CLICK,
    val x1: String = "",
    val y1: String = "",
    val x2: String = "",
    val y2: String = "",
    val duration: String = ""
) {

    fun toOperationOrNull(): Operation? {
        return when (type) {
            OpType.CLICK, OpType.DOUBLE_CLICK, OpType.LONG_PRESS -> {
                val x = parseCoordinate(x1) ?: return null
                val y = parseCoordinate(y1) ?: return null
                Operation(type = type, x1 = x, y1 = y)
            }

            OpType.SWIPE -> {
                val startX = parseCoordinate(x1) ?: return null
                val startY = parseCoordinate(y1) ?: return null
                val endX = parseCoordinate(x2) ?: return null
                val endY = parseCoordinate(y2) ?: return null
                val millis = duration.trim().toLongOrNull() ?: return null
                if (millis !in 1L..MAX_SWIPE_MS) return null
                Operation(
                    type = type,
                    x1 = startX,
                    y1 = startY,
                    x2 = endX,
                    y2 = endY,
                    durationMs = millis
                )
            }

            OpType.DELAY -> {
                val seconds = duration.trim().toDoubleOrNull() ?: return null
                if (!seconds.isFinite() || seconds < 0.0 || seconds > MAX_DELAY_SECONDS) return null
                Operation(type = type, durationMs = (seconds * 1000.0).roundToLong())
            }

            OpType.BACK, OpType.HOME, OpType.RECENTS -> Operation(type = type)
        }
    }

    /** 切换到新的类型时保留仍适用的参数，避免误把“秒”当成“毫秒”。 */
    fun withType(newType: OpType): OperationDraft {
        if (newType == type) return this
        val keepDuration = newType.durationMode == type.durationMode && newType.durationMode != DurationMode.NONE
        return copy(
            type = newType,
            duration = if (keepDuration) duration else ""
        )
    }

    companion object {
        const val MAX_COORDINATE = 20000
        const val MAX_SWIPE_MS = 60000L
        const val MAX_DELAY_SECONDS = 86400.0

        private val uidCounter = AtomicLong(System.currentTimeMillis())

        fun newUid(): Long = uidCounter.incrementAndGet()

        fun parseCoordinate(value: String): Int? {
            val trimmed = value.trim()
            if (trimmed.isEmpty() || trimmed.length > 10) return null
            val number = trimmed.toIntOrNull() ?: return null
            if (number < 0 || number > MAX_COORDINATE) return null
            return number
        }

        fun fromOperation(operation: Operation): OperationDraft = when (operation.type) {
            OpType.CLICK, OpType.DOUBLE_CLICK, OpType.LONG_PRESS -> OperationDraft(
                type = operation.type,
                x1 = operation.x1.toString(),
                y1 = operation.y1.toString()
            )

            OpType.SWIPE -> OperationDraft(
                type = operation.type,
                x1 = operation.x1.toString(),
                y1 = operation.y1.toString(),
                x2 = operation.x2.toString(),
                y2 = operation.y2.toString(),
                duration = operation.durationMs.toString()
            )

            OpType.DELAY -> OperationDraft(
                type = operation.type,
                duration = formatDelaySeconds(operation.durationMs)
            )

            OpType.BACK, OpType.HOME, OpType.RECENTS -> OperationDraft(type = operation.type)
        }

        fun formatDelaySeconds(milliseconds: Long): String {
            val seconds = milliseconds / 1000.0
            val formatted = String.format(Locale.US, "%.3f", seconds)
            return formatted.trimEnd('0').trimEnd('.')
        }
    }
}

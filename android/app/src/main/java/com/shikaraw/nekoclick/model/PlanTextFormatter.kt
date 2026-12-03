package com.shikaraw.nekoclick.model

/**
 * 把规范化操作序列转换为与桌面端兼容的计划文本。
 */
object PlanTextFormatter {

    fun format(operations: List<Operation>): String =
        operations.joinToString(separator = " ") { formatOperation(it) }

    fun formatOperation(operation: Operation): String = when (operation.type) {
        OpType.CLICK -> "cl(${operation.x1},${operation.y1})"
        OpType.DOUBLE_CLICK -> "dc(${operation.x1},${operation.y1})"
        OpType.LONG_PRESS -> "lp(${operation.x1},${operation.y1})"
        OpType.SWIPE ->
            "sw(${operation.x1},${operation.y1},${operation.x2},${operation.y2},${operation.durationMs})"
        OpType.DELAY -> "dl(${OperationDraft.formatDelaySeconds(operation.durationMs)})"
        OpType.BACK -> "bk()"
        OpType.HOME -> "hm()"
        OpType.RECENTS -> "rn()"
    }
}

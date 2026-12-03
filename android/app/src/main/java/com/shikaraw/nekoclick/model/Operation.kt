package com.shikaraw.nekoclick.model

/**
 * 一份可执行的操作。解析、导入、执行都使用这个规范化表示；
 * 编辑器中的原始文本由 [OperationDraft] 保存。
 *
 * [durationMs] 的含义随类型变化：
 * - [OpType.SWIPE]：滑动持续时间；
 * - [OpType.DELAY]：等待时间；
 * - [OpType.LONG_PRESS]：0 表示使用设置中的默认长按时长；
 * - 其他类型：无意义，恒为 0。
 */
data class Operation(
    val type: OpType,
    val x1: Int = 0,
    val y1: Int = 0,
    val x2: Int = 0,
    val y2: Int = 0,
    val durationMs: Long = 0L
)

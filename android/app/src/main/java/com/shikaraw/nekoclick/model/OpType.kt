package com.shikaraw.nekoclick.model

/**
 * 安卓端支持的操作类型。[code] 与桌面端计划文本中的操作名保持一致。
 */
enum class OpType(val code: String) {
    CLICK("cl"),
    DOUBLE_CLICK("dc"),
    LONG_PRESS("lp"),
    SWIPE("sw"),
    DELAY("dl"),
    BACK("bk"),
    HOME("hm"),
    RECENTS("rn");

    val needsCoordinates: Boolean
        get() = this == CLICK || this == DOUBLE_CLICK || this == LONG_PRESS || this == SWIPE

    val durationMode: DurationMode
        get() = when (this) {
            DELAY -> DurationMode.SECONDS
            SWIPE -> DurationMode.MILLIS
            else -> DurationMode.NONE
        }

    companion object {
        fun fromCode(code: String): OpType? =
            entries.firstOrNull { it.code.equals(code, ignoreCase = true) }

        /** 桌面端支持、但安卓端无法执行的操作。 */
        val UNSUPPORTED_DESKTOP_CODES: Set<String> = setOf("rc", "mv", "pd", "rl")
    }
}

enum class DurationMode {
    NONE,
    SECONDS,
    MILLIS
}

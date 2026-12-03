package com.shikaraw.nekoclick.model

import android.content.Context

/**
 * 应用设置。所有值都保存在本机 SharedPreferences 中。
 */
class AppPreferences(context: Context) {

    private val preferences =
        context.applicationContext.getSharedPreferences(PREFERENCES_NAME, Context.MODE_PRIVATE)

    var overlayEnabled: Boolean
        get() = preferences.getBoolean(KEY_OVERLAY_ENABLED, false)
        set(value) {
            preferences.edit().putBoolean(KEY_OVERLAY_ENABLED, value).apply()
        }

    var overlayX: Int
        get() = preferences.getInt(KEY_OVERLAY_X, -1)
        set(value) {
            preferences.edit().putInt(KEY_OVERLAY_X, value).apply()
        }

    var overlayY: Int
        get() = preferences.getInt(KEY_OVERLAY_Y, -1)
        set(value) {
            preferences.edit().putInt(KEY_OVERLAY_Y, value).apply()
        }

    var operationIntervalMs: Long
        get() = preferences.getLong(KEY_INTERVAL_MS, DEFAULT_INTERVAL_MS)
            .coerceIn(MIN_INTERVAL_MS, MAX_INTERVAL_MS)
        set(value) {
            preferences.edit()
                .putLong(KEY_INTERVAL_MS, value.coerceIn(MIN_INTERVAL_MS, MAX_INTERVAL_MS))
                .apply()
        }

    var longPressMs: Long
        get() = preferences.getLong(KEY_LONG_PRESS_MS, DEFAULT_LONG_PRESS_MS)
            .coerceIn(MIN_LONG_PRESS_MS, MAX_LONG_PRESS_MS)
        set(value) {
            preferences.edit()
                .putLong(KEY_LONG_PRESS_MS, value.coerceIn(MIN_LONG_PRESS_MS, MAX_LONG_PRESS_MS))
                .apply()
        }

    var autoCheckUpdates: Boolean
        get() = preferences.getBoolean(KEY_AUTO_CHECK_UPDATES, true)
        set(value) {
            preferences.edit().putBoolean(KEY_AUTO_CHECK_UPDATES, value).apply()
        }

    var lastUpdateCheckMs: Long
        get() = preferences.getLong(KEY_LAST_UPDATE_CHECK_MS, 0L)
        set(value) {
            preferences.edit().putLong(KEY_LAST_UPDATE_CHECK_MS, value).apply()
        }

    var lastRepeatCount: Int
        get() = preferences.getInt(KEY_LAST_REPEAT_COUNT, 1).coerceIn(1, 9999)
        set(value) {
            preferences.edit().putInt(KEY_LAST_REPEAT_COUNT, value.coerceIn(1, 9999)).apply()
        }

    fun resetToDefaults() {
        operationIntervalMs = DEFAULT_INTERVAL_MS
        longPressMs = DEFAULT_LONG_PRESS_MS
        autoCheckUpdates = true
    }

    companion object {
        private const val PREFERENCES_NAME = "nekoclick_settings"

        private const val KEY_OVERLAY_ENABLED = "overlay_enabled"
        private const val KEY_OVERLAY_X = "overlay_x"
        private const val KEY_OVERLAY_Y = "overlay_y"
        private const val KEY_INTERVAL_MS = "operation_interval_ms"
        private const val KEY_LONG_PRESS_MS = "long_press_ms"
        private const val KEY_AUTO_CHECK_UPDATES = "auto_check_updates"
        private const val KEY_LAST_UPDATE_CHECK_MS = "last_update_check_ms"
        private const val KEY_LAST_REPEAT_COUNT = "last_repeat_count"

        const val DEFAULT_INTERVAL_MS = 300L
        const val MIN_INTERVAL_MS = 0L
        const val MAX_INTERVAL_MS = 60000L

        const val DEFAULT_LONG_PRESS_MS = 800L
        const val MIN_LONG_PRESS_MS = 100L
        const val MAX_LONG_PRESS_MS = 10000L

        const val UPDATE_CHECK_INTERVAL_MS = 24L * 60L * 60L * 1000L
    }
}

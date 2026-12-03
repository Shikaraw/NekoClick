package com.shikaraw.nekoclick.overlay

import android.accessibilityservice.AccessibilityService
import android.annotation.SuppressLint
import android.content.Context
import android.graphics.PixelFormat
import android.util.Log
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.ViewConfiguration
import android.view.WindowManager
import com.shikaraw.nekoclick.model.AppPreferences
import com.shikaraw.nekoclick.service.ExecutionRunState
import kotlin.math.abs

/**
 * 由无障碍服务添加的 TYPE_ACCESSIBILITY_OVERLAY 悬浮按钮。
 * 不需要 SYSTEM_ALERT_WINDOW 权限；服务销毁时必须移除。
 */
@SuppressLint("ClickableViewAccessibility") // 拖动由 onTouch 处理，单击在 ACTION_UP 中调用 performClick()。
class OverlayController(
    private val service: AccessibilityService,
    private val preferences: AppPreferences,
    private val onClick: () -> Unit,
    private val onVisibilityChanged: (Boolean) -> Unit
) {

    private val windowManager =
        service.getSystemService(Context.WINDOW_SERVICE) as WindowManager
    private val touchSlop = ViewConfiguration.get(service).scaledTouchSlop
    private val sizePx: Int = (72f * service.resources.displayMetrics.density).toInt()

    private var view: FloatingButtonView? = null
    private var layoutParams: WindowManager.LayoutParams? = null

    private var downRawX = 0f
    private var downRawY = 0f
    private var startX = 0
    private var startY = 0
    private var dragging = false

    val isShowing: Boolean
        get() = view != null

    fun show() {
        if (view != null) return

        val metrics = service.resources.displayMetrics
        val defaultX = metrics.widthPixels - sizePx - dp(16f)
        val defaultY = metrics.heightPixels / 3
        val storedX = preferences.overlayX
        val storedY = preferences.overlayY
        val params = WindowManager.LayoutParams(
            sizePx,
            sizePx,
            WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
                WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL,
            PixelFormat.TRANSLUCENT
        ).apply {
            gravity = Gravity.TOP or Gravity.START
            x = (if (storedX >= 0) storedX else defaultX)
                .coerceIn(0, (metrics.widthPixels - sizePx).coerceAtLeast(0))
            y = (if (storedY >= 0) storedY else defaultY)
                .coerceIn(0, (metrics.heightPixels - sizePx).coerceAtLeast(0))
        }

        val newView = FloatingButtonView(service).apply {
            setOnClickListener { onClick() }
            setOnTouchListener { target, event -> handleTouch(target, event) }
        }

        try {
            windowManager.addView(newView, params)
        } catch (throwable: Throwable) {
            Log.e(TAG, "unable to add accessibility overlay", throwable)
            return
        }

        view = newView
        layoutParams = params
        onVisibilityChanged(true)
    }

    fun hide() {
        val current = view ?: return
        view = null
        layoutParams = null
        try {
            windowManager.removeView(current)
        } catch (throwable: Throwable) {
            Log.w(TAG, "unable to remove accessibility overlay", throwable)
        }
        onVisibilityChanged(false)
    }

    fun render(state: ExecutionRunState) {
        val current = view ?: return
        current.post {
            current.updateState(
                running = state.running,
                progress = if (state.totalSteps > 0) {
                    state.step.toFloat() / state.totalSteps.toFloat()
                } else {
                    0f
                },
                step = state.step,
                totalSteps = state.totalSteps
            )
        }
    }

    fun clampToScreen() {
        val current = view ?: return
        val params = layoutParams ?: return
        val metrics = service.resources.displayMetrics
        params.x = params.x.coerceIn(0, (metrics.widthPixels - sizePx).coerceAtLeast(0))
        params.y = params.y.coerceIn(0, (metrics.heightPixels - sizePx).coerceAtLeast(0))
        try {
            windowManager.updateViewLayout(current, params)
        } catch (throwable: Throwable) {
            Log.w(TAG, "unable to clamp overlay", throwable)
        }
    }

    private fun handleTouch(target: View, event: MotionEvent): Boolean {
        val params = layoutParams ?: return false
        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                downRawX = event.rawX
                downRawY = event.rawY
                startX = params.x
                startY = params.y
                dragging = false
                return true
            }

            MotionEvent.ACTION_MOVE -> {
                val deltaX = (event.rawX - downRawX).toInt()
                val deltaY = (event.rawY - downRawY).toInt()
                if (!dragging && (abs(deltaX) > touchSlop || abs(deltaY) > touchSlop)) {
                    dragging = true
                }
                if (dragging) {
                    val metrics = service.resources.displayMetrics
                    params.x = (startX + deltaX)
                        .coerceIn(0, (metrics.widthPixels - sizePx).coerceAtLeast(0))
                    params.y = (startY + deltaY)
                        .coerceIn(0, (metrics.heightPixels - sizePx).coerceAtLeast(0))
                    try {
                        windowManager.updateViewLayout(target, params)
                    } catch (throwable: Throwable) {
                        Log.w(TAG, "unable to move overlay", throwable)
                    }
                }
                return true
            }

            MotionEvent.ACTION_UP -> {
                if (dragging) {
                    preferences.overlayX = params.x
                    preferences.overlayY = params.y
                } else {
                    target.performClick()
                }
                dragging = false
                return true
            }

            MotionEvent.ACTION_CANCEL -> {
                dragging = false
                return true
            }
        }
        return false
    }

    private fun dp(value: Float): Int =
        (value * service.resources.displayMetrics.density).toInt()

    companion object {
        private const val TAG = "NekoClickOverlay"
    }
}

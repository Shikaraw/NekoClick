package com.shikaraw.nekoclick.overlay

import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.RectF
import android.util.TypedValue
import android.view.View
import com.shikaraw.nekoclick.R

/**
 * 圆形悬浮按钮：空闲时显示白色猫爪，运行时显示停止图标、外圈进度和 N/M 文字。
 */
class FloatingButtonView(context: Context) : View(context) {

    private val density = resources.displayMetrics.density

    private val backgroundPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = 0xF21565C0.toInt()
    }
    private val borderPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        strokeWidth = dp(2.5f)
        color = 0x99FFFFFF.toInt()
    }
    private val progressPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        strokeWidth = dp(4f)
        strokeCap = Paint.Cap.ROUND
        color = 0xFFFFC107.toInt()
    }
    private val iconPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.FILL
        color = Color.WHITE
    }
    private val textPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.WHITE
        textSize = sp(9f)
        textAlign = Paint.Align.CENTER
        typeface = android.graphics.Typeface.DEFAULT_BOLD
    }

    private var running = false
    private var progress = 0f
    private var step = 0
    private var totalSteps = 0

    private val arcBounds = RectF()
    private val stopBounds = RectF()
    private val pawBounds = RectF()

    init {
        isClickable = true
        isFocusable = false
        contentDescription = context.getString(R.string.overlay_content_start)
    }

    fun updateState(running: Boolean, progress: Float, step: Int, totalSteps: Int) {
        val clamped = progress.coerceIn(0f, 1f)
        if (this.running == running && this.step == step &&
            this.totalSteps == totalSteps && kotlin.math.abs(this.progress - clamped) < 0.005f
        ) {
            return
        }
        this.running = running
        this.progress = clamped
        this.step = step
        this.totalSteps = totalSteps
        contentDescription = context.getString(
            if (running) R.string.overlay_content_stop else R.string.overlay_content_start
        )
        invalidate()
    }

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        val centerX = width / 2f
        val centerY = height / 2f
        val radius = minOf(width, height) / 2f - dp(3f)

        canvas.drawCircle(centerX, centerY, radius, backgroundPaint)
        canvas.drawCircle(centerX, centerY, radius - dp(1.25f), borderPaint)

        if (running) {
            arcBounds.set(
                centerX - radius + dp(4f),
                centerY - radius + dp(4f),
                centerX + radius - dp(4f),
                centerY + radius - dp(4f)
            )
            canvas.drawArc(arcBounds, -90f, 360f * progress, false, progressPaint)
            drawStopIcon(canvas, centerX, centerY)
            if (totalSteps > 0) {
                canvas.drawText(
                    "$step/$totalSteps",
                    centerX,
                    centerY + radius - dp(8f),
                    textPaint
                )
            }
        } else {
            drawPaw(canvas, centerX, centerY)
        }
    }

    override fun performClick(): Boolean {
        super.performClick()
        return true
    }

    private fun drawStopIcon(canvas: Canvas, centerX: Float, centerY: Float) {
        val side = dp(17f)
        val top = centerY - side / 2f - dp(5f)
        stopBounds.set(centerX - side / 2f, top, centerX + side / 2f, top + side)
        canvas.drawRoundRect(stopBounds, dp(3f), dp(3f), iconPaint)
    }

    private fun drawPaw(canvas: Canvas, centerX: Float, centerY: Float) {
        val baseY = centerY + dp(2f)
        pawBounds.set(
            centerX - dp(8.5f),
            baseY,
            centerX + dp(8.5f),
            baseY + dp(10f)
        )
        canvas.drawOval(pawBounds, iconPaint)
        val toeRadius = dp(2.9f)
        canvas.drawCircle(centerX - dp(10.5f), baseY - dp(4f), toeRadius, iconPaint)
        canvas.drawCircle(centerX - dp(4.2f), baseY - dp(8.5f), toeRadius, iconPaint)
        canvas.drawCircle(centerX + dp(4.2f), baseY - dp(8.5f), toeRadius, iconPaint)
        canvas.drawCircle(centerX + dp(10.5f), baseY - dp(4f), toeRadius, iconPaint)
    }

    private fun dp(value: Float): Float = value * density

    private fun sp(value: Float): Float =
        TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_SP, value, resources.displayMetrics)
}

package com.shikaraw.nekoclick.ui

import android.content.Context
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.RectF
import android.util.TypedValue
import android.view.MotionEvent
import android.view.View
import com.shikaraw.nekoclick.R

/**
 * 取点界面的绘制与触摸处理：半透明遮罩 + 顶部说明 + 准星与实时坐标。
 */
class PickPointView(context: Context) : View(context) {

    var onPicked: ((Int, Int) -> Unit)? = null

    private val density = resources.displayMetrics.density

    private val dimPaint = Paint().apply { color = 0x66000000 }
    private val panelPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = 0xD9171C22.toInt() }
    private val crosshairPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        strokeWidth = dp(1.5f)
        color = 0xFFFFC107.toInt()
    }
    private val circlePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        strokeWidth = dp(2f)
        color = 0xFFFFFFFF.toInt()
    }
    private val dotPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = 0xFFFFC107.toInt()
    }
    private val titlePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = 0xFFFFFFFF.toInt()
        textSize = sp(17f)
        typeface = android.graphics.Typeface.DEFAULT_BOLD
    }
    private val bodyPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = 0xFFE6EBF2.toInt()
        textSize = sp(13f)
    }
    private val coordinatePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = 0xFFFFD54F.toInt()
        textSize = sp(20f)
        typeface = android.graphics.Typeface.DEFAULT_BOLD
    }

    private var hasTouch = false
    private var touchX = 0f
    private var touchY = 0f
    private var screenX = 0
    private var screenY = 0

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        val width = width.toFloat()
        val height = height.toFloat()
        canvas.drawRect(0f, 0f, width, height, dimPaint)
        drawInstructionPanel(canvas, width)

        if (!hasTouch) return

        canvas.drawLine(touchX, 0f, touchX, height, crosshairPaint)
        canvas.drawLine(0f, touchY, width, touchY, crosshairPaint)
        canvas.drawCircle(touchX, touchY, dp(26f), circlePaint)
        canvas.drawCircle(touchX, touchY, dp(4f), dotPaint)
    }

    private fun drawInstructionPanel(canvas: Canvas, width: Float) {
        val margin = dp(16f)
        val panelWidth = width - margin * 2
        val panelHeight = dp(124f)
        val top = dp(24f)
        val bounds = RectF(margin, top, margin + panelWidth, top + panelHeight)

        canvas.drawRoundRect(bounds, dp(16f), dp(16f), panelPaint)
        val left = margin + dp(18f)
        val titleBaseline = top + dp(30f)
        canvas.drawText(context.getString(R.string.pick_point_title), left, titleBaseline, titlePaint)
        canvas.drawText(
            context.getString(R.string.pick_point_hint),
            left,
            titleBaseline + dp(24f),
            bodyPaint
        )
        canvas.drawText(
            context.getString(R.string.pick_point_cancel_hint),
            left,
            titleBaseline + dp(46f),
            bodyPaint
        )

        val coordinates = if (hasTouch) {
            context.getString(R.string.pick_point_coordinates, screenX, screenY)
        } else {
            context.getString(R.string.pick_point_coordinates, 0, 0)
        }
        coordinatePaint.textAlign = Paint.Align.RIGHT
        canvas.drawText(
            coordinates,
            margin + panelWidth - dp(18f),
            top + panelHeight - dp(16f),
            coordinatePaint
        )
        coordinatePaint.textAlign = Paint.Align.LEFT
    }

    override fun onTouchEvent(event: MotionEvent): Boolean {
        val location = IntArray(2)
        getLocationOnScreen(location)
        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN, MotionEvent.ACTION_MOVE -> {
                updateTouch(event, location)
                return true
            }

            MotionEvent.ACTION_UP -> {
                updateTouch(event, location)
                performClick()
                onPicked?.invoke(screenX, screenY)
                return true
            }

            MotionEvent.ACTION_CANCEL -> {
                hasTouch = false
                invalidate()
                return true
            }
        }
        return true
    }

    private fun updateTouch(event: MotionEvent, location: IntArray) {
        hasTouch = true
        touchX = event.rawX - location[0]
        touchY = event.rawY - location[1]
        screenX = event.rawX.toInt()
        screenY = event.rawY.toInt()
        invalidate()
    }

    override fun performClick(): Boolean {
        super.performClick()
        return true
    }

    private fun dp(value: Float): Float = value * density

    private fun sp(value: Float): Float =
        TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_SP, value, resources.displayMetrics)
}

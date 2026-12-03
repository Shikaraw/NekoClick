package com.shikaraw.nekoclick.ui

import androidx.annotation.StringRes
import com.shikaraw.nekoclick.R
import com.shikaraw.nekoclick.model.OpType

@StringRes
fun opLabelRes(type: OpType): Int = when (type) {
    OpType.CLICK -> R.string.op_click
    OpType.DOUBLE_CLICK -> R.string.op_double_click
    OpType.LONG_PRESS -> R.string.op_long_press
    OpType.SWIPE -> R.string.op_swipe
    OpType.DELAY -> R.string.op_delay
    OpType.BACK -> R.string.op_back
    OpType.HOME -> R.string.op_home
    OpType.RECENTS -> R.string.op_recents
}

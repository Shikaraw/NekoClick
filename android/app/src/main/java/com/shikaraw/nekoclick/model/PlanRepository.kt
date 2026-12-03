package com.shikaraw.nekoclick.model

import android.content.Context
import com.shikaraw.nekoclick.R
import org.json.JSONArray
import org.json.JSONObject

/**
 * 计划的本地持久化。内容以 JSON 保存在 SharedPreferences 中：
 *
 * ```json
 * {
 *   "name": "我的计划",
 *   "operations": [
 *     {"type":"cl","x1":"100","y1":"200","x2":"","y2":"","duration":""},
 *     {"type":"dl","duration":"0.5"}
 *   ]
 * }
 * ```
 *
 * 参数保存为字符串，以便完整恢复用户输入（包括尚未填完的行）。
 */
class PlanRepository(context: Context) {

    private val appContext = context.applicationContext
    private val preferences =
        appContext.getSharedPreferences(PREFERENCES_NAME, Context.MODE_PRIVATE)

    fun load(): PlanDocument {
        val raw = preferences.getString(KEY_PLAN, null) ?: return defaultDocument()
        return try {
            parse(raw) ?: defaultDocument()
        } catch (_: Exception) {
            defaultDocument()
        }
    }

    fun save(document: PlanDocument) {
        val operations = JSONArray()
        document.operations.forEach { operation ->
            operations.put(
                JSONObject().apply {
                    put("type", operation.type.code)
                    put("x1", operation.x1)
                    put("y1", operation.y1)
                    put("x2", operation.x2)
                    put("y2", operation.y2)
                    put("duration", operation.duration)
                }
            )
        }
        val json = JSONObject().apply {
            put("name", document.name)
            put("operations", operations)
        }
        preferences.edit().putString(KEY_PLAN, json.toString()).apply()
    }

    fun defaultDocument(): PlanDocument = PlanDocument(
        name = appContext.getString(R.string.plan_default_name),
        operations = listOf(OperationDraft(type = OpType.CLICK))
    )

    private fun parse(raw: String): PlanDocument? {
        val root = JSONObject(raw)
        val name = root.optString("name", "").ifBlank { appContext.getString(R.string.plan_default_name) }
        val array = root.optJSONArray("operations") ?: return null
        val operations = ArrayList<OperationDraft>(array.length())
        for (index in 0 until array.length()) {
            val item = array.optJSONObject(index) ?: continue
            val type = OpType.fromCode(item.optString("type", "")) ?: continue
            operations += OperationDraft(
                type = type,
                x1 = item.optString("x1", ""),
                y1 = item.optString("y1", ""),
                x2 = item.optString("x2", ""),
                y2 = item.optString("y2", ""),
                duration = item.optString("duration", "")
            )
        }
        return PlanDocument(name = name, operations = operations)
    }

    companion object {
        private const val PREFERENCES_NAME = "nekoclick_plan"
        private const val KEY_PLAN = "plan_json"
    }
}

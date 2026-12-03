package com.shikaraw.nekoclick.model

/**
 * 持久化的一份计划：名称 + 编辑器中的操作行。
 * SharedPreferences 中保存为 JSON，结构见 [PlanRepository]。
 */
data class PlanDocument(
    val name: String,
    val operations: List<OperationDraft>
)

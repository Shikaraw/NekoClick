package com.shikaraw.nekoclick.model

import java.util.Locale

enum class ParseIssueKind {
    EMPTY_INPUT,
    MALFORMED,
    UNKNOWN_OPERATION,
    UNSUPPORTED_OPERATION,
    ARGUMENT_COUNT,
    INVALID_ARGUMENT
}

/**
 * 一条解析问题。[UNSUPPORTED_OPERATION] 是警告（桌面端独有操作），其余都是错误。
 */
data class ParseIssue(
    val kind: ParseIssueKind,
    val token: String,
    val operation: String? = null,
    val expected: Int = 0,
    val actual: Int = 0,
    val argument: String? = null
)

data class PlanParseResult(
    val operations: List<Operation>,
    val issues: List<ParseIssue>
) {
    val errors: List<ParseIssue>
        get() = issues.filter { it.kind != ParseIssueKind.UNSUPPORTED_OPERATION }

    val warnings: List<ParseIssue>
        get() = issues.filter { it.kind == ParseIssueKind.UNSUPPORTED_OPERATION }

    val isValid: Boolean
        get() = errors.isEmpty() && operations.isNotEmpty()
}

/**
 * 解析与桌面端兼容的计划文本：
 *
 * `cl(100,200) dl(0.5) sw(100,900,100,300,400) bk()`
 *
 * 操作之间允许任意空白（空格、换行、制表符）。桌面端独有的
 * rc / mv / pd / rl 会被跳过并记录为警告。
 */
object PlanTextParser {

    private val TOKEN_REGEX = Regex("([A-Za-z]+)\\s*\\(([^()]*)\\)")

    private val UNSUPPORTED = OpType.UNSUPPORTED_DESKTOP_CODES

    fun parse(text: String): PlanParseResult {
        if (text.isBlank()) {
            return PlanParseResult(
                operations = emptyList(),
                issues = listOf(ParseIssue(kind = ParseIssueKind.EMPTY_INPUT, token = ""))
            )
        }

        val operations = mutableListOf<Operation>()
        val issues = mutableListOf<ParseIssue>()
        val masked = StringBuilder(text)

        for (match in TOKEN_REGEX.findAll(text)) {
            for (index in match.range) {
                masked.setCharAt(index, ' ')
            }

            val raw = match.value
            val name = match.groupValues[1].lowercase(Locale.US)
            val body = match.groupValues[2].trim()
            val arguments = if (body.isEmpty()) {
                emptyList()
            } else {
                body.split(',').map { it.trim() }
            }

            if (name in UNSUPPORTED) {
                issues += ParseIssue(
                    kind = ParseIssueKind.UNSUPPORTED_OPERATION,
                    token = raw,
                    operation = name
                )
                continue
            }

            val type = OpType.fromCode(name)
            if (type == null) {
                issues += ParseIssue(
                    kind = ParseIssueKind.UNKNOWN_OPERATION,
                    token = raw,
                    operation = name
                )
                continue
            }

            val expected = expectedArgumentCount(type)
            if (arguments.size != expected) {
                issues += ParseIssue(
                    kind = ParseIssueKind.ARGUMENT_COUNT,
                    token = raw,
                    operation = type.code,
                    expected = expected,
                    actual = arguments.size
                )
                continue
            }

            val operation = parseOperation(type, arguments, raw, issues)
            if (operation != null) {
                operations += operation
            }
        }

        val leftover = masked.toString().trim()
        if (leftover.isNotEmpty()) {
            issues += ParseIssue(
                kind = ParseIssueKind.MALFORMED,
                token = leftover.take(40).let { if (leftover.length > 40) "$it…" else it }
            )
        }

        return PlanParseResult(operations = operations, issues = issues)
    }

    private fun expectedArgumentCount(type: OpType): Int = when (type) {
        OpType.CLICK, OpType.DOUBLE_CLICK, OpType.LONG_PRESS -> 2
        OpType.SWIPE -> 5
        OpType.DELAY -> 1
        OpType.BACK, OpType.HOME, OpType.RECENTS -> 0
    }

    private fun parseOperation(
        type: OpType,
        arguments: List<String>,
        raw: String,
        issues: MutableList<ParseIssue>
    ): Operation? {
        return when (type) {
        OpType.CLICK, OpType.DOUBLE_CLICK, OpType.LONG_PRESS -> {
            val x = coordinate(arguments[0], type, raw, issues) ?: return null
            val y = coordinate(arguments[1], type, raw, issues) ?: return null
            Operation(type = type, x1 = x, y1 = y)
        }

        OpType.SWIPE -> {
            val x1 = coordinate(arguments[0], type, raw, issues) ?: return null
            val y1 = coordinate(arguments[1], type, raw, issues) ?: return null
            val x2 = coordinate(arguments[2], type, raw, issues) ?: return null
            val y2 = coordinate(arguments[3], type, raw, issues) ?: return null
            val millis = arguments[4].trim().toLongOrNull()
            if (millis == null || millis !in 1L..OperationDraft.MAX_SWIPE_MS) {
                issues += invalidArgument(type, raw, arguments[4])
                return null
            }
            Operation(type = type, x1 = x1, y1 = y1, x2 = x2, y2 = y2, durationMs = millis)
        }

        OpType.DELAY -> {
            val seconds = arguments[0].trim().toDoubleOrNull()
            if (seconds == null || !seconds.isFinite() || seconds < 0.0 ||
                seconds > OperationDraft.MAX_DELAY_SECONDS
            ) {
                issues += invalidArgument(type, raw, arguments[0])
                return null
            }
            Operation(type = type, durationMs = (seconds * 1000.0).toLong())
        }

        OpType.BACK, OpType.HOME, OpType.RECENTS -> Operation(type = type)
        }
    }

    private fun coordinate(
        value: String,
        type: OpType,
        raw: String,
        issues: MutableList<ParseIssue>
    ): Int? {
        val parsed = OperationDraft.parseCoordinate(value)
        if (parsed == null) {
            issues += invalidArgument(type, raw, value)
        }
        return parsed
    }

    private fun invalidArgument(type: OpType, raw: String, argument: String): ParseIssue =
        ParseIssue(
            kind = ParseIssueKind.INVALID_ARGUMENT,
            token = raw,
            operation = type.code,
            argument = argument
        )
}

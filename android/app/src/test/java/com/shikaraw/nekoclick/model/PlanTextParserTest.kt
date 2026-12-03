package com.shikaraw.nekoclick.model

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class PlanTextParserTest {

    @Test
    fun parsesAllSupportedOperationsWithMixedWhitespace() {
        val text = """
            cl(100,200)
            dc(1, 2)	lp(3,4)
            sw(100,900,100,300,400)
            dl(0.5) bk() hm() rn()
        """.trimIndent()

        val result = PlanTextParser.parse(text)

        assertTrue(result.errors.isEmpty())
        assertEquals(8, result.operations.size)
        assertEquals(OpType.CLICK, result.operations[0].type)
        assertEquals(100, result.operations[0].x1)
        assertEquals(200, result.operations[0].y1)
        assertEquals(OpType.DOUBLE_CLICK, result.operations[1].type)
        assertEquals(1, result.operations[1].x1)
        assertEquals(2, result.operations[1].y1)
        assertEquals(OpType.LONG_PRESS, result.operations[2].type)
        assertEquals(OpType.SWIPE, result.operations[3].type)
        assertEquals(100, result.operations[3].x1)
        assertEquals(900, result.operations[3].y1)
        assertEquals(100, result.operations[3].x2)
        assertEquals(300, result.operations[3].y2)
        assertEquals(400L, result.operations[3].durationMs)
        assertEquals(OpType.DELAY, result.operations[4].type)
        assertEquals(500L, result.operations[4].durationMs)
        assertEquals(OpType.BACK, result.operations[5].type)
        assertEquals(OpType.HOME, result.operations[6].type)
        assertEquals(OpType.RECENTS, result.operations[7].type)
        assertTrue(result.isValid)
    }

    @Test
    fun acceptsUppercaseOperationNames() {
        val result = PlanTextParser.parse("CL(1,2) BK() HM() RN()")

        assertTrue(result.errors.isEmpty())
        assertEquals(4, result.operations.size)
        assertEquals(OpType.CLICK, result.operations[0].type)
    }

    @Test
    fun skipsDesktopOnlyOperationsAndReportsWarnings() {
        val result = PlanTextParser.parse("cl(1,2) rc(3,4) mv(5,6) pd(7,8) rl() dl(1)")

        assertTrue(result.errors.isEmpty())
        assertEquals(2, result.operations.size)
        assertEquals(4, result.warnings.size)
        assertEquals(
            setOf("rc", "mv", "pd", "rl"),
            result.warnings.mapNotNull { it.operation }.toSet()
        )
        assertEquals(OpType.CLICK, result.operations[0].type)
        assertEquals(OpType.DELAY, result.operations[1].type)
    }

    @Test
    fun emptyInputProducesEmptyIssue() {
        val result = PlanTextParser.parse("   \n\t  ")

        assertEquals(1, result.issues.size)
        assertEquals(ParseIssueKind.EMPTY_INPUT, result.issues[0].kind)
        assertTrue(result.operations.isEmpty())
        assertFalse(result.isValid)
    }

    @Test
    fun missingParenReportsMalformedContent() {
        val result = PlanTextParser.parse("cl(1,2")

        assertTrue(result.errors.any { it.kind == ParseIssueKind.MALFORMED })
        assertTrue(result.operations.isEmpty())
    }

    @Test
    fun trailingGarbageReportsMalformedContent() {
        val result = PlanTextParser.parse("cl(1,2) not-an-operation")

        assertEquals(1, result.operations.size)
        assertTrue(result.errors.any { it.kind == ParseIssueKind.MALFORMED })
        assertFalse(result.isValid)
    }

    @Test
    fun unknownOperationIsReported() {
        val result = PlanTextParser.parse("xx(1,2)")

        assertEquals(1, result.errors.size)
        assertEquals(ParseIssueKind.UNKNOWN_OPERATION, result.errors[0].kind)
        assertEquals("xx", result.errors[0].operation)
    }

    @Test
    fun wrongArgumentCountIsReported() {
        val click = PlanTextParser.parse("cl(1)")
        assertEquals(ParseIssueKind.ARGUMENT_COUNT, click.errors.single().kind)
        assertEquals(2, click.errors.single().expected)
        assertEquals(1, click.errors.single().actual)

        val swipe = PlanTextParser.parse("sw(1,2,3,4)")
        assertEquals(ParseIssueKind.ARGUMENT_COUNT, swipe.errors.single().kind)
        assertEquals(5, swipe.errors.single().expected)

        val backWithArgument = PlanTextParser.parse("bk(1)")
        assertEquals(ParseIssueKind.ARGUMENT_COUNT, backWithArgument.errors.single().kind)
        assertEquals(0, backWithArgument.errors.single().expected)
    }

    @Test
    fun invalidNumbersAreReported() {
        assertEquals(
            ParseIssueKind.INVALID_ARGUMENT,
            PlanTextParser.parse("cl(a,b)").errors.single().kind
        )
        assertEquals(
            ParseIssueKind.INVALID_ARGUMENT,
            PlanTextParser.parse("cl(-1,2)").errors.single().kind
        )
        assertEquals(
            ParseIssueKind.INVALID_ARGUMENT,
            PlanTextParser.parse("cl(20001,2)").errors.single().kind
        )
        assertEquals(
            ParseIssueKind.INVALID_ARGUMENT,
            PlanTextParser.parse("dl(-0.1)").errors.single().kind
        )
        assertEquals(
            ParseIssueKind.INVALID_ARGUMENT,
            PlanTextParser.parse("sw(1,2,3,4,0)").errors.single().kind
        )
        assertEquals(
            ParseIssueKind.INVALID_ARGUMENT,
            PlanTextParser.parse("cl(1,)").errors.single().kind
        )
    }

    @Test
    fun delayIsConvertedToMilliseconds() {
        val result = PlanTextParser.parse("dl(1.5) dl(0) dl(0.001)")

        assertTrue(result.errors.isEmpty())
        assertEquals(1500L, result.operations[0].durationMs)
        assertEquals(0L, result.operations[1].durationMs)
        assertEquals(1L, result.operations[2].durationMs)
    }

    @Test
    fun formatterAndParserRoundTrip() {
        val operations = listOf(
            Operation(OpType.CLICK, x1 = 100, y1 = 200),
            Operation(OpType.DOUBLE_CLICK, x1 = 1, y1 = 2),
            Operation(OpType.LONG_PRESS, x1 = 3, y1 = 4),
            Operation(OpType.SWIPE, x1 = 100, y1 = 900, x2 = 100, y2 = 300, durationMs = 400),
            Operation(OpType.DELAY, durationMs = 1500),
            Operation(OpType.BACK),
            Operation(OpType.HOME),
            Operation(OpType.RECENTS)
        )

        val text = PlanTextFormatter.format(operations)
        assertEquals(
            "cl(100,200) dc(1,2) lp(3,4) sw(100,900,100,300,400) dl(1.5) bk() hm() rn()",
            text
        )

        val parsed = PlanTextParser.parse(text)
        assertTrue(parsed.errors.isEmpty())
        assertEquals(operations, parsed.operations)
    }

    @Test
    fun formatterFormatsDelaySecondsWithoutTrailingZeros() {
        assertEquals("dl(0)", PlanTextFormatter.formatOperation(Operation(OpType.DELAY, durationMs = 0)))
        assertEquals(
            "dl(0.5)",
            PlanTextFormatter.formatOperation(Operation(OpType.DELAY, durationMs = 500))
        )
        assertEquals(
            "dl(2)",
            PlanTextFormatter.formatOperation(Operation(OpType.DELAY, durationMs = 2000))
        )
    }

    @Test
    fun draftValidationRequiresCompleteParameters() {
        assertNull(OperationDraft(type = OpType.CLICK, x1 = "", y1 = "").toOperationOrNull())
        assertNull(OperationDraft(type = OpType.SWIPE, x1 = "1", y1 = "2", x2 = "3", y2 = "4").toOperationOrNull())
        assertNotNull(
            OperationDraft(type = OpType.CLICK, x1 = "10", y1 = "20").toOperationOrNull()
        )
        assertNotNull(
            OperationDraft(
                type = OpType.SWIPE,
                x1 = "10",
                y1 = "20",
                x2 = "30",
                y2 = "40",
                duration = "300"
            ).toOperationOrNull()
        )
        assertNotNull(
            OperationDraft(type = OpType.DELAY, duration = "0.5").toOperationOrNull()
        )
        assertNull(OperationDraft(type = OpType.DELAY, duration = "-1").toOperationOrNull())
    }

    @Test
    fun draftFromOperationPreservesParameters() {
        val swipe = Operation(
            type = OpType.SWIPE,
            x1 = 10,
            y1 = 20,
            x2 = 30,
            y2 = 40,
            durationMs = 500
        )
        val draft = OperationDraft.fromOperation(swipe)
        assertEquals("10", draft.x1)
        assertEquals("20", draft.y1)
        assertEquals("30", draft.x2)
        assertEquals("40", draft.y2)
        assertEquals("500", draft.duration)
        assertEquals(swipe, draft.toOperationOrNull())

        val delay = OperationDraft.fromOperation(Operation(OpType.DELAY, durationMs = 1500))
        assertEquals("1.5", delay.duration)
    }
}

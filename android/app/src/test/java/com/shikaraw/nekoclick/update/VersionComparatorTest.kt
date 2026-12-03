package com.shikaraw.nekoclick.update

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class VersionComparatorTest {

    @Test
    fun leadingVAndMissingPatchAreNormalized() {
        assertEquals("0.1.0", VersionComparator.normalize("v0.1.0"))
        assertEquals("0.1.0", VersionComparator.normalize("V0.1.0"))
        assertEquals("1.2.0", VersionComparator.normalize("1.2"))
        assertEquals("1.2.3", VersionComparator.normalize(" 1.2.3 "))
        assertNull(VersionComparator.normalize("not-a-version"))
        assertNull(VersionComparator.normalize(""))
        assertNull(VersionComparator.normalize(null))
    }

    @Test
    fun comparesCoreNumbersNumerically() {
        assertTrue(VersionComparator.isNewer("1.10.0", "1.9.9"))
        assertTrue(VersionComparator.isNewer("2.0.0", "1.99.99"))
        assertTrue(VersionComparator.isNewer("1.2.10", "1.2.9"))
        assertFalse(VersionComparator.isNewer("1.2.3", "1.2.3"))
        assertFalse(VersionComparator.isNewer("1.2.3", "2.0.0"))
    }

    @Test
    fun releaseIsNewerThanPrerelease() {
        assertTrue(VersionComparator.isNewer("1.2.3", "1.2.3-beta.1"))
        assertFalse(VersionComparator.isNewer("1.2.3-beta.1", "1.2.3"))
        assertTrue(VersionComparator.isNewer("1.2.3-beta.2", "1.2.3-beta.1"))
    }

    @Test
    fun prereleaseIdentifiersFollowSemverOrdering() {
        assertTrue(VersionComparator.isNewer("1.2.3-beta", "1.2.3-alpha"))
        assertTrue(VersionComparator.isNewer("1.2.3-beta.11", "1.2.3-beta.2"))
        assertTrue(VersionComparator.isNewer("1.2.3-beta.1", "1.2.3-beta"))
        assertTrue(VersionComparator.isNewer("1.2.3-beta.1.1", "1.2.3-beta.1"))
        assertTrue(VersionComparator.isNewer("1.2.3-alpha.beta", "1.2.3-alpha.1"))
    }

    @Test
    fun buildMetadataIsIgnored() {
        assertEquals(0, VersionComparator.compare("1.2.3", "1.2.3+build.5"))
        assertFalse(VersionComparator.isNewer("1.2.3+2", "1.2.3+1"))
    }

    @Test
    fun invalidVersionsNeverCountAsNewer() {
        assertFalse(VersionComparator.isNewer("abc", "1.0.0"))
        assertFalse(VersionComparator.isNewer("1.0.0", "abc"))
        assertEquals(0, VersionComparator.compare("abc", "1.0.0"))
    }

    @Test
    fun parserExposesStructuredVersion() {
        val version = VersionComparator.parse("v1.2.3-beta.1+sha.abc")
        assertNotNull(version)
        assertEquals(1L, version!!.major)
        assertEquals(2L, version.minor)
        assertEquals(3L, version.patch)
        assertEquals(listOf("beta", "1"), version.preRelease)
        assertEquals("1.2.3-beta.1", version.toString())
    }

    @Test
    fun rejectsMalformedVersions() {
        assertNull(VersionComparator.parse("1.2.3.4"))
        assertNull(VersionComparator.parse("1.2.x"))
        assertNull(VersionComparator.parse("1..3"))
        assertNull(VersionComparator.parse("1.2.3-"))
        assertNull(VersionComparator.parse("1.2.3-beta..1"))
    }
}

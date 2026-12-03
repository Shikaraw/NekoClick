package com.shikaraw.nekoclick.update

/**
 * 轻量 SemVer 实现：支持 `v0.1.0`、`1.2.3-beta.1`、`2.0`、`1.2.3+build.5`。
 *
 * 比较规则遵循 SemVer 2.0：主/次/修订号按数值比较；带预发布标识的版本
 * 小于同号正式版；预发布标识按“数字段小于非数字段、逐段比较、段数少者小”。
 */
data class AppVersion(
    val major: Long,
    val minor: Long,
    val patch: Long,
    val preRelease: List<String> = emptyList()
) : Comparable<AppVersion> {

    override fun compareTo(other: AppVersion): Int {
        if (major != other.major) return major.compareTo(other.major)
        if (minor != other.minor) return minor.compareTo(other.minor)
        if (patch != other.patch) return patch.compareTo(other.patch)

        if (preRelease.isEmpty() && other.preRelease.isEmpty()) return 0
        if (preRelease.isEmpty()) return 1
        if (other.preRelease.isEmpty()) return -1

        val shared = minOf(preRelease.size, other.preRelease.size)
        for (index in 0 until shared) {
            val left = preRelease[index]
            val right = other.preRelease[index]
            val leftNumber = left.toLongOrNull()
            val rightNumber = right.toLongOrNull()
            val result = when {
                leftNumber != null && rightNumber != null -> leftNumber.compareTo(rightNumber)
                leftNumber != null -> -1
                rightNumber != null -> 1
                else -> left.compareTo(right)
            }
            if (result != 0) return result
        }
        return preRelease.size.compareTo(other.preRelease.size)
    }

    override fun toString(): String {
        val core = "$major.$minor.$patch"
        return if (preRelease.isEmpty()) core else "$core-${preRelease.joinToString(".")}"
    }
}

object VersionComparator {

    private val IDENTIFIER = Regex("^[0-9A-Za-z-]+$")

    /** 解析版本字符串；无效时返回 null。 */
    fun parse(raw: String?): AppVersion? {
        if (raw == null) return null
        var text = raw.trim()
        if (text.isEmpty()) return null
        if (text.first() == 'v' || text.first() == 'V') {
            text = text.substring(1).trim()
        }
        text = text.substringBefore('+')
        if (text.isEmpty()) return null

        val dashIndex = text.indexOf('-')
        val core = if (dashIndex >= 0) text.substring(0, dashIndex) else text
        val preReleasePart = if (dashIndex >= 0) text.substring(dashIndex + 1) else ""

        val coreParts = core.split('.')
        if (coreParts.isEmpty() || coreParts.size > 3) return null
        val numbers = LongArray(3)
        for (index in coreParts.indices) {
            val part = coreParts[index]
            if (part.isEmpty() || part.any { !it.isDigit() }) return null
            numbers[index] = part.toLongOrNull() ?: return null
        }

        val preRelease = if (dashIndex < 0) {
            emptyList()
        } else {
            if (preReleasePart.isEmpty()) return null
            val identifiers = preReleasePart.split('.')
            if (identifiers.isEmpty() || identifiers.any { it.isEmpty() || !IDENTIFIER.matches(it) }) {
                return null
            }
            identifiers
        }

        return AppVersion(
            major = numbers[0],
            minor = numbers[1],
            patch = numbers[2],
            preRelease = preRelease
        )
    }

    /** 两个版本比较；任意一方无效时返回 0。 */
    fun compare(left: String, right: String): Int {
        val leftVersion = parse(left) ?: return 0
        val rightVersion = parse(right) ?: return 0
        return leftVersion.compareTo(rightVersion)
    }

    fun isNewer(candidate: String, current: String): Boolean {
        val candidateVersion = parse(candidate) ?: return false
        val currentVersion = parse(current) ?: return false
        return candidateVersion > currentVersion
    }

    fun normalize(raw: String?): String? = parse(raw)?.toString()
}

import java.io.File
import kotlin.system.exitProcess

data class Profile(
    val id: String,
    val email: String,
    val isActive: Boolean,
    val isLocked: Boolean,
)

data class AuditEntry(
    val actor: String,
    val action: String,
    val subject: String,
)

enum class CheckResult { ELIGIBLE, NOT_A_PROFILE, CANNOT_RECEIVE_MAIL }

interface ProfileRepository {
    fun find(file: File): Profile?
}

interface AuditLog {
    fun record(entry: AuditEntry)
}

/** One profile per line: `id,email,isActive,isLocked`. */
class CsvFileProfileRepository : ProfileRepository {
    override fun find(file: File): Profile? {
        val fields = file.readText().trim().split(",")
        if (fields.size != 4) {
            return null
        }

        val isActive = fields[2].toBooleanStrictOrNull() ?: return null
        val isLocked = fields[3].toBooleanStrictOrNull() ?: return null

        return Profile(
            id = fields[0],
            email = fields[1],
            isActive = isActive,
            isLocked = isLocked,
        )
    }
}

class StderrAuditLog : AuditLog {
    override fun record(entry: AuditEntry) {
        System.err.println("audit $entry")
    }
}

class MailEligibilityService(
    private val profiles: ProfileRepository,
    private val audit: AuditLog,
) {
    fun check(file: File, actor: String): CheckResult {
        val profile = profiles.find(file) ?: return CheckResult.NOT_A_PROFILE

        audit.record(
            AuditEntry(
                actor = actor,
                action = "profile.mail.check",
                subject = profile.id,
            ),
        )

        val canReceiveMail = profile.isActive &&
            !profile.isLocked &&
            "@" in profile.email
        if (!canReceiveMail) {
            return CheckResult.CANNOT_RECEIVE_MAIL
        }

        return CheckResult.ELIGIBLE
    }
}

fun main(args: Array<String>) {
    exitProcess(run(args))
}

fun run(args: Array<String>): Int {
    if (args.size != 2 || args[0] != "check") {
        System.err.println("usage: profile check <file>")
        return 2
    }

    val service = MailEligibilityService(
        profiles = CsvFileProfileRepository(),
        audit = StderrAuditLog(),
    )
    val result = service.check(File(args[1]), actor = "cli")

    if (result != CheckResult.ELIGIBLE) {
        System.err.println("${args[1]}: $result")
        return 1
    }

    return 0
}

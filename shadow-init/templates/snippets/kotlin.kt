import java.io.File
import kotlin.system.exitProcess

data class Profile(val id: String, val email: String, val isActive: Boolean, val isLocked: Boolean)

fun main(args: Array<String>) {
    exitProcess(run(args))
}

fun run(args: Array<String>): Int {
    if (args.size == 2 && args[0] == "check") {
        return checkProfileFile(File(args[1]))
    }

    System.err.println("usage: profile check <file>")
    return 2
}

fun checkProfileFile(file: File): Int {
    val profile = parseProfile(file.readText().trim())

    if (profile == null) {
        System.err.println("${file.path}: not a profile")
        return 1
    }

    val canReceiveMail = profile.isActive && !profile.isLocked && "@" in profile.email
    if (!canReceiveMail) {
        System.err.println("${profile.id}: cannot receive mail")
        return 1
    }

    return 0
}

/** One profile per line: `id,email,isActive,isLocked`. */
fun parseProfile(line: String): Profile? {
    val parts = line.split(",")
    if (parts.size != 4) {
        return null
    }

    val isActive = parts[2].toBooleanStrictOrNull() ?: return null
    val isLocked = parts[3].toBooleanStrictOrNull() ?: return null

    return Profile(parts[0], parts[1], isActive, isLocked)
}

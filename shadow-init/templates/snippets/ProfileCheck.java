import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Optional;

public final class ProfileCheck {
    record Profile(
        String id,
        String email,
        boolean isActive,
        boolean isLocked
    ) {}

    record AuditEntry(String actor, String action, String subject) {}

    enum CheckResult { ELIGIBLE, NOT_A_PROFILE, CANNOT_RECEIVE_MAIL }

    interface ProfileRepository {
        Optional<Profile> find(Path path);
    }

    interface AuditLog {
        void record(AuditEntry entry);
    }

    /** One profile per line: {@code id,email,isActive,isLocked}. */
    static final class CsvFileProfileRepository implements ProfileRepository {
        @Override
        public Optional<Profile> find(Path path) {
            String line;
            try {
                line = Files.readString(path).strip();
            } catch (IOException error) {
                return Optional.empty();
            }

            String[] fields = line.split(",");
            if (fields.length != 4) {
                return Optional.empty();
            }

            return Optional.of(new Profile(
                fields[0],
                fields[1],
                Boolean.parseBoolean(fields[2]),
                Boolean.parseBoolean(fields[3])));
        }
    }

    static final class StderrAuditLog implements AuditLog {
        @Override
        public void record(AuditEntry entry) {
            System.err.println("audit " + entry);
        }
    }

    static final class MailEligibilityService {
        private final ProfileRepository profiles;
        private final AuditLog audit;

        MailEligibilityService(ProfileRepository profiles, AuditLog audit) {
            this.profiles = profiles;
            this.audit = audit;
        }

        CheckResult check(Path path, String actor) {
            Optional<Profile> found = profiles.find(path);
            if (found.isEmpty()) {
                return CheckResult.NOT_A_PROFILE;
            }

            Profile profile = found.get();
            audit.record(new AuditEntry(
                actor,
                "profile.mail.check",
                profile.id()));

            boolean canReceiveMail = profile.isActive()
                && !profile.isLocked()
                && profile.email().contains("@");
            if (!canReceiveMail) {
                return CheckResult.CANNOT_RECEIVE_MAIL;
            }

            return CheckResult.ELIGIBLE;
        }
    }

    public static void main(String[] args) {
        System.exit(run(args));
    }

    static int run(String[] args) {
        if (args.length != 2 || !args[0].equals("check")) {
            System.err.println("usage: profile check <file>");
            return 2;
        }

        MailEligibilityService service = new MailEligibilityService(
            new CsvFileProfileRepository(),
            new StderrAuditLog());
        CheckResult result = service.check(Path.of(args[1]), "cli");

        if (result != CheckResult.ELIGIBLE) {
            System.err.println(args[1] + ": " + result);
            return 1;
        }

        return 0;
    }
}

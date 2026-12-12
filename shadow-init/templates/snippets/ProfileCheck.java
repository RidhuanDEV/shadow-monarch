import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Optional;

public final class ProfileCheck {
    record Profile(String id, String email, boolean isActive, boolean isLocked) {}

    public static void main(String[] args) {
        System.exit(run(args));
    }

    static int run(String[] args) {
        if (args.length == 2 && args[0].equals("check")) {
            return checkProfileFile(Path.of(args[1]));
        }

        System.err.println("usage: profile check <file>");
        return 2;
    }

    static int checkProfileFile(Path path) {
        Optional<Profile> parsed = readProfile(path);

        if (parsed.isEmpty()) {
            System.err.println(path + ": not a profile");
            return 1;
        }

        Profile profile = parsed.get();
        boolean canReceiveMail = profile.isActive() && !profile.isLocked() && profile.email().contains("@");
        if (!canReceiveMail) {
            System.err.println(profile.id() + ": cannot receive mail");
            return 1;
        }

        return 0;
    }

    /** One profile per line: {@code id,email,isActive,isLocked}. */
    static Optional<Profile> readProfile(Path path) {
        String line;
        try {
            line = Files.readString(path).strip();
        } catch (IOException error) {
            return Optional.empty();
        }

        String[] parts = line.split(",");
        if (parts.length != 4) {
            return Optional.empty();
        }

        return Optional.of(new Profile(parts[0], parts[1], Boolean.parseBoolean(parts[2]), Boolean.parseBoolean(parts[3])));
    }
}

type Profile = {
  id: string;
  email: string;
  isActive: boolean;
  isLocked: boolean;
};

type AuditEntry = { actor: string; action: string; subject: string };

type CheckResult = "eligible" | "not-a-profile" | "cannot-receive-mail";

interface ProfileRepository {
  findByUrl(url: string): Promise<Profile | undefined>;
}

interface AuditLog {
  record(entry: AuditEntry): Promise<void>;
}

class HttpProfileRepository implements ProfileRepository {
  async findByUrl(url: string): Promise<Profile | undefined> {
    const response = await fetch(url);
    if (!response.ok) {
      return undefined;
    }

    const text = await response.text();
    const data: unknown = JSON.parse(text);

    return isProfile(data) ? data : undefined;
  }
}

class ConsoleAuditLog implements AuditLog {
  record(entry: AuditEntry): Promise<void> {
    console.error(JSON.stringify(entry));
    return Promise.resolve();
  }
}

export class MailEligibilityService {
  private readonly profiles: ProfileRepository;
  private readonly audit: AuditLog;

  constructor(profiles: ProfileRepository, audit: AuditLog) {
    this.profiles = profiles;
    this.audit = audit;
  }

  async check(url: string, actor: string): Promise<CheckResult> {
    const profile = await this.profiles.findByUrl(url);
    if (profile === undefined) {
      return "not-a-profile";
    }

    await this.audit.record({
      actor,
      action: "profile.mail.check",
      subject: profile.id,
    });

    const canReceiveMail =
      profile.isActive && !profile.isLocked && profile.email.includes("@");

    return canReceiveMail ? "eligible" : "cannot-receive-mail";
  }
}

export async function main(args: readonly string[]): Promise<number> {
  const [command, url] = args;
  if (command !== "check" || url === undefined) {
    console.error("usage: profile check <url>");
    return 2;
  }

  const service = new MailEligibilityService(
    new HttpProfileRepository(),
    new ConsoleAuditLog(),
  );
  const result = await service.check(url, "cli");

  return result === "eligible" ? 0 : 1;
}

function isProfile(value: unknown): value is Profile {
  if (typeof value !== "object" || value === null) {
    return false;
  }

  const hasIdentity =
    "id" in value &&
    typeof value.id === "string" &&
    "email" in value &&
    typeof value.email === "string";
  const hasFlags =
    "isActive" in value &&
    typeof value.isActive === "boolean" &&
    "isLocked" in value &&
    typeof value.isLocked === "boolean";

  return hasIdentity && hasFlags;
}

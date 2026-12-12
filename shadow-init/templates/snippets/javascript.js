class HttpProfileRepository {
  async findByUrl(url) {
    const response = await fetch(url);
    if (!response.ok) {
      return undefined;
    }

    const text = await response.text();

    return JSON.parse(text);
  }
}

class ConsoleAuditLog {
  record(entry) {
    console.error(JSON.stringify(entry));
    return Promise.resolve();
  }
}

export class MailEligibilityService {
  #profiles;
  #audit;

  constructor(profiles, audit) {
    this.#profiles = profiles;
    this.#audit = audit;
  }

  async check(url, actor) {
    const profile = await this.#profiles.findByUrl(url);
    if (profile === undefined) {
      return "not-a-profile";
    }

    await this.#audit.record({
      actor,
      action: "profile.mail.check",
      subject: profile.id,
    });

    const canReceiveMail =
      profile.isActive === true &&
      profile.isLocked === false &&
      String(profile.email).includes("@");

    return canReceiveMail ? "eligible" : "cannot-receive-mail";
  }
}

export async function main(args) {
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

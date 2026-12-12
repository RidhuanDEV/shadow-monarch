type Profile = { id: string; email: string; isActive: boolean; isLocked: boolean };

export async function main(args: readonly string[]): Promise<number> {
  const [command, url] = args;

  if (command === "check" && url !== undefined) {
    return checkProfile(url);
  }

  console.error("usage: profile check <url>");
  return 2;
}

async function checkProfile(url: string): Promise<number> {
  const response = await fetch(url);
  const text = await response.text();
  const data: unknown = JSON.parse(text);

  if (!isProfile(data)) {
    console.error(`${url}: not a profile`);
    return 1;
  }

  const canReceiveMail = data.isActive && !data.isLocked && data.email.includes("@");
  if (!canReceiveMail) {
    console.error(`${data.id}: cannot receive mail`);
    return 1;
  }

  return 0;
}

function isProfile(value: unknown): value is Profile {
  if (typeof value !== "object" || value === null) {
    return false;
  }

  const hasIdentity = "id" in value && typeof value.id === "string" && "email" in value && typeof value.email === "string";
  const hasFlags = "isActive" in value && typeof value.isActive === "boolean" && "isLocked" in value && typeof value.isLocked === "boolean";

  return hasIdentity && hasFlags;
}

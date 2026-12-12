/** @typedef {{ id: string, email: string, isActive: boolean, isLocked: boolean }} Profile */

export async function main(args) {
  const [command, url] = args;

  if (command === "check" && url !== undefined) {
    return checkProfile(url);
  }

  console.error("usage: profile check <url>");
  return 2;
}

async function checkProfile(url) {
  const response = await fetch(url);
  const text = await response.text();
  const profile = JSON.parse(text);

  const canReceiveMail = profile.isActive === true && profile.isLocked === false && String(profile.email).includes("@");
  if (!canReceiveMail) {
    console.error(`${profile.id}: cannot receive mail`);
    return 1;
  }

  return 0;
}

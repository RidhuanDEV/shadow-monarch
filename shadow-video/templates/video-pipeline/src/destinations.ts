import type { BrowserContext } from "playwright";
import { resolveUrl } from "./config.ts";

export async function guardDestinations(context: BrowserContext, base: string): Promise<() => void> {
  resolveUrl(base, base);
  let blocked = false;
  await context.routeWebSocket("**/*", async socket => {
    blocked = true;
    await socket.close();
  });
  await context.route("**/*", async route => {
    try {
      resolveUrl(base, route.request().url());
      if (blocked) return await route.abort();
      const response = await route.fetch({ maxRedirects: 0, timeout: 15_000 });
      try {
        if (response.status() >= 300 && response.status() < 400 && response.headers().location) {
          throw new Error("Redirect blocked");
        }
        await route.fulfill({ response });
      } finally {
        await response.dispose();
      }
    } catch {
      blocked = true;
      await route.abort().catch(() => undefined);
    }
  });
  return () => {
    if (blocked) throw new Error("Blocked request or redirect. Check the staging origin policy.");
  };
}

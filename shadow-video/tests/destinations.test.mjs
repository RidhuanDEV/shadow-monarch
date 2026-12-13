import { test } from "node:test";
import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";
import { resolveUrl, uploadFile } from "../templates/video-pipeline/src/config.ts";
import { guardDestinations } from "../templates/video-pipeline/src/destinations.ts";

const base = "https://stage.example";
test("origin and file validation", () => {
  assert.equal(resolveUrl(base, "/demo"), base + "/demo");
  for (const url of ["//prod.example", "https://stage.example:8443", "http://stage.example", "data:text/html,x",
                     "file:///tmp", "https://name@stage.example", "https://prod.example"]) {
    assert.throws(() => resolveUrl(base, url));
  }
  const root = fileURLToPath(new URL(".", import.meta.url));
  assert.equal(uploadFile("destinations.test.mjs", root), fileURLToPath(import.meta.url));
  for (const file of ["../SKILL.md", "/absolute", "C:/demo", ".", fileURLToPath(import.meta.url)]) {
    assert.throws(() => uploadFile(file, root));
  }
});

test("context route rejects disallowed requests and never follows a redirect", async () => {
  for (const [url, status, expected] of [[base, 200, "ok"], [base, 302, "abort"], ["https://prod.example", 200, "abort"]]) {
    let handler;
    let result;
    const check = await guardDestinations({
      routeWebSocket: async () => {},
      route: async (_, fn) => { handler = fn; },
    }, base);
    await handler({
      request: () => ({url: () => url}),
      fetch: async options => {
        assert.equal(url, base);
        assert.equal(options.maxRedirects, 0);
        return { status: () => status, headers: () => ({location: "https://prod.example"}), dispose: async () => {} };
      },
      abort: async () => {result = "abort";},
      fulfill: async () => {result = "ok";},
    });
    assert.equal(result, expected);
    if (result === "ok") check();
    else assert.throws(check);
  }
});

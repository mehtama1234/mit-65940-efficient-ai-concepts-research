import assert from "node:assert/strict";
import { afterEach, beforeEach, describe, it } from "node:test";
import { explainApiFailure, fetchReadiness } from "../src/api/client";
import type { ReadinessResponse } from "../src/types/contracts";

const originalFetch = globalThis.fetch;
const hadWindow = "window" in globalThis;
const originalWindow = (globalThis as { window?: unknown }).window;

beforeEach(() => {
  (globalThis as { window?: unknown }).window = {
    setTimeout: globalThis.setTimeout.bind(globalThis),
    clearTimeout: globalThis.clearTimeout.bind(globalThis),
  };
});

afterEach(() => {
  globalThis.fetch = originalFetch;
  if (hadWindow) {
    (globalThis as { window?: unknown }).window = originalWindow;
  } else {
    delete (globalThis as { window?: unknown }).window;
  }
});

describe("client fetchReadiness", () => {
  it("returns parsed ReadinessResponse when /api/v1/ready responds 200", async () => {
    const expected: ReadinessResponse = {
      status: "ready",
      database: "ok",
      journal_mode: "wal",
      simulation_runs_count: 14,
      platform_contract_records_count: 3,
    };

    let requestedUrl = "";
    globalThis.fetch = (async (input: string | URL | Request) => {
      requestedUrl = typeof input === "string" ? input : input.toString();
      return new Response(JSON.stringify(expected), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    }) as typeof fetch;

    const result = await fetchReadiness();
    assert.equal(requestedUrl, "/api/v1/ready");
    assert.deepEqual(result, expected);
  });

  it("returns null on network failure (offline fallback)", async () => {
    globalThis.fetch = (async () => {
      throw new TypeError("fetch failed");
    }) as typeof fetch;

    const result = await fetchReadiness();
    assert.equal(result, null);
  });

  it("returns null when /api/v1/ready responds with non-2xx status", async () => {
    globalThis.fetch = (async () =>
      new Response(JSON.stringify({ detail: "database locked" }), {
        status: 503,
        headers: { "Content-Type": "application/json" },
      })) as typeof fetch;

    const result = await fetchReadiness();
    assert.equal(result, null);
  });
});

describe("client explainApiFailure", () => {
  it("formats 401, 403, 503, and FastAPI validation detail payloads", () => {
    const authErr = explainApiFailure(401, JSON.stringify({ detail: "missing bearer token" }));
    assert.match(authErr.message, /Authentication required \(401\)/);
    assert.equal(authErr.detail, "missing bearer token");

    const policyErr = explainApiFailure(403, JSON.stringify({ detail: "approval required" }));
    assert.match(policyErr.message, /Action blocked by governance policy \(403\)/);
    assert.equal(policyErr.detail, "approval required");

    const gateErr = explainApiFailure(503, JSON.stringify({ detail: "router offline" }));
    assert.match(gateErr.message, /Service gate closed \(503\)/);
    assert.equal(gateErr.detail, "router offline");

    const validationErr = explainApiFailure(
      422,
      JSON.stringify({
        detail: [{ loc: ["body", "b_on"], msg: "must be positive" }],
      }),
    );
    assert.equal(validationErr.detail, "b_on: must be positive");
    assert.equal(validationErr.message, "Request failed (422): b_on: must be positive");
  });
});

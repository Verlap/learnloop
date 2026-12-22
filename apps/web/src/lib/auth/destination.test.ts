import { describe, expect, it } from "vitest";

import { safeDestination } from "./destination";

const FALLBACK = "/es/materiales";

describe("safeDestination", () => {
  it.each(["/es/materiales", "/en/review?box=2#card"])("keeps the internal path %s", (next) => {
    expect(safeDestination(next, FALLBACK)).toBe(next);
  });

  it.each([
    null,
    "",
    "materiales",
    "https://evil.example/es",
    "//evil.example",
    "/\\evil.example",
    "/\t/evil.example",
    "/.//evil.example",
    "javascript:alert(1)",
  ])("replaces %j with the fallback", (next) => {
    expect(safeDestination(next, FALLBACK)).toBe(FALLBACK);
  });
});

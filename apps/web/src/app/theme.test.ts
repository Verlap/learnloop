import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { describe, expect, it } from "vitest";

const css = readFileSync(resolve(__dirname, "globals.css"), "utf8");
const colors = Object.fromEntries(
  [...css.matchAll(/--color-([\w-]+):\s*(#[0-9a-f]{6});/g)].map(([, name, value]) => [name, value]),
);

function luminance(hex: string) {
  const [r, g, b] = [1, 3, 5].map((start) => {
    const value = parseInt(hex.slice(start, start + 2), 16) / 255;
    return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(one: string, other: string) {
  const [dark, light] = [luminance(colors[one]), luminance(colors[other])].sort((a, b) => a - b);
  return (light + 0.05) / (dark + 0.05);
}

const SURFACES = ["background", "side", "panel", "card"];
const pairs = (texts: string[], surfaces: string[]) =>
  texts.flatMap((text) => surfaces.map((surface) => ({ text, surface })));

describe("theme", () => {
  it.each([
    ...pairs(["foreground", "muted", "link", "danger"], SURFACES),
    ...pairs(["foreground", "link"], ["chip", "mark"]),
    ...pairs(["foreground", "note-ink"], ["note"]),
    ...pairs(["on-accent"], ["accent", "link", "danger", "foreground"]),
  ])("$text can be read on $surface", ({ text, surface }) => {
    expect(contrast(text, surface)).toBeGreaterThanOrEqual(4.5);
  });

  it.each([
    ...pairs(["line", "accent"], SURFACES),
    ...pairs(["note-line"], ["note", "card"]),
    ...pairs(["accent"], ["track"]),
  ])("the edges in $text are seen on $surface", ({ text, surface }) => {
    expect(contrast(text, surface)).toBeGreaterThanOrEqual(3);
  });

  it("is only light, without pure white or black", () => {
    expect(css).not.toContain("prefers-color-scheme");
    expect(css).toContain("prefers-reduced-motion");
    expect(Object.values(colors)).not.toContain("#ffffff");
    expect(Object.values(colors)).not.toContain("#000000");
  });
});

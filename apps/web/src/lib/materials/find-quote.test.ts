import { describe, expect, it } from "vitest";

import { findQuote } from "./find-quote";

const found = (text: string, quote: string) => {
  const place = findQuote(text, quote);
  return place && text.slice(...place);
};

describe("finding a quote in its section", () => {
  it("ignores spaces, line breaks and capitals, as the API does", () => {
    expect(found("Inside, THE  nucleus\nstores genes. End.", "the nucleus stores genes.")).toBe(
      "THE  nucleus\nstores genes.",
    );
  });

  it("finds letters that the PDF wrote joined or apart", () => {
    expect(found("Una de\uFB01nici\u0301on breve", "definici\u0301on")).toBe("de\uFB01nici\u0301on");
    expect(found("La ce\u0301lula vive", "c\u00E9lula")).toBe("ce\u0301lula");
  });

  it.each([
    { quote: "something else" },
    { quote: "  " },
  ])("gives nothing for a quote that is not there: '$quote'", ({ quote }) => {
    expect(findQuote("The cell.", quote)).toBeNull();
  });
});

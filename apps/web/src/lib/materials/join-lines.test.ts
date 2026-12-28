import { describe, expect, it } from "vitest";

import { findQuote } from "./find-quote";
import { joinLines } from "./join-lines";

const PAGE = `4.2.2. Inflamación
La inflamación es una de las primeras respuestas del sistema inmunitario a una
infección. Los síntomas de la inflamación son el enrojecimiento, hinchazón y calor. El
células que están en acción.
La inflamación es producida por eicosanoides y citocinas, que son liberadas por
células heridas o infectadas. Los eicosanoides incluyen prostaglandinas que producen
fiebre.`;

describe("joining the lines of a PDF", () => {
  it("makes paragraphs, and keeps titles and the ends of paragraphs", () => {
    expect(joinLines(PAGE).split("\n\n")).toEqual([
      "4.2.2. Inflamación",
      "La inflamación es una de las primeras respuestas del sistema inmunitario a una infección. Los síntomas de la inflamación son el enrojecimiento, hinchazón y calor. El células que están en acción.",
      "La inflamación es producida por eicosanoides y citocinas, que son liberadas por células heridas o infectadas. Los eicosanoides incluyen prostaglandinas que producen fiebre.",
    ]);
  });

  it("keeps each item of a list in its line", () => {
    const list = `The innate response has several parts that work together from the very first hour:
• The skin and the mucous membranes, which stop most of the microbes that touch the
body
• The phagocytes, which arrive in a few hours and digest all the microbes they find
1. The inflammation, which brings more blood to the place where the infection started`;

    expect(joinLines(list).split(/\n+/)).toEqual([
      "The innate response has several parts that work together from the very first hour:",
      "• The skin and the mucous membranes, which stop most of the microbes that touch the body",
      "• The phagocytes, which arrive in a few hours and digest all the microbes they find",
      "1. The inflammation, which brings more blood to the place where the infection started",
    ]);
  });

  it.each([
    { name: "short lines, as in slides or verses", text: "The cell\nIt is alive\nIt divides" },
    { name: "a single line", text: "The cell is the unit of life." },
    { name: "nothing", text: "" },
  ])("does not touch $name", ({ text }) => {
    expect(joinLines(text)).toBe(text);
  });

  it("joins a word cut with a hyphen without a space", () => {
    const text = `The system has many different parts, and one of them is called the immuno-
globulin, which is a protein that recognizes the microbes that enter the body.`;

    expect(joinLines(text)).toContain("immuno-globulin, which");
  });

  it("only changes spaces, so quotes are still found", () => {
    const bare = (text: string) => text.replace(/\s/g, "");
    expect(bare(joinLines(PAGE))).toBe(bare(PAGE));
    expect(findQuote(joinLines(PAGE), "liberadas por\ncélulas heridas o infectadas.")).not.toBeNull();
  });
});

const characters = new Intl.Segmenter(undefined, { granularity: "grapheme" });

const normalize = (text: string) => text.normalize("NFKC").toLowerCase().replace(/\s+/g, "");

/**
 * Where a quote starts and ends in the text of its section, or null if it is not there. Like the
 * API when it checks quotes, it ignores spaces, capitals and the ways of writing the same letter.
 */
export function findQuote(text: string, quote: string): [number, number] | null {
  const wanted = normalize(quote);
  if (!wanted) return null;

  let plain = "";
  const places: [number, number][] = []; // of each letter of `plain`, in `text`
  for (const { segment, index } of characters.segment(text)) {
    const letters = normalize(segment);
    plain += letters;
    for (let i = 0; i < letters.length; i++) places.push([index, index + segment.length]);
  }

  const start = plain.indexOf(wanted);
  return start < 0 ? null : [places[start][0], places[start + wanted.length - 1][1]];
}

// With shorter lines (slides, verses) there is no margin that explains where they are cut.
const MIN_WIDTH = 40;
// Letters have different widths, so a full line can have fewer of them than others.
const FULL = 0.85;
const LIST_ITEM = /^(?:[•◦▪‣*–-]|\d{1,2}[.)]|[a-z]\))\s/;

/**
 * Turns the lines of a PDF, cut at the margin of its page, back into paragraphs. When the first
 * word of a line would have fitted in the one before, the cut was on purpose and it stays. It only
 * changes spaces, so the quotes are still found.
 */
export function joinLines(text: string): string {
  const lines = text.split("\n").map((line) => line.trim());
  const lengths = lines.map((line) => line.length).sort((a, b) => a - b);
  const width = lengths[Math.floor(0.9 * (lengths.length - 1))];
  if (lines.length < 2 || width < MIN_WIDTH) return text;

  const blocks: { text: string; joined: boolean }[] = [];
  lines.forEach((line, index) => {
    const before = lines[index - 1];
    const block = blocks.at(-1);
    const wasFull =
      before && line && before.length + 1 + line.split(/\s/, 1)[0].length >= FULL * width;
    if (block && wasFull && !LIST_ITEM.test(line)) {
      block.text += /\p{L}-$/u.test(before) ? line : ` ${line}`;
      block.joined = true;
    } else {
      blocks.push({ text: line, joined: false });
    }
  });

  // Space around paragraphs, but not between short lines, such as the rows of a table.
  return blocks
    .map((block, index) => {
      const previous = blocks[index - 1];
      if (!previous) return block.text;
      return (previous.joined || block.joined ? "\n\n" : "\n") + block.text;
    })
    .join("");
}

type Node = { type: string; tagName?: string; value?: string; properties?: object; children?: Node[] };

/** A plugin for the rendered Markdown that marks with `dfn` the first time each word appears. */
export function markTerms(words: string[]) {
  const pending = new Set(words.map(key));

  function split(value: string): Node[] {
    if (pending.size === 0) return [{ type: "text", value }];
    // The longest first, so that "T cell" is not taken for "cell".
    const options = [...pending].sort((a, b) => b.length - a.length).map(escape);
    const match = new RegExp(
      `(?<![\\p{L}\\p{N}_])(?:${options.join("|")})(?![\\p{L}\\p{N}_])`,
      "iu",
    ).exec(value);
    if (!match) return [{ type: "text", value }];

    pending.delete(key(match[0]));
    const end = match.index + match[0].length;
    return [
      { type: "text", value: value.slice(0, match.index) },
      {
        type: "element",
        tagName: "dfn",
        properties: {},
        children: [{ type: "text", value: match[0] }],
      },
      ...split(value.slice(end)),
    ];
  }

  function visit(node: Node) {
    if (node.tagName === "code") return;
    node.children = node.children?.flatMap((child) => {
      if (child.type === "text") return split(child.value ?? "");
      visit(child);
      return [child];
    });
  }

  return () => visit;
}

export const key = (word: string) => word.toLowerCase();

const escape = (word: string) => word.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

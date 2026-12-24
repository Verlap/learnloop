import Markdown from "react-markdown";

import type { SummaryBlock } from "@/lib/generations/generations";
import { key, markTerms } from "@/lib/generations/mark-terms";

import { Term } from "./term";

type Props = { children: string; terms?: SummaryBlock[] };

/**
 * Markdown written by the model. Only basic text: an image or a link could send the person, or
 * their data, to an address that was hidden in the material.
 */
export function GeneratedMarkdown({ children, terms = [] }: Props) {
  const byWord = new Map(terms.map((term) => [key(term.heading ?? ""), term]));

  return (
    <div className="flex flex-col gap-2 break-words [&_ol]:list-decimal [&_ol]:pl-6 [&_ul]:list-disc [&_ul]:pl-6">
      <Markdown
        skipHtml
        allowedElements={[
          ...["p", "strong", "em", "ul", "ol", "li", "code", "pre", "blockquote", "br"],
          "dfn", // only from markTerms: the HTML of the model is skipped
        ]}
        unwrapDisallowed
        rehypePlugins={[markTerms([...byWord.keys()])]}
        components={{
          dfn({ children: word }) {
            const term = byWord.get(key(String(word)));
            return term ? <Term term={term}>{word}</Term> : word;
          },
        }}
      >
        {children}
      </Markdown>
    </div>
  );
}

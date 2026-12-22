import Markdown from "react-markdown";

/**
 * Markdown written by the model. Only basic text: an image or a link could send the person, or
 * their data, to an address that was hidden in the material.
 */
export function GeneratedMarkdown({ children }: { children: string }) {
  return (
    <div className="flex flex-col gap-2 break-words [&_ol]:list-decimal [&_ol]:pl-6 [&_ul]:list-disc [&_ul]:pl-6">
      <Markdown
        skipHtml
        allowedElements={["p", "strong", "em", "ul", "ol", "li", "code", "pre", "blockquote", "br"]}
        unwrapDisallowed
      >
        {children}
      </Markdown>
    </div>
  );
}

"use client";

import { useTranslations } from "next-intl";
import { type ReactNode, useId, useState } from "react";

import type { SummaryBlock } from "@/lib/generations/generations";

/** A difficult word: its explanation appears with the mouse, the focus or a tap. */
export function Term({ term, children }: { term: SummaryBlock; children: ReactNode }) {
  const t = useTranslations("Study");
  const id = useId();
  const [shown, setShown] = useState(false);
  const byAi = term.citations.length === 0;

  return (
    // The mouse can also go over the explanation without hiding it.
    <span
      role="presentation"
      className="relative inline-block"
      onMouseEnter={() => setShown(true)}
      onMouseLeave={() => setShown(false)}
    >
      <button
        type="button"
        aria-describedby={id}
        onClick={() => setShown(true)}
        onFocus={() => setShown(true)}
        onBlur={() => setShown(false)}
        onKeyDown={(event) => {
          if (event.key === "Escape") setShown(false);
        }}
        className="cursor-help underline decoration-dotted underline-offset-4"
      >
        {children}
      </button>
      {/* Always there for screen readers, even when the tooltip is not. */}
      <span id={id} hidden>
        {byAi && `${t("aiTermLabel")}: `}
        {term.body_md}
      </span>
      {shown && (
        <span
          role="tooltip"
          className="absolute bottom-full left-0 z-10 w-max max-w-64 rounded-md bg-foreground px-3 py-2 text-sm font-normal text-background"
        >
          {byAi && <span className="block font-semibold">{t("aiTermLabel")}</span>}
          {term.body_md}
        </span>
      )}
    </span>
  );
}

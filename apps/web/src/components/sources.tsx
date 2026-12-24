"use client";

import { useTranslations } from "next-intl";

import type { Citation } from "@/lib/generations/generations";
import type { MaterialWithSections } from "@/lib/materials/materials";

import { SectionLink } from "./section-link";

type Props = {
  citations: Citation[];
  sections: MaterialWithSections["sections"];
  label?: string;
};

/** Where something comes from: the quotes, with a link to the section of each one. */
export function Sources({ citations, sections, label }: Props) {
  const t = useTranslations("Study");

  return (
    <ul className="flex flex-col gap-1 text-sm text-neutral-600 dark:text-neutral-400">
      {citations.map(({ section_id: id, quote }, index) => (
        <li key={index} className="break-words">
          {label ?? t("source")}: <SectionLink id={id} sections={sections} /> <q>{quote}</q>
        </li>
      ))}
    </ul>
  );
}

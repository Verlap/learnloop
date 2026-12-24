"use client";

import { useTranslations } from "next-intl";
import { createContext, type MouseEvent, useContext } from "react";

import type { MaterialWithSections } from "@/lib/materials/materials";

type Section = MaterialWithSections["sections"][number];

export type Place = { id: string; quote?: string };

/** Shows a section in the panel of the material, with the quote marked. */
export const ShowSectionContext = createContext<((place: Place) => void) | null>(null);

export function useSectionName() {
  const t = useTranslations("Materials");

  return (section: Section) =>
    section.page === null
      ? t("section", { number: section.position + 1 })
      : t("page", { page: section.page });
}

export function SectionLink({ sections, id, quote }: { sections: Section[] } & Place) {
  const name = useSectionName();
  const show = useContext(ShowSectionContext);
  const section = sections.find((candidate) => candidate.id === id);

  function open(event: MouseEvent) {
    // With a key held, the browser opens the address in another tab.
    if (!show || event.metaKey || event.ctrlKey || event.shiftKey) return;
    event.preventDefault();
    show({ id, quote });
  }

  return section ? (
    <a
      href={`#section-${id}`}
      onClick={open}
      className="inline-flex min-h-8 items-center rounded-lg bg-chip px-2.5 text-sm font-semibold text-link transition-colors hover:bg-mark"
    >
      {name(section)}
    </a>
  ) : null;
}

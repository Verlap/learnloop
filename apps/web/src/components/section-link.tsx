"use client";

import { useTranslations } from "next-intl";

import type { MaterialWithSections } from "@/lib/materials/materials";

type Section = MaterialWithSections["sections"][number];

export function useSectionName() {
  const t = useTranslations("Materials");

  return (section: Section) =>
    section.page === null
      ? t("section", { number: section.position + 1 })
      : t("page", { page: section.page });
}

export function SectionLink({ sections, id }: { sections: Section[]; id: string }) {
  const name = useSectionName();
  const section = sections.find((candidate) => candidate.id === id);

  return section ? (
    <a href={`#section-${id}`} className="underline">
      {name(section)}
    </a>
  ) : null;
}

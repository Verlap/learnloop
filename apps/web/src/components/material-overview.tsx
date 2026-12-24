"use client";

import { useTranslations } from "next-intl";

import type { MaterialWithSections } from "@/lib/materials/materials";

import { SectionLink } from "./section-link";
import { Sources } from "./sources";

/** What the material is about, its topics and the parts that are in none of them. */
export function MaterialOverview({ material }: { material: MaterialWithSections }) {
  const t = useTranslations("Study");
  const { main_idea: mainIdea, topics, sections, uncovered_section_ids: uncovered } = material;
  if (!mainIdea) return null;

  return (
    <section aria-labelledby="main-idea" className="flex flex-col gap-3">
      <h2 id="main-idea" className="text-xl font-semibold">
        {t("mainIdea")}
      </h2>
      <p>{mainIdea.text}</p>
      <Sources citations={mainIdea.citations} sections={sections} />
      <h3 className="font-semibold">{t("topics")}</h3>
      <ol className="flex list-decimal flex-col gap-1 pl-6">
        {topics.map((topic) => (
          <li key={topic.id}>
            <span>{topic.title}</span>
            <span className="ml-2 inline-flex flex-wrap gap-x-2 text-sm">
              {topic.section_ids.map((id) => (
                <SectionLink key={id} id={id} sections={sections} />
              ))}
            </span>
            {topic.points.length > 0 && (
              <ul className="list-disc pl-5 text-sm">
                {topic.points.map((point, index) => (
                  <li key={index}>{point}</li>
                ))}
              </ul>
            )}
          </li>
        ))}
      </ol>
      {uncovered.length > 0 && (
        <div className="rounded-md border border-amber-700 px-3 py-2 text-sm dark:border-amber-400">
          <p>{t("uncovered")}</p>
          <p className="flex flex-wrap gap-x-3">
            {uncovered.map((id) => (
              <SectionLink key={id} id={id} sections={sections} />
            ))}
          </p>
        </div>
      )}
    </section>
  );
}

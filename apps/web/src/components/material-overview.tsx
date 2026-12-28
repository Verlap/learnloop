"use client";

import { useTranslations } from "next-intl";

import type { MaterialWithSections } from "@/lib/materials/materials";

import { SectionLink } from "./section-link";
import { Sources } from "./sources";
import { NOTE } from "./styles";

/** What the material is about, its topics and the parts that are in none of them. */
export function MaterialOverview({ material }: { material: MaterialWithSections }) {
  const t = useTranslations("Study");
  const { main_idea: mainIdea, topics, sections, uncovered_section_ids: uncovered } = material;
  if (!mainIdea) return null;

  return (
    <section aria-labelledby="main-idea" className="flex flex-col gap-3">
      <h2 id="main-idea" className="text-xl">
        {t("mainIdea")}
      </h2>
      <p className="text-lg">{mainIdea.text}</p>
      <Sources citations={mainIdea.citations} sections={sections} />
      <h3 className="mt-3 text-xl">{t("topics")}</h3>
      <ol className="flex flex-col">
        {topics.map((topic) => (
          <li key={topic.id} className="border-t border-divider py-2.5">
            <span className="mr-2 font-medium">{topic.title}</span>
            <span className="inline-flex flex-wrap gap-1.5">
              {topic.section_ids.map((id) => (
                <SectionLink key={id} id={id} sections={sections} />
              ))}
            </span>
            {topic.points.length > 0 && (
              <ul className="mt-1 list-disc pl-5 text-[0.9375rem] text-muted">
                {topic.points.map((point, index) => (
                  <li key={index}>{point}</li>
                ))}
              </ul>
            )}
          </li>
        ))}
      </ol>
      {uncovered.length > 0 && (
        <div className={`flex flex-col gap-2 ${NOTE}`}>
          <p>{t("uncovered")}</p>
          <p className="flex flex-wrap gap-1.5">
            {uncovered.map((id) => (
              <SectionLink key={id} id={id} sections={sections} />
            ))}
          </p>
        </div>
      )}
    </section>
  );
}

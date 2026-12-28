"use client";

import { useFormatter, useTranslations } from "next-intl";

import type { Material } from "@/lib/materials/materials";

import { MUTED } from "./styles";

export function MaterialSummary({ material }: { material: Material }) {
  const t = useTranslations("Materials");
  const format = useFormatter();
  // Only rendered in the browser, so dates can use the person's own time zone.
  const { timeZone } = Intl.DateTimeFormat().resolvedOptions();

  return (
    <p className={MUTED}>
      {t("summary", {
        source: t(`sources.${material.source}`),
        chars: material.chars,
        date: format.dateTime(new Date(material.created_at), { dateStyle: "medium", timeZone }),
      })}
    </p>
  );
}

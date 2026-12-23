"use client";

import { useTranslations } from "next-intl";

import { useUsage } from "@/lib/usage/usage";

/** How many calls to the AI the person has left. Without that information, nothing is shown. */
export function UsageNote() {
  const t = useTranslations("Study");
  const { data } = useUsage();
  if (!data) return null;

  return (
    <p className="text-sm text-neutral-600 dark:text-neutral-400">
      {t("usage", { remaining: data.remaining, limit: data.limit })}
    </p>
  );
}

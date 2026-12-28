"use client";

import { useTranslations } from "next-intl";

import { SOFT_BUTTON } from "./styles";

export function LoadError({ onRetry }: { onRetry: () => void }) {
  const t = useTranslations("Materials");

  return (
    <div role="alert" className="flex flex-col items-start gap-2">
      <p>{t("loadError")}</p>
      <button type="button" onClick={onRetry} className={SOFT_BUTTON}>
        {t("retry")}
      </button>
    </div>
  );
}

"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";

import { useUsage } from "@/lib/usage/usage";

import { MUTED } from "./styles";

const TICK_MS = 30_000;

/** How much of the AI the person has used, as a percentage. Without that information, nothing. */
export function UsageBar() {
  const t = useTranslations("Study");
  const { data, refetch } = useUsage();
  if (!data) return null;

  const percent = Math.round((100 * (data.limit - data.remaining)) / data.limit);

  return (
    <div className="flex flex-col gap-2 px-1">
      <div className="flex justify-between text-sm font-semibold">
        <span id="usage-label">{t("usage")}</span>
        <span>{t("percent", { percent })}</span>
      </div>
      <div
        role="progressbar"
        aria-labelledby="usage-label"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={percent}
        className="h-2.5 overflow-hidden rounded-full bg-track"
      >
        <div
          className="h-full rounded-full bg-accent transition-[width] duration-500"
          style={{ width: `${percent}%` }}
        />
      </div>
      {data.resets_at && <Reset at={data.resets_at} onReset={refetch} />}
    </div>
  );
}

function Reset({ at, onReset }: { at: string; onReset: () => void }) {
  const t = useTranslations("Study");
  const [now, setNow] = useState(() => Date.now());
  const end = Date.parse(at);

  useEffect(() => {
    const timer = setInterval(() => {
      setNow(Date.now());
      // It is the API that says that it has reset: the clock of the person may be wrong.
      if (Date.now() >= end) onReset();
    }, TICK_MS);
    return () => clearInterval(timer);
  }, [end, onReset]);

  const total = Math.max(1, Math.ceil((end - now) / 60_000));
  const [hours, minutes] = [Math.floor(total / 60), total % 60];

  return (
    <p className={MUTED}>
      {hours > 0 ? t("resetsHours", { hours, minutes }) : t("resetsMinutes", { minutes })}
    </p>
  );
}

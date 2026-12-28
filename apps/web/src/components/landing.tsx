import { useTranslations } from "next-intl";
import type { ReactNode } from "react";

/** The pages without a session: their content beside the picture of what the product does. */
export function Landing({ children }: { children: ReactNode }) {
  return (
    <div className="grid flex-1 md:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)]">
      <main className="flex min-w-0 flex-col justify-center gap-6 px-5 py-8 md:px-[clamp(1.5rem,6vw,5.5rem)] md:py-10">
        {children}
      </main>
      <div className="order-first flex items-center justify-center bg-accent p-3 md:order-none md:p-10">
        <Art />
      </div>
    </div>
  );
}

function Art() {
  const t = useTranslations("Home");
  const line = (y: number, width: number) => (
    <rect key={y} y={y} width={width} height="9" rx="4.5" fill="var(--color-track)" />
  );

  return (
    <svg
      viewBox="0 0 560 520"
      role="img"
      aria-label={t("art")}
      className="h-auto w-full max-w-[13rem] md:max-w-[37rem]"
    >
      <circle cx="300" cy="262" r="236" fill="#c9674a" />
      <g transform="translate(62 62) rotate(-5 140 180)">
        <rect width="276" height="368" rx="16" fill="var(--color-card)" />
        <g transform="translate(38 46)">
          {[line(0, 190), line(26, 170), line(52, 196)]}
          <rect x="-10" y="76" width="216" height="52" rx="8" fill="var(--color-mark)" />
          <rect y="84" width="194" height="9" rx="4.5" fill="var(--color-link)" />
          <rect y="110" width="140" height="9" rx="4.5" fill="var(--color-link)" />
          {[line(160, 190), line(186, 170), line(212, 196), line(238, 120), line(264, 184)]}
        </g>
      </g>
      <path
        d="M286 190C372 176 398 214 398 262"
        fill="none"
        stroke="var(--color-on-accent)"
        strokeWidth="5"
        strokeLinecap="round"
      />
      <g transform="translate(262 266) rotate(3 130 90)">
        <rect width="272" height="180" rx="18" fill="var(--color-card)" />
        <text x="26" y="48" fontSize="17" fontWeight="600" className="fill-foreground font-serif">
          {t("artTitle")}
        </text>
        <g transform="translate(26 72)">{[line(0, 210), line(24, 180)]}</g>
        <rect x="26" y="126" width="88" height="32" rx="8" fill="var(--color-chip)" />
        <text x="39" y="147" fontSize="14" fontWeight="600" className="fill-link">
          {t("artPage")}
        </text>
      </g>
    </svg>
  );
}

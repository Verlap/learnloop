"use client";

import { useTranslations } from "next-intl";
import { useCallback, useState } from "react";

import { Link } from "@/i18n/navigation";
import { ApiError } from "@/lib/api/client";
import { useMaterial } from "@/lib/materials/materials";

import { LoadError } from "./load-error";
import { MaterialOverview } from "./material-overview";
import { MaterialPanel, type Shown } from "./material-panel";
import { PanelButton, usePanels } from "./panels";
import { type Place, ShowSectionContext } from "./section-link";
import { TopBar } from "./shell";
import { LINK } from "./styles";
import { SummaryPanel } from "./summary-panel";

const PAGE = "mx-auto flex w-full max-w-[44rem] flex-col gap-8 px-4 py-6 sm:px-8 sm:py-9";

/** A study: what was generated in the middle and its material on the right. */
export function MaterialDetail({ id }: { id: string }) {
  const t = useTranslations("Materials");
  const shell = useTranslations("Shell");
  const { data: material, error, refetch } = useMaterial(id);
  const { open, show: showPanel, collapsed } = usePanels();
  const [shown, setShown] = useState<Shown>();

  const showSection = useCallback(
    (place: Place) => {
      setShown((previous) => ({ ...place, time: (previous?.time ?? 0) + 1 }));
      showPanel("material");
    },
    [showPanel],
  );

  if (!material) {
    // 422: the address does not even have the form of an id.
    const missing = error instanceof ApiError && [404, 422].includes(error.status);
    return (
      <>
        <TopBar title="LearnLoop" wideFrom="md" />
        <main className={PAGE}>
          {!error && <p role="status">{t("loading")}</p>}
          {missing && (
            <>
              <p>{t("notFound")}</p>
              <Link href="/materials" className={`self-start ${LINK}`}>
                {t("back")}
              </Link>
            </>
          )}
          {error && !missing && <LoadError onRetry={refetch} />}
        </main>
      </>
    );
  }

  return (
    <ShowSectionContext value={showSection}>
      <div className={`grid min-h-0 flex-1 grid-rows-[minmax(0,1fr)] ${collapsed ? "xl:grid-cols-[minmax(0,1fr)_3.5rem]" : "xl:grid-cols-[minmax(0,1fr)_clamp(28rem,42%,42rem)]"}`}>
        <div inert={open === "material"} className="flex min-w-0 flex-col">
          <TopBar title={material.title} wideFrom="xl">
            <PanelButton name="material" label={shell("openMaterial")} />
          </TopBar>
          <main className="min-h-0 flex-1 overflow-y-auto motion-safe:scroll-smooth">
            <div className={PAGE}>
              <h1 className="text-3xl break-words sm:text-4xl">{material.title}</h1>
              <MaterialOverview material={material} />
              <SummaryPanel material={material} />
            </div>
          </main>
        </div>
        <MaterialPanel material={material} shown={shown} />
      </div>
    </ShowSectionContext>
  );
}

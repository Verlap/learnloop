"use client";

import { useRouter } from "next/navigation";
import { useLocale, useTranslations } from "next-intl";
import { useEffect, useRef, useState } from "react";

import { getPathname } from "@/i18n/navigation";
import { findQuote } from "@/lib/materials/find-quote";
import { joinLines } from "@/lib/materials/join-lines";
import { type MaterialWithSections, useDeleteMaterial } from "@/lib/materials/materials";

import { MaterialSummary } from "./material-summary";
import { Icon } from "./icon";
import { Panel, usePanels } from "./panels";
import { type Place, useSectionName } from "./section-link";
import { DANGER_BUTTON, ICON_BUTTON, LINK, NOTE, SOFT_BUTTON } from "./styles";

/** `time` changes with each click, so that the same link works again. */
export type Shown = Place & { time: number };

/** The text of the material, where the links of what was generated lead. */
export function MaterialPanel({ material, shown }: { material: MaterialWithSections; shown?: Shown }) {
  const t = useTranslations("Materials");
  const shell = useTranslations("Shell");
  const sectionName = useSectionName();
  const { collapsed } = usePanels();
  const shownRef = useRef<HTMLElement>(null);

  useEffect(() => {
    const section = shownRef.current;
    if (!shown || !section) return;
    section.focus({ preventScroll: true });
    (section.querySelector("mark") ?? section).scrollIntoView?.({ block: "center" });
  }, [shown]);

  return (
    <Panel
      name="material"
      label={shell("material")}
      closeLabel={shell("closeMaterial")}
      toggle={<CollapseButton />}
    >
      <div
        id="material-text"
        data-collapsed={collapsed}
        className="data-[collapsed=true]:xl:hidden"
      >
        <div className="flex flex-col gap-3 border-b border-divider px-5 pt-5 pb-4">
          <div className="pr-12">
            <h2 className="text-xl">{shell("material")}</h2>
            <MaterialSummary material={material} />
          </div>
          {material.truncated && <p className={NOTE}>{t("truncated")}</p>}
          <DeleteMaterial id={material.id} />
        </div>
        <div className="flex flex-col gap-7 px-5 py-5">
          {material.sections.map((section) => (
            <section
              key={section.id}
              ref={section.id === shown?.id ? shownRef : undefined}
              id={`section-${section.id}`}
              aria-labelledby={`heading-${section.id}`}
              tabIndex={-1}
              className="flex flex-col gap-2 rounded-lg"
            >
              <h2 id={`heading-${section.id}`} className="font-sans text-sm text-muted">
                {sectionName(section)}
              </h2>
              <p className="text-[0.9375rem] leading-relaxed break-words whitespace-pre-wrap">
                <MarkedText
                  // Only a PDF has pages, and only its lines are cut at a margin.
                  text={section.page === null ? section.text : joinLines(section.text)}
                  quote={section.id === shown?.id ? shown.quote : undefined}
                />
              </p>
            </section>
          ))}
        </div>
      </div>
    </Panel>
  );
}

/** The same button in both states, so that the focus stays on it. */
function CollapseButton() {
  const t = useTranslations("Shell");
  const { collapsed, toggle } = usePanels();
  const label = collapsed ? t("expandMaterial") : t("collapseMaterial");

  return (
    <div className="absolute top-3 right-1.5 z-10 hidden flex-col items-center gap-2 bg-inherit xl:flex">
      <button
        type="button"
        aria-label={label}
        title={label}
        aria-controls="material-text"
        onClick={toggle}
        className={ICON_BUTTON}
      >
        <Icon name={collapsed ? "expand" : "collapse"} />
      </button>
      {collapsed && (
        <span aria-hidden="true" className="text-sm font-semibold text-muted [writing-mode:vertical-rl]">
          {t("material")}
        </span>
      )}
    </div>
  );
}

function MarkedText({ text, quote }: { text: string; quote?: string }) {
  const place = quote ? findQuote(text, quote) : null;
  if (!place) return text;

  const [start, end] = place;
  return (
    <>
      {text.slice(0, start)}
      <mark className="rounded-sm bg-mark text-foreground">{text.slice(start, end)}</mark>
      {text.slice(end)}
    </>
  );
}

function DeleteMaterial({ id }: { id: string }) {
  const t = useTranslations("Materials");
  const locale = useLocale();
  const router = useRouter();
  const [confirming, setConfirming] = useState(false);
  const cancelRef = useRef<HTMLButtonElement>(null);
  const remove = useDeleteMaterial(id, () =>
    router.replace(getPathname({ href: "/materials", locale })),
  );

  // Keep the keyboard here, on the safe option.
  useEffect(() => {
    if (confirming) cancelRef.current?.focus();
  }, [confirming]);

  if (!confirming) {
    return (
      <button
        type="button"
        onClick={() => setConfirming(true)}
        className={`min-h-11 self-start text-sm ${LINK}`}
      >
        {t("delete")}
      </button>
    );
  }

  return (
    <div
      role="group"
      aria-labelledby="delete-question"
      className="flex flex-col gap-3 rounded-2xl bg-card p-4"
    >
      <p id="delete-question">{t("deleteConfirm")}</p>
      <div className="flex flex-wrap gap-3">
        <button
          type="button"
          disabled={remove.isPending}
          onClick={() => remove.mutate()}
          className={DANGER_BUTTON}
        >
          {remove.isPending ? t("deleting") : t("deleteYes")}
        </button>
        <button
          type="button"
          ref={cancelRef}
          disabled={remove.isPending}
          onClick={() => setConfirming(false)}
          className={SOFT_BUTTON}
        >
          {t("deleteNo")}
        </button>
      </div>
      {remove.isError && <p role="alert">{t("errors.unexpected")}</p>}
    </div>
  );
}

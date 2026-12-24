"use client";

import { useTranslations } from "next-intl";
import type { ReactNode } from "react";

import { Link } from "@/i18n/navigation";

import { Icon } from "./icon";
import { LogoutButton } from "./logout-button";
import { MaterialList } from "./material-list";
import { Panel, PanelButton, PanelsProvider, usePanels } from "./panels";
import { LINK_BUTTON } from "./styles";
import { UsageBar } from "./usage-bar";

/** The studies on the left and the page beside them. */
export function Shell({ children }: { children: ReactNode }) {
  return (
    <PanelsProvider>
      <div className="grid h-dvh grid-rows-[minmax(0,1fr)] md:grid-cols-[16.5rem_minmax(0,1fr)]">
        <Studies />
        <Content>{children}</Content>
      </div>
    </PanelsProvider>
  );
}

function Studies() {
  const t = useTranslations("Shell");
  const { close } = usePanels();

  return (
    <Panel name="studies" label={t("studies")} closeLabel={t("closeStudies")}>
      <div className="flex flex-1 flex-col gap-5 px-4 py-5">
        <p className="flex min-h-11 items-center px-1 font-serif text-[1.375rem] font-semibold text-link">
          LearnLoop
        </p>
        <Link href="/materials" onClick={close} className={LINK_BUTTON}>
          <Icon name="plus" />
          {t("newStudy")}
        </Link>
        <MaterialList />
        <div className="mt-auto flex flex-col gap-3">
          <UsageBar />
          <LogoutButton />
        </div>
      </div>
    </Panel>
  );
}

function Content({ children }: { children: ReactNode }) {
  const { open } = usePanels();

  // The panel of the material is inside, so there each part says if it can be used.
  return (
    <div inert={open === "studies"} className="flex min-w-0 flex-col">
      {children}
    </div>
  );
}

type TopBarProps = { title: string; wideFrom: "md" | "xl"; children?: ReactNode };

/** Opens the panels where they do not fit beside the page. */
export function TopBar({ title, wideFrom, children }: TopBarProps) {
  const t = useTranslations("Shell");

  return (
    <header
      className={`flex flex-none items-center gap-2 border-b border-divider px-3 py-1.5 ${wideFrom === "md" ? "md:hidden" : "xl:hidden"}`}
    >
      <PanelButton name="studies" label={t("openStudies")} />
      <p className="min-w-0 flex-1 truncate text-center font-semibold">{title}</p>
      {children ?? <span className="size-11" />}
    </header>
  );
}

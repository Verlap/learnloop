import { useTranslations } from "next-intl";

import { MaterialForm } from "@/components/material-form";
import { TopBar } from "@/components/shell";

/** The first step of a study: its material. The second one, what to generate, is in its page. */
export default function MaterialsPage() {
  const t = useTranslations("Materials");
  const shell = useTranslations("Shell");

  return (
    <>
      <TopBar title={shell("newStudy")} wideFrom="md" />
      <main className="min-h-0 flex-1 overflow-y-auto">
        <div className="mx-auto flex w-full max-w-[44rem] flex-col gap-6 px-4 py-6 sm:px-8 sm:py-9">
          <p className="text-sm font-semibold text-muted">{t("step")}</p>
          <div className="flex flex-col gap-2">
            <h1 className="text-3xl sm:text-4xl">{t("title")}</h1>
            <p className="text-lg">{t("intro")}</p>
          </div>
          <MaterialForm />
        </div>
      </main>
    </>
  );
}

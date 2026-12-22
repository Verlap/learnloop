import { useTranslations } from "next-intl";

import { Greeting } from "@/components/greeting";
import { MaterialForm } from "@/components/material-form";
import { MaterialList } from "@/components/material-list";

export default function MaterialsPage() {
  const t = useTranslations("Materials");

  return (
    <main className="mx-auto flex w-full max-w-2xl flex-1 flex-col gap-4 px-6 py-8">
      <h1 className="text-3xl font-bold tracking-tight">{t("title")}</h1>
      <Greeting />
      <MaterialForm />
      <section aria-labelledby="saved-materials" className="mt-4 flex flex-col gap-4">
        <h2 id="saved-materials" className="text-xl font-semibold">
          {t("listTitle")}
        </h2>
        <MaterialList />
      </section>
    </main>
  );
}

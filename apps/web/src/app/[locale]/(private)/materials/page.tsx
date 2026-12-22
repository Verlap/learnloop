import { useTranslations } from "next-intl";

import { Greeting } from "@/components/greeting";

export default function MaterialsPage() {
  const t = useTranslations("Materials");

  return (
    <main className="mx-auto flex w-full max-w-2xl flex-1 flex-col gap-4 px-6 py-8">
      <h1 className="text-3xl font-bold tracking-tight">{t("title")}</h1>
      <Greeting />
      <p>{t("empty")}</p>
    </main>
  );
}

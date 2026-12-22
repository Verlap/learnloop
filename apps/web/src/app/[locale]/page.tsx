import { useTranslations } from "next-intl";

import { Link } from "@/i18n/navigation";

export default function HomePage() {
  const t = useTranslations("Home");

  return (
    <main className="mx-auto flex w-full max-w-2xl flex-1 flex-col justify-center gap-4 px-6 py-16">
      <h1 className="text-4xl font-bold tracking-tight">{t("title")}</h1>
      <p className="text-lg">{t("tagline")}</p>
      <div className="flex items-center gap-4">
        <Link
          href="/register"
          className="rounded-md bg-foreground px-4 py-2 font-medium text-background"
        >
          {t("register")}
        </Link>
        <Link href="/login" className="underline">
          {t("login")}
        </Link>
      </div>
    </main>
  );
}

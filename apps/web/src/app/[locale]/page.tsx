import { useTranslations } from "next-intl";

import { Landing } from "@/components/landing";
import { LINK_BUTTON, SOFT_BUTTON } from "@/components/styles";
import { Link } from "@/i18n/navigation";

export default function HomePage() {
  const t = useTranslations("Home");

  return (
    <Landing>
      <h1 className="text-4xl text-link sm:text-5xl">{t("title")}</h1>
      <p className="max-w-[46ch] text-xl">{t("tagline")}</p>
      <div className="flex flex-wrap gap-3">
        <Link href="/register" className={LINK_BUTTON}>
          {t("register")}
        </Link>
        <Link href="/login" className={SOFT_BUTTON}>
          {t("login")}
        </Link>
      </div>
    </Landing>
  );
}

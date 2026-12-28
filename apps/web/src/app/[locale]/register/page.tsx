import { useTranslations } from "next-intl";
import { Suspense } from "react";

import { Landing } from "@/components/landing";
import { RegisterForm } from "@/components/register-form";
import { Link } from "@/i18n/navigation";

export default function RegisterPage() {
  const t = useTranslations("Auth");

  return (
    <Landing>
      <Link href="/" className="self-start font-serif text-[1.375rem] font-semibold text-link">
        LearnLoop
      </Link>
      <h1 className="text-3xl sm:text-4xl">{t("registerTitle")}</h1>
      {/* The form reads the destination from the URL, which is unknown while prerendering. */}
      <Suspense>
        <RegisterForm />
      </Suspense>
    </Landing>
  );
}

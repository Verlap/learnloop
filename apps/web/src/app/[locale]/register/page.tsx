import { useTranslations } from "next-intl";
import { Suspense } from "react";

import { RegisterForm } from "@/components/register-form";

export default function RegisterPage() {
  const t = useTranslations("Auth");

  return (
    <main className="mx-auto flex w-full max-w-md flex-1 flex-col justify-center gap-6 px-6 py-16">
      <h1 className="text-3xl font-bold tracking-tight">{t("registerTitle")}</h1>
      {/* The form reads the destination from the URL, which is unknown while prerendering. */}
      <Suspense>
        <RegisterForm />
      </Suspense>
    </main>
  );
}

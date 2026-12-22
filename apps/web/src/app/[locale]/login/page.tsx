import { useTranslations } from "next-intl";
import { Suspense } from "react";

import { LoginForm } from "@/components/login-form";

export default function LoginPage() {
  const t = useTranslations("Auth");

  return (
    <main className="mx-auto flex w-full max-w-md flex-1 flex-col justify-center gap-6 px-6 py-16">
      <h1 className="text-3xl font-bold tracking-tight">{t("loginTitle")}</h1>
      {/* The form reads the destination from the URL, which is unknown while prerendering. */}
      <Suspense>
        <LoginForm />
      </Suspense>
    </main>
  );
}

"use client";

import { useTranslations } from "next-intl";

import { useSession } from "@/lib/auth/session";

export function Greeting() {
  const t = useTranslations("Materials");
  const { data: user } = useSession();

  return user ? <p className="text-lg">{t("greeting", { name: user.name })}</p> : null;
}

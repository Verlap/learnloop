"use client";

import { useRouter } from "next/navigation";
import { useLocale, useTranslations } from "next-intl";
import { type ReactNode, useEffect } from "react";

import { getPathname } from "@/i18n/navigation";
import { ApiError } from "@/lib/api/client";
import { useSession } from "@/lib/auth/session";

import { SOFT_BUTTON } from "./styles";

/**
 * Shows private pages only with a session. It is a convenience for people, not the protection of
 * the data: every private endpoint of the API checks the session itself.
 */
export function RequireSession({ children }: { children: ReactNode }) {
  const t = useTranslations("Session");
  const locale = useLocale();
  const router = useRouter();
  const session = useSession();
  const signedOut = session.error instanceof ApiError && session.error.status === 401;

  useEffect(() => {
    if (!signedOut) return;
    const next = window.location.pathname + window.location.search;
    router.replace(getPathname({ href: { pathname: "/login", query: { next } }, locale }));
  }, [signedOut, router, locale]);

  if (session.data && !signedOut) return children;

  if (session.isError && !signedOut) {
    return (
      <div role="alert" className="flex flex-col items-start gap-3 p-6">
        <p>{t("error")}</p>
        <button type="button" onClick={() => session.refetch()} className={SOFT_BUTTON}>
          {t("retry")}
        </button>
      </div>
    );
  }

  return (
    <p role="status" className="p-6">
      {t("loading")}
    </p>
  );
}

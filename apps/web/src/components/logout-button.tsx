"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useLocale, useTranslations } from "next-intl";

import { getPathname } from "@/i18n/navigation";
import { api } from "@/lib/api/client";

export function LogoutButton() {
  const t = useTranslations("Auth");
  const locale = useLocale();
  const router = useRouter();
  const queryClient = useQueryClient();

  const logout = useMutation({
    mutationFn: () => api.post<void>("/auth/logout"),
    onSuccess: () => {
      queryClient.clear(); // nothing of this person stays for the next one
      router.replace(getPathname({ href: "/login", locale }));
    },
  });

  return (
    <div className="flex items-center gap-3">
      {logout.isError && <p role="alert">{t("errors.unexpected")}</p>}
      <button
        type="button"
        disabled={logout.isPending}
        onClick={() => logout.mutate()}
        className="underline"
      >
        {t("logout")}
      </button>
    </div>
  );
}

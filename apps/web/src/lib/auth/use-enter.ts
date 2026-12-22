import { useQueryClient } from "@tanstack/react-query";
import { useRouter, useSearchParams } from "next/navigation";
import { useLocale } from "next-intl";

import { getPathname } from "@/i18n/navigation";

import { safeDestination } from "./destination";
import { SESSION_KEY, type User } from "./session";

/** What the register and login forms share: the destination, and going there once signed in. */
export function useEnter() {
  const queryClient = useQueryClient();
  const router = useRouter();
  const locale = useLocale();
  const next = useSearchParams().get("next");

  return {
    /** Query for the link to the other form, so that it keeps the destination. */
    query: next ? { next } : undefined,
    enter(user: User) {
      queryClient.setQueryData(SESSION_KEY, user);
      router.replace(safeDestination(next, getPathname({ href: "/materials", locale })));
    },
  };
}

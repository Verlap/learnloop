import type { ReactNode } from "react";

import { LogoutButton } from "@/components/logout-button";
import { RequireSession } from "@/components/require-session";
import { UsageNote } from "@/components/usage-note";

export default function PrivateLayout({ children }: { children: ReactNode }) {
  return (
    <RequireSession>
      <header className="flex flex-wrap items-center justify-end gap-x-6 gap-y-2 px-6 py-4">
        <UsageNote />
        <LogoutButton />
      </header>
      {children}
    </RequireSession>
  );
}

import type { ReactNode } from "react";

import { LogoutButton } from "@/components/logout-button";
import { RequireSession } from "@/components/require-session";

export default function PrivateLayout({ children }: { children: ReactNode }) {
  return (
    <RequireSession>
      <header className="flex justify-end px-6 py-4">
        <LogoutButton />
      </header>
      {children}
    </RequireSession>
  );
}

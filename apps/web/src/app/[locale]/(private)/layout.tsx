import type { ReactNode } from "react";

import { RequireSession } from "@/components/require-session";
import { Shell } from "@/components/shell";

export default function PrivateLayout({ children }: { children: ReactNode }) {
  return (
    <RequireSession>
      <Shell>{children}</Shell>
    </RequireSession>
  );
}

"use client";

import type { ReactNode } from "react";

export function AiContent({ children }: { label: string; notice: string; children: ReactNode }) {
  return <div>{children}</div>;
}

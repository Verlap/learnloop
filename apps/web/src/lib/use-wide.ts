import { useSyncExternalStore } from "react";

/** From these widths the side panels fit beside the page. The same as md and xl in Tailwind. */
export const WIDE = { studies: "(min-width: 48rem)", material: "(min-width: 80rem)" };

export function useWide(query: string): boolean {
  return useSyncExternalStore(
    (onChange) => {
      const media = window.matchMedia?.(query);
      media?.addEventListener("change", onChange);
      return () => media?.removeEventListener("change", onChange);
    },
    () => window.matchMedia?.(query).matches ?? true,
    () => true,
  );
}

/** Classes that several components share. */
const CONTROL =
  "inline-flex min-h-11 items-center justify-center gap-2 rounded-xl px-5 py-2 text-center transition-colors disabled:cursor-not-allowed disabled:opacity-60";

export const BUTTON = `${CONTROL} bg-accent font-semibold text-on-accent enabled:hover:bg-link`;
export const LINK_BUTTON = `${CONTROL} bg-accent font-semibold text-on-accent hover:bg-link`;
export const SOFT_BUTTON = `${CONTROL} border border-line bg-card font-medium enabled:hover:bg-chip`;
export const DANGER_BUTTON = `${CONTROL} bg-danger font-semibold text-on-accent`;
export const ICON_BUTTON =
  "inline-flex size-11 flex-none items-center justify-center rounded-xl transition-colors hover:bg-chip";
export const LINK = "font-medium text-link underline underline-offset-4";
export const FIELD =
  "min-h-12 w-full rounded-xl border border-line bg-card px-3.5 py-2 aria-invalid:border-2 aria-invalid:border-danger";
export const RADIO = "size-5 flex-none accent-accent";
export const ERROR = "text-sm font-medium text-danger";
export const MUTED = "text-sm text-muted";
export const NOTE = "rounded-xl bg-note px-4 py-3 text-[0.9375rem]";

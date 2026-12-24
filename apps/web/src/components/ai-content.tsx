"use client";

import { type ReactNode, useId, useState } from "react";

type Props = { label: string; notice: string; children: ReactNode };

/**
 * Something written by the AI that is not in the material.
 *
 * The label is always visible, for touch screens. The notice appears with the mouse or the focus,
 * and screen readers announce both before the content.
 */
export function AiContent({ label, notice, children }: Props) {
  const id = useId();
  const [shown, setShown] = useState(false);

  return (
    // The events only show the notice: there is nothing here to activate.
    // eslint-disable-next-line jsx-a11y/no-noninteractive-element-interactions
    <div
      role="group"
      aria-labelledby={`${id}-label`}
      aria-describedby={`${id}-notice`}
      // The focus is what lets the keyboard reach the notice.
      // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex
      tabIndex={0}
      onMouseEnter={() => setShown(true)}
      onMouseLeave={() => setShown(false)}
      onFocus={() => setShown(true)}
      onBlur={() => setShown(false)}
      onKeyDown={(event) => {
        if (event.key === "Escape") setShown(false);
      }}
      className="relative flex flex-col gap-2 rounded-md border-2 border-dashed border-violet-700 p-4 dark:border-violet-400"
    >
      <p id={`${id}-label`} className="text-sm font-semibold text-violet-800 dark:text-violet-300">
        {label}
      </p>
      {/* Always there for screen readers, even when the tooltip is not. */}
      <span id={`${id}-notice`} hidden>
        {notice}
      </span>
      {shown && (
        <p
          role="tooltip"
          className="absolute bottom-full left-0 z-10 max-w-full rounded-md bg-foreground px-3 py-2 text-sm text-background"
        >
          {notice}
        </p>
      )}
      {children}
    </div>
  );
}

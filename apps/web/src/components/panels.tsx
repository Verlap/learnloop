"use client";

import {
  createContext,
  type ReactNode,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";

import { useWide, WIDE } from "@/lib/use-wide";

import { Icon } from "./icon";
import { ICON_BUTTON } from "./styles";

type PanelName = "studies" | "material";
type Panels = {
  /** The one over the page. On a wide screen they are beside it and none is open. */
  open: PanelName | null;
  show: (name: PanelName) => void;
  close: () => void;
};

const PanelsContext = createContext<Panels>({ open: null, show: () => {}, close: () => {} });

export const usePanels = () => useContext(PanelsContext);

export function PanelsProvider({ children }: { children: ReactNode }) {
  const [asked, setAsked] = useState<PanelName | null>(null);
  const wide = { studies: useWide(WIDE.studies), material: useWide(WIDE.material) };
  const open = asked && !wide[asked] ? asked : null;
  const opener = useRef<Element>(null);

  const show = useCallback((name: PanelName) => {
    opener.current = document.activeElement;
    setAsked(name);
  }, []);
  const close = useCallback(() => setAsked(null), []);

  // Back to where the person was, once it can have the focus again.
  useEffect(() => {
    if (open) return;
    if (opener.current instanceof HTMLElement) opener.current.focus();
    opener.current = null;
  }, [open]);

  const value = useMemo(() => ({ open, show, close }), [open, show, close]);
  return <PanelsContext value={value}>{children}</PanelsContext>;
}

export function PanelButton({ name, label }: { name: PanelName; label: string }) {
  const { open, show } = usePanels();

  return (
    <button
      type="button"
      aria-label={label}
      aria-expanded={open === name}
      aria-controls={`panel-${name}`}
      onClick={() => show(name)}
      className={`${ICON_BUTTON} ${name === "studies" ? "md:hidden" : "xl:hidden"}`}
    >
      <Icon name={name === "studies" ? "menu" : "book"} />
    </button>
  );
}

const PLACE = {
  studies: {
    base: "left-0 w-[min(20rem,88%)] bg-side md:static md:visible md:w-auto md:translate-x-0",
    hidden: "-translate-x-full",
    close: "md:hidden",
  },
  material: {
    base: "right-0 w-[min(25rem,92%)] bg-panel xl:static xl:visible xl:w-auto xl:translate-x-0",
    hidden: "translate-x-full",
    close: "xl:hidden",
  },
};

// Visible at once when it opens, or it could not have the focus. Only closing waits for the slide.
const OPEN = "visible transition-[translate]";
const CLOSED = "invisible transition-[translate,visibility]";

type Props = { name: PanelName; label: string; closeLabel: string; children: ReactNode };

/** A side of the page. Where it does not fit, it opens over the rest and Escape closes it. */
export function Panel({ name, label, closeLabel, children }: Props) {
  const { open, close } = usePanels();
  const closeRef = useRef<HTMLButtonElement>(null);
  const isOpen = open === name;
  const place = PLACE[name];
  const Tag = name === "studies" ? "nav" : "aside";

  useEffect(() => {
    if (!isOpen) return;
    const panel = closeRef.current?.closest(`#panel-${name}`);
    // Unless a link already took the person to a part of it.
    if (!panel?.contains(document.activeElement)) closeRef.current?.focus();
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") close();
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [isOpen, name, close]);

  return (
    <>
      <Tag
        id={`panel-${name}`}
        aria-label={label}
        // Behind the other panel, when that one is open.
        inert={open !== null && !isOpen}
        className={`fixed inset-y-0 z-30 flex min-w-0 flex-col duration-300 ${place.base} ${isOpen ? OPEN : `${CLOSED} ${place.hidden}`}`}
      >
        <button
          type="button"
          ref={closeRef}
          aria-label={closeLabel}
          onClick={close}
          className={`${ICON_BUTTON} absolute top-3 right-3 z-10 bg-inherit ${place.close}`}
        >
          <Icon name="close" />
        </button>
        {/* Only this moves, so that the button to close is always there. */}
        <div className="flex min-h-0 flex-1 flex-col overflow-y-auto motion-safe:scroll-smooth">
          {children}
        </div>
      </Tag>
      {isOpen && (
        // For the mouse: the keyboard has Escape and the button to close.
        <div role="presentation" onClick={close} className="fixed inset-0 z-20 bg-foreground/45" />
      )}
    </>
  );
}

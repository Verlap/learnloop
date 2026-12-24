import { render } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import type { ReactNode } from "react";
import { vi } from "vitest";

import en from "../messages/en.json";
import es from "../messages/es.json";
import { Providers } from "./components/providers";

export const messages = { es, en };
export type TestLocale = keyof typeof messages;

export const user = {
  id: "7f2f0c0e-6d0a-4a53-9f43-0c9ad9a1c001",
  email: "ana@example.com",
  name: "Ana",
  created_at: "2026-01-15T12:00:00Z",
};

export function renderApp(children: ReactNode, locale: TestLocale = "es") {
  return render(
    <NextIntlClientProvider locale={locale} messages={messages[locale]}>
      <Providers>{children}</Providers>
    </NextIntlClientProvider>,
  );
}

/** Replace fetch with one that gives these responses in order. */
export function mockApi(...responses: { status: number; body?: unknown }[]) {
  const fetchMock = vi.fn<typeof fetch>();
  for (const { status, body } of responses) {
    fetchMock.mockResolvedValueOnce(
      new Response(body === undefined ? null : JSON.stringify(body), {
        status,
        headers: { "Content-Type": "application/json" },
      }),
    );
  }
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

/** The path and JSON body of one call to the API. */
export function apiCall(fetchMock: ReturnType<typeof mockApi>, index = 0) {
  const [url, init] = fetchMock.mock.calls[index];
  return {
    url,
    method: init?.method ?? "GET",
    body: init?.body ? JSON.parse(String(init.body)) : undefined,
  };
}

/** On a narrow screen the side panels do not fit and open over the page. */
export const narrowScreen = () => stubScreen(false);
export const wideScreen = () => stubScreen(true);

function stubScreen(matches: boolean) {
  vi.stubGlobal("matchMedia", (media: string) => ({
    media,
    matches,
    addEventListener: () => {},
    removeEventListener: () => {},
  }));
}

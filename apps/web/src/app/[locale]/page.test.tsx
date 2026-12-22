import { render, screen } from "@testing-library/react";
import axe from "axe-core";
import { NextIntlClientProvider } from "next-intl";
import { describe, expect, it } from "vitest";

import en from "../../../messages/en.json";
import es from "../../../messages/es.json";
import HomePage from "./page";

const cases = [
  { locale: "es", messages: es },
  { locale: "en", messages: en },
] as const;

function renderHome(locale: string, messages: Record<string, unknown>) {
  return render(
    <NextIntlClientProvider locale={locale} messages={messages}>
      <HomePage />
    </NextIntlClientProvider>,
  );
}

describe.each(cases)("home page ($locale)", ({ locale, messages }) => {
  it("shows the product title as the main heading", () => {
    renderHome(locale, messages);

    expect(screen.getByRole("heading", { level: 1, name: "LearnLoop" })).toBeInTheDocument();
  });

  it("has no axe violations", async () => {
    const { container } = renderHome(locale, messages);

    const results = await axe.run(container);

    expect(results.violations).toEqual([]);
  });
});

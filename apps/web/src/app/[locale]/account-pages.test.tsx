import { screen } from "@testing-library/react";
import axe from "axe-core";
import { describe, expect, it, vi } from "vitest";

import { messages, mockApi, renderApp, user } from "@/test-utils";

import MaterialsPage from "./(private)/materials/page";
import LoginPage from "./login/page";
import RegisterPage from "./register/page";

vi.mock("next/navigation", async (original) => ({
  ...(await original<typeof import("next/navigation")>()),
  useRouter: () => ({ replace: vi.fn() }),
  useSearchParams: () => new URLSearchParams(),
  useParams: () => ({}),
  usePathname: () => "/",
}));

describe.each(["es", "en"] as const)("account pages (%s)", (locale) => {
  const { Auth, Materials } = messages[locale];

  it.each([
    { name: "register", Page: RegisterPage, title: Auth.registerTitle },
    { name: "login", Page: LoginPage, title: Auth.loginTitle },
    { name: "materials", Page: MaterialsPage, title: Materials.title },
  ])("$name has its heading and no axe violations", async ({ Page, title }) => {
    mockApi({ status: 200, body: user });
    const { container } = renderApp(<Page />, locale);

    expect(await screen.findByRole("heading", { level: 1, name: title })).toBeInTheDocument();
    expect((await axe.run(container)).violations).toEqual([]);
  });
});

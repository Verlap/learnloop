import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { apiCall, messages, mockApi, renderApp, user } from "@/test-utils";

import { LoginForm } from "./login-form";

const navigation = vi.hoisted(() => ({ replace: vi.fn(), search: "" }));
vi.mock("next/navigation", async (original) => ({
  ...(await original<typeof import("next/navigation")>()),
  useRouter: () => ({ replace: navigation.replace }),
  useSearchParams: () => new URLSearchParams(navigation.search),
  useParams: () => ({}),
  usePathname: () => "/es/ingresar",
}));

const t = messages.es.Auth;

async function fill({ email = "ana@example.com", password = "a long password" }) {
  if (email) await userEvent.type(screen.getByLabelText(t.email), email);
  if (password) await userEvent.type(screen.getByLabelText(t.password), password);
  await userEvent.click(screen.getByRole("button", { name: t.loginSubmit }));
}

beforeEach(() => {
  navigation.replace.mockReset();
  navigation.search = "";
});

describe("login form", () => {
  it.each([
    { case: "missing email", values: { email: "" }, label: t.email, error: t.errors.emailInvalid },
    {
      case: "missing password",
      values: { password: "" },
      label: t.password,
      error: t.errors.passwordRequired,
    },
  ])("ties the error of a $case to its field", async ({ values, label, error }) => {
    const api = mockApi();
    renderApp(<LoginForm />);

    await fill(values);

    const field = screen.getByLabelText(label);
    expect(field).toBeInvalid();
    expect(field).toHaveAccessibleDescription(error);
    expect(field).toHaveFocus();
    expect(api).not.toHaveBeenCalled();
  });

  it("ties wrong credentials to the password without saying which one failed", async () => {
    mockApi({ status: 401, body: { code: "UNAUTHORIZED", message: "No." } });
    renderApp(<LoginForm />);

    await fill({});

    const field = screen.getByLabelText(t.password);
    await waitFor(() => expect(field).toHaveAccessibleDescription(t.errors.badCredentials));
    expect(field).toHaveFocus();
    expect(navigation.replace).not.toHaveBeenCalled();
  });

  it("says how long to wait after too many attempts", async () => {
    mockApi({ status: 429, body: { code: "RATE_LIMITED", message: "Wait.", retryAfter: 40 } });
    renderApp(<LoginForm />);

    await fill({});

    expect(await screen.findByRole("alert")).toHaveTextContent("40 segundos");
  });

  it("goes to the materials when there is no destination", async () => {
    const api = mockApi({ status: 200, body: user });
    renderApp(<LoginForm />);

    await fill({});

    await waitFor(() => expect(navigation.replace).toHaveBeenCalledWith("/es/materiales"));
    expect(apiCall(api)).toEqual({
      url: "/backend/auth/login",
      method: "POST",
      body: { email: "ana@example.com", password: "a long password" },
    });
  });

  it("returns to the private page the person wanted", async () => {
    navigation.search = "next=%2Fes%2Fmateriales%3Fa%3D1";
    mockApi({ status: 200, body: user });
    renderApp(<LoginForm />);

    await fill({});

    await waitFor(() => expect(navigation.replace).toHaveBeenCalledWith("/es/materiales?a=1"));
  });

  it("never leaves the site", async () => {
    navigation.search = "next=%2F%2Fevil.example";
    mockApi({ status: 200, body: user });
    renderApp(<LoginForm />);

    await fill({});

    await waitFor(() => expect(navigation.replace).toHaveBeenCalledWith("/es/materiales"));
  });
});

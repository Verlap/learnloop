import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { apiCall, messages, mockApi, renderApp, user } from "@/test-utils";

import { RegisterForm } from "./register-form";

const navigation = vi.hoisted(() => ({ replace: vi.fn(), search: "" }));
vi.mock("next/navigation", async (original) => ({
  ...(await original<typeof import("next/navigation")>()),
  useRouter: () => ({ replace: navigation.replace }),
  useSearchParams: () => new URLSearchParams(navigation.search),
  useParams: () => ({}),
  usePathname: () => "/es/registro",
}));

const t = messages.es.Auth;

async function fill({ name = "Ana", email = "ana@example.com", password = "a long password" }) {
  if (name) await userEvent.type(screen.getByLabelText(t.name), name);
  if (email) await userEvent.type(screen.getByLabelText(t.email), email);
  if (password) await userEvent.type(screen.getByLabelText(t.password), password);
  await userEvent.click(screen.getByRole("button", { name: t.registerSubmit }));
}

beforeEach(() => {
  navigation.replace.mockReset();
  navigation.search = "";
});

describe("register form", () => {
  it.each([
    { case: "blank name", values: { name: "" }, label: t.name, error: t.errors.nameRequired },
    {
      case: "malformed email",
      values: { email: "ana" },
      label: t.email,
      error: t.errors.emailInvalid,
    },
    {
      case: "password of 9 characters",
      values: { password: "123456789" },
      label: t.password,
      error: t.errors.passwordTooShort,
    },
  ])("ties the error of a $case to its field", async ({ values, label, error }) => {
    const api = mockApi();
    renderApp(<RegisterForm />);

    await fill(values);

    const field = screen.getByLabelText(label);
    expect(field).toBeInvalid();
    expect(field).toHaveAccessibleDescription(expect.stringContaining(error));
    expect(field).toHaveFocus();
    expect(api).not.toHaveBeenCalled();
  });

  it("ties a taken email to the email field", async () => {
    mockApi({ status: 409, body: { code: "EMAIL_TAKEN", message: "Taken." } });
    renderApp(<RegisterForm />);

    await fill({});

    const field = screen.getByLabelText(t.email);
    await waitFor(() => expect(field).toHaveAccessibleDescription(t.errors.emailTaken));
    expect(field).toBeInvalid();
    expect(field).toHaveFocus();
    expect(navigation.replace).not.toHaveBeenCalled();
  });

  it("ties an email that only the API rejects to the email field", async () => {
    mockApi({ status: 422, body: { code: "INVALID_INPUT", message: "Invalid." } });
    renderApp(<RegisterForm />);

    await fill({});

    await waitFor(() =>
      expect(screen.getByLabelText(t.email)).toHaveAccessibleDescription(t.errors.emailInvalid),
    );
  });

  it("creates the account and goes to the materials", async () => {
    const api = mockApi({ status: 201, body: user });
    renderApp(<RegisterForm />);

    await fill({});

    await waitFor(() => expect(navigation.replace).toHaveBeenCalledWith("/es/materiales"));
    expect(apiCall(api)).toEqual({
      url: "/backend/auth/register",
      method: "POST",
      body: { name: "Ana", email: "ana@example.com", password: "a long password" },
    });
  });

  it("shows a general error when the API does not answer", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));
    renderApp(<RegisterForm />);

    await fill({});

    expect(await screen.findByRole("alert")).toHaveTextContent(t.errors.unexpected);
    expect(screen.getByRole("button", { name: t.registerSubmit })).toBeEnabled();
  });

  it("keeps the destination in the link to log in", () => {
    navigation.search = "next=%2Fes%2Fmateriales%3Fa%3D1";
    renderApp(<RegisterForm />);

    expect(screen.getByRole("link", { name: t.loginSubmit })).toHaveAttribute(
      "href",
      "/es/ingresar?next=%2Fes%2Fmateriales%3Fa%3D1",
    );
  });
});

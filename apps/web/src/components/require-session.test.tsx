import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { apiCall, messages, mockApi, renderApp, user } from "@/test-utils";

import { LogoutButton } from "./logout-button";
import { RequireSession } from "./require-session";

const navigation = vi.hoisted(() => ({ replace: vi.fn() }));
vi.mock("next/navigation", async (original) => ({
  ...(await original<typeof import("next/navigation")>()),
  useRouter: () => ({ replace: navigation.replace }),
  useParams: () => ({}),
  usePathname: () => "/es/materiales",
}));

const t = messages.es;

function renderPrivate() {
  return renderApp(
    <RequireSession>
      <p>private content</p>
      <LogoutButton />
    </RequireSession>,
  );
}

beforeEach(() => {
  navigation.replace.mockReset();
  window.history.replaceState(null, "", "/es/materiales?a=1");
});

describe("private pages", () => {
  it("show their content only once the session is confirmed", async () => {
    const api = mockApi({ status: 200, body: user });
    renderPrivate();

    expect(screen.queryByText("private content")).not.toBeInTheDocument();
    expect(await screen.findByText("private content")).toBeInTheDocument();
    expect(apiCall(api).url).toBe("/backend/auth/me");
    expect(navigation.replace).not.toHaveBeenCalled();
  });

  it("send people without a session to log in, remembering where they were going", async () => {
    mockApi({ status: 401, body: { code: "UNAUTHORIZED", message: "No session." } });
    renderPrivate();

    await waitFor(() =>
      expect(navigation.replace).toHaveBeenCalledWith(
        "/es/ingresar?next=%2Fes%2Fmateriales%3Fa%3D1",
      ),
    );
    expect(screen.queryByText("private content")).not.toBeInTheDocument();
  });

  it("offer to retry when the session cannot be checked", async () => {
    mockApi(
      { status: 503, body: { code: "DATABASE_UNAVAILABLE", message: "Down." } },
      { status: 200, body: user },
    );
    renderPrivate();

    expect(await screen.findByRole("alert")).toHaveTextContent(t.Session.error);
    expect(navigation.replace).not.toHaveBeenCalled();
    await userEvent.click(screen.getByRole("button", { name: t.Session.retry }));

    expect(await screen.findByText("private content")).toBeInTheDocument();
  });

  it("let the person log out", async () => {
    const api = mockApi({ status: 200, body: user }, { status: 204 });
    renderPrivate();

    await userEvent.click(await screen.findByRole("button", { name: t.Auth.logout }));

    await waitFor(() => expect(navigation.replace).toHaveBeenCalledWith("/es/ingresar"));
    expect(apiCall(api, 1)).toMatchObject({ url: "/backend/auth/logout", method: "POST" });
  });
});

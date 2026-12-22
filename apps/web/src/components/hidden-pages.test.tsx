import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Activity, useState } from "react";
import { describe, expect, it, vi } from "vitest";

import { messages, mockApi, renderApp } from "@/test-utils";

import { LoginForm } from "./login-form";
import { MaterialForm } from "./material-form";

const navigation = vi.hoisted(() => ({ push: vi.fn() }));
vi.mock("next/navigation", async (original) => ({
  ...(await original<typeof import("next/navigation")>()),
  useRouter: () => ({ push: navigation.push, replace: vi.fn() }),
  useSearchParams: () => new URLSearchParams(),
  useParams: () => ({}),
  usePathname: () => "/",
}));

const { Auth, Materials } = messages.es;

/** Next.js keeps the previous pages hidden in an Activity instead of unmounting them. */
function Page({ children }: { children: React.ReactNode }) {
  const [visible, setVisible] = useState(true);
  return (
    <>
      <button onClick={() => setVisible(!visible)}>navigate</button>
      <Activity mode={visible ? "visible" : "hidden"}>{children}</Activity>
    </>
  );
}

const leaveAndReturn = async () => {
  await userEvent.click(screen.getByRole("button", { name: "navigate" }));
  await userEvent.click(screen.getByRole("button", { name: "navigate" }));
};

describe("forms of a page kept hidden", () => {
  it("do not keep the password", async () => {
    renderApp(
      <Page>
        <LoginForm />
      </Page>,
    );
    await userEvent.type(screen.getByLabelText(Auth.password), "a long password");

    await leaveAndReturn();

    expect(screen.getByLabelText(Auth.password)).toHaveValue("");
  });

  it("do not keep a file that was already uploaded", async () => {
    mockApi({ status: 201, body: { id: "0b8f1f5e-4b57-4b0c-8a58-1c1f3c1b0001" } });
    renderApp(<MaterialForm />);
    await userEvent.upload(screen.getByLabelText(Materials.file), new File(["a"], "a.txt"));

    await userEvent.click(screen.getByRole("button", { name: Materials.upload }));

    await waitFor(() => expect(navigation.push).toHaveBeenCalled());
    expect(screen.queryByText("Seleccionado: a.txt")).not.toBeInTheDocument();
  });

  it("do not keep a text that was already saved", async () => {
    mockApi({ status: 201, body: { id: "0b8f1f5e-4b57-4b0c-8a58-1c1f3c1b0001" } });
    renderApp(<MaterialForm />);
    await userEvent.click(screen.getByRole("radio", { name: Materials.modePaste }));
    await userEvent.type(screen.getByLabelText(Materials.titleField), "Notes");
    await userEvent.type(screen.getByLabelText(Materials.text), "Hello");

    navigation.push.mockReset();
    await userEvent.click(screen.getByRole("button", { name: Materials.save }));

    await waitFor(() => expect(navigation.push).toHaveBeenCalled());
    expect(screen.getByLabelText(Materials.titleField)).toHaveValue("");
    expect(screen.getByLabelText(Materials.text)).toHaveValue("");
  });
});

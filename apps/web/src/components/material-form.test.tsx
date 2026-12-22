import { fireEvent, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import axe from "axe-core";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { apiCall, messages, mockApi, renderApp } from "@/test-utils";

import { MaterialForm } from "./material-form";

const navigation = vi.hoisted(() => ({ push: vi.fn() }));
vi.mock("next/navigation", async (original) => ({
  ...(await original<typeof import("next/navigation")>()),
  useRouter: () => ({ push: navigation.push }),
  useParams: () => ({}),
  usePathname: () => "/es/materiales",
}));

const t = messages.es.Materials;
const material = {
  id: "0b8f1f5e-4b57-4b0c-8a58-1c1f3c1b0001",
  title: "Biology",
  source: "pdf",
  chars: 8,
  truncated: false,
  created_at: "2026-01-15T12:00:00Z",
};
const DETAIL = `/es/materiales/${material.id}`;
const pdf = (name = "Biology.pdf") => new File(["%PDF-"], name, { type: "application/pdf" });

const fileField = () => screen.getByLabelText(t.file);
const submitFile = () => userEvent.click(screen.getByRole("button", { name: t.upload }));

async function paste({ title = "Notes", text = "Hello" }) {
  await userEvent.click(screen.getByRole("radio", { name: t.modePaste }));
  if (title) await userEvent.type(screen.getByLabelText(t.titleField), title);
  if (text) await userEvent.type(screen.getByLabelText(t.text), text);
  await userEvent.click(screen.getByRole("button", { name: t.save }));
}

beforeEach(() => navigation.push.mockReset());

describe("material form", () => {
  it("always asks not to upload personal or confidential data", async () => {
    renderApp(<MaterialForm />);
    expect(screen.getByText(t.privacy)).toBeVisible();

    await userEvent.click(screen.getByRole("radio", { name: t.modePaste }));
    expect(screen.getByText(t.privacy)).toBeVisible();
  });

  it("has no axe violations in either mode", async () => {
    const { container } = renderApp(<MaterialForm />);
    await submitFile();
    expect((await axe.run(container)).violations).toEqual([]);

    await paste({ title: "", text: "" });
    expect((await axe.run(container)).violations).toEqual([]);
  });

  it("uploads the chosen file and opens the material", async () => {
    const api = mockApi({ status: 201, body: material });
    renderApp(<MaterialForm />);

    await userEvent.upload(fileField(), pdf());
    expect(screen.getByText("Seleccionado: Biology.pdf")).toBeVisible();
    await submitFile();

    await waitFor(() => expect(navigation.push).toHaveBeenCalledWith(DETAIL));
    const [url, init] = api.mock.calls[0];
    expect(url).toBe("/backend/materials");
    expect(init?.method).toBe("POST");
    expect(((init?.body as FormData).get("file") as File).name).toBe("Biology.pdf");
    // The browser must set it, because it includes the boundary.
    expect(new Headers(init?.headers).has("Content-Type")).toBe(false);
  });

  it("uploads a dropped file", async () => {
    const api = mockApi({ status: 201, body: material });
    renderApp(<MaterialForm />);

    fireEvent.drop(screen.getByText(t.fileHint), { dataTransfer: { files: [pdf("Drop.pdf")] } });
    expect(screen.getByText("Seleccionado: Drop.pdf")).toBeVisible();
    await submitFile();

    await waitFor(() => expect(navigation.push).toHaveBeenCalledWith(DETAIL));
    expect(((api.mock.calls[0][1]?.body as FormData).get("file") as File).name).toBe("Drop.pdf");
  });

  it("shows that the file is being uploaded", async () => {
    vi.stubGlobal("fetch", vi.fn().mockReturnValue(new Promise(() => {})));
    renderApp(<MaterialForm />);

    await userEvent.upload(fileField(), pdf());
    await submitFile();

    expect(await screen.findByRole("button", { name: t.uploading })).toBeDisabled();
  });

  it.each([
    { case: "no file", file: undefined, error: t.errors.fileRequired },
    { case: "another type", file: pdf("photo.png"), error: t.errors.fileType },
    {
      case: "over 4 MB",
      file: new File([new Uint8Array(4 * 1024 * 1024 + 1)], "big.pdf"),
      error: t.errors.fileTooLarge,
    },
  ])("rejects before uploading: $case", async ({ file, error }) => {
    const api = mockApi();
    renderApp(<MaterialForm />);

    if (file) await userEvent.setup({ applyAccept: false }).upload(fileField(), file);
    await submitFile();

    expect(fileField()).toBeInvalid();
    expect(fileField()).toHaveAccessibleDescription(expect.stringContaining(error));
    expect(fileField()).toHaveFocus();
    expect(api).not.toHaveBeenCalled();
  });

  it.each([
    { status: 400, code: "INVALID_FILE", error: t.errors.invalidFile },
    { status: 413, code: "FILE_TOO_LARGE", error: t.errors.fileTooLarge },
    { status: 422, code: "NO_TEXT", error: t.errors.noText },
    { status: 500, code: "UNKNOWN", error: t.errors.unexpected },
  ])("explains $code", async ({ status, code, error }) => {
    mockApi({ status, body: { code, message: "No." } });
    renderApp(<MaterialForm />);

    await userEvent.upload(fileField(), pdf());
    await submitFile();

    await waitFor(() =>
      expect(fileField()).toHaveAccessibleDescription(expect.stringContaining(error)),
    );
    expect(navigation.push).not.toHaveBeenCalled();
  });

  it("saves pasted text", async () => {
    const api = mockApi({ status: 201, body: material });
    renderApp(<MaterialForm />);

    await paste({ title: " Notes " });

    await waitFor(() => expect(navigation.push).toHaveBeenCalledWith(DETAIL));
    expect(apiCall(api)).toEqual({
      url: "/backend/materials",
      method: "POST",
      body: { title: "Notes", text: "Hello" },
    });
  });

  it.each([
    { values: { title: "" }, label: t.titleField, error: t.errors.titleRequired },
    { values: { text: "" }, label: t.text, error: t.errors.textRequired },
  ])("ties the error to the field: $label", async ({ values, label, error }) => {
    const api = mockApi();
    renderApp(<MaterialForm />);

    await paste(values);

    expect(screen.getByLabelText(label)).toHaveAccessibleDescription(error);
    expect(screen.getByLabelText(label)).toHaveFocus();
    expect(api).not.toHaveBeenCalled();
  });
});

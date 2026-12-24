import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import axe from "axe-core";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { apiCall, messages, mockApi, renderApp, user } from "@/test-utils";

import { MaterialDetail } from "./material-detail";
import { MaterialList } from "./material-list";
import { RequireSession } from "./require-session";

const navigation = vi.hoisted(() => ({ replace: vi.fn() }));
vi.mock("next/navigation", async (original) => ({
  ...(await original<typeof import("next/navigation")>()),
  useRouter: () => ({ replace: navigation.replace }),
  useParams: () => ({}),
  usePathname: () => "/es/materiales",
}));

const t = messages.es.Materials;
const material = {
  id: "0b8f1f5e-4b57-4b0c-8a58-1c1f3c1b0001",
  title: "Biology",
  source: "pdf",
  chars: 1200,
  truncated: false,
  created_at: "2026-01-15T12:00:00Z",
  main_idea: null,
  topics: [],
  uncovered_section_ids: [],
  generations: [],
};
const sections = [
  { id: "0b8f1f5e-4b57-4b0c-8a58-1c1f3c1b0002", position: 0, page: 1, text: "The cell" },
  { id: "0b8f1f5e-4b57-4b0c-8a58-1c1f3c1b0003", position: 1, page: 3, text: "The nucleus" },
];
const notFound = { status: 404, body: { code: "NOT_FOUND", message: "No." } };

beforeEach(() => navigation.replace.mockReset());

describe("material list", () => {
  it("links each material to its page", async () => {
    mockApi({ status: 200, body: [material] });
    const { container } = renderApp(<MaterialList />);

    expect(await screen.findByRole("link", { name: "Biology" })).toHaveAttribute(
      "href",
      `/es/materiales/${material.id}`,
    );
    expect(screen.getByText(/PDF · 1200 caracteres/)).toBeVisible();
    expect((await axe.run(container)).violations).toEqual([]);
  });

  it("says when there is nothing yet", async () => {
    mockApi({ status: 200, body: [] });
    renderApp(<MaterialList />);

    expect(await screen.findByText(t.empty)).toBeVisible();
  });

  it("offers to retry when it cannot load", async () => {
    mockApi(notFound, { status: 200, body: [material] });
    renderApp(<MaterialList />);

    expect(await screen.findByRole("alert")).toHaveTextContent(t.loadError);
    await userEvent.click(screen.getByRole("button", { name: t.retry }));

    expect(await screen.findByRole("link", { name: "Biology" })).toBeVisible();
  });

  it("sends the person to log in when the session ends meanwhile", async () => {
    const expired = { status: 401, body: { code: "UNAUTHORIZED", message: "No." } };
    mockApi({ status: 200, body: user }, expired, expired);
    renderApp(
      <RequireSession>
        <MaterialList />
      </RequireSession>,
    );

    await waitFor(() =>
      expect(navigation.replace).toHaveBeenCalledWith(expect.stringMatching(/^\/es\/ingresar/)),
    );
  });
});

describe("material detail", () => {
  it("shows the sections in order, with their page", async () => {
    const api = mockApi({ status: 200, body: { ...material, sections } });
    const { container } = renderApp(<MaterialDetail id={material.id} />);

    expect(await screen.findByRole("heading", { level: 1, name: "Biology" })).toBeVisible();
    expect(apiCall(api).url).toBe(`/backend/materials/${material.id}`);
    const headings = screen.getAllByRole("heading", { level: 2, name: /^Página/ });
    expect(headings.map((heading) => heading.textContent)).toEqual(["Página 1", "Página 3"]);
    const second = screen.getByRole("region", { name: "Página 3" });
    expect(second).toHaveAttribute("id", `section-${sections[1].id}`);
    expect(within(second).getByText("The nucleus")).toBeVisible();
    expect(screen.queryByText(t.truncated)).not.toBeInTheDocument();
    expect((await axe.run(container)).violations).toEqual([]);
  });

  it("numbers the sections without a page and says when the text was cut", async () => {
    const body = { ...material, truncated: true, sections: [{ ...sections[0], page: null }] };
    mockApi({ status: 200, body });
    renderApp(<MaterialDetail id={material.id} />);

    expect(await screen.findByRole("heading", { level: 2, name: "Sección 1" })).toBeVisible();
    expect(screen.getByText(t.truncated)).toBeVisible();
  });

  it("says when the material does not exist", async () => {
    mockApi(notFound);
    renderApp(<MaterialDetail id={material.id} />);

    expect(await screen.findByText(t.notFound)).toBeVisible();
    expect(screen.getByRole("link", { name: t.back })).toHaveAttribute("href", "/es/materiales");
  });

  it("deletes the material only after confirming", async () => {
    const api = mockApi({ status: 200, body: { ...material, sections } }, { status: 204 });
    renderApp(<MaterialDetail id={material.id} />);

    await userEvent.click(await screen.findByRole("button", { name: t.delete }));
    expect(screen.getByText(t.deleteConfirm)).toBeVisible();
    await userEvent.click(screen.getByRole("button", { name: t.deleteNo }));
    expect(screen.queryByText(t.deleteConfirm)).not.toBeInTheDocument();
    expect(api).toHaveBeenCalledTimes(1);

    await userEvent.click(screen.getByRole("button", { name: t.delete }));
    await userEvent.click(screen.getByRole("button", { name: t.deleteYes }));

    await waitFor(() => expect(navigation.replace).toHaveBeenCalledWith("/es/materiales"));
    expect(apiCall(api, 1)).toMatchObject({
      url: `/backend/materials/${material.id}`,
      method: "DELETE",
    });
  });

  it("says when it could not be deleted", async () => {
    mockApi({ status: 200, body: { ...material, sections } }, { status: 500 });
    renderApp(<MaterialDetail id={material.id} />);

    await userEvent.click(await screen.findByRole("button", { name: t.delete }));
    await userEvent.click(screen.getByRole("button", { name: t.deleteYes }));

    expect(await screen.findByRole("alert")).toHaveTextContent(t.errors.unexpected);
    expect(navigation.replace).not.toHaveBeenCalled();
  });
});

import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import axe from "axe-core";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import MaterialsPage from "@/app/[locale]/(private)/materials/page";
import { messages, narrowScreen, renderApp, wideScreen } from "@/test-utils";

import { MaterialDetail } from "./material-detail";
import { Shell } from "./shell";

const navigation = vi.hoisted(() => ({ params: {} as { id?: string } }));
vi.mock("next/navigation", async (original) => ({
  ...(await original<typeof import("next/navigation")>()),
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  useParams: () => navigation.params,
  usePathname: () => "/es/materiales",
}));

const { Shell: t, Materials, Study } = messages.es;
const quote = "The nucleus stores genes.";
const generation = {
  id: "g1",
  material_id: "m1",
  kind: "summary",
  options: { style: "brief" },
  status: "ready",
  error_code: null,
  created_at: "2026-01-15T12:00:00Z",
};
const material = {
  id: "m1",
  title: "Biology",
  source: "pdf",
  chars: 1200,
  truncated: false,
  created_at: "2026-01-15T12:00:00Z",
  main_idea: null,
  topics: [],
  uncovered_section_ids: [],
  generations: [generation],
  sections: [
    { id: "s1", position: 0, page: 1, text: "The cell is the unit of life." },
    { id: "s2", position: 1, page: 3, text: "Inside it, the  nucleus\nstores genes. It is round." },
  ],
};
const content = {
  blocks: [
    { kind: "idea", heading: null, body_md: "Genes.", citations: [{ section_id: "s2", quote }] },
  ],
  missing_topics: [],
  missing_points: [],
};

function serve(materials: object[] = [material, { ...material, id: "m2", title: "History" }]) {
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) => {
      if (url.endsWith("/usage")) {
        return Response.json({ limit: 60, remaining: 60, resets_at: null });
      }
      if (url.endsWith("/materials")) return Response.json(materials);
      if (url.includes("/generations/")) return Response.json({ ...generation, content });
      return Response.json(material);
    }),
  );
}

const renderStudy = () => {
  navigation.params = { id: "m1" };
  return renderApp(
    <Shell>
      <MaterialDetail id="m1" />
    </Shell>,
  );
};
const studies = () => screen.getByRole("navigation", { name: t.studies, hidden: true });
const panel = () => screen.getByRole("complementary", { name: t.material, hidden: true });

beforeEach(() => {
  navigation.params = {};
  serve();
});
afterEach(() => vi.unstubAllGlobals());

describe("studies", () => {
  it("lists them, says which one is open and links to a new one", async () => {
    const { container } = renderStudy();

    const open = await within(studies()).findByRole("link", { name: "Biology" });
    expect(open).toHaveAttribute("aria-current", "page");
    expect(within(studies()).getByRole("link", { name: "History" })).not.toHaveAttribute(
      "aria-current",
    );
    expect(within(studies()).getByRole("link", { name: t.newStudy })).toHaveAttribute(
      "href",
      "/es/materiales",
    );
    expect(await screen.findByRole("heading", { level: 1, name: "Biology" })).toBeVisible();
    expect((await axe.run(container)).violations).toEqual([]);
  });

  it("starts with the steps of a new study when there is nothing", async () => {
    serve([]);
    renderApp(
      <Shell>
        <MaterialsPage />
      </Shell>,
    );

    expect(await screen.findByText(Materials.empty)).toBeVisible();
    expect(screen.getByText(Materials.step)).toBeVisible();
    expect(screen.getByText(Materials.privacy)).toBeVisible();
    expect(screen.getByLabelText(Materials.file)).toBeInTheDocument();
  });

  it("asks what to generate as the second step", async () => {
    const empty = { ...material, generations: [] };
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => Response.json(url.endsWith("/materials") ? [empty] : empty)),
    );
    renderStudy();

    expect(await screen.findByText(Study.step)).toBeVisible();
    expect(screen.getAllByRole("radio")).toHaveLength(4);
  });
});

describe("side panels on a narrow screen", () => {
  beforeEach(narrowScreen);

  it("has the title and the buttons of the panels in the header of the page", async () => {
    renderStudy();
    await screen.findByRole("heading", { level: 1, name: "Biology" });

    const header = screen.getByRole("banner");
    expect(header).toHaveTextContent("Biology");
    expect(within(header).getByRole("button", { name: t.openStudies })).toBeInTheDocument();
    expect(within(header).getByRole("button", { name: t.openMaterial })).toBeInTheDocument();
  });

  it.each([
    { name: "studies", opener: t.openStudies, closer: t.closeStudies, target: studies },
    { name: "material", opener: t.openMaterial, closer: t.closeMaterial, target: panel },
  ])("$name opens and closes with the keyboard", async ({ opener, closer, target }) => {
    const { container } = renderStudy();
    await screen.findByRole("heading", { level: 1, name: "Biology" });
    const button = await screen.findByRole("button", { name: opener });
    expect(button).toHaveAttribute("aria-expanded", "false");
    expect(button).toHaveAttribute("aria-controls", target().id);

    button.focus();
    await userEvent.keyboard("{Enter}");
    expect(button).toHaveAttribute("aria-expanded", "true");
    expect(within(target()).getByRole("button", { name: closer })).toHaveFocus();
    // What is behind cannot be reached.
    expect(button.closest("[inert]")).not.toBeNull();
    expect(target().closest("[inert]")).toBeNull();
    expect((await axe.run(container)).violations).toEqual([]);

    await userEvent.keyboard("{Escape}");
    expect(button).toHaveAttribute("aria-expanded", "false");
    await waitFor(() => expect(button).toHaveFocus());

    await userEvent.click(button);
    await userEvent.click(within(target()).getByRole("button", { name: closer }));
    expect(button).toHaveAttribute("aria-expanded", "false");
  });

  it("opens the material at the quote of a link, and returns to the link", async () => {
    renderStudy();
    const link = await screen.findByRole("link", { name: "Página 3" });

    await userEvent.click(link);

    const section = within(panel()).getByRole("region", { name: "Página 3" });
    expect(section).toHaveFocus();
    const mark = within(section).getByText(/nucleus/, { selector: "mark" });
    expect(mark.textContent).toBe("the  nucleus\nstores genes.");
    expect(section).toHaveTextContent("Inside it, the nucleus stores genes. It is round.");

    await userEvent.keyboard("{Escape}");
    await waitFor(() => expect(link).toHaveFocus());
  });
});

describe("side panels on a wide screen", () => {
  beforeEach(wideScreen);

  it("marks the quote without covering the page", async () => {
    renderStudy();

    await userEvent.click(await screen.findByRole("link", { name: "Página 3" }));

    expect(within(panel()).getByText(/nucleus/, { selector: "mark" })).toBeVisible();
    expect(screen.getByRole("button", { name: t.openMaterial })).toHaveAttribute(
      "aria-expanded",
      "false",
    );
    expect(document.querySelector("[inert]")).toBeNull();
  });
});

describe("text of the material", () => {
  const lines =
    "The nucleus is the part of the cell that stores all the genetic material and\ndirects what the cell does. The nucleus stores genes.";

  it.each([
    { source: "a PDF, whose lines are cut", page: 3, shown: lines.replace("\n", " ") },
    { source: "a text, whose lines were written so", page: null, shown: lines },
  ])("is shown as it reads in $source", async ({ page, shown }) => {
    const sections = [{ id: "s2", position: 0, page, text: lines }];
    vi.stubGlobal("fetch", async (url: string) =>
      Response.json(url.endsWith("/materials") ? [] : { ...material, generations: [], sections }),
    );
    renderStudy();

    const section = await within(panel()).findByRole("region", { name: /^(Página 3|Sección 1)$/ });
    expect(section.querySelector("p")?.textContent).toBe(shown);
  });
});

describe("collapsing the material", () => {
  beforeEach(wideScreen);

  const text = () => within(panel()).queryByRole("region", { name: "Página 3" });

  it("collapses and expands with the keyboard, without losing the focus", async () => {
    const { container } = renderStudy();
    (await screen.findByRole("button", { name: t.collapseMaterial })).focus();

    await userEvent.keyboard("{Enter}");
    const expand = screen.getByRole("button", { name: t.expandMaterial });
    expect(expand).toHaveFocus();
    expect(document.getElementById(expand.getAttribute("aria-controls") ?? "")).toHaveAttribute(
      "data-collapsed",
      "true",
    );
    expect((await axe.run(container)).violations).toEqual([]);

    await userEvent.keyboard("{Enter}");
    const collapse = screen.getByRole("button", { name: t.collapseMaterial });
    expect(collapse).toHaveFocus();
    expect(document.getElementById(collapse.getAttribute("aria-controls") ?? "")).toHaveAttribute(
      "data-collapsed",
      "false",
    );
  });

  it("expands by itself to show the quote of a link", async () => {
    renderStudy();
    await userEvent.click(await screen.findByRole("button", { name: t.collapseMaterial }));

    await userEvent.click(await screen.findByRole("link", { name: "Página 3" }));

    expect(screen.getByRole("button", { name: t.collapseMaterial })).toBeInTheDocument();
    expect(text()).toHaveFocus();
  });
});

describe("waiting", () => {
  it("says that the material is being read", async () => {
    renderApp(<MaterialsPage />);
    vi.stubGlobal("fetch", vi.fn().mockReturnValue(new Promise(() => {})));

    await userEvent.upload(screen.getByLabelText(Materials.file), new File(["a"], "a.txt"));
    await userEvent.click(screen.getByRole("button", { name: Materials.upload }));

    expect(await screen.findByText(Materials.reading)).toBeVisible();
  });
});

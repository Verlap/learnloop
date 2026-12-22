import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import axe from "axe-core";
import { describe, expect, it, vi } from "vitest";

import type { Generation } from "@/lib/generations/generations";
import type { MaterialWithSections } from "@/lib/materials/materials";
import { apiCall, messages, mockApi, renderApp } from "@/test-utils";

import { MaterialOverview } from "./material-overview";
import { SummaryPanel } from "./summary-panel";

vi.mock("next/navigation", async (original) => ({
  ...(await original<typeof import("next/navigation")>()),
  useRouter: () => ({}),
  useParams: () => ({}),
  usePathname: () => "/es/materiales",
}));

const t = messages.es.Study;
const material: MaterialWithSections = {
  id: "m1",
  title: "Biology",
  source: "pdf",
  chars: 1200,
  truncated: false,
  created_at: "2026-01-15T12:00:00Z",
  sections: [
    { id: "s1", position: 0, page: 1, text: "The cell is the unit of life." },
    { id: "s2", position: 1, page: 3, text: "The nucleus stores genes." },
  ],
  main_idea: {
    text: "Cells are the basis of life.",
    citations: [{ section_id: "s1", quote: "The cell is the unit of life." }],
  },
  topics: [{ id: "t1", title: "The cell", section_ids: ["s1"] }],
  uncovered_section_ids: [],
  generations: [],
};
const generation: Generation = {
  id: "g1",
  material_id: "m1",
  kind: "summary",
  options: { style: "brief" },
  status: "pending",
  error_code: null,
  created_at: "2026-01-15T12:00:00Z",
};
const block = {
  kind: "idea",
  heading: null,
  body_md: "Cells are **alive**.",
  citations: [{ section_id: "s1", quote: "The cell is the unit of life." }],
};
const ready = (content: object = {}) => ({
  ...generation,
  status: "ready",
  content: { blocks: [block], missing_topics: [], ...content },
});
const failed = { ...generation, status: "failed", error_code: "GENERATION_FAILED", content: null };
const withGeneration: MaterialWithSections = { ...material, generations: [{ ...generation, status: "ready" }] };

const generate = () => userEvent.click(screen.getByRole("button", { name: t.generate }));

describe("material overview", () => {
  it("shows what the material is about and links its topics to their sections", async () => {
    const { container } = renderApp(<MaterialOverview material={material} />);

    expect(screen.getByText("Cells are the basis of life.")).toBeVisible();
    const topic = screen.getByText("The cell").closest("li") as HTMLElement;
    expect(within(topic).getByRole("link", { name: "Página 1" })).toHaveAttribute(
      "href",
      "#section-s1",
    );
    expect(screen.queryByText(t.uncovered)).not.toBeInTheDocument();
    expect((await axe.run(container)).violations).toEqual([]);
  });

  it("points out the sections that are in no topic", () => {
    renderApp(<MaterialOverview material={{ ...material, uncovered_section_ids: ["s2"] }} />);

    const warning = screen.getByText(t.uncovered).parentElement as HTMLElement;
    expect(within(warning).getByRole("link", { name: "Página 3" })).toHaveAttribute(
      "href",
      "#section-s2",
    );
  });

  it("shows nothing before the first generation", () => {
    renderApp(<MaterialOverview material={{ ...material, main_idea: null, topics: [] }} />);

    expect(screen.queryByRole("heading")).not.toBeInTheDocument();
  });
});

describe("summary panel", () => {
  it("generates the chosen style and shows it when it is ready", { timeout: 15_000 }, async () => {
    const api = mockApi(
      { status: 202, body: { ...generation, options: { style: "simple" } } },
      { status: 200, body: { ...generation, content: null } },
      { status: 200, body: ready() },
    );
    const { container } = renderApp(<SummaryPanel material={material} />);

    await userEvent.click(screen.getByRole("radio", { name: t.styles.simple }));
    await generate();

    expect(await screen.findByText(t.generating)).toBeVisible();
    expect(apiCall(api)).toEqual({
      url: "/backend/materials/m1/generations",
      method: "POST",
      body: { kind: "summary", options: { style: "simple" }, regenerate: false },
    });
    // It asks again every 2 seconds.
    expect(await screen.findByText("alive", {}, { timeout: 8000 })).toBeVisible();
    expect(apiCall(api, 2).url).toBe("/backend/generations/g1");
    expect(screen.queryByText(t.generating)).not.toBeInTheDocument();
    expect((await axe.run(container)).violations).toEqual([]);
  });

  it("shows a summary that already exists", async () => {
    const api = mockApi({ status: 200, body: ready() });
    renderApp(<SummaryPanel material={withGeneration} />);

    expect(await screen.findByText("alive")).toBeVisible();
    expect(apiCall(api)).toMatchObject({ url: "/backend/generations/g1", method: "GET" });
    expect(screen.queryByRole("button", { name: t.generate })).not.toBeInTheDocument();
  });

  it("links each block to its source, with the quote", async () => {
    mockApi({ status: 200, body: ready() });
    renderApp(<SummaryPanel material={withGeneration} />);

    expect(await screen.findByRole("link", { name: "Página 1" })).toHaveAttribute(
      "href",
      "#section-s1",
    );
    expect(screen.getByText(/The cell is the unit of life\./)).toBeVisible();
  });

  it("names the topics it leaves out", async () => {
    mockApi({ status: 200, body: ready({ missing_topics: ["The nucleus", "Energy"] }) });
    renderApp(<SummaryPanel material={withGeneration} />);

    expect(await screen.findByText(/no incluye estos temas/)).toHaveTextContent(
      "The nucleus y Energy",
    );
  });

  it("never renders HTML, images or links written by the model", async () => {
    const body_md =
      'Safe <b id="raw">bold</b> ![pixel](https://evil.example/p.png) [click](https://evil.example)';
    mockApi({ status: 200, body: ready({ blocks: [{ ...block, body_md }] }) });
    const { container } = renderApp(<SummaryPanel material={withGeneration} />);

    expect(await screen.findByText(/Safe/)).toBeVisible();
    expect(container.querySelector("#raw")).toBeNull();
    expect(container.querySelector("img")).toBeNull();
    expect(container.querySelector('a[href*="evil"]')).toBeNull();
    expect(screen.getByText(/click/)).toBeVisible();
  });

  it("offers to retry when the generation failed", async () => {
    const api = mockApi(
      { status: 200, body: failed },
      { status: 202, body: { ...generation, id: "g2" } },
      { status: 200, body: { ...ready(), id: "g2" } },
    );
    renderApp(<SummaryPanel material={withGeneration} />);

    expect(await screen.findByRole("alert")).toHaveTextContent(t.failed);
    await userEvent.click(screen.getByRole("button", { name: t.retry }));

    expect(await screen.findByText("alive")).toBeVisible();
    expect(apiCall(api, 1).method).toBe("POST");
    expect(apiCall(api, 2).url).toBe("/backend/generations/g2");
  });

  it("can generate another version", async () => {
    const api = mockApi(
      { status: 200, body: ready() },
      { status: 202, body: { ...generation, id: "g2" } },
      { status: 200, body: { ...ready(), id: "g2" } },
    );
    renderApp(<SummaryPanel material={withGeneration} />);

    await userEvent.click(await screen.findByRole("button", { name: t.regenerate }));

    await waitFor(() => expect(api).toHaveBeenCalledTimes(3));
    expect(apiCall(api, 1).body).toMatchObject({ regenerate: true });
  });

  it.each([
    { retryAfter: 7200, message: "2 horas" },
    { retryAfter: 90, message: "2 minutos" },
  ])("says when the limit ends: $message", async ({ retryAfter, message }) => {
    mockApi({ status: 429, body: { code: "RATE_LIMITED", message: "Wait.", retryAfter } });
    renderApp(<SummaryPanel material={material} />);

    await generate();

    expect(await screen.findByRole("alert")).toHaveTextContent(message);
  });
});

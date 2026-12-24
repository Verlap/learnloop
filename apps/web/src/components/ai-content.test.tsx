import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import axe from "axe-core";
import { describe, expect, it, vi } from "vitest";

import type { MaterialWithSections } from "@/lib/materials/materials";
import { messages, mockApi, renderApp } from "@/test-utils";

import { AiContent } from "./ai-content";
import { SummaryPanel } from "./summary-panel";

vi.mock("next/navigation", async (original) => ({
  ...(await original<typeof import("next/navigation")>()),
  useRouter: () => ({}),
  useParams: () => ({}),
  usePathname: () => "/es/materiales",
}));

const t = messages.es.Study;

const renderExample = () =>
  renderApp(
    <AiContent label={t.aiLabel} notice={t.aiNotice}>
      <p>A runner breathes faster.</p>
    </AiContent>,
  );

describe("content created by AI", () => {
  it("is announced as such before its text when it gets the focus", async () => {
    const { container } = renderExample();

    await userEvent.tab();

    const group = screen.getByRole("group", { name: t.aiLabel });
    expect(group).toHaveFocus();
    expect(group).toHaveAccessibleDescription(t.aiNotice);
    // Also when reading in order, without moving the focus.
    expect(group.textContent?.startsWith(t.aiLabel)).toBe(true);
    expect((await axe.run(container)).violations).toEqual([]);
  });

  it("always shows its label", () => {
    renderExample();

    expect(screen.getByText(t.aiLabel)).toBeVisible();
  });

  it("shows the notice with the mouse and hides it on leaving", async () => {
    renderExample();
    expect(screen.queryByRole("tooltip")).not.toBeInTheDocument();

    await userEvent.hover(screen.getByText("A runner breathes faster."));
    expect(screen.getByRole("tooltip")).toHaveTextContent(t.aiNotice);

    await userEvent.unhover(screen.getByRole("group"));
    expect(screen.queryByRole("tooltip")).not.toBeInTheDocument();
  });

  it("shows the notice with the keyboard and hides it with Escape", async () => {
    renderExample();

    await userEvent.tab();
    expect(screen.getByRole("tooltip")).toBeInTheDocument();
    await userEvent.keyboard("{Escape}");

    expect(screen.queryByRole("tooltip")).not.toBeInTheDocument();
    expect(screen.getByRole("group")).toHaveAccessibleDescription(t.aiNotice);
  });

  it("keeps the example of a summary apart from what comes from the material", async () => {
    const generation = {
      id: "g1",
      material_id: "m1",
      kind: "summary" as const,
      options: { style: "simple" as const },
      status: "ready" as const,
      error_code: null,
      created_at: "2026-01-15T12:00:00Z",
    };
    const material: MaterialWithSections = {
      id: "m1",
      title: "Biology",
      source: "txt",
      chars: 10,
      truncated: false,
      created_at: "2026-01-15T12:00:00Z",
      sections: [{ id: "s1", position: 0, page: null, text: "Muscles use energy." }],
      main_idea: null,
      topics: [],
      uncovered_section_ids: [],
      generations: [generation],
    };
    const citations = [{ section_id: "s1", quote: "Muscles use energy." }];
    const block = { topic_id: "t1", heading: null };
    const blocks = [
      { ...block, kind: "topic", body_md: "From the material.", citations },
      { ...block, kind: "ai_example", body_md: "A runner.", citations: [] },
    ];
    mockApi({ status: 200, body: { ...generation, content: { blocks, missing_topics: [], missing_points: [] } } });
    renderApp(<SummaryPanel material={material} />);

    const group = await screen.findByRole("group", { name: t.aiLabel });
    expect(group).toHaveTextContent("A runner.");
    expect(group).not.toHaveTextContent("From the material.");
    expect(group).not.toHaveTextContent(t.source);
  });
});

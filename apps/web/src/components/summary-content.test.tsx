import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import axe from "axe-core";
import { describe, expect, it, vi } from "vitest";

import type { MaterialWithSections } from "@/lib/materials/materials";
import { messages, mockApi, renderApp } from "@/test-utils";

import { SummaryPanel } from "./summary-panel";

vi.mock("next/navigation", async (original) => ({
  ...(await original<typeof import("next/navigation")>()),
  useRouter: () => ({}),
  useParams: () => ({}),
  usePathname: () => "/es/materiales",
}));

const t = messages.es.Study;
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
  sections: [{ id: "s1", position: 0, page: null, text: "Cells divide." }],
  main_idea: null,
  topics: [],
  uncovered_section_ids: [],
  generations: [generation],
};
const citations = [{ section_id: "s1", quote: "Cells divide." }];
const topic = (topic_id: string, heading: string, body_md: string) => ({
  kind: "topic",
  topic_id,
  heading,
  body_md,
  citations,
});
const term = (heading: string, body_md: string, own: object[] = []) => ({
  kind: "term",
  topic_id: "t1",
  heading,
  body_md,
  citations: own,
});

function show(...blocks: object[]) {
  const content = { blocks, missing_topics: [], missing_points: [] };
  mockApi({ status: 200, body: { ...generation, content } });
  return renderApp(<SummaryPanel material={material} />);
}

describe("parts of a topic", () => {
  it("shows the title of a topic once, with all its parts and its examples", async () => {
    show(
      topic("t1", "The cell", "It is alive."),
      topic("t1", "The cell", "It divides."),
      topic("t2", "Energy", "Food has it."),
      { kind: "example", topic_id: "t1", heading: null, body_md: "Like skin.", citations },
      { kind: "ai_example", topic_id: "t2", heading: null, body_md: "A runner.", citations: [] },
    );

    const cell = (await screen.findByRole("heading", { name: "The cell" })).closest(
      "li",
    ) as HTMLElement;
    expect(cell).toHaveTextContent(/It is alive\..*It divides\..*Like skin\./);
    const energy = screen.getByRole("heading", { name: "Energy" }).closest("li") as HTMLElement;
    expect(within(energy).getByRole("group", { name: t.aiLabel })).toHaveTextContent("A runner.");
    expect(energy).not.toHaveTextContent("Like skin.");
  });

  it("still shows an example whose topic has no parts", async () => {
    show(topic("t1", "The cell", "It is alive."), {
      kind: "example",
      topic_id: "t9",
      heading: null,
      body_md: "Like skin.",
      citations,
    });

    expect(await screen.findByText("Like skin.")).toBeVisible();
  });
});

describe("difficult words", () => {
  const text = topic("t1", "The cell", "The **mitosis** of cells. Mitosis is quick.");

  it("explains a word with the mouse, and hides it on leaving", async () => {
    show(text, term("Mitosis", "A cell becomes two.", citations));
    const [word, ...others] = await screen.findAllByRole("button", { name: /^mitosis$/i });
    expect(others).toEqual([]); // only the first time in each text
    expect(screen.queryByRole("tooltip")).not.toBeInTheDocument();

    await userEvent.hover(word);
    expect(screen.getByRole("tooltip")).toHaveTextContent("A cell becomes two.");

    await userEvent.unhover(word);
    expect(screen.queryByRole("tooltip")).not.toBeInTheDocument();
  });

  it("explains it with the keyboard and hides it with Escape", async () => {
    show(text, term("Mitosis", "A cell becomes two.", citations));
    const word = await screen.findByRole("button", { name: /^mitosis$/i });

    word.focus();
    expect(await screen.findByRole("tooltip")).toBeInTheDocument();
    expect(word).toHaveAccessibleDescription(`${t.aiTermLabel}: A cell becomes two.`);
    await userEvent.keyboard("{Escape}");

    expect(screen.queryByRole("tooltip")).not.toBeInTheDocument();
  });

  it.each([
    { name: "without quotes", own: [] },
    { name: "with a quote, because its words are still by the AI", own: citations },
  ])("says first that an explanation is by the AI, $name", async ({ own }) => {
    show(text, term("Mitosis", "A cell becomes two.", own));
    const word = await screen.findByRole("button", { name: /^mitosis$/i });

    await userEvent.click(word);

    expect(screen.getByRole("tooltip").textContent?.startsWith(t.aiTermLabel)).toBe(true);
    expect(word).toHaveAccessibleDescription(`${t.aiTermLabel}: A cell becomes two.`);
  });

  it("does not mark a piece of another word", async () => {
    show(topic("t1", "The cell", "Cellular life."), term("Cell", "Unit of life."));

    await screen.findByText("Cellular life.");
    expect(screen.queryByRole("button", { name: "Cell" })).not.toBeInTheDocument();
  });

  it("lists them all in a dictionary announced as generated, with what the material says", async () => {
    const { container } = show(
      text,
      term("Mitosis", "Like a photocopier.", citations),
      term("Cells", "Tiny living pieces."),
    );

    const dictionary = (await screen.findByRole("heading", { name: t.dictionary }))
      .parentElement as HTMLElement;
    const own = within(dictionary).getByRole("group", { name: t.aiTermLabel });
    expect(own).toHaveAccessibleDescription(t.aiTermNotice);
    expect(own).toHaveTextContent("Tiny living pieces.");
    expect(own).toHaveTextContent("Like a photocopier.");
    // Only the word that has a quote says where it is in the material.
    expect(within(own).getAllByText(new RegExp(t.inMaterial))).toHaveLength(1);
    expect(within(own).getByRole("link", { name: "Sección 1" })).toBeInTheDocument();
    expect((await axe.run(container)).violations).toEqual([]);
  });
});

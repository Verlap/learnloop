import { act, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import axe from "axe-core";
import { afterEach, describe, expect, it, vi } from "vitest";

import type { MaterialWithSections } from "@/lib/materials/materials";
import { apiCall, messages, mockApi, renderApp } from "@/test-utils";

import { SummaryPanel } from "./summary-panel";
import { UsageBar } from "./usage-bar";

vi.mock("next/navigation", async (original) => ({
  ...(await original<typeof import("next/navigation")>()),
  useRouter: () => ({}),
  useParams: () => ({}),
  usePathname: () => "/es/materiales",
}));

const t = messages.es.Study;
const MINUTE = 60_000;
const inMinutes = (minutes: number) => new Date(Date.now() + minutes * MINUTE).toISOString();
const bar = () => screen.findByRole("progressbar", { name: t.usage });

afterEach(() => vi.useRealTimers());

describe("usage bar", () => {
  it("shows the percentage that was used, and never how many calls there are", async () => {
    const api = mockApi({
      status: 200,
      body: { limit: 60, remaining: 39, resets_at: inMinutes(379.5) },
    });
    const { container } = renderApp(<UsageBar />);

    expect(await bar()).toHaveAttribute("aria-valuenow", "35");
    expect(screen.getByText("35 %")).toBeVisible();
    expect(screen.getByText("Se reinicia en 6 horas 20 minutos")).toBeVisible();
    expect(container).not.toHaveTextContent(/39|60|llamadas/);
    expect(apiCall(api).url).toBe("/backend/usage");
    expect((await axe.run(container)).violations).toEqual([]);
  });

  it("does not say when it resets if nothing was used", async () => {
    mockApi({ status: 200, body: { limit: 60, remaining: 60, resets_at: null } });
    renderApp(<UsageBar />);

    expect(await bar()).toHaveAttribute("aria-valuenow", "0");
    expect(screen.queryByText(/Se reinicia/)).not.toBeInTheDocument();
  });

  it("leaves out the hours in the last one", async () => {
    mockApi({ status: 200, body: { limit: 60, remaining: 0, resets_at: inMinutes(0.5) } });
    renderApp(<UsageBar />);

    expect(await screen.findByText("Se reinicia en 1 minuto")).toBeVisible();
    expect(await bar()).toHaveAttribute("aria-valuenow", "100");
  });

  it("leaves out the minutes in a whole hour", async () => {
    mockApi({ status: 200, body: { limit: 60, remaining: 56, resets_at: inMinutes(1439.5) } });
    renderApp(<UsageBar />);

    expect(await screen.findByText("Se reinicia en 24 horas")).toBeVisible();
  });

  it("counts down and empties by itself when it resets", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    mockApi(
      { status: 200, body: { limit: 60, remaining: 0, resets_at: inMinutes(3) } },
      { status: 200, body: { limit: 60, remaining: 60, resets_at: null } },
    );
    renderApp(<UsageBar />);
    expect(await screen.findByText("Se reinicia en 3 minutos")).toBeVisible();

    await act(() => vi.advanceTimersByTimeAsync(1.6 * MINUTE));
    expect(screen.getByText("Se reinicia en 2 minutos")).toBeVisible();

    await act(() => vi.advanceTimersByTimeAsync(2 * MINUTE));
    expect(await bar()).toHaveAttribute("aria-valuenow", "0");
    expect(screen.queryByText(/Se reinicia/)).not.toBeInTheDocument();
  });

  it("is updated after asking for a generation", async () => {
    const generation = {
      id: "g1",
      material_id: "m1",
      kind: "summary",
      options: { style: "brief" },
      status: "pending",
      error_code: null,
      created_at: "2026-01-15T12:00:00Z",
      content: null,
    };
    const material: MaterialWithSections = {
      id: "m1",
      title: "Biology",
      source: "txt",
      chars: 10,
      truncated: false,
      created_at: "2026-01-15T12:00:00Z",
      sections: [],
      main_idea: null,
      topics: [],
      uncovered_section_ids: [],
      generations: [],
    };
    let asked = false;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init?: RequestInit) => {
        asked ||= init?.method === "POST";
        if (!url.endsWith("/usage")) return Response.json(generation);
        const used = asked ? { remaining: 54, resets_at: inMinutes(1440) } : { remaining: 60 };
        return Response.json({ limit: 60, resets_at: null, ...used });
      }),
    );
    renderApp(
      <>
        <UsageBar />
        <SummaryPanel material={material} />
      </>,
    );
    expect(await bar()).toHaveAttribute("aria-valuenow", "0");

    await userEvent.click(screen.getByRole("button", { name: t.generate }));

    expect(await screen.findByText("10 %")).toBeVisible();
  });
});

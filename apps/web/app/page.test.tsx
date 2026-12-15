import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { axe } from "vitest-axe";

import Home from "./page";

describe("Página de inicio", () => {
  it("muestra el título LearnLoop como encabezado principal", () => {
    render(<Home />);

    expect(
      screen.getByRole("heading", { level: 1, name: "LearnLoop" }),
    ).toBeInTheDocument();
  });

  it("no tiene violaciones de accesibilidad", async () => {
    const { container } = render(<Home />);

    expect(await axe(container)).toHaveNoViolations();
  });
});

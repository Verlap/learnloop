import preview from "../.storybook/preview";
import Home from "./page";

const meta = preview.meta({
  title: "Páginas/Inicio",
  component: Home,
  parameters: { layout: "fullscreen" },
});

export const Inicio = meta.story();

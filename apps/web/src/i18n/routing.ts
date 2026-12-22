import { defineRouting } from "next-intl/routing";

// Translated pathnames are added here as pages appear, e.g. "/register": { es: "/registro", en: "/register" }.
export const routing = defineRouting({
  locales: ["es", "en"],
  defaultLocale: "es",
  pathnames: {
    "/": "/",
  },
});

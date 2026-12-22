import { defineRouting } from "next-intl/routing";

// Translated pathnames are added here as pages appear.
export const routing = defineRouting({
  locales: ["es", "en"],
  defaultLocale: "es",
  pathnames: {
    "/": "/",
    "/register": { es: "/registro", en: "/register" },
    "/login": { es: "/ingresar", en: "/login" },
    "/materials": { es: "/materiales", en: "/materials" },
    "/materials/[id]": { es: "/materiales/[id]", en: "/materials/[id]" },
  },
});

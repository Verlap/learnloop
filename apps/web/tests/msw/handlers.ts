import type { AnyHandler } from "msw";

// Handlers por defecto. Cada fase agrega los de su API; una prueba puede
// sobrescribirlos con server.use(...).
export const handlers: AnyHandler[] = [];

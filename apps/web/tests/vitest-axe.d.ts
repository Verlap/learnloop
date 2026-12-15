import type { AxeMatchers } from "vitest-axe/matchers";

// vitest-axe declara sus tipos sobre el espacio de nombres `Vi`, que Vitest 5
// ya no usa; esta ampliación los conecta con `expect`.
declare module "vitest" {
  // eslint-disable-next-line @typescript-eslint/no-empty-object-type, @typescript-eslint/no-unused-vars
  interface Matchers<R = unknown, T = unknown> extends AxeMatchers {}
}

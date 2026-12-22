// Only used to resolve relative paths; nothing is ever requested from it.
const BASE = "http://internal.invalid";

/** Where to go after logging in: `next` if it is a path of this site, or else the fallback. */
export function safeDestination(next: string | null, fallback: string): string {
  if (!next?.startsWith("/") || !URL.canParse(next, BASE)) return fallback;

  const url = new URL(next, BASE);
  const path = url.pathname + url.search + url.hash;
  // "/.//host" resolves to the path "//host", which a browser would read as another site.
  return url.origin === BASE && !path.startsWith("//") ? path : fallback;
}

export function safeDestination(next: string | null, fallback: string): string {
  return next ?? fallback;
}

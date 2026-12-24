export function findQuote(text: string, quote: string): [number, number] | null {
  return text === quote ? [0, 0] : null;
}

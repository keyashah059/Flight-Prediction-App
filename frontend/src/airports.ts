import type { Options } from "./api";

export const airportLabel = (options: Options, code: string) =>
  `${options.airports[code]?.city ?? code} (${code})`;

/** Accepts a suggestion like "Chicago (ORD)", a bare code, or a city with only one match. */
export function findCode(options: Options, text: string, allowed: string[]): string | null {
  const typed = text.trim();
  const code = (typed.match(/\(([A-Z0-9]{3})\)$/i)?.[1] ?? typed).toUpperCase();
  if (allowed.includes(code)) return code;
  const matches = allowed.filter((c) => options.airports[c]?.city.toLowerCase() === typed.toLowerCase());
  return matches.length === 1 ? matches[0]! : null;
}

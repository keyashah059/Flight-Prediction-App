// The trip being entered, and helpers for showing times, chances and fares.
import type { Alternative, Options, Prediction, Trip } from "./api";

export type Draft = { [K in keyof Trip]: string | null };
export const emptyDraft: Draft = { origin: null, dest: null, airline: null, date: null, time: null };

export const percent = (x: number) => `${Math.round(x * 100)}%`;
export const toMinutes = (time: string) => Number(time.slice(0, 2)) * 60 + Number(time.slice(3, 5));

export function clock(time: string) {
  const hour = Number(time.slice(0, 2));
  return `${hour % 12 || 12}:${time.slice(3, 5)} ${hour < 12 ? "AM" : "PM"}`;
}

export function airlinesFor(options: Options, { origin, dest }: Draft): string[] {
  return (origin && dest && options.routes[origin]?.[dest]) || Object.keys(options.airlines);
}

/** Apply a change, then drop any choice the new route rules out. */
export function changeDraft(options: Options, old: Draft, change: Partial<Draft>): Draft {
  const next = { ...old, ...change };
  if (next.origin && next.dest && !options.routes[next.origin]?.[next.dest]) {
    if (change.dest && !change.origin) next.origin = null;
    else next.dest = null;
  }
  const flying = next.origin && next.dest ? options.routes[next.origin]?.[next.dest] : undefined;
  if (flying) {
    if (next.airline && !flying.includes(next.airline)) next.airline = null;
    if (flying.length === 1 && !("airline" in change)) next.airline = flying[0]!;
  }
  return next;
}

export type Risk = "low" | "typical" | "high";
export function risk(chance: number, average: number): Risk {
  return chance < average * 0.7 ? "low" : chance > average * 1.4 ? "high" : "typical";
}

export type SortBy = "best" | "delay" | "time" | "fare";

/** Best match: delay chance counts most, then time apart, price difference and switching airline. */
export function sortAlternatives(list: Alternative[], by: SortBy, trip: Trip, p: Prediction): Alternative[] {
  const apart = (a: Alternative) => Math.abs(toMinutes(a.time) - toMinutes(trip.time));
  const score = {
    best: (a: Alternative) =>
      a.chance * 200 + (apart(a) / 60) * 3 +
      (a.fare !== null && p.fare !== null ? (a.fare - p.fare) / 20 : 0) + (a.airline === trip.airline ? 0 : 2),
    delay: (a: Alternative) => a.chance,
    time: apart,
    fare: (a: Alternative) => a.fare ?? Infinity,
  }[by];
  const compare = (x: number, y: number) => (x === y ? 0 : x - y); // Infinity - Infinity is NaN
  return [...list].sort((a, b) => compare(score(a), score(b)) || apart(a) - apart(b));
}

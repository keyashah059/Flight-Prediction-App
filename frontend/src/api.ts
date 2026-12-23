// The shapes of the data backend/app.py sends and receives, and the two calls to it.

export interface Options {
  airports: Record<string, { city: string; name: string }>;
  routes: Record<string, Record<string, string[]>>; // origin -> destination -> airline codes
  airlines: Record<string, string>;
}

export interface Trip {
  origin: string;
  dest: string;
  airline: string;
  date: string;
  time: string;
}

export interface Weather {
  sky: string;
  temperature_f: number;
  gusts_mph: number;
}

export interface Alternative {
  airline: string;
  time: string;
  chance: number;
  fare: number | null; // average one-way fare in dollars
}

export interface Prediction {
  origin: string;
  dest: string;
  airline: string;
  chance: number;
  without_weather: number;
  average: number;
  fare: number | null;
  fare_period: string;
  schedule_month: string | null;
  alternatives: Alternative[];
  weather_used: boolean;
  weather_problem: string | null;
  origin_weather: Weather | null;
  dest_weather: Weather | null;
}

export async function getOptions(): Promise<Options> {
  const response = await fetch("/api/options");
  if (!response.ok) throw new Error("Couldn't load the airport list.");
  return response.json();
}

export async function getPrediction(trip: Trip, signal: AbortSignal): Promise<Prediction> {
  let response: Response;
  let body: unknown;
  try {
    response = await fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(trip),
      signal,
    });
    body = await response.json();
  } catch {
    throw new Error("Couldn't reach the server. Check your connection and try again.");
  }
  if (!response.ok) throw new Error((body as { error?: string }).error ?? "Something went wrong. Try again.");
  return body as Prediction;
}

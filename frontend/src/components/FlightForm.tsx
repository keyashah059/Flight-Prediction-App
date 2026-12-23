import { useMemo, type FormEvent } from "react";
import type { Options, Trip } from "../api";
import { airlinesFor, type Draft } from "../trip";
import Combobox, { type Item } from "./Combobox";
import Plane from "./Plane";

interface Props {
  options: Options | null;
  draft: Draft;
  loading: boolean;
  error: string;
  onChange: (change: Partial<Draft>) => void;
  onError: (message: string) => void;
  onSubmit: (trip: Trip) => void;
}

function today() {
  const now = new Date();
  return new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
}

function airportItems(options: Options | null, codes: string[]): Item[] {
  if (!options) return [];
  const size = (code: string) => Object.keys(options.routes[code] ?? {}).length; // busiest first
  return [...codes].sort((a, b) => size(b) - size(a) || a.localeCompare(b)).map((code) => ({
    code, label: `${options.airports[code]?.city ?? code} (${code})`, detail: options.airports[code]?.name,
  }));
}

export default function FlightForm({ options, draft, loading, error, onChange, onError, onSubmit }: Props) {
  const { origin, dest, airline, date, time } = draft;
  const origins = useMemo(() => airportItems(options, Object.keys(options?.routes ?? {})), [options]);
  const dests = useMemo(
    () => airportItems(options, Object.keys((origin ? options?.routes[origin] : options?.airports) ?? {})),
    [options, origin],
  );
  const airlines = useMemo<Item[]>(
    () => options
      ? airlinesFor(options, { ...draft, origin, dest })
          .map((code) => ({ code, label: options.airlines[code] ?? code, detail: code }))
          .sort((a, b) => a.label.localeCompare(b.label))
      : [],
    [options, origin, dest],
  );
  const canSwap = Boolean(origin && dest && options?.routes[dest]?.[origin]);

  function submit(event: FormEvent) {
    event.preventDefault();
    if (!options) return onError("Still loading airports. Try again in a moment.");
    if (!origin) return onError("Choose the airport you're flying from.");
    if (!dest) return onError("Choose where you're flying to. The list shows every nonstop from your airport.");
    if (!airline) return onError("Choose an airline that flies this route.");
    if (!date || date < today()) return onError("Choose a date from today onward.");
    if (!time) return onError("Enter your scheduled departure time.");
    onSubmit({ origin, dest, airline, date, time });
  }

  return (
    <form className="card search" onSubmit={submit} noValidate>
      <Combobox label="From" placeholder="City or airport" items={origins} value={origin}
        onChange={(code) => onChange({ origin: code })} />
      <button type="button" className="swap" disabled={!canSwap} aria-label="Swap airports"
        onClick={() => onChange({ origin: dest, dest: origin })}>
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9h15l-4-4M20 15H5l4 4" /></svg>
      </button>
      <Combobox label="To" placeholder="City or airport" items={dests} value={dest}
        onChange={(code) => onChange({ dest: code })} />
      <Combobox label="Airline" placeholder="Airline name" items={airlines} value={airline}
        onChange={(code) => onChange({ airline: code })} />
      <div className="field">
        <label htmlFor="date">Date</label>
        <input id="date" type="date" min={today()} value={date ?? ""}
          onChange={(e) => onChange({ date: e.target.value || null })} />
      </div>
      <div className="field">
        <label htmlFor="time">Departure time</label>
        <input id="time" type="time" value={time ?? ""}
          onChange={(e) => onChange({ time: e.target.value.slice(0, 5) || null })} />
      </div>
      <button className={`go ${loading ? "leaving" : ""}`} disabled={loading}>
        <span>{loading ? "Checking…" : "Check my flight"}</span>
        <Plane />
      </button>
      {error && <p className="error" role="alert">{error}</p>}
    </form>
  );
}

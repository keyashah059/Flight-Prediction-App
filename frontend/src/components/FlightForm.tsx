import { useState, type FormEvent } from "react";
import { airportLabel, findCode } from "../airports";
import type { Options, Trip } from "../api";
import AirportInput from "./AirportInput";

interface Props {
  options: Options | null;
  loading: boolean;
  error: string;
  onChange: () => void;
  onError: (message: string) => void;
  onSubmit: (trip: Trip) => void;
}

function today() {
  const now = new Date();
  return new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
}

export default function FlightForm({ options, loading, error, onChange, onError, onSubmit }: Props) {
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [chosenAirline, setChosenAirline] = useState("");
  const [date, setDate] = useState("");
  const [time, setTime] = useState("");

  const origins = Object.keys(options?.routes ?? {});
  const origin = options && findCode(options, from, origins);
  const dests = Object.keys((origin && options?.routes[origin]) || {});
  const dest = options && findCode(options, to, dests);
  const airlines = (origin && dest && options?.routes[origin]?.[dest]) || [];
  const airline = airlines.length === 1 ? airlines[0]! : airlines.includes(chosenAirline) ? chosenAirline : "";

  function update(set: (value: string) => void) {
    return (value: string) => {
      set(value);
      onChange();
    };
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    if (!options) return onError("Still loading airports. Try again in a moment.");
    if (!origin)
      return onError("We don't recognize the departure airport. Pick one from the list or type its 3-letter code.");
    if (!dest)
      return onError(`We don't have nonstop flights from ${airportLabel(options, origin)} to that airport. Pick one from the list.`);
    onSubmit({ origin, dest, airline, date, time: time.slice(0, 5) });
  }

  return (
    <form onSubmit={submit}>
      <div className="pair">
        <AirportInput label="From" value={from} codes={origins} options={options} onChange={update(setFrom)} />
        <AirportInput label="To" value={to} codes={origin ? dests : Object.keys(options?.airports ?? {})}
          options={options} onChange={update(setTo)} />
      </div>
      <label>
        Airline
        <select value={airline} onChange={(e) => update(setChosenAirline)(e.target.value)}
          disabled={!airlines.length} required>
          {airlines.length !== 1 && (
            <option value="">{airlines.length ? "Choose an airline" : "Choose airports first"}</option>
          )}
          {airlines.map((code) => <option key={code} value={code}>{options?.airlines[code] ?? code}</option>)}
        </select>
      </label>
      <div className="pair">
        <label>
          Date
          <input type="date" min={today()} value={date} onChange={(e) => update(setDate)(e.target.value)} required />
        </label>
        <label>
          Scheduled departure
          <input type="time" value={time} onChange={(e) => update(setTime)(e.target.value)} required />
        </label>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      <button disabled={loading}>{loading ? "Checking the forecast…" : "Check my flight"}</button>
    </form>
  );
}

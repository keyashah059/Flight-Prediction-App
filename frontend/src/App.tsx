import { useEffect, useRef, useState } from "react";
import { getOptions, getPrediction, type Alternative, type Options, type Prediction, type Trip } from "./api";
import Alternatives from "./components/Alternatives";
import FlightForm from "./components/FlightForm";
import ResultCard from "./components/ResultCard";
import Sky from "./components/Sky";
import { changeDraft, emptyDraft, type Draft } from "./trip";

export default function App() {
  const [options, setOptions] = useState<Options | null>(null);
  const [draft, setDraft] = useState<Draft>(emptyDraft);
  const [result, setResult] = useState<{ id: number; trip: Trip; prediction: Prediction } | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const request = useRef<AbortController | null>(null);
  const searches = useRef(0);

  useEffect(() => {
    getOptions()
      .then(setOptions)
      .catch(() => setError("Couldn't load the airport list. Refresh the page to try again."));
  }, []);

  // Editing the trip clears the old answer and cancels any request still running.
  function edit(change: Partial<Draft>) {
    if (!options) return;
    request.current?.abort();
    setLoading(false);
    setResult(null);
    setError("");
    setDraft((old) => changeDraft(options, old, change));
  }

  async function check(trip: Trip) {
    request.current?.abort();
    const current = new AbortController();
    request.current = current;
    setError("");
    setLoading(true);
    try {
      const prediction = await getPrediction(trip, current.signal);
      if (!current.signal.aborted) setResult({ id: ++searches.current, trip, prediction });
    } catch (e) {
      if (current.signal.aborted) return;
      setResult(null);
      setError((e as Error).message);
    } finally {
      if (!current.signal.aborted) setLoading(false);
    }
  }

  function pick(flight: Alternative) {
    if (!result) return;
    const trip = { ...result.trip, airline: flight.airline, time: flight.time };
    setDraft(trip);
    check(trip);
  }

  return (
    <>
      <Sky />
      <main>
        <header>
          <h1>Will my flight be late?</h1>
          <p>Check a nonstop US flight, then compare it with others that day.</p>
        </header>
        <FlightForm options={options} draft={draft} loading={loading} error={error}
          onChange={edit} onError={setError} onSubmit={check} />
        <div className="columns" aria-live="polite">
          {options && result && (
            <>
              <ResultCard key={`r${result.id}`} options={options} {...result} />
              <Alternatives key={`${result.trip.origin}${result.trip.dest}${result.trip.date}`} options={options}
                {...result} onPick={pick} />
            </>
          )}
        </div>
        <footer>
          Estimates from past US flights, not live flight status. Cancellations aren't included, so check with your
          airline. Weather data by <a href="https://open-meteo.com/">Open-Meteo.com</a>. Flight records and fares from
          the US Bureau of Transportation Statistics.
        </footer>
      </main>
    </>
  );
}

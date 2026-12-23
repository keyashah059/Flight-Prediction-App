import { useEffect, useRef, useState } from "react";
import { getOptions, getPrediction, type Options, type Prediction, type Trip } from "./api";
import FlightForm from "./components/FlightForm";
import ResultCard from "./components/ResultCard";

export default function App() {
  const [options, setOptions] = useState<Options | null>(null);
  const [result, setResult] = useState<{ trip: Trip; prediction: Prediction } | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const request = useRef<AbortController | null>(null);

  useEffect(() => {
    getOptions()
      .then(setOptions)
      .catch(() => setError("Couldn't load the airport list. Refresh the page to try again."));
  }, []);

  // Changing the trip clears the old answer and cancels any request still running.
  function reset() {
    request.current?.abort();
    setLoading(false);
    setResult(null);
    if (options) setError("");
  }

  async function check(trip: Trip) {
    reset();
    const current = new AbortController();
    request.current = current;
    setLoading(true);
    try {
      const prediction = await getPrediction(trip, current.signal);
      if (!current.signal.aborted) setResult({ trip, prediction });
    } catch (e) {
      if (!current.signal.aborted) setError((e as Error).message);
    } finally {
      if (!current.signal.aborted) setLoading(false);
    }
  }

  return (
    <main>
      <header>
        <h1>Will my flight be late?</h1>
        <p>Enter a nonstop US flight to see its chance of arriving 15 or more minutes late.</p>
      </header>
      <FlightForm options={options} loading={loading} error={error} onChange={reset} onError={setError} onSubmit={check} />
      <div aria-live="polite">
        {options && result && <ResultCard options={options} {...result} />}
      </div>
      <footer>
        An estimate from past US flights, not a live flight status. Cancellations aren't included, so check with your
        airline. Weather data by <a href="https://open-meteo.com/">Open-Meteo.com</a>. Flight records from the US Bureau
        of Transportation Statistics.
      </footer>
    </main>
  );
}

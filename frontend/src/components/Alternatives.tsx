import { useState } from "react";
import type { Alternative, Options, Prediction, Trip } from "../api";
import { clock, percent, risk, sortAlternatives, toMinutes, type SortBy } from "../trip";

const SORTS: [SortBy, string][] = [
  ["best", "Best match"], ["delay", "Fewest delays"], ["time", "Closest time"], ["fare", "Lowest price"],
];
const FIRST_SHOWN = 5;

function timeApart(a: Alternative, trip: Trip) {
  const gap = toMinutes(a.time) - toMinutes(trip.time);
  if (!gap) return "Same time";
  const hours = Math.floor(Math.abs(gap) / 60);
  const rest = Math.abs(gap) % 60;
  return `${hours ? `${hours}h ` : ""}${rest ? `${rest}m ` : ""}${gap > 0 ? "later" : "earlier"}`;
}

function delayDifference(a: Alternative, p: Prediction) {
  const points = Math.round(a.chance * 100) - Math.round(p.chance * 100);
  if (!points) return { text: "Same delay chance as yours", better: false };
  const size = `${Math.abs(points)} point${Math.abs(points) === 1 ? "" : "s"}`;
  return { text: `${size} ${points < 0 ? "lower" : "higher"} than yours`, better: points < 0 };
}

interface Props {
  options: Options;
  trip: Trip;
  prediction: Prediction;
  onPick: (flight: Alternative) => void;
}

export default function Alternatives({ options, trip, prediction: p, onPick }: Props) {
  const [sort, setSort] = useState<SortBy>("best");
  const [all, setAll] = useState(false);
  const sorted = sortAlternatives(p.alternatives, sort, trip, p);

  if (!sorted.length)
    return (
      <section className="card others">
        <h2>Similar flights</h2>
        <p className="soft">We didn't find other nonstops that usually fly {p.origin} to {p.dest} on this day.</p>
      </section>
    );
  return (
    <section className="card others">
      <h2>Similar flights</h2>
      <p className="soft">Same route and day. Pick one to see its full forecast.</p>
      <div className="sorts" role="group" aria-label="Sort similar flights">
        {SORTS.map(([key, name]) => (
          <button key={key} type="button" aria-pressed={sort === key} onClick={() => setSort(key)}>{name}</button>
        ))}
      </div>
      <ul>
        {sorted.slice(0, all ? undefined : FIRST_SHOWN).map((a, i) => {
          const difference = delayDifference(a, p);
          return (
            <li key={`${a.airline}${a.time}`} style={{ animationDelay: `${Math.min(i, 8) * 60}ms` }}>
              <button type="button" className="option" onClick={() => onPick(a)}>
                <span className="when"><strong>{clock(a.time)}</strong><small>{timeApart(a, trip)}</small></span>
                <span className="who">
                  <strong>{options.airlines[a.airline] ?? a.airline}</strong>
                  <small className={difference.better ? "better" : ""}>{difference.text}</small>
                </span>
                <span className="cost">
                  <strong>{a.fare === null ? "–" : `$${a.fare}`}</strong>
                  <small>{a.fare === null ? "no price data" : "usual price"}</small>
                </span>
                <span className={`late ${risk(a.chance, p.average)}`}>
                  <strong>{percent(a.chance)}</strong><small>late</small>
                </span>
              </button>
            </li>
          );
        })}
      </ul>
      {sorted.length > FIRST_SHOWN && (
        <button type="button" className="more" onClick={() => setAll(!all)}>
          {all ? "Show fewer" : `Show all ${sorted.length} flights`}
        </button>
      )}
      <p className="soft small">
        Times are from {p.schedule_month} flight records, so confirm them with the airline. Prices are the average
        one-way fare paid from {p.fare_period}, not what's on sale now.
      </p>
    </section>
  );
}

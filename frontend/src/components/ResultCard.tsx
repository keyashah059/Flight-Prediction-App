import { useEffect, useRef } from "react";
import type { Options, Prediction, Trip } from "../api";
import WeatherPanel from "./WeatherPanel";

const percent = (x: number) => `${Math.round(x * 100)}%`;

function verdict(chance: number, average: number) {
  if (chance < average * 0.7) return "Less likely to be late than a typical flight.";
  if (chance > average * 1.4) return "More likely to be late than a typical flight. Leave extra time for connections.";
  return "About as likely to be late as a typical flight.";
}

interface Props {
  options: Options;
  trip: Trip;
  prediction: Prediction;
}

export default function ResultCard({ options, trip, prediction: p }: Props) {
  const card = useRef<HTMLElement>(null);
  useEffect(() => card.current?.scrollIntoView({ block: "nearest" }), [p]);

  const day = new Date(`${trip.date}T12:00`).toLocaleDateString("en-US", {
    weekday: "short", month: "short", day: "numeric",
  });
  return (
    <section className="result" ref={card}>
      <p className="soft">{options.airlines[p.airline] ?? p.airline}, {p.origin} to {p.dest}, {day}</p>
      <p className="chance">{percent(p.chance)}</p>
      <p className="verdict">{verdict(p.chance, p.average)}</p>
      <div className="scale" aria-hidden="true">
        <div className="fill" style={{ width: percent(p.chance) }} />
        <div className="mark" style={{ left: percent(p.average) }} />
      </div>
      <p className="soft">The line marks a typical flight, {percent(p.average)}.</p>
      {p.weather_used ? (
        <>
          <div className="pair weather">
            <WeatherPanel title={`${p.origin} at departure`} weather={p.origin_weather} />
            <WeatherPanel title={`${p.dest} at arrival`} weather={p.dest_weather} />
          </div>
          <p className="soft">
            Without the weather forecast, this would be {percent(p.without_weather)}. Check again closer to your flight,
            since forecasts change.
          </p>
        </>
      ) : (
        <p className="soft note">Weather isn't included because {p.weather_problem}.</p>
      )}
    </section>
  );
}

import { useEffect, useRef } from "react";
import type { Options, Prediction, Trip } from "../api";
import { prefersStill, useCountUp } from "../motion";
import { clock, percent, risk } from "../trip";
import FlightPath from "./FlightPath";
import WeatherPanel from "./WeatherPanel";

const VERDICT = {
  low: "Less likely to be late than a typical flight.",
  typical: "About as likely to be late as a typical flight.",
  high: "More likely to be late than a typical flight. Leave extra time for connections.",
};

interface Props {
  options: Options;
  trip: Trip;
  prediction: Prediction;
}

export default function ResultCard({ options, trip, prediction: p }: Props) {
  const card = useRef<HTMLElement>(null);
  const shown = useCountUp(p.chance);
  const level = risk(p.chance, p.average);
  useEffect(() => {
    card.current?.scrollIntoView({ block: "nearest", behavior: prefersStill() ? "auto" : "smooth" });
  }, [p]);

  const day = new Date(`${trip.date}T12:00`).toLocaleDateString("en-US", {
    weekday: "short", month: "short", day: "numeric",
  });
  return (
    <section className="card result" ref={card}>
      <p className="soft">{options.airlines[p.airline] ?? p.airline}, {day} at {clock(trip.time)}</p>
      <FlightPath origin={p.origin} dest={p.dest} risk={level} />
      <p className={`chance ${level}`} aria-hidden="true">{percent(shown)}</p>
      <p className="srOnly">{percent(p.chance)} chance of arriving 15 or more minutes late.</p>
      <p className="soft" aria-hidden="true">chance of arriving 15+ minutes late</p>
      <p className="verdict">{VERDICT[level]}</p>
      <div className="scale" aria-hidden="true">
        <div className={`fill ${level}`} style={{ width: percent(shown) }} />
        <div className="mark" style={{ left: percent(p.average) }} />
      </div>
      <p className="soft">The line marks a typical flight, {percent(p.average)}.</p>
      {p.fare !== null && <p className="fare">Usually about <strong>${p.fare}</strong> one way on this airline.</p>}
      {p.weather_used ? (
        <>
          <div className="weather">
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

import type { Weather } from "../api";

export default function WeatherPanel({ title, weather }: { title: string; weather: Weather | null }) {
  return (
    <div>
      <h3>{title}</h3>
      <p className="conditions">{weather?.sky ?? "No forecast"}</p>
      {weather && <p>{weather.temperature_f}°F, gusts to {weather.gusts_mph} mph</p>}
    </div>
  );
}

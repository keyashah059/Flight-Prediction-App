import type { Weather } from "../api";

export default function WeatherPanel({ title, weather }: { title: string; weather: Weather | null }) {
  return (
    <div>
      <h2>{title}</h2>
      <p className="sky">{weather?.sky ?? "No forecast"}</p>
      {weather && <p>{weather.temperature_f}°F, gusts to {weather.gusts_mph} mph</p>}
    </div>
  );
}

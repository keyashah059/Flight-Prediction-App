"""Step 4: predict the chance that a flight arrives 15+ minutes late.

Run with no options to be asked for each detail, or:
  python prediction/predict.py --origin JFK --dest LAX --airline DL --date 2026-12-28 --time 17:30
The web app (backend/app.py) uses the same predict() function.
"""
import argparse
import time as clock
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import joblib
import pandas as pd

from features import make_features
from weather import FORECAST_DAYS, add_weather, fetch

AIRLINES = {"AA": "American", "AS": "Alaska", "B6": "JetBlue", "DL": "Delta", "F9": "Frontier",
            "G4": "Allegiant", "HA": "Hawaiian", "MQ": "Envoy (American Eagle)", "NK": "Spirit",
            "OH": "PSA (American Eagle)", "OO": "SkyWest", "UA": "United", "WN": "Southwest",
            "YX": "Republic", "9E": "Endeavor (Delta Connection)"}
KEEP_SECONDS = 1800  # reuse a downloaded forecast for half an hour
_forecasts = {}


def label(code):
    return f"{code} ({AIRLINES[code]})" if code in AIRLINES else code


def load_model():
    file = Path(__file__).parent / "model.joblib"
    if not file.exists():
        raise SystemExit("No model yet. Run download_data.py, download_weather.py, then train.py.")
    saved = joblib.load(file)
    if "weather_model" not in saved:
        raise SystemExit("This model was made before weather was added. Run download_weather.py, then train.py.")
    return saved


def airport_weather(place, date, past):
    key = (place["lat"], place["lon"], date, past)
    for old in [k for k, (when, _) in list(_forecasts.items()) if clock.time() - when > KEEP_SECONDS]:
        _forecasts.pop(old, None)
    if key not in _forecasts:
        table, _ = fetch(place["lat"], place["lon"], f"{date:%Y-%m-%d}",
                         f"{date + pd.Timedelta(days=1):%Y-%m-%d}", past, timeout=20)
        _forecasts[key] = (clock.time(), table)
        return table
    return _forecasts[key][1]


def forecast(flight, places):
    """The flight with forecast weather added, or None and the reason there isn't any."""
    codes = [flight["Origin"].iloc[0], flight["Dest"].iloc[0]]
    for code in codes:
        if code not in places:
            return None, f"we don't have a location for {code}"
    date = flight["FlightDate"].iloc[0]
    today = pd.Timestamp.now(tz=places[codes[0]]["timezone"]).tz_localize(None).normalize()
    days_away = (date - today).days
    if days_away > FORECAST_DAYS - 2:  # the flight may land a day later
        return None, f"forecasts only reach {FORECAST_DAYS - 2} days ahead"
    try:
        with ThreadPoolExecutor(2) as pool:
            tables = list(pool.map(lambda c: airport_weather(places[c], date, days_away < -1), codes))
    except (OSError, ValueError):
        return None, "the weather service didn't respond"
    return add_weather(flight, dict(zip(codes, tables)), {c: places[c]["timezone"] for c in codes}), None


def describe(flight, place):
    """Forecast at one end of the trip, in US units, or None if it's missing."""
    get = lambda name: flight[f"{place}_{name}"].iloc[0]
    if pd.isna(get("temperature_2m")) or pd.isna(get("weather_code")) or pd.isna(get("wind_gusts_10m")):
        return None
    code = get("weather_code")
    sky = ("Thunderstorms" if code >= 95 else "Snow" if code in (71, 73, 75, 77, 85, 86)
           else "Freezing rain" if code in (56, 57, 66, 67) else "Rain" if code >= 51
           else "Fog" if code in (45, 48) else "Cloudy" if code == 3 else "Mostly clear")
    return {"sky": sky, "temperature_f": round(float(get("temperature_2m")) * 9 / 5 + 32),
            "gusts_mph": round(float(get("wind_gusts_10m")) / 1.609)}


def predict(saved, origin, dest, airline, date, time):
    """Returns a dict of results. Raises ValueError with a readable message for bad input."""
    origin, dest, airline = (str(x).strip().upper() for x in (origin, dest, airline))
    route = (origin, dest)
    if route not in saved["distance"]:
        raise ValueError(f"No nonstop US flights from {origin} to {dest} in the data. Check the airport codes.")
    choices = saved["airlines"][route]
    if airline not in choices:
        raise ValueError(f"{airline} isn't in the data for this route. Options: {', '.join(map(label, choices))}")
    try:
        when = datetime.strptime(f"{date} {time}", "%Y-%m-%d %H:%M")
        if not 2022 <= when.year <= 2100:
            raise ValueError
    except ValueError:
        raise ValueError("Use a date like 2026-12-28 and a 24-hour time like 17:30.") from None

    flight = pd.DataFrame([{
        "FlightDate": pd.Timestamp(when).normalize(), "Reporting_Airline": airline, "Origin": origin,
        "Dest": dest, "CRSDepTime": when.hour * 100 + when.minute, "Distance": saved["distance"][route]}])
    usual = chance = float(saved["model"].predict_proba(make_features(flight))[0, 1])
    with_weather, problem = forecast(flight, saved["places"])
    result = {"weather_used": False, "weather_problem": problem, "origin_weather": None, "dest_weather": None}
    if not problem:
        result["origin_weather"] = describe(with_weather, "Origin")
        result["dest_weather"] = describe(with_weather, "Dest")
        result["weather_used"] = True
        chance = float(saved["weather_model"].predict_proba(make_features(with_weather, weather=True))[0, 1])
    return {"origin": origin, "dest": dest, "airline": airline, "chance": chance, "without_weather": usual,
            "average": float(saved["average"]), **result}


def main():
    parser = argparse.ArgumentParser(description="Predict the chance a US flight arrives 15+ minutes late.")
    for name in ["origin", "dest", "airline", "date", "time"]:
        parser.add_argument(f"--{name}")
    args = parser.parse_args()
    saved = load_model()

    origin = (args.origin or input("From airport (e.g. JFK): ")).strip().upper()
    dest = (args.dest or input("To airport (e.g. LAX): ")).strip().upper()
    options = ", ".join(map(label, saved["airlines"].get((origin, dest), [])))
    if not options:
        raise SystemExit(f"No nonstop US flights from {origin} to {dest} in the data. Check the airport codes.")
    airline = args.airline or input(f"Airline [{options}]: ")
    date = (args.date or input("Date (YYYY-MM-DD): ")).strip()
    time = (args.time or input("Departure time, 24-hour (e.g. 17:30): ")).strip()
    try:
        r = predict(saved, origin, dest, airline, date, time)
    except ValueError as e:
        raise SystemExit(str(e))

    print(f"\n{label(r['airline'])} {origin} to {dest}, {date}, {time}")
    print(f"Chance of arriving 15+ minutes late: {r['chance']:.0%}  (average flight: {r['average']:.0%})")
    if not r["weather_used"]:
        print(f"Weather not included: {r['weather_problem']}.")
        return
    print(f"Without the forecast it would be {r['without_weather']:.0%}.")
    for code, when, w in ((origin, "departure", r["origin_weather"]), (dest, "arrival", r["dest_weather"])):
        text = f"{w['sky']}, {w['temperature_f']}F, gusts {w['gusts_mph']} mph" if w else "not available"
        print(f"  {code} at {when}: {text}")
    print("Weather data by Open-Meteo.com")


if __name__ == "__main__":
    main()

"""Step 5: predict the chance that a flight arrives 15+ minutes late.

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
from weather import FORECAST_DAYS, RENAMED, add_weather, fetch

AIRLINES = {"AA": "American", "AS": "Alaska", "B6": "JetBlue", "DL": "Delta", "F9": "Frontier",
            "G4": "Allegiant", "HA": "Hawaiian", "MQ": "Envoy (American Eagle)", "NK": "Spirit",
            "OH": "PSA (American Eagle)", "OO": "SkyWest", "UA": "United", "WN": "Southwest",
            "YX": "Republic", "9E": "Endeavor (Delta Connection)"}
SAME_FLIGHT_MINUTES = 10  # listings this close on one airline are treated as the same flight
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
    catalog = file.with_name("catalog.joblib")
    if not catalog.exists():
        raise SystemExit("No flight catalog yet. Run build_catalog.py.")
    saved.update(joblib.load(catalog))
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


def minutes(hhmm):
    return hhmm // 100 * 60 + hhmm % 100


def other_flights(saved, route, airline, when):
    """Other nonstop departures that usually run on this route and weekday, as (airline, hhmm)."""
    zone = saved["places"].get(route[0], {}).get("timezone")
    now = pd.Timestamp.now(tz=zone).tz_localize(None)
    found, taken = [], [(airline, when.hour * 60 + when.minute)]
    listed = saved["schedule"].get(route, [])
    for code, hhmm, days in sorted(listed, key=lambda f: (-len(f[2]), f[1])):  # most regular first
        at = minutes(hhmm) % 1440
        departs = pd.Timestamp(when).normalize() + pd.Timedelta(minutes=at)
        gone = departs.date() == now.date() and departs <= now
        repeat = any(code == c and abs(at - t) <= SAME_FLIGHT_MINUTES for c, t in taken)
        if when.weekday() in days and not gone and not repeat:
            taken.append((code, at))
            found.append((code, at // 60 * 100 + at % 60))
    return sorted(found, key=lambda f: f[1])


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
    origin, dest = RENAMED.get(origin, origin), RENAMED.get(dest, dest)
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

    # The first row is the flight asked about; the rest are the alternatives
    others = other_flights(saved, route, airline, when)
    flight = pd.DataFrame([{
        "FlightDate": pd.Timestamp(when).normalize(), "Reporting_Airline": code, "Origin": origin,
        "Dest": dest, "CRSDepTime": hhmm, "Distance": saved["distance"][route]}
        for code, hhmm in [(airline, when.hour * 100 + when.minute)] + others])
    usual = chances = saved["model"].predict_proba(make_features(flight))[:, 1]
    with_weather, problem = forecast(flight, saved["places"])
    result = {"weather_used": False, "weather_problem": problem, "origin_weather": None, "dest_weather": None}
    if not problem:
        result["origin_weather"] = describe(with_weather, "Origin")
        result["dest_weather"] = describe(with_weather, "Dest")
        result["weather_used"] = True
        chances = saved["weather_model"].predict_proba(make_features(with_weather, weather=True))[:, 1]
    fare = lambda code: saved["fares"].get((origin, dest, code))
    alternatives = [{"airline": code, "time": f"{hhmm // 100:02d}:{hhmm % 100:02d}", "chance": float(c),
                     "fare": fare(code)} for (code, hhmm), c in zip(others, chances[1:])]
    return {"origin": origin, "dest": dest, "airline": airline, "chance": float(chances[0]),
            "without_weather": float(usual[0]), "average": float(saved["average"]), "fare": fare(airline),
            "fare_period": saved["fare_period"], "schedule_month": saved["schedule_month"].get(route),
            "alternatives": alternatives, **result}


def main():
    parser = argparse.ArgumentParser(description="Predict the chance a US flight arrives 15+ minutes late.")
    for name in ["origin", "dest", "airline", "date", "time"]:
        parser.add_argument(f"--{name}")
    args = parser.parse_args()
    saved = load_model()

    origin = (args.origin or input("From airport (e.g. JFK): ")).strip().upper()
    dest = (args.dest or input("To airport (e.g. LAX): ")).strip().upper()
    origin, dest = RENAMED.get(origin, origin), RENAMED.get(dest, dest)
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

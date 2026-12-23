"""Gets hourly weather from Open-Meteo and matches it to flights.

Shared by download_weather.py, train.py and predict.py. Weather data by Open-Meteo.com (CC BY 4.0).
Training uses archived *forecasts*, not measurements, because a forecast is all you have
when predicting a future flight.
"""
import json
import urllib.parse
import urllib.request

import pandas as pd

PAST = "https://historical-forecast-api.open-meteo.com/v1/forecast"
FUTURE = "https://api.open-meteo.com/v1/forecast"
RENAMED = {"PBI": "DJT"}  # airports whose code changed: old code -> new code
FORECAST_DAYS = 16  # how far ahead forecasts go, counting today

VARIABLES = ["temperature_2m", "precipitation", "snowfall", "cloud_cover_low", "wind_speed_10m",
             "wind_gusts_10m", "visibility", "cape", "weather_code"]  # cape = thunderstorm energy
WEATHER = [f"{place}_{v}" for place in ("Origin", "Dest") for v in VARIABLES]


def request(url, timeout=300, **params):
    with urllib.request.urlopen(url + "?" + urllib.parse.urlencode(params, safe=","), timeout=timeout) as r:
        return json.load(r)


def fetch(lat, lon, start, end, past, timeout=300):
    """Hourly weather for one place, indexed by UTC time, plus the place's time zone."""
    reply = request(PAST if past else FUTURE, timeout, latitude=lat, longitude=lon, start_date=start, end_date=end,
                    hourly=",".join(VARIABLES), timezone="auto", timeformat="unixtime")
    hourly = pd.DataFrame(reply["hourly"])
    hourly.index = pd.to_datetime(hourly.pop("time"), unit="s")
    return hourly.astype("float32"), reply["timezone"]


def add_weather(df, weather, timezones):
    """Add forecast weather at the origin at departure, and at the destination at arrival.

    weather: {airport: hourly table}. timezones: {airport: name}. Unknown airports get blanks.
    """
    minutes = df["CRSDepTime"] // 100 * 60 + df["CRSDepTime"] % 100
    local = df["FlightDate"] + pd.to_timedelta(minutes, unit="m")
    departs = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")
    for zone, times in local.groupby(df["Origin"].map(timezones)):
        departs[times.index] = (times.dt.tz_localize(zone, ambiguous="NaT", nonexistent="shift_forward")
                                .dt.tz_convert("UTC").dt.tz_localize(None))
    # Estimated flight length: 40 minutes of taxi/climb/descent plus cruising at 480 mph
    arrives = departs + pd.to_timedelta(40 + df["Distance"] / 8, unit="m")

    table = pd.concat(weather, names=["airport", "time"])
    parts = [df]
    for place, when in (("Origin", departs), ("Dest", arrives)):
        keys = pd.MultiIndex.from_arrays([df[place], when.dt.round("h")])
        found = table[VARIABLES].reindex(keys)
        parts.append(found.set_axis(df.index).add_prefix(f"{place}_"))
    return pd.concat(parts, axis=1)

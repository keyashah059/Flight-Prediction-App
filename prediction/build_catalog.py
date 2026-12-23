"""Step 4: build the list of flights and typical fares that the app suggests from.

Departure times come from the newest month of flight records that has each route.
Fares are what passengers paid on average in the US ticket survey (DB1B), not live prices.
"""
import tempfile
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import joblib
import pandas as pd

from download_data import DATA
from weather import RENAMED

FARE_URL = ("https://transtats.bts.gov/PREZIP/Origin_and_Destination_Survey_DB1BMarket_{}.zip")
QUARTERS = ["2024_3", "2024_4", "2025_1", "2025_2"]  # the newest year published
FARE_PERIOD = "July 2024 to June 2025"
MONTHS_BACK = 12        # look this far back for routes that don't run all year
MIN_PASSENGERS = 30     # fewer survey passengers than this is too few for a fair average
ROUTE = ["Origin", "Dest"]


def quarter_fares(quarter):
    """Passengers and total fares per route and airline, for nonstop trips in one quarter."""
    out = DATA / "fares" / f"{quarter}.pkl"
    if out.exists():
        return pd.read_pickle(out)
    with tempfile.TemporaryFile() as f:
        with urllib.request.urlopen(FARE_URL.format(quarter), timeout=300) as r:
            while chunk := r.read(1 << 20):
                f.write(chunk)
        archive = zipfile.ZipFile(f)
        name = next(n for n in archive.namelist() if n.lower().endswith(".csv"))
        columns = ROUTE + ["OpCarrier", "MktCoupons", "Passengers", "MktFare"]
        parts = []
        with archive.open(name) as csv:
            for df in pd.read_csv(csv, usecols=columns, chunksize=1_000_000):
                # Very low fares are mostly award tickets; very high ones are mostly errors
                df = df[(df["MktCoupons"] == 1) & df["MktFare"].between(20, 3000)]
                df = df.assign(Paid=df["MktFare"] * df["Passengers"])
                parts.append(df.groupby(ROUTE + ["OpCarrier"])[["Passengers", "Paid"]].sum())
    total = pd.concat(parts).groupby(level=[0, 1, 2]).sum()
    out.parent.mkdir(exist_ok=True)
    total.to_pickle(out)
    print(f"{quarter}: {len(total):,} fares", flush=True)
    return total


def build_fares():
    """{(origin, dest, airline): average one-way fare in dollars}"""
    with ThreadPoolExecutor(4) as pool:
        total = pd.concat(pool.map(quarter_fares, QUARTERS)).reset_index()
    total[ROUTE] = total[ROUTE].replace(RENAMED)
    total = total.groupby(ROUTE + ["OpCarrier"])[["Passengers", "Paid"]].sum()
    total = total[total["Passengers"] >= MIN_PASSENGERS]
    return (total["Paid"] / total["Passengers"]).round().astype(int).to_dict()


def build_schedule():
    """{(origin, dest): [(airline, hhmm, weekdays it runs)]}, plus the month each route came from."""
    schedule, months = {}, {}
    for file in sorted(DATA.glob("*.pkl"), reverse=True)[:MONTHS_BACK]:
        df = pd.read_pickle(file)
        df[ROUTE] = df[ROUTE].replace(RENAMED)
        df["Weekday"] = df["FlightDate"].dt.dayofweek
        counts = df.groupby(ROUTE + ["Reporting_Airline", "CRSDepTime", "Weekday"]).size()
        counts = counts[counts >= 2]  # ignore one-off flights
        found = {}
        for (origin, dest, airline, time, weekday), _ in counts.items():
            if (origin, dest) not in schedule:
                found.setdefault((origin, dest), {}).setdefault((airline, int(time)), []).append(weekday)
        for route, flights in found.items():
            schedule[route] = [(airline, time, days) for (airline, time), days in flights.items()]
            months[route] = pd.Period(file.stem).strftime("%B %Y")
    return schedule, months


if __name__ == "__main__":
    schedule, months = build_schedule()
    fares = build_fares()
    joblib.dump({"schedule": schedule, "schedule_month": months, "fares": fares, "fare_period": FARE_PERIOD},
                Path(__file__).parent / "catalog.joblib", compress=3)
    flights = [(o, d, a) for (o, d), items in schedule.items() for a, _, _ in items]
    print(f"{len(schedule):,} routes, {len(flights):,} departures, "
          f"{sum(f in fares for f in flights) / len(flights):.0%} with a typical fare")

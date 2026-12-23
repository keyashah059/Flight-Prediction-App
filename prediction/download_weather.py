"""Step 2: download past weather forecasts for the busiest airports (about 10 minutes).

Safe to stop and rerun: airports already downloaded are skipped.
"""
import json
import time
import urllib.error
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from download_data import DATA, FIRST, LAST
from weather import FUTURE, fetch, request

AIRPORTS_URL = "https://davidmegginson.github.io/ourairports-data/airports.csv"
FOLDER = DATA / "weather"
BUSIEST = 80            # the free limit is 5,000 calls an hour, and an airport uses about 52
SECONDS_APART = 6       # spacing between airports, to stay under 600 calls a minute


def patiently(call, *args, **kwargs):
    """Retry when the per-minute limit or a network hiccup gets in the way."""
    for attempt in range(4):
        try:
            return call(*args, **kwargs)
        except urllib.error.HTTPError as e:
            reason = e.read().decode(errors="replace")
            if e.code < 500 and "inutely" not in reason:
                raise RuntimeError(f"Open-Meteo refused: {reason}")
        except OSError as e:
            reason = str(e)
        time.sleep(61)
    raise RuntimeError(f"Gave up after 4 tries: {reason}")


def locate(codes):
    """Location and time zone of every airport, saved to airports.json."""
    out = FOLDER / "airports.json"
    if out.exists() and set(codes) <= set(json.loads(out.read_text())):
        return json.loads(out.read_text())
    table = pd.read_csv(AIRPORTS_URL, keep_default_na=False)
    table = table[table["type"] != "closed"]
    # An airport whose code changed (PBI became DJT) is still listed under its old "K" + code
    old = table["ident"].str[1:].where(table["ident"].str.match(r"K[A-Z]{3}$"))
    renamed = old.isin(set(codes) - set(table["iata_code"]))
    table["iata_code"] = table["iata_code"].mask(renamed, old)
    table = table[table["iata_code"].isin(codes)].drop_duplicates("iata_code").set_index("iata_code")
    print("No location found for:", sorted(set(codes) - set(table.index)) or "none")
    places = {}
    for i in range(0, len(table), 50):
        part = table.iloc[i:i + 50]
        lats, lons = part["latitude_deg"].astype(float), part["longitude_deg"].astype(float)
        replies = patiently(request, FUTURE, latitude=",".join(map(str, lats)),
                            longitude=",".join(map(str, lons)), current="temperature_2m", timezone="auto")
        for code, reply in zip(part.index, replies):
            places[code] = {"lat": lats[code], "lon": lons[code], "timezone": reply["timezone"],
                            "name": part["name"][code], "city": part["municipality"][code]}
    out.write_text(json.dumps(places))
    return places


def download_airport(code, place):
    out = FOLDER / f"{code}.pkl"
    start = pd.Period(FIRST).start_time
    end = pd.Period(LAST).end_time.normalize() + pd.Timedelta(days=1)  # late flights land the next day
    hourly, _ = patiently(fetch, place["lat"], place["lon"], f"{start:%Y-%m-%d}", f"{end:%Y-%m-%d}", past=True)
    tmp = out.with_suffix(".tmp")
    hourly.to_pickle(tmp)
    tmp.rename(out)
    print(f"{code}: {len(hourly):,} hours", flush=True)


def covered(code):
    """Is this airport already downloaded for all the chosen months?"""
    file = FOLDER / f"{code}.pkl"
    if not file.exists():
        return False
    times = pd.read_pickle(file).index
    slack = pd.Timedelta(days=1)
    return times.min() <= pd.Period(FIRST).start_time + slack and times.max() >= pd.Period(LAST).end_time


if __name__ == "__main__":
    FOLDER.mkdir(parents=True, exist_ok=True)
    flights = pd.concat([pd.read_pickle(f)[["Origin", "Dest"]] for f in sorted(DATA.glob("*.pkl"))])
    traffic = pd.concat([flights["Origin"], flights["Dest"]]).value_counts()
    places = locate(list(traffic.index))
    todo = [c for c in traffic.index[:BUSIEST] if c in places and not covered(c)]
    print(f"{len(todo)} airports to download")
    with ThreadPoolExecutor(4) as pool:
        jobs = []
        for code in todo:
            jobs.append(pool.submit(download_airport, code, places[code]))
            time.sleep(SECONDS_APART)
            if any(j.done() and j.exception() for j in jobs):
                break  # most likely the hourly or daily limit
        errors = [j.exception() for j in jobs if j.exception()]
    if errors:
        raise SystemExit(f"{errors[0]}\nStopped early. Rerun later to continue where this left off.")
    print("Done")

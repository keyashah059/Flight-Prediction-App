"""Step 1: download monthly flight records from the US Bureau of Transportation Statistics."""
import io
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent.parent / "data"
URL = ("https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_"
       "On_Time_Performance_1987_present_{year}_{month}.zip")
FIRST, LAST = "2024-10", "2026-09"  # change these to use other months

COLUMNS = ["FlightDate", "Reporting_Airline", "Origin", "Dest", "CRSDepTime",
           "Distance", "ArrDel15", "Cancelled", "Diverted"]


def download_month(year, month):
    out = DATA / f"{year}-{month:02d}.pkl"
    if out.exists():
        print(f"{out.stem}: already downloaded")
        return
    with urllib.request.urlopen(URL.format(year=year, month=month), timeout=300) as r:
        archive = zipfile.ZipFile(io.BytesIO(r.read()))
    csv_name = next(n for n in archive.namelist() if n.lower().endswith(".csv"))
    with archive.open(csv_name) as f:
        df = pd.read_csv(f, usecols=COLUMNS, parse_dates=["FlightDate"], encoding="latin-1")
    # Save under a temporary name first so an interrupted run can't leave a broken file.
    tmp = out.with_suffix(".tmp")
    df.to_pickle(tmp, compression=None)
    tmp.rename(out)
    print(f"{out.stem}: {len(df):,} flights", flush=True)


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    for period in pd.period_range(FIRST, LAST, freq="M"):
        download_month(period.year, period.month)

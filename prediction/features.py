"""Turns flight details into model inputs. Shared by train.py and predict.py.

Only uses things known before departure (including the weather forecast), so predictions don't "cheat".
"""
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar

from weather import WEATHER

ENCODED = ["Origin", "Dest", "Route", "OriginHour", "AirlineOrigin"]
CATEGORICAL = ["Airline"]
NUMERIC = ["Month", "DayOfWeek", "DepMinutes", "Distance", "DaysToHoliday"]
FEATURES = ENCODED + CATEGORICAL + NUMERIC


def days_to_nearest_holiday(dates):
    """Signed days from the nearest federal holiday (-1 = day before), capped at 7."""
    unique = pd.Series(pd.to_datetime(dates).unique())
    holidays = USFederalHolidayCalendar().holidays(
        unique.min() - pd.Timedelta(days=30), unique.max() + pd.Timedelta(days=60))
    nearest = {d: min(((d - h).days for h in holidays), key=abs) for d in unique}
    return pd.to_datetime(dates).map(nearest).clip(-7, 7)


def make_features(df, weather=False):
    """Needs columns FlightDate, Reporting_Airline, Origin, Dest, CRSDepTime (hhmm), Distance.

    With weather=True, also needs the columns that add_weather() adds.
    """
    hour = df["CRSDepTime"] // 100 % 24
    X = pd.DataFrame(index=df.index)
    X["Origin"] = df["Origin"]
    X["Dest"] = df["Dest"]
    X["Route"] = df["Origin"] + "-" + df["Dest"]
    X["OriginHour"] = df["Origin"] + "-" + hour.astype(str)
    X["AirlineOrigin"] = df["Reporting_Airline"] + "-" + df["Origin"]
    X["Airline"] = df["Reporting_Airline"]
    X["Month"] = df["FlightDate"].dt.month
    X["DayOfWeek"] = df["FlightDate"].dt.dayofweek
    X["DepMinutes"] = hour * 60 + df["CRSDepTime"] % 100
    X["Distance"] = df["Distance"]
    X["DaysToHoliday"] = days_to_nearest_holiday(df["FlightDate"])
    return pd.concat([X[FEATURES], df[WEATHER]], axis=1) if weather else X[FEATURES]

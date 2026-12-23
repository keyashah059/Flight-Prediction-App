"""Step 3: train the models, test them on a later year, and save them.

Trains two: one that uses the weather forecast, and one without it for flights too far away to have one.
"""
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OrdinalEncoder, TargetEncoder

from features import CATEGORICAL, ENCODED, NUMERIC, make_features
from weather import RENAMED, WEATHER, add_weather

HERE = Path(__file__).parent
DATA = HERE.parent / "data"
TEST_MONTHS = 12            # the most recent months are held back for testing
ROWS_PER_MONTH = 200_000    # random sample per month, to keep training quick


def load():
    folder = DATA / "weather"
    weather = {f.stem: pd.read_pickle(f) for f in sorted(folder.glob("*.pkl"))}
    if not weather:
        raise SystemExit("No weather data. Run download_weather.py first.")
    places = json.loads((folder / "airports.json").read_text())
    timezones = {code: place["timezone"] for code, place in places.items()}
    files = sorted(DATA.glob("*.pkl"))
    if len(files) <= TEST_MONTHS:
        raise SystemExit("Not enough data. Run download_data.py first.")
    months = []
    for f in files:
        df = pd.read_pickle(f)
        # Cancelled and diverted flights have no normal arrival time, so leave them out.
        df = df[df["ArrDel15"].notna() & (df["Cancelled"] == 0) & (df["Diverted"] == 0)]
        df[["Origin", "Dest"]] = df[["Origin", "Dest"]].replace(RENAMED)
        df = df.sample(min(ROWS_PER_MONTH, len(df)), random_state=0)
        months.append(add_weather(df, weather, timezones))
    return months, places


def build_model(weather):
    prep = ColumnTransformer([
        # Replaces e.g. each airport with its historical delay rate
        ("rates", TargetEncoder(target_type="binary", random_state=0), ENCODED),
        ("cat", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1), CATEGORICAL),
        ("num", "passthrough", NUMERIC + (WEATHER if weather else [])),
    ])
    trees = HistGradientBoostingClassifier(
        max_iter=300, learning_rate=0.08, min_samples_leaf=200,
        categorical_features=[len(ENCODED)], early_stopping=True, random_state=0)
    return make_pipeline(prep, trees)


def train_model(df, weather):
    return build_model(weather).fit(make_features(df, weather), df["ArrDel15"].astype(int))


def evaluate(train, test):
    y_train, y_test = train["ArrDel15"].astype(int), test["ArrDel15"].astype(int)
    plain, p = [train_model(train, w).predict_proba(make_features(test, w))[:, 1] for w in (False, True)]

    # Simple baseline: past delay rate for the same airline and departure hour
    keys = lambda d: d["Reporting_Airline"] + (d["CRSDepTime"] // 100).astype(str)
    base = keys(test).map(y_train.groupby(keys(train)).mean()).fillna(y_train.mean())
    constant = pd.Series(y_train.mean(), index=test.index)

    print(f"\nTrained: {train.FlightDate.min():%b %Y} to {train.FlightDate.max():%b %Y}, {len(train):,} flights")
    print(f"Tested:  {test.FlightDate.min():%b %Y} to {test.FlightDate.max():%b %Y}, {len(test):,} flights")
    print(f"Late rate: train {y_train.mean():.1%}, test {y_test.mean():.1%}\n")
    print(f"{'':24}{'AUC (higher=better)':>22}{'Brier (lower=better)':>23}")
    for name, pred in [("Always guess average", constant), ("Airline + hour average", base), ("Model without weather", plain), ("Model with weather", p)]:
        print(f"{name:24}{roc_auc_score(y_test, pred):>22.3f}{brier_score_loss(y_test, pred):>23.4f}")

    print("\nWhen the weather model says X%, how often are flights really late?")
    table = pd.DataFrame({"predicted": p, "actual": y_test.to_numpy()})
    groups = table.groupby(pd.qcut(table["predicted"], 10, duplicates="drop"), observed=True)
    print(groups.mean().map("{:.1%}".format).to_string(index=False))


if __name__ == "__main__":
    months, places = load()
    evaluate(pd.concat(months[:-TEST_MONTHS], ignore_index=True),
             pd.concat(months[-TEST_MONTHS:], ignore_index=True))

    print("\nTraining the final models on all months...")
    everything = pd.concat(months, ignore_index=True)
    joblib.dump({
        "model": train_model(everything, weather=False),
        "weather_model": train_model(everything, weather=True),
        "places": places,
        "average": everything["ArrDel15"].mean(),
        "distance": everything.groupby(["Origin", "Dest"])["Distance"].median().to_dict(),
        "airlines": everything.groupby(["Origin", "Dest"])["Reporting_Airline"].unique().map(sorted).to_dict(),
    }, HERE / "model.joblib")
    print("Saved model.joblib")

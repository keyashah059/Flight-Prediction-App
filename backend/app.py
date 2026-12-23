"""Step 5: the web app. Run `python backend/app.py`, then open http://127.0.0.1:5050"""
import sys
from pathlib import Path

from flask import Flask, jsonify, request

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "prediction"))  # lets the next line find prediction/predict.py

from predict import AIRLINES, load_model, predict

app = Flask(__name__, static_folder=ROOT / "frontend" / "dist", static_url_path="")
saved = load_model()


def build_options():
    """Every airport and route the model knows, for filling in the form."""
    routes = {}
    for (origin, dest), airlines in saved["airlines"].items():
        routes.setdefault(origin, {})[dest] = list(airlines)
    codes = sorted({code for route in saved["airlines"] for code in route})
    places = saved["places"]
    airports = {c: {"city": places.get(c, {}).get("city") or c, "name": places.get(c, {}).get("name") or c}
                for c in codes}
    return {"airports": airports, "routes": routes, "airlines": AIRLINES}


OPTIONS = build_options()


@app.get("/")
def home():
    return app.send_static_file("index.html")


@app.get("/api/options")
def options():
    return jsonify(OPTIONS)


@app.post("/api/predict")
def make_prediction():
    trip = request.get_json(silent=True)
    fields = ["origin", "dest", "airline", "date", "time"]
    if not isinstance(trip, dict) or not all(isinstance(trip.get(f), str) and trip[f] for f in fields):
        return jsonify(error="Fill in every field."), 400
    try:
        return jsonify(predict(saved, *(trip[f] for f in fields)))
    except ValueError as e:
        return jsonify(error=str(e)), 400


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050)

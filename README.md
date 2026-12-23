# Flight Delay Predictor

Estimates the chance that a nonstop US flight arrives 15 or more minutes late, using past flight records and the weather forecast. The web app also suggests similar flights that day, with their delay chances and usual prices. You can use it in a browser or from the terminal.

## Folders

```
flight-delay-predictor/
├── prediction/              Python: data, model and predictions
│   ├── download_data.py     1. downloads past flight records
│   ├── download_weather.py  2. downloads past weather forecasts
│   ├── train.py             3. trains, tests and saves the model
│   ├── build_catalog.py     4. collects departure times and typical fares
│   ├── predict.py           5. predicts a flight and its alternatives
│   ├── features.py          turns flight details into model inputs
│   ├── weather.py           gets weather and matches it to flights
│   ├── model.joblib         the trained model, made by train.py
│   └── catalog.joblib       times and fares, made by build_catalog.py
├── backend/
│   └── app.py               Flask server: serves the page and the predictions
├── frontend/                React and TypeScript web page
│   ├── src/                 the code to edit
│   └── dist/                the finished page, made by `npm run build`
├── data/                    downloaded flights, weather and fares
└── requirements.txt         Python packages
```

## Setup

You need Python 3.9 or later. Run every command from the `flight-delay-predictor` folder unless told otherwise.

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Download the data and train the model:

```
.venv/bin/python prediction/download_data.py
.venv/bin/python prediction/download_weather.py
.venv/bin/python prediction/train.py
.venv/bin/python prediction/build_catalog.py
```

The downloads can take an hour or more. If one stops, run it again and it continues where it left off. `train.py` prints how accurate the model is on the most recent 12 months, which it holds back for testing.

## Run the web app

```
.venv/bin/python backend/app.py
```

Then open http://127.0.0.1:5050. Press Ctrl+C in the terminal to stop it.

## Predict from the terminal

```
.venv/bin/python prediction/predict.py --origin JFK --dest LAX --airline DL --date 2026-12-28 --time 17:30
```

Leave out the options and it asks for each one.

## Change the web page

You need [Node.js](https://nodejs.org) 22 or later. After editing files in `frontend/src/`:

```
cd frontend
npm install
npm run build
```

To see changes as you type, keep `backend/app.py` running, run `npm run dev` in `frontend/`, and open the address it prints.

## How it works

1. The page sends the flight to `POST /api/predict`.
2. The backend passes it to `predict()` in `prediction/predict.py`.
3. That gets the forecast for the origin at departure and the destination at arrival.
4. The model, a set of gradient boosted decision trees, returns the chance of a late arrival.

The same call scores every other nonstop that usually flies that route on that weekday. The page sorts them by best match, delay chance, time or price. Best match counts delay chance most, then time, price and airline.

There are two models. One uses the weather forecast. The other covers flights more than 14 days away, which are too far ahead for a forecast.

## Limits

- It covers only nonstop US routes that appear in the downloaded flights.
- Suggested departure times come from past flight records, not a live schedule.
- Prices are average one-way fares paid from July 2024 to June 2025, not live prices.
- Cancelled and diverted flights are left out, so it doesn't predict cancellations.
- Weather history is downloaded for the 80 busiest airports only.
- The model learned from forecasts made close to departure, so weather helps less for flights several days away.
- Open-Meteo's free service is for non-commercial use, up to 10,000 calls a day.
- `app.py` uses Flask's development server, which is for running on your own computer. Putting the app online needs a production server.

## Data sources

- Flights: [US Bureau of Transportation Statistics](https://www.transtats.bts.gov/)
- Fares: [BTS Airline Origin and Destination Survey (DB1B)](https://www.transtats.bts.gov/)
- Weather: [Open-Meteo](https://open-meteo.com/) (CC BY 4.0)
- Airport locations: [OurAirports](https://ourairports.com/data/)

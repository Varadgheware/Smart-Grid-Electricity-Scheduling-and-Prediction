from datetime import datetime, timedelta
from pathlib import Path
import sys

import joblib
import numpy as np
import pandas as pd
from flask import Flask, jsonify, request
from flask_cors import CORS
from sklearn.preprocessing import LabelEncoder

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from scheduling import scheduling_recommendation


DATASET_PATH = BASE_DIR / "smart_grid_realistic_city_area_demand_dataset (1).csv"
MODEL_PATH = BASE_DIR / "demand_model.pkl"
XGBOOST_MODEL_PATH = BASE_DIR / "models" / "xgboost_demand_model.pkl"
LSTM_MODEL_PATH = BASE_DIR / "models" / "lstm_7day_model.keras"
LSTM_META_PATH = BASE_DIR / "models" / "lstm_7day_metadata.pkl"

AREA_ORDER = ["Residential", "Commercial", "Industrial", "Agriculture"]
CITY_ORDER = ["Mumbai", "Pune", "Nagpur", "Nashik"]
DEFAULT_VOLTAGE_BY_AREA = {
    "Residential": "230V",
    "Commercial": "230V",
    "Industrial": "11kV",
    "Agriculture": "415V",
}


def build_app():
    app = Flask(__name__)
    CORS(app)

    raw_df = pd.read_csv(DATASET_PATH)
    raw_df["Date"] = pd.to_datetime(raw_df["Date"])
    raw_df["Month"] = raw_df["Date"].dt.month
    raw_df["DayOfWeek"] = raw_df["Date"].dt.dayofweek

    encoders = {}
    for column in ["City", "Area_Type", "Voltage"]:
        encoder = LabelEncoder()
        encoder.fit(raw_df[column])
        encoders[column] = encoder

    xgboost_bundle = joblib.load(XGBOOST_MODEL_PATH) if XGBOOST_MODEL_PATH.exists() else None
    model = xgboost_bundle["model"] if xgboost_bundle else joblib.load(MODEL_PATH)
    active_model_type = "XGBoost" if xgboost_bundle else "Random Forest"

    lstm_model = None
    lstm_metadata = None
    if LSTM_MODEL_PATH.exists() and LSTM_META_PATH.exists():
        try:
            from tensorflow.keras.models import load_model

            lstm_model = load_model(LSTM_MODEL_PATH)
            lstm_metadata = joblib.load(LSTM_META_PATH)
        except ImportError:
            lstm_model = None
            lstm_metadata = None

    def encode(column, value):
        if xgboost_bundle:
            return int(xgboost_bundle["encoders"][column].transform([value])[0])
        return int(encoders[column].transform([value])[0])

    available_cities = [city for city in CITY_ORDER if city in set(raw_df["City"])]

    def predict_area_demands(city_name, target_dt):
        city_code = encode("City", city_name)
        area_predictions = {}

        for area in AREA_ORDER:
            voltage = DEFAULT_VOLTAGE_BY_AREA[area]
            features = [[
                target_dt.hour,
                city_code,
                encode("Area_Type", area),
                encode("Voltage", voltage),
                target_dt.month,
                target_dt.weekday(),
            ]]
            area_predictions[area] = round(float(model.predict(features)[0]), 2)

        return area_predictions

    def predict_lstm_hourly_forecast(city_name, forecast_hours=168):
        if not lstm_model or not lstm_metadata:
            return None

        city_info = lstm_metadata["city_metadata"].get(city_name)
        if not city_info:
            return None

        scaler = city_info["scaler"]
        sequence = list(city_info["last_sequence"])
        now = datetime.now()
        hourly_forecast = []

        for index in range(forecast_hours):
            model_input = np.array(sequence[-lstm_metadata["sequence_length"]:]).reshape(1, -1, 1)
            scaled_prediction = float(lstm_model.predict(model_input, verbose=0)[0][0])
            scaled_prediction = max(0.0, scaled_prediction)
            demand = float(scaler.inverse_transform([[scaled_prediction]])[0][0])
            target_dt = now + timedelta(hours=index)

            hourly_forecast.append({
                "date": target_dt.strftime("%Y-%m-%d"),
                "label": target_dt.strftime("%a %H:00"),
                "hour": target_dt.hour,
                "totalDemand": round(demand, 2),
            })
            sequence.append(scaled_prediction)

        return hourly_forecast

    def summarize_hourly_forecast(hourly_forecast):
        daily_forecast = []
        for date, group in pd.DataFrame(hourly_forecast).groupby("date", sort=False):
            rows = group.to_dict(orient="records")
            total = round(sum(row["totalDemand"] for row in rows), 2)
            peak = max(rows, key=lambda row: row["totalDemand"])
            label = pd.to_datetime(date).strftime("%a, %d %b")
            daily_forecast.append({
                "date": date,
                "label": label,
                "totalDemand": total,
                "averageHourlyDemand": round(total / len(rows), 2),
                "peakHour": int(peak["hour"]),
                "peakDemand": round(float(peak["totalDemand"]), 2),
            })

        return daily_forecast

    def dashboard_payload(city_name, selected_hour=None):
        now = datetime.now()
        hour = now.hour if selected_hour is None else int(selected_hour)
        hour = max(0, min(23, hour))
        selected_dt = now.replace(hour=hour, minute=0, second=0, microsecond=0)
        area_predictions = predict_area_demands(city_name, selected_dt)

        city_rows = raw_df[raw_df["City"] == city_name]
        hourly = (
            city_rows.groupby(["Hour", "Area_Type"], as_index=False)["Demand_MW"]
            .mean()
            .round({"Demand_MW": 2})
            .rename(columns={"Area_Type": "area", "Demand_MW": "demand"})
            .to_dict(orient="records")
        )

        prediction_items = [
            {"area": area, "demand": area_predictions[area]}
            for area in AREA_ORDER
        ]

        selected_hour_history = (
            city_rows[city_rows["Hour"] == hour]
            .groupby("Area_Type")["Demand_MW"]
            .agg(["mean", "min", "max"])
            .reset_index()
            .round({"mean": 2, "min": 2, "max": 2})
            .rename(columns={"Area_Type": "area", "mean": "averageDemand", "min": "minDemand", "max": "maxDemand"})
            .to_dict(orient="records")
        )

        return {
            "currentTime": now.strftime("%H:%M"),
            "currentDate": now.strftime("%d %b %Y"),
            "generatedAt": now.isoformat(),
            "inputs": {
                "city": city_name,
                "hour": hour,
                "month": selected_dt.month,
                "dayOfWeek": selected_dt.weekday(),
            },
            "cities": available_cities,
            "modelType": active_model_type,
            "areas": AREA_ORDER,
            "predictions": prediction_items,
            "historicalDemand": hourly,
            "selectedHourHistory": selected_hour_history,
            "recommendation": parse_recommendation(area_predictions),
        }

    def analytics_payload(city_name):
        now = datetime.now()
        lstm_hourly_forecast = predict_lstm_hourly_forecast(city_name)
        if lstm_hourly_forecast:
            hourly_forecast = lstm_hourly_forecast
            daily_forecast = summarize_hourly_forecast(hourly_forecast)
            analytics_model_type = "LSTM"
        else:
            daily_forecast = []
            hourly_forecast = []
            analytics_model_type = active_model_type

            for day_offset in range(7):
                day_dt = now + timedelta(days=day_offset)
                day_total = 0
                peak_hour = None
                peak_demand = 0

                for hour in range(24):
                    target_dt = day_dt.replace(hour=hour, minute=0, second=0, microsecond=0)
                    demands = predict_area_demands(city_name, target_dt)
                    total = round(sum(demands.values()), 2)
                    day_total += total

                    hourly_forecast.append({
                        "date": target_dt.strftime("%Y-%m-%d"),
                        "label": target_dt.strftime("%a %H:00"),
                        "hour": hour,
                        "totalDemand": total,
                    })

                    if total > peak_demand:
                        peak_hour = hour
                        peak_demand = total

                average_hourly = round(day_total / 24, 2)
                daily_forecast.append({
                    "date": day_dt.strftime("%Y-%m-%d"),
                    "label": day_dt.strftime("%a, %d %b"),
                    "totalDemand": round(day_total, 2),
                    "averageHourlyDemand": average_hourly,
                    "peakHour": peak_hour,
                    "peakDemand": round(peak_demand, 2),
                })

        highest_day = max(daily_forecast, key=lambda item: item["totalDemand"])
        lowest_day = min(daily_forecast, key=lambda item: item["totalDemand"])

        return {
            "currentTime": now.strftime("%H:%M"),
            "currentDate": now.strftime("%d %b %Y"),
            "generatedAt": now.isoformat(),
            "city": city_name,
            "cities": available_cities,
            "modelType": analytics_model_type,
            "dailyForecast": daily_forecast,
            "hourlyForecast": hourly_forecast,
            "summary": {
                "sevenDayDemand": round(sum(item["totalDemand"] for item in daily_forecast), 2),
                "highestDay": highest_day,
                "lowestDay": lowest_day,
            },
        }

    def parse_recommendation(area_predictions):
        highest_area = max(area_predictions, key=area_predictions.get)
        lowest_area = min(area_predictions, key=area_predictions.get)
        shift_amount = round((area_predictions[highest_area] - area_predictions[lowest_area]) * 0.25, 2)

        return {
            "highestArea": highest_area,
            "lowestArea": lowest_area,
            "shiftAmount": shift_amount,
            "message": scheduling_recommendation(area_predictions).strip(),
        }

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"})

    @app.get("/api/dashboard")
    def dashboard():
        city = request.args.get("city", CITY_ORDER[0])
        if city not in set(raw_df["City"]):
            return jsonify({"error": f"Unknown city: {city}"}), 400

        payload = dashboard_payload(city_name=city, selected_hour=request.args.get("hour"))
        return jsonify(payload)

    @app.get("/api/analytics")
    def analytics():
        city = request.args.get("city", CITY_ORDER[0])
        if city not in set(raw_df["City"]):
            return jsonify({"error": f"Unknown city: {city}"}), 400

        payload = analytics_payload(city_name=city)
        return jsonify(payload)

    return app


app = build_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)

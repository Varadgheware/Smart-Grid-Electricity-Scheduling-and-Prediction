from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.preprocessing import MinMaxScaler
from tensorflow.keras.callbacks import EarlyStopping
from tensorflow.keras.layers import Dense, Dropout, LSTM
from tensorflow.keras.models import Sequential


BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "smart_grid_realistic_city_area_demand_dataset (1).csv"
MODELS_DIR = BASE_DIR / "models"
MODEL_PATH = MODELS_DIR / "lstm_7day_model.keras"
META_PATH = MODELS_DIR / "lstm_7day_metadata.pkl"

SEQUENCE_LENGTH = 24
CITIES = ["Mumbai", "Pune", "Nagpur", "Nashik"]


def build_city_hour_series():
    df = pd.read_csv(DATASET_PATH)
    df["Date"] = pd.to_datetime(df["Date"])
    df["Timestamp"] = df["Date"] + pd.to_timedelta(df["Hour"], unit="h")

    hourly = (
        df.groupby(["City", "Timestamp"], as_index=False)["Demand_MW"]
        .sum()
        .rename(columns={"Demand_MW": "Total_Demand_MW"})
        .sort_values(["City", "Timestamp"])
    )

    return hourly


def make_sequences(values, sequence_length):
    x, y = [], []
    for index in range(sequence_length, len(values)):
        x.append(values[index - sequence_length:index])
        y.append(values[index])
    return np.array(x), np.array(y)


def train():
    MODELS_DIR.mkdir(exist_ok=True)
    hourly = build_city_hour_series()

    all_x = []
    all_y = []
    city_metadata = {}

    for city in CITIES:
        city_series = hourly[hourly["City"] == city].copy()
        if city_series.empty:
            continue

        scaler = MinMaxScaler()
        scaled = scaler.fit_transform(city_series[["Total_Demand_MW"]]).reshape(-1)
        x_city, y_city = make_sequences(scaled, SEQUENCE_LENGTH)

        all_x.append(x_city)
        all_y.append(y_city)
        city_metadata[city] = {
            "scaler": scaler,
            "last_sequence": scaled[-SEQUENCE_LENGTH:].tolist(),
            "last_timestamp": city_series["Timestamp"].max(),
        }

    x = np.concatenate(all_x).reshape(-1, SEQUENCE_LENGTH, 1)
    y = np.concatenate(all_y)

    split_index = int(len(x) * 0.8)
    x_train, x_test = x[:split_index], x[split_index:]
    y_train, y_test = y[:split_index], y[split_index:]

    model = Sequential([
        LSTM(64, return_sequences=True, input_shape=(SEQUENCE_LENGTH, 1)),
        Dropout(0.2),
        LSTM(32),
        Dense(16, activation="relu"),
        Dense(1),
    ])

    model.compile(optimizer="adam", loss="mse")
    model.fit(
        x_train,
        y_train,
        validation_split=0.15,
        epochs=30,
        batch_size=32,
        callbacks=[EarlyStopping(monitor="val_loss", patience=5, restore_best_weights=True)],
        verbose=1,
    )

    test_predictions = model.predict(x_test).reshape(-1)
    metrics = {
        "scaled_mae": round(mean_absolute_error(y_test, test_predictions), 6),
        "scaled_rmse": round(mean_squared_error(y_test, test_predictions) ** 0.5, 6),
    }

    model.save(MODEL_PATH)
    joblib.dump(
        {
            "model_type": "lstm",
            "sequence_length": SEQUENCE_LENGTH,
            "city_metadata": city_metadata,
            "metrics": metrics,
        },
        META_PATH,
    )

    print("LSTM 7-day analytics model trained and saved")
    print(f"Model path: {MODEL_PATH}")
    print(f"Metadata path: {META_PATH}")
    print(f"Scaled MAE: {metrics['scaled_mae']}")
    print(f"Scaled RMSE: {metrics['scaled_rmse']}")


if __name__ == "__main__":
    train()

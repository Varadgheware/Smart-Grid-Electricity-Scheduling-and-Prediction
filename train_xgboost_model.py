from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from xgboost import XGBRegressor


BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "smart_grid_realistic_city_area_demand_dataset (1).csv"
MODELS_DIR = BASE_DIR / "models"
MODEL_PATH = MODELS_DIR / "xgboost_demand_model.pkl"

FEATURE_COLUMNS = ["Hour", "City", "Area_Type", "Voltage", "Month", "DayOfWeek"]
CATEGORICAL_COLUMNS = ["City", "Area_Type", "Voltage"]


def load_training_frame():
    df = pd.read_csv(DATASET_PATH)
    df["Date"] = pd.to_datetime(df["Date"])
    df["Month"] = df["Date"].dt.month
    df["DayOfWeek"] = df["Date"].dt.dayofweek

    encoders = {}
    for column in CATEGORICAL_COLUMNS:
        encoder = LabelEncoder()
        df[column] = encoder.fit_transform(df[column])
        encoders[column] = encoder

    return df, encoders


def train():
    MODELS_DIR.mkdir(exist_ok=True)
    df, encoders = load_training_frame()

    x = df[FEATURE_COLUMNS]
    y = df["Demand_MW"]

    x_train, x_test, y_train, y_test = train_test_split(
        x,
        y,
        test_size=0.2,
        random_state=42,
        shuffle=True,
    )

    model = XGBRegressor(
        n_estimators=350,
        learning_rate=0.05,
        max_depth=6,
        subsample=0.85,
        colsample_bytree=0.85,
        objective="reg:squarederror",
        random_state=42,
        n_jobs=-1,
    )

    model.fit(x_train, y_train)
    predictions = model.predict(x_test)

    metrics = {
        "mae": round(mean_absolute_error(y_test, predictions), 4),
        "rmse": round(mean_squared_error(y_test, predictions) ** 0.5, 4),
        "r2": round(r2_score(y_test, predictions), 4),
    }

    bundle = {
        "model_type": "xgboost",
        "model": model,
        "encoders": encoders,
        "feature_columns": FEATURE_COLUMNS,
        "metrics": metrics,
    }

    joblib.dump(bundle, MODEL_PATH)

    print("XGBoost model trained and saved")
    print(f"Model path: {MODEL_PATH}")
    print(f"MAE: {metrics['mae']}")
    print(f"RMSE: {metrics['rmse']}")
    print(f"R2: {metrics['r2']}")


if __name__ == "__main__":
    train()

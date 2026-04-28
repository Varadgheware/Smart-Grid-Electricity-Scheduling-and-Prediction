import streamlit as st
import pandas as pd
import joblib
import plotly.express as px
from datetime import datetime
from pathlib import Path
from sklearn.preprocessing import LabelEncoder

from scheduling import scheduling_recommendation


BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "smart_grid_realistic_city_area_demand_dataset (1).csv"
RANDOM_FOREST_MODEL_PATH = BASE_DIR / "demand_model.pkl"
XGBOOST_MODEL_PATH = BASE_DIR / "models" / "xgboost_demand_model.pkl"

AREA_ORDER = ["Residential", "Commercial", "Industrial", "Agriculture"]
CITY_ORDER = ["Mumbai", "Pune", "Nagpur", "Nashik"]
DEFAULT_VOLTAGE_BY_AREA = {
    "Residential": "230V",
    "Commercial": "230V",
    "Industrial": "11kV",
    "Agriculture": "415V",
}


# Load dataset
raw_df = pd.read_csv(DATASET_PATH)
raw_df["Date"] = pd.to_datetime(raw_df["Date"])
raw_df["Month"] = raw_df["Date"].dt.month
raw_df["DayOfWeek"] = raw_df["Date"].dt.dayofweek

encoders = {}
for column in ["City", "Area_Type", "Voltage"]:
    encoder = LabelEncoder()
    encoder.fit(raw_df[column])
    encoders[column] = encoder

if XGBOOST_MODEL_PATH.exists():
    model_bundle = joblib.load(XGBOOST_MODEL_PATH)
    model = model_bundle["model"]
    encoders = model_bundle["encoders"]
    model_type = "XGBoost"
else:
    model = joblib.load(RANDOM_FOREST_MODEL_PATH)
    model_type = "Random Forest"


def encode(column, value):
    return int(encoders[column].transform([value])[0])


st.title("Smart Grid Electricity Demand Monitoring")
st.caption(f"Active model: {model_type}")


# Current time
current_time = datetime.now()
current_hour = current_time.hour

st.write("Current Time:", current_time.strftime("%H:%M"))
st.write("Current Hour Used for Prediction:", current_hour)


# Select City
city_name = st.selectbox(
"Select City",
CITY_ORDER
)


# Chart: Historical demand
st.subheader("Historical Demand Pattern")

city_history = raw_df[raw_df["City"] == city_name]
fig = px.line(
city_history,
x="Hour",
y="Demand_MW",
color="Area_Type",
title=f"Electricity Demand Over Time - {city_name}"
)

st.plotly_chart(fig)


# Predict demand for all areas
st.subheader("Predicted Electricity Demand (Current Hour)")

month = current_time.month
day = current_time.weekday()
area_predictions = {}

for area in AREA_ORDER:
    voltage = DEFAULT_VOLTAGE_BY_AREA[area]
    features = [[
        current_hour,
        encode("City", city_name),
        encode("Area_Type", area),
        encode("Voltage", voltage),
        month,
        day,
    ]]
    prediction = model.predict(features)

    area_predictions[area] = float(prediction[0])


# Display prediction
for area, demand in area_predictions.items():
    st.write(f"{area} → {round(demand,2)} MW")


# Bar chart of predicted demand
chart_df = pd.DataFrame(
list(area_predictions.items()),
columns=["Area","Demand"]
)

fig2 = px.bar(
chart_df,
x="Area",
y="Demand",
title="Predicted Demand by Area"
)

st.plotly_chart(fig2)


# Scheduling Recommendation
st.subheader(" Smart Scheduling Recommendation")

rec = scheduling_recommendation(area_predictions)

st.write(rec)

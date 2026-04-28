# Smart Grid Project Working Document

## 1. What This Project Does

This project predicts electricity demand for Indian city areas and gives a simple scheduling recommendation.

The web application helps answer:

- Which city is being monitored?
- At which hour do we want to check demand?
- What is the predicted demand for Residential, Commercial, Industrial, and Agriculture areas?
- Which area has the highest demand?
- Which area has the lowest demand?
- How much load should be shifted to balance the grid?
- What does demand look like for the next 7 days?

## 2. Main Project Parts

### Dataset

File:

```text
smart_grid_realistic_city_area_demand_dataset (1).csv
```

Important columns:

- `Date`: date of demand record
- `Hour`: hour of the day from 0 to 23
- `City`: Mumbai, Pune, Nagpur, Nashik
- `Area_Type`: Residential, Commercial, Industrial, Agriculture
- `Voltage`: voltage category such as 230V, 415V, 11kV
- `Demand_MW`: electricity demand in megawatts

### Model

File:

```text
demand_model.pkl
```

The model is a `RandomForestRegressor` from scikit-learn.

It predicts:

```text
Demand_MW
```

using these input features:

- Hour
- City
- Area type
- Voltage
- Month
- Day of week

### Backend API

File:

```text
backend/api.py
```

The backend loads:

- the CSV dataset
- the trained Random Forest model
- the scheduling logic

It provides two main API endpoints:

```text
/api/dashboard
/api/analytics
```

### React Frontend

Folder:

```text
frontend/
```

The frontend displays:

- Dashboard page
- Analytics page
- Navbar
- Dark mode
- City selector
- Hour selector
- Prediction cards
- Recommendation card
- Historical chart
- Next 7 days forecast chart

## 3. Dashboard Flow

The dashboard works like this:

1. User selects a city.
2. User selects an hour from 0 to 23.
3. React calls the backend:

```text
/api/dashboard?city=Mumbai&hour=18
```

4. Backend creates model inputs for each area type:

```text
Hour = selected hour
City = selected city
Area_Type = Residential / Commercial / Industrial / Agriculture
Voltage = default voltage for that area
Month = current month
DayOfWeek = current day of week
```

5. Backend predicts demand for all four area types.
6. Backend returns predictions, historical chart data, and scheduling recommendation.
7. React updates the dashboard.

When the city or hour changes, the whole dashboard data reloads.

## 4. Scheduling Recommendation Logic

File:

```text
scheduling.py
```

The logic is simple:

1. Find the area with the highest predicted demand.
2. Find the area with the lowest predicted demand.
3. Calculate the difference:

```text
difference = highest demand - lowest demand
```

4. Recommend shifting 25% of that difference:

```text
shift amount = difference * 0.25
```

Example:

```text
Industrial = 900 MW
Agriculture = 300 MW
Difference = 600 MW
Recommended shift = 600 * 0.25 = 150 MW
```

So the system recommends shifting approximately 150 MW from Agriculture support capacity toward Industrial demand.

## 5. Historical Area Pattern Chart

The historical chart uses the dataset, not the ML model.

For the selected city:

1. The backend groups data by hour and area type.
2. It calculates average demand for every hour.
3. The frontend plots one line per area type.
4. The selected hour is highlighted.
5. The UI also shows selected-hour details:

- average demand
- minimum historical demand
- maximum historical demand

This helps compare the ML prediction with historical behavior for the selected city and hour.

## 6. How the 7 Days Prediction Works

The 7-day forecast is calculated by repeatedly using the same trained Random Forest model.

For each of the next 7 days:

1. Backend loops through 24 hours.
2. For each hour, it predicts demand for all four area types.
3. It adds all four area demands together to get total hourly demand.
4. It adds all 24 hourly totals to get the full daily demand.
5. It finds the peak hour of that day.

In simple form:

```text
For each day in next 7 days:
  For each hour from 0 to 23:
    Predict Residential demand
    Predict Commercial demand
    Predict Industrial demand
    Predict Agriculture demand
    Total hourly demand = sum of all four areas

  Daily demand = sum of 24 hourly totals
  Peak hour = hour with highest total hourly demand
```

The model uses:

- city
- area type
- voltage
- hour
- month
- day of week

Because day of week changes across the next 7 days, the forecast can change from day to day. If the bars look close, that means the current model has learned similar demand behavior for those future days from the available dataset.

## 7. Current And Added ML Models

The original project uses:

```text
Random Forest Regression
```

Why it is useful:

- works well on tabular data
- handles non-linear patterns
- does not need heavy feature scaling
- gives stable predictions for city, area, time, and voltage features

Limitations:

- it is not a true time-series deep learning model
- it does not remember long-term sequence patterns
- it does not use weather, holidays, electricity price, or real sensor data
- future predictions are based only on available calendar/time features

The upgraded project also supports:

```text
XGBoost Regressor
LSTM Neural Network
```

### XGBoost Model

Training script:

```text
train_xgboost_model.py
```

Output:

```text
models/xgboost_demand_model.pkl
```

Purpose:

- predicts demand for each city, area type, voltage, and selected hour
- improves tabular prediction accuracy compared with Random Forest
- becomes the preferred dashboard model automatically after training

Input features:

- Hour
- City
- Area type
- Voltage
- Month
- Day of week

The backend checks whether this file exists:

```text
models/xgboost_demand_model.pkl
```

If it exists, the dashboard uses XGBoost. If it does not exist, the dashboard falls back to Random Forest.

### LSTM Model

Training script:

```text
train_lstm_model.py
```

Outputs:

```text
models/lstm_7day_model.keras
models/lstm_7day_metadata.pkl
```

Purpose:

- predicts the next 168 hourly demand values
- 168 hours = 7 days * 24 hours
- powers the Analytics page when trained

The LSTM is trained on city-level hourly total demand.

For each city:

1. Residential, Commercial, Industrial, and Agriculture demand values are added together.
2. This creates one total demand value per city per hour.
3. The LSTM learns from the previous 24 hours.
4. It predicts the next hour.
5. For 7-day analytics, the backend predicts the next hour repeatedly 168 times.

In simple form:

```text
Past 24 hourly total demand values -> next hourly demand
Repeat this process 168 times -> next 7 days
```

If the LSTM files exist, the Analytics page uses LSTM. If they do not exist, the Analytics page falls back to the tabular model forecast.

## 8. Future ML and Deep Learning Enhancements

To increase the project scope, these can be added:

1. LSTM or GRU model

Use sequence-based deep learning to predict future demand from past demand patterns.

2. Prophet or SARIMA forecasting

Add classical time-series forecasting for daily, weekly, and seasonal demand trends.

3. XGBoost or LightGBM

Improve tabular prediction accuracy compared with Random Forest.

4. Weather-based prediction

Add temperature, humidity, rainfall, and heatwave data because electricity demand often changes with weather.

5. Holiday and event features

Add festival days, weekends, public holidays, and city-level events.

6. Real-time sensor integration

Connect live smart meter or grid sensor data and update predictions continuously.

7. Anomaly detection

Detect unusual spikes, sudden drops, or possible grid faults using Isolation Forest, Autoencoders, or statistical thresholds.

8. Reinforcement learning for scheduling

Train an agent to decide optimal load shifting actions while minimizing overload, cost, and outage risk.

9. Demand response optimization

Recommend which area or consumer group should reduce demand during peak hours.

10. Model evaluation dashboard

Show MAE, RMSE, R2 score, prediction error by city, and prediction error by area type.

## 9. How to Run

Start backend:

```bash
pip install -r requirements.txt
python backend/api.py
```

Train XGBoost:

```bash
python train_xgboost_model.py
```

Train LSTM:

```bash
python train_lstm_model.py
```

Start frontend:

```bash
cd frontend
npm install
npm run dev
```

Open:

```text
http://127.0.0.1:5173
```

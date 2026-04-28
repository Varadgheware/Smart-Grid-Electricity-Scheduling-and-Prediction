# React Frontend Setup

This project now has a React frontend and a small Flask API that reuses the existing model, dataset, and scheduling logic.

## Structure

```text
backend/
  api.py              # Flask API for live predictions, history, scheduling, and analytics
frontend/
  index.html
  package.json
  src/
    main.jsx          # React dashboard and analytics views
    styles.css        # UI styling
```

## Run the Backend

Install Python dependencies:

```bash
pip install -r requirements.txt
```

Start the API:

```bash
python backend/api.py
```

The API runs at:

```text
http://127.0.0.1:5000
```

## Run the React Frontend

From the frontend folder:

```bash
cd frontend
npm install
npm run dev
```

Open:

```text
http://127.0.0.1:5173
```

## Notes

- The Streamlit file is still present, but the React app is the new frontend.
- The dashboard reloads predictions when the selected city or hour changes, and refreshes the selected view every 30 seconds.
- The analytics page refreshes the next 7 days demand forecast every 60 seconds.
- Dark mode is available from the navbar and is saved in the browser.
- The backend derives category encodings from the dataset so predictions match the trained Random Forest model.
- `WORKING_DOCS.md` explains the full project flow, 7-day forecast calculation, and future ML/DL scope in simple language.
- Run `python train_xgboost_model.py` to create the XGBoost demand model used by the dashboard.
- Run `python train_lstm_model.py` to create the LSTM model used by the Analytics page.
- If the new model files are missing, the app safely falls back to the original Random Forest model.
- `npm` is required to run the React app. This machine currently has `node`, but `npm` was not available on PATH during implementation.

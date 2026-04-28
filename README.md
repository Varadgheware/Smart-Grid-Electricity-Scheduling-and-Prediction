# Smart Grid Electricity Demand Monitoring System

## GitHub Installation And Run Guide

Follow these steps after downloading or cloning the project from GitHub.

### 1. Clone The Project

```bash
git clone <your-github-repository-url>
cd SmartGridProject
```

If you downloaded the ZIP file from GitHub, extract it and open the extracted `SmartGridProject` folder in your terminal.

### 2. Create A Python Virtual Environment

Windows:

```bash
python -m venv .venv
.venv\Scripts\activate
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Python Dependencies

```bash
pip install -r requirements.txt
```

This installs the backend, machine learning, dashboard, and analytics libraries:

```text
pandas
scikit-learn
joblib
streamlit
plotly
flask
flask-cors
xgboost
tensorflow
```

### 4. Add Dataset And Model Files

The project needs this dataset file in the project root:

```text
smart_grid_realistic_city_area_demand_dataset (1).csv
```

Large files such as datasets and trained models are ignored by Git using `.gitignore`, so they may not be included when cloning from GitHub. If model files are missing, train them using the commands below.

Train the XGBoost model used by the dashboard:

```bash
python train_xgboost_model.py
```

This creates:

```text
models/xgboost_demand_model.pkl
```

Optional: train the LSTM model used for 7-day analytics:

```bash
python train_lstm_model.py
```

This creates:

```text
models/lstm_7day_model.keras
models/lstm_7day_metadata.pkl
```

Optional: train the old Random Forest fallback model:

```bash
python train_model.py
```

This creates:

```text
demand_model.pkl
```

### 5. Run The Flask Backend API

From the project root:

```bash
python backend/api.py
```

The backend runs at:

```text
http://127.0.0.1:5000
```

Useful API checks:

```text
http://127.0.0.1:5000/api/health
http://127.0.0.1:5000/api/dashboard?city=Mumbai&hour=18
http://127.0.0.1:5000/api/analytics?city=Mumbai
```

### 6. Run The React Frontend

Open a second terminal, then run:

```bash
cd frontend
npm install
npm run dev
```

Open the web application:

```text
http://127.0.0.1:5173
```

The React dashboard will call the Flask backend and show demand predictions, historical charts, scheduling recommendations, and 7-day analytics.

### 7. Optional: Run The Legacy Streamlit Dashboard

If you want to use the older Streamlit interface instead of React:

```bash
streamlit run dashboard.py
```

It opens at:

```text
http://localhost:8501
```

### Recommended Run Order

```text
1. Put the dataset CSV in the project root.
2. Install Python dependencies.
3. Train XGBoost using python train_xgboost_model.py.
4. Start backend using python backend/api.py.
5. Start frontend using npm run dev inside frontend.
6. Open http://127.0.0.1:5173.
```

## Project Overview
This is a Smart Grid Electricity Demand Monitoring and Scheduling Recommendation System designed to monitor electricity demand across different cities and areas in India. The system predicts electricity demand in real-time and provides intelligent scheduling recommendations to balance electricity supply across different grid areas.

## Features
- **Real-time Demand Prediction**: Predicts electricity demand for different area types (Residential, Commercial, Industrial, Agriculture) in multiple cities (Mumbai, Pune, Nagpur, Nashik)
- **Historical Data Analysis**: Visualizes historical electricity demand patterns
- **Smart Scheduling**: Provides recommendations to balance electricity load across different grid areas
- **React Web Dashboard**: Modern web frontend for monitoring, prediction, and scheduling recommendations
- **Dark Mode**: Navbar toggle for light and dark operation views
- **7-Day Analytics**: Forecasts next-week electricity demand for better scheduling decisions
- **XGBoost Demand Model**: Optional stronger tabular model for dashboard demand prediction
- **LSTM Analytics Model**: Optional sequence model for next 7 days demand analytics
- **Legacy Streamlit Dashboard**: The original Streamlit interface is still available if needed

## React Web Application

The new UI is split into a small Flask API and a React frontend. It includes a live dashboard page, a dark mode toggle, and an analytics page for the next seven days of predicted demand.

```text
backend/api.py      # API for model predictions and chart data
frontend/           # React/Vite dashboard
```

Run the API:

```bash
pip install -r requirements.txt
python backend/api.py
```

Run the frontend:

```bash
cd frontend
npm install
npm run dev
```

Then open `http://127.0.0.1:5173`.

More details are in `FRONTEND_SETUP.md`.

For a simple explanation of the full project flow, dashboard logic, 7-day prediction logic, and future ML/DL scope, read `WORKING_DOCS.md`.

##  Quick Start Guide

### Starting the Project - Step by Step

#### **Option 1: Run Directly with Pre-trained Model (Recommended)**
If you just want to use the system with the existing trained model:

```bash
# Step 1: Install dependencies
pip install -r requirements.txt

# Step 2: Run the interactive dashboard
streamlit run dashboard.py
```

The dashboard will automatically open in your browser at `http://localhost:8501`

---

#### **Option 2: Retrain Model + Run Dashboard**
If you want to train a fresh model from the dataset:

```bash
# Step 1: Install dependencies
pip install -r requirements.txt

# Step 2: Train the model from scratch
python train_model.py

# Step 3: Run the interactive dashboard
streamlit run dashboard.py
```

---

### What Each Step Does:

| Step | Command | Purpose | Input | Output |
|------|---------|---------|-------|--------|
| 1 | `pip install -r requirements.txt` | Installs all required Python packages | requirements.txt | Dependencies installed |
| 2 | `python train_model.py` | Trains Random Forest model on historical data | CSV dataset | `demand_model.pkl` (model file) |
| 3 | `streamlit run dashboard.py` | Launches interactive web dashboard | Pre-trained model | Web interface at localhost:8501 |

---

### Requirements Before Starting:
- Python 3.7 or higher installed
-  `requirements.txt` file present
- `smart_grid_realistic_city_area_demand_dataset (1).csv` file present
- `demand_model.pkl` file present (for Option 1) OR dataset for training (for Option 2)

### Project Files Status:
```
✓ demand_model.pkl               - Pre-trained model (ready to use)
✓ data_preprocessing.py          - Data processing module
✓ train_model.py                 - Model training script
✓ dashboard.py                   - Streamlit web application
✓ scheduling.py                  - Load balancing recommendations
✓ smart_grid_realistic_city_area_demand_dataset (1).csv - Historical data
✓ requirements.txt               - Dependencies file
```

---

## Machine Learning Models

### Primary Model: Random Forest Regressor
- **Model Type**: Regression
- **Framework**: scikit-learn
- **Purpose**: Predicts electricity demand based on multiple features
- **Model File**: `demand_model.pkl`
- **Input Features**:
  - Hour (0-23)
  - City (encoded: 0=Mumbai, 1=Pune, 2=Nagpur, 3=Nashik)
  - Area Type (encoded: 0=Residential, 1=Commercial, 2=Industrial, 3=Agriculture)
  - Voltage (encoded numeric value)
  - Month (1-12)
  - Day of Week (0-6, where 0=Monday)
- **Output**: Predicted Demand in MW

### Model Specifications
- **Algorithm**: Random Forest
- **Number of Estimators**: 100 trees
- **Prediction Target**: Demand_MW
- **Train-Test Split**: 80% training, 20% testing

### Pre-trained Model
The project includes a pre-trained model: `demand_model.pkl`
- No additional model downloads required
- Model is automatically loaded when running the dashboard
- To retrain the model, run `train_model.py`

## Installation & Setup

### 1. Install Required Dependencies
```bash
pip install -r requirements.txt
```

Or manually install:
```bash
pip install pandas scikit-learn joblib streamlit plotly
```

### 2. Required Python Version
- Python 3.7 or higher

### 3. Dataset
- **File**: `smart_grid_realistic_city_area_demand_dataset (1).csv`
- The dataset is already included in the project
- Contains historical electricity demand data for different cities and area types

## Project Structure

```
SmartGridProject/
├── README.md                                    # Project documentation
├── train_model.py                              # Model training script
├── data_preprocessing.py                       # Data loading and preprocessing
├── dashboard.py                                # Streamlit web application
├── scheduling.py                               # Scheduling recommendation logic
├── demand_model.pkl                            # Pre-trained Random Forest model
└── smart_grid_realistic_city_area_demand_dataset (1).csv  # Historical data
```

## Usage

### Step 1: Preprocess Data
Data preprocessing is automatically handled when running the dashboard or model training.
The preprocessing includes:
- Loading CSV data
- Converting date columns to datetime format
- Creating temporal features (Month, Day of Week)
- Hour feature extraction
- Encoding categorical variables (City, Area Type, Voltage)

### Step 2: Train the Model (Optional)
To retrain the model with the dataset:
```bash
python train_model.py
```

This will:
- Load and preprocess the data
- Split data into training (80%) and testing (20%) sets
- Train a Random Forest Regressor with 100 estimators
- Save the trained model as `demand_model.pkl`

### Step 3: Run the Interactive Dashboard
```bash
streamlit run dashboard.py
```

The dashboard will open in your default browser at `http://localhost:8501`

#### Dashboard Features:
1. **Current Time Display**: Shows the current time and hour used for prediction
2. **City Selection**: Select from 4 cities (Mumbai, Pune, Nagpur, Nashik)
3. **Historical Demand Chart**: Line chart showing electricity demand trends over time
4. **Demand Predictions**: Real-time predictions for all area types in the selected city
5. **Predicted Demand Bar Chart**: Visual representation of predicted demands
6. **Smart Scheduling Recommendation**: Shows which areas need load balancing and recommended MW shifts

## Dependencies

### Core Libraries
- **pandas**: Data manipulation and analysis
- **scikit-learn**: Machine learning and preprocessing
- **joblib**: Model serialization and persistence
- **streamlit**: Interactive web dashboard framework
- **plotly**: Interactive data visualization

### Installation
Install all dependencies at once:
```bash
pip install pandas scikit-learn joblib streamlit plotly
```

## How the System Works

### 1. Data Preprocessing
- Loads the CSV dataset containing historical electricity demand
- Converts date strings to datetime objects
- Extracts temporal features (Month, Day of Week, Hour)
- Encodes categorical variables using LabelEncoder

### 2. Model Training
- Uses 6 input features to predict electricity demand
- Random Forest Regressor learns patterns from historical data
- Model is saved in pickle format for reuse

### 3. Prediction
- Accepts current hour, city, area type, voltage, month, and day of week
- Returns predicted demand in MW for each area type

### 4. Scheduling Recommendation
- Analyzes predicted demand across all areas
- Identifies highest and lowest demand areas
- Recommends shifting 25% of the demand difference to balance the grid
- Helps optimize electricity distribution

## Model Retraining

To improve model performance with new data:

1. Update the CSV file: `smart_grid_realistic_city_area_demand_dataset (1).csv`
2. Run the training script:
   ```bash
   python train_model.py
   ```
3. The new model will be saved as `demand_model.pkl`, replacing the old one

## Example Output

### Dashboard Prediction Example:
```
Residential → 150.45 MW
Commercial → 320.78 MW
Industrial → 450.12 MW
Agriculture → 85.30 MW
```

### Scheduling Recommendation Example:
```
Smart Grid Recommendation

Highest Demand Area: Industrial
Lowest Demand Area: Agriculture

Suggested Action:
Shift approximately 91.45 MW
from Agriculture grid to Industrial grid
to balance electricity supply.
```

## Technical Details

### Encoding Scheme
**Cities:**
- 0: Mumbai
- 1: Pune
- 2: Nagpur
- 3: Nashik

**Area Types:**
- 0: Residential
- 1: Commercial
- 2: Industrial
- 3: Agriculture

**Temporal Features:**
- Hour: 0-23
- Month: 1-12
- DayOfWeek: 0 (Monday) to 6 (Sunday)

## Troubleshooting

### Model File Not Found
- Ensure `demand_model.pkl` exists in the project directory
- Run `train_model.py` to generate the model file

### CSV File Not Found
- Verify the dataset file name: `smart_grid_realistic_city_area_demand_dataset (1).csv`
- Ensure it's in the same directory as the Python scripts

### Streamlit Not Found
- Install Streamlit: `pip install streamlit`

## Future Enhancements
- LSTM/RNN models for better time-series predictions
- Ensemble models combining multiple algorithms
- Real-time data integration from actual grid sensors
- Advanced load balancing algorithms
- Historical prediction accuracy reporting
- Model performance metrics dashboard

## License
This project is for educational purposes.

## Author
Smart Grid Project Team

## Support
For issues or questions, refer to the project documentation or contact the development team.

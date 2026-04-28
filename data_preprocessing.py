import pandas as pd
from sklearn.preprocessing import LabelEncoder

def load_and_preprocess():

    df = pd.read_csv("smart_grid_realistic_city_area_demand_dataset (1).csv")

    # Convert date
    df['Date'] = pd.to_datetime(df['Date'])

    # Create time features
    df['Month'] = df['Date'].dt.month
    df['DayOfWeek'] = df['Date'].dt.dayofweek

    # Encode categorical columns
    le_city = LabelEncoder()
    df['City'] = le_city.fit_transform(df['City'])

    le_area = LabelEncoder()
    df['Area_Type'] = le_area.fit_transform(df['Area_Type'])

    le_voltage = LabelEncoder()
    df['Voltage'] = le_voltage.fit_transform(df['Voltage'])

    return df
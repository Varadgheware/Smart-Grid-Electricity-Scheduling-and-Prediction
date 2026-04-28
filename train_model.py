import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
import joblib

from data_preprocessing import load_and_preprocess

df = load_and_preprocess()

X = df[['Hour','City','Area_Type','Voltage','Month','DayOfWeek']]
y = df['Demand_MW']

X_train,X_test,y_train,y_test = train_test_split(X,y,test_size=0.2)

model = RandomForestRegressor(n_estimators=100)

model.fit(X_train,y_train)

joblib.dump(model,"demand_model.pkl")

print("Model trained and saved")
"""
Event-Driven Congestion Forecasting
Model: Gradient Boosting regressor predicting congestion_index from event features.
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.preprocessing import LabelEncoder
from sklearn.ensemble import GradientBoostingRegressor
import joblib
import os

MODEL_PATH = "congestion_model.pkl"
ENCODERS_PATH = "label_encoders.pkl"

FEATURE_COLS = [
    "event_type_enc",
    "scale_enc",
    "location_enc",
    "hour",
    "duration_hours",
    "attendees",
    "is_during_event",
]


def load_data():
    if not os.path.exists("traffic.csv"):
        print("traffic.csv not found — running data_generator.py first...")
        import data_generator
        data_generator.generate_events(300).to_csv("events.csv", index=False)
        events = pd.read_csv("events.csv")
        from data_generator import generate_traffic
        generate_traffic(events).to_csv("traffic.csv", index=False)

    return pd.read_csv("traffic.csv")


def encode_features(df, encoders=None, fit=True):
    df = df.copy()
    if encoders is None:
        encoders = {}

    for col in ["event_type", "scale", "location"]:
        enc_col = f"{col}_enc"
        if fit:
            le = LabelEncoder()
            df[enc_col] = le.fit_transform(df[col].astype(str))
            encoders[col] = le
        else:
            le = encoders[col]
            df[enc_col] = le.transform(df[col].astype(str))

    return df, encoders


def train():
    df = load_data()
    df, encoders = encode_features(df, fit=True)

    X = df[FEATURE_COLS]
    y = df["congestion_index"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    model = GradientBoostingRegressor(
        n_estimators=200,
        max_depth=5,
        learning_rate=0.05,
        subsample=0.8,
        random_state=42,
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    mae = mean_absolute_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)

    print(f"Model trained  |  MAE: {mae:.4f}  |  R²: {r2:.4f}")

    joblib.dump(model, MODEL_PATH)
    joblib.dump(encoders, ENCODERS_PATH)

    return model, encoders, {"mae": mae, "r2": r2}


def load_model():
    if not os.path.exists(MODEL_PATH):
        return train()
    model = joblib.load(MODEL_PATH)
    encoders = joblib.load(ENCODERS_PATH)
    return model, encoders, {}


def predict(event_type: str, scale: str, location: str,
            hour: int, duration_hours: int, attendees: int,
            is_during_event: int = 1) -> dict:
    """
    Predict congestion index for a single event scenario.
    Returns predicted congestion (0-1) and severity label.
    """
    model, encoders, _ = load_model()

    row = pd.DataFrame([{
        "event_type": event_type,
        "scale": scale,
        "location": location,
        "hour": hour,
        "duration_hours": duration_hours,
        "attendees": attendees,
        "is_during_event": is_during_event,
    }])

    row, _ = encode_features(row, encoders=encoders, fit=False)
    ci = float(model.predict(row[FEATURE_COLS])[0])
    ci = max(0.0, min(1.0, ci))

    if ci < 0.3:
        severity = "Low"
    elif ci < 0.6:
        severity = "Moderate"
    elif ci < 0.8:
        severity = "High"
    else:
        severity = "Critical"

    return {"congestion_index": round(ci, 3), "severity": severity}


def predict_hourly_profile(event_type, scale, location, start_hour, duration_hours, attendees):
    """Return congestion predictions for each hour of the event window."""
    results = []
    for h_offset in range(-1, duration_hours + 2):
        hour = start_hour + h_offset
        if not (0 <= hour < 24):
            continue
        is_during = int(0 <= h_offset < duration_hours)
        pred = predict(event_type, scale, location, hour, duration_hours, attendees, is_during)
        results.append({"hour": hour, **pred})
    return pd.DataFrame(results)


if __name__ == "__main__":
    print("Training congestion forecasting model...\n")
    train()

    print("\nSample prediction — sports_event, large scale, Stadium Road, 15:00:")
    result = predict("sports_event", "large", "Stadium Road", 15, 4, 8000)
    print(result)

    print("\nHourly profile:")
    profile = predict_hourly_profile("sports_event", "large", "Stadium Road", 15, 4, 8000)
    print(profile.to_string(index=False))

"""
Synthetic data generator for Event-Driven Congestion forecasting.
Produces: events.csv, traffic.csv
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

SEED = 42
np.random.seed(SEED)
random.seed(SEED)

EVENT_TYPES = ["political_rally", "festival", "sports_event", "construction", "sudden_gathering"]
LOCATIONS = ["Central Square", "Stadium Road", "City Park", "Metro Hub", "Old Market"]

# Congestion impact multipliers per event type
IMPACT = {
    "political_rally":   2.8,
    "festival":          2.2,
    "sports_event":      3.1,
    "construction":      1.6,
    "sudden_gathering":  2.0,
}

# Manpower needed per event type (base units)
MANPOWER_BASE = {
    "political_rally":   40,
    "festival":          25,
    "sports_event":      50,
    "construction":      10,
    "sudden_gathering":  20,
}

SCALE_MAP = {"small": 0.5, "medium": 1.0, "large": 1.8}


def generate_events(n=200):
    start = datetime(2023, 1, 1)
    rows = []
    for i in range(n):
        etype = random.choice(EVENT_TYPES)
        scale = random.choice(list(SCALE_MAP.keys()))
        date = start + timedelta(days=random.randint(0, 730))
        duration_h = random.randint(2, 10)
        rows.append({
            "event_id": f"EVT{i:04d}",
            "event_type": etype,
            "scale": scale,
            "location": random.choice(LOCATIONS),
            "date": date.strftime("%Y-%m-%d"),
            "start_hour": random.randint(8, 18),
            "duration_hours": duration_h,
            "attendees": int(MANPOWER_BASE[etype] * SCALE_MAP[scale] * random.uniform(30, 100)),
        })
    return pd.DataFrame(rows)


def generate_traffic(events_df):
    rows = []
    for _, ev in events_df.iterrows():
        base_speed = random.uniform(35, 55)  # km/h
        multiplier = IMPACT[ev["event_type"]] * SCALE_MAP[ev["scale"]]
        for h in range(-2, ev["duration_hours"] + 2):
            hour = ev["start_hour"] + h
            if not (0 <= hour < 24):
                continue
            # During event: congestion spike
            if 0 <= h < ev["duration_hours"]:
                congestion = min(1.0, 0.3 + (multiplier - 1) * 0.25 + np.random.normal(0, 0.05))
                speed = max(5, base_speed / multiplier + np.random.normal(0, 2))
            else:
                congestion = max(0, 0.15 + np.random.normal(0, 0.03))
                speed = base_speed + np.random.normal(0, 3)

            rows.append({
                "event_id": ev["event_id"],
                "event_type": ev["event_type"],
                "scale": ev["scale"],
                "location": ev["location"],
                "date": ev["date"],
                "hour": hour,
                "duration_hours": ev["duration_hours"],
                "attendees": ev["attendees"],
                "congestion_index": round(congestion, 3),
                "avg_speed_kmh": round(speed, 1),
                "is_during_event": int(0 <= h < ev["duration_hours"]),
            })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    events = generate_events(300)
    traffic = generate_traffic(events)

    events.to_csv("events.csv", index=False)
    traffic.to_csv("traffic.csv", index=False)

    print(f"Generated {len(events)} events  →  events.csv")
    print(f"Generated {len(traffic)} traffic records  →  traffic.csv")
    print("\nSample traffic:")
    print(traffic.head(5).to_string())

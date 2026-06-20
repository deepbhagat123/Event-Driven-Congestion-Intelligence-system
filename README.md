# 🚦 Event-Driven Congestion Intelligence

An AI-powered system that forecasts traffic congestion caused by planned and unplanned events, and generates actionable deployment plans for traffic enforcement teams.

---

## Problem Statement

Political rallies, festivals, sports events, construction activities, and sudden gatherings create localized traffic breakdowns. Traditional traffic management is:

- Experience-driven with no quantified impact forecasting
- Reactive rather than proactive in resource deployment
- Unable to learn from past events systematically

**This system answers:** *How can historical and real-time data be used to forecast event-related traffic impact and recommend optimal manpower, barricading, and diversion plans?*

---

## Features

- **Congestion Forecasting** — Predicts congestion index (0–1) for any event scenario using a Gradient Boosting model (R² = 0.98, MAE = 0.03)
- **Hourly Impact Profile** — Shows congestion curve before, during, and after an event
- **Severity Classification** — Low / Moderate / High / Critical
- **Deployment Planner** — Recommends officer count, barricade points, and diversion routes
- **Interactive Dashboard** — Zero-dependency HTML dashboard with Chart.js visualizations
- **Historical Analytics** — Congestion patterns by event type, location, and scale

---

## Project Structure

```
grid_lock/
├── data_generator.py      # Synthetic event + traffic dataset generator
├── forecast.py            # ML model training and prediction engine
├── recommender.py         # Rule-based resource recommendation engine
├── app.py                 # HTML dashboard generator (no external web framework)
├── requirements.txt       # Python dependencies
│
├── events.csv             # Generated: 300 event records
├── traffic.csv            # Generated: ~2800 hourly traffic records
├── congestion_model.pkl   # Trained Gradient Boosting model
├── label_encoders.pkl     # Feature encoders
└── dashboard.html         # Generated: interactive HTML dashboard
```

---

## Setup

### Requirements

- Python 3.9+
- No internet needed to run (dashboard uses Chart.js CDN only for charts)

### Install Dependencies

```bash
pip3 install pandas numpy scikit-learn joblib plotly
```

### Generate Data & Train Model

```bash
# Step 1: Generate synthetic dataset
python3 data_generator.py

# Step 2: Train the forecasting model
python3 forecast.py
```

---

## Usage

### Launch Dashboard

```bash
python3 app.py sports        # Sports event — Stadium Road (Large, 8000 attendees)
python3 app.py rally         # Political rally — Central Square (Medium, 3000 attendees)
python3 app.py festival      # Festival — City Park (Small, 500 attendees)
python3 app.py construction  # Construction — Metro Hub (Medium, 100 workers)
```

Opens `dashboard.html` in your default browser automatically.

### Use as a Library

```python
from forecast import predict, predict_hourly_profile
from recommender import recommend

# Single prediction
result = predict("sports_event", "large", "Stadium Road", hour=15, duration_hours=4, attendees=8000)
# → {'congestion_index': 0.978, 'severity': 'Critical'}

# Hourly profile across the event window
profile = predict_hourly_profile("sports_event", "large", "Stadium Road", 15, 4, 8000)

# Get deployment recommendations
rec = recommend("sports_event", "large", "Stadium Road",
                congestion_index=0.978, severity="Critical", duration_hours=4)
# → {'recommended_manpower': 187, 'barricade_points': 25, ...}
```

---

## Model Details

| Property | Value |
|---|---|
| Algorithm | Gradient Boosting Regressor (scikit-learn) |
| Target variable | `congestion_index` (0.0 = free flow, 1.0 = gridlock) |
| Features | event type, scale, location, hour, duration, attendees, is_during_event |
| Training size | ~2260 samples (80/20 split) |
| MAE | 0.031 |
| R² | 0.983 |

### Severity Thresholds

| Severity | Congestion Index |
|---|---|
| Low | < 0.30 |
| Moderate | 0.30 – 0.59 |
| High | 0.60 – 0.79 |
| Critical | ≥ 0.80 |

---

## Deployment Recommendation Logic

| Severity | Lead Time | All Routes Active |
|---|---|---|
| Low | 0 hrs | No (1 route) |
| Moderate | 1 hr | No (1 route) |
| High | 2 hrs | No (2 routes) |
| Critical | 3 hrs | Yes (all routes) |

Manpower and barricade counts scale with event type × scale multiplier × congestion multiplier.

---

## Supported Event Types & Locations

**Event Types:** Political Rally, Festival, Sports Event, Construction, Sudden Gathering

**Locations:** Central Square, Stadium Road, City Park, Metro Hub, Old Market

---

## Extending the System

- **Real data:** Replace `data_generator.py` output with actual traffic sensor + event CSV exports
- **More locations:** Add entries to `DIVERSION_ROUTES` and `LOCATIONS` in `data_generator.py`
- **Retrain:** Delete `congestion_model.pkl` and run `python3 forecast.py`
- **Custom scenarios:** Pass any keyword args to `build_dashboard()` in `app.py`

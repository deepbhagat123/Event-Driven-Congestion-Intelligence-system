"""
Event-Driven Congestion Intelligence — Self-contained HTML Dashboard
No external packages needed. Generates dashboard.html and opens it in your browser.

Usage: python3 app.py
"""

import json
import os
import webbrowser
import http.server
import threading
from forecast import predict_hourly_profile, predict
from recommender import recommend
import pandas as pd


# ─── Build HTML for a given scenario ─────────────────────────────────────────

def build_dashboard(
    event_type="sports_event",
    scale="large",
    location="Stadium Road",
    start_hour=15,
    duration_hours=4,
    attendees=8000,
):
    profile = predict_hourly_profile(
        event_type, scale, location, start_hour, duration_hours, attendees
    )
    peak_pred = predict(event_type, scale, location,
                        start_hour + 1, duration_hours, attendees, 1)
    rec = recommend(
        event_type, scale, location,
        peak_pred["congestion_index"], peak_pred["severity"], duration_hours
    )

    # Analytics from traffic.csv
    analytics_html = ""
    if os.path.exists("traffic.csv"):
        df = pd.read_csv("traffic.csv")
        by_type = df.groupby("event_type")["congestion_index"].mean().sort_values(ascending=False)
        by_loc  = df.groupby("location")["congestion_index"].mean().sort_values(ascending=False)

        type_labels = json.dumps([t.replace("_", " ").title() for t in by_type.index.tolist()])
        type_vals   = json.dumps([round(v, 3) for v in by_type.values.tolist()])
        loc_labels  = json.dumps(by_loc.index.tolist())
        loc_vals    = json.dumps([round(v, 3) for v in by_loc.values.tolist()])

        analytics_html = f"""
        <div class="section">
          <h2>📈 Analytics — Historical Dataset</h2>
          <div class="chart-row">
            <div class="chart-box">
              <canvas id="typeChart"></canvas>
            </div>
            <div class="chart-box">
              <canvas id="locChart"></canvas>
            </div>
          </div>
        </div>
        <script>
          new Chart(document.getElementById('typeChart'), {{
            type: 'bar',
            data: {{
              labels: {type_labels},
              datasets: [{{ label: 'Avg Congestion Index', data: {type_vals},
                backgroundColor: ['#e74c3c','#e67e22','#f39c12','#27ae60','#2980b9'] }}]
            }},
            options: {{ plugins: {{ title: {{ display: true, text: 'Congestion by Event Type' }} }},
                       scales: {{ y: {{ min: 0, max: 1 }} }} }}
          }});
          new Chart(document.getElementById('locChart'), {{
            type: 'bar',
            data: {{
              labels: {loc_labels},
              datasets: [{{ label: 'Avg Congestion Index', data: {loc_vals},
                backgroundColor: ['#8e44ad','#2980b9','#27ae60','#e67e22','#c0392b'] }}]
            }},
            options: {{ plugins: {{ title: {{ display: true, text: 'Congestion by Location' }} }},
                       scales: {{ y: {{ min: 0, max: 1 }} }} }}
          }});
        </script>
        """

    # Profile chart data
    hours  = json.dumps(profile["hour"].tolist())
    ci_vals = json.dumps(profile["congestion_index"].tolist())
    event_start = start_hour
    event_end   = start_hour + duration_hours

    sev_color = {
        "Low": "#27ae60", "Moderate": "#f39c12",
        "High": "#e67e22", "Critical": "#e74c3c"
    }.get(peak_pred["severity"], "#95a5a6")

    routes_html = "".join(
        f'<li>→ {r}</li>' for r in rec["active_diversion_routes"]
    )

    priority_class = {
        "Critical": "badge-critical", "High": "badge-high",
        "Moderate": "badge-moderate", "Low": "badge-low"
    }.get(rec["severity"], "badge-low")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>🚦 Event Congestion Intelligence</title>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            background: #0f1117; color: #e0e0e0; }}
    header {{ background: linear-gradient(135deg, #1a1f2e, #2d3561);
              padding: 24px 32px; border-bottom: 2px solid #e74c3c; }}
    header h1 {{ font-size: 1.8rem; color: #fff; }}
    header p  {{ color: #aaa; margin-top: 4px; font-size: 0.9rem; }}
    .container {{ max-width: 1200px; margin: 0 auto; padding: 24px 16px; }}
    .section {{ background: #1a1f2e; border-radius: 12px;
                padding: 24px; margin-bottom: 24px;
                border: 1px solid #2a2f45; }}
    h2 {{ font-size: 1.2rem; margin-bottom: 18px; color: #ccc; }}
    .metrics {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
                gap: 16px; margin-bottom: 20px; }}
    .metric {{ background: #252b3d; border-radius: 8px; padding: 16px;
               text-align: center; border: 1px solid #2a2f45; }}
    .metric .value {{ font-size: 2rem; font-weight: 700; color: #fff; }}
    .metric .label {{ font-size: 0.8rem; color: #888; margin-top: 4px; }}
    .chart-row {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }}
    .chart-box {{ background: #252b3d; border-radius: 8px; padding: 16px; }}
    canvas {{ max-height: 320px; }}
    .deploy-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }}
    .deploy-card {{ background: #252b3d; border-radius: 8px; padding: 20px;
                    border-left: 4px solid #e74c3c; }}
    .deploy-card h3 {{ font-size: 0.85rem; color: #888; margin-bottom: 8px; }}
    .deploy-card .val {{ font-size: 1.6rem; font-weight: 700; color: #fff; }}
    ul.routes {{ list-style: none; padding: 0; }}
    ul.routes li {{ padding: 8px 12px; margin: 6px 0;
                    background: #1e2a1e; border-left: 3px solid #27ae60;
                    border-radius: 4px; color: #7defa7; font-size: 0.95rem; }}
    .badge {{ display: inline-block; padding: 6px 16px; border-radius: 20px;
              font-size: 0.9rem; font-weight: 600; }}
    .badge-critical {{ background: #5c1616; color: #ff6b6b; }}
    .badge-high     {{ background: #4a2800; color: #ff9f43; }}
    .badge-moderate {{ background: #3d3300; color: #ffc107; }}
    .badge-low      {{ background: #0d3321; color: #55efc4; }}
    .priority-box {{ margin-top: 16px; padding: 14px 18px; border-radius: 8px;
                     background: #252b3d; font-size: 0.95rem; line-height: 1.5; }}
    @media (max-width: 700px) {{
      .chart-row, .deploy-grid {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <header>
    <h1>🚦 Event-Driven Congestion Intelligence</h1>
    <p>AI-powered traffic impact forecasting &amp; resource deployment planner</p>
  </header>

  <div class="container">

    <!-- ── Scenario ── -->
    <div class="section">
      <h2>📋 Current Scenario</h2>
      <div class="metrics">
        <div class="metric">
          <div class="value">{event_type.replace('_',' ').title()}</div>
          <div class="label">Event Type</div>
        </div>
        <div class="metric">
          <div class="value">{scale.title()}</div>
          <div class="label">Scale</div>
        </div>
        <div class="metric">
          <div class="value">{location}</div>
          <div class="label">Location</div>
        </div>
        <div class="metric">
          <div class="value">{start_hour:02d}:00 – {(start_hour+duration_hours):02d}:00</div>
          <div class="label">Event Window</div>
        </div>
        <div class="metric">
          <div class="value">{attendees:,}</div>
          <div class="label">Attendees</div>
        </div>
      </div>
    </div>

    <!-- ── Forecast ── -->
    <div class="section">
      <h2>📊 Congestion Forecast</h2>
      <div class="metrics">
        <div class="metric">
          <div class="value" style="color:{sev_color}">{peak_pred['congestion_index']:.3f}</div>
          <div class="label">Peak Congestion Index</div>
        </div>
        <div class="metric">
          <div class="value" style="color:{sev_color}">{peak_pred['severity']}</div>
          <div class="label">Severity</div>
        </div>
        <div class="metric">
          <div class="value">{duration_hours}h</div>
          <div class="label">Event Duration</div>
        </div>
      </div>
      <div class="chart-box" style="margin-top:8px;">
        <canvas id="profileChart"></canvas>
      </div>
    </div>

    <!-- ── Deployment Plan ── -->
    <div class="section">
      <h2>📋 Deployment Plan</h2>
      <div class="deploy-grid">
        <div class="deploy-card">
          <h3>👮 Manpower Required</h3>
          <div class="val">{rec['recommended_manpower']} officers</div>
        </div>
        <div class="deploy-card">
          <h3>🚧 Barricade Points</h3>
          <div class="val">{rec['barricade_points']}</div>
        </div>
        <div class="deploy-card">
          <h3>⏱ Lead Time</h3>
          <div class="val">{rec['lead_time_hours']} hr(s)</div>
        </div>
        <div class="deploy-card">
          <h3>🛣️ Active Diversion Routes</h3>
          <div class="val">{len(rec['active_diversion_routes'])}</div>
        </div>
      </div>

      <div style="margin-top:20px;">
        <h3 style="color:#888; font-size:0.9rem; margin-bottom:10px;">DIVERSION ROUTES</h3>
        <ul class="routes">{routes_html}</ul>
      </div>

      <div class="priority-box">
        <strong>Priority:</strong>
        <span class="badge {priority_class}">{rec['severity']}</span>
        &nbsp; {rec['deployment_priority']}
      </div>
    </div>

    {analytics_html}

  </div>

  <script>
    const ctx = document.getElementById('profileChart').getContext('2d');
    const hours = {hours};
    const ciVals = {ci_vals};
    const bgColors = hours.map(h => (h >= {event_start} && h < {event_end})
      ? 'rgba(231,76,60,0.25)' : 'rgba(52,152,219,0.15)');

    new Chart(ctx, {{
      type: 'line',
      data: {{
        labels: hours.map(h => h + ':00'),
        datasets: [{{
          label: 'Congestion Index',
          data: ciVals,
          borderColor: '#e74c3c',
          backgroundColor: bgColors,
          borderWidth: 3,
          pointRadius: 6,
          pointHoverRadius: 8,
          fill: true,
          tension: 0.3,
        }}]
      }},
      options: {{
        responsive: true,
        plugins: {{
          legend: {{ labels: {{ color: '#ccc' }} }},
          tooltip: {{ callbacks: {{
            afterLabel: ctx => {{
              const h = hours[ctx.dataIndex];
              return (h >= {event_start} && h < {event_end}) ? '⚡ During event' : 'Pre/post event';
            }}
          }} }}
        }},
        scales: {{
          y: {{ min: 0, max: 1.05, ticks: {{ color: '#aaa' }},
               grid: {{ color: '#2a2f45' }},
               title: {{ display: true, text: 'Congestion Index', color: '#aaa' }} }},
          x: {{ ticks: {{ color: '#aaa' }}, grid: {{ color: '#2a2f45' }},
               title: {{ display: true, text: 'Hour of Day', color: '#aaa' }} }}
        }}
      }}
    }});
  </script>
</body>
</html>"""

    return html


def generate(output="dashboard.html", **kwargs):
    html = build_dashboard(**kwargs)
    with open(output, "w") as f:
        f.write(html)
    print(f"Dashboard written → {output}")
    return output


if __name__ == "__main__":
    import sys

    # Regenerate for a few scenarios via CLI args (optional)
    scenarios = {
        "sports":       dict(event_type="sports_event",    scale="large",  location="Stadium Road",  start_hour=15, duration_hours=4, attendees=8000),
        "rally":        dict(event_type="political_rally", scale="medium", location="Central Square", start_hour=10, duration_hours=6, attendees=3000),
        "festival":     dict(event_type="festival",        scale="small",  location="City Park",      start_hour=12, duration_hours=8, attendees=500),
        "construction": dict(event_type="construction",    scale="medium", location="Metro Hub",      start_hour=9,  duration_hours=10, attendees=100),
    }

    key = sys.argv[1] if len(sys.argv) > 1 else "sports"
    scenario = scenarios.get(key, scenarios["sports"])

    out = generate(output="dashboard.html", **scenario)
    webbrowser.open(f"file://{os.path.abspath(out)}")
    print(f"Opened in browser. Run with: python3 app.py [sports|rally|festival|construction]")

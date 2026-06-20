"""
Resource Recommendation Engine
Given a predicted congestion index + event details, recommend:
  - Manpower (officers)
  - Barricade points
  - Diversion routes
"""

DIVERSION_ROUTES = {
    "Central Square":  ["Ring Road North", "Bypass Lane 3", "Underpass Route A"],
    "Stadium Road":    ["Highway 7 Bypass", "Eastern Ring Road", "Flyover Route B"],
    "City Park":       ["Green Avenue", "West Corridor", "Park Lane Alternate"],
    "Metro Hub":       ["Metro Connector Road", "Sub-City Bypass", "Bridge Route C"],
    "Old Market":      ["Heritage Bypass", "Southgate Road", "Market Loop Diversion"],
}

SCALE_MULTIPLIER = {"small": 0.6, "medium": 1.0, "large": 1.7}

BASE_MANPOWER = {
    "political_rally":   45,
    "festival":          28,
    "sports_event":      55,
    "construction":      12,
    "sudden_gathering":  22,
}

BASE_BARRICADES = {
    "political_rally":   8,
    "festival":          5,
    "sports_event":      10,
    "construction":      4,
    "sudden_gathering":  6,
}


def recommend(event_type: str, scale: str, location: str,
              congestion_index: float, severity: str, duration_hours: int) -> dict:
    """
    Generate operational recommendations.
    """
    scale_mult = SCALE_MULTIPLIER.get(scale, 1.0)
    congestion_mult = 1.0 + congestion_index  # 1.0 – 2.0

    # Manpower
    base_mp = BASE_MANPOWER.get(event_type, 20)
    manpower = int(base_mp * scale_mult * congestion_mult)

    # Barricade points
    base_b = BASE_BARRICADES.get(event_type, 4)
    barricades = int(base_b * scale_mult * (1 + 0.5 * congestion_index))

    # Diversion routes
    routes = DIVERSION_ROUTES.get(location, ["Main Bypass", "Ring Road"])
    if severity in ("Low", "Moderate"):
        active_routes = routes[:1]
    elif severity == "High":
        active_routes = routes[:2]
    else:
        active_routes = routes  # all routes for Critical

    # Deployment priority
    if severity == "Critical":
        priority = "IMMEDIATE — deploy all resources before event starts"
        lead_time_h = 3
    elif severity == "High":
        priority = "HIGH — pre-deploy 2 hrs before event"
        lead_time_h = 2
    elif severity == "Moderate":
        priority = "MODERATE — standard pre-deployment 1 hr before event"
        lead_time_h = 1
    else:
        priority = "LOW — routine monitoring sufficient"
        lead_time_h = 0

    return {
        "event_type": event_type,
        "scale": scale,
        "location": location,
        "severity": severity,
        "congestion_index": round(congestion_index, 3),
        "recommended_manpower": manpower,
        "barricade_points": barricades,
        "active_diversion_routes": active_routes,
        "lead_time_hours": lead_time_h,
        "deployment_priority": priority,
        "estimated_duration_hours": duration_hours,
    }


def format_recommendation(rec: dict) -> str:
    lines = [
        f"{'='*55}",
        f"  EVENT-DRIVEN CONGESTION — DEPLOYMENT PLAN",
        f"{'='*55}",
        f"  Location     : {rec['location']}",
        f"  Event Type   : {rec['event_type'].replace('_', ' ').title()}",
        f"  Scale        : {rec['scale'].title()}",
        f"  Severity     : {rec['severity']}  (CI={rec['congestion_index']})",
        f"  Duration     : {rec['estimated_duration_hours']} hrs",
        f"{'─'*55}",
        f"  Manpower     : {rec['recommended_manpower']} officers",
        f"  Barricades   : {rec['barricade_points']} points",
        f"  Lead Time    : {rec['lead_time_hours']} hr(s) before event",
        f"{'─'*55}",
        f"  Diversion Routes:",
    ]
    for r in rec["active_diversion_routes"]:
        lines.append(f"    → {r}")
    lines += [
        f"{'─'*55}",
        f"  Priority: {rec['deployment_priority']}",
        f"{'='*55}",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    from forecast import predict

    scenarios = [
        ("sports_event", "large", "Stadium Road", 15, 4, 8000),
        ("political_rally", "medium", "Central Square", 10, 6, 3000),
        ("festival", "small", "City Park", 12, 8, 500),
        ("construction", "medium", "Metro Hub", 9, 10, 100),
    ]

    for ev_type, scale, loc, hour, dur, att in scenarios:
        pred = predict(ev_type, scale, loc, hour, dur, att)
        rec = recommend(ev_type, scale, loc, pred["congestion_index"], pred["severity"], dur)
        print(format_recommendation(rec))
        print()

from datetime import datetime


# Simulated vessel data for development purposes.
VESSELS = [
    {
        "vessel_name": "DEMO VESSEL ALPHA",
        "imo": None,
        "latitude": 35.85,
        "longitude": -5.75,
        "speed_knots": 14.5,
        "course_degrees": 275.0,
        "reported_at": "2026-12-30T09:15:00Z",
        "origin": "Singapore",
        "destination": "Rotterdam",
        "original_eta": "2027-01-05",
        "revised_eta": "2027-01-08",
        "status": "Underway",
        "source": "Simulated development data",
        "is_live": False
    },
    {
        "vessel_name": "DEMO VESSEL BETA",
        "imo": None,
        "latitude": 40.65,
        "longitude": -74.05,
        "speed_knots": 0.0,
        "course_degrees": None,
        "reported_at": "2026-12-30T09:20:00Z",
        "origin": "Rotterdam",
        "destination": "New York",
        "original_eta": "2027-01-04",
        "revised_eta": "2027-01-04",
        "status": "At anchor",
        "source": "Simulated development data",
        "is_live": False
    }
]


def find_vessel(vessel_name):
    """Find a vessel by its name."""

    for vessel in VESSELS:
        if vessel["vessel_name"].lower() == vessel_name.strip().lower():
            return vessel

    return None


def calculate_delay(original_eta, revised_eta):
    """Calculate the schedule variance in days."""

    original = datetime.strptime(original_eta, "%Y-%m-%d")
    revised = datetime.strptime(revised_eta, "%Y-%m-%d")

    return (revised - original).days


def get_vessel_report(vessel_name):
    """Generate a vessel tracking report."""

    vessel = find_vessel(vessel_name)

    if vessel is None:
        return None

    delay = calculate_delay(
        vessel["original_eta"],
        vessel["revised_eta"]
    )

    if delay > 0:
        schedule_status = "Delayed"
    elif delay < 0:
        schedule_status = "Ahead of schedule"
    else:
        schedule_status = "On schedule"

    return {
        **vessel,
        "delay_days": delay,
        "schedule_status": schedule_status,
        "delay_reason": "Unknown - no verified evidence"
    }

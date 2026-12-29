"""Convert a VesselAPI response into one record for a last-reported position."""

from datetime import datetime, timedelta, timezone

FRESH_FOR = timedelta(minutes=60)
UTC = timezone.utc


def _utc(value):
    if not isinstance(value, str):
        return None
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if stamp.tzinfo is not None:
            return stamp.astimezone(UTC)
    except (ValueError, OverflowError):
        pass
    return None


def _number(value, low, high):
    if type(value) in (int, float) and low <= value <= high:
        return value
    return None


def _object(value):
    return value if isinstance(value, dict) else {}


def _text(value):
    if isinstance(value, str):
        return "".join(c for c in value if c.isprintable()).strip() or None
    return None


def _timestamp(value):
    return value.isoformat().replace("+00:00", "Z") if value is not None else None


def _id(value):
    digits = str(value)
    if len(digits) in (7, 9) and digits.isascii() and digits.isdigit() and int(digits):
        return digits
    return None


def normalize_position(data, identifier, id_type, *, now=None):
    """Check identity before joining the static, AIS and voyage records."""
    position = _object(data.get("vesselPosition"))
    vessel = _object(data.get("vessel"))
    voyage = _object(data.get("vesselEta"))
    check = _object(data.get("positionCheck"))
    if not position:
        raise ValueError("No position report available.")
    if check.get("identity_match") is False:
        raise ValueError("Provider flagged a vessel identity mismatch.")
    ids = {}
    for field in ("imo", "mmsi"):
        values = {_id(record.get(field)) for record in (position, vessel)} - {None}
        if len(values) > 1:
            raise ValueError("Position and vessel identifiers conflict.")
        ids[field] = next(iter(values), None)
    if ids.get(id_type) != str(identifier):
        raise ValueError("The returned identity does not match the request.")

    lat = _number(position.get("latitude"), -90, 90)
    lon = _number(position.get("longitude"), -180, 180)
    if lat is None or lon is None:
        raise ValueError("Missing or invalid position coordinates.")

    warnings = []
    if any(ids[k] and _id(voyage.get(k)) not in (None, ids[k]) for k in ids):
        voyage = {}
        warnings.append("Destination and ETA omitted due to conflicting vessel IDs.")
    if position.get("suspected_glitch") is True:
        warnings.append("Provider flagged this position as potentially unreliable.")
    if check.get("exceeds_typical_speed") is True:
        warnings.append("Movement between reports exceeded the typical speed range.")

    received = now or datetime.now(UTC)
    if received.tzinfo is None:
        raise ValueError("Use a timezone-aware reference time.")
    stamp = _utc(position.get("timestamp"))
    age = received - stamp if stamp else None
    if age is None:
        freshness = "unknown"
        warnings.append("Missing or invalid AIS timestamp.")
    elif age < timedelta(0):
        freshness = "future"
        warnings.append("Position timestamp is in the future. Check clock accuracy.")
    elif age > FRESH_FOR:
        freshness = "stale"
        warnings.append("Last report is more than 60 minutes old.")
    else:
        freshness = "recent"

    speed = _number(position.get("sog"), 0, 102.2)
    average = _number(vessel.get("speed_calculated_avg"), 0, 102.2)
    speed_change = None
    if speed is not None and average and average >= 0.01:
        speed_change = round((speed / average - 1) * 100, 1)

    status = position.get("nav_status")
    return {
        **ids,
        "vessel_name": _text(position.get("vessel_name")) or _text(vessel.get("name")),
        "latitude": lat,
        "longitude": lon,
        "speed_knots": speed,
        "average_speed_knots": average,
        "speed_vs_average_pct": speed_change,
        "course_degrees": _number(position.get("cog"), 0, 359.9),
        "nav_status": status if type(status) is int and 0 <= status <= 15 else None,
        "reported_at": _timestamp(stamp),
        "retrieved_at": _timestamp(received.astimezone(UTC)),
        "age_seconds": int(age.total_seconds()) if age is not None and age >= timedelta(0) else None,
        "freshness": freshness,
        "destination": _text(voyage.get("destination_port")) or _text(voyage.get("destination")),
        "reported_eta": _timestamp(_utc(voyage.get("eta"))),
        "eta_reported_at": _timestamp(_utc(voyage.get("timestamp"))),
        "delay_days": None,
        "delay_reason": None,
        "warnings": warnings,
        "source": "VesselAPI (terrestrial AIS)",
        "source_url": f"https://api.vesselapi.com/v1/vessel/{identifier}/position?filter.idType={id_type}",
    }

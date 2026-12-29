"""Read-only VesselAPI client for local lookups. No automatic retries or redirects."""

import json
import os
from http.client import HTTPSConnection, HTTPException
from pathlib import Path
from urllib.parse import urlencode

HOST = "api.vesselapi.com"
ENV_FILE = Path(__file__).resolve().parents[1] / ".env"
MAX_BYTES = 2_000_000


class VesselAPIError(RuntimeError):
    """An error suitable for display without credentials or raw response data."""


def load_api_key():
    """Prefer the project's .env over a possibly stale PowerShell variable."""
    key = os.getenv("VESSEL_API_KEY", "").strip()
    try:
        lines = ENV_FILE.read_text(encoding="utf-8-sig").splitlines()
    except FileNotFoundError:
        lines = []
    except (OSError, UnicodeError):
        raise VesselAPIError("Cannot read the project .env file as UTF-8.") from None

    for line in lines:
        name, sep, value = line.partition("=")
        if sep and name.strip() == "VESSEL_API_KEY":
            key = value.strip()
            if len(key) >= 2 and key[0] == key[-1] and key[0] in ("'", '"'):
                key = key[1:-1].strip()
            break
    if not key:
        raise VesselAPIError("Set VESSEL_API_KEY in the .env file beside app.py.")
    if not key.isascii() or not key.isprintable() or " " in key:
        raise VesselAPIError("Use only the key in .env, without spaces or a Bearer prefix.")
    return key


def _get(path, params):
    key = load_api_key()
    connection = HTTPSConnection(HOST, timeout=20)
    try:
        connection.request(
            "GET", f"/v1/{path}?{urlencode(params)}",
            headers={"Authorization": f"Bearer {key}", "Accept": "application/json"},
        )
        response = connection.getresponse()
        if response.status != 200:
            messages = {
                400: "Check the vessel identifier or search text.",
                401: "VesselAPI rejected the key. Check the project .env first.",
                403: "Access denied. Check your VesselAPI account.",
                404: "No recent report available for this lookup.",
                429: "Request limit reached. Wait before retrying or check your quota.",
            }
            reason = messages.get(response.status, "VesselAPI request failed. Try later.")
            raise VesselAPIError(f"HTTP {response.status}: {reason}")
        body = response.read(MAX_BYTES + 1)
    except TimeoutError:
        raise VesselAPIError("VesselAPI timed out. Try again later.") from None
    except (OSError, HTTPException):
        raise VesselAPIError("Connection failed. Check internet access and try again.") from None
    finally:
        connection.close()

    if len(body) > MAX_BYTES:
        raise VesselAPIError("Response exceeds the supported size.")
    try:
        data = json.loads(body)
    except (ValueError, RecursionError):
        raise VesselAPIError("VesselAPI returned invalid JSON.") from None
    if not isinstance(data, dict) or "error" in data:
        raise VesselAPIError("Unexpected VesselAPI response.")
    return data


def valid_id(value, kind):
    digits = str(value)
    return (digits.isascii() and digits.isdigit()
            and len(digits) == {"imo": 7, "mmsi": 9}.get(kind) and int(digits) > 0)


def get_vessel_position(vessel_id, id_type="imo"):
    """Return the provider response for a single identifier."""
    identifier = str(vessel_id).strip()
    if not valid_id(identifier, id_type):
        raise ValueError("Use a seven-digit IMO or nine-digit MMSI.")
    return _get(f"vessel/{identifier}/position", {"filter.idType": id_type})


def search_vessels(name):
    """Return up to 20 candidates and whether additional pages exist."""
    name = name.strip()
    if not name or len(name) > 100:
        raise ValueError("Enter a vessel name of 1 to 100 characters.")
    data = _get("search/vessels", {"filter.name": name, "pagination.limit": 20})
    rows = data.get("vessels")
    if not isinstance(rows, list):
        raise VesselAPIError("Missing vessel search results.")
    choices = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        for kind in ("imo", "mmsi"):
            if valid_id(row.get(kind), kind):
                choices.append((row.get("name") or name, kind, str(row[kind])))
                break
    if not choices:
        raise VesselAPIError("No matching vessel with a usable ID. Try its IMO or MMSI.")
    pagination = data.get("pagination") or {}
    more = len(rows) >= 20 or bool(data.get("nextToken")) or (
        isinstance(pagination, dict) and bool(pagination.get("nextToken"))
    )
    return choices, more

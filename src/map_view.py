"""Display a single, validated position. No API calls or shared state."""

from datetime import datetime

import pydeck as pdk

from src.lookup import navigation_status


ZOOMS = {"Coast": 7, "Port": 11, "Region": 4, "World": 1}
SATELLITE_STYLE = "/app/static/satellite.json"
# The Web Mercator basemap cannot represent latitude all the way to the poles.
MAX_LATITUDE = 85.05112878


def number(value, unit, *, decimals=1):
    return "Unavailable" if value is None else f"{value:.{decimals}f}{unit}"


def utc_label(value):
    """The input is a normalized UTC timestamp or a simulated date."""
    if not value:
        return "Unavailable"
    date = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return date.strftime("%d %b %Y · %H:%M:%S UTC" if "T" in value else "%d %b %Y")


def coordinates(report):
    lat, lon = report["latitude"], report["longitude"]
    return f"{abs(lat):.5f}° {'S' if lat < 0 else 'N'}, {abs(lon):.5f}° {'W' if lon < 0 else 'E'}"


def position_map(report, scale, *, satellite=False):
    """Return a Deck map or None outside the extent of the basemap."""
    lat, lon = report["latitude"], report["longitude"]
    if abs(lat) > MAX_LATITUDE:
        return None

    # Keep the provider response, credentials and untrusted strings out of the map.
    warning = bool(report.get("warnings"))
    color = [184, 82, 12] if warning else [0, 114, 108]
    if satellite:
        color = [255, 176, 60] if warning else [54, 255, 215]
    point = [{"point": [lon, lat],
              "speed": number(report["speed_knots"], " kn"),
              "status": navigation_status(report),
              "at": utc_label(report["reported_at"]),
              "coords": coordinates(report)}]
    # In pydeck, an unquoted string is a data column rather than a literal unit.
    common = dict(data=point, get_position="point", radius_units="'pixels'",
                  stroked=True, line_width_units="'pixels'", pickable=True)
    layers = [
        pdk.Layer("ScatterplotLayer", id="halo", get_radius=28, get_line_width=1.5,
                  get_fill_color=color + [40], get_line_color=color + [135], **common),
        pdk.Layer("ScatterplotLayer", id="position", get_radius=11, get_line_width=3,
                  get_fill_color=color,
                  get_line_color=[6, 29, 46] if satellite else [255, 255, 255], **common),
    ]
    return pdk.Deck(
        layers=layers,
        # With no explicit map style, Streamlit follows the viewer's Light/Dark theme.
        map_provider="maplibre" if satellite else "carto",
        map_style=SATELLITE_STYLE if satellite else None,
        initial_view_state=pdk.ViewState(latitude=lat, longitude=lon, zoom=ZOOMS[scale]),
        tooltip={"text": "{status} · {speed}\n{coords}\n{at}"},
    )

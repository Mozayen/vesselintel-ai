"""VesselIntel AI map. Start with python -m streamlit run map_app.py."""

from html import escape
from pathlib import Path

import streamlit as st

from src import lookup
from src.map_view import ZOOMS, coordinates, number, position_map, utc_label
from src.vessel_api import VesselAPIError
from src.vessel_tracker import VESSELS, get_vessel_report


def clear_lookup():
    """A new query or change of mode must never leave an old pin on screen."""
    for key in ("matches", "selected_vessel", "position_report", "lookup_error"):
        st.session_state.pop(key, None)


def request_position(candidate):
    clear_lookup()
    st.session_state.selected_vessel = candidate
    try:
        with st.spinner("Fetching the last reported position…"):
            st.session_state.position_report = lookup.position(candidate)
    except (ValueError, VesselAPIError) as error:
        st.session_state.lookup_error = str(error)


def start_lookup(query):
    clear_lookup()
    try:
        with st.spinner("Checking vessel identity…"):
            result = lookup.search(query)
    except (ValueError, VesselAPIError) as error:
        st.session_state.lookup_error = str(error)
        return
    if result.needs_choice:
        st.session_state.matches = result
    else:
        request_position(result.candidates[0])


def live_controls():
    with st.form("vessel_search", border=False):
        field, submit = st.columns([4, 1], vertical_alignment="bottom")
        query = field.text_input(
            "Vessel name, IMO or MMSI", max_chars=100,
            placeholder="Search by name or ID, e.g. 9811000", key="query",
        )
        if submit.form_submit_button("Search", type="primary", width="stretch"):
            start_lookup(query)


def live_result():
    state = st.session_state
    result = state.get("matches")
    if result:
        st.info("Select the correct vessel by its identifier." + (
            " Only the first page is shown. Narrow your search if needed." if result.more else ""
        ))
        with st.form("choose_match", border=False):
            field, submit = st.columns([4, 1], vertical_alignment="bottom")
            choice = field.selectbox(
                "Matching vessels", result.candidates, index=None,
                format_func=lambda item: item.label, placeholder="Choose a vessel",
            )
            if submit.form_submit_button("Show position", width="stretch", type="primary"):
                if choice is None:
                    st.warning("Choose a matching vessel first.")
                else:
                    request_position(choice)
                    st.rerun()

    vessel = state.get("selected_vessel")
    if vessel:
        label, refresh = st.columns([3, 1], vertical_alignment="center")
        label.caption(f"Tracking {vessel.kind.upper()} {vessel.identifier} · VesselAPI · On demand")
        if refresh.button("Refresh position", icon=":material/refresh:", width="stretch"):
            request_position(vessel)

    if state.get("lookup_error"):
        st.error(state.lookup_error)
    elif not vessel and not result:
        st.info("Search to load a position. An ID uses one request. A name search uses an "
                "additional request. Your key stays in the local .env file.")
    return state.get("position_report")


def report_panel(report, demo):
    """Emit text-only field values. Never treat a provider name as HTML or Markdown."""
    speed = number(report["speed_knots"], " kn")
    course = number(report.get("course_degrees"), "°")
    fields = [
        ("Navigation", lookup.navigation_status(report)),
        ("Position reported", utc_label(report["reported_at"])),
        ("Destination", report.get("destination") or "Unavailable"),
    ]
    if demo:
        fields.extend([
            ("Original ETA", utc_label(report["original_eta"])),
            ("Revised ETA", utc_label(report["revised_eta"])),
        ])
        days = report["delay_days"]
        delay = "On schedule"
        if days:
            unit = "day" if abs(days) == 1 else "days"
            direction = "late" if days > 0 else "early"
            delay = f"{abs(days)} {unit} {direction}"
        note = "Simulated schedule comparison. No delay cause verified."
        identity = "SIMULATED VESSEL"
    else:
        fields.append(("Reported ETA", utc_label(report["reported_eta"])))
        delay = "Unknown"
        note = "An original schedule for this port call is required to measure a delay."
        identity = " · ".join(
            f"{key.upper()} {report[key]}" for key in ("imo", "mmsi") if report[key]
        )

    rows = "".join(
        f"<div><dt>{label}</dt><dd>{escape(value)}</dd></div>" for label, value in fields
    )
    name = escape(report.get("vessel_name") or "Unnamed vessel")
    st.html(f"""
      <section class="vi-report" aria-label="Vessel report">
        <div class="vi-id">{escape(identity)}</div>
        <h2>{name}</h2>
        <div class="vi-motion">
          <div>Speed over ground<strong>{speed}</strong></div>
          <div>Course over ground<strong>{course}</strong></div>
        </div>
        <dl>{rows}</dl>
        <div class="vi-delay">Schedule <strong>{delay}</strong></div>
        <small>{note}</small>
      </section>
    """)


def show_position(report, demo, satellite):
    if not demo:
        age = report["age_seconds"]
        elapsed = f" · {age // 60}m {age % 60}s old" if age is not None else ""
        st.caption(f"At lookup · {utc_label(report['retrieved_at'])} · "
                   f"Position {report['freshness']}{elapsed}")
        for warning in report["warnings"]:
            st.warning(warning)

    chart, panel = st.columns([1.85, 1], gap="medium")
    with chart:
        with st.container(border=True, key="position"):
            st.subheader("Last reported position")
            scale_box, focus = st.columns([2.5, 1], vertical_alignment="bottom")
            scale = scale_box.selectbox("Map scale", list(ZOOMS), label_visibility="collapsed")
            if focus.button("Recenter", icon=":material/my_location:", width="stretch"):
                st.session_state.focus = st.session_state.get("focus", 0) + 1
            deck = position_map(report, scale, satellite=satellite)
            coords = coordinates(report)
            if deck is None:
                st.warning("This position is outside the map projection. Use the coordinates below.")
            else:
                view_id = f"{report['latitude']}_{report['longitude']}_{scale}_{satellite}"
                background = "Satellite imagery (2025)" if satellite else "Map"
                selected = st.pydeck_chart(
                    deck, height=405, on_select="rerun",
                    key=f"map_{view_id}_{st.session_state.get('focus', 0)}",
                    alt=f"{background} with last reported vessel position at {coords}",
                )
                if satellite:
                    source = "simulated" if demo else "from the last AIS report"
                    st.caption(
                        f"**2025 satellite mosaic.** The marker is {source}. "
                        "The imagery cannot confirm the vessel’s location or delay."
                    )
                    st.caption(
                        "EOxCloudless [https://cloudless.eox.at](https://cloudless.eox.at/) by "
                        "[EOX IT Services GmbH](https://eox.at/) "
                        "(Contains modified Copernicus Sentinel data 2025) · "
                        "[EOX Maps](https://maps.eox.at/) · "
                        "[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)"
                    )
                if any(selected.selection.indices.values()):
                    st.text(f"{lookup.navigation_status(report)} · "
                            f"{number(report['speed_knots'], ' kn')} · {utc_label(report['reported_at'])}")
                st.caption("Drag to pan, scroll to zoom or select the marker for details.")
            st.text(coords)
    with panel:
        report_panel(report, demo)

    if not demo:
        with st.expander("Report details and source"):
            st.text(f"Source: {report['source']}")
            st.text(f"ETA broadcast: {utc_label(report['eta_reported_at'])}")
            st.text(f"Average speed: {number(report['average_speed_knots'], ' kn', decimals=2)}")
            st.text(f"Speed vs. average: {number(report['speed_vs_average_pct'], '%')}")
            st.caption("A slower speed alone cannot establish a delay. The source request requires authentication.")
            st.code(report["source_url"], language=None)


def main():
    st.set_page_config(page_title="VesselIntel AI | Vessel map", page_icon="⚓", layout="wide")
    st.html(Path(__file__).parent / "src" / "map.css")
    st.html("""
      <header class="vi-header">
        <div><span>VesselIntel</span> <b>AI</b></div>
        <span>Vessel map</span>
      </header>
    """)
    with st.container(border=True, key="controls"):
        source, controls, imagery = st.columns([1.25, 2.7, 0.85], vertical_alignment="bottom")
        satellite = imagery.toggle(
            "Satellite", key="satellite",
            help="Show 2025 Sentinel-2 imagery under the marker. This does not request new AIS data.",
        )
        mode = source.radio("Data source", ["Demo", "Live AIS"], horizontal=True,
                            key="source", on_change=clear_lookup)
        demo = mode == "Demo"
        with controls:
            if demo:
                name = st.selectbox("Simulated vessel", [v["vessel_name"] for v in VESSELS])
            else:
                live_controls()

    report = get_vessel_report(name) if demo else live_result()
    if report:
        show_position(report, demo, satellite)
    st.caption("Choose System, Light or Dark in the ⋮ menu at the top right. "
               "Map tiles require internet access. For local exploration only. Unsuitable for navigation.")


if __name__ == "__main__":
    main()

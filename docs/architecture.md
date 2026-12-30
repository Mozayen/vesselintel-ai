# VesselIntel AI - System Architecture

## Version 0.3.1

The terminal (`app.py`) and local Streamlit page (`map_app.py`) both read
simulated schedules from `src/vessel_tracker.py`. In live mode, `src/lookup.py`
handles identifiers and name matches. `src/vessel_api.py` makes the HTTPS
requests and `src/position.py` validates and normalizes the report.

### Map and session state

- Streamlit starts in demo mode. Search, confirmed candidate selection and
  explicit refresh are the only paths to a live request. Refresh reuses the
  chosen identifier. Changing the view or selecting a point uses session data.
- Search candidates and the latest normalized report stay in the current
  Streamlit session. A new lookup clears the previous report before fetching.
  A failed lookup or a switch to demo cannot leave an unrelated pin on display.
- `src/map_view.py` passes longitude first to PyDeck. It renders a single
  point and a highlight ring, with fixed pixel sizes. Only the coordinates
  are displayed outside Web Mercator's supported latitude range.
- The standard CARTO map follows Streamlit's light or dark theme. Satellite
  mode loads `static/satellite.json` and requests EOX Sentinel-2 tiles for the
  visible area. The 2025 mosaic is independent of the position timestamp.
  Switching backgrounds reuses the same report and selected scale.
- Streamlit serves the `static/` folder to browsers. Keep it limited to public
  assets. No VesselAPI key is included in the map data. The server uses loopback
  by default. Raw responses are never cached or written to disk. Provider text
  is escaped before display.
- The map shows the last broadcast, with freshness measured at retrieval.
  It does not infer a route or an arrival time between reports.

### Provider selection

VesselAPI supports an on-demand position and ETA lookup in one response.
A name search uses a separate endpoint so a user can disambiguate vessels
before requesting a position. VesselFinder and Open Waters were also considered.
See the [API reference](https://vesselapi.com/api-reference) for the endpoint contract.

### Data quality and privacy

- Use a fixed HTTPS host, a Bearer header and a timeout. Do not follow redirects,
  retry automatically, log keys or save response payloads.
- Compare IDs before combining position, vessel particulars and voyage information.
  Reject invalid coordinates, preserve zeros and show unavailable fields explicitly.
- Use the broadcast time for age, the voyage timestamp for the ETA report and
  the local UTC clock for retrieval. Warn separately about stale data, identity
  conflicts, implausible movement and provider-suspected GPS glitches.
- A scheduled time must match the same voyage and port call before computing a
  real schedule variance. A speed comparison cannot substitute for a baseline.

## Planned Architecture

The future system will integrate:

- Additional maritime AIS data providers
- Carrier schedules
- Port authority advisories
- Marine weather data
- Maritime news sources
- Python data ingestion pipelines
- SQL-based delay detection
- AWS cloud infrastructure
- Amazon Bedrock AI agent

## Engineering Decisions

### ADR-001: Start with Simulated Data

Decision:
Use simulated vessel data before integrating live APIs.

Reason:
Validate application logic independently of external
API availability, licensing, and costs.

### ADR-002: Deterministic Delay Calculations

Decision:
Calculate schedule variance using Python and SQL.

Reason:
AI-generated calculations are not sufficiently reliable
for operational schedule measurements.

### ADR-003: Evidence-Based AI Responses

Decision:
Require supporting evidence for delay explanations.

Reason:
The system must distinguish confirmed causes,
supported hypotheses, and unknown causes.

### ADR-004: Modular Architecture

Decision:
Separate application interfaces, business logic,
data ingestion, and automated testing.

Reason:
Improve maintainability, scalability, and testability.

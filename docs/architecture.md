# VesselIntel AI - System Architecture

## Version 0.2.0

```text
app.py
  demo      -> src/vessel_tracker.py -> simulated schedule comparison
  --live    -> src/vessel_api.py     -> optional name search and position lookup
            -> src/position.py       -> normalize and check one position
            -> app.format_position  -> text report with provider and UTC times
```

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
- Streamlit user interface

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

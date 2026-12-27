# VesselIntel AI - System Architecture

## Current Version

Version: 0.1.0

The initial prototype is a local Python command-line
application using simulated vessel data.

## Current Architecture

```
User Input
    |
    v
Application Interface (app.py)
    |
    v
Vessel Tracking Module
    |
    v
Simulated Vessel Dataset
    |
    v
Schedule Delay Calculation
    |
    v
Vessel Tracking Report
```

## Planned Architecture

The future system will integrate:

- Maritime AIS data providers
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

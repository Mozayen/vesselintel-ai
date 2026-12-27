# VesselIntel AI

An open-source, AI-powered maritime intelligence platform for vessel tracking, schedule delay detection, and evidence-backed delay investigation.

## The Problem

Knowing where a vessel is does not necessarily explain why it is delayed.

Maritime professionals often need to investigate multiple disconnected data sources, including vessel tracking systems, carrier schedules, weather reports, port advisories, and maritime news.

VesselIntel AI aims to consolidate these sources into a single intelligent platform.

## Project Objectives

- Track commercial container vessel locations.
- Identify vessels using names, IMO numbers, and MMSI numbers.
- Compare original and revised arrival schedules.
- Calculate vessel delays using deterministic logic.
- Investigate potential causes of delays.
- Provide supporting evidence and source links.
- Distinguish confirmed facts from AI-generated hypotheses.

## Quick Start

Version 0.1.0 requires Python only; no external libraries or API keys are needed.

```bash
python app.py
```

Enter `DEMO VESSEL ALPHA` (three-day delay) or `DEMO VESSEL BETA` (on schedule).

Run the automated tests:

```bash
python -m unittest discover -s tests -v
```

## Planned Technology Stack

- Python
- SQL
- AWS S3
- AWS Lambda
- AWS Glue
- Amazon Athena
- Amazon Bedrock
- Streamlit
- GitHub Actions
- Maritime AIS APIs

## Development Roadmap

- [x] Phase 1: Project initialization
- [ ] Phase 2: Vessel data integration
- [ ] Phase 3: Interactive vessel tracking
- [ ] Phase 4: Historical data pipeline
- [ ] Phase 5: Delay detection engine
- [ ] Phase 6: Port and weather intelligence
- [ ] Phase 7: AI investigation agent
- [ ] Phase 8: Evidence and source validation
- [ ] Phase 9: AWS deployment
- [ ] Phase 10: Public application launch

See [development roadmap](docs/roadmap.md) and [system architecture](docs/architecture.md).

## Project Status

Currently under active development as a Build in Public project.

The initial prototype uses simulated vessel data. Live maritime data integrations will be introduced in subsequent releases.

## Engineering Principles

- Data accuracy before AI generation.
- Transparent and reproducible calculations.
- Evidence-backed conclusions.
- Secure API credential management.
- No proprietary or confidential employer data.

## Disclaimer

VesselIntel AI is an independent educational and open-source project. It is not intended for navigational or maritime safety decisions.

## Author

Alex Mozayen

Maritime Shipping | Data Engineering | Systems Development | Artificial Intelligence

## License

MIT License

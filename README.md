# VesselIntel AI

Look up a ship by IMO, MMSI or name and see **where it last reported, when it reported, and what its crew reported as the ETA**.

Version 0.2.0 runs in a terminal with Python 3.10 or later. It uses the standard library only. You can run the demo and tests offline. Live mode makes on-demand requests to [VesselAPI](https://vesselapi.com/docs/vessels).

## Project goal

A position report can tell a shipper where a ship was last seen. To explain why it is late, the project will match carrier schedules, port advisories and weather reports to the same voyage and port call. A future AI assistant will cite those sources and distinguish supported explanations from unknown causes.

## Try the demo

From the folder containing `app.py`, run:

```sh
python app.py "DEMO VESSEL ALPHA"
python app.py "DEMO VESSEL BETA"
```

Alpha has a simulated three-day delay. Beta is on schedule. Running `python app.py` without arguments prompts for a demo name. Only `--live` sends a request.

## Look up a real vessel

1. Keep your existing `.env` beside `app.py`. For a new setup, copy `.env.example` to `.env` and edit the private copy. Put your [VesselAPI key](https://dashboard.vesselapi.com/) after `VESSEL_API_KEY=` on a single line. Leave out the Bearer prefix. Never paste a credential into the vessel name prompt.
2. Run `git check-ignore .env` before committing. It should print `.env`. Keep credentials and API responses out of Git.
3. Run one of these commands. The first uses one position request. A name search uses a search request and, after selection, a position request.

```sh
python app.py --live 9811000
python app.py --live "EVER GIVEN"
python app.py --live
```

For MMSI, pass a nine-digit number in place of the seven-digit IMO. When a name matches multiple ships or only partially matches, choose from the list by identifier. Press Enter to cancel. Use a more specific name if your vessel is outside the first 20 results.

If you previously ran `python src/ais_client.py`, switch to `python app.py --live`. Your old local script stays separate and is ignored by Git. The new client prefers the project file over any old PowerShell value. When the file has no entry, it reads the `VESSEL_API_KEY` environment variable.

## Read the report

- **Position age** uses the vessel's UTC broadcast time. Reports over 60 minutes old are labeled stale. Missing, invalid and future times are flagged separately. This is a display convention for this project.
- **Identity** is checked against the requested ID. Conflicting position identities stop the lookup. A conflicting voyage record is discarded.
- **Speed** is compared with the provider's average when available. A slow reading cannot establish a cause or predict a delay.
- **ETA** has its own reporting time. A live delay stays unknown until a matching original schedule for the voyage and port call is available.
- **Coverage** depends on terrestrial AIS reception. A 404 may mean that a ship hasn't recently been heard. It may still be operating. Check your private key for 401, your access for 403, and your request quota for 429.

Live mode is for local use. Review the [provider terms](https://vesselapi.com/terms-and-conditions) and obtain permission before displaying provider data publicly. All committed tests use synthetic data. This independent educational project is unsuitable for navigation or maritime safety decisions.

## Tests and development

```sh
python -m unittest discover -s tests -v
```

The test suite runs without keys or network access. See the [architecture](docs/architecture.md) and [roadmap](docs/roadmap.md). The next milestone is an interactive map. Historical schedules, evidence retrieval and AI explanations are planned.

## Current and planned technology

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
- [x] Phase 2: Vessel data integration
- [ ] Phase 3: Interactive vessel tracking
- [ ] Phase 4: Historical data pipeline
- [ ] Phase 5: Delay detection engine
- [ ] Phase 6: Port and weather intelligence
- [ ] Phase 7: AI investigation agent
- [ ] Phase 8: Evidence and source validation
- [ ] Phase 9: AWS deployment
- [ ] Phase 10: Public application launch

See [development roadmap](docs/roadmap.md) and [system architecture](docs/architecture.md).

## Author and license

Alex Mozayen · Maritime Shipping | Data Engineering | Systems Development | Artificial Intelligence

[MIT License](LICENSE) for the code. Third-party data remains subject to its provider's terms.

# VesselIntel AI

Look up a ship by IMO, MMSI or name and see **where it last reported, when it reported, and what its crew reported as the ETA**.

Version 0.3.1 adds light and dark themes and optional satellite imagery to the interactive Streamlit map. The terminal app still works with Python 3.10+ and the standard library. Both interfaces use the same [VesselAPI](https://vesselapi.com/docs/vessels) lookup and position checks.

## Open the map

Use Python 3.11–3.15 and run the following in PowerShell from the project folder. If you already have a working `.venv`, keep it. Otherwise, create one first with `python -m venv .venv`.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run map_app.py
```

On macOS and Linux, use `.venv/bin/python` in place of `.\.venv\Scripts\python.exe`. Use the local URL printed by Streamlit. Press Ctrl+C in the terminal to stop the server.

1. **Demo** opens with Alpha near the Strait of Gibraltar, underway at 14.5 knots. Switch to Beta near New York, anchored at 0.0 knots. These are simulated snapshots and schedules. No vessel API key is needed.
2. **Explore** by choosing a map scale, dragging, zooming or selecting the marker. Recenter returns to the vessel at the selected scale. A teal marker turns orange when position or voyage checks raise a warning.
3. **Live AIS** accepts an IMO, MMSI or name after local key setup below. Try `9811000`. If a name is ambiguous, choose a match by identifier. Refresh position fetches a new report for that identifier. There is no automatic polling.
4. Check the UTC broadcast time, position age at lookup, navigation status, speed and reported ETA. A live delay remains unknown without a matching original schedule.

### Change the map appearance

- Open the **⋮** menu at the top right and choose **System**, **Light** or **Dark**. The standard map follows the app theme.
- Turn on **Satellite** beside the vessel selector to see a 2025 Sentinel-2 mosaic in either theme. Switching backgrounds recenters the map at the selected scale and reuses the current report. No additional key or AIS lookup is needed.
- The marker comes from the demo or the last AIS report. The imagery was captured separately and cannot verify a ship's current location or a delay.

The browser requests tiles for the visible area from CARTO or EOX. Internet access and WebGL are required for the background map. The position and report fields are also available as text. Start the server from this project folder to load its local settings. Keep live data private.

Satellite imagery is licensed for noncommercial use. Retain the credit and license when sharing imagery.

EOxCloudless [https://cloudless.eox.at](https://cloudless.eox.at/) by [EOX IT Services GmbH](https://eox.at/) (Contains modified Copernicus Sentinel data 2025) · [EOX Maps](https://maps.eox.at/) · [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)

## Project goal

A position report can tell a shipper where a ship was last seen. To explain why it is late, the project will match carrier schedules, port advisories and weather reports to the same voyage and port call. A future AI assistant will cite those sources and distinguish supported explanations from unknown causes.

## Try the offline terminal demo

From the folder containing `app.py`, run:

```sh
python app.py "DEMO VESSEL ALPHA"
python app.py "DEMO VESSEL BETA"
```

Alpha has a simulated three-day delay. Beta is on schedule. Running `python app.py` without arguments prompts for a demo name. Only `--live` sends a request from the terminal.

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

Run the tests with the interpreter that installed `requirements.txt`. All 50 tests run offline, including the Streamlit interactions with simulated API responses. Without the optional map dependencies, 17 UI tests are skipped. The next milestone is storing history for future schedule comparisons.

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
- [x] Phase 3: Interactive vessel tracking
- [ ] Phase 4: Historical positions and original carrier schedules
- [ ] Phase 5: Delay measurement, advisories, weather and source validation
- [ ] Phase 6: AI investigation and cited explanations
- [ ] Phase 7: AWS deployment
- [ ] Phase 8: Public application launch

See [development roadmap](docs/roadmap.md) and [system architecture](docs/architecture.md).

## Author and license

Alex Mozayen · Maritime Shipping | Data Engineering | Systems Development | Artificial Intelligence

[MIT License](LICENSE) for the code. Third-party data remains subject to its provider's terms.

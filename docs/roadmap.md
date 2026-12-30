# VesselIntel AI - Development Roadmap

## Phase 1: Project Initialization
Status: Complete

- [x] Create public GitHub repository
- [x] Configure local development environment
- [x] Establish project structure
- [x] Create project documentation
- [x] Implement simulated vessel tracking
- [x] Implement schedule delay calculation
- [x] Implement automated unit tests

## Phase 2: Live Vessel Data Integration
Status: Implemented in v0.2.0

- [x] Evaluate maritime AIS data providers
- [x] Select initial data provider
- [x] Implement API authentication
- [x] Retrieve vessel positions
- [x] Normalize API responses
- [x] Implement error handling
- [x] Validate data freshness
- [x] Support IMO, MMSI and interactive name search in the CLI
- [x] Preserve the offline demo and add mocked HTTP tests

To check live access on a configured machine, run `python app.py --live 9811000`.
Check that the returned IMO matches the request, inspect the broadcast time
and confirm that the application does not claim a measured delay.
Try `python app.py --live "EVER GIVEN"` to exercise name search.

## Phase 3: Interactive Vessel Tracking
Status: Implemented in v0.3.0 and extended in v0.3.1

- [x] Build Streamlit interface
- [x] Connect the vessel search to the map interface
- [x] Display interactive vessel map
- [x] Display speed and navigation status
- [x] Display last reported position timestamp
- [x] Support System, Light and Dark themes
- [x] Add optional satellite imagery with the imagery year and source attribution

### Local acceptance check

1. Start the map with `python -m streamlit run map_app.py` in the project environment.
2. Switch from Alpha to Beta. Verify the marker moves from the Strait of Gibraltar
   to New York and a speed of zero remains visible.
3. Select the marker, change the scale and recenter. No VesselAPI request is needed.
4. Choose **Dark** in the top-right menu. Toggle **Satellite** on and off.
   Check that the marker coordinates and selected scale stay the same and
   the imagery credit appears in satellite mode. Repeat in **Light**.
5. With a private key configured locally, select **Live AIS** and search for IMO
   `9811000`. Check the identifier, UTC time and any warnings before relying on the
   position. Live schedule variance should remain unknown.

## Phase 4: Data Engineering

- [ ] Implement historical vessel storage
- [ ] Save the original carrier schedule and each revision with the vessel,
  voyage, port call, source link and capture time
- [ ] Design SQL data models
- [ ] Implement automated ingestion
- [ ] Implement data quality checks

## Phase 5: Delay Intelligence

- [ ] Compare the original scheduled arrival with the latest ETA for projected
  delay and with a confirmed arrival for actual delay at the same port call
- [ ] Investigate port congestion
- [ ] Integrate marine weather data
- [ ] Collect carrier advisories, port authority notices and maritime news
  with source links, publication dates and effective times
- [ ] Match evidence to the voyage, location and time before assigning a cause
- [ ] Classify causes as confirmed, possible or unknown

A port closure notice can establish when the port closed. To confirm that it
delayed a specific ship, look for a direct link such as a carrier notice naming
the affected voyage. A delay can be measured even when its cause is unknown.

## Phase 6: Generative AI Agent

- [ ] Integrate Amazon Bedrock
- [ ] Implement agent tool calling
- [ ] Implement evidence retrieval
- [ ] Explain projected or actual delay separately from its cause, cite the
  supporting sources and flag missing or conflicting evidence
- [ ] Evaluate AI response accuracy

## Phase 7: AWS Deployment

- [ ] Configure AWS infrastructure
- [ ] Implement S3 storage
- [ ] Implement Lambda ingestion
- [ ] Implement Athena queries
- [ ] Configure monitoring
- [ ] Implement cost controls

## Phase 8: Public Launch

- [ ] Complete integration testing
- [ ] Implement CI/CD
- [ ] Deploy public application
- [ ] Publish technical case study

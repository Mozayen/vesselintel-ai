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
Status: Implemented in v0.3.0

- [x] Build Streamlit interface
- [x] Connect the vessel search to the map interface
- [x] Display interactive vessel map
- [x] Display speed and navigation status
- [x] Display last reported position timestamp

### Local acceptance check

1. Start the map with `python -m streamlit run map_app.py` in the project environment.
2. Switch from Alpha to Beta. Verify the marker moves from the Strait of Gibraltar
   to New York and a speed of zero remains visible.
3. Select the marker, change the scale and recenter. No VesselAPI request is needed.
4. With a private key configured locally, select **Live AIS** and search for IMO
   `9811000`. Check the identifier, UTC time and any warnings before relying on the
   position. Live schedule variance should remain unknown.

## Phase 4: Data Engineering

- [ ] Implement historical vessel storage
- [ ] Capture schedule snapshots
- [ ] Design SQL data models
- [ ] Implement automated ingestion
- [ ] Implement data quality checks

## Phase 5: Delay Intelligence

- [ ] Compare original and revised ETAs
- [ ] Investigate port congestion
- [ ] Integrate marine weather data
- [ ] Retrieve maritime news and advisories
- [ ] Classify evidence confidence

## Phase 6: Generative AI Agent

- [ ] Integrate Amazon Bedrock
- [ ] Implement agent tool calling
- [ ] Implement evidence retrieval
- [ ] Generate cited delay explanations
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

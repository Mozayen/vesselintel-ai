"""Exercise the map as a user would, without a browser, credentials or API calls."""

import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from src import lookup, vessel_api

HAS_UI = all(importlib.util.find_spec(name) for name in ("streamlit", "pydeck"))
if HAS_UI:
    import tomllib
    from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
IMO, MMSI = "9000003", "999123456"


def response():
    return {
        "vesselPosition": {
            "imo": int(IMO), "mmsi": int(MMSI), "vessel_name": "EXAMPLE",
            "latitude": 0, "longitude": -3.5, "sog": 0, "cog": 0, "nav_status": 1,
            "timestamp": "2022-06-12T15:12:00Z",
        },
        "vessel": {"speed_calculated_avg": 15},
        "vesselEta": {"destination": "EXAMPLE PORT", "eta": "2022-06-15T18:00:00Z"},
    }


class LookupTests(unittest.TestCase):
    @patch.object(vessel_api, "search_vessels")
    def test_invalid_queries_stay_local(self, names):
        for query in ("", " ", "1234", "0000000", "Bearer test", "f" * 64, "VESSEL_API_KEY=test"):
            with self.subTest(query=query), self.assertRaises(ValueError):
                lookup.search(query)
        names.assert_not_called()

    @patch.object(vessel_api, "search_vessels")
    def test_partial_and_paginated_search_require_a_choice(self, names):
        names.return_value = ([("EXAMPLE", "imo", IMO)], False)
        self.assertTrue(lookup.search("exam").needs_choice)
        self.assertFalse(lookup.search(" example ").needs_choice)
        names.return_value = ([("EXAMPLE", "imo", IMO)], True)
        self.assertTrue(lookup.search("EXAMPLE").needs_choice)


@unittest.skipUnless(HAS_UI, "Install requirements.txt to include Streamlit map tests")
class MapTests(unittest.TestCase):
    def setUp(self):
        self.https = self.enter_patch("HTTPSConnection")
        self.fetch = self.enter_patch("get_vessel_position")
        self.fetch.return_value = response()
        self.names = self.enter_patch("search_vessels")
        self.app = AppTest.from_file(str(ROOT / "map_app.py"), default_timeout=15).run()
        self.assertFalse(self.app.exception)

    def enter_patch(self, name):
        patcher = patch.object(vessel_api, name)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def tearDown(self):
        self.https.assert_not_called()
        self.assertFalse(self.app.exception)

    @property
    def maps(self):
        return self.app.get("deck_gl_json_chart")

    @property
    def spec(self):
        self.assertEqual(len(self.maps), 1)
        return json.loads(self.maps[0].proto.json)

    @property
    def html(self):
        return "".join(
            element.proto.body for element in self.app.get("html")
            if 'aria-label="Vessel report"' in element.proto.body
        )

    def click(self, label):
        next(button for button in self.app.button if button.label == label).click().run()

    def submit(self, query):
        if self.app.radio[0].value != "Live AIS":
            self.app.radio[0].set_value("Live AIS").run()
        self.app.text_input[0].input(query)
        self.click("Search")

    def test_demo_alpha_and_beta_need_no_api(self):
        self.assertFalse(self.app.warning)
        self.assertIn("3 days late", self.html)
        self.assertIn("14.5 kn", self.html)
        self.assertIn("SIMULATED", self.html)
        self.assertEqual(self.spec["layers"][1]["data"][0]["point"], [-5.75, 35.85])
        self.app.selectbox[0].select("DEMO VESSEL BETA").run()
        self.assertIn("On schedule", self.html)
        self.assertIn("At anchor", self.html)
        self.assertIn("0.0 kn", self.html)
        self.assertEqual(self.spec["layers"][1]["data"][0]["point"], [-74.05, 40.65])
        self.names.assert_not_called()
        self.fetch.assert_not_called()

    def test_switching_to_live_does_not_submit(self):
        self.app.radio[0].set_value("Live AIS").run()
        self.assertFalse(self.maps)
        self.fetch.assert_not_called()
        self.names.assert_not_called()

    def test_standard_map_follows_the_viewer_theme(self):
        config = tomllib.loads((ROOT / ".streamlit/config.toml").read_text(encoding="utf-8"))
        theme = config["theme"]
        self.assertNotIn("base", theme)
        self.assertNotEqual(theme["light"]["backgroundColor"], theme["dark"]["backgroundColor"])
        self.assertIsNone(self.spec.get("mapStyle"))
        self.assertFalse(self.app.toggle(key="satellite").value)

    def test_satellite_style_and_attribution(self):
        self.app.toggle(key="satellite").set_value(True).run()
        self.assertEqual(self.spec["mapStyle"], "/app/static/satellite.json")
        self.assertEqual(self.spec["mapProvider"], "maplibre")
        config = tomllib.loads((ROOT / ".streamlit/config.toml").read_text(encoding="utf-8"))
        self.assertTrue(config["server"]["enableStaticServing"])
        style = json.loads((ROOT / "static/satellite.json").read_text(encoding="utf-8"))
        source = style["sources"][style["layers"][-1]["source"]]
        self.assertEqual(source["type"], "raster")
        self.assertEqual(source["tileSize"], 256)
        self.assertIn("/{z}/{y}/{x}.jpg", source["tiles"][0])
        self.assertIn("Copernicus Sentinel data 2025", source["attribution"])
        captions = " ".join(c.value for c in self.app.caption)
        self.assertIn("2025 satellite mosaic", captions)
        self.assertIn("simulated", captions)
        self.assertIn("CC BY-NC-SA", captions)
        self.fetch.assert_not_called()
        self.names.assert_not_called()

    def test_satellite_switch_reuses_live_snapshot_and_scale(self):
        self.submit(MMSI)
        self.app.selectbox[0].select("Port").run()
        original = self.spec
        panel = self.html
        self.app.toggle(key="satellite").set_value(True).run()
        self.assertEqual(self.spec["initialViewState"], original["initialViewState"])
        self.assertEqual(self.spec["layers"][1]["data"], original["layers"][1]["data"])
        self.assertEqual(self.html, panel)
        self.assertTrue(any("last AIS report" in c.value for c in self.app.caption))
        self.assertTrue(self.app.warning)
        self.app.toggle(key="satellite").set_value(False).run()
        self.assertEqual(self.spec, original)
        self.assertFalse(any("2025 satellite mosaic" in c.value for c in self.app.caption))
        self.fetch.assert_called_once_with(MMSI, "mmsi")
        self.names.assert_not_called()

    def test_satellite_choice_survives_vessel_and_source_changes(self):
        self.app.toggle(key="satellite").set_value(True).run()
        self.app.selectbox[0].select("DEMO VESSEL BETA").run()
        self.assertEqual(self.spec["layers"][1]["data"][0]["point"], [-74.05, 40.65])
        self.assertEqual(self.spec["mapStyle"], "/app/static/satellite.json")
        self.app.radio[0].set_value("Live AIS").run()
        self.assertFalse(self.maps)
        self.submit(IMO)
        self.assertEqual(self.spec["mapStyle"], "/app/static/satellite.json")
        self.assertEqual(self.spec["layers"][1]["data"][0]["point"], [-3.5, 0])
        self.fetch.assert_called_once_with(IMO, "imo")

    def test_id_lookup_lon_lat_and_utc(self):
        self.submit(IMO)
        self.fetch.assert_called_once_with(IMO, "imo")
        self.names.assert_not_called()
        self.assertIn("12 Jun 2022 · 15:12:00 UTC", self.html)
        self.assertIn("15 Jun 2022 · 18:00:00 UTC", self.html)
        self.assertIn("0.0 kn", self.html)
        self.assertIn("0.0°", self.html)
        self.assertIn("Unknown", self.html)
        view = self.spec["initialViewState"]
        self.assertEqual((view["longitude"], view["latitude"]), (-3.5, 0))
        for layer in self.spec["layers"]:
            self.assertEqual(layer["data"][0]["point"], [-3.5, 0])
            self.assertEqual(layer["radiusUnits"], "pixels")
            self.assertTrue(layer["pickable"])
        self.assertIn("60 minutes", self.app.warning[0].value)

    def test_ambiguous_search_waits_for_selection(self):
        self.names.return_value = ([("ONE", "imo", IMO), ("TWO", "mmsi", MMSI)], True)
        self.submit("TEST")
        self.assertFalse(self.maps)
        self.assertIn("first page", self.app.info[0].value)
        self.click("Show position")
        self.fetch.assert_not_called()
        self.app.selectbox[0].select_index(1)
        self.click("Show position")
        self.names.assert_called_once_with("TEST")
        self.fetch.assert_called_once_with(MMSI, "mmsi")
        self.assertIn("EXAMPLE PORT", self.html)
        self.assertEqual(len(self.maps), 1)

    def test_map_controls_and_reruns_never_spend_an_api_call(self):
        self.submit(MMSI)
        self.app.selectbox[0].select("Port").run()
        self.assertEqual(self.spec["initialViewState"]["zoom"], 11)
        old_id = self.maps[0].proto.id
        self.click("Recenter")
        self.assertNotEqual(old_id, self.maps[0].proto.id)
        self.app.run()
        self.fetch.assert_called_once_with(MMSI, "mmsi")

    def test_explicit_refresh_reuses_identifier_and_replaces_map(self):
        self.names.return_value = ([("EXAMPLE", "imo", IMO)], False)
        self.submit("example")
        self.fetch.return_value["vesselPosition"]["longitude"] = 1.25
        self.click("Refresh position")
        self.names.assert_called_once()
        self.assertEqual(self.fetch.call_count, 2)
        self.assertEqual(self.spec["initialViewState"]["longitude"], 1.25)

    def test_failed_refresh_removes_previous_position(self):
        self.submit(IMO)
        self.fetch.side_effect = vessel_api.VesselAPIError("Request limit reached.")
        self.click("Refresh position")
        self.assertFalse(self.maps)
        self.assertIn("limit", self.app.error[0].value)
        self.assertNotIn("EXAMPLE PORT", self.html)

    def test_new_invalid_search_clears_last_success(self):
        self.submit(IMO)
        self.submit("1234")
        self.assertFalse(self.maps)
        self.assertTrue(self.app.error)
        self.fetch.assert_called_once()

    def test_return_to_demo_clears_live_result(self):
        self.submit(IMO)
        self.app.radio[0].set_value("Demo").run()
        self.assertIn("SIMULATED", self.html)
        self.app.radio[0].set_value("Live AIS").run()
        self.assertFalse(self.maps)
        self.fetch.assert_called_once()

    def test_untrusted_text_is_escaped(self):
        self.fetch.return_value["vesselPosition"]["vessel_name"] = "<b>Ship</b>"
        self.fetch.return_value["vesselEta"]["destination"] = "<img src='bad'>"
        self.submit(IMO)
        self.assertIn("&lt;b&gt;Ship", self.html)
        self.assertNotIn("<img", self.html)
        self.assertNotIn("<b>Ship", self.maps[0].proto.json)

    def test_polar_coordinate_is_shown_without_a_misplaced_pin(self):
        self.fetch.return_value["vesselPosition"]["latitude"] = 89.0
        self.submit(IMO)
        self.assertFalse(self.maps)
        self.assertTrue(any("89.00000° N" in e.value for e in self.app.text))

    def test_missing_optional_values_remain_unknown(self):
        for key in ("sog", "timestamp", "nav_status", "cog"):
            del self.fetch.return_value["vesselPosition"][key]
        self.submit(IMO)
        self.assertIn("Unavailable", self.html)
        self.assertIn("timestamp", self.app.warning[0].value)
        self.assertIn("Unknown", self.html)
        self.assertNotIn("0.0 kn", self.html)

    def test_identity_conflict_prevents_pin(self):
        self.fetch.return_value["positionCheck"] = {"identity_match": False}
        self.submit(IMO)
        self.assertIn("mismatch", self.app.error[0].value)
        self.assertFalse(self.maps)


if __name__ == "__main__":
    unittest.main()

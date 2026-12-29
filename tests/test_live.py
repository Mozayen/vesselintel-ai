"""Offline integration tests. The test suite never needs a real API key."""

from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from io import StringIO
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import app
from src import vessel_api as api
from src.position import normalize_position


NOW = datetime(2026, 6, 1, 10, 0, tzinfo=timezone.utc)
IMO = "9000003"
MMSI = "999123456"


def sample():
    """Synthetic fixture with a zero reading and a separate voyage timestamp."""
    return {
        "vesselPosition": {
            "vessel_name": "EXAMPLE ALPHA", "imo": int(IMO), "mmsi": int(MMSI),
            "latitude": 0, "longitude": -3.5, "sog": 0, "nav_status": 0,
            "timestamp": "2026-06-01T09:30:00Z",
            "processed_timestamp": "2026-06-01T09:59:30Z",
        },
        "vessel": {"imo": int(IMO), "speed_calculated_avg": 12.5},
        "vesselEta": {
            "destination_port": "EXAMPLE", "eta": "2026-06-02T12:00:00+02:00",
            "timestamp": "2026-05-31T03:00:00Z",
        },
        "positionCheck": {"identity_match": True},
    }


class PositionTests(unittest.TestCase):
    def setUp(self):
        self.data = sample()
        self.position = self.data["vesselPosition"]

    def report(self):
        return normalize_position(self.data, IMO, "imo", now=NOW)

    def test_broadcast_timestamp_and_distinct_eta(self):
        result = self.report()
        self.assertEqual(result["imo"], IMO)
        self.assertEqual(result["mmsi"], MMSI)
        self.assertEqual(result["age_seconds"], 1800)
        self.assertEqual(result["reported_eta"], "2026-06-02T10:00:00Z")
        self.assertEqual(result["eta_reported_at"], "2026-05-31T03:00:00Z")
        self.assertEqual(result["destination"], "EXAMPLE")
        self.assertIsNone(result["delay_days"])
        self.assertIsNone(result["delay_reason"])

    def test_zero_is_a_reading(self):
        text = app.format_position(self.report())
        for value in ("0.0 kn", "Under way using engine", "0.00000, -3.50000", "Unknown"):
            self.assertIn(value, text)

    def test_speed_comparison_does_not_infer_a_delay(self):
        self.position["sog"] = 2.5
        self.assertEqual(self.report()["speed_vs_average_pct"], -80)
        self.assertIsNone(self.report()["delay_days"])
        self.data["vessel"]["speed_calculated_avg"] = 0
        self.assertIsNone(self.report()["speed_vs_average_pct"])

    def test_freshness_boundaries(self):
        for seconds, expected in [(0, "recent"), (3600, "recent"), (3601, "stale"), (-1, "future")]:
            with self.subTest(seconds=seconds):
                self.position["timestamp"] = (NOW - timedelta(seconds=seconds)).isoformat()
                result = self.report()
                self.assertEqual(result["freshness"], expected)
                self.assertEqual(bool(result["warnings"]), expected != "recent")

    def test_missing_naive_or_bad_time_is_unknown(self):
        for stamp in (None, "", "yesterday", "2026-06-01T09:00:00", 1234):
            self.position["timestamp"] = stamp
            self.assertEqual(self.report()["freshness"], "unknown")
            self.assertIsNone(self.report()["age_seconds"])

    def test_invalid_coordinates(self):
        for name, value in [("latitude", 91), ("longitude", -181), ("latitude", True),
                            ("longitude", None), ("latitude", float("nan")), ("latitude", "0")]:
            with self.subTest(name=name, value=value):
                self.data = sample()
                self.data["vesselPosition"][name] = value
                with self.assertRaisesRegex(ValueError, "coordinates"):
                    self.report()

    def test_missing_optional_fields(self):
        self.data = {"vesselPosition": self.position}
        self.position.pop("sog")
        result = self.report()
        self.assertIsNone(result["reported_eta"])
        self.assertIsNone(result["speed_knots"])
        self.assertIn("Unavailable", app.format_position(result))

    def test_missing_position(self):
        self.data = {"vesselPosition": None}
        with self.assertRaisesRegex(ValueError, "No position"):
            self.report()

    def test_mismatched_position_id(self):
        self.position["imo"] = "9000015"
        with self.assertRaisesRegex(ValueError, "conflict"):
            self.report()
        del self.data["vessel"]
        with self.assertRaisesRegex(ValueError, "match"):
            self.report()

    def test_provider_identity_mismatch(self):
        self.data["positionCheck"]["identity_match"] = False
        with self.assertRaisesRegex(ValueError, "mismatch"):
            self.report()

    def test_wrong_voyage_is_omitted(self):
        self.data["vesselEta"]["mmsi"] = "999999999"
        result = self.report()
        self.assertIsNone(result["reported_eta"])
        self.assertIsNone(result["destination"])
        self.assertTrue(result["warnings"])

    def test_glitch_and_speed_warnings(self):
        self.position["suspected_glitch"] = True
        self.data["positionCheck"]["exceeds_typical_speed"] = True
        self.assertEqual(len(self.report()["warnings"]), 2)
        self.assertIsNone(self.report()["delay_days"])


class ClientTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.config = Path(temp.name) / ".env"
        env = patch.dict(os.environ, {"VESSEL_API_KEY": "dummy-test-key"})
        config = patch.object(api, "ENV_FILE", self.config)
        https = patch.object(api, "HTTPSConnection")
        for item in (env, config, https):
            self.addCleanup(item.stop)
        env.start()
        config.start()
        self.https = https.start()
        self.connection = self.https.return_value
        self.reply = self.connection.getresponse.return_value
        self.reply.status = 200
        self.reply.read.return_value = json.dumps(sample()).encode()

    def cli(self, *args, answer=""):
        out = StringIO()
        with redirect_stdout(out), redirect_stderr(out), patch("builtins.input", return_value=answer):
            code = app.main(list(args))
        self.assertNotIn("dummy-test-key", out.getvalue())
        return code, out.getvalue()

    def test_file_wins_over_old_environment(self):
        self.config.write_text('\ufeff# local\nVESSEL_API_KEY = "test-file-key"\n', encoding="utf-8")
        self.assertEqual(api.load_api_key(), "test-file-key")

    def test_missing_or_malformed_key_stops_before_network(self):
        os.environ.pop("VESSEL_API_KEY")
        for value in (None, "", "Bearer dummy-test-key"):
            if value is not None:
                self.config.write_text("VESSEL_API_KEY=" + value)
            self.assertEqual(self.cli("--live", IMO)[0], 1)
        self.https.assert_not_called()

    def test_id_validation_before_network(self):
        for value, kind in [("1234", "imo"), ("0000000", "imo"), ("abcdefg", "imo"),
                            (IMO, "invalid"), (MMSI, "imo"), ("123456?", "imo")]:
            with self.assertRaises(ValueError):
                api.get_vessel_position(value, kind)
        self.assertEqual(self.cli("--live", "12345")[0], 1)
        self.https.assert_not_called()

    def test_live_imo_and_mmsi(self):
        for value, kind in [(IMO, "imo"), (MMSI, "mmsi")]:
            code, text = self.cli("--live", value)
            self.assertEqual(code, 0, text)
            self.assertIn("EXAMPLE ALPHA", text)
            self.assertNotIn("SIMULATED", text)
            self.https.assert_called_with("api.vesselapi.com", timeout=20)
            request = self.connection.request.call_args
            self.assertEqual(request.args, ("GET", f"/v1/vessel/{value}/position?filter.idType={kind}"))
            self.assertEqual(request.kwargs["headers"]["Authorization"], "Bearer dummy-test-key")
        self.assertEqual(self.connection.close.call_count, 2)

    def test_name_search_encodes_text_and_handles_multiple_matches(self):
        matches = {"vessels": [{"name": "A & B ONE", "imo": 9000015},
                               {"name": "A & B TWO", "mmsi": MMSI}]}
        self.reply.read.side_effect = [json.dumps(matches).encode(), json.dumps(sample()).encode()]
        code, text = self.cli("--live", "A & B", answer="2")
        self.assertEqual(code, 0, text)
        first, second = self.connection.request.call_args_list
        parsed = urlsplit(first.args[1])
        self.assertEqual(parsed.path, "/v1/search/vessels")
        self.assertEqual(parse_qs(parsed.query)["filter.name"], ["A & B"])
        self.assertIn(f"/{MMSI}/position?filter.idType=mmsi", second.args[1])

    def test_unique_exact_name_no_extra_prompt(self):
        matches = {"vessels": [{"name": "EXAMPLE ALPHA", "imo": IMO}]}
        self.reply.read.side_effect = [json.dumps(matches).encode(), json.dumps(sample()).encode()]
        code, text = self.cli("--live", "example alpha")
        self.assertEqual(code, 0, text)
        self.assertIn("LAST REPORTED POSITION", text)

    def test_partial_search_cancel(self):
        self.reply.read.return_value = json.dumps({"vessels": [{"name": "TEST ONE", "imo": IMO}]}).encode()
        self.assertIn("cancelled", self.cli("--live", "TEST")[1])
        self.connection.request.assert_called_once()

    def test_no_matches(self):
        self.reply.read.return_value = b'{"vessels":[]}'
        self.assertIn("No matching", self.cli("--live", "missing")[1])

    def test_http_failures_do_not_echo_response_or_redirect(self):
        self.reply.read.return_value = b"dummy-test-key"
        for status in (301, 400, 401, 403, 404, 429, 503):
            self.reply.status = status
            code, text = self.cli("--live", IMO)
            self.assertEqual(code, 1)
            self.assertIn(f"HTTP {status}", text)
        self.reply.read.assert_not_called()
        self.assertEqual(self.connection.request.call_count, 7)

    def test_network_failures(self):
        for exc in [TimeoutError(), OSError("dummy-test-key")]:
            self.connection.request.side_effect = exc
            self.assertEqual(self.cli("--live", IMO)[0], 1)
        self.assertEqual(self.connection.close.call_count, 2)

    def test_bad_body(self):
        for body in [b"bad json", b"[]", b"{}", b'{"error":"dummy-test-key"}', b"x" * (api.MAX_BYTES+1)]:
            self.reply.read.return_value = body
            self.assertEqual(self.cli("--live", IMO)[0], 1)

    def test_demo_never_uses_api(self):
        for name in ("demo vessel alpha", "DEMO VESSEL BETA", "UNKNOWN VESSEL"):
            self.assertIn("SIMULATED", self.cli(name)[1])
        self.https.assert_not_called()

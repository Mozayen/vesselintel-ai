import unittest

from src.vessel_tracker import (
    find_vessel,
    calculate_delay,
    get_vessel_report
)


class TestVesselTracker(unittest.TestCase):

    def test_find_vessel(self):
        vessel = find_vessel("DEMO VESSEL ALPHA")
        self.assertIsNotNone(vessel)

    def test_delayed_vessel(self):
        delay = calculate_delay("2027-01-05", "2027-01-08")
        self.assertEqual(delay, 3)

    def test_on_time_vessel(self):
        delay = calculate_delay("2027-01-04", "2027-01-04")
        self.assertEqual(delay, 0)

    def test_early_vessel(self):
        delay = calculate_delay("2027-01-05", "2027-01-03")
        self.assertEqual(delay, -2)

    def test_unknown_vessel(self):
        self.assertIsNone(find_vessel("UNKNOWN VESSEL"))

    def test_case_insensitive_search(self):
        self.assertIsNotNone(find_vessel("demo vessel alpha"))

    def test_vessel_report(self):
        report = get_vessel_report("DEMO VESSEL ALPHA")
        self.assertEqual(report["delay_days"], 3)
        self.assertEqual(report["schedule_status"], "Delayed")
        self.assertFalse(report["is_live"])


if __name__ == "__main__":
    unittest.main()

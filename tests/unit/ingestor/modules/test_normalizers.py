"""Tests for typed normalizer modules."""

import unittest

from src.ingestor.modules.normalizers.selector import NormalizerSelector
from src.ingestor.modules.normalizers.time.main import normalize_time, time_to_minutes


class TestNormalizerSelector(unittest.TestCase):
    def test_known_types_resolve(self) -> None:
        for type_name in ["text", "category", "mall", "time", "floor"]:
            self.assertIsNotNone(NormalizerSelector.create(type_name))

    def test_unknown_type_fails(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unknown provider"):
            NormalizerSelector.create("nope")


class TestMallNormalizer(unittest.TestCase):
    def setUp(self) -> None:
        self.normalizer = NormalizerSelector.create("mall")
        self.corrections = {
            "Icon Siam": "ICONSIAM",
            "icon-siam": "ICONSIAM",
            "Siam-Center": "Siam Center",
        }

    def test_applies_correction(self) -> None:
        value, trace = self.normalizer.normalize("icon-siam", self.corrections)
        self.assertEqual(value, "ICONSIAM")
        self.assertEqual(trace["status"], "corrected")

    def test_already_canonical_passthrough(self) -> None:
        value, trace = self.normalizer.normalize("ICONSIAM", self.corrections)
        self.assertEqual(value, "ICONSIAM")
        self.assertEqual(trace["status"], "fallback")

    def test_unknown_value_cleaned_raw_fallback(self) -> None:
        value, trace = self.normalizer.normalize("  Unknown   Mall  ", {})
        self.assertEqual(value, "Unknown Mall")
        self.assertEqual(trace["status"], "fallback")


class TestTimeNormalizer(unittest.TestCase):
    def test_time_variants(self) -> None:
        cases = {
            "10:00 AM": "10:00", "10am": "10:00", "10.00": "10:00",
            "08:00": "08:00", "9.30": "09:30", "0900": "09:00",
            "10:00 PM": "22:00", "10pm": "22:00", "22:00": "22:00",
            "2200": "22:00", "22.00": "22:00", "21.30": "21:30",
            "8:00 PM": "20:00", "2:00 AM": "02:00", "bad": None,
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(normalize_time(raw), expected)

    def test_time_to_minutes(self) -> None:
        self.assertEqual(time_to_minutes("22:00"), 1320)
        self.assertEqual(time_to_minutes("02:00"), 120)
        self.assertEqual(time_to_minutes("21:30"), 1290)
        self.assertIsNone(time_to_minutes("bad"))

    def test_unparseable_returns_trace(self) -> None:
        normalizer = NormalizerSelector.create("time")
        value, trace = normalizer.normalize("bad")
        self.assertIsNone(value)
        self.assertEqual(trace["status"], "unparseable")


class TestFloorNormalizer(unittest.TestCase):
    def test_labels_preserved(self) -> None:
        normalizer = NormalizerSelector.create("floor")
        for raw in ["1", "2", "3", "G", "M"]:
            value, _ = normalizer.normalize(raw)
            self.assertEqual(value, raw)


if __name__ == "__main__":
    unittest.main()

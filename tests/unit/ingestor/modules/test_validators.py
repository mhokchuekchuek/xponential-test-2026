"""Tests for typed validator modules (non-destructive behavior)."""

import unittest

from src.ingestor.modules.validators.selector import ValidatorSelector


class FakeReference:
    """In-process mall reference returning canonical payload values."""

    def __init__(self, values):
        self._values = set(values)

    def list_payload_values(self, field_name, limit=1000):
        return set(self._values)


class TestValidatorSelector(unittest.TestCase):
    def test_known_types_resolve(self) -> None:
        for type_name in ["text", "category", "mall", "time", "floor"]:
            self.assertIsNotNone(ValidatorSelector.create(type_name))

    def test_unknown_type_fails(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unknown provider"):
            ValidatorSelector.create("nope")


class TestTextValidator(unittest.TestCase):
    def test_required_blank_reported(self) -> None:
        validator = ValidatorSelector.create("text")
        result = validator.check("shop_name", ["Nike", "", None], required=True)
        codes = [issue["code"] for issue in result["issues"]]
        self.assertEqual(codes, ["required_blank", "required_blank"])
        self.assertEqual([i["index"] for i in result["issues"]], [1, 2])

    def test_optional_blank_not_reported(self) -> None:
        validator = ValidatorSelector.create("text")
        result = validator.check("description", ["", None], required=False)
        self.assertEqual(result["issues"], [])


class TestMallValidator(unittest.TestCase):
    def test_reference_match_yields_canonical_corrections(self) -> None:
        validator = ValidatorSelector.create("mall")
        modules = {"mall_reference": FakeReference(["ICONSIAM", "Siam Center", "Siam Paragon"])}
        values = ["Icon Siam", "icon-siam", "ICONSIAM", "Siam-Center", "SiamParagon"]
        result = validator.check("mall_name", values, required=True, modules=modules)
        corrections = result["corrections"]
        self.assertEqual(corrections["Icon Siam"], "ICONSIAM")
        self.assertEqual(corrections["icon-siam"], "ICONSIAM")
        self.assertEqual(corrections["Siam-Center"], "Siam Center")
        self.assertEqual(corrections["SiamParagon"], "Siam Paragon")
        self.assertNotIn("ICONSIAM", corrections)
        # All matched a reference -> no unknown warnings.
        self.assertEqual(result["warnings"], [])

    def test_batch_fallback_when_reference_empty(self) -> None:
        validator = ValidatorSelector.create("mall")
        # No reference module: first-seen raw value per group becomes canonical.
        values = ["Icon Siam", "icon-siam", "ICONSIAM"]
        result = validator.check("mall_name", values, required=True, modules={})
        self.assertEqual(result["corrections"]["icon-siam"], "Icon Siam")
        self.assertEqual(result["corrections"]["ICONSIAM"], "Icon Siam")
        # Unknown group reported once as a warning, not a row drop.
        self.assertEqual(len(result["warnings"]), 1)
        self.assertEqual(result["warnings"][0]["code"], "unknown_mall")

    def test_blank_required_mall_reported_not_dropped(self) -> None:
        validator = ValidatorSelector.create("mall")
        result = validator.check("mall_name", ["", "ICONSIAM"], required=True, modules={})
        self.assertEqual(len(result["issues"]), 1)
        self.assertEqual(result["issues"][0]["index"], 0)


class TestTimeValidator(unittest.TestCase):
    def test_unparseable_time_warns(self) -> None:
        validator = ValidatorSelector.create("time")
        result = validator.check("open_time", ["10:00 AM", "bad"], required=False)
        self.assertEqual(result["issues"], [])
        self.assertEqual(len(result["warnings"]), 1)
        self.assertEqual(result["warnings"][0]["code"], "unparseable_time")


class TestFloorValidator(unittest.TestCase):
    def test_floor_required_blank_reported(self) -> None:
        validator = ValidatorSelector.create("floor")
        result = validator.check("floor", ["G", ""], required=True)
        self.assertEqual(len(result["issues"]), 1)


if __name__ == "__main__":
    unittest.main()

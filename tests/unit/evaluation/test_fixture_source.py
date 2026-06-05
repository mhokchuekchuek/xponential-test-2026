"""Evaluation fixture drift checks."""

from pathlib import Path

from evaluation.fixtures import (
    expected_shop_fixtures_from_csv,
    validate_fixture_shops_against_source,
)
from evaluation.loader import load_dataset


ROOT = Path(__file__).resolve().parents[3]


def test_evaluation_fixture_shops_match_normalized_source_csv() -> None:
    dataset = load_dataset(ROOT / "configs" / "evaluation" / "mall_chatbot")

    shops = validate_fixture_shops_against_source(
        dataset.fixtures,
        source_csv_path=ROOT / "data" / "shops.csv",
    )

    expected = expected_shop_fixtures_from_csv(ROOT / "data" / "shops.csv")
    assert _by_shop_name(shops) == _by_shop_name(expected)


def test_fixture_drift_check_rejects_biased_text_shape() -> None:
    fixtures = {
        "shops": expected_shop_fixtures_from_csv(ROOT / "data" / "shops.csv")
    }
    fixtures["shops"][0]["text"] = fixtures["shops"][0]["text"].replace(
        "ICONSIAM | 1",
        "ICONSIAM | floor 1",
    )

    try:
        validate_fixture_shops_against_source(
            fixtures,
            source_csv_path=ROOT / "data" / "shops.csv",
        )
    except ValueError as exc:
        assert "Nike.text" in str(exc)
    else:
        raise AssertionError("Expected fixture drift to fail validation.")


def _by_shop_name(shops: list[dict]) -> dict[str, dict]:
    return {shop["shop_name"]: shop for shop in shops}

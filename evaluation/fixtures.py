"""Source-backed fixture checks for evaluation runs."""

from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import Any

from src.ingestor.modules.normalizers.time.main import normalize_time, time_to_minutes


SHOP_FIXTURE_FIELDS = (
    "shop_name",
    "mall_name",
    "category",
    "floor",
    "description",
    "open_time",
    "close_time",
    "open_minutes",
    "close_minutes",
    "cross_midnight",
    "text",
)

_MALL_CANONICAL = {
    "iconsiam": "ICONSIAM",
    "siamcenter": "Siam Center",
    "siamparagon": "Siam Paragon",
}


def expected_shop_fixtures_from_csv(csv_path: str | Path) -> list[dict[str, Any]]:
    """Build the normalized fixture shape expected from the source shop CSV."""
    with Path(csv_path).open("r", encoding="utf-8", newline="") as csv_file:
        rows = list(csv.DictReader(csv_file))
    return [_normalize_row(row) for row in rows]


def validate_fixture_shops_against_source(
    fixtures: dict[str, Any],
    source_csv_path: str | Path,
) -> list[dict[str, Any]]:
    """Return fixture shops only when they match normalized source CSV rows."""
    shops = _fixture_shops(fixtures)
    expected = expected_shop_fixtures_from_csv(source_csv_path)

    actual_by_name = _by_shop_name(shops)
    expected_by_name = _by_shop_name(expected)
    missing = sorted(set(expected_by_name) - set(actual_by_name))
    extra = sorted(set(actual_by_name) - set(expected_by_name))
    mismatches: list[str] = []

    for shop_name in sorted(set(expected_by_name) & set(actual_by_name)):
        actual = actual_by_name[shop_name]
        expected_shop = expected_by_name[shop_name]
        for field in SHOP_FIXTURE_FIELDS:
            if actual.get(field) != expected_shop.get(field):
                mismatches.append(
                    f"{shop_name}.{field}: expected "
                    f"{expected_shop.get(field)!r}, got {actual.get(field)!r}"
                )

    if missing or extra or mismatches:
        details = []
        if missing:
            details.append(f"missing={missing}")
        if extra:
            details.append(f"extra={extra}")
        details.extend(mismatches[:10])
        raise ValueError(
            "Evaluation fixture shops do not match normalized source CSV: "
            + "; ".join(details)
        )

    return shops


def _fixture_shops(fixtures: dict[str, Any]) -> list[dict[str, Any]]:
    shops = fixtures.get("shops")
    if shops is None and isinstance(fixtures.get("mall_chatbot"), dict):
        shops = fixtures["mall_chatbot"].get("shops")
    if not isinstance(shops, list) or not shops:
        raise ValueError("Evaluation fixtures must include a non-empty shops list.")
    return [dict(shop) for shop in shops]


def _normalize_row(row: dict[str, str]) -> dict[str, Any]:
    open_time = normalize_time(row.get("open_time"))
    close_time = normalize_time(row.get("close_time"))
    open_minutes = time_to_minutes(open_time)
    close_minutes = time_to_minutes(close_time)
    shop = {
        "shop_name": _clean(row.get("shop_name")),
        "mall_name": _canonical_mall(row.get("mall_name")),
        "category": _clean(row.get("category")),
        "floor": _clean(row.get("floor")),
        "description": _clean(row.get("description")),
        "open_time": open_time,
        "close_time": close_time,
        "open_minutes": open_minutes,
        "close_minutes": close_minutes,
        "cross_midnight": (
            close_minutes < open_minutes
            if open_minutes is not None and close_minutes is not None
            else None
        ),
    }
    shop["text"] = _embed_text(shop)
    return shop


def _canonical_mall(value: Any) -> str | None:
    cleaned = _clean(value)
    if cleaned is None:
        return None
    key = re.sub(r"[^a-z0-9]", "", cleaned.lower())
    return _MALL_CANONICAL.get(key, cleaned)


def _embed_text(shop: dict[str, Any]) -> str:
    fields = [
        shop.get("shop_name"),
        shop.get("category"),
        shop.get("mall_name"),
        shop.get("floor"),
        shop.get("description"),
        shop.get("open_time"),
        shop.get("close_time"),
    ]
    return " | ".join(str(field) for field in fields if field is not None and field != "")


def _by_shop_name(shops: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {str(shop.get("shop_name")): shop for shop in shops if shop.get("shop_name")}


def _clean(value: Any) -> str | None:
    if value is None:
        return None
    text = re.sub(r"\s+", " ", str(value)).strip()
    return text or None

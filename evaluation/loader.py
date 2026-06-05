"""YAML dataset loading for evaluation runs.

Supports two case shapes:

- Single-turn: a case with a top-level ``query`` (+ ``expectations``).
- Multi-turn: a case with a ``turns`` list, where every turn has its own
  ``query`` and ``expectations`` and all turns share the case ``thread_id`` so
  the chatbot accumulates conversation memory across them.

Datasets load from a single YAML file or from a directory tree (e.g.
``single_turn/``, ``multi_turn/``, ``negative/``) with a shared ``fixtures.yaml``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


EXPECTATION_KEYS = {
    "expected_status",
    "required_source_shop_names",
    "forbidden_source_shop_names",
    "response_contains_any",
    "response_contains_all",
    "response_matches",
    "forbidden_response_terms",
    "unavailable",
    "expected_count",
    "expected_source_count",
    "required_source_metadata",
    "required_steps",
    "forbidden_steps",
    "required_plan_fields",
}


@dataclass(frozen=True)
class EvaluationTurn:
    """One turn within an evaluation case."""

    query: str
    expectations: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class EvaluationCase:
    """One deterministic evaluation case (single- or multi-turn)."""

    id: str
    turns: list[EvaluationTurn]
    thread_id: str | None = None
    user_id: str | None = None
    category: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def is_multi_turn(self) -> bool:
        """True when the case has more than one turn."""
        return len(self.turns) > 1

    @property
    def query(self) -> str:
        """First-turn query (compatibility accessor for single-turn cases)."""
        return self.turns[0].query if self.turns else ""

    @property
    def expectations(self) -> dict[str, Any]:
        """First-turn expectations (compatibility accessor)."""
        return self.turns[0].expectations if self.turns else {}


@dataclass(frozen=True)
class EvaluationDataset:
    """Loaded evaluation dataset and fixtures."""

    name: str
    path: Path
    cases: list[EvaluationCase]
    fixtures: dict[str, Any] = field(default_factory=dict)


def load_dataset(path: str | Path) -> EvaluationDataset:
    """Load evaluation cases and fixtures from a YAML file or directory."""
    dataset_path = Path(path)
    if dataset_path.is_dir():
        return _load_directory(dataset_path)
    return _load_file(dataset_path)


def _load_file(dataset_path: Path) -> EvaluationDataset:
    raw = _read_yaml(dataset_path)

    raw_cases = raw.get("cases")
    if not isinstance(raw_cases, list) or not raw_cases:
        raise ValueError(f"Evaluation dataset has no cases: {dataset_path}")

    return EvaluationDataset(
        name=str(raw.get("name") or raw.get("suite") or dataset_path.stem),
        path=dataset_path,
        cases=[_load_case(raw_case, index) for index, raw_case in enumerate(raw_cases, 1)],
        fixtures=dict(raw.get("fixtures") or raw.get("fixture") or {}),
    )


def _load_directory(dataset_dir: Path) -> EvaluationDataset:
    """Aggregate every ``*.yaml`` under a directory into one dataset.

    Files contributing ``fixtures`` (e.g. ``fixtures.yaml``) seed shared
    fixtures; every ``cases`` entry is collected. A case's ``category`` defaults
    to its parent directory name (``single_turn``/``multi_turn``/``negative``)
    when not set explicitly.
    """
    fixtures: dict[str, Any] = {}
    cases: list[EvaluationCase] = []
    name = dataset_dir.name

    for yaml_path in sorted(dataset_dir.rglob("*.yaml")):
        raw = _read_yaml(yaml_path)
        file_fixtures = raw.get("fixtures") or raw.get("fixture")
        if isinstance(file_fixtures, dict):
            _merge_fixtures(fixtures, file_fixtures)

        default_category = yaml_path.parent.name
        for index, raw_case in enumerate(raw.get("cases") or [], 1):
            cases.append(
                _load_case(raw_case, index, default_category=default_category)
            )

    if not cases:
        raise ValueError(f"Evaluation directory has no cases: {dataset_dir}")

    return EvaluationDataset(
        name=name,
        path=dataset_dir,
        cases=cases,
        fixtures=fixtures,
    )


def _read_yaml(dataset_path: Path) -> dict[str, Any]:
    with dataset_path.open("r", encoding="utf-8") as dataset_file:
        raw = yaml.safe_load(dataset_file) or {}
    if not isinstance(raw, dict):
        raise ValueError(f"Evaluation dataset must be a mapping: {dataset_path}")
    return raw


def _merge_fixtures(target: dict[str, Any], incoming: dict[str, Any]) -> None:
    """Merge fixture mappings, concatenating list-valued entries like ``shops``."""
    for key, value in incoming.items():
        if isinstance(value, list) and isinstance(target.get(key), list):
            target[key].extend(value)
        else:
            target[key] = value


def _load_case(
    raw_case: Any,
    index: int,
    default_category: str | None = None,
) -> EvaluationCase:
    """Normalize one YAML case mapping into single- or multi-turn form."""
    if not isinstance(raw_case, dict):
        raise ValueError(f"Evaluation case #{index} must be a mapping")

    case_id = raw_case.get("id")
    if not case_id:
        raise ValueError(f"Evaluation case #{index} is missing id")

    turns = _load_turns(raw_case, case_id)

    return EvaluationCase(
        id=str(case_id),
        turns=turns,
        thread_id=_optional_str(raw_case.get("thread_id")),
        user_id=_optional_str(raw_case.get("user_id")),
        category=_optional_str(raw_case.get("category")) or default_category,
        metadata=dict(raw_case.get("metadata") or {}),
    )


def _load_turns(raw_case: dict[str, Any], case_id: Any) -> list[EvaluationTurn]:
    raw_turns = raw_case.get("turns")
    if isinstance(raw_turns, list) and raw_turns:
        return [
            _load_turn(raw_turn, case_id, index)
            for index, raw_turn in enumerate(raw_turns, 1)
        ]

    query = raw_case.get("query")
    if not query:
        raise ValueError(f"Evaluation case {case_id!r} is missing query or turns")
    return [EvaluationTurn(query=str(query), expectations=_expectations(raw_case))]


def _load_turn(raw_turn: Any, case_id: Any, index: int) -> EvaluationTurn:
    if not isinstance(raw_turn, dict):
        raise ValueError(f"Turn #{index} in case {case_id!r} must be a mapping")
    query = raw_turn.get("query")
    if not query:
        raise ValueError(f"Turn #{index} in case {case_id!r} is missing query")
    return EvaluationTurn(query=str(query), expectations=_expectations(raw_turn))


def _expectations(raw: dict[str, Any]) -> dict[str, Any]:
    expectations = dict(raw.get("expectations") or {})
    for key in EXPECTATION_KEYS:
        if key in raw:
            expectations[key] = raw[key]
    return expectations


def _optional_str(value: Any) -> str | None:
    if value is None or value == "":
        return None
    return str(value)

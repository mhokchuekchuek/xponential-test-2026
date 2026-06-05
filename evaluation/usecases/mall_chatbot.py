"""Mall chatbot deterministic evaluation use case."""

from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from evaluation.loader import EvaluationCase, EvaluationDataset, EvaluationTurn
from evaluation.repositories.mall_chatbot import MallChatbotEvaluationRepository


UNAVAILABLE_TERMS = (
    "unavailable",
    "no data",
    "no information",
    "not available",
    "not found",
    "do not have",
    "don't have",
    "available shop data",
    "ไม่พบข้อมูล",
    "ไม่มีข้อมูล",
    "ข้อมูลร้านค้าที่มี",
)


@dataclass(frozen=True)
class EvaluationSummary:
    """Pass/fail summary for one evaluation run."""

    dataset: str
    total: int
    passed: int
    failed: int
    results_path: Path
    summary_path: Path

    @property
    def all_passed(self) -> bool:
        """Return true only when every case passed."""
        return self.failed == 0


class MallChatbotEvaluationUseCase:
    """Run mall chatbot cases, score deterministic checks, and persist outputs."""

    def __init__(
        self,
        repository: MallChatbotEvaluationRepository,
        output_dir: str | Path,
    ):
        self.repository = repository
        self.output_dir = Path(output_dir)

    def run(self, dataset: EvaluationDataset) -> EvaluationSummary:
        """Execute every case in a dataset and write JSON/CSV artifacts."""
        self.output_dir.mkdir(parents=True, exist_ok=True)

        results = []
        for case in dataset.cases:
            try:
                invocations = self.repository.invoke(case)
            except Exception as exc:
                invocations = _exception_invocations(case=case, exc=exc)
            results.append(self._score_case(case=case, invocations=invocations))

        passed = sum(1 for result in results if result["passed"])
        failed = len(results) - passed
        results_path = self.output_dir / "mall_chatbot_results.json"
        summary_path = self.output_dir / "mall_chatbot_summary.csv"

        self._write_results_json(
            path=results_path,
            dataset=dataset,
            total=len(results),
            passed=passed,
            failed=failed,
            results=results,
        )
        self._write_summary_csv(path=summary_path, results=results)

        return EvaluationSummary(
            dataset=dataset.name,
            total=len(results),
            passed=passed,
            failed=failed,
            results_path=results_path,
            summary_path=summary_path,
        )

    def _score_case(
        self,
        case: EvaluationCase,
        invocations: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Score every turn of a case; the case passes only if all turns pass."""
        turn_results = []
        previous_step_count = 0
        for index, turn in enumerate(case.turns, start=1):
            invocation = (
                invocations[index - 1]
                if index - 1 < len(invocations)
                else _missing_invocation(turn=turn, turn_index=index)
            )
            turn_result = self._score_turn(
                turn=turn,
                invocation=invocation,
                turn_index=index,
                previous_step_count=previous_step_count,
            )
            turn_results.append(turn_result)
            previous_step_count = len(turn_result["steps"])
        if turn_results and len(invocations) != len(case.turns):
            turn_results[0]["checks"].append(
                _check(
                    name="turn_invocation_count",
                    passed=False,
                    details={
                        "expected": len(case.turns),
                        "actual": len(invocations),
                    },
                )
            )
            turn_results[0]["passed"] = False

        passed = bool(turn_results) and all(
            turn["passed"] for turn in turn_results
        )
        first = turn_results[0] if turn_results else {}
        return {
            "case_id": case.id,
            "category": case.category,
            "is_multi_turn": case.is_multi_turn,
            "thread_id": case.thread_id or f"eval-{case.id}",
            "query": case.query,
            "passed": passed,
            "turns": turn_results,
            # First-turn fields kept at the top level for CSV/back-compat scans.
            "checks": first.get("checks", []),
            "response_status": first.get("response_status"),
            "response": first.get("response", ""),
            "sources": first.get("sources", []),
            "source_shop_names": first.get("source_shop_names", []),
            "steps": first.get("steps"),
            "request": first.get("request"),
            "raw_body": first.get("raw_body"),
        }

    def _score_turn(
        self,
        turn: EvaluationTurn,
        invocation: dict[str, Any],
        turn_index: int,
        previous_step_count: int = 0,
    ) -> dict[str, Any]:
        body = invocation.get("body") if isinstance(invocation.get("body"), dict) else {}
        response = str(body.get("response") or body.get("answer") or "")
        sources = _sources(body)
        source_names = _source_shop_names(sources)
        steps = _steps(body)
        turn_steps = _turn_steps(steps, previous_step_count=previous_step_count)
        expectations = turn.expectations

        checks = [
            _check(
                name="expected_status",
                passed=invocation.get("status_code") == expectations.get(
                    "expected_status", 200
                ),
                details={
                    "expected": expectations.get("expected_status", 200),
                    "actual": invocation.get("status_code"),
                },
            )
        ]

        checks.extend(_source_name_checks(expectations, source_names))
        checks.extend(_source_metadata_checks(expectations, sources))
        checks.extend(_response_text_checks(expectations, response))
        checks.extend(_step_checks(expectations, turn_steps))
        checks.extend(_plan_field_checks(expectations, turn_steps))
        if expectations.get("unavailable") is True:
            checks.append(_unavailable_check(response=response, sources=sources))
        if "expected_source_count" in expectations:
            checks.append(
                _expected_source_count_check(
                    sources=sources,
                    expected_count=int(expectations["expected_source_count"]),
                )
            )
        if "expected_count" in expectations:
            checks.append(
                _expected_count_check(
                    response=response,
                    expected_count=int(expectations["expected_count"]),
                )
            )

        passed = all(check["passed"] for check in checks)
        return {
            "turn": turn_index,
            "query": turn.query,
            "passed": passed,
            "checks": checks,
            "response_status": invocation.get("status_code"),
            "response": response,
            "sources": sources,
            "source_shop_names": source_names,
            "steps": steps,
            "turn_steps": turn_steps,
            "request": invocation.get("request"),
            "raw_body": invocation.get("raw_body"),
        }

    @staticmethod
    def _write_results_json(
        path: Path,
        dataset: EvaluationDataset,
        total: int,
        passed: int,
        failed: int,
        results: list[dict[str, Any]],
    ) -> None:
        payload = {
            "dataset": dataset.name,
            "dataset_path": str(dataset.path),
            "total": total,
            "passed": passed,
            "failed": failed,
            "results": results,
        }
        with path.open("w", encoding="utf-8") as results_file:
            json.dump(payload, results_file, ensure_ascii=False, indent=2)

    @staticmethod
    def _write_summary_csv(path: Path, results: list[dict[str, Any]]) -> None:
        with path.open("w", encoding="utf-8", newline="") as summary_file:
            writer = csv.DictWriter(
                summary_file,
                fieldnames=[
                    "case_id",
                    "category",
                    "turns",
                    "passed",
                    "failed_turns",
                    "failed_checks",
                    "source_shop_names",
                    "response",
                ],
            )
            writer.writeheader()
            for result in results:
                turns = result.get("turns") or []
                failed_turns = [
                    str(turn["turn"]) for turn in turns if not turn["passed"]
                ]
                failed_checks = sorted(
                    {
                        check["name"]
                        for turn in turns
                        for check in turn["checks"]
                        if not check["passed"]
                    }
                )
                writer.writerow(
                    {
                        "case_id": result["case_id"],
                        "category": result.get("category") or "",
                        "turns": len(turns),
                        "passed": result["passed"],
                        "failed_turns": ",".join(failed_turns),
                        "failed_checks": ",".join(failed_checks),
                        "source_shop_names": "|".join(result["source_shop_names"]),
                        "response": result["response"],
                    }
                )


def _sources(body: dict[str, Any]) -> list[dict[str, Any]]:
    sources = body.get("sources") or []
    if not isinstance(sources, list):
        return []
    return [source for source in sources if isinstance(source, dict)]


def _steps(body: dict[str, Any]) -> list[dict[str, Any]]:
    steps = body.get("steps") or []
    if not isinstance(steps, list):
        return []
    return [step for step in steps if isinstance(step, dict)]


def _turn_steps(
    steps: list[dict[str, Any]],
    previous_step_count: int,
) -> list[dict[str, Any]]:
    if previous_step_count <= 0:
        return steps
    if len(steps) >= previous_step_count:
        return steps[previous_step_count:]
    return steps


def _source_shop_names(sources: list[dict[str, Any]]) -> list[str]:
    names = []
    for source in sources:
        metadata = source.get("metadata") or {}
        name = metadata.get("shop_name") or source.get("shop_name")
        if name:
            names.append(str(name))
    return names


def _source_name_checks(
    expectations: dict[str, Any],
    source_names: list[str],
) -> list[dict[str, Any]]:
    normalized_names = {_normalize(name) for name in source_names}
    checks = []

    required = expectations.get("required_source_shop_names") or []
    if required:
        missing = [
            name for name in required if _normalize(str(name)) not in normalized_names
        ]
        checks.append(
            _check(
                name="required_source_shop_names",
                passed=not missing,
                details={"missing": missing, "actual": source_names},
            )
        )

    forbidden = expectations.get("forbidden_source_shop_names") or []
    if forbidden:
        present = [
            name for name in forbidden if _normalize(str(name)) in normalized_names
        ]
        checks.append(
            _check(
                name="forbidden_source_shop_names",
                passed=not present,
                details={"present": present, "actual": source_names},
            )
        )

    return checks


def _source_metadata_checks(
    expectations: dict[str, Any],
    sources: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    required = expectations.get("required_source_metadata") or {}
    if not required:
        return []

    sources_by_name: dict[str, dict[str, Any]] = {}
    for source in sources:
        metadata = source.get("metadata") or {}
        name = metadata.get("shop_name") or source.get("shop_name")
        if name:
            sources_by_name[_normalize(str(name))] = metadata

    missing: list[str] = []
    mismatches: list[dict[str, Any]] = []
    for shop_name, expected_fields in required.items():
        metadata = sources_by_name.get(_normalize(str(shop_name)))
        if metadata is None:
            missing.append(str(shop_name))
            continue
        for field, expected_value in dict(expected_fields or {}).items():
            actual_value = metadata.get(field)
            if actual_value != expected_value:
                mismatches.append(
                    {
                        "shop_name": shop_name,
                        "field": field,
                        "expected": expected_value,
                        "actual": actual_value,
                    }
                )

    return [
        _check(
            name="required_source_metadata",
            passed=not missing and not mismatches,
            details={"missing": missing, "mismatches": mismatches},
        )
    ]


def _response_text_checks(
    expectations: dict[str, Any],
    response: str,
) -> list[dict[str, Any]]:
    response_text = response.lower()
    checks = []

    contains_any = expectations.get("response_contains_any") or []
    if contains_any:
        matched = [term for term in contains_any if str(term).lower() in response_text]
        checks.append(
            _check(
                name="response_contains_any",
                passed=bool(matched),
                details={"matched": matched, "expected_any": contains_any},
            )
        )

    contains_all = expectations.get("response_contains_all") or []
    if contains_all:
        missing = [
            term for term in contains_all if str(term).lower() not in response_text
        ]
        checks.append(
            _check(
                name="response_contains_all",
                passed=not missing,
                details={"missing": missing, "expected_all": contains_all},
            )
        )

    matches = expectations.get("response_matches") or []
    if matches:
        missing_patterns = [
            pattern
            for pattern in matches
            if not re.search(str(pattern), response, flags=re.IGNORECASE)
        ]
        checks.append(
            _check(
                name="response_matches",
                passed=not missing_patterns,
                details={"missing_patterns": missing_patterns},
            )
        )

    forbidden = expectations.get("forbidden_response_terms") or []
    if forbidden:
        present = [term for term in forbidden if str(term).lower() in response_text]
        checks.append(
            _check(
                name="forbidden_response_terms",
                passed=not present,
                details={"present": present},
            )
        )

    return checks


def _step_checks(
    expectations: dict[str, Any],
    steps: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    names = [_normalize(str(step.get("name", ""))) for step in steps]
    checks = []

    required = expectations.get("required_steps") or []
    if required:
        missing = [
            name for name in required if _normalize(str(name)) not in names
        ]
        checks.append(
            _check(
                name="required_steps",
                passed=not missing,
                details={"missing": missing, "actual": [step.get("name") for step in steps]},
            )
        )

    forbidden = expectations.get("forbidden_steps") or []
    if forbidden:
        present = [
            name for name in forbidden if _normalize(str(name)) in names
        ]
        checks.append(
            _check(
                name="forbidden_steps",
                passed=not present,
                details={"present": present, "actual": [step.get("name") for step in steps]},
            )
        )

    return checks


def _plan_field_checks(
    expectations: dict[str, Any],
    steps: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    required = expectations.get("required_plan_fields") or {}
    if not required:
        return []

    plan_step = next(
        (step for step in steps if _normalize(str(step.get("name", ""))) == "plan"),
        None,
    )
    plan_data = plan_step.get("data") if isinstance(plan_step, dict) else None
    mismatches = _expected_mismatches(
        actual=plan_data if isinstance(plan_data, dict) else {},
        expected=dict(required),
    )

    return [
        _check(
            name="required_plan_fields",
            passed=not mismatches,
            details={"mismatches": mismatches, "actual": plan_data or {}},
        )
    ]


def _unavailable_check(
    response: str,
    sources: list[dict[str, Any]],
) -> dict[str, Any]:
    response_text = response.lower()
    matched = [term for term in UNAVAILABLE_TERMS if term in response_text]
    return _check(
        name="unavailable",
        passed=bool(matched) and not sources,
        details={"matched_terms": matched, "source_count": len(sources)},
    )


def _expected_count_check(response: str, expected_count: int) -> dict[str, Any]:
    parsed_counts = [int(match) for match in re.findall(r"\b\d+\b", response)]
    return _check(
        name="expected_count",
        passed=expected_count in parsed_counts,
        details={"expected": expected_count, "parsed": parsed_counts},
    )


def _expected_source_count_check(
    sources: list[dict[str, Any]],
    expected_count: int,
) -> dict[str, Any]:
    return _check(
        name="expected_source_count",
        passed=len(sources) == expected_count,
        details={"expected": expected_count, "actual": len(sources)},
    )


def _expected_mismatches(
    actual: Any,
    expected: dict[str, Any],
    prefix: str = "",
) -> list[dict[str, Any]]:
    mismatches: list[dict[str, Any]] = []
    if not isinstance(actual, dict):
        actual = {}

    for key, expected_value in expected.items():
        path = f"{prefix}.{key}" if prefix else str(key)
        actual_value = actual.get(key)
        if isinstance(expected_value, dict):
            mismatches.extend(
                _expected_mismatches(
                    actual=actual_value,
                    expected=expected_value,
                    prefix=path,
                )
            )
        elif isinstance(expected_value, list):
            actual_list = actual_value if isinstance(actual_value, list) else []
            missing = [item for item in expected_value if item not in actual_list]
            if missing:
                mismatches.append(
                    {
                        "field": path,
                        "expected": expected_value,
                        "actual": actual_value,
                        "missing": missing,
                    }
                )
        elif actual_value != expected_value:
            mismatches.append(
                {"field": path, "expected": expected_value, "actual": actual_value}
            )

    return mismatches


def _exception_invocations(
    case: EvaluationCase,
    exc: Exception,
) -> list[dict[str, Any]]:
    error = f"{type(exc).__name__}: {exc}"
    return [
        {
            "status_code": 0,
            "body": {"error": error, "response": "", "sources": [], "steps": []},
            "raw_body": error,
            "request": {"query": turn.query, "thread_id": case.thread_id or f"eval-{case.id}"},
        }
        for turn in case.turns
    ]


def _missing_invocation(
    turn: EvaluationTurn,
    turn_index: int,
) -> dict[str, Any]:
    return {
        "status_code": 0,
        "body": {
            "error": f"Missing invocation result for turn {turn_index}",
            "response": "",
            "sources": [],
            "steps": [],
        },
        "raw_body": "",
        "request": {"query": turn.query},
    }


def _check(name: str, passed: bool, details: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": name,
        "passed": bool(passed),
        "details": details,
    }


def _normalize(value: str) -> str:
    return " ".join(value.lower().split())

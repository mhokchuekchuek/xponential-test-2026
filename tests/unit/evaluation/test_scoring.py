"""Unit tests for multi-turn scoring in the evaluation use case."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from evaluation.loader import EvaluationCase, EvaluationDataset, EvaluationTurn
from evaluation.usecases.mall_chatbot import MallChatbotEvaluationUseCase


def _invocation(
    status: int,
    response: str,
    shop_names: list[str],
    steps: list[dict] | None = None,
    metadata_by_name: dict[str, dict] | None = None,
) -> dict:
    metadata_by_name = metadata_by_name or {}
    return {
        "status_code": status,
        "body": {
            "response": response,
            "sources": [
                {
                    "metadata": {
                        "shop_name": name,
                        **metadata_by_name.get(name, {}),
                    }
                }
                for name in shop_names
            ],
            "steps": steps or [],
        },
        "raw_body": "",
        "request": {},
    }


class _StubRepo:
    """Returns canned per-turn invocations keyed by case id."""

    def __init__(self, by_case: dict[str, list[dict]]):
        self.by_case = by_case

    def invoke(self, case: EvaluationCase) -> list[dict]:
        return self.by_case[case.id]


def _dataset(cases: list[EvaluationCase]) -> EvaluationDataset:
    return EvaluationDataset(name="t", path=Path("t"), cases=cases, fixtures={})


class TestMultiTurnScoring(unittest.TestCase):
    def test_case_passes_only_when_all_turns_pass(self) -> None:
        case = EvaluationCase(
            id="mt",
            thread_id="shared",
            category="multi_turn",
            turns=[
                EvaluationTurn(query="t1", expectations={"required_source_shop_names": ["Nike"]}),
                EvaluationTurn(query="t2", expectations={"required_source_shop_names": ["Adidas"]}),
            ],
        )
        repo = _StubRepo(
            {
                "mt": [
                    _invocation(200, "Nike", ["Nike"]),
                    _invocation(200, "no adidas here", ["Nike"]),  # turn 2 fails
                ]
            }
        )

        with TemporaryDirectory() as tmp:
            summary = MallChatbotEvaluationUseCase(repository=repo, output_dir=tmp).run(
                _dataset([case])
            )
            results = json.loads(
                (Path(tmp) / "mall_chatbot_results.json").read_text(encoding="utf-8")
            )

        self.assertEqual(summary.passed, 0)
        self.assertEqual(summary.failed, 1)
        result = results["results"][0]
        self.assertTrue(result["is_multi_turn"])
        self.assertEqual(len(result["turns"]), 2)
        self.assertTrue(result["turns"][0]["passed"])
        self.assertFalse(result["turns"][1]["passed"])

    def test_all_turns_pass(self) -> None:
        case = EvaluationCase(
            id="ok",
            category="multi_turn",
            turns=[
                EvaluationTurn(query="t1", expectations={"required_source_shop_names": ["Nike"]}),
                EvaluationTurn(query="t2", expectations={"expected_source_count": 1}),
            ],
        )
        repo = _StubRepo(
            {"ok": [_invocation(200, "Nike", ["Nike"]), _invocation(200, "one", ["Nike"])]}
        )
        with TemporaryDirectory() as tmp:
            summary = MallChatbotEvaluationUseCase(repository=repo, output_dir=tmp).run(
                _dataset([case])
            )
        self.assertEqual(summary.passed, 1)

    def test_scores_source_metadata_response_regex_and_plan_steps(self) -> None:
        case = EvaluationCase(
            id="rubric",
            category="single_turn",
            turns=[
                EvaluationTurn(
                    query="Which floor is Rolex on?",
                    expectations={
                        "required_source_shop_names": ["Rolex"],
                        "required_source_metadata": {
                            "Rolex": {"floor": "M", "mall_name": "Siam Paragon"}
                        },
                        "response_matches": [r"floor\s+M\b"],
                        "required_steps": ["plan", "retrieve"],
                        "required_plan_fields": {
                            "shop_name": "Rolex",
                            "filters": {"shop_name": "Rolex"},
                        },
                    },
                )
            ],
        )
        repo = _StubRepo(
            {
                "rubric": [
                    _invocation(
                        200,
                        "Rolex is on floor M.",
                        ["Rolex"],
                        steps=[
                            {
                                "name": "plan",
                                "data": {
                                    "shop_name": "Rolex",
                                    "filters": {"shop_name": "Rolex"},
                                },
                            },
                            {"name": "retrieve", "data": {"source_count": 1}},
                        ],
                        metadata_by_name={
                            "Rolex": {"floor": "M", "mall_name": "Siam Paragon"}
                        },
                    )
                ]
            }
        )

        with TemporaryDirectory() as tmp:
            summary = MallChatbotEvaluationUseCase(repository=repo, output_dir=tmp).run(
                _dataset([case])
            )

        self.assertEqual(summary.passed, 1)

    def test_fails_when_trace_or_source_metadata_is_self_biased(self) -> None:
        case = EvaluationCase(
            id="biased",
            turns=[
                EvaluationTurn(
                    query="Which sports shop is in Icon Siam?",
                    expectations={
                        "required_source_shop_names": ["Nike"],
                        "required_source_metadata": {
                            "Nike": {"mall_name": "ICONSIAM", "category": "Sports"}
                        },
                        "required_steps": ["plan", "retrieve"],
                        "forbidden_steps": ["count"],
                        "required_plan_fields": {
                            "filters": {"mall_name": "ICONSIAM", "category": "Sports"}
                        },
                    },
                )
            ],
        )
        repo = _StubRepo(
            {
                "biased": [
                    _invocation(
                        200,
                        "Nike",
                        ["Nike"],
                        steps=[{"name": "plan", "data": {"filters": {"category": "Sports"}}}],
                        metadata_by_name={"Nike": {"mall_name": "Siam Center"}},
                    )
                ]
            }
        )

        with TemporaryDirectory() as tmp:
            summary = MallChatbotEvaluationUseCase(repository=repo, output_dir=tmp).run(
                _dataset([case])
            )
            results = json.loads(
                (Path(tmp) / "mall_chatbot_results.json").read_text(encoding="utf-8")
            )

        self.assertEqual(summary.passed, 0)
        failed_checks = {
            check["name"]
            for check in results["results"][0]["turns"][0]["checks"]
            if not check["passed"]
        }
        self.assertIn("required_steps", failed_checks)
        self.assertIn("required_plan_fields", failed_checks)
        self.assertIn("required_source_metadata", failed_checks)

    def test_repository_exception_is_persisted_as_failed_case(self) -> None:
        class _FailingRepo:
            def invoke(self, case: EvaluationCase) -> list[dict]:
                raise RuntimeError("server exploded")

        case = EvaluationCase(
            id="boom",
            turns=[EvaluationTurn(query="q", expectations={"expected_status": 200})],
        )

        with TemporaryDirectory() as tmp:
            summary = MallChatbotEvaluationUseCase(
                repository=_FailingRepo(),
                output_dir=tmp,
            ).run(_dataset([case]))
            results = json.loads(
                (Path(tmp) / "mall_chatbot_results.json").read_text(encoding="utf-8")
            )

        self.assertEqual(summary.passed, 0)
        self.assertEqual(results["failed"], 1)
        self.assertIn("RuntimeError", results["results"][0]["turns"][0]["raw_body"] or "")

    def test_missing_turn_invocation_fails_case(self) -> None:
        case = EvaluationCase(
            id="short",
            turns=[
                EvaluationTurn(query="t1", expectations={"required_source_shop_names": ["Nike"]}),
                EvaluationTurn(query="t2", expectations={"required_source_shop_names": ["Adidas"]}),
            ],
        )
        repo = _StubRepo({"short": [_invocation(200, "Nike", ["Nike"])]})

        with TemporaryDirectory() as tmp:
            summary = MallChatbotEvaluationUseCase(repository=repo, output_dir=tmp).run(
                _dataset([case])
            )
            results = json.loads(
                (Path(tmp) / "mall_chatbot_results.json").read_text(encoding="utf-8")
            )

        self.assertEqual(summary.passed, 0)
        failed_checks = {
            check["name"]
            for turn in results["results"][0]["turns"]
            for check in turn["checks"]
            if not check["passed"]
        }
        self.assertIn("turn_invocation_count", failed_checks)

    def test_multiturn_step_checks_use_current_turn_delta(self) -> None:
        case = EvaluationCase(
            id="delta",
            turns=[
                EvaluationTurn(query="t1", expectations={"required_steps": ["retrieve"]}),
                EvaluationTurn(query="t2", expectations={"forbidden_steps": ["retrieve"]}),
            ],
        )
        repo = _StubRepo(
            {
                "delta": [
                    _invocation(
                        200,
                        "Nike",
                        ["Nike"],
                        steps=[
                            {"name": "plan", "data": {"filters": {"shop_name": "Nike"}}},
                            {"name": "retrieve", "data": {"source_count": 1}},
                        ],
                    ),
                    _invocation(
                        200,
                        "I do not have that information in the available shop data.",
                        [],
                        steps=[
                            {"name": "plan", "data": {"filters": {"shop_name": "Nike"}}},
                            {"name": "retrieve", "data": {"source_count": 1}},
                            {"name": "plan", "data": {"unavailable_reason": "unsupported"}},
                        ],
                    ),
                ]
            }
        )

        with TemporaryDirectory() as tmp:
            summary = MallChatbotEvaluationUseCase(repository=repo, output_dir=tmp).run(
                _dataset([case])
            )
            results = json.loads(
                (Path(tmp) / "mall_chatbot_results.json").read_text(encoding="utf-8")
            )

        self.assertEqual(summary.passed, 1)
        self.assertEqual(
            [step["name"] for step in results["results"][0]["turns"][1]["turn_steps"]],
            ["plan"],
        )


if __name__ == "__main__":
    unittest.main()

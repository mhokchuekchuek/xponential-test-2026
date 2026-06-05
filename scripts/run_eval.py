"""Run evaluation harnesses."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evaluation.loader import load_dataset
from evaluation.repositories.mall_chatbot import (
    MallChatbotApiRepository,
    MallChatbotInProcessLiveRepository,
)
from evaluation.usecases.mall_chatbot import MallChatbotEvaluationUseCase


DEFAULT_MALL_CHATBOT_DATASET = (
    ROOT / "configs" / "evaluation" / "mall_chatbot"
)


def main() -> int:
    """Parse CLI args, run evaluation, and return process exit code."""
    args = _parse_args()
    dataset = load_dataset(args.dataset)

    if args.in_process_live:
        repository = MallChatbotInProcessLiveRepository(fixtures=dataset.fixtures)
    else:
        repository = MallChatbotApiRepository(
            base_url=args.base_url,
            timeout=args.timeout,
        )

    usecase = MallChatbotEvaluationUseCase(
        repository=repository,
        output_dir=args.output_dir,
    )
    summary = usecase.run(dataset)
    print(
        f"{summary.dataset}: {summary.passed}/{summary.total} passed; "
        f"results={summary.results_path}; summary={summary.summary_path}"
    )
    return 0 if summary.all_passed else 1


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run evaluation harnesses.")
    parser.add_argument(
        "suite",
        choices=["mall_chatbot"],
        help="Evaluation suite to run.",
    )
    parser.add_argument(
        "--dataset",
        default=str(DEFAULT_MALL_CHATBOT_DATASET),
        help=(
            "Path to a YAML evaluation file or a directory of category folders "
            "(single_turn/ multi_turn/ negative/ + fixtures.yaml)."
        ),
    )
    parser.add_argument(
        "--base-url",
        default=os.getenv("MALL_CHATBOT_EVAL_BASE_URL", "http://localhost:8000"),
        help="Base URL for external API mode.",
    )
    parser.add_argument(
        "--in-process-live",
        action="store_true",
        help="Use FastAPI TestClient with real LLM and in-memory Qdrant.",
    )
    parser.add_argument(
        "--output-dir",
        default="results/evaluation",
        help="Directory for detailed JSON and summary CSV outputs.",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=60.0,
        help="HTTP timeout in seconds for external API mode.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    raise SystemExit(main())

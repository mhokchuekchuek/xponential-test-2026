"""Integration tests for the mall chatbot evaluation runner."""

from __future__ import annotations

import json
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[3]


class _EvalApiHandler(BaseHTTPRequestHandler):
    """Small local API that exercises the external evaluation path."""

    def do_POST(self) -> None:
        if self.path != "/chat":
            self.send_error(404)
            return

        body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
        payload = json.loads(body.decode("utf-8"))
        if not payload.get("include_sources") or not payload.get("include_steps"):
            self._write_json(
                400,
                {"response": "missing eval flags", "sources": [], "steps": []},
            )
            return

        query = payload["query"].lower()
        if "japanese restaurant" in query:
            self._write_json(
                200,
                {
                    "response": "I do not have that information in the available shop data.",
                    "thread_id": payload["thread_id"],
                    "sources": [],
                    "steps": [{"name": "plan"}],
                },
            )
            return

        self._write_json(
            200,
            {
                "response": "Nike is the sports shop in ICONSIAM.",
                "thread_id": payload["thread_id"],
                "sources": [
                    {
                        "id": "nike-source",
                        "score": 0.99,
                        "metadata": {"shop_name": "Nike", "mall_name": "ICONSIAM"},
                        "text": "Nike | Sports | ICONSIAM",
                    }
                ],
                "steps": [{"name": "plan"}, {"name": "retrieve"}],
            },
        )

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _write_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def test_run_eval_cli_external_api_writes_outputs(tmp_path: Path) -> None:
    """Run the CLI against a local HTTP API and verify persisted artifacts."""
    dataset = tmp_path / "cases.yaml"
    dataset.write_text(
        """
name: mall_chatbot_eval_integration
cases:
  - id: nike
    query: Which sports shop is in Icon Siam?
    expectations:
      required_source_shop_names: [Nike]
      forbidden_source_shop_names: [Adidas]
      response_contains_any: [Nike]
  - id: japanese
    query: Where can I find a Japanese restaurant?
    expectations:
      unavailable: true
""",
        encoding="utf-8",
    )
    output_dir = tmp_path / "outputs"

    server = ThreadingHTTPServer(("127.0.0.1", 0), _EvalApiHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        result = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "run_eval.py"),
                "mall_chatbot",
                "--dataset",
                str(dataset),
                "--base-url",
                f"http://127.0.0.1:{server.server_port}",
                "--output-dir",
                str(output_dir),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=30,
        )
    finally:
        server.shutdown()
        server.server_close()

    assert result.returncode == 0, result.stdout + result.stderr

    results_path = output_dir / "mall_chatbot_results.json"
    summary_path = output_dir / "mall_chatbot_summary.csv"
    assert results_path.exists()
    assert summary_path.exists()

    results = json.loads(results_path.read_text(encoding="utf-8"))
    assert results["passed"] == 2
    assert results["failed"] == 0
    assert "nike" in summary_path.read_text(encoding="utf-8")


def test_run_eval_cli_returns_nonzero_for_failed_rubric(tmp_path: Path) -> None:
    """The CLI must fail when a business rubric fails, not just write artifacts."""
    dataset = tmp_path / "cases.yaml"
    dataset.write_text(
        """
name: mall_chatbot_eval_failure
cases:
  - id: nike_wrong_mall
    query: Which sports shop is in Icon Siam?
    expectations:
      required_source_shop_names: [Nike]
      required_source_metadata:
        Nike: {mall_name: Siam Center}
      required_steps: [plan, retrieve]
      required_plan_fields:
        filters: {mall_name: ICONSIAM, category: Sports}
""",
        encoding="utf-8",
    )
    output_dir = tmp_path / "outputs"

    server = ThreadingHTTPServer(("127.0.0.1", 0), _EvalApiHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        result = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "run_eval.py"),
                "mall_chatbot",
                "--dataset",
                str(dataset),
                "--base-url",
                f"http://127.0.0.1:{server.server_port}",
                "--output-dir",
                str(output_dir),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=30,
        )
    finally:
        server.shutdown()
        server.server_close()

    assert result.returncode == 1

    results = json.loads(
        (output_dir / "mall_chatbot_results.json").read_text(encoding="utf-8")
    )
    failed_checks = {
        check["name"]
        for check in results["results"][0]["turns"][0]["checks"]
        if not check["passed"]
    }
    assert "required_source_metadata" in failed_checks
    assert "required_plan_fields" in failed_checks

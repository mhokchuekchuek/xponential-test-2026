"""Unit tests for the evaluation dataset loader (single-turn, multi-turn, dirs)."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from evaluation.loader import load_dataset


class TestLoaderSingleTurn(unittest.TestCase):
    def test_single_turn_case_has_one_turn(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "cases.yaml"
            path.write_text(
                """
name: s
cases:
  - id: c1
    query: hi
    expectations:
      expected_status: 200
      response_contains_any: [hi]
""",
                encoding="utf-8",
            )
            dataset = load_dataset(path)

        case = dataset.cases[0]
        self.assertFalse(case.is_multi_turn)
        self.assertEqual(len(case.turns), 1)
        self.assertEqual(case.query, "hi")
        self.assertEqual(case.expectations["response_contains_any"], ["hi"])

    def test_inline_expectation_keys_are_hoisted(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "cases.yaml"
            path.write_text(
                """
name: s
cases:
  - id: c1
    query: q
    unavailable: true
""",
                encoding="utf-8",
            )
            dataset = load_dataset(path)
        self.assertTrue(dataset.cases[0].expectations["unavailable"])


class TestLoaderMultiTurn(unittest.TestCase):
    def test_turns_share_case_thread_id(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "cases.yaml"
            path.write_text(
                """
name: m
cases:
  - id: mt
    thread_id: shared
    turns:
      - query: first
        expectations:
          expected_source_count: 4
      - query: which of those?
        expectations:
          expected_source_count: 1
""",
                encoding="utf-8",
            )
            dataset = load_dataset(path)

        case = dataset.cases[0]
        self.assertTrue(case.is_multi_turn)
        self.assertEqual(case.thread_id, "shared")
        self.assertEqual([turn.query for turn in case.turns], ["first", "which of those?"])
        self.assertEqual(case.turns[1].expectations["expected_source_count"], 1)

    def test_missing_query_and_turns_raises(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "cases.yaml"
            path.write_text(
                "name: x\ncases:\n  - id: bad\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "missing query or turns"):
                load_dataset(path)


class TestLoaderDirectory(unittest.TestCase):
    def test_directory_merges_fixtures_and_categorizes(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "fixtures.yaml").write_text(
                "name: d\nfixtures:\n  shops:\n    - shop_name: Nike\n",
                encoding="utf-8",
            )
            (root / "single_turn").mkdir()
            (root / "single_turn" / "a.yaml").write_text(
                "name: a\ncases:\n  - id: s1\n    query: q\n",
                encoding="utf-8",
            )
            (root / "multi_turn").mkdir()
            (root / "multi_turn" / "b.yaml").write_text(
                """
name: b
cases:
  - id: m1
    turns:
      - query: q1
      - query: q2
""",
                encoding="utf-8",
            )
            dataset = load_dataset(root)

        self.assertEqual(len(dataset.fixtures["shops"]), 1)
        by_id = {case.id: case for case in dataset.cases}
        self.assertEqual(by_id["s1"].category, "single_turn")
        self.assertEqual(by_id["m1"].category, "multi_turn")
        self.assertTrue(by_id["m1"].is_multi_turn)


if __name__ == "__main__":
    unittest.main()

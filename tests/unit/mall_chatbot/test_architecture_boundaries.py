"""Architecture boundary tests for mall chatbot runtime code."""

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
MALL_CHATBOT_SRC = ROOT / "src" / "mall_chatbot"


class TestMallChatbotBoundaries(unittest.TestCase):
    def test_runtime_does_not_import_evaluation_layer(self) -> None:
        offenders = []
        for path in MALL_CHATBOT_SRC.rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        if _is_evaluation_module(alias.name):
                            offenders.append((path, alias.name))
                elif isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    if _is_evaluation_module(module):
                        offenders.append((path, module))
                elif isinstance(node, ast.Call):
                    imported = _dynamic_import_target(node)
                    if imported and _is_evaluation_module(imported):
                        offenders.append((path, imported))

        self.assertEqual(offenders, [])


def _is_evaluation_module(module: str) -> bool:
    return module == "evaluation" or module.startswith("evaluation.")


def _dynamic_import_target(node: ast.Call) -> str | None:
    if not node.args or not isinstance(node.args[0], ast.Constant):
        return None
    if not isinstance(node.args[0].value, str):
        return None

    if isinstance(node.func, ast.Name) and node.func.id == "__import__":
        return node.args[0].value
    if isinstance(node.func, ast.Attribute) and node.func.attr == "import_module":
        return node.args[0].value
    return None


if __name__ == "__main__":
    unittest.main()

"""Check internal imports without loading application dependencies."""

import ast
from importlib.util import resolve_name
from pathlib import Path
import unittest


PACKAGE = Path(__file__).resolve().parents[1] / "src" / "rag_assistant"
LAYERS = ("infrastructure", "business", "services")


def imports(source, package):
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name
        elif isinstance(node, ast.ImportFrom):
            module = resolve_name("." * node.level + (node.module or ""), package)
            for alias in node.names:
                yield f"{module}.{alias.name}"


class ArchitectureTests(unittest.TestCase):
    def test_layer_dependencies(self):
        for layer in LAYERS:
            folder = PACKAGE / layer
            self.assertTrue((folder / "__init__.py").is_file())
            forbidden = LAYERS[LAYERS.index(layer) + 1:]
            for path in folder.rglob("*.py"):
                package = ".".join(path.parent.relative_to(PACKAGE.parent).parts)
                for target in imports(path.read_text(encoding="utf8"), package):
                    parts = target.split(".")
                    if parts[0] == PACKAGE.name and len(parts) > 1:
                        self.assertNotIn(parts[1], forbidden, f"{path} imports {target}")

    def test_import_forms(self):
        source = """
import rag_assistant.services.api as api
from rag_assistant import business
from ...services import worker
"""
        self.assertEqual(
            list(imports(source, "rag_assistant.infrastructure.config")),
            ["rag_assistant.services.api", "rag_assistant.business",
             "rag_assistant.services.worker"],
        )

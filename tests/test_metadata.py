"""Plugin metadata and entry-point tests (no Qt required)."""

import ast
from pathlib import Path

ROOT = Path(__file__).parent.parent
INIT = ROOT / "molpro_input_generator" / "__init__.py"


def _metadata():
    tree = ast.parse(INIT.read_text(encoding="utf-8"))
    values = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and target.id.startswith("PLUGIN_"):
                values[target.id] = ast.literal_eval(node.value)
    return values


def test_metadata_values():
    meta = _metadata()
    assert meta["PLUGIN_NAME"] == "Molpro Input Generator"
    assert meta["PLUGIN_VERSION"] == "0.1.6"
    assert meta["PLUGIN_SUPPORTED_PYTHON_VERSION"] == ">=3.9"
    assert meta["PLUGIN_AUTHOR"] == "HiroYokoyama"
    assert meta["PLUGIN_SUPPORTED_MOLEDITPY_VERSION"] == ">=5.0.0, <6.0.0"
    assert meta["PLUGIN_DESCRIPTION"] == (
        "Generates input files for Molpro quantum chemistry calculations."
    )
    # Registry tag alignment: the quantum-chemistry input generators
    # uniformly carry ["DFT", "Generator"], in that order.
    assert meta["PLUGIN_TAGS"] == ["DFT", "Generator"]
    # House metadata set (non-Pro generators): other registry-only
    # fields such as dependencies/license live in plugins.json, not in
    # the module.
    assert set(meta) == {
        "PLUGIN_NAME",
        "PLUGIN_VERSION",
        "PLUGIN_SUPPORTED_MOLEDITPY_VERSION",
        "PLUGIN_SUPPORTED_PYTHON_VERSION",
        "PLUGIN_AUTHOR",
        "PLUGIN_DESCRIPTION",
        "PLUGIN_TAGS",
    }
    # One-name rule: package folder name is the registry id.
    assert INIT.parent.name == "molpro_input_generator"


def test_entry_points_exist():
    tree = ast.parse(INIT.read_text(encoding="utf-8"))
    functions = {node.name for node in tree.body
                 if isinstance(node, ast.FunctionDef)}
    assert "initialize" in functions
    assert "run" in functions


def test_generator_module_has_no_qt_import():
    source = (ROOT / "molpro_input_generator" / "generator.py").read_text(
        encoding="utf-8")
    assert "PySide6" not in source
    assert "PyQt" not in source

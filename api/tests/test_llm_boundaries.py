"""Import rules from AGENTS.md, checked by reading the source with `ast`."""

import ast
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "app"
LLM = APP / "llm"


def _imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
    return modules


def test_llm_layer_does_not_import_features() -> None:
    offenders = [
        f"{path.relative_to(APP)}: {module}"
        for path in LLM.rglob("*.py")
        for module in _imported_modules(path)
        if module == "app.features" or module.startswith("app.features.")
    ]
    assert offenders == []


def test_only_the_llm_layer_imports_anthropic() -> None:
    offenders = [
        f"{path.relative_to(APP)}: {module}"
        for path in APP.rglob("*.py")
        if LLM not in path.parents
        for module in _imported_modules(path)
        if module.split(".")[0] == "anthropic"
    ]
    assert offenders == []

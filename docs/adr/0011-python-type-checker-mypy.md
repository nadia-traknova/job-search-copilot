# ADR-0011: Python type checker: mypy (strict) with the Pydantic plugin

- **Status:** Accepted
- **Date:** 2026-12-02

## Context

Python does not check type hints at runtime. The API relies on type hints and Pydantic models at every boundary (ADR-0001), so CI needs a static type checker. The choice affects CI, the editor experience and how Pydantic models are checked.

## Options considered

1. **mypy.** The reference implementation of Python type checking. Pydantic ships an official mypy plugin.
2. **Pyright.** Fast; the engine behind VS Code's Pylance, so the editor and CI could share one checker. Understands Pydantic through `dataclass_transform`, without a plugin, with some known false positives.
3. **ty (Astral).** Very fast, from the makers of uv and Ruff, with built-in Pydantic support. Version 1.0 was released on 2026-12-01; its documentation lists Pydantic limitations, and minor releases may report new errors.

## Decision

mypy in **strict** mode with the **Pydantic plugin** (`init_forbid_extra`, `init_typed`, `warn_required_dynamic_aliases`), configured in `api/pyproject.toml` and run in the `api` CI job.

Reasons: mypy is the reference checker; the official Pydantic plugin types model constructors precisely and understands `BaseSettings`; and it has the widest documentation and ecosystem support.

## Consequences

- Strict mode requires type hints on every function, which is cheap on a new codebase.
- The editor (Pylance) can disagree with CI. Mitigation: the shared VS Code settings run the Mypy Type Checker extension with the project's own mypy and configuration.
- Revisit ty at v1.

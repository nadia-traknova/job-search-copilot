# ADR-0005: Testing strategy

- **Status:** Proposed
- **Date:** 2026-12-02

## Context

The app has two codebases (a Python API and a React frontend) and depends on a paid, non-deterministic LLM. Tests must run on every pull request in CI, quickly, without secrets or API cost, while LLM behavior still needs to be measured.

## Options considered

1. **Layered tests with the LLM faked in CI, and evals run separately** (below).
2. **Call the real model in CI.** Realistic, but slow, flaky, costly, and it would require secrets in CI.
3. **Only end-to-end tests.** High confidence per test, but slow and hard to debug.

## Decision

- **API:** pytest. Unit tests for models, prompt building and services; integration tests through FastAPI's `TestClient` with a **fake LLM client** (ADR-0002).
- **Web:** Vitest with React Testing Library for components and utilities.
- **End-to-end:** one smoke test of the main flow; the tool is chosen when it is written.
- **Evals:** a separate Python script that runs prompts against the real model over a set of cases, scored by code checks and an LLM grader. It costs money per run, so it runs on demand and before any prompt change merges, not on every PR.

## Consequences

- CI stays fast, free and secret-free.
- Fakes can drift from the real API; evals and the smoke test cover that gap.
- Eval cases committed to the repo are synthetic.

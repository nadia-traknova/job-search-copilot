# Job-Search Copilot

An AI copilot for job searching. Paste a job post and get a structured analysis of what the role really asks for, a fit check against your candidate profile, and tailored CV bullet suggestions, all saved to your own account.

## Problem

Job posts are long, inconsistent and often vague about what actually matters. Working out the real must-haves, how well you fit, and which of your experiences to highlight takes time for every single application. The copilot turns a pasted post into a structured, reusable analysis in about half a minute.

## Status

**v0 in progress.** This repository currently contains the project setup: the skeletons of both apps (the frontend in `web/` and the backend in `api/`), tooling, CI and decision records. Features land in small pull requests.

## Stack

- **Frontend (`web/`):** Next.js 16 (App Router), React 19, TypeScript (strict), Tailwind CSS, Vitest
- **Backend (`api/`):** Python 3.14, FastAPI, Pydantic, uv, Ruff, mypy (strict), pytest
- **Data and sign-in:** Supabase (Postgres, Auth, row-level security), planned
- **AI:** the Claude API through the official `anthropic` Python SDK, with structured outputs, planned

## Getting started

### Prerequisites

- [Node.js](https://nodejs.org/) 24
- [uv](https://docs.astral.sh/uv/) (installs the right Python version automatically)

### Run the app

The frontend and the backend are separate servers, so run each in its own terminal, starting from the repository root.

**Backend:**

```bash
cd api
cp .env.example .env   # first time only: then fill in the values (.env is gitignored)
uv sync                # install dependencies
uv run fastapi dev     # start the server: http://127.0.0.1:8000/health, API docs at /docs
```

**Frontend:**

```bash
cd web
npm ci                 # install dependencies
npm run dev            # start the server: http://localhost:3000
```

### Check the code

These are not needed to run the app. CI runs them on every pull request; run them locally before opening one.

| Check | Frontend (in `web/`) | Backend (in `api/`) |
|---|---|---|
| Lint | `npm run lint` | `uv run ruff check` |
| Formatting | `npm run format:check` | `uv run ruff format --check` |
| Fix formatting | `npm run format` | `uv run ruff format` |
| Types | `npm run typecheck` | `uv run mypy` |
| Tests | `npm test` | `uv run pytest` |
| Production build | `npm run build` | n/a |

### Editor (VS Code)

Accept the recommended extensions when prompted (`.vscode/extensions.json`). Run **Python: Select Interpreter** once and choose `api/.venv`, so Ruff and mypy in the editor match CI.

## Architecture

_Placeholder: the diagram will be updated as the pieces land._

```mermaid
flowchart LR
  U[Browser] --> W[Next.js frontend<br/>React + TypeScript]
  W -->|sign-in| SA[Supabase Auth]
  W -->|HTTPS + user's access token| A[FastAPI<br/>auth check + Pydantic validation]
  A --> S[Analysis service]
  S --> PR[Profile repository]
  S --> L[LlmClient protocol]
  L --> AD[Anthropic adapter<br/>anthropic Python SDK<br/>structured output]
  AD -->|HTTPS, server-only key| C[(Claude API)]
  S --> AR[Analyses repository]
  PR --> DB[(Supabase Postgres<br/>RLS on every table)]
  AR --> DB
```

## Decisions

Architecture and library decisions are recorded as ADRs in [`docs/adr/`](docs/adr/README.md).

## How I work with AI

This project is built with [Claude Code](https://claude.com/claude-code), with a clear split of work:

- **Claude Code** writes the scaffolding and plumbing: configuration, tooling, CI, wiring and test scaffolding.
- **The developer** writes the core: the React components, the Pydantic models, the prompts and the FastAPI routes.
- **Every change** goes through a reviewed pull request that must pass CI (lint, format, type checks, tests and build) before it is merged.

Built to deepen my React and Python skills on a real product.

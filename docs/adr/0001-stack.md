# ADR-0001: Stack: Next.js frontend, Python (FastAPI) backend, Supabase, Claude API

- **Status:** Accepted
- **Date:** 2026-11-24

## Context

The Job-Search Copilot is a web app: a user pastes a job post and gets a structured analysis, a fit check against their profile and tailored CV bullets, saved to their own account. It needs a web UI, sign-in, a relational database with per-user data isolation, and calls to a large language model with structured output.

The main open question was where the business logic, AI calls and data access should live.

## Options considered

1. **Everything in Next.js (TypeScript).** One service and one toolchain.
2. **A separate Python API (FastAPI), with Next.js as the frontend only** (below). Two services, but the backend sits in the main ecosystem for LLM work.

## Decision

- **Frontend (`web/`):** Next.js 16 (App Router) with React 19 and TypeScript in strict mode. It is the UI only and calls the API through a typed client.
- **Backend (`api/`):** Python with **FastAPI** and **Pydantic**, managed with **uv**. It holds all business logic, LLM calls and data access.
- **Contract between them:** FastAPI's OpenAPI schema. Frontend types are generated from it.
- **Data and sign-in:** Supabase: Postgres, Supabase Auth, and row-level security (RLS).
- **AI:** the Claude API, using structured outputs.

Reasons for a Python backend:

- Python is the main ecosystem for LLM tooling and evaluation; the eval runner and the API share one language and one set of models.
- Pydantic gives one typed, validated model per boundary: LLM structured output, request and response bodies, settings and JSON columns.
- FastAPI generates the OpenAPI schema from those models, so the frontend client is typed without hand-written duplicates.

## Consequences

- One mainstream React framework for routing, layouts and builds.
- Supabase provides Postgres, auth and RLS without running our own database server.
- Two services to run, deploy and monitor (hosting will be decided in ADR-0007).
- Two toolchains (npm and uv), each with its own CI job.
- The frontend–API contract must be maintained; breaking changes are marked in commit messages and the client is regenerated.

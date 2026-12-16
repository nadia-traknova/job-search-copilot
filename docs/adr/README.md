# Architecture Decision Records

An ADR is a short note that records one architecture or library decision: the context, the options, what was chosen and what it costs. ADRs stop the project from re-deciding settled questions and let a newcomer see *why* the code looks the way it does.

## How to add one

1. Copy [`template.md`](template.md) to `NNNN-short-title.md`, using the next free number.
2. Fill it in and open a PR (`docs: add ADR-NNNN <title>`).
3. Once accepted, an ADR is not rewritten. A changed decision gets a new ADR that supersedes the old one, and the old one's status is updated to point to it.

## Index

| ADR | Decision | Status |
|---|---|---|
| [0001](0001-stack.md) | Stack: Next.js frontend, Python (FastAPI) backend, Supabase, Claude API | Accepted |
| [0002](0002-llm-access-via-anthropic-sdk.md) | LLM access through the official `anthropic` Python SDK behind a thin `LlmClient` protocol | Proposed |
| [0003](0003-candidate-profile-not-cv-file.md) | A curated candidate profile instead of the CV file; data minimization | Accepted |
| [0004](0004-untrusted-content-policy.md) | Untrusted-content policy for job posts and CV text | Proposed |
| [0005](0005-testing-strategy.md) | Testing: pytest and Vitest, a fake LLM client, one E2E smoke test, paid evals as a separate script | Proposed |
| [0006](0006-styling-tailwind.md) | Styling with Tailwind CSS; component kit decided later | Styling accepted; kit open |
| 0007 | Hosting for the frontend and the API | Planned |
| 0008 | Model choice, based on eval results | Planned |
| [0009](0009-multi-user-invite-only-beta.md) | Multi-user data model from day 1; invite-only beta after v0 | Proposed |
| [0010](0010-profile-from-pasted-cv-text.md) | Fill in the profile from pasted CV text; never stored | Accepted |
| [0011](0011-python-type-checker-mypy.md) | Python type checker: mypy (strict) with the Pydantic plugin | Accepted |

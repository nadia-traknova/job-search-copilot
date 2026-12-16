# ADR-0003: A curated candidate profile instead of the CV file

- **Status:** Accepted. Refined by [ADR-0010](0010-profile-from-pasted-cv-text.md).
- **Date:** 2026-11-29

## Context

To check how well a user fits a job post, the model needs a description of the user's background: it only knows what is in the request. The question is what form that description takes and how much personal data it carries.

## Options considered

1. **No fit check in v0.** Simplest, but drops the most useful part of the product.
2. **A candidate profile.** A profile page in the app: headline, skills with years, domains, 6–10 experience highlights, target role types, and work-model and commute constraints. It has no fields for name, phone, email, address, ID number, salary or referees.
3. **Upload the CV file.** Parse .docx or .pdf and send it. Requires parsing work, sends more personal data, and ties the app to document formats.

## Decision

Option 2: a curated candidate profile is the product entity used for fit checks.

## Consequences

- **Data minimization:** the app collects and sends to the model only what the feature needs. Anthropic's API documentation says API data is not used for training without permission; retention can be up to 30 days, so personal data stays out of prompts regardless.
- Each analysis stores a snapshot of the profile it used, so results stay reproducible after the profile changes.
- A structured profile gives the model cleaner input than raw CV prose and is easy to version.
- The public repository contains only a fictional sample profile (seed data), so anyone can run the app, tests and evals without real personal data.
- Filling in the profile is extra effort for the user; ADR-0010 adds a draft-from-pasted-CV-text import.

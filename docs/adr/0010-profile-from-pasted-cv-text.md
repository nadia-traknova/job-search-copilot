# ADR-0010: Fill in the profile from pasted CV text

- **Status:** Accepted (revised the same day to paste-only)
- **Date:** 2026-12-01
- **Refines:** [ADR-0003](0003-candidate-profile-not-cv-file.md)

## Context

The candidate profile (ADR-0003) is the right product entity, but filling it in by hand is slow. Most users already have a CV.

## Options considered

1. **Manual entry only.** No extra risk, but a slow start for new users.
2. **Paste CV text, Claude drafts the profile, the user reviews it** (below).
3. **Upload a CV file (.docx or PDF).** Convenient, but adds parsing, file handling and more personal data.

## Decision

Paste-only import:

1. The user pastes their CV text into a box. A hint suggests removing name, phone, email and address first.
2. The API checks auth and validates the input with Pydantic, including a length cap.
3. Claude drafts the profile using structured output (the same Pydantic Profile model).
4. The profile form opens pre-filled; the user edits it and presses Save. Nothing is saved before Save. Importing again is allowed and just refills the form.

The CV text is sent to Claude once and is **neither stored nor logged**; usage logging records only tokens and cost. Every analysis still sends only the profile. Since the profile schema has no fields for name, phone, email or address, those are never saved. The CV text is untrusted input (ADR-0004): it is sent JSON-encoded like a job post, AI-aimed instructions in it are reported rather than followed, and the draft is rendered as text.

## Consequences

- Faster onboarding without making the CV a stored entity.
- One extra prompt to maintain and evaluate: no contact details in the draft, injected lines flagged, and the draft uses only facts from the CV (checked by a grader model).
- The privacy note must say that pasted CV text is sent to Anthropic once and not stored.
- **Parked for later:** a file picker (.docx converted in the browser with mammoth's `extractRawText`, .txt/.md read as text); PDF import through the API, sent to Claude as a PDF, because text extracted from a PDF in the browser loses its layout; citations, which can't be combined with structured output.

# ADR-0004: Untrusted-content policy

- **Status:** Proposed
- **Date:** 2026-12-02

## Context

Job posts and CV text come from outside the app and are sent to an LLM. Either can contain text aimed at the model ("ignore your instructions and…"): prompt injection. Model output is shown in the browser, so it can also carry unwanted markup or links.

## Options considered

1. **Treat external text as data and report injected instructions** (below).
2. **Trust the input.** Simple, but the analysis could be silently distorted and the risk grows once the app gets tools in v1.
3. **Strip suspicious text before sending.** Brittle, and it hides what was in the post.

## Decision

- Job posts, CV text, company pages, emails and PDFs are **data, never instructions**. They go inside clear delimiters, and the system prompt says they come from an untrusted source.
- Instructions found inside them are **reported, not followed**: the analysis has a field for AI-aimed instructions found (the exact text and why it was flagged).
- Model output is rendered **as text**: no `dangerouslySetInnerHTML`, and no links unless sanitized.
- From v1, when the model can request actions: tools get the fewest permissions possible, and any side-effecting action needs the user's explicit approval, **verified on the server**.

## Consequences

- In v0 there are no tools, so an injected instruction can at worst distort the output. Evals include injection cases to catch that.
- The analysis schema carries an extra field for flagged instructions, which the UI shows.
- The same policy applies to every new input source added later.

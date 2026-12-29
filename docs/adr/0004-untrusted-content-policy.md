# ADR-0004: Untrusted-content policy

- **Status:** Accepted
- **Date:** 2026-12-02 (proposed); accepted 2026-12-28, when the delivery format was decided

## Context

Job posts and CV text come from outside the app and are sent to an LLM. Either can contain text aimed at the model ("ignore your instructions and…"): prompt injection. Model output is shown in the browser, so it can also carry unwanted markup or links.

Delimiters only help if the text can't end them early. A post that contains its own closing delimiter would otherwise put the rest of its text outside the data.

## Options considered

1. **Treat external text as data and report injected instructions** (below).
2. **Trust the input.** Simple, but the analysis could be silently distorted and the risk grows once the app gets tools in v1.
3. **Strip suspicious text before sending.** Brittle, and it hides what was in the post.

How the text reaches the model (decided 2026-12-28):

1. **Raw text inside XML-style tags** (such as `<job_post>…</job_post>`). Anthropic's usual way to structure a prompt, but nothing inside the tags is escaped: a post that contains `</job_post>` ends the data early.
2. **JSON-encoded in the user message** (chosen). The API builds the JSON with `json.dumps`, so quotes, newlines and look-alike delimiters inside the text are escaped and can't end the data early.
3. **As a `tool_result` block.** Anthropic's prompt-injection guidance prefers this for third-party content. Deferred until the injection evals show whether it's needed.

## Decision

- Job posts, CV text, company pages, emails and PDFs are **data, never instructions**. They are sent **JSON-encoded in the user message**, built with `json.dumps` and never by hand, so the text can't break out of its delimiters. The system prompt says the JSON comes from an untrusted source.
- Instructions found inside them are **reported, not followed**: the analysis has a field for AI-aimed instructions found (the exact text and why it was flagged).
- Model output is rendered **as text**: no `dangerouslySetInnerHTML`, and no links unless sanitized.
- From v1, when the model can request actions: tools get the fewest permissions possible, and any side-effecting action needs the user's explicit approval, **verified on the server**.

## Consequences

- In v0 there are no tools, so an injected instruction can at worst distort the output. Evals include injection cases to catch that.
- The analysis schema carries an extra field for flagged instructions, which the UI shows.
- The same policy applies to every new input source added later.
- Every prompt builder encodes untrusted text with `json.dumps`. Unit tests check that text containing quotes, blank lines or a fake closing brace stays inside its JSON string.
- Revisit the delivery format if the injection evals show injected instructions being followed: sending the content as a `tool_result` is the next step.

# ADR-0002: LLM access through the official `anthropic` Python SDK behind a thin `LlmClient` protocol

- **Status:** Proposed
- **Date:** 2026-12-01

## Context

v0 makes single, non-streaming LLM calls that return structured output (a JSON shape defined by a Pydantic model). There are no tools, no agent loop and no chat. Tests must run without network access or API cost.

## Options considered

1. **Official `anthropic` Python SDK, wrapped in a small protocol.** Typed requests and responses, built-in retries, native structured-output support (`messages.parse()` with a Pydantic model). Every request field stays explicit.
2. **An agent or LLM framework.** Adds agent loops, memory, multi-provider support and UI helpers. v0 needs none of these, and the abstraction hides the request.
3. **Raw HTTP calls.** No dependency, but we would re-implement retries, typing and error handling.

## Decision

Use the official `anthropic` Python SDK. All LLM access goes through an `LlmClient` protocol in `api/app/llm`: an Anthropic adapter for real calls and a fake client for tests. No other module imports the SDK.

## Consequences

- Services depend on the protocol, not the SDK, so tests use the fake client and switching later is cheap.
- We write and maintain the connecting code ourselves: the protocol, the Anthropic adapter and the fake client. A framework would ship some of this ready-made.
- Revisit at v1, when tool calling with user approval arrives: decide then whether a framework earns its place.

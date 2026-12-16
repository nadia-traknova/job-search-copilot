# ADR-0009: Multi-user data model from day 1; invite-only beta after v0

- **Status:** Proposed
- **Date:** 2026-11-29

## Context

v0 starts with one user, but a small invite-only beta is planned after v0. Adding user ownership and access rules to an existing schema later means migrating data and auditing every query. Each analysis also spends API credit, so open sign-up would let anyone run up costs.

## Options considered

1. **Single-user schema now, multi-user later.** Less work today; a risky migration later.
2. **Multi-user schema from day 1, with sign-up restricted to invitations** (below).
3. **Open public sign-up.** Not needed, and it exposes API spend.

## Decision

- Every row has an owner (`user_id`), and **row-level security (RLS) is enabled on every table**, so a user can only read and write their own rows.
- The API acts as the signed-in user, so RLS applies to every request. The service-role key is never used in request paths.
- **Public sign-up is off**; users join by invitation only, sent from the server.
- Invited users get a **per-person daily limit** on analyses.

## Consequences

- No data migration is needed when the beta starts.
- Every new table needs an RLS policy and tests for it.
- Invitations and limits are extra work before the beta starts.

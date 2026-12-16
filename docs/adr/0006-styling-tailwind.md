# ADR-0006: Styling with Tailwind CSS

- **Status:** Styling accepted. Component kit open.
- **Date:** 2026-12-01

## Context

The frontend needs a styling approach from the first screen. A full design system is out of scope for v0.

## Options considered

1. **Tailwind CSS.** Utility classes, create-next-app's default, no separate stylesheet per component.
2. **CSS Modules.** Scoped plain CSS; more files and naming to manage.
3. **A component kit from the start.** Faster screens, but a larger dependency chosen before any real UI exists.

## Decision

Use Tailwind CSS (v4), as set up by create-next-app. Class order is normalized by `prettier-plugin-tailwindcss`. The component kit, if any, is chosen with the first real UI, after checking current documentation.

## Consequences

- No custom CSS architecture to maintain.
- Long class lists in markup; the Prettier plugin keeps them in a consistent order.
- A follow-up decision (a new ADR) is needed for the component kit.

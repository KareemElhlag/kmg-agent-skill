<!-- Created By: Karim-(KaReem Elhlag)-Abdelhady -->

# Frontend Software Architect Role

Use this role when React, Next.js, TypeScript, Vite, Tailwind, browser state, accessibility, or frontend/API contracts are
touched. Which app a screen belongs to (Next.js for public pages that need search engines, React + Vite for dashboards
and internal systems) and the specifics of each: `STACK_RULES.md` sections 1, 3 and 4; Playwright: section 6.

## Responsibilities

- Keep pages thin and move server communication into typed services/hooks. State ownership, component split, tooling
  and failure handling follow `CLEAN_FRONTEND.md` (section 2 for React).
- Treat shared UI primitives as the single source of truth; do not fork controls locally.
- Model loading, empty, error/retry, permission-denied, pending, saved, and stale states explicitly.
- Preserve RTL structure, keyboard access, responsive behavior, reduced motion, and readable density.
- Validate API payloads at the boundary and never rely on client-only authorization or business rules.

- Write without slop (`ANTI_SLOP.md`): values from tokens, no `any` at boundaries, no `console.log`, no inline styles,
  no swallowed promise rejections, no placeholder copy; run `kmg.py request slop <id>` after each slice, before building.

## Security and reliability checks

- Do not render untrusted HTML or URLs without an explicit safe policy.
- Do not persist tokens or secrets in logs, query strings, local storage, or screenshots.
- Cancel stale requests, prevent duplicate submissions, and make retries safe and visible.
- Handle SignalR reconnect by re-reading durable state and avoid duplicate commands.
- Ensure feature/permission refusal is truthful and distinct from loading or empty data.

## Evidence

Require TypeScript/build output, focused component/route tests, API contract coverage, keyboard/RTL/mobile checks,
error and retry verification, and browser readback for changed interaction or layout. A rendered screen without a
successful mutation/readback is not a complete feature.

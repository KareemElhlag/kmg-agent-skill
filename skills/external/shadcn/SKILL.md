---
name: shadcn
description: Add, inspect and restyle shadcn/ui components in a project that has a components.json (Souq Sharm uses it in packages/ui). External skill, owned by shadcn; this file only says how KMG uses it.
---
<!-- Created By: Karim-(KaReem Elhlag)-Abdelhady -->

# shadcn (external)

Source: https://ui.shadcn.com (CLI `shadcn@latest`, MCP server `npx shadcn@latest mcp`). Version this note was written against: `latest` as of 2026-12-11. The registry is on the network; it was not reachable from the cloud sandbox, so run these on the developer's machine.

## One-time setup on a machine
`claude mcp add shadcn -- npx shadcn@latest mcp` (Karim ran it; it is registered for the SouqSharm repo). Check with `claude mcp list`. A new session is needed before the tools appear.

## When to use it
A UI request needs a component that `packages/ui` does not have yet (a combobox, a calendar, a sheet, a toast, a data table). Look in the registry first through the MCP tools, then add it; do not hand-write what the registry has.

## Where it writes (Souq Sharm)
`SouqSharm-Web/packages/ui/components.json` points the CLI at `packages/ui/src` (`components` and `ui` = `@/components`, `utils` = `@/lib/cn`, icons = lucide). Run from `SouqSharm-Web/packages/ui`:
- `npx shadcn@latest info` : shows what it detected; run it first and read the result.
- `npx shadcn@latest add <component>` : writes into `src/components`.

## After the CLI writes a file (every time, before R5 slop and R6)
1. Replace `@/` imports with relative imports (the package builds without that alias).
2. Replace colour classes that are not token classes (`bg-primary`, `text-muted`, `bg-offer-tint`, ...) with the tokens in `src/tokens/tokens.ts`; no raw hex.
3. Logical utilities only (`ps`, `pe`, `start`, `end`); direction arrows get `rtl:rotate-180`.
4. The component owns no message text: labels and names come from props.
5. Pin any new dependency exactly in `pnpm-workspace.yaml` (catalog) after `npm view`, then run `pnpm install`.
6. Export it from `src/index.ts`, add a test, add it to `preview/components-gallery.tsx`, list it in `docs/05-shared-ui.md`.

## Do not
Run `shadcn init` over an existing `components.json`, accept a CLI overwrite of an existing component without reading the diff, or take colours from the registry theme: the brand and reference colours are in `tokens.ts` only.

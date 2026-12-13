<!-- Created By: Karim-(KaReem Elhlag)-Abdelhady -->
# Clean frontend code

Load with `roles/frontend-architect.md` or `roles/flutter-dart-architect.md` when screens, components or client state
change. Section 1 applies to every stack; section 2 only to React. States and copy are specified in `UI_UX_WORKFLOW.md`;
what not to write is in `ANTI_SLOP.md`. A repository that already chose other tools keeps them: record the trade-off
before changing direction (`SKILL.md`, role routing). Section 2 holds for React + Vite apps and inside Next.js client
components; what is specific to Vite, Next.js and Flutter is in `STACK_RULES.md` sections 3 to 5.

## 1. Principles (any language, any framework)

1. **One source of truth per value.** Server data lives in the data layer's cache, a form draft in the form, a filter
   in the URL, a toggle in its component. Keep state as close as possible to where it is used.
2. **Saved data and drafts are different things.** Edits happen in a draft; saved data changes only after the server
   confirms. Never edit the cached server copy in place.
3. **Derive, do not store.** Totals, counts, "is dirty", filtered lists are computed from their source on render, not
   kept as second copies that drift.
4. **Small, focused components.** Separate layout (how it looks), behavior (what happens) and data access (where data
   comes from). Extract shared logic when it removes duplication that exists today (`ANTI_SLOP.md` section 2).
5. **Tools do the policing.** Type checks where the stack has them, a linter for code rules, a formatter for style, all
   run in CI and the pre-commit hook. External input (API responses, URL params, storage, forms) is validated at runtime
   at the boundary: types do not survive the network.
6. **Every state is explicit** (loading, empty, error, success; the full list is in `UI_UX_WORKFLOW.md` section 1). Three
   failures stay apart: a **request failure** (show the cause, offer retry), **invalid input** (show it at the field), a
   **rendering crash** (contain it to its section, report it). Never merge them into one generic error.

## 2. React

**State: where each kind lives**

| Kind | Tool |
|---|---|
| simple local UI state (open, selected tab) | `useState` |
| related transitions of one piece of state | `useReducer` |
| API data, caching, refetch, invalidation after a mutation | TanStack Query |
| form drafts and validation | React Hook Form + Zod (the Zod schema also validates API payloads at the boundary) |
| shareable filters, sort, pagination | React Router search params |
| shared values that change rarely (theme, locale, current user) | Context |
| shared client state that truly needs a store | Zustand, only then; never a copy of query data |

**Reuse.** Behavior goes into focused custom hooks named `useX` (`useProductFilters`); hooks are called only at the top
level of components and hooks. Pure calculations are plain functions (testable without React). Reusable UI such as
`Card` or `Modal` composes through `children` or named slots, not through growing lists of boolean props.

**Tooling.** TypeScript `strict: true`; ESLint with the React Hooks rules (`rules-of-hooks`, `exhaustive-deps`);
Prettier. Keep one shared config across the organisation's React apps where practical, so a rule means the same in every repo.

**Failures.**
- API failures go through the query or mutation error state, with retry where the operation is safe to repeat (reads,
  idempotent writes); the message names what failed and the next step.
- Error Boundaries wrap meaningful sections (a chart, a table, a side panel), so one render crash does not take down the
  whole dashboard; the fallback says which section failed and offers a reload of that section.
- Form errors sit next to their fields (from the Zod schema); server validation errors are mapped back to the same fields.

## 3. Example: product list screen

A product list with filters, a "low stock" badge and an edit drawer.

| Value | Lives in | Why |
|---|---|---|
| page, search, category | URL search params | a shared link opens the same view; back button works |
| product rows | query `['products', params]` | server data: cached, refetched, invalidated after a save |
| low-stock count | computed from the rows | derived: no second copy |
| drawer open + selected id | `useState` in the screen | local UI state |
| edited product | React Hook Form draft, Zod schema | a draft until the save succeeds |
| save | mutation; on success invalidate `['products']` | the cache stays the single source of truth |
| theme, locale | Context | shared and rarely changing |
| table render crash | Error Boundary around the table | the filters and header stay usable |

In another stack the same table holds with its own tools (Flutter: the screen's state holder for the draft, a
repository cache for server data, route parameters for filters).

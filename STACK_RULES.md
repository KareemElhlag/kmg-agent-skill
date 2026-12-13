<!-- Created By: Karim-(KaReem Elhlag)-Abdelhady -->
# Stack rules: .NET + PostgreSQL, React + Vite, Next.js, Flutter, tests, CI

Read only the section of the stack you touch (`TEAM_WORKFLOW.md` section 3 lists them per role). The principles stay in
`CLEAN_FRONTEND.md`, `PLAYBOOK.md` §3 and the role files; this file adds what is specific to each tool.

**Status of these rules.** They are the default stack profile and its conventions, adopted as team decisions. They are not
yet anchored to a recorded defect, so they are not enforced by `kmg.py` unless `CHECKS.md` says so. A repository that
already chose differently records its own decision in `.kmg/team.md` or `.kmg/architecture.md` and keeps it.

## 1. Which tool for which surface

| Surface | Use | Why |
|---|---|---|
| Public pages that must be found by search engines (landing, pricing, public catalog, articles) | **Next.js** (App Router) | the server sends finished HTML that crawlers read, with per-page metadata |
| Dashboards, admin panels, internal systems, anything behind sign-in | **React + Vite** (single-page app) | search engines never see these pages; no rendering server to run; faster builds |
| Mobile apps | **Flutter** | one code base for Android and iOS |
| API and business logic | **.NET 8 Web API**, Clean Architecture, EF Core, **PostgreSQL** | |

- A page behind sign-in is never a reason to choose Next.js.
- The public site and the dashboard are separate apps. They share a typed API client and the design tokens (a shared
  package or a client generated from the API's OpenAPI document), not one code base.
- Business rules live in the API. Web and mobile clients validate input for the user's sake; the server validates again.

## 2. .NET 8 + EF Core + PostgreSQL (`backend`)

Base: `roles/dotnet-architect.md`, `PLAYBOOK.md` §3. PostgreSQL specifics:

1. **Provider in Infrastructure only.** `Npgsql.EntityFrameworkCore.PostgreSQL` is referenced by Infrastructure; the
   default layer rules already refuse `Npgsql*` in Domain, Application and API.
2. **Instants are `timestamp with time zone`, written as UTC from `IClock`.** Npgsql refuses a non-UTC `DateTime` for
   that column type; do not switch on the legacy timestamp behavior to silence it.
3. **Money is `numeric` with explicit precision** (`HasPrecision`), never `double`, `real` or PostgreSQL's `money` type
   (its output depends on the server's locale setting).
4. **Naming is decided before the first migration** (the project's convention, or snake_case through a naming
   convention package). Changing it later renames every table and column.
5. **Optimistic concurrency** uses the `xmin` system column (a `uint` property marked as row version) where a row can be
   edited by two users at once.
6. **Case-insensitive search** uses `EF.Functions.ILike` or a `citext` column, not `ToLower()` on both sides, which
   prevents index use on large tables.
7. **Migrations:** one per schema-changing request; for FEATURE and above the generated SQL (`dotnet ef migrations script`)
   is read in review; an applied migration is never edited.
8. **Integration tests run against real PostgreSQL** (Testcontainers), not the EF InMemory provider, which has no
   transactions, constraints or PostgreSQL functions.
9. The connection string comes from the environment or a secret store; only `appsettings.Development.json` may hold a
   local placeholder.

## 3. React + Vite: dashboards and internal systems (`frontend`)

Base: `CLEAN_FRONTEND.md` sections 1 and 2 apply in full. Vite specifics:

1. **Only `VITE_`-prefixed variables reach the browser, and every one of them is public.** No keys, secrets or private
   URLs in them; anything secret stays in the API.
2. **The build does not type-check.** CI runs `tsc --noEmit` (or `tsc -b`) before `vite build`.
3. **Routes are split per section** (lazy routes), so the first load of a large dashboard stays small.
4. **Deep links work after a refresh:** the static server falls back to `index.html` for app routes (`devops`, section 7).
5. **RTL:** the `dir` and `lang` of `<html>` follow the locale; spacing and position use logical utilities
   (`ms-`, `me-`, `ps-`, `pe-`, `start-`, `end-` in Tailwind) instead of left/right.
6. Authentication tokens are not kept in `localStorage` when the API can use an HTTP-only cookie; the choice is written
   in the plan's security section.

## 4. Next.js: public pages that need search engines (`frontend`)

Base: `CLEAN_FRONTEND.md` section 1; section 2 applies inside client components. Next.js specifics:

1. **Indexed content is fetched on the server** (Server Components, static generation), never in a `useEffect` after the
   page loads: content that arrives later is not in the HTML that crawlers read.
2. **`"use client"` only on interactive leaves** (a form, a menu, a carousel), not on pages or layouts, to keep the
   JavaScript sent to the browser small.
3. **Rendering mode per route:** static for pages that rarely change; time-based revalidation (`revalidate`) for catalog
   and pricing; dynamic rendering only when the page needs the request (cookies, headers). The route table printed by
   `next build` is part of the R6 evidence.
4. **Every indexed route has metadata:** `metadata` or `generateMetadata` with title, description, canonical URL
   (`alternates.canonical`) and Open Graph; the app has `app/sitemap.ts` and `app/robots.ts`.
5. **Arabic and English have their own URLs** (`/ar/...`, `/en/...`), linked with `alternates.languages`; the root layout
   sets `lang` and `dir` per locale.
6. **Images and fonts:** `next/image` with width and height (no layout shift), `next/font` for fonts.
7. **Only `NEXT_PUBLIC_` variables reach the browser, and they are public.** Modules that must stay on the server import
   `server-only`.
8. No sign-in areas in this app: they belong to the React + Vite app (section 1).

## 5. Flutter: mobile apps (`frontend`)

Base: `roles/flutter-dart-architect.md`, `CLEAN_FRONTEND.md` section 1. Flutter specifics:

1. **State management:** the one the repository already uses, written in `.kmg/architecture.md`. A new app chooses one
   before its first screen and records why; mixing two in one app needs a recorded reason.
2. **Localization:** `flutter_localizations` + `intl` with ARB files (`app_ar.arb`, `app_en.arb`); no user-facing string
   literals in widgets.
3. **Direction:** `EdgeInsetsDirectional`, `AlignmentDirectional` and `PositionedDirectional` instead of left/right
   variants, so RTL needs no second layout.
4. **Tokens go in secure storage** (`flutter_secure_storage`: Keychain/Keystore), never in `shared_preferences`.
5. **Build configuration:** the API base URL comes from the flavor or `--dart-define`; values passed that way are inside
   the app binary, so they are never secrets. Release builds use `--obfuscate --split-debug-info`.
6. **Checks:** `dart format --output=none --set-exit-if-changed .`, `flutter analyze`, `flutter test`; widget tests of
   changed screens at a compact phone width in the Arabic locale.

## 6. Tests: xUnit and Playwright (`backend`, `frontend`, `qa`)

1. **xUnit (backend):** unit tests for domain rules and handlers; integration tests with `WebApplicationFactory` and a
   PostgreSQL Testcontainer; time from a fake `IClock`; no `Thread.Sleep` or real delays.
2. **Isolation tests are part of the feature:** a second owner/tenant cannot read or change the first one's data
   (positive and negative test).
3. **Playwright (web):** covers the main flow of each app against the production build (`vite preview` or `next start`),
   not the dev server. Locators by role and label (`getByRole`, `getByLabel`), which also checks accessible names.
4. **Both languages:** key flows run in `ar` and `en`; screenshots for a changed screen are saved under
   `.kmg/temp/ui/<request id>/`, where `kmg.py certify` looks for them.
5. **No automatic retries in CI** (`retries: 0`): a test that fails then passes is a finding (`PLAYBOOK.md` §1.3). Traces
   are kept for failed tests.
6. **Mobile:** `flutter test` for widgets; `integration_test` on a device or emulator for critical flows when one is
   available, otherwise the flow is marked UNVERIFIED.

## 7. CI/CD and Docker (`devops`)

1. **Templates:** `templates/ci-dotnet.yml`, `templates/ci-web.yml` (Next.js or React + Vite), `templates/ci-flutter.yml`.
   One workflow per app with `paths` filters, so a change to the dashboard does not rebuild the API or the mobile app.
2. **Every workflow runs the KMG static gate** (`kmg.py verify`, anti-slop included) besides the stack's own steps.
3. **Docker images:** multi-stage builds, pinned base image tags, a non-root user, a health check. Secrets come from the
   environment at run time, never from `ARG`, `ENV` in the Dockerfile, or files copied into the image.
4. **Per app:** the API image runs the published .NET output; Next.js builds with `output: "standalone"`; a Vite build is
   static files served with a fallback to `index.html` for app routes.
5. **Release:** only after the owner approves it (`TEAM_WORKFLOW.md`); the deployed version is read back from the running
   environment (version endpoint or image digest) before the release is reported done (`PLAYBOOK.md` §2, §6.2).
6. **Cost:** cache package downloads (npm, NuGet, pub) and keep path filters tight; CI minutes are part of the budget.

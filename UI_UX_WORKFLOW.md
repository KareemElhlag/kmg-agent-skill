<!-- Created By: Karim-(KaReem Elhlag)-Abdelhady -->
# UI/UX workflow

Applies when a request touches a screen, a component, styles, or UI copy (`slop.ui_globs` in `rules.json`: tsx, jsx, vue,
html, css/scss, dart, xaml, razor, i18n folders). `request advance R2` marks the request `ui=true` from the scope; R6
re-checks the files actually changed. Roles: `roles/ux-quality-architect.md` plus the stack role (frontend or Flutter).

```
R2 ui detected -> R4 ui-brief.md (before any UI code) -> R5 build with tokens + request slop -> R6 verify
-> R7 ui-review.md on the RUNNING screen + screenshots -> R9 certify checks the evidence
```

## 1. Brief before code (`templates/ui-brief.md`, required at R4 for features)

1. **User and task:** who, on which device, how often, and the one task the screen must make fast.
2. **Real data:** the endpoint or query; realistic volumes; the longest name, SKU and amount; Arabic and English samples.
3. **States:** loading, empty, error + retry, permission denied, offline/stale, saving, success, destructive confirm,
   validation. Each one says what the user sees; a state that cannot happen says why.
4. **Hierarchy:** data, filters and the main action first. Follow an existing screen (backticked) before inventing a layout.
5. **Design system:** the token/theme files and components reused. A new token or component names why the existing ones fail.
6. **Language and direction:** RTL, mixed Arabic/English lines, number and date formats, text scaling. Every error message
   says what failed and what to do next.
7. **Accessibility:** contrast, focus order, keyboard path, touch targets, icon labels, reduced motion.
8. **Evidence plan:** widths (360 / 768 / 1280 as a default), languages, states, and the tool. No tool: say UNVERIFIED now.

## 2. Building (R5)

- Values come from tokens: no raw colors, sizes or shadows in components (`slop-ui-raw-color`, `slop-ui-inline-style`).
- Operational screens are dense and readable: stable columns, visible totals, status as text + color, compact row actions.
  Decoration that carries no information is removed (cards around everything, shadows on everything, hero blocks on work screens).
- Copy is specific: the button says the action ("Release order"), the error says the cause and the next step, the empty
  state says why it is empty and what to do; permission denied never looks like empty data.
- Run `kmg.py request slop <id>` after each slice: emoji, vague errors, z-index wars, gradients, debug output fail here,
  before any build or test.

## 3. UI slop (what the check and the reviewer reject)

| Slop | Replace with |
|---|---|
| default purple/indigo gradient, glow, glassmorphism with no brand reason | the project palette |
| emoji as icons or status (✅ 🎉 🚀) | design-system icon + words |
| a card, border and shadow around every block | spacing and alignment; one surface level |
| centered hero + three feature cards on a work screen | the data and the main action |
| "Something went wrong", "Oops!", "حدث خطأ ما" | the cause + what to do next |
| lorem ipsum, John Doe, invented KPIs | real or labelled sample data |
| raw hex/px in components, `!important`, `z-index: 9999` | tokens, the scale, fixed specificity |
| icons without labels, placeholder used as label | visible label, accessible name |
| an empty state that hides "no permission" or "failed to load" | the true state |

## 4. Review on the running screen (R7, `templates/ui-review.md`)

Review the running screen, not the code: each state from the brief reached and captured; each width and language
checked; long strings and RTL; keyboard and focus; the UI slop table above item by item.

## 5. Evidence (R9)

Screenshots go to `.kmg/temp/ui/<request-id>/`, named `<width>-<lang>-<state>.png` (e.g. `360-ar-error.png`), taken
after R5. `certify` checks they exist and are newer than R5:

| `ui_evidence` (onboarding) | No screenshot |
|---|---|
| Required (UNVERIFIED if no tool), the default | `CERTIFIED_WITH_RESIDUE`: "UNVERIFIED visually" |
| Required strictly | `REWORK_REQUIRED` |
| Optional | not checked |

A screenshot proves only the build it came from: name the commit or build in `ui-review.md`.

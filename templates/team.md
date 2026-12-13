<!-- Created By: Karim-(KaReem Elhlag)-Abdelhady -->
<!-- Copy to .kmg/team.md and fill it. Role ids and stage ownership: TEAM_WORKFLOW.md. -->
# Team

| Role id | Name | Stacks | Notes |
|---|---|---|---|
| `owner` | {name} | | approves plans (R4) and releases |
| `pm` | {name} | | intake, plan, closing report |
| `backend` | {name} | .NET 8, EF Core, PostgreSQL | |
| `frontend` | {name} | Next.js, React + Vite, Flutter | web and mobile, Arabic RTL and English |
| `qa` | {name} | xUnit, Playwright | review and certification |
| `devops` | {name} | GitHub Actions, Docker | deploy after the owner's release approval |

## Stack profile for this project
<!-- Keep the defaults of STACK_RULES.md section 1, or write the decision that replaces them and the date. -->
- Public pages that need search engines: Next.js.
- Dashboards and internal systems: React + Vite.
- Mobile: Flutter.
- Backend: .NET 8 Web API, Clean Architecture, EF Core, PostgreSQL.

## Working agreement
- Phase length: one week. A phase starts after the owner approves its plan.
- Report language: {language}.
- Release: only after the owner approves; `devops` deploys and reads the running version back.

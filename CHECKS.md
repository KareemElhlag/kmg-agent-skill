<!-- Created By: Karim-(KaReem Elhlag)-Abdelhady -->
# What `kmg.py verify` and `kmg.py certify` check

`verify` reads the code. Static checks always run; `--full` adds the toolchain. Exit codes: 0 pass, 1 errors, 3 blocked.
All thresholds and patterns live in `.kmg/rules.json` (generated at onboarding, editable).

| Check | Reads | Fails when |
|---|---|---|
| layers | every `.csproj` (ProjectReference, PackageReference) | a layer references a forbidden layer or package; production project references a test project |
| cross-module | project paths under `Modules/<name>/` | a module references another module's non-Contracts project |
| code rules | `.cs` files (migrations and generated code skipped) | `async void`, blocking on async, direct `DateTime(Offset).Now/UtcNow/Today` and `TimeProvider` outside `SystemClock` (time comes only from `IClock`), `Console.Write*`, `Thread.Sleep`, empty `catch`, `new HttpClient()`, DbContext inside a controller; warns on `#pragma warning disable` without reason, TODO/FIXME, `select *`, files over 500 lines |
| secrets | git-tracked files | private keys, cloud/GitHub/Slack tokens, passwords in connection strings or JSON, tracked `.env`/`.pem`/`.pfx` files |
| config | non-development `appsettings*.json` | a signing private key is committed |
| migrations | DbContexts vs model snapshots | DbContext exists with no migrations (warning) |
| build / test / format / vulnerable-packages (`--full`) | `dotnet build -warnaserror`, `dotnet test`, `dotnet format --verify-no-changes`, `dotnet list package --vulnerable --include-transitive` | any step fails; a missing `dotnet` is BLOCKED |

`certify` (Senior Monitor) re-checks against the **current** tree: onboarding present, full verify evidence fresh (fingerprint equal to
the current tree) and PASS, tests actually ran, request reached R7, every changed file inside scope, protected paths approved,
security note and baseline for FEATURE/MAJOR, no scratch artifacts outside `.kmg/temp`.
Decisions: `CERTIFIED`, `CERTIFIED_WITH_RESIDUE` (warnings tracked), `REWORK_REQUIRED`, `BLOCKED`.

## Not checked (honest gaps)
Runtime/container staleness (see `scripts/check-env.ps1`), mutation testing, coverage thresholds, load tests, DAST. These are
recommendations until a script enforces them.

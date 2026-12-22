# DANTE

[DANTE AI · HLD / LLD](docs/architecture/ai/README.md) · [Candidate and delivery status](docs/workstreams/44-implementation-plan/b00.md)

DANTE is a personal operating system designed to help people understand, organize and improve real life by turning intentions, needs and possibilities into outcomes they can realistically pursue.

**Compass:** *Understand life. Shape what comes next.*

## Start here — development and mandatory testing

- **All developers and coding agents:** [CONTRIBUTING.md](CONTRIBUTING.md) and [AGENTS.md](AGENTS.md).
- **Mandatory, whole-repository testing standard:** [docs/development/testing-standard.md](docs/development/testing-standard.md) — test placement, naming, regression rules, fixtures, traceability, deprecation and evidence.
- **Current technical test architecture:** [docs/development/dante-verification-architecture.md](docs/development/dante-verification-architecture.md).
- **Structural integrity check:** `python3 tooling/testing/verify_test_integrity.py`. **Full local gate:** `bash tooling/verify-all-current-tests-local.sh` (requires the prepared WSL/test environment).

A passing structural test registry is not a substitute for checking real behavior. Follow the active branch workstream and currently accepted contracts for implementation status; historical snapshots below do not override the current implementation ledger.

## Current repository state

Protected `main` remains the single integrated authority. The Timeline vertical was integrated through [PR #92](https://github.com/MattiaRubino/dante/pull/92). See [project status](docs/PROJECT-STATUS.md) for the verification boundary.

```text
PRODUCT / DOMAIN / LOGICAL / PHYSICAL      CLOSED / CURRENT
ENGINEERING / FRONTEND / BACKEND CP1–CP6  CLOSED / ACCEPTED
POSTGRESQL                                 18.6

PROTECTED MAIN AT TEMPORAL SELECTION
  Access/Auth + Shared Email              CLOSED / INTEGRATED
  Recovery                                CLOSED / INTEGRATED
  Platform Observability                  CLOSED / INTEGRATED
  AI deterministic low-level foundation  CLOSED / INTEGRATED
  Home / World Focus                      CLOSED / INTEGRATED
  Pre-vertical foundation                 CLOSED / INTEGRATED
  Alembic                                 20260906_18
  DB topology                             89|5|18|77|173|91|272|0|0|0

INTEGRATED TIMELINE
  integration merge                       ff1376fc27daa9db6fde4a87f34be678da5d978c
  Alembic                                 20261216_199
  DB topology                             249|5|280|111|506|450|621
  B15.5                                   local scope complete
  B15.6                                   integrated via PR #92
```

See the [Timeline guide](docs/frontend/home/timeline.md), [Temporal API catalog](docs/architecture/temporal-api.md)
and [qualification evidence](docs/workstreams/timeline-temporal-operational-map.md#b155-local-closure).
The current [plan](docs/workstreams/timeline-temporal-operational-roadmap.md#b15-execution-plan)
covers the Home, Timeline and lifecycle vertical.

External provider integration, native/offline/multi-device, account-to-account collaboration and broad analytics are future work outside this vertical.

## Permanent architecture rules

```text
Person != Account != Principal != Actor
AuthSession != DANTE Session
Activity != Event != Routine
Routine != Recurrence != Occurrence
Occurrence != Schedule
Schedule != Temporal Constraint != Movement Policy
Schedule != Session != Actual
Session != Actual != Outcome
Actual != Outcome != Confirmation
Responsibility != Participation
planned/intended != happened
proposal != accepted effect
projection != canonical truth
PostgreSQL is canonical persistence
provider identity != DANTE identity
no provider/network I/O inside authoritative DB transactions
applied migrations are immutable
```

## Current continuation order

For Timeline/Temporal work:

1. `docs/PROJECT-STATUS.md`
2. `docs/ROADMAP.md`
3. `docs/workstreams/timeline-temporal-operational-post-b06-scope-decision-2026-09-23.md`
4. `docs/workstreams/timeline-temporal-operational-roadmap.md`
5. `docs/workstreams/timeline-temporal-operational-map.md`
6. `docs/workstreams/timeline-temporal-operational-validation.md`
7. `docs/database/README.md`
8. `docs/database/dictionary/README.md`
9. exact current Git/source/tests

Historical workstream/closure files preserve chronology and evidence; old `NEXT` prose in dated evidence does not override current authority.

## Documentation entry points

- `docs/README.md`
- `docs/PROJECT-STATUS.md`
- `docs/ROADMAP.md`
- `docs/database/README.md`
- `docs/database/dictionary/README.md`
- `docs/frontend/README.md`
- `docs/workstreams/README.md`
- `apps/backend/README.md`

Executable repository truth and accepted current documentation outrank conversation memory and historical handoffs.
# Authenticated DANTE Application Context

- **Status:** CURRENT / PROTECTED-MAIN INTEGRATED / PV-02 CLOSED
- **Introduced by:** `20260906_18`
- **Integrated by:** PR #66 / merge `1ecd58145860aebfaaa3dc1bd356b90f7a8eb19b`
- **Scope:** authenticated Account → DANTE-facing self context and user/default timezone policy
- **Closure record:** `../workstreams/pre-vertical-foundation-closure-2026-09-06.md`

## 1. Purpose

The pre-vertical foundation closes one deliberately narrow seam between Access/Auth and future product operations. An admitted `Principal` identifies an authenticated `Account`, but neither object is a DANTE Domain `Person` and neither is a persisted Domain `Actor`.

The permanent boundary remains:

```text
Person != Account != Principal != Actor
AuthSession != DANTE Session
```

Future application operations therefore consume an explicit DANTE context rather than treating `account_ref` as a generic domain owner.

## 2. Resolution contract

The request-level flow is:

```text
AuthSession
→ admitted Principal
→ Account
→ AccountApplicationContext
→ self Person NativeRef
→ user/default timezone policy
→ effective request timezone
```

`AccountApplicationContext` is a bounded application-context mapping. It is not a universal User/Profile model, workspace, world, tenant, Ownership relation or Visibility relation.

The initial `self_person_ref` is created lazily on the first authenticated DANTE-context resolution. No email address, provider identity, display name or other Auth/profile field is used to infer or reconcile an existing Person.

## 3. Account and Person remain distinct

The persistence row contains:

```text
account_ref       -> dante.account
self_person_ref   -> dante.person
timezone_mode     -> follow_device | fixed
fixed_zone_id     -> named IANA timezone only when mode=fixed
```

The table has one row per Account because `account_ref` is its primary key. `self_person_ref` is intentionally not globally unique: the foundation does not freeze a universal Account↔Person cardinality rule beyond the one self reference owned by this application-context row.

The mapping does not make Account a 16th native Domain owner. `Person` remains one of the existing 15 NativeRef owners.

`self_person_ref` is a homogeneous reference whose semantic target is specifically `Person`, so the canonical integrity mechanism is a direct FK to `dante.person`. `dante.native_address` remains the bounded address/control projection used when a consumer accepts genuinely heterogeneous NativeRef families. The bootstrap capability also creates the Person's `native_address(owner_family='person')` atomically, but the application-context FK does not reinterpret that projection as a semantic parent required by every homogeneous Person reference.

## 4. Bounded Person bootstrap capability

Ordinary runtime `INSERT` on `dante.person` remains denied. The foundation does not reopen generic Person creation.

The only new bootstrap path is:

```text
dante.ensure_account_application_context(account_ref, candidate_self_person_ref)
```

The function is a narrow `SECURITY DEFINER` capability owned by `dante_owner`. `dante_runtime` receives only `EXECUTE`; PUBLIC and `dante_migrator` do not.

The capability:

1. locks the requested Account row;
2. requires the Account to exist and be active;
3. returns the existing context when already established;
4. otherwise requires an application-issued UUIDv7 candidate;
5. creates exactly one `Person` plus its `native_address(owner_family='person')`;
6. creates the Account application context with `follow_device` timezone policy;
7. returns the context.

This is a concrete creation profile for one self Person. It is not permission for arbitrary runtime Person shells.

## 5. Concurrent first use

First-use creation is serialized on the Account row, not by UUID ordering or optimistic guessing.

If requests A and B race with different candidate Person refs:

```text
A locks Account
A creates Person P1 + address + context
A commits
B acquires Account lock
B sees existing context
B returns P1
P2 is never inserted
```

The Account row is therefore the deterministic concurrency arbiter for this one capability.

## 6. Timezone policy

The foundation reuses the PV-01 time contract. It does not introduce a second timezone framework.

Two user/default modes exist:

```text
follow_device
fixed(named IANA zone)
```

For Web requests, the browser/device supplies its current named timezone through:

```text
X-Dante-Time-Zone: Europe/Rome
```

The Web transport obtains that value from the existing `@dante/time` device-timezone primitive. Numeric UTC offsets are not accepted as named timezone identity.

`follow_device` resolves the effective request timezone from the current device header. `fixed` resolves from the stored named IANA zone and does not change merely because the device moved.

A malformed/missing device timezone under `follow_device` is a request validation error. An impossible persisted mode/fixed-zone policy is instead an internal context-integrity failure: the server must not blame the client for corrupted or no-longer-valid stored state.

This policy is a user/application default only. It never overrides the temporal semantics owned by a concrete DANTE object. In particular:

```text
Schedule/Event/Routine named-zone semantics
!= user default timezone
!= current device timezone
```

A future object carrying `America/New_York` remains semantically New York even when the user's effective display/default zone is `Europe/Rome`.

### Phase 1.6 candidate extension

The [account preference operation](../database/access-auth.md#candidate-account-preferences)
changes the existing timezone policy together with typed locale and format
columns. The context resolver remains the backend source of the effective zone.
The Home strip consumes the account defaults. A device with an older time zone
database falls back to local display without rewriting the account. The settings
summary does not create identity bindings. First write reuses the bounded
bootstrap under the same transaction. The historical PV-02 non-goals and
acceptance below describe the foundation only.

## 7. Application consumption

Backend product operations should depend on the typed request-scoped `DanteContext`, which carries:

- the admitted Auth `Principal`;
- the self `Person` NativeRef;
- the persisted user/default timezone policy;
- the effective timezone resolved for the current request.

They should not repeatedly rediscover Account→Person linkage or parse transport headers independently.

This dependency is foundation only. It does not add product endpoints.

## 8. Persistence delta

Current protected-main topology after `20260906_18`:

```text
PostgreSQL          18.6
Alembic head        20260906_18

tables              89
views                 5
routines             18
triggers             77
indexes             173
foreign keys          91
CHECK constraints    272

enum/domain            0
sequences              0
materialized views      0
partitioned tables      0
RLS policies            0
```

The former protected-main baseline `20260904_17 / 88|5|16|76|172|89|270|0|0|0` is historical integration context. `20260906_18` is now protected-main truth through PR #66.

### 8.1 Truthful downgrade behavior

`account_ref → self_person_ref` is semantic linkage, not disposable migration scaffolding. A downgrade that dropped `account_application_context` after real rows existed would sever that linkage while leaving the minted Person identities behind; a later upgrade could then create a different self Person for the same Account.

Therefore `20260906_18` follows the persistence constitution's truthful-reversibility rule:

```text
empty account_application_context
→ downgrade may remove pre-vertical schema

non-empty account_application_context
→ downgrade REFUSED
→ bindings and Person identities remain intact
→ use a separately reviewed forward migration for any real semantic transition
```

The ordinary fresh-schema `head → base → head` proof remains valid because no semantic rows exist in that test. A populated database is fail-closed rather than silently orphaned.

## 9. Acceptance boundary

PV-02 and the enclosing pre-vertical closure are complete:

```text
backend quality / strict typing                    PASS
backend unit/integration regression                PASS
real PostgreSQL 18.6 acceptance                    PASS
frontend format/lint/typecheck/architecture        PASS
frontend generated/unit/build/E2E/mobile           PASS
exact changed-path QA                              PASS
exact-head LOCAL Recovery rehearsal                PASS
Backend CI Gate                                    PASS
Dependency Review                                  PASS
Frontend CI Gate                                   PASS
protected-main merge/readback                      PASS
```

The final candidate was `21353469464f1371f9913dc78933f4ee42698f33`; PR #66 merged it with a true merge commit at `1ecd58145860aebfaaa3dc1bd356b90f7a8eb19b`. The retired feature branch is no longer an active development base. There is no PV-04.

The final Recovery rehearsal established database-local reopen on the exact candidate head. Historical CP08 application/Email reopen evidence remains scoped to the historical CP08 execution and was not falsely relabeled as a new run.

## 10. Explicit non-goals

The authenticated-context foundation does not introduce:

- a generic `user_id` ownership model;
- a universal User/Profile/preferences JSON document;
- workspace/world/tenant persistence;
- generic Ownership or Visibility materialization;
- Settings API or UI;
- Person merge/reconciliation;
- email/provider/name-based Person inference;
- Timeline or other product APIs;
- Activity/Event/Routine CRUD;
- Session lifecycle product endpoints;
- AI/Search product integration;
- generic CAS, versioning or idempotency frameworks;
- Access/Auth lifecycle redesign.

Those concerns require their own concrete semantic owner and operation before persistence is added.

# Phase 1 — Personal access, profile and settings

**Shared PC DEV/UAT, database recovery and release workflow**

The owner wants to run DANTE on one PC while building the product. A private
domain rehearsal should eventually exercise login, account, profile and
settings from a desktop and a phone. An always-on server can wait until the
product needs one. There is no current hosting purchase or deployment.

The [integrated baseline](../PROJECT-STATUS.md) includes Timeline through
[PR 92](timeline-temporal-operational-map.md#b156-integration). This record
maps the next work to that baseline. Later steps are proposals, subject to
owner choices. AI, Worlds, native mobile, full Grafana work and a new
Timeline test campaign are outside this phase.

## Implementation map

### Execution and delivery

| Area | Evidence at 1.0 | Implication |
| --- | --- | --- |
| Local development | [Environment contract](../development/environments-and-promotion-v0.md) and [Compose](../../infra/compose/local.yaml) place the backend in WSL and stateful dependencies in Docker. PostgreSQL binds to loopback. | Leave this developer stack independent of any domain rehearsal. |
| Browser | [Vite](../../apps/web/vite.config.ts) proxies `/api/v1` from localhost to the API. Its HTTPS preview requires E2E configuration. | Preserve one browser origin for Web and API. Serve a built client for a domain rehearsal. |
| Provider test harness | [Local UAT entry](../../tooling/serve-access-auth-local-uat.py) uses `https://localhost:4173`, a localhost passkey RP and optional real providers. The [core harness](../../tooling/serve-access-auth-stack.py) uses `Environment.LOCAL`, disposable PostgreSQL and Vite preview. | Retain it for tests. A persistent domain instance needs its own lifecycle, configuration and data isolation. |
| Backend | [Settings](../../apps/backend/src/dante/platform/config/settings.py) recognize LOCAL, DEV, UAT and PROD. Non-local checks include release/build identity, HTTPS Web origin and breach-check endpoint, TLS for SMTP and provider constraints. | A UAT process on the PC must still meet the non-local checks. Do not copy local defaults or relax validation. |
| Future delivery | [Frontend foundation](../architecture/frontend-engineering-foundation.md) selects Cloudflare Workers Static Assets for remote Web delivery. [Environment policy](../development/branching-and-environments.md) allows progressive activation. | Keep that target dormant. DEV becomes useful for remote integration. Reserve PROD for accepted releases, isolated real data and recovery controls. |
| Recovery | [Local recovery runbook](../operations/postgres-recovery-runbook.md) covers restore, PITR and reconciliation. The [status record](../PROJECT-STATUS.md) limits the existing evidence to local recovery. | Rehearse an isolated restore before personal data becomes durable. A backup on the same PC alone cannot cover loss of the machine. |

**Read-only machine observations, 2026-12-18.** Docker Engine 29.8.2 and
Compose v5.6.0 responded in WSL. Compose configuration validated. Service
discovery returned `postgres` by default and `postgres`, `alloy` with all
profiles. No active project appeared in `docker compose ls` at inspection.
The checked WSL and Windows command paths did not resolve `cloudflared`,
`caddy`, `nginx` or `wrangler`. No tracked deployment configuration for
those tools was found by filename. This does not establish the state of
Cloudflare, DNS, external credentials or installations elsewhere.

### Access, identity and preferences

| Surface | Existing behavior and source | Remaining decision or verification |
| --- | --- | --- |
| Auth API | The [OpenAPI snapshot](../../packages/api-client/openapi/dante-v1.openapi.json) contains 40 operations on 38 paths under `/api/v1/auth/`. | [Settings contract](../database/access-auth.md#candidate-account-preferences) and [profile](../database/access-auth.md#candidate-first-home-profile) use the admitted session. Writes also require CSRF. |
| Account security | [Access entry](../../apps/web/src/routes/index.tsx) and [security](../../apps/web/src/routes/security.tsx) use the existing session query. [Security tests](../../apps/web/e2e/auth/account-authentication.spec.ts) cover authentication, method inventory, recent authentication and CSRF. | Review the journey from registration to Home, direct navigation, session expiry and the relationship between Security and Settings. |
| Sign-out | [Access session logic](../../apps/web/src/features/access/application/auth-session.ts) and the [app shell route](../../apps/web/src/routes/_app.tsx) already support cross-tab logout. The [account menu](../../apps/web/src/app-shell/ui/account-menu.tsx) displays unavailable identity and uses the session logout action when authenticated. | Reuse the existing logout path after the owner confirms the flow. Verify cache, drafts, open tabs and account changes. |
| Google | [Verifier](../../apps/backend/src/dante/auth/google.py) checks identity claims. [Provider flow](../../apps/backend/src/dante/auth/provider_flow.py) handles enrollment and optional first-account profile data. | Confirm exact origin, client binding, missing claims, existing email collision and explicit linking with a controlled test identity. |
| Profile | [Home](../../apps/web/src/routes/_app.home.tsx) offers the private profile once. [Profile](../../apps/web/src/routes/_app.profile.tsx) reopens the editor over Home. | Google import survives dismissal. Later edits use a fresh profile read and versioned replacement. |
| Settings | The [account menu](../../apps/web/src/app-shell/ui/account-menu.tsx) and [settings route](../../apps/web/src/routes/_app.settings.tsx) open the [settings panel](../../apps/web/src/features/access/ui/account-settings.tsx). | [Account settings](#account-settings) below describes the directory, live functions and previews. |

The [M5 contract](../architecture/access-auth-m5-persistence-api-contract.md)
and [bootstrap table](../database/dictionary/tables/account_profile_bootstrap.json)
describe optional first-account staging. Display name, given name, family
name, picture URL and locale may be absent. Consume and delete the staged
row or let it expire within 30 days. Later sign-ins must never refresh it or
overwrite user choices. Use issuer and subject for provider identity.
Email matching alone cannot silently link accounts. A locale does not
establish a time zone. See [Google claims](https://developers.google.com/identity/openid-connect/openid-connect),
[Person](../domain/concepts/person.md), [Actor](../domain/concepts/actor.md)
and [progressive onboarding](../product/v1-onboarding-and-profile.md).

The [Access integration record](access-auth-integration-acceptance-2026-09-04.md)
reports earlier real Google, Windows Hello and SES checks. The [email
runbook](../development/email-platform-local-uat.md) documents the UAT
transport. Apple domain acceptance remains a separate decision. No prior
provider or device result qualifies a new hostname.

## PC rehearsal and connector

Everyday development and owner trials share one persistent DEV/UAT on
`uat.dantearc.com`. Keep the UAT runtime settings and security checks.
Changes appear after an explicit update. Keep account, profile and activity
data across releases. Automated tests and destructive experiments use
disposable databases. Separate hosted DEV and PROD remain future work.

The owner selected a free, on-demand connector for a private UAT hostname.
Keep LOCAL unchanged. Use separate Compose project `dante-uat-tunnel`
with its own bridge, no published ports, no automatic restart and only one
read-only file mount. The [connector](../../infra/compose/uat-tunnel.yaml)
pins cloudflared 2026.12.2 by digest. UID/GID default to the verified
WSL user 1000/1000. Other operators must set DANTE_UAT_UID and
DANTE_UAT_GID to their non-root IDs. Docker administrators and root are
trusted. The token is plaintext on the WSL filesystem.

From the repository root in an interactive WSL terminal, run
`python3 -I tooling/save-uat-tunnel-token.py`. Only at the hidden prompt
paste the dashboard Docker command or raw token. The [helper](../../tooling/save-uat-tunnel-token.py)
parses text without executing it, checks the token structure and exclusively
creates `~/.config/dante/secrets/uat/cloudflare-tunnel.token` (0600 in
a private directory). Clear clipboard history. No network request occurs.
Rotate a compromised credential in Cloudflare and recreate the container
after replacing the file. Never paste secrets into chat or logs.

Use [the UAT launcher](../../tooling/uat.sh) from the WSL repository
root. It combines the connector with [the isolated stack](../../infra/compose/uat.yaml).
Prerequisites include the existing DANTE PostgreSQL 18.6 Docker image,
installed workspace dependencies and Node 24. On a fresh machine only,
after token setup, use `build` then `init` once for a new empty environment.
Then run `db-init` once as described in the [shared PC database workflow](../database/README.md#shared-pc-database-workflow).
Never initialize to recover existing data. Build while stopped. Start
reuses the built images and assets. Stop removes containers and networks
while preserving the dedicated PostgreSQL volume and external key files.

```sh
bash tooling/uat.sh start
bash tooling/uat.sh status
bash tooling/uat.sh check
bash tooling/uat.sh backup
bash tooling/uat.sh update
bash tooling/uat.sh stop
```

The [backend image](../../infra/uat/Dockerfile) uses frozen dependencies.
The [runtime](../../infra/uat/runtime.py) separates one-shot provisioning
and migrations from the runtime role. The base API joins internal networks.
The gateway shares one network with the connector and a different network
with the API. No host port is published. UAT keys live under
`~/.config/dante/secrets/uat/app`. The built Web bundle and build metadata
live under `~/.local/share/dante/uat`. Retain the matching keys and volume
together. Never remove the volume to troubleshoot a startup failure.
Forward migrations require a recovery plan before upgrades with valued data.

### Operating the shared environment

Each command above is independent. Use `update` with the database running.
It builds the API and Web assets with a shared release ID before stopping
the connector and application containers. A build failure leaves the
selected release unchanged. It applies and verifies both database migrations
before switching releases, checks the private gateway, starts the connector and audits the stack.
If migration or startup fails, inspect the error and fix forward. Never
assume rollback of schema changes. Old images and bundles remain on disk.

Compose treats `dante-uat-tunnel_uat-pg` as external. Normal starts refuse
missing volumes or keys. The first successful DB check records the PostgreSQL
system identifier in `cluster-id` under the state directory. A mismatch stops
the launcher before provisioning. Docker administrators can still delete data
outside the launcher. Keep the state directory with the matching keys.

Database updates archive DEV/UAT before a revision change. Use `backup`
manually for additional recovery points with the database running. It
streams a PostgreSQL custom archive into a private directory, checks it
with pg_restore and publishes a 0600 file in `~/.local/share/dante/uat/backups`.
No schedule or retention job runs. Archives contain sensitive unencrypted
database content. Keep application keys separately. A same-disk copy
cannot protect against disk loss. For a recovery rehearsal prepare an
isolated PostgreSQL 18.6 target with matching roles and extensions, restore
into an empty database with `pg_restore --exit-on-error`, then verify
schema and records before considering any switch. Never overwrite live UAT.

The [Caddy gateway](../../infra/uat/Caddyfile) expects the exact UAT host.
Route the full hostname to HTTP service `gateway:8080` only with Cloudflare
Access verification enabled at the connector for the saved UAT application.
Header presence alone is insufficient. Verify the audience and test both
allowed and denied cases after deployment. Never route to LOCAL or Vite.
The [private smoke check](../../infra/uat/check_gateway.py) supplies a synthetic
header for internal routing tests. It cannot certify the Access signature,
DNS, browser TLS, phone experience or owner identity.

### Google on shared DEV/UAT

Use the existing Web client with authorized JavaScript origin
`https://uat.dantearc.com`. Test sign-in on this domain first. Reserve
localhost for isolated technical checks. Email/password remains available.
Apple, passkeys and real mail delivery remain disabled. A third-party
mailbox requiring an extra email challenge cannot finish that step yet.

Set `DANTE_UAT_GOOGLE_CLIENT_ID` to the public Web client ID for the first
`update` or `build`. Never supply a secret or downloaded credentials file.
Subsequent builds and starts reuse the client from release metadata.
An explicitly empty value on update disables Google. The Web bundle and API
share the same ID. The build probes the canonical keys endpoint before
switching. Run `docker exec dante-uat-tunnel-api-1 python runtime.py check-google`
to verify TLS and public keys from the deployed API.

The [Google overlay](../../infra/compose/uat-google.yaml) adds an API-only
outbound Docker bridge. This permits general outbound connectivity at the
network layer. Google issuer and JWKS endpoint restrictions are enforced
in the application. No host port is published. Database and provisioning
remain on internal storage. Use the launcher so the overlay matches the release.

### Public route observation

On 2026-12-18 the owner added the UAT route and Cloudflare created its
CNAME. Connector logs confirmed the expected hostname, gateway, required
Access validation, team and presence of an audience tag. The local gateway
check succeeded. Anonymous HTTPS GETs to `/`, `/home` and
`/api/v1/auth/session` returned 302 on Windows and WSL IPv4. The redirect
target observed in WSL was the team's Access login. Both IPv4 endpoints
negotiated TLS 1.3. Some WSL connection attempts were refused and WSL
had no IPv6 route. The owner subsequently confirmed reaching DANTE's
sign-in screen through Access on desktop and mobile. No second real
Cloudflare identity or naturally expired Access session was tested.

### PC security review

Local uncommitted candidate on base `3bc6acb015bd`, build
`uat-20261218T110423Z`, 2026-12-18. The base alone cannot reproduce
the working tree. Evidence below is session output, not a release gate.

- Stopping cloudflared left the three private services running.
  The launcher restored the connector. After restart Windows IPv4 HTTPS
  requests to all three paths above, both anonymous and with a synthetic
  invalid Access cookie, returned 302 to the expected team login.
  Access denies anonymous traffic before origin routing, so these checks
  alone cannot prove authenticated behavior during shutdown.
- Run `bash tooling/uat.sh check` from WSL with the stack running.
  The [runtime check](../../infra/uat/check_runtime.py) verified container
  state, port bindings, network membership including unexpected peers,
  internal API and storage networks, mount destinations and write modes.
  The PC, its Docker administrators and the connector remain trusted.
  Only cloudflared validates Access signatures and audience on this path.
  Caddy checks for the header and hostname. Keep the gateway off host ports.
- The private check rejected missing assertions, incorrect host, private
  health routes and cross-site sign-in. It checked no-store including
  missing assets, framing restrictions and anonymous session state.
  Chromium rendered sign-in through the private test proxy. An isolated
  echo service confirmed the gateway removed Access headers and the Access
  cookie in first, middle and last positions while preserving duplicate
  application cookies. Proxy error logging is suppressed to avoid request
  dumps. This reduces diagnostics. A bounded scan of the four containers'
  logs found no tested JWT, email, bearer, session or probe markers.
- 64 focused tests passed across UAT configuration, settings, HTTP security,
  auth proofs and observability logging. The process-local limiter accepted
  ten attempts, rejected the next, allowed a different key and refilled
  one token after six simulated seconds. This is a unit check, not a load test.
  Ten disposable PostgreSQL integration cases passed across sign-in/session,
  signup/recovery/reauthentication and two-owner Life Area and Session panel
  isolation. No real user data was used for these tests.
- Caddy validation, launcher syntax, test naming, registry structure, scoped
  Ruff and mypy passed. Full suite and real provider journeys were not run.

## Technology options

| Option | Useful for | Constraint |
| --- | --- | --- |
| Current localhost harness | Fast local troubleshooting and regression checks | Disposable state and a localhost origin cannot validate a real hostname. |
| Private hostname via [Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/) and [Access](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/self-hosted-public-app/) | Preferred candidate for the first PC and phone rehearsal. The connector initiates outbound connections. | Availability depends on the PC. A published route alone is public. Require an owner-only policy and origin token validation before exposure. |
| [Workers Static Assets](https://developers.cloudflare.com/workers/static-assets/routing/single-page-application/) | Future independent Web deployment | Requires deployment validation and a reachable backend. Defer while the whole application stays on the PC. |

Proposed private rehearsal:

```text
desktop / phone -> HTTPS hostname -> Cloudflare Access
                -> Tunnel connector validating Access token
                -> private UAT gateway on PC
                   |-- static Web build and SPA navigation
                   |-- /api/v1 -> isolated DANTE backend -> isolated PostgreSQL
```

Evaluate [Caddy](https://caddyserver.com/docs/caddyfile/patterns) as a
small static server and reverse proxy. [Vite preview](https://vite.dev/guide/static-deploy.html)
remains a local preview tool. Keep unknown API routes out of SPA fallback.
Expose only the intended application. Exclude developer servers, database,
telemetry, test controls and management endpoints. Preserve DANTE session
and authorization checks behind Access. Verify that a denied or expired
Access session cannot turn an API request into a successful HTML response.
Check trusted forwarding, HTTPS cookies, CSRF, private cache exclusions,
recovery links and the shutdown path before allowing remote use.

For Google, register the [exact JavaScript origin](https://developers.google.com/identity/gsi/web/guides/get-google-api-clientid).
Review the [passkey relying party](https://developer.mozilla.org/en-US/docs/Web/API/PublicKeyCredentialCreationOptions)
and expected origins before enrolling a test credential. Do not assume a
localhost passkey transfers to the new host. Test the outer Access session
and the inner DANTE session independently, including logout.

## Proposed sequence

| Step | Scope | Evidence to collect before advancing |
| --- | --- | --- |
| 1.0 | Baseline and technology inventory | Traceable sources, limitations, decisions still open and a resumable branch. Stop for owner review. |
| 1.1 | PC environment design | Decide rehearsal lifetime and isolation. Map builds, ports, secrets, storage, start/stop and rollback. Demonstrate LOCAL independence before any exposure. |
| 1.2 | Domain, HTTPS and Tunnel | Confirm domain ownership and DNS inventory first. Establish deny-by-default access and token checks before publishing. Verify allowed and denied access plus tunnel shutdown. |
| 1.3 | Security review | Check origin bypass, session boundaries, CSRF, caching, auth throttling, sensitive logs and isolation between two synthetic users. |
| 1.3.1 | Shared persistent DEV/UAT | Check manual backup, restore in isolation, volume guards and release and restart continuity. |
| 1.4 | Registration and account access | Prove Google and email journeys, recovery, linking conflicts, sign-out, expiry, multiple tabs and chosen passkey scope on the candidate. |
| 1.5 | Identity and profile | Initial panel, Google import, current-profile read and revision-checked replacement implemented in candidate. Verify live provider and device behavior separately. |
| 1.6 | Settings and preferences | Implemented on the candidate. Keep physical-device and real-provider review separate from browser evidence. |
| 1.7 | Data and recovery | Restore synthetic state to a distinct target, check permissions and avoid duplicate external effects. Decide the later real-data boundary. |
| 1.8 | Acceptance | Record exact build, local checks, performance, security, desktop and phone evidence, owner review and remaining limitations. |

For future implementation read the [testing standard](../development/testing-standard.md)
and owning tests before changes. Starting points include [settings validation](../../apps/backend/tests/test_settings.py),
[Google](../../apps/backend/tests/test_auth_google.py), [account grants](../../apps/backend/tests/integration/auth/test_google_account_grant_session.py)
and [browser access](../../apps/web/e2e/auth/access-auth.spec.ts).
Record real device and provider checks separately from automated coverage.

## Account settings

The avatar opens the account summary (eligible Google picture or icon, alias
then given name, verified address). Edit profile opens Profile directly.
Settings opens Language and region. Other shortcuts jump straight to the matching section. Sign out uses the existing session logout.
The menu invokes a modal without navigating away or resetting the Home date.
Search and legacy links to `/settings` and `/profile` resolve to Home with the
corresponding section. A narrow display uses a grouped selector. On desktop the sidebar
keeps the identity and search in place as the groups scroll. The
[directory](../../apps/web/src/features/access/ui/settings-directory.tsx)
filters by group, title, field and option, ignoring case and accents.
The visible groups contain 26 destinations. Search stays in the browser.

| Section | Available actions or evidence | Boundary |
| --- | --- | --- |
| Language and region | Use the access language or choose Italian or English. Follow the device or fix a named zone. Choose long date, D/M/Y, M/D/Y or ISO and 12/24 hour display. Save or cancel. | Stored per account. Home date and clock use the choices. Security session times use zone and hour cycle. Browser date inputs retain their native presentation. The Timeline view and domain dates keep their own rules. |
| Profile | Edit given name, family name, alias, birth date and optional sex. The same screen groups nationality, country of residence, city, occupation, height, weight and languages. | Same validation as first use. A save requires a given name. Clearing an optional value removes it. No Google writeback. |
| Account | Read display name, registration date, verified email, password status, connected identities and active passkey count when present. Manage security opens the matching section. | Profile fields never change the address or sign-in methods. |
| Security | See current session authentication and expiry. Reconfirm identity, establish or remove password and manage supported passkeys via the shared security component. | Availability follows deployment flags, browser support, existing methods, recent-authentication and server safeguards. No new provider enabled. |
| Where you are signed in | See session start, activity and effective expiry. Confirm to end all other active DANTE sessions and refresh the list. | No device, IP, location or session identifiers. The current session and external Google sessions survive. |
| Connected apps | Reconfirm and link or unlink supported sign-in providers, including Google when enabled. | Uses the existing authentication flow and last-method protection. No OAuth grants for Calendar or contacts. |
| Privacy and data | Download profile and preferences as JSON using the authenticated reads. | No activity history, passwords, session credentials or full-account archive. |
| Keyboard shortcuts and Help | Reference the existing search, focus and close keys. Open answers and jump to profile, sessions or export. | No ticket submission. |

Profile and Language and region keep edits local until Save. Changing section, Cancel or
closing a dirty editor asks before discarding. A failed save keeps the draft.
After a revision conflict, reload Language and region or reopen Profile and review the
current values. A failed initial summary offers retry. Escape closes a clean
panel and restores the avatar when launched from the menu.

### Review in private UAT

1. Open [Home](https://uat.dantearc.com/) through Access. Check the avatar and
   verified email. A fresh registration should offer the first-use panel once.
   Dismissing it retains the Google fields captured at registration.
2. In Profile check existing values and cancel an edit. Save only an
   intended change. Reopen after reload to verify the optional fields.
3. In Language and region check both zone modes, date and hour formats and the language
   change. Check the Home strip after reload and keep the Timeline choice
   independent. Restore the preferred settings.
4. In Account compare the methods with Security. Check session times and the
   action relevant to the active build. Keep destructive changes out of a
   personal-account walkthrough. Use disposable accounts for those tests.
5. Search for a notification option and check the preview notice. Change the
   selection, leave and return. The selection must reset. Check export with
   synthetic data only. Keep the downloaded file private.

### Preview inventory

17 preview pages contain 94 rows. The [Italian catalogue](../../packages/i18n/src/resources/it/settings-catalogue.ts)
and [English catalogue](../../packages/i18n/src/resources/en/settings-catalogue.ts)
own the exact labels, options and explanations. Each page carries an explicit
preview notice. Selectors start unselected and unmount on navigation.
Disclosure rows explain the proposed feature without executing it. No preview
writes to the database or device, requests permissions or contacts a provider.

| Group | Preview pages and examples |
| --- | --- |
| Your account | Account management (photo, contact changes, recovery, two-step verification, deactivation and deletion), plan and billing (usage, subscriptions, payments and invoices). |
| Sign-in and security | Family and parental controls, including trusted contacts and limits. |
| Preferences | Appearance, accessibility, notifications and digital wellbeing. |
| DANTE | Home and Worlds, Calendar and Timeline, personalization, memory and AI, voice and media, integrations and synchronization. |
| Data and privacy | Data controls, people and sharing, activity history and storage. |

Before enabling a preview, agree on the real consumer, data owner, validation,
authorization and recovery semantics. Add the contract and regression evidence
for that behavior. The one-time UAT account reset was an operator action
requested by the owner. It did not enable a product deletion endpoint.

## Open decisions

1. Revisit recovery and real-data isolation before storing irreplaceable data.
2. Which mail records may change when delivery is enabled?
3. Which sign-in methods, signup rules and account management actions belong
   in this iteration? Resolve Apple separately.
4. Prioritize future settings only when their consumer and persistence boundary are agreed.

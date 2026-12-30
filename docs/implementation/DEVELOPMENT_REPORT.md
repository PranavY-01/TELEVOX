# TELEVOX development report

29 December 2026 · Local development on `develop` · Base revision `238de36`

Two demonstrations now work independently. An analyst can investigate **eight synthetic observations** in a PostgreSQL-backed console, record a decision and retrieve it after a restart. In a separate **live Docker lab**, six routers exchange routes, two clients reach two services, and Snort observes a harmless traffic marker.

The principal gap is the connection between them. No live Wazuh finding has reached the console, and no case can trigger enforcement. The [gate tracker](STATUS.md) records the current verification status. This report describes what changed during the implementation session and why.

## 1. Starting point and environment

The initial checkout contained a README, directory placeholders and a Python virtual environment containing only pip. Work began at dependency setup after reviewing the master specification, Git state, installed tools and Docker engine.

- Preserved the existing Python 3.14.4 environment, SHA-256 Git repository, branch, remote, untracked specification and Windows metadata.
- Created an installable backend package and pinned the Linux Python dependencies in [py314.lock](../../backend/py314.lock). Installed the package in editable mode and checked dependencies and imports.
- Installed Linux Node 24.24.0 and npm 11.21.3 under ignored project storage because Ubuntu initially resolved Windows npm. Generated the frontend lockfile and tested a clean installation.
- Added [Make targets](../../Makefile), a local environment template, ignore rules and a manually triggered CI workflow. The remote workflow has not run.
- Kept project credentials, browser binaries, generated router configurations, vendor downloads and raw evidence under ignored storage. No global package, WSL memory, firewall or Docker Desktop setting was changed.

## 2. Database and investigation workflow

### Storage and recovery

Provisioned [PostgreSQL 17.10](../../infrastructure/compose/data.yml) with a named volume, bounded logs, a health check and separate migration, application, review and audit-writing roles. The existing Windows PostgreSQL installation on port 5432 was left alone.

The first container passed its health check but refused connections from Ubuntu. Inspection showed no published port on the internal-only bridge. Adding a dedicated local bridge with masquerading disabled restored access at `127.0.0.1:5433`.

[Migration 001](../../database/migrations/versions/001_cases.py) introduced operators, sessions, events, incidents, evidence links, audit records and an inbox. Two replay runs left **8 events, 3 incidents and 12 evidence links**. The same five failures support both the burst and the later-success findings, which explains why there are more links than events.

A backup restored into a disposable, networkless PostgreSQL instance contained all 12 links. That test skipped ownership and access grants. A [read-only SQL script](../../tools/pgadmin/review.sql) supports manual inspection.

### From observations to findings

The [replay loader](../../backend/televox/seed.py) feeds observations into the [Python correlation logic](../../backend/televox/domain.py) before storing findings. The host names jump01 and noc01 identify fictional replay sources. Neither was enrolled as a live agent.

| Finding | Decision rule | Evidence in the demonstration |
|---|---|---|
| Authentication burst | Five distinct failures within an inclusive 120-second window, grouped by source address, host and service | Five failures |
| Related success | A strictly later success within 300 seconds, matching the group and an account seen in the burst | Five failures and one success |
| Unexpected elevated use | Accepted sudo outside the operator baseline | One accepted action with unknown command outcome |

The logic also distinguishes denied attempts, failed commands, ordinary group changes and administrative membership additions. Tests cover duplicates, conflicting event identities, out-of-order input, unrelated successes and both time-window boundaries. A related success alone does not establish compromise.

### Operator experience

Built a [FastAPI service](../../backend/televox/api.py) and [React console](../../frontend/src/main.tsx). An operator can sign in, filter the queue by host, open a case, inspect its timeline and missing evidence, record a reasoned disposition and review the saved history.

The API uses Argon2 password hashes, hashed server-side sessions, HttpOnly cookies, origin and CSRF checks, process-local login throttling and role checks. Sessions expire after 30 idle minutes or eight hours total. A revision check rejects stale decisions. An idempotency key protects repeated submissions, and the case update and audit record share a transaction.

A repeated browser run exposed an ambiguous test assertion. Two legitimate audit entries contained identical text. The test now gives each decision a unique reference and checks that specific entry after reload. The corrected workflow passed twice, including after database restart.

## 3. Live telecom lab

Generated six FRR 10.6.1 router configurations and ten network segments from the [address plan](../../infrastructure/networks/production.yml) using the [renderer](../../lab/routers/render.py). The lab established five OSPF adjacencies and two eBGP sessions. R1 and R2 form the core. R3 and R4 connect to different upstreams, R5 and R6.

| Destination | Normal path from the customer subnet | Alternate internal path tested |
|---|---|---|
| Service A at 10.210.105.10 | R1 → R3 → R5 | R1 → R2 → R3 → R5 |
| Service B at 10.210.106.10 | R1 → R4 → R6 | No alternate tested |

### Problems encountered and changes made

| Observation | Change and remaining limitation |
|---|---|
| FRR daemons failed during capability setup | Added SYS_ADMIN alongside NET_ADMIN to routers only. SYS_ADMIN is broad and remains a hardening concern. |
| OSPF interfaces came up without neighbors | Configured explicit neighbors on non-broadcast links. All five expected adjacencies reached Full. |
| Alpine lacked the HTTP server applet | Switched the client and service fixtures to BusyBox 1.37.0. |
| Adjacent peers worked and routes were installed, but routed HTTP timed out | Used separate unnumbered bridges, disabled masquerading and removed default routes before launch. These bridges lack Docker's internal flag. Full isolation and DNS checks remain open. |

### Failure and recovery experiments

1. **Internal link loss.** Temporarily lowered R1's core13 interface. The next hop for A changed from 10.210.13.3 to 10.210.12.3 and returned to 10.210.13.3 after restoration. A brief unreachable interval occurred during convergence. HTTP recovered through the alternate path.
2. **Service prefix withdrawal.** Temporarily withdrew 10.210.105.0/24 at R5. A became unreachable while B continued responding. After restoring the prefix, both clients reached both services.

The [recovery script](../../scripts/fault.sh) contains the controlled changes and restoration steps. The local run log is in `runtime/recovery.log`.

### Passive Snort observation

Ran Snort 3.10.0.0 with DAQ 3.0.23 in R3's network namespace on edge35. The image rejected the initial custom header selector. The final [rule](../../security/snort/marker.rules) matches literal cleartext marker bytes on the designated TCP flow. The sensor needed NET_RAW to open the packet socket and DAC_OVERRIDE to access the image's private binary directory. It ran as UID 0 with a read-only root filesystem and other capabilities dropped.

Each of three consecutive warm trials produced exactly one JSON alert for rule `1:1000001:1`. The near miss on A and matching marker on B produced none. The destination condition also excludes B, so the independent R4 route supplies the path evidence. The sensor allowed the traffic. No inline prevention or Wazuh delivery was demonstrated.

## 4. Context and response safeguards

- **Change intent.** Compared actor, target, category, scope, maintenance window and prior approval. Tested matched, missing, mismatched and unavailable ticket evidence. A matched change with independently observed critical service loss still escalates operationally.
- **Freshness.** Tested a 45-second stale threshold and a 60-second convergence allowance. Continuous collection and outage histories remain pending.
- **Dry-run review.** Added an immutable, restricted [proposal model](../../backend/televox/governance.py) with revision, digest, expiry, independent approval and stop checks. Of eight concurrent decisions in one process, one won and seven were refused as already decided. This test provides no evidence of cross-worker locking or live enforcement.

## 5. Verification and handoff

| Check | Recorded result |
|---|---|
| Clean-copy bootstrap, lint, type checks and builds | Passed |
| Python unit tests | 14 passed |
| Vitest, PostgreSQL API integration and Chromium | One test passed in each suite |
| Database restart and isolated restore | Passed within the limits above |
| Routing, recovery and passive sensor | Passed the live checks described above |
| Wazuh preflight | Blocked |
| Overall make verify | Exit 2 at the explicit incomplete-gate check after implemented checks passed |

The Wazuh 5.0.0 candidate archive checksum, four Linux amd64 manifests and kernel map count of 262144 passed inspection. Available memory measured 4,860,568 KiB. The local preflight stopped before deployment against the [documented 8 GB single-node requirement](https://documentation.wazuh.com/current/deployment-options/docker/index.html). The upstream file also publishes wildcard ports. No native release was selected or started.

The next milestone is safe Wazuh provisioning, two enrolled sources, native custom findings and a durable consumer linking a genuine observation to a case. Further work includes management and AAA telemetry, NetBox, Oxidized, persistent tickets, the full console, Shuffle, bounded response and restoration, monitoring and paired evaluation. No detection accuracy or analyst time savings were measured.

The session ended with the routing lab removed, PostgreSQL stopped with its volume retained and no active restriction. No changes were committed or pushed. See the [operations guide](OPERATIONS.md) for reproduction commands and the [architecture notes](../architecture/README.md) for trust boundaries.

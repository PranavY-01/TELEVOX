# TELEVOX implementation status

2026-12-29 · Ubuntu x86-64 / WSL2 · Docker Desktop Linux 29.5.2, Compose 5.1.4 · develop 238de36072e2c8cc17028abf9792df1203fd2f7b36c177f134d89179fbd8429d · dirty working tree, original untracked brief and Windows metadata preserved.

**Partial implementation.** The database-backed replay console and live routing lab run separately. There is no native SIEM-to-case trace or live response. No gate with missing mandatory proof is complete.

| Gate | Evidence and remaining work |
|---|---|
| G0 | Verified isolated test. Python 3.14.4, pip 26.3.1, Node 24.24.0 and npm 11.21.3. Clean copy make bootstrap lint test build exited 0. Python lock in backend, npm lock in frontend. Remote workflow and SHA-256 checkout compatibility unverified. |
| G1 | Blocked. make check-p0 exited nonzero after archive checksum, four amd64 manifests and map count 262144 passed. MemAvailable 4860568 KiB, engine total 8024920064 bytes. No native stack selected. security/wazuh/candidates.txt records inspected manifests. Need sufficient memory, safe TLS and ports, two enrolled sources, native rules and retrieval. |
| G2 | Verified live subset. make up-lab test-lab and make test-routing-recovery exited 0. Five OSPF adjacencies, two BGP sessions. R1 next hop 10.210.13.3 → 10.210.12.3 → 10.210.13.3 with brief unreachable interval. R5 withdrawal made A unreachable while B responded. All four final HTTP probes passed. runtime/recovery.log. Passive Snort 3.10.0.0 / DAQ 3.0.23, make test-sensor exited 0, runtime/snort.AMt2gl. Management, AAA, relay and Wazuh mapping pending. |
| G3 | Verified replay. Internal-only DB bridge refused host access. A second dedicated local bridge restored 127.0.0.1:5433. Alembic 001 and two seed runs exited 0. PostgreSQL 17.10 retained three cases, eight events and twelve links. No live worker. |
| G4 | Verified isolated test for change comparison and routing freshness only. No integrated NetBox, Oxidized, accounting, inventory or topology service. |
| G5 | Verified replay. Chromium login, source filter, six linked facts, monitor decision, reload and logout passed. Limited queue and detail pages. Local inbox rows only. No derived export. |
| G6 | Verified isolated test for in-memory dry-run review only. No executable authority. No persistent approvals, live leases, Shuffle, Active Response or verified enforcement. |
| G7 | Verified isolated test. make validate lint test build test-integration test-restore passed. Restore into disposable networkless PostgreSQL counted twelve links. Idle sample DB 31.25 MiB, routers 18–27 MiB each. No peak study, metrics stack, full hardening or GUI verification. |
| G8 | Blocked by G1 and incomplete integrations. No paired trials or safety sign-off. make verify intentionally returns nonzero. |

## Scenario evidence index

* T01–T03 have synthetic observations only. Run make test for grouped counts, time boundaries, identity checks and privilege alternatives. No live source attribution.
* T04–T05 have live forwarding, convergence and withdrawal checks only. No linked ticket. T13 has live sensor controls only. Run make up-lab test-lab test-routing-recovery test-sensor then make down-lab.
* T06–T07 and T14 lack provider and graph proof. T08 tests stale timer logic only. T15 covers combinations of one change with different approval and service inputs in tests/unit/test_domain.py. Retrospective persistence pending.
* T09 has local competing decisions and refusal checks via make test-safety. T10–T12 lack action, callback and recovery proof. Replay deduplication does not cover workflow idempotency.
* T16–T18 have partial restart, session, clean build and isolated restore checks. See make test-integration test-e2e test-restore. T19 remains blocked.

Next run make doctor and make check-p0 on a host with adequate available memory. Do not start the unmodified vendor file. Continue G1 isolated provisioning and source validation before claiming native detections. See [operations](OPERATIONS.md).

## Final local checks

Passive sensor 3/3 warm trials each produced exactly one matching alert. An initial restart browser check failed because a repeated reason matched two audit rows. A unique reason per test fixed the assertion. make test-e2e passed twice including the restart in make verify. Final make verify returned 2 at the explicit incomplete-gate guard after lint, types, 14 Python unit tests, one Vitest, builds, one PostgreSQL API test and Chromium passed. See runtime/verify.log. git diff --check passed and a pattern scan found no matching key material or credential URLs. Routing lab removed and database stopped with volume retained. Failed sensor containers removed. No active restriction.

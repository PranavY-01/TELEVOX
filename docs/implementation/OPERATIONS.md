# Local operations

Run Make from the repository root in Ubuntu Bash. Check Docker server availability, Linux mode, Ubuntu integration and port conflicts with `make doctor`. Leave Windows PostgreSQL untouched. For an occupied 5433 export DB_PORT to another free loopback port before invoking Make. Leave 5173 and 8000 free. The development server requires the literal origin http://127.0.0.1:5173 for mutations. This HTTP mode is limited to replay.

## Dependencies and tests

`make bootstrap` reuses backend/.venv. For an exact clean install use a fresh directory with Python 3.14 and the checked files. Run make bootstrap. For upgrades use a separate clean checkout, create the venv and run `backend/.venv/bin/python -m pip install -U -e 'backend[dev]'` followed by `backend/.venv/bin/python -m pip freeze --all --exclude-editable > backend/py314.lock`. Review the lock and rerun clean checks. Node is isolated from Windows npm. To update frontend packages prepend "$PWD/runtime/node/bin" to PATH and run npm install --save-exact from frontend for the selected releases.

`make up-core` provisions a dedicated database, `make migrate` upgrades it and `make seed` runs the fixed replay. These targets include their prerequisites. If a port fails, check `docker compose -f infrastructure/compose/data.yml port db 5432`. Expect only 127.0.0.1. Use pgAdmin with database televox, user reviewer and its private runtime file. Use tools/pgadmin/review.sql to inspect evidence. Reviewers cannot inspect sessions. In VS Code open the Linux root and select backend/.venv/bin/python. Use a breakpoint in correlate while running televox.seed from the root.

For browser tests with API and UI stopped, install the Chromium shell locally. On Ubuntu 26.04 missing NSS and ALSA libraries can be extracted locally as shown.

```bash
export PATH="$PWD/runtime/node/bin:$PATH"
export PLAYWRIGHT_BROWSERS_PATH="$PWD/runtime/browser"
(cd frontend && npx playwright install chromium --only-shell)
mkdir -p runtime/libs
(cd runtime/libs && apt-get download libnspr4 libnss3 libasound2t64 && for file in *.deb; do dpkg-deb -x "$file" .; done)
make test-e2e
```

The browser test appends a monitoring decision to the replay database. Keep related-success open for this check. Unit tests run without Docker. Integration tests use the local replay database. Restore uses an isolated disposable PostgreSQL with no network and a memory-backed data directory. It checks link count and skips ACL restoration. Keep backups private. No automatic purging. `make down` removes the data container and networks while retaining its volume.

## Production-plane lab

Check Windows and VPN routes for conflicts with the plan in infrastructure/networks/production.yml. The renderer checks Ubuntu and Docker routes. Use `make up-lab`, then `make test-lab`. Expect five OSPF adjacencies counted at both ends, four BGP peer views and four successful HTTP results. Inspect runtime/lab.log if output was redirected there. Run `make test-routing-recovery` only on this disposable lab. It temporarily lowers R1 core13 and later withdraws the R5 service network. In case of interruption run `make down-lab up-lab test-lab` to recreate from the baseline. Finish with `make down-lab`. These routers require NET_ADMIN and SYS_ADMIN for the pinned FRR binaries. Restrict use to this isolated lab. Never attach external interfaces.

## Native gate

`make check-p0` verifies the archive checksum, kernel map count and amd64 manifests. It exits nonzero while native validation remains open. Stage the lab separately and recheck available memory. The vendor compose file exposes wildcard ports and must never be started directly. Certificate generation, agent enrolment, native rules, retrieval and recovery are pending. Do not use the replay to certify these. `make verify` intentionally fails overall until integrated checks exist.


## Passive marker

After make test-lab, run make test-sensor with the routing lab still running. The script uses the pinned Cisco Talos image, checks edge35 on R3 and launches a passive pcap listener. Docker runs that image with UID 0, NET_RAW for the socket and DAC_OVERRIDE to access the image's private binary directory. Other capabilities are dropped, the root filesystem and rules are read-only, and the temporary output directory is private. The packet socket failed under the image's default user. Checksum verification is disabled for virtual interfaces. The sensor checks a literal marker in cleartext TCP to port 8080. It does not parse encrypted sessions. Expect three stimulus requests plus a final near miss to release the capture loop on shutdown. The result requires one JSON alert for rule 1:1000001:1 and matching endpoint addresses. Timestamp year and timezone are unresolved. A nonzero result needs inspection of the newest runtime/snort.*/final.log. There is no Wazuh handoff yet.

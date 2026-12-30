# TELEVOX

Telecom Network Operations Security Monitoring & Response Platform

A local investigation console for comparing authentication and privilege evidence with operational context. The current application uses labelled replay records and has no enforcement path. The separate FRR lab runs real routing protocols. [Implementation status](docs/implementation/STATUS.md) distinguishes these from pending Wazuh and provider work.

## Run the replay

From Ubuntu x86-64 under WSL2 with Docker Desktop Linux integration, Python 3.14 with venv, Git, make, curl, xz, jq and iproute2 installed, run from the repository root.

```bash
make doctor
make bootstrap
make validate
make demo-offline
```

Bootstrap installs Linux Node 24.24.0 under runtime and the Python package under backend/.venv. The first run needs network access for dependencies and postgres:17.10-alpine. Subsequent demo runs reuse those caches. Leave the terminal running.

Open [the console](http://127.0.0.1:5173) using that exact origin. Sign in as `operator`. Retrieve the generated password privately from `runtime/operator` using a local editor. Avoid sharing its contents. Select jump01, open related-success and compare the five failures and matching success. Choose monitoring and record why independent evidence is still needed. Refresh to inspect history. The three cases and operator decisions persist across starts. The [API docs](http://127.0.0.1:8000/docs) and database on 127.0.0.1 port 5433 are for local development only.

Press Ctrl+C before running browser checks or stopping the database. Keep runtime credentials with the named volume. Deleting the credentials will break access to an existing database.

```bash
make lint test build test-integration
make backup test-restore
make stop
```

See [operations and recovery](docs/implementation/OPERATIONS.md) for browser setup, routing, verification limits and shutdown. [Architecture](docs/architecture/README.md) describes how to interpret results.


SHELL := /bin/bash
export PATH := $(CURDIR)/backend/.venv/bin:$(CURDIR)/runtime/node/bin:$(PATH)
export PLAYWRIGHT_BROWSERS_PATH := $(CURDIR)/runtime/browser
DC = docker compose -f infrastructure/compose/data.yml
PY = backend/televox database tests
.PHONY: help doctor bootstrap validate up-core migrate seed demo-offline lint build test test-integration test-e2e status stop down verify backup test-restore
help:
	@echo 'doctor bootstrap validate up-core migrate seed demo-offline lint build test test-integration test-e2e backup test-restore status stop down check-p0 up-lab test-lab test-routing-recovery test-sensor down-lab test-safety verify'
doctor:
	python3 --version
	git rev-parse --show-object-format
	docker version
	docker compose version
	df -h .
	free -h
	ip route
	ss -lnt | grep -E ':(5173|8000|5433|8443|9090|3000|8080|3443) ' || true
bootstrap:
	mkdir -p runtime
	test -x backend/.venv/bin/python || python3 -m venv backend/.venv
	backend/.venv/bin/python -m pip install -r backend/py314.lock
	backend/.venv/bin/python -m pip install --no-build-isolation --no-deps -e backend
	backend/.venv/bin/python -m pip check
	test -x runtime/node/bin/node || bash frontend/node.sh
	test "$$(node -v)" = v24.24.0
	cd frontend && npm ci --no-audit --no-fund
	python database/init.py
validate:
	$(DC) config -q
	@for f in runtime/operator captures/probe.pcap .env backend/.venv/bin/python frontend/node_modules/test host.key; do git check-ignore -q $$f || exit 1; done
up-core:
	mkdir -p runtime
	python database/init.py
	$(DC) up -d --wait --wait-timeout 60
	python database/init.py --roles
migrate: up-core
	alembic upgrade head
seed: migrate
	python -m televox.seed
demo-offline: seed
	@set -eu; uvicorn televox.api:app --host 127.0.0.1 & pid=$$!; trap 'kill $$pid 2>/dev/null || true' EXIT; sleep 1; kill -0 $$pid; cd frontend; npm run dev
lint:
	ruff check $(PY)
	ruff format --check $(PY)
	mypy backend/televox
	cd frontend && npm run lint
test:
	pytest -q tests/unit
	cd frontend && npm test
build:
	python -m build --no-isolation --wheel backend
	cd frontend && npm run build
test-integration: seed
	pytest -q tests/integration
test-e2e: seed
	cd frontend && LD_LIBRARY_PATH="$(CURDIR)/runtime/libs/usr/lib/x86_64-linux-gnu" npm run e2e
status:
	$(DC) ps
	@cat docs/implementation/STATUS.md
stop:
	$(DC) stop
down:
	$(DC) down
backup:
	@umask 077; dest=$$(mktemp runtime/televox.XXXXXXXX.dump); $(DC) exec -T db pg_dump -U postgres -Fc televox > "$$dest" && echo "$$dest"
test-restore:
	bash scripts/restore.sh
verify: validate lint test build test-integration test-e2e
	@echo "Blocked: native Wazuh, integrated routing and recovery gates remain open"; exit 1

ROUTE = docker compose -f runtime/routing/compose.yml
up-lab:
	python lab/routers/render.py
	$(ROUTE) config -q
	$(ROUTE) up -d
test-lab:
	bash scripts/probe.sh
down-lab:
	$(ROUTE) down
check-p0:
	bash security/wazuh/preflight.sh
test-routing-recovery:
	bash scripts/fault.sh
test-sensor:
	bash security/snort/test.sh
test-safety:
	pytest -q tests/unit/test_governance.py

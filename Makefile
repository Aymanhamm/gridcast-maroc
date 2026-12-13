# GridCast Maroc - common commands.
# Windows: GNU make (ezwinports) runs recipes with cmd.exe.

ifeq ($(OS),Windows_NT)
SHELL := cmd.exe
PY    := .venv\Scripts\python.exe
# DVC stages call `python`: make sure it is the venv interpreter
export PATH := $(CURDIR)/.venv/Scripts;$(PATH)
else
PY    := .venv/bin/python
export PATH := $(CURDIR)/.venv/bin:$(PATH)
endif
DVC := $(PY) -m dvc
# Rich console output (Prefect) needs UTF-8 on Windows
export PYTHONUTF8 := 1

.PHONY: help setup ingest repro push pull test register gates promote retrain drift mlflow-up mlflow-ui mlflow-ui-archive up down logs prefect-server prefect-deploy prefect-worker k8s-all k8s-status k8s-release k8s-broken k8s-rollback k8s-down load-test sim-init sim-bootstrap sim-step sim-heatwave sim-status sim-reset web-build web-up

help:
	@echo setup   - create .venv (Python 3.12) and install requirements
	@echo ingest  - download raw datasets (UCI 849, UCI 1158) into data/raw
	@echo repro   - run the DVC pipeline (dvc repro)
	@echo push    - push DVC-tracked data to the local remote
	@echo pull    - pull DVC-tracked data from the local remote
	@echo test    - run pytest
	@echo register / gates / promote - registry steps (challenger, quality gates, promotion)
	@echo retrain - run the Prefect retrain flow locally (FORCE=1 to force training)
	@echo drift   - run the Prefect drift_check flow locally
	@echo sim-init / sim-bootstrap / sim-step [WEEKS=1] / sim-heatwave [WEEKS=2] / sim-status / sim-reset - drift simulator
	@echo web-build / web-up - Flutter web app (same code as Android) on http://localhost:8081
	@echo mlflow-up      - MLflow server (docker) on http://localhost:5000, needed by repro/retrain
	@echo up / down / logs - full docker-compose stack (mlflow, api, prefect-server, prefect-worker)
	@echo prefect-server - Prefect server and UI on http://127.0.0.1:4200
	@echo prefect-deploy - create the work pool and the scheduled deployments
	@echo prefect-worker - start a process worker for the gridcast pool
	@echo k8s-all        - kind cluster + images + deploy (k8s-status, k8s-release TAG=v2, k8s-broken, k8s-rollback, k8s-down)
	@echo load-test      - load test of the API on http://127.0.0.1:8095 (DURATION=60)

setup:
	uv venv --allow-existing --python 3.12 .venv
	uv pip install --python $(PY) -r requirements.txt -e .

ingest:
	$(PY) -m gridcast.data.ingest_tetouan
	$(PY) -m gridcast.data.ingest_morocco
	$(DVC) add data/raw

repro:
	$(DVC) repro

push:
	$(DVC) push

pull:
	$(DVC) pull

test:
	$(PY) -m pytest -q

register:
	$(PY) -m gridcast.registry.register

gates:
	$(PY) -m gridcast.gates.gates

promote:
	$(PY) -m gridcast.registry.promote

retrain:
	$(PY) flows/retrain.py $(if $(FORCE),--force,)

drift:
	$(PY) flows/drift_check.py

# --- drift simulator (production replay of 2017, simulator/replay.py; settings: params.yaml > simulator)
# --- Flutter web client (same app as Android) on http://localhost:8081
web-build:
	cd mobile/gridcast_app && flutter build web --release

web-up:
	docker compose --profile web up -d web

sim-init:
	$(PY) simulator/replay.py init

sim-bootstrap:
	$(PY) simulator/replay.py bootstrap

sim-step:
	$(PY) simulator/replay.py step --weeks $(or $(WEEKS),1)

sim-heatwave:
	$(PY) simulator/replay.py step --weeks $(or $(WEEKS),2) --heatwave

sim-status:
	$(PY) simulator/replay.py status

sim-reset:
	$(PY) simulator/replay.py reset

mlflow-up:
	docker compose up -d mlflow
	@echo MLflow: http://localhost:5000

mlflow-ui: mlflow-up

mlflow-ui-archive:
	$(PY) -m mlflow ui --backend-store-uri sqlite:///mlflow.db --port 5001

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f --tail 50

prefect-server:
	$(PY) -m prefect server start

prefect-deploy:
	-$(PY) -m prefect work-pool create gridcast-pool --type process
	$(PY) flows/deploy.py

prefect-worker:
	$(PY) -m prefect worker start --pool gridcast-pool

# --- Kubernetes (kind) - Sprint 5, see docs/guide_manuel/09_demo_kubernetes.md
k8s-all:
	$(PY) scripts/k8s.py all

k8s-status:
	$(PY) scripts/k8s.py status

k8s-release:
	$(PY) scripts/k8s.py release $(if $(TAG),$(TAG),v2)

k8s-broken:
	$(PY) scripts/k8s.py broken

k8s-rollback:
	$(PY) scripts/k8s.py rollback

k8s-down:
	$(PY) scripts/k8s.py down

load-test:
	$(PY) scripts/load_test.py $(if $(DURATION),--duration $(DURATION),)

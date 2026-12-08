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

.PHONY: help setup ingest repro push pull test clean-data

help:
	@echo setup   - create .venv (Python 3.12) and install requirements
	@echo ingest  - download raw datasets (UCI 849, UCI 1158) into data/raw
	@echo repro   - run the DVC pipeline (dvc repro)
	@echo push    - push DVC-tracked data to the local remote
	@echo pull    - pull DVC-tracked data from the local remote
	@echo test    - run pytest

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

PYTHON ?= $(shell command -v python3.14 || command -v python3.13 || command -v python3.12 || command -v python3.11 || command -v python3)

.PHONY: build verify-functional verify-binsec verify-ct verify-table verify

build:
	$(PYTHON) tools/build.py

verify-functional: build
	$(PYTHON) tools/verify-functional.py

verify-binsec: build
	$(PYTHON) tools/verify-binsec.py

verify-ct: build
	$(PYTHON) tools/verify-binsec.py --implementation ct

verify-table: build
	$(PYTHON) tools/verify-binsec.py --implementation table

verify: build
	$(PYTHON) tools/verify-functional.py
	$(PYTHON) tools/verify-binsec.py


.PHONY: help venv test build deploy smoke clean ddl seed-json

NS ?= llmhub
PY ?= .venv/bin/python

help:
	@echo "make venv     - create .venv and install common + test deps"
	@echo "make test     - run unit + integration tests (sqlite)"
	@echo "make ddl      - regenerate db/migrations/0001_init.sql from the ORM"
	@echo "make deploy   - build images into minikube + helm install"
	@echo "make smoke    - end-to-end verification against the deployed gateway"
	@echo "make clean    - helm uninstall + delete namespace"

venv:
	python3 -m venv .venv
	$(PY) -m pip install -q --upgrade pip
	$(PY) -m pip install -q -e ./services/common "fastapi>=0.110,<1" "uvicorn[standard]>=0.27" "httpx>=0.27" pytest

test:
	$(PY) -m pytest tests/ -q

ddl:
	$(PY) db/gen_ddl.py

seed-json:
	$(PY) db/seed/seed.py --json

deploy:
	bash deploy/scripts/deploy-minikube.sh

smoke:
	NS=$(NS) bash deploy/scripts/smoke-test.sh

clean:
	-helm uninstall llmhub -n $(NS)
	-kubectl delete namespace $(NS)

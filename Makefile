PYTHON_DIR ?= $(CURDIR)/.venv/bin
PYTHON ?= $(PYTHON_DIR)/python
CLEAN_PATH = $(PYTHON_DIR):$(HOME)/sysbin:/usr/bin:/bin
RESULTS ?= experimento/resultados_v0.2
PYTHONPATH := backend
RUN = env PATH="$(CLEAN_PATH)" PYTHONPATH=$(PYTHONPATH)

.PHONY: preparar-experimento reproducir dataset dataset-sudo metricas bootstrap exclusiones latencia regresion figuras apendice intervalos

preparar-experimento:
	python3 -m venv .venv
	$(PYTHON) -m pip install -r backend/requirements.lock.txt -r experimento/requirements-analysis.txt
	mkdir -p "$(HOME)/sysbin"
	ln -sfn /usr/sbin/sysctl "$(HOME)/sysbin/sysctl"

reproducir: dataset metricas bootstrap exclusiones latencia regresion figuras apendice

dataset:
	$(RUN) $(PYTHON) experimento/scripts/build_dataset.py $(RESULTS)

dataset-sudo:
	sudo env "PATH=$(CLEAN_PATH)" "PYTHONPATH=$(PYTHONPATH)" "$(PYTHON)" experimento/scripts/build_dataset.py $(RESULTS)

metricas:
	$(RUN) $(PYTHON) docs/scripts/analyze.py --experiment-dir $(RESULTS)

bootstrap:
	$(RUN) $(PYTHON) docs/scripts/bootstrap_by_host.py --source $(RESULTS)/check_results.csv --output docs/tablas/metricas_bootstrap_v0.2.json

exclusiones:
	$(RUN) $(PYTHON) docs/scripts/analizar_exclusiones.py --source $(RESULTS)/check_results.csv --output docs/tablas/exclusiones_v0.2.json

latencia:
	$(RUN) $(PYTHON) docs/scripts/analizar_latencia_shim.py $(RESULTS) --table docs/tablas/latencia_por_control_v0.2.csv --summary docs/tablas/latencia_shim_v0.2.json --figure docs/figuras/figura2_latencia_invocaciones.png

regresion:
	$(RUN) $(PYTHON) docs/scripts/regresion_v01_v02.py --v02 $(RESULTS)/check_results.csv --csv docs/tablas/regresion_v01_v02.csv --md docs/tablas/regresion_v01_v02.md

figuras:
	$(RUN) $(PYTHON) docs/scripts/figuras_comparativas.py --v02 $(RESULTS)

apendice:
	$(RUN) $(PYTHON) docs/scripts/generar_apendice.py

intervalos:
	$(RUN) $(PYTHON) docs/scripts/intervalos_clopper_pearson.py --baseline experimento/baseline_v0.1/check_results.csv --v02 $(RESULTS)/check_results.csv --output docs/tablas/intervalos_discrepancia_cp.json --markdown docs/tablas/intervalos_discrepancia_cp.md

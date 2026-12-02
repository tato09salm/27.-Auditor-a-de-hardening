PYTHON ?= python3
RESULTS ?= experimento/resultados_v0.2
PYTHONPATH := backend

.PHONY: reproducir dataset metricas bootstrap exclusiones latencia regresion figuras apendice

reproducir: dataset metricas bootstrap exclusiones latencia regresion figuras apendice

dataset:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) experimento/scripts/build_dataset.py $(RESULTS)

metricas:
	$(PYTHON) docs/scripts/analyze.py --experiment-dir $(RESULTS)

bootstrap:
	$(PYTHON) docs/scripts/bootstrap_by_host.py --source $(RESULTS)/check_results.csv --output docs/tablas/metricas_bootstrap_v0.2.json

exclusiones:
	$(PYTHON) docs/scripts/analizar_exclusiones.py --source $(RESULTS)/check_results.csv --output docs/tablas/exclusiones_v0.2.json

latencia:
	$(PYTHON) docs/scripts/analizar_latencia_shim.py $(RESULTS) --table docs/tablas/latencia_por_control_v0.2.csv --summary docs/tablas/latencia_shim_v0.2.json --figure docs/figuras/figura2_latencia_invocaciones.png

regresion:
	$(PYTHON) docs/scripts/regresion_v01_v02.py --v02 $(RESULTS)/check_results.csv --csv docs/tablas/regresion_v01_v02.csv --md docs/tablas/regresion_v01_v02.md

figuras:
	$(PYTHON) docs/scripts/figuras_comparativas.py --v02 $(RESULTS)

apendice:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) docs/scripts/generar_apendice.py

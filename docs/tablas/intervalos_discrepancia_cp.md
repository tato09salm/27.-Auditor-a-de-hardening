# Intervalos exactos de Clopper–Pearson para discrepancias

Intervalos bilaterales exactos al 95 %, calculados desde las filas sin fallas inyectadas de los CSV fuente.

| Versión y base | Discrepancias | Tasa de discrepancia | IC exacto 95 % de discrepancia | IC complementario de concordancia |
| --- | ---: | ---: | ---: | ---: |
| v0.1 discrepancias en filas evaluables | 80/3197 | 2.5023 % | 1.9891 %–3.1048 % | 96.8952 %–98.0109 % |
| v0.1 discrepancias binarias | 80/3126 | 2.5592 % | 2.0344 %–3.1751 % | 96.8249 %–97.9656 % |
| v0.2 discrepancias en filas evaluables | 0/3197 | 0.0000 % | 0.0000 %–0.1153 % | 99.8847 %–100.0000 % |
| v0.2 discrepancias binarias | 0/3126 | 0.0000 % | 0.0000 %–0.1179 % | 99.8821 %–100.0000 % |

Con 0 discrepancias en todas las remuestras por host, el bootstrap percentil para concordancia degenera en [1, 1]; el IC exacto binomial informa la incertidumbre por fila bajo el supuesto binomial.

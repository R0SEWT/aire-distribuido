<!-- Generado por tablas.py desde reports/metricas_tb2.json. No editar a mano. -->

::: {#tbl-entrenamiento-compose tbl-colwidths="[9,11,7,21,12,13,12,15]"}
| Réplicas | Filas | Nodos | Total (ms): mediana (mín. a máx.) | En rondas (ms) | Fuera de rondas (ms) | Una ronda, p50 (ms) | Mediana de 1 nodo ÷ mediana |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 65 873 | 1 | 49,9 (42,7 a 54,6) | 15,3 | 34,6 | 0,294 | 1,00 |
| 1 | 65 873 | 2 | 55,2 (51,1 a 58,5) | 18,9 | 36,9 | 0,360 | 0,90 |
| 1 | 65 873 | 3 | 60,4 (53,1 a 67,4) | 19,5 | 39,9 | 0,387 | 0,82 |
| 10 | 658 730 | 1 | 125,1 (112,5 a 137,7) | 76,7 | 42,4 | 1,69 | 1,00 |
| 10 | 658 730 | 2 | 123,0 (118,8 a 147,6) | 82,2 | 40,9 | 1,71 | 1,02 |
| 10 | 658 730 | 3 | 133,1 (121,4 a 317,2) | 89,1 | 43,0 | 1,89 | 0,94 |
| 50 | 3 293 650 | 1 | 405,0 (378,3 a 458,1) | 335,8 | 66,1 | 7,43 | 1,00 |
| 50 | 3 293 650 | 2 | 382,7 (363,1 a 632,0) | 326,7 | 57,0 | 7,34 | 1,06 |
| 50 | 3 293 650 | 3 | 413,5 (375,1 a 504,6) | 356,2 | 57,3 | 7,86 | 0,98 |

El entrenamiento distribuido por la API real del Compose, por nodos y réplicas del gold
:::

*Nota.* Fuente: `reports/entrenamiento_compose.json`, escrito por `python3 scripts/medir_entrenamiento.py --api http://localhost:8080 --nodos 1,2,3 --replicas 1,10,50 …` el 28/11/2026 en rosewt-lenovo (14 CPU lógicas), commit `832bb87`; `ms_total` lo mide la API y se lee de MongoDB (`GET /api/entrenamientos/{id}`). Mediana de 5 repeticiones por configuración, todas terminadas, con 44 iteraciones; la mayor diferencia con el K-Means secuencial fue 1,4 × 10⁻¹⁴. «En rondas» suma la barrera de cada iteración (el cómputo de los nodos más la red); «fuera de rondas» es el resto: la carga del gold en los nodos, la fusión y el cierre. Cada columna es la mediana de esa medida, así que las dos partes no suman exactamente el total. Cada nodo usó 14 workers, y la carga de la máquina (promedio de 1 minuto) llegó a 3,5. Los nodos son contenedores en la misma máquina (14 CPU lógicas) y cada uno usa 14 workers: sumar nodos no suma CPU, solo reparto y barrera. Por eso no se espera speedup con más nodos; lo que se ve es el costo del protocolo y cuánto crece el tiempo con el tamaño (réplicas). El entrenamiento con nodos en máquinas distintas no está medido en estos informes; barrera_laboratorio da la latencia de la barrera con 3 y 4 PC del laboratorio.

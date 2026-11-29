<!-- Generado por tablas.py desde reports/metricas_tb2.json. No editar a mano. -->

::: {#tbl-cargador-bloques tbl-colwidths="[10,9,13,13,11,13,14,11]"}
| Bloque (MiB) | Bloques | Linux, 1 worker (s) | Linux, 4 workers (s) | Linux, speedup | Windows, 1 worker (s) | Windows, 4 workers (s) | Windows, speedup |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 | 79 | 3,26 | 1,24 | 2,63 | 4,09 | 1,10 | 3,73 |
| 64 | 20 | 3,90 | 1,52 | 2,56 | 4,26 | 1,20 | 3,56 |
| 128 | 10 | 3,90 | 1,74 | 2,24 | 4,15 | 1,32 | 3,14 |

La carga completa del CSV de OEFA por tamaño de bloque, con 1 y 4 workers
:::

*Nota.* Fuente: `reports/benchmark_cargador_linux.json` (28/11/2026, rosewt-lenovo, 14 CPU lógicas, commit `832bb87`) y `reports/benchmark_cargador_windows.json` (07/11/2026, 32 CPU lógicas, commit `f49e4ca`), vía `reports/metricas_tb2.json`. Mediana de 10 cargas del archivo completo (2 883 877 filas largas) por configuración; el speedup es el cociente de las medianas de 1 y de 4 workers.

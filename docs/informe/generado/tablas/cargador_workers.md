<!-- Generado por tablas.py desde reports/metricas_tb2.json. No editar a mano. -->

::: {#tbl-cargador-workers tbl-colwidths="[10,16,12,16,12,18,12]"}
| Workers | Linux 01/11 (s) | Speedup | Linux 28/11 (s) | Speedup | Windows 07/11 (s) | Speedup |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 6,68 | 1,00 | 4,05 | 1,00 | 4,26 | 1,00 |
| 2 | 3,68 | 1,82 | 2,39 | 1,70 | 2,06 | 2,06 |
| 4 | 2,36 | 2,84 | 1,59 | 2,55 | 1,16 | 3,67 |
| 8 | 1,59 | 4,22 | 1,26 | 3,21 | 0,795 | 5,36 |
| 12 | 1,35 | 4,95 | 1,22 | 3,34 | 0,794 | 5,36 |

La carga completa del CSV de OEFA por número de workers, con bloques de 64 MiB
:::

*Nota.* Fuente: `reports/benchmark_cargador_linux.json` (28/11/2026, rosewt-lenovo, 14 CPU lógicas, commit `832bb87`) y `reports/benchmark_cargador_windows.json` (07/11/2026, 32 CPU lógicas, commit `f49e4ca`), vía `reports/metricas_tb2.json`; la primera serie, `reports/benchmark_cargador.json` (01/11/2026, rosewt-lenovo, commit `6fb3b00`), es la de la PC3. Mediana de cada configuración; el speedup es contra 1 worker de la misma serie. Las tres series son de días y condiciones distintas: se comparan dentro de cada serie, no entre ellas. La @tbl-cargador-bloques y esta son corridas distintas del mismo día (`scripts/benchmark-bloques.py` y `cmd/cargar -bench`): por eso la misma configuración en Linux, 64 MiB con 1 worker, da 3,90 s en una y 4,05 s en la otra.

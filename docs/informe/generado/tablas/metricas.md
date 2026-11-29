<!-- Generado por tablas.py desde reports/metricas_tb2.json. No editar a mano. -->

::: {#tbl-metricas tbl-colwidths="[20,11,10,8,33,8,10]"}
| Medición | Máquina | Fecha | Commit | Comando | Repeticiones | Detalle |
|:---|:---|:---|:---|:---|---:|:---|
| Cargador por workers, Linux (PC3) | rosewt-lenovo | 01/11/2026 | `6fb3b00` | `cmd/cargar -entrada data/bronze/1a_Vigilancia y Seguimiento ambiental en la calidad del aire.csv -workers …` | 10 | @tbl-bench-cargador |
| Cargador por bloque y por workers, Linux | rosewt-lenovo | 28/11/2026 | `832bb87` | `python3 scripts/benchmark-bloques.py cargar data/bronze/1a_Vigilancia y Seguimiento ambiental en la …` | 10 | @tbl-cargador-bloques, @tbl-cargador-workers |
| Cargador por bloque y por workers, Windows | no registrada | 07/11/2026 | `f49e4ca` | `scripts/benchmark-bloques.py <cargador> <entrada> <salida> && cmd/cargar -bloque 64MB -workers 1,2,4,8,12 …` | 10 | @tbl-cargador-bloques, @tbl-cargador-workers |
| K-Means paralelo por workers y chunk (PC3) | rosewt-lenovo | 01/11/2026 | `6fb3b00` | `cmd/benchmark -workers 1,2,4,8,12 -chunk 1000,10000 -repes 5` | 5 | @tbl-bench-kmeans |
| K-Means distribuido con nodos locales (PC4) | rosewt-lenovo | 20/11/2026 | `c69dae4` | `cmd/distribuido -nodos N [-replicas R] con N procesos de cmd/nodo` | 1 | @tbl-distribuido |
| Entrenamiento por la API del Compose, por nodos y réplicas | rosewt-lenovo | 28/11/2026 | `832bb87` | `python3 scripts/medir_entrenamiento.py --api http://localhost:8080 --nodos 1,2,3 --replicas 1,10,50 …` | 5 | @tbl-entrenamiento-compose |
| Barrera del protocolo con 3 y 4 PC del laboratorio | PC del laboratorio | 14/11/2026 | — | `cmd/smoke con 200 rondas` | 200 | @tbl-smoke |
| K-Means en las GPU del laboratorio (fuera del sistema) | H45-022, H45-023, H45-024, H45-025 | — | — | `notebooks / laboratorio (PyTorch)` | — | @tbl-gpu |
| Latencia de la predicción, PC4 | rosewt-lenovo | 21/11/2026 | `9216964` | `cmd/carga -url http://localhost:8080 -clientes 1,4,16,64 -pedidos 20000` | 20 000 | @tbl-api-latencia |
| Latencia de la predicción, TB2, directo a la API | rosewt-lenovo | 27/11/2026 | `6d91f4f` | `cmd/carga -url http://localhost:8080 -clientes 1,4,16,64 -pedidos 5000` | 5 000 | @tbl-latencia-tb2 |
| Latencia de la predicción, TB2, por Caddy | rosewt-lenovo | 27/11/2026 | `6d91f4f` | `cmd/carga -url http://localhost:8081 -clientes 1,4,16,64 -pedidos 5000` | 5 000 | @tbl-latencia-tb2 |
| Del pedido al evento del WebSocket, entre dos sesiones | no registrada | 28/11/2026 | — | `node docs/informe/capturas/tb2/pruebas/medir_ws.mjs http://localhost:8081` | 132 | @sec-latencia-tb2 |

Las mediciones de rendimiento del sistema, con su procedencia y dónde las detalla este informe
:::

*Nota.* Fuente: `reports/metricas_tb2.json`, escrito por `scripts/metricas_tb2.py`, que junta los informes de medición del repositorio sin medir nada: de cada uno guarda su archivo de origen y su SHA-256. rosewt-lenovo es la laptop de desarrollo (14 CPU lógicas); H45-0xx, los PC del laboratorio. Los nombres de máquina se registran normalizados (scripts/maquina.py). «—» o «no registrada»: la fuente no lo guardó. En el comando se quitaron las rutas absolutas de la máquina; el comando completo está en el consolidado.

# Observaciones del docente

Registro de lo que observó el docente en cada entrega, clasificado contra la rúbrica y con dónde se corrigió
(skill `revisar-entrega`, modo B). La rúbrica es la del enunciado del Trabajo Final
(`CC65-TB2-1ACC0065_202620.pdf`, pp. 12–14).

Clasificación: **cubierta** (la rúbrica de la entrega lo pide: se corrige, no se reclama), **base débil**
(solo sale de instrucciones generales), **error de hecho** (lo pedido ya estaba: se reclama con la evidencia).

## PC4 (Entregable 2), observaciones al informe

Resumidas; el detalle y dónde se atendió cada una está en la @tbl-correcciones del informe final.

| Fecha | Entrega | Observación (resumida) | Criterio | Clasificación | Causa | Corrección (dónde) | Estado |
|:---|:---|:---|:---|:---|:---|:---|:---|
| 2026-11 | PC4 | No explica el código Go de la distribución (`net.Listen`, `net.Dial`, puertos, patrones) | Implementación | Cubierta | Estaba con otras palabras (un nivel por encima de los labs) | `@sec-sockets` del informe final | Atendida en el TB2 |
| 2026-11 | PC4 | «Incorrecto: los chunks pasan a ser nodos, el WaitGroup pasa a ser una barrera a través de la red y el canal pasa a ser una conexión TCP» | Implementación | Cubierta | Afirmación incorrecta (analogía de una sesión de IA) | Inicio de `@sec-distribucion` y `@sec-modelo` | Atendida en el TB2 |
| 2026-11 | PC4 | No explica el código Go de la API ni cómo pasa la petición al clúster | Implementación | Cubierta | No estaba | `@sec-servidor` y `@sec-camino` | Atendida en el TB2 |
| 2026-11 | PC4 | No incluye el Dockerfile ni el `docker-compose` en el informe | Implementación (Docker) | Cubierta | Solo en el ZIP | `@sec-despliegue` | Atendida en el TB2 |
| 2026-11 | PC4 | No se ubica en el Kanban la tarea «Diagrama de entidades de MongoDB y Redis» | Informe (Kanban) | Error de hecho, en parte: la tarjeta #76 existía | Estaba pero no se encontraba (captura de 95 filas sin marcar) | Anexo B: enlaces directos y vista de tablero | Atendida en el TB2 |

## TB2 (Entregable 3), críticas en clase

Textuales del issue #132, donde Rody las anotó en clase.

| Fecha | Entrega | Observación (textual del issue #132) | Criterio | Clasificación | Causa | Corrección (dónde) | Estado |
|:---|:---|:---|:---|:---|:---|:---|:---|
| 2026-11-28 | TB2 | «Colocar esta hoja en horizontal, requisto para el deliverable de la TB2» (sobre la figura del modelo de datos) | Informe («hace buen uso del medio escrito») | Cubierta: Rody la anotó como requisito del entregable | Estaba, pero girada dentro de una página vertical | El modelo de datos y la arquitectura final, cada uno en su propia página horizontal (`::: apaisado`, `filtros/informe.lua` y `apaisado.py`) | Atendida |
| 2026-11-28 | TB2 | «tomas de tiempo de entremianeto y cargas en geeneral mucha metrica» | Implementación («métricas de rendimiento»); Evaluación experimental del Entregable 3 | Cubierta | Estaba disperso y corto: la latencia de la API, el speedup de la PC3 y la barrera de la PC4, sin un consolidado del entrenamiento ni de las cargas | `@sec-metricas-tb2`: las 12 mediciones con su procedencia, el entrenamiento por la API por nodos y réplicas (sin aceleración por nodos: contenedores en la misma máquina) y el cargador por bloque y por workers, con tablas y figuras de `tablas.py` (`reports/metricas_tb2.json`, PR #134) | Atendida |
| 2026-11-28 | TB2 | «diagrama del pipeline de entrenamiento y nodos distirbuidos» | Planteamiento («diagrama de arquitectura solución detallada») | Cubierta | Estaba en parte: la arquitectura y la iteración de la PC3, sin el pipeline de un entrenamiento por los nodos | El pipeline y la secuencia de un entrenamiento (`docs/diagramas/`, PR #135), en hojas horizontales y explicados en `@sec-pipeline-entrenamiento`; `@sec-camino` los cita | Atendida |
| 2026-11-28 | TB2 | «evidencia de que se guarda en la base de dato» | Enunciado: la API «persista métricas en MongoDB y Redis»; PC4: «Bases de datos: entidades y registros» | Cubierta | Estaba solo la de la PC4 (20/11, antes de la interfaz), y en parte como imagen | Qué escribe cada flujo y seis listados de texto con las consultas a MongoDB y Redis después de un recorrido desde la interfaz (`salidas-tb2/bases.txt`, PR #133), en `@sec-registros-tb2` | Atendida |
| 2026-11-28 | TB2 | «sus conclusiones de acorde a los objetivos especificos :D y sustentar con las pruebas y con todo lo que hemos hecho» | Informe («conclusiones entendibles y orientadas a resultados») | Cubierta | Estaba con otra estructura: conclusiones por tema, no una por objetivo | Conclusiones del TB2 reescritas: una por objetivo específico, en el mismo orden, con su prueba | Atendida |

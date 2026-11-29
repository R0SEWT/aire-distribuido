<!-- Generado por tablas.py desde docs/informe/salidas-tb2/bases.txt. No editar a mano. -->

::: {#lst-salida-bases-redis}
```text
$ docker compose -p aire-tb2-bases exec -T redis redis-cli DBSIZE
16

$ docker compose -p aire-tb2-bases exec -T redis redis-cli --scan --pattern 'modelo:*'
modelo:activo

$ docker compose -p aire-tb2-bases exec -T redis redis-cli --scan --pattern \
    'entrenamiento:*'
entrenamiento:e-20261128-1949:punto

$ docker compose -p aire-tb2-bases exec -T redis redis-cli --scan --pattern \
    'estacion:*' | wc -l
14

$ docker compose -p aire-tb2-bases exec -T redis redis-cli GET \
    estacion:CA-ESP-01:regimen
{"fecha_hora":"2021-12-22T00:00:00-05:00","regimen":0,"excede_eca":false,"media_24h":{ \
    "pm2_5":22.59166666666667,"pm10":131.9,"lecturas":24},"alerta":true,"inca":"modera \
    da","ts":"2026-11-28T19:49:27-05:00"}

$ docker compose -p aire-tb2-bases exec -T redis redis-cli GET \
    entrenamiento:e-20261128-1949:punto
{"iter":44,"centroides":[[-0.3810318622031203,-0.37347837176132137],[3.829269219640119 \
    5,4.165192564331025],[0.7708406277322729,0.7164537638219931]]}

$ docker compose -p aire-tb2-bases exec -T redis redis-cli GET modelo:activo | jq -c \
    '{_id, origen, activo, creado}'
{"_id":"entrenado-e-20261128-1949","origen":"e-20261128-1949","activo":true,"creado":" \
    2026-11-28T19:49:37.446-05:00"}
```

Redis después del recorrido: las claves, el estado de CA-ESP-01, el punto de control y el modelo activo (salida real, `docs/informe/salidas-tb2/bases.txt`)
:::

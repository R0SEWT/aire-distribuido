<!-- Generado por tablas.py desde docs/informe/salidas-tb2/bases.txt. No editar a mano. -->

::: {#lst-salida-bases-mongo}
```text
$ docker compose -p aire-tb2-bases exec -T mongo mongosh --quiet aire_distribuido \
    --eval 'for (const c of ["estaciones","predicciones","modelos","entrenamientos","e \
    ventos_cluster"]) print(c.padEnd(16), db.getCollection(c).countDocuments({}))'
estaciones       33
predicciones     717
modelos          2
entrenamientos   1
eventos_cluster  6

$ docker compose -p aire-tb2-bases exec -T mongo mongosh --quiet aire_distribuido \
    --eval 'db.predicciones.aggregate([{$group:{_id:"$estacion",n:{$sum:1},alertas:{$s \
    um:{$cond:["$alerta",1,0]}}}},{$sort:{_id:1}}]).forEach(d=>print(d._id.padEnd(12), \
    String(d.n).padStart(5), String(d.alertas).padStart(5)))'
CA-AYAS-01      50     0
CA-CG-01        48     0
CA-CH-03        48     0
CA-COLQ-01      48     0
CA-CP-01        48     0
CA-ESP-01       94    18
CA-HU-04        48    31
CA-HU-09        47     2
CA-HUA-01       48     0
CA-HUAR-01      48     0
CA-MAC-01       48     0
CA-ROM-01       48     0
CA-SOC-01       48     0
CA-TAL-01       46     0
```

MongoDB después del recorrido desde la interfaz: documentos por colección, y predicciones y alertas por estación (salida real, `docs/informe/salidas-tb2/bases.txt`)
:::

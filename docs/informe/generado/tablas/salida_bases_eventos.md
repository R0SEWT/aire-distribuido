<!-- Generado por tablas.py desde docs/informe/salidas-tb2/bases.txt. No editar a mano. -->

::: {#lst-salida-bases-eventos}
```text
$ docker compose -p aire-tb2-bases exec -T mongo mongosh --quiet aire_distribuido \
    --eval 'db.eventos_cluster.find().sort({ts:-1}).limit(6).forEach(printjson)'
{
  _id: ObjectId('6b0b76a3fc2814a7d19a078f'),
  ts: ISODate('2026-11-29T00:49:39.402Z'),
  tipo: 'alta',
  nodo: 'efb81f22529c-1',
  detalle: '172.20.0.6:60336: 14 workers, latencia 0.05 ms'
}
{
  _id: ObjectId('6b0b76a3fc2814a7d19a078e'),
  ts: ISODate('2026-11-29T00:49:39.401Z'),
  tipo: 'alta',
  nodo: 'c6e55701614d-1',
  detalle: '172.20.0.7:58200: 14 workers, latencia 0.13 ms'
}
{
  _id: ObjectId('6b0b76a1fc2814a7d19a078d'),
  ts: ISODate('2026-11-29T00:49:37.400Z'),
  tipo: 'baja',
  nodo: 'efb81f22529c-1',
  detalle: '172.20.0.6:43386: entrenamiento e-20261128-1949 terminado'
}
{
  _id: ObjectId('6b0b76a1fc2814a7d19a078c'),
  ts: ISODate('2026-11-29T00:49:37.400Z'),
  tipo: 'baja',
  nodo: 'c6e55701614d-1',
  detalle: '172.20.0.7:38526: entrenamiento e-20261128-1949 terminado'
}
…
```

Los eventos del clúster más recientes: las bajas de los nodos al terminar el entrenamiento y sus altas al volver (salida real, `docs/informe/salidas-tb2/bases.txt`)
:::

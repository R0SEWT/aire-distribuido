<!-- Generado por tablas.py desde docs/informe/salidas-tb2/bases.txt. No editar a mano. -->

::: {#lst-salida-bases-modelos}
```text
$ docker compose -p aire-tb2-bases exec -T mongo mongosh --quiet aire_distribuido \
    --eval 'db.modelos.find({},{centroides:0,centroides_std:0,estandarizacion:0,regime \
    nes:0}).sort({creado:-1}).forEach(printjson)'
{
  _id: 'entrenado-e-20261128-1949',
  creado: ISODate('2026-11-29T00:49:37.446Z'),
  origen: 'e-20261128-1949',
  receta: {
    features: [
      'pm2_5',
      'pm10'
    ],
    log1p: [],
    nivel: 'absoluto',
    k: 3,
    semilla: Long('42'),
    semillas: 10,
    tolerancia: 0.000001,
    max_iter: 100,
    workers: 0,
    chunk: 1000
  },
  gold_sha256: '2fdace5ad8599149c9ed2b177151881025d895a50738519d9358d537236f87f7',
  inercia: 50950.366891062746,
  iteraciones: 44,
  activo: true
}
{
  _id: 'sembrado-kmeans-json',
  creado: ISODate('2026-11-02T04:59:16.218Z'),
  origen: 'sembrado',
  receta: {
    features: [
      'pm2_5',
      'pm10'
    ],
    log1p: [],
    nivel: 'absoluto',
    k: 3,
    semilla: Long('42'),
    semillas: 10,
    tolerancia: 0.000001,
    max_iter: 100,
    workers: 0,
    chunk: 1000
  },
  gold_sha256: '2fdace5ad8599149c9ed2b177151881025d895a50738519d9358d537236f87f7',
  inercia: 50950.36689106275,
  iteraciones: 44,
  activo: false
}
```

Los modelos guardados (sin los arreglos de centroides y de estandarización) y cuál está activo (salida real, `docs/informe/salidas-tb2/bases.txt`)
:::

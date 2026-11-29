<!-- Generado por tablas.py desde docs/informe/salidas-tb2/bases.txt. No editar a mano. -->

::: {#lst-salida-bases-predicciones}
```text
$ docker compose -p aire-tb2-bases exec -T mongo mongosh --quiet aire_distribuido \
    --eval 'printjson(db.predicciones.find({estacion:"CA-ESP-01"}).sort({fecha_hora:-1 \
    ,ts:-1}).limit(1).toArray()[0])'
{
  _id: ObjectId('6b0b7697fc2814a7d19a078a'),
  ts: ISODate('2026-11-29T00:49:27.259Z'),
  estacion: 'CA-ESP-01',
  fecha_hora: ISODate('2021-12-22T05:00:00.000Z'),
  pm2_5: 4.3,
  pm10: 4.8,
  regimen: 0,
  excede_eca: false,
  media_24h: {
    pm2_5: 22.59166666666667,
    pm10: 131.9,
    lecturas: 24
  },
  alerta: true,
  inca: 'moderada',
  modelo_id: 'sembrado-kmeans-json',
  ms: 0.049512
}

$ docker compose -p aire-tb2-bases exec -T mongo mongosh --quiet aire_distribuido \
    --eval 'printjson(db.predicciones.find().sort({ts:-1}).limit(1).toArray()[0])'
{
  _id: ObjectId('6b0b76a7fc2814a7d19a0790'),
  ts: ISODate('2026-11-29T00:49:43.930Z'),
  estacion: 'CA-AYAS-01',
  fecha_hora: ISODate('2021-12-16T07:00:00.000Z'),
  pm2_5: 4.3,
  pm10: 5.9,
  regimen: 0,
  excede_eca: false,
  media_24h: {
    pm2_5: 6.516666666666668,
    pm10: 14.3125,
    lecturas: 24
  },
  alerta: false,
  inca: 'buena',
  modelo_id: 'entrenado-e-20261128-1949',
  ms: 0.029323
}
```

Dos predicciones guardadas: la última de CA-ESP-01, del día simulado, y la más reciente, posterior al entrenamiento (salida real, `docs/informe/salidas-tb2/bases.txt`)
:::

<!-- Generado por tablas.py desde docs/informe/salidas-tb2/bases.txt. No editar a mano. -->

::: {#lst-salida-bases-entrenamiento}
```text
$ docker compose -p aire-tb2-bases exec -T mongo mongosh --quiet aire_distribuido \
    --eval 'printjson(db.entrenamientos.find({},{rondas:{$slice:2}}).sort({inicio:-1}) \
    .limit(1).toArray()[0])'
{
  _id: 'e-20261128-1949',
  inicio: ISODate('2026-11-29T00:49:37.331Z'),
  fin: ISODate('2026-11-29T00:49:37.448Z'),
  estado: 'terminado',
  parametros: {
    nodos: 2,
    replicas: 1,
    semilla: Long('42')
  },
  nodos: [
    {
      nombre: 'c6e55701614d-1',
      direccion: '172.20.0.7:38526',
      workers: 14,
      rango: {
        desde: 0,
        hasta: 32937
      }
    },
    {
      nombre: 'efb81f22529c-1',
      direccion: '172.20.0.6:43386',
      workers: 14,
      rango: {
        desde: 32937,
        hasta: 65873
      }
    }
  ],
  rondas: [
    {
      iter: 1,
      inercia: 73075.49583192292,
      ms_ronda: 0.848286,
      ms_fusion: 0.002676,
      ms_por_nodo: {
        'c6e55701614d-1': 0.799981,
        'efb81f22529c-1': 0.829857
      }
    },
    {
      iter: 2,
      inercia: 57902.130936429574,
      ms_ronda: 0.456465,
      ms_fusion: 0.00209,
      ms_por_nodo: {
        'c6e55701614d-1': 0.341711,
        'efb81f22529c-1': 0.446919
      }
    }
  ],
  iteraciones: 44,
  paro: 'tolerancia',
  dif_secuencial: 7.66053886991358e-15,
  ms_total: 68.497558,
  modelo_id: 'entrenado-e-20261128-1949',
  aviso: null,
  error: null
}
```

El entrenamiento lanzado desde la interfaz: sus nodos y rangos, sus dos primeras rondas y su resultado (salida real, `docs/informe/salidas-tb2/bases.txt`)
:::

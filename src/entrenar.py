"""Reentrenar la configuración fijada sobre las cinco ventanas mensuales."""
import argparse
import json
from pathlib import Path
import time

import joblib
import pandas as pd
from threadpoolctl import threadpool_limits

from datos import ENTRADAS, cargar_datos, cohorte_evaluacion, particionar
from modelos import LogisticaCurso, ModeloPublico, PromedioRiesgo, SistemaFinalMensual
from utilidades import sha

ROOT = Path(__file__).resolve().parents[1]


def entrenar(root, salida):
    root, salida = Path(root), Path(salida)
    metadata = salida.with_suffix('.json')
    if salida.exists() or metadata.exists():
        raise FileExistsError('Use una salida nueva para conservar los modelos registrados')
    actual, historicos, calidad, hashes = cargar_datos(root)
    versiones, ventanas = {}, []
    for corte in pd.date_range('2026-01-01', '2026-05-01', freq='MS'):
        train, cal, val = particionar(actual, historicos, corte)
        inicio = time.monotonic()
        with threadpool_limits(limits=2):
            base = ModeloPublico(LogisticaCurso().fit(train, train.Z))
            perfiles = ModeloPublico(LogisticaCurso(k=4, semilla=42).fit(train, train.Z))
        versiones[str(corte.date())] = ModeloPublico(PromedioRiesgo([base, perfiles]))
        ventanas.append({'corte': str(corte.date()), 'train': len(train), 'reservado_cal': len(cal),
                         'evaluacion_si': int(val.TRABAJA_ENTIDAD_PUBLICA.eq('SI').sum()),
                         'max_disponible_train': str(train.DISPONIBLE.max()),
                         'segundos': time.monotonic()-inicio})
        print(f'{corte.date()}: {len(train)} filas de entrenamiento', flush=True)
    sistema = SistemaFinalMensual(versiones, .1)
    salida.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({'pipeline': sistema, 'predictoras': ENTRADAS, 'umbral': .1,
        'config': {'cohorte': 'SI', 'seleccion_posterior_a_2026': True, 'semilla': 42,
                   'perfiles': 4, 'peso_perfiles': .5}}, salida)
    metadata.write_text(json.dumps({'artefacto': {'path': str(salida), 'sha256': sha(salida)},
        'fuentes_sha256': hashes, 'ventanas': ventanas, 'umbral': .1,
        'seleccion_posterior_a_2026': True,
        'nota': 'Reproducción de configuración fijada; no nueva selección ni validación independiente'},
        ensure_ascii=False, indent=2)+'\n')
    procesados = root/'data/processed'; procesados.mkdir(parents=True, exist_ok=True)
    cohorte_evaluacion(actual).to_csv(procesados/'cohorte_evaluacion.csv', index=False)
    calidad.to_csv(procesados/'calidad_fuentes.csv', index=False)
    return sistema


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--salida', type=Path, default=ROOT/'models/reentrenado.joblib')
    args = parser.parse_args()
    entrenar(ROOT, args.salida)

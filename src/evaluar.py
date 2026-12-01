"""Evaluación temporal del modelo registrado; no ajusta modelos ni umbrales."""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, confusion_matrix, f1_score, precision_score, recall_score

from datos import ENTRADAS, cargar_datos, cohorte_evaluacion
from utilidades import sha

ROOT = Path(__file__).resolve().parents[1]


def medir(y, scores, pred):
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {'n': len(y), 'positivos': int(np.sum(y)),
        'ap': float(average_precision_score(y, scores)),
        'precision': float(precision_score(y, pred, zero_division=0)),
        'recall': float(recall_score(y, pred, zero_division=0)),
        'f1': float(f1_score(y, pred, zero_division=0)),
        'tp': int(tp), 'fp': int(fp), 'fn': int(fn), 'tn': int(tn), 'alertas': int(np.sum(pred))}


def evaluar(root, modelo, salida):
    root, modelo, salida = Path(root), Path(modelo), Path(salida)
    metadata_path = modelo.with_suffix('.json')
    if modelo.name == 'modelo.joblib': metadata_path = modelo.with_name('metadata.json')
    metadata = json.loads(metadata_path.read_text(encoding='utf-8'))
    if sha(modelo) != metadata['artefacto']['sha256']:
        raise ValueError('El modelo no coincide con su hash registrado')
    # Se reconstruye desde los CSV verificados para no confiar en etiquetas de un caché.
    actual, _, _, fuentes = cargar_datos(root)
    x = cohorte_evaluacion(actual)
    sistema = joblib.load(modelo)['pipeline']
    resultado = sistema.resultados(x[ENTRADAS])
    m = medir(x.y.to_numpy(), resultado.score_riesgo, resultado.alerta_riesgo)
    if 'metricas' in metadata:
        for c in ['n', 'tp', 'fp', 'fn', 'tn']:
            if m[c] != metadata['metricas'][c]:
                raise ValueError('No se reproduce la métrica registrada: '+c)
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps({'metricas': m, 'modelo_sha256': sha(modelo),
        'fuentes_sha256': fuentes, 'seleccion_posterior_a_2026': True,
        'alcance': 'Simulación retrospectiva SI enero–mayo 2026; no prueba externa independiente'},
        ensure_ascii=False, indent=2)+'\n')
    pd.concat([x[['ROW_ID', 'EDICION', 'y', 'Z']], resultado], axis=1).to_csv(
        root/'data/processed/predicciones.csv', index=False)
    print(json.dumps(m, ensure_ascii=False, indent=2))
    return m


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--modelo', type=Path, default=ROOT/'models/modelo.joblib')
    parser.add_argument('--salida', type=Path, default=ROOT/'reports/metrics/evaluacion_temporal.json')
    args = parser.parse_args()
    evaluar(ROOT, args.modelo, args.salida)

"""Experimentación pre-registrada: Optuna sobre orígenes 2025, MLflow y un único holdout 2026.

Fases:
  busqueda  -> reports/metrics/experimentos_tf.csv y seleccion_tf.json (no mira 2026)
  holdout   -> reports/metrics/comparacion_tf.csv y holdout_tf.json (una sola vez)
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time

import mlflow
import numpy as np
import optuna
import pandas as pd
from sklearn.metrics import average_precision_score, precision_recall_curve

from datos import cargar_datos, leer_territorio, particionar, particionar_desarrollo
from evaluar import medir
from modelos import ajustar_modelo

ROOT = Path(__file__).resolve().parents[1]
METRICAS = ROOT/'reports/metrics'
PROTOCOLO = METRICAS/'protocolo_tf.json'


def leer_json(path): return json.loads(Path(path).read_text(encoding='utf-8'))


def escribir_json(path, datos):
    Path(path).write_text(json.dumps(datos, ensure_ascii=False, indent=2, default=str)+'\n', encoding='utf-8')


def configurar_mlflow():
    mlflow.set_tracking_uri('sqlite:///'+(ROOT/'mlflow.db').as_posix())
    nombre = 'tf_riesgo_capacitaciones'
    if mlflow.get_experiment_by_name(nombre) is None:
        mlflow.create_experiment(nombre, artifact_location=(ROOT/'mlruns').as_uri())
    mlflow.set_experiment(nombre)


def commit():
    try: return subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except OSError: return 'desconocido'


def umbral_f1(y, scores):
    """Corte con máximo F1 sobre predicciones de desarrollo (criterio del TP1)."""
    p, r, t = precision_recall_curve(y, scores)
    f1 = np.divide(2*p*r, p+r, out=np.zeros_like(p), where=(p+r) > 0)[:-1]
    return float(t[int(np.argmax(f1))]) if len(t) else float(np.max(scores))


def predecir(config, train, val, territorio):
    if config.get('familia') == 'dummy':
        return np.full(len(val), train.y.mean())
    return ajustar_modelo(config, train, territorio).predict_proba(val)[:, 1]


def evaluar_ventanas(config, ventanas, territorio, trial=None):
    """AP por origen y predicciones agrupadas. trial permite poda de Optuna."""
    aps, partes = [], []
    for paso, (corte, train, val) in enumerate(ventanas):
        scores = predecir(config, train, val, territorio)
        aps.append(average_precision_score(val.y, scores))
        partes.append(pd.DataFrame({'corte': corte, 'ROW_ID': val.ROW_ID, 'y': val.y.to_numpy(),
                                    'Z': val.Z.to_numpy(), 'score': scores}))
        if trial is not None:
            trial.report(float(np.mean(aps)), paso)
            if trial.should_prune(): raise optuna.TrialPruned()
    return aps, pd.concat(partes, ignore_index=True)


def espacio(trial):
    c = {'familia': trial.suggest_categorical('familia', ['logistica', 'hgb']),
         'territorio': trial.suggest_categorical('territorio', [False, True])}
    if c['familia'] == 'logistica':
        c['C'] = trial.suggest_float('C', .01, 10, log=True)
        c['class_weight'] = trial.suggest_categorical('class_weight', [None, 'balanced'])
        c['k'] = trial.suggest_categorical('k', [0, 2, 3, 4, 5, 6, 7, 8])
        if c['k']: c['peso_perfiles'] = trial.suggest_float('peso_perfiles', .1, .9)
    else:
        c['learning_rate'] = trial.suggest_float('learning_rate', .02, .3, log=True)
        c['max_leaf_nodes'] = trial.suggest_int('max_leaf_nodes', 8, 63)
        c['min_samples_leaf'] = trial.suggest_int('min_samples_leaf', 20, 400, log=True)
    return c


def referencias(protocolo):
    refs = {'dummy_prior': {'familia': 'dummy'}}
    refs.update({k: v for k, v in protocolo['referencias'].items() if isinstance(v, dict)})
    return refs


def resumen(nombre, config, aps, pred, umbral):
    m = medir(pred.y.to_numpy(), pred.score, (pred.score >= umbral).astype(int))
    return {'candidato': nombre, 'config': json.dumps(config, ensure_ascii=False), 'ap_media_origenes': float(np.mean(aps)),
            **{f'ap_{c}': a for c, a in zip(sorted(pred.corte.unique()), aps)}, 'umbral': umbral, **m}


def busqueda(protocolo):
    actual, historicos, _, fuentes = cargar_datos(ROOT)
    territorio = leer_territorio(ROOT)
    ventanas = [(c, *particionar_desarrollo(actual, historicos, c)) for c in protocolo['origenes_desarrollo']]
    for c, train, val in ventanas:
        print(f'{c}: train {len(train)} | evaluación SI {len(val)} ({int(val.y.sum())} riesgos)', flush=True)
    configurar_mlflow()
    hash_protocolo = hashlib.sha256(PROTOCOLO.read_bytes()).hexdigest()
    filas = []
    with mlflow.start_run(run_name='busqueda_2025') as padre:
        mlflow.set_tags({'fase': 'busqueda', 'commit': commit(), 'protocolo_sha256': hash_protocolo})
        mlflow.log_params({f'fuente_{k}': v[:12] for k, v in fuentes.items()})
        mlflow.log_artifact(str(PROTOCOLO))
        for nombre, config in referencias(protocolo).items():
            with mlflow.start_run(run_name=nombre, nested=True):
                aps, pred = evaluar_ventanas(config, ventanas, territorio)
                fila = resumen(nombre, config, aps, pred, umbral_f1(pred.y, pred.score))
                mlflow.set_tag('tipo', 'referencia'); mlflow.log_params({k: str(v) for k, v in config.items()})
                mlflow.log_metrics({k: v for k, v in fila.items() if isinstance(v, (int, float))})
                filas.append({'tipo': 'referencia', 'trial': None, 'estado': 'COMPLETE', **fila})
                print(nombre, round(fila['ap_media_origenes'], 4), flush=True)

        def objetivo(trial):
            config = espacio(trial); inicio = time.monotonic()
            with mlflow.start_run(run_name=f'trial_{trial.number:03d}', nested=True) as run:
                mlflow.set_tag('tipo', 'trial'); mlflow.log_params({k: str(v) for k, v in config.items()})
                trial.set_user_attr('config', config); trial.set_user_attr('mlflow_run', run.info.run_id)
                try:
                    aps, pred = evaluar_ventanas(config, ventanas, territorio, trial)
                except optuna.TrialPruned:
                    mlflow.set_tag('estado', 'PRUNED'); raise
                for c, a in zip(protocolo['origenes_desarrollo'], aps): mlflow.log_metric(f'ap_{c}', a)
                mlflow.log_metrics({'ap_media_origenes': float(np.mean(aps)), 'segundos': time.monotonic()-inicio})
                mlflow.set_tag('estado', 'COMPLETE')
                trial.set_user_attr('aps', aps)
                return float(np.mean(aps))

        estudio = optuna.create_study(direction='maximize', study_name='tf_riesgo',
            sampler=optuna.samplers.TPESampler(seed=protocolo['semilla']),
            pruner=optuna.pruners.MedianPruner(n_startup_trials=8, n_warmup_steps=2))
        estudio.optimize(objetivo, n_trials=protocolo['n_trials'])
        for t in estudio.trials:
            filas.append({'tipo': 'trial', 'trial': t.number, 'estado': t.state.name, 'candidato': f'trial_{t.number:03d}',
                          'config': json.dumps(t.user_attrs.get('config'), ensure_ascii=False),
                          'ap_media_origenes': t.value, 'mlflow_run': t.user_attrs.get('mlflow_run'),
                          'segundos': t.duration.total_seconds() if t.duration else None})
        mejor = estudio.best_trial
        config = mejor.user_attrs['config']
        aps, pred = evaluar_ventanas(config, ventanas, territorio)
        umbral = umbral_f1(pred.y, pred.score)
        final = resumen('seleccionado', config, aps, pred, umbral)
        mlflow.log_metrics({f'seleccionado_{k}': v for k, v in final.items() if isinstance(v, (int, float))})
        importancia = optuna.importance.get_param_importances(estudio)
        mlflow.log_dict(importancia, 'importancia_hiperparametros.json')

    tabla = pd.DataFrame(filas)
    tabla.to_csv(METRICAS/'experimentos_tf.csv', index=False)
    escribir_json(METRICAS/'seleccion_tf.json', {
        'protocolo_sha256': hash_protocolo, 'commit': commit(), 'mlflow_run_busqueda': padre.info.run_id,
        'trial': mejor.number, 'mlflow_run_trial': mejor.user_attrs['mlflow_run'], 'config': config,
        'umbral': umbral, 'desarrollo': final, 'importancia_hiperparametros': importancia,
        'referencias_desarrollo': {f['candidato']: {'config': json.loads(f['config']), 'umbral': f['umbral'],
                                                    'ap_media_origenes': f['ap_media_origenes'], 'tp': f['tp'], 'fp': f['fp']}
                                   for f in filas if f['tipo'] == 'referencia'},
        'fuentes_sha256': fuentes})
    pred.to_csv(ROOT/'data/processed/predicciones_desarrollo.csv', index=False)
    print('Seleccionado:', config, 'umbral', round(umbral, 4), 'AP media', round(final['ap_media_origenes'], 4))


def holdout(protocolo, forzar=False):
    salida = METRICAS/'holdout_tf.json'
    if salida.exists() and not forzar:
        raise FileExistsError('El holdout 2026 ya se ejecutó; el protocolo permite una sola evaluación')
    seleccion = leer_json(METRICAS/'seleccion_tf.json')
    if seleccion['protocolo_sha256'] != hashlib.sha256(PROTOCOLO.read_bytes()).hexdigest():
        raise ValueError('El protocolo cambió después de la búsqueda')
    actual, historicos, _, fuentes = cargar_datos(ROOT)
    territorio = leer_territorio(ROOT)
    ventanas = []
    for c in protocolo['origenes_holdout']:
        train, _, val = particionar(actual, historicos, pd.Timestamp(c))
        ventanas.append((c, train, val[val.TRABAJA_ENTIDAD_PUBLICA.eq('SI')].reset_index(drop=True)))
    candidatos = {n: (r['config'], r['umbral']) for n, r in seleccion['referencias_desarrollo'].items()}
    candidatos['seleccionado'] = (seleccion['config'], seleccion['umbral'])
    # Fila histórica: la misma configuración intermedia con el corte 0,10 elegido tras ver 2026.
    candidatos['registrada_intermedia_corte_010'] = (protocolo['referencias']['registrada_intermedia'], .1)
    configurar_mlflow()
    filas, predicciones = [], {}
    with mlflow.start_run(run_name='holdout_2026'):
        mlflow.set_tags({'fase': 'holdout', 'commit': commit()})
        for nombre, (config, umbral) in candidatos.items():
            if nombre in predicciones:
                continue
            clave = json.dumps(config, sort_keys=True)
            previo = next((p for n, p in predicciones.items() if json.dumps(candidatos[n][0], sort_keys=True) == clave), None)
            if previo is None:
                aps, previo = evaluar_ventanas(config, ventanas, territorio)
            predicciones[nombre] = previo
            fila = resumen(nombre, config, [average_precision_score(g.y, g.score) for _, g in previo.groupby('corte')],
                           previo, umbral)
            fila['ap_agrupada'] = float(average_precision_score(previo.y, previo.score))
            mlflow.log_metrics({f'{nombre}_{k}': v for k, v in fila.items() if isinstance(v, (int, float))})
            filas.append(fila)
            print(nombre, fila['tp'], fila['fp'], round(fila['ap_agrupada'], 4), flush=True)
    tabla = pd.DataFrame(filas)
    tabla.to_csv(METRICAS/'comparacion_tf.csv', index=False)
    predicciones['seleccionado'].to_csv(ROOT/'data/processed/predicciones_holdout.csv', index=False)
    escribir_json(salida, {'fuentes_sha256': fuentes, 'commit': commit(), 'n': int(len(predicciones['seleccionado'])),
                           'resultados': tabla.drop(columns=['config']).to_dict(orient='records')})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('fase', choices=['busqueda', 'holdout'])
    parser.add_argument('--forzar', action='store_true', help='Repetir holdout (no recomendado)')
    args = parser.parse_args()
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    protocolo = leer_json(PROTOCOLO)
    busqueda(protocolo) if args.fase == 'busqueda' else holdout(protocolo, args.forzar)

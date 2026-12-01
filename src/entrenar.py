"""Entrenar la configuración elegida por el protocolo TF en las cinco ventanas mensuales de 2026."""
import argparse
import json
from pathlib import Path
import time

import joblib
import pandas as pd

from datos import ENTRADAS, cargar_datos, cohorte_evaluacion, leer_territorio, particionar
from modelos import ContextoTerritorial, SistemaFinalMensual, ajustar_modelo
from utilidades import sha

ROOT = Path(__file__).resolve().parents[1]
METRICAS = ROOT/'reports/metrics'


def ruta_metadata(salida):
    return salida.with_name('metadata.json') if salida.name == 'modelo.joblib' else salida.with_suffix('.json')


def entrenar(root, salida, seleccion_path=METRICAS/'seleccion_tf.json'):
    root, salida = Path(root).resolve(), Path(salida).resolve()
    metadata = ruta_metadata(salida)
    if salida.exists() or metadata.exists():
        raise FileExistsError('Use una salida nueva para conservar los modelos registrados')
    seleccion = json.loads(Path(seleccion_path).read_text(encoding='utf-8'))
    config, umbral = seleccion['config'], seleccion['umbral']
    actual, historicos, calidad, hashes = cargar_datos(root)
    territorio = leer_territorio(root)
    versiones, ventanas = {}, []
    for corte in pd.date_range('2026-01-01', '2026-05-01', freq='MS'):
        train, cal, val = particionar(actual, historicos, corte)
        inicio = time.monotonic()
        versiones[str(corte.date())] = ajustar_modelo(config, train, territorio)
        ventanas.append({'corte': str(corte.date()), 'train': len(train), 'reservado_cal': len(cal),
                         'evaluacion_si': int(val.TRABAJA_ENTIDAD_PUBLICA.eq('SI').sum()),
                         'max_disponible_train': str(train.DISPONIBLE.max()),
                         'segundos': round(time.monotonic()-inicio, 2)})
        print(f'{corte.date()}: {len(train)} filas de entrenamiento', flush=True)
    sistema = SistemaFinalMensual(versiones, umbral)
    salida.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({'pipeline': sistema, 'predictoras': ENTRADAS, 'umbral': umbral, 'config': config}, salida)
    cobertura = ContextoTerritorial(territorio).fit().transform(cohorte_evaluacion(actual)).TERR_NIVEL
    holdout_path = METRICAS/'holdout_tf.json'
    holdout = json.loads(holdout_path.read_text(encoding='utf-8')) if holdout_path.exists() else None
    metricas = next((r for r in holdout['resultados'] if r['candidato'] == 'seleccionado'), None) if holdout else None
    claves = ['n', 'positivos', 'ap', 'precision', 'recall', 'f1', 'tp', 'fp', 'fn', 'tn', 'alertas']
    manifest = {
        'modelo': describir(config),
        'config': config,
        'protocolo': 'Selección con Optuna sobre orígenes ago–dic 2025 (AP media); umbral por máximo F1 de desarrollo; '
                     'holdout ene–may 2026 evaluado una vez (reports/metrics/protocolo_tf.json)',
        'seleccion': {k: seleccion[k] for k in ['trial', 'mlflow_run_trial', 'mlflow_run_busqueda', 'protocolo_sha256']},
        'cohorte': 'TRABAJA_ENTIDAD_PUBLICA=SI', 'umbral': umbral,
        'n': metricas['n'] if metricas else None, 'riesgos': metricas['positivos'] if metricas else None,
        'metricas': {k: metricas[k] for k in claves} if metricas else None,
        'territorio': {'fuente': 'data/fuentes_externas.json', 'cobertura_cohorte': cobertura.value_counts(normalize=True).round(4).to_dict()},
        'artefacto': {'path': salida.relative_to(root).as_posix() if salida.is_relative_to(root) else str(salida), 'sha256': sha(salida)},
        'fuentes_sha256': hashes, 'ventanas': ventanas,
        'limites': [
            'Demostración retrospectiva limitada a enero–mayo 2026 y afiliación SI; no predicción institucional validada',
            '2026 ya había sido observado por el modelo intermedio; el holdout no es una muestra virgen',
            'Inicio y disponibilidad de etiquetas son aproximaciones retrospectivas',
            'El contexto territorial describe el distrito de la entidad (2018–2020), no al participante',
            'Scores sin calibración prospectiva; muchas alertas pueden ser falsas']}
    if manifest['metricas'] is None:
        del manifest['metricas']  # evaluar.py solo verifica métricas cuando existen
    metadata.write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    procesados = root/'data/processed'; procesados.mkdir(parents=True, exist_ok=True)
    cohorte_evaluacion(actual).to_csv(procesados/'cohorte_evaluacion.csv', index=False)
    calidad.to_csv(procesados/'calidad_fuentes.csv', index=False)
    return sistema


def describir(config):
    terr = ' con contexto territorial' if config.get('territorio') else ''
    if config['familia'] == 'hgb':
        return f'HistGradientBoosting multiclase{terr}'
    if config.get('k'):
        return f'Logística multiclase (C={config["C"]:.3g}) y logística con {config["k"]} perfiles K-Means (peso {config["peso_perfiles"]:.2f}){terr}'
    return f'Logística multiclase (C={config["C"]:.3g}){terr}'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--salida', type=Path, default=ROOT/'models/reentrenado.joblib')
    parser.add_argument('--seleccion', type=Path, default=METRICAS/'seleccion_tf.json')
    args = parser.parse_args()
    entrenar(ROOT, args.salida, args.seleccion)

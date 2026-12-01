"""API (FastAPI) e interfaz local para usar el modelo de riesgo registrado."""
import argparse
from io import StringIO
import json
from pathlib import Path

import joblib
import pandas as pd
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse

from utilidades import sha
from datos import ENTRADAS, armonizar_columnas, entrada_desde_reporte

ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 50_000_000  # el reporte SERVIR más grande pesa ~35 MB
MAX_FILAS = 100_000
CLAVES_MODELO = ['modelo', 'protocolo', 'seleccion', 'n', 'riesgos', 'metricas', 'umbral',
                 'territorio', 'limites']


class ServicioFinal:
    def __init__(self, root=ROOT):
        self.root = Path(root)
        self.manifest = json.loads((self.root/'models/metadata.json').read_text(encoding='utf-8'))
        a = self.manifest['artefacto']; path = self.root/a['path']
        if sha(path) != a['sha256']: raise ValueError('El artefacto final no coincide con el registrado')
        self.sistema = joblib.load(path)['pipeline']

    def esquema(self):
        return {'modelo': self.manifest.get('modelo'), 'modo': 'demostracion_retrospectiva',
            'columnas_requeridas': ENTRADAS, 'fecha': 'YYYY-MM-DD o YYYYMMDD',
            'meses_registrados': sorted(self.sistema.versiones), 'cohorte': 'SI', 'umbral_fijo': self.sistema.umbral,
            'nota': 'PROVINCIA y DISTRITO son la ubicación de la entidad; se admite NO INDICA. '
                    'Score sin calibración prospectiva. No extrapolar a otros períodos ni interpretar alerta como desenlace confirmado.'}

    def ejemplo(self):
        return pd.read_csv(self.root/'data/ejemplo.csv', keep_default_na=False).to_dict(orient='records')

    def predecir(self, registros):
        if not isinstance(registros, list) or not registros or not all(isinstance(r, dict) for r in registros):
            raise ValueError('registros debe ser una lista no vacía de objetos')
        if len(registros) > MAX_FILAS: raise ValueError(f'El máximo técnico por petición es {MAX_FILAS} filas')
        x = pd.DataFrame(registros); pred = self.sistema.resultados(x)
        pred.insert(0, 'fila', range(1, len(pred)+1))
        pred.insert(1, 'curso', x.NOMBRE_CAPACITACION.astype(str).to_numpy())
        return {'modelo': self.manifest.get('modelo'), 'modo': 'demostracion_retrospectiva',
            'n': len(pred), 'alertas': int(pred.alerta_riesgo.sum()), 'umbral': float(self.sistema.umbral),
            'resultados': json.loads(pred.to_json(orient='records', double_precision=15)),
            'nota': 'La alerta puede ser falsa; el score no es una probabilidad calibrada. Evaluación futura pendiente.'}


def error(status, mensaje):
    return JSONResponse({'error': mensaje, 'status': status}, status_code=status)


def crear_app(servicio=None):
    servicio = ServicioFinal() if servicio is None else servicio
    app = FastAPI(title='Riesgo en capacitaciones SERVIR/ENAP', version='tf1',
                  description='Demostración retrospectiva: participaciones SI, enero–mayo 2026.')

    @app.middleware('http')
    async def cabeceras(request, call_next):
        respuesta = await call_next(request)
        respuesta.headers['Cache-Control'] = 'no-store'
        respuesta.headers['X-Content-Type-Options'] = 'nosniff'
        return respuesta

    @app.get('/', response_class=HTMLResponse)
    def inicio(): return Path(__file__).with_name('interfaz.html').read_text(encoding='utf-8')

    @app.get('/health')
    def salud(): return {'estado': 'ok', 'modelo_cargado': True, 'modo': 'retrospectivo'}

    @app.get('/api/esquema')
    def esquema(): return servicio.esquema()

    @app.get('/api/ejemplo')
    def ejemplo(): return {'registros': servicio.ejemplo()}

    @app.get('/api/modelo')
    def modelo(): return {k: servicio.manifest[k] for k in CLAVES_MODELO if k in servicio.manifest}

    async def procesar(request, leer):
        cuerpo = await request.body()
        if len(cuerpo) > MAX_BYTES:
            return error(413, f'Archivo demasiado grande: máximo {MAX_BYTES // 1_000_000} MB')
        try:
            registros, info = leer(cuerpo)
            resultado = servicio.predecir(registros)
        except (ValueError, TypeError, UnicodeError, KeyError, pd.errors.ParserError) as e:
            return error(400, str(e) or 'Entrada inválida')
        if 'filas' in info:
            for fila, origen in zip(resultado['resultados'], info.pop('filas')): fila['fila'] = origen
        return {**resultado, **info}

    def leer_json(cuerpo):
        payload = json.loads(cuerpo)
        if not isinstance(payload, dict) or set(payload) != {'registros'}:
            raise ValueError('Use un objeto JSON con una única clave: registros')
        return payload['registros'], {}

    def leer_csv(cuerpo):
        try: texto = cuerpo.decode('utf-8-sig')
        except UnicodeDecodeError: texto = cuerpo.decode('cp1252')
        encabezado = texto.split('\n', 1)[0]
        sep = ';' if encabezado.count(';') > encabezado.count(',') else ','  # SERVIR publica con ;
        df = pd.read_csv(StringIO(texto), sep=sep, dtype=str, keep_default_na=False)
        if 'FECHA_INICIO' not in armonizar_columnas(df.columns):
            return df.to_dict(orient='records'), {}
        x, filas, excluidas = entrada_desde_reporte(df, servicio.sistema.versiones)
        return x.to_dict(orient='records'), {'reporte_servir': True, 'total_archivo': len(df),
                                             'excluidas': excluidas, 'filas': filas}

    @app.post('/api/predecir')
    async def predecir(request: Request): return await procesar(request, leer_json)

    @app.post('/api/csv')
    async def csv(request: Request): return await procesar(request, leer_csv)

    return app


if __name__ == '__main__':
    import uvicorn
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='127.0.0.1'); parser.add_argument('--port', type=int, default=8501)
    args = parser.parse_args()
    print(f'Demostración final: http://{args.host}:{args.port}  (documentación: /docs)', flush=True)
    uvicorn.run(crear_app(), host=args.host, port=args.port)

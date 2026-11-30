"""API e interfaz local para explorar el modelo de riesgo registrado."""
import argparse
from io import StringIO
import json
from pathlib import Path

import joblib
import pandas as pd
import tornado.ioloop
import tornado.web

from utilidades import sha
from datos import ENTRADAS

ROOT = Path(__file__).resolve().parents[1]


class ServicioFinal:
    def __init__(self, root=ROOT):
        self.root = Path(root)
        self.manifest = json.loads((self.root/'models/metadata.json').read_text())
        a = self.manifest['artefacto']; path = self.root/a['path']
        if sha(path) != a['sha256']: raise ValueError('El artefacto final no coincide con el registrado')
        self.sistema = joblib.load(path)['pipeline']

    def esquema(self):
        return {'modelo': 'logistica_y_perfiles', 'modo': 'demostracion_retrospectiva',
            'columnas_requeridas': ENTRADAS, 'fecha': 'YYYY-MM-DD o YYYYMMDD',
            'meses_registrados': sorted(self.sistema.versiones), 'cohorte': 'SI', 'umbral_fijo': .1,
            'nota': 'Score sin calibración prospectiva. No extrapolar a otros períodos ni interpretar alerta como desenlace confirmado.'}

    def ejemplo(self): return pd.read_csv(self.root/'data/ejemplo.csv', keep_default_na=False).to_dict(orient='records')

    def predecir(self, registros):
        if not isinstance(registros, list) or not registros or not all(isinstance(r, dict) for r in registros):
            raise ValueError('registros debe ser una lista no vacía de objetos')
        if len(registros) > 20000: raise ValueError('El máximo técnico por petición es 20000 filas')
        x = pd.DataFrame(registros); pred = self.sistema.resultados(x)
        pred.insert(0, 'fila', range(1, len(pred)+1))
        pred.insert(1, 'curso', x.NOMBRE_CAPACITACION.astype(str).to_numpy())
        return {'modelo': 'logistica_y_perfiles', 'modo': 'demostracion_retrospectiva',
            'n': len(pred), 'alertas': int(pred.alerta_riesgo.sum()), 'umbral': .1,
            'resultados': pred.to_dict(orient='records'),
            'nota': 'La alerta puede ser falsa; el score no es una probabilidad calibrada. Evaluación futura pendiente.'}


class Base(tornado.web.RequestHandler):
    @property
    def servicio(self): return self.application.settings['servicio']
    def set_default_headers(self):
        self.set_header('Cache-Control', 'no-store')
        self.set_header('X-Content-Type-Options', 'nosniff')
    def responder(self, datos):
        self.set_header('Content-Type', 'application/json; charset=UTF-8')
        self.finish(json.dumps(datos, ensure_ascii=False, allow_nan=False))
    def write_error(self, status_code, **kwargs):
        error = kwargs.get('exc_info', (None, None, None))[1]
        mensaje = error.log_message if isinstance(error, tornado.web.HTTPError) and error.log_message else 'No se pudo procesar la solicitud'
        self.responder({'error': mensaje, 'status': status_code})


class Inicio(Base):
    def get(self):
        self.set_header('Content-Type', 'text/html; charset=UTF-8')
        self.finish(Path(__file__).with_name('interfaz.html').read_text())


class Salud(Base):
    def get(self): self.responder({'estado': 'ok', 'modelo_cargado': True, 'modo': 'retrospectivo'})


class Esquema(Base):
    def get(self): self.responder(self.servicio.esquema())


class Ejemplo(Base):
    def get(self): self.responder({'registros': self.servicio.ejemplo()})


class Modelo(Base):
    def get(self):
        m = self.servicio.manifest
        self.responder({k: m[k] for k in ['modelo_final_academico', 'regla_de_cierre', 'comparaciones_registradas',
            'n', 'riesgos', 'metricas', 'umbral', 'seleccion_posterior_a_2026', 'limites']})


class Predecir(Base):
    def post(self):
        try:
            if len(self.request.body) > 5_000_000: raise tornado.web.HTTPError(413, log_message='Petición demasiado grande')
            payload = json.loads(self.request.body)
            if not isinstance(payload, dict) or set(payload) != {'registros'}:
                raise ValueError('Use un objeto JSON con una única clave: registros')
            self.responder(self.servicio.predecir(payload['registros']))
        except (ValueError, TypeError, UnicodeError) as e:
            raise tornado.web.HTTPError(400, log_message=str(e))


class CSV(Base):
    def post(self):
        try:
            if len(self.request.body) > 5_000_000: raise tornado.web.HTTPError(413, log_message='Petición demasiado grande')
            x = pd.read_csv(StringIO(self.request.body.decode('utf-8-sig')), keep_default_na=False)
            self.responder(self.servicio.predecir(x.to_dict(orient='records')))
        except (ValueError, TypeError, UnicodeError, pd.errors.ParserError) as e:
            raise tornado.web.HTTPError(400, log_message=str(e))


def crear_app(servicio=None):
    return tornado.web.Application([(r'/', Inicio), (r'/health', Salud), (r'/api/esquema', Esquema),
        (r'/api/ejemplo', Ejemplo), (r'/api/modelo', Modelo), (r'/api/predecir', Predecir), (r'/api/csv', CSV)],
        servicio=ServicioFinal() if servicio is None else servicio, debug=False, compress_response=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='127.0.0.1'); parser.add_argument('--port', type=int, default=8501)
    args = parser.parse_args(); app = crear_app()
    app.listen(args.port, address=args.host, max_body_size=5_000_000)
    print(f'Demostración final: http://{args.host}:{args.port}', flush=True)
    tornado.ioloop.IOLoop.current().start()

"""Contrato del sistema final y rutas reales de Tornado sin abrir sockets."""
import asyncio
import json
from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd
import tornado.httputil
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from app import crear_app
from modelos import LogisticaCurso
from datos import ENTRADAS, preparar_entrada
from modelos import SistemaFinalMensual
from datos_prueba import datos


class ConexionMemoria:
    def __init__(self):
        self.done = asyncio.get_running_loop().create_future(); self.body = b''
        self.status = None; self.headers = None
    def set_close_callback(self, callback): self.callback = callback
    def write_headers(self, start_line, headers, chunk=None):
        self.status, self.headers = start_line.code, headers
        self.body += chunk or b''
        f = asyncio.get_running_loop().create_future(); f.set_result(None); return f
    def write(self, chunk):
        self.body += chunk
        f = asyncio.get_running_loop().create_future(); f.set_result(None); return f
    def finish(self):
        if not self.done.done(): self.done.set_result(None)


class ServicioPrueba:
    def __init__(self, sistema, ejemplo):
        self.sistema = sistema; self.registros = ejemplo
        self.manifest = {k: 'prueba' for k in ['modelo_final_academico', 'regla_de_cierre', 'comparaciones_registradas',
            'n', 'riesgos', 'metricas', 'umbral', 'seleccion_posterior_a_2026', 'limites']}
    def ejemplo(self): return self.registros
    def esquema(self): return {'columnas_requeridas': ENTRADAS}
    def predecir(self, registros):
        from app import ServicioFinal
        return ServicioFinal.predecir(self, registros)


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        x = datos()
        with threadpool_limits(limits=1):
            modelo = LogisticaCurso().fit(x, x.Z)
        cls.sistema = SistemaFinalMensual({'2025-01-01': modelo})
        cls.x = x.iloc[:3][ENTRADAS].copy()
        cls.x['INICIO'] = '2025-01-01'
        cls.registros = cls.x.to_dict(orient='records')

    def test_normaliza_y_deriva_fechas_sin_creer_mes_proporcionado(self):
        x = preparar_entrada(self.x.assign(TRABAJA_ENTIDAD_PUBLICA='sí', MES_INICIO=12, ANIO_INICIO=9999))
        self.assertTrue(x.TRABAJA_ENTIDAD_PUBLICA.eq('SI').all())
        self.assertTrue(x.MES_INICIO.eq(1).all()); self.assertTrue(x.ANIO_INICIO.eq(2025).all())

    def test_rechaza_etiquetas_horas_y_cohorte_invalidas(self):
        for c, v in [('y', 0), ('HORAS_ACADEMICAS', 0), ('HORAS_ACADEMICAS', np.inf),
                     ('HORAS_ACADEMICAS', True), ('TRABAJA_ENTIDAD_PUBLICA', 'NO'),
                     ('NOMBRE_CAPACITACION', ''), ('INICIO', '2025-02-30')]:
            with self.subTest(c=c, v=v), self.assertRaises(ValueError): preparar_entrada(self.x.assign(**{c: v}))

    def test_sistema_respeta_orden_y_no_extrapola_fecha(self):
        with threadpool_limits(limits=1):
            q = self.sistema.resultados(self.x)
            p = self.sistema.predict_proba(self.x)
        np.testing.assert_allclose(q.score_riesgo, p[:, 1])
        np.testing.assert_array_equal(q.alerta_riesgo, p[:, 1] >= .1)
        self.assertEqual(q.fecha_modelo.tolist(), ['2025-01-01']*3)
        with self.assertRaisesRegex(ValueError, 'no hay modelo registrado'):
            self.sistema.resultados(self.x.assign(INICIO='2026-06-01'))

    async def solicitud(self, metodo, ruta, body=b'', contenido='application/json', servicio=None):
        app = crear_app(ServicioPrueba(self.sistema, self.registros) if servicio is None else servicio)
        conexion = ConexionMemoria()
        headers = tornado.httputil.HTTPHeaders({'Content-Type': contenido, 'Content-Length': str(len(body))})
        request = tornado.httputil.HTTPServerRequest(method=metodo, uri=ruta, body=body, headers=headers, connection=conexion)
        app.find_handler(request).execute()
        await asyncio.wait_for(conexion.done, timeout=15)
        await asyncio.sleep(0)
        return conexion

    def test_rutas_salud_esquema_ejemplo_y_pagina(self):
        async def probar():
            for ruta in ['/health', '/api/esquema', '/api/ejemplo', '/api/modelo', '/']:
                r = await self.solicitud('GET', ruta)
                self.assertEqual(r.status, 200)
                if ruta != '/': json.loads(r.body)
                else: self.assertIn('Evaluación retrospectiva', r.body.decode())
        asyncio.run(probar())

    def test_ruta_prediccion_con_pipeline_real(self):
        async def probar():
            body = json.dumps({'registros': self.registros}).encode()
            r = await self.solicitud('POST', '/api/predecir', body)
            self.assertEqual(r.status, 200)
            datos = json.loads(r.body)
            self.assertEqual(datos['n'], 3)
            np.testing.assert_allclose([p['score_riesgo'] for p in datos['resultados']], self.sistema.predict_proba(self.x)[:, 1])
        asyncio.run(probar())

    def test_csv_y_errores_http(self):
        async def probar():
            r = await self.solicitud('POST', '/api/csv', self.x.to_csv(index=False).encode(), 'text/csv')
            self.assertEqual(r.status, 200); self.assertEqual(json.loads(r.body)['n'], 3)
            for body in [b'no es json', b'{}', b'{"registros":[]}']:
                r = await self.solicitud('POST', '/api/predecir', body)
                self.assertEqual(r.status, 400); self.assertIn('error', json.loads(r.body))
        asyncio.run(probar())

    def test_ruta_con_artefacto_registrado(self):
        from app import ServicioFinal
        async def probar():
            servicio = ServicioFinal()
            registros = servicio.ejemplo()
            body = json.dumps({'registros': registros}).encode()
            r = await self.solicitud('POST', '/api/predecir', body, servicio=servicio)
            self.assertEqual(r.status, 200)
            self.assertEqual(json.loads(r.body), servicio.predecir(registros))
        asyncio.run(probar())


if __name__ == '__main__': unittest.main()

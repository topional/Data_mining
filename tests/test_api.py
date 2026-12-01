"""Contrato del sistema final y rutas reales de FastAPI con TestClient (sin sockets)."""
import json
from pathlib import Path
import sys
import unittest

import numpy as np
from fastapi.testclient import TestClient
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from app import crear_app, ServicioFinal, MAX_BYTES
from modelos import LogisticaCurso
from datos import ENTRADAS, preparar_entrada
from modelos import SistemaFinalMensual
from datos_prueba import datos


class ServicioPrueba:
    def __init__(self, sistema, ejemplo):
        self.sistema = sistema; self.registros = ejemplo
        self.manifest = {k: 'prueba' for k in ['modelo', 'protocolo', 'n', 'riesgos', 'metricas', 'umbral', 'limites']}
    def ejemplo(self): return self.registros
    def esquema(self): return {'columnas_requeridas': ENTRADAS}
    def predecir(self, registros): return ServicioFinal.predecir(self, registros)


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
        cls.cliente = TestClient(crear_app(ServicioPrueba(cls.sistema, cls.registros)))

    def test_normaliza_y_deriva_fechas_sin_creer_mes_proporcionado(self):
        x = preparar_entrada(self.x.assign(TRABAJA_ENTIDAD_PUBLICA='sí', MES_INICIO=12, ANIO_INICIO=9999))
        self.assertTrue(x.TRABAJA_ENTIDAD_PUBLICA.eq('SI').all())
        self.assertTrue(x.MES_INICIO.eq(1).all()); self.assertTrue(x.ANIO_INICIO.eq(2025).all())

    def test_rechaza_etiquetas_horas_y_cohorte_invalidas(self):
        for c, v in [('y', 0), ('HORAS_ACADEMICAS', 0), ('HORAS_ACADEMICAS', np.inf),
                     ('HORAS_ACADEMICAS', True), ('TRABAJA_ENTIDAD_PUBLICA', 'NO'),
                     ('NOMBRE_CAPACITACION', ''), ('DISTRITO', ''), ('INICIO', '2025-02-30')]:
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

    def test_rutas_salud_esquema_ejemplo_y_pagina(self):
        for ruta in ['/health', '/api/esquema', '/api/ejemplo', '/api/modelo', '/', '/docs']:
            r = self.cliente.get(ruta)
            self.assertEqual(r.status_code, 200, ruta)
            self.assertEqual(r.headers['cache-control'], 'no-store')
        self.assertIn('Evaluación retrospectiva', self.cliente.get('/').text)

    def test_ruta_prediccion_con_pipeline_real(self):
        r = self.cliente.post('/api/predecir', json={'registros': self.registros})
        self.assertEqual(r.status_code, 200)
        datos = r.json()
        self.assertEqual(datos['n'], 3)
        np.testing.assert_allclose([p['score_riesgo'] for p in datos['resultados']], self.sistema.predict_proba(self.x)[:, 1])

    def test_csv_y_errores_http(self):
        r = self.cliente.post('/api/csv', content=self.x.to_csv(index=False).encode(), headers={'Content-Type': 'text/csv'})
        self.assertEqual(r.status_code, 200); self.assertEqual(r.json()['n'], 3)
        for body in [b'no es json', b'{}', b'{"registros":[]}', b'{"registros":[{"x":1}]}']:
            r = self.cliente.post('/api/predecir', content=body, headers={'Content-Type': 'application/json'})
            self.assertEqual(r.status_code, 400, body); self.assertIn('error', r.json())
        r = self.cliente.post('/api/csv', content=b'a' * (MAX_BYTES + 1))
        self.assertEqual(r.status_code, 413)

    def test_csv_reporte_servir_original_filtra_y_explica(self):
        # Encabezados del reporte histórico (alias, tildes, ;) con filas evaluables y fuera de alcance.
        x = self.x.rename(columns={'NOMBRE_CAPACITACION': 'NONBRE_CAPACITACIÓN',
                                   'TRABAJA_ENTIDAD_PUBLICA': 'TRABAJA_ENTIDAD PUBLICA'})
        x = x.drop(columns='INICIO').assign(FECHA_INICIO=['20250110', '20240301', '20250115'],
                                            FECHA_TERMINO='20250130', ESTADO_CAPACITACIÓN='Aprobado', DNI='****')
        x.loc[2, 'TRABAJA_ENTIDAD PUBLICA'] = 'NO'
        r = self.cliente.post('/api/csv', content=x.to_csv(index=False, sep=';').encode('utf-8-sig'))
        self.assertEqual(r.status_code, 200, r.text)
        d = r.json()
        self.assertEqual((d['n'], d['total_archivo']), (1, 3))
        self.assertEqual([f['fila'] for f in d['resultados']], [1])
        self.assertEqual(d['excluidas'], {'datos incompletos o inválidos': 0, 'afiliación distinta de SI': 1,
                                          'mes sin versión del modelo': 1})
        r = self.cliente.post('/api/csv', content=x.iloc[1:].to_csv(index=False, sep=';').encode())
        self.assertEqual(r.status_code, 400); self.assertIn('Ninguna de las 2 filas', r.json()['error'])

    def test_ruta_con_artefacto_registrado(self):
        servicio = ServicioFinal()
        registros = servicio.ejemplo()
        r = TestClient(crear_app(servicio)).post('/api/predecir', json={'registros': registros})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), servicio.predecir(registros))


if __name__ == '__main__': unittest.main()

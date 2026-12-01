"""Aislamiento de etiquetas, estabilidad de perfiles y artefacto persistido."""
from pathlib import Path
import sys
import unittest
import numpy as np
from threadpoolctl import threadpool_limits
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from datos import CATEGORICAS, NUMERICAS
from modelos import LogisticaCurso, ModeloPublico, Perfiles, PromedioRiesgo
from app import ServicioFinal
from datos_prueba import datos


class ModelosTests(unittest.TestCase):
    def test_perfiles_excluyen_etiquetas_titulo_y_anio(self):
        x = datos(); cambiado = x.assign(Z=2, y=1, NOMBRE_CAPACITACION='OTRO', ANIO_INICIO=2040)
        with threadpool_limits(limits=1):
            p = Perfiles(4).fit(x, x.Z); q = Perfiles(4).fit(cambiado, cambiado.Z)
            np.testing.assert_allclose(p.kmeans_.cluster_centers_, q.kmeans_.cluster_centers_)
            np.testing.assert_allclose(p.transform(x)[p.columnas_], p.transform(cambiado)[p.columnas_])

    def test_inferencia_no_reajusta_perfiles_con_categoria_nueva(self):
        x = datos()
        with threadpool_limits(limits=1):
            p = Perfiles(4).fit(x); centros = p.kmeans_.cluster_centers_.copy()
            salida = p.transform(x.assign(DEPARTAMENTO='NUNCA VISTO'))
        self.assertTrue(np.isfinite(salida[p.columnas_]).all().all())
        np.testing.assert_array_equal(centros, p.kmeans_.cluster_centers_)

    def test_mezcla_no_lee_etiquetas_y_guarda_cohorte(self):
        x = datos()
        with threadpool_limits(limits=1):
            componentes = [LogisticaCurso().fit(x, x.Z), LogisticaCurso(k=4).fit(x, x.Z)]
            m = ModeloPublico(PromedioRiesgo(componentes)); d = m.predict_desglose(x)
            np.testing.assert_allclose(d, np.mean([c.predict_desglose(x) for c in componentes], axis=0))
            np.testing.assert_allclose(d.sum(axis=1), 1)
            np.testing.assert_allclose(m.predict_proba(x), m.predict_proba(x[CATEGORICAS+NUMERICAS]))
            np.testing.assert_allclose(m.predict_proba(x), m.predict_proba(x.assign(Z=0, y=1, FIN='FUTURO')))
            with self.assertRaises(ValueError): m.predict_proba(x.assign(TRABAJA_ENTIDAD_PUBLICA='NO'))

    def test_artefacto_carga_sin_modulos_de_experimentos(self):
        servicio = ServicioFinal(); q = servicio.predecir(servicio.ejemplo())
        self.assertEqual(q['n'], len(servicio.ejemplo()))
        self.assertGreaterEqual(q['alertas'], 1)  # el ejemplo incluye un caso alertado para la demo
        self.assertEqual(servicio.sistema.__class__.__module__, 'modelos')
        self.assertTrue({r['fecha_modelo'] for r in q['resultados']} <= set(servicio.sistema.versiones))
        for fila in q['resultados']:
            self.assertAlmostEqual(fila['score_riesgo'], fila['score_desaprobado']+fila['score_retirado'])


if __name__ == '__main__': unittest.main()

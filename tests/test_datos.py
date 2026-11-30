"""Separación por edición y disponibilidad temporal de resultados."""
from pathlib import Path
import sys
import unittest
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from datos import cohorte_evaluacion, particionar
from evaluar import medir
from datos_prueba import datos


class DatosTests(unittest.TestCase):
    def test_entrenamiento_puede_usar_etiquetas_disponibles_al_origen(self):
        x = datos(); x['FECHA_CATALOGO'] = pd.Timestamp('2024-01-01')
        x.loc[x.INICIO.lt('2025-02-01'), 'FIN'] = pd.Timestamp('2025-03-15')
        x['DISPONIBLE'] = x.FIN; x['DISP_ETIQUETA'] = x.groupby('EDICION').FIN.transform('max')
        train, cal, val = particionar(x, x.iloc[:0].copy(), '2025-04-01')
        self.assertTrue(train.INICIO.lt('2025-02-01').all())
        self.assertTrue(train.DISPONIBLE.lt('2025-04-01').all())
        self.assertTrue(train.DISPONIBLE.ge('2025-02-01').any())
        self.assertFalse(set(train.EDICION) & set(cal.EDICION))
        self.assertFalse(set(train.EDICION) & set(val.EDICION))

    def test_etiqueta_no_disponible_no_entra_en_train(self):
        x = datos(); x['FECHA_CATALOGO'] = pd.Timestamp('2024-01-01')
        x['DISP_ETIQUETA'] = x.groupby('EDICION').FIN.transform('max')
        x.loc[x.INICIO.lt('2025-02-01'), ['FIN', 'DISPONIBLE']] = pd.Timestamp('2025-04-01')
        train, _, _ = particionar(x, x.iloc[:0].copy(), '2025-04-01')
        self.assertTrue(train.empty)

    def test_cohorte_incluye_solo_si_y_periodo_definido(self):
        x = datos().iloc[:4].copy()
        x['INICIO'] = pd.to_datetime(['2026-01-01', '2026-05-31', '2026-06-01', '2025-12-31'])
        x['y'] = x.Z.gt(0).astype(int)
        self.assertEqual(len(cohorte_evaluacion(x)), 2)
        x['TRABAJA_ENTIDAD_PUBLICA'] = 'NO'
        self.assertTrue(cohorte_evaluacion(x).empty)

    def test_metricas_identifican_falsas_alertas_y_omisiones(self):
        m = medir([0, 0, 1, 1], [.1, .7, .3, .8], [0, 1, 0, 1])
        self.assertEqual((m['tn'], m['fp'], m['fn'], m['tp']), (1, 1, 1, 1))
        self.assertEqual(m['precision'], .5)


if __name__ == '__main__': unittest.main()

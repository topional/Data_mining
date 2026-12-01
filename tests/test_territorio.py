"""Contexto territorial: unión jerárquica, alias y ausencia de etiquetas."""
from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from datos import particionar_desarrollo
from modelos import ContextoTerritorial, LogisticaCurso, TERR_NUMERICAS
from datos_prueba import datos


def tabla():
    t = pd.DataFrame({'UBIGEO': ['150101', '150102', '150201', '080101'],
                      'DEP': ['LIMA', 'LIMA', 'LIMA', 'CUSCO'],
                      'PROV': ['LIMA', 'LIMA', 'BARRANCA', 'CUSCO'],
                      'DIST': ['LIMA', 'ANCON', 'BARRANCA', 'CUSCO'],
                      'TERR_MACROREGION': ['LIMA', 'LIMA', 'LIMA', 'SUR']})
    for i, c in enumerate(TERR_NUMERICAS):
        t[c] = [1. + i, 2. + i, 3. + i, 4. + i]
    return t


class TestTerritorio(unittest.TestCase):
    def test_jerarquia_alias_y_desconocidos(self):
        x = pd.DataFrame({'DEPARTAMENTO': ['Lima', 'LIMA', 'LIMA PROVINCIAS', 'CUZCO', 'EXTRANJERO'],
                          'PROVINCIA': ['LIMA', 'BARRANCA', 'NO INDICA', 'X', 'NO INDICA'],
                          'DISTRITO': ['ANCÓN', 'OTRO', 'NO INDICA', 'X', 'NO INDICA']})
        r = ContextoTerritorial(tabla()).fit().transform(x)
        self.assertEqual(r.TERR_NIVEL.tolist(), ['DISTRITO', 'PROVINCIA', 'DEPARTAMENTO', 'DEPARTAMENTO', 'NINGUNO'])
        self.assertEqual(r.TERR_IDH.tolist()[:4], [2., 3., 1., 4.])
        self.assertTrue(np.isnan(r.TERR_IDH.iloc[4]))
        self.assertEqual(r.TERR_MACROREGION.iloc[4], 'SIN_DATO')

    def test_modelo_con_territorio_no_depende_de_etiquetas_en_inferencia(self):
        x = datos()
        x['DEPARTAMENTO'] = np.where(np.arange(len(x)) % 2, 'LIMA', 'CUSCO')
        m = LogisticaCurso(territorio=tabla()).fit(x, x.Z)
        p = m.predict_proba(x.drop(columns=['Z']))
        np.testing.assert_allclose(p.sum(axis=1), 1)

    def test_particion_desarrollo_sin_fuga(self):
        x = datos()
        x['FECHA_CATALOGO'] = pd.Timestamp('2025-01-01')
        x['INICIO'] = pd.to_datetime(['2024-10-01']*50 + ['2024-12-15']*50 + ['2025-01-10']*50)
        x['FIN'] = x.DISPONIBLE = x.INICIO + pd.Timedelta(days=5)
        x['EDICION'] = x.NOMBRE_CAPACITACION + x.INICIO.astype(str)
        actual, historicos = x.iloc[:0], x
        train, val = particionar_desarrollo(actual, historicos, '2025-01-01')
        self.assertTrue(train.INICIO.lt('2024-11-01').all())
        self.assertTrue(val.INICIO.ge('2025-01-01').all())
        self.assertFalse(set(train.EDICION) & set(val.EDICION))


if __name__ == '__main__':
    unittest.main()

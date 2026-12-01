"""Participaciones sintéticas para comprobar contratos sin usar datos reales."""
import numpy as np
import pandas as pd
from datos import CATEGORICAS

def datos():
    n = 150
    x = pd.DataFrame({c: ['A' if i % 2 else 'B' for i in range(n)] for c in CATEGORICAS})
    x['TRABAJA_ENTIDAD_PUBLICA'] = 'SI'
    x['PROVINCIA'], x['DISTRITO'] = 'LIMA', 'NO INDICA'
    x['HORAS_ACADEMICAS'] = np.arange(n) % 30 + 10
    x['MES_INICIO'] = np.repeat([1, 2, 3], 50)
    x['ANIO_INICIO'] = 2025
    x['INICIO'] = pd.to_datetime(['2025-01-01']*50 + ['2025-02-01']*50 + ['2025-03-01']*50)
    x['DISPONIBLE'] = x.INICIO + pd.Timedelta(days=10)
    x['FIN'] = x.DISPONIBLE
    x['EDICION'] = x.INICIO.astype(str) + x.NOMBRE_CAPACITACION
    x['ROW_ID'] = np.arange(n).astype(str)
    x['Z'] = np.arange(n) % 3
    return x

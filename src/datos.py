"""Esquema de inferencia y preparación reproducible de reportes públicos."""
import hashlib
import json
import re
import unicodedata
from pathlib import Path
import numpy as np
import pandas as pd

CATEGORICAS = ["DEPARTAMENTO", "NIVEL_GOBIERNO", "TRABAJA_ENTIDAD_PUBLICA",
               "TIPO_CAPACITACION", "MODALIDAD", "TIPO_CONVOCATORIA", "NOMBRE_CAPACITACION"]
NUMERICAS = ["HORAS_ACADEMICAS", "MES_INICIO", "ANIO_INICIO"]
# Ubicación de la entidad (diccionario SERVIR); solo alimenta el contexto territorial.
TERRITORIALES = ["PROVINCIA", "DISTRITO"]
ENTRADAS = CATEGORICAS + TERRITORIALES + ["HORAS_ACADEMICAS", "INICIO"]
EVALUADOS = {"APROBADO", "DESAPROBADO", "RETIRADO"}
ESTADOS = {"APROBADO": 0, "DESAPROBADO": 1, "RETIRADO": 2}
FUENTES = json.loads((Path(__file__).resolve().parents[1]/"data/fuentes.json").read_text(encoding='utf-8'))
EXTERNAS = json.loads((Path(__file__).resolve().parents[1]/"data/fuentes_externas.json").read_text(encoding='utf-8'))
TERR_NUM = {"idh_2019": "TERR_IDH", "pct_pobreza_total": "TERR_POBREZA",
            "pct_pobreza_extrema": "TERR_POBREZA_EXT", "pob_densidad_2020": "TERR_LOG_DENSIDAD",
            "altitude": "TERR_ALTITUD", "indice_vulnerabilidad_alimentaria": "TERR_VULN_ALIM"}

def normalizar(valor):
    return " ".join("".join(c for c in unicodedata.normalize("NFKD", str(valor))
                            if not unicodedata.combining(c)).upper().split())

def armonizar_columnas(columnas):
    aliases = {"NONBRE_CAPACITACION": "NOMBRE_CAPACITACION", "DNI": "NRO_DOCUMENTO"}
    resultado = []
    for c in columnas:
        nombre = re.sub(r"\s+", "_", normalizar(c).lstrip("\ufeff"))
        resultado.append(aliases.get(nombre, nombre))
    if len(set(resultado)) != len(resultado):
        raise ValueError("Hay columnas que colisionan al normalizar")
    # TIPO_FORMACION no se equipara a AREA; no hay evidencia de igual significado.
    return resultado

def preparar(df):
    df = df.copy()
    for c in ["NOMBRE_CAPACITACION", "ESTADO_CAPACITACION", "MODALIDAD"]:
        df[c] = df[c].map(normalizar)
    for c, salida in [("FECHA_INICIO", "inicio"), ("FECHA_TERMINO", "fin")]:
        df[salida] = pd.to_datetime(df[c].str.strip(), format="%Y%m%d", errors="coerce")
    df["clave_curso_inicio"] = list(zip(df.NOMBRE_CAPACITACION, df.inicio.dt.strftime("%Y-%m-%d")))
    df["clave_edicion"] = list(zip(df.NOMBRE_CAPACITACION, df.inicio.dt.strftime("%Y-%m-%d"),
                                  df.fin.dt.strftime("%Y-%m-%d"), df.MODALIDAD))
    return df
def preparar_entrada(datos):
    if not isinstance(datos, pd.DataFrame) or datos.empty:
        raise ValueError('Se requiere al menos una participación')
    if datos.columns.duplicated().any(): raise ValueError('Hay columnas repetidas')
    faltan = set(ENTRADAS)-set(datos)
    if faltan: raise ValueError('Faltan columnas: '+', '.join(sorted(faltan)))
    extras = set(datos)-set(ENTRADAS)-{'MES_INICIO', 'ANIO_INICIO'}
    if extras: raise ValueError('Use solo predictoras; retire: '+', '.join(sorted(extras)))
    x = datos.copy().reset_index(drop=True)
    for c in CATEGORICAS + TERRITORIALES:
        if x[c].isna().any() or not x[c].map(lambda v: isinstance(v, str) and bool(v.strip())).all():
            raise ValueError(c+' requiere texto no vacío')
        x[c] = x[c].map(normalizar)
    if not x.TRABAJA_ENTIDAD_PUBLICA.eq('SI').all():
        raise ValueError('El modelo final se limita a afiliación pública declarada SI')
    texto = x.INICIO.astype(str)
    if not texto.str.fullmatch(r'(?:\d{4}-\d{2}-\d{2}|\d{8})').all():
        raise ValueError('INICIO requiere YYYY-MM-DD o YYYYMMDD, sin hora')
    fecha = pd.to_datetime(texto, format='mixed', errors='raise')
    if x.HORAS_ACADEMICAS.map(lambda v: isinstance(v, (bool, np.bool_))).any():
        raise ValueError('HORAS_ACADEMICAS requiere un número positivo')
    horas = pd.to_numeric(x.HORAS_ACADEMICAS, errors='raise')
    if not (np.isfinite(horas) & horas.gt(0)).all():
        raise ValueError('HORAS_ACADEMICAS requiere un número finito positivo')
    x['HORAS_ACADEMICAS'] = horas
    x['MES_INICIO'], x['ANIO_INICIO'], x['INICIO'] = fecha.dt.month, fecha.dt.year, fecha
    return x
def entrada_desde_reporte(bruto, meses):
    """Convierte un reporte SERVIR tal como se publica en entradas del modelo.

    Devuelve las filas evaluables, su número de fila en el archivo y cuántas se excluyeron por motivo.
    """
    x = bruto.copy()
    x.columns = armonizar_columnas(x.columns)
    if "TIPO_FORMACION" in x:  # mismo criterio que leer_fuentes: el código C no distingue MOOC
        x["TIPO_CAPACITACION"] = x["TIPO_FORMACION"]
    x["INICIO"] = x["FECHA_INICIO"].astype(str).str.strip()
    faltan = set(ENTRADAS)-set(x)
    if faltan: raise ValueError('El reporte no tiene las columnas: '+', '.join(sorted(faltan)))
    x = x[ENTRADAS]
    fecha = pd.to_datetime(x.INICIO, format="%Y%m%d", errors="coerce")
    horas = pd.to_numeric(x.HORAS_ACADEMICAS, errors="coerce")
    completo = x[CATEGORICAS + TERRITORIALES].map(lambda v: bool(str(v).strip())).all(axis=1)
    valido = completo & fecha.notna() & horas.gt(0) & np.isfinite(horas)
    si = x.TRABAJA_ENTIDAD_PUBLICA.map(normalizar).eq("SI")
    con_modelo = fecha.dt.strftime("%Y-%m-01").isin(set(meses))
    excluidas = {"datos incompletos o inválidos": int((~valido).sum()),
                 "afiliación distinta de SI": int((valido & ~si).sum()),
                 "mes sin versión del modelo": int((valido & si & ~con_modelo).sum())}
    ok = valido & si & con_modelo
    if not ok.any():
        detalle = '; '.join(f'{k}: {v}' for k, v in excluidas.items() if v)
        raise ValueError(f'Ninguna de las {len(x)} filas es evaluable ({detalle}). El modelo solo tiene '
                         f'versiones para {min(meses)[:7]} a {max(meses)[:7]}, afiliación SI.')
    return x.loc[ok].reset_index(drop=True), (np.flatnonzero(ok)+1).tolist(), excluidas


def leer_fuentes(root):
    root = Path(root)
    hashes = {}
    for fuente in FUENTES:
        path = root/fuente['path']
        h = hashlib.sha256(path.read_bytes()).hexdigest()
        if h != fuente['sha256']:
            raise ValueError('El archivo no coincide con la versión registrada: '+str(path))
        hashes[fuente['nombre']] = h
    archivos = [
        (root / "data/raw/historicos/Dataset_ENAP_2025.csv", FUENTES[0]),
        (root / "data/raw/historicos/BD_Junio_Noviembre_2025.csv", FUENTES[1]),
        (root / "data/raw/Dataset_ENAP_RSCC_Dic_2025_May_2026.csv", FUENTES[2]),
    ]
    datos, calidad = [], []
    for path, fuente in archivos:
        x = pd.read_csv(path, sep=";", dtype=str, encoding="utf-8-sig", keep_default_na=False)
        x.columns = armonizar_columnas(x.columns)
        # El descriptor distingue Curso de Curso MOOC, que comparten el código C.
        if "TIPO_FORMACION" in x:
            x["TIPO_CAPACITACION"] = x["TIPO_FORMACION"]
        x = preparar(x)
        for c in CATEGORICAS + TERRITORIALES:
            x[c] = x[c].map(normalizar)
        x["HORAS_ACADEMICAS"] = pd.to_numeric(x.HORAS_ACADEMICAS, errors="coerce")
        x["MES_INICIO"], x["ANIO_INICIO"] = x.inicio.dt.month, x.inicio.dt.year
        x["INICIO"] = x.inicio
        x["FIN"] = x.fin
        x["FUENTE"] = fuente["nombre"]
        x["FECHA_CATALOGO"] = pd.Timestamp(fuente["fecha_catalogo"])
        x["ES_ACTUAL"] = fuente is FUENTES[2]
        x["ROW_ID"] = fuente["nombre"] + ":" + x.index.astype(str)
        x["EDICION"] = x.NOMBRE_CAPACITACION + " | " + x.inicio.dt.strftime("%Y-%m-%d")
        x["y"] = x.ESTADO_CAPACITACION.isin(["DESAPROBADO", "RETIRADO"]).astype(int)
        evaluado = x.ESTADO_CAPACITACION.isin(EVALUADOS)
        fechas = x.inicio.notna() & x.fin.notna() & (x.fin >= x.inicio)
        horas = x.HORAS_ACADEMICAS.notna() & (x.HORAS_ACADEMICAS > 0)
        no_futuro_catalogo = x.fin <= x.FECHA_CATALOGO
        valido = evaluado & fechas & horas & no_futuro_catalogo
        calidad.append({"fuente": fuente["nombre"], "originales": len(x),
            "sin_evaluacion": int((~evaluado).sum()),
            "evaluados_con_fecha_incoherente": int((evaluado & ~fechas).sum()),
            "evaluados_con_horas_invalidas": int((evaluado & ~horas).sum()),
            "evaluados_fin_posterior_catalogo": int((evaluado & ~no_futuro_catalogo).sum()),
            "conservados": int(valido.sum())})
        datos.append(x.loc[valido, CATEGORICAS + TERRITORIALES + NUMERICAS + [
            "INICIO", "FIN", "FUENTE", "FECHA_CATALOGO", "ES_ACTUAL", "ROW_ID", "EDICION", "y"]].copy())
        hashes[fuente["nombre"]] = hashlib.sha256(path.read_bytes()).hexdigest()
    actual = datos[-1]
    historicos = pd.concat(datos[:-1], ignore_index=True)
    # Excluir también ediciones actuales no evaluables evita conservar otra versión histórica.
    bruto = pd.read_csv(archivos[-1][0], sep=";", dtype=str, keep_default_na=False, encoding="utf-8-sig")
    claves_actuales = set(bruto.NOMBRE_CAPACITACION.map(normalizar) + " | " +
                          pd.to_datetime(bruto.FECHA_INICIO, format="%Y%m%d").dt.strftime("%Y-%m-%d"))
    solape = historicos.EDICION.isin(claves_actuales)
    calidad.append({"fuente": "exclusion_historicos_edicion_actual",
                    "originales": len(historicos), "excluidos_solape": int(solape.sum()),
                    "conservados": int((~solape).sum())})
    historicos = historicos.loc[~solape].copy()
    # El resultado se supone disponible al finalizar en el archivo actual (proxy retrospectiva).
    # Para históricos, se exige además que el snapshot del catálogo ya sea anterior al corte.
    actual["DISPONIBLE"] = actual.FIN
    historicos["DISPONIBLE"] = historicos.FIN.where(historicos.FIN >= historicos.FECHA_CATALOGO,
                                                 historicos.FECHA_CATALOGO)
    return actual.reset_index(drop=True), historicos.reset_index(drop=True), pd.DataFrame(calidad), hashes
def leer_desenlaces(root):
    archivos = ['data/raw/historicos/Dataset_ENAP_2025.csv',
        'data/raw/historicos/BD_Junio_Noviembre_2025.csv', FUENTES[2]['path']]
    resultados = []
    for archivo, fuente in zip(archivos,FUENTES):
        x = pd.read_csv(Path(root)/archivo,sep=';',dtype=str,encoding='utf-8-sig',
            usecols=lambda c: armonizar_columnas([c])[0]=='ESTADO_CAPACITACION')
        x.columns = ['ESTADO']
        x['Z'] = x.ESTADO.map(normalizar).map(ESTADOS)
        x['ROW_ID'] = fuente['nombre'] + ':' + x.index.astype(str)
        resultados.append(x[['ROW_ID','Z']])
    return pd.concat(resultados,ignore_index=True)

def agregar_desenlace(x, lookup):
    resultado = x.merge(lookup,on='ROW_ID',validate='one_to_one')
    if len(resultado) != len(x) or resultado.Z.isna().any():
        raise ValueError('Desenlaces ausentes o no evaluables')
    resultado['Z'] = resultado.Z.astype(int)
    if not np.array_equal(resultado.y,resultado.Z.gt(0).astype(int)):
        raise ValueError('Cambió la definición original de riesgo')
    return resultado
def entrenamiento(actual, historicos, corte, ampliar):
    a = actual[(actual.INICIO < corte) & (actual.FIN < corte)].copy()
    if not ampliar:
        return a.reset_index(drop=True)
    h = historicos[(historicos.INICIO < corte) & (historicos.DISPONIBLE < corte)].copy()
    if len(h):
        # Una sola versión por curso/inicio; se conserva su multiplicidad de participantes.
        ultima = h.groupby("EDICION").FECHA_CATALOGO.transform("max")
        h = h[h.FECHA_CATALOGO == ultima]
    combinado = pd.concat([a, h], ignore_index=True)
    assert combinado.DISPONIBLE.lt(corte).all()
    return combinado


def particionar(actual, historicos, corte):
    """Train con disponibilidad previa, dos meses reservados y test por inicio."""
    corte = pd.Timestamp(corte)
    inicio_cal = corte-pd.DateOffset(months=2)
    train = entrenamiento(actual, historicos, corte, True)
    train = train[train.INICIO < inicio_cal].reset_index(drop=True)
    cal = actual[(actual.INICIO >= inicio_cal) & (actual.INICIO < corte)
                 & (actual.DISP_ETIQUETA < corte)].copy().reset_index(drop=True)
    val = actual[(actual.INICIO >= corte) & (actual.INICIO < corte+pd.DateOffset(months=1))].copy().reset_index(drop=True)
    for a, b in [(train, cal), (train, val), (cal, val)]:
        if set(a.EDICION) & set(b.EDICION):
            raise ValueError('Edición compartida entre particiones')
    if not train.DISPONIBLE.lt(corte).all() or not cal.DISP_ETIQUETA.lt(corte).all():
        raise ValueError('Etiquetas futuras')
    return train, cal, val


def cargar_datos(root):
    actual, historicos, calidad, hashes = leer_fuentes(root)
    lookup = leer_desenlaces(root)
    actual = agregar_desenlace(actual, lookup)
    historicos = agregar_desenlace(historicos, lookup)
    actual['DISP_ETIQUETA'] = actual.groupby('EDICION').FIN.transform('max')
    return actual, historicos, calidad, hashes


def cohorte_evaluacion(actual):
    x = actual[actual.INICIO.ge(pd.Timestamp('2026-01-01'))
               & actual.INICIO.lt(pd.Timestamp('2026-06-01'))
               & actual.TRABAJA_ENTIDAD_PUBLICA.map(normalizar).eq('SI')].copy()
    x['INICIO'] = x.INICIO.dt.strftime('%Y-%m-%d')
    return x[ENTRADAS+['ROW_ID', 'EDICION', 'y', 'Z']].reset_index(drop=True)


def leer_territorio(root):
    """Indicadores distritales verificados por hash; no contienen desenlaces de SERVIR."""
    fuente = EXTERNAS[0]
    path = Path(root)/fuente["path"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != fuente["sha256"]:
        raise ValueError("El archivo territorial no coincide con la versión registrada: "+str(path))
    u = pd.read_csv(path, dtype={"inei": str}).dropna(subset=["inei"])
    t = pd.DataFrame({"UBIGEO": u.inei, "DEP": u.departamento.map(normalizar),
                      "PROV": u.provincia.map(normalizar), "DIST": u.distrito.map(normalizar)})
    for origen, destino in TERR_NUM.items():
        t[destino] = pd.to_numeric(u[origen], errors="coerce")
    t["TERR_LOG_DENSIDAD"] = np.log1p(t.TERR_LOG_DENSIDAD)
    t["TERR_MACROREGION"] = u.macroregion_inei.map(normalizar)
    return t.reset_index(drop=True)


def unificar(actual, historicos):
    """Una sola versión por edición: actual primero y, en históricos, el catálogo más reciente."""
    h = historicos[historicos.FECHA_CATALOGO == historicos.groupby("EDICION").FECHA_CATALOGO.transform("max")]
    return pd.concat([actual, h], ignore_index=True)


def particionar_desarrollo(actual, historicos, corte):
    """Mismas reglas que particionar(), con evaluación SI del mes siguiente sobre todas las fuentes."""
    corte = pd.Timestamp(corte)
    train = entrenamiento(actual, historicos, corte, True)
    train = train[train.INICIO < corte-pd.DateOffset(months=2)].reset_index(drop=True)
    todo = unificar(actual, historicos)
    val = todo[(todo.INICIO >= corte) & (todo.INICIO < corte+pd.DateOffset(months=1))
               & todo.TRABAJA_ENTIDAD_PUBLICA.eq("SI")].reset_index(drop=True)
    if set(train.EDICION) & set(val.EDICION):
        raise ValueError("Edición compartida entre particiones")
    if not train.DISPONIBLE.lt(corte).all():
        raise ValueError("Etiquetas futuras")
    return train, val

"""Regresión logística, distancias a perfiles y combinación mensual de riesgo."""
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin, TransformerMixin
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import silhouette_score
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler, TargetEncoder
from threadpoolctl import threadpool_limits
from datos import CATEGORICAS, NUMERICAS, ENTRADAS, TERR_NUM, normalizar, preparar_entrada

TERR_NUMERICAS = list(TERR_NUM.values())
TERR_CATEGORICAS = ['TERR_MACROREGION', 'TERR_NIVEL']

def preparador(categoricas=None, numericas=None):
    cats = CATEGORICAS if categoricas is None else categoricas
    nums = NUMERICAS if numericas is None else numericas
    return ColumnTransformer([
        ('num', Pipeline([('imputar', SimpleImputer(strategy='median')),
                          ('escalar', StandardScaler())]), nums),
        ('cat', Pipeline([('imputar', SimpleImputer(strategy='constant', fill_value='SIN_DATO')),
                          ('onehot', OneHotEncoder(handle_unknown='ignore'))]), cats),
    ])

class Perfiles(TransformerMixin, BaseEstimator):
    """La geometría excluye título, año y desenlaces; nunca identifica personas."""
    def __init__(self, k=4, semilla=42):
        self.k = k
        self.semilla = semilla

    def fit(self, X, y=None):
        self.preparar_ = preparador([c for c in CATEGORICAS if c != 'NOMBRE_CAPACITACION'],
                                   ['HORAS_ACADEMICAS', 'MES_INICIO'])
        z = self.preparar_.fit_transform(X)
        self.kmeans_ = KMeans(n_clusters=self.k, n_init=10, max_iter=200, random_state=self.semilla)
        labels = self.kmeans_.fit_predict(z)
        self.silueta_ = float(silhouette_score(z, labels, sample_size=min(1000, len(X)),
                                             random_state=self.semilla)) if len(set(labels)) > 1 else None
        self.tamanos_ = np.bincount(labels, minlength=self.k).tolist()
        self.columnas_ = [f'DIST_PERFIL_{i}' for i in range(self.k)]
        return self

    def transform(self, X):
        x = X.copy()
        dist = self.kmeans_.transform(self.preparar_.transform(X))
        x[self.columnas_] = dist
        return x

class SalidaTresClases(ClassifierMixin):
    tres_clases = True

    def predict_desglose(self, X):
        p = self.modelo_.predict_proba(self.preparar_.transform(X))
        salida = np.zeros((len(X), 3))
        for i, c in enumerate(self.modelo_.classes_):
            salida[:, int(c)] = p[:, i]
        return salida

    def predict_proba(self, X):
        q = self.predict_desglose(X)[:, 1:].sum(axis=1).clip(0, 1)
        return np.column_stack([1-q, q])

    def predict(self, X):
        return self.predict_proba(X)[:, 1] >= .5

class LogisticaCurso(SalidaTresClases, BaseEstimator):
    def __init__(self, k=None, sin_titulo=False, semilla=42, C=1., class_weight=None, territorio=None):
        self.k = k
        self.sin_titulo = sin_titulo
        self.semilla = semilla
        self.C = C
        self.class_weight = class_weight
        self.territorio = territorio

    def fit(self, X, z):
        cats = [c for c in CATEGORICAS if not (self.sin_titulo and c == 'NOMBRE_CAPACITACION')]
        nums = list(NUMERICAS)
        pasos = []
        if self.territorio is not None:
            pasos.append(('territorio', ContextoTerritorial(self.territorio)))
            cats, nums = cats + TERR_CATEGORICAS, nums + TERR_NUMERICAS
        if self.k:
            pasos.append(('perfiles', Perfiles(self.k, self.semilla)))
            nums = nums + [f'DIST_PERFIL_{i}' for i in range(self.k)]
        pasos.append(('entradas', preparador(cats, nums)))
        self.preparar_ = pasos[0][1] if len(pasos) == 1 else Pipeline(pasos)
        features = self.preparar_.fit_transform(X)
        self.modelo_ = LogisticRegression(C=self.C, class_weight=self.class_weight, max_iter=2000,
                                          random_state=self.semilla).fit(features, z)
        self.classes_ = np.array([0, 1])
        return self

class ContextoTerritorial(TransformerMixin, BaseEstimator):
    """Indicadores del distrito de la entidad; respaldo en la capital provincial y departamental.

    La tabla viaja dentro del artefacto, no usa desenlaces y no identifica personas.
    """
    ALIAS_DEP = {'LIMA METROPOLITANA': 'LIMA', 'LIMA PROVINCIAS': 'LIMA', 'CUZCO': 'CUSCO'}

    def __init__(self, tabla):
        self.tabla = tabla

    def fit(self, X=None, y=None):
        t = self.tabla
        filas = t[TERR_NUMERICAS + ['TERR_MACROREGION']].to_dict(orient='records')
        self.distrito_ = dict(zip(zip(t.DEP, t.PROV, t.DIST), filas))
        # Las entidades suelen ubicarse en capitales: ubigeo XXYY01 (provincia) y XX0101 (departamento).
        self.provincia_ = {(d, p): f for d, p, u, f in zip(t.DEP, t.PROV, t.UBIGEO, filas) if u.endswith('01')}
        self.departamento_ = {d: f for d, u, f in zip(t.DEP, t.UBIGEO, filas) if u.endswith('0101')}
        return self

    def buscar(self, dep, prov, dist):
        dep = self.ALIAS_DEP.get(dep, dep)
        if (dep, prov, dist) in self.distrito_: return self.distrito_[(dep, prov, dist)], 'DISTRITO'
        if (dep, prov) in self.provincia_: return self.provincia_[(dep, prov)], 'PROVINCIA'
        if dep in self.departamento_: return self.departamento_[dep], 'DEPARTAMENTO'
        return {}, 'NINGUNO'

    def transform(self, X):
        x = X.copy()
        claves = list(zip(x.DEPARTAMENTO.map(normalizar), x.PROVINCIA.map(normalizar), x.DISTRITO.map(normalizar)))
        cache = {k: self.buscar(*k) for k in set(claves)}
        valores = pd.DataFrame([cache[k][0] for k in claves], index=x.index,
                               columns=TERR_NUMERICAS + ['TERR_MACROREGION'])
        x[TERR_NUMERICAS] = valores[TERR_NUMERICAS].astype(float)
        x['TERR_MACROREGION'] = valores.TERR_MACROREGION.fillna('SIN_DATO')
        x['TERR_NIVEL'] = [cache[k][1] for k in claves]
        return x


class BoostingCurso(SalidaTresClases, BaseEstimator):
    """Alternativa no lineal; categorías con target encoding y validación cruzada interna."""
    def __init__(self, learning_rate=.1, max_leaf_nodes=31, min_samples_leaf=20, semilla=42, territorio=None):
        self.learning_rate = learning_rate
        self.max_leaf_nodes = max_leaf_nodes
        self.min_samples_leaf = min_samples_leaf
        self.semilla = semilla
        self.territorio = territorio

    def fit(self, X, z):
        cats, nums, pasos = list(CATEGORICAS), list(NUMERICAS), []
        if self.territorio is not None:
            pasos.append(('territorio', ContextoTerritorial(self.territorio)))
            cats, nums = cats + TERR_CATEGORICAS, nums + TERR_NUMERICAS
        pasos.append(('entradas', ColumnTransformer([
            ('num', 'passthrough', nums),
            ('cat', TargetEncoder(target_type='multiclass',
                                          cv=StratifiedKFold(5, shuffle=True, random_state=self.semilla)), cats)])))
        self.preparar_ = Pipeline(pasos)
        features = self.preparar_.fit_transform(X, z)
        self.modelo_ = HistGradientBoostingClassifier(
            learning_rate=self.learning_rate, max_leaf_nodes=self.max_leaf_nodes,
            min_samples_leaf=self.min_samples_leaf, random_state=self.semilla).fit(features, z)
        self.classes_ = np.array([0, 1])
        return self


def ajustar_modelo(config, train, territorio=None):
    """Entrena una configuración en una ventana y devuelve el modelo con guarda SI."""
    tabla = territorio if config.get('territorio') else None
    with threadpool_limits(limits=2):
        if config['familia'] == 'hgb':
            return ModeloPublico(BoostingCurso(config['learning_rate'], config['max_leaf_nodes'],
                                               config['min_samples_leaf'], 42, tabla).fit(train, train.Z))
        params = dict(C=config.get('C', 1.), class_weight=config.get('class_weight'), territorio=tabla)
        base = LogisticaCurso(**params).fit(train, train.Z)
        if not config.get('k'):
            return ModeloPublico(base)
        perfiles = LogisticaCurso(k=config['k'], **params).fit(train, train.Z)
        w = config.get('peso_perfiles', .5)
        return ModeloPublico(PromedioRiesgo([base, perfiles], [1-w, w]))


def es_publico(x):
    return x.TRABAJA_ENTIDAD_PUBLICA.map(normalizar).eq("SI")

class ModeloPublico(ClassifierMixin,BaseEstimator):
    def __init__(self,base):self.base=base
    @property
    def tres_clases(self):return self.base.tres_clases
    @staticmethod
    def entradas(X):
        if not es_publico(X).all():raise ValueError('Modelo limitado a TRABAJA_ENTIDAD_PUBLICA=SI; no extrapolar a NO o desconocidos')
        X=X.copy();X['TRABAJA_ENTIDAD_PUBLICA']='SI';return X
    def predict_proba(self,X):return self.base.predict_proba(self.entradas(X))
    def predict_desglose(self,X):return self.base.predict_desglose(self.entradas(X))
    def predict(self,X):return self.predict_proba(X)[:,1]>=.5
class PromedioRiesgo(ClassifierMixin, BaseEstimator):
    tres_clases = True
    def __init__(self, modelos, pesos=None): self.modelos = modelos; self.pesos = pesos
    def predict_desglose(self, X):
        if not self.modelos: raise ValueError('No hay componentes')
        # getattr: el artefacto del TP->TF se guardó antes de existir pesos (media simple).
        return np.average([m.predict_desglose(X) for m in self.modelos], axis=0,
                          weights=getattr(self, 'pesos', None))
    def predict_proba(self, X):
        q = self.predict_desglose(X)[:, 1:].sum(axis=1).clip(0, 1)
        return np.column_stack([1-q, q])
    def predict(self, X): return self.predict_proba(X)[:, 1] >= .5
class SistemaFinalMensual(ClassifierMixin, BaseEstimator):
    tres_clases = True
    def __init__(self, versiones, umbral=.1):
        self.versiones = versiones; self.umbral = umbral

    def preparar(self, X):
        x = preparar_entrada(X)
        meses = x.INICIO.dt.strftime('%Y-%m-01')
        desconocidos = set(meses)-set(self.versiones)
        if desconocidos:
            raise ValueError('Demostración retrospectiva: no hay modelo registrado para '+', '.join(sorted(desconocidos)))
        return x, meses

    def predict_desglose(self, X):
        x, meses = self.preparar(X); salida = np.empty((len(x), 3))
        with threadpool_limits(limits=2):
            for mes, indices in meses.groupby(meses).groups.items():
                salida[indices] = self.versiones[mes].predict_desglose(x.loc[indices])
        if not np.isfinite(salida).all(): raise ValueError('Predicción no finita')
        np.testing.assert_allclose(salida.sum(axis=1), 1., atol=1e-12, rtol=0)
        return salida

    def predict_proba(self, X):
        q = self.predict_desglose(X)[:, 1:].sum(axis=1).clip(0, 1)
        return np.column_stack([1-q, q])

    def predict(self, X): return (self.predict_proba(X)[:, 1] >= self.umbral).astype(int)

    def resultados(self, X):
        x, meses = self.preparar(X); d = self.predict_desglose(X); q = d[:, 1:].sum(axis=1).clip(0, 1)
        return pd.DataFrame({'score_riesgo': q, 'alerta_riesgo': (q >= self.umbral).astype(int),
            'score_desaprobado': d[:, 1], 'score_retirado': d[:, 2], 'fecha_modelo': meses})

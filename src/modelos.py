"""Regresión logística, distancias a perfiles y combinación mensual de riesgo."""
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin, TransformerMixin
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import silhouette_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from threadpoolctl import threadpool_limits
from datos import CATEGORICAS, NUMERICAS, ENTRADAS, normalizar, preparar_entrada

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
    def __init__(self, k=None, sin_titulo=False, semilla=42):
        self.k = k
        self.sin_titulo = sin_titulo
        self.semilla = semilla

    def fit(self, X, z):
        cats = [c for c in CATEGORICAS if not (self.sin_titulo and c == 'NOMBRE_CAPACITACION')]
        if self.k is None:
            self.preparar_ = preparador(cats)
        else:
            self.preparar_ = Pipeline([
                ('perfiles', Perfiles(self.k, self.semilla)),
                ('entradas', preparador(cats, NUMERICAS + [f'DIST_PERFIL_{i}' for i in range(self.k)]))])
        features = self.preparar_.fit_transform(X)
        self.modelo_ = LogisticRegression(C=1, class_weight=None, max_iter=2000,
                                          random_state=self.semilla).fit(features, z)
        self.classes_ = np.array([0, 1])
        return self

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
    def __init__(self, modelos): self.modelos = modelos
    def predict_desglose(self, X):
        if not self.modelos: raise ValueError('No hay componentes')
        return np.mean([m.predict_desglose(X) for m in self.modelos], axis=0)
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

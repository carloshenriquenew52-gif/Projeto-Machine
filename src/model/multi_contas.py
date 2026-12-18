"""Modelagem não supervisionada de multi-contas e compartilhamento (RBA Dataset).

A base preparada (`data/processed/dados_preparados.csv`, notebook `02_prep.ipynb`) tem
uma linha por login. As peças aqui montam a matriz de atributos, combinam os modelos do
README (K-Means, Isolation Forest, DBSCAN, PCA) num **score de risco 0–100** e mapeiam
o score nas três ações de produto:

| Score        | Ação                                  | Produto                          |
|:-------------|:--------------------------------------|:---------------------------------|
| < 40         | verde: acesso contínuo                | nada                            |
| 40 – 70      | amarelo: suspeito / viagem            | step-up MFA                     |
| > 70         | vermelho: compartilhamento/multi-conta| restrição de sessão / assento extra |

O score é um consenso de três sinais, cada um transformado em percentil (0–100) e
somado com pesos:

1. **Isolation Forest**: quanto o login se afasta da nuvem normal (`score_samples`);
2. **K-Means**: distância do login ao centro do grupo "mais suspeito" (o grupo com maior
   média de `n_contas_no_contexto`);
3. **DBSCAN**: ruído (-1) conta como suspeito; quem está em grupo pequeno também.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN, KMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    adjusted_mutual_info_score,
    adjusted_rand_score,
    silhouette_score,
)
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

#: Colunas numéricas da base preparada (uma-hot já vem do `prepare.py`)
COLUNAS_NUMERICAS = [
    "browser_major_ord",
    "os_major_ord",
    "rtt_ms",
    "hora",
    "dia_semana",
    "minuto_do_dia",
    "n_contas_no_contexto",
    "n_contextos_por_conta",
]

#: Limiares do score de risco nas três ações de produto
LIMIAR_AMARELO = 40
LIMIAR_VERMELHO = 70

PESOS_SCORE = {"isolation": 0.5, "kmeans": 0.3, "dbscan": 0.2}


def colunas_atributos(df: pd.DataFrame) -> list[str]:
    """Atributos do modelo: numéricas conhecidas + as uma-hot (colunas binárias 0/1)."""
    numericas = [c for c in COLUNAS_NUMERICAS if c in df.columns]
    uma_hot = [
        c
        for c in df.columns
        if c.startswith(("device_type_", "country_", "region_")) and c not in numericas
    ]
    return numericas + uma_hot


def montar_matriz(df: pd.DataFrame, atributos: list[str] | None = None):
    """Matriz de atributos: uma-hot + numéricas (ausentes pela mediana), escalonadas.

    Devolve a matriz e o `StandardScaler` ajustado (guardar o scaler para transformar
    logins novos na implantação).
    """
    if atributos is None:
        atributos = colunas_atributos(df)
    X = df[atributos].astype(float).copy()
    medianas = X.median(numeric_only=True)
    X = X.fillna(medianas)
    scaler = StandardScaler().fit(X)
    return (
        pd.DataFrame(scaler.transform(X), columns=atributos, index=df.index),
        scaler,
        medianas,
    )


def transformar_matriz(df: pd.DataFrame, scaler, medianas: pd.Series, atributos: list[str]):
    """Mesma transformação do treino, para logins novos (implantação).

    Colunas uma-hot que só existiam em algumas categorias do treino (um país ou
    região que não aparece no lote novo) entram como zero, como no `handle_unknown`.
    """
    faltando = [c for c in atributos if c not in df.columns]
    if faltando:
        df = df.assign(**dict.fromkeys(faltando, 0.0))
    X = df[atributos].astype(float).copy()
    X = X.fillna(medianas)
    return pd.DataFrame(scaler.transform(X), columns=atributos, index=df.index)


def percentil(serie: pd.Series) -> pd.Series:
    """Ranking em 0–100 (maior = mais suspeito), robusto a empates."""
    return serie.rank(pct=True, method="average") * 100


def grupo_suspeito(kmeans: KMeans, X: pd.DataFrame, n_contas: pd.Series) -> int:
    """Índice do grupo de clusters com maior média de `n_contas_no_contexto`."""
    rotulos = pd.Series(kmeans.predict(X), index=X.index)
    medias = rotulos.groupby(rotulos).apply(lambda g: n_contas.loc[g.index].mean())
    return int(medias.idxmax())


def rotulos_dbscan(dbscan: DBSCAN, X: pd.DataFrame) -> pd.Series:
    """Rótulo DBSCAN para pontos novos: o do primeiro núcleo a até `eps` (-1 se não houver)."""
    if len(dbscan.components_) == 0:
        return pd.Series(-1, index=X.index)
    _, indices = NearestNeighbors(radius=dbscan.eps).fit(dbscan.components_).radius_neighbors(X)
    rotulos = np.full(len(X), -1)
    for i, idx in enumerate(indices):
        if len(idx):
            rotulos[i] = dbscan.labels_[idx[0]]  # rótulo do núcleo mais próximo a até eps
    return pd.Series(rotulos, index=X.index)


def score_risco(
    X: pd.DataFrame,
    isolation: IsolationForest,
    kmeans: KMeans,
    dbscan: DBSCAN | None,
    n_contas: pd.Series,
    pesos: dict[str, float] = PESOS_SCORE,
) -> pd.Series:
    """Score de risco 0–100: consenso de isolation forest, distância ao grupo suspeito e DBSCAN."""
    suspeito_iso = -isolation.score_samples(X)
    suspeito_kmeans = np.linalg.norm(
        X - kmeans.cluster_centers_[grupo_suspeito(kmeans, X, n_contas)], axis=1
    )
    partes = {
        "isolation": percentil(pd.Series(suspeito_iso, index=X.index)),
        "kmeans": percentil(pd.Series(suspeito_kmeans, index=X.index)),
    }
    if dbscan is not None:
        rotulos = rotulos_dbscan(dbscan, X)
        tamanhos = rotulos.value_counts()
        suspeito_dbscan = np.where(
            rotulos.eq(-1), 100.0, 100.0 / tamanhos.loc[rotulos].clip(lower=1)
        )
        partes["dbscan"] = percentil(pd.Series(suspeito_dbscan, index=X.index))
    score = sum(pesos[p] * partes[p] for p in partes)
    return score / sum(pesos[p] for p in partes)


def acao(
    score: pd.Series | float,
    limiar_amarelo: float = LIMIAR_AMARELO,
    limiar_vermelho: float = LIMIAR_VERMELHO,
) -> pd.Series | str:
    """Ação de produto conforme o score: verde, amarelo ou vermelho."""

    def uma(v):
        if v < limiar_amarelo:
            return "verde"
        if v <= limiar_vermelho:
            return "amarelo"
        return "vermelho"

    if isinstance(score, pd.Series):
        return score.map(uma)
    return uma(score)


def metricas_agrupamento(rotulos: np.ndarray, X: np.ndarray) -> dict:
    """Silhueta (maior é melhor) quando há de 2 a n-1 grupos."""
    grupos = np.asarray(rotulos)
    if len(np.unique(grupos)) < 2:
        return {"silhueta": float("nan")}
    return {"silhueta": float(silhouette_score(X, grupos))}


def metricas_externas(rotulos: np.ndarray, alvo: np.ndarray) -> dict:
    """ARI e AMI contra o rótulo (0 = acaso, 1 = idênticos)."""
    return {
        "ari": float(adjusted_rand_score(alvo, rotulos)),
        "ami": float(adjusted_mutual_info_score(alvo, rotulos)),
    }


def pca_2d(X: pd.DataFrame) -> np.ndarray:
    """Projeção 2D para visualização."""
    return PCA(n_components=2, random_state=42).fit_transform(X)

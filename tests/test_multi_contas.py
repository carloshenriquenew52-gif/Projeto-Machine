import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN, KMeans
from sklearn.ensemble import IsolationForest

from src.model.multi_contas import (
    acao,
    colunas_atributos,
    montar_matriz,
    score_risco,
    transformar_matriz,
)


def base_exemplo(n=200, semente=42):
    rng = np.random.default_rng(semente)
    df = pd.DataFrame(
        {
            "browser_major_ord": rng.integers(10, 140, n),
            "os_major_ord": rng.integers(10, 16, n),
            "rtt_ms": rng.normal(40, 10, n),
            "hora": rng.integers(0, 24, n),
            "dia_semana": rng.integers(0, 7, n),
            "minuto_do_dia": rng.integers(0, 1440, n),
            "n_contas_no_contexto": rng.integers(1, 20, n),
            "n_contextos_por_conta": rng.integers(1, 5, n),
            "device_type_mobile": rng.integers(0, 2, n),
            "country_BR": 1,
        }
    )
    df.loc[rng.random(n) < 0.1, "rtt_ms"] = np.nan
    return df


def test_colunas_atributos_e_matriz():
    df = base_exemplo()
    atributos = colunas_atributos(df)
    assert "rtt_ms" in atributos and "device_type_mobile" in atributos
    X, scaler, medianas = montar_matriz(df, atributos)
    assert len(X) == len(df)
    assert not X.isna().any().any()
    # a mediana gravada preenche os ausentes de rtt
    assert not medianas.isna().any()
    X2 = transformar_matriz(df, scaler, medianas, atributos)
    pd.testing.assert_frame_equal(X, X2)


def test_score_risco_e_acao():
    df = base_exemplo()
    X, _, _ = montar_matriz(df)
    isolation = IsolationForest(n_estimators=50, random_state=0).fit(X)
    kmeans = KMeans(n_clusters=3, n_init=5, random_state=0).fit(X)
    dbscan = DBSCAN(eps=3.0, min_samples=5).fit(X)
    score = score_risco(X, isolation, kmeans, dbscan, df["n_contas_no_contexto"])
    assert score.between(0, 100).all()
    assert set(acao(score)) <= {"verde", "amarelo", "vermelho"}
    assert acao(10) == "verde"
    assert acao(55) == "amarelo"
    assert acao(90) == "vermelho"


def test_score_sem_dbscan():
    df = base_exemplo()
    X, _, _ = montar_matriz(df)
    isolation = IsolationForest(n_estimators=50, random_state=0).fit(X)
    kmeans = KMeans(n_clusters=2, n_init=5, random_state=0).fit(X)
    score = score_risco(X, isolation, kmeans, None, df["n_contas_no_contexto"])
    assert score.between(0, 100).all()

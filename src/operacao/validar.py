"""Avaliação em casos adjudicados da mesma janela, sem imputar negativos."""

import argparse
import json
from pathlib import Path

import pandas as pd
from sklearn.metrics import (
    adjusted_mutual_info_score,
    adjusted_rand_score,
    average_precision_score,
    confusion_matrix,
    roc_auc_score,
)

from src.operacao.auditar import sha256


def avaliar(previsoes, casos, visao):
    chave, alvo, score = {
        "contas": ("User ID", "compartilhamento_confirmado", "sharing_risk_score"),
        "contextos": ("full_context_id", "multi_contas_confirmado", "multi_account_risk_score"),
        "logins": ("event_id", "multi_contas_confirmado", "score_risco"),
    }[visao]
    if not {chave, alvo, "revisor", "evidencia", "sha256_previsoes"} <= set(casos):
        raise ValueError("Forneça casos confirmados com referência de revisão")
    if not casos.sha256_previsoes.eq(sha256(previsoes)).all():
        raise ValueError("A revisão pertence a outro arquivo de previsões")
    if casos[[chave, "revisor", "evidencia"]].fillna("").apply(
        lambda s: s.astype(str).str.strip().eq("")
    ).any().any() or set(casos[alvo]) != {0, 1}:
        raise ValueError("Exigem-se positivos e negativos confirmados e rastreáveis")
    tabela = pd.read_csv(previsoes, dtype={chave: "string"})
    base = casos[[chave, alvo]].merge(tabela, on=chave, how="left", validate="one_to_one")
    if not base[score].between(0, 100).all():
        raise ValueError("Caso sem previsão válida na janela")
    y = base[alvo]
    if visao == "contas":
        regras = {
            "medio_ou_alto": base.risk_tier.isin(["medium", "high"]),
            "alto": base.risk_tier.eq("high"),
        }
    elif visao == "contextos":
        regras = {"suspeito": base.multi_account_suspect}
    else:
        regras = {"amarelo_ou_vermelho": base[score].ge(40), "vermelho": base[score].gt(70)}
    resultado = {
        "visao": visao,
        "avaliados": len(base),
        "elegiveis": len(tabela),
        "positivos": int(y.sum()),
        "auc": float(roc_auc_score(y, base[score])),
        "ap": float(average_precision_score(y, base[score])),
        "ari": float(adjusted_rand_score(y, base.kmeans_cluster)),
        "ami": float(adjusted_mutual_info_score(y, base.kmeans_cluster)),
    }
    for nome, alerta in regras.items():
        vn, fp, fn, vp = map(int, confusion_matrix(y, alerta, labels=[0, 1]).ravel())
        resultado[nome] = {
            "vp": vp,
            "fp": fp,
            "fn": fn,
            "vn": vn,
            "precisao": vp / (vp + fp) if vp + fp else None,
            "recall": vp / (vp + fn),
        }
    return resultado


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visao", choices=["contas", "contextos", "logins"])
    parser.add_argument("previsoes", type=Path)
    parser.add_argument("casos", type=Path)
    args = parser.parse_args()
    casos = pd.read_csv(
        args.casos, dtype={"User ID": "string", "full_context_id": "string", "event_id": "string"}
    )
    print(json.dumps(avaliar(args.previsoes, casos, args.visao), indent=2, allow_nan=False))

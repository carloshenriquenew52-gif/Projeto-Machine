"""Mede o efeito da composição da amostra sobre a avaliação indireta por login."""

from pathlib import Path

import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from src.data.prepare import carregar


def comparar():
    dados = carregar()
    scores = pd.read_csv("reports/figures/avaliacao_multi_contas/score_vs_rotulo.csv")
    base = dados.merge(scores, on="event_id", validate="one_to_one")
    if len(base) != len(dados) or not base.is_multi_account.eq(base.proxy).all():
        raise ValueError("Avaliação e amostra incompatíveis")
    mais_frequente = base.account_id.value_counts().idxmax()
    grupos = {
        "amostra": base,
        "sem_id_mais_frequente": base[base.account_id.ne(mais_frequente)],
        "sucessos": base[base.login_successful.eq(1)],
    }
    linhas = []
    for nome, grupo in grupos.items():
        y = grupo.proxy
        score = grupo.score_risco
        alerta = score.gt(70)
        linhas.append(
            {
                "grupo": nome,
                "n": len(y),
                "positivos": int(y.sum()),
                "base": y.mean(),
                "auc": roc_auc_score(y, score),
                "ap": average_precision_score(y, score),
                "alertas": int(alerta.sum()),
                "vp": int(y[alerta].sum()),
                "precisao": y[alerta].mean(),
                "recall": y[alerta].sum() / y.sum(),
            }
        )
    return pd.DataFrame(linhas)


if __name__ == "__main__":
    comparar().to_csv(Path("reports") / "sensibilidade.csv", index=False)

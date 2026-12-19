"""Confere os CSVs da CLI contra uma janela de origem e gera evidência agregada."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.model.account_sharing.features import prepare_events


def sha256(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def conferir(condicao, mensagem):
    if not condicao:
        raise ValueError(mensagem)


def auditar(entrada: Path, pasta: Path):
    relatorio = json.loads((pasta / "report.json").read_text())
    bruto = pd.read_csv(entrada, dtype={"User ID": "string"})
    eventos = prepare_events(bruto)
    contas = pd.read_csv(
        pasta / "accounts.csv", dtype={"User ID": "string"}, float_precision="round_trip"
    )
    contextos = pd.read_csv(pasta / "contexts.csv", float_precision="round_trip")
    conferir(len(bruto) == relatorio["input_events"], "Volume de entrada divergente")
    for tabela, chave, campo, contagem in [
        (contas, "User ID", "sharing_risk_score", "scored_accounts"),
        (contextos, "full_context_id", "multi_account_risk_score", "scored_contexts"),
    ]:
        volumes = eventos.groupby(chave).size()
        elegiveis = volumes[volumes >= 2]
        conferir(
            len(tabela) == len(elegiveis) == relatorio[contagem]
            and tabela[chave].is_unique
            and tabela[chave].map(elegiveis).eq(tabela.total_logins).all(),
            f"Cobertura divergente em {chave}",
        )
        conferir(tabela[campo].between(0, 100).all(), f"Score inválido em {chave}")
    conferir(not contas.empty and not contextos.empty, "Janela sem entidades elegíveis")
    limiares = relatorio["sharing_thresholds"]
    diverso = contas.n_unique_full_contexts.ge(2)
    alto = (
        diverso
        & contas.sharing_risk_score.ge(limiares["high"])
        & (contas.n_unique_devices.ge(2) | contas.n_unique_asns.ge(2))
    )
    medio = diverso & contas.sharing_risk_score.ge(limiares["medium"])
    nivel = np.select([alto, medio], ["high", "medium"], default="low")
    acao = np.select(
        [alto, medio], ["review_sharing_or_extra_seat", "step_up_mfa"], default="allow"
    )
    conferir(
        contas.risk_tier.eq(nivel).all() and contas.recommended_action.eq(acao).all(),
        "Faixa ou ação divergente",
    )
    conferir(
        contas.reasons.fillna("").str.strip().ne("").all()
        and contas[
            [
                "n_unique_ips",
                "n_unique_subnets_24",
                "n_unique_asns",
                "n_unique_countries",
                "n_unique_devices",
                "rapid_context_switches",
            ]
        ]
        .notna()
        .all()
        .all(),
        "Explicações incompletas",
    )
    usuarios = eventos.groupby("full_context_id")["User ID"].nunique()
    conferir(
        contextos.full_context_id.map(usuarios).eq(contextos.n_unique_users).all()
        and contextos[["device_type", "country", "asn", "rapid_acct_switch_rate"]]
        .notna()
        .all()
        .all(),
        "Contexto incompleto",
    )
    suspeito = contextos.n_unique_users.ge(2) & contextos.multi_account_risk_score.ge(55)
    conferir(
        contextos.multi_account_suspect.eq(suspeito).all()
        and contextos.recommended_action.eq(
            np.where(suspeito, "review_multi_accounting", "allow")
        ).all(),
        "Suspeita ou ação divergente",
    )
    datas = pd.to_datetime(bruto["Login Timestamp"], format="mixed", utc=True)
    conferir(datas.notna().all(), "Instante ausente na janela")
    return {
        "sha256_entrada": sha256(entrada),
        "inicio": datas.min().isoformat(),
        "fim": datas.max().isoformat(),
        "eventos": len(bruto),
        "sucessos_validos": len(eventos),
        "contas_distintas": eventos["User ID"].nunique(),
        "contextos_distintos": eventos.full_context_id.nunique(),
        "contas": len(contas),
        "contextos": len(contextos),
        "faixas": contas.risk_tier.value_counts().to_dict(),
        "suspeitos": int(suspeito.sum()),
        "taxa_suspeitos": float(suspeito.mean()),
        "taxa_alto": float(alto.mean()),
        "rtt_ausente": float(eventos.rtt.isna().mean()),
        "rede_desconhecida": float(eventos.subnet.eq("unknown").mean()),
        "limiares": limiares,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entrada", type=Path)
    parser.add_argument("pasta", type=Path)
    args = parser.parse_args()
    print(json.dumps(auditar(**vars(args)), indent=2, allow_nan=False))

"""Converte o RBA Dataset para o esquema da base do projeto.

Entrada: `rba-dataset.csv` oficial (`das-group/rba-dataset`, v1.0.0, ~31,3 M linhas).
Saída: `data/raw/mmorpg_tibia_rba_multiaccount.csv` (24.627 linhas), o arquivo que o
notebook `02_prep.ipynb` e o módulo `src.data.prepare` consomem.

Mapeamento das colunas:

| Coluna da base do projeto    | Origem no RBA Dataset                                  |
|:-----------------------------|:-------------------------------------------------------|
| `event_id`                   | sequencial, após ordenar por `login_timestamp`         |
| `login_timestamp`            | `Login Timestamp`                                      |
| `account_id`                 | `User ID`                                              |
| `ip_address` … `asn`         | mesmas colunas                                         |
| `browser_name`/`browser_version` | `Browser Name and Version` separado no último token |
| `browser_major_ord`          | inteiro da versão maior do navegador                   |
| `device_type`                | `Device Type`                                          |
| `os_name`/`os_major_ord`     | `OS Name and Version` separado no último token         |
| `user_agent`                 | `User Agent String`                                    |
| `rtt_ms`                     | `Round-Trip Time [ms]` (ausentes viram NaN)            |
| `login_successful`           | `Login Successful` (True/False → 1/0)                 |
| `is_shared_ip_legit`         | derivada: IP com ≥ 3 contas na amostra, sem `Is Attack IP` |
| `is_multi_account`           | `Is Account Takeover` (conta usada por mais de um usuário) |

A amostra de 24.627 linhas mantém **todas** as linhas com `Is Account Takeover`
(o sinal de multi-conta, raro na base) e completa com linhas espaçadas uniformemente
pelo índice (cobertura temporal). Determinística: mesma entrada, mesma saída.

Uso:
    uv run python -m src.data.convert_rba                       # usa RBA_CSV ou o caminho padrão
    RBA_CSV=/caminho/rba-dataset.csv uv run python -m src.data.convert_rba --force
"""

from __future__ import annotations

import argparse
import os
import re
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
DESTINO = RAIZ / "data" / "raw" / "mmorpg_tibia_rba_multiaccount.csv"
PADRAO_RBA = Path("/media/pedro/Novo volume/rba/rba-dataset/rba-dataset.csv")
TOTAL = 24_627
#: Linhas do RBA Dataset v1.0.0 (para calcular o passo da amostra uniforme)
LINHAS_RBA = 31_269_265
USUARIOS_IP_COMPARTILHADO = 3

COLUNAS_DESTINO = [
    "event_id",
    "login_timestamp",
    "account_id",
    "ip_address",
    "country",
    "region",
    "city",
    "asn",
    "browser_name",
    "browser_version",
    "browser_major_ord",
    "device_type",
    "os_name",
    "os_major_ord",
    "user_agent",
    "rtt_ms",
    "login_successful",
    "is_shared_ip_legit",
    "is_multi_account",
]


def _split_nome_versao(texto: str) -> tuple[str, str]:
    """'Chrome Mobile 46.0.2490' -> ('Chrome Mobile', '46.0.2490'); '-' -> ('', '')."""
    if not isinstance(texto, str) or texto.strip() in ("-", ""):
        return "", ""
    partes = texto.rsplit(" ", 1)
    if len(partes) == 2 and re.fullmatch(r"[\d.]+", partes[1]):
        return partes[0], partes[1]
    return texto, ""


def _maior_ord(versao: str) -> int | None:
    """Inteiro da versão maior ('46.0.2490' -> 46); None quando não há versão."""
    if not versao:
        return None
    cabecalho = versao.split(".", 1)[0]
    return int(cabecalho) if cabecalho.isdigit() else None


def amostrar(caminho: Path) -> pd.DataFrame:
    """Lê o RBA em pedaços: todas as linhas de takeover + espaçadas até TOTAL."""
    colunas = [
        "index",
        "Login Timestamp",
        "User ID",
        "Round-Trip Time [ms]",
        "IP Address",
        "Country",
        "Region",
        "City",
        "ASN",
        "User Agent String",
        "Browser Name and Version",
        "OS Name and Version",
        "Device Type",
        "Login Successful",
        "Is Attack IP",
        "Is Account Takeover",
    ]
    takeovers: list[pd.DataFrame] = []
    regulares: list[pd.DataFrame] = []
    passo = max(1, LINHAS_RBA // TOTAL)  # ~24.6 mil linhas espaçadas uniformemente
    contador = 0
    for bloco in pd.read_csv(caminho, usecols=colunas, chunksize=1_000_000, dtype=str):
        takeover = bloco["Is Account Takeover"].str.lower().eq("true")
        takeovers.append(bloco[takeover])
        regulares.append(bloco.iloc[::passo])
        contador += len(bloco)
        print(f"[..] {contador:,} linhas lidas", flush=True)
    amostra = pd.concat(takeovers + regulares, ignore_index=True)
    return amostra


def converter(caminho: Path = PADRAO_RBA) -> pd.DataFrame:
    bruto = amostrar(caminho)
    bruto = bruto.drop_duplicates(subset="index", keep="first")

    # Corta para o tamanho-alvo: takeovers primeiro, depois as demais em ordem de índice.
    eh_takeover = bruto["Is Account Takeover"].str.lower().eq("true")
    bruto = (
        pd.concat(
            [bruto[eh_takeover].sort_values("index"), bruto[~eh_takeover].sort_values("index")]
        )
        .head(TOTAL)
        .reset_index(drop=True)
    )

    df = pd.DataFrame(
        {
            "login_timestamp": pd.to_datetime(bruto["Login Timestamp"], errors="coerce"),
            "account_id": bruto["User ID"],
            "ip_address": bruto["IP Address"],
            "country": bruto["Country"],
            "region": bruto["Region"],
            "city": bruto["City"],
            "asn": bruto["ASN"],
            "device_type": bruto["Device Type"],
            "user_agent": bruto["User Agent String"],
            "rtt_ms": pd.to_numeric(bruto["Round-Trip Time [ms]"], errors="coerce"),
            "login_successful": bruto["Login Successful"].str.lower().eq("true").astype(int),
            "is_multi_account": bruto["Is Account Takeover"].str.lower().eq("true").astype(int),
        }
    )
    navegadores = bruto["Browser Name and Version"].map(_split_nome_versao)
    sistemas = bruto["OS Name and Version"].map(_split_nome_versao)
    df["browser_name"] = [nome for nome, _ in navegadores]
    df["browser_version"] = [versao for _, versao in navegadores]
    df["browser_major_ord"] = [_maior_ord(v) for _, v in navegadores]
    df["os_name"] = [nome for nome, _ in sistemas]
    df["os_major_ord"] = [_maior_ord(v) for _, v in sistemas]

    # IP compartilhado legítimo: many users, no attack IP.
    contas_por_ip = bruto.groupby("IP Address")["User ID"].nunique()
    compartilhado = bruto["IP Address"].map(contas_por_ip) >= USUARIOS_IP_COMPARTILHADO
    sem_ataque = ~bruto["Is Attack IP"].str.lower().eq("true")
    df["is_shared_ip_legit"] = (compartilhado & sem_ataque).astype(int)

    df = df.sort_values("login_timestamp", kind="stable").reset_index(drop=True)
    df.insert(0, "event_id", np.arange(1, len(df) + 1))
    return df[COLUNAS_DESTINO]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--force", action="store_true", help="converte de novo")
    args = parser.parse_args()

    caminho = Path(os.environ.get("RBA_CSV", PADRAO_RBA))
    if not caminho.exists():
        raise SystemExit(
            f"RBA Dataset não encontrado em {caminho} (use RBA_CSV=/caminho/arquivo.csv)"
        )
    if args.force or not DESTINO.exists():
        df = converter(caminho)
        DESTINO.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(DESTINO, index=False)
        print(f"[ok] {DESTINO.name}: {len(df):,} linhas -> {DESTINO}")
    else:
        print(f"[ok] {DESTINO.name} já existe, pulando (--force para refazer)")


if __name__ == "__main__":
    main()

"""Preparação dos dados de multi-contas na amostra RBA."""

from pathlib import Path

import pandas as pd

RAW = Path("data/raw/mmorpg_tibia_rba_multiaccount.csv")
PROCESSED = Path("data/processed/dados_preparados.csv")

COLUNAS_EXCLUIDAS = ["event_id", "ip_address", "user_agent", "city", "login_timestamp"]
NOMINAIS_ONEHOT = ["device_type", "country", "region"]
ROTULOS = ["login_successful", "is_shared_ip_legit", "is_multi_account"]


def carregar(caminho: Path = RAW) -> pd.DataFrame:
    df = pd.read_csv(
        caminho, dtype={"account_id": "string"}, keep_default_na=False, na_values=["", "-"]
    )
    df["login_timestamp"] = pd.to_datetime(df["login_timestamp"])
    df = df.sort_values("login_timestamp", kind="stable").reset_index(drop=True)
    return df


def derivar_temporais(df: pd.DataFrame) -> pd.DataFrame:
    df["hora"] = df["login_timestamp"].dt.hour
    df["dia_semana"] = df["login_timestamp"].dt.dayofweek
    df["minuto_do_dia"] = df["login_timestamp"].dt.hour * 60 + df["login_timestamp"].dt.minute
    return df


def derivar_contexto(df: pd.DataFrame) -> pd.DataFrame:
    for coluna in [
        "device_type",
        "os_name",
        "browser_name",
        "browser_version",
        "country",
        "region",
    ]:
        df[coluna] = df[coluna].astype("string").fillna("unknown")
    df["device_fp"] = (
        df["device_type"].astype(str)
        + "|"
        + df["os_name"].astype(str)
        + "|"
        + df["browser_name"].astype(str)
        + "|"
        + df["browser_version"].astype(str)
    )
    df["contexto"] = df["device_fp"] + "|" + df["ip_address"].astype(str)
    return df


def derivar_multi_conta(df: pd.DataFrame) -> pd.DataFrame:
    ctx_contas = df.groupby("contexto")["account_id"].nunique().rename("n_contas_no_contexto")
    df = df.merge(ctx_contas, on="contexto", how="left")
    conta_ctx = df.groupby("account_id")["contexto"].nunique().rename("n_contextos_por_conta")
    df = df.merge(conta_ctx, on="account_id", how="left")
    return df


def aplicar_onehot(df: pd.DataFrame) -> pd.DataFrame:
    return pd.get_dummies(df, columns=NOMINAIS_ONEHOT, drop_first=False, dtype=int)


def selecionar_colunas(df: pd.DataFrame) -> pd.DataFrame:
    return df.drop(columns=[c for c in COLUNAS_EXCLUIDAS if c in df.columns])


def preparar(caminho_entrada: Path = RAW, caminho_saida: Path = PROCESSED) -> pd.DataFrame:
    df = carregar(caminho_entrada)
    df = derivar_temporais(df)
    df = derivar_contexto(df)
    df = derivar_multi_conta(df)
    df = aplicar_onehot(df)
    df = selecionar_colunas(df)
    caminho_saida.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(caminho_saida, index=False)
    print(f"OK: {df.shape[0]} linhas, {df.shape[1]} colunas -> {caminho_saida}")
    return df


if __name__ == "__main__":
    preparar()

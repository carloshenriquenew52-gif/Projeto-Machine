"""Extrai duas janelas consecutivas do fim do CSV oficial ordenado por tempo."""

import argparse
from pathlib import Path

import pandas as pd


def extrair(arquivo: Path, destino: Path, tamanho: int = 100_000):
    if tamanho < 1:
        raise ValueError("Tamanho inválido")
    # O CSV oficial tem um registro por linha. Ler o sufixo evita carregar 8,5 GiB.
    with arquivo.open("rb") as f:
        cabecalho = f.readline()
        inicio = f.tell()
        fim = f.seek(0, 2)
        tamanho_bytes = 600 * tamanho
        while True:
            pos = max(inicio, fim - tamanho_bytes)
            f.seek(pos)
            if pos != inicio:
                f.readline()
            linhas = f.readlines()[-2 * tamanho :]
            if len(linhas) == 2 * tamanho:
                break
            if pos == inicio:
                raise ValueError("CSV insuficiente para duas janelas completas")
            tamanho_bytes *= 2
    import io

    dados = pd.read_csv(
        io.BytesIO(cabecalho + b"".join(linhas)), usecols=["index", "Login Timestamp"]
    )
    datas = pd.to_datetime(dados["Login Timestamp"], format="mixed")
    if (
        len(dados) != 2 * tamanho
        or not dados["index"].diff().iloc[1:].eq(1).all()
        or not datas.is_monotonic_increasing
        or datas.iloc[tamanho - 1] >= datas.iloc[tamanho]
    ):
        raise ValueError("Verifique continuidade, ordenação e separação temporal")
    destino.mkdir(exist_ok=True, parents=True)
    for nome, bloco in [("treino", linhas[:tamanho]), ("previsao", linhas[tamanho:])]:
        (destino / f"{nome}.csv").write_bytes(cabecalho + b"".join(bloco))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arquivo", type=Path)
    parser.add_argument("--destino", type=Path, default=Path("data/external"))
    extrair(**vars(parser.parse_args()))

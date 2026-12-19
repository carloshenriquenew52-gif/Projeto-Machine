"""Executa uma janela isolada e sinaliza falhas e desvios no próprio host."""

import argparse
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

from src.operacao.auditar import auditar, sha256


def desvios(atual, referencia):
    alertas = []
    for campo in ["eventos", "sucessos_validos", "contas", "contextos"]:
        if not 0.5 * referencia[campo] <= atual[campo] <= 1.5 * referencia[campo]:
            alertas.append(campo)
    for campo in ["taxa_alto", "taxa_suspeitos", "rtt_ausente", "rede_desconhecida"]:
        if abs(atual[campo] - referencia[campo]) > 0.05:
            alertas.append(campo)
    if atual["limiares"] != referencia["limiares"]:
        alertas.append("limiares")
    return alertas


def executar(entrada, modelo, destino, referencia=None, candidato=False):
    destino.mkdir(parents=True, exist_ok=False)
    registro = {"inicio_utc": datetime.now(UTC).isoformat(), "candidato": candidato}
    try:
        if candidato:
            modelo = destino / "candidato.joblib"
        elif modelo is None or referencia is None:
            raise ValueError("Informe modelo confiável e referência para previsão")
        else:
            base = json.loads(referencia.read_text())
            if sha256(modelo) != base["sha256_modelo"]:
                raise ValueError("Modelo diferente da referência confiável")
        subprocess.run(
            [
                sys.executable,
                "-m",
                "src.model.account_sharing",
                "train" if candidato else "predict",
                "--input",
                str(entrada),
                "--model",
                str(modelo),
                "--output-dir",
                str(destino),
            ],
            check=True,
        )
        atual = auditar(entrada, destino)
        atual["sha256_modelo"] = sha256(modelo)
        (destino / "auditoria.json").write_text(json.dumps(atual, indent=2) + "\n")
        alertas = []
        if not candidato:
            alertas = desvios(atual, base)
            if atual["sha256_modelo"] != base["sha256_modelo"]:
                alertas.append("versao_modelo")
            if datetime.fromisoformat(atual["inicio"]) <= datetime.fromisoformat(base["fim"]):
                alertas.append("sobreposicao_com_treino")
        registro["desvios"] = alertas
        codigo = 3 if alertas else 0
    except Exception as erro:
        registro["erro"] = type(erro).__name__
        codigo = 2
    registro["fim_utc"] = datetime.now(UTC).isoformat()
    registro["codigo"] = codigo
    mensagem = json.dumps(registro, indent=2)
    (destino / "estado.json").write_text(mensagem + "\n")
    if codigo:
        (destino / "ALERTA.json").write_text(mensagem + "\n")
        print(mensagem, file=sys.stderr)
    return codigo


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entrada", type=Path)
    parser.add_argument("destino", type=Path)
    parser.add_argument("--modelo", type=Path)
    parser.add_argument("--referencia", type=Path)
    parser.add_argument("--candidato", action="store_true")
    args = parser.parse_args()
    try:
        sys.exit(executar(**vars(args)))
    except OSError as erro:
        parser.exit(2, f"Falha ao criar ou gravar o lote: {erro}\n")

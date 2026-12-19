import json
import subprocess

import pandas as pd
import pytest
from sklearn.cluster import DBSCAN

from src.data import convert_rba
from src.data.janelas_rba import extrair
from src.model.multi_contas import acao, rotulos_dbscan
from src.operacao.auditar import auditar, sha256
from src.operacao.lote import desvios, executar
from src.operacao.validar import avaliar


def test_nucleos_e_fronteiras():
    dados = pd.DataFrame({"x": [100.0, 1.0, 1.0, 2.0, 2.0]})
    modelo = DBSCAN(eps=0.1, min_samples=2).fit(dados)
    assert rotulos_dbscan(modelo, dados).tolist() == [-1, 0, 0, 1, 1]
    assert [acao(v) for v in [39.99, 40, 70, 70.01]] == ["verde", "amarelo", "amarelo", "vermelho"]


def test_janelas(tmp_path):
    fonte = tmp_path / "rba.csv"
    fonte.write_text("index,Login Timestamp\n0,2021-01-01\n1,2021-01-02\n2,2021-01-03\n")
    extrair(fonte, tmp_path, 1)
    assert pd.read_csv(tmp_path / "treino.csv")["index"].tolist() == [1]
    assert pd.read_csv(tmp_path / "previsao.csv")["index"].tolist() == [2]
    with pytest.raises(ValueError):
        extrair(fonte, tmp_path, 2)
    fonte.write_text("index,Login Timestamp\n0,2021-01-01\n1,2021-01-01\n")
    with pytest.raises(ValueError):
        extrair(fonte, tmp_path, 1)


def test_amostra_deterministica(tmp_path, monkeypatch):
    monkeypatch.setattr(convert_rba, "LINHAS_RBA", 10)
    monkeypatch.setattr(convert_rba, "TOTAL", 4)
    fonte = tmp_path / "rba.csv"
    df = pd.DataFrame(
        {
            "index": range(10),
            "User ID": range(10),
            "Login Timestamp": pd.date_range("2020-05-01", periods=10),
            "Is Account Takeover": [False] * 9 + [True],
            "Login Successful": True,
            "Country": "NA",
            "Region": "-",
            "City": "-",
            "IP Address": "192.0.2.1",
            "Is Attack IP": False,
            "ASN": 1,
            "Round-Trip Time [ms]": 2,
            "User Agent String": "test",
            "Browser Name and Version": "A 1.0",
            "OS Name and Version": "B 1",
            "Device Type": "desktop",
        }
    )
    df.to_csv(fonte, index=False)
    amostra = convert_rba.converter(fonte)
    pd.testing.assert_frame_equal(amostra, convert_rba.converter(fonte))
    assert amostra.is_multi_account.tolist() == [0, 0, 0, 1]
    assert amostra.country.eq("NA").all()


@pytest.mark.parametrize(
    "visao,chave,alvo",
    [
        ("contas", "User ID", "compartilhamento_confirmado"),
        ("contextos", "full_context_id", "multi_contas_confirmado"),
    ],
)
def test_validacao(tmp_path, visao, chave, alvo):
    arquivo = tmp_path / "scores.csv"
    pd.DataFrame(
        {
            chave: ["a", "b", "c"],
            "risk_tier": ["high", "low", "high"],
            "sharing_risk_score": [90, 0, 88],
            "multi_account_risk_score": [90, 0, 88],
            "multi_account_suspect": [True, False, True],
            "kmeans_cluster": [1, 0, 1],
        }
    ).to_csv(arquivo, index=False)
    casos = pd.DataFrame(
        {
            chave: ["a", "b"],
            alvo: [1, 0],
            "revisor": "teste",
            "evidencia": "teste",
            "sha256_previsoes": sha256(arquivo),
        }
    )
    resultado = avaliar(arquivo, casos, visao)
    assert resultado["avaliados"] == 2 and resultado["elegiveis"] == 3
    assert resultado["alto" if visao == "contas" else "suspeito"]["recall"] == 1
    for invalido in [
        casos.iloc[:1],
        casos.drop(columns=alvo),
        casos.assign(sha256_previsoes="x"),
        pd.concat([casos, casos]),
        casos.assign(**{chave: ["b", "z"]}),
    ]:
        with pytest.raises(ValueError):
            avaliar(arquivo, invalido, visao)


def test_monitoramento():
    referencia = dict(
        eventos=100,
        sucessos_validos=80,
        contas=20,
        contextos=20,
        taxa_alto=0.1,
        taxa_suspeitos=0.02,
        rtt_ausente=0.7,
        rede_desconhecida=0.01,
        limiares={},
    )
    assert not desvios(referencia, referencia)
    assert desvios(referencia | {"contas": 1, "taxa_alto": 0.2}, referencia) == [
        "contas",
        "taxa_alto",
    ]


def test_alarme_e_preservacao(tmp_path, monkeypatch):
    def falhar(*args, **kwargs):
        raise subprocess.CalledProcessError(2, "teste")

    monkeypatch.setattr(subprocess, "run", falhar)
    pasta = tmp_path / "falha"
    assert executar("entrada", None, pasta, candidato=True) == 2
    assert json.loads((pasta / "ALERTA.json").read_text())["codigo"] == 2
    with pytest.raises(FileExistsError):
        executar("entrada", None, pasta, candidato=True)


def test_auditoria_saida_incompleta(tmp_path):
    (tmp_path / "report.json").write_text('{"input_events":1,"scored_accounts":1}')
    (tmp_path / "accounts.csv").write_text("User ID,total_logins,sharing_risk_score\na,2,40\n")
    (tmp_path / "contexts.csv").write_text(
        "full_context_id,total_logins,multi_account_risk_score\n"
    )
    entrada = tmp_path / "entrada.csv"
    entrada.write_text(
        "User ID,Login Timestamp,Login Successful,ASN,IP Address,Country,Region,"
        "City,Device Type,OS Name and Version,Browser Name and Version\n"
        "a,2021-01-01,True,1,192.0.2.1,BR,SP,SP,mobile,A,B\n"
    )
    with pytest.raises(ValueError, match="Cobertura"):
        auditar(entrada, tmp_path)


def test_logins_sem_confundir_proxy_com_confirmacao(tmp_path):
    arquivo = tmp_path / "logins.csv"
    pd.DataFrame(
        {
            "event_id": [1, 2, 3],
            "proxy": [1, 0, 0],
            "score_risco": [40, 70, 71],
            "kmeans_cluster": [0, 0, 1],
        }
    ).to_csv(arquivo, index=False)
    casos = pd.DataFrame(
        {
            "event_id": ["1", "2", "3"],
            "multi_contas_confirmado": [0, 0, 1],
            "revisor": "teste",
            "evidencia": "teste",
            "sha256_previsoes": sha256(arquivo),
        }
    )
    resultado = avaliar(arquivo, casos, "logins")
    assert resultado["vermelho"]["precisao"] == 1
    assert resultado["amarelo_ou_vermelho"]["fp"] == 2


def test_recusa_modelo_divergente_antes_da_carga(tmp_path, monkeypatch):
    modelo = tmp_path / "modelo"
    modelo.write_bytes(b"divergente")
    ref = tmp_path / "ref.json"
    ref.write_text('{"sha256_modelo":"outro"}')
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: pytest.fail("tentou carregar"))
    assert executar("janela", modelo, tmp_path / "rejeitado", ref) == 2

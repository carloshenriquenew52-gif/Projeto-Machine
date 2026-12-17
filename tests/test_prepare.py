import pandas as pd

from src.data.prepare import preparar


def test_preparar_gera_colunas_esperadas(tmp_path):
    df = preparar(caminho_saida=tmp_path / "out.csv")
    assert "n_contas_no_contexto" in df.columns
    assert "n_contextos_por_conta" in df.columns
    assert "hora" in df.columns
    assert "dia_semana" in df.columns
    assert "minuto_do_dia" in df.columns


def test_preparar_remove_identificadores(tmp_path):
    df = preparar(caminho_saida=tmp_path / "out.csv")
    for col in ["event_id", "ip_address", "user_agent", "city", "login_timestamp"]:
        assert col not in df.columns, f"{col} deveria ter sido removida"
    assert "account_id" in df.columns


def test_preparar_preserva_rotulos(tmp_path):
    df = preparar(caminho_saida=tmp_path / "out.csv")
    for col in ["login_successful", "is_shared_ip_legit", "is_multi_account"]:
        assert col in df.columns
        assert df[col].isin([0, 1]).all()


def test_preparar_preserva_ordinais(tmp_path):
    df = preparar(caminho_saida=tmp_path / "out.csv")
    assert "browser_major_ord" in df.columns
    assert "os_major_ord" in df.columns
    assert pd.api.types.is_numeric_dtype(df["browser_major_ord"])
    assert pd.api.types.is_numeric_dtype(df["os_major_ord"])

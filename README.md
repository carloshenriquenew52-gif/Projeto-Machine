# Detecção Não Supervisionada de Compartilhamento de Contas e Multi-Contas em SaaS

Modelo de **Aprendizado de Máquina Não Supervisionado** baseado na base pública
[**RBA Dataset (`das-group/rba-dataset`)**](https://github.com/das-group/rba-dataset)
para detectar **conexões duplicatas**, **compartilhamento de senhas (*Account Sharing*)**
e **uso de múltiplas contas (*Multi-Accounting*)** em plataformas SaaS — inspirado na
estratégia adotada pela **Netflix** (*Paid Sharing / Household Fingerprinting*).

## Estratégia ("Caminho da Netflix")

Bloquear acessos apenas por **endereço IP** gera altos índices de falsos positivos (redes
móveis 4G/5G com CGNAT, IPs dinâmicos, viagens, Wi-Fi corporativo) e falsos negativos
(múltiplas contas no mesmo IP residencial ou uso de VPN).

A solução modela o **contexto completo** de cada sessão, combinando:
- **Rede & Geolocalização:** IP, ASN (provedor), País, Região e Latência de Rede (**RTT**);
- **Device Fingerprint:** Tipo de dispositivo, Sistema Operacional, Navegador e User-Agent;
- **Comportamento:** número de contas no contexto, número de contextos por conta, hora do dia.

### Duas Dimensões Modeladas
1. **Account Sharing (1 Conta → Múltiplos Contextos):** uma mesma conta sendo utilizada em
   múltiplos dispositivos/redes distintos.
2. **Multi-Accounting (1 Contexto → Múltiplas Contas):** um mesmo contexto completo
   (`device_fingerprint + rede`) autenticando em múltiplas contas (abuso de *free-tier* ou
   contorno de limite de assentos).

### Modelos Não Supervisionados Utilizados
- **K-Means** (segmentação comportamental com seleção de *k* via Elbow e Silhouette Score)
- **Isolation Forest** (detecção de anomalias de alto risco)
- **DBSCAN** (agrupamento baseado em densidade para detecção natural de outliers)
- **PCA** (redução de dimensionalidade para visualização e interpretabilidade)
- **Consenso / Risk Score (0–100)** mapeado em **3 ações de produto estilo Netflix**:
  - **Verde (Normal):** Acesso contínuo.
  - **Amarelo (Suspeito / Viagem):** *Step-up MFA* / código temporário de viagem.
  - **Vermelho (Compartilhamento / Multi-Conta):** Restrição de sessão concorrente /
    oferta de *Assento Extra* (*Extra Member*).

## Pipeline (CRISP-DM)

| Etapa | Notebook | Saída |
|---|---|---|
| Preparação | `notebooks/02_prep.ipynb` | `data/processed/dados_preparados.csv` |
| Modelagem | `notebooks/03-modelagem-multi-contas.ipynb` | `models/multi_contas.joblib` + métricas |
| Avaliação | `notebooks/04-avaliacao-multi-contas.ipynb` | `models/metricas_avaliacao_multi_contas.json` |
| Implantação | `notebooks/05-implantacao-multi-contas.ipynb` | `reports/fila_multi_contas.csv` |

## Estrutura do Repositório

```text
.
├── CLAUDE.md                          # guia do projeto (pipeline, dados, regras)
├── docs/                              # páginas MkDocs por etapa do CRISP-DM
├── notebooks/                         # 02_prep + 03/04/05 multi-contas
├── references/dicionario_dados.md     # dicionário da base
├── src/
│   ├── data/convert_rba.py            # RBA Dataset -> base do projeto
│   ├── data/prepare.py                # features e limpeza
│   └── model/multi_contas.py          # modelos, score de risco e ações
├── tests/                             # pytest
├── pyproject.toml                     # dependências (uv)
└── tasks.py                           # tarefas invoke (lab, lint, test, docs...)
```

Os dados não são versionados (`data/` está no `.gitignore`): a camada bruta é reproduzida
a partir do CSV oficial do RBA Dataset (v1.0.0, ~9 GB) com:

```bash
RBA_CSV=/caminho/para/rba-dataset.csv uv run python -m src.data.convert_rba --force
```

## Como Executar

```bash
uv sync                                   # instala as dependências
cd notebooks
PYTHONPATH=.. uv run jupyter nbconvert --to notebook --execute --inplace \
    02_prep.ipynb 03-modelagem-multi-contas.ipynb \
    04-avaliacao-multi-contas.ipynb 05-implantacao-multi-contas.ipynb
```

ou interativamente com `uv run invoke lab` (JupyterLab). Testes: `uv run invoke test`.

## Referência do Dataset

Stephan Wiefling, Paul René Jørgensen, Sigurd Thunem, and Luigi Lo Iacono (2022).
*Pump Up Password Security! Evaluating and Enhancing Risk-Based Authentication on a
Real-World Large-Scale Online Service*. ACM Transactions on Privacy and Security.
DOI: `10.1145/3546069`.
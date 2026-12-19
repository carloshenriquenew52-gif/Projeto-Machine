# CLAUDE.md

Projeto de ciência de dados (CRISP-DM) sobre **detecção não supervisionada de
compartilhamento de contas e multi-contas** a partir de dados de rede, no caminho da
Netflix (*Paid Sharing / Household Fingerprinting*). A base é o **RBA Dataset**
(`das-group/rba-dataset`, v1.0.0, ~31,3 milhões de tentativas com atributos sintetizados para pesquisa).

## O que o projeto faz

Cada linha da base é um **login** (conta, IP, geolocalização, ASN, navegador, SO,
dispositivo, latência, sucesso). O modelo aprende, sem rótulos, dois padrões:

1. **Account Sharing**: uma conta usada em vários contextos (dispositivo + rede);
2. **Multi-contas**: um mesmo contexto autenticando várias contas.

A CLI `account_sharing` é a frente principal. Os notebooks `multi_contas` produzem um score experimental por login. As faixas verde (< 40), amarela (40 a 70) e vermelha (> 70) não autorizam ação sobre clientes.

## Pipeline (notebooks numerados pela ordem do CRISP-DM)

| Notebook | Fase | Saída |
|---|---|---|
| `notebooks/00-dicionario-dados.ipynb` | entendimento dos dados | `docs/tabelas/eda/dicionario.csv` |
| `notebooks/01-analise-exploratoria.ipynb` | análise exploratória | figuras e tabelas em `docs/imagens/eda/` e `docs/tabelas/eda/` |
| `notebooks/02-ajustes-dados.ipynb` | ajustes | `docs/tabelas/eda/qualidade.csv` |
| `notebooks/02_prep.ipynb` | preparação | `data/processed/dados_preparados.csv` |
| `notebooks/03-modelagem-multi-contas.ipynb` | modelagem | `models/multi_contas.joblib`, `models/metricas_modelagem_multi_contas.json` |
| `notebooks/04-avaliacao-multi-contas.ipynb` | avaliação | `models/metricas_avaliacao_multi_contas.json` |
| `notebooks/05-implantacao-multi-contas.ipynb` | implantação | `reports/fila_multi_contas.csv` |

Todos os notebooks usam o RBA ou simulações no mesmo esquema. Execute `uv run invoke notebooks` na raiz. O módulo legado de download do AIT-ADS não integra esta sequência.

Figuras: `reports/figures/modelagem_multi_contas/` e `reports/figures/avaliacao_multi_contas/`.

## Dados

O RBA Dataset oficial (~9 GB) não é versionado (`data/` está no `.gitignore`). A camada
bruta do projeto é gerada por `src/data/convert_rba.py`, que amostra o CSV oficial
(todas as linhas com *account takeover* + linhas espaçadas uniformemente) e o converte
para o esquema de `data/raw/mmorpg_tibia_rba_multiaccount.csv` (24.627 linhas):

```bash
RBA_CSV=/caminho/rba-dataset.csv uv run python -m src.data.convert_rba --force
```

Mapeamento das colunas e rótulos está na docstring do módulo. Os rótulos
(`is_multi_account` ← `Is Account Takeover`, `is_shared_ip_legit` derivada,
`login_successful`) **não entram nos modelos**: só na avaliação.

## Onde cada arquivo deve ficar

| Pasta | O que vai nela |
|---|---|
| `data/raw/` | base bruta do projeto (gerada por `src/data/convert_rba.py`), imutável |
| `data/processed/` | saídas de preparação (`dados_preparados.csv`) |
| `models/` | modelos serializados e métricas em JSON |
| `notebooks/` | notebooks numerados pela ordem do CRISP-DM |
| `references/` | dicionário de dados e material de apoio |
| `reports/` | análises geradas (figuras em `reports/figures/`, filas em CSV) |
| `src/data/` | download do AIT-ADS, conversão do RBA e preparação (`download.py`, `convert_rba.py`, `prepare.py`) |
| `src/model/` | modelagem (`account_sharing/` e `multi_contas.py`) |
| `src/operacao/` | auditoria, monitoramento e avaliação |
| `tests/` | testes do pytest, espelhando `src/` |
| `docs/` | páginas do MkDocs, uma por etapa do CRISP-DM |

## Regras práticas

- **Lógica reutilizável vai para `src/`**; notebooks importam de `src` e narram.
- Os notebooks executados e as evidências auditadas são versionados. Mantenha logs privados fora do Git.
- **Testes** novos para funções de `src/` vão em `tests/test_<modulo>.py`.
- Python 3.12, gerenciado com `uv`; código formatado pelo ruff (linha de 100 colunas):
  `uv run invoke lint` / `uv run invoke fmt`.
- Notebooks executam a partir de `notebooks/` com `PYTHONPATH=..`:
  `cd notebooks && PYTHONPATH=.. uv run jupyter nbconvert --to notebook --execute --inplace <nb>.ipynb`.

## Cuidados metodológicos

- `rtt_ms` tem ~96% de ausentes no RBA: é imputado pela mediana e tem peso pequeno.
- O indicador de tomada de conta é raro (~0,6% da amostra enriquecida): usar AUC/AP e taxa por faixa de score,
  não acurácia.
- A CLI usa janelas temporais separadas. Nos notebooks, a avaliação indireta usa a própria amostra de ajuste.
- Os one-hot de `country`/`region` têm centenas de colunas no treino; logins novos com
  categorias desconhecidas entram como zero (`transformar_matriz`).

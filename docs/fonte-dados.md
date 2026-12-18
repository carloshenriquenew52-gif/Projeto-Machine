# Fonte de dados

Esta página descreve **de onde vêm os dados** do projeto: a origem, como ela está
organizada, qual é o grão de cada registro e como a carga é reproduzida.

!!! tip "Como preencher esta página"
    Substitua os textos em destaque pelos do seu projeto. Preencha antes de começar a
    análise — quem chega depois no repositório lê esta página primeiro.

    Regras práticas:

    - descreva a origem de forma que **outra pessoa consiga acessá-la** (sistema, caminho,
      credencial necessária), sem expor segredos ou caminhos com dados pessoais;
    - registre o **grão** em uma frase: "cada linha é um(a) …";
    - anote **volumetria e período**, que são o que dimensiona todo o resto do projeto;
    - liste as **métricas aditivas** separadamente das dimensões — são elas que podem ser
      somadas com segurança;
    - deixe a seção de reprodução com os comandos reais, testados.

## Origem

Dataset público **RBA Dataset** (autores: Stephan Wiefling et al., 2022; repositório `das-group/rba-dataset`), composto por eventos de autenticação/login publicados em formato tabular (CSV). O projeto usa esse dataset em duas frentes:

- **CLI `account_sharing`** (`src/model/account_sharing/`): lê o CSV/ZIP RBA bruto (esquema original) informado por `--input`.
- **Frente notebook/multi-contas** (`src/data/convert_rba.py` + notebooks): converte o RBA oficial para um esquema de projeto e gera uma amostra versionada em `data/raw/mmorpg_tibia_rba_multiaccount.csv`.

```text
data/external/<arquivo-rba>.csv   # entrada bruta (RBA original) para a CLI account_sharing
data/raw/mmorpg_tibia_rba_multiaccount.csv   # amostra convertida (esquema do projeto), versionada
```

Para a CLI, o arquivo é informado via `--input` (não há variável de ambiente para o caminho no código). Para a frente notebook, a amostra versionada já está no repositório; a origem oficial pode ser convertida com `RBA_CSV=/caminho/rba-dataset.csv uv run python -m src.data.convert_rba --force`.

!!! warning "Dados sensíveis"
    Não versione caminhos que contenham nome de usuário, token ou host interno
    identificável. Prefira um placeholder aqui e o valor real em um `.env` fora do git.

### Extração vigente

- **Amostra versionada (frente notebook/multi-contas):** `data/raw/mmorpg_tibia_rba_multiaccount.csv` (24.627 linhas, 19 colunas), gerada por `src/data/convert_rba.py` a partir do RBA Dataset oficial (v1.0.0). A amostragem é determinística: mantém todas as linhas com `Is Account Takeover` (sinal raro) e completa com linhas espaçadas uniformemente até 24.627 (`TOTAL=24627`).
- **Entrada bruta (CLI account_sharing):** CSV/ZIP no esquema original RBA, informado por `--input` (opcional `--rows`). Não há extração bruta versionada no repo.
- **Derivações na conversão:** `event_id` sequencial por `login_timestamp`; `Browser/OS Name and Version` separados em nome/versão/major; `is_multi_account` = `Is Account Takeover`; `is_shared_ip_legit` = IP com >=3 contas na amostra e sem `Is Attack IP`; `login_successful` convertido para 0/1.

| Coluna (RBA bruto / CLI) | Conteúdo |
|:---|:---|
| `User ID` | Identificador da conta/usuário (obrigatória). |
| `Login Timestamp` | Data/hora do evento de login (obrigatória). |
| `Login Successful` | Indica se o login foi bem-sucedido (obrigatória; só sucessos entram na análise). |
| `IP Address` | Endereço IP do acesso (obrigatória). |
| `ASN` | Autonomous System Number da rede (obrigatória). |
| `Country` / `Region` / `City` | Geolocalização do acesso (obrigatórias). |
| `Device Type` | Tipo de dispositivo (obrigatória). |
| `OS Name and Version` | Sistema operacional e versão (obrigatória). |
| `Browser Name and Version` | Navegador e versão (obrigatória). |
| `Round-Trip Time [ms]` | Latência de rede (opcional). |
| `Is Attack IP` / `Is Account Takeover` | Rótulos do dataset (opcionais; ignorados pela CLI `account_sharing`, usados no conversor/notebooks). |

| Coluna (amostra convertida / notebooks) | Conteúdo |
|:---|:---|
| `event_id` | Identificador sequencial do evento (após ordenação por timestamp). |
| `login_timestamp` / `account_id` | Timestamp e conta (`User ID`). |
| `ip_address`, `country`, `region`, `city`, `asn` | Rede e geolocalização. |
| `browser_name/version/major_ord`, `os_name/major_ord`, `device_type`, `user_agent` | Dispositivo/navegador/SO. |
| `rtt_ms`, `login_successful` | Latência e sucesso (0/1). |
| `is_shared_ip_legit` | IP compartilhado legítimo (>=3 contas na amostra, sem `Is Attack IP`). |
| `is_multi_account` | Proxy de multi-conta (derivado de `Is Account Takeover`). |

## Organização da origem

A origem é um arquivo tabular plano (sem particionamento por diretórios no repositório). Cada registro representa um evento de login com atributos de identidade, tempo, rede, geolocalização, dispositivo/navegador e métricas de conexão.

```text
data/external/
└── <arquivo-rba>.csv|.zip      # RBA bruto (não versionado, para CLI)

data/raw/
└── mmorpg_tibia_rba_multiaccount.csv   # amostra convertida (versionada)
```

| Característica | Valor |
|:---|---:|
| Partições | N/A (arquivo plano) |
| Arquivos | 1 amostra convertida versionada + 1 RBA bruto local (quando usado) |
| Registros (amostra versionada) | 24.627 |
| Colunas (amostra versionada) | 19 |
| Registros/Volume (RBA bruto) | Depende da extração local (não versionado; RBA v1.0.0 tem ~31,3M linhas) |
| Período (amostra versionada) | Amostra do RBA (fev/2020, conforme pipeline do projeto) |

## Grão e conteúdo

Cada linha é um **evento de login** (identificado pela combinação de `User ID` e `Login Timestamp` no contexto do log).

A tabela é **achatada** (evento de login) e embute múltiplas dimensões em um mesmo registro: identidade (`User ID`), tempo (`Login Timestamp`), rede (IP, ASN; subnet derivada), geolocalização (país, região, cidade), dispositivo (tipo, SO, navegador; fingerprint derivada) e desempenho de rede (`Round-Trip Time [ms]`, quando disponível).

As métricas/contagens utilizadas (derivadas no pipeline) são:

| Métrica | Descrição |
|:---|:---|
| Contagem de logins (`total_logins`) | Número de eventos de login bem-sucedidos por conta/contexto (contagem de eventos). |
| `Round-Trip Time [ms]` | Latência de rede do evento, quando disponível (usada de forma agregada, ex.: desvio). |

## Fluxo de dados no projeto

```mermaid
flowchart LR
    A["RBA CSV/ZIP<br/>data/external (local)"] --> B["prepare_events/build_features<br/>validação e features em memória"]
    B --> C["AccountSharingDetector<br/>train / predict"]
    C --> D["Artefatos de saída<br/>accounts.csv, contexts.csv, report.json"]
    C --> E["Modelo treinado<br/>detector.joblib"]
```

- **CLI `account_sharing`**: leitura por `src/model/account_sharing/__main__.py` (`pandas.read_csv`, `User ID` como string). Processamento em memória; reexecução com mesmo input/parâmetros é determinística no treino (`random_state` fixo) e sobrescreve artefatos de saída.
- **Frente multi-contas**: conversão por `src/data/convert_rba.py` (determinística; `--force` para refazer) gerando `data/raw/mmorpg_tibia_rba_multiaccount.csv`; preparação por `src/data/prepare.py`/`notebooks/02_prep.ipynb` gerando `data/processed/dados_preparados.csv`. Modelagem/avaliação/implantação em notebooks 03–05.

## Fontes complementares

Dados que não vêm da origem principal, mas entram na análise.

| Arquivo | Conteúdo |
|:---|:---|
| — | Nenhuma fonte complementar no estado atual (somente o dataset RBA). |

## Reprodução

```bash
# frente multi-contas: converter RBA oficial -> amostra do projeto
RBA_CSV=/caminho/rba-dataset.csv uv run python -m src.data.convert_rba --force

# frente multi-contas: preparação + notebooks
uv run jupyter nbconvert --execute notebooks/02_prep.ipynb --to notebook --inplace
uv run jupyter nbconvert --execute notebooks/03-modelagem-multi-contas.ipynb --to notebook --inplace

# CLI account_sharing (esquema RBA bruto)
uv run python -m src.model.account_sharing train \
  --input data/external/rba-dataset.csv --rows 200000 \
  --model models/account_sharing/detector.joblib --output-dir models/account_sharing/train
```

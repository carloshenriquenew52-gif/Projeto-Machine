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

Dataset público **RBA Dataset** (autores: Stephan Wiefling et al., 2022; repositório `das-group/rba-dataset`), composto por eventos de autenticação/login publicados em formato tabular (CSV; também utilizável em ZIP contendo um único CSV). No projeto, o arquivo é obtido separadamente e armazenado localmente para processamento pela CLI.

```text
data/external/<arquivo-rba>.csv   # ou .zip contendo um único CSV
```

O arquivo é informado à CLI via `--input` (não há variável de ambiente para o caminho no código). O dataset não é versionado no repositório.

!!! warning "Dados sensíveis"
    Não versione caminhos que contenham nome de usuário, token ou host interno
    identificável. Prefira um placeholder aqui e o valor real em um `.env` fora do git.

### Extração vigente

Não há extração versionada no repositório. O input é um arquivo local do RBA Dataset (CSV ou ZIP com um único CSV), obtido separadamente e informado à CLI via `--input` (`python -m src.model.account_sharing ...`), com amostragem opcional pelos primeiros N eventos (`--rows`). O contrato esperado é o esquema RBA descrito neste documento; não há controle de versão de extração registrado no repo.

| Coluna | Conteúdo |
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
| `Is Attack IP` / `Is Account Takeover` | Rótulos do dataset (opcionais, ignorados pelo modelo). |

## Organização da origem

A origem é um arquivo tabular plano (sem particionamento por diretórios no repositório). Cada registro representa um evento de login com atributos de identidade, tempo, rede, geolocalização, dispositivo/navegador e métricas de conexão.

```text
data/external/
└── <arquivo-rba>.csv   # ou .zip com 1 CSV (não versionado)
```

| Característica | Valor |
|:---|---:|
| Partições | N/A (arquivo plano) |
| Arquivos | 1 por execução (CSV ou ZIP) |
| Registros | Depende da extração local (não versionado) |
| Colunas | 11 obrigatórias + 1 opcional (`Round-Trip Time [ms]`) |
| Volume na origem | Depende da extração local (não versionado) |
| Período | Depende da extração local (não versionado) |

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

A leitura é feita pela CLI `src/model/account_sharing/__main__.py` (`pandas.read_csv`, com `User ID` como string). Não há módulo separado de ingestão para `data/raw` nem manifesto de carga. O processamento ocorre em memória por execução; a reexecução com o mesmo input e parâmetros produz resultado determinístico no treino (`random_state` fixo) e sobrescreve os artefatos gerados no diretório de saída.

## Fontes complementares

Dados que não vêm da origem principal, mas entram na análise.

| Arquivo | Conteúdo |
|:---|:---|
| — | Nenhuma fonte complementar no estado atual (somente o dataset RBA). |

## Reprodução

```bash
# treino (janela histórica) + geração de artefatos
uv run python -m src.model.account_sharing train \
  --input data/external/rba-dataset.csv \
  --model models/account_sharing/detector.joblib \
  --output-dir models/account_sharing/train

# escoragem de nova janela (sem retreino)
uv run python -m src.model.account_sharing predict \
  --input data/external/novos-logins.csv \
  --model models/account_sharing/detector.joblib \
  --output-dir models/account_sharing/predict
```

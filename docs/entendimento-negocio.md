# Entendimento de negócio

## Marcos negociais

Os marcos de execução do projeto são acompanhados em [Status do projeto](status.md). Esta página registra o contexto de negócio e os requisitos.

## Avaliar a situação

Resumo da situação (baseado no que está definido no repositório):

- **Problema**: compartilhamento indevido de contas e uso de múltiplas contas por contexto em SaaS, com risco de abuso de plano/assentos e falsos positivos se a regra for apenas por IP.
- **Contexto**: dataset público RBA (`das-group/rba-dataset`) usado como base de estudo; não há operação produtiva conectada.
- **Estado atual**: duas frentes implementadas (CLI `account_sharing` e notebooks/módulo `multi_contas`) com documentação e testes; validação com ground truth real permanece em aberto.

### Recursos

#### Equipe técnica

| Nome | Cargo / Função | E-mail |
| :--- | :--- | :--- |
| Ian de Siqueira Vasconcelos | Analista de Negócios | iansiqueiravasconcelos@gmail.com |
| Aureliano Claudio de Queiroz Sousa | Documentação | aurelianoclaudio29@gmail.com |
| Pedro Gabriel Carvalho Fernandes | Cientista de Dados | pmas98@hotmail.com |
| Carlos Henrique Alves Freitas | Cientista de Dados | carloshenriquenew52@gmail.com |

#### Especialistas de negócio

Não há especialistas de negócio/solicitantes formais registrados no repositório. **Em aberto** (definir responsável de produto/segurança para validar política de ação e falsos positivos).

#### Equipe de infraestrutura

Não há equipe de infraestrutura dedicada registrada. O projeto é executado localmente (Python/uv/Jupyter), sem ambiente produtivo definido.

#### Recursos financeiros

Não definido no repositório (em aberto).

### Requisitos do projeto

#### Necessidades de negócio
- Detectar indícios de **compartilhamento de conta** (mesma conta usada em múltiplos contextos/dispositivos/redes) e **multi-contas** (mesmo contexto usado por múltiplas contas), reduzindo abuso de acesso/limites de plano.
- Evitar bloqueio baseado apenas em IP, minimizando falsos positivos em cenários legítimos (CGNAT, IP dinâmico, viagem, Wi-Fi corporativo, VPN).
- Priorizar casos para revisão por meio de score de risco e ação recomendada, com razões explicáveis por conta/contexto.

#### Requisitos funcionais
- **Frente `account_sharing` (CLI)**: treinar detector não supervisionado a partir de janela histórica RBA e salvar artefato `.joblib`; pontuar nova janela sem retreino (`predict`).
- Aceitar entrada CSV (ou ZIP com um único CSV) no esquema RBA, com opção de limitar eventos (`--rows`).
- Gerar saídas por execução: `accounts.csv` (score/tier/ação/razões por conta), `contexts.csv` (suspeita de multi-conta por contexto) e `report.json` (métricas/contagens/limiares).
- **Frente `multi_contas` (notebooks/módulo)**: converter RBA oficial para amostra do projeto (`convert_rba.py`), preparar dados (`02_prep`), modelar/pontuar (K-Means/Isolation Forest/DBSCAN, score 0–100, ações verde/amarelo/vermelho) e avaliar/simular implantação (notebooks 03–05).
- Permitir uso programático via API Python (`fit`, `predict`, `fit_predict`, `save`, `load`) no pacote `account_sharing`.

#### Requisitos técnicos

| Ferramenta | Descrição |
|:---|:---|
| :simple-github: GitHub | Controle de versão do repositório. |
| :simple-uv: uv | Gerenciamento de dependências/ambiente Python. |
| :simple-python: Python | ETL, preparação, modelagem e avaliação. |
| :simple-jupyter: Jupyter Notebook | Execução dos notebooks de preparação/modelagem/avaliação/implantação. |
| :material-bookshelf: Bibliotecas | pandas, numpy, scikit-learn, joblib, matplotlib/seaborn (notebooks), pytest. |

#### Requisitos de dados
- **Esquema RBA bruto (CLI `account_sharing`)** — colunas obrigatórias: `User ID`, `Login Timestamp`, `Login Successful`, `IP Address`, `ASN`, `Country`, `Region`, `City`, `Device Type`, `OS Name and Version`, `Browser Name and Version`; opcional: `Round-Trip Time [ms]`. Campos `Is Attack IP` e `Is Account Takeover`, quando presentes, são ignorados pela CLI.
- **Esquema amostra convertida (frente `multi_contas`)**: `data/raw/mmorpg_tibia_rba_multiaccount.csv` (19 colunas, incluindo `is_multi_account` como proxy e `is_shared_ip_legit`).
- Regras: usar logins bem-sucedidos; descartar datas/IDs inválidos; normalizar IP (`/24` IPv4, `/64` IPv6); exigir histórico mínimo por entidade na CLI (>=2 logins; treino >=2 contas e >=2 contextos elegíveis).

### Riscos

- **Qualidade/representatividade dos dados**: amostra convertida inclui todos os `Is Account Takeover` (proxy) e não representa a distribuição natural completa; sem ground truth de compartilhamento/multi-conta real.
- **Falsos positivos/negativos**: cenários legítimos (CGNAT, viagem, VPN, IP dinâmico) podem gerar alerta; abuso pode não aparecer no contexto observado.
- **Duas frentes com esquemas diferentes**: risco de confusão entre CLI (RBA bruto, conta/contexto) e notebooks (amostra convertida, login/score 0–100).
- **Ausência de validação operacional**: limiares e ações não homologados por produto/segurança.
- **Segurança/privacidade**: dados de autenticação são sensíveis; uso deve respeitar políticas e legislação aplicável.

### Análise custo-benefício

Não definido no repositório (em aberto). Falta estimativa de custo operacional (revisão/MFA/bloqueio) e benefício esperado (redução de abuso/falsos positivos) com dados reais.

## Mineração de dados

- **Fonte**: RBA Dataset (`das-group/rba-dataset`), obtido separadamente; o RBA bruto não é versionado (`data/external/`).
- **Amostra versionada**: `data/raw/mmorpg_tibia_rba_multiaccount.csv` (24.627 linhas), gerada deterministicamente por `src/data/convert_rba.py`.
- **Preparação**: `src/data/prepare.py` / `notebooks/02_prep.ipynb` (frente `multi_contas`) e `src/model/account_sharing/features.py` (CLI) aplicam limpeza, normalização e derivação de atributos.
- **Saídas**: artefatos locais (`accounts.csv`, `contexts.csv`, `report.json`, `.joblib`, métricas/notebooks executados) conforme a frente executada; não há Data Warehouse corporativo nem pipeline produtivo neste repositório.

Questões de privacidade/segurança e conformidade legal devem ser avaliadas antes de uso com dados reais de produção (em aberto).

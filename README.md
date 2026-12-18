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

## Estrutura e execução do modelo

```text
src/model/account_sharing/   # Engenharia de atributos, modelos e CLI
tests/test_account_sharing.py
models/                     # Artefatos e resultados gerados (não versionados)
data/external/              # Logs RBA de entrada (não versionados)
pyproject.toml              # Dependências gerenciadas com uv
uv.lock                     # Versões reproduzíveis
```

### Modelo Python e linha de comando

O pacote `src.model.account_sharing` implementa as duas visões de análise descritas acima sem depender do
Jupyter. Execute os comandos na raiz do repositório, com Python 3.12:

```bash
uv sync

# Treinar com uma janela histórica e salvar modelos, escalas e limiares.
uv run python -m src.model.account_sharing train \
  --input data/external/rba-dataset.csv --rows 200000 \
  --model models/account_sharing/detector.joblib --output-dir models/account_sharing/train

# Avaliar outra janela completa usando o modelo salvo, sem retreinamento.
uv run python -m src.model.account_sharing predict \
  --input data/external/novos-logins.csv \
  --model models/account_sharing/detector.joblib --output-dir models/account_sharing/predict
```

Também é possível ler um ZIP contendo um único CSV. A CLI usa arquivos locais;
obtenha o RBA Dataset separadamente e armazene-o em `data/external/`. `--rows` limita os
eventos lidos antes dos filtros, portanto pode reduzir o histórico de cada entidade.

Cada execução gera `accounts.csv`, `contexts.csv` e `report.json`. Os CSVs incluem
atributos, scores de 0 a 100, projeções PCA e recomendações. As contas recebem
`risk_tier` (`low`, `medium`, `high`), `recommended_action` e `reasons`;
contextos recebem `multi_account_suspect` e uma recomendação de revisão.
O relatório registra contagens, Silhouette (quando calculável), quantidade de
clusters e limiares aprendidos no treinamento.

```python
from pathlib import Path

import pandas as pd
from src.model.account_sharing import AccountSharingDetector

historico = pd.read_csv("data/external/rba-dataset.csv", nrows=200_000, dtype={"User ID": "string"})
detector = AccountSharingDetector(random_state=42)
resultado = detector.fit_predict(historico)
print(resultado.accounts[["sharing_risk_score", "risk_tier", "reasons"]].head())
artefato = Path("models/account_sharing/detector.joblib")
artefato.parent.mkdir(parents=True, exist_ok=True)
detector.save(artefato)

novos_logs = pd.read_csv("data/external/novos-logins.csv", dtype={"User ID": "string"})
resultado_novo = AccountSharingDetector.load(artefato).predict(novos_logs)
```

**Contrato dos dados:** são obrigatórias as colunas `User ID`, `Login Timestamp`,
`Login Successful`, `IP Address`, `ASN`, `Country`, `Region`, `City`, `Device Type`,
`OS Name and Version` e `Browser Name and Version`.
`Round-Trip Time [ms]` é opcional; sua dispersão é zero quando não há medições
suficientes. `Is Attack IP` e `Is Account Takeover` são ignoradas pelo pacote.
Somente logins bem-sucedidos entram na análise. Datas inválidas e IDs ausentes
são descartados; datas sem fuso são interpretadas em UTC. IPv4 usa sub-rede `/24`
e IPv6 usa `/64`. Cada entidade precisa de pelo menos dois logins bem-sucedidos;
o treinamento exige pelo menos duas contas e dois contextos elegíveis. A avaliação
aceita tabelas vazias ou entidades sem histórico suficiente e retorna tabelas vazias
para as respectivas visões.

**Detalhes do modelo:** RobustScaler, Isolation Forest, K-Means e escalas dos
scores são ajustados no treino. K-Means usa até três clusters (reduzidos quando
faltam perfis distintos), ordenados pelos sinais comportamentais; PCA adapta a
dimensionalidade a bases pequenas. Os limiares de conta são os percentis 85 e 95
do treino e exigem diversidade de contextos, com diversidade de dispositivo ou
ASN adicional para alto risco. Multi-accounting exige pelo menos dois usuários
no contexto e score >=55. Para novos dados, o sinal DBSCAN considera a distância
aos pontos centrais do treino (`eps=0.85`, `min_samples=20`), sem reagrupar o lote.
Se não houver pontos centrais, todos os perfis recebem esse sinal de outlier.

**Limites de interpretação:** o score é um indicador relativo de anomalia,
sem calibração como probabilidade de abuso. As assinaturas usam tipo de dispositivo,
SO e navegador; não identificam uma pessoa ou um dispositivo físico de forma única.
Trocas rápidas são proxies de comportamento, pois o dataset não informa fim de
sessão. Redes corporativas, NAT e viagens ainda podem gerar alertas. As recomendações
são saídas para revisão; o código não executa bloqueios. A validação automatizada
usa dados sintéticos e não demonstra precisão na identificação de compartilhamento
real. Cada chamada usa somente a janela fornecida, sem acumular histórico entre
chamadas; mantenha janelas comparáveis às do treino. Carregue apenas artefatos
`joblib` confiáveis e com as mesmas versões das dependências usadas ao salvar.

### Testes

```bash
uv run python -m pytest -q
```

ou interativamente com `uv run invoke lab` (JupyterLab). Testes: `uv run invoke test`.

## Referência do Dataset

Stephan Wiefling, Paul René Jørgensen, Sigurd Thunem, and Luigi Lo Iacono (2022).
*Pump Up Password Security! Evaluating and Enhancing Risk-Based Authentication on a
Real-World Large-Scale Online Service*. ACM Transactions on Privacy and Security.
DOI: `10.1145/3546069`.
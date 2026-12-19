# Multi-Account Detector

O detector prioriza revisão de compartilhamento de conta e multi-contas em SaaS. A **CLI `account_sharing` é a entrega principal**. Ela analisa contas e contextos em janelas separadas de treino e previsão. Os notebooks `multi_contas` complementam o estudo com um score relativo por login.

[Relatório final](docs/relatorio-final.md) · [Relatório em PDF](docs/relatorio-final.pdf) · [Apresentação](docs/apresentacoes/multi-account-detector.pdf) · [Critérios](docs/criterios-sucesso.md) · [Operação](docs/implementacao.md)

O [RBA Dataset](https://github.com/das-group/rba-dataset) é sintetizado e histórico. O campo `Is Account Takeover` indica tomada de conta. Não há validação contra casos de compartilhamento ou multi-contas do produto. Nenhum bloqueio, MFA ou cobrança é executado.

## Desenvolvedores

* Pedro Gabriel Carvalho Fernandes - Modelagem e avaliação
* Carlos Henrique Alves Freitas - Análise de Dados
* AURELIANO CLAUDIO DE QUEIROZ SOUSA - Documentaçao
* Ian de Siqueira Vasconcelos - Contexto do Projeto

## Execução a partir da amostra versionada

```bash
uv sync --locked
uv run invoke notebooks
uv run python -m src.operacao.sensibilidade
uv run python -m pytest -q
uv run mkdocs build --strict
```

Os notebooks 00, 01 e 02 de ajustes geram o dicionário, as figuras e os controles de qualidade. A sequência 02_prep, 03, 04 e 05 produz os dados preparados, o modelo experimental, as métricas e a fila simulada. As versões de referência estão em `models/rba-v1/`, `reports/rba-v1/` e `data/processed/dados_preparados.csv.gz`. Confira a [procedência e a licença](docs/fonte-dados.md).

## Execução principal com o RBA completo

Coloque o arquivo descompactado em `data/external/rba-dataset.csv`. A extração usa as últimas 200 mil linhas ordenadas. Para refazer a amostra de 24.627 linhas, use `uv run python -m src.data.convert_rba --force`.

```bash
uv run python -m src.data.janelas_rba data/external/rba-dataset.csv
uv run python -m src.model.account_sharing train --input data/external/treino.csv --model models/account_sharing/detector.joblib --output-dir reports/treino
uv run python -m src.model.account_sharing predict --input data/external/previsao.csv --model models/account_sharing/detector.joblib --output-dir reports/previsao
uv run python -m src.operacao.auditar data/external/previsao.csv reports/previsao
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

historico = pd.read_csv("data/external/treino.csv", dtype={"User ID": "string"})
detector = AccountSharingDetector(random_state=42)
resultado = detector.fit_predict(historico)
print(resultado.accounts[["sharing_risk_score", "risk_tier", "reasons"]].head())
artefato = Path("models/account_sharing/detector.joblib")
artefato.parent.mkdir(parents=True, exist_ok=True)
detector.save(artefato)

novos_logs = pd.read_csv("data/external/previsao.csv", dtype={"User ID": "string"})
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
ASN adicional para alto risco. A regra de multi-contas exige pelo menos dois usuários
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

## Referência do Dataset

Stephan Wiefling, Paul René Jørgensen, Sigurd Thunem, and Luigi Lo Iacono (2022).
*Pump Up Password Security! Evaluating and Enhancing Risk-Based Authentication on a
Real-World Large-Scale Online Service*. ACM Transactions on Privacy and Security.
DOI: `10.1145/3546069`.

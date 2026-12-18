# Modelagem dos dados

Esta página descreve **o desenho do experimento de modelagem**: qual problema o modelo
resolve, sobre que unidade de análise ele opera, quais variáveis entram, qual técnica foi
escolhida e como o resultado é avaliado.

!!! tip "Como preencher esta página"
    Nem todo objetivo exige modelo — objetivos descritivos são resolvidos na
    [análise exploratória](analise-exploratoria.md). Declare logo no início **quais**
    objetivos exigem modelagem e por quê.

    Regras práticas:

    - a **unidade de análise** vem da pergunta de negócio, não do formato da tabela; se a
      pergunta é sobre o cliente, um registro por transação faria os clientes recorrentes
      dominarem o resultado;
    - amarre cada variável ao **critério de aceite** que a pediu, e marque as que você
      acrescentou por conta própria;
    - justifique a **técnica** pelo tipo de dado (categórico, contínuo, misto, textual,
      temporal) — não pela familiaridade com a biblioteca;
    - toda métrica de avaliação vem com a **direção de leitura** (maior é melhor / menor é
      melhor) e com a ressalva de quando ela engana;
    - liste as **saídas** com caminho: modelo serializado, tabelas de resultado e figuras.

## Problema

Identificar, sem rótulos prévios, quais contas apresentam sinais de compartilhamento indevido e quais contextos de acesso apresentam sinais de multi-conta, para priorizar revisão/MFA/ação comercial. Corresponde aos Objetivos 1 e 2 de [critérios de sucesso](criterios-sucesso.md).

Implementação: `src/model/account_sharing/model.py` (detector), `src/model/account_sharing/features.py` (preparação/features) e `src/model/account_sharing/__main__.py` (CLI). A cadeia antiga de notebooks AIT-ADS/templates (incluindo `04-3/04-4`) foi removida nos commits recentes; a modelagem executada no repo está nos notebooks `03/04/05-modelagem/avaliacao/implantacao-multi-contas.ipynb`.

## Unidade de análise

Um registro por **&lt;unidade de análise&gt;** (`arquivo_de_entrada`).

Há duas unidades, uma por pergunta de negócio: **conta** (`User ID`) para compartilhamento e **contexto** (`full_context_id`) para multi-conta. Agregar por conta evita que contas com muitos logins dominem uma análise por evento; agregar por contexto evita confundir volume de logins com número de usuários distintos. Modelar direto no evento de login misturaria frequência com risco e não responderia “quem compartilha” / “qual contexto concentra várias contas”.

## Variáveis

| Critério pede | Variável usada | Observação |
|:---|:---|:---|
| &lt;dimensão pedida no critério&gt; | `nome_da_coluna` | &lt;o que ela representa&gt; |
| &lt;dimensão pedida no critério&gt; | `nome_da_coluna` | &lt;o que ela representa&gt; |
| — | `nome_da_coluna` | &lt;variável acrescentada e o que ela captura&gt; |

Derivadas principais: `subnet` (normaliza IP em rede), `device_fingerprint` (tipo+SO+navegador), `full_context_id` (fingerprint+geo+ASN+subnet), entropia e participação do contexto/usuário principal, contagens de unicidade (`n_unique_*`), `rapid_context_switches`/`rapid_geo_switches` (conta, <60 min), `rapid_account_switches`/taxa (contexto, <30 min), `users_per_login`, `rtt_std` e `hour_std`. Elas separam **diversidade e alternância** de simples volume de logins.

### Pré-processamento

- Normalização de categóricas/sentinelas (`unknown`) e limpeza de RTT/ASN/datas — evita ruído por formatação e preserva eventos.
- Filtro de logins bem-sucedidos e elegibilidade mínima (>=2 logins por entidade) — garante histórico mínimo.
- `log1p` em contagens e variáveis de cauda longa — reduz assimetria/extremos.
- `RobustScaler` nas features do modelo — reduz sensibilidade a outliers.
- `MinMaxScaler` em anomalia/sinais e composição de score 0–100 — coloca sinais em escala comparável.
- Sem balanceamento/rótulo: abordagem não supervisionada (não há ground truth de abuso).

??? note "Transformações que costumam entrar aqui"
    - agrupamento de categorias raras em `Outros`, para que o modelo não gaste capacidade
      descrevendo ruído;
    - decisão sobre ausência: virar categoria própria, ser imputada ou excluir a linha;
    - transformação de escala em contagens com cauda longa (`log1p`, padronização);
    - codificação de categóricas, coerente com a técnica escolhida;
    - balanceamento, quando a classe de interesse é rara.

## Técnica

O problema é não supervisionado (sem rótulo confiável de abuso) e usa perfis tabulares agregados de comportamento/contexto. **Isolation Forest** detecta anomalias multivariadas; **K-Means** segmenta perfis por similaridade; **DBSCAN** (via distância a pontos *core* do treino no espaço projetado) sinaliza perfis fora de densidade conhecida; **PCA** apoia projeção/inspeção. A combinação captura “raro/afastado” e “perfil de maior risco” sem depender de classe positiva.

```mermaid
flowchart LR
    A["entrada<br/>variáveis"] --> B["etapa 1<br/>transformação"]
    B --> C["etapa 2<br/>modelo"]
    C --> D["etapa 3<br/>caracterização do resultado"]
```

Treino (`fit`, janela histórica): `build_features` → matriz de features por visão → `RobustScaler.fit` → `KMeans.fit` (k ajustado ao nº de perfis distintos) → `IsolationForest.fit` → `MinMaxScaler.fit` (anomalia e sinais) → `PCA.fit` (quando há variância) → guarda vizinhos de *core points* (DBSCAN no treino). Predict (nova janela): reaplica transformações/modelos treinados (sem refit), calcula distância ao core, score e regras de ação. Silhouette é calculada no treino quando viável (amostra até 2000 pontos).

## Avaliação do modelo

| Métrica | Leitura |
|:---|:---|
| &lt;métrica&gt; | &lt;maior ou menor é melhor, e o que ela mede&gt; |
| &lt;métrica&gt; | &lt;maior ou menor é melhor, e o que ela mede&gt; |

Não há divisão treino/teste supervisionada nem validação cruzada rotulada (problema não supervisionado). O desenho é temporal/por janela: `fit` em janela histórica e `predict` em janela nova. Parâmetros definidos no código: K-Means `n_clusters<=3` (`n_init=15`, `random_state`); Isolation Forest `n_estimators` 200/150 e `contamination` 0.05/0.03 (sharing/multi); DBSCAN `eps=0.85`, `min_samples=20`; limiares de risco por quantis 0.85/0.95 do score de sharing no treino. Métrica interna: silhouette (quando calculável).

!!! warning "Ressalva de métrica"
    Use um bloco como este para registrar quando uma métrica engana no seu contexto — por
    exemplo, acurácia com classes desbalanceadas, ou índices de separação em espaços
    derivados de variáveis categóricas. Diga qual é o critério de desempate.

## Interpretação do resultado

Para contas, o resultado vira `risk_tier` e `recommended_action` com `reasons` textuais (nº de dispositivos, ASNs, países e trocas rápidas de contexto <60 min), permitindo revisão explicável. Para contextos, vira `multi_account_suspect`/`review_multi_accounting` quando há >=2 usuários e score >=55. Não há nomeação automática de “persona”; os clusters são ordenados por sinais comportamentais (entropia/diversidade/trocas ou nº de usuários) para compor o score.

## Frente multi-contas (notebook, commits recentes)

Implementação paralela para a amostra convertida (`data/raw/mmorpg_tibia_rba_multiaccount.csv` → `02_prep.ipynb`):

- **Código**: `src/data/convert_rba.py`, `src/data/prepare.py`, `src/model/multi_contas.py`; testes em `tests/test_multi_contas.py`.
- **Notebooks executados**: `02_prep.ipynb`, `03-modelagem-multi-contas.ipynb`, `04-avaliacao-multi-contas.ipynb`, `05-implantacao-multi-contas.ipynb`.
- **Unidade**: login/evento (score por linha) com atributos comportamentais/contextuais.
- **Atributos**: numéricas (`browser_major_ord`, `os_major_ord`, `rtt_ms`, `hora`, `dia_semana`, `minuto_do_dia`, `n_contas_no_contexto`, `n_contextos_por_conta`) + one-hot (`device_type_`, `country_`, `region_`). Ausentes imputados por mediana; `StandardScaler`.
- **Modelos**: K-Means (k por silhueta), Isolation Forest (`n_estimators=300`, `contamination=0.05`), DBSCAN (eps por quantil 95 da distância k-vizinho, `min_samples=5`), PCA 2D.
- **Score 0–100 (consenso)**: 50% Isolation Forest + 30% distância ao cluster KMeans mais suspeito (maior média de `n_contas_no_contexto`) + 20% DBSCAN (ruído/cluster pequeno).
- **Ação**: verde `< 40`, amarelo `40–70`, vermelho `> 70`.
- **Execução registrada (notebook 03)**: 24.627 logins, 601 atributos; k=2 (silhueta 8,8%); 1.232 anomalias IF; DBSCAN eps=2,66 e 1.965 logins em ruído (8,0%).

## Saídas

| Arquivo | Conteúdo |
|:---|:---|
| `data/processed/nome.parquet` | &lt;o que contém&gt; |
| `models/nome.joblib` | &lt;modelo serializado, para que serve&gt; |
| `reports/figures/nome/*.png` | &lt;quais figuras&gt; |

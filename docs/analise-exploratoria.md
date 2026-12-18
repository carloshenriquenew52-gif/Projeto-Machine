# Análise exploratória

Esta página resume **o desenho** da análise exploratória: quais notebooks existem, o que cada
um responde e as decisões metodológicas que valem para todos. Os resultados em si ficam nas
figuras de `reports/figures/` e nas tabelas de `data/processed/`.

!!! tip "Como preencher esta página"
    Preencha depois de [Entendimento dos dados](entendimento-dados.md): a EDA parte dos
    achados de qualidade registrados lá.

    Regras práticas:

    - um notebook por **objetivo de negócio**, não por técnica — assim dá para rastrear cada
      entrega até o critério de aceite que ela atende;
    - a página descreve o **desenho**, não os resultados; achado que interessa ao negócio vai
      para a página do objetivo correspondente;
    - toda decisão que muda a leitura de um gráfico (percentual × volume, média × mediana,
      como tratar ausência) fica registrada em **Escolhas metodológicas** — é o que impede a
      discussão de recomeçar do zero a cada revisão;
    - se os notebooks são commitados sem saída (`nbstripout`), então **toda figura e tabela
      relevante precisa ser persistida em disco**, ou o resultado se perde.

## Mapa dos notebooks

| Notebook | Objetivo | Recorte | Saída principal |
|:---|:-:|:---|:---|
| `00-dicionario-dados.ipynb` | 1–2 | RBA/amostra | Dicionário de dados (presente; sem saídas de execução) |
| `01-analise-exploratoria.ipynb` | 1–2 | Amostra RBA convertida | EDA (presente; sem saídas de execução) |
| `02-ajustes-dados.ipynb` | 1–3 | RBA/amostra | Ajustes de dados (presente; sem saídas de execução) |
| `02_prep.ipynb` | 1–3 | `data/raw/mmorpg_tibia_rba_multiaccount.csv` | `data/processed/dados_preparados.csv` (executado) |
| `03-modelagem-multi-contas.ipynb` | 1–2 | Dados preparados | Modelo/score/métricas (executado; artefatos em `models/`, não versionados) |
| `04-avaliacao-multi-contas.ipynb` | 1–2 | Dados preparados + rótulo proxy | Métricas de avaliação (executado; saídas no notebook) |
| `05-implantacao-multi-contas.ipynb` | 3 | Lote simulado de logins novos | Simulação de pontuação/ação (executado) |

A coluna **Objetivo** referencia a numeração dos [critérios de sucesso](criterios-sucesso.md).

## Desenho da EDA

Os notebooks `00-dicionario-dados.ipynb`, `01-analise-exploratoria.ipynb` e `02-ajustes-dados.ipynb` estão presentes no repositório, mas não há evidência de execução/figuras versionadas neles. Na prática, o entendimento dos dados foi suportado por: (a) inspeção do contrato/colunas do RBA, (b) preparação determinística (`02_prep.ipynb` / `src/data/prepare.py` / `src/data/convert_rba.py`) e (c) validações e testes no código (`src/model/account_sharing/features.py`, `tests/`). Variáveis-chave: identificação/tempo, IP/ASN/geo, dispositivo/SO/navegador, RTT e rótulos proxy (`Is Account Takeover` → `is_multi_account`).

| Seção | Técnica | O que responde |
|:---|:---|:---|
| Valores ausentes | &lt;como a ausência é medida&gt; | a ausência é aleatória ou estrutural? |
| Univariada | &lt;técnica&gt; | como cada variável se distribui? |
| Outliers | &lt;critério de corte&gt; | há valor implausível? |
| Bivariada | &lt;medida de associação&gt; | quais variáveis andam juntas? |
| Multivariada | &lt;técnica de redução ou associação&gt; | que estrutura existe no conjunto? |
| Temporal | &lt;como a evolução é medida&gt; | o comportamento mudou ao longo do tempo? |

![](imagens/eda-steps.png)

### Escolhas metodológicas

Cada item declara **a decisão** e **o motivo** — o motivo é o que evita que a decisão seja
revertida por engano depois.

??? note "Decisões que costumam entrar aqui"
    - **percentual × volume** ao comparar grupos de tamanhos muito diferentes: valor
      absoluto mede tamanho, não comportamento;
    - **como tratar a ausência**: calcular sobre a base com informação e reportar o
      percentual ausente, em vez de descartar linhas ou tratar a sentinela como categoria;
    - **associação em vez de contagem cruzada**: a tabela de contingência bruta é dominada
      pelas categorias grandes;
    - **média × mediana** quando existe cauda longa legítima;
    - **amostragem** em cálculos de custo quadrático, quando a leitura comparativa não muda.

- **Entidade mínima de 2 logins bem-sucedidos** (conta/contexto) — evita calcular entropia/variabilidade com histórico insuficiente.
- **Tratamento de ausência/sentinelas preservando registro**: categóricas vazias/`-` → `unknown`; RTT inválido → `NaN` (desvio tratado como 0); `ASN` ausente → `unknown` — evita descartar eventos por campos faltantes e mantém a rastreabilidade.
- **Transformação `log1p` + `RobustScaler` para contagens/caudas longas** (IPs, ASNs, dispositivos, trocas rápidas, RTT) — reduz influência de extremos sem remover eventos legítimos.
- **Troca rápida como proxy temporal** (janela de 60 min entre contextos da conta; 30 min entre contas no contexto) — aproxima alternância suspeita usando apenas timestamps (não há fim de sessão).
- **DBSCAN usado como distância a pontos *core* do treino (sem refit no predict)** — mantém critério de outlier estável entre janelas e evita reagrupamento por lote.
- **Score relativo com limiares por quantil (85/95) + guardas de diversidade** — prioriza revisão sem interpretar o score como probabilidade calibrada de abuso.

## Reprodução

```bash
# comando que executa os notebooks na ordem
uv run invoke notebooks
```

Notebooks 02–05 foram executados (saídas no próprio `.ipynb`). Não há exportação padronizada de figuras/tabelas para `reports/figures/` ou `docs/tabelas/` no estado atual; artefatos de modelo/relatório (`models/`, `reports/fila_multi_contas.csv`) são gerados localmente e, em geral, não versionados.

## Dados por trás de cada gráfico

Não há exportação automatizada figura+tabela implementada. Recomendação (factual para adoção): salvar figuras em `reports/figures/` e tabelas-fonte em CSV (ex.: `;` e decimal `,`) no mesmo passo de geração, mas isso ainda não existe no código/notebooks atuais.

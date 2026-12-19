# Fonte dos dados

O [RBA Dataset](https://github.com/das-group/rba-dataset) contém atributos sintetizados a partir de autenticações em um serviço norueguês. Os autores desaconselham o uso desses valores em sistemas produtivos. Cada linha representa uma tentativa de login. O campo `Is Account Takeover` indica uma tomada de conta identificada pela equipe de incidentes. A base não identifica compartilhamento voluntário nem abuso de múltiplas contas.

## Procedência e licença

Stephan Wiefling, Paul René Jørgensen, Sigurd Thunem e Luigi Lo Iacono. [Pump Up Password Security! Evaluating and Enhancing Risk-Based Authentication on a Real-World Large-Scale Online Service](https://doi.org/10.1145/3546069). ACM Transactions on Privacy and Security, 2022. Dados sob [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). O projeto selecionou linhas, renomeou colunas, separou versões e derivou atributos.

O CSV local contém 31.269.264 registros, de 03/02/2020 a 28/02/2021. A contagem se refere ao arquivo lido. Seu SHA-256 é `001f3589595821519b53428aee656b4458e43d8f5b4b9beb6ec2bed8f2209067`.

## Dois recortes para perguntas diferentes

| Uso | Seleção | Período observado |
|---|---|---|
| Treino da CLI | Penúltimos 100.000 eventos | 26/02/2021 11:23:36,624 a 27/02/2021 16:26:45,409 |
| Previsão da CLI | Últimos 100.000 eventos | 27/02/2021 16:26:47,605 a 28/02/2021 23:59:58,756 |
| Notebooks | Todos os 141 eventos marcados e 24.486 outros | 03/02/2020 a 28/02/2021 |

As janelas da CLI são contíguas por índice e separadas no tempo. Os notebooks amostram o período inteiro e podem incluir eventos das duas janelas. As frentes têm modelos distintos. Não se deve usar o resultado de uma como validação independente da outra.

O conversor lê blocos de 100 mil linhas. Seleciona os positivos e toma candidatos negativos pelo resto zero da divisão do índice global pelo passo inteiro. Distribui as posições restantes uniformemente entre esses candidatos, ordena pelo instante e cria o identificador sequencial. A concentração deliberada de positivos inviabiliza estimar a prevalência no serviço.

## Reprodução

Use a distribuição original descompactada. O arquivo completo e os recortes de logs ficam fora do Git.

```bash
export RBA_CSV=data/external/rba-dataset.csv
uv run python -m src.data.janelas_rba "$RBA_CSV"
uv run python -m src.data.convert_rba --force
uv run invoke notebooks
uv run python -m src.operacao.sensibilidade
```

O arquivo convertido conserva o nome histórico `data/raw/mmorpg_tibia_rba_multiaccount.csv` por compatibilidade. A [avaliação](avaliacao.md) explica a substituição da amostra anterior. Consulte também o [contrato de entrada](entendimento-dados.md) e o [dicionário da amostra](tabelas/eda/dicionario.csv).

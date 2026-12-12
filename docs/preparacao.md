# Preparação dos dados

Esta página descreve **o que foi feito com os dados** entre a origem e a análise: como eles
são materializados, que regras de limpeza foram aplicadas e como a transformação é
conferida.

!!! tip "Como preencher esta página"
    Preencha em par com [Entendimento dos dados](entendimento-dados.md): lá ficam os achados
    de qualidade, aqui ficam as decisões tomadas a respeito deles.

    Regras práticas:

    - separe os dados em **camadas** e trate a camada bruta como imutável — reprocessar deve
      sempre partir dela, nunca de um arquivo editado à mão;
    - toda regra de limpeza vem acompanhada do **motivo**; regra sem motivo é removida na
      primeira refatoração e o problema volta;
    - a carga precisa ser **idempotente**: reexecutar não pode duplicar dado nem exigir
      recomeçar do zero;
    - registre as **conferências** que provam que a transformação não perdeu nem inventou
      dado — é o que permite confiar nos números depois;
    - decisão sobre outlier é decisão de negócio, não de código: declare se o extremo é
      legítimo e o que foi feito com ele.

## Arquitetura em camadas

```mermaid
flowchart TD
    A["RBA CSV/ZIP<br/>data/external (não versionado)"] -->|"leitura CLI (pandas)"| B
    B["Preparação em memória<br/>prepare_events / build_features"] --> C["Features por entidade<br/>contas (User ID) e contextos (full_context_id)"]
    C --> D["Detector / artefatos<br/>accounts.csv, contexts.csv, report.json, .joblib"]
```

| Camada | Local | Papel |
|:---|:---|:---|
| Bruta (origem local) | `data/external/` | arquivo RBA de entrada (não versionado; não copiado para `data/raw/`) |
| Preparação (em memória) | `src/model/account_sharing/features.py` | validação, limpeza, derivação e agregação determinística |
| Saídas do modelo | `--output-dir` / `--model` | CSVs, `report.json` e artefato `.joblib` (sobrescritos por execução) |

## Materialização da camada bruta

Não há materialização em `data/raw/`. O dataset RBA é mantido localmente em `data/external/` (não versionado) e lido diretamente pela CLI; a preparação ocorre em memória no pipeline (`prepare_events`/`build_features`), sem cópia intermediária persistida.

Não há manifesto ou arquivo de controle de carga. A transformação é determinística para o mesmo input e parâmetros (`random_state` no treino); as saídas (`accounts.csv`, `contexts.csv`, `report.json` e `.joblib`) são sobrescritas no caminho informado a cada execução.

!!! note "Decisão técnica (opcional)"
    Use um bloco como este para registrar uma escolha de implementação não óbvia —
    ordenação, compressão, particionamento, uso de memória — e o motivo dela.

## Regras de limpeza

Regras implementadas em `src/model/account_sharing/features.py` (`prepare_events` e `build_features`), aplicadas em passagem determinística sobre o DataFrame de entrada (sem edição manual): validação/normalização do evento, derivação de contexto e agregação por conta/contexto.

| # | Regra | Motivo |
|:-:|:---|:---|
| 1 | Validar colunas obrigatórias do esquema RBA | Falhar cedo quando o contrato de entrada não bate. |
| 2 | Normalizar `Login Timestamp` (UTC) e filtrar `Login Successful` (`true/1/1.0`) | Usar apenas eventos válidos e bem-sucedidos. |
| 3 | Descartar `User ID`/timestamp inválidos ou ausentes | Evitar agregações sem chave/tempo. |
| 4 | Normalizar categóricas (`strip`; vazio/`-` → `unknown`) e ASN | Reduzir fragmentação por formatação e padronizar ausência. |
| 5 | Tratar RTT inválido/negativo/infinito como `NaN` | Evitar distorções numéricas (desvio usa 0 na agregação). |
| 6 | Derivar `subnet`, `device_fingerprint`, `full_context_id`, `login_hour` | Construir contexto comparável de rede/dispositivo/tempo. |
| 7 | Agregar por `User ID` e por `full_context_id` (entidades com >=2 logins) | Produzir as unidades de análise dos objetivos 1 e 2. |

??? note "Regras que costumam aparecer aqui"
    - seleção das colunas que sustentam os objetivos, para reduzir uma tabela larga a um
      conjunto navegável;
    - normalização de texto (`trim`, caixa, acentuação) — sem isso a mesma categoria vira
      várias;
    - conversão de sentinelas em `NULL`, com as exceções deliberadas declaradas;
    - `coalesce` nas métricas, para que somas não virem nulo;
    - renomeação de rótulos longos, para que gráficos e tabelas fiquem legíveis;
    - derivação de colunas novas a partir das existentes.

Não há dicionário de dados dedicado ao esquema RBA no repositório. O contrato de entrada está documentado no `README.md` e imposto em `src/model/account_sharing/features.py` (`REQUIRED_COLUMNS`/`CATEGORICAL_COLUMNS`); as colunas derivadas (`subnet`, `device_fingerprint`, `full_context_id`, `login_hour` e métricas agregadas) têm sua origem/expressão definidas no código de features.

## Conferências

Validações executadas (código/testes):

- **Contrato de entrada** — validação de colunas obrigatórias (`REQUIRED_COLUMNS`) em `prepare_events`; falha explícita se faltar coluna.
- **Integridade numérica** — erro se feature não finita antes da modelagem (`ValueError: Model features must be finite`).
- **Elegibilidade mínima** — entidades com <2 logins são excluídas; treino exige >=2 contas e >=2 contextos elegíveis.
- **Contagens de saída** — `report.json` registra `input_events`, `scored_accounts`, `scored_contexts` e métricas/limiares do treino.
- **Validação automatizada** — `tests/test_account_sharing.py` (e suíte `pytest`) cobre regras de limpeza, derivação e comportamento do detector com dados sintéticos.

Não há (no estado atual): comparação de contagem com origem externa, perfil de qualidade persistido em arquivo, nem conferência contra base produtiva.

## Agregados

Um agregado por objetivo de negócio, no menor grão que aquele objetivo precisa.

| Agregado | Objetivo | Grão |
|:---|:-:|:---|
| `accounts` (`accounts.csv`) | 1 — compartilhamento de conta | `User ID` (perfil agregado de contextos/dispositivos/rede/tempo da conta) |
| `contexts` (`contexts.csv`) | 2 — multi-accounting | `full_context_id` (perfil agregado de usuários/atividade do contexto) |

A coluna **Objetivo** referencia a numeração dos [critérios de sucesso](criterios-sucesso.md).

## Tratamento de outliers

Valores extremos não são removidos automaticamente (podem representar comportamento suspeito legítimo para o objetivo). O tratamento é de robustez: RTT inválido/negativo/infinito vira ausente; contagens e caudas longas (unicidades, trocas rápidas, RTT) passam por `log1p`; o modelo usa `RobustScaler`; e os limiares de risco são definidos por quantis do treino (85/95), reduzindo sensibilidade a escala absoluta.

## Reprodução

```bash
# preparar features + treinar + gerar artefatos (processamento em memória)
uv run python -m src.model.account_sharing train \
  --input data/external/rba-dataset.csv \
  --model models/account_sharing/detector.joblib \
  --output-dir models/account_sharing/train

# escorar nova janela com artefato treinado
uv run python -m src.model.account_sharing predict \
  --input data/external/novos-logins.csv \
  --model models/account_sharing/detector.joblib \
  --output-dir models/account_sharing/predict

# conferência automatizada das regras/modelo (dados sintéticos)
uv run python -m pytest -q
```

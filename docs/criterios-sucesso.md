# Critérios de sucesso

O sucesso do projeto é dado pela completude dos objetivos de negócio definidos a seguir. Cada objetivo está descrito no formato de história de usuário (**Como** / **Quero** / **Para** / **Objetivo**), acompanhado dos respectivos critérios de aceite.

!!! note "Escopo atual"
    Os objetivos 1–3 cobrem a frente **`account_sharing`** (CLI, esquema RBA bruto, agregação por conta/contexto). O objetivo 4 cobre a frente **`multi_contas`** (amostra convertida, notebooks 02_prep/03–05, score 0–100 por login). Critérios permanecem desmarcados quando falta validação em dados reais/ground truth.

## Visão geral

| # | Objetivo de negócio | Solicitante (papel) | Entrega principal |
|:-:|:---|:---|:---|
| 1 | Detectar compartilhamento de conta | Segurança / Produto SaaS (papel) | `accounts.csv` + `report.json` (score/tier/ação/razões) |
| 2 | Detectar multi-contas por contexto | Segurança / Produto SaaS (papel) | `contexts.csv` + `report.json` (suspeita/score/ação) |
| 3 | Garantir execução reproduzível do detector (CLI) | Equipe técnica / Data Science | CLI `train/predict` + `.joblib` + testes automatizados |
| 4 | Validar frente multi-contas por score de risco (notebooks) | Equipe técnica / Data Science | Amostra convertida + notebooks 02–05 executados + métricas/artefatos locais |

---

## 1. Detectar compartilhamento de conta

???+ success "Detectar compartilhamento de conta"
    **Como** analista de segurança/produto SaaS<br>
    **Quero** identificar contas com uso em múltiplos contextos/dispositivos/redes<br>
    **Para** priorizar revisão, MFA ou ação comercial<br>
    **Objetivo** reduzir abuso de compartilhamento sem depender apenas de bloqueio por IP

    **Critérios de aceite:**

    - [ ] Para cada conta (`User ID`) com >= 2 logins bem-sucedidos, gerar `sharing_risk_score` (0–100), `risk_tier` (`low`/`medium`/`high`) e `recommended_action` (`allow`, `step_up_mfa`, `review_sharing_or_extra_seat`).
    - [ ] Classificar como `high` somente quando o score >= limiar alto do treino **e** houver diversidade de contextos (>=2) **e** (>=2 dispositivos ou >=2 ASNs); classificar como `medium` quando score >= limiar médio do treino e houver diversidade de contextos.
    - [ ] Incluir no resultado por conta as razões explicáveis (`reasons`) e os atributos de contexto usados (IPs/subnets/ASNs/países/dispositivos/trocas rápidas), exportados em CSV.

    **Entrega:** Código em `src/model/account_sharing/` (CLI `python -m src.model.account_sharing train|predict`) gerando `accounts.csv` e `report.json` no diretório de saída (`--output-dir`) e artefato `.joblib` no treino.

## 2. Detectar multi-contas por contexto

???+ success "Detectar multi-contas por contexto"
    **Como** analista de segurança/produto SaaS<br>
    **Quero** identificar contextos (dispositivo+rede) usados por várias contas<br>
    **Para** conter abuso de free-tier/limite de assentos<br>
    **Objetivo** sinalizar multi-conta com evidência contextual para revisão

    **Critérios de aceite:**

    - [ ] Para cada contexto (`full_context_id`) com >= 2 logins bem-sucedidos, gerar `multi_account_risk_score` (0–100), `n_unique_users` e atributos do contexto (dispositivo, país, ASN, taxa de trocas).
    - [ ] Marcar `multi_account_suspect=true` quando `n_unique_users >= 2` e `multi_account_risk_score >= 55`, com `recommended_action=review_multi_accounting` (caso contrário `allow`), exportado em CSV.

    **Entrega:** Código em `src/model/account_sharing/` (CLI `train|predict`) gerando `contexts.csv` e `report.json` no diretório de saída (`--output-dir`).

    !!! warning "Ressalva"
        O score é indicador relativo de anomalia (não probabilidade calibrada de abuso). A validação automatizada atual usa dados sintéticos; não há rótulo real de multi-conta no repositório.

## 3. Garantir execução reproduzível do detector (CLI)

???+ success "Garantir execução reproduzível do detector (CLI)"
    **Como** equipe técnica/data science<br>
    **Quero** executar treino e escoragem de forma reproduzível no esquema RBA<br>
    **Para** reutilizar o detector em novas janelas de dados<br>
    **Objetivo** disponibilizar pipeline CLI/API com artefatos e testes automatizados

    **Critérios de aceite:**

    - [ ] O comando `train` treina com janela histórica no esquema RBA e salva artefato `.joblib` reutilizável, além de `accounts.csv`, `contexts.csv` e `report.json`.
    - [ ] O comando `predict` carrega artefato confiável e pontua nova janela sem retreino; a suíte automatizada do projeto passa (`uv run python -m pytest -q`).

    **Entrega:** Implementação em `src/model/account_sharing/{features,model,__main__}.py`, testes em `tests/test_account_sharing.py` (e suíte `tests/`) e instruções de execução no `README.md`.

## 4. Validar frente multi-contas por score de risco (notebooks)

???+ success "Validar frente multi-contas por score de risco (notebooks)"
    **Como** equipe técnica/data science<br>
    **Quero** converter a base RBA, preparar atributos e gerar score de risco por login<br>
    **Para** priorizar revisão de compartilhamento/multi-conta com uma régua simples (verde/amarelo/vermelho)<br>
    **Objetivo** ter um pipeline reprodutível de ponta a ponta na amostra do projeto

    **Critérios de aceite:**

    - [ ] Gerar amostra convertida versionada (`data/raw/mmorpg_tibia_rba_multiaccount.csv`) a partir do RBA oficial via `src/data/convert_rba.py` (determinístico).
    - [ ] Executar preparação/modelagem/avaliação/implantação (notebooks 02_prep, 03, 04, 05) com score 0–100 e ações verde `<40`, amarelo `40–70`, vermelho `>70`.
    - [ ] Registrar métricas de avaliação contra proxy (`is_multi_account` / `Is Account Takeover`) e limitações (sem ground truth real).

    **Entrega:** `src/data/convert_rba.py`, `src/data/prepare.py`, `src/model/multi_contas.py`, notebooks 02_prep/03/04/05 executados, testes `tests/test_multi_contas.py`.

    !!! warning "Ressalva"
        A avaliação atual usa proxy (`Is Account Takeover`) com base rara (0,6%) e não comprova detecção de compartilhamento/multi-conta real. Artefatos `models/`/`reports` podem não estar versionados.

---

## Consolidado dos critérios de aceite

| Objetivo | Critérios de aceite | Concluídos | Observação |
|:---|:-:|:-:|:---|
| 1. Detectar compartilhamento de conta | 3 | 0 | Implementado no código/CLI; validação em dados reais pendente. |
| 2. Detectar multi-contas por contexto | 2 | 0 | Implementado no código/CLI; validação em dados reais pendente. |
| 3. Garantir execução reproduzível do detector (CLI) | 2 | 0 | CLI/testes existem; execução validada em dado real/rotulado pendente. |
| 4. Validar frente multi-contas por score de risco (notebooks) | 3 | 0 | Pipeline/notebooks executados e métricas registradas; falta validação com ground truth real e homologação de limiares. |
| **Total** | **10** | **0** | |

## Pendências de dados

Critérios em aberto que **não dependem apenas de análise**, e sim de dado/decisão externa.

| # | Pendência | Destrava |
|:-:|:---|:---|
| 1 | Extração real/atualizada do RBA (ou logs reais do produto) disponível em `data/external/` | Execução/validação do detector em dados reais (Objs. 1–3) |
| 2 | Rótulos/ground truth de compartilhamento e multi-conta (ou casos confirmados) | Medição de precisão/recall e calibração dos limiares/scores (Objs. 1–4) |
| 3 | Política de negócio para ação por faixa de risco (MFA, bloqueio, assento extra) | Homologação operacional das ações recomendadas (Objs. 1–4) |
| 4 | Responsável/área para validação de falsos positivos e aceite operacional | Fechamento dos critérios e decisão de implantação |

!!! info "Fonte"
    Critérios definidos com base no comportamento implementado no repositório (`README.md`, `src/model/account_sharing/`, `src/model/multi_contas.py`, notebooks 02–05) e no estado atual das evidências. Não há ata/termo formal de requisitos versionado.

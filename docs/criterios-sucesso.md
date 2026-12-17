# Critérios de sucesso

O sucesso do projeto é dado à completude dos objetivos de negócio definidos a seguir. Cada
objetivo está descrito no formato de história de usuário (**Como** / **Quero** / **Para** /
**Objetivo**), acompanhado dos respectivos critérios de aceite.

!!! tip "Como preencher esta página"
    A estrutura abaixo é um ponto de partida: replique o bloco de objetivo quantas vezes
    forem necessárias e substitua os textos em destaque pelos do seu projeto.

    Regras práticas:

    - um objetivo por necessidade de negócio, com **um solicitante identificável**;
    - de 2 a 4 critérios de aceite por objetivo, cada um **verificável** (dá para dizer
      "sim" ou "não" ao final);
    - a **entrega** aponta o artefato concreto (notebook, tabela, figura, relatório);
    - critérios que dependem de dado indisponível ficam desmarcados e vão para a seção de
      pendências, em vez de serem reescritos para caber no que existe.

## Visão geral

| # | Objetivo de negócio | Solicitante (papel) | Entrega principal |
|:-:|:---|:---|:---|
| 1 | Detectar compartilhamento de conta | Segurança / Produto SaaS | `accounts.csv` + `report.json` (score/tier/ação/razões) |
| 2 | Detectar multi-accounting por contexto | Segurança / Produto SaaS | `contexts.csv` + `report.json` (suspeita/score/ação) |
| 3 | Garantir execução reproduzível do detector | Equipe técnica / Data Science | CLI `train/predict` + `.joblib` + testes automatizados |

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

## 2. Detectar multi-accounting por contexto

???+ success "Detectar multi-accounting por contexto"
    **Como** analista de segurança/produto SaaS<br>
    **Quero** identificar contextos (dispositivo+rede) usados por várias contas<br>
    **Para** conter abuso de free-tier/limite de assentos<br>
    **Objetivo** sinalizar multi-conta com evidência contextual para revisão

    **Critérios de aceite:**

    - [ ] Para cada contexto (`full_context_id`) com >= 2 logins bem-sucedidos, gerar `multi_account_risk_score` (0–100), `n_unique_users` e atributos do contexto (dispositivo, país, ASN, taxa de trocas).
    - [ ] Marcar `multi_account_suspect=true` quando `n_unique_users >= 2` e `multi_account_risk_score >= 55`, com `recommended_action=review_multi_accounting` (caso contrário `allow`), exportado em CSV.

    **Entrega:** Código em `src/model/account_sharing/` (CLI `train|predict`) gerando `contexts.csv` e `report.json` no diretório de saída (`--output-dir`).

    !!! warning "Ressalva (opcional)"
        O score é indicador relativo de anomalia (não probabilidade calibrada de abuso). A validação automatizada atual usa dados sintéticos; não há rótulo real de multi-conta no repositório.

## 3. Garantir execução reproduzível do detector

???+ success "Garantir execução reproduzível do detector"
    **Como** equipe técnica/data science<br>
    **Quero** executar treino e escoragem de forma reproduzível no esquema RBA<br>
    **Para** reutilizar o detector em novas janelas de dados<br>
    **Objetivo** disponibilizar pipeline CLI/API com artefatos e testes automatizados

    **Critérios de aceite:**

    - [ ] O comando `train` treina com janela histórica no esquema RBA e salva artefato `.joblib` reutilizável, além de `accounts.csv`, `contexts.csv` e `report.json`.
    - [ ] O comando `predict` carrega artefato confiável e pontua nova janela sem retreino; a suíte automatizada do projeto passa (`uv run python -m pytest -q`).

    **Entrega:** Implementação em `src/model/account_sharing/{features,model,__main__}.py`, testes em `tests/test_account_sharing.py` (e suíte `tests/`) e instruções de execução no `README.md`.

---

## Consolidado dos critérios de aceite

| Objetivo | Critérios de aceite | Concluídos | Observação |
|:---|:-:|:-:|:---|
| 1. Detectar compartilhamento de conta | 3 | 0 | Implementado no código/CLI; validação em dados reais pendente. |
| 2. Detectar multi-accounting por contexto | 2 | 0 | Implementado no código/CLI; validação em dados reais pendente. |
| 3. Garantir execução reproduzível do detector | 2 | 0 | CLI/testes existem; execução em dados reais/rotulados pendente. |
| **Total** | **7** | **0** | |

## Pendências de dados

Critérios em aberto que **não dependem de análise**, e sim de dado que não veio na origem.
Registre aqui para que a conversa com a área provedora tenha uma lista objetiva.

| # | Pendência | Destrava |
|:-:|:---|:---|
| 1 | Extração real/atualizada do RBA (ou logs reais do produto) disponível em `data/external/` | Execução/validação do detector em dados reais (Objs. 1–3) |
| 2 | Rótulos/ground truth de compartilhamento e multi-conta (ou casos confirmados) | Medição de precisão/recall e calibração dos limiares/scores (Objs. 1–2) |
| 3 | Política de negócio para ação por faixa de risco (MFA, bloqueio, assento extra) | Homologação operacional das ações recomendadas (Objs. 1–3) |

!!! info "Fonte"
    Critérios definidos com base no escopo e comportamento implementado descritos no `README.md` e no código em `src/model/account_sharing/` (sem ata/termo formal de requisitos versionado no repositório no estado atual).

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
| 1 | &lt;Objetivo 1&gt; | &lt;Papel do solicitante&gt; | &lt;Entrega principal&gt; |
| 2 | &lt;Objetivo 2&gt; | &lt;Papel do solicitante&gt; | &lt;Entrega principal&gt; |
| 3 | &lt;Objetivo 3&gt; | &lt;Papel do solicitante&gt; | &lt;Entrega principal&gt; |

---

## 1. &lt;Objetivo 1&gt;

???+ success "&lt;Objetivo 1&gt;"
    **Como** &lt;papel do solicitante&gt;<br>
    **Quero** &lt;o que a pessoa quer obter&gt;<br>
    **Para** &lt;qual decisão ou entrega isso viabiliza&gt;<br>
    **Objetivo** &lt;o resultado de negócio esperado&gt;

    **Critérios de aceite:**

    - [ ] Para cada conta (`User ID`) com >= 2 logins bem-sucedidos, gerar `sharing_risk_score` (0–100), `risk_tier` (`low`/`medium`/`high`) e `recommended_action` (`allow`, `step_up_mfa`, `review_sharing_or_extra_seat`).
    - [ ] Classificar como `high` somente quando o score >= limiar alto do treino **e** houver diversidade de contextos (>=2) **e** (>=2 dispositivos ou >=2 ASNs); classificar como `medium` quando score >= limiar médio do treino e houver diversidade de contextos.
    - [ ] Incluir no resultado por conta as razões explicáveis (`reasons`) e os atributos de contexto usados (IPs/subnets/ASNs/países/dispositivos/trocas rápidas), exportados em CSV.

    **Entrega:** Código em `src/model/account_sharing/` (CLI `python -m src.model.account_sharing train|predict`) gerando `accounts.csv` e `report.json` no diretório de saída (`--output-dir`) e artefato `.joblib` no treino.

## 2. &lt;Objetivo 2&gt;

???+ success "&lt;Objetivo 2&gt;"
    **Como** &lt;papel do solicitante&gt;<br>
    **Quero** &lt;o que a pessoa quer obter&gt;<br>
    **Para** &lt;qual decisão ou entrega isso viabiliza&gt;<br>
    **Objetivo** &lt;o resultado de negócio esperado&gt;

    **Critérios de aceite:**

    - [ ] Para cada contexto (`full_context_id`) com >= 2 logins bem-sucedidos, gerar `multi_account_risk_score` (0–100), `n_unique_users` e atributos do contexto (dispositivo, país, ASN, taxa de trocas).
    - [ ] Marcar `multi_account_suspect=true` quando `n_unique_users >= 2` e `multi_account_risk_score >= 55`, com `recommended_action=review_multi_accounting` (caso contrário `allow`), exportado em CSV.

    **Entrega:** Código em `src/model/account_sharing/` (CLI `train|predict`) gerando `contexts.csv` e `report.json` no diretório de saída (`--output-dir`).

    !!! warning "Ressalva (opcional)"
        O score é indicador relativo de anomalia (não probabilidade calibrada de abuso). A validação automatizada atual usa dados sintéticos; não há rótulo real de multi-conta no repositório.

## 3. &lt;Objetivo 3&gt;

???+ success "&lt;Objetivo 3&gt;"
    **Como** &lt;papel do solicitante&gt;<br>
    **Quero** &lt;o que a pessoa quer obter&gt;<br>
    **Para** &lt;qual decisão ou entrega isso viabiliza&gt;<br>
    **Objetivo** &lt;o resultado de negócio esperado&gt;

    **Critérios de aceite:**

    - [ ] O comando `train` treina com janela histórica no esquema RBA e salva artefato `.joblib` reutilizável, além de `accounts.csv`, `contexts.csv` e `report.json`.
    - [ ] O comando `predict` carrega artefato confiável e pontua nova janela sem retreino; a suíte automatizada do projeto passa (`uv run python -m pytest -q`).

    **Entrega:** Implementação em `src/model/account_sharing/{features,model,__main__}.py`, testes em `tests/test_account_sharing.py` (e suíte `tests/`) e instruções de execução no `README.md`.

---

## Consolidado dos critérios de aceite

| Objetivo | Critérios de aceite | Concluídos | Observação |
|:---|:-:|:-:|:---|
| 1. &lt;Objetivo 1&gt; | 0 | 0 | — |
| 2. &lt;Objetivo 2&gt; | 0 | 0 | — |
| 3. &lt;Objetivo 3&gt; | 0 | 0 | — |
| **Total** | **0** | **0** | |

## Pendências de dados

Critérios em aberto que **não dependem de análise**, e sim de dado que não veio na origem.
Registre aqui para que a conversa com a área provedora tenha uma lista objetiva.

| # | Pendência | Destrava |
|:-:|:---|:---|
| 1 | Extração real/atualizada do RBA (ou logs reais do produto) disponível em `data/external/` | Execução/validação do detector em dados reais (Objs. 1–3) |
| 2 | Rótulos/ground truth de compartilhamento e multi-conta (ou casos confirmados) | Medição de precisão/recall e calibração dos limiares/scores (Objs. 1–2) |
| 3 | Política de negócio para ação por faixa de risco (MFA, bloqueio, assento extra) | Homologação operacional das ações recomendadas (Objs. 1–3) |

!!! info "Fonte"
    <span style="color:red">**Cite o documento de origem destes critérios (ata, termo de
    abertura, documento de requisitos) e a sua versão.**</span>

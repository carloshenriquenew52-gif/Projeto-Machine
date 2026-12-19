# Critérios de sucesso

Os dez itens abaixo descrevem o contrato funcional. A marca indica uma **verificação técnica em ambiente local**. Preservamos a homologação externa em uma coluna separada, pois ela exige evidência de negócio. Nenhum item recebeu aceite formal.

A CLI é a entrega principal dos objetivos 1 a 3. O objetivo 4 documenta o experimento por login. Veja o [relatório final](relatorio-final.md) e a [avaliação](avaliacao.md).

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

    - [x] Para cada conta (`User ID`) com >= 2 logins bem-sucedidos, gerar `sharing_risk_score` (0–100), `risk_tier` (`low`/`medium`/`high`) e `recommended_action` (`allow`, `step_up_mfa`, `review_sharing_or_extra_seat`).
    - [x] Classificar como `high` somente quando o score >= limiar alto do treino **e** houver diversidade de contextos (>=2) **e** (>=2 dispositivos ou >=2 ASNs); classificar como `medium` quando score >= limiar médio do treino e houver diversidade de contextos.
    - [x] Incluir no resultado por conta as razões explicáveis (`reasons`) e os atributos de contexto usados (IPs/subnets/ASNs/países/dispositivos/trocas rápidas), exportados em CSV.

    **Entrega:** Código em `src/model/account_sharing/` (CLI `python -m src.model.account_sharing train|predict`) gerando `accounts.csv` e `report.json` no diretório de saída (`--output-dir`) e artefato `.joblib` no treino.

## 2. Detectar multi-contas por contexto

???+ success "Detectar multi-contas por contexto"
    **Como** analista de segurança/produto SaaS<br>
    **Quero** identificar contextos (dispositivo+rede) usados por várias contas<br>
    **Para** conter abuso de free-tier/limite de assentos<br>
    **Objetivo** sinalizar multi-conta com evidência contextual para revisão

    **Critérios de aceite:**

    - [x] Para cada contexto (`full_context_id`) com >= 2 logins bem-sucedidos, gerar `multi_account_risk_score` (0–100), `n_unique_users` e atributos do contexto (dispositivo, país, ASN, taxa de trocas).
    - [x] Marcar `multi_account_suspect=true` quando `n_unique_users >= 2` e `multi_account_risk_score >= 55`, com `recommended_action=review_multi_accounting` (caso contrário `allow`), exportado em CSV.

    **Entrega:** Código em `src/model/account_sharing/` (CLI `train|predict`) gerando `contexts.csv` e `report.json` no diretório de saída (`--output-dir`).

    !!! warning "Ressalva"
        O score é indicador relativo de anomalia (não probabilidade calibrada de abuso). A auditoria abrange o RBA sintetizado. Não há casos confirmados de abuso.

## 3. Garantir execução reproduzível do detector (CLI)

???+ success "Garantir execução reproduzível do detector (CLI)"
    **Como** equipe técnica/data science<br>
    **Quero** executar treino e escoragem de forma reproduzível no esquema RBA<br>
    **Para** reutilizar o detector em novas janelas de dados<br>
    **Objetivo** disponibilizar pipeline CLI/API com artefatos e testes automatizados

    **Critérios de aceite:**

    - [x] O comando `train` treina com janela histórica no esquema RBA e salva artefato `.joblib` reutilizável, além de `accounts.csv`, `contexts.csv` e `report.json`.
    - [x] O comando `predict` carrega artefato confiável e pontua nova janela sem retreino; a suíte automatizada do projeto passa (`uv run python -m pytest -q`).

    **Entrega:** Implementação em `src/model/account_sharing/{features,model,__main__}.py`, testes em `tests/test_account_sharing.py` (e suíte `tests/`) e instruções de execução no `README.md`.

## 4. Validar frente multi-contas por score de risco (notebooks)

???+ success "Validar frente multi-contas por score de risco (notebooks)"
    **Como** equipe técnica/data science<br>
    **Quero** converter a base RBA, preparar atributos e gerar score de risco por login<br>
    **Para** priorizar revisão de compartilhamento/multi-conta com uma régua simples (verde/amarelo/vermelho)<br>
    **Objetivo** ter um pipeline reprodutível de ponta a ponta na amostra do projeto

    **Critérios de aceite:**

    - [x] Gerar amostra convertida versionada (`data/raw/mmorpg_tibia_rba_multiaccount.csv`) a partir do RBA oficial via `src/data/convert_rba.py` (determinístico).
    - [x] Executar preparação/modelagem/avaliação/implantação (notebooks 02_prep, 03, 04, 05) com score 0–100 e ações verde `<40`, amarelo `40–70`, vermelho `>70`.
    - [x] Registrar métricas de avaliação contra proxy (`is_multi_account` / `Is Account Takeover`) e limitações (sem ground truth real).

    **Entrega:** `src/data/convert_rba.py`, `src/data/prepare.py`, `src/model/multi_contas.py`, notebooks 02_prep/03/04/05 executados, testes `tests/test_multi_contas.py`.

    !!! warning "Ressalva"
        A avaliação atual usa proxy (`Is Account Takeover`) com base rara (0,6%) e não comprova detecção de compartilhamento/multi-conta real. As versões auditadas estão em `models/rba-v1/` e `reports/rba-v1/`.

---

## Consolidado dos critérios de aceite

| Objetivo | Verificados localmente | Homologados | Evidência |
|---|---:|---:|---|
| 1. Contas | 3/3 | 0/3 | 4.134 contas elegíveis com score, regra de diversidade, ação e explicação conferidos na previsão |
| 2. Contextos | 2/2 | 0/2 | 4.127 contextos elegíveis, 97 com duas ou mais contas e score ≥ 55 |
| 3. Reprodução | 2/2 | 0/2 | Dois lotes distintos de 100.000 eventos, mesmo artefato e limiares, [testes](evidencias/pytest.txt) |
| 4. Experimento | 3/3 | 0/3 | Conversão integral, amostra de 24.627, notebooks executados, [métricas e limites](avaliacao.md) |
| **Total** | **10/10** | **0/10** | O registro de aceite operacional continua aberto. |

O auditor em `src/operacao/auditar.py` refaz a contagem de entidades elegíveis nos eventos de origem e compara chaves, volumes, faixas, ações e campos dos CSVs. Os resultados agregados ficam em `reports/rba-v1/treino/` e `reports/rba-v1/previsao/`.

## Condições de homologação

- [ ] Obter logs atuais autorizados do produto e definir duração e frequência das janelas. O RBA histórico atende à execução acadêmica.
- [ ] Revisar positivos e negativos de cada alvo, incluindo amostra sem alerta, e [medir os erros](avaliacao.md) em janela posterior.
- [ ] Aprovar a capacidade de revisão, os limites aceitáveis de erro e as condições de MFA, bloqueio e oferta de assento.
- [ ] Registrar responsável, contato de plantão, procedimento de contestação, versão avaliada e decisão de aceite.

Os cargos na página da equipe descrevem a participação no projeto. Não atribuem autorização operacional.

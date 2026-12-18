# Avaliação dos resultados

Enquanto a avaliação feita em [Modelagem dos dados](modelagem.md) é **técnica**, esta página
olha para o **projeto como um todo**: os resultados atendem aos objetivos de negócio, o
processo foi conduzido corretamente, e o que fazer em seguida.

!!! tip "Como preencher esta página"
    Esta é a fase em que o projeto é confrontado com o que prometeu. Preencha com os
    [critérios de sucesso](criterios-sucesso.md) abertos ao lado.

    Regras práticas:

    - avalie **critério a critério**, não em bloco: "o projeto foi bem" não é avaliação;
    - critério não atendido é registrado como **não atendido**, com a causa — reescrever o
      critério para caber no resultado é a forma mais comum de um projeto falhar em
      silêncio;
    - separe o que falhou por **limitação de dado** do que falhou por **decisão de
      condução** — as ações são diferentes;
    - a revisão de processo é sobre o **como**, e vale mesmo quando tudo deu certo;
    - termine com uma decisão explícita: implantar, iterar ou encerrar.

## Confronto com os critérios de aceite

Cada critério de aceite comparado com o que foi efetivamente entregue.

| Objetivo | Critério de aceite | Situação | Evidência |
|:---|:---|:---|:---|
| 1 | Score 0–100 por conta + tier/ação/razões | parcial | Implementado em `src/model/account_sharing/` e testes (`tests/test_account_sharing.py`); sem execução validada em extração RBA real rotulada. |
| 2 | Score por contexto + suspeita multi-conta (>=2 usuários e score>=55) | parcial | Implementado em `src/model/account_sharing/` e testes; sem validação com ground truth. |
| 3 | CLI train/predict reproduzível + artefatos + testes | parcial/atendido tecnicamente | CLI/testes existem; notebooks 02–05 (frente multi-contas) executados com saídas. Falta execução ponta-a-ponta documentada em dado real/rotulado. |

Leitura consolidada (factual): a implementação técnica dos objetivos 1–3 existe (código, CLI, testes e notebooks executados na frente multi-contas). A validação de negócio permanece **parcial** por ausência de ground truth de compartilhamento/multi-conta real e por não haver execução homologada em dados rotulados. Os resultados do notebook 04 devem ser lidos como avaliação contra *proxy* (`is_multi_account` = `Is Account Takeover`, base 0,6%).

### Critérios não atendidos

| Critério | Causa | Natureza |
|:---|:---|:---|
| Validação de precisão/recall em casos reais (Objs. 1–2) | Não há ground truth confirmado de compartilhamento/multi-conta; rótulo disponível (`Is Account Takeover`) é proxy raro (0,6%) | dado indisponível |
| Homologação operacional (ações/limiares) | Limiares/ações não validados com área de produto/segurança | decisão de negócio |

O que destravaria: (1) fornecer dataset rotulado/casos confirmados (time de dados/segurança/produto) para medir precisão/recall e calibrar limiares; (2) definir política de ação por faixa de risco (produto/segurança).

### Evidências da frente multi-contas (notebook 04, executado)

- Base: 24.627 logins, 13.471 contas; base de `is_multi_account` (proxy = `Is Account Takeover`) = 0,6%.
- K-Means (k=2, silhueta 0,088): ARI 0,0149 / AMI 0,0136 vs `is_multi_account` (baixo alinhamento ao proxy).
- Score de risco vs proxy: **AUC 0,779**, **AP 0,033** (AP baixa, coerente com classe rara).
- Estabilidade (200 reamostragens de 80%): ARI 0,015 ± 0,001 (p2,5–p97,5: 0,014–0,016); taxa de multi-conta no vermelho 1,18% ± 0,1%.
- Leitura: o score captura sinal melhor que acaso no proxy (AUC), mas não é prova de detecção de multi-conta real; requer validação com rótulos/casos confirmados.

## Revisão do processo

Retrospectiva da condução, independente do resultado.

- **O que funcionou** — Pipeline reproduzível em código (`account_sharing` CLI + testes); frente multi-contas com conversor determinístico, notebooks executados (02–05) e métricas registradas; separação clara de contrato de dados e regras no código.
- **O que atrasou** — Ausência de ground truth real para compartilhamento/multi-conta; coexistência de dois esquemas/pipelines (RBA bruto vs amostra convertida) exigindo alinhamento documental; dependência de extração local do RBA completo.
- **O que foi esquecido** — Exportação versionada de figuras/tabelas de EDA/avaliação; artefatos `models/`/`reports` não versionados; calibração/validação com área de negócio; monitoramento operacional.

??? note "Perguntas que ajudam nesta revisão"
    - alguma conclusão está apoiada em dado que não foi conferido?
    - as decisões metodológicas relevantes ficaram registradas, ou só existem na cabeça de
      quem executou?
    - alguém que não participou consegue reproduzir os resultados a partir do repositório?
    - o tratamento de dados pessoais e sigilosos foi adequado em todas as etapas?

## Próximas etapas

Decisão sobre o destino do projeto, com base nas duas seções anteriores.

!!! info "Decisão"
    - [ ] **Implantar** — seguir para [Implementação](implementacao.md)
    - [ ] **Iterar** — voltar a uma fase anterior; indique qual e por quê
    - [ ] **Encerrar** — registrar o aprendizado e não prosseguir

| Ação | Responsável | Prazo |
|:---|:---|:---|
| &lt;ação decorrente da avaliação&gt; | &lt;papel&gt; | &lt;quando&gt; |

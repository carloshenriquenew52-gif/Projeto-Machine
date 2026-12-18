# Implementação

Um resultado só é útil quando quem decide consegue acessá-lo. Esta página descreve **como a
entrega chega ao usuário**, como ela é mantida em funcionamento e como o projeto é encerrado.

!!! tip "Como preencher esta página"
    A complexidade desta fase varia muito: pode ser um relatório recorrente, um painel, um
    arquivo publicado em rede ou um serviço em produção. Descreva o que se aplica ao seu
    caso e remova o resto.

    Regras práticas:

    - defina o **consumidor** da entrega antes do meio: quem abre, com que frequência e para
      decidir o quê;
    - descreva como a entrega é **atualizada** — entrega que só existe porque alguém rodou o
      notebook uma vez não está implantada;
    - modelo em produção **degrada**: sem plano de monitoramento, a fase de implantação está
      incompleta;
    - registre o que acontece **quando falha** — quem é avisado e qual é o comportamento
      esperado enquanto não há dado novo;
    - encerre com o relatório final e a retrospectiva, senão o aprendizado fica só no
      repositório.

## Plano de implantação

Entrega atual em formato **batch (CLI + biblioteca Python)**: adequada ao estado do projeto (sem serviço online) e ao uso de janelas de log. O comando processa CSV/ZIP no esquema RBA e publica artefatos analíticos (`accounts.csv`, `contexts.csv`, `report.json`) e o modelo treinado (`.joblib`). Há um stub de app Streamlit (`src/deployment/app.py`), mas sem integração com o detector.

| Entrega | Consumidor | Meio | Frequência |
|:---|:---|:---|:---|
| &lt;o que é entregue&gt; | &lt;quem consome&gt; | &lt;relatório, painel, arquivo, API&gt; | &lt;sob demanda, mensal, diária&gt; |

```mermaid
flowchart LR
    A["dado atualizado"] --> B["processamento<br/>pipeline do projeto"]
    B --> C["artefato<br/>relatório, painel ou modelo"]
    C --> D["consumidor<br/>quem decide"]
```

Atualização por **execução manual** via CLI (`train` para janela histórica; `predict` para nova janela). Os artefatos são publicados localmente no diretório informado em `--output-dir` (CSVs/relatório) e o modelo em `--model` (joblib). Não há agendamento/trigger automático no repositório.

## Monitoramento e manutenção

Não há monitoramento em produção implementado no estado atual. Se implantado, os itens mínimos a acompanhar seriam:

- execução da CLI/notebook (sucesso/erro por janela),
- volumetria de eventos e entidades elegíveis,
- distribuição de `risk_tier`/`score_risco` e taxa de suspeitos,
- percentual de campos `unknown`/RTT ausente e mudanças de esquema.

| O que monitorar | Como | Periodicidade | Ação se desviar |
|:---|:---|:---|:---|
| &lt;indicador&gt; | &lt;forma de medição&gt; | &lt;periodicidade&gt; | &lt;o que fazer&gt; |

??? note "O que costuma ser monitorado"
    - **execução**: a carga rodou, no horário previsto, sem erro;
    - **volumetria**: o volume recebido está dentro do esperado — queda brusca costuma ser
      falha de origem, não mudança de comportamento;
    - **qualidade**: percentual de nulos e cardinalidade das dimensões-chave estáveis;
    - **desempenho do modelo**, quando houver: as métricas se mantêm em produção;
    - **desvio de distribuição**: os dados de entrada continuam parecidos com os de treino.

Não há acionamento/alerta automático configurado. Hoje, falhas na CLI retornam erro (exit code) e falhas em notebooks exigem rerun manual; não há fallback produtivo definido. Responsável/contato operacional não definido no repositório.

### Retreinamento

Não há política automática de retreinamento. Retreino manual quando houver nova janela/dados ou mudança de comportamento: (1) CLI `account_sharing` — rerun `train` com CSV RBA e salvar novo `.joblib`; (2) frente multi-contas — rerun `convert_rba.py` (se necessário), `02_prep` e `03-modelagem`. Reprodutibilidade depende do código, dependências (`uv.lock`), `random_state` e do input utilizado.

## Relatório final

Não há relatório final consolidado versionado. Evidências técnicas atuais: `README.md`, notebooks executados (`02_prep`, `03/04/05-modelagem/avaliacao/implantacao-multi-contas`) e código/testes. Não há apresentação em `docs/apresentacoes/`.

| Artefato | Local |
|:---|:---|
| Relatório final | `docs/<arquivo>` ou `reports/<arquivo>` |
| Apresentação | `docs/apresentacoes/<arquivo>` |

## Revisão do projeto

Retrospectiva de fechamento — o que levar para o próximo projeto.

- **O que deu certo** — implementação reprodutível (CLI + testes + notebooks executados), amostra RBA convertida/versionada e score com explicação/ações.
- **O que poderia ter sido melhor** — validar com dados reais rotulados e alinhar as duas frentes (account_sharing CLI x notebooks multi-contas) em uma única convenção de artefatos.
- **O que fazer diferente** — definir ground truth/política de ação, versionar artefatos/figuras de avaliação e incluir monitoramento.

Responsabilidade pós-encerramento: não definida no repositório (dono, acesso a dados e ponto de contato pendentes).

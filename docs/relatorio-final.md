# Multi-Account Detector

**Relatório final de 19 de dezembro de 2026**
[Versão em PDF](relatorio-final.pdf) · [Slides em PDF](apresentacoes/multi-account-detector.pdf) · [Apresentação offline](apresentacoes/multi-account-detector.html) · [Critérios de sucesso](criterios-sucesso.md) · [Evidência dos testes](evidencias/pytest.txt)

## Decisão

O detector está pronto para demonstração e revisão técnica local. Na janela de previsão, a CLI classificou **133 contas em risco alto** e sinalizou **97 contextos** para investigação. Uma conta pode aparecer em vários contextos. Somar esses números superestimaria ou confundiria a carga de casos únicos.

A recomendação é manter a triagem sem efeito sobre clientes. Os dez requisitos funcionais têm evidência técnica. **Nenhum dos dez recebeu homologação operacional.** A eficácia contra compartilhamento e multi-contas permanece desconhecida.

## 1. Problema e escopo

O projeto procura distinguir duas situações de interesse para serviços por assinatura. Na primeira, uma conta alterna entre dispositivos e redes. Na segunda, várias contas usam o mesmo contexto. Viagens, famílias e redes corporativas podem produzir padrões semelhantes.

A frente principal desta entrega é a CLI `account_sharing`, que aplica um modelo salvo a uma janela posterior e fornece explicações por conta. A frente `multi_contas` investiga o comportamento de cada tentativa de login. Seus percentis variam conforme o lote. As duas réguas atendem a finalidades diferentes.

## 2. Origem e qualidade

O [RBA Dataset](https://github.com/das-group/rba-dataset) contém atributos sintetizados para pesquisa. O CSV local tem 31.269.264 tentativas de fevereiro de 2020 a fevereiro de 2021. A amostra anterior do repositório tinha datas de 2026. A equipe deve consultar a [correção de procedência](avaliacao.md) antes de comparar versões.

A conversão preservou os 141 eventos marcados como tomada de conta e selecionou outras 24.486 tentativas. Entre os 13.380 identificadores, um concentrou 11.093 tentativas, todas malsucedidas. A latência falta em 95,98% das linhas. A [análise exploratória](analise-exploratoria.md) apresenta os gráficos, as tabelas e os controles de qualidade.

![Número de tentativas e sucessos em cada mês da amostra](imagens/eda/mensal.png)

## 3. Preparação e modelagem

A [preparação](preparacao.md) da CLI considera apenas sucessos válidos e exige dois ou mais por entidade. O contexto combina sub-rede, ASN, localização, dispositivo, sistema e navegador. A troca rápida descreve a proximidade temporal entre eventos. Sem um horário de saída, não há como comprovar sessões simultâneas.

O detector combina Isolation Forest e sinais de diversidade. Para contas, acrescenta K-Means e distância aos núcleos do DBSCAN. A faixa média começa em 47,9520 e a alta em 58,4892, sujeitas às [regras de diversidade](modelagem.md). Um contexto com pelo menos duas contas e score a partir de 55 entra na fila. A execução de previsão reutilizou o mesmo modelo e os mesmos limites.

## 4. Resultado da CLI

| Medida | [Treino](evidencias/treino.json) | [Previsão](evidencias/previsao.json) |
|---|---:|---:|
| Janela em fevereiro de 2021 | 26 a 27 | 27 a 28 |
| Tentativas | 100.000 | 100.000 |
| Sucessos válidos | 30.517 | 29.185 |
| Contas com ao menos um sucesso | 23.322 | 22.481 |
| Contas elegíveis | 4.477 | 4.134 |
| Risco baixo | 3.821 | 3.633 |
| Risco médio | 457 | 368 |
| Risco alto | 199 | 133 |
| Contextos elegíveis | 4.536 | 4.127 |
| Contextos sinalizados | 104 | 97 |

A previsão cobriu 18,39% das contas com algum sucesso. As outras 18.347 tinham histórico insuficiente na janela. O auditor reconciliou entidades e volumes com os eventos de origem e verificou os scores, as ações e os campos explicativos. Os dois lotes terminaram sem alertas técnicos.

### Como interpretar a fila

Na previsão, 3,22% das contas elegíveis atingiram a faixa alta. Essa classificação exige ao menos dois contextos e diversidade de dispositivos ou de redes autônomas. As 368 contas na faixa média também apresentaram diversidade de contextos. A recomendação de autenticação adicional ficou registrada para revisão.

Entre os contextos elegíveis, 2,35% atingiram a regra de suspeita. Uma rede compartilhada pode gerar esse padrão sem violar qualquer política. Por isso a revisão deve verificar o vínculo entre contas antes de iniciar uma ação comercial.

## 5. Experimento por tentativa

A matriz de 580 atributos alimentou o experimento por login. O K-Means selecionou cinco grupos e alcançou silhueta de 0,055. A correspondência com tomada de conta foi baixa, com ARI de −0,0011 e AMI de 0,0021. O score combinado atingiu AUC de 0,851 e AP de 0,039 na mesma amostra usada no ajuste. A proporção de positivos foi de 0,573%.

| Faixa | Tentativas | Tomadas de conta marcadas |
|---|---:|---:|
| Verde, abaixo de 40 | 9.187 | 2 |
| Amarela, de 40 a 70 | 9.661 | 29 |
| Vermelha, acima de 70 | 5.779 | 110 |

O corte vermelho capturou 78,01% das marcações com precisão de 1,90%. Considerando só sucessos após a pontuação, a precisão foi 7,21%. A diferença demonstra a influência da composição da amostra. De dezembro de 2020 em diante não houve marcações positivas, o que impede calcular AUC nesse período isolado. [Cortes e análise de sensibilidade](avaliacao.md).

## 6. Entrega e manutenção

Os sete notebooks executaram sem erros. A simulação final gerou uma fila de 3.000 tentativas fictícias. Em 19/12/2026, o comando `uv run python -m pytest -q` registrou **29 testes aprovados em 20,93 s** e 2.147 avisos de descontinuação na interação entre joblib e NumPy. A [saída registrada](evidencias/pytest.txt) preserva os avisos. A próxima atualização das dependências deve verificar a leitura dos dois modelos.

As versões de referência estão em `models/rba-v1/` e `reports/rba-v1/`. A tabela processada foi compactada sem perda. O [manifesto SHA-256](evidencias/SHA256SUMS.txt) permite conferir os arquivos. Os dados brutos completos e as saídas individuais da CLI permanecem locais.

A [rotina de operação](implementacao.md) verifica cada lote e registra falhas e desvios. A proposta prevê previsão diária e geração mensal de candidato, sem promoção automática. Não há implantação nem plantão ativo.

## 7. Condições para uso no produto

Produto e Segurança precisam definir o que constitui abuso, os custos de erro e a capacidade de revisão. A validação requer logs atuais autorizados e casos positivos e negativos confirmados, inclusive entre os não sinalizados. O avaliador já separa contas, contextos e logins. A calibração e a avaliação final devem ocorrer em janelas distintas.

Antes de qualquer ação sobre clientes, a área responsável deve aprovar as regras de MFA, bloqueio e assento extra, indicar o canal de contestação e registrar quem decide sobre erros. Até lá, a saída é uma lista de investigação.

## Referência

Wiefling, Jørgensen, Thunem e Lo Iacono (2022). [Pump Up Password Security! Evaluating and Enhancing Risk-Based Authentication on a Real-World Large-Scale Online Service](https://doi.org/10.1145/3546069). Dados derivados sob [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Origem, alterações e reprodução](fonte-dados.md).

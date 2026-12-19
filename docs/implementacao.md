# Implementação e operação

A CLI produz arquivos locais para análise humana. O projeto não está ligado a um sistema de autenticação. Os modelos RBA desta entrega são exclusivos para pesquisa.

## Repetir o ensaio monitorado

Com as [janelas extraídas](fonte-dados.md), execute na raiz do projeto. Cada diretório de saída deve ser novo para preservar a execução anterior.

```bash
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
uv run python -m src.operacao.lote data/external/treino.csv reports/ensaio/treino --candidato
uv run python -m src.operacao.lote data/external/previsao.csv reports/ensaio/previsao \
  --modelo reports/ensaio/treino/candidato.joblib \
  --referencia reports/ensaio/treino/auditoria.json
```

O primeiro comando treina um candidato. O segundo confere a identidade do modelo contra uma referência confiável antes da carga, aplica o modelo e compara as saídas com os eventos de entrada. Só carregue arquivos joblib de procedência conhecida em ambiente compatível. Um hash não autentica o autor.

## Monitoramento por lote

| Controle | Condição de alerta proposta | Resposta |
|---|---|---|
| Execução e contrato | Erro de leitura, versão divergente, saída vazia ou quebra de regra | Reter a publicação e investigar a etapa |
| Volumes | Eventos, sucessos, contas ou contextos fora de 50% a 150% da referência | Verificar atraso, duplicidade e duração da janela |
| Distribuição | Variação absoluta superior a 5 pontos percentuais em risco alto ou suspeitas | Revisar mudança de público e amostrar erros |
| Qualidade | Mesma tolerância para RTT ausente e sub-rede desconhecida | Verificar origem e normalização |
| Integridade temporal | Previsão começa até o fim do treino ou limiares mudam | Separar janelas e conferir versão |

Os limites são parâmetros de ensaio. As comparações exigem janelas de referência com volumetria comparável. Em cada execução, `estado.json` registra horário UTC e código. O sucesso retorna 0. Desvios retornam 3 e falhas retornam 2. Ambos escrevem no fluxo de erro e geram `ALERTA.json` quando o diretório é gravável. O agendador deve também observar a ausência de execução e falhas de inicialização.

Se houver falha, não consumir a nova fila. Manter a última versão aprovada apenas como referência, corrigir a origem, reprocessar em nova pasta e arquivar o diagnóstico. A triagem não altera sessões nem dispara mensagens externas.

## Frequência e retreinamento propostos

O arquivo `ops/crontab.exemplo` contém as duas entradas de agendamento. O script `ops/lote.sh` aceita `prever` e `treinar`. Um agendador Linux configurado em UTC, com `uv` disponível e diretório de trabalho na raiz, pode invocar os comandos abaixo. O agendamento permanece desativado até existir uma fonte autorizada, referência aprovada e contato operacional.

| Horário UTC | Comando | Entrada e saída |
|---|---|---|
| Diariamente às 03h | `ops/lote.sh prever` | CSV do dia anterior em `data/external/diario/AAAA-MM-DD.csv`. Lê o modelo ativo e a auditoria em `models/ativo/`. Grava em `reports/operacao/`. |
| Dia 1 às 05h | `ops/lote.sh treinar` | Janela histórica encerrada no dia anterior em `data/external/historico/AAAA-MM-DD.csv`. Grava somente em `reports/candidatos/`. |

Revisar os desvios semanalmente. Antes de promover qualquer candidato, medir os erros na janela reservada, comparar com o modelo ativo e obter aprovação de Produto e Segurança. Manter o modelo anterior com sua auditoria para reversão. Sem aprovação, preservar a versão ativa. O modelo acadêmico não deve ocupar o diretório ativo.

## Responsabilidades e política proposta

Engenharia de Dados investigaria cargas e falhas. Segurança revisaria os alertas e contestações. Produto aprovaria eventual MFA e a oferta de assento. A organização ainda precisa designar responsáveis e canal de plantão. Os códigos de ação são sugestões para análise, sem autorização de bloqueio, cobrança, oferta ou desafio automático.

## Encerramento

O [relatório final](relatorio-final.md) e a [apresentação](apresentacoes/multi-account-detector.html) consolidam a entrega. A maior correção foi verificar as datas e a procedência da amostra antes de interpretar as métricas. Em novas versões, conferir a origem e definir os desfechos de revisão antes do treino.

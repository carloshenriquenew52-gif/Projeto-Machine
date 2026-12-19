# Avaliação dos resultados

## O que foi medido

Na segunda janela da CLI, 133 de 4.134 contas elegíveis ficaram em risco alto (3,22%). Entre os 4.127 contextos, 97 atingiram a regra de revisão (2,35%). Esses números medem a carga de triagem. Faltam desfechos independentes para contar acertos ou erros de compartilhamento e multi-contas.

## Correção da origem

A amostra presente na revisão `8756f1a` contém identificadores com prefixo `ACC_` e datas de novembro de 2026. O arquivo RBA usado aqui termina em fevereiro de 2021. O hash SHA-256 da amostra anterior é `0e86fad3f5f4707a60ff029151569d2ae843ae476ccce2989415b6a1ee0e7959`. A AUC de 0,779 e a precisão média (AP) de 0,033 permanecem como registro histórico da execução anterior.

A nova versão regenerou a amostra do [arquivo oficial](fonte-dados.md), alinhou a codificação de categorias entre treino e inferência, corrigiu a correspondência entre núcleos do DBSCAN e linhas de treino e unificou a regra do score 40. O desenho de amostragem dos modelos também mudou. As métricas das duas execuções não permitem atribuir uma melhora ao modelo.

## Avaliação indireta por login

Os 141 positivos em 24.627 tentativas (0,573%) representam tomada de conta. A avaliação usa a própria amostra de ajuste, enriquecida com positivos. A AUC foi **0,851** e a AP foi **0,039**. O ARI de −0,0011 e a AMI de 0,0021 mostram pouca correspondência entre os cinco grupos do K-Means e o indicador. A AP resume a curva de precisão e revocação. Ela difere da precisão em um corte fixo.

| Corte por login | Alertas | Positivos encontrados | Precisão | Revocação |
|---|---:|---:|---:|---:|
| ≥ 40 | 15.440 | 139 | 0,90% | 98,58% |
| > 70 | 5.779 | 110 | 1,90% | 78,01% |
| > 80 | 3.165 | 77 | 2,43% | 54,61% |
| > 90 | 477 | 26 | 5,45% | 18,44% |

No corte acima de 70 há 5.669 alertas sem a marca de tomada de conta e 31 positivos fora da fila. Elevar o corte para 80 reduz a fila em 2.614 tentativas e deixa de capturar 33 positivos. Esses resultados não permitem escolher a política de MFA.

[Seis cortes e matrizes de confusão](evidencias/cortes_proxy.csv) · [Métricas completas](evidencias/metricas_avaliacao_multi_contas.json)

### Efeito da seleção

Recalculamos as métricas sem alterar os scores já produzidos. O filtro muda tanto a proporção de positivos quanto a dificuldade da comparação.

| Recorte | Eventos | Positivos | AUC | AP | Precisão acima de 70 |
|---|---:|---:|---:|---:|---:|
| Amostra completa | 24.627 | 141 | 0,851 | 0,039 | 1,90% |
| Sem o identificador mais frequente | 13.534 | 141 | 0,914 | 0,137 | 5,81% |
| Apenas sucessos | 9.904 | 140 | 0,909 | 0,172 | 7,21% |

A [tabela de sensibilidade](evidencias/sensibilidade.csv) evidencia a dependência da composição da amostra. A reamostragem do notebook 04 examina variação dentro desses dados, sem testar generalização futura.

## Validação com casos confirmados

1. Definir a conduta proibida para cada alvo e a janela de observação. Separar treino, calibração e teste no tempo. Preservar grupos de contas relacionadas quando houver risco de vazamento.
2. Sortear revisões entre alertas e não alertas. Registrar evidência independente do score. Tratar viagens, redes corporativas, CGNAT e dispositivos familiares como cenários de revisão. Excluir inconclusivos da métrica e divulgar sua quantidade. Se o desenho for estratificado, apresentar cada estrato separadamente ou ponderar pelas probabilidades de inclusão.
3. Criar um CSV privado por unidade de análise. Incluir a chave, o alvo binário (1 confirmado, 0 descartado), `revisor`, `evidencia` e `sha256_previsoes` com o SHA-256 do arquivo exato pontuado. Preservar IDs como texto. Não copiar o indicador indireto para o alvo.
4. Ajustar cortes apenas na calibração segundo capacidade de revisão e custos de erro aprovados. Congelar a regra e avaliar na janela de teste. Registrar versão, período, cobertura e decisão.

| Visão | Chave | Alvo | Previsões |
|---|---|---|---|
| contas | `User ID` | `compartilhamento_confirmado` | `accounts.csv` |
| contextos | `full_context_id` | `multi_contas_confirmado` | `contexts.csv` |
| logins | `event_id` | `multi_contas_confirmado` | CSV com `score_risco` e `kmeans_cluster` do lote independente |

```bash
uv run python -m src.operacao.validar contas reports/previsao/accounts.csv data/external/casos_contas.csv
uv run python -m src.operacao.validar contextos reports/previsao/contexts.csv data/external/casos_contextos.csv
uv run python -m src.operacao.validar logins reports/logins.csv data/external/casos_logins.csv
```

O avaliador exige ambas as classes e rejeita duplicatas, chaves sem previsão e divergências de hash. Calcula AUC, AP, ARI, AMI e matrizes por regra. Apenas as linhas revisadas entram nas métricas, sem transformar ausências em negativos. A autenticidade das evidências depende da revisão humana. Não há casos do produto nesta entrega.

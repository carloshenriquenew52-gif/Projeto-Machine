# Análise exploratória

Os notebooks 00, 01 e 02 de ajustes analisam a amostra convertida do RBA. O [dicionário](tabelas/eda/dicionario.csv) registra tipo, significado, cardinalidade e ausências nos 19 campos. Os [seis controles de qualidade](tabelas/eda/qualidade.csv) passaram. A execução preservou 24.627 eventos e 13.380 identificadores de conta.

## O que a amostra permite observar

Um único identificador concentra **11.093 tentativas, todas malsucedidas**. O segundo mais frequente tem 58. Isso explica por que a diversidade de contextos por conta pode refletir falhas de login. A CLI filtra sucessos antes de agregar. Os notebooks conservam falhas, e a [avaliação](avaliacao.md) mede o efeito dessa escolha.

Em 382 eventos, o mesmo contexto de dispositivo e IP aparece com mais de uma conta. Desses, 194 tiveram sucesso. O [cruzamento entre conta, contexto e resultado](tabelas/eda/contextos.csv) conta eventos. Um contexto pode aparecer várias vezes. A CLI usa uma definição mais ampla de contexto, com sub-rede e localização.

## Ausências e latência

![Percentual de ausências por campo](imagens/eda/ausencias.png)

[Dados do gráfico de ausências](tabelas/eda/ausencias.csv)

Apenas 989 eventos têm latência. Entre eles, a mediana foi 546 ms e o percentil 95 foi 1.162,2 ms. O limite superior de Tukey, terceiro quartil mais 1,5 intervalo interquartil, foi 988,5 ms. Os 83 valores acima dele permanecem na amostra. Eliminar linhas sem latência descartaria 95,98% dos registros. Região e cidade faltam em cerca de 45%. Consulte a [tabela de latência](tabelas/eda/latencia.csv).

## Dispositivo e sucesso

![Porcentagem de logins bem-sucedidos em cada categoria de dispositivo](imagens/eda/dispositivos.png)

[Contagens e taxas por dispositivo](tabelas/eda/dispositivos.csv)

Houve 6.056 sucessos em 15.442 tentativas móveis (39,22%) e 3.485 em 6.320 tentativas de desktop (55,14%). As 1.607 tentativas classificadas como bot falharam. A seleção de eventos e a concentração de falhas impedem atribuir essas diferenças ao dispositivo.

## Variação mensal

![Tentativas e sucessos mensais da amostra](imagens/eda/mensal.png)

[Volumes mensais e marcações de tomada de conta](tabelas/eda/mensal.csv)

De outubro a dezembro de 2020, as tentativas passaram de 1.825 para 2.561 enquanto os sucessos caíram de 788 para 737. De dezembro de 2020 a fevereiro de 2021 não há marcações positivas de tomada de conta. Nesse intervalo, uma AUC temporal para o indicador seria indefinida.

## Reprodução

Execute `uv run invoke notebooks` na raiz. A etapa 01 salva os PNG em `reports/figures/eda/`, copia as figuras para o site e exporta as tabelas em `docs/tabelas/eda/` com ponto e vírgula como separador e vírgula decimal. A etapa 02 de ajustes verifica a amostra antes da preparação.

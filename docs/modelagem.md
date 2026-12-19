# Modelagem dos dados

## Frente principal por conta e contexto

O detector `account_sharing` ajusta dois modelos independentes. Ambos aplicam `log1p` às contagens selecionadas e à dispersão de latência, usam escala robusta e combinam sinais normalizados entre zero e um. O score final vai de 0 a 100 e indica prioridade de revisão.

| Unidade | Atributos de destaque | Composição do score |
|---|---|---|
| Conta | Diversidade de rede e dispositivo, entropia de contextos, alternância, dispersão de horário e latência | 45% Isolation Forest, 20% posição do grupo K-Means, 15% isolamento no DBSCAN, 10% entropia e 10% trocas rápidas |
| Contexto | Número e concentração de usuários, alternância de contas, volume e dispersão de latência | 45% Isolation Forest, 35% diversidade de usuários e 20% trocas rápidas |

O treino usa semente 42 e até três grupos por visão. O Isolation Forest usa 200 árvores para contas e 150 para contextos. A PCA fornece as projeções. Para contas, o DBSCAN usa até quatro componentes, raio 0,85 e mínimo de 20 observações. Na previsão, o modelo mede a distância ao núcleo mais próximo do treino sem reajustar grupos ou escalas.

A silhueta de treino, calculada sobre até 2.000 entidades, foi 0,576 para contas e 0,648 para contextos. Ela descreve a separação interna dos grupos. A [avaliação](avaliacao.md) distingue separação, volume de revisão e eficácia.

### Regras da CLI

- A faixa alta exige score a partir do percentil 95, pelo menos dois contextos e dois dispositivos ou dois ASNs. O percentil observado foi 58,4892.
- A faixa média exige pelo menos dois contextos e score a partir do percentil 85 (47,9520), após excluir a faixa alta. As demais contas ficam na faixa baixa.
- A sinalização por contexto exige duas ou mais contas distintas e score de pelo menos 55.

Os CSVs guardam os valores completos. A classificação usa os limiares sem arredondamento.

## Experimento complementar por login

Os notebooks padronizam a matriz de 580 atributos. O K-Means compara de 2 a 10 grupos em uma subamostra fixa de 4.000 tentativas para a silhueta. Para k igual a 2, apenas um grupo apareceu no recorte e a métrica ficou indefinida. A maior silhueta amostral foi 0,0576, com cinco grupos. A silhueta completa foi 0,0551.

Para limitar o uso de memória, o DBSCAN foi ajustado em 5.000 tentativas com semente 42. O raio de 10,309 corresponde ao percentil 95 da distância média aos quatro vizinhos mais próximos. A inferência consulta os índices originais dos núcleos e encontrou 38 grupos e 10,42% de ruído. O Isolation Forest usou 300 árvores e contaminação de 5%.

O score soma percentis de isolamento (50%), distância ao centro do grupo com mais contas por contexto em média (30%) e raridade do grupo de densidade (20%). Quanto maior a distância a esse centro, maior a contribuição. A escolha do grupo de referência e os percentis dependem do lote. Um mesmo login pode mudar de faixa em outro lote. Essa limitação favorece o uso da CLI para comparar janelas.

A faixa verde cobre scores menores que 40, a amarela inclui 40 e 70 e a vermelha exige mais de 70. Os valores são experimentais. O notebook 05 simula 3.000 tentativas para verificar a geração da fila.

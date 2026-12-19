# Preparação dos dados

## CLI principal

A CLI lê CSV ou ZIP de um CSV, preserva o identificador da conta como texto e interpreta horários sem fuso como UTC. Retém sucessos com data e identificador válidos. Cada janela é autônoma.

| Etapa | Regra | Consequência |
|---|---|---|
| Normalização | Categorias vazias ou com hífen recebem `unknown`. RTT negativo ou não finito vira ausente. | Mantém eventos com medições parciais. |
| Rede | Converte IP para sub-rede IPv4 /24 ou IPv6 /64. Normaliza o ASN. | Reduz variações dentro da mesma rede. |
| Assinatura | Combina dispositivo, sistema, navegador, país, região, cidade, ASN e sub-rede. | Cria a chave de contexto usada na agregação. |
| Transições | Ordena por entidade e horário e conta mudanças em até 60 minutos por conta ou 30 por contexto. | Mede alternância. A base não informa fim de sessão. |
| Elegibilidade | Exige pelo menos dois sucessos por entidade. | Evita calcular dispersão com uma única observação. |

O treinamento precisa de pelo menos duas contas e dois contextos elegíveis. A CLI ignora os indicadores de ataque e de tomada de conta.

## Experimento por login

O notebook 02_prep chama as funções de `src/data/prepare.py`. Preserva tentativas falhas, calcula horário e dia da semana, junta dispositivo e IP e conta contas por contexto e contextos por conta. A codificação binária inclui todas as categorias de dispositivo, país e região. As categorias ausentes recebem `unknown`.

A tabela preparada tem 24.627 linhas e 590 colunas. O modelo seleciona oito variáveis numéricas e as colunas binárias por prefixo. Identificadores e rótulos ficam fora da matriz. A transformação reaplica medianas e escalas do treino e preenche com zero as categorias que faltam no novo lote.

O [perfil de qualidade](analise-exploratoria.md) registra as verificações de entrada. A cópia compactada em `data/processed/dados_preparados.csv.gz` reproduz o CSV desta versão. A preparação isolada pode ser refeita com `uv run python -m src.data.prepare`.

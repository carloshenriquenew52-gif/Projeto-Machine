# Entendimento dos dados

Esta página responde a três perguntas sobre o conjunto de dados: **o que existe**, **em que
qualidade** e **o que isso impede ou permite** dentro dos objetivos do projeto.

!!! tip "Como preencher esta página"
    Preencha depois de [Fonte dos dados](fonte-dados.md) e antes de
    [Preparação dos dados](preparacao.md): aqui você descreve o que encontrou, lá você
    descreve o que fez a respeito.

    Regras práticas:

    - descreva o **grão** antes de qualquer outra coisa — quase todo erro de análise nasce
      de somar coisas em grãos diferentes;
    - agrupe as colunas por **dimensão de negócio**, não em ordem alfabética: é assim que
      quem conhece o negócio procura;
    - confronte os dados com os [critérios de sucesso](criterios-sucesso.md) e diga, para
      cada requisito, se ele está **atendido, parcial ou inviável**;
    - registre cada achado de qualidade com a **consequência para a análise**, não apenas a
      constatação ("a coluna X tem 30% de nulo" → "por isso a distribuição de X é calculada
      sobre a base com informação");
    - o que não puder ser resolvido com dado disponível vira **limitação declarada**, não
      um objetivo silenciosamente reduzido.

## Dados iniciais

<span style="color:red">**Indique de onde vieram os dados analisados aqui e em qual
notebook está a apuração desta página.**</span>

## Descrição dos dados

### Grão

Cada linha é um(a) **&lt;grão do registro&gt;** (`coluna_identificadora`).

A tabela é **achatada** (um registro por evento de login) e embute dimensões de identidade, tempo, rede, geolocalização, dispositivo/navegador e desempenho de rede. O pipeline deriva ainda `subnet`, `device_fingerprint`, `full_context_id` e `login_hour` para suportar as agregações por conta e por contexto.

### Grupos de colunas

| Dimensão | Exemplos de colunas |
|:---|:---|
| &lt;Dimensão de negócio&gt; | `coluna_a`, `coluna_b`, `coluna_c` |
| &lt;Dimensão de negócio&gt; | `coluna_d`, `coluna_e` |
| Métricas | `metrica_a`, `metrica_b` |

### Cobertura frente aos critérios de sucesso

| Requisito | Situação |
|:---|:---|
| &lt;Requisito vindo dos critérios de sucesso&gt; | **atendida** — &lt;com que dado&gt; |
| &lt;Requisito vindo dos critérios de sucesso&gt; | **parcial** — &lt;o que falta&gt; |
| &lt;Requisito vindo dos critérios de sucesso&gt; | **inviável** — &lt;por quê&gt; |

## Qualidade dos dados

### Valores sentinela

Muitos sistemas de origem não gravam nulo: a ausência de informação vira uma categoria de
texto ou um código negativo. Sem tratamento, essas sentinelas aparecem nas distribuições
como se fossem valores reais.

| Sentinela | Significado |
|:---|:---|
| `<valor sentinela>` | &lt;o que representa na origem&gt; |
| `<valor sentinela>` | &lt;o que representa na origem&gt; |

Regras implementadas em `src/model/account_sharing/features.py` (`prepare_events`): categóricas vazias/`"-"` viram `unknown`; `ASN` não numérico/ausente vira `unknown`; `Login Successful` é normalizado por string (`true/1/1.0`); datas inválidas e IDs ausentes são descartados; `Round-Trip Time [ms]` não numérico/negativo/infinito vira `NaN` (e o desvio usa 0 quando ausente). Exceção deliberada: `unknown` é **preservado** como categoria (não removido) para não perder o evento.

### Achados que mudam a análise

Registre aqui o que foi descoberto na exploração e que **altera alguma decisão** adiante.

??? note "O que costuma aparecer nesta seção"
    - **coluna quase certa**: existem duas colunas parecidas e a informação útil está na
      menos óbvia;
    - **sujeira de formatação**: espaços de preenchimento, caixa inconsistente ou acentuação
      que fragmentam a mesma categoria em várias;
    - **preenchimento descontínuo**: a coluna deixa de ser alimentada em parte da série;
    - **ausência estrutural, não aleatória**: o campo falta justamente em um subconjunto
      (um canal, um período, um tipo de cliente) — descartar essas linhas enviesa o retrato;
    - **valores extremos legítimos**: outliers que são reais e não podem ser removidos de
      somas, mas distorcem médias.

1. **Rótulos de ataque/takeover não são usados** (`Is Attack IP`, `Is Account Takeover` são ignorados) — a detecção é não supervisionada; o resultado é score de anomalia relativa, não classificação supervisionada de fraude.
2. **Não há fim de sessão no log** — "troca rápida" é calculada por proximidade de `Login Timestamp` (proxy de alternância), não prova de sessões simultâneas ou de pessoas diferentes.
3. **Entidades com pouco histórico são excluídas** (conta/contexto com < 2 logins bem-sucedidos) — o score só é calculado onde há evidência mínima; amostras pequenas (`--rows`/janela curta) reduzem a cobertura.

## Dimensões-chave

Use esta seção para detalhar uma dimensão que exigiu tratamento próprio — porque não existia
na origem, porque foi derivada, ou porque sustenta sozinha um critério de aceite.

Dimensão-chave: **contexto completo de acesso** (`full_context_id`), usada para medir diversidade de uso por conta e para agrupar eventos por contexto na visão de multi-conta. Ela é derivada deterministicamente em `prepare_events` como assinatura JSON de `device_fingerprint + Country + Region + City + ASN + subnet` (evita ambiguidade de concatenação). A `device_fingerprint` é assinatura JSON de `Device Type + OS Name and Version + Browser Name and Version`; `subnet` normaliza IP para `/24` (IPv4) ou `/64` (IPv6).

| Valor | Descrição | Regra de derivação |
|:---|:---|:---|
| `<valor>` | &lt;o que significa&gt; | &lt;condição que o produz&gt; |
| `<valor>` | &lt;o que significa&gt; | &lt;condição que o produz&gt; |

## Limitações

O que os dados **não** permitem responder, com o impacto em cada objetivo afetado.

- **Sem rótulo real de abuso/compartilhamento**: impede medir precisão/recall e calibrar probabilidade; afeta validação dos Objetivos 1–2 (score é apenas indicador relativo). Ver pendências em [critérios de sucesso](criterios-sucesso.md).
- **Sem identificador de dispositivo físico e sem fim de sessão**: fingerprint e trocas rápidas são proxies; pode confundir dispositivo compartilhado legítimo ou sessões sequenciais. Afeta interpretação dos Objetivos 1–2.
- **NAT/VPN/CGNAT/viagem**: podem inflar diversidade de rede/geo; o modelo mitiga usando contexto completo, mas falsos alertas são possíveis. Afeta Objetivos 1–2.
- **Janela observada é a do input (sem acúmulo entre execuções; `--rows` pode truncar histórico)**: afeta comparabilidade temporal e cobertura das entidades. Afeta Objetivos 1–3.

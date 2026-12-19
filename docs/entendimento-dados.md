# Entendimento dos dados

## Dados iniciais

Dados de origem: RBA Dataset (`das-group/rba-dataset`). O repositório agora inclui uma **amostra convertida versionada** em `data/raw/mmorpg_tibia_rba_multiaccount.csv` (24.627 eventos, 19 colunas), gerada por `src/data/convert_rba.py` (determinística; preserva todos os `Is Account Takeover`). O RBA bruto (esquema original) permanece de uso local para a CLI `account_sharing` (`data/external/`, não versionado).

Apuração/evidências:
- `notebooks/02_prep.ipynb` (preparação, executado), `03-modelagem-multi-contas.ipynb`, `04-avaliacao-multi-contas.ipynb`, `05-implantacao-multi-contas.ipynb` (executados, com saídas).
- Código: `src/data/convert_rba.py`, `src/data/prepare.py`, `src/model/multi_contas.py`, `src/model/account_sharing/features.py`.
- Testes: `tests/test_multi_contas.py`, `tests/test_account_sharing.py`.

## Descrição dos dados

### Grão

Cada linha é um **evento de login** (`User ID`, `Login Timestamp`).

A tabela é **achatada** (um registro por evento de login) e embute dimensões de identidade, tempo, rede, geolocalização, dispositivo/navegador e desempenho de rede. O pipeline deriva ainda `subnet`, `device_fingerprint`, `full_context_id` e `login_hour` para suportar as agregações por conta e por contexto.

### Grupos de colunas

| Dimensão | Exemplos de colunas |
|:---|:---|
| Identidade / tempo | `User ID`, `Login Timestamp`, `Login Successful`, `login_hour` (derivada) |
| Rede | `IP Address`, `ASN`, `subnet` (derivada), `Round-Trip Time [ms]` |
| Geolocalização | `Country`, `Region`, `City` |
| Dispositivo / navegador | `Device Type`, `OS Name and Version`, `Browser Name and Version`, `device_fingerprint` (derivada) |
| Contexto derivado | `full_context_id` (derivada) |
| Rótulos (ignorados pelo modelo) | `Is Attack IP`, `Is Account Takeover` |

### Contrato da CLI

O leitor exige `User ID`, `Login Timestamp`, `Login Successful`, `IP Address`, `ASN`, `Country`, `Region`, `City`, `Device Type`, `OS Name and Version` e `Browser Name and Version`. A latência é opcional.

A [análise exploratória](analise-exploratoria.md) quantifica ausências, concentração por identificador e variação temporal. O [dicionário](tabelas/eda/dicionario.csv) descreve a amostra convertida. As marcações de tomada de conta e a heurística de IP compartilhado permanecem fora da matriz de treino.

## Dimensões-chave

Dimensão-chave: **contexto completo de acesso** (`full_context_id`), usada para medir diversidade de uso por conta e para agrupar eventos por contexto na visão de multi-conta. Ela é derivada deterministicamente em `prepare_events` como assinatura JSON de `device_fingerprint + Country + Region + City + ASN + subnet` (evita ambiguidade de concatenação). A `device_fingerprint` é assinatura JSON de `Device Type + OS Name and Version + Browser Name and Version`; `subnet` normaliza IP para `/24` (IPv4) ou `/64` (IPv6).

| Valor | Descrição | Regra de derivação |
|:---|:---|:---|
| `subnet` | Rede aproximada do IP (granularidade de rede) | IPv4 → `/24`; IPv6 → `/64`; IP inválido → `unknown`. |
| `device_fingerprint` | Assinatura do dispositivo/navegador | JSON determinístico de `[Device Type, OS Name and Version, Browser Name and Version]`. |
| `full_context_id` | Contexto completo de acesso (unidade da visão multi-conta) | JSON determinístico de `[device_fingerprint, Country, Region, City, ASN, subnet]`. |

## Limitações

O que os dados **não** permitem responder, com o impacto em cada objetivo afetado.

- **Sem rótulo real de abuso/compartilhamento**: impede medir precisão/recall e calibrar probabilidade; afeta validação dos Objetivos 1–2 (score é apenas indicador relativo). Ver pendências em [critérios de sucesso](criterios-sucesso.md).
- **Sem identificador de dispositivo físico e sem fim de sessão**: fingerprint e trocas rápidas são proxies; pode confundir dispositivo compartilhado legítimo ou sessões sequenciais. Afeta interpretação dos Objetivos 1–2.
- **NAT/VPN/CGNAT/viagem**: podem inflar diversidade de rede/geo; o modelo mitiga usando contexto completo, mas falsos alertas são possíveis. Afeta Objetivos 1–2.
- **Janela observada é a do input (sem acúmulo entre execuções; `--rows` pode truncar histórico)**: afeta comparabilidade temporal e cobertura das entidades. Afeta Objetivos 1–3.

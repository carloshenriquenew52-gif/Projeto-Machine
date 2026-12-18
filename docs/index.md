# Multi-Account Detector

## Introdução

Este projeto aplica aprendizado de máquina não supervisionado para detectar **compartilhamento de contas** (*account sharing*: 1 conta → múltiplos contextos) e **multi-contas** (*multi-accounting*: 1 contexto → múltiplas contas) em plataformas SaaS. A análise combina sinais de rede/geolocalização, *fingerprint* de dispositivo e comportamento temporal a partir de logs de autenticação do RBA Dataset, gerando score de risco e ação recomendada (inspiração: estratégia de *Paid Sharing* da Netflix).

## Dados do projeto

Fonte pública: [RBA Dataset (das-group/rba-dataset)](https://github.com/das-group/rba-dataset). O projeto possui duas frentes com esquemas diferentes:

- **CLI ccount_sharing**: lê CSV/ZIP RBA bruto (armazenado localmente em data/external/, não versionado) e gera score por conta/contexto.
- **Frente notebook/multi-contas**: usa a amostra convertida versionada data/raw/mmorpg_tibia_rba_multiaccount.csv (24.627 eventos, 19 colunas), gerada por src/data/convert_rba.py.

Campos principais: identificador/tempo (User ID/ccount_id, Login Timestamp/login_timestamp), IP/ASN, país/região/cidade, dispositivo/SO/navegador, RTT e rótulos/proxies (Is Account Takeover / is_multi_account, is_shared_ip_legit quando presentes na amostra convertida).
### Levantamento inicial

!!! info "Tipo do projeto"
    - [ ] Análise exploratória
    - [ ] Modelo preditivo
    - [ ] Modelo de classificação
    - [x] Modelo de agrupamento
    - [x] Detecção de anomalias

### Nível de acesso

!!! warning "Confidencialidade"
    - [x] Público
    - [ ] Interno (toda a organização)
    - [ ] Restrito (apenas a área requisitante)

### Objetivos de negócio

!!! quote ""
    Identificar, de forma explicável e não supervisionada, contas com indício de compartilhamento e contextos com indício de multi-conta, priorizando revisão por risco (score 0–100) e apoiando ações de produto/segurança (permitir, exigir MFA/step-up ou revisar oferta de assento extra/abuso), sem depender apenas do IP.

## Sobre o projeto

### Histórico do documento

| Data | Versão | Descrição | Autor |
| :--- | :--- | :--- | :--- |
| 18/12/2026 | 1.7 | Mais preenchimento de documentação | Aureliano Claudio |
| 18/12/2026 | 1.6 | Merge da frente multi-contas (multi-contas-modelagem) e consolidação da documentação | Aureliano Claudio |
| 17/12/2026 | 1.5 | Frente multi-contas: conversor RBA, modelos executados (K-Means/IF/DBSCAN/score) e remoção da cadeia AIT-ADS antiga | Pedro Gabriel Carvalho Fernandes |
| 12/12/2026 | 1.4 | Adições nas páginas de documentação | Aureliano Claudio |
| 11/12/2026 | 1.3 | Início do preenchimento da documentação e ajustes do index | Aureliano Claudio |
| 11/12/2026 | 1.2 | Implementação do detector ccount_sharing (modelo + CLI batch) e merge da PR #1 | Pedro Gabriel Carvalho Fernandes |
| 11/12/2026 | 1.1 | Frente 1: preparação de dados e engenharia de features | Carlos Henrique Alves Freitas |
| 02/12/2026 | 1.0 | Estrutura inicial do projeto e etapas CRISP-DM (dados/modelagem/avaliação/implantação) | Aislan Freitas |
### Dados do solicitante

Não há solicitante/área requisitante formal registrado no repositório (projeto acadêmico/técnico baseado em dataset público RBA).

| Item | Valor |
|:---|:---|
| Solicitante/área | Não definido (em aberto) |
| Contato | Não definido (em aberto) |
### Dados da equipe técnica

| Nome               | Cargo / Função        | E-mail            |
| :----------------- | :-------------------- | :---------------- |
| Ian de Siqueira Vasconcelos | Analista de Negócios  | iansiqueiravasconcelos@gmail.com |
| Aureliano Claudio de Queiroz Sousa | Documentação | aurelianoclaudio29@gmail.com |
| Pedro Gabriel Carvalho Fernandes | Cientista de Dados | pmas98@hotmail.com |
| Carlos Henrique Alves Freitas | Cientista de Dados | carloshenriquenew52@gmail.com |
# Multi-Account Detector

## Introdução

Este projeto aplica aprendizado de máquina não supervisionado para detectar **compartilhamento de contas** (*account sharing*: 1 conta → múltiplos contextos) e **multi-contas** (*multi-accounting*: 1 contexto → múltiplas contas) em plataformas SaaS. A análise combina sinais de rede/geolocalização, *fingerprint* de dispositivo e comportamento temporal a partir de logs de autenticação do RBA Dataset, gerando score de risco e ação recomendada (inspiração: estratégia de *Paid Sharing* da Netflix).

## Dados do projeto

Fonte pública: [RBA Dataset (`das-group/rba-dataset`)](https://github.com/das-group/rba-dataset), com eventos de login em CSV/ZIP (armazenados localmente em `data/external/`, não versionados). O pipeline usa apenas logins bem-sucedidos e campos como `User ID`, `Login Timestamp`, IP/ASN, país/região/cidade, tipo de dispositivo, SO/navegador e `Round-Trip Time [ms]` (opcional), derivando contexto de rede/dispositivo para as duas visões (conta e contexto).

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

| Data       | Versão | Descrição                   | Autor         |
| :--------- | :----- | :-------------------------- | :------------ |
| 12/12/2026 | 1.3    | Adições nas páginas de documentação | Aureliano Claudio |
| 11/12/2026 | 1.2    | Começo do preenchimento da documentação | Aureliano Claudio |
| 11/12/2026 | 1.1    | add account sharing detection model and batch CLI | Pedro Gabriel |
| 11/12/2026 | 1.0    | Versão inicial do documento | Carlos Henrique |

### Dados do solicitante

``` mermaid
flowchart TD
    id1[Área de negócio] --o id2[Setor requisitante]
```

| Nome                      | Cargo / Função | E-mail            |
| :------------------------ | :------------- | :---------------- |
| Especialista de negócio 1 | Função 1       | email@exemplo.com |
| Especialista de negócio 2 | Função 2       | email@exemplo.com |

### Dados da equipe técnica

| Nome               | Cargo / Função        | E-mail            |
| :----------------- | :-------------------- | :---------------- |
| Ian de Siqueira Vasconcelos | Analista de Negócios  | iansiqueiravasconcelos@gmail.com |
| Aureliano Claudio de Queiroz Sousa | Documentação | aurelianoclaudio29@gmail.com |
| Pedro Gabriel Carvalho Fernandes | Cientista de Dados | pmas98@hotmail.com |
| Carlos Henrique Alves Freitas | Cientista de Dados | carloshenriquenew52@gmail.com |
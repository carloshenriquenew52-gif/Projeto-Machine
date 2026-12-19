# Multi-Account Detector

O projeto investiga duas situações em serviços por assinatura. Uma conta pode alternar entre redes e dispositivos, e um mesmo contexto de acesso pode reunir várias contas. O detector organiza os casos para revisão humana.

**A CLI `account_sharing` é a frente principal desta entrega.** Ela treina uma vez e aplica as mesmas regras por conta e por contexto em janelas posteriores. Os notebooks `multi_contas` são o experimento complementar por tentativa de login.

[Relatório final](relatorio-final.md) · [Apresentação](apresentacoes/multi-account-detector.html) · [Critérios de sucesso](criterios-sucesso.md) · [Reprodução](implementacao.md)

!!! warning "Uso experimental"
    O RBA é uma base pública sintetizada. O modelo não foi homologado para atuar sobre clientes. As recomendações de MFA e revisão comercial aparecem apenas nos arquivos de saída.

## Sobre o projeto

### Histórico do documento

| Data | Versão | Descrição | Autor |
| :--- | :--- | :--- | :--- |
| 18/12/2026 | 1.7 | Mais preenchimento de documentação | Aureliano Claudio |
| 18/12/2026 | 1.6 | Merge da frente multi-contas (multi-contas-modelagem) e consolidação da documentação | Aureliano Claudio |
| 17/12/2026 | 1.5 | Frente multi-contas: conversor RBA, modelos executados (K-Means/IF/DBSCAN/score) e remoção da cadeia AIT-ADS antiga | Pedro Gabriel Carvalho Fernandes |
| 12/12/2026 | 1.4 | Adições nas páginas de documentação | Aureliano Claudio |
| 11/12/2026 | 1.3 | Início do preenchimento da documentação e ajustes do index | Aureliano Claudio |
| 11/12/2026 | 1.2 | Implementação do detector account_sharing (modelo + CLI batch) e merge da PR #1 | Pedro Gabriel Carvalho Fernandes |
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

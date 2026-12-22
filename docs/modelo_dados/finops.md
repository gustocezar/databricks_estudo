# Base finops · modelo de entidade e relacionamento

> Gerado por `governanca/modelo_dados.py` a partir do Unity Catalog. Não edite: rode `python3 governanca/modelo_dados.py gerar`.
> Schemas: `pos_venda.finops` · papel: **apoio**.

Custo e uso no padrão FOCUS, por projeto, funcionalidade e squad (P30 a P34).

## Diagrama

Chave: `PK` (declarada no Unity Catalog ou lógica, ver a tabela abaixo) e `FK` (coluna que aponta para outra entidade).
Relacionamentos com outras bases aparecem com o nome completo da entidade (`schema__tabela`).

```mermaid
erDiagram
  finops__alerta_custo {
    date dia
    string motivo
    string item
    decimal custo_item_usd
    decimal media_item_7d_usd
    decimal delta_usd
    string mais_1_colunas "veja a Wiki"
  }
  finops__alerta_regressao {
    string assinatura
    string origem
    string tabelas
    decimal p50_base_s
    decimal p50_recente_s
    decimal razao_p50
    string mais_2_colunas "veja a Wiki"
  }
  finops__anomalia_impacto {
    date dia
    decimal custo_dia_usd
    decimal media_7d_usd
    decimal delta_dia_usd
    string motivo
    string dimensao
    string mais_6_colunas "veja a Wiki"
  }
  finops__boas_praticas_custo {
    string codigo PK
    string pratica
    string fonte
    string publico
    string metrica
    double valor
    string mais_4_colunas "veja a Wiki"
  }
  finops__config_ativos {
    string id PK
    string tipo
    string nome
  }
  finops__config_atribuicao {
    int ordem PK
    string tipo_recurso
    string padrao
    string projeto
    string time
    string tipo_time
  }
  finops__config_custo {
    string moeda_cobranca
    decimal cambio_usd_brl
    date data_cambio
    decimal desconto_global_pct
    string modo_preco
    string plano
    string mais_2_colunas "veja a Wiki"
  }
  finops__consultas_regressao {
    string assinatura
    string origem
    string projeto
    string tabelas
    long execucoes_base
    long execucoes_recente
    string mais_12_colunas "veja a Wiki"
  }
  finops__consumo_por_pessoa {
    date dia
    string consumidor
    string consumidor_pseudonimo
    string tipo_consumidor
    long consultas
    long falhas
    string mais_10_colunas "veja a Wiki"
  }
  finops__custo_por_funcionalidade {
    date mes
    string categoria_focus
    string subcategoria_focus
    string produto
    string funcionalidade
    boolean serverless
    string mais_8_colunas "veja a Wiki"
  }
  finops__custo_por_projeto_diario {
    string projeto FK
    date dia
    string time
    string tipo_time
    string funcionalidade
    string origem_atribuicao
    string mais_3_colunas "veja a Wiki"
  }
  finops__custo_sql_por_consulta {
    timestamp hora PK
    string statement_id PK
    string warehouse_id
    string origem
    string projeto
    string time
    string mais_12_colunas "veja a Wiki"
  }
  finops__custo_sql_por_consulta_calc {
    timestamp hora
    string warehouse_id
    string statement_id
    string origem
    string projeto
    string time
    string mais_12_colunas "veja a Wiki"
  }
  finops__erros_tendencia {
    date semana
    string origem
    string tipo_erro
    long falhas
    long falhas_semana_anterior
    long variacao_falhas
    string mais_4_colunas "veja a Wiki"
  }
  finops__exec_area_usuaria {
    date mes
    string projeto
    string time
    string tipo_time
    decimal custo_lista_usd
    decimal custo_mes_anterior_usd
    string mais_18_colunas "veja a Wiki"
  }
  finops__exec_custo_mensal {
    date mes
    string projeto
    string time
    string tipo_time
    decimal custo_lista_usd
    decimal custo_lista_brl
    string mais_8_colunas "veja a Wiki"
  }
  finops__focus_custo_uso {
    string AllocatedMethodId
    string AllocatedMethodDetails
    string AllocatedResourceId
    string AllocatedResourceName
    string AllocatedServiceName
    string AllocatedTags
    string mais_81_colunas "veja a Wiki"
  }
  finops__forecast_custo {
    date dia
    string serie
    double previsto_usd
    double minimo_usd
    double maximo_usd
    string metodo
    string mais_1_colunas "veja a Wiki"
  }
  finops__mv_finops_custo {
    date M_s
    date Dia
    string Funcionalidade
    string Categoria_FOCUS
    string Produto
    string Projeto
    string mais_12_colunas "veja a Wiki"
  }
  finops__mv_finops_uso {
    date Dia
    timestamp M_s
    string Ferramenta
    string Ativo
    string Projeto
    string Time
    string mais_11_colunas "veja a Wiki"
  }
  finops__plataforma_atribuicao_mensal {
    date mes
    string origem_atribuicao
    string tipo_time
    decimal custo_lista_usd
    decimal pct_do_mes
    long recursos
  }
  finops__plataforma_custo_diario {
    date dia PK
    string funcionalidade PK
    decimal custo_lista_usd
    decimal custo_lista_brl
    decimal media_7d_usd
    decimal variacao_vs_media_pct
    string mais_1_colunas "veja a Wiki"
  }
  finops__plataforma_top_recursos {
    int posicao PK
    string tipo_recurso
    string recurso
    string funcionalidade
    string projeto
    string time
    string mais_5_colunas "veja a Wiki"
  }
  finops__plataforma_warehouses {
    string warehouse_id PK
    string warehouse
    string tipo_warehouse
    string tamanho
    int min_clusters
    int max_clusters
    string mais_6_colunas "veja a Wiki"
  }
  finops__rateio_sql_consulta {
    timestamp hora
    string warehouse_id
    string statement_id
    string origem
    string projeto
    string time
    string mais_13_colunas "veja a Wiki"
  }
  finops__squad_custo_mensal {
    string projeto FK
    date mes
    string time
    string funcionalidade
    decimal custo_lista_usd
    decimal custo_lista_brl
    string mais_3_colunas "veja a Wiki"
  }
  finops__squad_custo_unitario {
    date mes PK
    string projeto PK,FK
    string indicador PK
    decimal custo_lista_usd
    long quantidade
    string unidade
    string mais_1_colunas "veja a Wiki"
  }
  finops__squad_uso_diario {
    date dia PK
    string projeto PK,FK
    string indicador PK
    string time
    double valor
  }
  finops__uso_consultas_diario {
    date dia
    string origem
    string projeto
    string time
    string tipo_time
    long execucoes
    string mais_9_colunas "veja a Wiki"
  }
  finops__uso_genie_diario {
    date dia
    string espaco_id
    string espaco
    string projeto
    string time
    string tipo_time
    string mais_7_colunas "veja a Wiki"
  }
  finops__uso_jobs_diario {
    date dia PK
    string job PK
    string projeto FK
    string job_id
    string time
    string tipo_time
    string mais_7_colunas "veja a Wiki"
  }
  finops__uso_paineis_diario {
    date dia PK
    string painel_id PK
    string projeto FK
    string painel
    string time
    string tipo_time
    string mais_4_colunas "veja a Wiki"
  }
  finops__squad_custo_mensal }o--o{ finops__config_atribuicao : "projeto"
  finops__squad_custo_unitario }o--o{ finops__config_atribuicao : "projeto"
  finops__squad_uso_diario }o--o{ finops__config_atribuicao : "projeto"
  finops__custo_por_projeto_diario }o--o{ finops__config_atribuicao : "projeto"
  finops__uso_jobs_diario }o--o{ finops__config_atribuicao : "projeto"
  finops__uso_paineis_diario }o--o{ finops__config_atribuicao : "projeto"
```

## Entidades

| Entidade | Tipo | Chave | Colunas | Descrição |
|---|---|---|---|---|
| `finops.alerta_custo` | view | sem chave declarada | 7 | O que o alerta de custo avisa: se ontem foi dia anômalo, as 5 funcionalidades que mais puxaram o aumento (de anomalia_impacto). Vazio é o dia bom. |
| `finops.alerta_regressao` | view | sem chave declarada | 8 | O que o alerta de regressão avisa: consultas do pos_venda com o p50 dos últimos 7 dias 2 vezes ou mais o da própria linha de base (de consultas_regressao). Vazi |
| `finops.anomalia_impacto` | view | sem chave declarada | 12 | Plataforma e diretor de dados: em cada dia anômalo dos últimos 90 dias (total do dia acima de 1.5 vez a média dos 7 dias anteriores e de US$ 1, ou funcionalidad |
| `finops.boas_praticas_custo` | view | `codigo` (lógica) | 10 | Boas práticas de custo medidas nos últimos 30 dias: pilar de custo do Well-Architected da Databricks (databricks-waf), powerbi-analyzer, dbx-adoption-monitor e  |
| `finops.config_ativos` | view | `id` (lógica) | 3 | Nomes de painéis, espaços Genie, projetos Lakebase e alertas SQL (foto da API em 2026-11-23, por `gerar_finops.py ativos`). |
| `finops.config_atribuicao` | view | `ordem` (lógica) | 6 | Regras de atribuição de custo e uso a projeto e time (editar em finops/gerar_finops.py, lista REGRAS). A primeira regra que casar vale. |
| `finops.config_custo` | view | sem chave declarada | 8 | Parâmetros de custo do FinOps: moeda, câmbio, desconto e plano. Lê finops.observability.v_focus_price_config (só leitura). |
| `finops.consultas_regressao` | view | sem chave declarada | 18 | Plataforma e squads: a mesma consulta (assinatura do texto sem literais, R11) com o p50 dos últimos 7 dias comparado com a sua própria linha de base (8 a 35 dia |
| `finops.consumo_por_pessoa` | view | sem chave declarada | 16 | Cientistas, analistas e plataforma: consumo por dia e consumidor (consultas no warehouse, falhas, duração, custo SQL rateado, Genie pela UI e pela API, abertura |
| `finops.custo_por_funcionalidade` | view | sem chave declarada | 14 | Custo por funcionalidade do Databricks por mês, com a categoria FOCUS, serverless e a participação no mês. |
| `finops.custo_por_projeto_diario` | view | sem chave declarada | 9 | Custo por dia, projeto, time e funcionalidade. O SQL warehouse entra rateado por consulta; o resto vem direto da base FOCUS. A soma bate com focus_custo_uso. |
| `finops.custo_sql_por_consulta` | view | `statement_id`, `hora` (lógica) | 18 | Custo do SQL warehouse rateado por consulta: o custo de cada hora é dividido pelas consultas da hora, na proporção do tempo de trabalho (padrão do dbx-adoption- |
| `finops.custo_sql_por_consulta_calc` | view | sem chave declarada | 18 | Rateio do SQL warehouse por consulta calculado na hora, sobre o system.query.history inteiro (leitura de minutos, L148). Usado para gravar e conferir a tabela r |
| `finops.erros_tendencia` | view | sem chave declarada | 10 | Plataforma e squads: falhas de consulta por semana, origem e tipo de erro nas últimas 12 semanas, em qualquer computação (warehouse e serverless), comparadas co |
| `finops.exec_area_usuaria` | view | sem chave declarada | 24 | Diretor da área usuária: custo e uso de cada projeto por mês (custo por funcionalidade, Genie de pessoas e de automação, painel publicado e rascunho, consultas, |
| `finops.exec_custo_mensal` | view | sem chave declarada | 14 | Diretor de dados: custo mensal por projeto e time, mais a linha Total, com a variação sobre o mês anterior e, no mês corrente, a previsão de fim de mês (realiza |
| `finops.focus_custo_uso` | view | sem chave declarada | 87 | Dataset FOCUS 1.5 Cost and Usage do workspace (system.billing.usage × list_prices), com colunas x_ de funcionalidade, projeto, time e reais. Base de todas as vi |
| `finops.forecast_custo` | view | sem chave declarada | 7 | Forecast do custo de lista dos próximos 30 dias, total e por funcionalidade, com intervalo (D3: ai_forecast; plano B em SQL). Histórico de 90 dias, sem o dia de |
| `finops.mv_finops_custo` | metric view | sem chave declarada | 18 | Custo do workspace no padrão FOCUS 1.4. Use Custo de lista (USD ou BRL) para comparar: no Free Edition o custo faturado é 0. Quantidade consumida mistura unidad |
| `finops.mv_finops_uso` | metric view | sem chave declarada | 17 | Uso da Genie e dos painéis AI/BI por dia, ativo, projeto e time. Separa a pergunta de pessoa (canal UI) da automação e das avaliações (canal API) e o painel pub |
| `finops.plataforma_atribuicao_mensal` | view | sem chave declarada | 6 | Time de plataforma: quanto do custo de cada mês tem dono (tag, regra), é compartilhado ou não tem regra. Mede a prática WAF CO-03-01 (tags para atribuição). |
| `finops.plataforma_custo_diario` | view | `dia`, `funcionalidade` (lógica) | 7 | Time de plataforma: custo diário por funcionalidade, com a média dos 7 dias anteriores e a marcação de anomalia. |
| `finops.plataforma_top_recursos` | view | `posicao` (lógica) | 11 | Time de plataforma: recursos que mais custaram nos últimos 30 dias, com projeto e time. O SQL warehouse aparece como compartilhado; o rateio dele por consulta e |
| `finops.plataforma_warehouses` | view | `warehouse_id` (lógica) | 12 | Time de plataforma: configuração atual de cada SQL warehouse com custo, consultas, fila e ociosidade dos últimos 30 dias (práticas WAF CO-02-02 e powerbi-analyz |
| `finops.rateio_sql_consulta` | managed | sem chave declarada | 19 | Custo do SQL warehouse rateado por consulta, gravado (N106, L148): o mesmo cálculo da visão custo_sql_por_consulta_calc, refeito nos últimos dias por gerar_fino |
| `finops.squad_custo_mensal` | view | sem chave declarada | 9 | Time de squad: custo mensal de cada projeto por funcionalidade, participação no projeto e variação sobre o mês anterior. |
| `finops.squad_custo_unitario` | view | `mes`, `projeto`, `indicador` (lógica) | 7 | Time de squad: custo unitário por mês e projeto (por execução de job, consulta SQL, visualização de painel, pergunta à Genie e dia de app). |
| `finops.squad_uso_diario` | view | `dia`, `projeto`, `indicador` (lógica) | 5 | Time de squad: uso diário dos ativos de cada projeto em formato longo (painéis, Genie por canal, consultas, execuções de job). |
| `finops.uso_consultas_diario` | view | sem chave declarada | 15 | Consultas SQL por dia, origem e projeto: execuções, falhas, duração, fila e custo rateado (a partir de custo_sql_por_consulta). |
| `finops.uso_genie_diario` | view | sem chave declarada | 13 | Uso da Genie por dia, espaço e canal: perguntas, leituras, aberturas e usuários (audit) com os DBUs e o custo (base FOCUS). Separa pessoas (UI) de automação e a |
| `finops.uso_jobs_diario` | view | `dia`, `job` (lógica) | 13 | Execuções de job por dia: sucessos, falhas, duração e custo (system.lakeflow.job_run_timeline × base FOCUS), com o custo das execuções com falha. |
| `finops.uso_paineis_diario` | view | `dia`, `painel_id` (lógica) | 10 | Uso dos painéis AI/BI por dia (system.access.audit): aberturas da versão publicada e do rascunho, consultas e usuários distintos. Padrão do dbx-adoption-monitor |

## Relacionamentos

| De | Para | Colunas | Cardinalidade | Tipo | O que significa |
|---|---|---|---|---|---|
| `finops.squad_custo_mensal` | `finops.config_atribuicao` | projeto → projeto | N:N | lógico | o projeto vem das regras de atribuição |
| `finops.squad_custo_unitario` | `finops.config_atribuicao` | projeto → projeto | N:N | lógico | o projeto vem das regras de atribuição |
| `finops.squad_uso_diario` | `finops.config_atribuicao` | projeto → projeto | N:N | lógico | o projeto vem das regras de atribuição |
| `finops.custo_por_projeto_diario` | `finops.config_atribuicao` | projeto → projeto | N:N | lógico | o projeto vem das regras de atribuição |
| `finops.uso_jobs_diario` | `finops.config_atribuicao` | projeto → projeto | N:N | lógico | o projeto vem das regras de atribuição |
| `finops.uso_paineis_diario` | `finops.config_atribuicao` | projeto → projeto | N:N | lógico | o projeto vem das regras de atribuição |

## Linhagem (Unity Catalog, últimos 90 dias)

| Entidade | Vem de | Alimenta |
|---|---|---|
| `finops.alerta_custo` | `finops.anomalia_impacto` | — |
| `finops.alerta_regressao` | `finops.consultas_regressao` | — |
| `finops.anomalia_impacto` | `finops.custo_por_projeto_diario`, `finops.custo_sql_por_consulta`, `finops.focus_custo_uso`, `finops.plataforma_custo_diario` | `finops.alerta_custo` |
| `finops.boas_praticas_custo` | `finops.focus_custo_uso`, `finops.plataforma_custo_diario`, `finops.plataforma_warehouses`, `finops.uso_genie_diario`, `finops.uso_jobs_diario`, `finops.uso_paineis_diario` | — |
| `finops.config_ativos` | — | `finops.custo_sql_por_consulta`, `finops.custo_sql_por_consulta_calc`, `finops.focus_custo_uso`, `finops.rateio_sql_consulta`, `finops.uso_genie_diario`, `finops.uso_paineis_diario` |
| `finops.config_atribuicao` | — | `finops.custo_sql_por_consulta`, `finops.custo_sql_por_consulta_calc`, `finops.focus_custo_uso`, `finops.rateio_sql_consulta`, `finops.uso_genie_diario`, `finops.uso_jobs_diario`, `finops.uso_paineis_diario`, `sustentacao.atualizacoes_pipeline` … |
| `finops.config_custo` | — | `finops.focus_custo_uso` |
| `finops.consultas_regressao` | `finops.custo_sql_por_consulta` | `finops.alerta_regressao` |
| `finops.consumo_por_pessoa` | `finops.custo_sql_por_consulta`, `finops.focus_custo_uso` | — |
| `finops.custo_por_funcionalidade` | `finops.focus_custo_uso` | — |
| `finops.custo_por_projeto_diario` | `finops.custo_sql_por_consulta`, `finops.focus_custo_uso` | `finops.anomalia_impacto`, `finops.exec_area_usuaria`, `finops.exec_custo_mensal`, `finops.squad_custo_mensal`, `finops.squad_custo_unitario` |
| `finops.custo_sql_por_consulta` | `finops.config_ativos`, `finops.config_atribuicao`, `finops.focus_custo_uso`, `finops.rateio_sql_consulta` | `conformidade.acoes_observabilidade`, `finops.anomalia_impacto`, `finops.consultas_regressao`, `finops.consumo_por_pessoa`, `finops.custo_por_projeto_diario`, `finops.plataforma_warehouses`, `finops.uso_consultas_diario` |
| `finops.custo_sql_por_consulta_calc` | `finops.config_ativos`, `finops.config_atribuicao`, `finops.focus_custo_uso` | — |
| `finops.erros_tendencia` | — | — |
| `finops.exec_area_usuaria` | `finops.custo_por_projeto_diario`, `finops.uso_consultas_diario`, `finops.uso_genie_diario`, `finops.uso_jobs_diario`, `finops.uso_paineis_diario` | — |
| `finops.exec_custo_mensal` | `finops.custo_por_projeto_diario`, `finops.forecast_custo` | — |
| `finops.focus_custo_uso` | `finops.config_ativos`, `finops.config_atribuicao`, `finops.config_custo` | `finops.anomalia_impacto`, `finops.boas_praticas_custo`, `finops.consumo_por_pessoa`, `finops.custo_por_funcionalidade`, `finops.custo_por_projeto_diario`, `finops.custo_sql_por_consulta`, `finops.custo_sql_por_consulta_calc`, `finops.forecast_custo` … |
| `finops.forecast_custo` | `finops.focus_custo_uso` | `finops.exec_custo_mensal` |
| `finops.mv_finops_custo` | `finops.focus_custo_uso` | — |
| `finops.mv_finops_uso` | `finops.uso_genie_diario`, `finops.uso_paineis_diario` | — |
| `finops.plataforma_atribuicao_mensal` | `finops.focus_custo_uso` | — |
| `finops.plataforma_custo_diario` | `finops.focus_custo_uso` | `finops.anomalia_impacto`, `finops.boas_praticas_custo` |
| `finops.plataforma_top_recursos` | `finops.focus_custo_uso` | — |
| `finops.plataforma_warehouses` | `finops.custo_sql_por_consulta` | `finops.boas_praticas_custo` |
| `finops.rateio_sql_consulta` | `finops.config_ativos`, `finops.config_atribuicao`, `finops.focus_custo_uso` | `finops.custo_sql_por_consulta` |
| `finops.squad_custo_mensal` | `finops.custo_por_projeto_diario` | — |
| `finops.squad_custo_unitario` | `finops.custo_por_projeto_diario`, `finops.uso_consultas_diario`, `finops.uso_genie_diario`, `finops.uso_jobs_diario`, `finops.uso_paineis_diario` | — |
| `finops.squad_uso_diario` | `finops.uso_consultas_diario`, `finops.uso_genie_diario`, `finops.uso_jobs_diario`, `finops.uso_paineis_diario` | — |
| `finops.uso_consultas_diario` | `finops.custo_sql_por_consulta` | `finops.exec_area_usuaria`, `finops.squad_custo_unitario`, `finops.squad_uso_diario` |
| `finops.uso_genie_diario` | `finops.config_ativos`, `finops.config_atribuicao`, `finops.focus_custo_uso` | `finops.boas_praticas_custo`, `finops.exec_area_usuaria`, `finops.mv_finops_uso`, `finops.squad_custo_unitario`, `finops.squad_uso_diario` |
| `finops.uso_jobs_diario` | `finops.config_atribuicao`, `finops.focus_custo_uso` | `conformidade.acoes_observabilidade`, `finops.boas_praticas_custo`, `finops.exec_area_usuaria`, `finops.squad_custo_unitario`, `finops.squad_uso_diario`, `qualidade_central.v_custo` |
| `finops.uso_paineis_diario` | `finops.config_ativos`, `finops.config_atribuicao` | `finops.boas_praticas_custo`, `finops.exec_area_usuaria`, `finops.mv_finops_uso`, `finops.squad_custo_unitario`, `finops.squad_uso_diario` |

# Validação dos painéis: todos os painéis do workspace (API do Lakeview, sem warehouse)

> Gerado por `governanca/paineis.py api --todos` em 2026-12-03 (P46). Só metadados e contagens: nenhuma linha de dado, nenhum usuário. Erro quebra o painel ou a publicação; aviso é boa prática; dica é sugestão.

**44 painel(is): 0 erro(s), 859 aviso(s), 145 dica(s).**

| Painel | Origem | Erros | Avisos | Dicas |
|---|---|---|---|---|
| pos_venda · Qualidade de dados | `dqx_studio/painel/resources/painel_qualidade.dashboard.yml` | 0 | 0 | 9 |
| pos_venda · KPIs financeiros · Diretoria | `paineis_financeiros/databricks.yml` | 0 | 0 | 0 |
| pos_venda · KPIs financeiros · Analista | `paineis_financeiros/databricks.yml` | 0 | 0 | 0 |
| pos_venda · Sustentação | `sustentacao/resources/sustentacao.yml` | 0 | 0 | 1 |
| [Observabilidade] AI Functions e Otimizacao Preditiva - Custo e Uso | `workspace` | 0 | 17 | 1 |
| [Observabilidade] Apresentacao Diretoria - Engenharia de Dados | `workspace` | 0 | 51 | 1 |
| [Observabilidade] Big Numbers - Historico e Crescimento da Plataforma | `workspace` | 0 | 53 | 1 |
| [Observabilidade] Budget Tracking - Monitoramento de Orcamento | `workspace` | 0 | 25 | 1 |
| [Observabilidade] Compute Utilization - CPU e Memoria por Cluster | `workspace` | 0 | 26 | 1 |
| [Observabilidade] Custo por Query - Atribuicao Individual | `workspace` | 0 | 16 | 1 |
| [Observabilidade] Dashboard Executivo - Raio-X da Plataforma | `workspace` | 0 | 46 | 1 |
| [Observabilidade] Databricks Apps - Custo e Uso | `workspace` | 0 | 21 | 1 |
| [Observabilidade] DataOps e Boas Praticas - Maturidade da Plataforma | `workspace` | 0 | 40 | 1 |
| [Observabilidade] DBSQL - Custo e Performance | `workspace` | 0 | 10 | 9 |
| [Observabilidade] DBSQL Warehouse Monitor - SLA e Queries em Tempo Real | `workspace` | 0 | 34 | 1 |
| [Observabilidade] Delta Sharing - Consumo Externo de Dados | `workspace` | 0 | 24 | 1 |
| [Observabilidade] DLT Pipelines - Custo e Performance | `workspace` | 0 | 25 | 1 |
| [Observabilidade] FinOps - Custo Unificado | `workspace` | 0 | 6 | 1 |
| [Observabilidade] FinOps Avancado - Custo Real com List Prices | `workspace` | 0 | 31 | 6 |
| [Observabilidade] Genie - Auditoria e Governanca | `workspace` | 0 | 31 | 1 |
| [Observabilidade] Genie - Custo e Uso | `workspace` | 0 | 21 | 1 |
| [Observabilidade] Governanca de Tags - Compliance de Recursos | `workspace` | 0 | 25 | 2 |
| [Observabilidade] Jobs - Operacoes e Custo | `workspace` | 0 | 18 | 21 |
| [Observabilidade] LakeFlow - Pipelines DLT | `workspace` | 0 | 32 | 21 |
| [Observabilidade] Linhagem e Catalogo | `workspace` | 0 | 7 | 4 |
| [Observabilidade] Plataforma - Visao da Grandiosidade | `workspace` | 0 | 49 | 1 |
| [Observabilidade] Ranking de Ofensores - Anti-Padroes e Consumo por Usuario | `workspace` | 0 | 10 | 1 |
| [Observabilidade] Serverless e Model Serving - Custo e Uso | `workspace` | 0 | 35 | 1 |
| [Observabilidade] Unity AI Gateway - Genie e Modelos Externos | `workspace` | 0 | 17 | 1 |
| [Observabilidade] Warehouse Events - Monitor de Capacidade e Atividade | `workspace` | 0 | 39 | 1 |
| [Observabilidade] Workflows Advisor - Analise Avancada de Jobs | `workspace` | 0 | 49 | 1 |
| [Observabilidade] Workspace - Visao Geral | `workspace` | 0 | 16 | 12 |
| Databricks Model Serving Cost | `workspace` | 0 | 6 | 8 |
| Databricks Workflow Advisor | `workspace` | 0 | 26 | 3 |
| FOCUS - Big Numbers da Arquitetura | `workspace` | 0 | 6 | 5 |
| FOCUS - DataOps Tecnico | `workspace` | 0 | 5 | 1 |
| FOCUS - DBSQL Monitoring | `workspace` | 0 | 4 | 1 |
| FOCUS - Diretor de Dados e Engenharia | `workspace` | 0 | 6 | 5 |
| FOCUS - Executivo Lideranca | `workspace` | 0 | 6 | 4 |
| FOCUS - FinOps Executivo | `workspace` | 0 | 5 | 1 |
| FOCUS - Grandiosidade da Plataforma | `workspace` | 0 | 9 | 8 |
| FOCUS - Serverless e Storage | `workspace` | 0 | 4 | 1 |
| FOCUS - Usage, Budget e Tags | `workspace` | 0 | 5 | 1 |
| DQX Quality Overview | `workspace` | 0 | 3 | 1 |

## pos_venda · Qualidade de dados

- **D01** (dica) painel: sem espaço Genie ligado ao painel
- **D02** (dica) dataset ds_diario: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset ds_barrados: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset ds_quarentena: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset ds_studio_exec: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset ds_studio_regras: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset ds_dimensao: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset ds_dimensao_barreira: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset ds_studio_reprovadas: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)

## pos_venda · Sustentação

- **D01** (dica) painel: sem espaço Genie ligado ao painel

## [Observabilidade] AI Functions e Otimizacao Preditiva - Custo e Uso

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A03** (aviso) widget chart_produto: widget sem título
- **A03** (aviso) widget chart_tendencia: widget sem título
- **A03** (aviso) widget table_sku: widget sem título
- **A03** (aviso) widget table_origem: widget sem título
- **A03** (aviso) widget table_pred_opt: widget sem título
- **A09** (aviso) página page_ai: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_pred_opt: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7)
- **E03** (aviso) widget table_sku: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_origem: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_pred_opt: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E05** (aviso) widget chart_produto: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_tendencia: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_sku: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_origem: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_pred_opt: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## [Observabilidade] Apresentacao Diretoria - Engenharia de Dados

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A03** (aviso) widget n_consultas: widget sem título
- **A03** (aviso) widget n_usuarios: widget sem título
- **A03** (aviso) widget n_jobs: widget sem título
- **A03** (aviso) widget n_tabelas: widget sem título
- **A03** (aviso) widget n_databases: widget sem título
- **A03** (aviso) widget n_gb_lidos: widget sem título
- **A03** (aviso) widget n_datalake: widget sem título
- **A03** (aviso) widget n_notebooks: widget sem título
- **A03** (aviso) widget n_sla: widget sem título
- **A03** (aviso) widget chart_semana: widget sem título
- **A03** (aviso) widget chart_produtos_exec: widget sem título
- **A03** (aviso) widget chart_insercoes: widget sem título
- **A03** (aviso) widget table_usuarios: widget sem título
- **A03** (aviso) widget table_projetos: widget sem título
- **A03** (aviso) widget chart_storage_cat: widget sem título
- **A03** (aviso) widget table_storage_cat: widget sem título
- **A09** (aviso) página page_exec_main: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_exec_uso: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_exec_storage: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5)
- **E03** (aviso) widget n_consultas: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget n_usuarios: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget n_jobs: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget n_tabelas: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget n_databases: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget n_gb_lidos: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget n_datalake: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget n_notebooks: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget n_sla: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget table_usuarios: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_projetos: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_storage_cat: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E05** (aviso) widget n_consultas: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget n_usuarios: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget n_jobs: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget n_tabelas: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget n_databases: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget n_gb_lidos: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget n_datalake: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget n_notebooks: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget n_sla: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_semana: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_produtos_exec: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_insercoes: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_usuarios: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_projetos: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_storage_cat: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_storage_cat: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E09** (aviso) dataset ds_exec_big_numbers: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 2 nome(s) de 3 partes)
- **E09** (aviso) dataset ds_exec_storage_catalogo: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 2 nome(s) de 3 partes)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## [Observabilidade] Big Numbers - Historico e Crescimento da Plataforma

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A03** (aviso) widget n_consultas: widget sem título
- **A03** (aviso) widget n_tb_lidos: widget sem título
- **A03** (aviso) widget n_linhas: widget sem título
- **A03** (aviso) widget n_usuarios: widget sem título
- **A03** (aviso) widget n_tabelas: widget sem título
- **A03** (aviso) widget n_datalake_tb: widget sem título
- **A03** (aviso) widget n_databases: widget sem título
- **A03** (aviso) widget n_catalogs: widget sem título
- **A03** (aviso) widget n_jobs: widget sem título
- **A03** (aviso) widget chart_consultas: widget sem título
- **A03** (aviso) widget chart_usuarios: widget sem título
- **A03** (aviso) widget chart_jobs: widget sem título
- **A03** (aviso) widget chart_storage: widget sem título
- **A03** (aviso) widget chart_gb_lidos: widget sem título
- **A03** (aviso) widget chart_comp_consultas: widget sem título
- **A03** (aviso) widget chart_comp_usuarios: widget sem título
- **A03** (aviso) widget chart_comp_gb: widget sem título
- **A03** (aviso) widget table_milestones: widget sem título
- **A09** (aviso) página page_big_numbers: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_crescimento: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_comparativo: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **E03** (aviso) widget n_consultas: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget n_tb_lidos: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget n_linhas: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget n_usuarios: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget n_tabelas: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget n_datalake_tb: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget n_databases: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget n_catalogs: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget n_jobs: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget table_milestones: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E05** (aviso) widget n_consultas: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget n_tb_lidos: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget n_linhas: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget n_usuarios: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget n_tabelas: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget n_datalake_tb: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget n_databases: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget n_catalogs: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget n_jobs: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_consultas: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_usuarios: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_jobs: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_storage: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_gb_lidos: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_comp_consultas: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_comp_usuarios: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_comp_gb: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_milestones: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E09** (aviso) dataset ds_big_numbers_hoje: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 2 nome(s) de 3 partes)
- **E09** (aviso) dataset ds_crescimento_tabelas_mes: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 1 nome(s) de 3 partes)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## [Observabilidade] Budget Tracking - Monitoramento de Orcamento

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A03** (aviso) widget kpi_acumulado: widget sem título
- **A03** (aviso) widget kpi_projecao: widget sem título
- **A03** (aviso) widget kpi_pct: widget sem título
- **A03** (aviso) widget chart_burn_rate: widget sem título
- **A03** (aviso) widget chart_produto: widget sem título
- **A03** (aviso) widget chart_historico: widget sem título
- **A03** (aviso) widget chart_team: widget sem título
- **A03** (aviso) widget table_team: widget sem título
- **A08** (aviso) dataset ds_budget_mensal: dataset que nenhum widget usa
- **A09** (aviso) página page_budget_overview: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_budget_equipes: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **E03** (aviso) widget kpi_acumulado: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_projecao: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_pct: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget table_team: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E05** (aviso) widget kpi_acumulado: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_projecao: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_pct: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_burn_rate: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_produto: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_historico: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_team: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_team: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## [Observabilidade] Compute Utilization - CPU e Memoria por Cluster

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A03** (aviso) widget kpi_clusters: widget sem título
- **A03** (aviso) widget kpi_owners: widget sem título
- **A03** (aviso) widget chart_clusters_tipo: widget sem título
- **A03** (aviso) widget chart_cpu_hora: widget sem título
- **A03** (aviso) widget chart_network: widget sem título
- **A03** (aviso) widget table_under: widget sem título
- **A03** (aviso) widget table_over: widget sem título
- **A03** (aviso) widget table_custo_owner: widget sem título
- **A08** (aviso) dataset ds_top_clusters_cpu: dataset que nenhum widget usa
- **A09** (aviso) página page_overview: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_rightsizing: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **E03** (aviso) widget kpi_clusters: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_owners: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget table_under: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_over: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_custo_owner: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E05** (aviso) widget kpi_clusters: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_owners: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_clusters_tipo: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_cpu_hora: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_network: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_under: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_over: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_custo_owner: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## [Observabilidade] Custo por Query - Atribuicao Individual

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A03** (aviso) widget table_top_queries: widget sem título
- **A03** (aviso) widget chart_custo_usuario: widget sem título
- **A03** (aviso) widget chart_custo_client_app: widget sem título
- **A03** (aviso) widget chart_tendencia: widget sem título
- **A09** (aviso) página page_custo_por_query: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **E03** (aviso) widget table_top_queries: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E05** (aviso) widget table_top_queries: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_custo_usuario: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_custo_client_app: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_tendencia: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E09** (aviso) dataset ds_top_queries_caras: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 1 nome(s) de 3 partes)
- **E09** (aviso) dataset ds_custo_por_usuario: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 1 nome(s) de 3 partes)
- **E09** (aviso) dataset ds_custo_por_client_app: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 1 nome(s) de 3 partes)
- **E09** (aviso) dataset ds_tendencia_diaria: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 1 nome(s) de 3 partes)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## [Observabilidade] Dashboard Executivo - Raio-X da Plataforma

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A03** (aviso) widget kpi_custo_total: widget sem título
- **A03** (aviso) widget kpi_taxa_sucesso: widget sem título
- **A03** (aviso) widget kpi_sla_queries: widget sem título
- **A03** (aviso) widget kpi_cobertura_tags: widget sem título
- **A03** (aviso) widget chart_custo_tendencia: widget sem título
- **A03** (aviso) widget chart_custo_sku: widget sem título
- **A03** (aviso) widget table_jobs_falha: widget sem título
- **A03** (aviso) widget chart_duracao_p95: widget sem título
- **A03** (aviso) widget chart_storage: widget sem título
- **A03** (aviso) widget chart_usuarios_ativos: widget sem título
- **A03** (aviso) widget table_top_tabelas: widget sem título
- **A03** (aviso) widget chart_custo_squad: widget sem título
- **A03** (aviso) widget table_auditoria: widget sem título
- **A09** (aviso) página page_visao_geral: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_confiabilidade: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6)
- **A09** (aviso) página page_eficiencia: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_governanca: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6)
- **E03** (aviso) widget kpi_custo_total: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_taxa_sucesso: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_sla_queries: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_cobertura_tags: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget table_jobs_falha: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_top_tabelas: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_auditoria: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E05** (aviso) widget kpi_custo_total: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_taxa_sucesso: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_sla_queries: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_cobertura_tags: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_custo_tendencia: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_custo_sku: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_jobs_falha: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_duracao_p95: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_storage: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_usuarios_ativos: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_top_tabelas: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_custo_squad: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_auditoria: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E09** (aviso) dataset ds_custo_total: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 2 nome(s) de 3 partes)
- **E09** (aviso) dataset ds_custo_sku: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 1 nome(s) de 3 partes)
- **E09** (aviso) dataset ds_custo_tendencia: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 1 nome(s) de 3 partes)
- **E09** (aviso) dataset ds_custo_por_squad: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 1 nome(s) de 3 partes)
- **E09** (aviso) dataset ds_storage_crescimento: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 1 nome(s) de 3 partes)
- **E09** (aviso) dataset ds_cobertura_tags: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 1 nome(s) de 3 partes)
- **E09** (aviso) dataset ds_top_tabelas_storage: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 2 nome(s) de 3 partes)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## [Observabilidade] Databricks Apps - Custo e Uso

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A03** (aviso) widget kpi_apps: widget sem título
- **A03** (aviso) widget kpi_dbu: widget sem título
- **A03** (aviso) widget kpi_custo: widget sem título
- **A03** (aviso) widget chart_tendencia: widget sem título
- **A03** (aviso) widget chart_sku: widget sem título
- **A03** (aviso) widget table_apps: widget sem título
- **A03** (aviso) widget chart_equipe: widget sem título
- **A09** (aviso) página page_apps: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **E03** (aviso) widget kpi_apps: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_dbu: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_custo: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget table_apps: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E05** (aviso) widget kpi_apps: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_dbu: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_custo: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_tendencia: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_sku: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_apps: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_equipe: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## [Observabilidade] DataOps e Boas Praticas - Maturidade da Plataforma

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A03** (aviso) widget kpi_taxa_sucesso: widget sem título
- **A03** (aviso) widget kpi_tag_team: widget sem título
- **A03** (aviso) widget kpi_p95: widget sem título
- **A03** (aviso) widget kpi_equipes: widget sem título
- **A03** (aviso) widget kpi_pipelines_dlt: widget sem título
- **A03** (aviso) widget kpi_runs_ok: widget sem título
- **A03** (aviso) widget chart_serverless: widget sem título
- **A03** (aviso) widget chart_unity: widget sem título
- **A03** (aviso) widget chart_produtos: widget sem título
- **A03** (aviso) widget kpi_p50: widget sem título
- **A03** (aviso) widget kpi_p95_2: widget sem título
- **A03** (aviso) widget kpi_p99: widget sem título
- **A03** (aviso) widget table_produtos: widget sem título
- **A09** (aviso) página page_dataops: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_sla: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **E03** (aviso) widget kpi_taxa_sucesso: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_tag_team: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_p95: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_equipes: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_pipelines_dlt: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_runs_ok: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_p50: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_p95_2: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_p99: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget table_produtos: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E05** (aviso) widget kpi_taxa_sucesso: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_tag_team: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_p95: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_equipes: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_pipelines_dlt: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_runs_ok: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_serverless: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_unity: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_produtos: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_p50: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_p95_2: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_p99: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_produtos: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## [Observabilidade] DBSQL - Custo e Performance

- **A05** (aviso) widget 6064a1e4: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget 07ff9fe2: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget ebe52478: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget 786bde8d: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A07** (aviso) widget 0a7f14c8: eixo duplo (combo)
- **A09** (aviso) página 3c10256d: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **E03** (aviso) widget 15b7acad: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget 1cb0835b: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget df39f22f: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel
- **D02** (dica) dataset 07398605: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 0655a5b3: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 11611f07: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 566012fa: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 12c6b9d3: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset e4d4c1ff: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 57a475b4: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 663d0363: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)

## [Observabilidade] DBSQL Warehouse Monitor - SLA e Queries em Tempo Real

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A03** (aviso) widget kpi_total_queries: widget sem título
- **A03** (aviso) widget kpi_sla: widget sem título
- **A03** (aviso) widget kpi_p95: widget sem título
- **A03** (aviso) widget chart_sla_diario: widget sem título
- **A03** (aviso) widget chart_statement_types: widget sem título
- **A03** (aviso) widget chart_queries_hora: widget sem título
- **A03** (aviso) widget chart_latencia_warehouse: widget sem título
- **A03** (aviso) widget table_custo_warehouse: widget sem título
- **A03** (aviso) widget table_top_users: widget sem título
- **A03** (aviso) widget table_queries_alerta: widget sem título
- **A03** (aviso) widget table_top_lentas: widget sem título
- **A09** (aviso) página page_sla_overview: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_warehouse_custo: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_alertas_queries: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **E03** (aviso) widget kpi_total_queries: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_sla: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_p95: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget table_custo_warehouse: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_top_users: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_queries_alerta: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_top_lentas: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E05** (aviso) widget kpi_total_queries: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_sla: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_p95: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_sla_diario: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_statement_types: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_queries_hora: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_latencia_warehouse: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_custo_warehouse: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_top_users: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_queries_alerta: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_top_lentas: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## [Observabilidade] Delta Sharing - Consumo Externo de Dados

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A03** (aviso) widget kpi_recipients: widget sem título
- **A03** (aviso) widget kpi_shares: widget sem título
- **A03** (aviso) widget kpi_eventos: widget sem título
- **A03** (aviso) widget chart_eventos_dia: widget sem título
- **A03** (aviso) widget table_recipients: widget sem título
- **A03** (aviso) widget table_tabelas: widget sem título
- **A03** (aviso) widget table_billing: widget sem título
- **A09** (aviso) página page_delta_sharing: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_sharing_custo: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6)
- **E03** (aviso) widget kpi_recipients: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_shares: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_eventos: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget table_recipients: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_tabelas: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_billing: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E05** (aviso) widget kpi_recipients: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_shares: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_eventos: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_eventos_dia: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_recipients: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_tabelas: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_billing: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## [Observabilidade] DLT Pipelines - Custo e Performance

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A03** (aviso) widget kpi_pipelines: widget sem título
- **A03** (aviso) widget kpi_dbu: widget sem título
- **A03** (aviso) widget kpi_custo: widget sem título
- **A03** (aviso) widget chart_tier: widget sem título
- **A03** (aviso) widget chart_serverless: widget sem título
- **A03** (aviso) widget chart_tendencia: widget sem título
- **A03** (aviso) widget table_pipeline: widget sem título
- **A03** (aviso) widget table_runs: widget sem título
- **A09** (aviso) página page_dlt_custo: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_dlt_runs: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7)
- **E03** (aviso) widget kpi_pipelines: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_dbu: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_custo: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget table_pipeline: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_runs: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E05** (aviso) widget kpi_pipelines: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_dbu: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_custo: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_tier: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_serverless: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_tendencia: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_pipeline: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_runs: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## [Observabilidade] FinOps - Custo Unificado

- **A05** (aviso) página 3c10256d: KPI abaixo dos gráficos ou com altura menor que 3 (KPI abaixo do primeiro gráfico)
- **A05** (aviso) widget 744ac9bb: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget f62e1069: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A07** (aviso) widget 10ddd9f3: eixo duplo (combo)
- **A09** (aviso) página 3c10256d: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## [Observabilidade] FinOps Avancado - Custo Real com List Prices

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A03** (aviso) widget chart_custo_por_produto: widget sem título
- **A03** (aviso) widget chart_crescimento_mom: widget sem título
- **A03** (aviso) widget chart_dbu_tipo: widget sem título
- **A03** (aviso) widget table_custo_owner: widget sem título
- **A03** (aviso) widget table_custo_storage: widget sem título
- **A03** (aviso) widget table_top_jobs: widget sem título
- **A03** (aviso) widget table_spend_trend: widget sem título
- **A03** (aviso) widget table_retry: widget sem título
- **A03** (aviso) widget table_failed_cost: widget sem título
- **A08** (aviso) dataset ds_top_runs_custo_real: dataset que nenhum widget usa
- **A08** (aviso) dataset ds_dbu_por_produto_mes: dataset que nenhum widget usa
- **A08** (aviso) dataset ds_custo_por_tag: dataset que nenhum widget usa
- **A09** (aviso) página page_custo_real: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_jobs_analise: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **E03** (aviso) widget table_custo_owner: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_custo_storage: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_top_jobs: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_spend_trend: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_retry: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_failed_cost: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E05** (aviso) widget chart_custo_por_produto: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_crescimento_mom: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_dbu_tipo: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_custo_owner: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_custo_storage: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_top_jobs: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_spend_trend: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_retry: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_failed_cost: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel
- **D02** (dica) dataset ds_top_jobs_custo_real: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset ds_top_runs_custo_real: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset ds_spend_trend_7_14d: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset ds_failed_jobs_cost: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset ds_retry_patterns: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)

## [Observabilidade] Genie - Auditoria e Governanca

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A03** (aviso) widget counter_total_perguntas: widget sem título
- **A03** (aviso) widget counter_usuarios_distintos: widget sem título
- **A03** (aviso) widget counter_duracao_media: widget sem título
- **A03** (aviso) widget counter_duracao_total: widget sem título
- **A03** (aviso) widget chart_volume_usuario_dia: widget sem título
- **A03** (aviso) widget table_usuarios_mais_ativos: widget sem título
- **A03** (aviso) widget table_quem_perguntou_o_que: widget sem título
- **A05** (aviso) widget counter_total_perguntas: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget counter_usuarios_distintos: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget counter_duracao_media: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget counter_duracao_total: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A09** (aviso) página page_genie_auditoria: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **E03** (aviso) widget counter_total_perguntas: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget counter_usuarios_distintos: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget counter_duracao_media: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget counter_duracao_total: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget table_usuarios_mais_ativos: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_quem_perguntou_o_que: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E05** (aviso) widget counter_total_perguntas: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget counter_usuarios_distintos: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget counter_duracao_media: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget counter_duracao_total: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_volume_usuario_dia: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_usuarios_mais_ativos: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_quem_perguntou_o_que: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E09** (aviso) dataset ds_genie_quem_perguntou_o_que: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 1 nome(s) de 3 partes)
- **E09** (aviso) dataset ds_genie_volume_por_usuario_dia: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 1 nome(s) de 3 partes)
- **E09** (aviso) dataset ds_genie_usuarios_mais_ativos: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 1 nome(s) de 3 partes)
- **E09** (aviso) dataset ds_genie_metricas_gerais: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 1 nome(s) de 3 partes)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## [Observabilidade] Genie - Custo e Uso

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A03** (aviso) widget chart_volume_diario: widget sem título
- **A03** (aviso) widget table_volume_diario: widget sem título
- **A03** (aviso) widget table_por_usuario: widget sem título
- **A03** (aviso) widget chart_eventos_tipo: widget sem título
- **A03** (aviso) widget chart_idle_ativo: widget sem título
- **A03** (aviso) widget table_idle_ativo: widget sem título
- **A03** (aviso) widget table_top_queries: widget sem título
- **A09** (aviso) página page_genie_custo_uso: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **E03** (aviso) widget table_volume_diario: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_por_usuario: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_idle_ativo: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_top_queries: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E05** (aviso) widget chart_volume_diario: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_volume_diario: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_por_usuario: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_eventos_tipo: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_idle_ativo: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_idle_ativo: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_top_queries: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## [Observabilidade] Governanca de Tags - Compliance de Recursos

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A03** (aviso) widget chart_compliance: widget sem título
- **A03** (aviso) widget chart_custo_sem_tag: widget sem título
- **A03** (aviso) widget chart_tendencia: widget sem título
- **A03** (aviso) widget table_resumo: widget sem título
- **A03** (aviso) widget table_tags_values: widget sem título
- **A03** (aviso) widget table_jobs_sem_tag: widget sem título
- **A03** (aviso) widget table_clusters_sem_tag: widget sem título
- **A03** (aviso) widget table_warehouses_sem_tag: widget sem título
- **A09** (aviso) página page_compliance_overview: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_recursos_sem_tag: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **E03** (aviso) widget table_resumo: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_tags_values: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_jobs_sem_tag: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_clusters_sem_tag: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_warehouses_sem_tag: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E05** (aviso) widget chart_compliance: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_custo_sem_tag: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_tendencia: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_resumo: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_tags_values: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_jobs_sem_tag: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_clusters_sem_tag: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_warehouses_sem_tag: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel
- **D02** (dica) dataset ds_tags_resumo: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)

## [Observabilidade] Jobs - Operacoes e Custo

- **A05** (aviso) widget 6064a1e4: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget 07ff9fe2: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget ebe52478: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget 786bde8d: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A07** (aviso) widget 0a7f14c8: eixo duplo (combo)
- **A09** (aviso) página 3c10256d: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **E03** (aviso) widget 15b7acad: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget 1cb0835b: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget df39f22f: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget 7b287306: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget 784c0606: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget d3b8fa59: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget 1c4e5c8d: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget 55584cb1: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget 9a0cd5c5: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget d7b3fce8: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget 21e10894: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel
- **D02** (dica) dataset 07398605: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 0655a5b3: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 11611f07: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 12c6b9d3: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset e4d4c1ff: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset bc463c3f: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 8ee7685e: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 6e7c6490: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset a166c847: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 8cd4b39f: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset f5931b7b: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 1e4e16c0: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset da68cf08: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 9bbfcd27: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset fe4804e7: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 9f1b61ef: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 9738c1b0: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 9cc64b3d: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 747b8e0e: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 38f9cb3c: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)

## [Observabilidade] LakeFlow - Pipelines DLT

- **A03** (aviso) widget fdecdb9f: widget sem título
- **A03** (aviso) widget 58c3057b: widget sem título
- **A03** (aviso) widget 37451c2a: widget sem título
- **A03** (aviso) widget 13421b2c: widget sem título
- **A03** (aviso) widget decaf073: widget sem título
- **A04** (aviso) página 46d84a7d: página sem cabeçalho de texto no topo
- **A04** (aviso) página c43a692d: página sem cabeçalho de texto no topo
- **A04** (aviso) página e8d83167: página sem cabeçalho de texto no topo
- **A04** (aviso) página b8f2a0bb: página sem cabeçalho de texto no topo
- **A05** (aviso) página 400c64ef: KPI abaixo dos gráficos ou com altura menor que 3 (KPI abaixo do primeiro gráfico)
- **A05** (aviso) widget fdecdb9f: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A08** (aviso) dataset 55e67a70: dataset que nenhum widget usa
- **A09** (aviso) página 400c64ef: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página 46d84a7d: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página c43a692d: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página e8d83167: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página b8f2a0bb: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **E03** (aviso) widget d78e8e9d: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget da14f0b4: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget b0965d80: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget 7d55dfac: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget 1a469d4a: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget 1d1c9e47: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget 0534734c: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget c74f78c4: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget 07907825: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget 65417eb7: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget f8cef633: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget 32f9c968: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget d4675f9b: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget decaf073: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel
- **D02** (dica) dataset 290826a0: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 21f5a214: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 95e8c27f: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 43405052: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 7a6f77fd: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 1999ce6e: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset d7ec54ed: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset a5cd5fb8: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 3b209ef5: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset a1798302: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 5b65e781: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 6a28dc41: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset de4a6330: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset bd84e797: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset b1959191: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset d19d0cf8: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 7ca4ee39: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 387f6d69: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 19d27545: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 33954b12: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)

## [Observabilidade] Linhagem e Catalogo

- **A09** (aviso) página 3c10256d: linha da página com lacuna (não soma 12) (y=11,12,13,14,15,16,22,23…)
- **E03** (aviso) widget a44f3158: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget a203c3d6: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget b56a269d: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget e967e233: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget 3002d509: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel
- **D02** (dica) dataset cb97a7f0: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 21f428fa: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 203baf12: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)

## [Observabilidade] Plataforma - Visao da Grandiosidade

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A03** (aviso) widget kpi_tabelas: widget sem título
- **A03** (aviso) widget kpi_usuarios: widget sem título
- **A03** (aviso) widget kpi_jobs: widget sem título
- **A03** (aviso) widget kpi_notebooks: widget sem título
- **A03** (aviso) widget kpi_pipelines: widget sem título
- **A03** (aviso) widget kpi_warehouses: widget sem título
- **A03** (aviso) widget chart_dau: widget sem título
- **A03** (aviso) widget chart_volume_dia: widget sem título
- **A03** (aviso) widget chart_vol_mensal: widget sem título
- **A03** (aviso) widget chart_crescimento_tabelas: widget sem título
- **A03** (aviso) widget chart_dbu_anual: widget sem título
- **A03** (aviso) widget chart_storage: widget sem título
- **A03** (aviso) widget table_storage: widget sem título
- **A03** (aviso) widget table_top_users: widget sem título
- **A03** (aviso) widget chart_audit_dia: widget sem título
- **A03** (aviso) widget table_audit: widget sem título
- **A09** (aviso) página page_grandiosidade: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7)
- **A09** (aviso) página page_volume_mensal: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_storage_users: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_auditoria: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **E03** (aviso) widget kpi_tabelas: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_usuarios: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_jobs: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_notebooks: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_pipelines: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_warehouses: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget table_storage: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_top_users: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_audit: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E05** (aviso) widget kpi_tabelas: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_usuarios: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_jobs: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_notebooks: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_pipelines: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_warehouses: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_dau: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_volume_dia: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_vol_mensal: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_crescimento_tabelas: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_dbu_anual: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_storage: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_storage: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_top_users: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_audit_dia: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_audit: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E09** (aviso) dataset ds_storage_total: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 2 nome(s) de 3 partes)
- **E09** (aviso) dataset ds_crescimento_tabelas: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 1 nome(s) de 3 partes)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## [Observabilidade] Ranking de Ofensores - Anti-Padroes e Consumo por Usuario

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A03** (aviso) widget table_ranking: widget sem título
- **A03** (aviso) widget chart_anti_padroes: widget sem título
- **A03** (aviso) widget chart_top_tabelas: widget sem título
- **A09** (aviso) página page_ranking_ofensores: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **E03** (aviso) widget table_ranking: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E05** (aviso) widget table_ranking: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_anti_padroes: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_top_tabelas: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## [Observabilidade] Serverless e Model Serving - Custo e Uso

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A03** (aviso) widget kpi_total_dbu: widget sem título
- **A03** (aviso) widget kpi_jobs_serverless: widget sem título
- **A03** (aviso) widget kpi_notebooks_serverless: widget sem título
- **A03** (aviso) widget chart_serverless_tendencia: widget sem título
- **A03** (aviso) widget chart_performance_mode: widget sem título
- **A03** (aviso) widget chart_serverless_user: widget sem título
- **A03** (aviso) widget table_top_jobs: widget sem título
- **A03** (aviso) widget table_top_notebooks: widget sem título
- **A03** (aviso) widget chart_ms_diario: widget sem título
- **A03** (aviso) widget chart_ms_tipo: widget sem título
- **A03** (aviso) widget chart_ms_tag: widget sem título
- **A03** (aviso) widget table_ms_endpoints: widget sem título
- **A08** (aviso) dataset ds_serverless_por_tag: dataset que nenhum widget usa
- **A09** (aviso) página page_serverless: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_model_serving: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **E03** (aviso) widget kpi_total_dbu: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_jobs_serverless: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_notebooks_serverless: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget table_top_jobs: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_top_notebooks: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_ms_endpoints: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E05** (aviso) widget kpi_total_dbu: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_jobs_serverless: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_notebooks_serverless: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_serverless_tendencia: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_performance_mode: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_serverless_user: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_top_jobs: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_top_notebooks: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_ms_diario: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_ms_tipo: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_ms_tag: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_ms_endpoints: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## [Observabilidade] Unity AI Gateway - Genie e Modelos Externos

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A03** (aviso) widget chart_uso_diario: widget sem título
- **A03** (aviso) widget table_uso_usuario: widget sem título
- **A03** (aviso) widget table_gasto_provider: widget sem título
- **A03** (aviso) widget chart_gasto_diario: widget sem título
- **A09** (aviso) página page_ai_gateway: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **E03** (aviso) widget table_uso_usuario: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_gasto_provider: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E05** (aviso) widget chart_uso_diario: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_uso_usuario: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_gasto_provider: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_gasto_diario: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E09** (aviso) dataset ds_genie_uso_diario: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 1 nome(s) de 3 partes)
- **E09** (aviso) dataset ds_genie_uso_por_usuario: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 1 nome(s) de 3 partes)
- **E09** (aviso) dataset ds_gasto_externo_provider: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 1 nome(s) de 3 partes)
- **E09** (aviso) dataset ds_gasto_externo_diario: catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) (confirmar na tela: 1 nome(s) de 3 partes)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## [Observabilidade] Warehouse Events - Monitor de Capacidade e Atividade

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A03** (aviso) widget table_ativos: widget sem título
- **A03** (aviso) widget table_upscaled: widget sem título
- **A03** (aviso) widget chart_eventos_tipo: widget sem título
- **A03** (aviso) widget table_timeline: widget sem título
- **A03** (aviso) widget table_spill: widget sem título
- **A03** (aviso) widget table_shuffle: widget sem título
- **A03** (aviso) widget chart_gasto_produto: widget sem título
- **A03** (aviso) widget chart_gasto_workspace: widget sem título
- **A03** (aviso) widget table_custo_job: widget sem título
- **A03** (aviso) widget table_tabelas_usuario: widget sem título
- **A03** (aviso) widget table_usuarios_tabela: widget sem título
- **A03** (aviso) widget table_24h: widget sem título
- **A09** (aviso) página page_warehouse_events: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_performance: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_custo: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_acesso_tabelas: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **E03** (aviso) widget table_ativos: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_upscaled: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_timeline: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_spill: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_shuffle: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_custo_job: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_tabelas_usuario: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_usuarios_tabela: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_24h: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E05** (aviso) widget table_ativos: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_upscaled: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_eventos_tipo: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_timeline: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_spill: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_shuffle: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_gasto_produto: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_gasto_workspace: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_custo_job: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_tabelas_usuario: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_usuarios_tabela: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_24h: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## [Observabilidade] Workflows Advisor - Analise Avancada de Jobs

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A03** (aviso) widget kpi_custo_total: widget sem título
- **A03** (aviso) widget kpi_total_runs: widget sem título
- **A03** (aviso) widget kpi_total_jobs: widget sem título
- **A03** (aviso) widget chart_custo_diario: widget sem título
- **A03** (aviso) widget chart_runs_estado: widget sem título
- **A03** (aviso) widget chart_custo_sku: widget sem título
- **A03** (aviso) widget chart_custo_tag: widget sem título
- **A03** (aviso) widget table_top_jobs_custo: widget sem título
- **A03** (aviso) widget chart_runs_diarios: widget sem título
- **A03** (aviso) widget chart_duracao_p95: widget sem título
- **A03** (aviso) widget chart_concorrencia: widget sem título
- **A03** (aviso) widget table_latest_runs: widget sem título
- **A03** (aviso) widget table_over_under: widget sem título
- **A03** (aviso) widget chart_taxa_falha: widget sem título
- **A03** (aviso) widget chart_trigger_falha: widget sem título
- **A03** (aviso) widget table_custo_desperdicado: widget sem título
- **A03** (aviso) widget chart_custo_semanal: widget sem título
- **A03** (aviso) widget chart_concorrencia_tend: widget sem título
- **A09** (aviso) página page_resumo_custo: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_metricas_runs: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_rightsizing: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página page_tendencia: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **E03** (aviso) widget kpi_custo_total: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_total_runs: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget kpi_total_jobs: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: counter versão 3 (esperada 2))
- **E03** (aviso) widget table_top_jobs_custo: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_latest_runs: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_over_under: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E03** (aviso) widget table_custo_desperdicado: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 3 (esperada 2))
- **E05** (aviso) widget kpi_custo_total: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_total_runs: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget kpi_total_jobs: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_custo_diario: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_runs_estado: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_custo_sku: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_custo_tag: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_top_jobs_custo: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_runs_diarios: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_duracao_p95: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_concorrencia: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_latest_runs: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_over_under: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_taxa_falha: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_trigger_falha: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget table_custo_desperdicado: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_custo_semanal: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **E05** (aviso) widget chart_concorrencia_tend: encoding sem o campo correspondente na consulta do widget (confirmar na tela: consulta sem fields)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## [Observabilidade] Workspace - Visao Geral

- **A03** (aviso) widget totalUsage: widget sem título
- **A03** (aviso) widget group_key_usage_time_series: widget sem título
- **A03** (aviso) widget s2Title: widget sem título
- **A03** (aviso) widget custom_tag_key_value_pairs_usage_time_series: widget sem título
- **A03** (aviso) widget s3Title: widget sem título
- **A03** (aviso) widget rank_key_usage_time_series: widget sem título
- **A04** (aviso) página page1: página sem cabeçalho de texto no topo
- **A05** (aviso) widget totalUsage: KPI abaixo dos gráficos ou com altura menor que 3 (altura 1)
- **A05** (aviso) widget s2Title: KPI abaixo dos gráficos ou com altura menor que 3 (altura 1)
- **A05** (aviso) widget tagMatchPercentage: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget s3Title: KPI abaixo dos gráficos ou com altura menor que 3 (altura 1)
- **A09** (aviso) página page1: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **E03** (aviso) widget group_key_usage_overtime: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget custom_tag_key_value_pairs_usage_overtime: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget rank_key_usage_overtime: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel
- **D02** (dica) dataset select_workspace: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset select_tag_key: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset select_rank_key: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset usage_total: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset usage_overview: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset usage_overview_overtime: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset usage_analyze_tags_match: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset usage_analyze_tags: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset usage_analyze_tags_overtime: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset usage_analyze_top_spending: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset usage_analyze_top_spending_overtime: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)

## Databricks Model Serving Cost

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A03** (aviso) widget fbca806f: widget sem título
- **A09** (aviso) página 71858402: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **E03** (aviso) widget f416fc56: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget 302218a7: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel
- **D02** (dica) dataset 16afdf32: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 6bc00bf9: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset e0b182aa: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 64882be7: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset b7f9af13: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset fc1ecaa6: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset a589bd23: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)

## Databricks Workflow Advisor

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A03** (aviso) widget 4ecc468e: widget sem título
- **A03** (aviso) widget ebef103b: widget sem título
- **A05** (aviso) widget e7408b33: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget a6a8cf67: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget fe7e3fed: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget 65958053: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget 2b1f809f: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget 853c774f: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget ec4b8419: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget e0bba5fc: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget 2b023375: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget bcbaa618: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget 5d90eaa5: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget 4bdea680: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget 8718854a: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget bcda5345: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget db6abb0f: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget ac6243ba: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget 6407ac55: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A05** (aviso) widget 1ee7908c: KPI abaixo dos gráficos ou com altura menor que 3 (altura 2)
- **A09** (aviso) página d63f88fd: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **A09** (aviso) página b67f33b2: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **E03** (aviso) widget 4ecc468e: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **E03** (aviso) widget ebef103b: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel
- **D02** (dica) dataset 57b1e8c8: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset 4e2dddd3: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)

## FOCUS - Big Numbers da Arquitetura

- **A08** (aviso) dataset story_big_numbers: dataset que nenhum widget usa
- **A08** (aviso) dataset architecture_scorecard: dataset que nenhum widget usa
- **A08** (aviso) dataset data_movement_monthly: dataset que nenhum widget usa
- **A08** (aviso) dataset dataops_practices: dataset que nenhum widget usa
- **A09** (aviso) página focus_big_numbers_arquitetura_page: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel
- **D02** (dica) dataset story_big_numbers: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset architecture_scorecard: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset data_movement_monthly: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset dataops_practices: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)

## FOCUS - DataOps Tecnico

- **A08** (aviso) dataset focus_tech_allocation: dataset que nenhum widget usa
- **A08** (aviso) dataset focus_tech_dataops: dataset que nenhum widget usa
- **A08** (aviso) dataset focus_tech_opportunities: dataset que nenhum widget usa
- **A09** (aviso) página focus_tech_page: linha da página com lacuna (não soma 12) (y=0,1,2,3,4)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## FOCUS - DBSQL Monitoring

- **A08** (aviso) dataset focus_dbsql_cost: dataset que nenhum widget usa
- **A08** (aviso) dataset focus_dbsql_top_warehouses: dataset que nenhum widget usa
- **A09** (aviso) página focus_dbsql_page: linha da página com lacuna (não soma 12) (y=0,1,2,3)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## FOCUS - Diretor de Dados e Engenharia

- **A08** (aviso) dataset director_briefing: dataset que nenhum widget usa
- **A08** (aviso) dataset dataops_practices: dataset que nenhum widget usa
- **A08** (aviso) dataset executive_summary: dataset que nenhum widget usa
- **A08** (aviso) dataset executive_risks: dataset que nenhum widget usa
- **A09** (aviso) página focus_diretor_dados_engenharia_page: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel
- **D02** (dica) dataset director_briefing: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset dataops_practices: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset executive_summary: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset executive_risks: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)

## FOCUS - Executivo Lideranca

- **A08** (aviso) dataset executive_summary: dataset que nenhum widget usa
- **A08** (aviso) dataset executive_scorecard: dataset que nenhum widget usa
- **A08** (aviso) dataset executive_risk_register: dataset que nenhum widget usa
- **A08** (aviso) dataset executive_trends: dataset que nenhum widget usa
- **A09** (aviso) página focus_executivo_lideranca_page: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel
- **D02** (dica) dataset executive_summary: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset executive_scorecard: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset executive_risk_register: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)

## FOCUS - FinOps Executivo

- **A08** (aviso) dataset focus_exec_summary: dataset que nenhum widget usa
- **A08** (aviso) dataset focus_exec_trends: dataset que nenhum widget usa
- **A08** (aviso) dataset focus_exec_opportunities: dataset que nenhum widget usa
- **A09** (aviso) página focus_exec_page: linha da página com lacuna (não soma 12) (y=0,1,2,3,4)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## FOCUS - Grandiosidade da Plataforma

- **A08** (aviso) dataset platform_scale_snapshot: dataset que nenhum widget usa
- **A08** (aviso) dataset platform_inventory_scorecard: dataset que nenhum widget usa
- **A08** (aviso) dataset platform_data_movement_daily: dataset que nenhum widget usa
- **A08** (aviso) dataset platform_data_movement_monthly: dataset que nenhum widget usa
- **A08** (aviso) dataset platform_data_movement_yearly: dataset que nenhum widget usa
- **A08** (aviso) dataset platform_adoption_daily: dataset que nenhum widget usa
- **A08** (aviso) dataset platform_job_runs_daily: dataset que nenhum widget usa
- **A09** (aviso) página focus_platform_grandiosidade_page: linha da página com lacuna (não soma 12) (y=0,1,2,3,4,5,6,7…)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel
- **D02** (dica) dataset platform_scale_snapshot: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset platform_inventory_scorecard: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset platform_data_movement_daily: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset platform_data_movement_monthly: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset platform_data_movement_yearly: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset platform_adoption_daily: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset platform_job_runs_daily: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)

## FOCUS - Serverless e Storage

- **A08** (aviso) dataset focus_serverless_cost: dataset que nenhum widget usa
- **A08** (aviso) dataset focus_default_storage_space: dataset que nenhum widget usa
- **A09** (aviso) página focus_serverless_storage_page: linha da página com lacuna (não soma 12) (y=0,1,2,3)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## FOCUS - Usage, Budget e Tags

- **A08** (aviso) dataset focus_usage_by_tag_status: dataset que nenhum widget usa
- **A08** (aviso) dataset focus_most_expensive_untagged: dataset que nenhum widget usa
- **A08** (aviso) dataset focus_budget_proxy: dataset que nenhum widget usa
- **A09** (aviso) página focus_usage_tags_page: linha da página com lacuna (não soma 12) (y=0,1,2,3)
- **P05** (aviso) painel: publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## DQX Quality Overview

- **A01** (aviso) painel: painel sem tema (uiSettings.theme)
- **A04** (aviso) página overview: página sem cabeçalho de texto no topo
- **E03** (aviso) widget recent_runs_table: versão do widget diferente da do tipo, ou tipo desconhecido (confirmar na tela: table versão 1 (esperada 2))
- **D01** (dica) painel: sem espaço Genie ligado ao painel

## Regras

| Código | Nível | O que confere | De onde vem |
|---|---|---|---|
| E01 | erro | página sem pageType válido | skill aibi-dashboards: estrutura |
| E02 | erro | linha de queryLines sem espaço ou quebra no fim (as linhas se juntam) | skill aibi-dashboards |
| E03 | erro | versão do widget diferente da do tipo, ou tipo desconhecido | skill aibi-dashboards: índice |
| E04 | erro | widget sem consulta ou apontando para dataset que não está no painel | skill aibi-dashboards |
| E05 | erro | encoding sem o campo correspondente na consulta do widget | skill aibi-dashboards |
| E06 | erro | filtro sem a consulta ou sem o campo | skill aibi-dashboards: filtros |
| E07 | erro | nome de widget ou de dataset repetido | skill aibi-dashboards |
| E08 | erro | widgets sobrepostos ou fora da grade de 12 colunas | skill aibi-dashboards: grade |
| E09 | erro | catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) | skill; P22 |
| E10 | erro | mais de um comando SQL no dataset | skill aibi-dashboards |
| A01 | aviso | painel sem tema (uiSettings.theme) | skill; docs/marca |
| A02 | aviso | cor fora da fonte única ou paleta de séries fora de ordem | docs/marca/marca.json; L97 |
| A03 | aviso | widget sem título | skill aibi-dashboards |
| A04 | aviso | página sem cabeçalho de texto no topo | skill aibi-dashboards; P22 |
| A05 | aviso | KPI abaixo dos gráficos ou com altura menor que 3 | skill aibi-dashboards |
| A06 | aviso | contador com cor (estado vai com rótulo, não com cor) | skill dataviz |
| A07 | aviso | eixo duplo (combo) | skill dataviz: um eixo só |
| A08 | aviso | dataset que nenhum widget usa | skill aibi-dashboards |
| A09 | aviso | linha da página com lacuna (não soma 12) | skill aibi-dashboards: grade |
| A10 | aviso | nome de widget com caractere fora de [A-Za-z0-9_-] | skill aibi-dashboards |
| A11 | aviso | consulta ou schema do painel na camada bruta (bronze, silver, landing) | P01, P22 |
| A12 | aviso | formato compacto sem casas decimais | skill aibi-dashboards |
| D01 | dica | sem espaço Genie ligado ao painel | P21, P22 |
| D02 | dica | SELECT * no dataset (coluna nova ou removida muda o painel sem aviso) | P22 |
| C01 | erro | consulta do dataset falha no warehouse | P22; L41 |
| C02 | erro | dataset sem dado (0 linhas) | P22 |
| C03 | erro | widget usa coluna que o dataset não devolve | skill aibi-dashboards |
| C04 | erro | consulta do widget não compila (EXPLAIN) | skill aibi-dashboards |
| C05 | aviso | dataset com parâmetro ou por asset_name: só os widgets foram conferidos | P22 |
| C06 | aviso | widget sem linhas (--executar-widgets) | P22 |
| C07 | aviso | formato de percentual com valor fora de 0 a 1 (--executar-widgets) | skill aibi-dashboards |
| C08 | aviso | mais de 8 categorias na cor (--executar-widgets) | skill dataviz |
| P01 | erro | painel do bundle não está no workspace | R7; P22 |
| P02 | erro | painel na lixeira | P22 |
| P03 | erro | painel não publicado | P22 |
| P04 | erro | dataset sem catálogo ou schema no workspace, ou diferente do bundle | skill aibi-dashboards |
| P05 | aviso | publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas) | P22 |
| P06 | aviso | rascunho mais novo que a versão publicada | P22 |
| P07 | aviso | o painel do workspace difere do arquivo do repositório (deriva) | AGENTS: fonte × gerado |
| P08 | aviso | warehouse do painel diferente do bundle | P22 |

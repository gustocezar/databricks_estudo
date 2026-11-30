-- RASCUNHO, não aplicado (30/11/2026). Descrição dos ativos de outros donos sem descrição (regra DOC01).
-- As 22 views quebradas recebem a descrição no conserto_views_billing.sql. Revise o texto com o dono antes de aplicar.

COMMENT ON TABLE finops.observability.v_focus_currency_options IS 'Moedas disponíveis para mostrar o custo no framework FinOps antigo.';
COMMENT ON TABLE finops.observability.v_focus_platform_adoption_daily IS 'Adoção diária da plataforma pelos logs de auditoria: usuários ativos, sessões e eventos.';
COMMENT ON TABLE finops.observability.v_focus_platform_data_movement_daily IS 'Movimento de dados por dia: bytes e linhas lidos, escritos e embaralhados (shuffle).';
COMMENT ON TABLE finops.observability.v_focus_platform_data_movement_monthly IS 'Movimento de dados por mês, com o pico diário de usuários ativos.';
COMMENT ON TABLE finops.observability.v_focus_platform_data_movement_yearly IS 'Movimento de dados por ano, com o pico diário de usuários ativos.';
COMMENT ON TABLE finops.observability.v_focus_platform_job_runs_daily IS 'Execuções de job por dia: total, em aberto, com sucesso e com falha ou parada.';
COMMENT ON TABLE finops.observability.v_focus_price_config IS 'Configuração de preço do framework FinOps antigo: desconto global, câmbio USD/BRL e moeda padrão.';
COMMENT ON TABLE finops.observability.v_focus_price_mode_options IS 'Modos de preço disponíveis (lista ou com desconto) e o que cada um significa.';
COMMENT ON TABLE finops.observability.v_focus_specific_discounts IS 'Descontos específicos por produto e SKU usados no cálculo do custo.';
COMMENT ON TABLE main.dqx_studio.dq_metrics IS 'Métricas de cada execução do DQX Studio por regra e tabela (tabela do app DQX Studio).';
COMMENT ON TABLE main.dqx_studio.dq_migrations IS 'Versões de esquema aplicadas pelo app DQX Studio.';
COMMENT ON TABLE main.dqx_studio.dq_profiling_results IS 'Resultados de perfilamento de tabelas feitos pelo DQX Studio.';
COMMENT ON TABLE main.dqx_studio.dq_quarantine_records IS 'Linhas reprovadas pelas checagens do DQX Studio, com a linha original em row_data (contém dado pessoal: CPF e e-mail).';
COMMENT ON TABLE main.dqx_studio.dq_run_configs IS 'Configuração usada em cada execução do DQX Studio.';
COMMENT ON TABLE main.dqx_studio.dq_user_table_entitlements IS 'Permissões verificadas por usuário e tabela no DQX Studio (contém e-mail de usuário).';
COMMENT ON TABLE main.dqx_studio.dq_validation_runs IS 'Execuções de validação do DQX Studio: linhas avaliadas, com erro e com aviso.';
COMMENT ON TABLE main.dqx_studio_genie.dim_dq_monitored_tables IS 'Tabelas monitoradas pelo DQX Studio, com agenda e dono, preparadas para a Genie.';
COMMENT ON TABLE main.dqx_studio_genie.dim_dq_rules IS 'Regras do registro do DQX Studio, com dimensão, severidade e modo, preparadas para a Genie.';
COMMENT ON TABLE main.dqx_studio_genie.v_dq_check_attribution IS 'Ligação de cada checagem à regra do registro, à tabela e à dimensão de qualidade.';
COMMENT ON TABLE main.dqx_studio_genie.v_dq_check_results IS 'Resultado de cada checagem do DQX Studio por execução, com a nota e os erros.';
COMMENT ON TABLE main.dqx_studio_genie.v_dq_check_results_asof IS 'Resultado das checagens na data de referência, marcando a execução mais recente.';
COMMENT ON TABLE main.observabilidade_dev.active_clusters_wo_auto_termination IS 'Clusters ativos sem autodesligamento (auto termination).';
COMMENT ON TABLE main.observabilidade_dev.all_total_cost_and_quantity_workload IS 'Custo e DBUs por dia, workspace, tipo de carga e SKU.';
COMMENT ON TABLE main.observabilidade_dev.cluster_with_no_spot_instances IS 'Clusters que não usam instâncias spot.';
COMMENT ON TABLE main.observabilidade_dev.clusters_without_policy IS 'Clusters sem política de cluster, com a situação das tags.';
COMMENT ON TABLE main.observabilidade_dev.hist_table_history IS 'Histórico de operações das tabelas (DESCRIBE HISTORY) coletado pelo bundle de observabilidade.';
COMMENT ON TABLE main.observabilidade_dev.hist_table_size IS 'Histórico de tamanho e de arquivos das tabelas coletado pelo bundle de observabilidade.';
COMMENT ON TABLE main.observabilidade_dev.idle_warehouse IS 'SQL warehouses ociosos, com tamanho e tempo de autodesligamento.';
COMMENT ON TABLE main.observabilidade_dev.jobs_no_scaling IS 'Jobs sem autoescala, com o criador e o total de execuções.';
COMMENT ON TABLE main.observabilidade_dev.objects_without_tags_best_practices IS 'Clusters sem as tags de boas práticas.';
COMMENT ON TABLE main.observabilidade_dev.policy_compliance_summary IS 'Conformidade das políticas de cluster: violações de autodesligamento e de tags.';
COMMENT ON TABLE main.observabilidade_dev.serverless_usage_metrics IS 'Custo e DBUs serverless por dia, workspace e produto.';
COMMENT ON TABLE main.observabilidade_dev.workspace_health_summary IS 'Resumo de saúde do workspace em métricas e totais.';
COMMENT ON TABLE workspace.default.vw_billing_precos_atuais IS 'Preços de lista por SKU e nuvem, com a vigência de cada preço.';

-- RASCUNHO, não aplicado (30/11/2026). Conserta as 22 views que quebraram (regra USO03 da conformidade) e já
-- grava a descrição de cada uma (regra DOC01). Dono: quem responde por finops.observability e workspace.default;
-- pela decisão em vigor no AGENTS.md, o pos_venda só lê esses objetos. Aplique só com a decisão do dono.
--
-- Causa: as views base selecionam usage_metadata inteiro de system.billing.usage. A view guardou o tipo do STRUCT da
-- época; a tabela de sistema ganhou subcampos e o cast falha em todas as dependentes.
-- Conserto: recriar com WITH SCHEMA EVOLUTION, que acompanha mudanças de tipo na origem, na ordem de dependência.
-- A definição de cada view é a atual (information_schema.views de 30/11), sem mudança de lógica.

USE CATALOG finops;
USE SCHEMA observability;

CREATE OR REPLACE VIEW v_focus_cost_usage WITH SCHEMA EVOLUTION
COMMENT 'Base FOCUS do framework FinOps antigo: cada linha de system.billing.usage com preço de lista, desconto e moeda escolhida.'
AS WITH active_config AS (
  SELECT
    max_by(default_price_mode, fx_rate_date) AS default_price_mode,
    max_by(default_currency, fx_rate_date) AS default_currency,
    max_by(usd_to_brl_rate, fx_rate_date) AS usd_to_brl_rate,
    max(fx_rate_date) AS fx_rate_date,
    max_by(global_discount_pct, fx_rate_date) AS global_discount_pct
  FROM v_focus_price_config
),
usage_with_list_price AS (
  SELECT
    u.account_id,
    u.workspace_id,
    coalesce(w.workspace_name, CAST(u.workspace_id AS STRING)) AS workspace_name,
    u.cloud,
    u.sku_name,
    u.usage_start_time,
    u.usage_end_time,
    DATE(u.usage_start_time) AS usage_date,
    u.billing_origin_product,
    u.usage_quantity,
    u.usage_unit,
    u.usage_type,
    u.usage_metadata,
    u.product_features,
    u.usage_metadata.job_id AS job_id,
    u.usage_metadata.cluster_id AS cluster_id,
    u.usage_metadata.warehouse_id AS warehouse_id,
    u.usage_metadata.dlt_pipeline_id AS pipeline_id,
    u.identity_metadata.run_as AS run_as,
    u.custom_tags,
    lp.pricing.default AS list_unit_price_usd,
    u.usage_quantity * lp.pricing.default AS list_cost_usd
  FROM system.billing.usage u
  LEFT JOIN system.access.workspaces_latest w
    ON u.workspace_id = w.workspace_id
  LEFT JOIN system.billing.list_prices lp
    ON u.cloud = lp.cloud
    AND u.sku_name = lp.sku_name
    AND u.usage_start_time >= lp.price_start_time
    AND (u.usage_end_time <= lp.price_end_time OR lp.price_end_time IS NULL)
),
priced AS (
  SELECT
    u.*,
    cfg.default_price_mode AS price_mode,
    cfg.default_currency AS currency,
    cfg.usd_to_brl_rate,
    cfg.fx_rate_date,
    coalesce(sd.discount_pct, cfg.global_discount_pct, CAST(0 AS DECIMAL(18, 6))) AS applied_discount_pct,
    u.list_cost_usd * (1 - coalesce(sd.discount_pct, cfg.global_discount_pct, CAST(0 AS DECIMAL(18, 6)))) AS contracted_cost_usd,
    u.list_cost_usd * (1 - coalesce(sd.discount_pct, cfg.global_discount_pct, CAST(0 AS DECIMAL(18, 6)))) AS effective_cost_usd
  FROM usage_with_list_price u
  CROSS JOIN active_config cfg
  LEFT JOIN v_focus_specific_discounts sd
    ON (sd.cloud IS NULL OR sd.cloud = u.cloud)
    AND (sd.sku_name IS NULL OR sd.sku_name = u.sku_name)
    AND (sd.billing_origin_product IS NULL OR sd.billing_origin_product = u.billing_origin_product)
)
SELECT
  *,
  CASE price_mode
    WHEN 'LIST' THEN list_cost_usd
    WHEN 'CONTRACTED' THEN contracted_cost_usd
    WHEN 'EFFECTIVE' THEN effective_cost_usd
    ELSE list_cost_usd
  END AS selected_cost_usd,
  CASE currency
    WHEN 'BRL' THEN
      CASE price_mode
        WHEN 'LIST' THEN list_cost_usd
        WHEN 'CONTRACTED' THEN contracted_cost_usd
        WHEN 'EFFECTIVE' THEN effective_cost_usd
        ELSE list_cost_usd
      END * usd_to_brl_rate
    ELSE
      CASE price_mode
        WHEN 'LIST' THEN list_cost_usd
        WHEN 'CONTRACTED' THEN contracted_cost_usd
        WHEN 'EFFECTIVE' THEN effective_cost_usd
        ELSE list_cost_usd
      END
  END AS selected_cost,
  CASE
    WHEN currency = 'BRL' THEN 'BRL'
    ELSE 'USD'
  END AS selected_currency
FROM priced;

USE CATALOG workspace;
USE SCHEMA default;

CREATE OR REPLACE VIEW vw_billing_custo_usd WITH SCHEMA EVOLUTION
COMMENT 'Custo em USD de cada linha do system.billing.usage pelo preço de lista vigente.'
AS SELECT
  u.account_id,
  u.workspace_id,
  u.usage_date,
  u.usage_start_time,
  u.usage_end_time,
  u.billing_origin_product,
  u.sku_name,
  u.cloud,
  u.usage_quantity                                       AS quantidade_dbu,
  lp.pricing.default                                      AS preco_unitario_usd,
  ROUND(u.usage_quantity * lp.pricing.default, 6)         AS custo_usd,
  u.custom_tags,
  u.usage_metadata,
  u.product_features
FROM system.billing.usage u
INNER JOIN system.billing.list_prices lp
  ON u.cloud = lp.cloud
  AND u.sku_name = lp.sku_name
  AND u.usage_start_time >= lp.price_start_time
  AND (u.usage_end_time <= lp.price_end_time OR lp.price_end_time IS NULL);

USE CATALOG finops;
USE SCHEMA observability;

CREATE OR REPLACE VIEW v_focus_cost_allocation WITH SCHEMA EVOLUTION
COMMENT 'Custo FOCUS por recurso (job, cluster, warehouse) no período de uso, para alocação.'
AS SELECT
  workspace_id,
  workspace_name,
  billing_origin_product,
  sku_name,
  coalesce(job_id, pipeline_id, warehouse_id, cluster_id, 'unallocated') AS resource_id,
  CASE
    WHEN job_id IS NOT NULL THEN 'JOB'
    WHEN pipeline_id IS NOT NULL THEN 'PIPELINE'
    WHEN warehouse_id IS NOT NULL THEN 'WAREHOUSE'
    WHEN cluster_id IS NOT NULL THEN 'CLUSTER'
    ELSE 'UNALLOCATED'
  END AS resource_type,
  run_as,
  selected_currency,
  price_mode,
  min(usage_date) AS first_usage_date,
  max(usage_date) AS last_usage_date,
  sum(usage_quantity) AS usage_quantity,
  sum(list_cost_usd) AS list_cost_usd,
  sum(contracted_cost_usd) AS contracted_cost_usd,
  sum(effective_cost_usd) AS effective_cost_usd,
  sum(selected_cost) AS selected_cost
FROM v_focus_cost_usage
GROUP BY
  workspace_id,
  workspace_name,
  billing_origin_product,
  sku_name,
  coalesce(job_id, pipeline_id, warehouse_id, cluster_id, 'unallocated'),
  CASE
    WHEN job_id IS NOT NULL THEN 'JOB'
    WHEN pipeline_id IS NOT NULL THEN 'PIPELINE'
    WHEN warehouse_id IS NOT NULL THEN 'WAREHOUSE'
    WHEN cluster_id IS NOT NULL THEN 'CLUSTER'
    ELSE 'UNALLOCATED'
  END,
  run_as,
  selected_currency,
  price_mode;

CREATE OR REPLACE VIEW v_focus_cost_trends WITH SCHEMA EVOLUTION
COMMENT 'Tendência diária do custo FOCUS por produto e workspace, com a variação sobre o dia anterior.'
AS SELECT
  usage_date,
  workspace_id,
  workspace_name,
  billing_origin_product,
  selected_currency,
  price_mode,
  sum(selected_cost) AS selected_cost,
  sum(list_cost_usd) AS list_cost_usd,
  sum(contracted_cost_usd) AS contracted_cost_usd,
  sum(effective_cost_usd) AS effective_cost_usd,
  sum(selected_cost) - lag(sum(selected_cost), 1) OVER (
    PARTITION BY workspace_id, billing_origin_product, selected_currency, price_mode
    ORDER BY usage_date
  ) AS selected_cost_delta_day,
  CASE
    WHEN lag(sum(selected_cost), 1) OVER (
      PARTITION BY workspace_id, billing_origin_product, selected_currency, price_mode
      ORDER BY usage_date
    ) = 0 THEN NULL
    ELSE 100 * (
      sum(selected_cost) - lag(sum(selected_cost), 1) OVER (
        PARTITION BY workspace_id, billing_origin_product, selected_currency, price_mode
        ORDER BY usage_date
      )
    ) / lag(sum(selected_cost), 1) OVER (
      PARTITION BY workspace_id, billing_origin_product, selected_currency, price_mode
      ORDER BY usage_date
    )
  END AS selected_cost_delta_pct_day
FROM v_focus_cost_usage
GROUP BY
  usage_date,
  workspace_id,
  workspace_name,
  billing_origin_product,
  selected_currency,
  price_mode;

CREATE OR REPLACE VIEW v_focus_dataops_health WITH SCHEMA EVOLUTION
COMMENT 'Saúde DataOps dos jobs: custo e situação de cada job no período.'
AS WITH job_cost AS (
  SELECT
    workspace_id,
    workspace_name,
    job_id,
    selected_currency,
    price_mode,
    sum(selected_cost) AS selected_cost
  FROM v_focus_cost_usage
  WHERE job_id IS NOT NULL
  GROUP BY workspace_id, workspace_name, job_id, selected_currency, price_mode
),
latest_jobs AS (
  SELECT
    workspace_id,
    job_id,
    name AS job_name,
    change_time,
    ROW_NUMBER() OVER (PARTITION BY workspace_id, job_id ORDER BY change_time DESC) AS rn
  FROM system.lakeflow.jobs
)
SELECT
  c.workspace_id,
  c.workspace_name,
  c.job_id,
  coalesce(j.job_name, c.job_id) AS job_name,
  c.selected_currency,
  c.price_mode,
  c.selected_cost,
  CASE
    WHEN c.selected_cost >= 500 THEN 'HIGH_COST_DRIVER'
    WHEN c.selected_cost >= 100 THEN 'WATCHLIST'
    ELSE 'NORMAL'
  END AS dataops_status,
  j.change_time AS job_last_change_time
FROM job_cost c
LEFT JOIN latest_jobs j
  ON c.workspace_id = j.workspace_id
  AND c.job_id = j.job_id
  AND j.rn = 1;

CREATE OR REPLACE VIEW v_focus_dbsql_warehouse_cost WITH SCHEMA EVOLUTION
COMMENT 'Custo diário dos SQL warehouses, com as tags e a moeda escolhida.'
AS SELECT
  account_id,
  workspace_id,
  workspace_name,
  usage_date,
  warehouse_id,
  sku_name,
  selected_currency,
  price_mode,
  run_as,
  custom_tags,
  sum(usage_quantity) AS usage_quantity,
  sum(selected_cost) AS selected_cost,
  sum(list_cost_usd) AS list_cost_usd
FROM v_focus_cost_usage
WHERE billing_origin_product = 'SQL'
GROUP BY
  account_id,
  workspace_id,
  workspace_name,
  usage_date,
  warehouse_id,
  sku_name,
  selected_currency,
  price_mode,
  run_as,
  custom_tags;

CREATE OR REPLACE VIEW v_focus_default_storage_usage WITH SCHEMA EVOLUTION
COMMENT 'Uso e custo do armazenamento padrão (DSU) por metastore e catálogo.'
AS SELECT
  account_id,
  workspace_id,
  workspace_name,
  usage_date,
  usage_metadata.metastore_id AS metastore_id,
  usage_metadata.catalog_id AS catalog_id,
  usage_metadata.storage_api_type AS storage_api_type,
  usage_unit,
  selected_currency,
  price_mode,
  usage_type,
  sum(usage_quantity) AS dsu,
  sum(selected_cost) AS selected_cost,
  sum(list_cost_usd) AS list_cost_usd
FROM v_focus_cost_usage
WHERE billing_origin_product = 'DEFAULT_STORAGE'
GROUP BY
  account_id,
  workspace_id,
  workspace_name,
  usage_date,
  usage_metadata.metastore_id,
  usage_metadata.catalog_id,
  usage_metadata.storage_api_type,
  usage_unit,
  selected_currency,
  price_mode,
  usage_type;

CREATE OR REPLACE VIEW v_focus_model_serving_usage WITH SCHEMA EVOLUTION
COMMENT 'Uso e custo de Model Serving por endpoint e oferta.'
AS SELECT
  account_id,
  workspace_id,
  workspace_name,
  usage_date,
  usage_metadata.endpoint_id AS endpoint_id,
  usage_metadata.endpoint_name AS endpoint_name,
  product_features.model_serving.offering_type AS model_serving_offering_type,
  sku_name,
  selected_currency,
  price_mode,
  custom_tags,
  sum(usage_quantity) AS model_serving_dbus,
  sum(selected_cost) AS selected_cost,
  sum(list_cost_usd) AS list_cost_usd
FROM v_focus_cost_usage
WHERE billing_origin_product = 'MODEL_SERVING'
GROUP BY
  account_id,
  workspace_id,
  workspace_name,
  usage_date,
  usage_metadata.endpoint_id,
  usage_metadata.endpoint_name,
  product_features.model_serving.offering_type,
  sku_name,
  selected_currency,
  price_mode,
  custom_tags;

CREATE OR REPLACE VIEW v_focus_platform_inventory_scorecard WITH SCHEMA EVOLUTION
COMMENT 'Inventário da plataforma em indicadores, com o método de medição de cada um.'
AS WITH latest_storage AS (
  SELECT *
  FROM system.storage.table_metrics_history
  WHERE snapshot_date = (
    SELECT max(snapshot_date)
    FROM system.storage.table_metrics_history
  )
),
uc_tables AS (
  SELECT *
  FROM system.information_schema.tables
  WHERE table_schema <> 'information_schema'
    AND table_catalog <> 'system'
),
uc_columns AS (
  SELECT *
  FROM system.information_schema.columns
  WHERE table_schema <> 'information_schema'
    AND table_catalog <> 'system'
),
project_tags AS (
  SELECT
    coalesce(
      element_at(custom_tags, 'Project'),
      element_at(custom_tags, 'project'),
      element_at(custom_tags, 'PROJECT'),
      element_at(custom_tags, 'Projeto'),
      element_at(custom_tags, 'projeto')
    ) AS project_name
  FROM v_focus_cost_usage
  WHERE custom_tags IS NOT NULL
),
query_usage_30d AS (
  SELECT
    count(*) AS query_count_30d,
    round(sum(coalesce(read_bytes, 0)) / pow(1024, 4), 2) AS read_data_30d_terabytes,
    round(sum(coalesce(written_bytes, 0)) / pow(1024, 4), 2) AS inserted_data_30d_terabytes
  FROM system.query.history
  WHERE start_time >= current_date() - INTERVAL 30 DAYS
),
job_runs_30d AS (
  SELECT count(DISTINCT run_id) AS job_run_count_30d
  FROM system.lakeflow.job_run_timeline
  WHERE period_start_time >= current_date() - INTERVAL 30 DAYS
)
SELECT 'catalog_count' AS metric_name, count(DISTINCT table_catalog) AS metric_value, 'catalogs' AS metric_unit, 'Unity Catalog' AS metric_group, 'system.information_schema.tables' AS measurement_method FROM uc_tables
UNION ALL
SELECT 'schema_count', count(DISTINCT concat(table_catalog, '.', table_schema)), 'schemas', 'Unity Catalog', 'system.information_schema.tables' FROM uc_tables
UNION ALL
SELECT 'database_count', count(DISTINCT concat(table_catalog, '.', table_schema)), 'databases/schemas', 'Unity Catalog', 'system.information_schema.tables' FROM uc_tables
UNION ALL
SELECT 'table_count', count(*), 'tables', 'Unity Catalog', 'system.information_schema.tables' FROM uc_tables WHERE table_type <> 'VIEW'
UNION ALL
SELECT 'view_count', count(*), 'views', 'Unity Catalog', 'system.information_schema.tables' FROM uc_tables WHERE table_type = 'VIEW'
UNION ALL
SELECT 'column_count', count(*), 'columns', 'Unity Catalog', 'system.information_schema.columns' FROM uc_columns
UNION ALL
SELECT 'storage_active_gigabytes', coalesce(round(sum(coalesce(active_bytes, 0)) / pow(1024, 3), 2), 0), 'gigabytes', 'Storage', 'system.storage.table_metrics_history' FROM latest_storage
UNION ALL
SELECT 'storage_active_terabytes', coalesce(round(sum(coalesce(active_bytes, 0)) / pow(1024, 4), 2), 0), 'terabytes', 'Storage', 'system.storage.table_metrics_history' FROM latest_storage
UNION ALL
SELECT 'datalake_total_terabytes', coalesce(round(sum(coalesce(active_bytes, 0)) / pow(1024, 4), 2), 0), 'terabytes', 'Storage', 'system.storage.table_metrics_history active_bytes' FROM latest_storage
UNION ALL
SELECT 'storage_file_count', coalesce(sum(coalesce(active_files, 0)), 0), 'files', 'Storage', 'system.storage.table_metrics_history' FROM latest_storage
UNION ALL
SELECT 'project_count', count(DISTINCT project_name), 'projects', 'Governance', 'custom_tags Project/project/Projeto/projeto' FROM project_tags WHERE project_name IS NOT NULL AND trim(project_name) <> ''
UNION ALL
SELECT 'active_user_count_30d', count(DISTINCT to_json(user_identity)), 'users', 'Adoption', 'system.access.audit' FROM system.access.audit WHERE event_date >= current_date() - INTERVAL 30 DAYS
UNION ALL
SELECT 'notebook_activity_events_30d', sum(CASE WHEN lower(service_name) LIKE '%notebook%' OR lower(action_name) LIKE '%notebook%' THEN 1 ELSE 0 END), 'events', 'Adoption', 'system.access.audit' FROM system.access.audit WHERE event_date >= current_date() - INTERVAL 30 DAYS
UNION ALL
SELECT 'query_count_30d', query_count_30d, 'queries', 'Usage', 'system.query.history last 30 days' FROM query_usage_30d
UNION ALL
SELECT 'read_data_30d_terabytes', read_data_30d_terabytes, 'terabytes', 'Usage', 'system.query.history read_bytes last 30 days' FROM query_usage_30d
UNION ALL
SELECT 'inserted_data_30d_terabytes', inserted_data_30d_terabytes, 'terabytes', 'Usage', 'system.query.history written_bytes last 30 days' FROM query_usage_30d
UNION ALL
SELECT 'job_count', count(DISTINCT job_id), 'jobs', 'Lakeflow', 'system.lakeflow.jobs' FROM system.lakeflow.jobs WHERE delete_time IS NULL
UNION ALL
SELECT 'job_run_count_30d', job_run_count_30d, 'runs', 'Lakeflow', 'system.lakeflow.job_run_timeline last 30 days' FROM job_runs_30d
UNION ALL
SELECT 'pipeline_count', count(DISTINCT pipeline_id), 'pipelines', 'Lakeflow', 'system.lakeflow.pipelines' FROM system.lakeflow.pipelines WHERE delete_time IS NULL
UNION ALL
SELECT 'warehouse_count', count(DISTINCT warehouse_id), 'warehouses', 'Compute', 'system.compute.warehouses' FROM system.compute.warehouses WHERE delete_time IS NULL
UNION ALL
SELECT 'cluster_count', count(DISTINCT cluster_id), 'clusters', 'Compute', 'system.compute.clusters' FROM system.compute.clusters WHERE delete_time IS NULL
UNION ALL
SELECT 'model_serving_endpoint_count', count(DISTINCT endpoint_id), 'endpoints', 'AI', 'system.serving.served_entities' FROM system.serving.served_entities WHERE endpoint_delete_time IS NULL;

CREATE OR REPLACE VIEW v_focus_serverless_usage WITH SCHEMA EVOLUTION
COMMENT 'Uso e custo serverless por tipo de carga, com as tags e o run_as.'
AS SELECT
  account_id,
  workspace_id,
  workspace_name,
  usage_date,
  billing_origin_product,
  sku_name,
  coalesce(job_id, pipeline_id, warehouse_id, cluster_id, 'serverless-background') AS workload_id,
  CASE
    WHEN job_id IS NOT NULL THEN 'JOB'
    WHEN pipeline_id IS NOT NULL THEN 'PIPELINE_OR_MATERIALIZED_VIEW'
    WHEN warehouse_id IS NOT NULL THEN 'WAREHOUSE'
    WHEN billing_origin_product IN (
      'LAKEHOUSE_MONITORING',
      'PREDICTIVE_OPTIMIZATION',
      'FINE_GRAINED_ACCESS_CONTROL',
      'LAKEFLOW_CONNECT',
      'VECTOR_SEARCH',
      'CLEAN_ROOM',
      'ONLINE_TABLES'
    ) THEN 'BACKGROUND_SERVERLESS_FEATURE'
    ELSE 'SERVERLESS_OTHER'
  END AS workload_type,
  selected_currency,
  price_mode,
  run_as,
  custom_tags,
  sum(usage_quantity) AS usage_quantity,
  sum(selected_cost) AS selected_cost,
  sum(list_cost_usd) AS list_cost_usd
FROM v_focus_cost_usage
WHERE
  lower(sku_name) LIKE '%serverless%'
  OR billing_origin_product IN (
    'LAKEHOUSE_MONITORING',
    'PREDICTIVE_OPTIMIZATION',
    'FINE_GRAINED_ACCESS_CONTROL',
    'LAKEFLOW_CONNECT',
    'VECTOR_SEARCH',
    'CLEAN_ROOM',
    'ONLINE_TABLES'
  )
  OR pipeline_id IS NOT NULL
GROUP BY
  account_id,
  workspace_id,
  workspace_name,
  usage_date,
  billing_origin_product,
  sku_name,
  coalesce(job_id, pipeline_id, warehouse_id, cluster_id, 'serverless-background'),
  CASE
    WHEN job_id IS NOT NULL THEN 'JOB'
    WHEN pipeline_id IS NOT NULL THEN 'PIPELINE_OR_MATERIALIZED_VIEW'
    WHEN warehouse_id IS NOT NULL THEN 'WAREHOUSE'
    WHEN billing_origin_product IN (
      'LAKEHOUSE_MONITORING',
      'PREDICTIVE_OPTIMIZATION',
      'FINE_GRAINED_ACCESS_CONTROL',
      'LAKEFLOW_CONNECT',
      'VECTOR_SEARCH',
      'CLEAN_ROOM',
      'ONLINE_TABLES'
    ) THEN 'BACKGROUND_SERVERLESS_FEATURE'
    ELSE 'SERVERLESS_OTHER'
  END,
  selected_currency,
  price_mode,
  run_as,
  custom_tags;

CREATE OR REPLACE VIEW v_focus_usage_tags WITH SCHEMA EVOLUTION
COMMENT 'Custo por tag de uso (custom_tags), com a situação da marcação.'
AS SELECT
  account_id,
  workspace_id,
  workspace_name,
  usage_date,
  billing_origin_product,
  sku_name,
  usage_unit,
  selected_currency,
  price_mode,
  custom_tags,
  TRANSFORM(
    MAP_KEYS(custom_tags),
    (k, i) -> CONCAT(lower(k), '=', lower(MAP_VALUES(custom_tags)[i]))
  ) AS tag_pairs,
  CASE
    WHEN custom_tags IS NULL OR size(custom_tags) = 0 THEN 'UNTAGGED'
    ELSE 'TAGGED'
  END AS tag_status,
  sum(usage_quantity) AS usage_quantity,
  sum(selected_cost) AS selected_cost,
  sum(list_cost_usd) AS list_cost_usd
FROM v_focus_cost_usage
GROUP BY
  account_id,
  workspace_id,
  workspace_name,
  usage_date,
  billing_origin_product,
  sku_name,
  usage_unit,
  selected_currency,
  price_mode,
  custom_tags;

USE CATALOG workspace;
USE SCHEMA default;

CREATE OR REPLACE VIEW vw_billing_custo_diario_produto WITH SCHEMA EVOLUTION
COMMENT 'Custo diário em USD e DBUs por produto Databricks.'
AS SELECT
  usage_date,
  billing_origin_product AS produto,
  ROUND(SUM(custo_usd), 2)      AS custo_usd,
  ROUND(SUM(quantidade_dbu), 2) AS total_dbu
FROM vw_billing_custo_usd
GROUP BY 1, 2;

CREATE OR REPLACE VIEW vw_billing_custo_por_equipe WITH SCHEMA EVOLUTION
COMMENT 'Custo diário em USD por equipe e ambiente, pelas tags.'
AS SELECT
  usage_date,
  COALESCE(custom_tags['team'], 'sem-tag') AS equipe,
  COALESCE(custom_tags['environment'], 'sem-tag') AS ambiente,
  ROUND(SUM(custo_usd), 2) AS custo_usd
FROM vw_billing_custo_usd
GROUP BY 1, 2, 3;

USE CATALOG finops;
USE SCHEMA observability;

CREATE OR REPLACE VIEW v_focus_efficiency_opportunities WITH SCHEMA EVOLUTION
COMMENT 'Oportunidades de eficiência de custo por recurso, com a severidade e a ação recomendada.'
AS WITH allocation AS (
  SELECT * FROM v_focus_cost_allocation
)
SELECT
  workspace_id,
  workspace_name,
  resource_type,
  resource_id,
  billing_origin_product,
  sku_name,
  selected_currency,
  price_mode,
  selected_cost,
  CASE
    WHEN resource_type = 'UNALLOCATED' THEN 'HIGH'
    WHEN billing_origin_product = 'ALL_PURPOSE' AND selected_cost >= 100 THEN 'MEDIUM'
    WHEN selected_cost >= 500 THEN 'MEDIUM'
    ELSE 'LOW'
  END AS severity,
  CASE
    WHEN resource_type = 'UNALLOCATED' THEN 'Custo sem recurso tecnico alocado'
    WHEN billing_origin_product = 'ALL_PURPOSE' THEN 'Validar migracao para Jobs ou Serverless quando aplicavel'
    WHEN selected_cost >= 500 THEN 'Revisar top driver de custo'
    ELSE 'Monitorar tendencia'
  END AS finding,
  CASE
    WHEN resource_type = 'UNALLOCATED' THEN 'Adicionar tags e metadados de ownership'
    WHEN billing_origin_product = 'ALL_PURPOSE' THEN 'Comparar uso interativo versus job agendado'
    WHEN selected_cost >= 500 THEN 'Abrir analise FinOps com dono do recurso'
    ELSE 'Manter no backlog de observabilidade'
  END AS recommended_action
FROM allocation
WHERE selected_cost > 0;

CREATE OR REPLACE VIEW v_focus_platform_scale_snapshot WITH SCHEMA EVOLUTION
COMMENT 'Retrato da escala da plataforma em indicadores, com o método de medição.'
AS WITH latest_daily_movement AS (
  SELECT *
  FROM v_focus_platform_data_movement_daily
  WHERE metric_date = (
    SELECT max(metric_date)
    FROM v_focus_platform_data_movement_daily
  )
),
latest_monthly_movement AS (
  SELECT *
  FROM v_focus_platform_data_movement_monthly
  WHERE metric_month = (
    SELECT max(metric_month)
    FROM v_focus_platform_data_movement_monthly
  )
),
latest_yearly_movement AS (
  SELECT *
  FROM v_focus_platform_data_movement_yearly
  WHERE metric_year = (
    SELECT max(metric_year)
    FROM v_focus_platform_data_movement_yearly
  )
),
latest_daily_job_runs AS (
  SELECT *
  FROM v_focus_platform_job_runs_daily
  WHERE metric_date = (
    SELECT max(metric_date)
    FROM v_focus_platform_job_runs_daily
  )
),
inventory AS (
  SELECT metric_name, metric_value, metric_unit, metric_group, measurement_method
  FROM v_focus_platform_inventory_scorecard
)
SELECT
  'today_data_movement_terabytes' AS metric_name,
  coalesce(max(total_data_movement_terabytes), 0) AS metric_value,
  'terabytes' AS metric_unit,
  'Data Movement' AS metric_group,
  'DBSQL read + written + shuffle bytes for latest observed day' AS measurement_method
FROM latest_daily_movement
UNION ALL
SELECT 'today_query_count', coalesce(max(query_count), 0), 'queries', 'Usage', 'DBSQL query count for latest observed day'
FROM latest_daily_movement
UNION ALL
SELECT 'today_read_gigabytes', coalesce(max(read_gigabytes), 0), 'gigabytes', 'Usage', 'DBSQL read_bytes for latest observed day'
FROM latest_daily_movement
UNION ALL
SELECT 'today_inserted_gigabytes', coalesce(max(written_gigabytes), 0), 'gigabytes', 'Usage', 'DBSQL written_bytes for latest observed day'
FROM latest_daily_movement
UNION ALL
SELECT 'month_data_movement_terabytes', coalesce(max(total_data_movement_terabytes), 0), 'terabytes', 'Data Movement', 'DBSQL read + written + shuffle bytes for latest observed month'
FROM latest_monthly_movement
UNION ALL
SELECT 'month_query_count', coalesce(max(query_count), 0), 'queries', 'Usage', 'DBSQL query count for latest observed month'
FROM latest_monthly_movement
UNION ALL
SELECT 'month_read_terabytes', coalesce(round(max(read_bytes) / pow(1024, 4), 2), 0), 'terabytes', 'Usage', 'DBSQL read_bytes for latest observed month'
FROM latest_monthly_movement
UNION ALL
SELECT 'month_inserted_terabytes', coalesce(round(max(written_bytes) / pow(1024, 4), 2), 0), 'terabytes', 'Usage', 'DBSQL written_bytes for latest observed month'
FROM latest_monthly_movement
UNION ALL
SELECT 'year_data_movement_terabytes', coalesce(max(total_data_movement_terabytes), 0), 'terabytes', 'Data Movement', 'DBSQL read + written + shuffle bytes for latest observed year'
FROM latest_yearly_movement
UNION ALL
SELECT 'year_query_count', coalesce(max(query_count), 0), 'queries', 'Usage', 'DBSQL query count for latest observed year'
FROM latest_yearly_movement
UNION ALL
SELECT 'year_read_terabytes', coalesce(round(max(read_bytes) / pow(1024, 4), 2), 0), 'terabytes', 'Usage', 'DBSQL read_bytes for latest observed year'
FROM latest_yearly_movement
UNION ALL
SELECT 'year_inserted_terabytes', coalesce(round(max(written_bytes) / pow(1024, 4), 2), 0), 'terabytes', 'Usage', 'DBSQL written_bytes for latest observed year'
FROM latest_yearly_movement
UNION ALL
SELECT 'today_job_run_count', coalesce(max(job_run_count), 0), 'runs', 'Lakeflow', 'system.lakeflow.job_run_timeline for latest observed day'
FROM latest_daily_job_runs
UNION ALL
SELECT metric_name, metric_value, metric_unit, metric_group, measurement_method
FROM inventory;

CREATE OR REPLACE VIEW v_focus_executive_risk_register WITH SCHEMA EVOLUTION
COMMENT 'Registro executivo de riscos de custo: domínio, custo exposto, impacto e ação recomendada.'
AS SELECT
  selected_currency,
  price_mode,
  'Eficiencia' AS risk_domain,
  severity,
  workspace_name,
  resource_type,
  resource_id,
  selected_cost AS exposed_cost,
  finding AS business_impact,
  recommended_action
FROM v_focus_efficiency_opportunities
WHERE severity IN ('HIGH', 'MEDIUM')
UNION ALL
SELECT
  selected_currency,
  price_mode,
  'Tags e chargeback',
  CASE WHEN sum(selected_cost) > 0 THEN 'HIGH' ELSE 'LOW' END,
  workspace_name,
  'UNTAGGED_USAGE',
  'workspace',
  sum(selected_cost),
  'Uso sem tag limita alocacao executiva e responsabilizacao financeira.',
  'Definir owner e completar tags obrigatorias para centro de custo, produto e ambiente.'
FROM v_focus_usage_tags
WHERE tag_status = 'UNTAGGED'
GROUP BY selected_currency, price_mode, workspace_name
UNION ALL
SELECT
  selected_currency,
  price_mode,
  'Serverless',
  'MEDIUM',
  workspace_name,
  workload_type,
  workload_id,
  sum(selected_cost),
  'Crescimento serverless pode esconder workloads sem owner claro.',
  'Revisar workloads serverless por dono, produto e beneficio operacional.'
FROM v_focus_serverless_usage
GROUP BY selected_currency, price_mode, workspace_name, workload_type, workload_id
UNION ALL
SELECT
  selected_currency,
  price_mode,
  'DBSQL',
  'MEDIUM',
  workspace_name,
  'WAREHOUSE',
  coalesce(warehouse_id, 'warehouse-desconhecido'),
  sum(selected_cost),
  'Warehouses SQL podem concentrar custo por concorrencia, tamanho ou auto stop.',
  'Revisar politica de warehouse, queries caras e alertas operacionais.'
FROM v_focus_dbsql_warehouse_cost
GROUP BY selected_currency, price_mode, workspace_name, coalesce(warehouse_id, 'warehouse-desconhecido')
UNION ALL
SELECT
  selected_currency,
  price_mode,
  'Model Serving',
  'MEDIUM',
  workspace_name,
  'MODEL_SERVING_ENDPOINT',
  coalesce(endpoint_name, endpoint_id, 'endpoint-desconhecido'),
  sum(selected_cost),
  'Endpoints ativos sem revisao podem gerar custo recorrente de inferencia.',
  'Confirmar owner, SLA, escala e necessidade de cada endpoint.'
FROM v_focus_model_serving_usage
GROUP BY selected_currency, price_mode, workspace_name, coalesce(endpoint_name, endpoint_id, 'endpoint-desconhecido')
UNION ALL
SELECT
  selected_currency,
  price_mode,
  'Default Storage',
  'LOW',
  workspace_name,
  'DEFAULT_STORAGE',
  coalesce(catalog_id, metastore_id, 'storage-desconhecido'),
  sum(selected_cost),
  'Storage padrao precisa de governanca de retencao e crescimento.',
  'Revisar catalogos, objetos grandes e regras de ciclo de vida.'
FROM v_focus_default_storage_usage
GROUP BY selected_currency, price_mode, workspace_name, coalesce(catalog_id, metastore_id, 'storage-desconhecido');

CREATE OR REPLACE VIEW v_focus_executive_summary WITH SCHEMA EVOLUTION
COMMENT 'Resumo executivo do custo: total, serverless, model serving e economia estimada.'
AS WITH base_cost AS (
  SELECT
    selected_currency,
    price_mode,
    count(DISTINCT workspace_id) AS workspace_count,
    count(DISTINCT billing_origin_product) AS product_count,
    sum(selected_cost) AS total_cost,
    sum(list_cost_usd) AS list_cost_usd,
    sum(contracted_cost_usd) AS contracted_cost_usd,
    sum(effective_cost_usd) AS effective_cost_usd
  FROM v_focus_cost_usage
  GROUP BY selected_currency, price_mode
),
opportunity_cost AS (
  SELECT
    selected_currency,
    price_mode,
    sum(CASE WHEN severity = 'HIGH' THEN selected_cost ELSE 0 END) AS high_risk_cost,
    sum(selected_cost) AS opportunity_cost
  FROM v_focus_efficiency_opportunities
  GROUP BY selected_currency, price_mode
),
tag_cost AS (
  SELECT
    selected_currency,
    price_mode,
    sum(CASE WHEN tag_status = 'UNTAGGED' THEN selected_cost ELSE 0 END) AS untagged_cost
  FROM v_focus_usage_tags
  GROUP BY selected_currency, price_mode
),
serverless_cost AS (
  SELECT selected_currency, price_mode, sum(selected_cost) AS serverless_cost
  FROM v_focus_serverless_usage
  GROUP BY selected_currency, price_mode
),
dbsql_cost AS (
  SELECT selected_currency, price_mode, sum(selected_cost) AS dbsql_cost
  FROM v_focus_dbsql_warehouse_cost
  GROUP BY selected_currency, price_mode
),
model_serving_cost AS (
  SELECT selected_currency, price_mode, sum(selected_cost) AS model_serving_cost
  FROM v_focus_model_serving_usage
  GROUP BY selected_currency, price_mode
),
default_storage_cost AS (
  SELECT selected_currency, price_mode, sum(selected_cost) AS default_storage_cost
  FROM v_focus_default_storage_usage
  GROUP BY selected_currency, price_mode
)
SELECT
  c.selected_currency,
  c.price_mode,
  c.workspace_count,
  c.product_count,
  c.total_cost,
  c.list_cost_usd,
  c.contracted_cost_usd,
  c.effective_cost_usd,
  c.list_cost_usd - c.contracted_cost_usd AS estimated_savings_usd,
  CASE
    WHEN c.list_cost_usd = 0 THEN 0
    ELSE (c.list_cost_usd - c.contracted_cost_usd) / c.list_cost_usd
  END AS estimated_savings_rate,
  coalesce(o.high_risk_cost, 0) AS high_risk_cost,
  coalesce(o.opportunity_cost, 0) AS opportunity_cost,
  coalesce(t.untagged_cost, 0) AS untagged_cost,
  CASE
    WHEN c.total_cost = 0 THEN 0
    ELSE coalesce(t.untagged_cost, 0) / c.total_cost
  END AS untagged_cost_rate,
  coalesce(s.serverless_cost, 0) AS serverless_cost,
  coalesce(d.dbsql_cost, 0) AS dbsql_cost,
  coalesce(m.model_serving_cost, 0) AS model_serving_cost,
  coalesce(ds.default_storage_cost, 0) AS default_storage_cost,
  current_timestamp() AS generated_at
FROM base_cost c
LEFT JOIN opportunity_cost o
  ON c.selected_currency = o.selected_currency AND c.price_mode = o.price_mode
LEFT JOIN tag_cost t
  ON c.selected_currency = t.selected_currency AND c.price_mode = t.price_mode
LEFT JOIN serverless_cost s
  ON c.selected_currency = s.selected_currency AND c.price_mode = s.price_mode
LEFT JOIN dbsql_cost d
  ON c.selected_currency = d.selected_currency AND c.price_mode = d.price_mode
LEFT JOIN model_serving_cost m
  ON c.selected_currency = m.selected_currency AND c.price_mode = m.price_mode
LEFT JOIN default_storage_cost ds
  ON c.selected_currency = ds.selected_currency AND c.price_mode = ds.price_mode;

CREATE OR REPLACE VIEW v_focus_executive_scorecard WITH SCHEMA EVOLUTION
COMMENT 'Indicadores executivos de custo por pilar, com o impacto no negócio e a ação recomendada.'
AS SELECT
  selected_currency,
  price_mode,
  'FINOPS' AS executive_pillar,
  'Custo total' AS metric_name,
  total_cost AS metric_value,
  selected_currency AS metric_unit,
  'Acompanhar tendencia e explicar variacoes relevantes.' AS business_impact,
  'Revisar variacao semanal por workspace, produto e dono.' AS recommended_action
FROM v_focus_executive_summary
UNION ALL
SELECT
  selected_currency,
  price_mode,
  'FINOPS',
  'Economia estimada vs lista',
  estimated_savings_usd,
  'USD',
  'Mostra o efeito estimado de desconto e negociacao sobre preco de lista.',
  'Validar se CONTRACTED e EFFECTIVE refletem o contrato vigente.'
FROM v_focus_executive_summary
UNION ALL
SELECT
  selected_currency,
  price_mode,
  'GOVERNANCA',
  'Custo sem tag',
  untagged_cost,
  selected_currency,
  'Custos sem tag reduzem chargeback, ownership e previsibilidade.',
  'Priorizar tags obrigatorias para centros de custo e produtos.'
FROM v_focus_executive_summary
UNION ALL
SELECT
  selected_currency,
  price_mode,
  'RISCO',
  'Custo em oportunidades de alta severidade',
  high_risk_cost,
  selected_currency,
  'Indica exposicao financeira que precisa de decisao executiva.',
  'Definir responsavel, prazo e meta de reducao por oportunidade.'
FROM v_focus_executive_summary
UNION ALL
SELECT
  selected_currency,
  price_mode,
  'DATAOPS',
  'Custo serverless',
  serverless_cost,
  selected_currency,
  'Ajuda a separar automacao gerenciada de compute dedicado.',
  'Comparar crescimento serverless com valor operacional entregue.'
FROM v_focus_executive_summary
UNION ALL
SELECT
  selected_currency,
  price_mode,
  'DATAOPS',
  'Custo DBSQL',
  dbsql_cost,
  selected_currency,
  'Resume gasto de warehouses SQL e workloads analiticos.',
  'Revisar tamanho, auto stop, concorrencia e consultas pesadas.'
FROM v_focus_executive_summary
UNION ALL
SELECT
  selected_currency,
  price_mode,
  'AI',
  'Custo model_serving',
  model_serving_cost,
  selected_currency,
  'Evidencia consumo de endpoints e inferencia.',
  'Validar endpoints ativos, escalabilidade e dono do caso de uso.'
FROM v_focus_executive_summary
UNION ALL
SELECT
  selected_currency,
  price_mode,
  'PLATAFORMA',
  'Custo default_storage',
  default_storage_cost,
  selected_currency,
  'Mostra custo de armazenamento padrao gerenciado pelo Databricks.',
  'Revisar retencao, catalogos e crescimento de storage.'
FROM v_focus_executive_summary;

CREATE OR REPLACE VIEW v_focus_story_big_numbers WITH SCHEMA EVOLUTION
COMMENT 'Números de destaque da narrativa de custo, com a manchete e a view de origem.'
AS SELECT
  10 AS story_order,
  'Escala de Dados' AS story_section,
  'Dados trafegados no ano' AS headline,
  CAST(metric_value AS DOUBLE) AS metric_value,
  metric_unit,
  'A arquitetura movimenta dados em escala anual mensuravel.' AS business_message,
  'DataOps: medir fluxo, tendencia e confiabilidade da plataforma.' AS dataops_concept,
  'Design partner: traduzir escala tecnica em valor executivo.' AS design_partner_principle,
  'v_focus_platform_scale_snapshot' AS source_view
FROM v_focus_platform_scale_snapshot
WHERE metric_name = 'year_data_movement_terabytes'
UNION ALL
SELECT
  20,
  'Escala de Dados',
  'Dados trafegados no mes',
  CAST(metric_value AS DOUBLE),
  metric_unit,
  'O volume mensal mostra o pulso atual da plataforma.',
  'DataOps: observar cadencia operacional e gargalos.',
  'Design partner: usar tendencia para orientar conversas de capacidade.',
  'v_focus_platform_scale_snapshot'
FROM v_focus_platform_scale_snapshot
WHERE metric_name = 'month_data_movement_terabytes'
UNION ALL
SELECT
  30,
  'Arquitetura',
  'Quantidade de tabelas',
  CAST(metric_value AS DOUBLE),
  metric_unit,
  'O patrimonio de dados governado aparece em objetos Unity Catalog.',
  'DataOps: inventario, ownership e padronizacao.',
  'Design partner: mostrar o tamanho do produto plataforma.',
  'v_focus_platform_inventory_scorecard'
FROM v_focus_platform_inventory_scorecard
WHERE metric_name = 'table_count'
UNION ALL
SELECT
  40,
  'Arquitetura',
  'Storage ativo em TB',
  CAST(metric_value AS DOUBLE),
  metric_unit,
  'O armazenamento ativo indica a massa de dados sob responsabilidade operacional.',
  'DataOps: ciclo de vida, retencao e otimizacao.',
  'Design partner: conectar storage com governanca e eficiencia.',
  'v_focus_platform_inventory_scorecard'
FROM v_focus_platform_inventory_scorecard
WHERE metric_name = 'storage_active_terabytes'
UNION ALL
SELECT
  50,
  'Adocao',
  'Usuarios ativos em 30 dias',
  CAST(metric_value AS DOUBLE),
  metric_unit,
  'A plataforma e usada por pessoas e times de negocio, dados e tecnologia.',
  'DataOps: medir adocao e experiencia operacional.',
  'Design partner: olhar uso real antes de propor evolucao.',
  'v_focus_platform_inventory_scorecard'
FROM v_focus_platform_inventory_scorecard
WHERE metric_name = 'active_user_count_30d'
UNION ALL
SELECT
  60,
  'Operacao',
  'Jobs ativos',
  CAST(metric_value AS DOUBLE),
  metric_unit,
  'Workflows ativos representam produtos de dados em operacao.',
  'DataOps: automacao, monitoramento e runbooks.',
  'Design partner: evidenciar capacidade do time de engenharia de dados.',
  'v_focus_platform_inventory_scorecard'
FROM v_focus_platform_inventory_scorecard
WHERE metric_name = 'job_count'
UNION ALL
SELECT
  70,
  'FinOps',
  'Custo total observado',
  CAST(total_cost AS DOUBLE),
  selected_currency,
  'O custo observado fica conectado a escala e valor entregue.',
  'FinOps + DataOps: custo precisa ser observavel, explicavel e acionavel.',
  'Design partner: discutir eficiencia com contexto, nao somente corte.',
  'v_focus_executive_summary'
FROM v_focus_executive_summary
UNION ALL
SELECT
  80,
  'Risco',
  'Custo em riscos executivos',
  CAST(high_risk_cost AS DOUBLE),
  selected_currency,
  'Riscos de custo, governanca e operacao aparecem como exposicao financeira.',
  'DataOps: transformar sinal operacional em acao priorizada.',
  'Design partner: expor trade-offs e decisoes para lideranca.',
  'v_focus_executive_risk_register'
FROM v_focus_executive_summary;

CREATE OR REPLACE VIEW v_focus_story_data_director_briefing WITH SCHEMA EVOLUTION
COMMENT 'Roteiro de briefing para o diretor de dados: mensagem, métrica e ponto de fala por slide.'
AS SELECT
  1 AS slide_order,
  'A Engenharia de Dados opera uma plataforma em escala' AS section_title,
  'Nosso time representa a area de engenharia de dados e sustenta a arquitetura que movimenta, governa e entrega dados para a organizacao.' AS board_message,
  'Dados trafegados no ano' AS supporting_metric_name,
  CAST(metric_value AS DOUBLE) AS metric_value,
  metric_unit,
  'Abrir a apresentacao mostrando escala e responsabilidade operacional.' AS recommended_talking_point,
  'Engenharia de Dados' AS owner_area,
  'v_focus_platform_scale_snapshot' AS source_view
FROM v_focus_platform_scale_snapshot
WHERE metric_name = 'year_data_movement_terabytes'
UNION ALL
SELECT
  2,
  'A plataforma tem patrimonio de dados mensuravel',
  'Catalogos, tabelas, views e colunas mostram que a arquitetura ja e um ativo governado.',
  'Quantidade de tabelas',
  CAST(metric_value AS DOUBLE),
  metric_unit,
  'Conectar big numbers de catalogo com governanca, ownership e qualidade.',
  'Engenharia de Dados',
  'v_focus_platform_inventory_scorecard'
FROM v_focus_platform_inventory_scorecard
WHERE metric_name = 'table_count'
UNION ALL
SELECT
  3,
  'A area entrega operacao, nao apenas projetos',
  'Jobs, pipelines, warehouses e endpoints mostram uma plataforma viva, com rotinas e produtos em producao.',
  'Jobs ativos',
  CAST(metric_value AS DOUBLE),
  metric_unit,
  'Mostrar DataOps: automacao, confiabilidade, monitoramento e runbooks.',
  'Engenharia de Dados',
  'v_focus_platform_inventory_scorecard'
FROM v_focus_platform_inventory_scorecard
WHERE metric_name = 'job_count'
UNION ALL
SELECT
  4,
  'Boas praticas tornam custo e risco explicaveis',
  'FOCUS, tags, moeda, base de preco e oportunidades ajudam a discutir eficiencia com transparencia.',
  'Custo total observado',
  CAST(total_cost AS DOUBLE),
  selected_currency,
  'Posicionar FinOps como disciplina de gestao, nao como bloqueio.',
  'Engenharia de Dados + FinOps',
  'v_focus_executive_summary'
FROM v_focus_executive_summary
UNION ALL
SELECT
  5,
  'O proximo salto e maturidade operacional',
  'A evolucao natural e fortalecer SLOs, alertas, chargeback, qualidade de catalogo e product thinking.',
  'Custo em riscos executivos',
  CAST(high_risk_cost AS DOUBLE),
  selected_currency,
  'Fechar com roadmap e pedido de apoio executivo para escala sustentavel.',
  'Diretoria de Dados + Engenharia de Dados',
  'v_focus_executive_summary'
FROM v_focus_executive_summary;

CREATE OR REPLACE VIEW v_focus_story_dataops_practices WITH SCHEMA EVOLUTION
COMMENT 'Práticas DataOps com a evidência, o sinal de maturidade e o próximo passo.'
AS SELECT
  'Observabilidade' AS practice_name,
  'Mede uso, custo, dados trafegados e inventario em views reexecutaveis.' AS maturity_signal,
  'Quantidade de views FOCUS' AS evidence_metric,
  CAST(count(*) AS DOUBLE) AS metric_value,
  'views' AS metric_unit,
  'Sem observabilidade, a arquitetura vira opiniao; com observabilidade, vira gestao.' AS why_it_matters,
  'Manter as views como contrato de medicao para DataOps e FinOps.' AS next_step
FROM finops.information_schema.tables
WHERE table_schema = 'observability'
  AND table_name LIKE 'v_focus_%'
UNION ALL
SELECT
  'Automacao',
  'Jobs e pipelines ativos mostram rotinas recorrentes sob engenharia.',
  'Jobs ativos',
  CAST(metric_value AS DOUBLE),
  metric_unit,
  'Automacao reduz dependencia manual e melhora previsibilidade.',
  'Conectar jobs criticos a SLOs, alertas e playbooks.'
FROM v_focus_platform_inventory_scorecard
WHERE metric_name = 'job_count'
UNION ALL
SELECT
  'Confiabilidade',
  'Saude DataOps consolida jobs observados por status operacional.',
  'Registros de saude DataOps',
  CAST(count(*) AS DOUBLE),
  'records',
  'Confiabilidade transforma operacao em acompanhamento continuo.',
  'Evoluir de status operacional para SLOs e alertas executivos.'
FROM v_focus_dataops_health
UNION ALL
SELECT
  'Governanca',
  'Inventario e storage ativo permitem discutir ownership e ciclo de vida.',
  'Quantidade de tabelas',
  CAST(metric_value AS DOUBLE),
  metric_unit,
  'Governanca bem medida reduz risco e acelera consumo seguro.',
  'Evoluir qualidade de catalogo, comentarios e classificacao de dados.'
FROM v_focus_platform_inventory_scorecard
WHERE metric_name = 'table_count'
UNION ALL
SELECT
  'FinOps',
  'Custo total e oportunidades executivas ficam conectados a valor entregue.',
  'Custo total observado',
  CAST(total_cost AS DOUBLE),
  selected_currency,
  'FinOps maduro troca surpresa por decisao antecipada.',
  'Formalizar metas de eficiencia, showback e chargeback por produto.'
FROM v_focus_executive_summary
UNION ALL
SELECT
  'Design Partner',
  'A narrativa transforma metricas tecnicas em decisoes para negocio e diretoria.',
  'Big numbers narrativos',
  CAST(8 AS DOUBLE),
  'cards',
  'Designer partners ajudam a enquadrar problema, valor, risco e proxima decisao.',
  'Usar o dashboard em rituais com diretor de dados e stakeholders.';

CREATE OR REPLACE VIEW v_focus_story_architecture_scorecard WITH SCHEMA EVOLUTION
COMMENT 'Narrativa de arquitetura: indicadores com a mensagem de negócio e a view de origem.'
AS SELECT
  story_order,
  story_section,
  headline AS metric_name,
  metric_value,
  metric_unit,
  business_message,
  dataops_concept,
  design_partner_principle,
  CASE
    WHEN story_section IN ('Escala de Dados', 'Arquitetura') THEN 'Impressionar com escala'
    WHEN story_section IN ('Adocao', 'Operacao') THEN 'Mostrar valor entregue'
    WHEN story_section = 'FinOps' THEN 'Provar disciplina financeira'
    ELSE 'Reduzir risco executivo'
  END AS storytelling_role,
  source_view
FROM v_focus_story_big_numbers;

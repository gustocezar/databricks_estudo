-- Gerado por finops/gerar_finops.py (N106): não edite à mão.
-- Refaz os últimos 3 dias da tabela pos_venda.finops.rateio_sql_consulta (o billing chega com atraso).
INSERT INTO pos_venda.finops.rateio_sql_consulta REPLACE WHERE hora >= date_sub(current_date(), 3)
SELECT hora, warehouse_id, statement_id, origem, projeto, time, tipo_time, situacao, duracao_s, fila_s, peso_ms, gb_lidos, custo_lista_usd, custo_efetivo_usd, custo_lista_brl, custo_ativo_usd, custo_parado_usd, executado_por, current_timestamp() AS _atualizado_em FROM (
WITH atv AS (
  SELECT usage_metadata.sql.statement_id AS statement_id, sum(active_usage_list_cost) AS ativo FROM system.billing.attributed_cost
  WHERE usage_metadata.sql.statement_id IS NOT NULL GROUP BY ALL),
cob AS (   -- horas que o Databricks já publicou; a primeira fica fora, porque começa no meio
  SELECT date_trunc('HOUR', min(start_time)) + INTERVAL 1 HOUR AS ini, date_trunc('HOUR', max(end_time)) AS fim FROM system.billing.attributed_cost),
horas AS (
  SELECT ResourceId AS warehouse_id, date_trunc('HOUR', ChargePeriodStart) AS hora,
    sum(ListCost) AS custo_lista_usd, sum(EffectiveCost) AS custo_efetivo_usd, sum(x_CustoListaBRL) AS custo_lista_brl
  FROM pos_venda.finops.focus_custo_uso WHERE x_TipoRecurso = 'warehouse' AND ChargePeriodStart >= date_sub(current_date(), 3) GROUP BY ALL),
jobs AS (
  SELECT job_id, max_by(name, ts) AS name FROM (
    SELECT job_id, name, change_time AS ts FROM system.lakeflow.jobs
    UNION ALL
    SELECT usage_metadata.job_id, usage_metadata.job_name, usage_end_time FROM system.billing.usage
    WHERE usage_metadata.job_id IS NOT NULL AND usage_metadata.job_name IS NOT NULL) GROUP BY job_id),
pipelines AS (SELECT pipeline_id, name FROM system.lakeflow.pipelines QUALIFY row_number() OVER (PARTITION BY pipeline_id ORDER BY change_time DESC) = 1),
c0 AS (
  SELECT h.*, ga.nome AS nome_genie, pa.nome AS nome_painel, al.nome AS nome_alerta, j.name AS nome_job, p.name AS nome_pipeline,
    CASE
      WHEN lower(h.statement_text) LIKE '%pos_venda.finops.%' THEN 'finops'
      WHEN lower(h.statement_text) LIKE '%pos_venda.%' THEN 'pos_venda'
      WHEN lower(h.statement_text) LIKE '%finops.%' THEN 'finops'
      WHEN lower(h.statement_text) LIKE '%system.%' THEN 'system'
      ELSE 'outro' END AS marca_texto
  FROM system.query.history h
  LEFT JOIN pos_venda.finops.config_ativos ga ON ga.tipo = 'genie' AND ga.id = h.query_source.genie_space_id
  LEFT JOIN pos_venda.finops.config_ativos pa ON pa.tipo = 'painel' AND pa.id = h.query_source.dashboard_id
  LEFT JOIN pos_venda.finops.config_ativos al ON al.tipo = 'alerta' AND al.id = h.query_source.alert_id
  LEFT JOIN jobs j ON j.job_id = h.query_source.job_info.job_id
  LEFT JOIN pipelines p ON p.pipeline_id = h.query_source.pipeline_info.pipeline_id
  WHERE h.compute.warehouse_id IS NOT NULL AND h.start_time >= date_sub(current_date(), 3)),
c AS (
  SELECT h.statement_id, h.compute.warehouse_id AS warehouse_id, date_trunc('HOUR', h.start_time) AS hora, h.execution_status AS situacao,
    h.executed_by AS executado_por,
    h.total_duration_ms / 1000.0 AS duracao_s,
    (coalesce(h.waiting_at_capacity_duration_ms, 0) + coalesce(h.waiting_for_compute_duration_ms, 0)) / 1000.0 AS fila_s,
    greatest(coalesce(h.total_task_duration_ms, 0) + coalesce(h.result_fetch_duration_ms, 0) + coalesce(h.compilation_duration_ms, 0), 1) AS peso_ms,
    coalesce(h.read_bytes, 0) / 1e9 AS gb_lidos,
    CASE
      WHEN h.query_source.genie_space_id IS NOT NULL THEN 'Genie'
      WHEN h.query_source.dashboard_id IS NOT NULL OR h.query_source.legacy_dashboard_id IS NOT NULL THEN 'Painel AI/BI'
      WHEN h.query_source.alert_id IS NOT NULL THEN 'Alerta SQL'
      WHEN h.query_source.job_info.job_id IS NOT NULL THEN 'Job'
      WHEN h.query_source.pipeline_info.pipeline_id IS NOT NULL THEN 'Pipeline'
      WHEN h.client_application ILIKE '%power bi%' THEN 'Power BI'
      WHEN h.client_application IN ('Databricks CLI', 'Databricks SQL Connector for Python') THEN 'CLI/SDK'
      WHEN h.client_application ILIKE '%genie-ontology-readiness%' THEN 'App'
      WHEN h.client_application ILIKE '%catalog explorer%' THEN 'Catalog Explorer'
      ELSE 'Outro' END AS origem,
    -- a origem com nome conhecido decide; sem nome (painel fora da foto, alerta novo), decide o texto da consulta
    CASE
      WHEN h.nome_genie IS NOT NULL THEN 'genie'
      WHEN h.nome_painel IS NOT NULL THEN 'painel'
      WHEN h.nome_alerta IS NOT NULL THEN 'alerta'
      WHEN h.nome_job IS NOT NULL THEN 'job'
      WHEN h.nome_pipeline IS NOT NULL THEN 'pipeline'
      ELSE 'consulta' END AS tipo_recurso,
    coalesce(h.nome_genie, h.nome_painel, h.nome_alerta, h.nome_job, h.nome_pipeline, h.marca_texto) AS recurso
  FROM c0 h),
ca AS (
  SELECT c.*, g.projeto, g.time, g.tipo_time FROM c
  LEFT JOIN pos_venda.finops.config_atribuicao g ON g.tipo_recurso = c.tipo_recurso AND c.recurso LIKE g.padrao
  QUALIFY row_number() OVER (PARTITION BY c.statement_id ORDER BY g.ordem) = 1),
x AS (
SELECT ca.hora, ca.warehouse_id, ca.statement_id, ca.origem,
  coalesce(ca.projeto, 'não atribuído') AS projeto, coalesce(ca.time, 'Não atribuído') AS time, coalesce(ca.tipo_time, 'não atribuído') AS tipo_time,
  ca.situacao, ca.duracao_s, ca.fila_s, ca.peso_ms, ca.gb_lidos,
  coalesce(hr.custo_lista_usd * ca.peso_ms / sum(ca.peso_ms) OVER (PARTITION BY ca.warehouse_id, ca.hora), 0) AS custo_lista_usd,
  coalesce(hr.custo_efetivo_usd * ca.peso_ms / sum(ca.peso_ms) OVER (PARTITION BY ca.warehouse_id, ca.hora), 0) AS custo_efetivo_usd,
  coalesce(hr.custo_lista_brl * ca.peso_ms / sum(ca.peso_ms) OVER (PARTITION BY ca.warehouse_id, ca.hora), 0) AS custo_lista_brl,
  ca.executado_por
FROM ca LEFT JOIN horas hr ON hr.warehouse_id = ca.warehouse_id AND hr.hora = ca.hora
UNION ALL
SELECT hr.hora, hr.warehouse_id, CAST(NULL AS STRING), 'Warehouse ocioso', 'compartilhado', 'Plataforma (compartilhado)', 'compartilhado',
  CAST(NULL AS STRING), CAST(NULL AS DOUBLE), CAST(NULL AS DOUBLE), CAST(NULL AS BIGINT), CAST(NULL AS DOUBLE),
  hr.custo_lista_usd, hr.custo_efetivo_usd, hr.custo_lista_brl, CAST(NULL AS STRING)
FROM horas hr LEFT ANTI JOIN (SELECT DISTINCT warehouse_id, hora FROM c) t ON t.warehouse_id = hr.warehouse_id AND t.hora = hr.hora)
SELECT x.hora, x.warehouse_id, x.statement_id, x.origem, x.projeto, x.time, x.tipo_time, x.situacao, x.duracao_s, x.fila_s, x.peso_ms, x.gb_lidos,
  x.custo_lista_usd, x.custo_efetivo_usd, x.custo_lista_brl,
  CASE WHEN x.hora >= cob.ini AND x.hora < cob.fim THEN least(coalesce(atv.ativo, 0), x.custo_lista_usd) END AS custo_ativo_usd, x.custo_lista_usd - CASE WHEN x.hora >= cob.ini AND x.hora < cob.fim THEN least(coalesce(atv.ativo, 0), x.custo_lista_usd) END AS custo_parado_usd, x.executado_por
FROM x CROSS JOIN cob LEFT JOIN atv ON atv.statement_id = x.statement_id
);

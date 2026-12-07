# Databricks notebook source
# MAGIC %md
# MAGIC # Paridade diária dos KPIs entre os consumidores (P52)
# MAGIC
# MAGIC Observabilidade semântica: o mesmo KPI tem de dar o mesmo número na gold, na metric view, no painel AI/BI, na
# MAGIC lógica do Power BI e no gabarito da Genie. As consultas vêm de `pos_venda.ontologia.kpi_consultas`, publicadas
# MAGIC por `governanca/kpis.py aplicar`; o resultado vai para `pos_venda.ontologia.kpi_paridade`.
# MAGIC
# MAGIC - **Consumidor diferente da referência:** a tarefa falha, e a divergência aparece em `v_kpi_divergencias`.
# MAGIC - **Consulta com erro:** fica registrada com o erro e também falha a tarefa (um consumidor quebrado não é saudável).

# COMMAND ----------

import datetime

S = "pos_venda.ontologia"
TOL_REL = 1e-9      # a tolerância absoluta vem de kpi_consultas (por unidade), como em governanca/kpis.py
agora = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None, microsecond=0)
spark.sql("USE CATALOG pos_venda")   # os datasets do painel usam o nome curto das metric views, como no painel
spark.sql("USE SCHEMA ontologia")
consultas = spark.sql(f"SELECT kpi, versao, consumidor, referencia, tolerancia, sql FROM {S}.kpi_consultas").collect()
if not consultas:
    raise RuntimeError("nenhuma consulta de KPI: rode governanca/kpis.py aplicar")

valores = {}
for c in consultas:
    try:
        v = spark.sql(c.sql).collect()[0][0]
        valores[(c.kpi, c.consumidor)] = (None if v is None else float(v), None)
    except Exception as e:  # noqa: BLE001 - consumidor quebrado fica registrado
        valores[(c.kpi, c.consumidor)] = (None, str(e)[:500])

# COMMAND ----------

ref = {c.kpi: valores[(c.kpi, c.consumidor)][0] for c in consultas if c.referencia}
linhas = []
for c in consultas:
    v, erro = valores[(c.kpi, c.consumidor)]
    r = ref.get(c.kpi)
    if erro is not None:
        igual, dif = False, None
    elif v is None or r is None:
        igual, dif = (v is None and r is None), None
    else:
        dif = v - r
        igual = abs(dif) <= max(c.tolerancia, abs(r) * TOL_REL)
    linhas.append((agora, c.kpi, int(c.versao), c.consumidor, v, r, dif, igual, erro))

esquema = ("verificado_em TIMESTAMP, kpi STRING, versao INT, consumidor STRING, valor DOUBLE, valor_referencia DOUBLE, "
           "diferenca DOUBLE, igual BOOLEAN, erro STRING")
spark.createDataFrame(linhas, esquema).write.mode("append").saveAsTable(f"{S}.kpi_paridade")

ruins = [f"{l[1]}/{l[3]}" + (" (erro)" if l[8] else "") for l in linhas if not l[7]]
print(f"{len(linhas)} conferências de {len(ref)} KPIs: {sum(1 for l in linhas if l[7])} iguais à referência; "
      f"divergentes: {ruins or 'nenhum'}")
if ruins:
    raise RuntimeError(f"KPI com número diferente entre consumidores (veja {S}.v_kpi_divergencias): {ruins}")

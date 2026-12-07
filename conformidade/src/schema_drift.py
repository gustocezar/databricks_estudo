# Databricks notebook source
# MAGIC %md
# MAGIC # Foto diária das colunas (schema drift)
# MAGIC
# MAGIC Grava uma foto de `pos_venda.conformidade.colunas` em `pos_venda.conformidade.colunas_foto`, uma vez por dia
# MAGIC (rodar de novo no mesmo dia não duplica). A visão `v_schema_drift`, criada por `governanca/schema_drift.py aplicar`,
# MAGIC compara cada foto com a anterior. A tarefa não falha por drift: uma mudança em camada de fora (fonte, landing,
# MAGIC bronze) aparece no resumo para a triagem.

# COMMAND ----------

S = "pos_venda.conformidade"
spark.sql(f"""INSERT INTO {S}.colunas_foto
SELECT current_date() AS dia, catalogo, esquema, ativo, tipo_ativo, camada, coluna, posicao, tipo_dado
FROM {S}.colunas
WHERE NOT EXISTS (SELECT 1 FROM {S}.colunas_foto WHERE dia = current_date())""")
hoje = spark.sql(f"SELECT count(*) AS n FROM {S}.colunas_foto WHERE dia = current_date()").collect()[0].n
if not hoje:
    raise RuntimeError("a foto de hoje ficou vazia: conformidade.colunas não respondeu")
mud = spark.sql(f"""SELECT camada, tipo_mudanca, de_fora, sum(mudancas) AS n FROM {S}.v_schema_drift_resumo
WHERE dia = current_date() GROUP BY ALL ORDER BY de_fora DESC, n DESC""").collect()
print(f"foto de hoje: {hoje} colunas; mudanças sobre a foto anterior: "
      + ("; ".join(f"{r.camada}/{r.tipo_mudanca}{' (de fora)' if r.de_fora else ''}: {r.n}" for r in mud) or "nenhuma"))

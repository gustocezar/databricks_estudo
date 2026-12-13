# Databricks notebook source
# MAGIC %md
# MAGIC # Checagens do contrato da gold pelo DQX (N90)
# MAGIC
# MAGIC Aplica as checagens que o DQX gerou do contrato (`contratos/dqx/checks_contrato.yml`, preparadas por
# MAGIC `contratos/dqx_contrato.py executar`) em cada tabela da gold e devolve, pela saída do notebook, quantas linhas
# MAGIC cada checagem reprovou. **Não grava nada.** A promessa de aviso já chega com `criticality: warn`.
# MAGIC
# MAGIC Junto, a contagem direta em SQL das promessas que vêm do catálogo de regras (mínimo, domínio e nulo), para
# MAGIC conferir o DQX contra uma conta independente, e em especial o `is_in_list` com valores entre aspas (L88).
# MAGIC
# MAGIC A fato snapshot é avaliada só na última foto: a promessa vale por foto, e a varredura das 34 milhões de linhas
# MAGIC custaria a cota do dia. A unicidade da chave na tabela inteira já é testada todo dia pela sonda (`chaves`).

# COMMAND ----------

# MAGIC %pip install databricks-labs-dqx==0.17.2 pyyaml

# COMMAND ----------

dbutils.library.restartPython()  # noqa: F821

# COMMAND ----------

import json
import os

from databricks.labs.dqx.engine import DQEngine
from databricks.sdk import WorkspaceClient
from pyspark.sql import functions as F

dbutils.widgets.text("arquivo_checks", "checks_contrato.json")  # noqa: F821
dbutils.widgets.text("gold", "pos_venda.gold")                   # noqa: F821
ARQUIVO = dbutils.widgets.get("arquivo_checks")                   # noqa: F821
GOLD = dbutils.widgets.get("gold")                                # noqa: F821
SNAPSHOT = "fact_pagamento_pendente_snapshot"

pasta = os.path.dirname(dbutils.notebook.entry_point.getDbutils().notebook().getContext().notebookPath().get())  # noqa: F821
with open(f"/Workspace{pasta}/{ARQUIVO}", encoding="utf-8") as f:
    pacote = json.load(f)
checks, diretas = pacote["checks"], pacote["diretas"]

validacao = DQEngine.validate_checks(checks)
resultado = {"versao_dqx": "0.17.2", "checagens": len(checks), "validacao_erros": [str(e)[:300] for e in validacao.errors],
             "tabelas": {}, "diretas": []}
engine = DQEngine(WorkspaceClient())

# COMMAND ----------

por_tabela = {}
for c in checks:
    por_tabela.setdefault(c["user_metadata"]["schema"], []).append(c)

for tabela, cs in sorted(por_tabela.items()):
    df = spark.table(f"{GOLD}.{tabela}")  # noqa: F821
    filtro = ""
    if tabela == SNAPSHOT:
        ultima = df.agg(F.max("data_referencia_sk")).first()[0]
        filtro = f"data_referencia_sk = {ultima}"
        df = df.where(filtro)
    item = {"filtro": filtro, "checagens": len(cs)}
    try:
        avaliado = engine.apply_checks_by_metadata(df, cs)
        col_erro = next(c for c in ("_errors", "_error") if c in avaliado.columns)
        col_aviso = next(c for c in ("_warnings", "_warning") if c in avaliado.columns)
        linhas = df.count()
        contas = (avaliado.select(F.explode_outer(F.concat(F.coalesce(F.col(col_erro), F.array()),
                                                           F.coalesce(F.col(col_aviso), F.array()))).alias("r"))
                  .where(F.col("r").isNotNull()).groupBy(F.col("r.name").alias("nome")).count().collect())
        reprov = {r["nome"]: r["count"] for r in contas}
        item.update(linhas=linhas,
                    por_checagem=[{"nome": c["name"], "funcao": c["check"]["function"],
                                   "criticidade": c.get("criticality", "error"),
                                   "coluna": c["user_metadata"].get("field") or "*",
                                   "reprovadas": int(reprov.get(c["name"], 0))} for c in cs])
    except Exception as e:  # noqa: BLE001  uma tabela que falha não derruba as outras; o erro vai na saída
        item["erro"] = repr(e)[:500]
    resultado["tabelas"][tabela] = item

# COMMAND ----------

for d in diretas:   # contagem independente: {"tabela", "coluna", "tipo", "valores"|"minimo"|..., "sql_ruins"}
    t = d["tabela"]
    onde = ""
    if t == SNAPSHOT:
        onde = f" AND {resultado['tabelas'][SNAPSHOT]['filtro']}"
    n = spark.sql(f"SELECT count_if({d['sql_ruins']}) ruins, count(*) linhas FROM {GOLD}.{t} WHERE true{onde}").first()  # noqa: F821
    resultado["diretas"].append({**{k: d[k] for k in ("tabela", "coluna", "tipo", "nome")},
                                 "ruins": int(n["ruins"]), "linhas": int(n["linhas"])})

dbutils.notebook.exit(json.dumps(resultado, ensure_ascii=False))  # noqa: F821

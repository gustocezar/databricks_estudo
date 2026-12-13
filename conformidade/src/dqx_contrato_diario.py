# Databricks notebook source
# MAGIC %md
# MAGIC # Checagens do contrato da gold pelo DQX, todo dia (N90)
# MAGIC
# MAGIC Tarefa `dqx_contrato` da sonda das 06:45. Aplica as checagens que o DQX 0.17.2 gerou do contrato da gold
# MAGIC (`dqx_contrato_checks.json`, gerado por `contratos/dqx_contrato.py comparar`: não edite) em cada tabela da gold.
# MAGIC A promessa de aviso chega com `criticality: warn`.
# MAGIC
# MAGIC Junto, a contagem direta em SQL das promessas que vêm do catálogo de regras (mínimo, domínio e nulo), para
# MAGIC conferir o DQX contra uma conta independente.
# MAGIC
# MAGIC Grava uma linha por checagem (e por contagem direta) em `pos_venda.conformidade.dqx_contrato_diario`, só
# MAGIC contagens, sem dado de linha. **A tarefa falha** se uma checagem de erro reprovar linha ou se uma tabela não
# MAGIC puder ser avaliada; aviso só fica registrado. Com `gravar = nao` (o `dqx_contrato.py executar`), não grava nada.
# MAGIC
# MAGIC A fato snapshot é avaliada só na última foto: a promessa vale por foto, e a unicidade da chave na tabela
# MAGIC inteira já é testada pela tarefa `chaves`.

# COMMAND ----------

# MAGIC %pip install databricks-labs-dqx==0.17.2 pyyaml

# COMMAND ----------

dbutils.library.restartPython()  # noqa: F821

# COMMAND ----------

import datetime
import json
import os
import uuid

from databricks.labs.dqx.engine import DQEngine
from databricks.sdk import WorkspaceClient
from pyspark.sql import functions as F

dbutils.widgets.text("arquivo_checks", "dqx_contrato_checks.json")  # noqa: F821
dbutils.widgets.text("gold", "pos_venda.gold")                       # noqa: F821
dbutils.widgets.dropdown("gravar", "sim", ["sim", "nao"])            # noqa: F821
ARQUIVO = dbutils.widgets.get("arquivo_checks")                       # noqa: F821
GOLD = dbutils.widgets.get("gold")                                    # noqa: F821
GRAVAR = dbutils.widgets.get("gravar") == "sim"                       # noqa: F821
DESTINO = "pos_venda.conformidade.dqx_contrato_diario"
SNAPSHOT = "fact_pagamento_pendente_snapshot"

pasta = os.path.dirname(dbutils.notebook.entry_point.getDbutils().notebook().getContext().notebookPath().get())  # noqa: F821
with open(f"/Workspace{pasta}/{ARQUIVO}", encoding="utf-8") as f:
    pacote = json.load(f)
checks, diretas = pacote["checks"], pacote["diretas"]

validacao = DQEngine.validate_checks(checks)
resultado = {"versao_dqx": "0.17.2", "versao_contrato": pacote.get("versao_contrato"), "checagens": len(checks), "validacao_erros": [str(e)[:300] for e in validacao.errors],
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

# COMMAND ----------

erros_tabela = [t for t, it in resultado["tabelas"].items() if "erro" in it]
reprovadas_erro = [(t, c["nome"], c["reprovadas"]) for t, it in resultado["tabelas"].items()
                   for c in it.get("por_checagem", []) if c["criticidade"] == "error" and c["reprovadas"]]

if GRAVAR:
    agora, exec_id = datetime.datetime.now(datetime.timezone.utc), str(uuid.uuid4())
    linhas = []
    for t, it in resultado["tabelas"].items():
        if "erro" in it:
            linhas.append((exec_id, agora, agora.date(), resultado["versao_contrato"], "dqx", t, "_tabela", None, None,
                           "error", it["filtro"], None, None, it["erro"]))
        for c in it.get("por_checagem", []):
            linhas.append((exec_id, agora, agora.date(), resultado["versao_contrato"], "dqx", t, c["nome"], c["funcao"],
                           c["coluna"], c["criticidade"], it["filtro"], it["linhas"], c["reprovadas"], None))
    for d in resultado["diretas"]:
        linhas.append((exec_id, agora, agora.date(), resultado["versao_contrato"], "direta", d["tabela"], d["nome"],
                       d["tipo"], d["coluna"], None, resultado["tabelas"].get(d["tabela"], {}).get("filtro", ""),
                       d["linhas"], d["ruins"], None))
    spark.sql(f"""CREATE TABLE IF NOT EXISTS {DESTINO} (
        execucao_id STRING, executado_em TIMESTAMP, data_execucao DATE, versao_contrato STRING,
        origem STRING COMMENT 'dqx = checagem do DQX gerada do contrato; direta = contagem em SQL da promessa do catálogo',
        tabela STRING, checagem STRING, funcao STRING, coluna STRING, criticidade STRING, filtro STRING,
        linhas BIGINT, reprovadas BIGINT, erro STRING)
        COMMENT 'Checagens do contrato da gold pelo DQX, uma linha por execução e checagem (N90). Só contagens.'""")
    esquema = ("execucao_id string, executado_em timestamp, data_execucao date, versao_contrato string, origem string, "
               "tabela string, checagem string, funcao string, coluna string, criticidade string, filtro string, "
               "linhas bigint, reprovadas bigint, erro string")
    spark.createDataFrame(linhas, esquema).write.mode("append").saveAsTable(DESTINO)  # noqa: F821
    print(f"{len(linhas)} linhas em {DESTINO}")

    if erros_tabela or reprovadas_erro:   # a promessa de erro quebrou: a tarefa falha e o alerta da sustentação avisa
        raise Exception(f"contrato da gold quebrado: tabelas sem avaliação {erros_tabela}; "
                        f"checagens de erro com reprovação {reprovadas_erro[:20]}")

dbutils.notebook.exit(json.dumps(resultado, ensure_ascii=False))  # noqa: F821

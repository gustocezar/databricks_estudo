# Databricks notebook source
# MAGIC %md
# MAGIC # POC: regras candidatas do DQProfiler numa amostra (T4A.1, item 7 do direcionamento)
# MAGIC
# MAGIC Lê uma amostra da tabela de entrada, roda o `DQProfiler` e o `DQGenerator` do databricks-labs-dqx e devolve, na
# MAGIC saída do notebook, só o tipo e a coluna de cada regra candidata (com os argumentos das colunas que não são dado
# MAGIC pessoal). Não grava tabela. Roda uma vez, sem agenda (`jobs submit`), com o sim do dono para a cota.
# MAGIC As colunas de dado pessoal saem da amostra antes do perfil: nenhum valor delas aparece.

# COMMAND ----------

# MAGIC %pip install databricks-labs-dqx==0.17.2

# COMMAND ----------

dbutils.library.restartPython()  # noqa: F821

# COMMAND ----------

import json
import re
import time

from databricks.labs.dqx.profiler.generator import DQGenerator
from databricks.labs.dqx.profiler.profiler import DQProfiler
from databricks.sdk import WorkspaceClient

dbutils.widgets.text("tabela_entrada", "pos_venda.bronze.pagamentos_pendentes_eventos")  # noqa: F821
dbutils.widgets.text("fracao", "0.02")                                                  # noqa: F821
ENTRADA = dbutils.widgets.get("tabela_entrada")   # noqa: F821
FRACAO = float(dbutils.widgets.get("fracao"))     # noqa: F821
PESSOAL = re.compile(r"cliente_(id|cpf|rg|nome|email|celular|telefone)|^cpf|email|telefone|celular|^_")

df = spark.table(ENTRADA)  # noqa: F821
fora = [c for c in df.columns if PESSOAL.search(c)]
amostra = df.drop(*fora).sample(fraction=FRACAO, seed=7)
t0 = time.time()
ws = WorkspaceClient()
resumo, perfis = DQProfiler(ws).profile(amostra)
candidatas = DQGenerator(ws).generate_dq_rules(perfis)
segundos = round(time.time() - t0, 1)

# COMMAND ----------

def enxuta(r):
    chk = r.get("check", {})
    args = dict(chk.get("arguments", {}))
    col = args.get("column") or args.get("col_name")
    return {"funcao": chk.get("function"), "coluna": col, "criticidade": r.get("criticality"),
            "argumentos": {k: str(v)[:80] for k, v in args.items() if k not in ("column", "col_name")}}

saida = {"tabela": ENTRADA, "fracao": FRACAO, "linhas_amostra": amostra.count(), "colunas_perfiladas": len(amostra.columns),
         "colunas_fora_dado_pessoal": len(fora), "perfis": len(perfis), "candidatas": [enxuta(r) for r in candidatas],
         "segundos_perfil": segundos}
print(json.dumps(saida, ensure_ascii=False, indent=1))
dbutils.notebook.exit(json.dumps(saida, ensure_ascii=False))  # noqa: F821

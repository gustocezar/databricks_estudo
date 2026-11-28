# Databricks notebook source
# MAGIC %md
# MAGIC # pos_venda · 40 · Ligar o DQX Studio para a avaliação agendada
# MAGIC
# MAGIC As 12 tabelas monitoradas do DQX Studio estão agendadas para **06:30 (Brasília)**, depois desta carga. O agendador roda
# MAGIC dentro do app, e no Free Edition o app para sozinho 24 h depois de iniciado. Esta tarefa liga o `dqx-studio` se ele
# MAGIC estiver parado, para a avaliação das 06:30 acontecer. Os agendamentos são ligados e pausados com
# MAGIC `python3 dqx_studio/regras/registro_studio.py ligar|pausar`, junto com a agenda deste job.
# MAGIC
# MAGIC **Trilha (P38, L105):** o parâmetro `trilha_dqx` vem da variável do bundle. Na trilha A (DQX como código, sem o app), a
# MAGIC tarefa só registra que não há app e termina com sucesso. Na trilha B, o app precisa existir: sem ele, a tarefa falha
# MAGIC com a instrução do que fazer.

# COMMAND ----------

import json
from databricks.sdk import WorkspaceClient
from databricks.sdk.errors import NotFound

dbutils.widgets.text("trilha_dqx", "B")
TRILHA = dbutils.widgets.get("trilha_dqx").strip().upper()
APP = "dqx-studio"
if TRILHA == "A":
    print("trilha A (DQX como código): sem o app dqx-studio, nada a ligar")
    dbutils.notebook.exit(json.dumps({"app": None, "trilha": "A"}))
if TRILHA != "B":
    raise ValueError(f"trilha_dqx deve ser A ou B, veio {TRILHA!r}")

w = WorkspaceClient()
try:
    app = w.apps.get(APP)
except NotFound:
    raise RuntimeError(f"trilha B, mas o app {APP} não existe neste workspace: instale o DQX Studio (passo 5 do roteiro de "
                       "reconstrução) ou faça o deploy da carga com --var=\"trilha_dqx=A\"") from None
antes = app.compute_status.state.value if app.compute_status and app.compute_status.state else "DESCONHECIDO"
if antes not in ("ACTIVE", "STARTING"):
    app = w.apps.start(APP).result()          # espera o app ficar ativo
depois = app.compute_status.state.value if app.compute_status and app.compute_status.state else "DESCONHECIDO"
print(f"{APP}: {antes} -> {depois}")
dbutils.notebook.exit(json.dumps({"app": APP, "trilha": "B", "antes": antes, "depois": depois}))

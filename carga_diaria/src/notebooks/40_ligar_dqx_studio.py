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
# MAGIC
# MAGIC **Lakebase (L19, L130):** a cota esgotada desliga o endpoint do Lakebase do Studio, e ele não volta sozinho. Com o
# MAGIC banco desligado, o app sobe e o `/api/health` responde ok, mas toda rota `/api/v1` volta 503 "DQX Studio setup is
# MAGIC required" e a avaliação das 06:30 fica sem banco. Com o parâmetro `lakebase_endpoint` (variável `lakebase_studio` do
# MAGIC bundle), a tarefa confere o endpoint antes de ligar o app: se estiver desligado, religa e reinicia o app. Vazio, não
# MAGIC confere.

# COMMAND ----------

import json
import time
from databricks.sdk import WorkspaceClient
from databricks.sdk.errors import NotFound

dbutils.widgets.text("trilha_dqx", "B")
dbutils.widgets.text("lakebase_endpoint", "")
TRILHA = dbutils.widgets.get("trilha_dqx").strip().upper()
ENDPOINT = dbutils.widgets.get("lakebase_endpoint").strip()      # projects/<projeto>/branches/<branch>/endpoints/<endpoint>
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

# Lakebase do Studio: religa o endpoint se a cota o desligou (L19, L130). Usa a API REST, que existe em qualquer versão do SDK.
lakebase = "não conferido (lakebase_endpoint vazio)"
religou = False
if ENDPOINT:
    caminho = f"/api/2.0/postgres/{ENDPOINT}"
    try:
        ep = w.api_client.do("GET", caminho)
    except NotFound:
        raise RuntimeError(f"o endpoint Lakebase {ENDPOINT} não existe: ajuste a variável lakebase_studio do bundle "
                           "(vazia = não conferir)") from None
    if (ep.get("spec") or {}).get("disabled") or (ep.get("status") or {}).get("disabled"):
        w.api_client.do("PATCH", caminho, query={"update_mask": "spec.disabled"}, body={"spec": {"disabled": False}})
        for _ in range(60):                   # até 10 min
            ep = w.api_client.do("GET", caminho)
            if not (ep.get("status") or {}).get("disabled"):
                break
            time.sleep(10)
        else:
            raise RuntimeError(f"o endpoint {ENDPOINT} não religou em 10 min: siga o runbook 5.7 de docs/07_SUSTENTACAO.md")
        religou = True
    lakebase = "religado" if religou else "já ligado"
print(f"Lakebase {ENDPOINT or '-'}: {lakebase}")

antes = app.compute_status.state.value if app.compute_status and app.compute_status.state else "DESCONHECIDO"
if religou and antes in ("ACTIVE", "STARTING"):
    w.apps.stop(APP).result()                 # o app que subiu sem banco fica em "setup is required": reinicia
    app = w.apps.start(APP).result()
elif antes not in ("ACTIVE", "STARTING"):
    app = w.apps.start(APP).result()          # espera o app ficar ativo
depois = app.compute_status.state.value if app.compute_status and app.compute_status.state else "DESCONHECIDO"
print(f"{APP}: {antes} -> {depois}" + (" (reiniciado depois de religar o Lakebase)" if religou and antes in ("ACTIVE", "STARTING") else ""))
dbutils.notebook.exit(json.dumps({"app": APP, "trilha": "B", "lakebase": lakebase, "antes": antes, "depois": depois}))

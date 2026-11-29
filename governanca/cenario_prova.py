"""Prova do N0 (P43): roda o detector de cenário com a identidade de um service principal de teste, sem admin.

O job roda como o service principal (`run_as`), e o detector usa o SDK dentro do workspace: ninguém cria, copia nem
guarda segredo do service principal. Muda o workspace: rode só com aprovação do dono (gates G5, G6 e G8 do spec).

    python3 governanca/cenario_prova.py preparar         # cria o service principal (sem grants), a pasta e o job
    python3 governanca/cenario_prova.py rodar sem_grants # roda o detector e o provar como o service principal
    python3 governanca/cenario_prova.py conceder         # dá só o que o N0 pede: SELECT na base e um schema próprio
    python3 governanca/cenario_prova.py rodar com_grants_n0
    python3 governanca/cenario_prova.py limpar           # revoga, apaga o schema de teste, o job, a pasta e o service principal

A saída de cada rodada vai para governanca/cenario/prova_n0/<rodada>/ (CENARIO.md e cenario.json), sem usuário, e-mail,
host nem identificador (L70).
"""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import time

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import cenario  # noqa: E402

PERFIL = "dbx-workshop"
WAREHOUSE = "5f010b8396e591fb"
SP_NOME = "pos-venda-cenario-n0-teste"
PASTA = "/Workspace/Shared/pos_venda_cenario_prova"      # todo usuário do workspace lê a pasta Shared
JOB = "pos_venda_cenario_prova"
CATALOGO = "pos_venda"
DESTINO = "pos_venda.cenario_n0"                          # schema de teste, só desta prova
BASE = "pos_venda.landing.pagamentos_pendentes_one_table"
LIMITE_APPS = 3
T = cenario.TransporteCLI(PERFIL)

NOTEBOOK = '''# Databricks notebook source
# Prova do cenário (P43): o detector com a identidade do job, o service principal de teste. Gerado por
# governanca/cenario_prova.py; não edite.
import json, sys
dbutils.widgets.text("args", "{}")
a = json.loads(dbutils.widgets.get("args"))
sys.path.insert(0, a["pasta"])
import cenario
T = cenario.TransporteSDK()
caps, evid, meta = cenario.detectar(T, a["destino"], a.get("base"), a.get("warehouse"), a.get("limite_apps"), tabelas=a["tabelas"],
                                   conta=a.get("conta"))
caps["serverless"], evid["serverless"] = "sim", "este job rodou em computação serverless com a identidade testada"
if a.get("provar"):
    meta["prova"] = cenario.provar(T, a["destino"], a.get("base"), meta["warehouse"])
    cenario.aplicar_prova(caps, evid, meta["prova"])
dbutils.notebook.exit(json.dumps({"caps": caps, "evid": evid, "meta": meta}))
'''


def chamar(metodo, caminho, corpo=None, exigir=True):
    ok, r = T.chamar(metodo, caminho, corpo)
    if not ok and exigir:
        sys.exit(f"{metodo} {caminho.split('?')[0]}: {r}")
    return ok, r


def cli(*args):
    out = subprocess.run(["databricks", *args, "--profile", PERFIL], capture_output=True, text=True)
    return out.returncode == 0, cenario.limpar((out.stderr or out.stdout).strip()[:300])


def sp():
    """O service principal de teste, ou None."""
    _, r = chamar("GET", f"/api/2.0/preview/scim/v2/ServicePrincipals?filter=displayName%20eq%20%22{SP_NOME}%22")
    achados = (r or {}).get("Resources", [])
    return achados[0] if achados else None


def job_id():
    _, r = chamar("GET", f"/api/2.2/jobs/list?name={JOB}")
    jobs = (r or {}).get("jobs", [])
    return jobs[0]["job_id"] if jobs else None


def sql(s):
    ok, erro, linhas = cenario.sql(T, WAREHOUSE, s)
    print(f"{'ok   ' if ok else 'FALHA'} {s.splitlines()[0][:110]}" + (f"\n      {erro[:300]}" if not ok else ""))
    return ok


def cmd_preparar():
    s = sp()
    if not s:
        _, s = chamar("POST", "/api/2.0/preview/scim/v2/ServicePrincipals", {"displayName": SP_NOME, "active": True})
        print(f"service principal criado: {SP_NOME} (sem grants)")
    else:
        print(f"service principal já existe: {SP_NOME}")
    app = s["applicationId"]
    grupos = [g.get("display") for g in s.get("groups", [])]
    print(f"grupos: {grupos or 'nenhum listado'} · entitlements: {[e.get('value') for e in s.get('entitlements', [])] or 'os do grupo users'}")

    ok, _ = cli("workspace", "mkdirs", PASTA)
    ok1, m1 = cli("workspace", "import", f"{PASTA}/cenario.py", "--file", str(AQUI / "cenario.py"), "--format", "AUTO", "--overwrite")
    nb = AQUI / "cenario" / "_prova_notebook.py"
    nb.write_text(NOTEBOOK, encoding="utf-8")
    ok2, m2 = cli("workspace", "import", f"{PASTA}/prova_cenario", "--file", str(nb), "--format", "SOURCE", "--language", "PYTHON",
                  "--overwrite")
    nb.unlink()
    if not (ok1 and ok2):
        sys.exit(f"falhou ao enviar os arquivos: {m1} {m2}")
    print(f"arquivos enviados para {PASTA}")

    # quem cria o job com run_as precisa do papel servicePrincipal.user no service principal; o de gerente não basta
    conta = cenario.conta_id(PERFIL)
    if not conta:
        sys.exit("o perfil não tem account_id: dê a você o papel servicePrincipal.user no service principal pela interface")
    _, me = chamar("GET", "/api/2.0/preview/scim/v2/Me")
    nome = f"accounts/{conta}/servicePrincipals/{app}/ruleSets/default"
    _, rs = chamar("GET", f"/api/2.0/preview/accounts/access-control/rule-sets?name={nome}&etag=")
    regras = rs.get("grant_rules", [])
    eu = f"users/{me['userName']}"
    if not any(g.get("role") == "roles/servicePrincipal.user" and eu in g.get("principals", []) for g in regras):
        antes = next((g["principals"] for g in regras if g.get("role") == "roles/servicePrincipal.user"), [])
        regras = [g for g in regras if g.get("role") != "roles/servicePrincipal.user"] + [
            {"role": "roles/servicePrincipal.user", "principals": sorted({eu, *antes})}]
        chamar("PUT", "/api/2.0/preview/accounts/access-control/rule-sets",
               {"name": nome, "rule_set": {"name": nome, "etag": rs.get("etag", ""), "grant_rules": regras}})
        print("papel servicePrincipal.user dado a você, só neste service principal")

    spec = {"name": JOB, "run_as": {"service_principal_name": app}, "max_concurrent_runs": 1, "timeout_seconds": 1800,
            "parameters": [{"name": "args", "default": "{}"}],
            "tasks": [{"task_key": "detectar", "notebook_task": {"notebook_path": f"{PASTA}/prova_cenario"}}],
            "tags": {"projeto": "pos_venda", "funcionalidade": "cenario_prova"}}
    jid = job_id()
    if jid:
        chamar("POST", "/api/2.2/jobs/reset", {"job_id": jid, "new_settings": spec})
        print(f"job atualizado: {JOB}")
    else:
        ok, r = chamar("POST", "/api/2.2/jobs/create", spec, exigir=False)
        if not ok:
            sys.exit(f"o job não foi criado com run_as no service principal: {r}")
        print(f"job criado: {JOB} (roda como o service principal de teste)")


def cmd_rodar(rodada, provar=True):
    jid = job_id()
    if not jid:
        sys.exit("rode preparar antes")
    args = {"pasta": PASTA, "destino": DESTINO, "base": BASE, "warehouse": None, "limite_apps": LIMITE_APPS,
            "tabelas": cenario.tabelas_sistema(), "provar": provar, "conta": cenario.conta_id(PERFIL)}
    _, r = chamar("POST", "/api/2.2/jobs/run-now", {"job_id": jid, "job_parameters": {"args": json.dumps(args)}})
    rid = r["run_id"]
    print(f"run {rid} iniciado; esperando…", flush=True)
    while True:
        _, run = chamar("GET", f"/api/2.2/jobs/runs/get?run_id={rid}")
        estado = (run.get("status") or {}).get("state") or (run.get("state") or {}).get("life_cycle_state")
        if estado in ("TERMINATED", "TERMINATING", "INTERNAL_ERROR", "SKIPPED"):
            break
        time.sleep(10)
    tarefa = run["tasks"][0]["run_id"]
    ok, out = chamar("GET", f"/api/2.2/jobs/runs/get-output?run_id={tarefa}", exigir=False)
    resultado = ((out or {}).get("notebook_output") or {}).get("result") if ok else None
    if not resultado:
        sys.exit(f"o run {rid} não devolveu resultado: {cenario.limpar((out or {}).get('error', out))}")
    d = json.loads(resultado)
    caps, evid, meta = d["caps"], d["evid"], d["meta"]
    duracao = round((run.get("run_duration") or ((run.get("end_time") or 0) - (run.get("start_time") or 0))) / 60000, 1)
    meta.update({"destino": DESTINO, "base": BASE,
                 "identidade": f"service principal de teste, sem admin, rodando como job (run {rodada}, {duracao} min)"})
    print(f"run {rid}: {duracao} min")
    cenario.relatar(caps, evid, meta, f"governanca/cenario/prova_n0/{rodada}")


def grants(acao):
    app = sp()["applicationId"]
    para = "TO" if acao == "GRANT" else "FROM"
    return [f"{acao} USE CATALOG ON CATALOG {CATALOGO} {para} `{app}`",
            f"{acao} USE SCHEMA ON SCHEMA pos_venda.landing {para} `{app}`",
            f"{acao} SELECT ON TABLE {BASE} {para} `{app}`",
            f"{acao} USE SCHEMA, CREATE TABLE, CREATE FUNCTION, CREATE MATERIALIZED VIEW ON SCHEMA {DESTINO} {para} `{app}`"]


def cmd_conceder():
    """Só o que o N0 pede: ler a base e criar no próprio schema. O CAN_USE no warehouse já vem do grupo users, como para
    qualquer usuário deste workspace; por isso a lista de permissões do warehouse não muda."""
    sql(f"CREATE SCHEMA IF NOT EXISTS {DESTINO} COMMENT 'Schema de teste da prova do N0 (P43, governanca/cenario_prova.py); "
        "apagado pelo limpar.'")
    falhas = sum(not sql(s) for s in grants("GRANT"))
    sys.exit(1 if falhas else 0)


def cmd_limpar():
    s = sp()
    if s:
        if sql(f"DESCRIBE SCHEMA {DESTINO}"):
            for g in grants("REVOKE"):
                sql(g)
        else:
            for g in grants("REVOKE")[:3]:
                sql(g)
    sql(f"DROP SCHEMA IF EXISTS {DESTINO} CASCADE")
    jid = job_id()
    if jid:
        chamar("POST", "/api/2.2/jobs/delete", {"job_id": jid})
        print(f"job apagado: {JOB}")
    ok, m = cli("workspace", "delete", PASTA, "--recursive")
    print(f"{'ok   ' if ok else 'aviso'} pasta {PASTA} apagada" + ("" if ok else f": {m}"))
    if s:
        chamar("DELETE", f"/api/2.0/preview/scim/v2/ServicePrincipals/{s['id']}")
        print(f"service principal apagado: {SP_NOME}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        if cmd == "preparar":
            cmd_preparar()
        elif cmd == "rodar" and len(sys.argv) > 2:
            cmd_rodar(sys.argv[2])
        elif cmd == "conceder":
            cmd_conceder()
        elif cmd == "limpar":
            cmd_limpar()
        else:
            sys.exit(__doc__)
    except cenario.CotaEsgotada as e:
        sys.exit(f"warehouse indisponível (cota diária do Free Edition): {e}")

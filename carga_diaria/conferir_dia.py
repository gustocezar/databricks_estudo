"""Conferência da manhã, só leitura: a carga do dia, a coerência das versões (C19) e o DQX Studio (L130).

    python3 carga_diaria/conferir_dia.py ler [AAAA-MM-DD]   # padrão: hoje (Brasília); pede o workspace, não grava nada
    python3 carga_diaria/conferir_dia.py testar             # sem rede: os vereditos com respostas simuladas

O `ler` junta o que a rotina diária (seção 4 de docs/07_SUSTENTACAO.md) olha em vários lugares:
  - a execução de pos_venda_carga_diaria que começou no dia: resultado, início e duração;
  - a saída da tarefa gold_fato_snapshot: o campo `versoes` (todas as linhas conferidas e 0 incoerentes depois);
  - a saída da tarefa ligar_dqx_studio: o campo `lakebase` (já ligado, religado ou não conferido) e o estado do app;
  - a visão de agendamentos do DQX Studio: quantas tabelas rodaram com sucesso depois das 06:30 do dia. O app
    `RUNNING` não prova nada (L130): vale a rota de dados.
Saída 0 quando está tudo certo; 1 quando algum item pede atenção ou falhou, com o runbook ao lado.
"""
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

PERFIL = "dbx-workshop"
JOB = "pos_venda_carga_diaria"
FUSO = ZoneInfo("America/Sao_Paulo")
HORA_STUDIO = dt.time(6, 30)
RAIZ = Path(__file__).resolve().parents[1]


def avaliar(dia, execucao, saidas, agenda, erro_studio=None):
    """Vereditos puros: [(nível, texto)], nível em ok, atenção, falha. Sem rede, para o teste."""
    v = []
    if not execucao:
        v.append(("falha", f"carga: nenhuma execução de {JOB} começou em {dia:%d/%m} (runbook 5.3)"))
    else:
        ini = dt.datetime.fromtimestamp(execucao["start_time"] / 1000, FUSO)
        dur = (execucao.get("run_duration") or 0) / 60000
        res = (execucao.get("state") or {}).get("result_state") or (execucao.get("state") or {}).get("life_cycle_state")
        nivel = "ok" if res == "SUCCESS" else "falha"
        v.append((nivel, f"carga: {res}, início {ini:%H:%M}, {dur:.0f} min" + ("" if nivel == "ok" else " (runbooks 5.1 a 5.4)")))

    snap = saidas.get("gold_fato_snapshot")
    if execucao and snap is None:
        v.append(("atenção", "versões (C19): a tarefa gold_fato_snapshot não deixou saída"))
    elif snap is not None and "versoes" not in snap:
        v.append(("atenção", "versões (C19): sem o campo versoes; a carga rodou o notebook 30 anterior ao C19"))
    elif snap is not None:
        r = snap["versoes"]
        coerente = r.get("conferidas") == r.get("total_da_fato") and r.get("linhas_incoerentes_depois") == 0
        v.append(("ok" if coerente else "falha",
                  f"versões (C19): {r.get('conferidas')} de {r.get('total_da_fato')} conferidas, "
                  f"{r.get('linhas_incoerentes_antes')} incoerentes antes, {r.get('corrigidas')} corrigidas, "
                  f"{r.get('linhas_incoerentes_depois')} depois" + ("" if coerente else " (seção 6 de 07_SUSTENTACAO)")))

    lig = saidas.get("ligar_dqx_studio")
    if execucao and lig is None:
        v.append(("atenção", "Studio: a tarefa ligar_dqx_studio não deixou saída (runbook 5.7)"))
    elif lig is not None and lig.get("trilha") == "A":
        v.append(("ok", "Studio: trilha A, sem app"))
    elif lig is not None and "lakebase" not in lig:
        v.append(("atenção", f"Studio: sem o campo lakebase; a carga rodou o notebook 40 anterior à L130; "
                             f"app {lig.get('antes')} -> {lig.get('depois')}"))
    elif lig is not None:
        lb = lig["lakebase"]
        nota = {"religado": " (a cota tinha desligado o banco: a tarefa religou, L130)",
                "já ligado": ""}.get(lb, " (sem o parâmetro lakebase_endpoint, a tarefa não confere o banco)")
        v.append(("ok" if lb in ("religado", "já ligado") else "atenção",
                  f"Studio: Lakebase {lb}{nota}; app {lig.get('antes')} -> {lig.get('depois')}"))

    if erro_studio:
        v.append(("atenção", f"Studio: a visão de agendamentos não respondeu ({erro_studio}); runbook 5.7, L130"))
    else:
        ativas = [x for x in agenda if not x.get("paused")]
        corte = dt.datetime.combine(dia, HORA_STUDIO, FUSO)
        rodaram = [x for x in ativas if x.get("run_status") == "success" and x.get("last_run_at")
                   and dt.datetime.fromisoformat(x["last_run_at"]) >= corte]
        if not ativas:
            v.append(("atenção", f"Studio: {len(agenda)} agendamentos, nenhum ativo (pausados?)"))
        else:
            v.append(("ok" if len(rodaram) == len(ativas) else "atenção",
                      f"Studio: {len(rodaram)} de {len(ativas)} tabelas avaliadas com sucesso depois das "
                      f"{HORA_STUDIO:%H:%M} de {dia:%d/%m}" + ("" if len(rodaram) == len(ativas) else " (runbook 5.7)")))
    return v


def _cli(*args):
    saida = subprocess.run(["databricks", *args, "--profile", PERFIL, "-o", "json"], capture_output=True, text=True,
                           check=True).stdout
    return json.loads(saida)


def _studio():
    """Linhas da visão de agendamentos das tabelas do pos_venda, ou (None, erro)."""
    sys.path.insert(0, str(RAIZ / "dqx_studio" / "regras"))
    try:
        import registro_studio  # noqa: E402  (pede o token do CLI na importação)
        return registro_studio._visao(), None
    except Exception as e:  # noqa: BLE001 - 503 "setup is required", HTML no lugar do JSON, rede
        return [], f"{type(e).__name__}: {str(e)[:120]}"


def ler(dia):
    jobs = [j for j in _cli("jobs", "list", "--name", JOB) if j["settings"]["name"] == JOB]
    if not jobs:
        print(f"falha    o job {JOB} não existe neste workspace")
        return 1
    execucao, saidas = None, {}
    for r in _cli("jobs", "list-runs", "--job-id", str(jobs[0]["job_id"]), "--limit", "10"):
        if dt.datetime.fromtimestamp(r["start_time"] / 1000, FUSO).date() == dia:
            execucao = r                              # a lista vem da mais nova para a mais antiga
            break
    if execucao:
        for t in _cli("jobs", "get-run", str(execucao["run_id"])).get("tasks", []):
            if t["task_key"] in ("gold_fato_snapshot", "ligar_dqx_studio"):
                saida = (_cli("jobs", "get-run-output", str(t["run_id"])).get("notebook_output") or {}).get("result")
                saidas[t["task_key"]] = json.loads(saida) if saida else None
    agenda, erro = _studio()
    vereditos = avaliar(dia, execucao, saidas, agenda, erro)
    print(f"Conferência da manhã de {dia:%d/%m/%Y}" + (f" (run {execucao['run_id']})" if execucao else ""))
    for nivel, texto in vereditos:
        print(f"{nivel:<8} {texto}")
    return 0 if all(n == "ok" for n, _ in vereditos) else 1


def testar():
    dia = dt.date(2026, 12, 5)
    ms = int(dt.datetime(2026, 12, 5, 5, 0, tzinfo=FUSO).timestamp() * 1000)
    exe = {"run_id": 1, "start_time": ms, "run_duration": 16 * 60000, "state": {"result_state": "SUCCESS"}}
    versoes = {"conferidas": 34253716, "total_da_fato": 34253716, "linhas_incoerentes_antes": 0, "corrigidas": 0,
               "linhas_incoerentes_depois": 0}
    snap = {"intervalo": ["2026-12-05", "2026-12-05"], "versoes": versoes}
    lig = {"app": "dqx-studio", "trilha": "B", "lakebase": "já ligado", "antes": "ACTIVE", "depois": "ACTIVE"}
    agenda = [{"name": f"t{i}", "paused": False, "run_status": "success", "last_run_at": "2026-12-05T09:31:00+00:00"}
              for i in range(12)]
    ontem = dict(agenda[0], last_run_at="2026-12-04T09:31:00+00:00")
    casos = [
        ("tudo certo", dict(), ["ok"] * 4),
        ("Lakebase religado pela tarefa", dict(saidas={"gold_fato_snapshot": snap, "ligar_dqx_studio": dict(lig, lakebase="religado")}),
         ["ok"] * 4),
        ("notebook 30 anterior ao C19", dict(saidas={"gold_fato_snapshot": {"intervalo": []}, "ligar_dqx_studio": lig}),
         ["ok", "atenção", "ok", "ok"]),
        ("versões incoerentes depois", dict(saidas={"gold_fato_snapshot": {"versoes": dict(versoes, linhas_incoerentes_depois=3)},
                                                     "ligar_dqx_studio": lig}), ["ok", "falha", "ok", "ok"]),
        ("carga falhou", dict(execucao=dict(exe, state={"result_state": "FAILED"}), saidas={}),
         ["falha", "atenção", "atenção", "ok"]),
        ("sem carga no dia", dict(execucao=None, saidas={}), ["falha", "ok"]),
        ("Studio com 11 de 12", dict(agenda=agenda[1:] + [ontem]), ["ok", "ok", "ok", "atenção"]),
        ("Studio sem banco (503)", dict(agenda=[], erro_studio="RuntimeError: HTTP 503"), ["ok", "ok", "ok", "atenção"]),
        ("agendamentos pausados", dict(agenda=[dict(x, paused=True) for x in agenda]), ["ok", "ok", "ok", "atenção"]),
        ("lakebase_endpoint vazio", dict(saidas={"gold_fato_snapshot": snap, "ligar_dqx_studio": dict(lig, lakebase="não conferido (lakebase_endpoint vazio)")}),
         ["ok", "ok", "atenção", "ok"]),
        ("notebook 40 anterior à L130", dict(saidas={"gold_fato_snapshot": snap, "ligar_dqx_studio": {"app": "dqx-studio", "trilha": "B", "antes": "STOPPED", "depois": "ACTIVE"}}),
         ["ok", "ok", "atenção", "ok"]),
        ("trilha A", dict(saidas={"gold_fato_snapshot": snap, "ligar_dqx_studio": {"app": None, "trilha": "A"}}), ["ok"] * 4),
    ]
    falhas = 0
    for nome, mudar, esperado in casos:
        args = dict(dia=dia, execucao=exe, saidas={"gold_fato_snapshot": snap, "ligar_dqx_studio": lig}, agenda=agenda,
                    erro_studio=None)
        args.update(mudar)
        niveis = [n for n, _ in avaliar(**args)]
        passou = niveis == esperado
        falhas += not passou
        print(f"{'ok   ' if passou else 'FALHA'} {nome}" + ("" if passou else f": veio {niveis}, esperado {esperado}"))
    print(f"{len(casos) - falhas}/{len(casos)} casos")
    return 1 if falhas else 0


if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else "ler"
    if modo == "testar":
        sys.exit(testar())
    if modo == "ler":
        alvo = dt.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else dt.datetime.now(FUSO).date()
        sys.exit(ler(alvo))
    sys.exit(__doc__)

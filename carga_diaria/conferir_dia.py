"""Conferência da manhã, só leitura: a carga do dia, a coerência das versões (C19) e o DQX Studio (L130).

    python3 carga_diaria/conferir_dia.py ler [AAAA-MM-DD]   # padrão: hoje (Brasília); pede o workspace, não grava nada
    python3 carga_diaria/conferir_dia.py testar             # sem rede: os vereditos com respostas simuladas

O `ler` junta o que a rotina diária (seção 4 de docs/07_SUSTENTACAO.md) olha em vários lugares:
  - a execução de pos_venda_carga_diaria que começou no dia: resultado, início, duração e o intervalo das fotos que
    a gold_fato_snapshot gravou, que tem de conter o dia (execução que só reprocessou outro período não prova o dia);
  - a saída da tarefa gold_fato_snapshot: o campo `versoes` (todas as linhas conferidas e 0 incoerentes depois), com
    as contagens inteiras presentes: campo ausente não é zero medido (L119);
  - a saída da tarefa ligar_dqx_studio: o campo `lakebase` (já ligado, religado ou não conferido) e o estado do app;
  - a visão de agendamentos do DQX Studio: quantas das tabelas do registro do Studio (as 12 esperadas, não as que
    vieram na resposta) rodaram com sucesso entre as 06:30 e a meia-noite do dia (Brasília); ausente ou pausada pede
    atenção (N65). Se mais de uma execução começou no dia, vale a cujas fotos contêm o dia (backfill não encobre). A visão só guarda a última avaliação, então avaliação de um dia seguinte não prova o dia pedido. O
    app `RUNNING` não prova nada (L130): vale a rota de dados.
Saída 0 quando está tudo certo; 1 quando algum item pede atenção ou falhou, com o runbook ao lado. Os três limites
acima vieram da reavaliação independente de 04/12 (N37).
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


def _data(texto):
    try:
        return dt.date.fromisoformat(str(texto)[:10])
    except ValueError:
        return None


def _inteiro(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _quando(texto):
    try:
        return dt.datetime.fromisoformat(texto) if texto else None
    except ValueError:
        return None


def _esperadas():
    """As tabelas que o Studio tem de avaliar todo dia ({nome: id}), do registro gravado pelo registro_studio.py."""
    arq = RAIZ / "dqx_studio" / "regras" / "resultados" / "registro_studio.json"
    return json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}


def avaliar(dia, execucao, saidas, agenda, erro_studio=None, esperadas=None):
    """Vereditos puros: [(nível, texto)], nível em ok, atenção, falha. Sem rede, para o teste. `esperadas` ({nome: id})
    é o conjunto que o Studio tem de avaliar; sem ele, vale o registro do Studio (N65: a resposta não define o total)."""
    v = []
    snap = saidas.get("gold_fato_snapshot")
    ger = saidas.get("gerar_eventos") or {}
    gravadas = ger.get("gravadas") if _inteiro(ger.get("gravadas")) else None
    if not execucao:
        v.append(("falha", f"carga: nenhuma execução de {JOB} começou em {dia:%d/%m} (runbook 5.3)"))
    else:
        ini = dt.datetime.fromtimestamp(execucao["start_time"] / 1000, FUSO)
        dur = (execucao.get("run_duration") or 0) / 60000
        res = (execucao.get("state") or {}).get("result_state") or (execucao.get("state") or {}).get("life_cycle_state")
        base = f"carga: {res}, início {ini:%H:%M}, {dur:.0f} min"
        intervalo = (snap or {}).get("intervalo") or []
        de, ate = (_data(intervalo[0]), _data(intervalo[-1])) if intervalo else (None, None)
        if res != "SUCCESS":
            v.append(("falha", base + " (runbooks 5.1 a 5.4)"))
        elif de and ate and de <= dia <= ate and gravadas == 0:
            # 10/12/2026: a carga das 05:00 carregou um dia que já estava no bronze e marcou SUCCESS sem dado novo
            v.append(("atenção", base + f", mas a gerar_eventos gravou 0 linhas: o dia {ger.get('intervalo')} já estava "
                                        "no bronze e nenhum dia de dado novo entrou (seção 6 de 07_SUSTENTACAO)"))
        elif de and ate and de <= dia <= ate:
            v.append(("ok", base + f", fotos de {de:%d/%m}" + ("" if de == ate else f" a {ate:%d/%m}")
                      + (f", {gravadas:,} linhas novas no bronze".replace(",", ".") if gravadas else
                         ", linhas novas não informadas (notebook 10 anterior a 10/12)")))
        elif de and ate:
            v.append(("atenção", base + f", mas as fotos gravadas foram de {de:%d/%m} a {ate:%d/%m}, não de {dia:%d/%m}: "
                                        "é reprocessamento de outro período, e o dia pedido precisa de outra prova "
                                        "(seção 6 de 07_SUSTENTACAO)"))
        else:
            v.append(("atenção", base + f", mas a saída da gold_fato_snapshot não traz o intervalo: não dá para provar "
                                        f"que as fotos de {dia:%d/%m} foram gravadas (L119)"))

    if execucao and snap is None:
        v.append(("atenção", "versões (C19): a tarefa gold_fato_snapshot não deixou saída"))
    elif snap is not None and "versoes" not in snap:
        v.append(("atenção", "versões (C19): sem o campo versoes; a carga rodou o notebook 30 anterior ao C19"))
    elif snap is not None and not all(_inteiro(snap["versoes"].get(k))
                                      for k in ("conferidas", "total_da_fato", "linhas_incoerentes_depois")):
        r = snap["versoes"]
        v.append(("atenção", f"versões (C19): a saída não traz as contagens inteiras (conferidas={r.get('conferidas')!r}, "
                             f"total_da_fato={r.get('total_da_fato')!r}, depois={r.get('linhas_incoerentes_depois')!r}): "
                             "campo ausente não é zero medido (L119)"))
    elif snap is not None:
        r = snap["versoes"]
        coerente = r["conferidas"] == r["total_da_fato"] and r["linhas_incoerentes_depois"] == 0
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
        esp = _esperadas() if esperadas is None else dict(esperadas)
        ids_esp = {i for i in esp.values() if i}

        def e_esperada(x):
            return x.get("name") in esp or x.get("source_id") in ids_esp

        if esp:
            agenda = [x for x in agenda if e_esperada(x)]
            vistas = {n for n, i in esp.items() if any(x.get("name") == n or (i and x.get("source_id") == i) for x in agenda)}
            faltam = sorted(set(esp) - vistas)
        else:
            faltam = []
        pausadas = [x for x in agenda if x.get("paused")]
        ativas = [x for x in agenda if not x.get("paused")]
        total = len(esp) or len(ativas)
        corte = dt.datetime.combine(dia, HORA_STUDIO, FUSO)
        fim = dt.datetime.combine(dia + dt.timedelta(days=1), dt.time(0), FUSO)
        quando = {id(x): _quando(x.get("last_run_at")) for x in ativas}
        rodaram = [x for x in ativas if x.get("run_status") == "success" and quando[id(x)]
                   and corte <= quando[id(x)] < fim]
        depois = [x for x in ativas if quando[id(x)] and quando[id(x)] >= fim]
        if not ativas:
            v.append(("atenção", f"Studio: {len(agenda)} agendamentos, nenhum ativo (pausados?)"))
        else:
            tudo = len(rodaram) == total and not faltam and not pausadas
            nota = (f"; {len(depois)} já têm avaliação de depois de {dia:%d/%m}, e a visão só guarda a última: o dia "
                    "pedido precisa de outra prova" if depois else "")
            nota += f"; {len(faltam)} não vieram na resposta" if faltam else ""
            nota += f"; {len(pausadas)} pausadas" if pausadas else ""
            v.append(("ok" if tudo else "atenção",
                      f"Studio: {len(rodaram)} de {total} tabelas avaliadas com sucesso entre as "
                      f"{HORA_STUDIO:%H:%M} e a meia-noite de {dia:%d/%m}" + nota + ("" if tudo else " (runbook 5.7)")))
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


def _saidas(run_id):
    saidas = {}
    for t in _cli("jobs", "get-run", str(run_id)).get("tasks", []):
        if t["task_key"] in ("gold_fato_snapshot", "ligar_dqx_studio", "gerar_eventos"):
            saida = (_cli("jobs", "get-run-output", str(t["run_id"])).get("notebook_output") or {}).get("result")
            saidas[t["task_key"]] = json.loads(saida) if saida else None
    return saidas


def ler(dia):
    jobs = [j for j in _cli("jobs", "list", "--name", JOB) if j["settings"]["name"] == JOB]
    if not jobs:
        print(f"falha    o job {JOB} não existe neste workspace")
        return 1
    # N65 (reavaliação de 05/12): um backfill de outro período, começado depois no mesmo dia, não encobre a carga do
    # dia. Entre as execuções que começaram no dia (da mais nova para a mais antiga), vale a primeira cujas fotos
    # contêm o dia; sem nenhuma, a mais nova, que o avaliar marca como atenção.
    do_dia = [r for r in _cli("jobs", "list-runs", "--job-id", str(jobs[0]["job_id"]), "--limit", "10")
              if dt.datetime.fromtimestamp(r["start_time"] / 1000, FUSO).date() == dia]
    execucao, saidas = None, {}
    for r in do_dia:
        s = _saidas(r["run_id"])
        if execucao is None:
            execucao, saidas = r, s
        intervalo = (s.get("gold_fato_snapshot") or {}).get("intervalo") or []
        if intervalo and _data(intervalo[0]) and _data(intervalo[-1]) and _data(intervalo[0]) <= dia <= _data(intervalo[-1]):
            execucao, saidas = r, s
            break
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
    amanha = [dict(x, last_run_at="2026-12-06T09:31:00+00:00") for x in agenda]
    meia_noite = [dict(x, last_run_at="2026-12-06T02:59:00+00:00") for x in agenda]   # 23:59 de 05/12 em Brasília
    casos = [
        ("tudo certo", dict(), ["ok"] * 4),
        # 10/12/2026: SUCCESS sem dado novo (o dia já estava no bronze) não é ok
        ("carga sem linhas novas", dict(saidas={"gold_fato_snapshot": snap, "ligar_dqx_studio": lig,
                                                "gerar_eventos": {"intervalo": ["2026-12-05", "2026-12-05"], "gravadas": 0}}),
         ["atenção", "ok", "ok", "ok"]),
        ("carga com linhas novas", dict(saidas={"gold_fato_snapshot": snap, "ligar_dqx_studio": lig,
                                                "gerar_eventos": {"intervalo": ["2026-12-05", "2026-12-05"], "gravadas": 8095}}),
         ["ok"] * 4),
        ("Lakebase religado pela tarefa", dict(saidas={"gold_fato_snapshot": snap, "ligar_dqx_studio": dict(lig, lakebase="religado")}),
         ["ok"] * 4),
        ("notebook 30 anterior ao C19", dict(saidas={"gold_fato_snapshot": {"intervalo": snap["intervalo"]},
                                                      "ligar_dqx_studio": lig}), ["ok", "atenção", "ok", "ok"]),
        ("versões incoerentes depois", dict(saidas={"gold_fato_snapshot": dict(snap, versoes=dict(versoes, linhas_incoerentes_depois=3)),
                                                     "ligar_dqx_studio": lig}), ["ok", "falha", "ok", "ok"]),
        # reavaliação independente de 04/12 (N37): evidência de outro dia ou incompleta não aprova
        ("Studio só avaliou no dia seguinte", dict(agenda=amanha), ["ok", "ok", "ok", "atenção"]),
        ("avaliação às 23:59 de Brasília conta", dict(agenda=meia_noite), ["ok"] * 4),
        ("carga do dia reprocessou outro período", dict(saidas={"gold_fato_snapshot": dict(snap, intervalo=["2026-11-01", "2026-11-01"]),
                                                                "ligar_dqx_studio": lig}), ["atenção", "ok", "ok", "ok"]),
        ("backfill que contém o dia", dict(saidas={"gold_fato_snapshot": dict(snap, intervalo=["2026-11-01", "2026-12-05"]),
                                                   "ligar_dqx_studio": lig}), ["ok"] * 4),
        ("saída sem o intervalo", dict(saidas={"gold_fato_snapshot": {"versoes": versoes}, "ligar_dqx_studio": lig}),
         ["atenção", "ok", "ok", "ok"]),
        ("saída sem as contagens da fato", dict(saidas={"gold_fato_snapshot": dict(snap, versoes={"linhas_incoerentes_depois": 0}),
                                                        "ligar_dqx_studio": lig}), ["ok", "atenção", "ok", "ok"]),
        ("carga falhou", dict(execucao=dict(exe, state={"result_state": "FAILED"}), saidas={}),
         ["falha", "atenção", "atenção", "ok"]),
        ("sem carga no dia", dict(execucao=None, saidas={}), ["falha", "ok"]),
        ("Studio com 11 de 12", dict(agenda=agenda[1:] + [ontem]), ["ok", "ok", "ok", "atenção"]),
        ("Studio sem banco (503)", dict(agenda=[], erro_studio="RuntimeError: HTTP 503"), ["ok", "ok", "ok", "atenção"]),
        ("agendamentos pausados", dict(agenda=[dict(x, paused=True) for x in agenda]), ["ok", "ok", "ok", "atenção"]),
        # reavaliação independente de 05/12 (N65): o total é o das tabelas esperadas, não o da resposta
        ("uma das 12 não veio na resposta", dict(agenda=agenda[1:]), ["ok", "ok", "ok", "atenção"]),
        ("uma das 12 veio pausada", dict(agenda=agenda[1:] + [dict(agenda[0], paused=True)]), ["ok", "ok", "ok", "atenção"]),
        ("tabela fora das esperadas não conta", dict(agenda=agenda + [dict(agenda[0], name="outra")]), ["ok"] * 4),
        ("lakebase_endpoint vazio", dict(saidas={"gold_fato_snapshot": snap, "ligar_dqx_studio": dict(lig, lakebase="não conferido (lakebase_endpoint vazio)")}),
         ["ok", "ok", "atenção", "ok"]),
        ("notebook 40 anterior à L130", dict(saidas={"gold_fato_snapshot": snap, "ligar_dqx_studio": {"app": "dqx-studio", "trilha": "B", "antes": "STOPPED", "depois": "ACTIVE"}}),
         ["ok", "ok", "atenção", "ok"]),
        ("trilha A", dict(saidas={"gold_fato_snapshot": snap, "ligar_dqx_studio": {"app": None, "trilha": "A"}}), ["ok"] * 4),
    ]
    falhas = 0
    for nome, mudar, esperado in casos:
        args = dict(dia=dia, execucao=exe, saidas={"gold_fato_snapshot": snap, "ligar_dqx_studio": lig}, agenda=agenda,
                    erro_studio=None, esperadas={f"t{i}": None for i in range(12)})
        args.update(mudar)
        niveis = [n for n, _ in avaliar(**args)]
        passou = niveis == esperado
        falhas += not passou
        print(f"{'ok   ' if passou else 'FALHA'} {nome}" + ("" if passou else f": veio {niveis}, esperado {esperado}"))
    # N65: no ler, um backfill de outro período começado depois, no mesmo dia, não encobre a carga do dia
    from unittest.mock import patch
    antigo = dict(snap, intervalo=["2026-11-01", "2026-11-01"])
    backfill = dict(exe, run_id=2, start_time=ms + 3_600_000)
    saida_por_task = {10: snap, 11: lig, 20: antigo, 21: lig}

    def cli(_area, op, *a):
        if op == "list":
            return [{"job_id": 1, "settings": {"name": JOB}}]
        if op == "list-runs":
            return [backfill, exe]
        if op == "get-run":
            return {"tasks": [{"task_key": "gold_fato_snapshot", "run_id": int(a[0]) * 10},
                              {"task_key": "ligar_dqx_studio", "run_id": int(a[0]) * 10 + 1}]}
        return {"notebook_output": {"result": json.dumps(saida_por_task[int(a[0])])}}
    import contextlib
    import io
    with patch(__name__ + "._cli", cli), patch(__name__ + "._studio", return_value=(agenda, None)), \
            patch(__name__ + "._esperadas", return_value={f"t{i}": None for i in range(12)}), \
            contextlib.redirect_stdout(io.StringIO()) as out:
        codigo = ler(dia)
    passou = codigo == 0 and "(run 1)" in out.getvalue()
    falhas += not passou
    print(f"{'ok   ' if passou else 'FALHA'} ler: backfill de outro período depois da carga do dia não a encobre")
    print(f"{len(casos) + 1 - falhas}/{len(casos) + 1} casos")
    return 1 if falhas else 0


if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else "ler"
    if modo == "testar":
        sys.exit(testar())
    if modo == "ler":
        alvo = dt.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else dt.datetime.now(FUSO).date()
        sys.exit(ler(alvo))
    sys.exit(__doc__)

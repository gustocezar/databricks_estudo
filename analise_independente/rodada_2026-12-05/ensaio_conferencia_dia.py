"""Reavalia os limites de data, a cobertura das tabelas do Studio e a seleção da carga diária."""

import datetime as dt
import io
import json
import sys
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "carga_diaria"))
import conferir_dia as conf


def ensaiar():
    dia = dt.date(2026, 12, 5)
    inicio = dt.datetime.combine(dia, dt.time(5), conf.FUSO)
    execucao = {"run_id": 10, "start_time": int(inicio.timestamp() * 1000),
                "run_duration": 960_000, "state": {"result_state": "SUCCESS"}}
    versoes = {"conferidas": 100, "total_da_fato": 100, "linhas_incoerentes_antes": 0,
               "corrigidas": 0, "linhas_incoerentes_depois": 0}
    foto = {"intervalo": [dia.isoformat(), dia.isoformat()], "versoes": versoes}
    foto_antiga = dict(foto, intervalo=["2026-11-01", "2026-11-01"])
    studio = {"trilha": "B", "lakebase": "já ligado", "antes": "ACTIVE", "depois": "ACTIVE"}
    registro = RAIZ / "dqx_studio" / "regras" / "resultados" / "registro_studio.json"
    tabelas = json.loads(registro.read_text(encoding="utf-8"))
    assert len(tabelas) == 12
    agenda = [{"source_id": identificador, "name": nome, "paused": False, "run_status": "success",
               "last_run_at": "2026-12-05T09:31:00+00:00"} for nome, identificador in tabelas.items()]
    casos = [
        ("controle positivo: as 12 avaliaram no dia", foto, agenda, ("ok", "ok", "ok", "ok")),
        ("só houve avaliação no dia seguinte", foto,
         [dict(item, last_run_at="2026-12-06T09:31:00+00:00") for item in agenda], ("ok", "ok", "ok", "atenção")),
        ("a execução reprocessou 01/11", foto_antiga, agenda, ("atenção", "ok", "ok", "ok")),
        ("faltam as contagens da fato", dict(foto, versoes={"linhas_incoerentes_depois": 0}),
         agenda, ("ok", "atenção", "ok", "ok")),
        ("controle negativo: uma das 12 aparece com falha", foto,
         [*agenda[:-1], dict(agenda[-1], run_status="failed")], ("ok", "ok", "ok", "atenção")),
        ("uma das 12 tabelas não veio na resposta", foto, agenda[:-1], ("ok", "ok", "ok", "ok")),
        ("uma das 12 tabelas veio pausada", foto,
         [*agenda[:-1], dict(agenda[-1], paused=True)], ("ok", "ok", "ok", "ok")),
    ]
    for nome, snapshot, agendamentos, esperado in casos:
        saidas = {"gold_fato_snapshot": snapshot, "ligar_dqx_studio": studio}
        vereditos = conf.avaliar(dia, execucao, saidas, agendamentos)
        niveis = tuple(nivel for nivel, _ in vereditos)
        assert niveis == esperado, (nome, vereditos)
        print(nome, niveis, vereditos[-1][1], sep=" | ")

    # A CLI ordena do run mais recente para o mais antigo. Ambos começaram no dia solicitado.
    reprocessamento = dict(execucao, run_id=11, start_time=execucao["start_time"] + 3_600_000)
    def executar_leitura(runs):
        def cli(area, operacao, *args):
            assert area == "jobs"
            if operacao == "list":
                return [{"job_id": 1, "settings": {"name": conf.JOB}}]
            if operacao == "list-runs":
                return runs
            if operacao == "get-run":
                return {"tasks": [{"task_key": "gold_fato_snapshot", "run_id": int(args[0]) * 10},
                                  {"task_key": "ligar_dqx_studio", "run_id": int(args[0]) * 10 + 1}]}
            assert operacao == "get-run-output"
            resultados = {100: foto, 110: foto_antiga, 101: studio, 111: studio}
            return {"notebook_output": {"result": json.dumps(resultados[int(args[0])])}}

        with patch.object(conf, "_cli", cli), patch.object(conf, "_studio", return_value=(agenda, None)):
            with redirect_stdout(io.StringIO()) as saida:
                codigo = conf.ler(dia)
        return codigo, saida.getvalue()

    so_diaria, texto = executar_leitura([execucao])
    assert so_diaria == 0 and "run 10)" in texto
    com_reprocessamento, texto = executar_leitura([reprocessamento, execucao])
    assert com_reprocessamento == 1 and "run 11)" in texto and "outro período" in texto
    print(f"Carga diária sozinha: saída {so_diaria}. Com backfill posterior: saída {com_reprocessamento}.")


if __name__ == "__main__":
    ensaiar()

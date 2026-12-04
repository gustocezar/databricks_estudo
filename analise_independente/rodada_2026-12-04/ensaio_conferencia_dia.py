"""Reproduz três aprovações indevidas da conferência diária e um controle positivo."""

import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "carga_diaria"))
from conferir_dia import FUSO, avaliar


def ensaiar():
    dia = dt.date(2026, 12, 4)
    inicio = dt.datetime.combine(dia, dt.time(5), FUSO)
    execucao = {"start_time": int(inicio.timestamp() * 1000), "run_duration": 960_000,
                "state": {"result_state": "SUCCESS"}}
    versoes = {"conferidas": 100, "total_da_fato": 100, "linhas_incoerentes_antes": 0,
               "corrigidas": 0, "linhas_incoerentes_depois": 0}
    foto = {"intervalo": [dia.isoformat(), dia.isoformat()], "versoes": versoes}
    studio = {"trilha": "B", "lakebase": "já ligado", "antes": "ACTIVE", "depois": "ACTIVE"}
    agenda = [{"name": f"tabela_{i}", "paused": False, "run_status": "success",
               "last_run_at": "2026-12-04T09:31:00+00:00"} for i in range(12)]

    casos = [
        ("controle: carga e avaliações em 04/12", foto, agenda),
        ("Studio só avaliou em 05/12", foto,
         [dict(item, last_run_at="2026-12-05T09:31:00+00:00") for item in agenda]),
        ("execução de 04/12 só reprocessou 01/11", dict(foto, intervalo=["2026-11-01", "2026-11-01"]), agenda),
        ("saída sem as contagens da fato", dict(foto, versoes={"linhas_incoerentes_depois": 0}), agenda),
    ]
    for nome, snapshot, agendamentos in casos:
        saidas = {"gold_fato_snapshot": snapshot, "ligar_dqx_studio": studio}
        vereditos = avaliar(dia, execucao, saidas, agendamentos)
        print(nome)
        for nivel, mensagem in vereditos:
            print(f"  {nivel:<7} {mensagem}")
        # O controle deve passar. Nos outros três casos, a aprovação reproduz o defeito observado.
        assert [nivel for nivel, _ in vereditos] == ["ok"] * 4, nome


if __name__ == "__main__":
    ensaiar()

"""Reproduz a leitura de históricos e o preflight com respostas sintéticas e sem serviços externos."""

import io
import json
import sys
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "governanca"), str(RAIZ / "noturno")]
import exportar_historicos
import noturno
import sql_util


def verificar_paginacao():
    resposta = {
        "status": {"state": "SUCCEEDED"},
        "manifest": {"schema": {"columns": [{"name": "valor"}]}, "total_row_count": 2, "total_chunk_count": 2},
        "result": {"data_array": [["A"]], "chunk_index": 0, "next_chunk_index": 1,
                   "next_chunk_internal_link": "/api/2.0/sql/statements/amostra/result/chunks/1"},
    }
    respostas = [resposta, {"chunk_index": 1, "data_array": [["B"]]}]
    cli = [CompletedProcess([], 0, stdout=json.dumps(r), stderr="") for r in respostas]
    with patch.object(sql_util.subprocess, "run", side_effect=cli) as chamadas:
        linhas = exportar_historicos.sql("SELECT valor FROM amostra")
    assert linhas == [{"valor": "A"}] and chamadas.call_count == 1
    print("Exportação: o manifesto da API informa 2 linhas; o exportador recebe 1 e encerra após a primeira chamada.")


def verificar_preflight(carga_ativa):
    def rodar(comando):
        if comando[:2] == ["git", "rev-parse"]:
            return 0, "main", ""
        if comando[:2] == ["git", "rev-list"]:
            return 0, "0", ""
        if comando[:2] in (["git", "status"], ["git", "fetch"]):
            return 0, "", ""
        if comando[:3] == ["databricks", "jobs", "list"]:
            return 0, '[{"job_id":1}]', ""
        if comando[:3] == ["databricks", "jobs", "list-runs"]:
            if carga_ativa:
                return 0, '[{"state":{"life_cycle_state":"RUNNING"}}]', ""
            return 1, "", "consulta indisponível"
        raise AssertionError(f"Chamada inesperada: {comando}")

    saida = io.StringIO()
    with (patch.object(noturno, "agora", return_value=datetime(2026, 12, 2, 0, 45)),
          patch.object(noturno, "noites_sem_relatorio", return_value=[]),
          patch.object(noturno, "rodar", side_effect=rodar),
          patch.object(noturno, "gh_json", return_value=[]),
          patch.object(noturno, "executar", return_value=("FAILED", "medição indisponível", [])),
          redirect_stdout(saida)):
        codigo = noturno.preflight()
    observado = json.loads(saida.getvalue())
    assert observado["ok"] == (not carga_ativa) and codigo == int(carga_ativa)
    return observado["ok"]


if __name__ == "__main__":
    verificar_paginacao()
    print("Preflight com carga ativa conhecida: ok =", verificar_preflight(True))
    print("Preflight com estado da carga e consumo indisponíveis: ok =", verificar_preflight(False))

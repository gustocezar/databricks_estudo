"""Reavalia a proteção contra carga ativa, exportações simultâneas e publicação das tabelas de tuning."""
import contextlib
import csv
import datetime
import io
import json
import re
import shutil
import sqlite3
import sys
import tempfile
import threading
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ / nome) for nome in ("governanca", "noturno", "tuning")]
import exportar_historicos as historicos
import noturno
import tuning


def preflight(fases):
    # A lista completa está da execução mais recente para a mais antiga.
    def rodar(cmd):
        if cmd[:2] == ["git", "rev-parse"]:
            return 0, "main", ""
        if cmd[:2] == ["git", "rev-list"]:
            return 0, "0", ""
        if cmd[:2] in (["git", "status"], ["git", "fetch"]):
            return 0, "", ""
        if cmd[:3] == ["databricks", "jobs", "list"]:
            return 0, '[{"job_id":1}]', ""
        if cmd[:3] == ["databricks", "jobs", "list-runs"]:
            candidatas = fases
            if "--active-only" in cmd:
                candidatas = [fase for fase in fases if fase == "RUNNING"]
            limite = int(cmd[cmd.index("--limit") + 1]) if "--limit" in cmd else len(candidatas)
            runs = [{"run_id": i + 1, "state": {"life_cycle_state": fase}} for i, fase in enumerate(candidatas[:limite])]
            return 0, json.dumps(runs), ""
        raise AssertionError(cmd)

    saida = io.StringIO()
    with patch.multiple(noturno, agora=lambda: datetime.datetime(2026, 12, 5, 0, 45),
                        noites_sem_relatorio=lambda dia: [], rodar=rodar, gh_json=lambda args: [],
                        executar=lambda sql: ("SUCCEEDED", "", [{"dbu": "10"}])), contextlib.redirect_stdout(saida):
        codigo = noturno.preflight()
    r = json.loads(saida.getvalue())
    return codigo, r["ok"], r["pode_sem_warehouse"]


def ensaiar_preflight():
    for fase in ("RUNNING", "TERMINATING", "WAITING_FOR_RETRY"):
        assert preflight([fase]) == (1, False, False), fase
    assert preflight([None]) == (1, False, True)
    assert preflight(["SKIPPED"] * 3 + ["RUNNING"]) == (0, True, True)
    print("Preflight bloqueou três fases ativas e restringiu a fase ausente ao modo sem warehouse.")
    print("Com três SKIPPED mais recentes que uma RUNNING, o preflight liberou a rodada.")


def ensaiar_historicos(pasta):
    dia = datetime.date(2026, 12, 5)
    vez_a = threading.Event()
    vez_b = threading.Event()
    a_terminou = threading.Event()
    resultados = {}
    ultima = list(historicos.TABELAS)[-1]

    def aguardar(evento):
        if not evento.wait(timeout=8):
            raise AssertionError("as duas exportações não chegaram ao ponto esperado")

    def sql_com_marca(consulta):
        if "information_schema.column_tags" in consulta:
            return []
        if "information_schema.columns" in consulta:
            nome = re.search(r"table_name = '(\w+)'", consulta).group(1)
            tabela = next(t for t in historicos.TABELAS if t.endswith("." + nome))
            return [{"column_name": c, "data_type": "STRING"} for c in historicos.TABELAS[tabela][0]]
        tabela = next(t for t in historicos.TABELAS if f"FROM {t} " in consulta)
        marca = threading.current_thread().name
        if tabela == ultima and marca == "lote_A":
            vez_a.set()
            aguardar(vez_b)
        if tabela == ultima and marca == "lote_B":
            vez_b.set()
            aguardar(a_terminou)
        return [dict.fromkeys(historicos.TABELAS[tabela][0], marca)]

    def exportar():
        marca = threading.current_thread().name
        try:
            resultados[marca] = historicos.cmd_exportar(dia)
        except Exception as erro:
            resultados[marca] = type(erro).__name__
        finally:
            if marca == "lote_A":
                a_terminou.set()

    with patch.multiple(historicos, PASTA=pasta, sql=sql_com_marca), contextlib.redirect_stdout(io.StringIO()):
        # Sincroniza as consultas finais. Cada processo já escreveu cinco dos seis CSVs.
        a = threading.Thread(name="lote_A", target=exportar)
        b = threading.Thread(name="lote_B", target=exportar)
        a.start()
        aguardar(vez_a)
        b.start()
        a.join()
        b.join()
        codigo = historicos.cmd_conferir()
        marcas = []
        for arq in (pasta / str(dia)).glob("*.csv"):
            with arq.open(encoding="utf-8", newline="") as f:
                marcas.append(list(csv.reader(f))[1][0])
    assert resultados == {"lote_A": 0, "lote_B": "FileNotFoundError"}, resultados
    assert (marcas.count("lote_A"), marcas.count("lote_B"), codigo) == (1, 5, 0)
    print("Exportações simultâneas: a primeira retornou 0, a segunda FileNotFoundError.")
    print("O diretório publicado tinha 1 CSV da primeira e 5 da segunda; conferir retornou 0.")


def ensaiar_tuning(pasta):
    pasta.mkdir()
    for nome in ("inventario.json", "uso.json", "recomendacoes.json"):
        shutil.copyfile(RAIZ / "tuning" / "pos_venda" / nome, pasta / nome)
    args = SimpleNamespace(ensaio=True, saida=pasta)
    banco = sqlite3.connect(":memory:")
    falha = False

    def executar(sql):
        # Uma transação SQLite representa uma instrução REPLACE WHERE do Delta.
        if sql.startswith(("CREATE SCHEMA ", "ALTER TABLE ")):
            return "SUCCEEDED", "", []
        if sql.startswith("CREATE TABLE "):
            sql = sql.split(") COMMENT ", 1)[0] + ")"
        sql = sql.replace("pos_venda.tuning.", "").replace("DATE'", "'")
        troca = re.fullmatch(r"INSERT INTO (\w+) REPLACE WHERE (.+?) VALUES\n(.*)", sql, re.S)
        if troca and falha and troca[1] == "colunas":
            return "FAILED", "interrupção simulada na escrita de colunas", []
        with banco:
            if troca:
                tabela, filtro, valores = troca.groups()
                banco.execute(f"DELETE FROM {tabela} WHERE {filtro}")
                banco.execute(f"INSERT INTO {tabela} VALUES {valores}")
            else:
                banco.execute(sql)
        return "SUCCEEDED", "", []

    def publicar():
        with contextlib.redirect_stdout(io.StringIO()):
            tuning.cmd_publicar(args, rodar=executar)

    def publicar_com_falha():
        nonlocal falha
        falha = True
        try:
            publicar()
        except SystemExit as erro:
            assert "interrupção simulada" in str(erro), erro
        else:
            raise AssertionError("a republicação deveria sinalizar erro")
        finally:
            falha = False

    def ultimas():
        return tuple(banco.execute(f"SELECT max(coleta) FROM {t}").fetchone()[0] for t in tuning.TABELAS_UC)

    def contagens(data):
        return tuple(banco.execute(f"SELECT count(*) FROM {t} WHERE coleta = ?", (data,)).fetchone()[0]
                     for t in tuning.TABELAS_UC)

    try:
        uso = json.loads((pasta / "uso.json").read_text(encoding="utf-8"))
        inicio = uso["gerado_em"]
        publicar()
        publicar_com_falha()
        assert contagens(inicio) == (3, 240, 3)
        publicar()
        assert contagens(inicio) == (3, 240, 3)
        print("Tuning: falha e repetição da coleta original conservaram 3 tabelas, 240 colunas e 3 recomendações.")

        seguinte = (datetime.date.fromisoformat(inicio) + datetime.timedelta(days=1)).isoformat()
        uso["gerado_em"] = seguinte
        (pasta / "uso.json").write_text(json.dumps(uso), encoding="utf-8")
        publicar_com_falha()
        assert contagens(seguinte) == (3, 0, 0) and ultimas() == (seguinte, inicio, inicio)
        print("Últimas datas após interrupção de uma nova coleta (tabelas, colunas, recomendações):", *ultimas())
        publicar()
        publicar()
        assert ultimas() == (seguinte,) * 3 and contagens(seguinte) == (3, 240, 3)
        assert contagens(inicio) == (3, 240, 3)
        print("Duas tentativas completas alinharam as datas e contagens, preservando a coleta anterior.")
    finally:
        banco.close()


if __name__ == "__main__":
    ensaiar_preflight()
    with tempfile.TemporaryDirectory() as tmp:
        ensaiar_historicos(Path(tmp) / "historicos")
        ensaiar_tuning(Path(tmp) / "tuning")

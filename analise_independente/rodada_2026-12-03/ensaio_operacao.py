"""Verifica a publicação dos históricos e as fases de uma execução com respostas simuladas."""
import contextlib
import datetime
import io
import json
import re
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ / "governanca"), str(RAIZ / "noturno")]
import exportar_historicos as historicos
import noturno


def sql_simulado(valor):
    def ler(consulta):
        if "information_schema.column_tags" in consulta:
            return []
        if "information_schema.columns" in consulta:
            nome = re.search(r"table_name = '(\w+)'", consulta).group(1)
            tabela = next(t for t in historicos.TABELAS if t.endswith("." + nome))
            return [{"column_name": c, "data_type": "STRING"} for c in historicos.TABELAS[tabela][0]]
        tabela = next(t for t in historicos.TABELAS if f"FROM {t} " in consulta)
        return [dict.fromkeys(historicos.TABELAS[tabela][0], valor)]
    return ler


def publicar(dia, valor):
    with patch.object(historicos, "sql", sql_simulado(valor)), contextlib.redirect_stdout(io.StringIO()):
        return historicos.cmd_exportar(dia)


def ensaiar_exportacao(pasta):
    dia = datetime.date(2026, 12, 3)
    seguinte = dia + datetime.timedelta(days=1)
    depois = dia + datetime.timedelta(days=2)
    with patch.object(historicos, "PASTA", pasta):
        assert publicar(dia, "antigo") == 0
        substituir = Path.replace
        movidos = []

        def interromper(arquivo, destino):
            if movidos:
                raise OSError("segunda substituição interrompida")
            movidos.append(arquivo.name)
            return substituir(arquivo, destino)

        with patch.object(Path, "replace", interromper):
            try:
                publicar(dia, "novo")
            except OSError:
                pass
            else:
                raise AssertionError("a publicação deveria ter sido interrompida")
        destino = pasta / dia.isoformat()
        csvs = [p.read_text(encoding="utf-8") for p in destino.glob("*.csv")]
        novos = sum("novo" in s for s in csvs)
        antigos = sum("antigo" in s for s in csvs)
        with contextlib.redirect_stdout(io.StringIO()):
            codigo = historicos.cmd_conferir()
        assert (novos, antigos, codigo) == (1, 5, 0)
        print(f"Regravação interrompida do mesmo dia: {novos} CSV novo, {antigos} antigos, conferir={codigo}.")

        codigo = publicar(seguinte, "a " * 8500)
        assert codigo == 1 and historicos.pastas()[-1].name == seguinte.isoformat()
        assert publicar(depois, "pequeno") == 0
        manifesto = json.loads((pasta / depois.isoformat() / "manifesto.json").read_text(encoding="utf-8"))
        assert manifesto["de"] == seguinte.isoformat()
        print(f"Lote de {seguinte} acima do limite: exportar={codigo}. O lote seguinte usou de={manifesto['de']}.")


def ensaiar_preflight(fase):
    def rodar(comando):
        if comando[:2] == ["git", "rev-parse"]:
            return 0, "main", ""
        if comando[:2] == ["git", "rev-list"]:
            return 0, "0", ""
        if comando[:2] in (["git", "status"], ["git", "fetch"]):
            return 0, "", ""
        if comando[:3] == ["databricks", "jobs", "list"]:
            return 0, '[{"job_id": 1}]', ""
        if comando[:3] == ["databricks", "jobs", "list-runs"]:
            estado = {"life_cycle_state": fase} if fase else {}
            return 0, json.dumps([{"run_id": 1, "state": estado}]), ""
        raise AssertionError(comando)

    saida = io.StringIO()
    with patch.multiple(noturno, agora=lambda: datetime.datetime(2026, 12, 3, 0, 45),
                        noites_sem_relatorio=lambda data: [], rodar=rodar, gh_json=lambda args: [],
                        executar=lambda sql: ("SUCCEEDED", "", [{"dbu": "10"}])), contextlib.redirect_stdout(saida):
        codigo = noturno.preflight()
    resultado = json.loads(saida.getvalue())
    bloqueada = fase == "RUNNING"
    assert (resultado["ok"], resultado["pode_sem_warehouse"], codigo) == (not bloqueada, not bloqueada, int(bloqueada))
    print(f"Fase {fase or 'ausente'}: ok={resultado['ok']}, saída={codigo}.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temporario:
        ensaiar_exportacao(Path(temporario))
    for caso in ("RUNNING", "TERMINATING", "WAITING_FOR_RETRY", None):
        ensaiar_preflight(caso)

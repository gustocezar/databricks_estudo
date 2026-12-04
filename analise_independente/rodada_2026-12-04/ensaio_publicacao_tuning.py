"""Reproduz uma republicação interrompida de tuning com os metadados versionados e SQLite em memória."""
import contextlib
import io
import sqlite3
import sys
from pathlib import Path
from types import SimpleNamespace

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "tuning"))
import tuning


def ensaiar():
    args = SimpleNamespace(ensaio=True, saida=RAIZ / "tuning" / "pos_venda")
    conexao = sqlite3.connect(":memory:", isolation_level=None)
    interromper = False

    def executar(sql):
        # Cada chamada confirma sua própria instrução, como as chamadas separadas ao cliente SQL.
        prefixo = "pos_venda.tuning."
        if interromper and sql.startswith(f"INSERT INTO {prefixo}colunas "):
            return "FAILED", "interrupção simulada na inserção das colunas", []
        if sql.startswith(("CREATE SCHEMA ", "ALTER TABLE ")):
            return "SUCCEEDED", "", []
        if sql.startswith("CREATE TABLE "):
            sql = sql.split(") COMMENT ", 1)[0] + ")"
        sql = sql.replace(prefixo, "").replace("DATE'", "'")
        conexao.execute(sql)
        return "SUCCEEDED", "", []

    def publicar():
        with contextlib.redirect_stdout(io.StringIO()):
            tuning.cmd_publicar(args, rodar=executar)

    def contagens():
        return tuple(conexao.execute(f"SELECT COUNT(*) FROM {nome}").fetchone()[0]
                     for nome in ("tabelas", "colunas", "recomendacoes"))

    try:
        publicar()
        inicial = contagens()
        assert inicial == (3, 240, 3), inicial

        interromper = True
        try:
            publicar()
        except SystemExit as erro:
            assert "interrupção simulada" in str(erro), erro
        else:
            raise AssertionError("a publicação deveria ter sinalizado a interrupção")
        parcial = contagens()
        assert parcial == (3, 0, 3), parcial

        interromper = False
        publicar()
        recuperada = contagens()
        assert recuperada == inicial, recuperada
        print("Tabelas, colunas e recomendações nos três momentos da mesma coleta")
        print("Publicação completa", inicial)
        print("Republicação interrompida", parcial)
        print("Nova tentativa completa", recuperada)
    finally:
        conexao.close()


if __name__ == "__main__":
    ensaiar()

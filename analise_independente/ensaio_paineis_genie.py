"""Reproduz o comportamento dos painéis e do avaliador Genie no commit 78f7ad8.

É um registro desta revisão. Os falsos positivos observados entram nas expectativas
do ensaio para permitir sua reprodução. Uma correção futura deve rejeitá-los.
"""

import json
import sqlite3
import sys
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "governanca"))
from genie import _mesmos_numeros


def conferir(nome, obtido, esperado):
    if obtido != esperado:
        raise AssertionError(f"{nome}: esperado {esperado!r}, obtido {obtido!r}")


def consulta_painel(nome):
    caminho = RAIZ / "paineis_financeiros" / "src" / f"{nome}.lvdash.json"
    painel = json.loads(caminho.read_text(encoding="utf-8"))
    dataset = next(d for d in painel["datasets"] if d["name"] == "ds_carteira_dia")
    original = "".join(dataset["queryLines"])
    # A amostra já tem uma linha por dia, no grão que a metric view entrega.
    # Mantemos o cálculo e o JOIN do painel e traduzimos o intervalo para SQLite.
    _, marcador, restante = original.partition("FROM mv_carteira_em_aberto GROUP BY ALL")
    if not marcador:
        raise ValueError(f"{nome}: não foi possível localizar o agregado diário")
    consulta = "WITH d AS (SELECT * FROM fotos " + restante
    return consulta.replace("m.data - INTERVAL 30 DAYS", "date(m.data, '-30 days')")


def verificar_painel(nome):
    consulta = consulta_painel(nome)
    inicio = date(2026, 5, 1)
    referencia = date(2026, 6, 1)
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE fotos (data TEXT PRIMARY KEY, saldo REAL, saldo_60 REAL, pendencias INTEGER, encargos REAL)")
        dias = (referencia - inicio).days + 1
        db.executemany(
            "INSERT INTO fotos VALUES (?, ?, 50, 1, 1)",
            [((inicio + timedelta(days=i)).isoformat(), 100 + i) for i in range(dias)],
        )
        # Em 01/06 a referência exata é 02/05 e o saldo nesse dia é 101.
        for caso, excluir, esperado in [
            ("série completa", None, 101),
            ("lacuna em 16/05", "2026-05-16", 101),
            ("sem a foto de 02/05", "2026-05-02", None),
        ]:
            if excluir:
                db.execute("DELETE FROM fotos WHERE data = ?", (excluir,))
            (saldo,) = db.execute(
                f"SELECT saldo_30d FROM ({consulta}) WHERE data = ?", (referencia.isoformat(),)
            ).fetchone()
            conferir(f"{nome}, {caso}", saldo, esperado)
    print(f"{nome} D−30 em 01/06: série completa 101, com lacuna 101, sem a foto de 02/05 NULL")


def verificar_genie():
    esperado = [{"canal": "A", "saldo": 100}, {"canal": "B", "saldo": 200}]
    conferir("linhas reordenadas", _mesmos_numeros(esperado, esperado[::-1]), True)
    conferir("valor esperado ausente", _mesmos_numeros(esperado, esperado[:1]), False)
    trocados = [{"canal": "A", "saldo": 200}, {"canal": "B", "saldo": 100}]
    excedentes = esperado + [{"canal": "C", "saldo": 999}]
    conferir("saldos trocados entre canais", _mesmos_numeros(esperado, trocados), True)
    conferir("linha excedente", _mesmos_numeros(esperado, excedentes), True)
    print("Genie aceita a reordenação e rejeita o valor ausente. Também aceita os saldos trocados e a linha excedente.")


if __name__ == "__main__":
    for painel in ("analista", "diretoria"):
        verificar_painel(painel)
    verificar_genie()

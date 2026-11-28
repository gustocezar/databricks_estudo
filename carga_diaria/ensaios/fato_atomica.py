"""Ensaio da troca atômica do intervalo na fato histórica (achado 1 da análise independente de 26/11, L102).

Numa tabela de ensaio com três fotos, simula uma falha no meio da regravação de duas delas:
  1. do jeito antigo (DELETE e depois INSERT, duas transações): as duas fotos somem;
  2. do jeito novo (INSERT INTO ... REPLACE WHERE, uma transação): as duas fotos antigas continuam;
  3. a regravação nova sem falha troca só o intervalo;
  4. uma linha fora do intervalo faz o REPLACE WHERE falhar sem gravar nada.
A tabela é apagada no fim. Uso: python3 carga_diaria/ensaios/fato_atomica.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "governanca"))
from sql_util import executar  # noqa: E402

T = "pos_venda.conformidade.zz_ensaio_fato_atomica"
SEMENTE = "SELECT d AS dia, concat('p', i) AS pendencia_id, d * 10 + i AS valor FROM VALUES (1), (2), (3) t(d) CROSS JOIN VALUES (1), (2), (3) u(i)"
# a mesma consulta da regravação, com CTE como na fato; falha na última linha quando FALHAR = true
NOVA = """WITH s AS (SELECT d AS dia, concat('p', i) AS pendencia_id, d * 100 + i AS valor
                    FROM VALUES (2), (3) t(d) CROSS JOIN VALUES (1), (2), (3) u(i))
SELECT dia, pendencia_id, CASE WHEN {falhar} AND dia = 3 AND pendencia_id = 'p3' THEN CAST(raise_error('falha simulada') AS INT)
                               ELSE valor END AS valor FROM s"""
erros = 0


def sql(s, espera_falha=False):
    estado, erro, linhas = executar(s)
    if (estado == "SUCCEEDED") == espera_falha:
        sys.exit(f"inesperado ({estado}): {s[:120]}\n{erro[:300]}")
    return linhas


def fotos():
    return {r["dia"]: (int(r["n"]), int(r["soma"])) for r in sql(f"SELECT dia, count(*) n, sum(valor) soma FROM {T} GROUP BY dia")}


def conferir(rotulo, obtido, esperado):
    global erros
    ok = obtido == esperado
    erros += not ok
    print(f"{'ok   ' if ok else 'FALHA'} {rotulo}: {obtido}" + ("" if ok else f" (esperado {esperado})"))


antes = {"1": (3, 36), "2": (3, 66), "3": (3, 96)}   # soma de 10 × dia + i, i = 1..3
try:
    sql(f"CREATE OR REPLACE TABLE {T} (dia INT, pendencia_id STRING, valor INT) CLUSTER BY (dia) "
        f"COMMENT 'Ensaio temporário da troca atômica da fato (carga_diaria/ensaios/fato_atomica.py); apagada no fim.'")
    sql(f"INSERT INTO {T} {SEMENTE}")
    conferir("três fotos de ensaio", fotos(), antes)

    sql(f"DELETE FROM {T} WHERE dia BETWEEN 2 AND 3")
    sql(f"INSERT INTO {T} {NOVA.format(falhar='true')}", espera_falha=True)
    conferir("antigo (DELETE + INSERT) com falha: fotos 2 e 3 somem", fotos(), {"1": antes["1"]})

    sql(f"INSERT OVERWRITE {T} {SEMENTE}")
    sql(f"INSERT INTO {T} REPLACE WHERE dia BETWEEN 2 AND 3 {NOVA.format(falhar='true')}", espera_falha=True)
    conferir("novo (REPLACE WHERE) com falha: as fotos antigas continuam", fotos(), antes)

    sql(f"INSERT INTO {T} REPLACE WHERE dia BETWEEN 2 AND 3 {NOVA.format(falhar='false')}")
    conferir("novo sem falha: troca só as fotos 2 e 3", fotos(), {"1": antes["1"], "2": (3, 606), "3": (3, 906)})

    sql(f"INSERT INTO {T} REPLACE WHERE dia BETWEEN 2 AND 3 SELECT 4 AS dia, 'p1' AS pendencia_id, 1 AS valor", espera_falha=True)
    conferir("linha fora do intervalo: nada gravado", fotos(), {"1": antes["1"], "2": (3, 606), "3": (3, 906)})
finally:
    executar(f"DROP TABLE IF EXISTS {T}")
print("ensaio ok" if not erros else f"{erros} conferência(s) falharam")
sys.exit(1 if erros else 0)

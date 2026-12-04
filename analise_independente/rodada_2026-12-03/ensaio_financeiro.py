"""Reproduz o efeito de uma baixa retroativa e a comparação de saldos entre fotos diárias."""

import json
import sqlite3
import sys
from contextlib import closing
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ / "carga_diaria"), str(RAIZ / "governanca")]
from linhagem_base import sql_paridade
from coerencia_versoes import garantir_coerencia, sql_reconciliar_sqlite


def ensaiar_baixa():
    with closing(sqlite3.connect(":memory:")) as banco:
        banco.row_factory = sqlite3.Row
        banco.create_function("to_date", 2, lambda d, _: datetime.strptime(str(d), "%Y%m%d").date().isoformat())
        banco.executescript("""
            CREATE TABLE dias (dia INTEGER);
            INSERT INTO dias VALUES (20261201), (20261202), (20261203), (20261204);
            CREATE TABLE eventos (dia INTEGER, status TEXT);
            INSERT INTO eventos VALUES (20261201, 'PENDENTE');
            CREATE TABLE dim_cliente_versao (cliente_versao_sk INTEGER, cliente_sk INTEGER, vigente_de TEXT, vigente_ate TEXT);
            CREATE TABLE dim_apolice_versao (apolice_versao_sk INTEGER, numero_apolice TEXT, vigente_de TEXT, vigente_ate TEXT);
            INSERT INTO dim_cliente_versao VALUES (11, 1, '2026-12-01', NULL);
            INSERT INTO dim_apolice_versao VALUES (22, 'A1', '2026-12-01', NULL);
            CREATE TABLE fato (data_referencia_sk INTEGER, pendencia_id TEXT, cliente_sk INTEGER,
                               numero_apolice TEXT, cliente_versao_sk INTEGER, apolice_versao_sk INTEGER);
            CREATE VIEW fotos_esperadas AS
                WITH vigencias AS (SELECT dia AS inicio, lead(dia) OVER (ORDER BY dia) AS fim, status FROM eventos)
                SELECT dias.dia FROM dias JOIN vigencias ON dias.dia >= inicio AND (fim IS NULL OR dias.dia < fim)
                WHERE status <> 'PAGA';
        """)

        def repor(inicio, fim):
            # Equivalente local à substituição do intervalo pelo notebook 30, para uma pendência.
            with banco:
                banco.execute("DELETE FROM fato WHERE data_referencia_sk BETWEEN ? AND ?", (inicio, fim))
                banco.execute("""
                    INSERT INTO fato SELECT dia, 'P1', 1, 'A1', 11, 22 FROM fotos_esperadas
                    WHERE dia BETWEEN ? AND ?
                """, (inicio, fim))

        def dias(consulta):
            return [linha[0] for linha in banco.execute(consulta)]

        fotos = "SELECT data_referencia_sk FROM fato ORDER BY data_referencia_sk"
        repor(20261201, 20261204)
        banco.execute("INSERT INTO eventos VALUES (20261202, 'PAGA')")
        repor(20261202, 20261202)
        relatorio = garantir_coerencia(
            "fato", "main", lambda sql: dict(banco.execute(sql).fetchone()),
            lambda sql: banco.execute(sql).rowcount, sql_merge=sql_reconciliar_sqlite,
        )
        esperadas = dias("SELECT dia FROM fotos_esperadas ORDER BY dia")
        apos_repor_um_dia = dias(fotos)
        repor(20261202, 20261204)
        apos_repor_ate_dia_4 = dias(fotos)
        assert esperadas == apos_repor_ate_dia_4 == [20261201]
        assert apos_repor_um_dia == [20261201, 20261203, 20261204]
        assert relatorio["linhas_incoerentes_depois"] == relatorio["corrigidas"] == 0
        return {
            "dias_esperados": esperadas, "dias_apos_repor_so_o_dia_2": apos_repor_um_dia,
            "linhas_incoerentes_no_portao": relatorio["linhas_incoerentes_depois"],
            "dias_apos_repor_do_dia_2_ao_4": apos_repor_ate_dia_4,
        }


def comparar_saldos():
    """Cada modelo contém uma foto por dia. O saldo do dia 2 identifica a diferença."""
    campos = ["data_referencia_sk", "valor_total_pendente"]
    chave = ["data_referencia_sk"]
    consultas = sql_paridade("existente", "novo", campos, chave, chave)
    with closing(sqlite3.connect(":memory:")) as banco:
        banco.row_factory = sqlite3.Row
        for tabela, saldos in [("existente", [100, 50]), ("novo", [50, 100])]:
            banco.execute(f"CREATE TABLE {tabela} (data_referencia_sk INTEGER PRIMARY KEY, valor_total_pendente INTEGER)")
            banco.executemany(f"INSERT INTO {tabela} VALUES (?, ?)", enumerate(saldos, 1))
        agregados = [dict(banco.execute(sql).fetchone()) for sql in consultas]
        ultimos = [banco.execute(f"SELECT valor_total_pendente FROM {t} WHERE data_referencia_sk=2").fetchone()[0]
                   for t in ("existente", "novo")]
    assert agregados[0] == agregados[1] == {"linhas": 2, "chaves": 2, "soma_valor_total_pendente": 150}
    assert ultimos == [50, 100]
    return {"agregados_de_cada_modelo": agregados, "saldos_no_dia_2": ultimos}


if __name__ == "__main__":
    print(json.dumps({"baixa": ensaiar_baixa(), "paridade": comparar_saldos()}, ensure_ascii=False, indent=2))

"""Exercita o SQL de reconciliação e paridade e os critérios de maturidade com evidência local."""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import duckdb
import yaml

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ / "governanca"), str(RAIZ / "regras/catalogo")]
import gerar_catalogo
import kpis
import maturidade
import qualidade_central


def consulta(ddl):
    """Retira o cabeçalho Databricks com os comentários por coluna e mantém a consulta inteira."""
    return ddl.split("\nAS ", 1)[1]


class ConferenciasSQL(unittest.TestCase):
    def setUp(self):
        self.db = duckdb.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("ATTACH ':memory:' AS pos_venda")

    def test_versao_do_kpi(self):
        """Uma definição nova aguarda a primeira medição da própria versão."""
        self.db.execute("CREATE SCHEMA pos_venda.ontologia")
        self.db.execute("USE pos_venda.ontologia")
        self.db.execute("CREATE TABLE kpi_consultas AS SELECT 'consumo' kpi, 1 versao, 'painel' consumidor")
        self.db.execute("CREATE TABLE kpi_fichas AS SELECT 'consumo' kpi, 'Consumo' nome, 1 versao")
        self.db.execute("""CREATE TABLE kpi_paridade AS SELECT 'consumo' kpi, 1 versao, 'painel' consumidor,
                        DATE '2026-12-06' verificado_em, 10 valor, 10 valor_referencia, 0 diferenca,
                        true igual, NULL::VARCHAR erro""")
        sql = consulta(next(d for d in kpis.ddl() if d.startswith(f"CREATE OR REPLACE VIEW {kpis.S}.v_kpi_paridade (")))

        def situacao():
            linha, = self.db.execute(sql).fetchall()
            return linha[-1]

        self.assertEqual(situacao(), "igual")
        self.db.execute("UPDATE kpi_consultas SET versao = 2")
        self.db.execute("UPDATE kpi_fichas SET versao = 2")
        self.assertEqual(situacao(), "sem_conferencia", "Há medição apenas da versão 1")

    def test_dia_so_no_destino(self):
        """O destino conserva uma linha de um dia cuja origem está vazia."""
        fonte = qualidade_central.RECONCILIACOES[0]
        for esquema in ("bronze", "silver"):
            self.db.execute(f"CREATE SCHEMA pos_venda.{esquema}")
        for papel in ("origem", "aceitos", "barrados"):
            self.db.execute(f"CREATE TABLE {fonte[papel]} ({fonte['dia']} DATE, {fonte['valor']} DECIMAL(10,2))")
        for papel in ("origem", "aceitos"):
            self.db.execute(f"INSERT INTO {fonte[papel]} VALUES ('2026-12-06', 100)")
        corpo = consulta(qualidade_central.sql_reconciliacao())
        conferir = f"SELECT CAST(dia AS VARCHAR), diferenca_linhas, diferenca_valor, fecha FROM ({corpo}) ORDER BY dia"
        self.assertEqual(self.db.execute(conferir).fetchall(), [("2026-12-06", 0, 0, True)])
        self.db.execute(f"INSERT INTO {fonte['aceitos']} VALUES ('2026-12-07', 10)")
        self.assertEqual(self.db.execute(conferir).fetchall(),
                         [("2026-12-06", 0, 0, True), ("2026-12-07", -1, -10, False)])


class Maturidade(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.pasta = Path(temp.name)
        self.enterContext(patch.object(maturidade, "RAIZ", self.pasta))

    def test_catalogo_com_p0(self):
        """Uma regra crítica declarada e aprovada aparece no critério de maturidade."""
        rel = Path("regras/catalogo/catalogo_regras.yml")
        destino = self.pasta / rel
        destino.parent.mkdir(parents=True)
        cat = gerar_catalogo.carregar(RAIZ / rel)
        regra = next(r for r in cat["regras"] if r["tipo"] == "erro" and gerar_catalogo.aprovadas(r))
        regra["severidade"] = "P0"
        self.assertEqual(gerar_catalogo.validar_catalogo(cat), [])
        self.assertEqual(gerar_catalogo.severidade(regra), ("P0", "declarada"))
        destino.write_text(yaml.safe_dump(cat, allow_unicode=True), encoding="utf-8")
        atende, evidencia, _ = maturidade.c_regra_p0()
        self.assertTrue(atende, evidencia)

    def test_evidencia_de_paridade_incompleta(self):
        """Uma comparação aprovada não comprova a paridade de todos os consumidores."""
        rel = Path("governanca/kpis")
        shutil.copytree(RAIZ / rel, self.pasta / rel)
        paridade = self.pasta / rel / "PARIDADE.md"
        linhas = paridade.read_text(encoding="utf-8").splitlines()
        self.assertTrue(maturidade.c_paridade()[0])
        pares = [i for i, linha in enumerate(linhas) if "| sim |" in linha]
        self.assertGreater(len(pares), 1)
        paridade.write_text("\n".join(linhas[:pares[0] + 1]) + "\n", encoding="utf-8")
        atende, evidencia, _ = maturidade.c_paridade()
        self.assertFalse(atende, evidencia)


if __name__ == "__main__":
    unittest.main(verbosity=2)

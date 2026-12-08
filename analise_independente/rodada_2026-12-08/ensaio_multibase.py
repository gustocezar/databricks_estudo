"""Testa a preservação de tarefas próprias e o isolamento das coletas de tuning por base."""

import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ / "analise_independente/teste_reaplicacao"), str(RAIZ / "tuning")]
from testar_planos import LOCACAO, executar, novo_projeto, planejar, texto
from modulos import tarefas_do_modelo
from tuning import DATASETS


class Reaplicacao(unittest.TestCase):
    def test_tarefa_propria_do_dominio(self):
        """Ampliar o plano preserva a tarefa local que o modelo comum não conhece."""
        with tempfile.TemporaryDirectory() as temp:
            pasta = novo_projeto(Path(temp), LOCACAO)
            executar(pasta, "avaliar")
            planejar(pasta, "--modulos", "qualidade")
            arquivo = pasta / "TAREFAS.md"
            tarefa = "- [ ] **T9.9 Conferir devolução por contrato**\n  - Gabarito próprio da locação.\n"
            arquivo.write_text(texto(pasta, arquivo.name) + "\n## Aceite da locação\n\n" + tarefa, encoding="utf-8")
            self.assertIn("T9.9", {t[0] for t in tarefas_do_modelo(texto(pasta, arquivo.name))})
            planejar(pasta, "--todos")
            self.assertTrue(tarefa in texto(pasta, arquivo.name), "T9.9 e seu gabarito sumiram após ampliar o plano")

    def test_coleta_parcial_de_outra_base_no_mesmo_dia(self):
        """A marca de publicação de uma base não libera registros incompletos de outra base."""
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                CREATE TABLE publicacoes(coleta, base, tabelas, colunas, recomendacoes);
                CREATE TABLE tabelas(coleta, base, colunas_fora, fora_usadas);
                CREATE TABLE colunas(coleta, base);
                CREATE TABLE recomendacoes(coleta, base, prioridade);
                INSERT INTO publicacoes VALUES ('2026-12-08', 'locacao', 1, 1, 1);
                INSERT INTO tabelas VALUES ('2026-12-08', 'locacao', 20, 3);
                INSERT INTO colunas VALUES ('2026-12-08', 'locacao');
                INSERT INTO recomendacoes VALUES ('2026-12-08', 'locacao', 'alta');
            """)
            resumo = next(sql for nome, _, sql in DATASETS if nome == "ds_resumo")
            controle = db.execute(resumo).fetchone()
            self.assertEqual(controle, (1, 20, 3, 1))
            db.execute("INSERT INTO tabelas VALUES ('2026-12-08', 'energia', 90, 9)")
            self.assertEqual(db.execute(resumo).fetchone(), controle, "Energia ainda não tem marca em publicacoes")


if __name__ == "__main__":
    unittest.main(verbosity=2)

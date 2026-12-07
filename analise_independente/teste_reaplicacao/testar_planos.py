"""Testa a CLI do P50 em projetos temporários. Uso: python3 -B analise_independente/teste_reaplicacao/testar_planos.py

Requer PyYAML, usado pela própria CLI. O processo termina com código 1 se algum requisito falhar.
"""

import json
import re
import sqlite3
import subprocess
import sys
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml
from testar_qualidade import ENERGIA, LOCACAO


RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "governanca"))
from descobrir_base import descobrir_tabela, para_sqlite

SPEC = RAIZ / "specs" / "aplicar-base-bruta"
CLI = RAIZ / "governanca" / "modulos.py"
CATALOGO = {m["id"]: m for m in yaml.safe_load((SPEC / "modulos.yml").read_text(encoding="utf-8"))["modulos"]}
PARCIAL = ["nucleo", "regras", "qualidade", "antes_depois"]
ARQUIVOS_PLANO = ("PLANO.md", "plano.json", "TAREFAS.md")
MARCA = re.compile(r"^- \[([ xX])\] \*\*(T\d+[A-Z]?\.\d+[a-z]?)\b", re.M)


def texto(pasta, nome):
    return (pasta / nome).read_text(encoding="utf-8")


def estado(pasta):
    return {p.name: p.read_bytes() for p in pasta.iterdir() if p.is_file()}


def descobrir_amostra(dominio):
    """O primeiro campo da amostra é o ID da linha. Patrimônio e medidor identificam ativos."""
    tabela = f"ensaio.{dominio['nome']}.origem_a"
    with closing(sqlite3.connect(":memory:")) as banco:
        banco.row_factory = sqlite3.Row
        banco.execute(f"CREATE TABLE leituras (linha_id STRING, {dominio['dia']} DATE, "
                      f"{dominio['quantidade']} DOUBLE, {dominio['id']} STRING)")
        banco.executemany("INSERT INTO leituras VALUES (?,?,?,?)", [r[:4] for r in dominio["linhas"]])

        def consultar(sql):
            if "information_schema.columns" in sql:
                return [{"column_name": r["name"], "data_type": r["type"], "comment": None}
                        for r in banco.execute("PRAGMA table_info(leituras)")]
            if "information_schema" in sql or "system." in sql:
                return []  # As amostras locais não simulam tags, grants, chaves declaradas ou linhagem.
            # A foto de teste é de 31/12, posterior às duas amostras. O resultado independe da data de execução.
            consulta = para_sqlite(sql.replace("current_date()", "date('2026-12-31')"), {tabela: "leituras"})
            return [dict(r) for r in banco.execute(consulta)]

        return descobrir_tabela(tabela, False, consultar)


def novo_projeto(raiz, dominio):
    nome = dominio["nome"]
    pasta = raiz / nome
    pasta.mkdir()
    perfil = descobrir_amostra(dominio)
    for arquivo, dados in [("descoberta", {"tabelas": [perfil], "relacoes": []}),
                           ("linhagem", {"nos": {}, "entidades": {}}), ("cenario", {"nivel": "N0"})]:
        (pasta / f"{arquivo}.json").write_text(json.dumps(dados), encoding="utf-8")
    (pasta / "ORIGENS.md").write_text(f"# Origens de {nome}\n\nBase sintética origem_a.\n", encoding="utf-8")
    (pasta / "TAREFAS.md").write_bytes((SPEC / "modelos" / "TAREFAS.md").read_bytes())
    return pasta


def executar(pasta, acao, *opcoes, sucesso=True):
    resultado = subprocess.run([sys.executable, "-B", str(CLI), acao, "--pasta", str(pasta), *opcoes],
                               capture_output=True, text=True, cwd=RAIZ, timeout=30)
    if sucesso and resultado.returncode != 0:
        raise AssertionError(f"{acao}: código {resultado.returncode}\n{resultado.stderr or resultado.stdout}")
    return resultado


def planejar(pasta, *opcoes, sucesso=True):
    return executar(pasta, "planejar", *opcoes, "--gravar-tarefas", sucesso=sucesso)


def concluir(pasta, tarefa):
    arquivo = pasta / "TAREFAS.md"
    original = arquivo.read_text(encoding="utf-8")
    alterado, quantas = re.subn(rf"^- \[ \] (\*\*{re.escape(tarefa)}\b.*)$",
                                r"- [x] \1\n  - Resultado do ensaio: decisão registrada.", original, flags=re.M)
    if quantas != 1:
        raise AssertionError(f"Esperava uma tarefa {tarefa} para concluir, encontrei {quantas}.")
    arquivo.write_text(alterado, encoding="utf-8")


class PlanosEmProjetosNovos(unittest.TestCase):
    def setUp(self):
        temporario = TemporaryDirectory()
        self.addCleanup(temporario.cleanup)
        raiz = Path(temporario.name)
        self.locacao = novo_projeto(raiz, LOCACAO)
        self.energia = novo_projeto(raiz, ENERGIA)
        for pasta in (self.locacao, self.energia):
            executar(pasta, "avaliar")

    def conferir_tarefas(self, pasta, modulos):
        esperadas = {t for m in modulos for t in CATALOGO[m]["tarefas"]}
        encontradas = [t for _, t in MARCA.findall(texto(pasta, "TAREFAS.md"))]
        faltam = sorted(esperadas - set(encontradas))
        self.assertCountEqual(encontradas, esperadas,
                              f"{len(encontradas)} de {len(esperadas)} tarefas no roteiro. Faltam: {', '.join(faltam)}")

    def test_projetos_independentes(self):
        """Locação recebe só qualidade e dependências. Energia recebe o catálogo completo."""
        antes = estado(self.energia)
        planejar(self.locacao, "--modulos", "qualidade")
        self.assertEqual(estado(self.energia), antes)
        self.assertEqual(json.loads(texto(self.locacao, "plano.json"))["ordem"], PARCIAL)
        self.conferir_tarefas(self.locacao, PARCIAL)
        antes = estado(self.locacao)
        planejar(self.energia, "--todos")
        self.assertEqual(estado(self.locacao), antes)
        ordem = json.loads(texto(self.energia, "plano.json"))["ordem"]
        self.assertCountEqual(ordem, CATALOGO)
        self.assertEqual((ordem[0], ordem[-1]), ("nucleo", "antes_depois"))
        for modulo in ordem:
            for dependencia in CATALOGO[modulo].get("requer", []):
                self.assertLess(ordem.index(dependencia), ordem.index(modulo))
        self.conferir_tarefas(self.energia, CATALOGO)

    def test_avaliacao_independente(self):
        """A descoberta mede os nulos de ativo e o grão. Ambos os perfis recebem regras e qualidade opcionais."""
        for pasta, dominio, nulos_pct in [(self.locacao, LOCACAO, 33.33), (self.energia, ENERGIA, 16.67)]:
            perfil = json.loads(texto(pasta, "descoberta.json"))["tabelas"][0]
            colunas = {c["coluna"]: c for c in perfil["colunas"]}
            self.assertEqual(perfil["linhas"], 6)
            self.assertEqual(set(colunas), {"linha_id", dominio["dia"], dominio["quantidade"], dominio["id"]})
            self.assertEqual(colunas[dominio["id"]]["nulos_pct"], nulos_pct)
            self.assertEqual(perfil["chave"], ["linha_id"])
            self.assertEqual(perfil["nulos_chave"], {})
            modulos = json.loads(texto(pasta, "modulos.json"))["modulos"]
            for nome in ("regras", "qualidade"):
                self.assertEqual(modulos[nome]["estado"], "opcional")

    def test_ampliacao(self):
        """Ampliar qualidade para todos repõe as tarefas novas e preserva o resultado já registrado."""
        planejar(self.locacao, "--modulos", "qualidade")
        concluir(self.locacao, "T0.0")
        executar(self.locacao, "avaliar")
        planejar(self.locacao, "--todos")
        atual = texto(self.locacao, "TAREFAS.md")
        self.assertIn(("x", "T0.0"), MARCA.findall(atual))
        self.assertIn("Resultado do ensaio: decisão registrada.", atual)
        self.conferir_tarefas(self.locacao, CATALOGO)

    def test_reducao_permitida(self):
        """Reduzir um plano preserva a tarefa concluída que pertence ao novo escopo."""
        planejar(self.energia, "--todos")
        concluir(self.energia, "T0.0")
        executar(self.energia, "avaliar")
        planejar(self.energia, "--modulos", "qualidade")
        self.conferir_tarefas(self.energia, PARCIAL)
        atual = texto(self.energia, "TAREFAS.md")
        self.assertIn(("x", "T0.0"), MARCA.findall(atual))
        self.assertIn("Resultado do ensaio: decisão registrada.", atual)

    def test_reducao_recusada_e_atomica(self):
        """A recusa de remover T5.1 concluída deve preservar os três arquivos do plano."""
        planejar(self.energia, "--todos")
        concluir(self.energia, "T5.1")
        executar(self.energia, "avaliar")
        antes = estado(self.energia)
        resultado = planejar(self.energia, "--modulos", "qualidade", sucesso=False)
        self.assertNotEqual(resultado.returncode, 0)
        self.assertIn("T5.1", resultado.stderr)
        depois = estado(self.energia)
        self.assertEqual([n for n in ARQUIVOS_PLANO if antes[n] != depois[n]], [])

    def test_idempotencia(self):
        """Repetir o plano sem mudança de escopo ou entrada deve preservar os três arquivos."""
        planejar(self.locacao, "--modulos", "qualidade")
        antes = estado(self.locacao)
        planejar(self.locacao, "--modulos", "qualidade")
        depois = estado(self.locacao)
        self.assertEqual([n for n in ARQUIVOS_PLANO if antes[n] != depois[n]], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)

"""Verifica expansão e redução do plano modular e a dependência de uma carga existente."""

import json
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "governanca"))
import modulos


def ids(texto):
    return {item[0] for item in modulos.tarefas_do_modelo(texto)}


def copiar_plano(destino):
    destino.mkdir()
    for nome in ("modulos.json", "plano.json", "PLANO.md", "TAREFAS.md"):
        shutil.copyfile(RAIZ / "specs" / "piloto_sinistros" / nome, destino / nome)
    return destino


def ensaiar():
    catalogo = modulos.carregar()
    # A mesma linhagem, com as tabelas existentes e sem job nem pipeline que as atualize.
    ev = modulos.evidencias(RAIZ / "specs" / "ensaio_pos_venda_linhagem")
    antes = modulos.existente(ev)
    assert antes["jobs"] > 0 and antes["fatos"] > 0
    ev["linhagem.json"]["entidades"].update(jobs={}, pipelines={})
    sem_jobs = modulos.avaliar(catalogo, ev)
    plano = modulos.planejar(catalogo, sem_jobs, ["sustentacao"])
    assert modulos.existente(ev)["jobs"] == 0
    assert "nenhum job" in sem_jobs["sustentacao"]["evidencia"][0]
    assert "medalhao" not in plano["ordem"] and "carga (para sustentacao)" in plano["satisfeito"]
    print("Sem job ou pipeline:", sem_jobs["sustentacao"]["evidencia"], plano["satisfeito"])

    with TemporaryDirectory() as temp:
        raiz = Path(temp)
        pasta = copiar_plano(raiz / "ampliado")
        esperadas = {tarefa for modulo in catalogo for tarefa in modulo["tarefas"]}
        controle = ids(modulos.tarefas_do_plano({"ordem": [m["id"] for m in catalogo]}, catalogo))
        assert controle == esperadas
        modulos.cmd_planejar(["--pasta", str(pasta), "--todos", "--gravar-tarefas"])
        ordem = json.loads((pasta / "plano.json").read_text())["ordem"]
        gravadas = ids((pasta / "TAREFAS.md").read_text())
        print(f"Ampliação: {len(ordem)} módulos, {len(gravadas)}/{len(esperadas)} tarefas, ausentes {sorted(esperadas-gravadas)}")
        assert len(ordem) == len(catalogo) and "T5.1" in esperadas - gravadas

        pasta = copiar_plano(raiz / "reduzido")
        nomes = ("PLANO.md", "plano.json", "TAREFAS.md")
        antes = {nome: (pasta / nome).read_bytes() for nome in nomes}
        try:
            modulos.cmd_planejar(["--pasta", str(pasta), "--modulos", "regras", "--gravar-tarefas"])
        except SystemExit as erro:
            assert "tarefa [x] fora do plano" in str(erro)
        else:
            raise AssertionError("a redução deveria proteger as tarefas concluídas")
        alterados = [nome for nome in nomes if (pasta / nome).read_bytes() != antes[nome]]
        print(f"Redução recusada: arquivos alterados {alterados}")
        assert alterados == ["PLANO.md", "plano.json"]


if __name__ == "__main__":
    ensaiar()

#!/usr/bin/env python3
"""Teste em cadeia do harness: uma base fictícia atravessa os módulos de verdade, e a saída de um é a entrada do outro.

Cada módulo já tem o seu `testar`, com os próprios dados. Este prova o encaixe entre eles, sem rede, sem cota e sem modelo:

    linhagem e cenário → assessment dos módulos → plano e TAREFAS.md → fábrica, tarefa por tarefa → antes × depois → fechamento

    python3 governanca/integracao.py testar

O que é fictício: a base, as leituras do Databricks (linhagem e capacidades) e as respostas do dono. A descoberta é o arquivo
gravado do piloto de sinistros, também de dados fictícios. O que ele não prova: o Databricks de verdade, nem que o modelo obedece.
"""
from __future__ import annotations

import contextlib
import io
import json
import pathlib
import re
import shutil
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ / "governanca"), str(RAIZ / "noturno")]
import antes_depois  # noqa: E402
import apelidos  # noqa: E402
import brief  # noqa: E402
import cenario  # noqa: E402
import fabrica  # noqa: E402
import linhagem_base  # noqa: E402
import modulos  # noqa: E402

MODELOS = RAIZ / "specs" / "aplicar-base-bruta" / "modelos"
REAL = "cat_x.bruta_x.sinistros_x"          # nome inventado, que não pode aparecer em nenhum relatório


def calado(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()):
        return f(*a, **k)


def nucleo(pasta, tmp):
    """As evidências do núcleo, cada uma gravada pelo módulo que a grava de verdade."""
    for m in MODELOS.glob("*.md"):
        shutil.copy2(m, pasta / m.name)
    shutil.copy2(RAIZ / "specs/piloto_sinistros/descoberta.json", pasta / "descoberta.json")
    mapa, carregar = apelidos.MAPA, apelidos.carregar_mapa
    try:
        apelidos.MAPA = tmp / ".local" / "origens.yml"
        apelidos.MAPA.parent.mkdir()
        apelidos.MAPA.write_text(f"origem_x:\n  tabela: {REAL}\n", encoding="utf-8")
        apelidos.carregar_mapa = lambda caminho=None: carregar(apelidos.MAPA)
        calado(linhagem_base.cmd_verificar, [REAL], str(pasta), 4, False, lambda t: {"downstreams": []}, lambda n: {}, [], "2026-01-01")
    finally:
        apelidos.MAPA, apelidos.carregar_mapa = mapa, carregar
    calado(cenario.relatar, {c: "sim" for c in ("warehouse", "criar_tabela", "jobs", "information_schema") if c in cenario.CAPACIDADES}, {}, {"apps": [], "identidade": "pessoa", "destino": "cat_y.novo", "warehouse": "w"}, str(pasta))


def marcar(pasta, tarefa, resultado):
    """Marca [x] e escreve o Resultado, como o agente faz no TAREFAS.md."""
    arq = pasta / "TAREFAS.md"
    linhas, dentro = arq.read_text(encoding="utf-8").splitlines(), False
    for i, l in enumerate(linhas):
        m = fabrica.TAREFA.match(l)
        if m:
            dentro = m["id"] == tarefa
            linhas[i] = l.replace("- [ ]", "- [x]", 1) if dentro else l
        elif dentro and fabrica.RESULTADO.search(l):
            linhas[i] = l[:fabrica.RESULTADO.search(l).end()] + (f" {resultado}" if resultado else "")
    arq.write_text("\n".join(linhas) + "\n", encoding="utf-8")


def decidir(pasta, ids):
    arq = pasta / "DECISOES.md"
    arq.write_text(arq.read_text(encoding="utf-8") + "".join(f"| {d} | 01/01 | G | trilha A |\n" for d in ids), encoding="utf-8")


def testar() -> int:
    casos = []
    ok = lambda n, c: casos.append(bool(c)) or print(("ok    " if c else "FALHA ") + n)          # noqa: E731
    with tempfile.TemporaryDirectory() as t:
        tmp = pathlib.Path(t)
        pasta = tmp / "origem_x"
        pasta.mkdir()
        r = fabrica.status(pasta)
        ok("base nova: a fábrica pede o G0 ao dono antes de tudo", (r["estado"], r["gate"]) == ("INICIAR", "G0"))
        nucleo(pasta, tmp)
        # as decisões do modelo são perguntas em branco: aqui o dono ainda não respondeu nenhuma
        dec = pasta / "DECISOES.md"
        dec.write_text("".join(l for l in dec.read_text(encoding="utf-8").splitlines(True) if not l.startswith("| D-")), encoding="utf-8")
        ok("linhagem e cenário gravam o que o assessment lê, sem o nome real da base",
           all((pasta / a).is_file() for a in ("linhagem.json", "cenario.json")) and not [p.name for p in pasta.iterdir() if REAL in p.read_text(encoding="utf-8")])

        calado(modulos.cmd_avaliar, ["--pasta", str(pasta)])
        est = {k: v["estado"] for k, v in json.loads((pasta / "modulos.json").read_text(encoding="utf-8"))["modulos"].items()}
        ok("o assessment lê as 4 evidências do núcleo: nenhum módulo fica sem avaliar", "nao_avaliado" not in est.values() and est["nucleo"] != "aplicar")
        ok("base sem modelo e com defeito: recomenda medalhão, regras e qualidade", [est[m] for m in ("medalhao", "regras", "qualidade")] == ["aplicar"] * 3)

        calado(modulos.cmd_planejar, ["--pasta", str(pasta), "--modulos", "qualidade,sustentacao", "--gravar-tarefas"])
        texto = (pasta / "TAREFAS.md").read_text(encoding="utf-8")
        plano = json.loads((pasta / "plano.json").read_text(encoding="utf-8"))
        lidas = [x["id"] for x in fabrica.ler_tarefas(texto)]
        ok("o plano e a fábrica leem as mesmas tarefas, na mesma ordem", lidas == [x[0] for x in modulos.tarefas_do_modelo(texto)] and len(lidas) > 10)
        ok("o plano inclui o que os módulos escolhidos precisam, e deixa de fora o resto", {"regras", "medalhao"} <= set(plano["ordem"]) and "paineis" in plano["fora"])

        # a fábrica conduz até o fim: uma tarefa por vez, na ordem, sem pular gate nem aceitar [x] sem prova
        passos, gates, sem_prova, sem_decisao, travas = [], 0, 0, 0, 0
        com_decisao = {x["id"]: set(fabrica.DECISAO.findall(x["verificacao"])) for x in fabrica.ler_tarefas(texto) if fabrica.DECISAO.search(x["verificacao"])}
        for _ in range(len(lidas) + 1):
            r = fabrica.status(pasta)
            if r["estado"] not in ("SEGUIR", "ESPERA_DONO"):
                break
            t = r["tarefa"]
            passos.append(t)
            gates += r["quem"] == "dono"
            marcar(pasta, t, "")
            sem_prova += fabrica.status(pasta)["estado"] == "BLOQUEADO"
            marcar(pasta, t, "conferido no ensaio")
            if r["quem"] == "dono" and t in com_decisao:
                travas += 1
                novas = com_decisao[t] - set(re.findall(r"D-\d{3}", dec.read_text(encoding="utf-8")))
                sem_decisao += not novas or fabrica.status(pasta)["estado"] == "BLOQUEADO"
            decidir(pasta, com_decisao.get(t, ()))
        ok("a fábrica chega ao PRONTO, sem repetir tarefa", r["estado"] == "PRONTO" and len(passos) == len(set(passos)))
        ok("a ordem é a do plano", passos == [x for x in lidas if x in set(passos)])
        ok("todo [x] sem prova bloqueia, em cada tarefa", sem_prova == len(passos) > 10)
        ok("gate marcado sem a decisão do dono registrada bloqueia", gates >= 4 and 0 < travas == sem_decisao)
        ok("a trilha de qualidade que o dono não escolheu fica de fora", r["trilha_dqx"] == "A" and not [p for p in passos if p.startswith("T4B")])

        calado(modulos.cmd_avaliar, ["--pasta", str(pasta)])
        est = {k: v["estado"] for k, v in json.loads((pasta / "modulos.json").read_text(encoding="utf-8"))["modulos"].items()}
        ok("PRONTO na fábrica e 'feito' no assessment dizem a mesma coisa", all(est[m] == "feito" for m in plano["ordem"]))

        linhas = antes_depois.linhas(pasta, pasta)
        nao, fora = antes_depois.sem_medida(linhas)
        ok("o antes × depois lê a descoberta da mesma pasta, e o plano diz o que está fora", any("bases brutas" in x["antes"] for x in linhas) and fora)
        falta = antes_depois.sem_cobertura(nao, antes_depois.excecoes_e9(pasta))
        ok("tudo marcado não basta: sem medição, o fechamento reprova", falta)

        bloco = ("<!-- briefspec:outcome:v1 -->\n## Outcome Brief\n\nStatus: {s}\nOutcome: base fictícia conduzida até o fim\nHuman action: {h}\n\nProof:\n"
                 "- [direct/pass] `fabrica.py status` → PRONTO\n\nGaps:\n- " + (falta or ["nada"])[0] + "\n\nNext:\n- medir\n\nOpen:\n- None\n<!-- /briefspec -->")
        ok("com a medição faltando, o relatório não pode dizer DONE; REVIEW, com o pedido ao dono, passa",
           brief.validar(bloco.format(s="DONE", h="None")) and not brief.validar(bloco.format(s="REVIEW", h="aceitar o que ficou sem medida")))
    print(f"{sum(casos)}/{len(casos)}")
    return 0 if all(casos) else 1


if __name__ == "__main__":
    if sys.argv[1:] != ["testar"]:
        sys.exit(__doc__)
    sys.exit(testar())

"""Filtros combinados e período escolhido no HTML, contra a consulta do React com os mesmos filtros. Tudo fictício, sem rede.

Uso: python3 powerbi_migracao/testes_tela.py   (também roda dentro de `migrar.py testar`)
"""
from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import patch

AQUI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent / "governanca")]
import dax as X  # noqa: E402
import padroes_pii  # noqa: E402
import desenho as Q  # noqa: E402
import migrar as M  # noqa: E402
import recortes as R  # noqa: E402
import tela as TL  # noqa: E402


def iguais(a, b) -> bool:
    perto = lambda x, y: abs(x - y) < 1e-6 if isinstance(x, float) and isinstance(y, float) else x == y      # noqa: E731
    a, b = (sorted(ls, key=lambda ln: [str(x) for x in ln]) for ls in (a, b))
    return len(a) == len(b) and all(len(x) == len(y) and all(map(perto, x, y)) for x, y in zip(a, b))


def contra_o_react(plano, dados, roda) -> tuple[int, list[str]]:
    """(combinações conferidas com número, as que não batem com a consulta do React)."""
    feitas, ruins = 0, []
    rot = {p: {r: [de, ate] for r, de, ate in TL.periodos([ln["mes"] for ln in roda(e["sql_periodos"])[2]])} for p, e in plano["escolhas"].items() if e.get("sql_periodos")}
    for n, x in dados["datasets"].items():
        c, d = x.get("combinadas"), plano["datasets"][n]
        if not c:
            continue
        ops = {p: dados["escolhas"].get(p) or [X.TODOS, *dados.get("periodos", {}).get(p, [])] for p in c["eixos"]}
        for g in c["grupos"]:
            todas = [{}]
            for p in g:
                todas = [{**t, p: v} for t in todas for v in ops[p] if v != X.TODOS]
            for t in todas:
                alvo = [t.get(p, X.TODOS) for p in c["eixos"]]
                meu = [ln[len(alvo):] for ln in c["linhas"] if ln[:len(alvo)] == alvo]
                r = {"filtros": {p: v for p, v in t.items() if p not in rot}, "periodos": {p: rot[p][v] for p, v in t.items() if p in rot}}
                estado, erro, ls = roda(R.fixar(plano, d, r))
                certo = [[M.valor(ln[c], j < d["chaves"]) for j, c in enumerate(d["colunas"])] for ln in ls]
                feitas += any(v is not None for ln in certo for v in ln[d["chaves"]:])
                if estado != "SUCCEEDED" or not iguais(meu, certo):
                    ruins.append(f"{n} {t}: {erro or (meu[:3], certo[:3])}")
    return feitas, ruins


def testar() -> list[str]:
    import testes as T
    import testes_periodo as TP
    falhas, feitos = [], []

    def ok(nome, x):
        feitos.append(nome)
        if not x:
            falhas.append("tela: " + nome)

    ANO, MES = ("Cal", "ano", False), ("Cal", "mes", False)

    def plano(vs, objs=None):
        fs = [T.visual_antigo("slicer", {"Values": [T.UF]}, "UF", 320, 0, 200, 100), T.visual_antigo("slicer", {"Values": [ANO]}, "Ano", 320, 0, 200, 100),
              T.visual_antigo("slicer", {"Values": [("Cal", "data", False)]}, "Período", 540, 0, 200, 100, objs=objs)]
        return Q.Plano(T.lido(T.arquivo(T.layout(vs + fs), T.tmsl({"Geral": "CALCULATE(SUM(Vendas[valor]), ALL(Lojas))"})))).dic()
    vis = [T.visual_antigo("card", {"Values": [T.V]}, "Total", 0, 0, 300, 100), T.visual_antigo("donutChart", {"Category": [T.UF], "Y": [T.V]}, "Por UF", 0, 120),
           T.visual_antigo("columnChart", {"Category": [MES], "Y": [T.V]}, "Por mês", 0, 300),
           T.visual_antigo("tableEx", {"Values": [T.UF, ("Vendas", "Geral", True)]}, "Sem o filtro", 0, 600)]

    # sem banco
    ok("períodos: anos primeiro, depois os meses do mais novo ao mais velho", TL.periodos(["2025-12-01", None, "2026-02-01"]) == [
        ("2026", "2026-01-01", "2026-12-31"), ("2025", "2025-01-01", "2025-12-31"), ("02/2026", "2026-02-01", "2026-02-28"), ("12/2025", "2025-12-01", "2025-12-31")])
    eixos = [{"p": "a", "n": "f0", "periodo": False}, {"p": "b", "n": "f1", "periodo": False}, {"p": "d", "n": "f2", "periodo": True}]
    es = {"a": {}, "b": {}, "d": {"de": "2026-01-01"}}
    esc, pers = {"a": ["Todos", "x", "y"], "b": ["Todos", "1", "2", "3"]}, {"d": TL.periodos(["2026-01-01"])}
    g, c = TL.combinacoes(eixos, esc, pers, es, 800)
    ok("cabe tudo: todos os grupos, sem repetir combinação", len(g) == 5 and len(c) == 3 * 4 * 3 and len({str(x) for x in c}) == len(c))
    ok("ponta aberta do período do original continua aberta", c[0] == ["Todos", "Todos", ("Todos", "2026-01-01", "2999-12-31")])
    g, c = TL.combinacoes(eixos, esc, pers, es, 6)
    ok("no limite, o grupo entra inteiro ou não entra", g == [["d"], ["a", "d"]] and len(c) == 12)
    ok("sem lista de um filtro, ou sem espaço, fica um filtro por vez", TL.combinacoes(eixos, {"a": ["Todos", "x"]}, pers, es, 800) == ([], []) and TL.combinacoes(eixos, esc, pers, es, 1) == ([], []))

    if shutil.which("node"):                                   # a regra da página: que número mostrar com cada filtro
        js = Q.PAGINA_JS[Q.PAGINA_JS.index("function acha("):Q.PAGINA_JS.index("const opcoes")]
        dado = {"datasets": {"n": {"filtros": ["uf"], "periodos": ["data"], "colunas": ["v"], "linhas": [["Todos", 1], ["SP", 2]],
                                   "combinadas": {"eixos": ["uf", "data"], "grupos": [["data"]], "linhas": [["Todos", "2026", 3]]}}}}
        fora = subprocess.run(["node", "-e", f"const D = {json.dumps(dado)}; let filtros = {{}};\n{js}\nconst r = [];"
                               "for (const f of [{}, {uf: 'SP'}, {data: '2026'}, {data: '2025'}, {uf: 'SP', data: '2026'}, {outro: 'x'}]) { filtros = f; r.push(linhas('n')); } console.log(JSON.stringify(r));"], capture_output=True, text=True, encoding="utf-8")
        ok("a página mostra o número do filtro, vazio quando não há, e nunca o de outra combinação", fora.returncode == 0 and json.loads(fora.stdout) == [[{"v": 1}], [{"v": 2}], [{"v": 3}], [], None, [{"v": 1}]])

    try:
        import duckdb  # noqa: F401
    except ImportError:
        print("tela: sem o duckdb, os números não foram conferidos")
        return falhas
    con = T.banco()
    con.execute("INSERT INTO c.s.vendas VALUES (DATE '2026-02-28', 1, 7, 1, 1)")      # no último dia do mês
    roda = T.executor_de(con)
    for v in ("Boca d'Água", "a\\b", "'", "", "';--"):
        ok(f"texto com aspas e barra chega igual: {v!r}", roda(f"SELECT {TL._texto(v)} AS v")[2] == [{"v": v}])
    with tempfile.TemporaryDirectory() as tmp:
        pasta = pathlib.Path(tmp)
        for nome, objs in (("sem período salvo", None), ("com período salvo", TP.JAN_FEV)):
            p = plano(vis, objs)
            (pasta / "plano.json").write_text(json.dumps(p))
            antes = M.consultar(pasta, roda, combinar=0)
            dd = M.consultar(pasta, roda)
            ok(f"{nome}: todas as consultas trazem combinações", not dd["bloqueados"] and all(x.get("combinadas") for x in dd["datasets"].values()))
            ok(f"{nome}: os números de um filtro por vez não mudam", all(iguais(x["linhas"], dd["datasets"][n]["linhas"]) for n, x in antes["datasets"].items()))
            n, ruins = contra_o_react(p, dd, roda)
            ok(f"{nome}: cada combinação é igual à consulta do React ({n} com número) {ruins[:2]}", n > 40 and not ruins)
        x = next(x for n, x in dd["datasets"].items() if "sem_o_filtro" in n)
        ok("medida que ignora o filtro: com SP escolhido, só a linha de SP", {ln[-2] for ln in x["combinadas"]["linhas"] if ln[:3] == ["SP", X.TODOS, "2026"]} == {"SP"}
           and {ln[-2] for ln in x["combinadas"]["linhas"] if ln[:3] == [X.TODOS, X.TODOS, "2026"]} == {"SP", "RJ", None})
        ok("desligado, o arquivo fica como era", not any("combinadas" in x for x in antes["datasets"].values()) and "periodos" not in antes)
        com_cpf = lambda n: n == "uf" or padroes_pii.identifica_pessoa(n)      # noqa: E731
        (pasta / "plano.json").write_text(json.dumps(Q.Plano(T.lido(T.arquivo(T.layout([vis[0], T.visual_antigo("slicer", {"Values": [T.UF]}, "UF", 320, 0, 200, 100)]), T.tmsl()))).dic()))
        with patch.object(M, "pessoal", com_cpf):
            guarda = M.Prontas(pasta / M.PRONTAS, "a|w")
            d4 = M.consultar(pasta, roda, guardado=guarda)
        pagina = (pasta / "html" / "relatorio.html").read_text(encoding="utf-8")
        ok("filtro por dado pessoal: o valor não vai para o arquivo nem para o disco, e o total continua", not d4["bloqueados"] and all([ln[0] for ln in x["linhas"]] == [X.TODOS] for x in d4["datasets"].values())
           and '"SP"' not in pagina and not guarda.quando)
        (pasta / "plano.json").write_text(json.dumps(p))
        nega = lambda s: ("FAILED", "demorou", []) if "pf AS (" in s else roda(s)      # noqa: E731
        d2 = M.consultar(pasta, nega)
        ok("o Databricks não deu conta das combinações: volta um filtro por vez, sem período na tela", not d2["bloqueados"] and d2["datasets"] == antes["datasets"] and "periodos" not in d2)
        teto = M.MAX_LINHAS
        try:
            M.MAX_LINHAS = max(len(x["linhas"]) for x in antes["datasets"].values())
            d3 = M.consultar(pasta, roda)
        finally:
            M.MAX_LINHAS = teto
        ok("linhas demais: saem as combinações, não o visual", not d3["bloqueados"] and set(d3["datasets"]) == set(antes["datasets"]) and not any("combinadas" in x and len(x["linhas"]) + len(x["combinadas"]["linhas"]) > max(len(y["linhas"]) for y in antes["datasets"].values()) for x in d3["datasets"].values()))
    print(f"tela: {len(feitos) - len(falhas)}/{len(feitos)}")
    return falhas


if __name__ == "__main__":
    ruins = testar()
    print("\n".join(f"FALHA {x}" for x in ruins))
    sys.exit(bool(ruins))

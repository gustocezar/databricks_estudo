"""Matriz do Power BI com subtotal por nível, que abre e fecha no HTML e no React. Tudo fictício, sem rede.

Uso: python3 powerbi_migracao/testes_matriz.py   (também roda dentro de `migrar.py testar`)
"""
from __future__ import annotations

import collections
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import patch

AQUI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent / "governanca")]
import dax as X  # noqa: E402
import desenho as Q  # noqa: E402
import escopo as S  # noqa: E402
import homologar as H  # noqa: E402
import leitor as L  # noqa: E402
import migrar as M  # noqa: E402
import padroes_pii  # noqa: E402

ANO, MES, LOJA = ("Cal", "ano", False), ("Cal", "mes", False), ("Lojas", "id", False)
# o que a pessoa vê: [recuo do nível, setas, textos da linha], depois de cada clique
TELA = """
E.prototype.querySelector = function (t) { return todos(this, (e) => e.tag === t)[0] || null; }; E.prototype.querySelectorAll = function (t) { return todos(this, (e) => e.tag === t); };
const todos = (e, f, o = []) => { if (f(e)) o.push(e); e.f.forEach((x) => todos(x, f, o)); return o; };
const linha = (r) => [Number(r.a['data-nivel'] || 0), ...r.f.map((c) => c.textContent)];
const foto = (r) => ({ cab: todos(r, (e) => e.tag === 'th').map((e) => e.textContent), corpo: todos(r, (e) => e.tag === 'tbody').flatMap((b) => b.f.map(linha)), pe: todos(r, (e) => e.tag === 'tfoot').flatMap((b) => b.f.map(linha)), avisos: todos(r, (e) => (e.a.class || '') === 'pm-sub').map((e) => e.textContent) });
console.log(JSON.stringify(casos.map((c) => { try { const r = new E('div'), v = { w: 600, h: 400, titulo: 'T', ...c.v }, d = () => M.visual(r, v, c.linhas, c.total, ['#111111'], c.subs); d(); const o = [foto(r)];
  for (const q of c.cliques || []) { if (q === 'desenha') d(); else { const b = todos(r, (e) => (e.tag === 'button' && e.a['aria-label'] === q) || (e.tag === 'th' && e.textContent === q)); if (!b.length) return { erro: 'não achei ' + q }; b[0].onclick({ stopPropagation() {} }); } o.push(foto(r)); } return { fotos: o }; } catch (x) { return { erro: String(x.stack) }; } })));
"""


def na_tela(casos):
    import testes_formas as F
    r = subprocess.run(["node", "-e", F.PAGINA[:F.PAGINA.index("const acha")] + TELA, str(AQUI / "motor.js")], input=json.dumps(casos), capture_output=True, text=True, encoding="utf-8")
    return json.loads(r.stdout) if r.returncode == 0 else [{"erro": r.stderr[-400:]}] * len(casos)


def testar() -> list[str]:
    import testes as T
    falhas, feitos = [], []

    def ok(nome, x):
        feitos.append(nome)
        if not x:
            falhas.append("matriz: " + nome)

    def inv(papeis, ativos=None, exp=None, objs=None, ordem=None, filtro=True):
        v = T.visual_antigo("pivotTable", papeis, "M", 0, 0, 600, 400, objs=objs, ordem=ordem)
        c = json.loads(v["config"])
        for p, a in zip(c["singleVisual"]["projections"]["Rows"], ativos or []):
            p["active"] = a
        if exp:
            c["singleVisual"]["expansionStates"] = exp
        v["config"] = json.dumps(c)
        vs = [v] + ([T.visual_antigo("slicer", {"Values": [T.UF]}, "UF", 700, 0, 200, 80)] if filtro else [])
        return T.lido(T.arquivo(T.layout(vs), T.tmsl({"Preço": "DIVIDE(SUM(Vendas[valor]), SUM(Vendas[qtd]))"})))
    V, PRECO = ("Vendas", "V", True), ("Vendas", "Preço", True)
    abre = lambda i: i["relatorio"]["paginas"][0]["visuais"][0]["abertos"]      # noqa: E731
    dois = {"Rows": [T.UF, LOJA], "Values": [V, PRECO]}
    nivel = lambda f: [{"roles": ["Rows"], "levels": [{"queryRefs": ["a"], "isCollapsed": f}, {"queryRefs": ["b"]}]}]      # noqa: E731
    ok("abre até o nível que o original mostra", [abre(inv(dois)), abre(inv(dois, [True, False])), abre(inv(dois, [True, True])), abre(inv(dois, [True, True], nivel(True))), abre(inv(dois, [True, True], nivel(False)))] == [1, 1, 2, 1, 2])
    desligado = {"subTotals": [{"properties": {"rowSubtotals": {"expr": {"Literal": {"Value": "false"}}}}}]}

    def plano(i):
        p = Q.Plano(i).dic()
        return p, p["paginas"][0]["visuais"][0], next(f for f in p["fidelidade"] if f["de"] == "pivotTable")
    p, v, f = plano(inv(dois))
    ok("dois níveis: uma consulta a mais, e a matriz sai igual", [(s["linhas"], s["coluna"]) for s in v["subtotais"]] == [(1, False)] and f["estado"] == Q.IGUAL and Q.consultas_de(v) == [v["dataset"], v["total"], v["subtotais"][0]["dataset"]])
    if falhas:
        return falhas
    p4, v4, f4 = plano(inv({"Rows": [ANO, MES, T.UF, LOJA], "Values": [V]}))
    ok("quatro níveis: subtotal nos dois primeiros, e a fidelidade diz", [s["linhas"] for s in v4["subtotais"]] == [1, 2] and f4["estado"] == Q.TROCADO and "aparecem juntos" in f4["nota"])
    pc, vc, fc = plano(inv({"Rows": [T.UF, LOJA], "Columns": [ANO], "Values": [V]}))
    ok("com coluna: cada nível por coluna e no total da linha", sorted((s["linhas"], s["coluna"]) for s in vc["subtotais"]) == [(0, False), (1, False), (1, True), (2, False)] and fc["estado"] == Q.IGUAL)
    _, vs, _ = plano(inv(dois, objs=desligado))
    ok("subtotal desligado no original é lido", vs.get("sem_subtotal") is True and not v.get("sem_subtotal"))
    _, v1, f1 = plano(inv({"Rows": [T.UF], "Values": [V]}))
    ok("um nível só não pede consulta a mais", "subtotais" not in v1 and f1["estado"] == Q.IGUAL)
    alvo = {"paginas": [{"visuais": [v, {**v, "novo": True, "dataset": "x"}]}], "datasets": {**p["datasets"], "x": {}}, "fidelidade": []}
    ok("ano sem máscara no modelo sai 2026, e não 2.026", v4["colunas"][0]["f"] == {"t": "ano"} and v["colunas"][2]["f"]["t"] == "numero")
    ok("escolher o que migrar não perde a consulta do subtotal", set(S.so_migrado(alvo)["datasets"]) >= set(Q.consultas_de(v)) and "x" not in S.so_migrado(alvo)["datasets"])
    ok("a homologação confere o subtotal, com a medida e o nível", all((v["subtotais"][0]["dataset"], n) in H.mapa_colunas(p) for n in p["datasets"][v["subtotais"][0]["dataset"]]["colunas"]) and p["datasets"][v["subtotais"][0]["dataset"]]["dax"])
    ai, _, notas = Q.aibi(p)
    ok("o AI/BI não leva a consulta que não usa, e avisa", v["subtotais"][0]["dataset"] not in {d["name"] for d in ai["datasets"]} and any("subtotal por nível" in n for n in notas))

    try:
        import duckdb  # noqa: F401
    except ImportError:
        print("matriz: sem o duckdb, os números não foram conferidos")
        return falhas
    roda, lojas = T.executor_de(T.banco()), {1: "SP", 2: "RJ", 3: "SP"}
    with tempfile.TemporaryDirectory() as tmp:
        pasta = pathlib.Path(tmp)

        def dados(p, **k):
            (pasta / "plano.json").write_text(json.dumps(p))
            return M.consultar(pasta, roda, **k)

        def de(d, n, fs=()):
            x = d["datasets"].get(n)
            return x and [dict(zip(x["colunas"], ln[len(x["filtros"]):])) for ln in x["linhas"] if all(a == (fs[i] if i < len(fs) else X.TODOS) for i, a in enumerate(ln[:len(x["filtros"])]))]
        d = dados(p)
        soma = collections.defaultdict(lambda: [0, 0])
        for _, loja, valor, qtd, _ in T.VENDAS:
            for k in ((lojas.get(loja),), (lojas.get(loja), loja if loja in lojas else None)):
                soma[k][0] += valor
                soma[k][1] += qtd
        nv, npr = (c["nome"] for c in v["colunas"][2:])
        sub = {ln["uf"]: (ln[nv], round(ln[npr], 6)) for ln in de(d, v["subtotais"][0]["dataset"])}
        ok("o subtotal da divisão é a divisão dos totais, e não a soma nem a média das linhas", sub == {k[0]: (a, round(a / b, 6)) for k, (a, b) in soma.items() if len(k) == 1})
        ok("o subtotal obedece ao filtro da tela", [ln["uf"] for ln in de(d, v["subtotais"][0]["dataset"], ["SP"])] == ["SP"])

        if not shutil.which("node"):
            ok("o Node precisa estar instalado no CI", not os.environ.get("GITHUB_ACTIONS"))
            return falhas
        caso = lambda d, v, *cl, **k: {"v": {**v, **k}, "linhas": de(d, v["dataset"]), "total": de(d, v["total"]), "subs": [de(d, s["dataset"]) for s in v["subtotais"]], "cliques": cl}      # noqa: E731
        dc, d4 = dados(pc), dados(p4)
        com_cpf = lambda n: n == "id" or padroes_pii.identifica_pessoa(n)      # noqa: E731
        with patch.object(M, "pessoal", com_cpf):
            db = dados(p4)
        pagina = (pasta / "html" / "relatorio.html").read_text(encoding="utf-8")
        falho = caso(d, v)
        falho["subs"] = [None]
        r = na_tela([caso(d, v, "Abrir SP", "desenha", "Fechar SP", "Abrir ou fechar todos os grupos", "V", "V"), caso(d, v, "Abrir SP", sem_subtotal=True), caso(d, v, abertos=2), caso(dc, vc, "Abrir SP"),
                     caso(d4, v4, "Abrir 2026", "Abrir jan"), caso(db, v4, "Abrir 2026", cortada="tem dado pessoal"), falho, {**caso(d, v), "linhas": []}])
        for x in r:
            if x.get("erro"):
                falhas.append("matriz: a tela quebrou: " + x["erro"])
        if falhas:
            return falhas
        nomes = lambda f: [(ln[0], ln[1]) for ln in f["corpo"]]      # noqa: E731
        a = r[0]["fotos"]
        fechada = [(1, "▸RJ"), (1, "▸SP")]
        ok("abre no primeiro nível, com o número do grupo e o total", sorted(nomes(a[0]))[-2:] == fechada and next(ln for ln in a[0]["corpo"] if "SP" in ln[1])[2] == "R$ 420,00" and a[0]["pe"][0][2] == "R$ 560,00")
        ok("abrir um grupo mostra as linhas dele logo abaixo", [ln[:2] for ln in a[1]["corpo"] if ln[0] == 2] == [[2, "1"], [2, "3"]] and nomes(a[1])[[x[1] for x in nomes(a[1])].index("▾SP") + 1][0] == 2)
        ok("trocar o filtro não fecha o que a pessoa abriu", nomes(a[2]) == nomes(a[1]))
        ok("fechar volta ao que era, e o botão de cima abre tudo", nomes(a[3]) == nomes(a[0]) and not any("▸" in x for _, x in nomes(a[4])) and len(a[4]["corpo"]) > len(a[1]["corpo"]))
        vals = lambda f, k: [ln[2] for ln in f["corpo"] if ln[0] == k]      # noqa: E731
        ok("ordenar troca os grupos de lugar, e cada linha continua no seu grupo", vals(a[5], 1)[0] == "R$ 420,00" and vals(a[6], 1)[-1] == "R$ 420,00" and all(nomes(q)[[x[1] for x in nomes(q)].index("▾RJ") + 1] == (2, "2") for q in a[5:7]))
        s = r[1]["fotos"]
        ok("subtotal desligado: o grupo fechado mostra o número, o aberto não, e não há total", next(ln for ln in s[0]["corpo"] if "SP" in ln[1])[2] == "R$ 420,00" and next(ln for ln in s[1]["corpo"] if "SP" in ln[1])[2] == "" and not s[1]["pe"])
        ok("aberta até o segundo nível, como no original", {k for k, _ in nomes(r[2]["fotos"][0])} == {1, 2})
        c = r[3]["fotos"][1]
        ok("com coluna: cada ano e o total da linha, também dentro do grupo", c["cab"][1:] == ["2025", "2026", "Total"] and [ln[2:] for ln in c["corpo"] if "SP" in ln[1] or ln[1] == "1"] == [["R$ 100,00", "R$ 320,00", "R$ 420,00"], ["R$ 100,00", "R$ 200,00", "R$ 300,00"]] and c["pe"][0][2:] == ["R$ 150,00", "R$ 410,00", "R$ 560,00"])
        q = r[4]["fotos"][-1]
        ok("nível sem subtotal aparece junto, na última linha", {(3, "SP · 1"), (3, "RJ · 2")} <= set(nomes(q)))
        b = r[5]["fotos"][-1]
        ok("detalhe com dado pessoal: a matriz mostra os níveis de cima e diz por quê", '"cortada"' in pagina and v4["dataset"] in db["bloqueados"] and (2, "jan") in nomes(b) and any("tem dado pessoal" in x for x in b["avisos"]) and not any(k == 3 for k, _ in nomes(b)))
        ok("sem a consulta do subtotal, volta a tabela simples; sem linha, avisa", r[6]["fotos"][0]["corpo"] and not any("▸" in str(ln) for ln in r[6]["fotos"][0]["corpo"]) and any("Sem dado" in x for x in r[7]["fotos"][0]["avisos"]))
    print(f"matriz: {len(feitos) - len(falhas)}/{len(feitos)}")
    return falhas


if __name__ == "__main__":
    ruins = testar()
    print("\n".join(f"FALHA {x}" for x in ruins))
    sys.exit(bool(ruins))

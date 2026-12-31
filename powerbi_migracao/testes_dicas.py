"""Os campos extras da dica ao passar o mouse (Tooltips do Power BI), no HTML e no React. Tudo fictício, sem rede.

Uso: python3 powerbi_migracao/testes_dicas.py   (também roda dentro de `migrar.py testar`)
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

AQUI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent / "governanca")]
import dax as X  # noqa: E402
import desenho as Q  # noqa: E402
import homologar as H  # noqa: E402
import migrar as M  # noqa: E402

ANO, LOJA = ("Cal", "ano", False), ("Lojas", "id", False)
# passa o mouse em tudo o que reage e devolve cada dica: [título, [nome, valor]...]
TELA = """
E.prototype.querySelector = () => null; E.prototype.getBoundingClientRect = () => ({ left: 0, top: 0, width: 600, height: 400 }); document.body = new E('body'); globalThis.innerHeight = 900;
const todos = (e, o = []) => { o.push(e); e.f.forEach((x) => todos(x, o)); return o; };
console.log(JSON.stringify(casos.map(({ v, linhas }) => { try { const r = new E('div'), vistas = new Map(); M.visual(r, { w: 600, h: 400, titulo: 'T', ...v }, linhas, null, ['#111111', '#222222', '#333333']);
  for (const e of todos(r)) if (e.ouve.pointermove) for (let x = 0; x <= 600; x += 20) for (const y of [0, 100, 200, 300, 400]) { e.ouve.pointermove({ clientX: x, clientY: y }); const c = document.body.f[0]; vistas.set(c.textContent, [c.f[0].textContent, ...c.f.slice(1).map((d) => d.f.map((s) => s.textContent))]); }
  return { dicas: [...vistas.values()] }; } catch (x) { return { erro: String(x.stack) }; } })));
"""


def passar_o_mouse(casos):
    import testes_formas as F
    r = subprocess.run(["node", "-e", F.PAGINA[:F.PAGINA.index("const acha")] + TELA, str(AQUI / "motor.js")], input=json.dumps(casos), capture_output=True, text=True, encoding="utf-8")
    return json.loads(r.stdout) if r.returncode == 0 else [{"erro": r.stderr[-400:]}] * len(casos)


def testar() -> list[str]:
    import testes as T
    falhas, feitos = [], []

    def ok(nome, x):
        feitos.append(nome)
        if not x:
            falhas.append("dicas: " + nome)

    V, PRECO, RUIM = ("Vendas", "V", True), ("Vendas", "Preço", True), ("Vendas", "Ruim", True)

    def plano(tipo, papeis):
        vs = [T.visual_antigo(tipo, papeis, "G", 0, 0, 600, 400), T.visual_antigo("slicer", {"Values": [T.UF]}, "UF", 700, 0, 200, 80)]
        p = Q.Plano(T.lido(T.arquivo(T.layout(vs), T.tmsl({"Preço": "DIVIDE(SUM(Vendas[valor]), SUM(Vendas[qtd]))", "Ruim": "PATHITEM(\"a|b\", 1)"})))).dic()
        return p, p["paginas"][0]["visuais"][0], next(f for f in p["fidelidade"] if f["de"] == tipo)
    papel = lambda v: [(c["papel"], c["rotulo"]) for c in v["colunas"]]      # noqa: E731
    p, v, f = plano("clusteredColumnChart", {"Category": [T.UF], "Y": [V], "Tooltips": [PRECO]})
    ok("a medida extra vai na mesma consulta, e o visual sai igual", papel(v) == [("eixo", "uf"), ("valor", "V"), ("dica", "Preço")] and f["estado"] == Q.IGUAL and len(p["datasets"]) == 1)
    if falhas:
        return falhas
    _, v2, f2 = plano("clusteredColumnChart", {"Tooltips": [V, PRECO], "Category": [T.UF], "Y": [V]})
    ok("medida que já está no gráfico não se repete, em qualquer ordem do arquivo", papel(v2) == papel(v) and f2["estado"] == Q.IGUAL)
    _, v3, f3 = plano("clusteredColumnChart", {"Category": [T.UF], "Y": [V], "Tooltips": [RUIM, PRECO]})
    ok("extra que não traduz não derruba o gráfico, e a nota diz qual", papel(v3) == papel(v) and f3["estado"] == Q.TROCADO and "Ruim" in f3["nota"] and "Preço" not in f3["nota"])
    _, v4, f4 = plano("tableEx", {"Values": [T.UF, V], "Tooltips": [PRECO]})
    ok("na tabela, que não tem dica, o extra não vira coluna, e a nota diz", ("dica", "Preço") not in papel(v4) and f4["estado"] == Q.TROCADO and "Preço" in f4["nota"])
    ai, _, notas = Q.aibi(p)
    ok("o AI/BI não desenha o extra como barra, e avisa", "preco" not in json.dumps([w for pg in ai["pages"] for w in pg["layout"]]) and any("extras da dica (Preço)" in n for n in notas))
    ok("a homologação confere o número da dica", any(c["origem"]["nome"] == "Preço" for c in H.mapa_colunas(p).values()))
    import ponte
    try:
        slide = json.dumps(ponte.widget(v).get("y"))
    except ValueError as e:
        slide = f"preco: {e}"
    ok("o slide sai, sem o extra", "preco" not in slide)

    try:
        import duckdb  # noqa: F401
    except ImportError:
        print("dicas: sem o duckdb, os números não foram conferidos")
        return falhas
    if not shutil.which("node"):
        ok("o Node precisa estar instalado no CI", not os.environ.get("GITHUB_ACTIONS"))
        return falhas
    roda, lojas = T.executor_de(T.banco()), {1: "SP", 2: "RJ", 3: "SP"}
    ps, vs, _ = plano("clusteredColumnChart", {"Category": [ANO], "Series": [T.UF], "Y": [V], "Tooltips": [PRECO]})
    pz, vz, _ = plano("pieChart", {"Category": [T.UF], "Y": [V], "Tooltips": [PRECO]})
    pl, vl, _ = plano("lineChart", {"Category": [ANO], "Y": [V], "Tooltips": [PRECO]})
    pc, vc, _ = plano("waterfallChart", {"Category": [T.UF], "Y": [V], "Tooltips": [PRECO]})
    pd, vd, _ = plano("scatterChart", {"Category": [T.UF], "X": [("Vendas", "LojasVenda", True)], "Y": [V], "Tooltips": [PRECO]})
    casos = []
    with tempfile.TemporaryDirectory() as tmp:
        pasta = pathlib.Path(tmp)
        for a, b in ((p, v), (ps, vs), (pz, vz), (pl, vl), (pc, vc), (pd, vd)):
            (pasta / "plano.json").write_text(json.dumps(a))
            x = M.consultar(pasta, roda)["datasets"][b["dataset"]]
            casos.append({"v": b, "linhas": [dict(zip(x["colunas"], ln[len(x["filtros"]):])) for ln in x["linhas"] if all(k == X.TODOS for k in ln[:len(x["filtros"])])]})
    um = [{"nome": "c", "rotulo": "c", "papel": "eixo", "f": {"t": "texto"}}, *({"nome": n, "rotulo": n, "papel": q, "f": {"t": "numero", "casas": 0}} for n, q in (("a", "valor"), ("m", "meta"), ("e", "dica")))]
    meta = [{"c": "x", "a": 5, "m": 10, "e": 7}, {"c": "y", "a": 6, "m": 10, "e": None}]
    casos += [{"v": {"tipo": t, "colunas": um}, "linhas": meta} for t in ("meta", "tendencia")]
    r = passar_o_mouse(casos)
    for x in r:
        if x.get("erro"):
            falhas.append("dicas: a tela quebrou: " + x["erro"])
    if falhas:
        return falhas

    def preco(uf=None, ano=None):
        ls = [(val, q) for dia, loja, val, q, _ in T.VENDAS if (uf is None or lojas.get(loja) == uf) and (ano is None or str(dia)[:4] == str(ano))]
        return "R$ " + f"{sum(a for a, _ in ls) / sum(b for _, b in ls):.2f}".replace(".", ",")
    de = lambda k, tit: next((dict(x[:2] for x in q[1:]) for q in r[k]["dicas"] if q[0] == tit), {})      # noqa: E731
    ok("barra: a dica traz o extra de cada categoria, com a conta refeita", all(de(0, u).get("Preço") == preco(u) for u in ("SP", "RJ")))
    ok("com legenda: um extra por item, com o nome dele", de(1, "2026").get("SP · Preço") == preco("SP", 2026) and de(1, "2026").get("RJ · Preço") == preco("RJ", 2026) and de(1, "2026").get("SP · Preço") != de(1, "2026").get("RJ · Preço"))
    ok("pizza, linha, cascata e dispersão também", de(2, "RJ").get("Preço") == preco("RJ") and de(3, "2025").get("Preço") == preco(ano=2025) and de(4, "SP").get("Preço") == preco("SP") and de(5, "SP").get("Preço") == preco("SP"))
    ok("cascata: o total não inventa o extra", "Total" in [q[0] for q in r[4]["dicas"]] and "Preço" not in de(4, "Total"))
    ok("meta e cartão com tendência; extra vazio aparece como vazio, e não zero", all(de(k, "x").get("e") == "7" and de(k, "y").get("e") == "(Em branco)" for k in (6, 7)))
    print(f"dicas: {len(feitos) - len(falhas)}/{len(feitos)}")
    return falhas


if __name__ == "__main__":
    ruins = testar()
    print("\n".join(f"FALHA {x}" for x in ruins))
    sys.exit(bool(ruins))

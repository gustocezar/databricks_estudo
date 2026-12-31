"""O clique num item que filtra os outros visuais, no HTML e no React. Tudo fictício, sem rede.

Uso: python3 powerbi_migracao/testes_clique.py   (também roda dentro de `migrar.py testar`)
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys

AQUI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent / "governanca")]
import desenho as Q  # noqa: E402
import testes_formas as F  # noqa: E402

TELA = """
E.prototype.getAttribute = function (k) { return this.a[k] === undefined ? null : this.a[k]; };
E.prototype.querySelector = () => null;
const tudo = (e, o = []) => { o.push(e); e.f.forEach((x) => tudo(x, o)); return o; }, { linhas, visuais } = casos, R = {}, idas = [];
const pinta = (v, agora = null, ls = linhas, pode = () => true) => { const r = new E('div'); M.visual(r, { w: 600, h: 300, titulo: 'T', ...v }, ls, null, ['#111111', '#222222'], [], { agora, pode, ir: (c) => idas.push(c) }); return r; };
const toca = (r) => tudo(r).filter((e) => e.a['data-c']), aperta = (e) => { idas.length = 0; e.ouve.click({ clientX: 0, clientY: 0 }); return idas[0]; };
for (const [n, v] of Object.entries(visuais)) { const r = pinta(v), t = toca(r); R[n] = { itens: t.map((e) => e.a['data-c']), vai: t.length ? aperta(t[0]) : null }; const c = R[n].vai; if (c) { const s = pinta(v, c); R[n].fora = tudo(s).filter((e) => e.a['data-fora']).length; R[n].solta = aperta(toca(s)[0]); R[n].outro = tudo(pinta({ ...v, id: 'z' }, c)).filter((e) => e.a['data-fora']).length; } }
const b = visuais.barra; R.sem_dado = toca(pinta(b, null, linhas, () => false)).length; R.parado = (() => { const r = new E('div'); M.visual(r, { w: 600, h: 300, ...b }, linhas, null, ['#111111']); return toca(r).length; })();
const g = pinta(b), svg = tudo(g).find((e) => e.tag === 'svg'), cima = tudo(g).filter((e) => e.tag === 'rect' && e.a.fill === 'transparent')[0]; svg.getBoundingClientRect = () => ({ left: 0, top: 0, width: 572, height: 260 }); idas.length = 0; cima.ouve.click({ clientX: 560, clientY: 10 }); R.mouse = idas[0];
const k = toca(pinta(b))[0]; idas.length = 0; k.ouve.keydown({ target: k, key: 'Enter', preventDefault() {} }); R.tecla = idas[0]; idas.length = 0; k.ouve.keydown({ target: k, key: 'a', preventDefault() {} }); R.letra = idas.length;
const c = { de: 'b', k: 'uf', v: 'SP' }; R.cruza = [{ id: 'x' }, { id: 'b' }, { id: 'x', imune: ['b'] }].map((v) => M.cruza(v, c)).concat(M.cruza({ id: 'x' }, null));
R.vale = [M.clique({ visuais: [{ id: 'b' }] }, c), M.clique({ visuais: [{ id: 'outro' }] }, c)];
console.log(JSON.stringify(R));
"""


def plano():
    """Dois gráficos e um filtro de UF. No original, o segundo gráfico ignora o clique no primeiro."""
    import testes as T
    lay = T.layout([T.visual_antigo("slicer", {"Values": [T.UF]}, "Filtro", 0, 0, 100, 50), T.visual_antigo("barChart", {"Category": [T.UF], "Y": [T.V]}, "PorUf", 0, 60, 300, 200),
                    T.visual_antigo("barChart", {"Category": [("Cal", "mes", False)], "Y": [T.V]}, "PorMes", 320, 60, 300, 200)])
    lay["sections"][0]["config"] = json.dumps({"relationships": [{"source": "PorUf", "target": "PorMes", "type": 3}]})
    return Q.Plano(T.lido(T.arquivo(lay, T.tmsl()))).dic()["paginas"][0]["visuais"]


def testar():
    feitos, falhas = [], []

    def ok(nome, cond):
        feitos.append(nome)
        if not cond:
            falhas.append(f"clique: {nome}")

    um, dois = plano()
    ok("o campo que também é filtro da página ganha o clique; o que não é, não", [c.get("clica") for c in um["colunas"]] == ["uf", None] and not any("clica" in c for c in dois["colunas"]))
    ok("o visual que no original ignorava o outro continua ignorando", dois.get("imune") == [um["id"]] and "imune" not in um and "_v" not in um)
    if not shutil.which("node"):
        ok("o Node precisa estar instalado no CI", not os.environ.get("GITHUB_ACTIONS"))
        return falhas
    T = {"t": "texto"}
    uf, uf_l, uf_s = ({**F.col("uf", p, T), "clica": "uf"} for p in ("eixo", "linha", "serie"))
    a = F.col("A", "valor")
    linhas = [{"uf": u, "A": n} for u, n in (("SP", 30), ("RJ", 20), (None, 10), ("Todos", 5))]
    casos = {"linhas": linhas, "visuais": {
        "barra": {"id": "b", "tipo": "barra", "colunas": [uf, a]}, "pizza": {"id": "p", "tipo": "pizza", "colunas": [uf, a]}, "legenda": {"id": "l", "tipo": "pizza", "colunas": [uf_s, a]},
        "tabela": {"id": "t", "tipo": "tabela", "colunas": [uf_l, a]}, "sem": {"id": "s", "tipo": "barra", "colunas": [F.col("uf", "eixo", T), a]}}}
    p = subprocess.run(["node", "-e", F.PAGINA[:F.PAGINA.index("const acha")] + TELA, str(AQUI / "motor.js")], input=json.dumps(casos), capture_output=True, text=True, encoding="utf-8")
    if p.returncode:
        return ["clique: a tela quebrou: " + p.stderr[-900:][:500]]
    r = json.loads(p.stdout)
    for n, de in (("barra", "b"), ("pizza", "p"), ("legenda", "l"), ("tabela", "t")):
        x = r[n]
        ok(f"{n}: cada item leva o filtro e o valor dele; vazio e “Todos” não filtram", x["itens"] == ["uf=SP", "uf=RJ"] and x["vai"] == {"de": de, "k": "uf", "v": "SP"})
        ok(f"{n}: o escolhido fica aceso, os outros apagam, e clicar de novo solta", x.get("fora") == 3 and "solta" in x and x["solta"] is None and x["outro"] == 0)
    ok("campo que não é filtro da página não vira clique", r["sem"]["itens"] == [])
    ok("sem os números daquele filtro, ou fora da tela do relatório, nada é clicável", r["sem_dado"] == 0 and r["parado"] == 0)
    ok("o mouse escolhe a barra mais perto, e “Todos” não faz nada", r.get("mouse") is None)
    ok("o teclado escolhe com Enter, e outra tecla não", r["tecla"]["v"] == "SP" and r["letra"] == 0)
    ok("filtra os outros, não o próprio nem o que o original deixava de fora", r["cruza"] == [True, False, False, False])
    ok("se o visual clicado sai da tela, o filtro dele cai", r["vale"][0] and r["vale"][1] is None)
    ok("na foto da conferência de layout não há clique", "Motor.clique(p, foto ? null : cliques[toda.id])" in Q.PAGINA_JS and "foto ? null : { agora: cq" in Q.PAGINA_JS)
    print(f"clique: {len(feitos) - len(falhas)}/{len(feitos)}")
    return falhas


if __name__ == "__main__":
    ruins = testar()
    print("\n".join(f"FALHA {x}" for x in ruins))
    sys.exit(bool(ruins))

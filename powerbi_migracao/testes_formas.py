"""As formas novas (cascata, mapa de calor, barra com meta, gráficos lado a lado, cartão com tendência), da escolha ao desenho.

O motor.js roda de verdade no Node, com uma página mínima no lugar do navegador: as contas do desenho são refeitas aqui.
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import desenho as Q  # noqa: E402
import escopo as S  # noqa: E402

PAGINA = """
class E { constructor(t) { this.tag = t; this.a = {}; this.f = []; this.txt = ''; this.style = { setProperty() {} }; this.ouve = {}; }
  setAttribute(k, v) { this.a[k] = String(v); } appendChild(x) { this.f.push(x); return x; } addEventListener(n, f) { this.ouve[n] = f; }
  set textContent(t) { this.txt = String(t); this.f = []; } get textContent() { return this.txt + this.f.map((x) => x.textContent).join(''); } get children() { return this.f; } }
globalThis.innerWidth = 1400; globalThis.document = { createElement: (t) => new E(t), createElementNS: (_, t) => new E(t), createTextNode: (t) => { const e = new E('#'); e.txt = t; return e; } };
const casos = JSON.parse(require('fs').readFileSync(0, 'utf8')), M = new Function(require('fs').readFileSync(process.argv[1], 'utf8') + ';return Motor')();
const acha = (e, c, o = []) => { if ((e.a.class || '').split(' ').includes(c)) o.push({ ...e.a, texto: e.textContent }); e.f.forEach((x) => acha(x, c, o)); return o; };
console.log(JSON.stringify(casos.map(({ v, linhas }) => { const r = new E('div'); try { M.visual(r, { w: 500, h: 300, titulo: 'T', ...v }, linhas, null, ['#111111', '#222222', '#333333']); } catch (x) { return { erro: String(x) }; }
  const ruim = []; (function ve(e) { for (const k in e.a) if (/NaN|undefined|Infinity/.test(e.a[k])) ruim.push(e.tag + '.' + k); e.f.forEach(ve); })(r);
  return { ruim, texto: r.textContent, ...Object.fromEntries(['pm-cascata', 'pm-celula', 'pm-barra', 'pm-meta', 'pm-nome', 'pm-kpi', 'pm-sub'].map((c) => [c, acha(r, c)])) }; })));
"""
N = {"t": "numero", "casas": 0}


def col(nome, papel, f=N):
    return {"nome": nome, "rotulo": nome, "papel": papel, "f": f}


def desenhar(casos):
    r = subprocess.run(["node", "-e", PAGINA, str(AQUI / "motor.js")], input=json.dumps(casos), capture_output=True, text=True, encoding="utf-8")
    return json.loads(r.stdout) if r.returncode == 0 else [{"erro": r.stderr[-300:]}] * len(casos)


def modelo():
    c = lambda t, f: {"tipo": t, "formato": None, "fonte": f, "dax": None, "chave": False, "ordenar_por": None, "oculta": False}      # noqa: E731
    md = lambda x: {"dax": x, "formato": "#,0", "descricao": "", "oculta": False}      # noqa: E731
    return {"tabelas": {"V": {"colunas": {"mes": c("string", "mes"), "prod": c("string", "prod"), "x": c("int64", "x"), "m": c("int64", "m")}, "medidas": {"Valor": md("SUM(V[x])"), "Meta": md("SUM(V[m])")},
                              "particao": None, "oculta": False}}, "relacoes": [], "papeis": [], "parametros": {}, "cultura": "pt-BR"}


def testes(ok):
    if not shutil.which("node"):
        ok("formas novas: o Node precisa estar instalado no CI", not os.environ.get("GITHUB_ACTIONS"))
        print("AVISO    formas novas: desenho NÃO AVALIADO, falta o Node")
    else:
        ex, ev = col("c", "eixo", {"t": "texto"}), col("v", "valor")
        cas = {"v": {"tipo": "cascata", "colunas": [ex, ev]}, "linhas": [{"c": "a", "v": 10}, {"c": "b", "v": -4}, {"c": "n", "v": None}, {"c": "d", "v": 3}]}
        pct = {"v": {"tipo": "cascata", "colunas": [ex, col("v", "valor", {"t": "percentual"})]}, "linhas": [{"c": "a", "v": .1}, {"c": "b", "v": .2}]}
        cal = {"v": {"tipo": "calor", "colunas": [ex, col("s", "serie", {"t": "texto"}), ev]}, "linhas": [{"c": "a", "s": "x", "v": 0}, {"c": "a", "s": "y", "v": 10}, {"c": "b", "s": "x", "v": 5}]}
        met = {"v": {"tipo": "meta", "colunas": [ex, ev, col("m", "meta")]}, "linhas": [{"c": "a", "v": 50, "m": 100}, {"c": "b", "v": 100, "m": None}]}
        mul = {"v": {"tipo": "multiplos", "colunas": [ex, col("s", "serie", {"t": "texto"}), ev]}, "linhas": [{"c": k, "s": f"s{i:02d}", "v": i} for i in range(14) for k in "ab"]}
        ten = {"v": {"tipo": "tendencia", "colunas": [ex, ev, col("m", "meta")]}, "linhas": [{"c": "jan", "v": 80, "m": 70}, {"c": "fev", "v": 100, "m": 90}, {"c": "mar", "v": 75, "m": 95}]}
        kpi = {"v": {"tipo": "kpi", "colunas": [ev, col("m", "meta")]}, "linhas": [{"v": 50, "m": 100}]}
        vazios = [{"v": c["v"], "linhas": [{**ln, "v": None} for ln in c["linhas"]]} for c in (cas, cal, met, mul, ten, kpi)]
        um = [{"v": c["v"], "linhas": c["linhas"][:1]} for c in (cas, cal, met, mul, ten, kpi)]
        r = desenhar([cas, pct, cal, met, mul, ten, kpi, *vazios, *um])
        ok("formas novas: nenhuma quebra nem desenha coordenada inválida, também só com vazio ou com um ponto", all(not x.get("erro") and not x["ruim"] for x in r))
        if all(not x.get("erro") for x in r):
            ok("cascata: cada item começa onde o anterior parou, o vazio não conta, e o total fecha", [(b["data-de"], b["data-ate"]) for b in r[0]["pm-cascata"]] == [("0", "10"), ("10", "6"), ("6", "9"), ("0", "9")])
            ok("cascata: percentual não ganha total, porque não se soma", len(r[1]["pm-cascata"]) == 2 and "Total" not in r[1]["texto"])
            tom = {c["data-v"]: float(c["style"].split("#111111 ")[1].split("%")[0]) for c in r[2]["pm-celula"]}
            ok("mapa de calor: o maior é o mais forte, e a combinação sem dado fica vazia, não zero", len(r[2]["pm-celula"]) == 3 and tom["0"] < tom["5"] < tom["10"] == 100)
            b, m = r[3]["pm-barra"], r[3]["pm-meta"]
            ok("barra com meta: barra e traço na mesma escala, e item sem meta fica sem traço", len(b) == 2 and len(m) == 1 and abs(float(b[0]["width"]) * 2 - float(b[1]["width"])) < .01
               and abs(float(m[0]["x"]) + 1.5 - float(b[1]["x"]) - float(b[1]["width"])) < .01)
            ok("gráficos lado a lado: passou de 12, diz quantos ficaram de fora", len(r[4]["pm-nome"]) == 12 and "Mostra 12 de 14" in r[4]["texto"])
            ok("cartão com tendência: o último ponto, a diferença para o anterior e a meta dele", r[5]["pm-kpi"][0]["texto"] == "75" and "mar · ▼ −25,0% · m: 95" in r[5]["texto"])
            ok("cartão com meta: a barra chega à metade do traço quando o valor é metade da meta", abs(float(r[6]["pm-barra"][0]["width"]) * 2 - float(r[6]["pm-meta"][0]["x"]) - .4) < .01)
    m = modelo()
    campos = {"tendencia": (["Valor", "Meta"], None), "cascata": (["Valor"], None), "calor": (["Valor"], "V[prod]"), "meta": (["Valor", "Meta"], None), "multiplos": (["Valor"], "V[prod]")}
    novo = lambda t, vs, s: S.novo_visual(m, {"titulo": t, "tipo": t, "eixo": "V[mes]", "valores": vs, **({"serie": s} if s else {})}, 1)      # noqa: E731
    vis = [novo(t, *c) for t, c in campos.items()]
    papel = {t: sorted(k for k in v["papeis"]) for t, v in zip(campos, vis)}
    ok("formas novas: o escopo.yml aceita as cinco, com a meta no lugar dela", papel["meta"] == ["Category", "TargetValue", "Y"] and papel["tendencia"] == ["Goal", "Indicator", "TrendLine"] and papel["calor"] == ["Category", "Series", "Y"])

    def recusa(t, vs, s):
        try:
            novo(t, vs, s)
        except S.Invalido:
            return True
        return False
    ok("formas novas: pedido incompleto é recusado (calor sem a segunda coluna, meta sem a meta, cascata com dois indicadores)",
       recusa("calor", ["Valor"], None) and recusa("multiplos", ["Valor"], None) and recusa("meta", ["Valor"], None) and recusa("cascata", ["Valor", "Meta"], None))
    # do tipo do Power BI até o plano e o painel AI/BI
    m["tabelas"]["V"]["origem"] = {"conector": "Databricks", "objeto": "c.s.v", "sql": None, "renomes": {}, "filtros": [], "pendencias": []}
    c, md = lambda n: {"t": "col", "tabela": "V", "nome": n}, lambda n: {"t": "med", "tabela": "V", "nome": n}      # noqa: E731

    def pbi(k, tipo, papeis):
        return {**vis[0], "id": f"o{k}", "titulo": f"o{k}", "tipo": tipo, "papeis": papeis, "ordem": [], "novo": False}
    vis += [pbi(1, "waterfallChart", {"Category": [c("mes")], "Y": [md("Valor")]}), pbi(2, "waterfallChart", {"Category": [c("mes")], "Breakdown": [c("prod")], "Y": [md("Valor")]}),
            pbi(3, "kpi", {"Indicator": [md("Valor")], "Goal": [md("Meta")], "TrendLine": [c("mes")]})]
    vis[-1]["ordem"] = [{"campo": md("Valor"), "desc": True}]           # ordenado pelo valor no original: aqui vale a do tempo
    pag = {"titulo": "P", "largura": 900, "altura": 900, "oculta": False, "filtros": [], "visuais": vis}
    pl = Q.Plano({"nome": "r", "modelo": m, "relatorio": {"paginas": [pag], "filtros": [], "cores": []}, "avisos": []}).dic()
    v = {x["titulo"]: x for x in pl["paginas"][0]["visuais"]}
    fid = {f["visual"]: f["estado"] for f in pl["fidelidade"]}
    ok("formas novas: as cinco saem do plano com a forma pedida", all(v[t]["tipo"] == t and not v[t].get("pendente") for t in campos))
    ok("cascata do Power BI sai como cascata, igual; com detalhamento vira colunas, e o relatório diz", (v["o1"]["tipo"], fid["o1"], v["o2"]["tipo"], fid["o2"]) == ("cascata", Q.IGUAL, "barra", Q.TROCADO))
    sql = pl["datasets"][v["o3"]["dataset"]]["sql"]
    ok("KPI do Power BI com tendência vira cartão com tendência, na ordem do tempo", v["o3"]["tipo"] == "tendencia" and fid["o3"] == Q.TROCADO and "ORDER BY" in sql and "DESC" not in sql.split("ORDER BY")[-1])
    painel, _, notas = Q.aibi(pl)
    w = {x["widget"]["spec"]["frame"]["title"]: x["widget"] for x in painel["pages"][0]["layout"] if "spec" in x["widget"]}
    ok("formas novas no AI/BI: cascata e mapa de calor têm o gráfico próprio; as outras viram linha ou colunas", {t: w[t]["spec"]["widgetType"] for t in campos} == {"tendencia": "line", "cascata": "waterfall", "calor": "heatmap", "meta": "bar", "multiplos": "line"})
    casc = w["cascata"]["spec"]
    ok("cascata no AI/BI na versão 3, com escala nos dois eixos, como pede a skill oficial", casc["version"] == 3 and all(casc["encodings"][e].get("scale", {}).get("type") for e in "xy"))
    ok("formas novas no AI/BI: quem muda de forma avisa, e quem não muda não avisa", all(any(f" / {t}:" in n for n in notas) == (t in Q.EM_OUTRA_FORMA) for t in campos))
    ok("barra com meta no AI/BI: a meta continua no painel", {f["name"] for f in w["meta"]["queries"][0]["query"]["fields"]} == {x["nome"] for x in v["meta"]["colunas"]})


if __name__ == "__main__":
    casos = []
    testes(lambda n, c: casos.append(bool(c)) or print(("ok    " if c else "FALHA ") + n))
    print(f"{sum(casos)}/{len(casos)}")
    sys.exit(0 if casos and all(casos) else 1)

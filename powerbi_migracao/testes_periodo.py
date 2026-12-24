"""Período salvo no filtro de datas do original: a réplica abre nele e a homologação compara nele. Tudo fictício, sem rede.

Uso: python3 powerbi_migracao/testes_periodo.py   (também roda dentro de `migrar.py testar`)
"""
from __future__ import annotations
import copy
import csv
import json
import pathlib
import sys
import tempfile

AQUI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent / "governanca")]
import desenho as Q  # noqa: E402
import homologar as H  # noqa: E402
import leitor as L  # noqa: E402
import migrar as M  # noqa: E402

DATA = {"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": "data"}}


def _cmp(op, quando):
    return {"Comparison": {"ComparisonKind": {">": 1, ">=": 2, "<": 3, "<=": 4}[op], "Left": DATA, "Right": {"Literal": {"Value": f"datetime'{quando}'"}}}}


def objetos(*conds):
    """O jeito como o Power BI guarda o que está escolhido na segmentação de dados."""
    return {"general": [{"properties": {"filter": {"filter": {"Version": 2, "From": [{"Name": "c", "Entity": "Cal", "Type": 0}], "Where": [{"Condition": c} for c in conds]}}}}]}


def entre(de, ate, op="<="):
    return objetos({"And": {"Left": _cmp(">=", de), "Right": _cmp(op, ate)}})


JAN_FEV = entre("2026-01-01T00:00:00", "2026-03-01T00:00:00", "<")
RELATIVO = objetos({"Comparison": {"ComparisonKind": 2, "Left": DATA, "Right": {"DateSpan": {"Expression": {"Now": {}}, "TimeUnit": 5}}}})


def testar() -> list[str]:
    import testes as T
    falhas, feitos = [], []

    def ok(nome, x):
        feitos.append(nome)
        if not x:
            falhas.append("período: " + nome)

    def inv(objs, relacoes=None, oculto=False):
        vs = [T.visual_antigo("card", {"Values": [T.V]}, "Total", 0, 0, 300, 100), T.visual_antigo("slicer", {"Values": [("Cal", "data", False)]}, "Período", 540, 0, 200, 100, objs=objs),
              T.visual_antigo("donutChart", {"Category": [T.UF], "Y": [T.V]}, "Por UF", 0, 120), T.visual_antigo("tableEx", {"Values": [T.UF, T.V]}, "Tabela", 0, 400)]
        if oculto:
            c = json.loads(vs[1]["config"])
            c["singleVisual"]["display"] = {"mode": "hidden"}
            vs[1]["config"] = json.dumps(c)
        lay = T.layout(vs)
        lay["sections"][0]["config"] = json.dumps({"relationships": relacoes or []})
        return T.lido(T.arquivo(lay, T.tmsl()))

    def plano(objs, dec=None, **k):
        return Q.Plano(inv(objs, **k), dec).dic()

    def slicer(pl):
        return next(f for f in pl["fidelidade"] if f["visual"] == "Período")

    p = plano(JAN_FEV)
    e = next(iter(p["escolhas"].values()))
    ok("o fim guardado como 'antes de 01/03' vira 28/02", (e.get("de"), e.get("ate")) == ("2026-01-01", "2026-02-28"))
    ok("o fim guardado com hora fica no próprio dia", Q.periodo_de(L._selecao(entre("2026-01-01T00:00:00", "2026-02-28T23:59:59", "<"))) == ("2026-01-01", "2026-02-28"))
    ok("só 'depois de' deixa o fim aberto", Q.periodo_de(L._selecao(objetos(_cmp(">", "2026-01-31T00:00:00")))) == ("2026-02-01", None))
    ok("a nota diz o período do original", "01/01/2026 a 28/02/2026" in slicer(p)["nota"])
    todos = [d for d in p["datasets"].values()]
    ok("todas as consultas do HTML levam o período", len(todos) >= 3 and all("DATE'2026-01-01'" in d["sql_html"] for d in todos))
    ok("a pergunta em DAX leva o mesmo período", all(d["dax"] and "DATE(2026, 1, 1)" in d["dax"] and "DATE(2026, 3, 1)" in d["dax"] for d in todos))
    h = Q.html(p, {"datasets": {}, "escolhas": {}})
    ok("a tela mostra o período", '"de":"2026-01-01","ate":"2026-02-28"' in h and "e.periodo) {" in h)
    ps = [x for d in Q.aibi(p)[0]["datasets"] for x in d.get("parameters", []) if x.get("complexType") == "RANGE"]
    ok("o AI/BI abre no período", ps and all(x["defaultSelection"]["range"]["min"]["value"].startswith("2026-01-01") and x["defaultSelection"]["range"]["max"]["value"].startswith("2026-02-28") for x in ps))
    rx = Q.react(p)
    ok("o React abre no período", '"de": "2026-01-01"' in rx["client/src/pages/migrado/plano.ts"] and "e.de ?? '1900-01-01'" in rx["client/src/pages/migrado/PainelMigrado.tsx"])

    livre = plano(None)
    ok("sem período salvo, tudo continua como era", next(iter(livre["escolhas"].values())).get("de") is None and all("2026" not in d["sql_html"] for d in livre["datasets"].values()))
    ok("filtro de datas escondido também vale, como no Power BI", all("DATE'2026-01-01'" in d["sql_html"] for d in plano(JAN_FEV, oculto=True)["datasets"].values()))

    sem = plano(JAN_FEV, relacoes=[{"source": "Período", "target": "Total", "type": 3}])
    ds = {v["titulo"]: sem["datasets"][v["dataset"]] for v in sem["paginas"][0]["visuais"]}
    ok("visual que ignora o filtro no original continua com o período inteiro", "2026" not in ds["Total"]["sql_html"] and not ds["Total"]["periodos"] and "2026" not in ds["Total"]["dax"] and "2026" in ds["Por UF"]["sql_html"])

    rel = plano(RELATIVO)
    ok("período relativo não some calado: fica pendente", slicer(rel)["estado"] == Q.PENDENTE and "decisoes.yml" in slicer(rel)["nota"])
    ok("período pendente não homologa", any(i["bloqueia"] and i["resultado"] == H.REPROVADO for i in H.estrutura(inv(RELATIVO), rel)))
    dito = plano(RELATIVO, {"filtros": {"Cal[data]": {"de": "2026-01-01", "ate": "2026-02-28", "motivo": "teste"}}})
    ok("a resposta da pessoa vira o período, marcada para conferir", slicer(dito)["estado"] == Q.AGENTE and all("DATE'2026-01-01'" in d["sql_html"] for d in dito["datasets"].values()))
    torta = slicer(plano(RELATIVO, {"filtros": {"Cal[data]": {"de": "01/01/2026", "motivo": "teste"}}}))
    ok("data escrita errada fica pendente e diz o formato", torta["estado"] == Q.PENDENTE and "aaaa-mm-dd" in torta["nota"])

    dois = inv(JAN_FEV)
    outra = copy.deepcopy(dois["relatorio"]["paginas"][0])
    outra["titulo"], outra["id"] = "Outra", "s2"
    next(v for v in outra["visuais"] if v["tipo"] == "slicer")["selecao"] = None
    dois["relatorio"]["paginas"].append(outra)
    pd = Q.Plano(dois).dic()
    ok("cada página abre no seu período", ["2026" in pd["datasets"][pg["visuais"][0]["dataset"]]["sql_html"] for pg in pd["paginas"]] == [True, False])

    try:
        import duckdb  # noqa: F401
    except ImportError:
        print("período: sem o duckdb, os números não foram conferidos")
        return falhas
    with tempfile.TemporaryDirectory() as tmp:
        pasta = pathlib.Path(tmp)
        (pasta / "plano.json").write_text(json.dumps(p))
        dd = M.consultar(pasta, T.executor_de(T.banco()))
        n = p["paginas"][0]["visuais"][0]["dataset"]
        # vendas fictícias de jan e fev de 2026: 200 + 80 + 120 = 400; o total de sempre é 560
        ok("o total é o do período, não o de sempre", not dd["bloqueados"] and M._todos(dd["datasets"][n])[0][0] == 400.0)
        f = pasta / "CONFERENCIA.csv"
        ls = list(csv.DictReader(f.open(encoding="utf-8-sig"), delimiter=";"))
        ok("a planilha diz com que período ler o Power BI", ls and all("01/01/2026 a 28/02/2026" in r["filtros"] for r in ls))
        ls[0]["power_bi"] = "400"
        with f.open("w", encoding="utf-8-sig", newline="") as a:
            w = csv.DictWriter(a, ls[0].keys(), delimiter=";")
            w.writeheader()
            w.writerows(ls)
        M.modelo_csv(pasta, p, dd)
        ok("com o mesmo período, o valor anotado fica", "400" in {r["power_bi"] for r in csv.DictReader(f.open(encoding="utf-8-sig"), delimiter=";")})
        M.modelo_csv(pasta, livre, dd)
        ok("mudou o período, o valor anotado sai da planilha e fica na cópia", not any(r["power_bi"] for r in csv.DictReader(f.open(encoding="utf-8-sig"), delimiter=";")) and "400" in (pasta / "CONFERENCIA.anterior.csv").read_text(encoding="utf-8-sig"))
    print(f"período: {len(feitos) - len(falhas)}/{len(feitos)}")
    return falhas


if __name__ == "__main__":
    ruins = testar()
    print("\n".join(f"FALHA {x}" for x in ruins))
    sys.exit(bool(ruins))

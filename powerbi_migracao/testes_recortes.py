"""Casos fictícios do recortes.py, sem rede: python3 powerbi_migracao/recortes.py testar"""
from __future__ import annotations
import csv
import json
import pathlib
import re
import sys
import tempfile

AQUI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent / "governanca")]
import desenho as Q  # noqa: E402
import homologar as H  # noqa: E402
import leitor as L  # noqa: E402
import migrar as M  # noqa: E402
import recortes as R  # noqa: E402


def testar() -> list[str]:
    import testes as T
    import testes_periodo as TP
    falhas, feitos = [], []

    def ok(nome, x):
        feitos.append(nome)
        print(("ok   " if x else "FALHA") + " recortes: " + nome)
        if not x:
            falhas.append("recortes: " + nome)

    vs = [T.visual_antigo("card", {"Values": [T.V]}, "Total", 0, 0, 300, 100), T.visual_antigo("slicer", {"Values": [T.UF]}, "UF", 320, 0, 200, 100),
          T.visual_antigo("slicer", {"Values": [("Cal", "data", False)]}, "Período", 540, 0, 200, 100, objs=TP.entre("2025-01-01T00:00:00", "2026-02-28T00:00:00")),
          T.visual_antigo("donutChart", {"Category": [T.UF], "Y": [T.V]}, "Por UF", 0, 120)]
    inv = T.lido(T.arquivo(T.layout(vs), T.tmsl()))
    p = Q.Plano(inv).dic()

    # sem banco: o que se pergunta
    d = next(iter(p["datasets"].values()))
    q = R.pergunta(p, d, {"filtros": {"uf": "S\"P"}, "periodos": {}})
    ok("a pergunta leva a opção e o período do original", 'TREATAS({"S""P"}, \'Lojas\'[uf])' in q and "DATE(2025, 1, 1)" in q and Q.MARCA_RECORTE not in q)
    q = R.pergunta(p, d, {"filtros": {}, "periodos": {"data": ["2026-01-01", "2026-01-31"]}})
    ok("o mês vai inteiro, até antes do dia 1 do seguinte", ">= DATE(2026, 1, 1)" in q and "< DATE(2026, 2, 1)" in q)
    s = R.fixar(p, {"filtros": ["uf"], "periodos": ["data"], "sql": "SELECT ':uf', `:uf`, :uf, :data_de, :data_ate, x::date, :outro"}, {"filtros": {"uf": "D'Oeste"}, "periodos": {}})
    ok("o parâmetro entra fora das aspas, com o valor protegido", s == "SELECT ':uf', `:uf`, 'D''Oeste', '2025-01-01', '2026-02-28', x::date, :outro")
    ok("os meses são o primeiro, o do meio e o último, dentro do período", R.meses({"de": "2026-01-10", "ate": None}, ["2026-01-01", "2026-02-01", "2026-03-01", "2026-04-01"]) == [("2026-01-10", "2026-01-31"), ("2026-03-01", "2026-03-31"), ("2026-04-01", "2026-04-30")])
    muitos = {"escolhas": {"uf": []}, "datasets": {"a": {"filtros": ["uf"], "linhas": [[f"u{k:02d}", k] for k in range(1, 31)]}}}
    rs, fora = R.por_filtro({"escolhas": {"uf": {"rotulo": "UF"}}, "datasets": {"a": {}}}, muitos)
    ok("com opções demais, vão as que mais pesam e a menor, e o resto fica escrito", len(rs) == R.MAX_VALORES and rs[0]["filtros"]["uf"] == "u30" and rs[-1]["filtros"]["uf"] == "u01" and any("18 de 30" in x for x in fora))

    base = [H._item("V:x", "valor", "x", 1, 1, H.APROVADO, True)]
    bom = {"id": "uf=SP", "nome": "UF: SP", "iguais": 3, "diferentes": 0, "consultas": 2, "exemplo": None}
    mau = {**bom, "iguais": 2, "diferentes": 1, "exemplo": {"rotulo": "V", "chave": [], "databricks": 5, "power_bi": 6}}
    ok("recorte igual entra aprovado", H.parecer(base + H.itens_recortes([bom], [], base)) == H.HOMOLOGADO)
    its = H.itens_recortes([mau], [], base)
    ok("recorte diferente reprova, mesmo com a tela inicial igual, e diz que é o filtro", H.parecer(base + its) == H.REPROVADO_P and its[0]["diagnostico"]["causa"] == "filtro aplicado diferente")
    ok("recorte não conferido aparece e não vira aprovado", [(i["resultado"], i["bloqueia"]) for i in H.itens_recortes([], ["meses"], base)] == [(H.NAO_CONFERIDO, False)])

    try:
        import duckdb  # noqa: F401
    except ImportError:
        print("recortes: sem o duckdb, os números não foram conferidos")
        return falhas
    with tempfile.TemporaryDirectory() as tmp:
        pasta = pathlib.Path(tmp)
        (pasta / "plano.json").write_text(json.dumps(p))
        (pasta / "inventario.json").write_text(json.dumps(inv, default=str))
        roda = T.executor_de(T.banco())
        M.consultar(pasta, roda)
        so, dd, rs, fora = R.todos(pasta)
        ok("cada opção do filtro sai sem consulta nova", {r["id"] for r in rs} == {"uf=SP", "uf=RJ"} and any("ainda não consultados" in x for x in fora))
        res = R.consultar(pasta, roda)
        ids = [r["id"] for r in res["recortes"]]
        ok("um mês por vez e uma combinação", not res["fora"] and "data=2025-01-01..2025-01-31" in ids and "data=2026-02-01..2026-02-28" in ids and any("+" in i for i in ids))
        cartao = p["paginas"][0]["visuais"][0]["dataset"]
        val = {r["id"]: r["datasets"][cartao][0][0] for r in res["recortes"] if cartao in r["datasets"]}
        ok("o número do mês é o do mês", val["data=2025-01-01..2025-01-31"] == 100.0 and val["data=2026-02-01..2026-02-28"] == 120.0)
        # o Power BI de mentira responde o que o Databricks tem para a mesma pergunta
        so, dd, rs, _ = R.todos(pasta)
        rot = {R.pergunta(so, so["datasets"][n], r): ls for r in rs for n, ls in r["datasets"].items()}
        ok("cada recorte faz uma pergunta diferente", len(rot) == sum(len(r["datasets"]) for r in rs))
        certo = lambda q: [{f"c{i}": x for i, x in enumerate(ln)} for ln in rot[q]]       # noqa: E731
        cs, fora = R.comparar(pasta, certo)
        ok("tudo igual: todos os recortes conferidos", len(cs) >= 5 and all(c["iguais"] and not c["diferentes"] for c in cs) and not fora)

        def torto(q):
            return [{k: x + 1 if isinstance(x, float) and '"RJ"' in q else x for k, x in ln.items()} for ln in certo(q)]
        ruim = [c for c in R.comparar(pasta, torto)[0] if c["diferentes"]]
        ok("erro que só aparece com um filtro é achado", ruim and all("RJ" in c["nome"] for c in ruim))
        vazio = R.comparar(pasta, lambda q: [])
        ok("Power BI vazio com número do nosso lado é diferença", vazio[0] and all(c["diferentes"] for c in vazio[0]))

        def recusa(_):
            raise L.Erro("recusado")
        cs, fora = R.comparar(pasta, recusa)
        ok("Power BI que recusa não conta como igual", not cs and any("recusado" in x for x in fora))
        cheio, R.MAX_PERGUNTAS = R.MAX_PERGUNTAS, 1
        cs, fora = R.comparar(pasta, certo)
        R.MAX_PERGUNTAS = cheio
        ok("o que passou do limite de perguntas fica escrito", len(cs) == 1 and any("acima do limite" in x for x in fora))
        nada = {**json.loads((pasta / R.ARQUIVO).read_text()), "recortes": [{"id": "z", "filtros": {}, "periodos": {"data": ["2025-06-01", "2025-06-30"]}, "datasets": {cartao: [[None]]}}]}
        guarda = (pasta / R.ARQUIVO).read_text()
        (pasta / R.ARQUIVO).write_text(json.dumps(nada))
        cs, fora = R.comparar(pasta, lambda q: [{"c": None}] if "DATE(2025, 6, 1)" in q else certo(q))
        ok("recorte vazio dos dois lados não prova nada", not any(c["id"] == "z" for c in cs) and any("não prova nada" in x for x in fora))
        (pasta / R.ARQUIVO).write_text(guarda)
        # pelo arquivo
        cs, fora = R.comparar(pasta)
        ok("sem link e sem anotação, nada conta como conferido", not cs and any("RECORTES.csv" in x for x in fora))
        f = pasta / "RECORTES.csv"
        ls = list(csv.DictReader(f.open(encoding="utf-8-sig"), delimiter=";"))
        ok("a planilha diz os filtros de cada recorte", ls and all(re.search(r"UF: ", r["recorte"]) and "Período: " in r["recorte"] for r in ls))
        ls[0]["power_bi"], ls[1]["power_bi"] = ls[0]["databricks"], "1"
        with f.open("w", encoding="utf-8-sig", newline="") as a:
            w = csv.DictWriter(a, ls[0].keys(), delimiter=";")
            w.writeheader()
            w.writerows(ls)
        R.planilha(pasta)
        cs, _ = R.comparar(pasta)
        ok("o anotado à mão continua e é comparado", sum(c["iguais"] for c in cs) == 1 and sum(c["diferentes"] for c in cs) == 1)
        # parecer inteiro
        todas = {**rot, **{d["dax"]: M._todos(dd["datasets"][n]) for n, d in so["datasets"].items()}}
        uc = lambda o: {"comentario": "", "colunas": {}}       # noqa: E731
        pbi = lambda q, m=0: [{f"c{i}": x + m if isinstance(x, float) and '"RJ"' in q else x for i, x in enumerate(ln)} for ln in todas[q]]       # noqa: E731
        par, its = M.homologar_pasta(pasta, pbi, uc)          # sem a foto do original, o melhor parecer é o com ressalvas
        so_layout = all(i["resultado"] != H.REPROVADO for i in its) and any(i["categoria"] == "recorte" and i["resultado"] == H.APROVADO for i in its)
        ok("homologação: tela inicial e recortes iguais passam, e a única ressalva é a foto que falta", par == H.RESSALVAS and so_layout and "## Recortes" in (pasta / "HOMOLOGACAO.md").read_text())
        ok("homologação: um filtro errado reprova", M.homologar_pasta(pasta, lambda q: pbi(q, 1), uc)[0] == H.REPROVADO_P)
        x = json.loads((pasta / "dados.json").read_text())
        (pasta / "dados.json").write_text(json.dumps({**x, "gerado_em": "01/01/2020 00:00"}))
        ok("recorte de outra consulta não vale", any("consulta anterior" in f for f in R.todos(pasta)[3]) and not any(r["periodos"] for r in R.todos(pasta)[2]))
    print(f"recortes: {len(feitos) - len(falhas)}/{len(feitos)}")
    return falhas


if __name__ == "__main__":
    sys.exit(1 if testar() else 0)

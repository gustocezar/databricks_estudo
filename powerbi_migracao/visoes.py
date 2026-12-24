"""Grupos e indicadores (bookmarks) do Power BI: onde cada visual fica de verdade, o que abre escondido e o que só um botão mostra.

Dentro de um grupo, a posição do visual é contada a partir do grupo, e grupo escondido esconde tudo o que está nele. O relatório troca de conteúdo no
mesmo lugar com botões que aplicam um bookmark; aqui, o que só aparece assim ganha uma página própria ("Vendas · Por produto"), uma por bookmark,
e só as necessárias para nenhum visual com dado ficar de fora."""
from __future__ import annotations


def _ancestrais(pai, grupos):
    vistos = set()
    while pai in grupos and pai not in vistos:
        vistos.add(pai)
        yield pai, grupos[pai]
        pai = grupos[pai].get("pai")


def _estado(bookmark: dict, pid: str) -> tuple[dict, dict] | None:
    """({visual: escondido}, {grupo: escondido}) que o bookmark aplica nesta página. None quando ele não mexe no que aparece."""
    op = bookmark.get("options") or {}
    sec = ((bookmark.get("explorationState") or {}).get("sections") or {}).get(pid)
    if not sec or op.get("suppressDisplay"):
        return None
    alvo = set(op.get("targetVisualNames") or []) if op.get("applyOnlyToTargetVisuals") else None
    vis = {k: (((v or {}).get("singleVisual") or {}).get("display") or {}).get("mode") == "hidden" for k, v in (sec.get("visualContainers") or {}).items()}
    gru = {}

    def anda(gs):
        for k, g in (gs or {}).items():
            gru[k] = bool(g.get("isHidden"))
            anda(g.get("children"))
    anda(sec.get("visualContainerGroups"))
    fica = lambda d: {k: x for k, x in d.items() if alvo is None or k in alvo}        # noqa: E731
    return fica(vis), fica(gru)


def _com_dado(v) -> bool:
    return any(v["papeis"].values())


FILTROS = ("slicer", "advancedSlicerVisual", "listSlicer", "textSlicer")


def _cobre(a, b) -> bool:
    """a fica por cima de mais da metade de b? No original, o que o bookmark abre tapa o que estava ali."""
    w = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
    h = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
    return w > 0 and h > 0 and w * h * 2 > b["w"] * b["h"]


def montar(pagina: dict, pais: dict, grupos: dict, bookmarks: list[dict]) -> list[dict]:
    """A página como ela abre, e depois uma página por visão. pais: {visual: grupo}; grupos: {id: {x, y, pai, oculto}}."""
    vs = pagina["visuais"]
    proprio = {v["id"]: v["oculto"] for v in vs}

    def aparece(vid, vis, gru):
        return not vis.get(vid, proprio[vid]) and not any(gru.get(g, d["oculto"]) for g, d in _ancestrais(pais.get(vid), grupos))
    for v in vs:
        for _, g in _ancestrais(pais.get(v["id"]), grupos):
            v["x"], v["y"] = v["x"] + g["x"], v["y"] + g["y"]
        v["oculto"] = not aparece(v["id"], {}, {})
    falta = {v["id"] for v in vs if v["oculto"] and _com_dado(v)}
    if not falta or pagina.get("dica"):
        return [pagina]
    opcoes = []
    for b in bookmarks:
        e = _estado(b, pagina["id"])
        if e:
            opcoes.append((b, {v["id"] for v in vs if aparece(v["id"], *e)}))
    saida, ja, nomes = [pagina], {v["id"] for v in vs if not v["oculto"]}, set()
    while falta and opcoes:
        b, mostra = max(opcoes, key=lambda o: len(o[1] & falta))
        if not mostra & falta:
            break
        nome = base = b.get("displayName") or "outra visão"
        k = 2
        while nome in nomes:
            nome, k = f"{base} ({k})", k + 1
        nomes.add(nome)
        novos = [v for v in vs if v["id"] in mostra - ja]
        mostra = {v["id"] for v in vs if v["id"] in mostra and (v["id"] not in ja or v["tipo"] in FILTROS or not any(_cobre(n, v) for n in novos))}
        nova = {**pagina, "id": f"{pagina['id']}~{len(saida)}", "titulo": f"{pagina['titulo']} · {nome}", "visao": nome, "visuais": [{**v, "oculto": False, "repetido": v["id"] in ja} for v in vs if v["id"] in mostra]}
        nova["visuais"] += [{**v, "oculto": True, "repetido": True} for v in vs if v["id"] not in mostra and v["tipo"] in FILTROS and v.get("selecao")]      # escondido, mas filtra
        if not (b.get("options") or {}).get("suppressData"):
            nova["visao_filtra"] = True
        for v in vs:
            if v["id"] in mostra & falta:
                v["mostrado_em"] = nova["titulo"]
        saida.append(nova)
        falta -= mostra
        ja |= mostra
    return saida


def avisos(paginas: list[dict]) -> list[str]:
    vs = [p for p in paginas if p.get("visao")]
    out = [f"{len(vs)} página(s) criada(s) para o que só aparece por um botão (bookmark): {', '.join(p['titulo'] for p in vs[:6])}{' e outras' if len(vs) > 6 else ''}."] if vs else []
    f = [p["titulo"] for p in vs if p.get("visao_filtra")]
    return out + ([f"O bookmark também pode guardar filtros, que não são aplicados: confira {', '.join(f[:6])}."] if f else [])


def testes(ok) -> None:
    import json

    import assessment as A
    import desenho as Q
    import leitor as L
    import testes as T

    def vis(n, y=0, oculto=False, pai=None, x=10, objs=None):
        return {"name": n, "position": {"x": x, "y": y, "width": 100, "height": 50}, **({"isHidden": True} if oculto else {}), **({"parentGroupName": pai} if pai else {}),
                "visual": {"visualType": "barChart", "objects": objs or {}, "visualContainerObjects": {"title": [{"properties": {"text": {"expr": {"Literal": {"Value": f"'{n}'"}}}}}]},
                           "query": {"queryState": {"Category": {"projections": [{"field": {"Column": {"Expression": {"SourceRef": {"Entity": "Lojas"}}, "Property": "uf"}}, "queryRef": "a"}]},
                                                    "Y": {"projections": [{"field": {"Measure": {"Expression": {"SourceRef": {"Entity": "Vendas"}}, "Property": "V"}}, "queryRef": "b"}]}}}}}

    def grupo(n, x, y, oculto=False, pai=None):
        return {"name": n, "position": {"x": x, "y": y, "width": 500, "height": 500}, "visualGroup": {"displayName": n}, **({"isHidden": True} if oculto else {}), **({"parentGroupName": pai} if pai else {})}

    def marca(nome, visuais=None, grupos=None, alvo=None, **op):
        return {"displayName": nome, "name": nome, "options": {"suppressData": True, **({"applyOnlyToTargetVisuals": True, "targetVisualNames": alvo} if alvo else {}), **op},
                "explorationState": {"sections": {"p": {"visualContainers": {k: {"singleVisual": {"display": {"mode": "hidden"}} if h else {}} for k, h in (visuais or {}).items()}, "visualContainerGroups": grupos or {}}}}}

    def ler(vs, bs=()):
        return L.ler_pbir({"pages/p/page.json": json.dumps({"displayName": "Vendas"}), **{f"pages/p/visuals/{v['name']}/visual.json": json.dumps(v) for v in vs},
                           **{f"bookmarks/{k}.bookmark.json": json.dumps(b) for k, b in enumerate(bs)}})["paginas"]
    pg = ler([grupo("fora", 100, 200), grupo("dentro", 30, 40, pai="fora"), vis("A", pai="dentro"), vis("B")])
    pos = {v["id"]: (v["x"], v["y"]) for v in pg[0]["visuais"]}
    ok("grupos: a posição do visual soma a dos grupos em que ele está", pos == {"A": (140, 240), "B": (10, 0)})
    base = [grupo("g1", 0, 0), grupo("g2", 0, 0, oculto=True), grupo("g3", 0, 0, pai="g2"), vis("A", pai="g1"), vis("B", pai="g3"), vis("C", oculto=True), vis("D", y=90)]
    pg = ler(base)
    ok("grupos: grupo escondido esconde o que está dentro, até em grupo de grupo", {v["id"] for v in pg[0]["visuais"] if v["oculto"]} == {"B", "C"} and len(pg) == 1)
    troca = marca("Produto", {"A": False, "B": False}, {"g1": {"isHidden": True}, "g2": {"children": {"g3": {}}}}, alvo=["g1", "g2", "g3", "A", "B"])
    pg = ler(base, [marca("Nada", {"D": False}), troca, marca("Igual", {"B": False}, {"g2": {}})])
    v2 = {v["id"]: v for v in pg[1]["visuais"]} if len(pg) > 1 else {}
    ok("visões: o bookmark que mostra o escondido vira uma página, e só uma", [p["titulo"] for p in pg] == ["Vendas", "Vendas · Produto"])
    ok("visões: a página nova traz o que aparece nela e tira o que o bookmark esconde", set(v2) == {"B", "D"} and not v2["B"]["repetido"] and v2["D"]["repetido"])
    tapa = ler([vis("A"), vis("D", y=90), vis("J", oculto=True)], [marca("Abrir", {"J": False})])
    ok("visões: o que abre por cima tira o que ele tapa, e deixa o resto", {v["id"] for v in tapa[1]["visuais"]} == {"J", "D"})
    sem_alvo = marca("Produto", {"C": False, "B": False}, {"g2": {}}, alvo=["g2"])
    ok("visões: o estado de quem não é alvo do bookmark não vale", {v["id"] for v in ler(base, [sem_alvo])[1]["visuais"]} == {"B", "D"})
    ok("visões: bookmark que não mexe no que aparece não vira página", len(ler(base, [{**troca, "options": {**troca["options"], "suppressDisplay": True}}])) == 1)
    ok("visões: bookmark que guarda filtro é avisado", any("filtros" in a for a in avisos(ler(base, [{**troca, "options": {"suppressData": False}}]))) and not any("filtros" in a for a in avisos(pg)))
    modelo = T.lido(T.arquivo(T.layout([]), T.tmsl()))["modelo"]
    inv = {"nome": "r", "modelo": modelo, "relatorio": {"paginas": pg, "filtros": []}, "avisos": []}
    plano = Q.Plano(inv).dic()
    fid = {(f["pagina"], f["visual"]): f for f in plano["fidelidade"]}
    ok("visões: o visual repetido não conta duas vezes, e o escondido diz em que página está", ("Vendas · Produto", "D") not in fid and fid[("Vendas · Produto", "B")]["estado"] == Q.IGUAL
       and "Vendas · Produto" in fid[("Vendas", "B")]["nota"] and fid[("Vendas", "C")]["nota"] == "está oculto no original")
    ok("visões: a página criada não repete consulta que já existe", sum(len(p["visuais"]) for p in plano["paginas"]) == 4 and len(plano["datasets"]) == 2)
    sem = {**inv, "relatorio": {"paginas": ler(base), "filtros": []}}
    ok("visões: o assessment e a baseline contam o Power BI, não as páginas criadas", A.assinatura(inv)["relatorio"] == A.assinatura(sem)["relatorio"] and A.avaliar(inv)["relatório"] == A.avaliar(sem)["relatório"])
    med = lambda n, e="Vendas": {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": e}}, "Property": n}}}              # noqa: E731
    txt = lambda s: {"expr": {"Literal": {"Value": s}}}                                                                       # noqa: E731
    o = lambda i, **p: {"selector": {"id": i}, "properties": p}                                                              # noqa: E731
    objs = {"referenceLabel": [o("a", value=med("Receita")), o("b", value=med("Parte")), o("c", value=med("Sumiu"))], "referenceLabelTitle": [o("a", titleText=txt("'Total pago:'"))],
            "referenceLabelValue": [o("b", show=txt("false"))], "dataPoint": [{"properties": {"fill": med("Cor")}}]}
    cart = {"nome": "r", "modelo": modelo, "avisos": [], "relatorio": L.ler_layout(T.layout([T.visual_antigo("cardVisual", {"Data": [T.V]}, "C", objs=objs)]))}
    pc = Q.Plano(cart).dic()
    cols = pc["paginas"][0]["visuais"][0]["colunas"]
    ok("cartão: o rótulo de apoio vai junto, com o título dele, e o desligado não vai", [(c["papel"], c["rotulo"]) for c in cols] == [("valor", "V"), ("apoio", "Total pago")])
    ok("cartão: o que não foi migrado é dito pelo nome, e ele não sai como igual", pc["fidelidade"][0]["estado"] == Q.TROCADO and pc["fidelidade"][0]["nota"].endswith(": Parte, Sumiu, Cor"))
    painel, _, notas = Q.aibi(pc)
    ok("cartão: no AI/BI ele continua contador, e a nota diz que o apoio ficou de fora", '"widgetType": "counter"' in json.dumps(painel) and any("Total pago" in n for n in notas))
    data = [{"campo": {"t": "col", "tabela": "Cal", "nome": "data"}, "parametro": "data", "periodo": True}, {"campo": {"t": "col", "tabela": "Lojas", "nome": "uf"}, "parametro": "uf"}]
    import dax as X
    sql = X.traduzir_visual(modelo, [], [{"t": "med", "tabela": "Vendas", "nome": "V"}], escolhas=data, modo="html")["sql"]
    ok("filtro de data antes dos outros não troca a coluna do filtro", "s.f1 AS filtro_1" in sql and "s.f0" not in sql)
    lay = T.layout([T.visual_antigo("barChart", {"Category": [T.UF], "Y": [T.V]}, "L", 5, 5)])
    c = json.loads(lay["sections"][0]["visualContainers"][0]["config"])
    c["parentGroupName"] = "g"
    lay["sections"][0]["visualContainers"][0]["config"] = json.dumps(c)
    lay["sections"][0]["visualContainers"].append({"x": 50, "y": 60, "config": json.dumps({"name": "g", "singleVisualGroup": {"displayName": "g", "isHidden": True}})})
    lay["config"] = json.dumps({"bookmarks": [{"displayName": "Pasta", "children": [{**marca("Ver", {"L": False}, {"g": {}}), "explorationState": {"sections": {"s1": {"visualContainers": {"L": {}}, "visualContainerGroups": {"g": {}}}}}}]}]})
    pg = L.ler_layout(lay)["paginas"]
    ok("grupos e visões: também no formato antigo do relatório", [p["titulo"] for p in pg] == ["Vendas", "Vendas · Ver"] and (pg[1]["visuais"][0]["x"], pg[1]["visuais"][0]["y"]) == (55, 65))


def testar() -> int:
    cs = []
    testes(lambda n, c: cs.append(bool(c)) or print(f"{'ok   ' if c else 'FALHA'} {n}"))
    print(f"{sum(cs)} de {len(cs)} testes das visões passaram")
    return 0 if all(cs) else 1


if __name__ == "__main__":
    import sys
    sys.exit(testar() if sys.argv[1:] == ["testar"] else (print("uso: visoes.py testar (o comando é `migrar.py tudo` ou `migrar.py lote`)") or 2))

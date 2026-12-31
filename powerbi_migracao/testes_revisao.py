"""Casos da revisão independente de 25/12/2026, com dado fictício e sem rede: python3 powerbi_migracao/testes_revisao.py
Cada um é uma entrada errada que a conferência aprovava. Também rodam dentro de `migrar.py testar`."""
from __future__ import annotations
import copy
import csv
import json
import pathlib
import sys
import tempfile

AQUI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent / "governanca")]
import conferir_layout as C  # noqa: E402
import dax as X  # noqa: E402
import desenho as Q  # noqa: E402
import homologar as H  # noqa: E402
import migrar as M  # noqa: E402
import recortes as R  # noqa: E402

DEC = {"medidas": {"Rk": {"dax": "[V]", "motivo": "t"}}, "visuais": {"Vendas/Topo": {"limite": 1, "motivo": "t"}}}
UC = lambda o: {"comentario": "", "colunas": {}}      # noqa: E731


def testar() -> list[str]:
    import testes as T
    falhas, feitos = [], []

    def ok(nome, x):
        feitos.append(nome)
        print(("ok   " if x else "FALHA") + " revisão: " + nome)
        if not x:
            falhas.append("revisão: " + nome)
    recusa = lambda *a: T.erro(M.numero, *a)      # noqa: E731
    base = T.lido(T.arquivo(T.layout(T.visuais_teste()), T.tmsl()))

    # ---- número digitado
    ok("número abreviado é recusado e a mensagem ensina o que fazer", all("abreviado" in recusa(x) and "passe o mouse" in recusa(x) for x in ("R$ 34,30 Mi", "5 mil", "1,2 bi", "3K", "2M")))
    ok("número mal digitado é recusado com a explicação, sem derrubar o comando", all("não entendi" in recusa(x) for x in ("100-50", "1,2,3", "--10", "1,234.56", "abc", "12 dias")))
    ok("negativo com sinal, com menos tipográfico e entre parênteses", [M.numero(x)[0] for x in ("-1.234,5", "\u221210", "(1.234,50)", "R$ -5")] == [-1234.5, -10.0, -1234.5, -5.0])

    # ---- linha repetida
    d1, d0 = {"chaves": 1, "colunas": ["uf", "v"], "rotulos": ["uf", "V"]}, {"chaves": 0, "colunas": ["v"], "rotulos": ["V"]}
    iguais = lambda *a: [x["igual"] for x in M.lado_a_lado("ds", *a)]      # noqa: E731
    r = M.lado_a_lado("ds", d1, [["SP", 999.0], ["SP", 420.0]], [{"uf": "SP", "v": 420.0}])
    ok("linha repetida no Databricks reprova, mesmo com a última igual", [(x["igual"], x["databricks"], x["power_bi"]) for x in r] == [(False, "2 linhas", "1 linha")])
    ok("linha repetida no Power BI e cartão com duas linhas reprovam", iguais(d1, [["SP", 420.0]], [{"uf": "SP", "v": 1.0}, {"uf": "SP", "v": 420.0}]) == [False] and iguais(d0, [[9.0], [560.0]], [{"v": 560.0}]) == [False])
    ok("dois horários do mesmo dia são dois pontos", not all(iguais(d1, [["2026-01-01T08:00:00", 100.0], ["2026-01-01T18:00:00", 420.0]], [{"d": "2026-01-01T00:00:00", "v": 420.0}])))
    horas = [["2026-01-01T08:00:00", 100.0], ["2026-01-01T18:00:00", 420.0]]
    ok("os mesmos horários nos dois lados são iguais", iguais(d1, horas, [{"d": x, "v": v} for x, v in horas]) == [True, True])
    ok("o mesmo dia escrito de outro jeito continua igual", all(iguais(d1, [[x, 1.0]], [{"d": "2026-01-01T00:00:00", "v": 1.0}]) == [True] for x in ("2026-01-01", "2026-01-01 00:00:00", "2026-01-01T00:00:00.000Z")))
    ok("o diagnóstico aponta a linha repetida", H.diagnosticar(r, {})["causa"] == "linhas duplicadas na junção" and "SP tem 2 linhas" in H.diagnosticar(r, {})["evidencia"])

    # ---- pelo arquivo, nenhum visual fica de fora
    with tempfile.TemporaryDirectory() as tmp:
        pasta = pathlib.Path(tmp)
        inv = copy.deepcopy(base)
        soma = {"id": "v_soma", "tipo": "clusteredColumnChart", "x": 10, "y": 500, "w": 400, "h": 200, "z": 10, "titulo": "Soma sem medida", "subtitulo": None, "oculto": False, "texto": [],
                "papeis": {"Category": [{"t": "col", "tabela": "Lojas", "nome": "uf"}], "Y": [{"t": "agg", "tabela": "Vendas", "nome": "valor", "func": "SUM"}]},
                "filtros": [], "ordem": [], "rotulos": [], "apoio": [], "estilo": {}}
        inv["relatorio"]["paginas"][0]["visuais"] += [soma, {**copy.deepcopy(soma), "id": "v_soma2", "y": 750}]
        M.gerar(copy.deepcopy(inv), pasta, DEC)
        (pasta / "inventario.json").write_text(json.dumps(inv, default=str), encoding="utf-8")
        plano = json.loads((pasta / "plano.json").read_text(encoding="utf-8"))

        def dados(muda=None):
            ds = {n: {"filtros": d["filtros"], "colunas": d["colunas"], "linhas": [[X.TODOS] * len(d["filtros"]) + ["SP"] * d["chaves"] + [560.0] * (len(d["colunas"]) - d["chaves"])]} for n, d in plano["datasets"].items()}
            if muda:
                muda(ds)
            x = {"gerado_em": "25/12/2026 10:00", "datasets": ds, "escolhas": {}, "bloqueados": {}}
            (pasta / "dados.json").write_text(json.dumps(x), encoding="utf-8")
            (pasta / "CONFERENCIA.csv").unlink(missing_ok=True)
            M.modelo_csv(pasta, plano, x)
            return x

        def digita(f):
            with (pasta / "CONFERENCIA.csv").open(encoding="utf-8-sig", newline="") as a:
                ls = list(csv.DictReader(a, delimiter=";"))
            for x in ls:
                x["power_bi"] = f(x)
            with (pasta / "CONFERENCIA.csv").open("w", encoding="utf-8-sig", newline="") as a:
                w = csv.DictWriter(a, list(ls[0]), delimiter=";")
                w.writeheader()
                w.writerows(ls)
            return ls
        parecer = lambda: M.homologar_pasta(pasta, None, UC)[0]      # noqa: E731
        x = dados()
        ls = M.linhas_da_planilha(plano, x)
        dos_visuais = {(v[k], c["nome"]) for p in plano["paginas"] for v in p["visuais"] for k in ("dataset", "total") if v.get(k) for c in v["colunas"]
                       if c["nome"] in plano["datasets"][v[k]]["colunas"][plano["datasets"][v[k]]["chaves"]:]}
        ok("todo valor de todo visual tem o que conferir, também o que não usa medida", dos_visuais and {(r["dataset"], r["coluna"]) for r in ls} == dos_visuais)
        ok("dois visuais com o mesmo título não se confundem na planilha", len({(r["pagina"], r["visual"], r["valor"]) for r in ls}) == len(ls) and any(r["visual"] == "Soma sem medida (2)" for r in ls))
        digita(lambda r: "560")
        ok("tudo digitado e igual homologa", parecer() == H.HOMOLOGADO)
        digita(lambda r: "" if r["visual"].startswith("Soma sem medida") else "560")
        ok("gráfico sem valor digitado não homologa", parecer() == H.NAO_CONCLUSIVO)
        grafico = next(r["dataset"] for r in ls if r["visual"] == "Soma sem medida")

        def torto(ds):
            ds[grafico]["linhas"][0][-1] = -999999.0
        dados()
        ls = digita(lambda r: "560")

        def guarda(xs):
            with (pasta / "CONFERENCIA.csv").open("w", encoding="utf-8-sig", newline="") as a:
                w = csv.DictWriter(a, list(ls[0]), delimiter=";")
                w.writeheader()
                w.writerows(xs)
            return M.comparar(pasta)[1]
        faltas = [(guarda([r for r in ls if r is not x]), parecer()) for x in ls]
        ok("apagar qualquer linha da planilha impede a homologação e diz qual", all(len(f) == 1 and "não está no CONFERENCIA.csv" in f[0] and p == H.NAO_CONCLUSIVO for f, p in faltas))
        ok("linha que não é da última consulta também impede", any("não é da última consulta" in x for x in guarda([*ls, {**ls[0], "valor": "Outra"}])) and parecer() == H.NAO_CONCLUSIVO)
        guarda([{**r, "databricks": "1", "power_bi": "1"} for r in ls])
        ok("vale o número consultado, e não o que está escrito na planilha", parecer() == H.REPROVADO_P)
        dados(torto)
        digita(lambda r: "560")
        ok("gráfico com o número errado reprova", parecer() == H.REPROVADO_P)
        dados(lambda ds: ds[grafico]["linhas"].insert(0, [*ds[grafico]["linhas"][0][:-1], 1.0]))
        digita(lambda r: r["databricks"])
        ok("linha repetida reprova também pelo arquivo", parecer() == H.REPROVADO_P)
        dados(lambda ds: ds[grafico]["linhas"][0].__setitem__(-1, None))
        digita(lambda r: r["databricks"])
        vazio = parecer()
        digita(lambda r: r["databricks"] or "Vazio")
        dois = parecer()
        digita(lambda r: r["databricks"] or "12")
        ok("sem número no Databricks: pede para olhar; vazio nos dois lados é igual; número só no Power BI reprova", (vazio, dois, parecer()) == (H.NAO_CONCLUSIVO, H.HOMOLOGADO, H.REPROVADO_P))
        dados()
        digita(lambda r: "34,30 Mi")
        ok("a recusa diz a planilha e a linha", "CONFERENCIA.csv, Vendas/" in T.erro(M.comparar, pasta))

        # ---- recortes, à mão
        com_filtro = next(n for n, d in plano["datasets"].items() if d["filtros"] and not d["chaves"] and not d.get("subtotal"))
        x = dados(lambda ds: ds[com_filtro]["linhas"].append(["SP" if i == 0 else X.TODOS for i in range(len(plano["datasets"][com_filtro]["filtros"]))] + [77.0] * len(plano["datasets"][com_filtro]["colunas"])))
        x["escolhas"] = {plano["datasets"][com_filtro]["filtros"][0]: [X.TODOS, "SP"]}
        (pasta / "dados.json").write_text(json.dumps(x), encoding="utf-8")
        R.planilha(pasta)
        f = pasta / "RECORTES.csv"
        limpo = f.read_text(encoding="utf-8-sig")
        f.write_text(limpo.replace(";77;", ";77;abc"), encoding="utf-8")
        ok("recorte mal digitado é recusado e diz qual", "RECORTES.csv" in T.erro(R.comparar, pasta))
        f.write_text(limpo.replace(";77;", ";77;77"), encoding="utf-8")
        bom = R.comparar(pasta)[0]
        f.write_text(limpo.replace(";77;", ";77;vazio"), encoding="utf-8")
        ok("recorte vazio no Power BI reprova, sem derrubar o comando", not T.erro(R.comparar, pasta) and any(c["diferentes"] for c in R.comparar(pasta)[0]))
        f.write_text(limpo.replace(";77;", ";77;77"), encoding="utf-8")
        x["datasets"][com_filtro]["linhas"].append(x["datasets"][com_filtro]["linhas"][-1])
        (pasta / "dados.json").write_text(json.dumps(x), encoding="utf-8")
        ok("recorte com o cartão em duas linhas reprova", bom and not bom[0]["diferentes"] and any(c["diferentes"] for c in R.comparar(pasta)[0]))
        ok("o painel vai para a publicação num arquivo, sem depender do terminal", json.loads(pathlib.Path(M._pedido_do_painel(pasta)).read_text(encoding="utf-8"))["serialized_dashboard"] == (pasta / "aibi/painel.lvdash.json").read_text(encoding="utf-8"))

    # ---- dado pessoal
    inv = copy.deepcopy(base)
    cols, meds = inv["modelo"]["tabelas"]["Lojas"]["colunas"], inv["modelo"]["tabelas"]["Vendas"]["medidas"]
    cols["cpf"] = {"tipo": "string", "formato": None, "fonte": "cpf", "dax": None, "chave": False, "ordenar_por": None, "oculta": False, "descricao": ""}
    for n, f in (("Detalhe", "SELECTEDVALUE(Lojas[cpf])"), ("Indireta", "[Detalhe]"), ("Pessoas", "DISTINCTCOUNT(Lojas[cpf])"), ("Com documento", 'CALCULATE([V], Lojas[cpf] <> "")')):
        meds[n] = {"dax": f, "formato": None, "descricao": "", "oculta": False}

    def leva(nome, v):
        """O valor chega ao HTML? Use valor de 4 dígitos ou mais: a página leva a hora em que foi gerada, e "37" casa com 19:37."""
        i = copy.deepcopy(inv)
        i["relatorio"]["paginas"][0]["visuais"] = [{"id": "c", "tipo": "card", "x": 0, "y": 0, "w": 200, "h": 100, "z": 1, "titulo": "C", "subtitulo": None, "oculto": False, "texto": [],
                                                    "papeis": {"Values": [{"t": "med", "tabela": "Vendas", "nome": nome}]}, "filtros": [], "ordem": [], "rotulos": [], "apoio": [], "estilo": {}}]
        with tempfile.TemporaryDirectory() as t:
            p = pathlib.Path(t)
            M.gerar(i, p, {})
            cs = next(iter(json.loads((p / "plano.json").read_text(encoding="utf-8"))["datasets"].values()))
            M.consultar(p, lambda s: ("SUCCEEDED", "", [{**{f"filtro_{k + 1}": X.TODOS for k in range(len(cs["filtros"]))}, **{c: v for c in cs["colunas"]}}]))
            return v in (p / "html/relatorio.html").read_text(encoding="utf-8")
    ok("CPF dentro de uma medida de outro nome não vai ao HTML, nem por outra medida", not leva("Detalhe", "123.456.789-00") and not leva("Indireta", "123.456.789-00"))
    ok("CPF guardado como número também não vai", not leva("Detalhe", "12345678901"))
    ok("contagem de pessoas e valor filtrado por documento continuam indo", leva("Pessoas", "1234") and leva("Com documento", "34300000"))
    novo = lambda tp, **k: {**cols["cpf"], "tipo": tp, "fonte": None, **k}      # noqa: E731
    cols.update(cod_doc=novo("string", dax="Lojas[cpf]"), de_novo=novo("string", dax="UPPER('Lojas'[cod_doc])"), Doc=novo("string", fonte="cpf"), Chave=novo("string", fonte="Chave"), cliente_id=novo("int64", fonte="cliente_id"))
    inv["modelo"]["tabelas"]["Lojas"]["origem"]["renomes"] = {"Chave": "cpf"}
    for n, f in (("Calculada", "SELECTEDVALUE(Lojas[cod_doc])"), ("Duas voltas", "MAX(Lojas[de_novo])"), ("Renomeada", "MAX(Lojas[Chave])"), ("Codigo", "MAX(Lojas[cliente_id])"), ("Aninhada", "MAXX(FILTER(Lojas, Lojas[id] > 0), Lojas[cliente_id])"),
                 ("Variavel", "VAR x = MAX(Lojas[cliente_id]) RETURN x + 0"), ("Quantos", "COUNTROWS(VALUES(Lojas[cliente_id]))"), ("Por pessoa", "SUMX(VALUES(Lojas[cliente_id]), [V])"), ("Tem um", "IF(HASONEVALUE(Lojas[cliente_id]), [V], 0)")):
        meds[n] = {"dax": f, "formato": None, "descricao": "", "oculta": False}
    ok("CPF por coluna calculada, também em duas voltas, e por coluna renomeada na carga não vai", not any(leva(n, "123.456.789-00") for n in ("Calculada", "Duas voltas", "Renomeada")))
    ok("código de cliente pequeno não vai, também aninhado ou numa variável", not any(leva(n, "48291") for n in ("Codigo", "Aninhada", "Variavel")))
    ok("contar clientes e somar por cliente continuam indo", leva("Quantos", "48291") and not Q._mostra(inv["modelo"], ("col", None, "Por pessoa"), {("Lojas", "cliente_id")}) and leva("Tem um", "34300000"))

    cols["Cod"] = novo("int64", fonte="cliente_id")
    cols["calc"] = novo("string", dax="lojas[DOC]")
    escritas = {"Outra coluna": "MAX(Lojas[DOC])", "Outra tabela": "MAX(lojas[Doc])", "As duas": "MAX('LOJAS'[doc])", "Pela calculada": "MAX(Lojas[calc])", "Sem tabela": "MAXX(Lojas, [doc])"}
    for n, f in {**escritas, "Id": "MAX(lojas[COD])", "Id sem tabela": "MAXX(Lojas, [COD])"}.items():
        meds[n] = {"dax": f, "formato": None, "descricao": "", "oculta": False}
    ok("coluna de CPF renomeada é achada com qualquer escrita, também sem a tabela na frente", not any(leva(n, "123.456.789-00") for n in escritas) and not leva("Id", "48291") and not leva("Id sem tabela", "48291"))
    cols["cpf_invalido"] = novo("int64", fonte="cpf_invalido")
    meds["Avisos"] = {"dax": "SUM(Lojas[cpf_invalido])", "formato": None, "descricao": "", "oculta": False}
    ok("somar a marca de CPF inválido continua indo, mas o número de um documento ou um texto não", leva("Avisos", "48291") and not leva("Avisos", "12345678901") and not leva("Avisos", "123.456.789-00"))
    pq = Q.Plano(inv, {})
    ok("soma direta: a marca passa, o código de cliente não", [bool([x for x in pq._campos({"grupos": [], "medidas": [{"t": "agg", "tabela": "Lojas", "nome": n, "func": "SUM"}]}) if M.pessoal(x)]) for n in ("cpf_invalido", "cliente_id")] == [False, True])

    def lista(coluna):
        """O valor do filtro chega ao HTML, na lista ou como filtro salvo?"""
        i = copy.deepcopy(inv)
        i["relatorio"]["paginas"][0]["visuais"].append({"id": "s", "tipo": "slicer", "x": 0, "y": 600, "w": 200, "h": 80, "z": 9, "titulo": "F", "subtitulo": None, "oculto": False, "texto": [],
                                                        "papeis": {"Values": [{"t": "col", "tabela": "Lojas", "nome": coluna}]}, "filtros": [], "ordem": [], "rotulos": [], "apoio": [], "estilo": {}, "selecao": None})
        with tempfile.TemporaryDirectory() as t:
            p = pathlib.Path(t)
            M.gerar(i, p, {})
            pl = json.loads((p / "plano.json").read_text(encoding="utf-8"))
            for e in pl["escolhas"].values():
                if e["campo"]["nome"] == coluna:
                    e["padrao"] = "salvo-987"
            minhas = [e["sql"] for e in pl["escolhas"].values() if e["campo"]["nome"] == coluna]
            (p / "plano.json").write_text(json.dumps(pl), encoding="utf-8")

            def executa(s):
                if "pf AS (" in s:                         # aqui só interessa a lista do filtro
                    return "FAILED", "", []
                d = next((d for d in pl["datasets"].values() if d["sql_html"] == s), None)
                return "SUCCEEDED", "", [{**{f"filtro_{k + 1}": X.TODOS for k in range(len(d["filtros"]))}, **{c: "1" for c in d["colunas"]}}] if d else [{"valor": X.TODOS}, {"valor": "987.654.321-00" if s in minhas else "SP"}]
            M.consultar(p, executa)
            h = (p / "html/relatorio.html").read_text(encoding="utf-8")
            return "987.654.321-00" in h, "salvo-987" in h
    ok("filtro numa coluna que vem de CPF não leva a lista nem o valor salvo ao HTML", [lista(c) for c in ("Doc", "cod_doc", "Chave")] == [(False, False)] * 3 and lista("uf") == (True, True))
    p = Q.Plano(inv, {"fontes": {"Lojas": {"sql": "SELECT id, c.cpf AS uf FROM c", "motivo": "t"}}})
    ok("coluna que o SQL próprio renomeia é achada pela origem", "cpf" in p._na_fonte("Lojas", "uf"))
    s = p._do_sql({"sql": "SELECT c.cpf AS codigo, c.cpf AS doc, SUM(v) AS total FROM c", "colunas": [{"nome": "codigo", "papel": "grupo"}, {"nome": "doc", "papel": "valor"}, {"nome": "total", "papel": "valor"}]})
    ok("visual com SQL próprio: chave e valor vindos de CPF são achados", "cpf" in s["campos"] and s["de_pessoal"] == {"doc": True})

    # ---- layout
    import testes_layout as TL
    with tempfile.TemporaryDirectory() as t:
        M.gerar(copy.deepcopy(base), pathlib.Path(t), {})
        pl = json.loads((pathlib.Path(t) / "plano.json").read_text(encoding="utf-8"))
    pend = {v["titulo"] for q in pl["paginas"] for v in q["visuais"] if v.get("pendente")}
    ok("visual não convertido não sai como parecido na conferência pelo arquivo", pend and all(x["situacao"] == C.OLHAR for x in C.pelo_arquivo(base, pl) if x["visual"] in pend))
    texto = lambda dx: TL.png(300, 120, lambda x, y: (34, 34, 34) if 40 + dx <= x <= 200 + dx and 45 <= y <= 65 else (255, 255, 255))      # noqa: E731
    pg = [{"titulo": "P", "largura": 300, "altura": 120, "visuais": [{"titulo": "K", "tipo": "kpi", "x": 0, "y": 0, "w": 300, "h": 120}]}]
    ve = lambda a, b: {x["situacao"] for x in C.pela_imagem(pg, {"P": a}, {"P": b})}      # noqa: E731
    branco = TL.png(300, 120, lambda x, y: (255, 255, 255))
    ok("visual em branco onde o original tem texto não passa, e o contrário também não", ve(texto(0), branco) == {C.OLHAR} == ve(branco, texto(0)))
    trama = TL.png(300, 120, lambda x, y: (34, 34, 34) if (x + y) % 30 < 3 else (255, 255, 255))
    ok("desenho espalhado por igual também não some em silêncio", ve(trama, branco) == {C.OLHAR})
    ok("texto fino quase no mesmo lugar continua parecido", ve(texto(0), texto(4)) == {C.IGUAL} and ve(branco, branco) == {C.IGUAL})

    dois = lambda y0=55, h=20, w=160, borda=False, num=True: TL.png(300, 120, lambda x, y: (34, 34, 34) if (10 <= x <= 150 and 10 <= y <= 20) or (num and 40 <= x <= 40 + w and y0 <= y <= y0 + h)      # noqa: E731
                                                                    or (borda and (x < 4 or x > 295 or y < 3 or y > 116)) else (255, 255, 255))
    ok("cartão com título em que só o número sumiu não passa, com moldura ou sem, nos dois sentidos", ve(dois(), dois(num=False)) == {C.OLHAR} == ve(dois(num=False), dois()) == ve(dois(borda=True), dois(borda=True, num=False)))
    ok("número em outra altura, menor ou mais estreito continua parecido", all(ve(dois(), x) == {C.IGUAL} for x in (dois(y0=62), dois(h=14), dois(w=120))) and ve(dois(w=60), dois(y0=85, w=60)) == {C.IGUAL})
    lado = lambda num: TL.png(300, 120, lambda x, y: (34, 34, 34) if 40 <= y <= 60 and (20 <= x <= 90 or num and 180 <= x <= 270) else (255, 255, 255))      # noqa: E731
    ok("dois números lado a lado: se um some, não passa", ve(lado(True), lado(False)) == {C.OLHAR})

    # ---- 26/12: a lista de dado pessoal é uma só
    def saida(tabela, campo, valor, fonte=None, papeis=()):
        inv = copy.deepcopy(base)
        ts = inv["modelo"]["tabelas"]
        if tabela != "Lojas":
            ts[tabela] = copy.deepcopy(ts["Lojas"])
        ts[tabela]["colunas"][campo] = {**ts[tabela]["colunas"]["uf"], "tipo": "string", "fonte": fonte or campo, "dax": None}
        inv["modelo"]["papeis"] = list(papeis)
        inv["relatorio"]["paginas"][0]["visuais"] = [{"id": "v1", "tipo": "tableEx", "x": 0, "y": 0, "w": 600, "h": 300, "z": 1, "titulo": "Lista", "subtitulo": None, "oculto": False, "texto": [],
                                                       "papeis": {"Values": [{"t": "col", "tabela": tabela, "nome": campo}]}, "filtros": [], "ordem": [], "rotulos": [], "apoio": [], "estilo": {}}]
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp)
            M.gerar(inv, p, {})
            cs = next(iter(json.loads((p / "plano.json").read_text(encoding="utf-8"))["datasets"].values()))
            r = M.consultar(p, lambda s: ("SUCCEEDED", "", [{**{f"filtro_{k + 1}": X.TODOS for k in range(len(cs["filtros"]))}, cs["colunas"][0]: valor}]))
            h = (p / "html/relatorio.html").read_text(encoding="utf-8")
        return bool(r["bloqueados"]), valor in h, "cada pessoa via só a sua parte" in h
    ok("nome de cliente, de corretor, CEP e logradouro não vão ao HTML", all(saida("Lojas", c, "Fulano de Teste")[:2] == (True, False) for c in ("cliente_nome", "corretor_nome", "titular_nome", "cep", "logradouro", "nome_completo", "ClienteNome")))
    ok("Nome numa tabela de clientes não vai ao HTML; o nome da loja vai", saida("Clientes", "Nome", "Fulano de Teste", "ds_nome")[:2] == (True, False) and saida("Lojas", "loja_nome", "Loja Centro")[:2] == (False, True))
    marcas = copy.deepcopy(base)
    marcas["modelo"]["tabelas"]["Vendas"]["colunas"] |= {c: {**marcas["modelo"]["tabelas"]["Vendas"]["colunas"]["valor"], "fonte": c} for c in ("cep_malformado", "cpf_nulo", "cep")}
    pm = Q.Plano(marcas)
    ok("contar CEP malformado ou CPF nulo vai ao HTML; somar o próprio CEP, não", [pm._so_conta("Vendas", c) for c in ("cep_malformado", "cpf_nulo", "cep")] == [True, True, False])
    ok("o HTML avisa quando no original cada pessoa via só a sua parte", saida("Lojas", "uf", "SP", papeis=[{"papel": "Regional", "tabela": "Lojas", "regra": "[uf] = \"SP\""}])[2] and not saida("Lojas", "uf", "SP")[2])

    # ---- vazio não é erro nem deixa de ser um valor
    col = lambda f, tp: {"tipo": tp, "fonte": f, "dax": None, "chave": False, "ordenar_por": None, "oculta": False, "descricao": ""}      # noqa: E731
    fs = {"um": "HASONEVALUE(T[uf])", "qual": 'SELECTEDVALUE(T[uf], "Vários")', "so_vazio": "HASONEVALUE(T[z])", "vazio": "IFERROR(SUM(T[v]), 99)", "zero": "IFERROR(SUM(T[n]) / SUM(T[v]), 99)", "conta": "IFERROR(SUM(T[n]) / COUNTROWS(T), 99)", "nada": "IFERROR(SUM(T[v]) / SUM(T[v]), 99)", "div": "IFERROR(DIVIDE(SUM(T[n]), 0), 99)"}
    m = {"tabelas": {"T": {"colunas": {"uf": col("uf", "string"), "z": col("z", "string"), "v": col("v", "double"), "n": col("n", "double")}, "medidas": {k: {"dax": f, "formato": None, "descricao": "", "oculta": False} for k, f in fs.items()},
                           "origem": {"objeto": "tab_t", "conector": "Databricks", "filtros": [], "renomes": {}, "pendencias": []}, "data": False, "hierarquias": {}, "particao": None, "particoes": 0, "oculta": False, "descricao": ""}},
         "relacoes": [], "expressoes": {}, "papeis": [], "cultura": "pt-BR", "ajustes": {}}
    traduz = lambda *ns: X.traduzir_visual(m, [], [{"t": "med", "tabela": "T", "nome": n} for n in ns])      # noqa: E731
    m["tabelas"]["T"]["medidas"]["dentro"] = {"dax": "IFERROR(SUM(T[n]) + SUM(T[n]) / 0, 99)", "formato": None, "descricao": "", "oculta": False}
    m["tabelas"]["T"]["medidas"]["duas"] = {"dax": "IFERROR(DIVIDE(SUM(T[n]), 0) / SUM(T[n]), 99)", "formato": None, "descricao": "", "oculta": False}
    ok("IFERROR em volta de conta que esconde a divisão fica pendente", all("IFERROR" in T.erro(traduz, x) for x in ("dentro", "duas")))
    for n, f in (("no_divide", "IFERROR(DIVIDE(1 / 0, 1), 99)"), ("na_medida", "IFERROR(DIVIDE([bruta], 1), 99)"), ("bruta", "SUM(T[n]) / 0"), ("na_var", "VAR x = SUM(T[n]) / 0 RETURN IFERROR(DIVIDE(x, 1), 99)"),
                 ("segura", "DIVIDE(SUM(T[n]), 2)"), ("boa", "IFERROR(DIVIDE([segura], 1), 99)"), ("var_boa", "VAR x = SUM(T[n]) RETURN IFERROR(DIVIDE(x, 2), 99)")):
        m["tabelas"]["T"]["medidas"][n] = {"dax": f, "formato": None, "descricao": "", "oculta": False}
    ok("IFERROR em volta de DIVIDE que esconde uma divisão, na conta, na medida ou na variável, fica pendente", all("IFERROR" in T.erro(traduz, x) for x in ("no_divide", "na_medida", "na_var")))
    ok("DIVIDE dentro de DIVIDE continua traduzido", "NULLIF" in traduz("boa", "var_boa")["sql"])
    try:
        import duckdb
    except ImportError:
        print("revisão: sem o duckdb, as contas não foram conferidas")
        return falhas
    con = duckdb.connect()
    con.execute("CREATE TABLE tab_t (uf VARCHAR, z VARCHAR, v DOUBLE, n DOUBLE); INSERT INTO tab_t VALUES ('SP', NULL, NULL, 4), (NULL, NULL, NULL, 6)")
    ok("o vazio conta como mais um valor em HASONEVALUE e SELECTEDVALUE", con.execute(traduz("um", "qual", "so_vazio")["sql"]).fetchall() == [(False, "Vários", True)])
    ok("IFERROR troca a divisão por zero e deixa o vazio vazio", con.execute(traduz("vazio", "zero", "conta", "div", "nada")["sql"]).fetchall() == [(None, 99.0, 5.0, None, None)])
    print(f"revisão: {len(feitos) - len(falhas)}/{len(feitos)}")
    return falhas


if __name__ == "__main__":
    sys.exit(1 if testar() else 0)

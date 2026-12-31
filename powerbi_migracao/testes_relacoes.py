"""Testes do que um modelo real trouxe: relação muitos para muitos, mês por extenso no FORMAT e seletor que troca o campo.
As contas são refeitas aqui em Python, linha a linha, com dado inventado: se o SQL soma um fato duas vezes, a conta não bate."""
from __future__ import annotations

import copy
import datetime as dt
import itertools
import json

import dax as X
import desenho as Q
import leitor as L
import prova as P

D = dt.date
# produto 1 está duas vezes no cadastro, com nomes e linhas diferentes; o 2, duas vezes com o mesmo nome; o 9 vende e não tem cadastro
PRODUTOS = [(1, "Azul", "X"), (1, "Anil", "X"), (2, "Bege", "Y"), (2, "Bege", "X"), (3, "Cinza", "Y")]
LOJAS = [(10, "Sul"), (10, "Norte"), (20, "Norte")]
ITENS = [(1, 10, D(2025, 12, 3), 5, "a"), (1, 20, D(2025, 12, 9), 7, "b"), (2, 10, D(2026, 1, 4), 11, "c"), (2, 20, D(2026, 1, 8), 13, "a"), (3, 20, D(2026, 2, 1), 17, "d"), (9, 10, D(2026, 2, 2), 19, "e")]
DIAS = [D(2025, 12, 1) + dt.timedelta(i) for i in range(90)]
MEDIDAS = {"Qtd": "SUM(Itens[qtd])", "Linhas": "COUNTROWS(Itens)", "Pedidos": "DISTINCTCOUNT(Itens[pedido])", "Media": "AVERAGE(Itens[qtd])", "SoX": 'CALCULATE([Qtd], Produtos[linha] = "X")',
           "Tudo": "CALCULATE([Qtd], ALL(Itens))", "SemProduto": "CALCULATE([Qtd], ALL(Produtos))", "Parte": "DIVIDE([Qtd], [SemProduto])"}
MES = "jan fev mar abr mai jun jul ago set out nov dez".split()


def modelo(cultura="pt-BR", mascara="MMM/yy"):
    def tab(n, cols, extra=(), **k):
        return {"name": n, "columns": [{"name": c, "dataType": t, "sourceColumn": c} for c, t in cols] + list(extra), "partitions": [{"name": "p", "source": {"type": "m", "expression": "x"}}], **k}
    campos = '{ ("Produto", NAMEOF(\'Produtos\'[nome]), 0), ("Loja ""A""", NAMEOF(\'Lojas\'[regiao]), 1) }'
    doc = {"model": {"culture": cultura, "tables": [
        tab("Itens", [("prod", "int64"), ("loja", "int64"), ("data", "dateTime"), ("qtd", "int64"), ("pedido", "string")], measures=[{"name": n, "expression": e} for n, e in MEDIDAS.items()]),
        tab("Produtos", [("cod", "int64"), ("nome", "string"), ("linha", "string")]), tab("Lojas", [("cod", "int64"), ("regiao", "string")]),
        tab("Cal", [("data", "dateTime")], [{"type": "calculated", "name": "mes", "dataType": "string", "expression": f'FORMAT([data], "{mascara}")'}]),
        {"name": "Troca", "columns": [{"name": "campo", "dataType": "string", "sourceColumn": "[Value1]"}], "partitions": [{"name": "p", "source": {"type": "calculated", "expression": campos}}]}],
        "relationships": [{"name": "a", "fromTable": "Itens", "fromColumn": "prod", "toTable": "Produtos", "toColumn": "cod", "toCardinality": "many"},
                          {"name": "b", "fromTable": "Itens", "fromColumn": "loja", "toTable": "Lojas", "toColumn": "cod", "toCardinality": "many"},
                          {"name": "c", "fromTable": "Itens", "fromColumn": "data", "toTable": "Cal", "toColumn": "data"}]}}
    m = L.ler_tmsl(doc)
    for t in ("Itens", "Produtos", "Lojas", "Cal"):
        m["tabelas"][t]["origem"] = {"conector": "Databricks", "objeto": f"c.s.{t.lower()}", "sql": None, "renomes": {}, "filtros": [], "pendencias": []}
    return m


def banco():
    return P.conexao({"c.s.itens": ([("prod", "INT"), ("loja", "INT"), ("data", "DATE"), ("qtd", "INT"), ("pedido", "VARCHAR")], ITENS), "c.s.produtos": ([("cod", "INT"), ("nome", "VARCHAR"), ("linha", "VARCHAR")], PRODUTOS),
                      "c.s.lojas": ([("cod", "INT"), ("regiao", "VARCHAR")], LOJAS), "c.s.cal": ([("data", "DATE")], [(d,) for d in DIAS])})


def fatos(prod=None, loja=None, mes=None):
    """As linhas do fato que sobram: o filtro do cadastro vira um conjunto de códigos. Sem filtro, entra até quem não tem cadastro."""
    cp, cl = None if prod is None else {p[0] for p in PRODUTOS if prod(p)}, None if loja is None else {x[0] for x in LOJAS if loja(x)}
    return [i for i in ITENS if (cp is None or i[0] in cp) and (cl is None or i[1] in cl) and (mes is None or f"{MES[i[2].month - 1]}/{i[2].year % 100}" == mes)]


def tenta(con, sql):
    """As linhas, ou o texto do erro: assim a consulta que para também reprova o caso, em vez de derrubar os testes."""
    try:
        return P.rodar(con, sql)[1]
    except Exception as e:                       # noqa: BLE001
        return [(type(e).__name__, str(e)[:80])]


def soma(ls):
    return sum(i[3] for i in ls) if ls else None


def testes(ok) -> None:
    import importlib.util
    col = lambda t, n: {"t": "col", "tabela": t, "nome": n}                  # noqa: E731
    med = lambda n: {"t": "med", "tabela": "Itens", "nome": n}               # noqa: E731
    em = lambda t, n, *vs: {"campo": col(t, n), "cond": [["in", col(t, n), list(vs)]]}      # noqa: E731
    m = modelo()
    if importlib.util.find_spec("duckdb"):
        con = banco()

        def roda(grupos, medidas, filtros=(), **k):
            r = X.traduzir_visual(m, grupos, [med(x) for x in medidas], filtros, **k)
            return P.rodar(con, r["sql"])[1]
        certo = {n: (soma(f), len(f), len({i[4] for i in f}), sum(i[3] for i in f) / len(f)) for n in {p[1] for p in PRODUTOS} if (f := fatos(lambda p, n=n: p[1] == n))}
        veio = {ln[0]: tuple(ln[1:]) for ln in roda([col("Produtos", "nome")], ["Qtd", "Linhas", "Pedidos", "Media"])}
        ok("muitos para muitos: soma, contagem, distintos e média por categoria, com código repetido no cadastro", veio == certo)
        ok("muitos para muitos: o total conta cada fato uma vez, e inclui quem não tem cadastro", roda([], ["Qtd", "Linhas"]) == [(72, 6)])
        ok("muitos para muitos: um filtro que pega duas linhas do mesmo código não dobra o valor", roda([], ["Qtd"], [em("Produtos", "nome", "Azul", "Anil")]) == [(soma(fatos(lambda p: p[1] in ("Azul", "Anil"))),)] == [(12,)])
        ok("muitos para muitos: dois filtros do cadastro valem na mesma linha dele", roda([], ["Qtd"], [em("Produtos", "nome", "Cinza", "Bege"), em("Produtos", "linha", "X")]) == [(soma(fatos(lambda p: p[1] in ("Cinza", "Bege") and p[2] == "X")),)]
           and roda([], ["Qtd"], [em("Produtos", "nome", "Anil"), em("Produtos", "linha", "Y")]) == [(None,)])
        par = {(a, b): soma(f) for a, b in itertools.product({p[1] for p in PRODUTOS}, {x[1] for x in LOJAS}) if (f := fatos(lambda p, a=a: p[1] == a, lambda x, b=b: x[1] == b))}
        ok("muitos para muitos: duas relações no mesmo visual", {(a, b): v for a, b, v in roda([col("Produtos", "nome"), col("Lojas", "regiao")], ["Qtd"])} == par)
        mes = {k: soma(fatos(lambda p: p[2] == "X", None, k)) for k in ("dez/25", "jan/26", "fev/26") if fatos(lambda p: p[2] == "X", None, k)}
        ok("muitos para muitos com calendário: o mês sai como no Power BI (dez/25), com o filtro do cadastro", {a: v for a, v in roda([col("Cal", "mes")], ["Qtd"], [em("Produtos", "linha", "X")])} == mes)
        x = {ln[0]: ln[1:] for ln in roda([col("Produtos", "nome")], ["SoX", "Tudo", "SemProduto"])}
        ok("muitos para muitos: CALCULATE com filtro do cadastro e ALL do cadastro", x["Bege"][0] == soma(fatos(lambda p: p[1] == "Bege" and p[2] == "X")) and x["Azul"][2] == 72)
        ok("muitos para muitos: ALL(fato) não limpa o filtro do cadastro, como no Power BI", x["Azul"][1] == 12 and x["Cinza"][1] == 17)
        esc = [{"campo": col("Produtos", "linha"), "parametro": "linha"}, {"campo": col("Lojas", "regiao"), "parametro": "regiao"}]
        h = {(a, b): v for a, b, v in roda([], ["Qtd"], escolhas=esc, modo="html")}
        ok("muitos para muitos: os filtros da tela no HTML, com Todos e com cada valor", h == {(X.TODOS, X.TODOS): 72, **{(v, X.TODOS): soma(fatos(lambda p, v=v: p[2] == v)) for v in "XY"}, **{(X.TODOS, v): soma(fatos(None, lambda z, v=v: z[1] == v)) for v in ("Sul", "Norte")}})
        sql = X.traduzir_visual(m, [col("Produtos", "nome")], [med("Qtd")], escolhas=esc)["sql"]
        ok("muitos para muitos: os filtros da tela no painel e no React", dict(P.rodar(con, sql.replace(":linha", "'Y'").replace(":regiao", "'Norte'"))[1]) == {n: s for n in ("Bege", "Cinza") if (s := soma(fatos(lambda p, n=n: p[1] == n and p[2] == "Y", lambda z: z[1] == "Norte")))})
        ok("muitos para muitos: com tudo em Todos, o painel dá o mesmo total de sem filtro", P.rodar(con, X.traduzir_visual(m, [], [med("Qtd")], escolhas=esc)["sql"].replace(":linha", f"'{X.TODOS}'").replace(":regiao", f"'{X.TODOS}'"))[1] == [(72,)])
        ok("muitos para muitos: um filtro em Todos não desliga o outro filtro do mesmo cadastro", {v for a, b, v in roda([], ["Qtd"], [em("Produtos", "nome", "Cinza")], escolhas=esc, modo="html") if a == b == X.TODOS} == {17})
        datas = [(D(2026, 5, 9),), (None,)]
        for masc, cult, sai in (("MMM/yy", "pt-BR", "mai/26"), ("dd MMMM yyyy", "pt-BR", "09 maio 2026"), ("MMM-yyyy", "en-US", "May-2026"), ("MM/yy", None, "05/26")):
            tr = X.Tradutor(modelo(cult))
            v = tr._formato(X.V("CAST(d AS DATE)", "data"), ("txt", masc))
            ok(f"FORMAT de data {masc} em {cult}", [ln[0] for ln in P.rodar(con, f"SELECT {v.sql} FROM (VALUES {', '.join('(NULL)' if a is None else f'(' + chr(39) + str(a) + chr(39) + ')' for a, in datas)}) t(d)")[1]] == [sai, None])
        ok("datediff em minúsculas, como o gerador de dados fictícios escreve, também roda na prova", tenta(con, "SELECT datediff(DATE'2026-01-09', DATE'2026-01-01')") == [(8,)])
        con.close()

    def carga(passos, fim, filtro=""):
        nav = 'Fonte = Databricks.Catalogs("h", "/w", null), a = Fonte{{[Name="c",Kind="Database"]}}[Data], b = a{{[Name="s",Kind="Schema"]}}[Data], t = b{{[Name="{}",Kind="Table"]}}[Data]'
        doc = {"model": {"tables": [{"name": "Viol", "columns": [{"name": "Rodada", "dataType": "string", "sourceColumn": "Rodada"}, {"name": "Loja", "dataType": "string", "sourceColumn": "loja"}, {"name": "v", "dataType": "int64", "sourceColumn": "v"}],
                                     "measures": [{"name": "S", "expression": "SUM(Viol[v])"}], "partitions": [{"name": "p", "source": {"type": "m", "expression": f"let {nav.format('viol')}, {passos} in {fim}"}}]},
                                    {"name": "Rodadas do dia", "columns": [{"name": "rodada", "dataType": "string", "sourceColumn": "rodada"}, {"name": "ultima", "dataType": "int64", "sourceColumn": "ultima"}],
                                     "partitions": [{"name": "p", "source": {"type": "m", "expression": f"let {nav.format('rodadas')}{filtro} in {'f' if filtro else 't'}"}}]},
                                    {"name": "Lojas", "columns": [{"name": "cod", "dataType": "int64", "sourceColumn": "cod"}, {"name": "nome", "dataType": "string", "sourceColumn": "nome"}], "partitions": [{"name": "p", "source": {"type": "m", "expression": f"let {nav.format('loj')} in t"}}]}],
                         "relationships": [{"name": "a", "fromTable": "Viol", "fromColumn": "Loja", "toTable": "Lojas", "toColumn": "cod"}]}}
        x = L.ler_tmsl(doc)
        for n, o in L.linhagem(x).items():
            x["tabelas"][n]["origem"] = o
        return x
    junta = 'r = Table.RenameColumns(t, {{"rodada", "Rodada"}}), n = Table.NestedJoin(r, {"Rodada"}, #"Rodadas do dia", {"rodada"}, "par", JoinKind.Inner)'
    ultima = carga(junta + ', x = Table.RemoveColumns(n, {"par"})', "x", ", f = Table.SelectRows(t, each [ultima] = 1)")
    ok("junção do Power Query que só filtra: é reconhecida, com a origem da outra consulta", ultima["tabelas"]["Viol"]["origem"]["pendencias"] == [] and ultima["tabelas"]["Viol"]["origem"]["juncoes"][0]["origem"]["objeto"] == "c.s.rodadas")
    pend = lambda x: " ".join(x["tabelas"]["Viol"]["origem"]["pendencias"])          # noqa: E731
    ok("junção do Power Query que traz coluna, ou de outro tipo, continua pendente", "NestedJoin" in pend(carga(junta + ', x = Table.ExpandTableColumn(n, "par", {"ultima"})', "x")) and "NestedJoin" in pend(carga(junta, "n"))
       and "NestedJoin" in pend(carga(junta.replace("Inner", "LeftAnti") + ', x = Table.RemoveColumns(n, {"par"})', "x")))
    ok("junção do Power Query com consulta que não se sabe ler continua pendente", "com Sumida" in pend(carga(junta.replace('#"Rodadas do dia"', "Sumida") + ', x = Table.RemoveColumns(n, {"par"})', "x")))
    if importlib.util.find_spec("duckdb"):
        con = P.conexao({"c.s.viol": ([("rodada", "VARCHAR"), ("loja", "VARCHAR"), ("v", "INT")], [("r1", "1", 5), ("r2", "1", 7), ("r2", "N/A", 9), ("r2", "2", 11), ("r3", "2", 13)]),
                         "c.s.rodadas": ([("rodada", "VARCHAR"), ("ultima", "INT")], [("r1", 0), ("r2", 1), ("r2", 1), ("r4", 1)]), "c.s.loj": ([("cod", "INT"), ("nome", "VARCHAR")], [(1, "A"), (2, "B")])})
        s = {"t": "med", "tabela": "Viol", "nome": "S"}
        ok("junção do Power Query: só a última rodada entra, uma vez cada linha", P.rodar(con, X.traduzir_visual(ultima, [], [s])["sql"])[1] == [(27,)])
        ok("chave de texto ligada a chave de número: compara como texto, e o código que não é número não para a consulta", dict(tenta(con, X.traduzir_visual(ultima, [col("Lojas", "nome")], [s])["sql"])) == {"A": 7, "B": 11, None: 9})
        larga = copy.deepcopy(ultima)
        larga["relacoes"][0]["muitos_para_muitos"] = True
        ok("chave de texto ligada a chave de número, também em muitos para muitos", dict(tenta(con, X.traduzir_visual(larga, [col("Lojas", "nome")], [s])["sql"])) == {"A": 7, "B": 11})
        con.close()
        import ficticio as F
        ok("dado fictício: tabela só de categorias não é dada como vazia", not F.sem_valor([["a", "b"]], 2) and F.sem_valor([], 2) and F.sem_valor([["a", None]], 1) and not F.sem_valor([["a", 1]], 1))
        poucos = [P.rodar(c, "SELECT COUNT(*) FROM c.s.rodadas WHERE ultima = 1")[1][0][0] for k in range(4) for x, o, _ in [F.apontar({"nome": "r", "modelo": json.loads(json.dumps(ultima).replace("rodadas", f"rodadas{k}").replace("Rodadas do dia", f"Rodadas {k}")), "relatorio": {"paginas": [], "filtros": []}, "avisos": []})]
                  for m2 in [F.Motor(x, D(2026, 3, 1), 500)] for m2.n[f"Rodadas {k}"] in [3] for c in [F.banco({n.replace(f"rodadas{k}", "rodadas"): q.replace(f"rodadas{k}", "rodadas") for n, q in F.ctas(m2, o).items()})]]
        ok("dado fictício: num cadastro de 3 linhas, o código que a carga filtra sempre aparece", poucos == [1] * 4)
        citado = copy.deepcopy(ultima)
        citado["tabelas"]["Lojas"]["colunas"]["cod"]["tipo"] = "string"
        falso, onde, _ = F.apontar({"nome": "r", "modelo": citado, "relatorio": {"paginas": [], "filtros": [em("Viol", "Loja", "Z9")]}, "avisos": []})
        con = F.banco(F.ctas(F.Motor(falso, D(2026, 3, 1), 500), onde))
        ok("dado fictício: o código que o relatório filtra no fato existe no cadastro e no fato", all(con.execute(f"SELECT COUNT(*) FROM c.s.{t} WHERE {c} = 'Z9'").fetchone()[0] for t, c in (("viol", "loja"), ("loj", "cod"))))
        con.close()
        inverso = copy.deepcopy(ultima)
        inverso["tabelas"]["Viol"]["colunas"]["Loja"]["tipo"], inverso["tabelas"]["Lojas"]["colunas"]["cod"]["tipo"] = "int64", "string"
        falso, onde, _ = F.apontar({"nome": "r", "modelo": inverso, "relatorio": {"paginas": [], "filtros": []}, "avisos": []})
        con = F.banco(F.ctas(F.Motor(falso, D(2026, 3, 1), 500), onde))
        ls = P.rodar(con, X.traduzir_visual(falso["modelo"], [col("Lojas", "nome")], [{"t": "agg", "tabela": "Viol", "nome": "v", "func": "COUNT"}])["sql"])[1]
        ok("dado fictício: número no fato e texto no cadastro acham par", len([1 for n, v in ls if n and v]) >= 2)
        con.close()
        falso, onde, _ = F.apontar({"nome": "r", "modelo": ultima, "relatorio": {"paginas": [], "filtros": []}, "avisos": []})
        con = F.banco(F.ctas(F.Motor(falso, D(2026, 3, 1), 500), onde))
        total = con.execute("SELECT COUNT(*) FROM c.s.viol").fetchone()[0]
        n = P.rodar(con, X.traduzir_visual(falso["modelo"], [], [{"t": "agg", "tabela": "Viol", "nome": "v", "func": "COUNT"}])["sql"])[1][0][0]
        ok("dado fictício: a junção do Power Query acha par para uma parte das linhas, e a chave de tipo diferente funciona", total == 500 and 0 < (n or 0) < 500)
        con.close()

    def recusa(f):
        try:
            f()
        except X.NaoTraduz as e:
            return str(e)
        return ""
    ok("FORMAT com o nome do mês sem saber o idioma do modelo fica pendente", "idioma" in recusa(lambda: X.traduzir_visual(modelo(None), [col("Cal", "mes")], [med("Qtd")])))
    testes_dois_sentidos(ok, recusa)
    seguida = modelo()
    seguida["relacoes"].append({**seguida["relacoes"][0], "de": ["Produtos", "linha"], "para": ["Troca", "campo"]})
    if importlib.util.find_spec("duckdb"):
        seguida["tabelas"]["Troca"]["origem"] = {**seguida["tabelas"]["Lojas"]["origem"], "objeto": "c.s.troca"}
        seguida["tabelas"]["Troca"]["colunas"]["campo"]["fonte"] = "campo"
        con = banco()
        con.execute("CREATE TABLE c.s.troca (campo VARCHAR)")
        con.execute("INSERT INTO c.s.troca VALUES ('X'), ('X'), ('W')")
        ok("duas relações muitos para muitos em sequência: a segunda lista de chaves filtra a primeira, sem somar duas vezes", tenta(con, X.traduzir_visual(seguida, [col("Troca", "campo")], [med("Qtd")])["sql"]) == [("X", soma(fatos(lambda p: p[2] == "X")))])
        tela = dict(tenta(con, X.traduzir_visual(seguida, [], [med("Qtd")], escolhas=[{"campo": col("Troca", "campo"), "parametro": "c"}], modo="html")["sql"]))
        ok("duas relações em sequência: em Todos, o filtro da tela não tira nem o fato sem cadastro", tela == {X.TODOS: 72, "W": None, "X": soma(fatos(lambda p: p[2] == "X"))})
        con.close()
    ok("ler uma coluna através de muitos para muitos continua pendente", "muitos para muitos" in recusa(lambda: X.traduzir_visual(modelo(), [], [{"t": "med", "tabela": "Itens", "nome": "Qtd"}], medidas_dax={"Qtd": "SUMX(Itens, RELATED(Produtos[cod]))"})))
    ok("a cultura do modelo também sai do projeto .pbip", L.ler_tmdl({"model.tmdl": "model Model\n\tculture: pt-BR\n"}).get("cultura") == "pt-BR")

    def pag(tipo, papeis, nome, campos=None):
        ref = lambda c: {("Measure" if c["t"] == "med" else "Column"): {"Expression": {"SourceRef": {"Entity": c["tabela"]}}, "Property": c["nome"]}}      # noqa: E731
        q = {k: {"projections": [{"field": ref(c), "queryRef": c["nome"]} for c in cs]} for k, cs in papeis.items()}
        if campos:
            next(iter(q.values()))["fieldParameters"] = [{"parameterExpr": ref(campos), "index": 0, "length": 1}]
        return {"name": nome, "position": {"x": 0, "y": 0, "width": 9, "height": 9}, "visual": {"visualType": tipo, "query": {"queryState": q}}}
    vs = [pag("slicer", {"Values": [col("Troca", "campo")]}, "s"), pag("barChart", {"Category": [col("Produtos", "nome")], "Y": [med("Qtd")]}, "b", col("Troca", "campo")), pag("barChart", {"Category": [col("Lojas", "regiao")], "Y": [med("Qtd")]}, "c")]
    rel = L.ler_pbir({"pages/p/page.json": json.dumps({"displayName": "P"}), **{f"pages/p/visuals/{v['name']}/visual.json": json.dumps(v) for v in vs}})
    pl = Q.Plano({"nome": "r", "modelo": m, "relatorio": rel, "avisos": []}).dic()
    f = pl["fidelidade"]
    ok("seletor que troca o campo: sai como troca, com as opções pelo nome, e não vira filtro", f[0]["estado"] == Q.TROCADO and f[0]["nota"].endswith('Produto, Loja "A"') and not pl["escolhas"])
    ok("seletor que troca o campo: o visual que dependia dele avisa, e o outro não", [(x["estado"], "seletor (campo)" in x["nota"]) for x in f[1:]] == [(Q.TROCADO, True), (Q.IGUAL, False)])


VENDEDORES = [("A1", "Ana", "Sul"), ("A1", "Ana Lima", "Sul"), ("B2", "Bia", "Norte"), ("C3", "Caio", "Norte")]       # A1 está duas vezes; C3 não vendeu
VENDAS = [("A1", 1, D(2026, 1, 5), 10), ("A1", 2, D(2026, 1, 20), 20), ("B2", 1, D(2026, 2, 3), 40), ("Z9", 2, D(2026, 2, 9), 80), (None, 1, D(2026, 3, 1), 160)]       # Z9 e o vazio não têm cadastro
METAS = [(D(2026, 1, 5), 1000), (D(2026, 2, 3), 2000), (D(2026, 3, 2), 4000)]
TIPOS = [(1, "Novo"), (2, "Troca")]


def dois_sentidos(**muda):
    """Vendedores e Vendas filtram um ao outro (muitos para muitos); Vendas e Cal também; Tipos só filtra Vendas; Solta não se liga a ninguém."""
    def tab(n, cols, ms=()):
        return {"name": n, "columns": [{"name": c, "dataType": t, "sourceColumn": c} for c, t in cols], "measures": [{"name": k, "expression": e} for k, e in dict(ms).items()], "partitions": [{"name": "p", "source": {"type": "m", "expression": "x"}}]}
    m = L.ler_tmsl({"model": {"culture": "pt-BR", "tables": [
        tab("Vendas", [("vend", "string"), ("tipo", "int64"), ("data", "dateTime"), ("valor", "int64")], {"Valor": "SUM(Vendas[valor])", "Tudo": "CALCULATE([Valor], ALL(Vendas))", "SemVend": "CALCULATE([Valor], ALL(Vendedores))"}),
        tab("Vendedores", [("cod", "string"), ("nome", "string"), ("area", "string")], {"Quantos": "DISTINCTCOUNT(Vendedores[cod])"}), tab("Tipos", [("id", "int64"), ("tipo", "string")]),
        tab("Cal", [("data", "dateTime")], {"Dias": "COUNTROWS(Cal)", "Ultimo": "MAX(Cal[data])"}), tab("Metas", [("data", "dateTime"), ("meta", "int64")], {"Meta": "SUM(Metas[meta])"}), tab("Solta", [("x", "string")])],
        "relationships": [{"name": "a", "fromTable": "Vendedores", "fromColumn": "cod", "toTable": "Vendas", "toColumn": "vend", "toCardinality": "many", "crossFilteringBehavior": "bothDirections"},
                          {"name": "b", "fromTable": "Vendas", "fromColumn": "data", "toTable": "Cal", "toColumn": "data", "crossFilteringBehavior": "bothDirections", **muda},
                          {"name": "c", "fromTable": "Vendas", "fromColumn": "tipo", "toTable": "Tipos", "toColumn": "id"}, {"name": "d", "fromTable": "Metas", "fromColumn": "data", "toTable": "Cal", "toColumn": "data"}]}})
    for t in m["tabelas"]:
        m["tabelas"][t]["origem"] = {"conector": "Databricks", "objeto": f"c.s.{t.lower()}", "sql": None, "renomes": {}, "filtros": [], "pendencias": []}
    return m


def testes_dois_sentidos(ok, recusa) -> None:
    import importlib.util
    col = lambda t, n: {"t": "col", "tabela": t, "nome": n}                  # noqa: E731
    med = lambda t, n: {"t": "med", "tabela": t, "nome": n}                  # noqa: E731
    em = lambda t, n, *vs: {"campo": col(t, n), "cond": [["in", col(t, n), list(vs)]]}      # noqa: E731
    valor, quantos, dias, ultimo, meta = med("Vendas", "Valor"), med("Vendedores", "Quantos"), med("Cal", "Dias"), med("Cal", "Ultimo"), med("Metas", "Meta")
    m = dois_sentidos()
    ok("dois sentidos: a relação de um para um continua recusada", "um para um" in recusa(lambda: X.traduzir_visual(dois_sentidos(fromCardinality="one"), [], [dias], [em("Tipos", "tipo", "Novo")])))
    um = L.ler_tmdl({"r.tmdl": "relationship a\n\tcrossFilteringBehavior: bothDirections\n\tfromCardinality: one\n\tfromColumn: A.x\n\ttoColumn: B.y\n"})["relacoes"][0]
    ok("dois sentidos: o um para um também é lido do projeto .pbip, e as outras relações não mudam de assinatura", um.get("um_para_um") is True and all("um_para_um" not in r for r in m["relacoes"]))
    ciclo = copy.deepcopy(m)
    ciclo["relacoes"] += [{**ciclo["relacoes"][1], "de": [t, "data"], "para": ["Solta", "x"]} for t in ("Vendas", "Metas")]
    ok("dois sentidos: com mais de um caminho para o filtro, fica pendente em vez de escolher um", "mais de um caminho" in recusa(lambda: X.traduzir_visual(ciclo, [], [meta], [em("Tipos", "tipo", "Novo")])))
    if not importlib.util.find_spec("duckdb"):
        return
    con = P.conexao({"c.s.vendas": ([("vend", "VARCHAR"), ("tipo", "INT"), ("data", "DATE"), ("valor", "INT")], VENDAS), "c.s.vendedores": ([("cod", "VARCHAR"), ("nome", "VARCHAR"), ("area", "VARCHAR")], VENDEDORES),
                     "c.s.tipos": ([("id", "INT"), ("tipo", "VARCHAR")], TIPOS), "c.s.cal": ([("data", "DATE")], [(D(2026, 1, 1) + dt.timedelta(i),) for i in range(90)]), "c.s.metas": ([("data", "DATE"), ("meta", "INT")], METAS), "c.s.solta": ([("x", "VARCHAR")], [("p",), ("q",)])})
    roda = lambda g, ms, fs=(), **k: tenta(con, X.traduzir_visual(m, g, ms, fs, **k)["sql"])          # noqa: E731

    def vendas(vend=None, tipo=None):
        cods = None if vend is None else {v[0] for v in VENDEDORES if vend(v)}
        return [v for v in VENDAS if (cods is None or v[0] in cods) and (tipo is None or dict(TIPOS)[v[1]] == tipo)]
    s = lambda ls: sum(v[3] for v in ls) if ls else None                     # noqa: E731
    ok("dois sentidos: o cadastro filtra o fato, com código repetido, sem venda e venda sem cadastro", dict(roda([col("Vendedores", "nome")], [valor])) == {v[1]: s(f) for v in VENDEDORES if (f := vendas(lambda x, n=v[1]: x[1] == n))}
       and roda([col("Vendedores", "area")], [valor]) == [("Norte", 40), ("Sul", 30)])
    ok("dois sentidos: o total sem filtro inclui a venda sem cadastro", roda([], [valor]) == [(310,)])
    ok("dois sentidos: ALL(fato) não limpa o filtro do cadastro, e ALL(cadastro) limpa", roda([], [med("Vendas", "Tudo"), med("Vendas", "SemVend")], [em("Vendedores", "nome", "Bia")]) == [(40, 310)])
    ok("dois sentidos: o fato filtra o cadastro, e o cadastro sem venda sai da conta", roda([], [quantos]) == [(3,)] and roda([], [quantos], [em("Tipos", "tipo", "Troca")]) == [(1,)])
    novo = {v[2] for v in vendas(None, "Novo")}
    ok("dois sentidos: o filtro passa pelo fato e chega ao calendário", roda([], [dias, ultimo], [em("Tipos", "tipo", "Novo")]) == [(len(novo), max(novo))] and roda([], [dias]) == [(90,)])
    ok("dois sentidos: dois filtros valem na mesma venda, e não cada um numa", roda([], [dias], [em("Tipos", "tipo", "Troca"), em("Vendas", "vend", "B2")]) == [(None,)])
    ok("dois sentidos: pelo calendário, o filtro chega ao outro fato", roda([], [meta], [em("Tipos", "tipo", "Novo")]) == [(sum(v for d, v in METAS if d in novo),)] == [(3000,)] and roda([], [meta]) == [(7000,)])
    ok("dois sentidos: o filtro que atravessa duas relações assim chega ao calendário e ao outro fato", roda([], [dias, ultimo, meta], [em("Vendedores", "nome", "Ana")]) == [(2, D(2026, 1, 20), 1000)] and roda([col("Vendedores", "area")], [dias]) == [("Norte", 1), ("Sul", 2)])
    ok("dois sentidos: o filtro de tabela sem relação não muda o número, como no Power BI", roda([], [valor], [em("Solta", "x", "p")]) == [(310,)])
    esc = [{"campo": col("Vendedores", "area"), "parametro": "area"}]
    ok("dois sentidos: o filtro da tela, em Todos e em cada valor", dict(roda([], [valor], escolhas=esc, modo="html")) == {X.TODOS: 310, "Sul": 30, "Norte": 40})
    ok("lista sem medida: o filtro de outra tabela tira linhas, também nos dois sentidos", roda([col("Vendas", "vend")], [], [em("Tipos", "tipo", "Troca")]) == [("A1",), ("Z9",)] and roda([col("Vendedores", "nome")], [], [em("Tipos", "tipo", "Troca")]) == [("Ana",), ("Ana Lima",)])
    lista = roda([col("Vendas", "vend")], [], escolhas=[{"campo": col("Tipos", "tipo"), "parametro": "tipo"}], modo="html")
    ok("lista sem medida: o filtro da tela no HTML tira linhas", {b for a, b in lista if a == "Troca"} == {"A1", "Z9"} and {b for a, b in lista if a == X.TODOS} == {"A1", "B2", "Z9", None})
    lista = roda([col("Vendas", "vend")], [], escolhas=[{"campo": col("Vendas", "tipo"), "parametro": "tipo"}], modo="html")
    ok("lista sem medida: o filtro da tela sobre outra coluna da mesma tabela também tira linhas", {b for a, b in lista if a == "2"} == {"A1", "Z9"})
    con.execute("INSERT INTO c.s.vendas VALUES ('B2', 1, DATE '2026-02-03', 5)")
    ok("dois sentidos: duas vendas no mesmo dia contam um dia só", roda([], [dias, meta], [em("Tipos", "tipo", "Novo")]) == [(len(novo), 3000)])
    con.close()


def testar() -> int:
    cs = []
    testes(lambda n, c: cs.append(bool(c)) or print(f"{'ok   ' if c else 'FALHA'} {n}"))
    print(f"{sum(cs)} de {len(cs)} testes das relações passaram")
    return 0 if cs and all(cs) else 1


if __name__ == "__main__":
    import sys
    sys.exit(testar() if sys.argv[1:] == ["testar"] else (print("uso: testes_relacoes.py testar") or 2))

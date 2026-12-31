"""Testes das fórmulas que calculam valor a valor ou trocam a relação: TREATAS, USERELATIONSHIP, ADDCOLUMNS, FILTER com medida,
tabela DATATABLE, coluna calculada que agrega o fato e Top N. Dado inventado; a conta certa é refeita aqui em Python, linha a linha."""
from __future__ import annotations

import datetime as dt
import json
import sys

import dax as X
import desenho as Q
import leitor as L
import prova as P

D = dt.date
# V4 não vendeu; V5 vendeu e não tem data de entrada; ZZ vendeu e não está no cadastro
VENDEDORES = [("V1", "Ana", "Sul", D(2026, 1, 3), " s1 "), ("V2", "Bia", "Sul", D(2026, 2, 10), "s2"), ("V3", "Caio", "Norte", D(2026, 2, 20), "  "), ("V4", "Davi", "Norte", D(2026, 1, 9), None), ("V5", "Eva", "Norte", None, "s5")]
VENDAS = [("V1", D(2026, 1, 5), D(2026, 2, 7), 10, "1"), ("V1", D(2026, 2, 6), None, 20, "3"), ("V2", D(2026, 2, 11), D(2026, 2, 28), 30, "2"), ("V3", D(2026, 1, 30), D(2026, 3, 2), 40, "10"),
          ("V3", D(2026, 3, 4), D(2026, 3, 9), 5, "4"), ("V5", D(2026, 3, 8), D(2026, 1, 2), 60, "10"), ("ZZ", D(2026, 2, 14), D(2026, 3, 3), 70, "2")]
FAIXAS = [("até 30", 0, 30), ("31 a 50", 31, 50), ("mais de 50", 51, 9999)]
DIAS = [D(2026, 1, 1) + dt.timedelta(i) for i in range(90)]
NA_FAIXA = 'VAR a = MIN(Faixas[de]) VAR b = MAX(Faixas[ate]) VAR t = ADDCOLUMNS(VALUES(Vendedores[cod]), "@v", [V]) VAR f = FILTER(t, [@v] >= a && [@v] <= b) RETURN '
MEDIDAS = {
    "V": "SUM(Vendas[valor])", "Baixado": "CALCULATE([V], USERELATIONSHIP(Cal[data], Vendas[baixa]))",
    "BaixadoAte": "CALCULATE([V], USERELATIONSHIP(Cal[data], Vendas[baixa]), ALL(Cal[data]), Cal[data] <= MAX(Cal[data]))",
    "MesNaBaixa": "CALCULATE(SUMX(Vendas, Vendas[mes_venda]), USERELATIONSHIP(Cal[data], Vendas[baixa]))",
    "Entraram": "CALCULATE(DISTINCTCOUNT(Vendedores[cod]), TREATAS(VALUES(Cal[data]), Vendedores[entrada]))",
    "EntraramVar": "VAR d = VALUES(Cal[data]) RETURN CALCULATE(DISTINCTCOUNT(Vendedores[cod]), REMOVEFILTERS(Cal), TREATAS(d, Vendedores[entrada]))",
    "VendaDosNovos": "CALCULATE([V], TREATAS(VALUES(Cal[data]), Vendedores[entrada]))", "SoSul": 'CALCULATE([V], TREATAS({"Sul"}, Vendedores[area]))',
    "NaFaixa": NA_FAIXA + "COUNTROWS(f)", "ValorNaFaixa": NA_FAIXA + "SUMX(f, [@v])", "ParteDaFaixa": 'DIVIDE([NaFaixa], SUMX(ALLSELECTED(Faixas), [NaFaixa]))',
    "Grandes": "CALCULATE([V], FILTER(VALUES(Vendedores[cod]), [V] > 25))", "GrandesNoTotal": "CALCULATE([V], FILTER(ALL(Vendedores[cod]), [V] > 25))",
    "Media": "AVERAGEX(VALUES(Vendedores[cod]), [V])", "MediaCadastro": "AVERAGEX(DISTINCT(Vendedores[cod]), [V])", "PorLinha": "SUMX(Vendedores, [V])", "Maior": "MAXX(ALL(Vendedores[cod]), [V])", "SemTransicao": "SUMX(VALUES(Vendedores[cod]), SUM(Vendas[valor]))",
    "Demora": "COUNTROWS(FILTER(VALUES(Vendedores[cod]), VAR a = CALCULATE(MIN(Vendedores[entrada])) VAR b = CALCULATE(MAX(Vendas[data]), REMOVEFILTERS(Cal)) RETURN DATEDIFF(a, b, DAY) > 5))",
    "ComCodigo": 'CALCULATE(COUNTROWS(Vendedores), TRIM(Vendedores[registro]) <> "")', "EtapaAlta": "CALCULATE([V], INT(Vendas[etapa]) >= 4)", "JaVenderam": "CALCULATE(COUNTROWS(Vendedores), Vendedores[primeira] <= MAX(Cal[data]))",
    "SemFiltro": "CALCULATE([V], ALLCROSSFILTERED(Vendas), Vendas[valor] > 10)", "Selecionados": "SUMX(VALUES(Vendedores[cod]), CALCULATE([V], ALLSELECTED(Vendedores)))",
}


def modelo(**cal):
    def tab(n, cols, ms=(), **k):
        fonte = k.get("fonte") or {"type": "m", "expression": "x"}
        return {"name": n, "columns": [({"type": "calculated", "expression": c[2]} if len(c) > 2 else {"sourceColumn": f"[{c[0]}]" if k else c[0]}) | {"name": c[0], "dataType": c[1]} for c in cols],
                "measures": [{"name": a, "expression": b} for a, b in dict(ms).items()], "partitions": [{"name": "p", "source": fonte}]}
    linhas = ", ".join(f'{{"{a}", {b}, {c}}}' for a, b, c in FAIXAS)
    m = L.ler_tmsl({"model": {"culture": "pt-BR", "tables": [
        tab("Vendas", [("vend", "string"), ("data", "dateTime"), ("baixa", "dateTime"), ("valor", "int64"), ("etapa", "string"), ("mes_venda", "int64", "MONTH(RELATED(Cal[data]))")], MEDIDAS),
        tab("Vendedores", [("cod", "string"), ("nome", "string"), ("area", "string"), ("entrada", "dateTime"), ("registro", "string"), ("primeira", "dateTime", "CALCULATE(MIN(Vendas[data]))")]),
        tab("Cal", [("data", "dateTime"), ("mes", "int64", "MONTH([data])")]), tab("Faixas", [("faixa", "string"), ("de", "int64"), ("ate", "int64")], fonte={"type": "calculated", "expression": f'DATATABLE("faixa", STRING, "de", INTEGER, "ate", INTEGER, {{{linhas}}})'})],
        "relationships": [{"name": "a", "fromTable": "Vendas", "fromColumn": "vend", "toTable": "Vendedores", "toColumn": "cod"}, {"name": "b", "fromTable": "Vendas", "fromColumn": "data", "toTable": "Cal", "toColumn": "data"},
                          {"name": "c", "fromTable": "Vendas", "fromColumn": "baixa", "toTable": "Cal", "toColumn": "data", "isActive": False}]}})
    or_ = L.linhagem(m)
    for t in m["tabelas"]:
        m["tabelas"][t]["origem"] = or_[t] if t == "Faixas" else {"conector": "Databricks", "objeto": f"c.s.{t.lower()}", "sql": None, "renomes": {}, "filtros": [], "pendencias": [], **(cal if t == "Cal" else {})}
    return m


def banco(dias=None):
    return P.conexao({"c.s.vendas": ([("vend", "VARCHAR"), ("data", "DATE"), ("baixa", "DATE"), ("valor", "INT"), ("etapa", "VARCHAR")], VENDAS),
                      "c.s.vendedores": ([("cod", "VARCHAR"), ("nome", "VARCHAR"), ("area", "VARCHAR"), ("entrada", "DATE"), ("registro", "VARCHAR")], VENDEDORES), "c.s.cal": ([("data", "DATE")], [(d,) for d in dias or DIAS])})


CAD = {v[0]: v for v in VENDEDORES}


def vendas(mes=None, vend=None, por=1):
    """As vendas do contexto. vend: condição sobre o cadastro; a venda sem cadastro só entra quando não há condição."""
    return [v for v in VENDAS if (mes is None or v[por] and v[por].month == mes) and (vend is None or v[0] in CAD and vend(CAD[v[0]]))]


def soma(ls):
    return sum(v[3] for v in ls) if ls else None


def por_vend(ls, orfas=True):
    """{código: soma} de cada vendedor do cadastro que vendeu; a venda sem cadastro vai numa linha em branco."""
    r = {}
    for v in ls:
        if v[0] in CAD or orfas:
            k = v[0] if v[0] in CAD else None
            r[k] = r.get(k, 0) + v[3]
    return r


def testes(ok) -> None:
    import importlib.util
    col = lambda t, n: {"t": "col", "tabela": t, "nome": n}                  # noqa: E731
    med = lambda n: {"t": "med", "tabela": "Vendas", "nome": n}              # noqa: E731
    em = lambda t, n, *vs: {"campo": col(t, n), "cond": [["in", col(t, n), list(vs)]]}      # noqa: E731

    def caso(nome, f):
        """Um erro no meio do caso também o reprova, sem derrubar os outros."""
        try:
            certo = f()
        except Exception as e:                       # noqa: BLE001
            certo, nome = False, f"{nome} ({type(e).__name__}: {str(e)[:120]})"
        ok(nome, certo)

    def recusa(n, m=None, g=()):
        try:
            X.traduzir_visual(m or modelo(), list(g), [med(n)])
        except X.NaoTraduz as e:
            return str(e)
        return ""
    # --- leitura
    caso("DATATABLE: vira as mesmas linhas, e a primeira coluna sem repetição é a chave", lambda: L._datatable('DATATABLE("n", STRING, "k", INTEGER, {{"a""b", -1}, {"a""b", 2}})')["chave"] == "k")
    caso("DATATABLE com conta ou data no meio continua pendente", lambda: L._datatable('DATATABLE("k", INTEGER, {{1 + 1}})') is None and L._datatable('DATATABLE("k", DATETIME, {{"2026-01-01"}})') is None)
    m_ = lambda s: L.origem_m('let a = Databricks.Catalogs("h", "p", []), b = a{[Name="c",Kind="Database"]}[Data], c = b{[Name="s",Kind="Schema"]}[Data], d = c{[Name="cal",Kind="Table"]}[Data], ' + s + " in f", {})      # noqa: E731
    ate_hoje = 'e = Table.SelectRows(d, each [data] <= Date.From(DateTime.LocalNow())), f = Table.AddColumn(e, "mes", each Date.Month([data]), Int64.Type)'
    caso("Power Query: o filtro até hoje e a coluna tirada da data são lidos", lambda: (lambda o: o["filtros"] == [["data", "<=", "current_date()"]] and o["novas"] == {"mes": ["MONTH({})", "data"]} and not o["pendencias"])(m_(ate_hoje)))
    caso("Power Query: a coluna com outra conta deixa a tabela pendente", lambda: any("Table.AddColumn" in p for p in m_('f = Table.AddColumn(d, "x", each [a] * 2)')["pendencias"]) and any("AddColumn" in p for p in m_(ate_hoje.replace("f = ", "z = ") + ', f = Table.AddColumn(z, "x", each [a] * 2)')["pendencias"]))
    sub = {"From": [{"Name": "v", "Entity": "Vendas"}], "OrderBy": [{"Direction": 2, "Expression": {"Measure": {"Expression": {"SourceRef": {"Source": "v"}}, "Property": "V"}}}], "Top": 2}
    onde = [{"Condition": {"In": {"Expressions": [], "Table": {"SourceRef": {"Source": "subquery"}}}}}]
    topn = lambda **k: {"type": "TopN", "field": {"Column": {"Expression": {"SourceRef": {"Entity": "Vendedores"}}, "Property": "nome"}}, "filter": {"From": [{"Name": "subquery", "Expression": {"Subquery": {"Query": {**sub, **k}}}}], "Where": onde}}      # noqa: E731

    def plano(cat, *ms, **k):
        ref = lambda c: {("Measure" if c["t"] == "med" else "Column"): {"Expression": {"SourceRef": {"Entity": c["tabela"]}}, "Property": c["nome"]}}      # noqa: E731
        v = {"name": "b", "position": {"x": 0, "y": 0, "width": 9, "height": 9}, "filterConfig": {"filters": [topn(**k)]}, "visual": {"visualType": "barChart", "query": {"queryState": {
            "Category": {"projections": [{"field": ref(cat), "queryRef": cat["nome"]}]}, "Y": {"projections": [{"field": ref(med(n)), "queryRef": n} for n in ms]}}}}}
        rel = L.ler_pbir({"pages/p/page.json": json.dumps({"displayName": "P"}), "pages/p/visuals/b/visual.json": json.dumps(v)})
        return Q.Plano({"nome": "r", "modelo": modelo(), "relatorio": rel, "avisos": []}).dic()
    estado = lambda *a, **k: plano(*a, **k)["fidelidade"][0]["estado"]       # noqa: E731
    nome = col("Vendedores", "nome")
    caso("Top N: a categoria e a medida do próprio visual são traduzidas; outra medida, outra categoria ou os menores ficam pendentes", lambda: estado(nome, "V") != Q.PENDENTE and [estado(nome, "Baixado"), estado(col("Vendedores", "area"), "V"),
         estado(nome, "V", "Baixado"), estado(nome, "V", OrderBy=[{**sub["OrderBy"][0], "Direction": 1}])] == [Q.PENDENTE] * 4)
    # --- recusas
    sem = modelo()
    sem["relacoes"] = [r for r in sem["relacoes"] if r["ativa"]]
    caso("USERELATIONSHIP sem a relação no modelo fica pendente", lambda: "sem relação no modelo" in recusa("Baixado", sem))
    volta = modelo()
    volta["relacoes"] += [{**volta["relacoes"][0], "de": ["Vendedores", "entrada"], "para": ["Cal", "data"]}]
    caso("USERELATIONSHIP com outro caminho ativo entre as tabelas fica pendente", lambda: "outro caminho" in recusa("Baixado", volta))
    caso("USERELATIONSHIP: a coluna calculada que lê o calendário fica pendente, porque foi feita com a relação de sempre", lambda: "USERELATIONSHIP" in recusa("MesNaBaixa"))
    caso("ALLSELECTED dentro de um cálculo valor a valor fica pendente", lambda: "ALLSELECTED" in recusa("Selecionados"))
    if not importlib.util.find_spec("duckdb"):
        return
    con, m = banco(), modelo()

    def roda(grupos, *ms, filtros=(), **k):
        return P.rodar(con, X.traduzir_visual(m, grupos, [med(n) for n in ms], filtros, **k)["sql"])[1]
    mes, area, cod, faixa = col("Cal", "mes"), col("Vendedores", "area"), col("Vendedores", "cod"), col("Faixas", "faixa")
    limpa = lambda d: {k: v for k, v in d.items() if v is not None}          # noqa: E731
    por_mes = lambda f: limpa({n: f(n) for n in (1, 2, 3)})                  # noqa: E731
    # --- relação trocada
    caso("USERELATIONSHIP: a soma sai pelo mês da baixa, e a outra medida continua pelo mês da venda", lambda: {a: (b, c) for a, b, c in roda([mes], "Baixado", "V") if a} == {n: (soma(vendas(n, por=2)), soma(vendas(n))) for n in (1, 2, 3)})
    caso("USERELATIONSHIP com acumulado: soma as baixas até o fim do mês", lambda: dict(x for x in roda([mes], "BaixadoAte") if x[0]) == por_mes(lambda n: soma([v for v in VENDAS if v[2] is None or v[2].month <= n])))      # a venda sem baixa também: no DAX, vazio <= data é verdadeiro
    caso("USERELATIONSHIP não vaza para a medida lida depois", lambda: roda([], "Baixado", "V", filtros=[em("Cal", "mes", 3)]) == [(soma(vendas(3, por=2)), soma(vendas(3)))])
    # --- TREATAS
    entraram = lambda n: len([v for v in VENDEDORES if v[3] and v[3].month == n]) or None      # noqa: E731
    caso("TREATAS: conta quem entrou no mês, sem relação com o calendário", lambda: dict(x for x in roda([mes], "Entraram") if x[0]) == por_mes(entraram))
    caso("TREATAS com a tabela guardada em variável vale como estava antes do REMOVEFILTERS", lambda: dict(x for x in roda([mes], "EntraramVar") if x[0]) == por_mes(entraram))
    caso("TREATAS filtra o cadastro, e por ele o fato", lambda: dict(x for x in roda([mes], "VendaDosNovos") if x[0]) == por_mes(lambda n: soma(vendas(n, lambda c: c[3] and c[3].month == n))))
    caso("TREATAS com valores escritos na fórmula", lambda: roda([], "SoSul") == [(soma(vendas(None, lambda c: c[2] == "Sul")),)])
    # --- valor a valor

    def conta(a, b, ls, cad=(*CAD, None)):
        """Quem não vendeu tem medida vazia, e no DAX vazio >= 0 é verdadeiro: conta na faixa que começa em zero."""
        r = por_vend(ls)
        return [r.get(c, 0) for c in cad if a <= r.get(c, 0) <= b]
    caso("ADDCOLUMNS e FILTER: quantos vendedores em cada faixa, e quanto venderam", lambda: {f: (n, v) for f, n, v in roda([faixa], "NaFaixa", "ValorNaFaixa")} == {f: (len(x), sum(x)) for f, a, b in FAIXAS if (x := conta(a, b, VENDAS))})
    caso("a faixa respeita o filtro do visual: muda com o mês e com a área", lambda: dict(roda([faixa], "NaFaixa", filtros=[em("Cal", "mes", 2)])) == {f: len(x) for f, a, b in FAIXAS if (x := conta(a, b, vendas(2)))}
         and dict(roda([faixa], "NaFaixa", filtros=[em("Vendedores", "area", "Norte")])) == {f: len(x) for f, a, b in FAIXAS if (x := conta(a, b, vendas(None, lambda c: c[2] == "Norte"), ("V3", "V4", "V5")))})
    caso("a parte de cada faixa no total: a linha da tabela entra no lugar do filtro do gráfico", lambda: abs(sum(v for _, v in roda([faixa], "ParteDaFaixa")) - 1) < 1e-9 and len(roda([faixa], "ParteDaFaixa")) == 3)
    caso("a mesma parte, com o gráfico por outra coluna da tabela", lambda: sorted(v for _, v in roda([col("Faixas", "de")], "ParteDaFaixa")) == sorted(v for _, v in roda([faixa], "ParteDaFaixa")))
    tudo = por_vend(VENDAS)
    caso("FILTER com medida, como filtro do CALCULATE", lambda: roda([], "Grandes") == [(sum(v for v in tudo.values() if v > 25),)] and dict(roda([area], "Grandes")) == {"Sul": 60, "Norte": 105, None: 70})
    caso("FILTER com medida sobre ALL: a lista é a mesma em toda linha", lambda: dict(roda([cod], "GrandesNoTotal")) == {c: sum(v for v in tudo.values() if v > 25) for c in [*CAD, None]})
    caso("AVERAGEX por vendedor: VALUES conta a venda sem cadastro, DISTINCT não", lambda: roda([], "Media", "MediaCadastro") == [(sum(tudo.values()) / len(tudo), sum(por_vend(VENDAS, False).values()) / len(por_vend(VENDAS, False)))])
    caso("a linha em branco some quando há filtro no cadastro", lambda: dict(roda([area], "Media")) == {"Sul": 30.0, "Norte": 52.5, None: 70.0} and roda([], "Media", filtros=[em("Vendedores", "area", "Norte")]) == [(52.5,)])
    caso("SUMX sobre a tabela inteira com medida: uma vez por linha do cadastro, sem a linha em branco", lambda: roda([], "PorLinha") == [(sum(por_vend(VENDAS, False).values()),)])
    caso("MAXX sobre ALL: o maior de todos, em cada linha", lambda: set(roda([cod], "Maior")) == {(c, max(tudo.values())) for c in [*CAD, None]})
    caso("soma escrita sem CALCULATE não é filtrada pelo valor da linha", lambda: roda([], "SemTransicao", filtros=[em("Vendedores", "area", "Sul")]) == [(2 * soma(vendas(None, lambda c: c[2] == "Sul")),)])
    ultima = {c: max((v[1] for v in VENDAS if v[0] == c), default=None) for c in CAD}
    caso("VAR e CALCULATE dentro do FILTER, com REMOVEFILTERS", lambda: roda([], "Demora", filtros=[em("Cal", "mes", 1)]) == [(len([c for c, u in ultima.items() if u and CAD[c][3] and (u - CAD[c][3]).days > 5]),)])
    # --- condições e colunas
    caso("TRIM na condição do CALCULATE", lambda: roda([], "ComCodigo") == [(len([v for v in VENDEDORES if (v[4] or "").strip()]),)])
    caso("INT de um código em texto na condição do CALCULATE compara como número", lambda: roda([], "EtapaAlta") == [(soma([v for v in VENDAS if int(v[4]) >= 4]),)])
    caso("ALLCROSSFILTERED tira o filtro que chega de outra tabela", lambda: roda([], "SemFiltro", filtros=[em("Cal", "mes", 1), em("Vendedores", "area", "Sul")]) == [(soma([v for v in VENDAS if v[3] > 10]),)])
    primeira = {c: min((v[1] for v in VENDAS if v[0] == c), default=None) for c in CAD}
    caso("coluna calculada que agrega o fato: o filtro da tela não muda o valor dela", lambda: dict(x for x in roda([mes], "JaVenderam", filtros=[em("Vendedores", "area", "Norte")]) if x[0]) == por_mes(lambda n: len([c for c, d in primeira.items() if CAD[c][2] == "Norte" and (d is None or d.month <= n)]) or None))
    # --- tela
    esc = [{"campo": area, "parametro": "area"}]
    tela = lambda n: dict(roda([], n, escolhas=esc, modo="html"))            # noqa: E731
    certo = {"Sul": lambda c: c[2] == "Sul", "Norte": lambda c: c[2] == "Norte", X.TODOS: None}
    caso("filtro da tela no HTML: a média por vendedor sai certa em Todos e em cada opção", lambda: tela("Media") == {k: sum(x.values()) / len(x) for k, f in certo.items() if (x := por_vend(vendas(None, f)))})
    caso("filtro da tela no HTML: TREATAS e FILTER com medida também", lambda: tela("Entraram") == {X.TODOS: 4, "Sul": 2, "Norte": 2} and tela("Grandes") == {k: sum(v for v in por_vend(vendas(None, f)).values() if v > 25) for k, f in certo.items()})
    empate = [("a", 5), ("b", 5), ("c", 3)]
    c2 = P.conexao({"c.s.vendas": ([("vend", "VARCHAR"), ("data", "DATE"), ("baixa", "DATE"), ("valor", "INT"), ("etapa", "VARCHAR")], [(a, DIAS[0], None, v, "1") for a, v in empate]),
                    "c.s.vendedores": ([("cod", "VARCHAR"), ("nome", "VARCHAR"), ("area", "VARCHAR"), ("entrada", "DATE"), ("registro", "VARCHAR")], [(a, a, "x", None, None) for a, _ in empate])})
    caso("Top N com empate traz os empatados, como no Power BI", lambda: sorted(P.rodar(c2, X.traduzir_visual(m, [nome], [med("V")], limite=1, empates=True)["sql"])[1]) == [("a", 5), ("b", 5)] and "RANK()" in str(plano(nome, "V")["datasets"]))
    hoje = dt.date.today()
    c3, ate = banco([hoje - dt.timedelta(1), hoje, hoje + dt.timedelta(1)]), modelo(filtros=[["data", "<=", "current_date()"]], novas={"dia_": ["DAY({})", "data"]})
    ate["tabelas"]["Cal"]["colunas"]["dia_"] = {**ate["tabelas"]["Cal"]["colunas"]["data"], "tipo": "int64", "fonte": "dia_"}
    caso("calendário até hoje: o dia de hoje entra, o de amanhã não, e a coluna tirada da data vale", lambda: sorted(x for x in P.rodar(c3, X.traduzir_visual(ate, [col("Cal", "data"), col("Cal", "dia_")], [])["sql"])[1] if x[0]) == [(d, d.day) for d in (hoje - dt.timedelta(1), hoje)])
    for c in (con, c2, c3):
        c.close()


def testar() -> int:
    cs = []
    testes(lambda n, c: cs.append(bool(c)) or print(f"{'ok   ' if c else 'FALHA'} {n}"))
    print(f"{sum(cs)} de {len(cs)} testes das fórmulas passaram")
    return 0 if cs and all(cs) else 1


if __name__ == "__main__":
    sys.path[:0] = ["governanca"]
    sys.exit(testar() if sys.argv[1:] == ["testar"] else (print("uso: testes_formulas.py testar") or 2))

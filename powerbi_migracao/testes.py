"""Testes sem rede: leitura de cada tipo de arquivo, o link simulado, a tradução contra contas à parte, as três saídas,
as travas (dado pessoal, escrita, HTML malicioso) e a conferência. O DuckDB é opcional: sem ele, as contas são puladas e o
resultado diz isso."""
from __future__ import annotations

import base64
import contextlib
import copy
import datetime as dt
import io
import json
import pathlib
import re
import tempfile
import zipfile

import dax as X
import desenho as Q
import leitor as L
import migrar as M
import prova as P

D = dt.date
COLS = {"Vendas": [("data", "dateTime"), ("loja", "int64"), ("valor", "double"), ("qtd", "int64"), ("custo", "double")], "Lojas": [("id", "int64"), ("uf", "string"), ("peso", "double")],
        "Cal": [("data", "dateTime"), ("mes", "string"), ("n", "int64"), ("ano", "int64")]}
MEDIDAS = {"V": "SUM(Vendas[valor])", "Receita": "SUMX(Vendas, Vendas[qtd] * Vendas[valor])", "Parte": "DIVIDE([V], CALCULATE([V], ALL(Lojas)))", "ParteSel": "DIVIDE([V], CALCULATE([V], ALLSELECTED(Lojas[uf])))",
           "SP": 'CALCULATE([V], Lojas[uf] = "SP")', "SPk": 'CALCULATE([V], KEEPFILTERS(Lojas[uf] = "SP"))', "Grandes": "CALCULATE(COUNTROWS(Vendas), FILTER(Vendas, Vendas[valor] >= 100))",
           "Mg": "SUM(Vendas[Margem])", "AnoAntes": "CALCULATE([V], SAMEPERIODLASTYEAR(Cal[data]))", "LojasVenda": "DISTINCTCOUNT(Vendas[loja])", "Faixa": 'SWITCH(TRUE(), [V] >= 300, "A", [V] >= 100, "B", "C")',
           "Tri": "CALCULATE([V], DATESINPERIOD(Cal[data], MAX(Cal[data]), -3, MONTH))", "Media": "AVERAGEX(Vendas, Vendas[valor] * RELATED(Lojas[peso]))",
           "Rk": "RANKX(ALL(Lojas), [V])", "UR": "CALCULATE([V], USERELATIONSHIP(Vendas[data], Cal[data]))"}


def tmsl(m_extra=None, rls=False) -> dict:
    """Modelo pequeno no formato do .pbit (DataModelSchema)."""
    def fonte(t):
        return ['let', '    Fonte = Databricks.Catalogs(Servidor, Caminho, [Catalog=null]),', '    c = Fonte{[Name="c",Kind="Database"]}[Data],', '    s = c{[Name="s",Kind="Schema"]}[Data],',
                f'    t = s{{[Name="{t.lower()}",Kind="Table"]}}[Data]', 'in', '    t']
    ts = []
    for t, cs in COLS.items():
        x = {"name": t, "columns": [{"name": c, "dataType": ti, "sourceColumn": c} for c, ti in cs], "partitions": [{"name": "p", "source": {"type": "m", "expression": fonte(t)}}]}
        if t == "Vendas":
            x["columns"] += [{"type": "calculated", "name": "Margem", "dataType": "double", "expression": "Vendas[valor] - Vendas[custo]"}, {"type": "calculated", "name": "Porte", "dataType": "string", "expression": 'IF(Vendas[valor] >= 100, "Grande", "Pequena")'}]
            x["measures"] = [{"name": n, "expression": d, "formatString": "0.0%" if "Parte" in n else "R$ #,0.00"} for n, d in {**MEDIDAS, **(m_extra or {})}.items()]
        if t == "Cal":
            x["dataCategory"] = "Time"
            next(c for c in x["columns"] if c["name"] == "mes")["sortByColumn"] = "n"
        ts.append(x)
    return {"model": {"tables": ts, "expressions": [{"name": "Servidor", "expression": '"exemplo" meta [IsParameterQuery=true]'}, {"name": "Caminho", "expression": '"/sql" meta [IsParameterQuery=true]'}],
                      "relationships": [{"name": "a", "fromTable": "Vendas", "fromColumn": "loja", "toTable": "Lojas", "toColumn": "id"}, {"name": "b", "fromTable": "Vendas", "fromColumn": "data", "toTable": "Cal", "toColumn": "data"}],
                      **({"roles": [{"name": "Regional", "tablePermissions": [{"name": "Lojas", "filterExpression": '[uf] = "SP"'}]}]} if rls else {})}}


def _sel(alias, nome, med=False):
    return {("Measure" if med else "Column"): {"Expression": {"SourceRef": {"Source": alias}}, "Property": nome}, "Name": f"{alias}.{nome}"}


def visual_antigo(tipo, papeis, titulo=None, x=0, y=0, w=400, h=250, ordem=None, filtros=None, objs=None):
    """papeis: {papel: [(tabela, campo, é medida)]}"""
    tabs = sorted({t for cs in papeis.values() for t, *_ in cs})
    sel = {f"{t}.{c}": _sel(t, c, m) for cs in papeis.values() for t, c, m in cs}
    sv = {"visualType": tipo, "projections": {p: [{"queryRef": f"{t}.{c}"} for t, c, _ in cs] for p, cs in papeis.items()},
          "prototypeQuery": {"From": [{"Name": t, "Entity": t} for t in tabs], "Select": list(sel.values()), "OrderBy": ordem or []}, "objects": objs or {}}
    if titulo:
        sv["vcObjects"] = {"title": [{"properties": {"text": {"expr": {"Literal": {"Value": "'" + titulo.replace("'", "''") + "'"}}}}}]}
    return {"x": x, "y": y, "width": w, "height": h, "config": json.dumps({"name": titulo or tipo, "singleVisual": sv}), "filters": json.dumps(filtros or [])}


def filtro_in(t, c, vs, tipo="Categorical"):
    return {"type": tipo, "expression": {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}},
            "filter": {"From": [{"Name": "x", "Entity": t}], "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "x"}}, "Property": c}}], "Values": [[{"Literal": {"Value": f"'{v}'"}}] for v in vs]}}}]}}


def layout(visuais, filtros=None) -> dict:
    return {"sections": [{"name": "s1", "displayName": "Vendas", "width": 1280, "height": 720, "filters": "[]", "config": "{}", "visualContainers": visuais}], "filters": json.dumps(filtros or [])}


def arquivo(lay, modelo=None, extra=None) -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("Report/Layout", json.dumps(lay).encode("utf-16-le"))
        if modelo:
            z.writestr("DataModelSchema", json.dumps(modelo).encode("utf-16-le"))
        for n, c in (extra or {}).items():
            z.writestr(n, c)
    return b.getvalue()


V = ("Vendas", "V", True)
UF = ("Lojas", "uf", False)


def visuais_teste():
    data = [("Cal", "data", False)]
    return [visual_antigo("card", {"Values": [V]}, "Total", 0, 0, 300, 100), visual_antigo("slicer", {"Values": [UF]}, "UF", 320, 0, 200, 100), visual_antigo("slicer", {"Values": data}, "Período", 540, 0, 200, 100),
            visual_antigo("donutChart", {"Category": [UF], "Y": [V]}, "Por UF", 0, 120), visual_antigo("lineClusteredColumnComboChart", {"Category": [("Cal", "mes", False)], "Y": [V], "Y2": [("Vendas", "Parte", True)]}, "Combo", 420, 120),
            visual_antigo("pivotTable", {"Rows": [UF], "Columns": [("Cal", "ano", False)], "Values": [V]}, "Matriz", 840, 120), visual_antigo("tableEx", {"Values": [UF, V, ("Vendas", "Receita", True)]}, "Tabela", 0, 400),
            visual_antigo("tableEx", {"Values": [UF, ("Vendas", "Rk", True)]}, "Ranking", 420, 400), visual_antigo("image", {}, None, 1100, 0, 100, 50), visual_antigo("funnel", {"Category": [UF], "Y": [V]}, "Funil", 840, 400),
            visual_antigo("clusteredColumnChart", {"Category": [UF], "Y": [V]}, "Só SP", 0, 660, filtros=[filtro_in("Lojas", "uf", ["SP"])]),
            visual_antigo("clusteredColumnChart", {"Category": [UF], "Y": [V]}, "Topo", 420, 660, filtros=[{"type": "TopN", "expression": {"Column": {"Expression": {"SourceRef": {"Entity": "Lojas"}}, "Property": "uf"}}, "filter": {"From": [], "Where": []}}])]


VENDAS = [(D(2025, 1, 10), 1, 100., 2, 40.), (D(2025, 2, 5), 2, 50., 1, 20.), (D(2026, 1, 12), 1, 200., 1, 90.), (D(2026, 1, 20), 2, 80., 3, 30.), (D(2026, 2, 3), 3, 120., 1, 60.), (D(2026, 3, 1), 9, 10., 1, 1.)]


def banco():
    dias = [D(2025, 1, 1) + dt.timedelta(i) for i in range(730)]
    nomes = "jan fev mar abr mai jun jul ago set out nov dez".split()
    return P.conexao({"c.s.vendas": ([("data", "DATE"), ("loja", "INT"), ("valor", "DOUBLE"), ("qtd", "INT"), ("custo", "DOUBLE")], VENDAS),
                      "c.s.lojas": ([("id", "INT"), ("uf", "VARCHAR"), ("peso", "DOUBLE")], [(1, "SP", 1.), (2, "RJ", 2.), (3, "SP", 1.)]),
                      "c.s.cal": ([("data", "DATE"), ("mes", "VARCHAR"), ("n", "INT"), ("ano", "INT")], [(d, nomes[d.month - 1], d.month, d.year) for d in dias])})


def executor_de(con):
    def ex(sql):
        try:
            c, ls = P.rodar(con, sql)
        except Exception as e:             # noqa: BLE001
            return "FAILED", str(e), []
        return "SUCCEEDED", "", [dict(zip(c, (None if x is None else str(x) for x in ln))) for ln in ls]
    return ex


def lido(b, **k):
    inv = L.ler_zip(b, **k)
    for n, o in L.linhagem(inv["modelo"]).items():
        inv["modelo"]["tabelas"][n]["origem"] = o
    inv["nome"] = "Teste"
    return inv


def erro(f, *a, tipo=(L.Erro, X.NaoTraduz, SystemExit), **k) -> str:
    try:
        f(*a, **k)
    except tipo as e:
        return str(e) or type(e).__name__
    return ""


def grandes(ok):
    """.pbix com modelo grande: abre pelo disco, confere o espaço, limpa o temporário e entrega as páginas se o modelo não abrir."""
    import errno
    import pathlib
    import shutil
    import sys
    import tempfile
    import types
    usos, vazio, guarda = [], types.SimpleNamespace(to_dict=lambda _: []), (L.GRANDE, sys.modules.get("pbixray"), shutil.disk_usage)
    colunas = types.SimpleNamespace(to_dict=lambda _: [{"TableName": "F", "Name": "k", "DataType": 6}])

    class Falso:
        falha = None

        def __init__(self, caminho, on_disk=False, temp_dir=None):
            self.tmschema_columns = colunas
            usos.append({"disco": on_disk, "pasta": temp_dir, "fechou": False, "caminho": caminho, "bytes": pathlib.Path(caminho).stat().st_size})
            if temp_dir:
                (pathlib.Path(temp_dir) / "x.pbixray").write_bytes(b"dado descompactado")
            if Falso.falha:
                raise Falso.falha

        def __getattr__(self, _):
            return vazio

        def __enter__(self):
            return self

        def __exit__(self, *a):
            usos[-1]["fechou"] = True
            return False

    with tempfile.TemporaryDirectory() as tmp:
        p = pathlib.Path(tmp) / "r.pbix"
        p.write_bytes(arquivo(layout(visuais_teste()), extra={"DataModel": bytes(range(256)) * 40}))
        sys.modules["pbixray"] = types.SimpleNamespace(PBIXRay=Falso)
        try:
            ok("modelo pequeno abre na memória, como antes", L.ler(str(p))["modelo"]["tabelas"] and not usos[-1]["disco"])
            aberto, tempfile.NamedTemporaryFile = tempfile.NamedTemporaryFile, None          # no Windows, a biblioteca não abre um arquivo que ainda está aberto aqui
            try:
                lido_dos_bytes = L._abrir_pbixray(p.read_bytes())
            except TypeError:
                lido_dos_bytes = None
            finally:
                tempfile.NamedTemporaryFile = aberto
            ok(".pbix de dentro de um .zip abre de um arquivo já fechado, que some no fim (L168)", lido_dos_bytes and lido_dos_bytes["tabelas"] and usos[-1]["bytes"] == p.stat().st_size and not pathlib.Path(usos[-1]["caminho"]).exists())
            L.GRANDE = 10
            inv = L.ler(str(p))
            ok("modelo grande abre pelo disco, sem limite de tamanho", inv["modelo"]["tabelas"] and usos[-1]["disco"] and usos[-1]["fechou"])
            ok("modelo grande: a pasta temporária some no fim", usos[-1]["pasta"] and not pathlib.Path(usos[-1]["pasta"]).exists())
            textos = []
            for e in (ValueError("conteúdo sigiloso"), MemoryError(), OSError(errno.ENOSPC, "cheio")):
                Falso.falha = e
                inv = L.ler(str(p))
                textos.append(" ".join(inv["avisos"]))
                ok(f"modelo que não abre ({type(e).__name__}): páginas e visuais continuam, e nada fica no disco",
                   len(inv["relatorio"]["paginas"][0]["visuais"]) == 12 and not inv["modelo"]["tabelas"] and ".pbit" in textos[-1] and not pathlib.Path(usos[-1]["pasta"]).exists())
            ok("modelo que não abre: o aviso diz o motivo, sem o texto do erro", "sigiloso" not in textos[0] and "memória" in textos[1] and "espaço" in textos[2])
            Falso.falha = None
            n = len(usos)
            shutil.disk_usage = lambda _: types.SimpleNamespace(free=100)
            inv = L.ler(str(p))
            ok("sem espaço para abrir, nem começa, e diz quanto falta", len(usos) == n and "TMPDIR" in " ".join(inv["avisos"]) and inv["relatorio"]["paginas"])
            shutil.disk_usage = guarda[2]
            m = pathlib.Path(tmp) / "m.pbit"
            m.write_bytes(arquivo(layout([]), tmsl()))
            inv = L.ler(str(p), str(m))
            ok("com --modelo, o modelo de dentro do .pbix nem é aberto", len(usos) == n and len(inv["modelo"]["tabelas"]) == 3 and not inv["avisos"])
            del sys.modules["pbixray"]
            sys.modules["pbixray"] = None
            ok("sem a biblioteca, continua dizendo como rodar", "uv run" in erro(L.ler, str(p)))
        finally:
            L.GRANDE, shutil.disk_usage = guarda[0], guarda[2]
            sys.modules.pop("pbixray", None)
            if guarda[1]:
                sys.modules["pbixray"] = guarda[1]


def logins(ok):
    """Login sem o Azure CLI: a página da Microsoft e o navegador são simulados; a volta em localhost é de verdade."""
    import shutil
    import ssl
    import subprocess
    import threading
    import types
    import urllib.error
    import urllib.parse
    import urllib.request
    guarda, abrir_ = (shutil.which, subprocess.run, L.token_navegador, L.ESPERA_LOGIN), L._abrir
    paginas, trocas = [], []

    def visita(url):
        try:
            return urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url, timeout=5).read().decode()
        except urllib.error.HTTPError as e:
            return str(e.code)

    def navegador(volta, antes=None):
        def abrir(url):
            q = {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlsplit(url).query).items()}
            paginas.append((url, q))
            base = q["redirect_uri"].replace("localhost", "127.0.0.1")
            threading.Thread(target=lambda: ([visita(base + a) for a in (antes or [])], visita(base + "/?" + urllib.parse.urlencode({"state": q["state"], **volta}))), daemon=True).start()
        return abrir

    def trocar(c):
        trocas.append(c)
        return {"access_token": f"t{len(trocas)}", "refresh_token": "r", "expires_in": 3600}

    try:
        L._sessao.clear()
        L.ESPERA_LOGIN = 10
        t = L.token_navegador("https://a.test", navegador({"code": "bom"}, ["/favicon.ico", "/?code=falso&state=errado"]), trocar)
        url, q = paginas[0]
        ok("login sem Azure CLI: abre a página da Microsoft e recebe o acesso", t == "t1" and url.startswith("https://login.microsoftonline.com/organizations/") and q["scope"].startswith("https://a.test/.default"))
        ok("login: volta com outro estado é ignorada", trocas[0]["code"] == "bom")
        prova = base64.urlsafe_b64encode(__import__("hashlib").sha256(trocas[0]["code_verifier"].encode()).digest()).rstrip(b"=").decode()
        ok("login: o código só vale com o segredo desta máquina (PKCE), que não vai no endereço", q["code_challenge"] == prova and q["code_challenge_method"] == "S256" and trocas[0]["code_verifier"] not in url)
        L.token_navegador("https://a.test", navegador({"code": "x"}), trocar)
        L.token_navegador("https://b.test", navegador({"code": "x"}), trocar)
        ok("login: uma vez só para os dois serviços da Microsoft", len(paginas) == 1 and [c["grant_type"] for c in trocas] == ["authorization_code", "refresh_token"])
        L._sessao.clear()
        m = erro(L.token_navegador, "https://a.test", navegador({"error": "access_denied", "error_description": "AADSTS65001: conta fulano@empresa.test"}), trocar)
        ok("login recusado pela empresa: diz o código e as outras formas, sem a conta", "AADSTS65001" in m and "fulano" not in m and "PBI_CLIENT_ID" in m and "Baixar este arquivo" in m)
        L.ESPERA_LOGIN = 0.3
        ok("login que não termina: para e diz o que fazer", "a tempo" in erro(L.token_navegador, "https://a.test", lambda u: None, trocar))
        c = L._tls()
        ok("conexão com a Microsoft: certificado sempre verificado", c.verify_mode == ssl.CERT_REQUIRED and c.check_hostname)
        def cai(motivo):
            def f(*a):
                raise urllib.error.URLError(motivo)
            return f
        L._abrir = cai("CERTIFICATE_VERIFY_FAILED")
        ok("certificado da empresa não reconhecido: diz como resolver, no login e na leitura", "SSL_CERT_FILE" in erro(L._trocar, {}) and "SSL_CERT_FILE" in erro(L.pedir_http, "GET", L.PBI + "/x", "t"))
        L._abrir = cai("sem rota")
        ok("sem rede: erro claro, com a saída pelo arquivo", "proxy" in erro(L.pedir_http, "GET", L.PBI + "/x", "t"))
        L._abrir = abrir_
        chamadas = []
        L.token_navegador = lambda r: "do navegador"
        shutil.which = lambda n: None
        ok("sem o Azure CLI, entra pelo navegador", L.entrar("https://a.test") == "do navegador")
        shutil.which = lambda n: r"C:\\az.cmd"
        subprocess.run = lambda a, **k: chamadas.append(a[0]) or types.SimpleNamespace(returncode=0, stdout="do az\n")
        ok("com o Azure CLI e login, usa o dele, também no Windows", L.entrar("https://a.test") == "do az" and chamadas[0].endswith("az.cmd"))
        subprocess.run = lambda a, **k: types.SimpleNamespace(returncode=1, stdout="")
        ok("Azure CLI sem login: entra pelo navegador", L.entrar("https://a.test") == "do navegador")
    finally:
        L._abrir = abrir_
        shutil.which, subprocess.run, L.token_navegador, L.ESPERA_LOGIN = guarda
        L._sessao.clear()


def testar_grandes() -> int:
    casos = []
    for f in (grandes, logins):
        f(lambda n, c: casos.append(bool(c)) or print(("ok    " if c else "FALHA ") + n))
    print(f"{sum(casos)}/{len(casos)}")
    return 0 if casos and all(casos) else 1


def testar(exigir_contas=False) -> int:
    casos: list[tuple[str, bool]] = []
    ok = lambda n, c: casos.append((n, bool(c)))        # noqa: E731
    import importlib.util
    duck = importlib.util.find_spec("duckdb") is not None

    # leitura
    b = arquivo(layout(visuais_teste()), tmsl())
    inv = lido(b)
    ok(".pbit: 3 tabelas, 15 medidas, 2 relações e 12 visuais", [len(inv["modelo"]["tabelas"]), len(inv["modelo"]["tabelas"]["Vendas"]["medidas"]), len(inv["modelo"]["relacoes"]), len(inv["relatorio"]["paginas"][0]["visuais"])] == [3, 15, 2, 12])
    ok("a origem no Databricks sai da consulta M", inv["modelo"]["tabelas"]["Vendas"]["origem"]["objeto"] == "c.s.vendas")
    neg = L.ler(str(P.PBIP / "pos_venda_negocio.pbip"))
    ok("projeto .pbip: 8 tabelas, 51 medidas, cores do tema", len(neg["modelo"]["tabelas"]) == 8 and sum(len(t["medidas"]) for t in neg["modelo"]["tabelas"].values()) == 51 and neg["relatorio"]["tema"]["cores"])
    falso = lambda _: L.ler_tmsl(tmsl())               # noqa: E731
    ok(".pbix: o modelo vem da biblioteca pbixray (simulada)", len(lido(arquivo(layout([]), extra={"DataModel": b"x"}), abrir_modelo=falso)["modelo"]["tabelas"]) == 3)
    import sqlite3
    import types
    con = sqlite3.connect(":memory:")
    con.executescript("""CREATE TABLE [Table](ID, Name, DataCategory); INSERT INTO [Table] VALUES (1,'F',NULL),(2,'D',NULL);
        CREATE TABLE [Column](ID, TableID, ExplicitName, InferredName, SortByColumnID); INSERT INTO [Column] VALUES (10,1,'k',NULL,NULL);
        CREATE TABLE Measure(Name, TableID, FormatString); CREATE TABLE [Partition](TableID, Mode); INSERT INTO [Partition] VALUES (1,1),(2,4);
        CREATE TABLE RefreshPolicy(TableID); INSERT INTO RefreshPolicy VALUES (1); CREATE TABLE AlternateOf(ColumnID); INSERT INTO AlternateOf VALUES (10);""")
    df = lambda rs: types.SimpleNamespace(to_dict=lambda _: rs)               # noqa: E731
    def consulta(q, c=con):
        cur = c.execute(q)
        return df([dict(zip([d[0] for d in cur.description], r)) for r in cur.fetchall()])
    px = types.SimpleNamespace(tmschema_columns=df([{"TableName": t, "Name": "k", "DataType": 6} for t in "FD"]), dax_measures=None, dax_tables=None, m_parameters=None, rls=None, tmschema_levels=None,
                               power_query=df([{"TableName": t, "Expression": "x"} for t in "FD"]), _metadata=types.SimpleNamespace(source=types.SimpleNamespace(_db=types.SimpleNamespace(query=consulta))),
                               relationships=df([{"FromTableName": "F", "FromColumnName": "k", "ToTableName": "D", "ToColumnName": "k", "Cardinality": "M:1", "RelyOnReferentialIntegrity": 1}]))
    m = L.ler_pbixray(px)
    ok(".pbix: modo, incremental, agregação e integridade saem dos metadados", [m["tabelas"][t]["particao"]["modo"] for t in "FD"] == ["directQuery", "dual"] and m["tabelas"]["F"]["incremental"]
       and m["tabelas"]["F"]["agregacao"] and m["relacoes"][0]["integridade"] is True and m["ajustes"]["lidos"])
    con.execute("DROP TABLE [Partition]")
    ok(".pbix: sem conseguir ler os modos, fica como não lido", L.ler_pbixray(px)["ajustes"]["lidos"] is False)
    ok(".pbix ligado a modelo publicado avisa o que falta", "--modelo" in " ".join(lido(arquivo(layout([])))["avisos"]))
    ok("arquivo que não é .pbix explica o motivo", "confidencialidade" in erro(L.ler_zip, b"nada"))
    grandes(ok)
    logins(ok)
    import pacote
    pacote.testes(ok)
    import pedido
    pedido.testes(ok)
    import visoes
    visoes.testes(ok)
    import testes_relacoes
    testes_relacoes.testes(ok)
    import testes_formulas
    testes_formulas.testes(ok)
    import testes_busca
    testes_busca.testes(ok)
    import testes_periodo
    for x in testes_periodo.testar():
        ok(x, False)
    import testes_matriz
    for x in testes_matriz.testar():
        ok(x, False)
    import testes_dicas
    for x in testes_dicas.testar():
        ok(x, False)
    import proximo
    for x in proximo.testar():
        ok(x, False)
    import testes_botoes
    for x in testes_botoes.testar():
        ok(x, False)
    import testes_clique
    for x in testes_clique.testar():
        ok(x, False)
    import testes_moderno
    for x in testes_moderno.testar():
        ok(x, False)
    import testes_tela
    for x in testes_tela.testar():
        ok(x, False)
    import testes_recortes
    for x in testes_recortes.testar():
        ok(x, False)
    import testes_layout
    for x in testes_layout.testar():
        ok(x, False)
    import ponte
    for x in ponte.testar():
        ok("ponte: " + x, False)
    import testes_revisao
    for x in testes_revisao.testar():
        ok(x, False)
    import testes_formas
    testes_formas.testes(ok)
    ok("tema só aceita cor de verdade", L.tema({"x/RegisteredResources/t.json": json.dumps({"dataColors": ["red;}</style>", "#112233"], "background": "url(x)"})}) == {"cores": ["#112233"]})

    # link
    ws, rep, ds = ("1" * 8 + "-1111-1111-1111-" + c * 12 for c in "abc")
    url, pedidos = f"https://app.powerbi.com/groups/{ws}/reports/{rep}/pagina?x=1", []
    parte = lambda d: json.dumps({"definition": {"parts": [{"path": k, "payload": base64.b64encode(v.encode()).decode()} for k, v in d.items()]}}).encode()      # noqa: E731

    def http(met, u, tk, corpo=None, negar=False):
        pedidos.append(u)
        if u.endswith(f"/reports/{rep}"):
            return 200, {}, json.dumps({"name": "Do link", "datasetId": ds}).encode()
        if "Export" in u:
            return (200, {}, b) if negar == "so_fabric" else (403, {}, b"")
        if negar:
            return 403, {}, b""
        if "getDefinition" in u:
            return 202, {"x-ms-operation-id": "op-" + ("m" if "semanticModels" in u else "r"), "Retry-After": "0"}, b""
        if u.endswith("/result"):
            return 200, {}, parte({"model.bim": json.dumps(tmsl())}) if "op-m" in u else parte({"report.json": json.dumps(layout(visuais_teste()))})
        return 200, {}, b'{"status":"Succeeded"}'
    k = {"token": lambda r: "t", "esperar": lambda s: None}
    pelo = L.ler(url, http=http, **k)
    ok("link: relatório e modelo pela API do Fabric", pelo["nome"] == "Do link" and len(pelo["modelo"]["tabelas"]) == 3 and len(pelo["relatorio"]["paginas"][0]["visuais"]) == 12 and pelo["api"]["modelo"] == ds)
    ok("link: só fala com as duas APIs da Microsoft", all(u.startswith((L.FABRIC, L.PBI)) for u in pedidos) and erro(L.pedir_http, "GET", "https://exemplo.test/x", "t"))
    ok("link sem permissão no Fabric: baixa o .pbix", len(L.ler(url, http=lambda *a: http(*a, negar="so_fabric"), **k)["modelo"]["tabelas"]) == 3)
    ok("link sem nenhuma permissão diz o que pedir", "dono do relatório" in erro(L.ler, url, http=lambda *a: http(*a, negar=True), **k))
    ok("link público e link de aplicativo são explicados", "público" in erro(L.ler, "https://app.powerbi.com/view?r=abc", **k) and "aplicativo" in erro(L.ler, "https://app.powerbi.com/groups/me/apps/1/reports/2", **k))

    # tradução
    m = inv["modelo"]
    med = lambda n: {"t": "med", "tabela": "Vendas", "nome": n}            # noqa: E731
    col = lambda t, c: {"t": "col", "tabela": t, "nome": c}                # noqa: E731
    ok("RANKX é recusado, com o motivo, e USERELATIONSHIP da relação que já vale não muda nada", "RANKX" in erro(X.traduzir_visual, m, [], [med("Rk")]) and X.traduzir_visual(m, [], [med("UR")])["sql"].replace("ur", "v") == X.traduzir_visual(m, [], [med("V")])["sql"].replace("ur", "v"))
    for f, txt in (("CALCULATE([V], ALL(", "fim da fórmula"), ("[Não existe]", "não existe"), ("SUMX(Vendas, [V])", "transição"), ("PATH(Vendas[loja], Vendas[loja])", "PATH"), ("Vendas[valor]", "sem agregação")):
        m2 = copy.deepcopy(m)
        m2["tabelas"]["Vendas"]["medidas"]["T"] = {"dax": f, "formato": None, "descricao": "", "oculta": False}
        ok(f"fórmula {f!r} é recusada", txt in erro(X.traduzir_visual, m2, [], [med("T")]))
    m2 = copy.deepcopy(m)
    m2["relacoes"][0].update(dois_lados=True, um_para_um=True)
    ok("filtro nos dois sentidos de um para um é recusado", "dois sentidos" in erro(X.traduzir_visual, m2, [col("Vendas", "Porte")], [{"t": "agg", "func": "COUNT", "tabela": "Lojas", "nome": "id"}]))
    ok("texto com aspas não quebra o SQL", X.lit("d'água") == "'d''água'" and "\\'" in X.lit("a\\'b"))
    if duck:
        n, dif = P.provar()
        ok(f"as 51 medidas do projeto batem com a conta à parte ({n} valores)", n > 10000 and not dif)
        con = banco()

        def conta(g, ms, fs=(), **kk):
            return P.rodar(con, X.traduzir_visual(m, g, [med(x) for x in ms], fs, **kk)["sql"])[1]
        aprox = lambda a, b: len(a) == len(b) and all(P.iguais(x, y) for p, q in zip(a, b) for x, y in zip(p, q))       # noqa: E731
        ok("total: soma, SUMX, coluna calculada, RELATED, ano antes", aprox(conta([], ["V", "Receita", "Mg", "Media", "AnoAntes", "Grandes", "LojasVenda", "Faixa"]), [(560, 820, 319, 136, 150, 3, 4, "A")]))
        ok("por UF: ALL, KEEPFILTERS, filtro que troca e linha em branco", aprox(sorted(conta([col("Lojas", "uf")], ["V", "Parte", "SP", "SPk"]), key=str), sorted([("RJ", 130, 130 / 560, 420, None), ("SP", 420, 420 / 560, 420, 420), (None, 10, 10 / 560, 420, None)], key=str)))
        ok("ALLSELECTED respeita o filtro da página; ALL não", aprox(conta([col("Lojas", "uf")], ["V", "Parte", "ParteSel"], [{"cond": [["in", col("Lojas", "uf"), ["SP"]]]}]), [("SP", 420, .75, 1)]))
        tri = {(a, b): (v, t, aa) for a, b, v, t, aa in conta([col("Cal", "ano"), col("Cal", "mes")], ["V", "Tri", "AnoAntes"])}
        ok("por mês: três meses móveis e mesmo mês do ano antes", tri[2026, "fev"] == (120, 400, 50) and tri[2026, "mar"] == (10, 410, None) and tri[2026, "jan"] == (280, 280, 100))
        ok("mês em texto sai na ordem do calendário", [r[0] for r in conta([col("Cal", "mes")], ["V"])] == ["jan", "fev", "mar"])
        ok("limite (Top N) fica com os maiores", conta([col("Lojas", "uf")], ["V"], limite=1) == [("SP", 420)])
        ok("filtro em DAX escrito pelo agente", conta([], ["V"], [{"cond": [["dax", "Cal[data] >= DATE(2026, 1, 1)"]]}]) == [(410,)])

    # plano, decisões e saídas
    plano = Q.Plano(inv).dic()
    est = {f["visual"]: f for f in plano["fidelidade"]}
    ok("ranking e Top N viram pendência, não um número aproximado", est["Ranking"]["estado"] == est["Topo"]["estado"] == Q.PENDENTE and "RANKX" in est["Ranking"]["nota"] and "TopN" in est["Topo"]["nota"])
    ok("funil troca de desenho e diz; imagem fica fora", est["Funil"]["estado"] == Q.TROCADO and est["image"]["estado"] == Q.FORA)
    dec = {"medidas": {"Rk": {"dax": "[V]", "motivo": "teste"}}, "visuais": {"Vendas/Topo": {"limite": 1, "motivo": "teste"}}}
    p2 = Q.Plano(inv, dec).dic()
    est2 = {f["visual"]: f for f in p2["fidelidade"]}
    ok("a resposta do agente entra e fica marcada para conferir", est2["Ranking"]["estado"] == est2["Topo"]["estado"] == Q.AGENTE and "confira" in est2["Ranking"]["nota"] and est2["Total"]["estado"] == Q.IGUAL)
    ok("decisão sobre medida que não existe é recusada", "não está no modelo" in erro(Q.Plano, inv, {"medidas": {"X": {"dax": "1", "motivo": "t"}}}))
    d2 = {f["visual"]: f["estado"] for f in Q.Plano(inv, {"fontes": {"Lojas": {"sql": "SELECT 1 AS id, 'SP' AS uf, 1.0 AS peso", "motivo": "t"}}}).dic()["fidelidade"]}
    ok("fonte em SQL marca só os visuais que a leem", d2["Por UF"] == Q.AGENTE and d2["Total"] == Q.IGUAL)
    import paineis
    for nome, pl in (("teste", p2), ("negócio", Q.Plano(neg).dic())):
        painel, lugar, _ = Q.aibi(pl)
        ach = [a for a in paineis.checar(painel) if a["nivel"] == "erro" or a["codigo"] in ("A03", "A04", "A09")]
        ok(f"AI/BI ({nome}) passa no validador de painéis do projeto, sem buraco nem sobreposição", not ach)
        ok(f"AI/BI ({nome}): catálogo e schema vão à parte", lugar["catalogo"] and lugar["schema"] and not re.search(r"FROM (c\.s|pos_venda\.bi)\.", json.dumps(painel)))
    ws_ = [w["widget"] for pg in Q.aibi(p2)[0]["pages"] for w in pg["layout"]]
    ok("AI/BI: pizza, combinado, matriz e filtro de período", {"pie", "combo", "pivot", "filter-date-range-picker", "filter-single-select"} <= {w.get("spec", {}).get("widgetType") for w in ws_})
    rx = Q.react(p2)
    ok("React: um .obo.sql por consulta, com os parâmetros declarados", sum(f.endswith(".obo.sql") for f in rx) == len(p2["datasets"]) + 1 and "-- @param uf STRING" in rx["config/queries/p1_indicadores.obo.sql"] and "-- @param data_de DATE" in rx["config/queries/p1_indicadores.obo.sql"])
    ok("React: nenhum dado nem SQL no código da página", "SELECT" not in rx["client/src/pages/migrado/plano.ts"])
    mau = lido(arquivo(layout([visual_antigo("card", {"Values": [V]}, "</script><script>alert(1)</script>")]), tmsl()))
    h = Q.html(Q.Plano(mau).dic(), {"datasets": {}, "escolhas": {}})
    ok("título malicioso não vira código no HTML", "<script>alert" not in h and "default-src 'none'" in h)

    # matriz
    v1 = M.matriz(inv, p2, [])[0]
    ok("com segurança por linha, recomenda o app que consulta como a pessoa", M.matriz({**inv, "modelo": lido(arquivo(layout([]), tmsl(rls=True)))["modelo"]}, p2, [])[0]["recomendacao"] == "React (AppKit)")
    muito = {**p2, "fidelidade": [{"estado": Q.PENDENTE}] * 5 + [{"estado": Q.IGUAL}] * 3}
    ok("com muita pendência, recomenda manter o Power BI", "Manter" in M.matriz(inv, muito, [])[0]["recomendacao"] and "Manter" not in v1["recomendacao"])

    # consulta, travas e conferência
    with tempfile.TemporaryDirectory() as tmp:
        pasta = pathlib.Path(tmp)
        M.gerar(copy.deepcopy(inv), pasta, dec)
        ok("`gerar` grava os documentos e as três entregas", all((pasta / f).exists() for f in ("LINHAGEM.md", "MODELO.md", "FIDELIDADE.md", "PENDENCIAS.md", "MATRIZ.md", "decisoes.yml", "html/relatorio.html", "aibi/painel.lvdash.json", "react/LEIA.md")))
        pl = json.loads((pasta / "plano.json").read_text())
        nunca = lambda s: 1 / 0                  # noqa: E731
        for ruim in ("DROP TABLE x", "SHOW TABLES", "SELECT 1; SELECT 2", "SELECT 1; DROP TABLE x", "WITH a AS (SELECT 1) INSERT INTO b SELECT 1"):
            (pasta / "plano.json").write_text(json.dumps({**pl, "datasets": {"x": {**pl["datasets"]["p1_indicadores"], "sql_html": ruim}}}))
            ok(f"não roda {ruim!r}", "leitura" in erro(M.consultar, pasta, nunca))
        (pasta / "plano.json").write_text(json.dumps({**pl, "escolhas": {}, "datasets": {"p1_indicadores": {**pl["datasets"]["p1_indicadores"], "campos": ["CPF do cliente"]}}}))
        ok("coluna de dado pessoal não entra no HTML", "dado pessoal" in M.consultar(pasta, nunca)["bloqueados"]["p1_indicadores"])
        pi = {**pl["datasets"]["p1_indicadores"], "colunas": ["cpf_invalido"], "chaves": 0, "filtros": []}
        (pasta / "plano.json").write_text(json.dumps({**pl, "escolhas": {}, "datasets": {"p1_indicadores": pi}}))
        ok("contagem de CPF inválido passa; texto na mesma coluna, não", "p1_indicadores" in M.consultar(pasta, lambda s: ("SUCCEEDED", "", [{"cpf_invalido": "12"}]))["datasets"]
           and "p1_indicadores" in M.consultar(pasta, lambda s: ("SUCCEEDED", "", [{"cpf_invalido": "Fulano"}]))["bloqueados"])
        if duck:
            (pasta / "plano.json").write_text(json.dumps(pl))
            dd = M.consultar(pasta, executor_de(banco()))
            ok("todas as consultas rodam", not dd["bloqueados"] and dd["escolhas"]["uf"] == ["Todos", "RJ", "SP"])
            por = {r[0]: r[1] for r in M._todos(dd["datasets"]["p1_por_uf"])}
            ok("HTML com o filtro de UF: valor por valor", por == {"SP": 420.0, "RJ": 130.0, None: 10.0} and ["SP", "SP", 420.0] in dd["datasets"]["p1_por_uf"]["linhas"])
            rot = {q["dax"]: n for n, q in pl["datasets"].items() if q["dax"]}

            import recortes as R
            so, _, rs, _ = R.todos(pasta)
            dos_recortes = {R.pergunta(so, so["datasets"][n], r): ls for r in rs for n, ls in r["datasets"].items()}

            def origem(q, muda=0):
                ls = M._todos(dd["datasets"][rot[q]]) if q in rot else dos_recortes[q]
                return [{f"c{i}": x + (muda if i == len(ln) - 1 and isinstance(x, float) else 0) if isinstance(x, float) else x for i, x in enumerate(ln)} for ln in ls]
            o, n, _, fora = M.conferir(pasta, origem)
            ok("conferência pelo link: tudo igual, o Top N e os totais das tabelas também", o > 20 and n == 0 and not fora)
            ok("conferência pelo link: diferença de R$ 1 aparece", M.conferir(pasta, lambda q: origem(q, 1))[1] > 5)

            import homologar as H
            (pasta / "inventario.json").write_text(json.dumps(inv, default=str))
            uc = lambda o: {"comentario": "", "colunas": {}}          # noqa: E731
            ok("homologação pelo link: tudo igual dá HOMOLOGADO", M.homologar_pasta(pasta, origem, uc)[0] == H.HOMOLOGADO)
            p, it = M.homologar_pasta(pasta, lambda q: [{k: x / 2 if isinstance(x, float) else x for k, x in ln.items()} for ln in origem(q)], uc)
            ok("homologação pelo link: o dobro reprova e diz que a junção duplica linhas", p == H.REPROVADO_P and {i["diagnostico"]["causa"] for i in it if i.get("diagnostico") and i["categoria"] == "valor"} == {"linhas duplicadas na junção"})

            def recusa(_):
                raise L.Erro("recusado")
            ok("homologação com o Power BI que recusa a pergunta não homologa", M.homologar_pasta(pasta, recusa, uc)[0] == H.NAO_CONCLUSIVO)
            ok("Power BI que recusa a pergunta não conta como igual", M.conferir(pasta, recusa)[0] == 0)
            f = pasta / "CONFERENCIA.csv"
            t = f.read_text(encoding="utf-8-sig")
            ok("conferência à mão em branco não conta como igual", M.conferir(pasta)[:2] == (0, 0))
            f.write_text(t.replace("Vendas;Total;V;560;", "Vendas;Total;V;560;R$ 560,00"), encoding="utf-8")
            ok("conferência à mão: valor digitado em reais", M.conferir(pasta)[:2] == (1, 0))
            f.write_text(t.replace("Vendas;Total;V;560;", "Vendas;Total;V;560;561"), encoding="utf-8")
            ok("conferência à mão: diferença aparece", M.conferir(pasta)[:2] == (0, 1))
    c = lambda n, m: {"nome": n, "rotulo": n, "papel": "valor", "f": {}, "origem": {"t": "med", "nome": m}}      # noqa: E731
    pl = {"datasets": {"t": {"chaves": 0}, "g": {"chaves": 1}}, "paginas": [{"titulo": "P", "visuais": [{"titulo": "T", "tipo": "kpi", "dataset": "t", "colunas": [c("a", "A")]},
          {"titulo": "G", "tipo": "linha", "dataset": "g", "colunas": [c("a", "A"), c("b", "B"), c("s", "S")]}]}]}
    da = {"bloqueados": {}, "datasets": {"t": {"filtros": [], "colunas": ["a"], "linhas": [[5]]}, "g": {"filtros": [], "colunas": ["dia", "a", "b", "s"], "linhas": [[f"2026-01-0{k}", k, k * 10, "Sim"] for k in range(1, 8)]}}}
    ls = M.linhas_da_planilha(pl, da)
    ok("conferência à mão: medida só de gráfico ou de texto entra com até 3 pontos; a que já está num cartão, com 1", [(r["valor"], r["x"]) for r in ls if r["coluna"] != "s"] ==
       [("a", 5), ("a em 07/01/2026", 7), ("b em 07/01/2026", 70), ("b em 04/01/2026", 40), ("b em 01/01/2026", 10)] and len([r for r in ls if r["coluna"] == "s"]) == 3)
    with tempfile.TemporaryDirectory() as tmp:
        pt = pathlib.Path(tmp)
        (pt / "plano.json").write_text(json.dumps(pl))
        (pt / "dados.json").write_text(json.dumps(da))
        M.modelo_csv(pt, pl, da)
        f = pt / "CONFERENCIA.csv"
        f.write_text(f.read_text(encoding="utf-8-sig").replace("07/01/2026;70;", "07/01/2026;70;70").replace("07/01/2026;Sim;", "07/01/2026;Sim;não").replace("04/01/2026;Sim;", "04/01/2026;Sim;sim"), encoding="utf-8")
        cs, fora = M.comparar(pt)
        ok("conferência à mão: o ponto do gráfico e o texto são comparados na chave certa", [(x["coluna"], x["chave"], x["igual"]) for x in cs] == [("b", ["2026-01-07"], True), ("s", ["2026-01-07"], False), ("s", ["2026-01-04"], True)] and len(fora) == 5)
    ok("número digitado: milhar, percentual e vazio", [M.numero(x) for x in ("1.234.567", "43,3%", "", "R$ 1.234,50")] == [(1234567.0, 0), (43.3 / 100, 3), (None, 0), (1234.5, 2)])
    resp = lambda st, c=b"": (lambda *a: (st, {}, c))         # noqa: E731
    api = {"grupo": "", "modelo": "m"}
    ok("pergunta em DAX: lê as linhas e explica a recusa", M.perguntador(api, lambda r: "t", resp(200, b'{"results":[{"tables":[{"rows":[{"[v0]":1}]}]}]}'))("EVALUATE") == [{"[v0]": 1}]
       and "permissão" in erro(M.perguntador(api, lambda r: "t", resp(403)), "EVALUATE"))
    with contextlib.redirect_stdout(io.StringIO()):
        ok("comando sem apelido ou com arquivo que não existe para com erro", erro(M.main, ["tudo", "x.pbix"]) and "Não achei" in erro(M.main, ["tudo", "nao_existe.pbix", "--nome", "x"]) and M.main([]) == 2)

    import homologar as H
    casos += H.casos()
    import assessment as A
    casos += A.casos()
    import catalogo_uc as C
    casos += C.casos()
    import escopo as S
    casos += S.casos()
    import ficticio as F
    casos += F.casos()
    for n, c in casos:
        print(f"{'ok  ' if c else 'ERRO'}  {n}")
    ruins = sum(not c for _, c in casos)
    print(f"{len(casos) - ruins} de {len(casos)} testes passaram" + ("" if duck else " · SEM DuckDB: as contas da tradução NÃO foram conferidas (pip install duckdb)"))
    return 1 if ruins or (exigir_contas and not duck) else 0

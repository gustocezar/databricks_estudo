"""Estúdio de painéis: a tela em que a pessoa escreve o que quer ver e escolhe o painel (protótipo local).

  python3 paineis_html/estudio.py servir [porta]   abre a tela em http://127.0.0.1:8787 (só nesta máquina)
  python3 paineis_html/estudio.py testar           testes sem rede

Caminho: texto livre -> assuntos -> visões dos dados -> galeria de layouts -> troca de gráficos -> baixar HTML, app React
(camada do AppKit) ou a especificação painel.yml.

Protótipo: dados FICTÍCIOS do exemplo, nenhuma conexão com o Databricks e nenhum modelo de IA. Quem entende o texto é
`interpretar`, por palavras de estudio/biblioteca.yml. Na próxima fase, só essa função muda: passa a perguntar à Genie.
O desenho, o checador (H01 a H14) e a camada React são os do painel_html.py: aqui não há outro gerador de HTML.

O navegador nunca manda SQL nem número: manda o texto, o nome do layout e os ajustes, e a especificação é remontada aqui.
"""
from __future__ import annotations

import copy
import http.server
import io
import json
import pathlib
import re
import sys
import tempfile
import unicodedata
import zipfile

import yaml

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import painel_html as P  # noqa: E402

TELA = AQUI / "estudio" / "tela.html"
BIBLIOTECA = yaml.safe_load((AQUI / "estudio" / "biblioteca.yml").read_text(encoding="utf-8"))
MAX_TEXTO = 1000
LARGURAS = (4, 6, 8, 12)
FORMAS = {"linha": "Linha", "barra": "Colunas", "empilhada": "Colunas empilhadas", "barra_h": "Barras deitadas", "tabela": "Tabela"}


class Pedido(ValueError):
    """Pedido que a tela não consegue atender; a mensagem é mostrada à pessoa."""


# ---------- 1. do texto aos assuntos (a parte que a Genie vai substituir) ----------

def _plano(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def _tem(texto: str, palavras: list[str]) -> bool:
    return any(re.search(r"\b" + _plano(p), texto) for p in palavras)


def interpretar(texto: str) -> dict:
    """{assuntos, fora}: o que foi entendido e o que a pessoa pediu e o protótipo não atende."""
    t = _plano(texto or "")
    ass = BIBLIOTECA["assuntos"]
    achados = list(ass) if _tem(t, BIBLIOTECA["tudo"]) else [a for a, d in ass.items() if _tem(t, d["palavras"])]
    return {"assuntos": achados, "fora": [n for n, ps in BIBLIOTECA["fora"].items() if _tem(t, ps)]}


# ---------- 2. da visão ao gráfico, pelo formato do dado ----------

def formas(v: dict) -> list[str]:
    """Formas que cabem no dado; a primeira é a sugerida. Percentual não se empilha: a soma das partes não diz nada."""
    if v.get("categoria"):
        return ["barra_h", "barra", "tabela"]
    if v.get("serie"):
        return ["linha", "barra", "tabela"] if v["formato"] == "percentual" else ["empilhada", "barra", "linha", "tabela"]
    return ["linha", "barra", "tabela"]


def montar(v: dict, forma: str) -> dict:
    """Widget do painel.yml para a visão na forma escolhida."""
    if forma not in formas(v):
        raise Pedido(f"a forma {forma} não serve para {v['titulo']}")
    w = {"titulo": v["titulo"], "dataset": v["dataset"], "formato": v["formato"], **({"nota": v["nota"]} if v.get("nota") else {})}
    if forma == "tabela":
        cols = [{"coluna": v["eixo"], "rotulo": "Mês" if v["eixo"] == "mes" else v["eixo"].capitalize(), "formato": "texto"}]
        if v.get("serie"):
            cols.append({"coluna": v["serie"], "rotulo": v["rotulo_serie"], "formato": "texto"})
        return {"tipo": "tabela", **w, "colunas": cols + [{"coluna": v["medida"], "rotulo": v["rotulo"], "formato": v["formato"]}]}
    if forma == "barra_h":
        return {"tipo": "barra_h", **w, "categoria": v["eixo"], "y": v["medida"], "rotulo": v["rotulo"],
                **({"ordenar": "nao"} if v["eixo"] == "safra" else {})}
    w.update(tipo="linha" if forma == "linha" else "barra", x=v["eixo"], y=v["medida"], rotulos={v["medida"]: v["rotulo"]})
    if v.get("serie"):
        w["serie"] = v["serie"]
    if forma == "empilhada":
        w["empilhada"] = True
    return w


# ---------- 3. layouts: o mesmo conteúdo em arranjos diferentes ----------
# Cada layout recebe os assuntos [(nome, kpis, [(id, widget)])] e devolve as páginas. Nunca muda SQL nem dado.

def _faixa_kpis(ass, limite=4):
    ks = [k for _, kk, _ in ass for k in kk][:limite]
    return [{**k, "largura": 12 // len(ks)} for k in ks]


def lay_executivo(ass):
    vs = [x for _, _, v in ass for x in v][:3]
    corpo = [(i, {**w, "largura": 12 if n == 0 or len(vs) == 2 else 6}) for n, (i, w) in enumerate(vs)]
    return [("Resumo", _faixa_kpis(ass), corpo)]


def lay_abas(ass):
    return [(nome, [{**k, "largura": 12 // len(ks)} for k in ks], [(i, {**w, "largura": 12 if len(vs) == 1 else 6}) for i, w in vs])
            for nome, ks, vs in ass if ks or vs]


def lay_mosaico(ass):
    vs = [x for _, _, v in ass for x in v]
    impar = len(vs) % 2
    return [("Mosaico", _faixa_kpis(ass), [(i, {**w, "altura": 200, "largura": 12 if impar and n == 0 else 6}) for n, (i, w) in enumerate(vs)])]


def lay_relatorio(ass):
    return [("Relatório", _faixa_kpis(ass), [(i, {**w, "largura": 12}) for _, _, v in ass for i, w in v])]


LAYOUTS = {   # id: (nome, para quem, o que é, função)
    "executivo": ("Executivo", "diretoria, numa tela só", "indicadores, um gráfico em destaque e até dois de apoio", lay_executivo),
    "abas": ("Por assunto", "quem analisa um tema de cada vez", "uma aba para cada assunto do pedido", lay_abas),
    "mosaico": ("Mosaico", "quem compara tudo lado a lado", "todos os gráficos numa página, em tamanho menor", lay_mosaico),
    "relatorio": ("Relatório", "quem lê de cima a baixo ou imprime", "uma página, cada gráfico seguido dos números", lay_relatorio),
}


def painel(texto: str, layout: str = "abas", ajustes: dict | None = None) -> dict:
    """Monta a especificação e os dados. ajustes = {ordem: [ids], formas: {id: forma}, larguras: {id: n}, fora: [ids]}."""
    texto = (texto or "").strip()
    if not texto:
        raise Pedido("Escreva o que você quer ver no painel.")
    if len(texto) > MAX_TEXTO:
        raise Pedido("O pedido está longo demais. Resuma em até mil caracteres.")
    if layout not in LAYOUTS:
        raise Pedido("Este layout não existe.")
    aj = ajustes or {}
    ent = interpretar(texto)
    if not ent["assuntos"]:
        raise Pedido("Não achei nenhum assunto que eu conheça neste pedido. Este protótipo entende: "
                     + ", ".join(d["nome"].lower() for d in BIBLIOTECA["assuntos"].values()) + ".")
    origem, dados = P.ler(P.EXEMPLO)
    ordem = {i: n for n, i in enumerate(aj.get("ordem", []))}
    catalogo, ass = [], []
    for a in ent["assuntos"]:
        d = BIBLIOTECA["assuntos"][a]
        for v in d["visoes"]:
            catalogo.append((a, v))
    catalogo.sort(key=lambda x: ordem.get(x[1]["id"], len(ordem)))      # sort estável: sem ordem, fica a da biblioteca
    escolhida = {v["id"]: aj.get("formas", {}).get(v["id"], formas(v)[0]) for _, v in catalogo}
    ids_fora = set(aj.get("fora", []))
    grupos = sorted(ent["assuntos"], key=lambda a: next(n for n, (b, _) in enumerate(catalogo) if a == b))
    for a in grupos:
        d = BIBLIOTECA["assuntos"][a]
        ass.append((d["nome"], [{"tipo": "kpi", **k} for k in copy.deepcopy(d.get("kpis", []))],
                    [(v["id"], montar(v, escolhida[v["id"]])) for b, v in catalogo if b == a and v["id"] not in ids_fora]))
    if layout != "abas":                                                # fora das abas, a ordem vale entre os assuntos
        posicao = {v["id"]: n for n, (_, v) in enumerate(catalogo)}
        todas = sorted((x for _, _, vs in ass for x in vs), key=lambda x: posicao[x[0]])
        ass = [(n, k, todas if i == 0 else []) for i, (n, k, _) in enumerate(ass)]
    por_id = {v["id"]: v for _, v in catalogo}
    paginas, larguras, lugar = [], {}, {}
    for nome, ks, corpo in LAYOUTS[layout][3](ass):
        ws = list(ks)
        for i, w in corpo:
            larg = aj.get("larguras", {}).get(i, w["largura"])
            if larg not in LARGURAS:
                raise Pedido("Esta largura não existe.")
            larguras[i] = larg
            lugar[i] = f"w{len(paginas)}_{len(ws)}"                  # o data-widget que o painel_html.desenhar vai usar
            ws.append({**w, "largura": larg})
            if layout == "relatorio" and w["tipo"] != "tabela":
                t = montar(por_id[i], "tabela")
                t.pop("nota", None)
                ws.append({**t, "titulo": f"Números de: {w['titulo']}", "largura": 12})
        if ws:
            paginas.append({"nome": nome, "widgets": ws})
    if not paginas:
        raise Pedido("Todos os gráficos foram retirados. Traga pelo menos um de volta.")
    usados = {w["dataset"] for p in paginas for w in p["widgets"]}
    spec = {"titulo": " e ".join(filter(None, [", ".join(n for n, _, _ in ass[:-1]), ass[-1][0]])),
            "descricao": "Painel montado no estúdio a partir do pedido abaixo.", "pedido": texto,
            "datasets": {n: origem["datasets"][n] for n in origem["datasets"] if n in usados}, "paginas": paginas}
    dados = {**dados, "datasets": {n: d for n, d in dados["datasets"].items() if n in usados}}
    erros = [a for a in P.checar(spec, dados) if a["nivel"] == "erro"]
    if erros:
        raise Pedido("O painel não passou na checagem: " + "; ".join(f"{e['codigo']} {e['onde']}" for e in erros))
    return {"spec": spec, "dados": dados, "fora": ent["fora"], "entendido": [BIBLIOTECA["assuntos"][a]["nome"] for a in ent["assuntos"]],
            "visoes": [{"id": v["id"], "titulo": v["titulo"], "forma": escolhida[v["id"]], "formas": formas(v),
                        "largura": larguras.get(v["id"]), "fora": v["id"] in ids_fora, "visivel": v["id"] in larguras,
                        "widget": lugar.get(v["id"])} for _, v in catalogo]}


# ---------- 4. servidor local ----------

def yaml_texto(spec: dict) -> str:
    return ("# Especificação montada em paineis_html/estudio.py: os mesmos passos checar, desenhar e appkit valem para ela.\n"
            + yaml.safe_dump(spec, allow_unicode=True, sort_keys=False, width=120))


def zip_react(spec: dict) -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        for nome, txt in P.gerar_appkit(spec).items():
            z.writestr(nome, txt)
    return b.getvalue()


def tela() -> str:
    p, t = P.marca.M["painel"], P.marca.M["tipografia"]
    cor = lambda m: "".join(f"--{k}:{p[k][m]};" for k in ("fundo", "cartao", "texto", "selecao"))
    s = TELA.read_text(encoding="utf-8").replace("/*CLARO*/", cor("light")).replace("/*ESCURO*/", cor("dark"))
    return s.replace("TIPO_TITULO", t["titulo"]).replace("TIPO_CORPO", t["corpo"])


def responder(caminho: str, corpo: dict) -> tuple[str, bytes]:
    """(tipo, conteúdo) de cada POST da tela."""
    texto, aj = corpo.get("texto", ""), corpo.get("ajustes") or {}
    if caminho == "/api/galeria":
        saida = {"layouts": []}
        for i, (nome, para, oque, _) in LAYOUTS.items():
            r = painel(texto, i)
            saida.update(entendido=r["entendido"], fora=r["fora"])
            saida["layouts"].append({"id": i, "nome": nome, "para": para, "oque": oque, "html": P.desenhar(r["spec"], r["dados"])})
        return "application/json", json.dumps(saida, ensure_ascii=False).encode()
    r = painel(texto, corpo.get("layout", ""), aj)
    if caminho == "/api/painel":
        return "application/json", json.dumps({"html": P.desenhar(r["spec"], r["dados"]), "visoes": r["visoes"]}, ensure_ascii=False).encode()
    if caminho == "/api/html":
        return "text/html", P.desenhar(r["spec"], r["dados"]).encode()
    if caminho == "/api/react":
        return "application/zip", zip_react(r["spec"])
    if caminho == "/api/yml":
        return "application/yaml", yaml_texto(r["spec"]).encode()
    raise KeyError(caminho)


class Tela(http.server.BaseHTTPRequestHandler):
    def _enviar(self, codigo, tipo, corpo):
        self.send_response(codigo)
        self.send_header("Content-Type", tipo + ("" if tipo == "application/zip" else "; charset=utf-8"))
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def _daqui(self) -> bool:
        """Só a própria tela: outro site aberto no navegador não pode usar este servidor."""
        porta = self.server.server_address[1]
        hosts = {f"127.0.0.1:{porta}", f"localhost:{porta}"}
        origem = self.headers.get("Origin")
        return self.headers.get("Host") in hosts and (origem is None or origem.removeprefix("http://") in hosts)

    def do_GET(self):
        if not self._daqui():
            return self._enviar(403, "text/plain", b"recusado")
        if self.path.split("?")[0] != "/":
            return self._enviar(404, "text/plain", "não existe".encode())
        self._enviar(200, "text/html", tela().encode())

    def do_POST(self):
        if not self._daqui():
            return self._enviar(403, "text/plain", b"recusado")
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n > 50_000:
                raise Pedido("O pedido está longo demais.")
            corpo = json.loads(self.rfile.read(n) or b"{}")
            self._enviar(200, *responder(self.path, corpo))
        except KeyError:
            self._enviar(404, "application/json", b'{"erro": "caminho desconhecido"}')
        except (ValueError, TypeError, AttributeError) as e:
            msg = str(e) if isinstance(e, Pedido) else "Não entendi o que a tela mandou. Recarregue a página."
            self._enviar(400, "application/json", json.dumps({"erro": msg}, ensure_ascii=False).encode())

    def log_message(self, *a):      # o texto do pedido não vai para o log
        pass


def servir(porta: int):
    s = http.server.ThreadingHTTPServer(("127.0.0.1", porta), Tela)
    print(f"Estúdio de painéis (dados fictícios): http://127.0.0.1:{s.server_address[1]}  ·  Ctrl+C para parar", flush=True)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        s.server_close()


# ---------- testes ----------

def testar() -> int:
    import http.client
    import threading
    casos = []

    def caso(nome, ok):
        casos.append(bool(ok))
        print(("ok    " if ok else "FALHA ") + nome)

    def recusa(*a, **k):
        try:
            painel(*a, **k)
        except Pedido:
            return True
        return False

    tipos = lambda r: [w["tipo"] for _, w in P.widgets(r["spec"])]
    caso("texto: atraso e produto", interpretar("Carteira em ATRASO por produto")["assuntos"] == ["carteira", "atraso", "produto"])
    caso("texto: acento não muda o resultado", interpretar("recuperacao") == interpretar("recuperação") != {"assuntos": [], "fora": []})
    caso("texto: pedir tudo traz todos os assuntos", interpretar("uma visão geral")["assuntos"] == list(BIBLIOTECA["assuntos"]))
    caso("texto: avisa o que não atende", set(interpretar("saldo por corretor nos últimos 3 meses")["fora"])
         == {"corretor", "período ou filtro escolhido no texto"})
    caso("texto: 'compara' não vira pagamento", interpretar("compara safra")["assuntos"] == ["safra"])
    caso("texto: sem assunto conhecido recusa, não inventa", recusa("previsão do tempo") and recusa("") and recusa("x" * 2000 + " saldo"))

    visoes = [v for d in BIBLIOTECA["assuntos"].values() for v in d["visoes"]]
    tudo = "visão geral"
    caso("ids das visões sem repetição", len({v["id"] for v in visoes}) == len(visoes))
    for lay in LAYOUTS:
        ok = True
        for v in visoes:
            for f in formas(v):
                r = painel(tudo, lay, {"formas": {v["id"]: f}, "ordem": [v["id"]]})
                ok &= r["visoes"][0]["id"] == v["id"] and r["visoes"][0]["visivel"] and r["visoes"][0]["forma"] == f
        caso(f"layout {lay}: todas as formas de todas as visões passam no checador", ok)
        with tempfile.TemporaryDirectory() as t:
            d, r = pathlib.Path(t), painel(tudo, lay)
            (d / "painel.yml").write_text(yaml_texto(r["spec"]), encoding="utf-8")
            (d / "dados.json").write_text(json.dumps(r["dados"], ensure_ascii=False), encoding="utf-8")
            (d / "painel.html").write_text(P.desenhar(r["spec"], r["dados"]), encoding="utf-8")
            caso(f"layout {lay}: painel.yml baixado relê igual e a conferência dos números passa",
                 P.ler(d)[0] == r["spec"] and P.conferir(d) == [])
    base = P.ler(P.EXEMPLO)
    r = painel(tudo, "abas")
    caso("SQL e linhas são os do exemplo, sem mudança", r["spec"]["datasets"] == base[0]["datasets"] and r["dados"] == base[1])
    caso("o painel diz que o dado é fictício", "DADOS FICTÍCIOS" in P.desenhar(r["spec"], r["dados"]))
    caso("só os datasets usados vão no arquivo", set(painel("safra")["dados"]["datasets"]) == {"ds_safra"})
    caso("executivo: uma página, até quatro KPIs e três gráficos", (lambda t: t.count("kpi") <= 4 and len(t) - t.count("kpi") == 3)(tipos(painel(tudo, "executivo"))))
    caso("por assunto: uma aba para cada", len(r["spec"]["paginas"]) == len(BIBLIOTECA["assuntos"]))
    caso("a tela acha cada gráfico no painel desenhado", all(
        f'data-widget="{v["widget"]}">' in (h := P.desenhar(x["spec"], x["dados"])) and v["titulo"] in h.split(f'data-widget="{v["widget"]}">')[1][:300]
        for lay in LAYOUTS for x in [painel(tudo, lay)] for v in x["visoes"] if v["visivel"]))
    rel = tipos(painel("atraso", "relatorio"))
    caso("relatório: cada gráfico com a tabela", rel.count("tabela") == 2 and len(rel) == 5)
    caso("ajuste: tirar um gráfico", "faixa_mes" not in [v["id"] for v in painel("atraso", "abas", {"fora": ["faixa_mes"]})["visoes"] if v["visivel"]])
    caso("ajuste: largura", painel("safra", "abas", {"larguras": {"taxa_safra": 6}})["spec"]["paginas"][0]["widgets"][0]["largura"] == 6)
    caso("ajuste inválido recusado", recusa("safra", "abas", {"formas": {"taxa_safra": "empilhada"}}) and recusa("safra", "nenhum")
         and recusa("safra", "abas", {"larguras": {"taxa_safra": 99}}) and recusa("safra", "abas", {"fora": ["taxa_safra"]}))
    caso("percentual nunca se empilha", all("empilhada" not in formas(v) for v in visoes if v["formato"] == "percentual"))
    ataque = painel("saldo <script>alert(1)</script></script>")
    caso("texto do pedido sai escapado no HTML", "<script>alert" not in P.desenhar(ataque["spec"], ataque["dados"]))
    with zipfile.ZipFile(io.BytesIO(zip_react(r["spec"]))) as z:
        caso("React: o zip traz a página e uma consulta por dataset", sum(n.endswith(".obo.sql") for n in z.namelist()) == 5
             and any(n.endswith("PainelPage.tsx") for n in z.namelist()))

    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Tela)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    porta = s.server_address[1]

    def pedir(metodo, caminho, corpo=None, **cab):
        c = http.client.HTTPConnection("127.0.0.1", porta, timeout=10)
        c.request(metodo, caminho, corpo, {k.capitalize(): v for k, v in cab.items()})
        x = c.getresponse()
        return x.status, x.read()
    try:
        c, b = pedir("GET", "/")
        caso("servidor: a tela abre, com as cores da marca e sem marcador sobrando",
             c == 200 and P.marca.M["painel"]["selecao"]["light"].encode() in b and b"/*CLARO*/" not in b and b"TIPO_" not in b)
        caso("a tela não busca nada fora desta máquina", not re.search(r"(src|href)=[\"']?(https?:)?//|@import|fetch\([\"']http", tela()))
        c, b = pedir("POST", "/api/galeria", json.dumps({"texto": "saldo por produto"}))
        caso("servidor: a galeria traz os quatro layouts", c == 200 and [x["id"] for x in json.loads(b)["layouts"]] == list(LAYOUTS))
        sql = json.dumps({"texto": "safra", "layout": "abas", "spec": {"datasets": {}}, "sql": "DROP TABLE x"})
        c, b = pedir("POST", "/api/yml", sql)
        caso("servidor: SQL mandado pelo navegador é ignorado", c == 200 and b"DROP" not in b)
        caso("servidor: pedido ruim dá 400 com mensagem", pedir("POST", "/api/painel", "[1]")[0] == 400
             and "erro" in json.loads(pedir("POST", "/api/painel", '{"texto":"abc","layout":"abas"}')[1]))
        caso("servidor: outro site é recusado", pedir("POST", "/api/yml", sql, origin="http://exemplo.test")[0] == 403
             and pedir("GET", "/", host="exemplo.test")[0] == 403)
        caso("servidor: caminho desconhecido dá 404", pedir("GET", "/../painel_html.py")[0] == 404
             and pedir("POST", "/api/x", '{"texto":"safra","layout":"abas"}')[0] == 404)
    finally:
        s.shutdown()
        s.server_close()
    print(f"{sum(casos)}/{len(casos)} casos")
    return 0 if all(casos) else 1


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "testar":
        sys.exit(testar())
    if cmd == "servir":
        servir(int(sys.argv[2]) if len(sys.argv) > 2 else 8787)
    else:
        sys.exit(__doc__)

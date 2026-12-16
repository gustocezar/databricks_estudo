"""Estúdio de painéis: a tela em que a pessoa escreve o que quer ver e escolhe o painel (protótipo local).

  python3 paineis_html/estudio.py servir [porta]           abre a tela em http://127.0.0.1:8787, com dados fictícios
  python3 paineis_html/estudio.py servir --genie [porta]   o mesmo, com a Genie e os dados do Databricks (gasta cota)
  python3 paineis_html/estudio.py testar                   testes sem rede

Caminho: texto livre -> assuntos -> visões dos dados -> galeria de layouts -> troca de gráficos -> baixar HTML, app React
(camada do AppKit) ou a especificação painel.yml.

Sem --genie, os dados são os FICTÍCIOS do exemplo, sem rede e sem modelo de IA: `interpretar` entende o texto por
palavras de estudio/biblioteca.yml. Com --genie, o texto vira perguntas, a Genie escreve o SQL, e as checagens e o
warehouse dão os números (estudio_genie.py), com o acesso de quem abriu o estúdio. O servidor só atende esta máquina.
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
import threading
import unicodedata
import zipfile

import yaml

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import estudio_genie as G  # noqa: E402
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
    if v.get("so_tabela"):
        return ["tabela"]
    empilha = v["formato"] != "percentual" and v.get("soma", True)
    if v.get("categoria") and v.get("serie"):
        return ["empilhada", "barra", "tabela"] if empilha else ["barra", "tabela"]
    if v.get("categoria"):
        return ["barra_h", "barra", "tabela"]
    if v.get("serie"):
        return ["empilhada", "barra", "linha", "tabela"] if empilha else ["linha", "barra", "tabela"]
    return ["linha", "barra", "tabela"]


def montar(v: dict, forma: str) -> dict:
    """Widget do painel.yml para a visão na forma escolhida."""
    if forma not in formas(v):
        raise Pedido(f"a forma {forma} não serve para {v['titulo']}")
    w = {"titulo": v["titulo"], "dataset": v["dataset"], "formato": v["formato"], **({"nota": v["nota"]} if v.get("nota") else {})}
    if forma == "tabela" and v.get("colunas"):                          # da Genie: todas as colunas da consulta
        return {"tipo": "tabela", **w, "colunas": copy.deepcopy(v["colunas"])}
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


def conteudo_ficticio(texto: str) -> dict:
    """Assuntos, SQL e números do exemplo, pelas palavras do texto."""
    ent = interpretar(texto)
    if not ent["assuntos"]:
        raise Pedido("Não achei nenhum assunto que eu conheça neste pedido. Este protótipo entende: "
                     + ", ".join(d["nome"].lower() for d in BIBLIOTECA["assuntos"].values()) + ".")
    origem, dados = P.ler(P.EXEMPLO)
    ass = [{"nome": d["nome"], "kpis": d.get("kpis", []), "visoes": d["visoes"]} for d in (BIBLIOTECA["assuntos"][a] for a in ent["assuntos"])]
    nomes = [a["nome"] for a in ass]
    return {"assuntos": ass, "titulo": " e ".join(filter(None, [", ".join(nomes[:-1]), nomes[-1]])), "fora": ent["fora"],
            "entendido": nomes, "spec": origem["datasets"], "dados": dados}


def validar_texto(texto) -> str:
    texto = (texto or "").strip()
    if not texto:
        raise Pedido("Escreva o que você quer ver no painel.")
    if len(texto) > MAX_TEXTO:
        raise Pedido("O pedido está longo demais. Resuma em até mil caracteres.")
    return texto


def painel(texto: str, layout: str = "abas", ajustes: dict | None = None, cont: dict | None = None) -> dict:
    """Monta a especificação e os dados. ajustes = {ordem: [ids], formas: {id: forma}, larguras: {id: n}, fora: [ids]}.
    cont é o conteúdo da Genie (estudio_genie.conteudo); sem ele, o fictício."""
    texto = validar_texto(texto)
    if layout not in LAYOUTS:
        raise Pedido("Este layout não existe.")
    aj = ajustes or {}
    cont = cont or conteudo_ficticio(texto)
    ordem = {i: n for n, i in enumerate(aj.get("ordem", []))}
    catalogo = [(a, v) for a, d in enumerate(cont["assuntos"]) for v in d["visoes"]]
    catalogo.sort(key=lambda x: ordem.get(x[1]["id"], len(ordem)))      # sort estável: sem ordem, fica a do conteúdo
    escolhida = {v["id"]: aj.get("formas", {}).get(v["id"], formas(v)[0]) for _, v in catalogo}
    ids_fora = set(aj.get("fora", []))
    primeira = {a: n for n, (a, _) in reversed(list(enumerate(catalogo)))}
    ass = []
    for a in sorted(range(len(cont["assuntos"])), key=lambda a: primeira.get(a, -1)):      # só números: antes dos gráficos
        d = cont["assuntos"][a]
        ass.append((d["nome"], [{"tipo": "kpi", **k} for k in copy.deepcopy(d["kpis"])],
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
    spec = {"titulo": cont["titulo"],
            "descricao": "Painel montado no estúdio a partir do pedido abaixo.", "pedido": texto,
            "datasets": {n: d for n, d in cont["spec"].items() if n in usados}, "paginas": paginas}
    dados = {**cont["dados"], "datasets": {n: d for n, d in cont["dados"]["datasets"].items() if n in usados}}
    erros = [a for a in P.checar(spec, dados) if a["nivel"] == "erro"]
    if erros:
        raise Pedido("O painel não passou na checagem: " + "; ".join(f"{e['codigo']} {e['onde']}" for e in erros))
    return {"spec": spec, "dados": dados, "fora": cont["fora"], "entendido": cont["entendido"],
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


EXEMPLOS = {
    False: ["Carteira em aberto e atraso por faixa", "Quanto recuperamos por forma de pagamento e por safra",
            "Saldo e ticket médio por produto", "Visão geral para a diretoria"],
    True: ["O saldo de fechamento por mês, o saldo de hoje por faixa de atraso e o saldo de hoje por produto",
           "Quanto recuperamos por mês e por forma de pagamento", "Saldo de fechamento por regional nos últimos três meses"],
}


def tela(genie: bool = False) -> str:
    p, t = P.marca.M["painel"], P.marca.M["tipografia"]
    cor = lambda m: "".join(f"--{k}:{p[k][m]};" for k in ("fundo", "cartao", "texto", "selecao"))
    s = TELA.read_text(encoding="utf-8").replace("/*CLARO*/", cor("light")).replace("/*ESCURO*/", cor("dark"))
    s = s.replace("MODO_GENIE", "true" if genie else "false").replace("SELO_DADOS", "DADOS DO DATABRICKS" if genie else "DADOS FICTÍCIOS")
    s = s.replace("EXEMPLOS<", "\n    ".join(f'<button type="button">{e}</button>' for e in EXEMPLOS[genie]) + "<")
    return s.replace("TIPO_TITULO", t["titulo"]).replace("TIPO_CORPO", t["corpo"])


class Databricks:
    """As consultas já feitas nesta sessão, só na memória: repetir a pergunta ou trocar o gráfico não gasta cota."""

    def __init__(self, perguntar=G.perguntar_genie, executar=G.executar_sql):
        self.perguntar, self.executar, self.defs = perguntar, executar, G.medidas()
        self.feitas, self.trava = {}, threading.Lock()

    def buscar(self, pergunta: str) -> dict:
        chave = re.sub(r"\s+", " ", str(pergunta)).strip().lower()
        with self.trava:
            vez = self.feitas.setdefault(chave, {"trava": threading.Lock(), "c": None})
        with vez["trava"]:                                              # dois cliques na mesma pergunta: uma consulta
            if vez["c"] is None:
                c = G.buscar(str(pergunta), self.perguntar, self.executar)
                G.visoes(0, c, self.defs)                               # recusa agora o que não vira gráfico
                vez["c"] = c
        return vez["c"]

    def conteudo(self, texto: str, perguntas: list) -> dict:
        achadas = [self.feitas.get(re.sub(r"\s+", " ", str(p)).strip().lower(), {}).get("c") for p in perguntas[:G.MAX_PERGUNTAS]]
        if not achadas or None in achadas:
            raise Pedido("Os dados deste painel não estão mais aqui. Busque de novo.")
        return G.conteudo(texto, achadas, self.defs)


def responder(caminho: str, corpo: dict, dbx: Databricks | None = None) -> tuple[str, bytes]:
    """(tipo, conteúdo) de cada POST da tela. Com dbx, os dados vêm das consultas já feitas por /api/buscar."""
    texto, aj, cont = corpo.get("texto", ""), corpo.get("ajustes") or {}, None
    if dbx:
        js = lambda o: ("application/json", json.dumps(o, ensure_ascii=False).encode())
        if caminho == "/api/perguntas":
            return js({"perguntas": G.separar(validar_texto(texto)), "limite": G.MAX_PERGUNTAS})
        if caminho == "/api/buscar":
            c = dbx.buscar(corpo.get("pergunta", ""))
            return js({"linhas": len(c["dataset"]["linhas"]), "oficial": bool(c["medidas"])})
        cont = dbx.conteudo(texto, corpo.get("perguntas") or [])
    if caminho == "/api/galeria":
        saida = {"layouts": []}
        for i, (nome, para, oque, _) in LAYOUTS.items():
            r = painel(texto, i, cont=cont)
            saida.update(entendido=r["entendido"], fora=r["fora"])
            saida["layouts"].append({"id": i, "nome": nome, "para": para, "oque": oque, "html": P.desenhar(r["spec"], r["dados"])})
        return "application/json", json.dumps(saida, ensure_ascii=False).encode()
    r = painel(texto, corpo.get("layout", ""), aj, cont)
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
        self._enviar(200, "text/html", tela(bool(self.server.dbx)).encode())

    def do_POST(self):
        if not self._daqui():
            return self._enviar(403, "text/plain", b"recusado")
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n > 50_000:
                raise Pedido("O pedido está longo demais.")
            corpo = json.loads(self.rfile.read(n) or b"{}")
            self._enviar(200, *responder(self.path, corpo, self.server.dbx))
        except KeyError:
            self._enviar(404, "application/json", b'{"erro": "caminho desconhecido"}')
        except G.Recusa as e:
            self._enviar(400, "application/json", json.dumps({"erro": str(e), "sugestoes": e.sugestoes}, ensure_ascii=False).encode())
        except (ValueError, TypeError, AttributeError) as e:
            msg = str(e) if isinstance(e, Pedido) else "Não entendi o que a tela mandou. Recarregue a página."
            self._enviar(400, "application/json", json.dumps({"erro": msg}, ensure_ascii=False).encode())

    def log_message(self, *a):      # o texto do pedido não vai para o log
        pass


def abrir_servidor(porta: int, dbx: Databricks | None = None):
    s = http.server.ThreadingHTTPServer(("127.0.0.1", porta), Tela)
    s.dbx = dbx
    return s


def servir(porta: int, genie: bool):
    s = abrir_servidor(porta, Databricks() if genie else None)
    print(f"Estúdio de painéis ({'dados do Databricks, pela Genie' if genie else 'dados fictícios'}): http://127.0.0.1:{s.server_address[1]}  ·  Ctrl+C para parar", flush=True)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        s.server_close()


# ---------- testes ----------

def testar() -> int:
    import http.client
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

    # ---- modo Genie, com a Genie e o warehouse simulados ----
    mv, rec = "pos_venda.ontologia.mv_carteira_em_aberto", "pos_venda.ontologia.mv_recuperacao"
    m_saldo = "MEASURE(`Saldo de fechamento`) AS saldo"
    respostas = {
        "saldo por mês": (f"SELECT `Mês de referência`, {m_saldo} FROM {mv} GROUP BY ALL ORDER BY 1 DESC",
                          [{"Mês de referência": f"2026-{m:02d}-01", "saldo": f"{m}00.50"} for m in (12, 11, 10)]),
        "saldo por faixa": (f"SELECT `Faixa de atraso`, {m_saldo} FROM {mv} GROUP BY ALL",
                            [{"Faixa de atraso": f, "saldo": v} for f, v in (("01_1_A_15", "10.5"), ("03_31_A_60", "20"))]),
        "mês e regional": (f"SELECT `Mês de referência`, `Regional`, {m_saldo} FROM {mv} GROUP BY ALL",
                           [{"Mês de referência": m, "Regional": r, "saldo": "5.5"} for m in ("2026-11-01", "2026-12-01") for r in ("Sul", "Norte")]),
        "tudo misturado": (f"SELECT `Mês de referência`, `Regional`, `Produto`, {m_saldo} FROM {mv} GROUP BY ALL",
                           [{"Mês de referência": "2026-12-01", "Regional": r, "Produto": p, "saldo": "5.5"} for r in "AB" for p in "CD"]),
        "auxiliar por regional": (f"SELECT `Regional`, MEASURE(`Auxiliar saldo no último dia do corte`) AS s FROM {mv} GROUP BY ALL",
                                  [{"Regional": "SUL", "s": "2"}, {"Regional": "NORTE", "s": "1"}]),
        "saldo total": (f"SELECT {m_saldo} FROM {mv}", [{"saldo": "1234.56"}]),
        "recuperado por mês": (f"SELECT `Mês da baixa`, MEASURE(`Valor recuperado`) AS v FROM {rec} GROUP BY ALL",
                               [{"Mês da baixa": "2026-11-01", "v": "7.5"}, {"Mês da baixa": "2026-12-01", "v": "8.5"}]),
        "soma dias": (f"SELECT `Mês de referência`, MEASURE(`Saldo em aberto`) AS s FROM {mv} GROUP BY ALL",
                      [{"Mês de referência": "2026-12-01", "s": "9"}]),
        "soma um mês": (f"SELECT MEASURE(`Saldo em aberto`) AS s FROM {mv} WHERE `Mês de referência` = '2026-12-01'", [{"s": "9"}]),
        "saldo de hoje": (f"SELECT `Produto`, MEASURE(`Saldo em aberto`) AS s FROM {mv} WHERE `Foto mais recente` GROUP BY ALL",
                          [{"Produto": "A", "s": "9"}, {"Produto": "B", "s": "8"}]),
        "conta própria": ("SELECT produto_nome, count(*) AS n FROM pos_venda.ontologia.pendencia GROUP BY 1",
                          [{"produto_nome": "A", "n": "9"}, {"produto_nome": "B", "n": "8"}]),
        "um número com filtro": (f"SELECT `Regional`, {m_saldo} FROM {mv} WHERE `Regional` = 'SUL' GROUP BY ALL", [{"Regional": "SUL", "saldo": "3"}]),
        "dia único": (f"SELECT `Data de referência`, `Faixa de atraso`, MEASURE(`Saldo em aberto`) AS s FROM {mv} WHERE `Foto mais recente` GROUP BY ALL",
                      [{"Data de referência": "2027-01-17", "Faixa de atraso": f, "s": v} for f, v in
                       (("06_ACIMA_120_DIAS", "9"), ("01_1_A_15", "5"), (None, "1"))]),
        "relógio": (f"SELECT `Regional`, {m_saldo} FROM {mv} WHERE `Mês de referência` >= CURRENT_DATE GROUP BY ALL", [{"Regional": "SUL", "saldo": "1"}, {"Regional": "CENTRO-OESTE", "saldo": "2"}]),
        "com vazio": (SQL_VAZIO := "SELECT `Safra de entrada`, MEASURE(`Taxa de recuperação`) AS taxa FROM pos_venda.ontologia.mv_safra_recuperacao GROUP BY ALL",
                      [{"Safra de entrada": x, "taxa": t} for x, t in ((None, "0.0"), ("2026-05-01", "0.65"), ("2026-06-01", "0.6"))]),
        "com vazio, de novo": (f"SELECT * FROM (\n{SQL_VAZIO}\n) WHERE `Safra de entrada` IS NOT NULL ORDER BY `Safra de entrada`",
                               [{"Safra de entrada": "2026-05-01", "taxa": "0.65"}, {"Safra de entrada": "2026-06-01", "taxa": "0.6"}]),
        "vazia": (f"SELECT {m_saldo} FROM {mv} WHERE 1 = 0", []),
        "escreve": (f"DROP TABLE {mv}", []), "duas": (f"SELECT 1 FROM {mv}; DELETE FROM {mv}", []),
        "pessoal": ("SELECT cpf, count(*) AS n FROM pos_venda.ontologia.pendencia GROUP BY 1", [{"cpf": "x", "n": "1"}]),
        "fora": ("SELECT 1 AS n FROM system.billing.usage", [{"n": "1"}]),
        "fora com vírgula": (f"SELECT 1 AS n FROM {mv} a, system.billing.usage b", [{"n": "1"}]),
        "fora da lista": ("SELECT 1 AS n FROM pos_venda.gold.dim_cliente", [{"n": "1"}]),
        "sem sql": (None, []),
    }
    rodadas = []

    def falsa(p):
        return {"sql": respostas[p][0], "linhas": len(respostas[p][1]), "sugestoes": ["outra pergunta"]}

    def rodar(sql):
        rodadas.append(sql)
        return "SUCCEEDED", "", next(ls for q, ls in respostas.values() if q and q.rstrip(";") == sql)

    def recusada(p, rodou=False):
        antes = len(rodadas)
        try:
            Databricks(falsa, rodar).buscar(p)
        except G.Recusa as e:
            return (len(rodadas) > antes) == rodou and bool(str(e))
        return False
    dbx = Databricks(falsa, rodar)

    def genie(*ps, lay="abas", aj=None):
        for p in ps:
            dbx.buscar(p)
        return painel(" ".join(ps), lay, aj, dbx.conteudo("x", list(ps)))
    caso("genie: um pedido com vários assuntos vira várias perguntas",
         G.separar("O saldo por mês, o atraso por faixa e o saldo por produto.") == ["O saldo por mês", "o atraso por faixa", "o saldo por produto"])
    caso("genie: 'por mês e por produto' continua uma pergunta só", len(G.separar("saldo por mês e por produto, em reais")) == 1)
    for p in ("escreve", "duas", "pessoal", "fora", "fora com vírgula", "fora da lista", "sem sql"):
        caso(f"genie: recusa antes de rodar ({p})", recusada(p))
    caso("genie: recusa saldo somado entre dias, por mês e filtrando um mês", recusada("soma dias", True) and recusada("soma um mês", True))
    caso("genie: aceita o saldo da foto mais recente", bool(dbx.buscar("saldo de hoje")))
    caso("genie: resposta vazia é recusada, não vira painel em branco", recusada("vazia", True))
    boas = ["saldo por mês", "saldo por faixa", "mês e regional", "tudo misturado"]
    for lay in LAYOUTS:
        ok = True
        for v in genie(*boas, lay=lay)["visoes"]:
            for f in v["formas"]:
                r = genie(*boas, lay=lay, aj={"formas": {v["id"]: f}, "ordem": [v["id"]]})
                ok &= r["visoes"][0]["visivel"] and r["visoes"][0]["forma"] == f
        with tempfile.TemporaryDirectory() as t:
            d, r = pathlib.Path(t), genie(*boas, lay=lay)
            (d / "painel.yml").write_text(yaml_texto(r["spec"]), encoding="utf-8")
            (d / "dados.json").write_text(json.dumps(r["dados"], ensure_ascii=False), encoding="utf-8")
            (d / "painel.html").write_text(P.desenhar(r["spec"], r["dados"]), encoding="utf-8")
            caso(f"genie: layout {lay}, todas as formas e a conferência dos números", ok and P.conferir(d) == [])
        caso(f"genie: só o número, sem gráfico, também abre no layout {lay}", bool(genie("saldo total", lay=lay)["spec"]["paginas"]))
    r = genie(*boas)
    caso("genie: tempo em ordem e rótulo legível", [l[0] for l in r["dados"]["datasets"]["g0"]["linhas"]] == ["2026-10-01", "2026-11-01", "2026-12-01"]
         and r["dados"]["datasets"]["g1"]["linhas"][1][0] == "31 a 60 dias")
    caso("genie: R$ e ficha vêm da camada semântica", (lambda k: k["formato"] == "moeda" and k["kpi"] == "saldo_em_aberto")(
        next(w for _, w in P.widgets(r["spec"]) if w["tipo"] == "kpi")))
    caso("genie: o painel não diz que o dado é fictício, e leva o SQL que rodou", "DADOS FICTÍCIOS" not in P.desenhar(r["spec"], r["dados"])
         and r["spec"]["datasets"]["g0"]["sql"] == respostas["saldo por mês"][0])
    caso("genie: conta fora das medidas oficiais entra com aviso", "medidas oficiais" in json.dumps(genie("conta própria")["spec"], ensure_ascii=False))
    caso("genie: mês mais recente da recuperação avisa que pode estar incompleto", "incompleto" in json.dumps(genie("recuperado por mês")["spec"]))
    r = genie("dia único")
    v = r["visoes"][0]
    caso("genie: coluna com um dia só sai do eixo e vira contexto", v["titulo"] == "Saldo em aberto por faixa de atraso" and v["forma"] == "barra_h"
         and "janeiro de 2027" in json.dumps(r["spec"], ensure_ascii=False))
    caso("genie: faixa na ordem natural, e vazio vira 'Não informado'",
         [l[1] for l in r["dados"]["datasets"]["g0"]["linhas"]] == ["Não informado", "1 a 15 dias", "Acima 120 dias"])
    r = genie("com vazio")
    caso("genie: ponto sem data sai por SQL, o gráfico continua e o painel avisa", r["visoes"][0]["forma"] == "linha"
         and "IS NOT NULL" in r["spec"]["datasets"]["g0"]["sql"] and len(r["dados"]["datasets"]["g0"]["linhas"]) == 2
         and "Registros sem safra de entrada não entram" in json.dumps(r["spec"], ensure_ascii=False))
    caso("genie: aviso de um número só aparece no painel desenhado",
         "Regional: Sul" in (lambda x: P.desenhar(x["spec"], x["dados"]))(genie("um número com filtro")))
    caso("genie: medida presa ao último dia de cada corte avisa; o saldo de fechamento, corrigido na metric view (L153), não",
         "que zerou antes" in json.dumps(genie("auxiliar por regional")["spec"], ensure_ascii=False)
         and "que zerou antes" not in json.dumps(genie("mês e regional")["spec"], ensure_ascii=False))
    r = genie("relógio")
    caso("genie: período contado pelo relógio entra com aviso; regional legível", "relógio" in json.dumps(r["spec"], ensure_ascii=False)
         and r["dados"]["datasets"]["g0"]["linhas"][1][0] == "Centro-oeste")
    n = len(rodadas)
    genie(*boas, lay="mosaico", aj={"larguras": {"g0_0": 12}})
    caso("genie: trocar layout e gráfico não consulta de novo", len(rodadas) == n)
    sg = abrir_servidor(0, dbx)
    threading.Thread(target=sg.serve_forever, daemon=True).start()
    try:
        def pedir_g(caminho, corpo=None):
            c = http.client.HTTPConnection("127.0.0.1", sg.server_address[1], timeout=10)
            c.request("POST" if corpo else "GET", caminho, json.dumps(corpo) if corpo else None)
            x = c.getresponse()
            return x.status, x.read().decode()
        c, b = pedir_g("/")
        caso("genie: a tela diz de onde vem o dado", c == 200 and "DADOS DO DATABRICKS" in b and "FICTÍCIOS</span>" not in b and "const GENIE = true" in b)
        c, b = pedir_g("/api/buscar", {"pergunta": "sem sql"})
        caso("genie: pergunta sem resposta volta com sugestões", c == 400 and json.loads(b)["sugestoes"] == ["outra pergunta"])
        caso("genie: painel só com pergunta já buscada", pedir_g("/api/galeria", {"texto": "x", "perguntas": ["nunca feita"]})[0] == 400
             and pedir_g("/api/galeria", {"texto": "x", "perguntas": boas})[0] == 200)
    finally:
        sg.shutdown()
        sg.server_close()

    s = abrir_servidor(0)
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
        resto = [a for a in sys.argv[2:] if a != "--genie"]
        servir(int(resto[0]) if resto else 8787, "--genie" in sys.argv)
    else:
        sys.exit(__doc__)

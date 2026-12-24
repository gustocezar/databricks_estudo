"""Estúdio de painéis: a tela em que a pessoa escreve o que quer ver e escolhe o painel (protótipo local).

  python3 paineis_html/estudio.py servir [porta]           abre a tela em http://127.0.0.1:8787, com dados fictícios
                                                           (8787 ocupada: usa a próxima livre e diz qual)
  python3 paineis_html/estudio.py servir --genie [porta]   a mesma tela, já aberta na opção da Genie (gasta cota)
  python3 paineis_html/estudio.py testar                   testes sem rede, com os do bot do Teams (estudio_teams.py)

Caminho: texto livre -> assuntos -> visões dos dados -> galeria de layouts -> troca de gráficos -> baixar HTML, app React
(camada do AppKit) ou a especificação painel.yml.

A tela tem duas origens: "Dados fictícios" e "Databricks, pela Genie". Nos fictícios, os dados são os do exemplo, sem
rede e sem modelo de IA: `interpretar` entende o texto por palavras de estudio/biblioteca.yml. Na Genie, o texto vira
perguntas, a Genie escreve o SQL, e as checagens e o warehouse dão os números (estudio_genie.py), com o acesso de quem
entrou pelo botão "Entrar no Databricks" (estudio_login.py) ou já tinha o perfil do projeto na máquina. O botão
"Verificar o meu acesso" lê a API do Databricks nas duas. O servidor só atende esta máquina.
Um relatório do Power BI entra por link ou arquivo (estudio_powerbi.py, sobre powerbi_migracao/).
Mudar um indicador do Power BI e montar a apresentação ficam em estudio_guia.py.
O desenho, o checador (H01 a H16) e a camada React são os do painel_html.py: aqui não há outro gerador de HTML.

O navegador nunca manda SQL nem número: manda o texto, o nome do layout, os ajustes e, se quiser, a marca da empresa
(estudio_marca.py), e a especificação é remontada aqui. Como entregar o painel é a recomendação do estudio_entrega.py.
"""
from __future__ import annotations

import copy
import http.server
import io
import json
import pathlib
import re
import socket
import sys
import tempfile
import threading
import unicodedata
import urllib.parse
import zipfile

import yaml

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parent / "governanca"))
import conexao  # noqa: E402
import estudio_entrega as E  # noqa: E402
import estudio_fontes as F  # noqa: E402
import estudio_guia as EG  # noqa: E402
import estudio_genie as G  # noqa: E402
import estudio_login as L  # noqa: E402
import estudio_marca as M  # noqa: E402
import estudio_powerbi as B  # noqa: E402
import painel_html as P  # noqa: E402

TELA = AQUI / "estudio" / "tela.html"
BIBLIOTECA = yaml.safe_load((AQUI / "estudio" / "biblioteca.yml").read_text(encoding="utf-8"))
MAX_TEXTO = 1000
LARGURAS = (4, 6, 8, 12)
FORMAS = {"linha": "Linha", "barra": "Colunas", "empilhada": "Colunas empilhadas", "barra_h": "Barras deitadas", "tabela": "Tabela",
          "tendencia": "Cartão com tendência", "calor": "Mapa de calor", "multiplos": "Gráficos lado a lado"}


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
        return ["empilhada", "barra", "linha", "multiplos", "calor", "tabela"] if empilha else ["linha", "barra", "multiplos", "calor", "tabela"]
    return ["linha", "barra", "tendencia", "tabela"]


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
    w.update(tipo=forma if forma in ("linha", *P.FORMAS_MOTOR) else "barra", x=v["eixo"], y=v["medida"], rotulos={v["medida"]: v["rotulo"]})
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

def yaml_texto(spec: dict, marca: dict | None = None) -> str:
    return ("# Especificação montada em paineis_html/estudio.py: os mesmos passos checar, desenhar e appkit valem para ela.\n"
            + (f"# Na tela, o painel usou a marca {marca['nome']}. A marca não vai neste arquivo: o comando desenhar usa docs/marca.\n" if marca else "")
            + yaml.safe_dump(spec, allow_unicode=True, sort_keys=False, width=120))


def zip_react(spec: dict, marca: dict | None = None) -> bytes:
    with M.vestir(marca):
        arqs = P.gerar_appkit(spec)
    # o CLI novo pede o pnpm se ninguém disser nada; o npm vem com o Node
    arqs["LEIA.md"] = M._trocar(arqs["LEIA.md"], "databricks apps init --name", "databricks apps init --package-manager npm --name")
    if marca:
        ts = "client/src/pages/painel/spec.ts"
        if marca["cores"]:
            arqs[ts] = M._trocar(arqs[ts], "// Cores de docs/marca/marca.json (paleta do projeto)",
                                 "// Cores da marca informada no estúdio (marca/MARCA.md), completadas com as do projeto")
        arqs |= M.arquivos_react(marca)
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        for nome, txt in arqs.items():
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
    s = s.replace("MODO_ORIGEM", "genie" if genie else "ficticio")
    s = s.replace("EXEMPLOS<", "\n    ".join(f'<button type="button" data-genie="{json.dumps(g)}">{e}</button>' for g in EXEMPLOS for e in EXEMPLOS[g]) + "<")
    return s.replace("TIPO_TITULO", t["titulo"]).replace("TIPO_CORPO", t["corpo"])


class Databricks:
    """As consultas já feitas nesta sessão, só na memória: repetir a pergunta ou trocar o gráfico não gasta cota."""

    def __init__(self, perguntar=G.perguntar_genie, executar=G.executar_sql, listar=conexao.cli):
        self.perguntar, self.executar, self.listar, self.defs = perguntar, executar, listar, G.medidas()
        self.feitas, self.trava = {}, threading.Lock()
        self.tabelas, self.arquivo = {}, None                           # fontes abertas, para conferir a escolha da pessoa

    def esquecer(self):
        """Trocou a conta: o que a anterior consultou não aparece para a nova."""
        with self.trava:
            self.feitas, self.tabelas = {}, {}

    def buscar(self, pergunta: str) -> dict:
        return self._uma_vez(str(pergunta), lambda: G.buscar(str(pergunta), self.perguntar, self.executar))

    def fonte(self, corpo: dict) -> dict:
        """Abre uma fonte do Databricks: pela API; com pelo_warehouse, por DESCRIBE, que usa a cota."""
        t = F.descrever(corpo.get("nome"), self.listar, self.executar if corpo.get("pelo_warehouse") is True else None)
        with self.trava:
            self.tabelas[t["nome"]] = t
        return t

    def receber(self, dados: bytes, nome: str) -> dict:
        a = F.Arquivo(dados, nome)
        with self.trava:                                                # outro arquivo: as contas do anterior não valem mais
            self.arquivo, self.feitas = a, {}
        return a.tabela

    def escolher(self, nome, escolha) -> tuple[str, dict]:
        """(chave, consulta) de um gráfico escolhido na tela. nome None: o arquivo enviado."""
        a = self.arquivo
        t = a and a.tabela if nome is None else self.tabelas.get(nome) if isinstance(nome, str) else None
        if not t:
            raise Pedido("Esta fonte não está mais aberta. Abra de novo.")
        m = F.montar(t, escolha)
        return m["chave"], self._uma_vez(m["chave"], lambda: F.buscar(t, m, a.executar if t["arquivo"] else self.executar))

    def _uma_vez(self, pergunta: str, fazer) -> dict:
        chave = re.sub(r"\s+", " ", pergunta).strip().lower()
        with self.trava:
            vez = self.feitas.setdefault(chave, {"trava": threading.Lock(), "c": None})
        with vez["trava"]:                                              # dois cliques na mesma pergunta: uma consulta
            if vez["c"] is None:
                c = fazer()
                G.visoes(0, c, self.defs)                               # recusa agora o que não vira gráfico
                vez["c"] = c
        return vez["c"]

    def conteudo(self, texto: str, perguntas: list) -> dict:
        achadas = [self.feitas.get(re.sub(r"\s+", " ", str(p)).strip().lower(), {}).get("c") for p in perguntas[:G.MAX_PERGUNTAS]]
        if not achadas or None in achadas:
            raise Pedido("Os dados deste painel não estão mais aqui. Busque de novo.")
        return G.conteudo(texto, achadas, self.defs)


class Sessao:
    """O que vale enquanto o estúdio está aberto, só na memória: a marca enviada, a conta e o acesso já verificado."""

    def __init__(self, transporte=E.transporte, limite_apps: int = E.LIMITE_APPS, login: L.Login | None = None):
        self.marca, self.caps, self.transporte, self.limite_apps = None, None, transporte, limite_apps
        self.login = login or L.Login()
        self.tarefas = conexao.Tarefas()


def responder(caminho: str, corpo: dict, dbx: Databricks | None = None, ses: Sessao | None = None) -> tuple[str, bytes]:
    """(tipo, conteúdo) de cada POST da tela. Só com a origem Genie escolhida na tela os dados vêm do Databricks, e das
    consultas já feitas por /api/buscar; sem a escolha, são os fictícios."""
    ses = ses or Sessao()
    dbx = dbx if corpo.get("genie") is True else None
    js = lambda o: ("application/json", json.dumps(o, ensure_ascii=False).encode())
    if caminho == "/api/marca":                     # corpo vazio: só diz qual marca está valendo
        if corpo.get("limpar"):
            ses.marca = None
        elif corpo:
            ses.marca = M.ler(corpo)
        return js(M.resumo(ses.marca))
    if caminho == "/api/conta":
        return js(L.responder(ses.login, corpo))
    if caminho == "/api/entrega":
        if ses.caps is None or corpo.get("de_novo"):        # sem conta, a recomendação ainda sai: o arquivo HTML
            ses.caps = E.detectar(ses.transporte() if ses.login.perfil else E.SemConta(), ses.limite_apps)
        return js(E.recomendar(ses.caps, corpo.get("publico"), corpo.get("atual"), corpo.get("teams") is True, corpo.get("perguntar") is True))
    if caminho.startswith("/api/powerbi"):
        r = B.responder(caminho, corpo, ses.login)
        return ("application/zip", r) if isinstance(r, bytes) else js(r)
    if caminho.startswith("/api/mudar/"):
        return js(EG.responder(caminho, corpo))
    marca = ses.marca
    texto, aj, cont = corpo.get("texto", ""), corpo.get("ajustes") or {}, None
    if dbx:
        if caminho == "/api/perguntas":
            return js({"perguntas": G.separar(validar_texto(texto)), "limite": G.MAX_PERGUNTAS})
        if caminho == "/api/buscar":
            ses.login.exigir()
            c = dbx.buscar(corpo.get("pergunta", ""))
            return js({"linhas": len(c["dataset"]["linhas"]), "oficial": bool(c["medidas"])})
        if caminho == "/api/fontes/lista":
            ses.login.exigir()
            return js(F.listar(corpo.get("catalogo"), corpo.get("esquema"), dbx.listar))
        if caminho == "/api/fontes/abrir":
            ses.login.exigir()
            return js(dbx.fonte(corpo))
        if caminho == "/api/fontes/buscar":
            if corpo.get("nome") is not None:                           # o arquivo é desta máquina: não pede login
                ses.login.exigir()
            chave, c = dbx.escolher(corpo.get("nome"), corpo.get("escolha"))
            return js({"chave": chave, "titulo": c["pergunta"], "linhas": len(c["dataset"]["linhas"])})
        cont = dbx.conteudo(texto, corpo.get("perguntas") or [])
        if not cont["dados"]["ficticio"] and cont["dados"]["origem"].startswith("Arquivo") and caminho in ("/api/react", "/api/yml"):
            raise Pedido("Com um arquivo, o painel sai em HTML. O app React e o painel.yml consultam o Databricks, e estes dados não estão lá.")
    if caminho == "/api/galeria":
        saida = {"layouts": []}
        for i, (nome, para, oque, _) in LAYOUTS.items():
            r = painel(texto, i, cont=cont)
            saida.update(entendido=r["entendido"], fora=r["fora"])
            saida["layouts"].append({"id": i, "nome": nome, "para": para, "oque": oque, "html": M.desenhar(r["spec"], r["dados"], marca)})
        return "application/json", json.dumps(saida, ensure_ascii=False).encode()
    r = painel(texto, corpo.get("layout", ""), aj, cont)
    if caminho in ("/api/apresentacao/opcoes", "/api/apresentacao/montar"):
        return js(EG.apresentar(caminho, corpo, r["spec"], r["dados"]))
    if caminho == "/api/painel":
        return "application/json", json.dumps({"html": M.desenhar(r["spec"], r["dados"], marca), "visoes": r["visoes"]}, ensure_ascii=False).encode()
    if caminho == "/api/html":
        return "text/html", M.desenhar(r["spec"], r["dados"], marca).encode()
    if caminho == "/api/react":
        return "application/zip", zip_react(r["spec"], marca)
    if caminho == "/api/yml":
        return "application/yaml", yaml_texto(r["spec"], marca).encode()
    raise KeyError(caminho)


class Tela(http.server.BaseHTTPRequestHandler):
    timeout = 120           # segundos sem chegar nada do navegador: solta a conexão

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
        self._enviar(200, "text/html", tela(self.server.genie).encode())

    def do_POST(self):
        if not self._daqui():
            return self._enviar(403, "text/plain", b"recusado")
        try:
            n = int(self.headers.get("Content-Length", 0))
            caminho, _, q = self.path.partition("?")
            if caminho == "/api/powerbi/arquivo":       # o arquivo vem cru e vai direto para um temporário
                q = {k: v[0] for k, v in urllib.parse.parse_qs(q).items()}
                self.close_connection = True
                return self._enviar(200, "application/json", json.dumps(B.arquivo(self.rfile, n, q.get("ext", "").lower(), q.get("nome", "")), ensure_ascii=False).encode())
            if caminho == "/api/mudar/arquivo":
                q = {k: v[0] for k, v in urllib.parse.parse_qs(q).items()}
                self.close_connection = True
                return self._enviar(200, "application/json", json.dumps(EG.enviar(self.rfile, n, q.get("ext", "").lower(), q.get("nome", "")), ensure_ascii=False).encode())
            if caminho == "/api/fontes/arquivo":
                if n > F.MAX_ARQUIVO:
                    self.close_connection = True
                    raise G.Recusa("O arquivo passa de 30 MB. Exporte menos colunas ou um período menor.")
                nome = urllib.parse.parse_qs(q).get("nome", [""])[0]
                return self._enviar(200, "application/json", json.dumps(self.server.dbx.receber(self.rfile.read(n), nome), ensure_ascii=False).encode())
            if n > {"/api/marca": 2 * M.MAX_LOGO, "/api/powerbi/tempo": B.MAX_TEXTO, "/api/powerbi/escopo": B.MAX_ESCOPO}.get(self.path, 50_000):
                self.close_connection = True
                raise Pedido("O logo passa de 300 kB. Envie uma versão menor." if self.path == "/api/marca" else "O pedido está longo demais.")
            corpo = json.loads(self.rfile.read(n) or b"{}")
            ses = self.server.ses
            if self.path in ("/api/andamento", "/api/cancelar"):
                numero = corpo.get("tarefa")
                r = ses.tarefas.ver(numero) if self.path == "/api/andamento" else ses.tarefas.cancelar(numero)
                return self._enviar(200, "application/json", json.dumps(r, ensure_ascii=False).encode())
            with ses.tarefas.abrir(corpo.pop("tarefa", None)):
                r = responder(self.path, corpo, self.server.dbx, ses)
            self._enviar(200, *r)
        except conexao.Falha as e:
            if e.tipo in ("login", "conexao"):
                self.server.ses.login.esquecer_conta()
            self._enviar(503, "application/json", json.dumps({"erro": str(e), "tipo": e.tipo}, ensure_ascii=False).encode())
        except (BrokenPipeError, ConnectionResetError):      # a pessoa fechou a aba: não há para quem responder
            self.close_connection = True
        except KeyError:
            self._enviar(404, "application/json", b'{"erro": "caminho desconhecido"}')
        except G.Recusa as e:
            self._enviar(400, "application/json", json.dumps({"erro": str(e), "sugestoes": e.sugestoes}, ensure_ascii=False).encode())
        except (ValueError, TypeError, AttributeError) as e:
            msg = str(e) if isinstance(e, (Pedido, B.Recusado, M.MarcaInvalida, E.EscolhaInvalida, L.LoginInvalido)) else "Não entendi o que a tela mandou. Recarregue a página."
            self._enviar(400, "application/json", json.dumps({"erro": msg}, ensure_ascii=False).encode())
        except Exception as e:      # noqa: BLE001 — sem resposta, a tela acharia que o estúdio caiu
            self._enviar(500, "application/json", json.dumps({"erro": f"Algo deu errado no estúdio ({type(e).__name__}). O que está na tela continua aqui; tente de novo."}, ensure_ascii=False).encode())

    def log_message(self, *a):      # o texto do pedido não vai para o log
        pass


PORTA = 8787


def ocupante(porta: int) -> str | None:
    """None se o endereço está livre; "estudio" se quem responde é outro estúdio; "outro" se é outro programa.

    Pergunta por conexão, e não só tentando abrir: no Mac, dois programas conseguem abrir a mesma porta (um em todos os
    endereços, outro só em 127.0.0.1), e a pessoa cairia no errado. Olha também o ::1, que é para onde o navegador pode
    levar o nome localhost."""
    import http.client
    for host in ("127.0.0.1", "::1"):
        try:
            socket.create_connection((host, porta), timeout=1).close()
        except OSError:
            continue
        try:
            c = http.client.HTTPConnection(host, porta, timeout=2)
            c.request("GET", "/")
            return "estudio" if b"<title>Est\xc3\xbadio de pain\xc3\xa9is</title>" in c.getresponse().read(2000) else "outro"
        except (OSError, http.client.HTTPException):
            return "outro"
    return None


def abrir_servidor(porta: int, dbx: Databricks | None = None, ses: Sessao | None = None, genie: bool = False):
    """genie: a origem que já vem marcada. Criar o Databricks() não usa a rede: só a busca usa."""
    s = http.server.ThreadingHTTPServer(("127.0.0.1", porta), Tela)
    s.dbx, s.ses, s.genie = dbx or Databricks(), ses or Sessao(), genie

    def trocou():
        s.dbx.esquecer()
        s.ses.caps = None
    s.ses.login.ao_trocar = trocou
    return s


def abrir_livre(porta: int | None, ses: Sessao | None = None, genie: bool = False, inicio: int = PORTA, tentativas: int = 20):
    """(servidor, avisos). Porta escolhida pela pessoa e ocupada: para e diz qual está livre. Sem escolha: usa a próxima livre."""
    avisos, s = [], None
    for p in range(porta or inicio, min((porta or inicio) + tentativas, 65536)):
        quem = ocupante(p)
        if quem is None:
            try:
                s = abrir_servidor(p, None, ses, genie)
                break
            except OSError:                         # alguém abriu entre a pergunta e agora, ou a porta é reservada
                quem = "outro"
        avisos.append(f"O endereço http://127.0.0.1:{p} já está em uso por " + ("outro estúdio aberto." if quem == "estudio" else "outro programa."))
    if s is None:
        raise Pedido(avisos[0] + " Não achei endereço livre por perto: escolha outra porta, por exemplo servir 9300.")
    if porta and s.server_address[1] != porta:
        livre = s.server_address[1]
        s.server_close()
        raise Pedido(avisos[0] + f" Livre agora: servir {livre}.")
    return s, avisos


def servir(porta: int | None, genie: bool, limite_apps: int = E.LIMITE_APPS):
    if porta is not None and not 1024 <= porta <= 65535:
        sys.exit("A porta vai de 1024 a 65535.")
    try:
        s, avisos = abrir_livre(porta, Sessao(limite_apps=limite_apps), genie)
    except Pedido as e:
        sys.exit(str(e))
    s.ses.login.preparar()
    for a in avisos:
        print(a)
    print(f"Estúdio de painéis (abre em {'Databricks, pela Genie' if genie else 'dados fictícios'}; a origem se troca na tela): http://127.0.0.1:{s.server_address[1]}  ·  Ctrl+C para parar", flush=True)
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
        "produto identificado": (f"SELECT `Produto`, MEASURE(`Saldo em aberto`) AS s FROM {mv} WHERE `Foto mais recente` AND `Produto` IS NOT NULL GROUP BY ALL",
                                 [{"Produto": "A", "s": "9"}, {"Produto": "Produto não identificado", "s": "8"}]),
        "saldo mensal": (f"SELECT `Mês de referência`, MEASURE(`Saldo de fechamento`) AS s FROM {mv} GROUP BY ALL",
                         [{"Mês de referência": "2026-11-01", "s": "8"}, {"Mês de referência": "2026-12-01", "s": "9"}]),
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
    caso("genie: saldo por mês avisa que o último mês pode não ter fechado", "pode não ter fechado" in json.dumps(genie("saldo mensal")["spec"], ensure_ascii=False))
    r = genie("saldo mensal")
    caso("genie: o topo do painel diz quando foi a consulta, e não chama isso de data do dado",
         "Consultado em " in M.desenhar(r["spec"], r["dados"]) and "Dados de 20" not in M.desenhar(r["spec"], r["dados"]))
    caso("react: o LEIA.md diz o npm, que vem com o Node", b"--package-manager npm" in zipfile.ZipFile(io.BytesIO(zip_react(r["spec"]))).read("LEIA.md"))
    caso("genie: filtro de vazio numa dimensão que já troca o vazio por rótulo não vira nota falsa",
         "não entram" not in json.dumps(genie("produto identificado")["spec"], ensure_ascii=False))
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
    sg = abrir_servidor(0, dbx, genie=True)
    threading.Thread(target=sg.serve_forever, daemon=True).start()
    try:
        def pedir_g(caminho, corpo=None):
            c = http.client.HTTPConnection("127.0.0.1", sg.server_address[1], timeout=10)
            c.request("POST" if corpo else "GET", caminho, json.dumps({"genie": True, **corpo}) if corpo else None)
            x = c.getresponse()
            return x.status, x.read().decode()
        c, b = pedir_g("/")
        caso("genie: a tela abre na origem pedida e traz as duas", c == 200 and "let ORIGEM = 'genie'" in b and "let ORIGEM = 'ficticio'" in tela() and b.count('name="origem"') == 4)
        n = len(rodadas)
        c, b = pedir_g("/api/html", {"texto": "safra", "layout": "abas", "genie": False})
        caso("genie: sem a escolha na tela, o painel é o fictício e nada é consultado", c == 200 and "DADOS FICTÍCIOS" in b and len(rodadas) == n)
        caso("genie: sem a escolha, buscar no Databricks não existe", pedir_g("/api/buscar", {"pergunta": "saldo por mês", "genie": False})[0] != 200 and len(rodadas) == n)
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
    testar_entrega(caso)
    testar_marca(caso, tudo)
    conexao.casos(caso)
    testar_quedas(caso)
    testar_login(caso)
    B.testar(caso)
    EG.testar(caso)
    F.testar(caso, sys.modules[__name__])
    testar_porta(caso)
    testar_teams(caso, falsa, rodar)
    print(f"{sum(casos)}/{len(casos)} casos")
    return 0 if all(casos) else 1


def testar_quedas(caso):
    """A tela diante de queda, demora, login vencido e erro que ninguém previu. Nada vai à rede."""
    import http.client
    import time
    from unittest.mock import patch

    html = (pathlib.Path(__file__).parent / "estudio" / "tela.html").read_text(encoding="utf-8")
    js = html.split("<script>", 1)[1]
    nomes = re.findall(r"^(?:async )?(?:function|const|let) (\w+)", js, re.M)
    caso("tela: nenhum nome declarado duas vezes, o que deixaria a página morta", len(nomes) > 40 and len(nomes) == len(set(nomes)))
    usados, ids = set(re.findall(r"\$\('#([\w-]+)", js)), set(re.findall(r'id="([\w-]+)"', html)) | set(re.findall(r"id: '([\w-]+)'", js))
    caso("tela: todo elemento que o código procura existe na página", len(usados) > 40 and not {u for u in usados - ids if not u.endswith("-")})      # "passo-" + nome

    def vencido(cmd, prazo=None, folga=0):
        enviados.append(cmd)
        return 1, "", erro[0]
    enviados, erro = [], ["dial tcp: lookup x: no such host"]
    with patch.object(conexao, "_rodar", vencido), patch.object(conexao.Tarefa, "dormir", lambda s, t: None):
        try:
            G.perguntar_genie("x")
            tipo = None
        except conexao.Falha as e:
            tipo = e.tipo
    caso("queda: a pergunta à Genie não vai duas vezes", tipo == "conexao" and len(enviados) == 1)

    lg = L.Login(type("CLI", (), {"perfis": lambda s: {"projeto": "https://a.databricks.com"},
                                  "api": lambda s, p: type("T", (), {"chamar": lambda s, *a: (False, erro[0])})()})(), type("P", (), {"ler": lambda s: ("projeto", "w"), "gravar": lambda s, *v: None})(), "espaco")
    sem_rede = lg.estado()["estado"]
    erro[0] = '{"error":"invalid_grant"}'
    e = lg.estado()
    caso("queda: sem rede não pede outro login; login vencido pede e diz o motivo", sem_rede == "sem_conexao" and e["estado"] == "fora" and e["erro"] == conexao.SemLogin.frase)

    s = abrir_servidor(0, None, Sessao(lambda: None, login=lg), False)
    threading.Thread(target=s.serve_forever, daemon=True).start()

    def pedir(caminho, corpo):
        c = http.client.HTTPConnection("127.0.0.1", s.server_address[1], timeout=10)
        try:
            c.request("POST", caminho, json.dumps(corpo), {"Content-Type": "application/json"})
            r = c.getresponse()
            return r.status, json.loads(r.read())
        finally:
            c.close()
    recebido, comecou = [], threading.Event()

    def responde(caminho, corpo, dbx, ses):
        recebido.append(dict(corpo))
        if corpo["f"] == "espera":
            t = conexao.atual()
            t.passo(2, 9, "Saldo")
            comecou.set()
            t.dormir(20)
        raise {"caiu": conexao.Falha(), "login": conexao.SemLogin(), "bug": ZeroDivisionError("x")}[corpo["f"]]
    try:
        with patch.dict(globals(), {"responder": responde}):
            c, r = pedir("/api/x", {"f": "caiu", "tarefa": "abcdef1"})
            caso("queda: a tela recebe o tipo do problema e uma frase clara", c == 503 and r["tipo"] == "conexao" and "caiu" in r["erro"] and "tarefa" not in recebido[0])
            c, r = pedir("/api/x", {"f": "login"})
            caso("queda: login vencido chega como login", c == 503 and r["tipo"] == "login")
            c, r = pedir("/api/x", {"f": "bug"})
            caso("queda: erro que ninguém previu ainda devolve mensagem", c == 500 and "tente de novo" in r["erro"])
            fim = []
            x = threading.Thread(target=lambda: fim.append(pedir("/api/x", {"f": "espera", "tarefa": "abcdef2"})))
            t0 = time.monotonic()
            x.start()
            comecou.wait(5)
            v = pedir("/api/andamento", {"tarefa": "abcdef2"})[1]
            pedir("/api/cancelar", {"tarefa": "abcdef2"})
            x.join(5)
            caso("queda: a tela acompanha o andamento e cancela na hora", (v["feito"], v["total"], v["agora"]) == (2, 9, "Saldo")
                 and fim and fim[0][1]["tipo"] == "cancelado" and time.monotonic() - t0 < 5)
    finally:
        s.shutdown()
        s.server_close()


def testar_entrega(caso):
    class Falso:
        def __init__(self, apps=3, painel=True, me=True, warehouse=True, genie=True):
            self.r = {"/api/2.0/preview/scim/v2/Me": {"userName": "pessoa@exemplo.test"} if me else None,
                      "/api/2.0/sql/warehouses": {"warehouses": [{"id": "abc"}] if warehouse else []},
                      "/api/2.0/apps": {"apps": [{"name": "painel-x" if painel and not i else f"app-{i}", "url": "https://segredo.test"} for i in range(apps)]},
                      "/api/2.0/lakeview/dashboards?page_size=1": {"dashboards": []},
                      "/api/2.0/genie/spaces": {"spaces": [{"space_id": "abc"}] if genie else []}}
            self.metodos = set()

        def chamar(self, metodo, caminho, corpo=None):
            self.metodos.add(metodo)
            return (True, self.r[caminho]) if self.r.get(caminho) is not None else (False, "recusado")

    class SemCLI:
        def chamar(self, *a):
            raise FileNotFoundError("databricks")
    melhor = lambda T, p, a, **k: E.recomendar(E.detectar(T), p, a, **k)["recomendada"]
    cheio = Falso()
    caps = E.detectar(cheio)
    caso("entrega: a detecção só lê, e não devolve usuário nem endereço", cheio.metodos == {"GET"} and "exemplo.test" not in str(caps) and "segredo" not in str(caps))
    caso("entrega: sem vaga e com app de painel, recomenda a página no app que já existe", melhor(Falso(), "com_acesso", True) == "app_existente")
    caso("entrega: com vaga e sem app de painel, recomenda app novo", melhor(Falso(1, False), "com_acesso", True) == "app_novo")
    caso("entrega: sem vaga e sem app de painel, recomenda AI/BI", melhor(Falso(3, False), "com_acesso", True) == "aibi")
    caso("entrega: só para mim e sem app, recomenda React nesta máquina", melhor(Falso(3, False), "eu", True) == "react_local")
    caso("entrega: de fora e sempre atual, recomenda React + BFF externo, com o que confirmar",
         (lambda r: r["recomendada"] == "react_externo" and len(r["opcoes"][0]["confirmar"]) == 4)(E.recomendar(caps, "fora", True)))
    caso("entrega: foto de agora é o arquivo HTML, para qualquer público", all(melhor(Falso(), p, False) == "html" for p in E.PUBLICOS))
    for nome, T in (("sem conexão", Falso(me=False)), ("sem o CLI", SemCLI()), ("sem warehouse", Falso(warehouse=False))):
        r = E.recomendar(E.detectar(T), "com_acesso", True)
        caso(f"entrega: {nome}, cai no HTML, avisa que não se atualiza e diz o que falta",
             r["recomendada"] == "html" and "não se atualiza" in r["avisos"][0] and all(o["falta"] for o in r["opcoes"][1:]))
    caso("entrega: toda combinação tem uma opção que não precisa de nada", all("html" in v for v in E.ORDEM.values())
         and set(E.ORDEM) == {(p, a) for p in E.PUBLICOS for a in (True, False)})
    caso("entrega: o que não dá para ver nunca sai como 'cabe'", all(o["cabe"] != "sim" or o["id"] in ("html", "react_local")
         for p, a in E.ORDEM for o in E.recomendar(caps, p, a)["opcoes"]))
    caso("entrega: a nota do Teams só aparece quando pedida", "teams" in E.recomendar(caps, "eu", True, True)["opcoes"][0]
         and "teams" not in E.recomendar(caps, "eu", True)["opcoes"][0])
    caso("perguntar: com acesso, a Genie do Databricks; com Teams, o app oficial", melhor(Falso(), "com_acesso", True, perguntar=True) == "genie_databricks"
         and melhor(Falso(), "com_acesso", True, perguntar=True, teams=True) == "genie_teams")
    r = E.recomendar(caps, "fora", True, perguntar=True)
    caso("perguntar: de fora, conta técnica, com o aviso do alcance dela", r["recomendada"] == "genie_tecnica" and "tudo o que a conta técnica lê" in str(r["avisos"]))
    for nome, T in (("sem Genie", Falso(genie=False)), ("sem conexão", Falso(me=False))):
        r = [E.recomendar(E.detectar(T), p, True, perguntar=True) for p in E.PUBLICOS]
        caso(f"perguntar: {nome}, cai no HTML e diz que ele não responde", all(x["recomendada"] == "html" and "não responde" in x["avisos"][0] for x in r))
    caso("perguntar: nenhuma opção de conversa sai como 'cabe' sem confirmar, salvo a Genie só para mim", all(o["cabe"] != "sim" or o["id"] == "html" or (p, o["id"]) == ("eu", "genie_databricks")
         for p in E.PUBLICOS for o in E.recomendar(caps, p, True, perguntar=True)["opcoes"]))
    caso("modelos: só projetos dos dois repositórios, em opções que existem", set(E.MODELOS) <= set(E.OPCOES) and all(
        u in (E._S + n, E._L + n) for v in E.MODELOS.values() for n, u, _ in v))
    caso("toda opção aparece em alguma lista, e toda exigência tem a quem pedir", set(E.OPCOES) == {i for v in [*E.ORDEM.values(), *E.ORDEM_PERGUNTAR.values()] for i in v}
         and {k for o in E.OPCOES.values() for k in o[2]} == set(E.PRECISA))
    ses = Sessao(lambda: cheio)
    r = json.loads(responder("/api/entrega", {"publico": "eu", "atual": True}, None, ses)[1])
    cheio.metodos.clear()
    responder("/api/entrega", {"publico": "fora", "atual": True}, None, ses)
    caso("entrega: a tela recebe a recomendação, e trocar a resposta não lê a API de novo", r["recomendada"] == "app_existente" and not cheio.metodos)


def testar_marca(caso, tudo):
    import base64
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 40
    url = lambda b, t="image/png": f"data:{t};base64," + base64.b64encode(b).decode()
    boa = {"nome": "Seguradora Exemplo", "cores": "#7A1FA2, 00695C", "logo": url(png), "autorizado": True, "regras": "Nunca use o logo sobre foto."}

    def erro(**k):
        try:
            M.ler({**boa, **k})
        except M.MarcaInvalida as e:
            return str(e)
        return ""
    m, r = M.ler(boa), painel(tudo, "abas")
    antes = P.desenhar(r["spec"], r["dados"])
    h = M.desenhar(r["spec"], r["dados"], m)
    caso("marca: cores, logo e nome entram no painel", '["#7a1fa2", "#00695c"' in h and url(png) in h and "marca Seguradora Exemplo" in h
         and "paleta do projeto, não é a marca" not in h)
    caso("marca: os números não mudam, e a conferência passa", P.hash_dados(r["dados"]) in h and h.count("data-kpi") == antes.count("data-kpi"))
    caso("marca: depois de desenhar, volta a paleta do projeto", P.desenhar(r["spec"], r["dados"]) == antes == M.desenhar(r["spec"], r["dados"]))
    caso("marca: sempre oito séries, as da empresa primeiro", all(len(x["claro"]) == len(x["escuro"]) == 8 == len(set(x["claro"])) and x["claro"][:n] == x["cores"]
         for x, n in ((m, 2), (M.ler({**boa, "cores": "#2a78d6"}), 1), (M.ler({**boa, "cores": "#ffffff #000000 #ff0000"}), 3))))
    caso("marca: no modo escuro, toda cor da empresa se lê", all(M.contraste(x, P.marca.M["painel"]["cartao"]["dark"]) >= 3 for x in M.ler({**boa, "cores": "#000000 #14213d"})["escuro"][:2]))
    caso("marca: cor clara e par confuso geram aviso, não troca", (lambda x: x["claro"][:3] == ["#ffee58", "#4a5fd0", "#6250d6"] and sum("contraste" in a or "daltonismo" in a for a in x["avisos"]) == 2)(
        M.ler({**boa, "cores": "#FFEE58 #4a5fd0 #6250d6"})))
    caso("marca: a paleta do projeto passa no mesmo critério de cores vizinhas", all(M.distancia(a, b) >= M.MINIMO for s in (P.marca.SERIES, P.marca.SERIES_ESCURO) for a, b in zip(s, s[1:])))
    caso("marca: cor proibida nunca completa a paleta", "#eb6834" not in M.ler({**boa, "proibidas": "#eb6834"})["claro"] and "proibidas" in erro(proibidas="#7a1fa2"))
    caso("marca: recusa o que está errado e diz por quê", "formato" in erro(cores="azul") and "nome" in erro(nome=" ") and "oficial" in erro(autorizado=False)
         and "logo ou uma cor" in erro(cores="", logo="") and "fonte" in erro(fonte_texto='x";}body{') and "até 8" in erro(cores=" ".join(f"#00000{i}" for i in range(9))))
    caso("marca: logo com conteúdo trocado, tipo errado ou grande demais é recusado", "conteúdo" in erro(logo=url(b"GIF89a")) and "PNG, JPG ou SVG" in erro(logo=url(png, "text/html"))
         and "300 kB" in erro(logo=url(png + b"0" * M.MAX_LOGO)))
    svg = lambda x: erro(logo=url(f'<svg xmlns="http://www.w3.org/2000/svg">{x}</svg>'.encode(), "image/svg+xml"))
    caso("marca: SVG simples entra, com gradiente interno também", svg('<path d="M0 0h9"/>') == "" == svg('<rect fill="url(#g)"/><use href="#a"/><image href="data:image/png;base64,AA"/>'))
    for ruim in ("<script>1</script>", '<rect onload="x()"/>', '<image href="https://x.test/a.png"/>', "<image href='//x.test/a'/>", '<a href = "javascript:1"/>',
                 '<rect fill="url(http://x.test)"/>', "<style>@import 'x'</style>", '<image href="data:image/svg+xml;base64,AA"/>', "<rect fill=\"url('http://x.test')\"/>"):
        caso(f"marca: SVG recusado: {ruim[:34]}", "SVG" in svg(ruim))
    caso("marca: nome com HTML sai escapado", "<b>x" not in M.desenhar(r["spec"], r["dados"], M.ler({**boa, "nome": '<b>x"'})))
    with zipfile.ZipFile(io.BytesIO(zip_react(r["spec"], m))) as z:
        caso("marca: o app React leva as cores, o logo e as regras", "#7a1fa2" in z.read("client/src/pages/painel/spec.ts").decode()
             and z.read("marca/logo.png") == png and "sobre foto" in z.read("marca/MARCA.md").decode())
    ses, pede = Sessao(), {"texto": "safra", "layout": "abas"}
    responder("/api/marca", boa, None, ses)
    com = responder("/api/html", pede, None, ses)[1]
    caso("marca: a tela envia uma vez e vale até tirar", b"Seguradora Exemplo" in com and json.loads(responder("/api/marca", {}, None, ses)[1])["logo"]
         and responder("/api/marca", {"limpar": True}, None, ses)[1] == b"{}" and b"Seguradora Exemplo" not in responder("/api/html", pede, None, ses)[1])
    ses.marca, saidas = m, []
    fios = [threading.Thread(target=lambda s=s: saidas.append((s is ses, b"#7a1fa2" in responder("/api/html", pede, None, s)[1]))) for s in [ses, Sessao()] * 10]
    [f.start() for f in fios], [f.join() for f in fios]
    caso("marca: pedidos ao mesmo tempo não misturam as paletas", len(saidas) == 20 and all(a == b for a, b in saidas))


def testar_teams(caso, falsa, rodar):
    """O bot sem o SDK: pedido, cartão, guarda dos links, configuração e simulador. Com o SDK: estudio_teams.py testar_sdk."""
    import datetime
    import http.client

    import estudio_teams as T
    bot = T.Bot("https://bot.exemplo.test/")
    r = bot.atender("<at>Estúdio</at> saldo por m&ecirc;s e recupera&ccedil;&atilde;o por forma de pagamento", "ana")
    c = r.get("cartao", {"body": [], "actions": [{"url": ""}]})
    txt = json.dumps(c, ensure_ascii=False)
    link = c["actions"][0]["url"]
    i = link.rsplit("/", 1)[-1]
    caso("teams: o pedido vira cartão, com os números, um gráfico e o link", link.startswith("https://bot.exemplo.test/painel/") and "Chart.Line" in txt and "R$ 41,25 mi" in txt)
    caso("teams: o cartão diz que os dados são fictícios e quem abre o link", "Dados fictícios" in txt and "só abre para você" in txt)
    caso("teams: todo gráfico tem texto para quem não o mostra, e o cartão cabe no limite", all("fallback" in x for x in c["body"] if x["type"].startswith("Chart.")) and len(txt.encode()) < 28_000)
    falta = {"paginas": [{"nome": "P", "widgets": [{"tipo": "kpi", "titulo": "Recuperado", "dataset": "d", "coluna": "v", "agregacao": "soma", "formato": "moeda"}]}], "titulo": "T"}
    corpo = lambda ls: json.dumps(T.cartao(falta, {"datasets": {"d": {"colunas": ["mes", "forma", "v"], "linhas": ls}}}, "https://b.exemplo.test"), ensure_ascii=False)      # noqa: E731
    base = [["2026-11", "boleto", 1], ["2026-11", "PIX", 2], ["2026-12", "PIX", 3]]
    caso("teams: cartão com dado faltando diz o que falta, e valor nulo não vira número", "Falta a linha de boleto em 2026-12" in corpo(base) and "Incompleto" not in corpo(base)
         and "Incompleto" in corpo(base + [["2026-12", "boleto", None]]) and "Falta o valor em 1 de 4 linhas" in corpo(base + [["2026-12", "boleto", None]]))
    caso("teams: o link traz o painel completo para quem pediu", bot.guarda.abrir(i, "ana")[0] == 200 and "data-widget" in bot.guarda.abrir(i, "ana")[1])
    caso("teams: outra pessoa e link inexistente recebem a mesma resposta", bot.guarda.abrir(i, "bia") == bot.guarda.abrir("nada", "ana") == bot.guarda.abrir(i, None)
         and bot.guarda.abrir(i, "bia")[0] == 404)
    hora = [0.0]
    g = T.Guarda(lambda: hora[0])
    v = g.por("<p>x</p>", "ana")
    hora[0] = T.VALIDADE
    caso("teams: o link vence em um dia", g.abrir(v, "ana")[0] == 404)
    for _ in range(T.MAX_PAINEIS + 5):
        g.por("x", "ana")
    caso("teams: a memória tem teto", len(g.itens) == T.MAX_PAINEIS)
    caso("teams: rótulo vindo do dado não vira link nem formatação", T.limpo("[clique](http://x.test) **a**") == "clique http://x.test a")
    caso("teams: mês da Genie sai como mês, e dia sai como dia", T.datas(["2026-11-01", "2026-12-01"])("2026-12-01") == "12/2026"
         and T.datas(["2026-12-01", "2026-12-02"])("2026-12-01") == "01/12/2026" and T.datas(["pix"])("pix") == "pix")
    caso("teams: saudação e assunto desconhecido respondem em texto", bot.atender("Oi!", "ana") == {"texto": T.AJUDA} and "entende" in bot.atender("previsão do tempo", "ana")["texto"])
    curto = T.Bot("https://b.exemplo.test", limite=1, hoje=lambda: datetime.date(2026, 12, 16))
    curto.atender("saldo por mês", "ana")
    caso("teams: o limite por dia é de cada pessoa", "limite" in curto.atender("saldo por mês", "ana").get("texto", "") and "cartao" in curto.atender("saldo por mês", "bia"))
    curto.ocupados.add("caio")
    caso("teams: um pedido por vez", "anterior" in curto.atender("saldo por mês", "caio")["texto"])

    criados = []

    def novo():
        criados.append(1)
        return T.S.Databricks(lambda p: _recusar(T) if "clima" in p else falsa(p), rodar)
    b = T.Bot("https://b.exemplo.test", novo)
    r = b.atender("recuperado por mês; o clima de amanhã", "ana")
    caso("teams: pela Genie, o que deu certo vira painel e o que falhou é dito", "Dados do Databricks" in json.dumps(r, ensure_ascii=False) and "Ficou de fora: o clima de amanhã" in json.dumps(r, ensure_ascii=False))
    b.atender("recuperado por mês", "bia")
    caso("teams: cada pedido consulta de novo, sem número guardado de outra conversa", len(criados) == 2)
    caso("teams: se nada deu certo, a recusa da Genie chega em texto", "não achou" in b.atender("o clima de amanhã", "ana").get("texto", ""))
    quebrado = T.Bot("https://b.exemplo.test", lambda: 1 / 0)
    erro, sys.stderr = sys.stderr, io.StringIO()
    try:
        r, log = quebrado.atender("pedido sigiloso", "ana"), sys.stderr.getvalue()
    finally:
        sys.stderr = erro
    caso("teams: erro inesperado não vaza detalhe nem o texto do pedido, e libera a pessoa", "ZeroDivision" not in str(r) and "sigiloso" not in log and not quebrado.ocupados)

    um, dois = "1" * 8 + "-0000-0000-0000-" + "0" * 12, "2" * 8 + "-0000-0000-0000-" + "0" * 12
    bom = {"CLIENT_ID": um, "CLIENT_SECRET": "x", "TENANT_ID": dois, "BOT_ENDERECO": "https://bot.exemplo.com", "BOT_PESSOAS": um, "BOT_LOGIN": "azure-app-service"}

    def recusada(**k):
        try:
            T.config({**bom, **k})
        except T.ConfigInvalida:
            return True
        return False
    caso("teams: a configuração completa passa", T.config(bom)["pessoas"] == {um})
    caso("teams: sem qualquer um dos campos, o bot não liga", all(recusada(**{k: ""}) for k in bom))
    caso("teams: lista aberta, e-mail, endereço sem https, login desconhecido e conferência desligada não passam",
         recusada(BOT_PESSOAS="*") and recusada(BOT_PESSOAS="ana@exemplo.test") and recusada(BOT_ENDERECO="http://bot.exemplo.com")
         and recusada(BOT_LOGIN="nenhum") and recusada(DANGEROUSLY_ALLOW_UNAUTHENTICATED_REQUESTS="1"))
    with tempfile.TemporaryDirectory() as t:
        z = zipfile.ZipFile(T.pacote(um, "https://bot.exemplo.com", pathlib.Path(t) / "a" / "p.zip"))
        m = json.loads(z.read("manifest.json"))
        caso("teams: o pacote tem manifesto e ícones, só para conversa individual e sem segredo", sorted(z.namelist()) == ["color.png", "manifest.json", "outline.png"]
             and m["bots"][0]["scopes"] == ["personal"] and m["validDomains"] == ["bot.exemplo.com"] and "SECRET" not in str(m).upper()
             and len(m["name"]["short"]) <= 30 and len(m["description"]["short"]) <= 80)
        z.close()
    s = T.abrir_simulador(0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    porta = s.server_address[1]

    def pedir(metodo, caminho, corpo=None, **cab):
        h = http.client.HTTPConnection("127.0.0.1", porta, timeout=20)
        h.request(metodo, caminho, corpo, cab)
        x = h.getresponse()
        return x.status, x.read().decode()
    try:
        tela_ok = pedir("GET", "/")
        cod, corpo = pedir("POST", "/api/mensagem", json.dumps({"texto": "saldo por mês"}))
        url = json.loads(corpo)["cartao"]["actions"][0]["url"]
        caso("teams: a simulação abre, responde com cartão e o link funciona", tela_ok[0] == cod == 200 and "dados fictícios" in tela_ok[1] and "/*" not in tela_ok[1].split("</style>")[0].replace("/* ", "")
             and pedir("GET", url.removeprefix(f"http://127.0.0.1:{porta}"))[0] == 200)
        caso("teams: a simulação recusa outro site e mensagem inválida", pedir("GET", "/", Host="site.exemplo.test")[0] == 403
             and pedir("POST", "/api/mensagem", "{}", Origin="http://site.exemplo.test")[0] == 403 and pedir("POST", "/api/mensagem", "[1]")[0] == 400)
    finally:
        s.shutdown()
        s.server_close()


def _recusar(T):
    raise T.G.Recusa("A Genie não achou como responder com os dados do pós-venda.")


def testar_login(caso):
    """O login com um CLI de mentira: nenhum navegador abre e nada vai à rede."""
    import time

    class Processo:
        def __init__(self):
            self.fim, self.codigo, self.morto = threading.Event(), 0, False

        def wait(self, timeout=None):
            self.fim.wait(5)
            return self.codigo

        def kill(self):
            self.morto, self.codigo = True, -9
            self.fim.set()

    class CLIFalso:
        def __init__(self, instalado=True, **contas):
            self.p, self.contas, self.instalado, self.pedidos, self.saiu = None, contas, instalado, [], 0

        def perfis(self):
            if not self.instalado:
                raise FileNotFoundError("databricks")
            return {n.replace("_", "-"): "https://a.databricks.com" for n in self.contas}

        def entrar(self, host):
            self.pedidos.append(host)
            self.p = Processo()
            return self.p

        def sair(self):
            self.saiu += 1
            self.contas.pop("estudio_paineis", None)
            return True

        def api(self, perfil):
            conta = self.contas.get(perfil.replace("-", "_"))

            class T:
                def chamar(_, metodo, caminho, corpo=None):
                    if conta is None or metodo != "GET":
                        return False, "recusado"
                    if caminho.endswith("/Me"):
                        return True, {"displayName": conta}
                    return (True, {"warehouses": [{"id": "w1", "name": "Um"}, {"id": "w2", "name": "Dois"}]}) if "warehouses" in caminho else (conta != "Sem espaço", {})
            return T()

    class PadraoFalso:
        def __init__(self):
            self.v = ("projeto", "outro")

        def ler(self):
            return self.v

        def gravar(self, *v):
            self.v = v

    def novo(**k):
        cli, pad = CLIFalso(**k), PadraoFalso()
        lg = L.Login(cli, pad, "espaco")
        return lg, cli, pad

    def esperar(lg):
        for _ in range(200):
            if lg.processo is None:
                break
            time.sleep(0.01)
        return lg.estado()

    def invalido(f, *a):
        try:
            f(*a)
        except L.LoginInvalido:
            return True
        return False

    ruins = ("", None, "http://a.databricks.com", "https://exemplo.test", "https://a.databricks.com.exemplo.test", "https://exemplo.test/a.databricks.com",
             "https://eu@a.databricks.com", "https://a.databricks.com:99", "--host", "https://accounts.databricks.com", "https://a.databricks.com\n--debug")
    caso("login: só aceita endereço de workspace do Databricks", all(invalido(L.endereco, x) for x in ruins)
         and L.endereco(" https://Dbc-1.a.databricks.com/?o=12#x ") == "https://dbc-1.a.databricks.com" == L.endereco("dbc-1.a.databricks.com")
         and L.endereco("https://adb-1.2.azuredatabricks.net") == "https://adb-1.2.azuredatabricks.net")
    lg, cli, pad = novo(projeto="Pessoa A")
    e = lg.estado()
    caso("login: quem já tem o perfil do projeto entra com ele, sem botão de sair", e["estado"] == "dentro" and e["nome"] == "Pessoa A" and not e["proprio"])
    caso("login: warehouse que a conta não tem é trocado por um dela, e a pessoa pode escolher", e["warehouse"] == "w1" and lg.escolher("w2")["warehouse"] == "w2"
         and pad.v == ("projeto", "w2") and invalido(lg.escolher, "de-outro"))
    lg.sair()
    caso("login: sair não mexe no perfil do projeto", cli.saiu == 0 and pad.v[0] == "projeto")

    dbx = Databricks(lambda p: {}, lambda s: ("", "", []))
    s = abrir_servidor(0, dbx, Sessao(lambda: None, login=lg), True)
    try:
        dbx.feitas, s.ses.caps = {"da pessoa a": {}}, {"x": 1}
        caso("login: enquanto a pessoa entra, a tela espera e nada é buscado", lg.entrar("https://b.databricks.com")["estado"] == "entrando" == lg.estado()["estado"]
             and lg.entrar("https://b.databricks.com")["estado"] == "entrando" and len(cli.pedidos) == 1
             and invalido(responder, "/api/buscar", {"genie": True, "pergunta": "x"}, dbx, s.ses))
        cli.contas["estudio_paineis"] = "Pessoa B"
        cli.p.fim.set()
        e = esperar(lg)
        caso("login: terminou, vale a conta nova, no perfil só do estúdio", e["nome"] == "Pessoa B" and e["proprio"] and pad.v[0] == L.PROPRIO and cli.pedidos == ["https://b.databricks.com"])
        caso("login: trocar de conta apaga o que a anterior consultou e o acesso lido", dbx.feitas == {} and s.ses.caps is None)
        lg.entrar("https://c.databricks.com")
        e = lg.cancelar()
        time.sleep(0.05)
        caso("login: cancelar para o login e mantém a conta em uso", cli.p.morto and e["nome"] == "Pessoa B" and "cancelado" in e["erro"] and lg.estado()["nome"] == "Pessoa B")
        lg.entrar("https://c.databricks.com")
        cli.p.codigo = 1
        cli.p.fim.set()
        e = esperar(lg)
        caso("login: login que falha avisa e mantém a conta em uso", e["nome"] == "Pessoa B" and "não terminou" in e["erro"])
        dbx.feitas = {"da pessoa b": {}}
        e = lg.sair()
        r = json.loads(responder("/api/entrega", {"publico": "com_acesso", "atual": True, "de_novo": True}, dbx, s.ses)[1])
        caso("login: sair apaga só o perfil do estúdio, esquece os dados e barra a busca", cli.saiu == 1 and e["estado"] == "fora" and dbx.feitas == {} and pad.v[0] is None
             and invalido(responder, "/api/buscar", {"genie": True, "pergunta": "x"}, dbx, s.ses) and "Pessoa" not in str(e))
        caso("login: sem conta, a recomendação de entrega ainda sai e cai no HTML", r["recomendada"] == "html")
    finally:
        s.server_close()
    lg, cli, pad = novo(projeto="Pessoa A", estudio_paineis="Pessoa B")
    lg.preparar()
    caso("login: ao reabrir o estúdio, volta a conta que entrou por ele", lg.estado()["nome"] == "Pessoa B")
    caso("login: sem o CLI ou sem perfil, diz o que falta", novo(instalado=False)[0].estado()["estado"] == "sem_cli" and novo()[0].estado()["estado"] == "fora")
    caso("login: conta que não vê o espaço da Genie é avisada", novo(projeto="Sem espaço")[0].estado()["espaco"] is False)
    caso("login: ação desconhecida é recusada", invalido(L.responder, lg, {"acao": "token"}))
    de_verdade = L.Padrao().ler()
    caso("login: o perfil em uso chega às consultas e à Genie", _perfil_chega(de_verdade))


def _perfil_chega(antes):
    import genie
    import sql_util
    try:
        L.Padrao().gravar("p-teste", "w-teste")
        return (sql_util.PERFIL, sql_util.WAREHOUSE, genie.PERFIL, E.transporte().perfil) == ("p-teste", "w-teste", "p-teste", "p-teste")
    finally:
        L.Padrao().gravar(*antes)


def testar_porta(caso):
    class Outro(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass
    outro = http.server.ThreadingHTTPServer(("0.0.0.0", 0), Outro)              # um programa qualquer, em todos os endereços
    p = outro.server_address[1]
    meu = None
    threading.Thread(target=outro.serve_forever, daemon=True).start()
    try:
        s, avisos = abrir_livre(None, inicio=p)
        meu = s
        threading.Thread(target=s.serve_forever, daemon=True).start()
        livre = s.server_address[1]
        caso("porta: ocupada por outro programa, usa a próxima livre e avisa", livre > p and "outro programa" in avisos[0])
        caso("porta: reconhece outro estúdio aberto", ocupante(livre) == "estudio")
        try:
            abrir_livre(p)[0].server_close()
            parou = ""
        except Pedido as e:
            parou = str(e)
        caso("porta: a que a pessoa escolheu não é trocada em silêncio", "já está em uso" in parou and "Livre agora: servir" in parou)
    finally:
        outro.shutdown()
        outro.server_close()
        if meu:
            meu.shutdown()
            meu.server_close()
    caso("porta: livre depois de fechar", ocupante(p) is None)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "testar":
        sys.exit(testar())
    if cmd == "servir":
        import argparse
        a = argparse.ArgumentParser(prog="estudio.py servir")
        a.add_argument("porta", nargs="?", type=int)
        a.add_argument("--genie", action="store_true")
        a.add_argument("--limite-apps", type=int, default=E.LIMITE_APPS, help="quantos apps o workspace aceita (Free Edition: 3)")
        a = a.parse_args(sys.argv[2:])
        servir(a.porta, a.genie, a.limite_apps)
    else:
        sys.exit(__doc__)

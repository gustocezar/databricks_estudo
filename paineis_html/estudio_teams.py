"""Bot do Teams: a pessoa escreve o pedido e recebe um cartão com os números, um gráfico e o link do painel (opção T2).

  python3 paineis_html/estudio_teams.py simular [porta] [--genie]   a conversa no navegador, sem Teams nem Azure
                                                                    (sem --genie, dados fictícios; com ele, gasta cota)
  python3 paineis_html/estudio_teams.py pacote                      o zip para instalar no Teams (specs/.local/teams/)
  python3 paineis_html/estudio_teams.py bot [porta] [--genie]       o bot de verdade; pede o registro no Azure e o SDK de
                                                                    paineis_html/teams/requirements.txt
  python3 paineis_html/estudio_teams.py testar_sdk                  o bot pelo SDK, com o Teams simulado (sem rede)

O texto passa pelo mesmo caminho do estúdio: assuntos, consultas checadas, layout e checador H01 a H16. O cartão leva só o
resumo, porque o Teams não mostra HTML dentro da mensagem. O painel fica guardado neste servidor, só na memória, por um dia,
e o link só abre para quem fez o pedido.

Quem lê o dado é a credencial do servidor, não a pessoa da conversa. Por isso o bot só atende a lista BOT_PESSOAS, só em
conversa individual, e não liga sem essa lista. Configuração e segredos vêm do ambiente e nunca vão para o Git: o passo a
passo está em paineis_html/teams/README.md.
"""
from __future__ import annotations

import datetime as dt
import html
import http.server
import json
import os
import pathlib
import re
import secrets
import struct
import sys
import threading
import time
import zipfile
import zlib

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import estudio as S  # noqa: E402
import estudio_genie as G  # noqa: E402
import estudio_marca as M  # noqa: E402
import painel_html as P  # noqa: E402

VALIDADE = 24 * 3600        # segundos em que o link funciona
MAX_PAINEIS = 200           # guardados ao mesmo tempo; passou disso, sai o mais antigo
PEDIDOS_POR_DIA = 20        # por pessoa, para a cota do warehouse
MAX_PONTOS = 24             # pontos por série no gráfico do cartão
PACOTE = P.RAIZ / "specs" / ".local" / "teams" / "estudio-paineis.zip"
AJUDA = "Escreva o que você quer ver, por exemplo: saldo por mês e recuperação por forma de pagamento."
GUID = re.compile(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}")
CABECALHOS = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
              "Content-Security-Policy": "frame-ancestors 'none'"}


# ---------- 1. painéis guardados ----------

class Guarda:
    """id difícil de adivinhar -> painel e dono. Só na memória: reiniciou o servidor, os links antigos acabam."""

    def __init__(self, agora=time.time):
        self.itens, self.trava, self.agora = {}, threading.Lock(), agora

    def por(self, conteudo: str, dono: str) -> str:
        i = secrets.token_urlsafe(24)
        with self.trava:
            self.itens = {k: v for k, v in self.itens.items() if self.agora() - v["em"] < VALIDADE}
            while len(self.itens) >= MAX_PAINEIS:
                self.itens.pop(next(iter(self.itens)))
            self.itens[i] = {"html": conteudo, "dono": dono, "em": self.agora()}
        return i

    def abrir(self, i: str, quem: str | None) -> tuple[int, str]:
        """(código, HTML). De outra pessoa e inexistente dão a mesma resposta, para não contar que o painel existe."""
        with self.trava:
            p = self.itens.get(i)
        if not quem or not p or p["dono"] != quem or self.agora() - p["em"] >= VALIDADE:
            return 404, _pagina("Este painel não está disponível", "O link vale por um dia e só abre para quem fez o pedido. Peça de novo na conversa.")
        return 200, p["html"]


def _pagina(titulo: str, texto: str) -> str:
    return (f'<!DOCTYPE html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            f'<title>{html.escape(titulo)}</title><body style="font:16px/1.5 system-ui;margin:15vh auto;max-width:32em;padding:0 20px">'
            f"<h1 style=\"font-size:22px\">{html.escape(titulo)}</h1><p>{html.escape(texto)}</p></body></html>")


# ---------- 2. cartão (Adaptive Card 1.5) ----------

def limpo(s) -> str:
    """O cartão entende markdown: rótulo vindo do dado não pode virar link nem formatação."""
    return " ".join(re.sub(r"[\[\]()*_`<>#]+", " ", str(s)).split())[:120]


def datas(valores):
    """Função que escreve os valores de um eixo. Data toda em dia 1 é mês (a Genie devolve 2026-12-01); senão, dia inteiro."""
    ds = [re.fullmatch(r"(\d{4})-(\d{2})(?:-(\d{2}))?", str(v)) for v in valores]
    mensal = all(m and m[3] in (None, "01") for m in ds)

    def escrever(v):
        m = re.fullmatch(r"(\d{4})-(\d{2})(?:-(\d{2}))?", str(v))
        return limpo(v) if not m else f"{m[2]}/{m[1]}" if mensal or not m[3] else f"{m[3]}/{m[2]}/{m[1]}"
    return escrever


def _grafico(w: dict, ds: dict) -> list[dict]:
    """O primeiro gráfico do painel, nativo do Teams. Quem não mostra gráfico recebe os valores em texto (fallback)."""
    ls, pct = P.linhas_dict(ds) if w["tipo"] == "barra_h" else P.no_tempo(P.linhas_dict(ds)), w["formato"] == "percentual"
    eixo, y = w.get("x") or w.get("categoria"), w["y"]
    num = lambda v: round(v * 100, 2) if pct else v
    _mes = datas([l[eixo] for l in ls])
    if w["tipo"] == "barra_h":
        ls = sorted(ls, key=lambda l: -(l[y] or 0)) if w.get("ordenar") != "nao" else ls
        ls = [l for l in ls if l[y] is not None][:10]
        g = {"type": "Chart.HorizontalBar", "data": [{"x": _mes(l[eixo]), "y": num(l[y])} for l in ls]}
        fatos = [(_mes(l[eixo]), l[y]) for l in ls[:6]]
    else:
        series: dict = {}
        for l in ls:
            if l[y] is not None:
                series.setdefault(limpo(l[w["serie"]]) if w.get("serie") else limpo(w["rotulos"][y]), []).append(l)
        g = {"type": "Chart.Line" if w["tipo"] in ("linha", "tendencia", "multiplos") else "Chart.VerticalBar.Grouped",
             "data": [{"legend": n, "values": [{"x": _mes(l[eixo]), "y": num(l[y])} for l in v[-MAX_PONTOS:]]} for n, v in series.items()]}
        if w.get("empilhada"):
            g["stacked"] = True
        fatos = [((f"{n}, " if len(series) > 1 else "") + _mes(v[-1][eixo]), v[-1][y]) for n, v in series.items()] if len(series) > 1 \
            else [(_mes(l[eixo]), l[y]) for v in series.values() for l in v[-6:]]
    g["yAxisTitle" if g["type"] != "Chart.HorizontalBar" else "xAxisTitle"] = {"moeda": "R$", "percentual": "%"}.get(w["formato"], "Quantidade")
    g["fallback"] = {"type": "FactSet", "facts": [{"title": a, "value": P.fmt(b, w["formato"])} for a, b in fatos]}
    return [{"type": "TextBlock", "text": limpo(w["titulo"]), "weight": "Bolder", "wrap": True, "spacing": "Large"}, g,
            *([{"type": "TextBlock", "text": limpo(w["nota"]), "isSubtle": True, "wrap": True}] if w.get("nota") else [])]


def cartao(spec: dict, dados: dict, link: str, avisos: list[str] = ()) -> dict:
    ws = [w for p in spec["paginas"] for w in p["widgets"]]
    ficticio = bool(dados.get("ficticio"))
    corpo = [{"type": "TextBlock", "text": limpo(spec["titulo"]), "size": "Large", "weight": "Bolder", "wrap": True},
             {"type": "TextBlock", "text": f"Dados fictícios, gerados em {_quando(dados)}" if ficticio else f"Dados do Databricks, consultados em {_quando(dados)}",
              "isSubtle": True, "wrap": True, "spacing": "None"}]
    for w in [w for w in ws if w["tipo"] == "kpi"][:4]:
        v, antes = P.valor_kpi(w, dados["datasets"][w["dataset"]])
        linhas = [{"type": "TextBlock", "text": limpo(w["titulo"]), "isSubtle": True, "wrap": True},
                  {"type": "TextBlock", "text": "Incompleto" if v is None else P.fmt(v, w["formato"]), "size": "ExtraLarge", "weight": "Bolder", "spacing": "None"}]
        if antes is not None and v is not None:
            d = v - antes
            linhas.append({"type": "TextBlock", "text": ("+" if d > 0 else "") + P.fmt_delta(d, w["formato"]) + " " + limpo(w.get("rotulo_comparacao", "frente ao anterior")),
                           "wrap": True, "spacing": "None"})
        falta = P.aviso_kpi(w, dados["datasets"][w["dataset"]])
        if falta:
            linhas.append({"type": "TextBlock", "text": limpo(falta), "wrap": True, "color": "Warning", "spacing": "None"})
        corpo.append({"type": "Container", "items": linhas})
    g = next((w for w in ws if w["tipo"] in ("linha", "barra", "barra_h", "tendencia", "multiplos", "calor")), None)
    if g:
        corpo += _grafico(g, dados["datasets"][g["dataset"]])
    n = len([w for w in ws if w["tipo"] != "kpi"])
    corpo += [{"type": "TextBlock", "text": a, "wrap": True, "color": "Warning"} for a in avisos]
    corpo.append({"type": "TextBlock", "text": f"O painel completo tem {n} {'gráfico ou tabela' if n == 1 else 'gráficos e tabelas'}. O link vale por um dia e só abre para você.",
                  "isSubtle": True, "wrap": True})
    return {"type": "AdaptiveCard", "version": "1.5", "$schema": "http://adaptivecards.io/schemas/adaptive-card.json", "body": corpo,
            "actions": [{"type": "Action.OpenUrl", "title": "Abrir o painel", "url": link}]}


def _quando(dados: dict) -> str:
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(dados.get("gerado_em", "")))
    return f"{m[3]}/{m[2]}/{m[1]}" if m else "data não informada"


# ---------- 3. do texto à resposta ----------

class Bot:
    """O que o bot faz com uma mensagem, sem saber de Teams. novo_dbx cria o acesso ao Databricks; None: dados fictícios."""

    def __init__(self, endereco: str, novo_dbx=None, marca: dict | None = None, guarda: Guarda | None = None, limite: int = PEDIDOS_POR_DIA,
                 hoje=dt.date.today):
        self.endereco, self.novo_dbx, self.marca, self.limite, self.hoje = endereco.rstrip("/"), novo_dbx, marca, limite, hoje
        self.guarda, self.usos, self.ocupados, self.trava = guarda or Guarda(), {}, set(), threading.Lock()

    def atender(self, texto: str, quem: str) -> dict:
        """{"texto": ...} ou {"cartao": ...}. Nunca levanta erro de pedido: a mensagem é para a pessoa ler."""
        texto = re.sub(r"\s+", " ", html.unescape(re.sub(r"<at>.*?</at>|<[^>]+>", " ", texto or ""))).strip()
        if not texto or S._plano(texto).strip(" !.?") in ("oi", "ola", "ajuda", "help", "bom dia", "boa tarde", "boa noite"):
            return {"texto": AJUDA}
        with self.trava:
            if quem in self.ocupados:
                return {"texto": "Ainda estou montando o seu pedido anterior. Espere ele chegar e mande este de novo."}
            chave = (quem, self.hoje())
            self.usos = {k: v for k, v in self.usos.items() if k[1] == self.hoje()}
            if self.usos.get(chave, 0) >= self.limite:
                return {"texto": f"Você já fez {self.limite} pedidos hoje, que é o limite por pessoa. Os links de hoje continuam abrindo."}
            self.usos[chave] = self.usos.get(chave, 0) + 1
            self.ocupados.add(quem)
        try:
            return self._montar(texto, quem)
        except G.Recusa as e:
            sug = [limpo(s) for s in list(e.sugestoes)[:3]]
            return {"texto": str(e) + (" Você pode perguntar: " + "; ".join(sug) + "." if sug else "")}
        except S.Pedido as e:
            return {"texto": str(e)}
        except Exception as e:  # noqa: BLE001  o detalhe fica no servidor, sem o texto do pedido
            print(f"erro ao montar o painel: {type(e).__name__}", file=sys.stderr, flush=True)
            return {"texto": "Não consegui montar este painel. Tente escrever de outro jeito; se continuar, avise quem cuida do bot."}
        finally:
            with self.trava:
                self.ocupados.discard(quem)

    def _montar(self, texto: str, quem: str) -> dict:
        S.validar_texto(texto)
        cont, avisos = None, []
        if self.novo_dbx:
            dbx = self.novo_dbx()                   # um por pedido: o número é sempre o de agora, não o de outra conversa
            todas, boas, recusas = G.separar(texto), [], []
            for p in todas[:G.MAX_PERGUNTAS]:
                try:
                    dbx.buscar(p)
                    boas.append(p)
                except G.Recusa as e:
                    recusas.append((p, e))
            if not boas:
                raise recusas[0][1] if recusas else S.Pedido(AJUDA)
            avisos += [f"Ficou de fora: {limpo(p)}. {limpo(e)}" for p, e in recusas]
            avisos += [f"Ficou de fora, porque respondo até {G.MAX_PERGUNTAS} perguntas por vez: {limpo(p)}." for p in todas[G.MAX_PERGUNTAS:]]
            cont = dbx.conteudo(texto, boas)
        r = S.painel(texto, "executivo", cont=cont)
        avisos += [f"Não reconheci: {limpo(', '.join(r['fora']))}."] if r["fora"] else []
        i = self.guarda.por(M.desenhar(r["spec"], r["dados"], self.marca), quem)
        return {"cartao": cartao(r["spec"], r["dados"], f"{self.endereco}/painel/{i}", avisos)}


# ---------- 4. simulador: a conversa no navegador, só nesta máquina ----------

class Simulador(S.Tela):
    """Herda do estúdio a regra de só atender esta máquina. Não usa nada do Teams."""

    def do_GET(self):
        if not self._daqui():
            return self._enviar(403, "text/plain", b"recusado")
        caminho = self.path.split("?")[0]
        if caminho == "/":
            p, t = P.marca.M["painel"], P.marca.M["tipografia"]
            cor = lambda m: "".join(f"--{k}:{p[k][m]};" for k in ("fundo", "cartao", "texto", "selecao"))
            s = (AQUI / "teams" / "simulador.html").read_text(encoding="utf-8").replace("/*CLARO*/", cor("light")).replace("/*ESCURO*/", cor("dark"))
            s = s.replace("/*SERIES*/", json.dumps(P.marca.M["series"]["claro"]))
            s = s.replace("ORIGEM", "Databricks, pela Genie (cada pedido usa a cota)" if self.server.bot.novo_dbx else "dados fictícios")
            return self._enviar(200, "text/html", s.replace("TIPO_TITULO", t["titulo"]).replace("TIPO_CORPO", t["corpo"]).encode())
        if caminho.startswith("/painel/"):
            codigo, corpo = self.server.bot.guarda.abrir(caminho.removeprefix("/painel/"), "simulacao")
            return self._enviar(codigo, "text/html", corpo.encode())
        self._enviar(404, "text/plain", "não existe".encode())

    def do_POST(self):
        if not self._daqui():
            return self._enviar(403, "text/plain", b"recusado")
        try:
            n = int(self.headers.get("Content-Length", 0))
            texto = json.loads(self.rfile.read(n))["texto"] if 0 < n < 20_000 and self.path == "/api/mensagem" else None
            assert isinstance(texto, str)
        except (ValueError, KeyError, TypeError, AssertionError):
            self.close_connection = True
            return self._enviar(400, "application/json", b'{"texto": "Mensagem inv\xc3\xa1lida."}')
        self._enviar(200, "application/json", json.dumps(self.server.bot.atender(texto, "simulacao"), ensure_ascii=False).encode())


def abrir_simulador(porta: int, genie: bool = False, novo_dbx=S.Databricks):
    s = http.server.ThreadingHTTPServer(("127.0.0.1", porta), Simulador)
    s.bot = Bot(f"http://127.0.0.1:{s.server_address[1]}", novo_dbx if genie else None, limite=1000)
    return s


def simular(porta: int | None, genie: bool):
    inicio = porta or 8797
    for p in range(inicio, inicio + (1 if porta else 20)):
        if S.ocupante(p) is None:
            break
    else:
        sys.exit(f"O endereço http://127.0.0.1:{inicio} já está em uso. Escolha outra porta, por exemplo: simular {inicio + 100}")
    s = abrir_simulador(p, genie)
    print(f"Simulação da conversa ({'Databricks, pela Genie' if genie else 'dados fictícios'}): http://127.0.0.1:{p}  ·  Ctrl+C para parar", flush=True)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        s.server_close()


# ---------- 5. o bot de verdade, pelo SDK da Microsoft ----------

class ConfigInvalida(ValueError):
    pass


def config(env=os.environ) -> dict:
    """Lê e confere o ambiente. Falha fechado: sem registro, sem lista de pessoas ou sem login no link, o bot não liga."""
    v = {k: (env.get(k) or "").strip() for k in ("CLIENT_ID", "CLIENT_SECRET", "TENANT_ID", "BOT_ENDERECO", "BOT_PESSOAS", "BOT_LOGIN", "BOT_ESCUTA")}
    faltam = [k for k in ("CLIENT_ID", "CLIENT_SECRET", "TENANT_ID", "BOT_ENDERECO", "BOT_PESSOAS", "BOT_LOGIN") if not v[k]]
    if faltam:
        raise ConfigInvalida("Faltam no ambiente: " + ", ".join(faltam) + ". O passo a passo está em paineis_html/teams/README.md.")
    if env.get("DANGEROUSLY_ALLOW_UNAUTHENTICATED_REQUESTS"):
        raise ConfigInvalida("DANGEROUSLY_ALLOW_UNAUTHENTICATED_REQUESTS aceita mensagem de qualquer um. Tire do ambiente.")
    for k in ("CLIENT_ID", "TENANT_ID"):
        v[k] = v[k].lower()
        if not GUID.fullmatch(v[k]):
            raise ConfigInvalida(f"{k} não tem o formato de um id do Azure.")
    if not re.fullmatch(r"https://[a-z0-9.-]+\.[a-z]{2,}", v["BOT_ENDERECO"].rstrip("/").lower()):
        raise ConfigInvalida("BOT_ENDERECO precisa ser o endereço público, com https:// e sem caminho.")
    v["BOT_ENDERECO"] = v["BOT_ENDERECO"].rstrip("/").lower()
    if v["BOT_LOGIN"] != "azure-app-service":
        raise ConfigInvalida("BOT_LOGIN só aceita azure-app-service: é o login da Microsoft na frente do link que diz quem está abrindo.")
    v["pessoas"] = {x.strip().lower() for x in v["BOT_PESSOAS"].split(",") if x.strip()}
    if not all(GUID.fullmatch(x) for x in v["pessoas"]):
        raise ConfigInvalida("BOT_PESSOAS é a lista de ids de objeto do Entra ID, separados por vírgula. Não aceita e-mail nem *.")
    return v


def criar_app(cfg: dict, bot: Bot, **opcoes):
    """A App do SDK com a conversa e a página do painel. O SDK confere a assinatura de toda mensagem que chega."""
    import asyncio

    import uvicorn
    from fastapi import FastAPI
    from fastapi.responses import HTMLResponse
    from microsoft_teams.api import MessageActivity, MessageActivityInput, TypingActivityInput
    from microsoft_teams.apps import ActivityContext, App, FastAPIAdapter
    from microsoft_teams.cards import AdaptiveCard

    web, vistas, tarefas = FastAPI(docs_url=None, redoc_url=None, openapi_url=None), {}, set()
    porta = opcoes.pop("porta", 3978)
    servidor = lambda a: uvicorn.Server(uvicorn.Config(a, host=cfg["BOT_ESCUTA"] or "127.0.0.1", port=porta, log_level="warning", access_log=False))
    app = App(client_id=cfg["CLIENT_ID"], tenant_id=cfg["TENANT_ID"], http_server_adapter=FastAPIAdapter(app=web, server_factory=servidor),
              **({"client_secret": cfg["CLIENT_SECRET"]} | opcoes))

    async def painel(request):                      # rota do Starlette: a do FastAPI não resolve tipos importados aqui dentro
        # o App Service apaga este cabeçalho se vier de fora e só ele o escreve, depois do login (BOT_LOGIN)
        codigo, corpo = bot.guarda.abrir(request.path_params["i"], request.headers.get("x-ms-client-principal-id", "").lower() or None)
        return HTMLResponse(corpo, codigo, CABECALHOS)
    web.add_route("/painel/{i}", painel)

    @web.get("/privacidade")
    async def privacidade():
        return HTMLResponse(_pagina("Privacidade", "O pedido vai para a Genie do Databricks da empresa. O painel fica na memória deste servidor por um dia e "
                                    "só abre para quem pediu. O bot guarda a contagem de pedidos do dia por pessoa e não registra o texto."), 200, CABECALHOS)

    @web.get("/termos")
    async def termos():
        return HTMLResponse(_pagina("Termos de uso", "Uso interno. Confira a consulta no painel antes de usar o número numa decisão."), 200, CABECALHOS)

    @app.on_message
    async def mensagem(ctx: ActivityContext[MessageActivity]):
        a = ctx.activity
        quem, agora = (a.from_.aad_object_id or "").lower(), time.time()
        tenant = (a.conversation.tenant_id or "").lower()
        for k in [k for k, t in vistas.items() if agora - t > 3600]:
            del vistas[k]
        if a.id in vistas:                          # o Teams repete a mensagem quando a resposta demora
            return
        vistas[a.id] = agora
        if a.conversation.conversation_type != "personal":
            await ctx.send("Só respondo em conversa individual, porque o painel é de quem pediu. Me chame no chat.")
            return
        if tenant != cfg["TENANT_ID"] or quem not in cfg["pessoas"]:
            await ctx.send("Você ainda não está na lista de quem pode usar este bot. Peça a inclusão a quem cuida dele.")
            return

        async def trabalhar():
            try:
                r = await asyncio.to_thread(bot.atender, a.text, quem)
                msg = MessageActivityInput().add_card(AdaptiveCard.model_validate(r["cartao"])) if "cartao" in r else MessageActivityInput(text=r["texto"])
                await app.send(a.conversation.id, msg, service_url=a.service_url)
            except Exception as e:  # noqa: BLE001
                print(f"erro ao responder no Teams: {type(e).__name__}", file=sys.stderr, flush=True)
        await ctx.send(TypingActivityInput())
        if bot.novo_dbx:
            await ctx.send("Estou montando o painel. Costuma levar de meio minuto a dois minutos.")
        t = asyncio.create_task(trabalhar())        # a Genie demora mais do que o Teams espera pela resposta
        tarefas.add(t)
        t.add_done_callback(tarefas.discard)
    return app, web


def ligar(porta: int, genie: bool):
    import asyncio
    try:
        cfg = config()
        app, _ = criar_app(cfg, Bot(cfg["BOT_ENDERECO"], S.Databricks if genie else None), porta=porta)
    except ConfigInvalida as e:
        sys.exit(str(e))
    except ImportError:
        sys.exit("Falta o SDK do Teams: pip install -r paineis_html/teams/requirements.txt (Python 3.11 ou mais novo).")
    print(f"Bot ligado na porta {porta}, com {'dados do Databricks' if genie else 'dados fictícios'}.", flush=True)
    asyncio.run(app.start(porta))


# ---------- 6. pacote para instalar no Teams ----------

def _png(lado: int, pixel) -> bytes:
    """PNG RGBA sem biblioteca. pixel(x, y) -> (r, g, b, a), com x e y de 0 a 1."""
    linhas = b"".join(b"\0" + b"".join(bytes(pixel((x + .5) / lado, (y + .5) / lado)) for x in range(lado)) for y in range(lado))
    parte = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    return b"\x89PNG\r\n\x1a\n" + parte(b"IHDR", struct.pack(">IIBBBBB", lado, lado, 8, 6, 0, 0, 0)) + parte(b"IDAT", zlib.compress(linhas, 9)) + parte(b"IEND", b"")


def _barras(x: float, y: float) -> bool:
    return any(a <= x <= a + .12 and 1 - h <= y <= .74 for a, h in ((.26, .46), (.44, .60), (.62, .76)))


def manifesto(client_id: str, endereco: str) -> dict:
    cor = P.marca.M["painel"]["selecao"]["light"]
    return {"$schema": "https://developer.microsoft.com/json-schemas/teams/v1.25/MicrosoftTeams.schema.json", "manifestVersion": "1.25",
            "version": "1.0.0", "id": client_id, "name": {"short": "Estúdio de painéis", "full": "Estúdio de painéis do pós-venda"},
            "description": {"short": "Peça um painel por texto e receba o resumo e o link.",
                            "full": "Escreva o que você quer ver. O bot responde com os números principais, um gráfico e o link do painel completo."},
            "developer": {"name": "Pós-venda", "websiteUrl": endereco, "privacyUrl": f"{endereco}/privacidade", "termsOfUseUrl": f"{endereco}/termos"},
            "icons": {"color": "color.png", "outline": "outline.png"}, "accentColor": cor,
            "bots": [{"botId": client_id, "scopes": ["personal"], "supportsFiles": False, "isNotificationOnly": False,
                      "commandLists": [{"scopes": ["personal"], "commands": [{"title": "ajuda", "description": "O que dá para pedir"}]}]}],
            "permissions": ["identity"], "validDomains": [endereco.removeprefix("https://")]}


def pacote(client_id: str, endereco: str, destino: pathlib.Path = PACOTE) -> pathlib.Path:
    cor = P.marca.M["painel"]["selecao"]["light"].lstrip("#")
    rgb = tuple(int(cor[i:i + 2], 16) for i in (0, 2, 4))
    destino.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(manifesto(client_id, endereco), ensure_ascii=False, indent=2))
        z.writestr("color.png", _png(192, lambda x, y: (255, 255, 255, 255) if _barras(x, y) else (*rgb, 255)))
        z.writestr("outline.png", _png(32, lambda x, y: (255, 255, 255, 255 if _barras(x, y) else 0)))
    return destino


if __name__ == "__main__":
    args = sys.argv[1:]
    genie = "--genie" in args
    args = [a for a in args if a != "--genie"]
    cmd, porta = (args or [""])[0], int(args[1]) if len(args) > 1 and args[1].isdigit() else None
    if cmd == "simular":
        simular(porta, genie)
    elif cmd == "bot":
        ligar(porta or 3978, genie)
    elif cmd == "pacote":
        try:
            c = config()
        except ConfigInvalida as e:
            sys.exit(str(e))
        print(f"{pacote(c['CLIENT_ID'], c['BOT_ENDERECO']).relative_to(P.RAIZ)}: envie este arquivo ao admin do Teams.")
    elif cmd == "testar_sdk":
        from teams import testes_sdk
        sys.exit(testes_sdk.testar())
    else:
        sys.exit(__doc__)

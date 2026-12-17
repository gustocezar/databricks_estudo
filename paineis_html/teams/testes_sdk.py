"""O bot pelo SDK da Microsoft, com o serviço do Teams trocado por um servidor desta máquina. Sem rede e sem registro.

  python3 paineis_html/estudio_teams.py testar_sdk     (pede paineis_html/teams/requirements.txt)

A assinatura das mensagens é conferida pelo SDK com as chaves públicas da Microsoft. Aqui se prova que mensagem sem assinatura
ou com assinatura inventada é recusada, e o caminho de uma mensagem aceita roda com a conferência desligada, só no teste.
"""
from __future__ import annotations

import asyncio
import http.server
import json
import pathlib
import sys
import threading

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import estudio_teams as T  # noqa: E402

APP, TENANT, ANA, BIA = (f"{n}{n}{n}{n}{n}{n}{n}{n}-0000-0000-0000-000000000000" for n in "1234")
CFG = {"CLIENT_ID": APP, "CLIENT_SECRET": "segredo-de-teste", "TENANT_ID": TENANT, "BOT_ENDERECO": "https://bot.exemplo.test", "BOT_ESCUTA": "", "pessoas": {ANA}}


class TeamsFalso(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        corpo = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.recebidas.append(corpo)
        r = b'{"id": "resposta"}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(r)))
        self.end_headers()
        self.wfile.write(r)

    def log_message(self, *a):
        pass


def ficha() -> str:
    """Uma ficha com o formato que o SDK lê, sem valor nenhum fora deste teste."""
    import base64
    b = lambda o: base64.urlsafe_b64encode(json.dumps(o).encode()).rstrip(b"=").decode()
    return ".".join((b({"alg": "RS256", "typ": "JWT"}), b({"aud": "teste", "appid": APP, "exp": 4102444800}), "c2VtLXZhbG9y"))


def mensagem(servico: str, texto: str, i: str, quem: str = ANA, tenant: str = TENANT, tipo: str = "personal") -> dict:
    return {"type": "message", "id": i, "text": texto, "channelId": "msteams", "serviceUrl": servico, "timestamp": "2026-12-16T12:00:00Z",
            "from": {"id": "29:x", "name": "Pessoa", "aadObjectId": quem}, "recipient": {"id": f"28:{APP}", "name": "bot"},
            "conversation": {"id": "conversa", "conversationType": tipo, "tenantId": tenant}, "channelData": {"tenant": {"id": tenant}}}


def testar() -> int:
    try:
        import httpx2 as httpx
        import microsoft_teams.apps  # noqa: F401
    except ImportError:
        print("Falta o SDK do Teams: pip install -r paineis_html/teams/requirements.txt (Python 3.11 ou mais novo).")
        return 1
    casos = []

    def caso(nome, ok):
        casos.append(bool(ok))
        print(("ok    " if ok else "FALHA ") + nome)

    falso = http.server.ThreadingHTTPServer(("127.0.0.1", 0), TeamsFalso)
    falso.recebidas = []
    threading.Thread(target=falso.serve_forever, daemon=True).start()
    servico = f"http://127.0.0.1:{falso.server_address[1]}"

    async def rodar():
        async def cliente(**k):
            bot = T.Bot(CFG["BOT_ENDERECO"])
            app, web = T.criar_app(CFG, bot, **k)
            await app.initialize()
            return httpx.AsyncClient(transport=httpx.ASGITransport(app=web), base_url="http://bot")

        async def mandar(c, *a, **k):
            """O que o bot mandou ao Teams por causa desta mensagem, sem o aviso de que está escrevendo."""
            falso.recebidas.clear()
            r = await c.post("/api/messages", json=mensagem(servico, *a, **k))
            for _ in range(60):
                await asyncio.sleep(.05)
                if [x for x in falso.recebidas if x["type"] == "message"]:
                    break
            await asyncio.sleep(.1)
            return r.status_code, [x for x in falso.recebidas if x["type"] == "message"]

        c = await cliente()
        m = mensagem(servico, "saldo por mês", "a0")
        caso("sem assinatura, a mensagem é recusada", (await c.post("/api/messages", json=m)).status_code == 401)
        caso("com assinatura inventada, também", (await c.post("/api/messages", json=m, headers={"Authorization": "Bearer a.b.c"})).status_code == 401)
        caso("e nada foi enviado ao Teams", not falso.recebidas)

        c = await cliente(client_secret=None, token=lambda *a: ficha(), dangerously_allow_unauthenticated_requests=True)
        cod, r = await mandar(c, "saldo por mês e recuperação por forma de pagamento", "a1")
        anexo = (r[0].get("attachments") or [{}])[0] if r else {}
        caso("quem está na lista recebe o cartão", cod == 200 and len(r) == 1 and anexo.get("contentType") == "application/vnd.microsoft.card.adaptive")
        conteudo = anexo.get("content", {})
        igual = T.Bot(CFG["BOT_ENDERECO"]).atender("saldo por mês e recuperação por forma de pagamento", ANA)["cartao"]
        caso("o SDK entrega ao Teams as mesmas partes que o bot montou, com o gráfico", [x["type"] for x in conteudo.get("body", [])] == [x["type"] for x in igual["body"]]
             and any(x["type"].startswith("Chart.") for x in igual["body"]))
        caminho = conteudo["actions"][0]["url"].removeprefix(CFG["BOT_ENDERECO"])
        dona = await c.get(caminho, headers={"X-MS-CLIENT-PRINCIPAL-ID": ANA.upper()})
        caso("o link abre para quem pediu, sem guardar cópia nem deixar pôr em moldura", dona.status_code == 200 and "data-widget" in dona.text
             and dona.headers["cache-control"] == "no-store" and "frame-ancestors 'none'" in dona.headers["content-security-policy"])
        caso("o link não abre para outra pessoa nem sem login", (await c.get(caminho, headers={"X-MS-CLIENT-PRINCIPAL-ID": BIA})).status_code == 404
             and (await c.get(caminho)).status_code == 404)
        _, r = await mandar(c, "saldo por mês", "a1")
        caso("mensagem repetida pelo Teams não monta outro painel", not r)
        for nome, k in (("fora da lista", {"quem": BIA}), ("de outra empresa", {"tenant": BIA}), ("em canal", {"tipo": "channel"})):
            _, r = await mandar(c, "saldo por mês", "a" + nome, **k)
            caso(f"{nome}: responde em texto e não monta painel", len(r) == 1 and not r[0].get("attachments"))
        caso("as páginas de privacidade e de termos existem", all([(await c.get(p)).status_code == 200 for p in ("/privacidade", "/termos")]))
        caso("a documentação automática da API fica desligada", (await c.get("/docs")).status_code == 404 and (await c.get("/openapi.json")).status_code == 404)
    try:
        asyncio.run(rodar())
    finally:
        falso.shutdown()
        falso.server_close()
    print(f"{sum(casos)}/{len(casos)} casos")
    return 0 if all(casos) else 1

"""A conexão do estúdio com o Databricks: o que fazer quando ela cai, demora ou a pessoa cancela.

- **Caiu:** tenta de novo só o que vale a pena, com espera curta, e para. Não insiste em cada consulta de um relatório.
- **Login venceu, cota acabou:** para na hora. Tentar de novo não resolve.
- **Demora:** a tela pergunta por `/api/andamento` e mostra quanto falta.
- **Cancelar:** a consulta é cancelada também no Databricks, para não gastar cota à toa.

Cada ação da tela é uma Tarefa, com o número que a tela sorteou. O trabalho corre na mesma thread do pedido, e quem fala com
o Databricks pega a tarefa por `atual()`, sem passar parâmetro de mão em mão.
"""
from __future__ import annotations

import contextlib
import json
import re
import subprocess
import threading
import time

TEMPO_CHAMADA = 30          # segundos de uma chamada do CLI. Sem rede, ele mesmo insiste calado por minutos (medido em 18/12)
TEMPO_RESULTADO = 90        # o mesmo, quando a resposta traz os dados
DEVAGAR = 12                # segundos até a tela avisar que está demorando
FOLGA = 5                   # segundos que o cancelar espera pelo número da consulta recém-enviada
TEMPO_CONSULTA = 600        # segundos de uma consulta; depois disso, é cancelada no Databricks
ESPERAS = (1, 3, 6)         # segundos entre uma tentativa e a seguinte, só em falha de conexão que volta logo
MAX_TAREFAS = 200
CAIU = re.compile(r"no such host|dial tcp|connection (?:refused|reset|timed out)|network is (?:unreachable|down)|i/o timeout|tls handshake|no route to host|"
                  r"deadline exceeded|unexpected eof|\beof\b|server misbehaving|bad gateway|service unavailable|gateway time-?out|temporarily_unavailable", re.I)
VENCEU = re.compile(r"invalid_grant|refresh token|access token could not|cannot (?:get|retrieve) access token|unauthenticated|invalid access token|\b401\b|default credentials|not been authenticated|token is expired", re.I)
COTA = re.compile(r"free daily limit|could not be processed by the warehouse|quota", re.I)


class Falha(RuntimeError):
    """A mensagem vai para a pessoa. tipo: conexao, login, cota, demora ou cancelado."""
    tipo = "conexao"

    def __init__(self, msg=None):
        super().__init__(msg or self.frase)
    frase = "A conexão com o Databricks caiu. Confira a internet ou a VPN e tente de novo."


class SemLogin(Falha):
    tipo, frase = "login", "O seu login no Databricks venceu. Entre de novo para continuar."


class SemCota(Falha):
    tipo, frase = "cota", "A cota diária do Databricks acabou. O que já está na tela continua aqui; tente amanhã."


class Demorou(Falha):
    tipo, frase = "demora", "A consulta passou de dez minutos e foi cancelada no Databricks. Tente um período menor, ou mais tarde."


class Cancelada(Falha):
    tipo, frase = "cancelado", "Cancelado. O que já estava na tela continua valendo."


def classificar(msg: str) -> Falha | None:
    """O que a mensagem do CLI quer dizer. None: não é problema de conexão nem de acesso."""
    for padrao, f in ((COTA, SemCota), (VENCEU, SemLogin), (CAIU, Falha)):
        if padrao.search(msg or ""):
            return f()
    return None


class Tarefa:
    def __init__(self):
        self.feito, self.total, self.agora, self.aviso, self.link = 0, 0, "", "", ""
        self.inicio, self.fim = time.monotonic(), threading.Event()

    def passo(self, feito: int, total: int, agora: str = ""):
        self.feito, self.total, self.agora = feito, total, agora

    def checar(self):
        if self.fim.is_set():
            raise Cancelada()

    def dormir(self, s: float):
        self.fim.wait(s)
        self.checar()

    def estado(self) -> dict:
        return {"existe": True, "feito": self.feito, "total": self.total, "agora": self.agora, "aviso": self.aviso, "link": self.link, "segundos": round(time.monotonic() - self.inicio)}


_aqui = threading.local()


def atual() -> Tarefa:
    return getattr(_aqui, "tarefa", None) or Tarefa()


class Tarefas:
    """As ações em curso, pelo número que a tela sorteou."""

    def __init__(self):
        self.abertas, self.trava = {}, threading.Lock()

    @contextlib.contextmanager
    def abrir(self, numero):
        t = Tarefa()
        with self.trava:
            vale = isinstance(numero, str) and re.fullmatch(r"[a-z0-9]{6,40}", numero) and numero not in self.abertas and len(self.abertas) < MAX_TAREFAS
            if vale:
                self.abertas[numero] = t
        _aqui.tarefa = t
        try:
            yield t
        finally:
            _aqui.tarefa = None
            if vale:
                with self.trava:
                    self.abertas.pop(numero, None)

    def ver(self, numero) -> dict:
        t = self.abertas.get(numero) if isinstance(numero, str) else None
        return t.estado() if t else {"existe": False}

    def cancelar(self, numero) -> dict:
        t = self.abertas.get(numero) if isinstance(numero, str) else None
        if t:
            t.fim.set()
        return {"cancelada": bool(t)}


def _rodar(cmd: list, prazo: float, folga: float = 0) -> tuple[int | None, str, str]:
    """(código, saída, erro) do CLI; código None: passou do prazo. Cancelar na tela encerra o comando na hora, ou depois da folga."""
    t, t0, pediu = atual(), time.monotonic(), None
    with subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace") as p:
        try:
            while True:
                try:
                    saida, erro = p.communicate(timeout=0.25)
                    return p.returncode, saida, erro
                except subprocess.TimeoutExpired:
                    if t.fim.is_set():
                        pediu = pediu or time.monotonic()
                        if time.monotonic() - pediu >= folga:
                            t.checar()
                    passou = time.monotonic() - t0
                    if passou > prazo:
                        return None, "", ""
                    if passou > DEVAGAR:
                        t.aviso = "O Databricks está demorando para responder."
        finally:
            if p.poll() is None:
                p.kill()


def cli(args: list, corpo=None, repetir=True, prazo=TEMPO_CHAMADA, folga=0) -> dict:
    """Uma chamada do CLI com o perfil em uso. Falha de conexão tenta de novo; login vencido e cota param na hora.

    repetir=False: para o que não pode acontecer duas vezes, como mandar a pergunta à Genie."""
    import sql_util
    t = atual()
    cmd = ["databricks", *args, "--profile", str(sql_util.PERFIL), "-o", "json"]
    for vez in range(len(ESPERAS) + 1):
        t.checar()
        with sql_util.corpo_json(corpo) if corpo is not None else contextlib.nullcontext([]) as extra:
            codigo, saida, erro = _rodar(cmd + extra, prazo, folga)
        if codigo is None:              # o CLI já insistiu esse tempo todo: repetir só faria a pessoa esperar mais
            raise Falha()
        if codigo == 0:
            t.aviso = ""
            return json.loads(saida or "{}", strict=False)
        erro = (erro or saida or "falhou").strip()
        f = classificar(erro)
        if f is None:
            raise RuntimeError(erro[:600])
        if f.tipo != "conexao" or not repetir or vez == len(ESPERAS):
            raise f
        t.aviso = f"A conexão falhou. Tentando de novo ({vez + 1} de {len(ESPERAS)})."
        t.dormir(ESPERAS[vez])
    raise Falha()


def conferir():
    """Antes de uma leitura longa: a conta responde? Sem isto, a queda viraria "tabela não achada" em todas."""
    cli(["current-user", "me"])


def executar(sql: str):
    """Igual ao sql_util.executar, para a tela: (estado, erro, linhas). Problema de conexão ou de acesso levanta Falha."""
    import sql_util
    t = atual()
    # 0s: o número da consulta volta na hora. Esperando aqui, quem cancelasse não teria o que mandar parar, e ela rodaria até o fim
    r = cli(["api", "post", "/api/2.0/sql/statements"], {"warehouse_id": sql_util.WAREHOUSE, "statement": sql, "wait_timeout": "0s"}, prazo=TEMPO_RESULTADO, folga=FOLGA)
    ident, t0, pausa = r.get("statement_id"), time.monotonic(), 0.2
    try:
        while r.get("status", {}).get("state") in ("PENDING", "RUNNING"):
            if time.monotonic() - t0 > TEMPO_CONSULTA:
                raise Demorou()
            t.dormir(pausa)
            pausa = min(2, pausa * 2)
            r = cli(["api", "get", f"/api/2.0/sql/statements/{ident}"], prazo=TEMPO_RESULTADO)
    except (Falha, KeyboardInterrupt):
        _parar_no_databricks(ident)
        raise
    st = r.get("status", {})
    estado, erro = st.get("state", "FAILED"), st.get("error", {}).get("message", "")
    if estado != "SUCCEEDED":
        if COTA.search(erro):
            raise SemCota()
        return estado, erro, []
    man, res = r.get("manifest") or {}, r.get("result") or {}
    dados, prox = list(res.get("data_array") or []), res.get("next_chunk_internal_link")
    while prox:
        pg = cli(["api", "get", prox], prazo=TEMPO_RESULTADO)
        dados, prox = dados + (pg.get("data_array") or []), pg.get("next_chunk_internal_link")
    total = man.get("total_row_count")
    if man.get("truncated") or (total is not None and int(total) != len(dados)):
        return "FAILED", f"resultado incompleto: vieram {len(dados)} linhas", []
    cols = [c["name"] for c in man.get("schema", {}).get("columns", [])]
    return estado, erro, [dict(zip(cols, x)) for x in dados]


def _parar_no_databricks(ident):
    """Melhor esforço: sem conexão, o warehouse termina a consulta sozinho."""
    import sql_util
    try:
        subprocess.run(["databricks", "api", "post", f"/api/2.0/sql/statements/{ident}/cancel", "--profile", str(sql_util.PERFIL)], capture_output=True, timeout=15)
    except (OSError, subprocess.SubprocessError):
        pass


# ---------- testes sem rede ----------

def casos(caso):
    from unittest.mock import patch
    feitas, no_envio = [], []

    def respostas(*rs):
        fila = list(rs)

        def rodar(cmd, prazo=None, folga=0, **k):
            abertos = []
            for x in cmd:                   # o corpo vai por arquivo: aqui, guarda o que estava nele
                if x.startswith("@"):
                    with open(x[1:], encoding="utf-8") as f:
                        x = f.read()
                abertos.append(x)
            feitas.append((abertos, prazo))
            if "/cancel" in " ".join(cmd):
                return 0, "{}", ""
            if no_envio and not no_envio[0].fim.is_set():
                no_envio[0].fim.set()
                if not folga:               # como o _rodar de verdade: sem folga, o envio morre antes da resposta
                    raise Cancelada()
            r = fila.pop(0)
            return (None, "", "") if r is None else (0, json.dumps(r), "") if isinstance(r, dict) else (1, "", r)
        feitas.clear()
        aqui = globals()
        pilha = contextlib.ExitStack()
        pilha.enter_context(patch.dict(aqui, {"_rodar": rodar}))
        pilha.enter_context(patch.object(subprocess, "run", side_effect=rodar))
        return pilha

    def tenta(f):
        try:
            return f()
        except Falha as e:
            return e.tipo
    caiu, linha = 'Get "https://x": dial tcp: lookup x: no such host', {"statement_id": "s1", "status": {"state": "SUCCEEDED"}, "result": {"data_array": [["1"]]}, "manifest": {"schema": {"columns": [{"name": "v"}]}, "total_row_count": 1}}
    correndo = {"statement_id": "s1", "status": {"state": "RUNNING"}}
    sem_espera = patch.object(Tarefa, "dormir", lambda self, s: self.checar())
    with sem_espera:
        with respostas(caiu, "unexpected EOF", linha):
            caso("conexão: caiu e voltou, a consulta termina", tenta(lambda: executar("x")) == ("SUCCEEDED", "", [{"v": "1"}]) and len(feitas) == 3 and all(p for _, p in feitas))
        with respostas(None, linha):
            caso("conexão: sem resposta no prazo, não espera tudo de novo", tenta(lambda: executar("x")) == "conexao" and len(feitas) == 1)
        with respostas(*[caiu] * 9):
            caso("conexão: caiu de vez, para depois de poucas tentativas", tenta(lambda: executar("x")) == "conexao" and len(feitas) == len(ESPERAS) + 1)
        with respostas(*['error getting token: token refresh: http 400: {"error":"invalid_grant"}'] * 9):
            caso("conexão: token recusado também é login vencido", tenta(lambda: executar("x")) == "login" and len(feitas) == 1)
        with respostas(*["Error: A new access token could not be retrieved because the refresh token is invalid."] * 9):
            caso("conexão: login vencido para na hora e diz que é o login", tenta(lambda: executar("x")) == "login" and len(feitas) == 1)
        with respostas(*["Error: free daily limit reached"] * 9):
            caso("conexão: cota esgotada para na hora", tenta(lambda: executar("x")) == "cota" and len(feitas) == 1)
        with respostas(correndo, *[caiu] * 9):
            caso("conexão: caiu com a consulta rodando, pede ao Databricks para parar", tenta(lambda: executar("x")) == "conexao" and "/cancel" in " ".join(feitas[-1][0]))
        with respostas(correndo, *[correndo] * 9), patch.object(time, "monotonic", side_effect=[0, 0, 1, TEMPO_CONSULTA + 2] + [TEMPO_CONSULTA + 2] * 9):
            caso("conexão: consulta que não termina é cancelada no Databricks", tenta(lambda: executar("x")) == "demora" and "/cancel" in " ".join(feitas[-1][0]))
        with respostas(correndo, correndo):
            t = _aqui.tarefa = Tarefa()
            no_envio.append(t)              # cancelou com o envio no ar: o número chega, e a consulta para
            r = tenta(lambda: executar("x"))
            _aqui.tarefa = None
            no_envio.clear()
            caso("conexão: cancelar durante o envio também para a consulta no Databricks", r == "cancelado" and "/cancel" in " ".join(feitas[-1][0]) and '"wait_timeout": "0s"' in " ".join(feitas[0][0]))
        with respostas({**linha, "manifest": {**linha["manifest"], "total_row_count": 2}}):
            caso("conexão: resultado pela metade não vira número", executar("x")[0] == "FAILED")
        with respostas({"status": {"state": "FAILED", "error": {"message": "TABLE_OR_VIEW_NOT_FOUND"}}}):
            caso("conexão: erro da própria consulta não é queda", executar("x")[:2] == ("FAILED", "TABLE_OR_VIEW_NOT_FOUND"))
        with respostas(*[caiu] * 9):
            caso("conexão: o que não pode ir duas vezes não é repetido", tenta(lambda: cli(["genie"], repetir=False)) == "conexao" and len(feitas) == 1)
    with patch.dict(globals(), {"DEVAGAR": 0.1}):
        t0, aviso = time.monotonic(), Tarefa()
        _aqui.tarefa = aviso
        r = _rodar(["sleep", "15"], 2)      # folga para máquina lenta: o aviso só sai se o comando abrir antes do prazo
        caso("conexão: comando que não responde é encerrado no prazo, com aviso de demora", r[0] is None and time.monotonic() - t0 < 10 and "demorando" in aviso.aviso)
        aviso.fim.set()
        caso("conexão: cancelar com folga ainda espera a resposta do envio", tenta(lambda: _rodar(["sh", "-c", "sleep 0.6; echo n1"], 9, folga=3)) == (0, "n1\n", ""))
        t0 = time.monotonic()
        caso("conexão: cancelar encerra o comando sem esperar", tenta(lambda: _rodar(["sleep", "5"], 9)) == "cancelado" and time.monotonic() - t0 < 3)
        _aqui.tarefa = None
        caso("conexão: comando que termina devolve a saída", _rodar(["echo", "oi"], 5)[:2] == (0, "oi\n"))
    ts = Tarefas()
    with ts.abrir("abcdef1") as t, respostas(correndo, correndo):
        t.passo(2, 9, "Saldo")
        v = ts.ver("abcdef1")
        caso("conexão: a tela vê quanto falta e o que está rodando", v["existe"] and (v["feito"], v["total"], v["agora"]) == (2, 9, "Saldo") and atual() is t)
        original = Tarefa.dormir
        with patch.object(Tarefa, "dormir", lambda self, s: (ts.cancelar("abcdef1"), original(self, 0))):
            caso("conexão: cancelar para a espera e a consulta no Databricks", tenta(lambda: executar("x")) == "cancelado" and "/cancel" in " ".join(feitas[-1][0]))
    caso("conexão: acabou, some da lista; número estranho não derruba nada", not ts.ver("abcdef1")["existe"] and not ts.cancelar(["x"])["cancelada"] and not ts.ver(None)["existe"] and not ts.abertas)


def testar() -> int:
    out = []

    def caso(n, ok):
        out.append(bool(ok))
        print(("ok    " if ok else "FALHA ") + n)
    casos(caso)
    print(f"{sum(out)}/{len(out)} casos")
    return 0 if all(out) else 1


if __name__ == "__main__":
    import pathlib
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    sys.exit(testar() if sys.argv[1:] == ["testar"] else "uso: python3 governanca/conexao.py testar")

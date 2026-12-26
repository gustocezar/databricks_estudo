"""Entrar no Databricks pelo navegador, a partir do estúdio: cada pessoa lê com o próprio acesso.

O botão da tela chama `databricks auth login`, o login oficial (OAuth). Ele abre a página do Databricks no navegador e
guarda o acesso na configuração do CLI desta máquina, num perfil só do estúdio (PROPRIO). Aqui não passa senha nem token,
e os outros perfis não são tocados: sair apaga só o do estúdio.

Quem já tem o perfil do projeto na máquina continua com ele até clicar em "Entrar com outra conta". Trocar de conta apaga
da memória o que a conta anterior consultou (`ao_trocar`). Nada aqui usa o warehouse, então não gasta cota.
"""
from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys
import threading

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "governanca"))
import conexao  # noqa: E402

PROPRIO = "estudio-paineis"
ESPERA = 300                        # segundos para a pessoa terminar o login no navegador
# só endereços do Databricks: o login não pode ser mandado para outro site
DOMINIOS = r"databricks\.com|azuredatabricks\.net|databricks\.us|databricks\.azure\.us|databricks\.azure\.cn"
ENDERECO = re.compile(rf"(?:https://)?((?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+(?:{DOMINIOS}))(?:[/?#]\S*)?", re.I)


class LoginInvalido(ValueError):
    """A mensagem vai para a pessoa."""


def endereco(texto) -> str:
    m = ENDERECO.fullmatch(str(texto or "").strip())
    if not m:
        raise LoginInvalido("Cole o endereço do seu workspace, como aparece no navegador. Ele começa com https:// e é do Databricks.")
    host = m.group(1).lower()
    if host.startswith(("accounts.", "login.", "docs.", "www.")):
        raise LoginInvalido("Esse endereço não é de um workspace. Abra o seu workspace no navegador e copie o endereço de lá.")
    return "https://" + host


class CLI:
    """O que o login pede ao Databricks CLI. Os testes usam outro no lugar."""

    def perfis(self) -> dict:
        """{perfil: endereço} da configuração desta máquina, sem usar a rede."""
        r = subprocess.run(["databricks", "auth", "profiles", "--skip-validate", "-o", "json"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        return {p["name"]: p.get("host", "") for p in (json.loads(r.stdout or "{}").get("profiles") or [])}

    def entrar(self, host: str):
        """O processo que abre o navegador e espera a pessoa."""
        return subprocess.Popen(["databricks", "auth", "login", "--host", host, "--profile", PROPRIO, "--timeout", f"{ESPERA}s"],
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def sair(self) -> bool:
        return subprocess.run(["databricks", "auth", "logout", "--profile", PROPRIO, "--delete", "--auto-approve"],
                              stdin=subprocess.DEVNULL, capture_output=True, timeout=30).returncode == 0

    def api(self, perfil: str):
        from cenario import TransporteCLI
        return TransporteCLI(perfil, prazo=conexao.TEMPO_CHAMADA)


class Padrao:
    """Onde o resto do estúdio lê o perfil e o warehouse: sql_util e genie. O estúdio é um processo para uma pessoa só."""

    def ler(self):
        import sql_util
        return sql_util.PERFIL, sql_util.WAREHOUSE

    def gravar(self, perfil, warehouse):
        import genie
        import sql_util
        sql_util.PERFIL = genie.PERFIL = perfil
        sql_util.WAREHOUSE = warehouse


class Login:
    def __init__(self, cli=None, padrao=None, espaco: str | None = None):
        self.cli, self.padrao, self.espaco = cli or CLI(), padrao or Padrao(), espaco
        self.perfil, self.warehouse = self.padrao.ler()
        self.projeto = self.perfil
        self.conta, self.erro, self.processo, self.vez = None, "", None, 0
        self.ao_trocar = lambda: None
        self.motivo = "conta"                       # por que a última leitura da conta falhou: conexao, login ou conta
        self.trava = threading.RLock()

    # ---- o que a tela pergunta ----
    def preparar(self):
        """Ao abrir o estúdio: volta a conta que entrou por aqui da última vez, se houver. Não usa a rede."""
        try:
            if PROPRIO in self.cli.perfis():
                self._usar(PROPRIO)
        except (OSError, ValueError, subprocess.SubprocessError):
            pass                                    # sem o CLI: a tela diz na primeira leitura

    def estado(self) -> dict:
        with self.trava:
            if self.processo:
                return {"estado": "entrando"}
            if self.conta:
                return {**self.conta, "warehouse": self.warehouse, "erro": self.erro}
            vez, perfil = self.vez, self.perfil
        base = {"estado": "fora", "erro": self.erro, "host": ""}
        try:
            perfis = self.cli.perfis()
        except (OSError, subprocess.SubprocessError):
            return {**base, "estado": "sem_cli"}
        except ValueError:
            return base
        base["host"] = perfis.get(perfil) or perfis.get(self.projeto) or ""
        if not perfil or perfil not in perfis:
            return base
        conta = self._ler(perfil, perfis[perfil])
        if not conta and self.motivo != "conta":    # a rede caiu: pedir outro login não resolveria
            return {**base, "estado": "sem_conexao" if self.motivo == "conexao" else "fora", "erro": self.erro or (conexao.SemLogin.frase if self.motivo == "login" else "")}
        with self.trava:
            if vez == self.vez and conta:           # ninguém trocou de conta enquanto a API respondia
                self._guardar(conta)
                return {**conta, "warehouse": self.warehouse, "erro": self.erro}
        return base

    def esquecer_conta(self):
        """Uma consulta disse que o login venceu ou que a rede caiu: a próxima leitura confere de novo, sem trocar de conta."""
        with self.trava:
            self.conta = None

    def exigir(self):
        """Antes de consultar ou de ler o acesso: com a conta saída ou no meio do login, nada vai ao Databricks."""
        with self.trava:
            if self.processo:
                raise LoginInvalido("Termine o login no navegador antes de buscar os dados.")
            if not self.perfil:
                raise LoginInvalido("Entre no Databricks para buscar os dados.")

    # ---- o que a tela manda ----
    def entrar(self, host) -> dict:
        host = endereco(host)
        with self.trava:
            if self.processo:
                return {"estado": "entrando"}
            try:
                p = self.cli.entrar(host)
            except OSError:
                return {"estado": "sem_cli", "erro": "", "host": host}
            self.vez += 1
            self.processo, self.erro = p, ""
            threading.Thread(target=self._esperar, args=(p, self.vez, host), daemon=True).start()
        return {"estado": "entrando"}

    def cancelar(self) -> dict:
        with self.trava:
            p, self.processo = self.processo, None
            self.vez += 1
            self.erro = "Login cancelado." if p else self.erro
        if p:
            p.kill()
        return self.estado()

    def sair(self) -> dict:
        """Só da conta que entrou por aqui. O perfil do projeto serve a outras ferramentas e fica como está."""
        with self.trava:
            if self.processo or self.perfil != PROPRIO:
                return self.estado()
            try:
                ok = self.cli.sair()
            except (OSError, subprocess.SubprocessError):
                ok = False
            self.erro = "" if ok else "Parei de usar a conta, mas não consegui apagá-la da configuração desta máquina."
            self._usar(None)
        return self.estado()

    def escolher(self, warehouse) -> dict:
        with self.trava:
            if not self.conta or warehouse not in {w["id"] for w in self.conta["warehouses"]}:
                raise LoginInvalido("Esse warehouse não está na lista da sua conta.")
            self.warehouse = warehouse
            self.padrao.gravar(self.perfil, warehouse)
        return self.estado()

    # ---- por dentro ----
    def _usar(self, perfil):
        self.vez += 1
        self.perfil, self.conta = perfil, None
        self.padrao.gravar(perfil, self.warehouse)
        self.ao_trocar()

    def _guardar(self, conta):
        self.conta = conta
        ids = [w["id"] for w in conta["warehouses"]]
        if ids and self.warehouse not in ids:
            self.warehouse = ids[0]
            self.padrao.gravar(self.perfil, self.warehouse)

    def _esperar(self, p, vez, host):
        try:
            ok = p.wait(timeout=ESPERA + 15) == 0
        except subprocess.TimeoutExpired:
            p.kill()
            ok = False
        conta = self._ler(PROPRIO, host) if ok else None
        with self.trava:
            if vez != self.vez:                     # cancelado: o que chegou depois não vale
                return
            self.processo = None
            if not ok:
                self.erro = "O login não terminou. Tente de novo e conclua na página que abre no navegador."
                return
            self._usar(PROPRIO)
            if conta:
                self._guardar(conta)
            else:
                self.erro = "O login terminou, mas o workspace não respondeu. Confira o endereço e o seu acesso a ele."

    def _ler(self, perfil, host) -> dict | None:
        """Quem é, que warehouses pode usar e se vê o espaço da Genie. Só leitura. None: a API não aceitou a conta."""
        T = self.cli.api(perfil)
        try:
            ok, eu = T.chamar("GET", "/api/2.0/preview/scim/v2/Me")
            if not ok or not isinstance(eu, dict):
                f = conexao.classificar(str(eu))
                self.motivo = f.tipo if f else "conta"
                return None
            ok, w = T.chamar("GET", "/api/2.0/sql/warehouses")
            lista = (w.get("warehouses") or []) if ok and isinstance(w, dict) else []
            sid = self.espaco or json.loads((RAIZ / "governanca" / "genie" / "espacos.json").read_text(encoding="utf-8"))["analista"]
            espaco = T.chamar("GET", f"/api/2.0/genie/spaces/{sid}")[0]
        except OSError:
            return None
        return {"estado": "dentro", "nome": eu.get("displayName") or eu.get("userName") or "sua conta", "host": host,
                "warehouses": [{"id": x["id"], "nome": x.get("name") or x["id"]} for x in lista if x.get("id")],
                "espaco": bool(espaco), "proprio": perfil == PROPRIO}


def responder(login: Login, corpo: dict) -> dict:
    acao = corpo.get("acao")
    if acao == "entrar":
        return login.entrar(corpo.get("host"))
    if acao == "cancelar":
        return login.cancelar()
    if acao == "sair":
        return login.sair()
    if acao == "warehouse":
        return login.escolher(corpo.get("id"))
    if acao is None:
        return login.estado()
    raise LoginInvalido("Não entendi o que a tela mandou. Recarregue a página.")

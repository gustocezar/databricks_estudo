"""Teste sem rede da tarefa 40_ligar_dqx_studio: o app e o Lakebase do DQX Studio (P38, L105, L130).

Roda o notebook gerado (carga_diaria/src/notebooks/40_ligar_dqx_studio.py) com um WorkspaceClient e um dbutils falsos e
confere o que ele pede à API em cada situação:
  - Lakebase desligado pela cota e app ativo: religa o endpoint, para e liga o app (o app que subiu sem banco fica em
    "setup is required");
  - Lakebase desligado e app parado: religa e liga; Lakebase ligado: só liga o app parado, ou não faz nada;
  - lakebase_endpoint vazio: não chama o Lakebase; endpoint inexistente ou que não religa em 10 min: falha com a
    instrução; trilha A: não toca em nada; trilha inválida ou app ausente na trilha B: falha.
Depois, as mutações: cada defeito plantado no notebook (sem religar, sem reiniciar, máscara errada, sem esperar, endpoint
ignorado) tem de ser pego por algum caso, para provar que o teste não passa à toa.

O teste lê o notebook gerado, que é o que vai para o workspace, e antes confere que ele é igual ao NB_STUDIO de
carga_diaria/gerar_carga.py, lido sem executar o gerador (que consulta o Unity Catalog pela CLI e não roda no CI sem
segredos). Uso: python3 carga_diaria/ensaios/ligar_dqx_studio.py [testar]
"""
import ast
import contextlib
import enum
import io
import json
import sys
import time
import types
from pathlib import Path

GERADOR = Path(__file__).resolve().parents[1] / "gerar_carga.py"
NOTEBOOK = GERADOR.parent / "src" / "notebooks" / "40_ligar_dqx_studio.py"
EP = "projects/projeto/branches/branch/endpoints/primary"


class NotFound(Exception):
    pass


class Saida(Exception):
    def __init__(self, valor):
        super().__init__(valor)
        self.valor = json.loads(valor)


class Estado(enum.Enum):
    ACTIVE = "ACTIVE"
    STARTING = "STARTING"
    STOPPED = "STOPPED"


def rodar(fonte, trilha="B", endpoint=EP, desligado=False, app_estado="ACTIVE", ep_existe=True, app_existe=True,
          religa_em=1):
    """Executa o notebook; devolve (saída do dbutils.notebook.exit ou "Erro: mensagem", chamadas feitas à API)."""
    chamadas = []
    est = {"desligado": desligado, "patch": False, "gets_depois": 0}

    def app(estado):
        return types.SimpleNamespace(compute_status=types.SimpleNamespace(state=Estado(estado)))

    class Api:
        def do(self, metodo, caminho, query=None, body=None):
            chamadas.append((metodo, caminho, query, body))
            if not ep_existe:
                raise NotFound(caminho)
            if metodo == "PATCH":
                if query == {"update_mask": "spec.disabled"} and body == {"spec": {"disabled": False}}:
                    est["patch"] = True
                return {"done": True}
            if est["patch"]:
                est["gets_depois"] += 1
            religado = est["patch"] and est["gets_depois"] >= religa_em
            return {"spec": {"disabled": est["desligado"] and not est["patch"]},
                    "status": {"disabled": est["desligado"] and not religado}}

    class Futuro:
        def __init__(self, valor):
            self.valor = valor

        def result(self):
            return self.valor

    class Apps:
        def get(self, nome):
            chamadas.append(("apps.get", nome))
            if not app_existe:
                raise NotFound(nome)
            return app(app_estado)

        def start(self, nome):
            chamadas.append(("apps.start", nome))
            return Futuro(app("ACTIVE"))

        def stop(self, nome):
            chamadas.append(("apps.stop", nome))
            return Futuro(app("STOPPED"))

    class WorkspaceClient:
        def __init__(self):
            self.api_client, self.apps = Api(), Apps()

    sdk = types.ModuleType("databricks.sdk")
    sdk.WorkspaceClient = WorkspaceClient
    erros = types.ModuleType("databricks.sdk.errors")
    erros.NotFound = NotFound
    falsos = {"databricks": types.ModuleType("databricks"), "databricks.sdk": sdk, "databricks.sdk.errors": erros}
    widgets = {"trilha_dqx": trilha, "lakebase_endpoint": endpoint}

    def sair(valor):
        raise Saida(valor)

    dbutils = types.SimpleNamespace(
        widgets=types.SimpleNamespace(text=lambda k, padrao: widgets.setdefault(k, padrao), get=lambda k: widgets[k]),
        notebook=types.SimpleNamespace(exit=sair))
    antes = {k: sys.modules.get(k) for k in falsos}
    dormir, time.sleep = time.sleep, lambda s: None
    sys.modules.update(falsos)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            exec(compile(fonte, NOTEBOOK.name, "exec"), {"dbutils": dbutils, "__name__": "notebook"})
        return "sem saída", chamadas
    except Saida as s:
        return s.valor, chamadas
    except Exception as e:  # noqa: BLE001 - o caso decide se o erro era esperado
        return f"{type(e).__name__}: {e}", chamadas
    finally:
        time.sleep = dormir
        for k, v in antes.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v


def acoes(chamadas):
    return [c[0] for c in chamadas if c[0] in ("PATCH", "apps.stop", "apps.start")]


PATCH_CERTO = ("PATCH", f"/api/2.0/postgres/{EP}", {"update_mask": "spec.disabled"}, {"spec": {"disabled": False}})

# (nome, situação, o que tem de acontecer)
CASOS = [
    ("cota desligou o Lakebase, app ativo: religa, para e liga",
     dict(desligado=True, app_estado="ACTIVE"),
     lambda r, c: r["lakebase"] == "religado" and acoes(c) == ["PATCH", "apps.stop", "apps.start"]
     and PATCH_CERTO in c and r["depois"] == "ACTIVE"),
    ("Lakebase desligado, app parado: religa e liga",
     dict(desligado=True, app_estado="STOPPED"),
     lambda r, c: r["lakebase"] == "religado" and acoes(c) == ["PATCH", "apps.start"]),
    ("Lakebase ligado, app parado: só liga",
     dict(desligado=False, app_estado="STOPPED"),
     lambda r, c: r["lakebase"] == "já ligado" and acoes(c) == ["apps.start"]),
    ("Lakebase ligado, app ativo: nada muda",
     dict(desligado=False, app_estado="ACTIVE"),
     lambda r, c: r["lakebase"] == "já ligado" and acoes(c) == [] and r["antes"] == r["depois"] == "ACTIVE"),
    ("app subindo com o Lakebase desligado: religa e reinicia",
     dict(desligado=True, app_estado="STARTING"),
     lambda r, c: r["lakebase"] == "religado" and acoes(c) == ["PATCH", "apps.stop", "apps.start"]),
    ("lakebase_endpoint vazio: não chama o Lakebase",
     dict(endpoint="", desligado=True, app_estado="STOPPED"),
     lambda r, c: r["lakebase"].startswith("não conferido") and not any(x[0] in ("GET", "PATCH") for x in c)
     and acoes(c) == ["apps.start"]),
    ("endpoint inexistente: falha citando a variável do bundle",
     dict(ep_existe=False),
     lambda r, c: r.startswith("RuntimeError") and "lakebase_studio" in r and acoes(c) == []),
    ("endpoint não religa em 10 min: falha citando o runbook, sem parar o app",
     dict(desligado=True, app_estado="ACTIVE", religa_em=10 ** 6),
     lambda r, c: r.startswith("RuntimeError") and "runbook 5.7" in r and acoes(c) == ["PATCH"]
     and sum(x[0] == "GET" for x in c) == 61),
    ("trilha A: não toca em nada",
     dict(trilha="A", desligado=True, app_estado="STOPPED"),
     lambda r, c: r == {"app": None, "trilha": "A"} and c == []),
    ("trilha inválida: falha",
     dict(trilha="C"),
     lambda r, c: r.startswith("ValueError") and c == []),
    ("trilha B sem o app: falha com a instrução",
     dict(app_existe=False),
     lambda r, c: r.startswith("RuntimeError") and "trilha_dqx=A" in r and acoes(c) == []),
]

# (defeito plantado, trecho do notebook, troca): cada um tem de reprovar algum caso
MUTACOES = [
    ("sem religar o endpoint",
     'w.api_client.do("PATCH", caminho, query={"update_mask": "spec.disabled"}, body={"spec": {"disabled": False}})',
     "pass"),
    ("máscara de atualização errada", '"update_mask": "spec.disabled"', '"update_mask": "spec"'),
    ("sem reiniciar o app que subiu sem banco", "w.apps.stop(APP).result()", "pass"),
    ("sem esperar o endpoint religar", 'if not (ep.get("status") or {}).get("disabled"):', "if True:"),
    ("endpoint ignorado", "if ENDPOINT:", "if False:"),
]


def avaliar(fonte):
    """Roda os casos; devolve a lista de (nome, passou, detalhe)."""
    resultado = []
    for nome, situacao, esperado in CASOS:
        r, c = rodar(fonte, **situacao)
        try:
            passou = bool(esperado(r, c))
        except (TypeError, KeyError, AttributeError):  # saída de outro formato: o caso reprova
            passou = False
        resultado.append((nome, passou, f"saída={r!r} chamadas={c!r}"))
    return resultado


def fonte_no_gerador():
    """O texto de NB_STUDIO em gerar_carga.py, lido pela árvore sintática, sem executar o gerador."""
    for no in ast.parse(GERADOR.read_text(encoding="utf-8")).body:
        if (isinstance(no, ast.Assign) and isinstance(no.value, ast.Constant)
                and any(isinstance(alvo, ast.Name) and alvo.id == "NB_STUDIO" for alvo in no.targets)):
            return no.value.value
    return None


def testar():
    fonte = NOTEBOOK.read_text(encoding="utf-8")
    falhas = 0
    original = fonte_no_gerador()
    if original is None or "@@" in original:
        problema = "NB_STUDIO não está em gerar_carga.py" if original is None else "NB_STUDIO ganhou marcador @@"
        print(f"FALHA gerado em dia: {problema}; ajuste fonte_no_gerador()")
        falhas += 1
    elif original != fonte:
        print("FALHA gerado em dia: o notebook 40 difere do NB_STUDIO de gerar_carga.py; rode python3 carga_diaria/gerar_carga.py")
        falhas += 1
    else:
        print("ok    gerado em dia: o notebook 40 é igual ao NB_STUDIO de gerar_carga.py")
    for nome, passou, detalhe in avaliar(fonte):
        falhas += not passou
        print(f"{'ok   ' if passou else 'FALHA'} {nome}" + ("" if passou else f"\n      {detalhe}"))
    print(f"{len(CASOS) - falhas}/{len(CASOS)} casos")
    for nome, trecho, troca in MUTACOES:
        if fonte.count(trecho) != 1:
            print(f"FALHA mutação '{nome}': o trecho não aparece uma única vez no notebook; atualize MUTACOES")
            falhas += 1
            continue
        pegos = [n for n, passou, _ in avaliar(fonte.replace(trecho, troca)) if not passou]
        falhas += not pegos
        print(f"{'ok   ' if pegos else 'FALHA'} mutação '{nome}': " + (f"pega por {len(pegos)} caso(s)" if pegos else
                                                                       "nenhum caso pegou o defeito"))
    print("tarefa 40 ok" if not falhas else f"{falhas} falha(s)")
    return 1 if falhas else 0


if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else "testar"
    sys.exit({"testar": testar}[modo]())

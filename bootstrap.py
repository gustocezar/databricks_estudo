#!/usr/bin/env python3
"""Prepara a máquina para usar este repositório: mostra o que falta, instala com o seu sim e confere no fim.
Só usa o Python que já está na máquina. Funciona em macOS, Windows e Linux (no Linux, as ferramentas ficam por sua conta).

    python3 bootstrap.py                         # só mostra o que tem e o que falta; não muda nada
    python3 bootstrap.py instalar                # cria o .venv com as bibliotecas e pergunta antes de cada ferramenta
    python3 bootstrap.py instalar --bibliotecas  # só o .venv, sem instalar ferramenta (quando a empresa bloqueia)
    python3 bootstrap.py conferir                # roda as checagens sem rede e diz se está pronto
    python3 bootstrap.py testar                  # o próprio script, sem rede (CI)

No Windows, use `py` no lugar de `python3`.

O que ele NÃO faz: login, senha, token, deploy, consulta ou qualquer mudança no Databricks. Os logins são seus, e o comando de cada
um aparece no fim. As ferramentas vêm do gerenciador oficial do sistema (Homebrew ou winget), pelo nome completo do pacote.
"""
from __future__ import annotations

import os
import pathlib
import platform
import re
import shutil
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parent
VENV = RAIZ / ".venv"
REQUISITOS = RAIZ / "requirements.txt"
PYTHON_MIN = (3, 11)
LEITOR_PBIX = ("pbixray", "0.15.6")          # opcional: só o .pbix precisa dela; .pbit, .pbip e link, não

# comando, nome, para que serve, precisa?, pacote do Homebrew, pacote do winget
FERRAMENTAS = [
    ("git", "Git", "baixar e enviar o repositório", True, ["git"], "Git.Git"),
    ("databricks", "Databricks CLI", "falar com o workspace e fazer deploy", True, ["databricks/tap/databricks"], "Databricks.DatabricksCLI"),
    ("code", "VS Code", "usar o Copilot no editor", False, ["--cask", "visual-studio-code"], "Microsoft.VisualStudioCode"),
    ("copilot", "Copilot CLI", "usar o Copilot no terminal", False, ["--cask", "copilot-cli"], "GitHub.Copilot"),
    ("gh", "GitHub CLI", "ver o CI e publicar versão", False, ["gh"], "GitHub.cli"),
    ("node", "Node.js", "só para o painel em React", False, ["node"], "OpenJS.NodeJS.LTS"),
]
CONFERENCIAS = [
    ("documentação e skills", ["docs/validar_docs.py"]),
    ("skills abrem nos três agentes", ["governanca/portas.py", "checar"]),
    ("próximo passo das bases", ["governanca/fabrica.py", "testar"]),
    ("módulos e dependências", ["governanca/modulos.py", "testar"]),
    ("migração do Power BI", ["powerbi_migracao/migrar.py", "testar", "--exigir-contas"]),
    ("painel HTML", ["paineis_html/painel_html.py", "testar"]),
]
LOGINS = [
    ("Databricks", "databricks auth login --host https://<seu-workspace> --profile <perfil>"),
    ("GitHub", "gh auth login"),
    ("Copilot no terminal", "copilot login"),
    ("Copilot no VS Code", "abra o VS Code e entre na conta do GitHub pelo ícone de contas"),
]


def sistema() -> str:
    return {"Darwin": "mac", "Windows": "windows"}.get(platform.system(), "linux")


def python_do_venv(venv=VENV, so=None) -> pathlib.Path:
    return venv / ("Scripts/python.exe" if (so or sistema()) == "windows" else "bin/python")


def requisitos(texto=None) -> dict[str, str]:
    """{biblioteca: versão}; recusa linha sem versão exata, para a máquina ficar igual ao CI."""
    out = {}
    for l in (texto if texto is not None else REQUISITOS.read_text(encoding="utf-8")).splitlines():
        l = l.split("#")[0].strip()
        if not l:
            continue
        m = re.fullmatch(r"([A-Za-z0-9_.-]+)==([A-Za-z0-9.]+)", l)
        if not m:
            raise ValueError(f"requirements.txt: '{l}' sem versão exata")
        out[m.group(1)] = m.group(2)
    return out


def comando_de_instalar(ferramenta, so: str, achar=shutil.which) -> list[str] | None:
    """O comando do gerenciador oficial, ou None quando ele não existe aqui."""
    _, _, _, _, brew, winget = ferramenta
    if so == "mac" and achar("brew"):
        return ["brew", "install", *brew]
    if so == "windows" and achar("winget"):
        return ["winget", "install", "--exact", "--id", winget, "--source", "winget"]
    return None


def bibliotecas_do_venv(rodar=subprocess.run) -> dict[str, str]:
    py = python_do_venv()
    if not py.exists():
        return {}
    codigo = "import importlib.metadata as m\nfor d in m.distributions(): print(d.metadata['Name'].lower()+'=='+d.version)"
    r = rodar([str(py), "-c", codigo], capture_output=True, text=True)
    return dict(l.split("==", 1) for l in r.stdout.splitlines() if "==" in l)


def situacao(so=None, achar=shutil.which, instaladas=None, versao=None) -> list[dict]:
    so = so or sistema()
    versao = versao or sys.version_info[:2]
    instaladas = bibliotecas_do_venv() if instaladas is None else instaladas
    out = [{"item": "Python", "ok": versao >= PYTHON_MIN, "precisa": True, "para": "rodar tudo", "falta": f"instale o Python {PYTHON_MIN[0]}.{PYTHON_MIN[1]} ou mais novo"}]
    faltam = [f"{n} {v}" for n, v in requisitos().items() if instaladas.get(n.lower()) != v]
    out.append({"item": "Bibliotecas (.venv)", "ok": not faltam, "precisa": True, "para": "rodar os scripts", "falta": "bootstrap.py instalar (" + ", ".join(faltam) + ")"})
    out.append({"item": "Leitor de .pbix", "ok": instaladas.get(LEITOR_PBIX[0]) == LEITOR_PBIX[1], "precisa": False, "para": "ler o modelo de um .pbix",
                "falta": "bootstrap.py instalar; sem ele, salve o relatório como .pbit"})
    for f in FERRAMENTAS:
        cmd = comando_de_instalar(f, so, achar)
        out.append({"item": f[1], "ok": bool(achar(f[0])), "precisa": f[3], "para": f[2],
                    "falta": " ".join(cmd) if cmd else "instale pelo site oficial ou peça ao time de TI", "ferramenta": f, "comando": cmd})
    return out


def mostrar(itens) -> bool:
    """Imprime o quadro; devolve True se o obrigatório está todo lá."""
    for i in itens:
        marca = "ok      " if i["ok"] else "FALTA   " if i["precisa"] else "opcional"
        print(f"{marca} {i['item']}: {i['para']}" + ("" if i["ok"] else f"\n           → {i['falta']}"))
    return all(i["ok"] for i in itens if i["precisa"])


def sim(pergunta: str, ler=input) -> bool:
    """Só 's' ou 'sim' valem; enter, erro de leitura e qualquer outra coisa são não."""
    try:
        return ler(f"{pergunta} [s/N] ").strip().lower() in ("s", "sim")
    except EOFError:
        return False


def pip(*pacotes) -> list[str]:
    """Só pacote pronto: nada é compilado nem baixado por fora do índice do pip."""
    return [str(python_do_venv()), "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--only-binary", ":all:", *pacotes]


def criar_venv(rodar=subprocess.run) -> bool:
    print("Criando o .venv e instalando as bibliotecas (a primeira vez leva alguns minutos)...")
    if not python_do_venv().exists() and rodar([sys.executable, "-m", "venv", str(VENV)]).returncode:
        print("Não consegui criar o .venv.")
        return False
    r = rodar(pip("-r", str(REQUISITOS)))
    if not r.returncode and rodar(pip("==".join(LEITOR_PBIX))).returncode:
        print("O leitor de .pbix não foi instalado. O resto funciona; para migrar um relatório, salve como .pbit.")
    if r.returncode:
        print("As bibliotecas não foram instaladas. Se a empresa bloqueia o PyPI, peça ao time de TI o endereço interno e use PIP_INDEX_URL.")
    return not r.returncode


def instalar(so_bibliotecas=False, itens=None, perguntar=sim, rodar=subprocess.run) -> int:
    itens = situacao() if itens is None else itens
    if not itens[0]["ok"]:
        print(f"Python antigo: {itens[0]['falta']}.")
        return 1
    falhou = [] if itens[1]["ok"] and itens[2]["ok"] or criar_venv(rodar) else ["bibliotecas"]
    for i in [] if so_bibliotecas else itens[3:]:
        if i["ok"]:
            continue
        if not i["comando"]:
            print(f"{i['item']}: {i['falta']}.")
            falhou += [i["item"]] if i["precisa"] else []
        elif perguntar(f"Instalar {i['item']} ({i['para']}) com `{' '.join(i['comando'])}`?"):
            if rodar(i["comando"]).returncode:
                falhou.append(i["item"])
        elif i["precisa"]:
            falhou.append(i["item"])
    print("\nFaltou: " + ", ".join(falhou) if falhou else "\nInstalado. Abra um terminal novo e rode `bootstrap.py conferir`.")
    print("\nLogins, que só você faz:")
    for nome, cmd in LOGINS:
        print(f"  {nome}: {cmd}")
    return 1 if falhou else 0


def conferir(rodar=subprocess.run, itens=None) -> int:
    ok = mostrar(situacao() if itens is None else itens)
    if not ok:
        print("\nFalta o que está marcado acima. Rode `bootstrap.py instalar`.")
        return 1
    print()
    ruins = []
    for nome, args in CONFERENCIAS:
        r = rodar([str(python_do_venv()), *args], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8",
                  env={**os.environ, "PYTHONUTF8": "1"})
        print(f"{'ok    ' if not r.returncode else 'FALHA '} {nome}")
        if r.returncode:
            ruins.append(nome)
            print("\n".join("         " + l for l in (r.stdout + r.stderr).strip().splitlines()[-4:]))
    print("\nNEXT=" + ("conserte as falhas acima" if ruins else "fazer os logins e abrir o repositório no agente; os scripts rodam com o Python do .venv"))
    return 1 if ruins else 0


def testar() -> int:
    import types
    casos = []
    ok = lambda n, c: casos.append(bool(c)) or print(("ok    " if c else "FALHA ") + n)          # noqa: E731
    nada, tudo = (lambda _: None), (lambda c: "/x/" + c)
    req = requisitos()
    completas = {**{k.lower(): v for k, v in req.items()}, LEITOR_PBIX[0]: LEITOR_PBIX[1]}

    def recusa(t):
        try:
            requisitos(t)
        except ValueError:
            return True
        return False

    ci = (RAIZ / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    ok("as versões são as mesmas do CI", all(set(re.findall(rf"{re.escape(n)}==([0-9.]+)", ci)) == {v} for n, v in req.items()))
    ok("biblioteca sem versão exata é recusada", recusa("pyyaml") and recusa("pyyaml>=6") and not recusa("# nota\npyyaml==6.0.5  # x"))
    s = situacao("mac", tudo, completas, (3, 12))
    ok("máquina completa: nada falta", all(i["ok"] for i in s))
    ok("biblioteca na versão errada conta como falta", not situacao("mac", tudo, {**completas, "pyyaml": "1.0"}, (3, 12))[1]["ok"])
    ok("Python antigo conta como falta", not situacao("mac", tudo, completas, (3, 9))[0]["ok"])
    vazio = situacao("linux", nada, {}, (3, 12))
    ok("sem gerenciador, diz o que fazer em vez de inventar comando", all(i["comando"] is None and "site oficial" in i["falta"] for i in vazio[3:]))
    f = {x[0]: x for x in FERRAMENTAS}
    ok("no Windows usa o winget, com o id exato", comando_de_instalar(f["databricks"], "windows", tudo) == ["winget", "install", "--exact", "--id", "Databricks.DatabricksCLI", "--source", "winget"])
    ok("no Mac usa o Homebrew, com o tap oficial", comando_de_instalar(f["databricks"], "mac", tudo) == ["brew", "install", "databricks/tap/databricks"])
    ok("o Python do .venv muda com o sistema", python_do_venv(pathlib.Path("v"), "windows").name == "python.exe" and python_do_venv(pathlib.Path("v"), "mac").name == "python")
    ok("só 's' e 'sim' valem como sim", sim("?", lambda _: "Sim") and sim("?", lambda _: "s") and not any(sim("?", lambda _, r=r: r) for r in ("", "n", "y", "ok")))

    def sem_terminal(_):
        raise EOFError
    ok("sem terminal para responder, é não", not sim("?", sem_terminal))

    feitos = []
    def rodar(codigo):                                                                         # noqa: E306
        return lambda cmd, **k: feitos.append(cmd) or types.SimpleNamespace(returncode=codigo, stdout="", stderr="")
    so_falta = lambda pronto: situacao("mac", lambda c: "/x/brew" if c == "brew" else None, completas if pronto else {}, (3, 12))          # noqa: E731
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()) as saida:
        r_nao = instalar(False, so_falta(True), lambda _: False, rodar(0))
        nao = list(feitos)
        feitos.clear()
        r_sim = instalar(False, so_falta(True), lambda _: True, rodar(0))
        com_sim = list(feitos)
        feitos.clear()
        r_erro = instalar(False, so_falta(True), lambda _: True, rodar(1))
        feitos.clear()
        instalar(True, so_falta(False), lambda _: True, rodar(0))
        so_bib = list(feitos)
        feitos.clear()
        r_falta = conferir(rodar(0), so_falta(False))
        sem_rodar = list(feitos)
        sem_pbix = []
        r_pbix = instalar(True, so_falta(False), lambda _: True,
                          lambda cmd, **k: sem_pbix.append(cmd) or types.SimpleNamespace(returncode=int(cmd[-1].startswith("pbixray")), stdout="", stderr=""))
        r_ruim, r_bom = conferir(rodar(1), s), conferir(rodar(0), s)
    ok("sem o sim, nada é instalado, e a falta do obrigatório sai com 1", nao == [] and r_nao == 1)
    ok("com o sim, instala cada ferramenta que falta", r_sim == 0 and len(com_sim) == len(FERRAMENTAS) and all(c[:2] == ["brew", "install"] for c in com_sim))
    ok("instalador que falha sai com 1", r_erro == 1)
    ok("--bibliotecas não toca em ferramenta", so_bib and not any(c[0] in ("brew", "winget") for c in so_bib))
    ok("leitor de .pbix bloqueado só avisa, e o resto fica pronto", r_pbix == 0 and "salve como .pbit" in saida.getvalue() and sem_pbix[-1][-1] == "pbixray==0.15.6")
    ok("as bibliotecas só entram como pacote pronto", all("--only-binary" in c for c in so_bib + sem_pbix if "pip" in c))
    ok("conferir não passa com o obrigatório faltando, nem roda as checagens", r_falta == 1 and sem_rodar == [])
    ok("conferir sai com 1 quando uma checagem falha, e com 0 quando todas passam", r_ruim == 1 and r_bom == 0)
    ok("nenhum login é feito pelo script", "Logins, que só você faz" in saida.getvalue() and not any("login" in " ".join(map(str, c)) for c in nao + com_sim + so_bib))
    atributos = RAIZ / ".gitattributes"
    ok("o clone no Windows mantém o fim de linha, e as cópias das skills batem", atributos.exists() and "* text=auto eol=lf" in atributos.read_text(encoding="utf-8").splitlines())
    ok("as checagens apontam para scripts que existem", all((RAIZ / a[0]).exists() for _, a in CONFERENCIAS))
    print(f"{sum(casos)}/{len(casos)}")
    return 0 if all(casos) else 1


def main(args) -> int:
    if sys.version_info < PYTHON_MIN:
        print(f"Este Python é o {platform.python_version()}. Instale o {PYTHON_MIN[0]}.{PYTHON_MIN[1]} ou mais novo.")
        return 1
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if not args:
        pronto = mostrar(situacao())
        print("\nNEXT=" + ("bootstrap.py conferir" if pronto else "bootstrap.py instalar"))
        return 0 if pronto else 1
    if args[0] == "instalar" and set(args[1:]) <= {"--bibliotecas"}:
        return instalar("--bibliotecas" in args)
    if args == ["conferir"]:
        return conferir()
    if args == ["testar"]:
        return testar()
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

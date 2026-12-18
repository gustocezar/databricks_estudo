"""Segurança do CI: regras dos workflows do GitHub (`.github/workflows/*.yml`) e tokens em qualquer arquivo do Git.
Sem rede, sem cota, só leitura.

    python3 governanca/workflows.py checar     # os workflows e os arquivos do repositório
    python3 governanca/workflows.py testar     # casos fictícios; os mutantes ficam em governanca/mutantes.py

| Regra | O que exige | Por quê |
|---|---|---|
| W1 | action de fora fixada no commit (40 caracteres), com a versão em comentário | tag e branch mudam de dono e de conteúdo sem aviso |
| W2 | `permissions` no topo, só leitura | o token do job não escreve no repositório |
| W3 | segredo só no passo que o usa, nunca no `env` do workflow ou do job | action e script de terceiro não veem o token |
| W4 | o que vem de fora (`inputs`, `github.event`, `head_ref`) não entra direto num `run` | texto vira comando no shell |
| W5 | a opção do deploy lista todos os bundles do repositório, e só eles | bundle novo fica fora do CI sem ninguém ver |
| W6 | `setup-cli` com a versão do CLI escrita | o CLI novo não muda o deploy sozinho |
| W7 | `checkout` sem deixar a credencial no disco (`persist-credentials: false`) | passo seguinte não lê o token do Git |
| W8 | nenhum `pull_request_target` nem `workflow_run` | código de fork rodaria com os segredos |
| S1 | nenhum token conhecido em arquivo do Git | completa a varredura L70; o bloqueio de push do GitHub é a outra camada |
"""
import pathlib
import re
import subprocess
import sys

import yaml

RAIZ = pathlib.Path(__file__).resolve().parent.parent
PASTA = RAIZ / ".github" / "workflows"
NENHUM = "nenhum"           # opção do deploy que não escolhe bundle
USES = re.compile(r"^\s*(?:-\s*)?uses:\s*(\S+)\s*(#.*)?$", re.M)
SEGREDO = re.compile(r"\$\{\{[^}]*\bsecrets\.", re.I)
DE_FORA = re.compile(r"\$\{\{[^}]*\b(inputs\.|github\.event\.|github\.head_ref)", re.I)
TOKENS = re.compile(
    r"dapi[0-9a-f]{20,}|dose[0-9a-f]{20,}|gh[opusr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"
    r"|sk-(?:ant|proj)-[A-Za-z0-9_-]{20,}|xox[abprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35}|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|eyJ[A-Za-z0-9_-]{20,}\.eyJ[A-Za-z0-9_-]{20,}")


def _textos(x) -> list[str]:
    """Todos os textos dentro de um trecho do YAML."""
    if isinstance(x, dict):
        return [t for v in x.values() for t in _textos(v)]
    if isinstance(x, list):
        return [t for v in x for t in _textos(v)]
    return [str(x)]


def avaliar(texto: str, bundles: list[str]) -> list[str]:
    """Achados de um workflow: [] quando está tudo certo."""
    d, o = yaml.safe_load(texto), []
    gatilhos = d.get("on", d.get(True)) or {}          # o YAML 1.1 lê a chave `on` como verdadeiro
    for alvo, nota in USES.findall(texto):
        if alvo.startswith("./"):
            continue
        if not re.fullmatch(r"[^@]+@[0-9a-f]{40}", alvo):
            o.append(f"W1 {alvo}: fixe no commit da versão")
        elif not re.match(r"#\s*v\d", nota or ""):
            o.append(f"W1 {alvo.split('@')[0]}: escreva a versão no comentário")
    perm = d.get("permissions")
    if not isinstance(perm, dict) or any(v not in ("read", "none") for v in perm.values()):
        o.append("W2 permissions do topo: declare, só com leitura")
    if any(SEGREDO.search(t) for t in _textos(d.get("env"))):
        o.append("W3 segredo no env do workflow: leve ao passo que o usa")
    nomes = gatilhos if isinstance(gatilhos, (dict, list)) else [gatilhos]
    o += [f"W8 gatilho {g}: roda código de fora com os segredos" for g in ("pull_request_target", "workflow_run") if g in nomes]
    for nome, job in (d.get("jobs") or {}).items():
        if any(v == "write" for v in (job["permissions"].values() if isinstance(job.get("permissions"), dict) else [])) or job.get("permissions") == "write-all":
            o.append(f"W2 {nome}: permissão de escrita")
        if any(SEGREDO.search(t) for t in _textos(job.get("env"))):
            o.append(f"W3 {nome}: segredo no env do job; leve ao passo que o usa")
        for p in job.get("steps") or []:
            usa, com = str(p.get("uses") or ""), p.get("with") or {}
            rotulo = f"{nome} · {p.get('name') or usa or 'passo sem nome'}"
            if DE_FORA.search(str(p.get("run") or "")):
                o.append(f"W4 {rotulo}: passe o valor por env, não dentro do comando")
            if usa.startswith("databricks/setup-cli@") and not com.get("version"):
                o.append(f"W6 {rotulo}: escreva a versão do CLI")
            if usa.startswith("actions/checkout@") and com.get("persist-credentials") is not False:
                o.append(f"W7 {rotulo}: use persist-credentials: false")
    campo = ((gatilhos.get("workflow_dispatch") or {}).get("inputs") or {}).get("bundle") if isinstance(gatilhos, dict) else None
    if campo is not None:
        ops = set(campo.get("options") or []) - {NENHUM}
        falta, sobra = sorted(set(bundles) - ops), sorted(ops - set(bundles))
        if campo.get("type") != "choice" or falta or sobra:
            o.append(f"W5 opção bundle: use type choice com todos os bundles (faltam: {', '.join(falta) or 'nenhum'}; sobram: {', '.join(sobra) or 'nenhum'})")
    return o


def tokens(arquivos: dict[str, str]) -> list[str]:
    """Onde há token, sem mostrar o valor."""
    return [f"S1 {n}:{i}: parece um token ({m.group(0)[:4]}…)" for n, t in arquivos.items() for i, ln in enumerate(t.splitlines(), 1) if (m := TOKENS.search(ln))]


def _git(*a) -> list[str]:
    return [x for x in subprocess.run(["git", "ls-files", "-z", *a], cwd=RAIZ, capture_output=True, text=True, check=True).stdout.split("\0") if x]


def ler_bundles() -> list[str]:
    return sorted({str(pathlib.PurePosixPath(x).parent) for x in _git("-co", "--exclude-standard") if x.endswith("/databricks.yml")})


def checar() -> int:
    wfs = sorted([*PASTA.glob("*.yml"), *PASTA.glob("*.yaml")])
    bundles = ler_bundles()
    achados = [f"{p.name} · {x}" for p in wfs for x in avaliar(p.read_text(encoding="utf-8"), bundles)]
    arqs = {}
    for n in _git("-co", "--exclude-standard"):
        p = RAIZ / n
        if p.is_file() and not p.is_symlink():
            arqs[n] = p.read_bytes().decode("utf-8", errors="ignore")
    achados += tokens(arqs)
    for a in achados:
        print(f"::error::{a}")
    if not wfs or not bundles or not arqs:             # nada lido não é aprovado (L41)
        print("::error::não achei workflows, bundles ou arquivos para conferir")
        return 1
    print(f"{len(wfs)} workflow(s), {len(bundles)} bundles e {len(arqs)} arquivos conferidos: {len(achados)} achado(s)")
    return 1 if achados else 0


BOM = """name: x
on:
  push:
  workflow_dispatch:
    inputs:
      bundle: {type: choice, options: [nenhum, a, b/c]}
permissions: {contents: read}
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@0123456789012345678901234567890123456789 # v7.0.1
        with: {persist-credentials: false}
      - uses: databricks/setup-cli@0123456789012345678901234567890123456789 # v1.31.0
        with: {version: 1.31.0}
      - run: echo ok
        env: {T: "${{ secrets.T }}", B: "${{ inputs.bundle }}"}
"""


def testar() -> int:
    casos = []

    def ok(n, c):
        casos.append((n, bool(c)))
    bs = ["a", "b/c"]

    def regras(velho="", novo="", b=bs):
        assert velho in BOM
        return sorted({x[:2] for x in avaliar(BOM.replace(velho, novo, 1) if velho else BOM, b)})
    sha = "0123456789012345678901234567890123456789"
    ok("workflow certo não tem achado", regras() == [])
    ok("W1: tag, branch e commit sem a versão escrita", regras(f"setup-cli@{sha} # v1.31.0", "setup-cli@main") == ["W1"] and regras(f"checkout@{sha} # v7.0.1", "checkout@v7") == ["W1"] and regras(" # v7.0.1") == ["W1"]
       and regras(f"checkout@{sha}", "checkout@v7") == ["W1"])
    ok("W1: action do próprio repositório não precisa de commit", regras("      - run: echo ok\n", "      - uses: ./acao\n      - run: echo ok\n") == [])
    ok("W2: sem permissions, com escrita no topo ou no job", regras("permissions: {contents: read}\n") == ["W2"] and regras("contents: read", "contents: write") == ["W2"]
       and regras("    runs-on", "    permissions: {contents: write}\n    runs-on") == ["W2"] and regras("    runs-on", "    permissions: write-all\n    runs-on") == ["W2"])
    ok("W3: segredo no env do job", regras("    runs-on", '    env: {T: "${{ secrets.T }}"}\n    runs-on') == ["W3"])
    ok("W3: segredo no env do workflow", regras("jobs:", 'env: {T: "${{ secrets.T }}"}\njobs:') == ["W3"])
    ok("W4: valor de fora dentro do comando", regras("run: echo ok", 'run: "echo ${{ inputs.bundle }}"') == ["W4"] and regras("run: echo ok", 'run: "echo ${{ github.event.pull_request.title }}"') == ["W4"])
    ok("W5: bundle fora da lista, bundle que não existe e campo de texto livre", regras(b=[*bs, "novo"]) == ["W5"] and regras(b=["a"]) == ["W5"] and regras("type: choice", "type: string") == ["W5"])
    ok("W6: CLI sem versão", regras("        with: {version: 1.31.0}\n") == ["W6"])
    ok("W7: checkout que deixa a credencial", regras("        with: {persist-credentials: false}\n") == ["W7"] and regras("persist-credentials: false", "persist-credentials: true") == ["W7"])
    ok("W8: gatilho que roda código de fork com segredo", regras("  push:\n", "  pull_request_target:\n") == ["W8"])
    falsos = ["dapi" + "0" * 32, "dose" + "a1" * 16, "gh" + "p_" + "A" * 36, "github" + "_pat_" + "A" * 30, "AK" + "IA" + "A" * 16, "sk-" + "ant-" + "a" * 30, "-----BEGIN RSA " + "PRIVATE KEY-----", "ey" + "J" + "a" * 25 + ".ey" + "J" + "b" * 25]
    r = tokens({f"f{i}": "x\n" + t for i, t in enumerate(falsos)})
    ok("S1: acha cada tipo de token, na linha certa, sem mostrar o valor", len(r) == len(falsos) and all(":2:" in x for x in r) and not any(t in x for t in falsos for x in r))
    ok("S1: texto comum não é acusado", tokens({"a": "dapi, a dose de hoje, sk-ant e ghp_ no meio do texto\n"}) == [])
    for n, c in casos:
        print(f"{'ok   ' if c else 'FALHA'} {n}")
    ruins = sum(not c for _, c in casos)
    print(f"{len(casos) - ruins} de {len(casos)} testes passaram")
    return 1 if ruins else 0


if __name__ == "__main__":
    acoes = {"checar": checar, "testar": testar}
    if len(sys.argv) != 2 or sys.argv[1] not in acoes:
        print(__doc__)
        sys.exit(2)
    sys.exit(acoes[sys.argv[1]]())

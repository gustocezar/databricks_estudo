"""Deriva do deploy (N79): o que está no workspace é o que está no Git?

Cada bundle guarda, no deploy, o commit de onde saiu (`state/metadata.json`, campo `config.bundle.git.commit`).
Se a pasta do bundle mudou no Git depois desse commit, o deploy pode estar atrasado. Mas um deploy feito antes do
commit (o caso comum: deploy, conferência e só então o commit) já leva o código novo; por isso, para cada arquivo
que mudou, o script baixa a cópia do workspace e compara os bytes. Só há deriva quando a cópia difere do Git.

  python3 governanca/deriva_deploy.py verificar [--gravar]   # só leitura, pela API (sem warehouse, sem cota)
  python3 governanca/deriva_deploy.py testar                 # sem rede, no CI

O relatório (`governanca/deriva/DERIVA.md` e `deriva.json`) traz só pastas, commits e nomes de arquivo, sem usuário.
"""
import json
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PERFIL = "dbx-workshop"
TARGET = "dev"
SAIDA = RAIZ / "governanca" / "deriva"


def git(*args):
    return subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True)


def bundles():
    """(pasta, nome) de cada bundle do repositório."""
    out = []
    for f in git("ls-files", "*databricks.yml").stdout.split():
        pasta = str(Path(f).parent)
        linhas = (RAIZ / f).read_text(encoding="utf-8").splitlines()
        i = linhas.index("bundle:")
        nome = linhas[i + 1].split(":", 1)[1].strip()
        out.append((pasta, nome))
    return out


def cli(*args):
    return subprocess.run(["databricks", *args, "--profile", PERFIL], capture_output=True)


def usuario():
    r = cli("current-user", "me", "-o", "json")
    return json.loads(r.stdout)["userName"]


def metadados(raiz_bundle):
    r = cli("workspace", "export", f"{raiz_bundle}/state/metadata.json")
    return json.loads(r.stdout) if r.returncode == 0 else None


def copia_workspace(base, rel):
    """Bytes do arquivo no workspace; notebooks (.py, .sql) ficam sem extensão e saem em SOURCE."""
    r = cli("workspace", "export", f"{base}/{rel}")
    if r.returncode == 0:
        return r.stdout
    sem = rel.rsplit(".", 1)[0]
    r = cli("workspace", "export", f"{base}/{sem}", "--format", "SOURCE")
    return r.stdout if r.returncode == 0 else None


def mesmo_conteudo(git_bytes, ws_bytes):
    if ws_bytes is None:
        return False
    return git_bytes.replace(b"\r\n", b"\n").rstrip() == ws_bytes.replace(b"\r\n", b"\n").rstrip()


def roda_no_workspace(rel):
    """O que os jobs, pipelines e painéis do bundle executam: `src/`, `resources/` e o `databricks.yml`. README,
    gerador e conferência também sobem no deploy, mas nada os executa: diferença neles não muda o que roda."""
    partes = Path(rel).parts
    return rel == "databricks.yml" or bool(partes) and partes[0] in ("src", "resources")


def classificar(commit_conhecido, alterados, diferentes):
    """Situação de um bundle. alterados: arquivos da pasta mudados no Git desde o commit do deploy;
    diferentes: os que, além disso, diferem da cópia do workspace (caminho relativo ao bundle)."""
    if not commit_conhecido:
        return "commit do deploy fora do histórico"
    if not alterados:
        return "em dia"
    if any(roda_no_workspace(d) for d in diferentes):
        return "deriva"
    if diferentes:
        return "em dia no que roda (docs ou gerador mudaram)"
    return "em dia (deploy feito antes do commit)"


def verificar(gravar):
    u = usuario()
    linhas, achados = [], []
    for pasta, nome in bundles():
        raiz_b = f"/Workspace/Users/{u}/.bundle/{nome}/{TARGET}"
        meta = metadados(raiz_b)
        if meta is None:
            achados.append({"pasta": pasta, "bundle": nome, "situacao": "sem deploy", "commit": None, "arquivos": []})
            continue
        g = meta["config"]["bundle"].get("git", {})
        commit = g.get("commit")
        base = meta["config"]["workspace"]["file_path"]
        conhecido = bool(commit) and git("cat-file", "-e", f"{commit}^{{commit}}").returncode == 0
        alterados, diferentes = [], []
        if conhecido:
            alterados = [a for a in git("diff", "--name-only", commit, "HEAD", "--", pasta).stdout.split() if a]
            for a in alterados:
                caminho = RAIZ / a
                if not caminho.exists():
                    continue          # removido no Git: o próximo deploy apaga a cópia; não muda o que roda hoje
                rel = str(Path(a).relative_to(pasta)) if a.startswith(pasta + "/") else a
                if not mesmo_conteudo(caminho.read_bytes(), copia_workspace(base, rel)):
                    diferentes.append(rel)
        achados.append({"pasta": pasta, "bundle": nome, "commit": (commit or "")[:7],
                        "situacao": classificar(conhecido, alterados, diferentes), "arquivos": diferentes})
    for a in achados:
        extra = f" ({', '.join(a['arquivos'][:5])})" if a["arquivos"] else ""
        print(f"{a['situacao']:<40} {a['pasta']:<28} deploy {a['commit'] or '-'}{extra}")
    deriva = [a for a in achados if a["situacao"] in ("deriva", "commit do deploy fora do histórico")]
    if gravar:
        SAIDA.mkdir(exist_ok=True)
        (SAIDA / "deriva.json").write_text(json.dumps(achados, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        md = ["# Deriva do deploy (N79)", "", "Gerado por `python3 governanca/deriva_deploy.py verificar --gravar` "
              "(só leitura, pela API). Compara o commit do último deploy de cada bundle com o Git e, para cada "
              "arquivo mudado, a cópia do workspace com o Git.", "",
              "| Bundle (pasta) | Commit do deploy | Situação | Arquivos com deriva |", "|---|---|---|---|"]
        md += [f"| `{a['pasta']}` | `{a['commit'] or '-'}` | {a['situacao']} | "
               f"{', '.join('`' + x + '`' for x in a['arquivos']) or '-'} |" for a in achados]
        (SAIDA / "DERIVA.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"== {len(achados)} bundles, {len(deriva)} com deriva")
    sys.exit(1 if deriva else 0)


def testar():
    casos = [
        ("sem mudança depois do deploy: em dia", classificar(True, [], []) == "em dia"),
        ("mudou no Git, cópia igual: deploy antes do commit", classificar(True, ["a/x.py"], []).startswith("em dia (")),
        ("mudou no Git, cópia diferente em src/: deriva", classificar(True, ["a/src/x.sql"], ["src/x.sql"]) == "deriva"),
        ("resources/ e databricks.yml também rodam", roda_no_workspace("resources/j.yml") and roda_no_workspace("databricks.yml")),
        ("README e gerador diferentes não são deriva", classificar(True, ["a/README.md"], ["README.md", "gerar.py"]).startswith("em dia no que roda")),
        ("commit fora do histórico é achado", classificar(False, [], []) == "commit do deploy fora do histórico"),
        ("fim de linha e quebra final não contam", mesmo_conteudo(b"a\r\nb\n", b"a\nb")),
        ("conteúdo diferente conta", not mesmo_conteudo(b"a = 1\n", b"a = 2\n")),
        ("cópia ausente conta como diferente", not mesmo_conteudo(b"a", None)),
        ("os bundles do repositório são lidos com nome", len(bundles()) >= 1 and all(n for _, n in bundles())),
    ]
    for n, ok in casos:
        print(("ok    " if ok else "FALHA ") + n)
    sys.exit(0 if all(ok for _, ok in casos) else 1)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "testar":
        testar()
    elif cmd == "verificar":
        verificar("--gravar" in sys.argv)
    else:
        sys.exit(__doc__)

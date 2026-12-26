"""Deriva do deploy (N79): o que está no workspace é o que está no Git?

Para cada bundle, baixa do workspace a cópia de cada arquivo que roda (`src/`, `resources/`, `databricks.yml` e todo
arquivo citado nos YAML do bundle, N84) e compara os bytes com o Git, sempre, mesmo quando o commit gravado no deploy
(`state/metadata.json`) é o de hoje: um deploy feito de uma árvore suja, ou uma edição à mão no workspace, mantém o
commit e muda o arquivo (N82). O commit serve só para mostrar o que mudou fora do que roda (docs e geradores).
Saída 0: tudo em dia; 1: deriva, commit fora do histórico ou bundle sem deploy (fora de `NAO_IMPLANTADOS`);
2: alguma leitura falhou (token, rede, permissão): "não verificado", nunca "em dia".

  python3 governanca/deriva_deploy.py verificar [--gravar]   # só leitura, pela API (sem warehouse, sem cota)
  python3 governanca/deriva_deploy.py testar                 # sem rede, no CI

O relatório (`governanca/deriva/DERIVA.md` e `deriva.json`) traz só pastas, commits e nomes de arquivo, sem usuário.
"""
import concurrent.futures as cf
import json
import re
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
        pasta = Path(f).parent.as_posix()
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


class LeituraFalhou(Exception):
    """A API não respondeu (token, rede, permissão): o bundle fica "não verificado", nunca "em dia" (N82)."""


def _ausente(r):
    erro = r.stderr.decode("utf-8", "replace")
    return "doesn't exist" in erro or "RESOURCE_DOES_NOT_EXIST" in erro or "does not exist" in erro


def metadados(raiz_bundle):
    """O metadata.json do último deploy; None só quando o arquivo não existe. Outra falha levanta LeituraFalhou."""
    r = cli("workspace", "export", f"{raiz_bundle}/state/metadata.json")
    if r.returncode == 0:
        return json.loads(r.stdout)
    if _ausente(r):
        return None
    raise LeituraFalhou(r.stderr.decode("utf-8", "replace")[:200])


def copia_workspace(base, rel):
    """Bytes do arquivo no workspace; notebooks (.py, .sql) ficam sem extensão e saem em SOURCE. None quando o
    arquivo não existe lá; outra falha levanta LeituraFalhou."""
    r = cli("workspace", "export", f"{base}/{rel}")
    if r.returncode == 0:
        return r.stdout
    sem = rel.rsplit(".", 1)[0]
    r2 = cli("workspace", "export", f"{base}/{sem}", "--format", "SOURCE")
    if r2.returncode == 0:
        return r2.stdout
    if _ausente(r) and _ausente(r2):
        return None
    raise LeituraFalhou(r2.stderr.decode("utf-8", "replace")[:200])


def mesmo_conteudo(git_bytes, ws_bytes):
    if ws_bytes is None:
        return False
    return git_bytes.replace(b"\r\n", b"\n").rstrip() == ws_bytes.replace(b"\r\n", b"\n").rstrip()


CITADO = re.compile(r"[\w./${}-]*?([\w-]+(?:/[\w.-]+)*\.(?:py|sql|ya?ml|json|ipynb))\b")


def citados(textos_yaml):
    """Arquivos que os YAML do bundle citam (notebook_path, file_path, parâmetros como arquivo_checks), sem ./ e ../."""
    out = set()
    for t in textos_yaml:
        t = "\n".join(re.sub(r"(^|\s)#.*$", "", linha) for linha in t.splitlines())   # comentário não executa nada
        for m in CITADO.finditer(t):
            c = m.group(1)
            while c.startswith(("./", "../")):
                c = c.split("/", 1)[1]
            out.add(c)
    return out


def roda_no_workspace(rel, citados_bundle=frozenset()):
    """O que os jobs, pipelines e painéis executam: `src/`, `resources/`, o `databricks.yml` e todo arquivo que os
    YAML do bundle citam (N84: o dqx_codigo roda `aplicar_dqx.py` e `checks_pendencias.yml`, fora de `src/`).
    README, gerador e conferência também sobem no deploy, mas nada os executa."""
    partes = Path(rel).parts
    if rel == "databricks.yml" or (partes and partes[0] in ("src", "resources")):
        return True
    return any(rel == c or rel.endswith("/" + c) or c.endswith("/" + rel) for c in citados_bundle)


def executaveis(pasta):
    """Arquivos do bundle (relativos à pasta) que rodam no workspace, lidos do Git."""
    todos = [Path(a).relative_to(pasta).as_posix() for a in git("ls-files", "-z", pasta).stdout.split("\0") if a]
    yamls = [(RAIZ / pasta / r).read_text(encoding="utf-8") for r in todos
             if r == "databricks.yml" or (r.startswith("resources/") and r.endswith((".yml", ".yaml")))]
    cit = citados(yamls)
    return sorted(r for r in todos if roda_no_workspace(r, cit))


def bytes_head(pasta, rel):
    """Bytes do arquivo no HEAD do Git, não na cópia local (reavaliação de 10/12, v1.6.1): uma edição sem commit que
    deixa a cópia local igual ao workspace não pode esconder a deriva. None se o arquivo não está no HEAD."""
    r = subprocess.run(["git", "show", f"HEAD:{pasta}/{rel}"], cwd=RAIZ, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def classificar(commit_conhecido, alterados, diferentes):
    """Situação de um bundle. alterados: arquivos da pasta mudados no Git desde o commit do deploy (só para mostrar);
    diferentes: arquivos que rodam e diferem da cópia do workspace, comparados sempre, mesmo no commit do deploy (N82)."""
    if not commit_conhecido:
        return "commit do deploy fora do histórico"
    if diferentes:
        return "deriva"
    if alterados:
        return "em dia no que roda (docs ou gerador mudaram)"
    return "em dia"


# Bundles que de propósito não têm deploy neste workspace, com o motivo. Fora desta lista, "sem deploy" falha (N82).
NAO_IMPLANTADOS = {}


def verificar(gravar):
    u = usuario()
    achados = []
    for pasta, nome in bundles():
        raiz_b = f"/Workspace/Users/{u}/.bundle/{nome}/{TARGET}"
        try:
            meta = metadados(raiz_b)
        except LeituraFalhou:
            achados.append({"pasta": pasta, "bundle": nome, "situacao": "não verificado (falha de leitura)",
                            "commit": None, "arquivos": []})
            continue
        if meta is None:
            sit = f"sem deploy, de propósito ({NAO_IMPLANTADOS[pasta]})" if pasta in NAO_IMPLANTADOS else "sem deploy"
            achados.append({"pasta": pasta, "bundle": nome, "situacao": sit, "commit": None, "arquivos": []})
            continue
        g = meta["config"]["bundle"].get("git", {})
        commit = g.get("commit")
        base = meta["config"]["workspace"]["file_path"]
        conhecido = bool(commit) and git("cat-file", "-e", f"{commit}^{{commit}}").returncode == 0
        alterados = [a for a in git("diff", "-z", "--name-only", commit, "HEAD", "--", pasta).stdout.split("\0") if a] \
            if conhecido else []
        rels = executaveis(pasta)

        def comparar(rel):
            return rel, mesmo_conteudo(bytes_head(pasta, rel), copia_workspace(base, rel))
        try:
            with cf.ThreadPoolExecutor(8) as ex:
                diferentes = sorted(r for r, igual in ex.map(comparar, rels) if not igual)
        except LeituraFalhou:
            achados.append({"pasta": pasta, "bundle": nome, "situacao": "não verificado (falha de leitura)",
                            "commit": (commit or "")[:7], "arquivos": []})
            continue
        locais = [a for a in git("diff", "-z", "--name-only", "HEAD", "--", pasta).stdout.split("\0") if a]
        achados.append({"pasta": pasta, "bundle": nome, "commit": (commit or "")[:7], "lidos": len(rels),
                        "situacao": classificar(conhecido, alterados, diferentes), "arquivos": diferentes,
                        "edicao_local": len(locais)})
    for a in achados:
        extra = f" ({', '.join(a['arquivos'][:5])})" if a["arquivos"] else ""
        if a.get("edicao_local"):
            extra += f" [{a['edicao_local']} arquivo(s) com edição sem commit: comparado com o HEAD]"
        print(f"{a['situacao']:<40} {a['pasta']:<28} deploy {a['commit'] or '-'}{extra}")
    deriva = [a for a in achados if a["situacao"] in ("deriva", "commit do deploy fora do histórico", "sem deploy")]
    nao_verificado = [a for a in achados if a["situacao"].startswith("não verificado")]
    if gravar:
        SAIDA.mkdir(exist_ok=True)
        (SAIDA / "deriva.json").write_text(json.dumps(achados, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        md = ["# Deriva do deploy (N79)", "", "Gerado por `python3 governanca/deriva_deploy.py verificar --gravar` "
              "(só leitura, pela API). Compara a cópia do workspace de cada arquivo que roda (`src/`, `resources/`, "
              "`databricks.yml` e os arquivos citados nos YAML do bundle) com o HEAD do Git, não com a cópia local, mesmo quando o commit do "
              "deploy é o de hoje (N82, N84). Falha de leitura sai como \"não verificado\", nunca como em dia.", "",
              "| Bundle (pasta) | Commit do deploy | Situação | Arquivos com deriva |", "|---|---|---|---|"]
        md += [f"| `{a['pasta']}` | `{a['commit'] or '-'}` | {a['situacao']} | "
               f"{', '.join('`' + x + '`' for x in a['arquivos']) or '-'} |" for a in achados]
        (SAIDA / "DERIVA.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"== {len(achados)} bundles, {len(deriva)} com deriva ou sem deploy, {len(nao_verificado)} não verificados, "
          f"{sum(a.get('lidos', 0) for a in achados)} arquivos lidos")
    sys.exit(2 if nao_verificado else 1 if deriva else 0)


def contraprova_rodada():
    """A contraprova da rodada de 08/12 (fluxo e valor), sem rede: repositório Git temporário, cópia remota com bytes
    diferentes no mesmo commit, e as respostas do Databricks simuladas. Devolve {caso: (saída, leituras)}."""
    import contextlib
    import io
    import tempfile
    from unittest.mock import patch
    g = globals()
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        def rgit(*a):
            return subprocess.run(["git", "-C", tmp, *a], capture_output=True, text=True).stdout.strip()
        rgit("init", "-q")
        (repo / "pacote" / "src").mkdir(parents=True)
        (repo / "pacote" / "src" / "carga.py").write_text("print(1)\n")
        (repo / "pacote" / "README.md").write_text("doc\n")
        (repo / "pacote" / "databricks.yml").write_text("bundle:\n  name: teste\n")
        rgit("add", ".")
        rgit("-c", "user.name=t", "-c", "user.email=t", "commit", "-qm", "c")
        meta = {"config": {"bundle": {"git": {"commit": rgit("rev-parse", "HEAD")}}, "workspace": {"file_path": "w"}}}
        def rodar(**subs):
            lidos = []
            def copia(base, rel):
                lidos.append(rel)
                return subs.get("copia", lambda r: (repo / "pacote" / r).read_bytes())(rel)
            def meta_f(_):
                if "meta" in subs:
                    return subs["meta"]()
                return meta
            with patch.dict(g, {"RAIZ": repo, "usuario": lambda: "u", "metadados": meta_f, "copia_workspace": copia}):
                with contextlib.redirect_stdout(io.StringIO()):
                    try:
                        verificar(False)
                    except SystemExit as e:
                        return e.code, sorted(lidos)
            return 0, sorted(lidos)
        out["igual"] = rodar()
        out["divergente_mesmo_commit"] = rodar(copia=lambda r: b"print(2)\n")
        # reavaliação de 10/12: a cópia local editada sem commit para ficar igual ao remoto não esconde a deriva
        (repo / "pacote" / "src" / "carga.py").write_text("print(2)\n")
        out["local_editado_igual_ao_remoto"] = rodar(copia=lambda r: b"print(2)\n" if r == "src/carga.py"
                                                     else (repo / "pacote" / r).read_bytes())
        (repo / "pacote" / "src" / "carga.py").write_text("print(1)\n")
        out["sem_deploy"] = rodar(meta=lambda: None)
        def falha():
            raise LeituraFalhou("token")
        out["falha_de_leitura"] = rodar(meta=falha)
    return out


def testar():
    cit = citados(["notebook_path: ./aplicar_dqx.py\n  arquivo_checks: checks_pendencias.yml\n",
                   "arquivo: ${workspace.file_path}/src/sql/00_schemas.sql"])
    cp = contraprova_rodada()
    casos = [
        ("sem mudança e cópia igual: em dia", classificar(True, [], []) == "em dia"),
        ("cópia diferente num arquivo que roda: deriva, mesmo sem mudança no Git (N82)", classificar(True, [], ["src/x.sql"]) == "deriva"),
        ("só docs ou gerador mudaram no Git: em dia no que roda", classificar(True, ["README.md"], []).startswith("em dia no que roda")),
        ("commit fora do histórico é achado", classificar(False, [], []) == "commit do deploy fora do histórico"),
        ("resources/ e databricks.yml rodam", roda_no_workspace("resources/j.yml") and roda_no_workspace("databricks.yml")),
        ("N84: arquivos citados nos YAML rodam, fora de src/",
         roda_no_workspace("aplicar_dqx.py", cit) and roda_no_workspace("checks_pendencias.yml", cit)),
        ("N84: README não roda", not roda_no_workspace("README.md", cit)),
        ("N84: arquivo citado só em comentário não roda",
         not roda_no_workspace("gerar.py", citados(["# gerado por gerar.py: não edite\nx: 1  # e gerar.py de novo"]))),
        ("N84: os executáveis do dqx_codigo incluem o notebook e as checagens",
         {"aplicar_dqx.py", "checks_pendencias.yml"} <= set(executaveis("dqx_codigo")) and "README.md" not in executaveis("dqx_codigo")),
        ("contraprova: cópia igual sai 0 e lê os 2 arquivos que rodam", cp["igual"] == (0, ["databricks.yml", "src/carga.py"])),
        ("contraprova: cópia divergente no mesmo commit sai 1 (N82)", cp["divergente_mesmo_commit"][0] == 1),
        ("contraprova: cópia local editada sem commit, igual ao remoto divergente, ainda sai 1 (reavaliação de 10/12)",
         cp["local_editado_igual_ao_remoto"][0] == 1),
        ("contraprova: sem deploy sai 1 (N82)", cp["sem_deploy"][0] == 1),
        ("contraprova: falha de leitura sai 2, não verificado (N82)", cp["falha_de_leitura"][0] == 2),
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

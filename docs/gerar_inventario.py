#!/usr/bin/env python3
"""Gera docs/INVENTARIO.md: o retrato atual do projeto pos_venda, para a documentação acompanhar as mudanças.

  python3 docs/gerar_inventario.py                 projeto local + workspace (só leitura, pela API REST; não usa o warehouse)
  python3 docs/gerar_inventario.py --sem-workspace só o projeto local

Lê: scripts e bundles do repositório; schemas e objetos de `pos_venda` (tabelas, views, metric views); painéis, espaços
Genie, jobs e apps do domínio; e a última auditoria de metadados (`governanca/auditoria_metadados.json`).
Rode depois de cada mudança e registre no CHANGELOG o que o inventário mostrar de diferente.
"""
import ast
import datetime as dt
import json
import pathlib
import re
import subprocess
import sys
import tempfile
from collections import Counter

RAIZ = pathlib.Path(__file__).resolve().parent.parent          # pasta pos_venda
APPS_DO_PROJETO = ("dqx-studio", "genie-ontology-readiness", "painel-carteira")
PERFIL, CATALOGO = "dbx-workshop", "pos_venda"
IGNORAR = {"referencias", ".databricks", ".claude", "resultados", "__pycache__", "src", ".venv", "venv", "site-packages", ".local", "node_modules"}          # .local: fora do Git, não vai para o inventário público


def cli(*args):
    try:
        r = subprocess.run(["databricks", *args, "--profile", PERFIL, "-o", "json"], capture_output=True, text=True, encoding="utf-8")
    except OSError as e:
        raise RuntimeError(f"CLI do Databricks ausente ({type(e).__name__})") from e
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip()[:200])
    d = json.loads(r.stdout or "[]")
    return d


def lista(d, chave):
    return d if isinstance(d, list) else d.get(chave, [])


def resumo_script(p):
    texto = p.read_text(encoding="utf-8", errors="ignore")
    try:
        doc = ast.get_docstring(ast.parse(texto))
    except SyntaxError:
        doc = None
    if doc:
        return doc.strip().splitlines()[0]
    # notebook do Databricks: usa o título da primeira célula markdown
    return next((ln[len("# MAGIC # "):].strip() for ln in texto.splitlines() if ln.startswith("# MAGIC # ")), "")


def local(raiz=RAIZ):
    linhas = ["## Projeto local", "", "| Pasta | Script | Para quê |", "|---|---|---|"]
    for p in sorted(raiz.rglob("*.py")):
        rel = p.relative_to(raiz)
        if set(rel.parts) & IGNORAR or rel.parts[0] == "docs":
            continue
        linhas.append(f"| `{rel.parent}` | `{rel.name}` | {resumo_script(p).replace('|', '/')} |")
    linhas += ["", "| Bundle | Arquivo |", "|---|---|"]
    for p in sorted(raiz.rglob("databricks.yml")):
        rel = p.relative_to(raiz)
        if not set(rel.parts) & IGNORAR - {"src"}:
            nome = next((ln.split(":", 1)[1].strip() for ln in p.read_text(encoding="utf-8").splitlines()
                         if ln.strip().startswith("name:")), "?")
            linhas.append(f"| `{nome}` | `{rel}` |")
    return linhas


SECAO, AVISO = "## Workspace (Unity Catalog e recursos)", "> Esta parte é da última leitura que deu certo"


def secao_anterior(texto, motivo):
    """Sem acesso ao workspace, fica o que já se sabia, com o aviso: o gerador não apaga o que não conseguiu ler."""
    if SECAO not in texto:
        return [SECAO, "", f"Não foi possível ler o workspace ({motivo})."]
    corpo = texto.split(SECAO, 1)[1].split("\n## ", 1)[0].strip().splitlines()
    if corpo and corpo[0].startswith(AVISO):
        return [SECAO, "", *corpo]
    m = re.search(r"Gerado por .*? em (\d\d/\d\d/\d{4} \d\d:\d\d)", texto)
    return [SECAO, "", f"{AVISO}, em {m.group(1) if m else 'data desconhecida'}: {motivo}.", "", *corpo]


def workspace():
    linhas = [SECAO, ""]
    schemas = [s["name"] for s in lista(cli("schemas", "list", CATALOGO), "schemas")]
    linhas += ["| Schema | Tabelas | Views | Metric views | Outros |", "|---|---|---|---|---|"]
    for s in sorted(schemas):
        if s == "information_schema":
            continue
        tipos = Counter(t.get("table_type", "?") for t in lista(cli("tables", "list", CATALOGO, s), "tables"))
        tab = tipos.pop("MANAGED", 0) + tipos.pop("EXTERNAL", 0)
        vw, mv = tipos.pop("VIEW", 0), tipos.pop("METRIC_VIEW", 0)
        outros = ", ".join(f"{k} {v}" for k, v in tipos.items()) or "—"
        linhas.append(f"| `{s}` | {tab} | {vw} | {mv} | {outros} |")

    paineis = [d for d in lista(cli("lakeview", "list"), "dashboards") if d.get("display_name", "").startswith("pos_venda")]
    linhas += ["", "### Painéis AI/BI", "", "| Painel | ID |", "|---|---|"]
    linhas += [f"| {d['display_name']} | `{d['dashboard_id']}` |" for d in sorted(paineis, key=lambda x: x["display_name"])]

    espacos = [g for g in lista(cli("genie", "list-spaces"), "spaces") if "Pós-venda" in g.get("title", "")]
    linhas += ["", "### Espaços Genie", "", "| Espaço | ID |", "|---|---|"]
    linhas += [f"| {g['title']} | `{g['space_id']}` |" for g in sorted(espacos, key=lambda x: x["title"])]

    jobs = [j for j in lista(cli("jobs", "list"), "jobs") if "pos_venda" in j.get("settings", {}).get("name", "")]
    linhas += ["", "### Jobs", "", "| Job | ID | Agenda |", "|---|---|---|"]
    for j in sorted(jobs, key=lambda x: x["settings"]["name"]):
        ag = j["settings"].get("schedule", {}).get("pause_status", "sem agenda")
        linhas.append(f"| {j['settings']['name']} | `{j['job_id']}` | {ag} |")

    # só os apps deste projeto: o repositório é público, e o nome de um app de fora não entra nele
    apps = [a for a in lista(cli("apps", "list"), "apps") if a["name"] in APPS_DO_PROJETO]
    linhas += ["", "### Apps do projeto (o Free Edition permite 3; o dqx-studio para sozinho após 24 h)", "",
               "| App | Estado |", "|---|---|"]
    linhas += [f"| {a['name']} | {a.get('compute_status', {}).get('state', '?')} |" for a in apps]
    return linhas


def auditoria():
    arq = RAIZ / "governanca" / "auditoria_metadados.json"
    if not arq.exists():
        return ["## Metadados", "", "Sem auditoria: rode `python3 governanca/auditar_metadados.py`."]
    a = json.loads(arq.read_text(encoding="utf-8"))
    quando = dt.datetime.fromtimestamp(arq.stat().st_mtime).strftime("%d/%m/%Y %H:%M")
    cols = desc = tabs = 0
    for s in a.get("schemas", []):
        if s.get("grupo", "principal") != "principal":
            continue
        for t in s.get("tabelas", []):
            tabs += 1
            for c in t.get("colunas", []):
                cols += 1
                desc += bool(c.get("comentario"))
    pct = f"{100 * desc / cols:.0f}%" if cols else "—"
    return ["## Metadados (última auditoria)", "", f"Auditoria de {quando}: {tabs} tabelas e views nas camadas principais, "
            f"{desc} de {cols} colunas descritas ({pct}). Detalhe em `governanca/auditar_metadados.py`."]


def testar():
    casos = []
    ok = lambda n, c: casos.append(bool(c)) or print(("ok    " if c else "FALHA ") + n)          # noqa: E731
    velho = f"> Gerado por `x` em 01/02/2026 10:00.\n\n## Projeto local\n\n{SECAO}\n\n| `gold` | 3 |\n\n## Metadados\n\nfim\n"
    r = "\n".join(secao_anterior(velho, "sem acesso"))
    ok("sem acesso, o que já se sabia fica, com a data", "| `gold` | 3 |" in r and "01/02/2026 10:00" in r and "fim" not in r)
    r2 = "\n".join(secao_anterior(f"> Gerado por `x` em 05/05/2026 10:00.\n\n{r}\n\n## Metadados\n", "sem acesso"))
    ok("na segunda vez sem acesso, vale a data da leitura boa", r2 == r)
    ok("primeira vez sem acesso diz que não leu", "Não foi possível" in "\n".join(secao_anterior("", "sem acesso")))
    with tempfile.TemporaryDirectory() as t:
        for pasta in ("specs/.local/relatorio", "app/node_modules/x", "governanca"):
            (pathlib.Path(t) / pasta).mkdir(parents=True)
            (pathlib.Path(t) / pasta / "a.py").write_text('"""x"""', encoding="utf-8")
            (pathlib.Path(t) / pasta / "databricks.yml").write_text("bundle:\n  name: x\n", encoding="utf-8")
        s = "\n".join(local(pathlib.Path(t)))
    ok("pasta fora do Git não entra no inventário público; a do projeto entra", ".local" not in s and "node_modules" not in s and s.count("governanca") == 2)
    print(f"{sum(casos)}/{len(casos)}")
    return 0 if all(casos) else 1


def main():
    if sys.argv[1:] == ["testar"]:
        sys.exit(testar())
    agora = dt.datetime.now().strftime("%d/%m/%Y %H:%M")
    out = ["# Inventário · pos_venda", "",
           f"> Gerado por `docs/gerar_inventario.py` em {agora}. Não edite à mão: rode o script de novo.", ""]
    arq = RAIZ / "docs" / "INVENTARIO.md"
    antes = arq.read_text(encoding="utf-8") if arq.exists() else ""
    out += local() + [""]
    if "--sem-workspace" in sys.argv:
        out += secao_anterior(antes, "rodado com --sem-workspace") + [""]
    else:
        try:
            out += workspace() + [""]
        except RuntimeError:          # o texto do erro não vai para o arquivo público
            print("aviso: sem acesso ao workspace; a parte do workspace ficou como estava")
            out += secao_anterior(antes, "sem acesso ao workspace nesta máquina") + [""]
    out += auditoria() + [""]
    arq.write_text("\n".join(out), encoding="utf-8")
    print(f"docs/INVENTARIO.md atualizado ({len(out)} linhas)")


if __name__ == "__main__":
    main()

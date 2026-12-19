#!/usr/bin/env python3
"""Arquivos gerados: de qual gerador vem cada um. A fonte é `governanca/gerados.yml`, que pessoas, agentes e travas leem.

    python3 governanca/gerados.py de <arquivo>   # diz o gerador (saída 1) ou que o arquivo se edita à mão (saída 0)
    python3 governanca/gerados.py gerar          # escreve docs/GERADOS.md a partir do yml
    python3 governanca/gerados.py checar         # sem rede, no CI
    python3 governanca/gerados.py testar         # casos fictícios, no CI

O `checar` falha quando um padrão não acha nenhum arquivo do Git, quando um arquivo do Git diz no começo que é gerado e não
está na lista, ou quando o docs/GERADOS.md ficou para trás.
"""
from __future__ import annotations

import fnmatch
import pathlib
import re
import subprocess
import sys

import yaml

RAIZ = pathlib.Path(__file__).resolve().parent.parent
LISTA = RAIZ / "governanca" / "gerados.yml"
DOC = RAIZ / "docs" / "GERADOS.md"
MARCA = re.compile(r"gerad[oa] por.*não edite", re.I | re.S)
LINHAS_DA_MARCA = 8


def ler(caminho=LISTA) -> dict:
    return yaml.safe_load(caminho.read_text(encoding="utf-8"))


def casa(arquivo: str, padrao: str) -> bool:
    return fnmatch.fnmatchcase(arquivo, padrao.replace("**", "*"))


def gerador_de(arquivo: str, lista: dict) -> dict | None:
    """A entrada da lista que gera este arquivo (caminho relativo à raiz, com barra normal), ou None se ele se edita à mão."""
    arquivo = re.sub(r"^\./", "", arquivo.replace("\\", "/"))
    for e in lista["gerados"]:
        if any(casa(arquivo, p) for p in [*e["padroes"], *e.get("opcionais", [])]):
            return e
    return None


def do_git(raiz=RAIZ) -> list[str]:
    r = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=raiz, capture_output=True, text=True, encoding="utf-8", check=True)
    return [a for a in r.stdout.split("\0") if a and (raiz / a).is_file()]


def comeco(arquivo: pathlib.Path) -> str:
    try:
        with open(arquivo, encoding="utf-8") as f:
            return "".join(l for _, l in zip(range(LINHAS_DA_MARCA), f))
    except (UnicodeDecodeError, OSError):
        return ""


def documento(lista: dict) -> str:
    L = ["# Fonte × gerado", "",
         "> Gerado por `python3 governanca/gerados.py gerar` a partir de [gerados.yml](../governanca/gerados.yml). Não edite: mude o yml.", "",
         "Não edite um arquivo gerado: mude a fonte e gere de novo. Para saber de onde vem um arquivo:", "",
         "```bash", "python3 governanca/gerados.py de <arquivo>", "```", "",
         "| Arquivo gerado | Gerado por (edite aqui) |", "|---|---|"]
    return "\n".join(L + [f"| {e['arquivos']} | {e['gerador']} |" for e in lista["gerados"]] + ["", lista["evidencias"], ""])


def problemas(lista: dict, arquivos: list[str], ler_comeco, doc: str) -> list[str]:
    ruins = [f"o padrão '{p}' não acha nenhum arquivo do Git" for e in lista["gerados"] for p in e["padroes"] if not any(casa(a, p) for a in arquivos)]
    ruins += [f"entrada sem padrão: {e['arquivos'][:60]}" for e in lista["gerados"] if not e["padroes"]]
    modelos = lista.get("modelos", [])
    for a in arquivos:
        if not a.endswith(".py") and not any(casa(a, m) for m in modelos) and not gerador_de(a, lista) and MARCA.search(ler_comeco(a)):
            ruins.append(f"{a} diz que é gerado e não está em governanca/gerados.yml")
    if doc != documento(lista):
        ruins.append("docs/GERADOS.md não bate com o yml (rode gerados.py gerar)")
    return ruins


def testar() -> int:
    casos = []
    ok = lambda n, c: casos.append(bool(c)) or print(("ok    " if c else "FALHA ") + n)          # noqa: E731
    lista = {"gerados": [{"arquivos": "`a/x/*`", "gerador": "`a/g.py`", "padroes": ["a/x/**"], "opcionais": ["specs/*/T.md"]}], "modelos": ["m/*"], "evidencias": "Logs."}
    arqs = ["a/x/y/1.sql", "a/g.py", "b/mao.md", "m/modelo.ts"]
    textos = {"m/modelo.ts": "// Gerado por g.py: não edite aqui"}
    doc = documento(lista)
    p = lambda l=lista, a=arqs, t=textos, d=doc: problemas(l, a, lambda x: t.get(x, ""), d)          # noqa: E731
    ok("lista em dia não tem problema, e o modelo do gerador não conta", p() == [])
    ok("acha o gerador do arquivo em subpasta, com ./ e com a barra do Windows", all(gerador_de(a, lista) for a in ("a/x/y/1.sql", "./a/x/1.sql", "a\\x\\1.sql")))
    ok("arquivo escrito à mão não tem gerador", gerador_de("b/mao.md", lista) is None and gerador_de("a/g.py", lista) is None)
    ok("caminho opcional vale mesmo sem arquivo no Git", gerador_de("specs/origem_a/T.md", lista))
    ok("padrão que não acha nada reprova", any("não acha" in x for x in p(a=["b/mao.md"])))
    ok("entrada sem padrão reprova", any("sem padrão" in x for x in p(l={**lista, "gerados": [{**lista["gerados"][0], "padroes": []}]})))
    ok("arquivo que diz ser gerado e não está na lista reprova", any("b/mao.md diz" in x for x in p(t={"b/mao.md": "# Gerado por z.py.\n# Não edite."})))
    ok("documento atrasado reprova", any("não bate" in x for x in p(d="velho")))
    real = ler()
    ok("a skill copiada, a carga e o painel têm gerador", all(gerador_de(a, real) for a in (".claude/skills/painel-html/SKILL.md", "carga_diaria/src/notebooks/20_gold_dims.py", "finops/src/pos_venda_finops.lvdash.json")))
    ok("os geradores e os arquivos de decisão se editam à mão", not any(gerador_de(a, real) for a in ("carga_diaria/gerar_carga.py", "governanca/gerados.yml", "AGENTS.md", "docs/CHANGELOG.md", "specs/harness/TAREFAS.md", ".agents/skills/painel-html/SKILL.md")))
    ok("o comando sai com 1 no gerado e com 0 no escrito à mão", main(["de", "docs/GERADOS.md"]) == 1 and main(["de", "AGENTS.md"]) == 0)
    print(f"{sum(casos)}/{len(casos)}")
    return 0 if all(casos) else 1


def main(args) -> int:
    if len(args) == 2 and args[0] == "de":
        a = pathlib.Path(args[1])
        rel = a.resolve().relative_to(RAIZ).as_posix() if a.is_absolute() else args[1]
        e = gerador_de(rel, ler())
        print(f"GERADO: não edite. Mude e rode: {e['gerador']}" if e else "escrito à mão: pode editar")
        return 1 if e else 0
    if args == ["gerar"]:
        DOC.write_text(documento(ler()), encoding="utf-8")
        print(f"{DOC.relative_to(RAIZ)}: {len(ler()['gerados'])} entradas")
        return 0
    if args == ["checar"]:
        arqs = do_git()
        ruins = problemas(ler(), arqs, lambda a: comeco(RAIZ / a), DOC.read_text(encoding="utf-8") if DOC.exists() else "")
        print("\n".join(ruins) if ruins else f"gerados ok: {len(ler()['gerados'])} entradas, {len(arqs)} arquivos do Git conferidos")
        return 1 if ruins else 0
    if args == ["testar"]:
        return testar()
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

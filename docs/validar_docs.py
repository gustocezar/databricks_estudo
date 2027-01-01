"""Valida a documentação do pos_venda: contagens, referências P##/L##, campos das práticas, gatilhos, links e fases.

    python3 docs/validar_docs.py     # sai com 1 se alguma checagem falhar (roda no CI, sem rede)

Confere o que dá para conferir sem rede: o que cada documento afirma ("41 práticas", "97 lições", "30 fases") contra o
que existe em 04_FRAMEWORK.md, 03_LICOES_APRENDIDAS.md e 01_TRILHA_DE_APRENDIZAGEM.md, e se cada P## e L## citado existe.
"""
from __future__ import annotations

import os
import pathlib
import re
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[1]
DOCS = RAIZ / "docs"
FORA = ("referencias", ".venv", "node_modules", ".git")


def local(p):
    # worktrees de outras sessões (.claude/worktrees/) e specs/.local/ ficam fora do Git: não são documentação deste
    # clone (N44). Em 17 e 19/12, o LEIA de um app em specs/.local/ barrou o push do loop noturno.
    return {".claude", "worktrees"} <= set(p.parts) or {"specs", ".local"} <= set(p.parts)
DESDE_NAO_VERIFICADO = "2026-12-16"   # entradas do CHANGELOG a partir deste dia dizem o que não foi verificado
# regras que o Copilot precisa ver sempre, nas instruções que ele carrega em toda conversa (o resto ele lê no AGENTS.md)
REGRAS_COPILOT = ["AGENTS.md", "Não verificado", "noturno/brief.py validar", "docs/validar_docs.py",
                  "governanca/fabrica.py status", "governanca/apelidos.py verificar", "Peça aprovação"]
CAMPOS_P = ("**Origem:**", "**Como aplicamos:**", "**Por quê:**", "**Reaplique quando:**", "**Prova")


# N77: frases que afirmam o tamanho do catálogo de regras; cada grupo é (total, erros, avisos) ou só o total. A fonte é
# regras/catalogo/catalogo_regras.yml (regras com versão aprovada). CHANGELOG e VERSOES guardam os números de cada dia.
FRASES_REGRAS = [
    (r"catálogo com (\d+) regras", ("total",)),
    (r"\*\*a fonte\*\*: (\d+) regras, cada uma com versões: (\d+) erros da barreira e (\d+) avisos", ("total", "erros", "avisos")),
    (r"(\d+) regras: (\d+) barram o evento e (\d+) deixam entrar com aviso", ("total", "erros", "avisos")),
    (r"(\d+) checagens, as (\d+) regras de erro da barreira do pipeline, com os mesmos nomes, e (\d+) avisos",
     ("total", "erros", "avisos")),
]


def contagem_regras():
    """(total, erros, avisos) das regras com versão aprovada no catálogo."""
    import yaml
    cat = yaml.safe_load((RAIZ / "regras" / "catalogo" / "catalogo_regras.yml").read_text(encoding="utf-8"))
    vigor = [r for r in cat["regras"] if any(v.get("status") == "aprovada" for v in r["versoes"])]
    return {"total": len(vigor), "erros": sum(r["tipo"] == "erro" for r in vigor),
            "avisos": sum(r["tipo"] == "aviso" for r in vigor)}


def afirmacoes_de_regras(texto, real):
    """As frases de FRASES_REGRAS do texto que não batem com a contagem real."""
    erradas = []
    for padrao, campos in FRASES_REGRAS:
        for m in re.finditer(padrao, texto):
            if any(int(v) != real[c] for v, c in zip(m.groups(), campos)):
                erradas.append(m.group(0)[:70])
    return erradas


# as frases que dizem quantos cenários BDD existem hoje; o resultado de um dia ("36/36", nas trilhas e no CHANGELOG) fica como foi
FRASES_CENARIOS = r"(?:roda os|Portão:|[oe]s) (\d+) cenários|── (\d+) cenários BDD|^  - (\d+) cenários em português|behave +# (\d+) cenários"
DOCS_CENARIOS = (".github/workflows/ci.yml", "carga_diaria/README.md", "regras/README.md", "docs/04_FRAMEWORK.md", "docs/05_SKILLS_E_GANHOS.md",
                 "docs/09_TESTADO_E_PENDENTE.md", "docs/12_FLUXOS.md")


def contagem_cenarios(textos):
    """Cenários dos .feature como o behave conta: cada linha de exemplo de um esquema é um cenário."""
    total = 0
    for texto in textos:
        linhas_de_exemplo = -1          # -1: fora de uma tabela de exemplos
        for linha in map(str.strip, texto.splitlines()):
            if linha.startswith("Cenário:"):
                total += 1
            if linha.startswith("Exemplos:"):
                linhas_de_exemplo = 0
            elif linha.startswith("|") and linhas_de_exemplo >= 0:
                linhas_de_exemplo += 1
                total += linhas_de_exemplo > 1          # a primeira linha é o cabeçalho
            elif linha and not linha.startswith("#"):
                linhas_de_exemplo = -1
    return total


def afirmacoes_de_cenarios(texto, real):
    return [m.group(0).strip() for m in re.finditer(FRASES_CENARIOS, texto, re.M) if int(next(g for g in m.groups() if g)) != real]


def mds():
    for p in RAIZ.rglob("*.md"):
        if not any(x in p.parts for x in FORA) and not local(p):
            yield p


def main():
    falhas = []

    def check(nome, ok, det=""):
        print(f"{'ok   ' if ok else 'FALHA'} {nome}{': ' + det if det else ''}")
        if not ok:
            falhas.append(nome)

    fw = (DOCS / "04_FRAMEWORK.md").read_text(encoding="utf-8")
    lic = (DOCS / "03_LICOES_APRENDIDAS.md").read_text(encoding="utf-8")
    tri = (DOCS / "01_TRILHA_DE_APRENDIZAGEM.md").read_text(encoding="utf-8")

    # práticas
    blocos = re.split(r"\n(?=### P\d{2} · )", fw)
    praticas = {re.match(r"### (P\d{2})", b).group(1): b for b in blocos if re.match(r"### P\d{2} · ", b)}
    nums = sorted(int(p[1:]) for p in praticas)
    check("práticas numeradas de P01 sem buraco", nums == list(range(1, len(nums) + 1)), f"{len(nums)} práticas")
    sem_campo = [p for p, b in praticas.items() if not all(c in b for c in CAMPOS_P)]
    check("toda prática com origem, como, por quê, reaplique e prova", not sem_campo, f"faltando em {sem_campo}" if sem_campo else "")
    mapa = fw.split("## Mapa de gatilhos", 1)[1].split("\n---", 1)[0] if "## Mapa de gatilhos" in fw else ""
    no_mapa = set(re.findall(r"P\d{2}", mapa))
    for a_, b_ in re.findall(r"P(\d{2}) a P(\d{2})", mapa):      # faixas como "P24 a P26"
        no_mapa |= {f"P{i:02d}" for i in range(int(a_), int(b_) + 1)}
    fora_mapa = sorted(set(praticas) - no_mapa)
    check("toda prática no mapa de gatilhos", not fora_mapa, f"fora: {fora_mapa}" if fora_mapa else "")

    # testado × falta testar: toda prova diz o que não foi verificado, e a pendência está no quadro
    nv = {p: re.search(r"\*\*Não verificado:\*\*\s*(.*)", b) for p, b in praticas.items()}
    sem_nv = sorted(p for p, m in nv.items() if not m)
    check("toda prova diz o que não foi verificado", not sem_nv, f"sem o campo: {sem_nv}" if sem_nv else "")
    pendentes = {p for p, m in nv.items() if m and not m.group(1).startswith("nada em aberto")}
    quadro_md = DOCS / "09_TESTADO_E_PENDENTE.md"
    quadro = quadro_md.read_text(encoding="utf-8") if quadro_md.exists() else ""
    secao3 = quadro.split("## 3 · ", 1)[1].split("\n## ", 1)[0] if "## 3 · " in quadro else ""
    no_quadro = set(re.findall(r"^\| (P\d{2}) \|", secao3, re.M))
    faltam, sobram = sorted(pendentes - no_quadro), sorted(no_quadro - pendentes)
    check("toda prática com pendência no quadro testado × falta testar, e só ela", not faltam and not sobram,
          f"{len(pendentes)} com pendência" if not faltam and not sobram else f"fora do quadro: {faltam}; sem pendência no framework: {sobram}")

    # lições
    ls = [int(x) for x in re.findall(r"^- \*\*L(\d+)\*\*", lic, re.M)]
    check("lições sem número repetido", len(ls) == len(set(ls)), f"{len(ls)} lições")
    check("lições de L01 sem buraco", sorted(ls) == list(range(1, max(ls) + 1)), f"maior L{max(ls)}")

    # fases
    fases = [int(x) for x in re.findall(r"^## Fase (\d+) ·", tri, re.M)]
    check("fases da trilha de 0 sem buraco", sorted(fases) == list(range(0, max(fases) + 1)), f"{len(fases)} fases (0 a {max(fases)})")

    # o que os documentos afirmam
    afirma = []
    for p in mds():
        t = p.read_text(encoding="utf-8")
        rel = p.relative_to(RAIZ)
        if "CHANGELOG" in p.name:
            continue      # o CHANGELOG guarda os números de cada dia, de propósito
        t = re.sub(r'"[^"\n]*"', "", t)      # citação entre aspas (como a da L99) não é afirmação
        for n in re.findall(r"\*\*(\d+) práticas\*\*|(?<![\d.])(\d+) práticas (?:aplicadas|\(`P##`\))|as (\d+) práticas", t):
            v = int(next(x for x in n if x))
            if v != len(praticas):
                afirma.append(f"{rel}: {v} práticas")
        for n in re.findall(r"(?<![\d.])(\d+) lições", t):
            if int(n) not in (len(ls),) and int(n) > 20:
                afirma.append(f"{rel}: {n} lições")
        for a, b in re.findall(r"fases (\d+) a (\d+)", t):
            if (int(a), int(b)) != (0, max(fases)) and int(a) == 0:
                afirma.append(f"{rel}: fases {a} a {b}")
    check("contagens afirmadas = contagens reais", not afirma, "; ".join(afirma[:6]))

    # N77: o tamanho do catálogo de regras afirmado nas docs = o do catalogo_regras.yml
    real = contagem_regras()
    check("o detector de contagem de regras acha a frase errada e aceita a certa",
          afirmacoes_de_regras("catálogo com 3 regras", real) and not afirmacoes_de_regras(f"catálogo com {real['total']} regras", real)
          and afirmacoes_de_regras(f"{real['total']} regras: {real['erros']} barram o evento e 0 deixam entrar com aviso", real))
    regras_erradas, frases = [], 0
    for p in mds():
        if p.name in ("CHANGELOG.md", "VERSOES.md") or "historicos" in p.parts or "analise_independente" in p.parts:
            continue
        t = p.read_text(encoding="utf-8")
        frases += sum(len(re.findall(x, t)) for x, _ in FRASES_REGRAS)
        regras_erradas += [f"{p.relative_to(RAIZ)}: {e}" for e in afirmacoes_de_regras(t, real)]
    check("tamanho do catálogo de regras afirmado = catalogo_regras.yml (N77)", not regras_erradas and frases > 0,
          "; ".join(regras_erradas[:4]) if regras_erradas else
          f"{frases} frases; {real['total']} regras, {real['erros']} erros, {real['avisos']} avisos")

    cenarios = contagem_cenarios(p.read_text(encoding="utf-8") for p in (RAIZ / "regras" / "features").glob("*.feature"))
    exemplo = "Cenário: um\n  Dado x\nEsquema do Cenário: dois\n  Exemplos:\n  | a |\n  | 1 |\n  | 2 |\n"
    check("o detector de cenários conta os exemplos, acha a frase errada e aceita a certa",
          contagem_cenarios([exemplo]) == 3 and afirmacoes_de_cenarios("roda os 2 cenários", 3) and not afirmacoes_de_cenarios("roda os 3 cenários", 3))
    textos = {d: (RAIZ / d).read_text(encoding="utf-8") for d in DOCS_CENARIOS}
    errados = [f"{d}: {e}" for d, t in textos.items() for e in afirmacoes_de_cenarios(t, cenarios)]
    mudos = [d for d, t in textos.items() if not re.search(FRASES_CENARIOS, t, re.M)]
    check("cenários BDD afirmados = regras/features", not errados and not mudos,
          "; ".join(errados + [f"{d}: nenhuma frase reconhecida" for d in mudos]) or f"{cenarios} cenários em {len(textos)} documentos")

    # referências P## e L## citadas existem
    ruins = []
    for p in mds():
        t = p.read_text(encoding="utf-8")
        for x in set(re.findall(r"\bP(\d{2})\b", t)):
            if int(x) > len(praticas):
                ruins.append(f"{p.relative_to(RAIZ)}: P{x}")
        for x in set(re.findall(r"\bL(\d{2,3})\b", t)):
            if int(x) > max(ls):
                ruins.append(f"{p.relative_to(RAIZ)}: L{x}")
    check("todo P## e L## citado existe", not ruins, "; ".join(sorted(ruins)[:6]))

    # links relativos
    quebrados = []
    for p in mds():
        if "modelos" in p.parts:
            continue      # os modelos do spec valem a partir da pasta da base
        for alvo in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", p.read_text(encoding="utf-8")):
            if not alvo.startswith(("http", "mailto")) and not os.path.exists(os.path.normpath(os.path.join(p.parent, alvo))):
                quebrados.append(f"{p.relative_to(RAIZ)}: {alvo}")
    check("links relativos resolvem", not quebrados, "; ".join(quebrados[:5]))

    # CHANGELOG: toda entrada com conferência
    ch = (DOCS / "CHANGELOG.md").read_text(encoding="utf-8")
    # a convenção de registrar a conferência vale desde 21/11/2026; as entradas de 20/11 criaram a documentação
    sem_conf = []
    for dia in re.split(r"\n(?=## \d{2}/\d{2}/\d{4})", ch)[1:]:
        d, m, a = map(int, re.match(r"## (\d{2})/(\d{2})/(\d{4})", dia).groups())
        if (a, m, d) < (2026, 11, 21):
            continue
        for e in re.split(r"\n(?=### )", dia)[1:]:
            if not re.search(r"\*\*(Conferência|Resultado|Prova)", e):
                sem_conf.append(e.splitlines()[0][:60])
    check("toda entrada do CHANGELOG com conferência", not sem_conf, f"sem: {sem_conf[:3]}" if sem_conf else "")

    # modelo de dados: toda base com documento
    md = DOCS / "modelo_dados"
    check("modelo de dados gerado", (md / "README.md").exists() and len(list(md.glob("*.md"))) >= 10,
          f"{len(list(md.glob('*.md')))} documentos em docs/modelo_dados")

    # agendas nascem pausadas (R7, L106): o padrão de toda variável *_status de bundle é PAUSED, e nenhum recurso fixa
    # pause_status; a agenda ligada de um workspace fica no bloco variables do target dele
    ruins, n_var, n_pause = [], 0, 0
    for y in sorted(RAIZ.rglob("*.yml")):
        if any(x in y.parts for x in FORA + (".databricks",)) or local(y):
            continue
        t = y.read_text(encoding="utf-8")
        if y.name == "databricks.yml":
            for nome, padrao in re.findall(r"^  (\w+_status):\n(?:    (?!default:).*\n)*?    default: (\S+)", t, re.M):
                n_var += 1
                if padrao != "PAUSED":
                    ruins.append(f"{y.relative_to(RAIZ)}: {nome} = {padrao}")
        for v in re.findall(r"^\s*pause_status:\s*(\S+)", t, re.M):
            n_pause += 1
            if not v.startswith("${var."):
                ruins.append(f"{y.relative_to(RAIZ)}: pause_status fixo {v}")
    check("toda agenda nasce pausada no bundle (R7, L106)", not ruins and n_var > 0,
          "; ".join(ruins[:4]) if ruins else f"{n_var} variáveis *_status, {n_pause} pause_status por variável")

    # relatório noturno fecha com o Outcome Brief (desde noturno/brief.py DESDE): provado × relatado × lacuna
    sys.path.insert(0, str(RAIZ / "noturno"))
    import brief
    ruins = [f"{p.name}: {e[0]}" for p in brief.relatorios() for e in [brief.validar(p.read_text(encoding="utf-8"))] if e]
    check(f"relatório noturno com Outcome Brief válido (desde {brief.DESDE})", not ruins,
          "; ".join(ruins[:3]) if ruins else f"{len(brief.relatorios())} relatório(s) conferido(s)")

    # CHANGELOG: toda entrada a partir de DESDE_NAO_VERIFICADO diz o que não foi verificado (ou "nada")
    sem, n = [], 0
    for dia, corpo in re.findall(r"^## (\d{2}/\d{2}/\d{4})\n(.*?)(?=^## \d{2}/\d{2}/\d{4}|\Z)", ch, re.M | re.S):
        if "-".join(reversed(dia.split("/"))) < DESDE_NAO_VERIFICADO:
            continue
        for titulo, entrada in re.findall(r"^### ([^\n]+)\n(.*?)(?=^### |\Z)", corpo, re.M | re.S):
            n += 1
            if "- **Não verificado:**" not in entrada:
                sem.append(f"{dia} · {titulo[:50]}")
    check(f"entrada do CHANGELOG com 'Não verificado' (desde {DESDE_NAO_VERIFICADO})", not sem,
          "; ".join(sem[:3]) if sem else f"{n} entrada(s) conferida(s)")

    # as três portas (Codex, Copilot e Claude Code): a fonte em .agents/skills e as cópias geradas iguais a ela
    # (governanca/portas.py); as regras obrigatórias e o nome de cada skill nas instruções que o Copilot sempre carrega
    # e no AGENTS.md, que o Codex lê
    sys.path.insert(0, str(RAIZ / "governanca"))
    import portas
    ruins = portas.checar()
    fontes = sorted(p.name for p in (RAIZ / portas.FONTE).iterdir() if p.is_dir())
    copilot = (RAIZ / ".github/copilot-instructions.md").read_text(encoding="utf-8")
    agents = (RAIZ / "AGENTS.md").read_text(encoding="utf-8")
    faltam = [r for r in REGRAS_COPILOT + [f"/{f}" for f in fontes] if r not in copilot]
    if faltam:
        ruins.append(f"copilot-instructions.md sem {faltam}")
    faltam = [f"/{f}" for f in fontes if f"/{f}" not in agents]
    if faltam:
        ruins.append(f"AGENTS.md sem {faltam}")
    check("skills e regras iguais no Codex, no Copilot e no Claude Code", not ruins and fontes,
          "; ".join(ruins[:3]) if ruins else f"{len(fontes)} skill(s) nas três portas, {len(REGRAS_COPILOT)} regras no Copilot")

    print(f"\n{'documentação ok' if not falhas else str(len(falhas)) + ' checagem(ns) falharam'}")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()

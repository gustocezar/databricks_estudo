#!/usr/bin/env python3
"""Outcome Brief do relatório noturno: o fecho que separa o que foi provado do que foi só relatado.

  python3 noturno/brief.py validar noturno/noites/AAAA-MM-DD.md   confere o bloco de um relatório
  python3 noturno/brief.py validar -                              confere o bloco lido da entrada padrão
  python3 noturno/brief.py testar                                 casos sem rede (CI)

O bloco segue o contrato do Outcome Brief (skill outcome-brief do brief-spec), entre `<!-- briefspec:outcome:v1 -->`
e `<!-- /briefspec -->`, com os campos nesta ordem: Status, Outcome, Human action, Proof, Gaps, Next, Open.
Cada prova começa por `[base/resultado]` e diz onde conferir (comando, caminho, URL ou commit):
  - direct: o agente rodou nesta rodada e viu a saída (comando, commit, CI do próprio commit);
  - derived: inferido de uma prova direta, com a inferência escrita;
  - reported: dito por outra fonte que o agente não conferiu (relatório, CI de outro commit, tabela de outro job).
O validador não depende do CLI brief-spec, que o CI do GitHub não tem; as regras são as do contrato.
Vale para os relatórios a partir de DESDE; os anteriores ficam como estão (são evidência).
"""
import pathlib
import re
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
NOITES = RAIZ / "noturno" / "noites"
DESDE = "2026-12-16"          # primeira noite em que o bloco é obrigatório
ABRE, FECHA = "<!-- briefspec:outcome:v1 -->", "<!-- /briefspec -->"
CAMPOS = ["Status", "Outcome", "Human action", "Proof", "Gaps", "Next", "Open"]
STATUS = {"DONE", "REVIEW", "DECIDE", "BLOCKED", "FAILED"}
PROVA = re.compile(r"^- \[(direct|derived|reported)/(pass|fail|info)\] \S")
NENHUM = {"none", "nenhum", "nenhuma"}
# onde conferir a prova: `comando`, URL, caminho com / ou extensão, ou commit (7 a 40 hex)
LOCAL = re.compile(r"`[^`]+`|https?://|\b[\w.-]+/[\w./-]+|\b\w+\.(md|py|json|yml|yaml|sql)\b|\b[0-9a-f]{7,40}\b")


def _bloco(texto):
    if ABRE not in texto:
        return None
    resto = texto.split(ABRE, 1)[1]
    return resto.split(FECHA, 1)[0] if FECHA in resto else None


def _campos(bloco):
    """{campo: [linhas]} na ordem em que aparecem; o valor de uma linha só fica como primeiro item."""
    ordem, val, atual = [], {}, None
    for linha in bloco.splitlines():
        m = re.match(r"^(Status|Outcome|Human action|Proof|Gaps|Next|Open):\s*(.*)$", linha)
        if m:
            atual = m.group(1)
            ordem.append(atual)
            val[atual] = [m.group(2).strip()] if m.group(2).strip() else []
        elif atual and linha.strip():
            val[atual].append(linha.strip())
    return ordem, val


def _vazio(itens):
    txt = [re.sub(r"^- ", "", i).strip().rstrip(".").lower() for i in itens]
    return not txt or all(t in NENHUM for t in txt)


def validar(texto):
    """Lista de erros (vazia = ok)."""
    b = _bloco(texto)
    if b is None:
        return [f"sem o bloco {ABRE} ... {FECHA}"]
    ordem, v = _campos(b)
    erros = []
    if ordem != CAMPOS:
        erros.append(f"campos fora da ordem ou faltando: {ordem} (esperado {CAMPOS})")
        return erros
    st = (v["Status"] or [""])[0]
    if st not in STATUS:
        erros.append(f"Status '{st}' fora de {sorted(STATUS)}")
    if _vazio(v["Outcome"]):
        erros.append("Outcome vazio")
    provas = v["Proof"]
    if not 1 <= len(provas) <= 5:
        erros.append(f"Proof com {len(provas)} itens (de 1 a 5)")
    ruins = [p for p in provas if not PROVA.match(p)]
    if ruins:
        erros.append(f"prova sem [direct|derived|reported/pass|fail|info]: {ruins[0][:60]}")
    sem_local = [p for p in provas if PROVA.match(p) and not LOCAL.search(p.split("]", 1)[1])]
    if sem_local:
        erros.append(f"prova sem onde conferir (comando, caminho, URL ou commit): {sem_local[0][:60]}")
    acao = _vazio(v["Human action"])
    gaps = _vazio(v["Gaps"])
    if st == "DONE":
        if not acao:
            erros.append("DONE com ação do dono pendente")
        if not gaps:
            erros.append("DONE com lacunas")
        if any("/fail]" in p for p in provas):
            erros.append("DONE com prova que falhou")
        if not any(p.startswith("- [direct/pass]") for p in provas):
            erros.append("DONE sem nenhuma prova direta que passou")
    if st in {"REVIEW", "DECIDE", "BLOCKED"} and acao:
        erros.append(f"{st} sem ação do dono")
    if st in {"BLOCKED", "FAILED"}:
        if gaps:
            erros.append(f"{st} sem lacuna")
        if _vazio(v["Next"]):
            erros.append(f"{st} sem próximo passo")
    if st == "DECIDE" and _vazio(v["Open"]):
        erros.append("DECIDE sem decisão em aberto")
    for c in ("Next", "Open"):
        if len([i for i in v[c] if i.startswith("- ")]) > 3:
            erros.append(f"{c} com mais de 3 itens")
    return erros


def relatorios():
    """Relatórios noturnos (AAAA-MM-DD.md) a partir de DESDE."""
    return sorted(p for p in NOITES.glob("????-??-??.md") if p.stem >= DESDE)


def testar():
    bom = f"""# Noite
{ABRE}
## Outcome Brief

Status: REVIEW
Outcome: 2 itens feitos e 1 bloqueado.
Human action: Ler a decisão C50.

Proof:
- [direct/pass] `python3 governanca/paineis.py testar` → 58/58
- [reported/info] `gh run view` do commit 89cce1f → success

Gaps:
- O CI do último commit não terminou na janela.

Next:
- Rodar a conferência da manhã.

Open:
- None
{FECHA}
"""
    casos = [("bloco bom passa", validar(bom) == [])]
    casos.append(("sem bloco falha", validar("# Noite\nnada") != []))
    casos.append(("campo fora da ordem falha", validar(bom.replace("Gaps:", "Xgaps:")) != []))
    casos.append(("prova sem base falha", any("prova sem" in e for e in validar(bom.replace("[reported/info]", "[visto]")))))
    casos.append(("prova sem onde conferir falha", any("onde conferir" in e for e in validar(
        bom.replace("`gh run view` do commit 89cce1f", "CI de ontem")))))
    casos.append(("status inventado falha", any("Status" in e for e in validar(bom.replace("Status: REVIEW", "Status: OK")))))
    done = bom.replace("Status: REVIEW", "Status: DONE").replace("Human action: Ler a decisão C50.", "Human action: None")
    casos.append(("DONE com lacuna falha", any("DONE com lacunas" in e for e in validar(done))))
    done_ok = done.replace("- O CI do último commit não terminou na janela.", "- None")
    casos.append(("DONE sem ação nem lacuna passa", validar(done_ok) == []))
    casos.append(("DONE só com prova relatada falha", any("prova direta" in e for e in validar(
        done_ok.replace("- [direct/pass] `python3 governanca/paineis.py testar` → 58/58\n", "")))))
    casos.append(("DONE com prova que falhou falha", any("falhou" in e for e in validar(
        done_ok.replace("[reported/info]", "[direct/fail]")))))
    casos.append(("REVIEW sem ação do dono falha", any("sem ação" in e for e in validar(
        bom.replace("Human action: Ler a decisão C50.", "Human action: None")))))
    blk = bom.replace("Status: REVIEW", "Status: BLOCKED").replace("- Rodar a conferência da manhã.", "- None")
    casos.append(("BLOCKED sem próximo passo falha", any("próximo passo" in e for e in validar(blk))))
    casos.append(("DECIDE sem decisão em aberto falha", any("DECIDE" in e for e in validar(bom.replace("Status: REVIEW", "Status: DECIDE")))))
    seis = "\n".join(f"- [direct/pass] `cmd{i}` → ok" for i in range(6))
    casos.append(("mais de 5 provas falha", any("Proof com 6" in e for e in validar(
        bom.replace("- [direct/pass] `python3 governanca/paineis.py testar` → 58/58\n- [reported/info] `gh run view` do commit 89cce1f → success", seis)))))
    casos.append(("bloco sem o fecho falha", validar(bom.replace(FECHA, "")) != []))
    trocado = bom.replace("Outcome: 2 itens feitos e 1 bloqueado.\nHuman action: Ler a decisão C50.",
                          "Human action: Ler a decisão C50.\nOutcome: 2 itens feitos e 1 bloqueado.")
    casos.append(("campos trocados de lugar falham", any("fora da ordem" in e for e in validar(trocado))))
    casos.append(("Outcome vazio falha", any("Outcome vazio" in e for e in validar(
        bom.replace("Outcome: 2 itens feitos e 1 bloqueado.", "Outcome:")))))
    sem = re.sub(r"Proof:\n(- .*\n)+", "Proof:\n", bom)
    casos.append(("nenhuma prova falha", any("Proof com 0" in e for e in validar(sem))))
    casos.append(("DONE com ação do dono falha", any("DONE com ação" in e for e in validar(
        done_ok.replace("Human action: None", "Human action: Aprovar o deploy")))))
    casos.append(("BLOCKED sem lacuna falha", any("BLOCKED sem lacuna" in e for e in validar(
        bom.replace("Status: REVIEW", "Status: BLOCKED").replace("- O CI do último commit não terminou na janela.", "- None")))))
    casos.append(("mais de 3 itens em Next falha", any("Next com mais de 3" in e for e in validar(
        bom.replace("- Rodar a conferência da manhã.", "- a\n- b\n- c\n- d")))))
    import subprocess
    import tempfile
    global NOITES
    reais = NOITES
    with tempfile.TemporaryDirectory() as tmp:
        NOITES = pathlib.Path(tmp)
        for dia in ("2026-12-15", DESDE, "2026-12-17"):
            (NOITES / f"{dia}.md").write_text("x", encoding="utf-8")
        casos.append(("a conferência pega as noites a partir de DESDE, com a própria, e deixa as anteriores",
                      [p.stem for p in relatorios()] == [DESDE, "2026-12-17"]))
    NOITES = reais

    def saida(texto):
        return subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve()), "validar", "-"], input=texto,
                              capture_output=True, text=True, encoding="utf-8").returncode
    casos.append(("o comando validar sai com 1 no bloco ruim e com 0 no bom", saida("# Noite") == 1 and saida(bom) == 0))
    falhas = 0
    for nome, ok in casos:
        print(f"{'ok   ' if ok else 'FALHA'} {nome}")
        falhas += not ok
    print(f"{len(casos) - falhas}/{len(casos)} testes passaram")
    return falhas == 0


if __name__ == "__main__":
    acao = sys.argv[1] if len(sys.argv) > 1 else "testar"
    if acao == "testar":
        sys.exit(0 if testar() else 1)
    elif acao == "validar" and len(sys.argv) > 2:
        alvo = sys.argv[2]
        erros = validar(sys.stdin.read() if alvo == "-" else pathlib.Path(alvo).read_text(encoding="utf-8"))
        print("\n".join(erros) if erros else "Outcome Brief ok")
        sys.exit(1 if erros else 0)
    else:
        sys.exit(__doc__)

#!/usr/bin/env python3
"""As três portas das skills: uma fonte, cópias geradas para cada harness.

  python3 governanca/portas.py gerar    escreve as cópias do Copilot e do Claude Code a partir da fonte
  python3 governanca/portas.py checar   falha se alguma cópia difere da fonte, se há skill só numa cópia ou se o cabeçalho de
                                        uma skill não abre como YAML (o Copilot deixa de carregar a skill, L161), ou se o
                                        AGENTS.md está grande demais ou com a segurança no fim (CI)
  python3 governanca/portas.py testar   casos sem rede, numa pasta temporária (CI)

A fonte é `.agents/skills/<nome>/`, a porta aberta de Agent Skills que o Codex lê. O Copilot lê `.github/skills/` e o
Claude Code, `.claude/skills/` (caminhos dos instaladores do whyloom e do delivery-graph; análise em
referencias/fabrica_agentica/ANALISE.md, seção 4.1). As cópias são completas, e não ponteiros: nenhum agente precisa
seguir um link para achar o conteúdo, e as três pastas têm a mesma profundidade, então os links relativos continuam
valendo. Cada SKILL.md copiado ganha, logo depois do frontmatter, a marca GERADO; não edite a cópia.
"""
import pathlib
import shutil
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parent.parent
FONTE = ".agents/skills"
COPIAS = {"copilot": ".github/skills", "claude": ".claude/skills"}
AGENTS_MAX = 20_000          # bytes. O Codex corta em 32 KiB, e o Copilot recusou ler 42 KB ("too large", 19/12/2026); a folga é de propósito
SEGURANCA = "## Segurança e limites"
GERADO = "<!-- GERADO por governanca/portas.py a partir de {fonte}. Não edite: mude a fonte e rode `python3 governanca/portas.py gerar`. -->"


def _marcar(texto, origem):
    """Põe a marca GERADO logo depois do frontmatter (o frontmatter precisa continuar na primeira linha)."""
    marca = GERADO.format(fonte=origem)
    partes = texto.split("---", 2)
    if texto.startswith("---") and len(partes) == 3:
        return f"---{partes[1]}---\n{marca}\n{partes[2].lstrip(chr(10))}"
    return f"{marca}\n{texto}"


def esperado(raiz=RAIZ):
    """{caminho relativo da cópia: bytes esperados}, para todas as portas."""
    saida = {}
    fonte = raiz / FONTE
    for skill in sorted(p for p in fonte.iterdir() if p.is_dir()) if fonte.exists() else []:
        for arq in sorted(a for a in skill.rglob("*") if a.is_file()):
            rel = arq.relative_to(fonte).as_posix()   # no Windows, a barra invertida não bate com a fonte
            dado = arq.read_bytes()
            if arq.name == "SKILL.md":
                dado = _marcar(dado.decode("utf-8"), f"{FONTE}/{rel}").encode("utf-8")
            for destino in COPIAS.values():
                saida[f"{destino}/{rel}"] = dado
    return saida


def _atuais(raiz):
    return {a.relative_to(raiz).as_posix(): a for d in COPIAS.values() if (raiz / d).exists()
            for a in sorted((raiz / d).rglob("*")) if a.is_file() and a.name != ".DS_Store"}


def cabecalhos(raiz=RAIZ):
    """Skills da fonte que o harness não carregaria: cabeçalho que não é YAML, ou sem nome e descrição em texto (L161)."""
    import yaml
    ruins = []
    for arq in sorted((raiz / FONTE).glob("*/SKILL.md")):
        partes = arq.read_text(encoding="utf-8").split("---", 2)
        try:
            d = yaml.safe_load(partes[1]) if len(partes) == 3 and not partes[0].strip() else None
        except yaml.YAMLError as e:
            ruins.append(f"{FONTE}/{arq.parent.name}/SKILL.md: o cabeçalho não abre como YAML ({str(e).splitlines()[0]}); "
                         "ponha aspas no valor que tem dois-pontos")
            continue
        if not isinstance(d, dict) or not all(isinstance(d.get(c), str) and d[c].strip() for c in ("name", "description")):
            ruins.append(f"{FONTE}/{arq.parent.name}/SKILL.md: cabeçalho sem name e description em texto")
        elif d.get("name") != arq.parent.name or len(d.get("description") or "") > 1024:
            ruins.append(f"{FONTE}/{arq.parent.name}/SKILL.md: name diferente da pasta, ou description com mais de 1024 caracteres")
        if d and "/fechar-entrega" not in partes[2] and arq.parent.name != "fechar-entrega":
            ruins.append(f"{FONTE}/{arq.parent.name}/SKILL.md: não manda fechar com a skill /fechar-entrega")
    return ruins


def instrucoes(raiz=RAIZ):
    """O AGENTS.md que o agente não leria inteiro, ou que deixa a segurança para o fim, onde o corte pega."""
    arq = raiz / "AGENTS.md"
    dado = arq.read_bytes() if arq.exists() else b""
    if not dado:
        return ["falta o AGENTS.md"]
    ruins = []
    if len(dado) > AGENTS_MAX:
        ruins.append(f"AGENTS.md com {len(dado)} bytes, acima de {AGENTS_MAX}: leve o detalhe para docs/ONDE_ESTA.md ou governanca/gerados.yml")
    onde = dado.find(SEGURANCA.encode("utf-8"))
    if onde < 0 or onde > len(dado) // 2:
        ruins.append(f"AGENTS.md sem '{SEGURANCA}' na primeira metade")
    return ruins


def checar(raiz=RAIZ):
    """Lista de problemas (vazia = as três portas iguais)."""
    esp, atu = esperado(raiz), _atuais(raiz)
    if not esp:
        return [f"nenhuma skill em {FONTE}/"]
    ruins = [f"falta {c} (rode portas.py gerar)" for c in esp if c not in atu]
    ruins += [f"{c} difere da fonte (rode portas.py gerar)" for c in esp if c in atu and atu[c].read_bytes() != esp[c]]
    ruins += [f"{c} não existe na fonte {FONTE}/" for c in atu if c not in esp]
    ruins += cabecalhos(raiz)
    ruins += instrucoes(raiz)
    return ruins


def gerar(raiz=RAIZ):
    esp = esperado(raiz)
    for c, a in _atuais(raiz).items():          # some com a cópia de skill que saiu da fonte
        if c not in esp:
            a.unlink()
    for d in COPIAS.values():
        for pasta in sorted((raiz / d).rglob("*"), reverse=True) if (raiz / d).exists() else []:
            if pasta.is_dir() and not any(pasta.iterdir()):
                pasta.rmdir()
    for c, dado in esp.items():
        alvo = raiz / c
        alvo.parent.mkdir(parents=True, exist_ok=True)
        if not alvo.exists() or alvo.read_bytes() != dado:
            alvo.write_bytes(dado)
    return len(esp)


def testar():
    casos = []
    with tempfile.TemporaryDirectory() as t:
        r = pathlib.Path(t)
        (r / "AGENTS.md").write_text(f"# A\n\n{SEGURANCA}\n\n" + "x" * 200, encoding="utf-8")
        casos.append(("sem fonte, checar falha", checar(r) != []))
        s = r / FONTE / "minha-skill"
        s.mkdir(parents=True)
        (s / "SKILL.md").write_text("---\nname: minha-skill\ndescription: x\n---\n\nCorpo com [link](../../../AGENTS.md). Feche com a /fechar-entrega.\n")
        (s / "references").mkdir()
        (s / "references" / "a.md").write_text("ref\n")
        casos.append(("fonte sem cópias, checar aponta o que falta", any("falta" in x for x in checar(r))))
        n = gerar(r)
        casos.append(("gerar escreve SKILL.md e referências nas 2 cópias", n == 4 and checar(r) == []))
        copia = (r / ".github/skills/minha-skill/SKILL.md").read_text()
        casos.append(("frontmatter continua na primeira linha da cópia", copia.startswith("---\nname: minha-skill")))
        casos.append(("cópia leva a marca GERADO com a fonte", "GERADO por governanca/portas.py a partir de .agents/skills/minha-skill/SKILL.md" in copia))
        casos.append(("link relativo igual na cópia (mesma profundidade)", "](../../../AGENTS.md)" in copia))
        (r / ".claude/skills/minha-skill/SKILL.md").write_text(copia + "editado à mão\n")
        casos.append(("cópia editada à mão é pega", any("difere" in x for x in checar(r))))
        (r / ".github/skills/so-copilot").mkdir()
        (r / ".github/skills/so-copilot/SKILL.md").write_text("---\nname: so-copilot\n---\n")
        casos.append(("skill só numa cópia é pega", any("so-copilot" in x for x in checar(r))))
        gerar(r)
        casos.append(("gerar de novo corrige tudo e é idempotente", checar(r) == [] and gerar(r) == 4 and checar(r) == []))
        casos.append(("skill que só existia na cópia some", not (r / ".github/skills/so-copilot").exists()))
        bom = (s / "SKILL.md").read_text()
        for nome, cab, espera in (
                ("cabeçalho com dois-pontos soltos é pego (L161)", "name: minha-skill\ndescription: x\nargument-hint: apelido (ex.: a) ou nada", "não abre como YAML"),
                ("cabeçalho sem descrição é pego", "name: minha-skill", "sem name e description"),
                ("nome diferente da pasta é pego", "name: outra\ndescription: x", "name diferente"),
                ("descrição com mais de 1024 caracteres é pega", "name: minha-skill\ndescription: " + "x" * 1025, "1024")):
            (s / "SKILL.md").write_text(f"---\n{cab}\n---\n\nCorpo.\n")
            gerar(r)
            casos.append((nome, any(espera in x for x in checar(r))))
        (s / "SKILL.md").write_text(bom)
        gerar(r)
        casos.append(("com o cabeçalho bom de volta, checar passa", checar(r) == []))
        (s / "SKILL.md").write_text(bom.replace("/fechar-entrega", "calma"))
        gerar(r)
        casos.append(("skill que não manda fechar com a /fechar-entrega é pega", any("não manda fechar" in x for x in checar(r))))
        (s / "SKILL.md").write_text(bom)
        gerar(r)
        ag, curto = r / "AGENTS.md", (r / "AGENTS.md").read_text(encoding="utf-8")
        for nome, texto, espera in (
                ("AGENTS.md grande demais é pego", curto + "x" * AGENTS_MAX, "acima de"),
                ("o tamanho conta em bytes, não em letras", curto + "ã" * (AGENTS_MAX // 2), "acima de"),
                ("segurança no fim do AGENTS.md é pega", "# A\n" + "x" * 300 + f"\n{SEGURANCA}\n", "primeira metade"),
                ("AGENTS.md sem a seção de segurança é pego", "# A\n" + "x" * 300, "primeira metade"),
                ("AGENTS.md vazio é pego", "", "falta o AGENTS.md")):
            ag.write_text(texto, encoding="utf-8")
            casos.append((nome, any(espera in x for x in checar(r))))
        ag.write_text(curto, encoding="utf-8")
        shutil.rmtree(s)
        gerar(r)
        casos.append(("skill removida da fonte some das cópias", not (r / ".claude/skills/minha-skill").exists()))
    skill = (RAIZ / FONTE / "aplicar-base-bruta" / "SKILL.md").read_text(encoding="utf-8")
    casos.append(("a skill da base manda rodar a fábrica antes do G0 (L162)", 0 < skill.find("fabrica.py status --pasta") < skill.find("comece pelo G0")))
    falhas = 0
    for nome, ok in casos:
        print(f"{'ok   ' if ok else 'FALHA'} {nome}")
        falhas += not ok
    print(f"{len(casos) - falhas}/{len(casos)} testes passaram")
    return falhas == 0


if __name__ == "__main__":
    acao = sys.argv[1] if len(sys.argv) > 1 else "checar"
    if acao == "gerar":
        print(f"{gerar()} arquivo(s) nas portas {', '.join(COPIAS.values())}")
    elif acao == "checar":
        ruins = checar()
        print("\n".join(ruins) if ruins else f"portas ok: {FONTE} = {' = '.join(COPIAS.values())}")
        sys.exit(1 if ruins else 0)
    elif acao == "testar":
        sys.exit(0 if testar() else 1)
    else:
        sys.exit(__doc__)

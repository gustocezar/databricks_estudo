#!/usr/bin/env python3
"""As três portas das skills: uma fonte, cópias geradas para cada harness.

  python3 governanca/portas.py gerar    escreve as cópias do Copilot e do Claude Code a partir da fonte
  python3 governanca/portas.py checar   falha se alguma cópia difere da fonte ou se há skill só numa cópia (CI)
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
            rel = arq.relative_to(fonte)
            dado = arq.read_bytes()
            if arq.name == "SKILL.md":
                dado = _marcar(dado.decode("utf-8"), f"{FONTE}/{rel}").encode("utf-8")
            for destino in COPIAS.values():
                saida[f"{destino}/{rel}"] = dado
    return saida


def _atuais(raiz):
    return {str(a.relative_to(raiz)): a for d in COPIAS.values() if (raiz / d).exists()
            for a in sorted((raiz / d).rglob("*")) if a.is_file() and a.name != ".DS_Store"}


def checar(raiz=RAIZ):
    """Lista de problemas (vazia = as três portas iguais)."""
    esp, atu = esperado(raiz), _atuais(raiz)
    if not esp:
        return [f"nenhuma skill em {FONTE}/"]
    ruins = [f"falta {c} (rode portas.py gerar)" for c in esp if c not in atu]
    ruins += [f"{c} difere da fonte (rode portas.py gerar)" for c in esp if c in atu and atu[c].read_bytes() != esp[c]]
    ruins += [f"{c} não existe na fonte {FONTE}/" for c in atu if c not in esp]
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
        casos.append(("sem fonte, checar falha", checar(r) != []))
        s = r / FONTE / "minha-skill"
        s.mkdir(parents=True)
        (s / "SKILL.md").write_text("---\nname: minha-skill\ndescription: x\n---\n\nCorpo com [link](../../../AGENTS.md).\n")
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
        shutil.rmtree(s)
        gerar(r)
        casos.append(("skill removida da fonte some das cópias", not (r / ".claude/skills/minha-skill").exists()))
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

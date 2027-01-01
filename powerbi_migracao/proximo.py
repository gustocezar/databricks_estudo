"""Em que etapa está cada relatório migrado, o que falta e qual é o próximo comando. Só lê a pasta: sem rede, sem Databricks e sem cota.

Uso: python3 powerbi_migracao/migrar.py proximo [<apelido>]      python3 powerbi_migracao/proximo.py testar
O estado sai dos arquivos que cada etapa grava, e nunca do que o agente diz que fez.
"""
from __future__ import annotations

import csv
import hashlib
import json
import pathlib
import re
import sys

AQUI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent / "governanca")]
# o que muda o relatório lido: mudou um destes, a leitura antiga não tem o que a versão nova sabe fazer
PROGRAMA = ("leitor.py", "visoes.py", "dax.py", "desenho.py", "aparencia.py", "escopo.py", "tela.py", "motor.js", "motor.css", "react_modelo/PainelMigrado.tsx")
FEITO, FALTA, DEPOIS = "feito", "falta", "depois"
AGENTE, DONO = "agente", "a pessoa"
COTA = " (usa o warehouse: peça o sim antes)"


def versao() -> str:
    """A impressão digital do programa que lê e desenha. A quebra de linha do Windows não conta como mudança."""
    return hashlib.sha256(b"\0".join((AQUI / f).read_bytes().replace(b"\r\n", b"\n") for f in PROGRAMA)).hexdigest()[:12]


def _json(f: pathlib.Path):
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _em_branco(f: pathlib.Path) -> tuple[int, int]:
    """(linhas sem o número do Power BI, total)"""
    if not f.exists():
        return 0, 0
    with f.open(encoding="utf-8-sig", newline="") as a:
        ls = list(csv.DictReader(a, delimiter=";"))
    return sum(not (r.get("power_bi") or "").strip() for r in ls), len(ls)


def _aceito(pasta, resumo) -> bool:
    """O aceite vale para o relatório e a comparação que a pessoa viu, como na tela guiada."""
    a, h = _json(pasta / "aceite.json"), pasta / "html" / "relatorio.html"
    return bool(a and h.exists() and a.get("quando") == resumo.get("quando") and a.get("rodada") == resumo.get("rodada") and a.get("selo") == hashlib.sha256(h.read_bytes()).hexdigest())


def passos(pasta: pathlib.Path) -> list[dict]:
    """As etapas, na ordem. A primeira em falta é a da vez; as seguintes esperam por ela."""
    n, c = pasta.name, "python3 powerbi_migracao/migrar.py "
    origem, plano, inv, cat = (_json(pasta / f) or {} for f in ("origem.json", "plano.json", "inventario.json", "catalogo_uc.json"))
    h = (_json(pasta / "homologacao.json") or {}).get("resumo") or {}
    pend = [f for f in plano.get("fidelidade", []) if f.get("estado") == "pendente"]
    fontes = ((_json(pasta / "assessment.json") or {}).get("fontes no Databricks") or {}).get("conectores") or {}
    link = bool((inv.get("api") or {}).get("modelo"))
    branco, linhas = _em_branco(pasta / "CONFERENCIA.csv")
    planilha, hom, lay = pasta / "CONFERENCIA.csv", pasta / "homologacao.json", pasta / "LAYOUT.md"
    velha = hom.exists() and planilha.exists() and not link and planilha.stat().st_mtime > hom.stat().st_mtime
    out = []

    def passo(nome, ok, quem, falta, comando=""):
        out.append({"nome": nome, "ok": bool(ok), "quem": quem, "falta": falta, "comando": comando})
    passo("leitura com a versão atual do projeto", plano and origem.get("programa") == versao(), AGENTE,
          "o relatório foi lido por outra versão: releia, e as respostas de decisoes.yml e escopo.yml continuam", c + f'tudo "<arquivo ou link: veja origem.json>" --nome {n}')
    passo("modelo semântico", not (pasta / "O_QUE_PEDIR.md").exists(), DONO, "falta o modelo: a lista está em O_QUE_PEDIR.md", c + f'tudo "<arquivo>" --modelo "<modelo>" --nome {n}')
    passo("ligação com o Unity Catalog", cat or not fontes.get("Databricks"), AGENTE, "falta conferir se as tabelas existem no catálogo (só API)", c + f"linhagem {n} --perfil <perfil>")
    passo("pendências resolvidas", not pend, AGENTE, f"{len(pend)} item(ns) em PENDENCIAS.md: responda em decisoes.yml, ou a pessoa tira do escopo", c + f'tudo "<arquivo ou link>" --nome {n}')
    dados = _json(pasta / "dados.json") or {}
    passo("números do Databricks", dados and not dados.get("ficticio"), DONO, "falta consultar" + COTA, c + f"consultar {n} --perfil <perfil> --warehouse <id>")
    passo("recortes por filtro e mês", (pasta / "recortes.json").exists(), DONO, "faltam os recortes" + COTA, c + f"recortes {n} --perfil <perfil> --warehouse <id>")
    passo("números do Power BI", link or linhas and not branco, DONO, f"{branco} de {linhas} linhas de CONFERENCIA.csv sem o valor lido no Power BI: só a pessoa preenche" if linhas else "a planilha CONFERENCIA.csv sai depois da consulta")
    passo("layout", lay.exists() and lay.stat().st_mtime >= (pasta / "plano.json").stat().st_mtime, AGENTE, "falta conferir a aparência (sem warehouse)", c + f'layout {n} --original "<exportação>.pptx"')
    p = h.get("parecer")
    passo("homologação", p and p.startswith("HOMOLOGADO") and not velha, AGENTE,
          "a planilha mudou depois da última homologação" if velha else "falta homologar" if not p else f"parecer {p}: siga a seção \"Por que não bate\" do HOMOLOGACAO.md", c + f"homologar {n} --perfil <perfil>")
    passo("aceite", _aceito(pasta, h), DONO, "a pessoa lê o HOMOLOGACAO.md e aprova na tela guiada", "python3 paineis_html/estudio.py servir")
    vez = next((i for i, x in enumerate(out) if not x["ok"]), len(out))
    for i, x in enumerate(out):
        x["estado"] = FEITO if x["ok"] else FALTA if i == vez else DEPOIS
    return out


def texto(pasta: pathlib.Path) -> tuple[str, bool]:
    ps = passos(pasta)
    vez = next((x for x in ps if x["estado"] == FALTA), None)
    o = [f"{pasta.name}: {sum(x['ok'] for x in ps)} de {len(ps)} etapas"]
    o += [f"  [{'x' if x['ok'] else '>' if x is vez else ' '}] {x['nome']}" + ("" if x["ok"] else f": {x['falta']}") for x in ps]
    if vez:
        o += [f"  VEZ={vez['quem']}", "  NEXT=" + (vez["comando"] or vez["falta"])]
    else:
        o += ["  VEZ=" + DONO, f"  NEXT=publicar, se a pessoa pedir: python3 powerbi_migracao/migrar.py publicar {pasta.name} mostra o comando"]
    return "\n".join(o), vez is None


def rodar(saida: pathlib.Path, apelido: str | None = None) -> int:
    """Sai com 0 só quando todos os relatórios olhados completaram as etapas."""
    pastas = sorted(p for p in saida.iterdir() if (p / "plano.json").exists() and (not apelido or p.name == apelido)) if saida.exists() else []
    if not pastas:
        print(f"não achei {apelido}" if apelido else "nenhum relatório lido ainda", "\nNEXT=python3 powerbi_migracao/migrar.py tudo \"<arquivo ou link>\" --nome <apelido>", sep="")
        return 1
    r = [texto(p) for p in pastas]
    print("\n\n".join(t for t, _ in r))
    print(f"\n{sum(f for _, f in r)} de {len(r)} relatório(s) com todas as etapas feitas")
    return 0 if all(f for _, f in r) else 1


def testar() -> list[str]:
    import contextlib
    import io
    import os
    import tempfile
    falhas, feitos = [], []

    def ok(nome, x):
        feitos.append(nome)
        if not x:
            falhas.append("próximo: " + nome)
    with tempfile.TemporaryDirectory() as tmp:
        raiz = pathlib.Path(tmp)
        p = raiz / "relatorio_a"
        (p / "html").mkdir(parents=True)

        def poe(f, d, quando=1000):
            (p / f).write_text(d if isinstance(d, str) else json.dumps(d), encoding="utf-8")
            os.utime(p / f, (quando, quando))

        def vez():
            x = next((x for x in passos(p) if x["estado"] == FALTA), None)
            return x and x["nome"]
        planilha = "pagina;visual;valor;databricks;power_bi;filtros\nA;B;V;1;%s;\n"
        poe("plano.json", {"fidelidade": [{"estado": "pendente"}, {"estado": "igual"}]})
        poe("inventario.json", {})
        poe("assessment.json", {"fontes no Databricks": {"conectores": {"Databricks": 2}}})
        poe("html/relatorio.html", "x")
        poe("origem.json", {"origem": "a.pbit"})
        usa = {m for m in re.findall(r"^(?:import|from) (\w+)", (AQUI / "desenho.py").read_text(encoding="utf-8"), re.M) if (AQUI / f"{m}.py").exists()}
        ok("o que desenha o relatório e monta os filtros conta na versão", usa and not {"tela.py", *(f"{m}.py" for m in usa)} - set(PROGRAMA))
        ok("leitura sem versão, ou de outra versão, volta para o começo", vez() == "leitura com a versão atual do projeto")
        poe("origem.json", {"origem": "a.pbit", "programa": versao()})
        poe("O_QUE_PEDIR.md", "x")
        ok("sem o modelo, a vez é da pessoa", vez() == "modelo semântico")
        (p / "O_QUE_PEDIR.md").unlink()
        ok("tabela do Databricks sem conferir no catálogo", vez() == "ligação com o Unity Catalog")
        poe("catalogo_uc.json", {"objetos": {"a": 1}})
        ok("pendência aberta segura a consulta", vez() == "pendências resolvidas")
        poe("plano.json", {"fidelidade": [{"estado": "igual"}]})
        poe("dados.json", {"ficticio": True, "datasets": {}})
        ok("dado fictício não conta como número do Databricks", vez() == "números do Databricks")
        poe("dados.json", {"datasets": {}})
        ok("depois da consulta, os recortes", vez() == "recortes por filtro e mês")
        poe("recortes.json", {"recortes": []})
        poe("CONFERENCIA.csv", planilha % "")
        ok("linha em branco na planilha espera a pessoa", vez() == "números do Power BI")
        poe("inventario.json", {"api": {"modelo": "m"}})
        ok("pelo link, a planilha não é precisa", vez() == "layout")
        poe("inventario.json", {})
        poe("CONFERENCIA.csv", planilha % "1")
        poe("LAYOUT.md", "x", 900)
        ok("layout de uma leitura anterior não vale", vez() == "layout")
        poe("LAYOUT.md", "x", 1100)
        resumo = {"parecer": "REPROVADO", "quando": "q", "rodada": 1}
        poe("homologacao.json", {"resumo": resumo}, 1200)
        ok("parecer reprovado não passa", vez() == "homologação")
        resumo["parecer"] = "HOMOLOGADO"
        poe("homologacao.json", {"resumo": resumo}, 1200)
        poe("CONFERENCIA.csv", planilha % "2", 1300)
        ok("planilha mudada depois da homologação pede outra", vez() == "homologação")
        poe("CONFERENCIA.csv", planilha % "1", 1100)
        ok("homologado ainda espera o aceite da pessoa", vez() == "aceite")
        selo = hashlib.sha256((p / "html/relatorio.html").read_bytes()).hexdigest()
        poe("aceite.json", {"quando": "q", "rodada": 1, "selo": "outro"})
        ok("aceite de outro relatório não vale", vez() == "aceite")

        def sai(apelido=None):
            with contextlib.redirect_stdout(io.StringIO()) as s:
                r = rodar(raiz, apelido)
            return r, s.getvalue()
        r, s = sai()
        ok("o comando sai com 1 enquanto falta algo, e diz de quem é a vez", r == 1 and "VEZ=a pessoa" in s and "NEXT=python3 paineis_html/estudio.py servir" in s)
        poe("aceite.json", {"quando": "q", "rodada": 1, "selo": selo})
        r, s = sai("relatorio_a")
        ok("com tudo feito, sai com 0 e só publica se a pessoa pedir", r == 0 and vez() is None and "se a pessoa pedir" in s)
        ok("apelido que não existe sai com 1", sai("outro")[0] == 1)
    print(f"próximo: {len(feitos) - len(falhas)}/{len(feitos)}")
    return falhas


if __name__ == "__main__":
    ruins = testar()
    print("\n".join(f"FALHA {x}" for x in ruins))
    sys.exit(bool(ruins))

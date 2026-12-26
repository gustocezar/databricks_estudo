"""Uma pasta com vários relatórios do Power BI: acha os arquivos, junta as versões do mesmo relatório (o .pbix com dados,
o .pbix só do relatório, o .pbit sem dados, o .pbip ou a pasta do projeto), confere se as versões são iguais, escolhe a
melhor fonte e roda a migração em cada um. Tudo fica no `LOTE.md` e na observabilidade do lote.

Ordem de preferência da fonte, quando as versões são iguais: .pbip ou pasta do projeto (texto completo, com descrições),
.pbit (a estrutura, sem dados, sem biblioteca extra) e .pbix (precisa da pbixray para o modelo). O relatório sem modelo
(ligado a um modelo publicado) pega o modelo de outra versão do mesmo grupo. Quando as versões diferem, nada se escolhe
às cegas: o lote usa a versão mais recente e o LOTE.md diz o que difere, para o dono confirmar. Entrega em .zip, solta na
pasta ou apontada direto, é aberta antes (`pacote.py`)."""
from __future__ import annotations

import collections
import hashlib
import json
import pathlib
import re
import unicodedata
import zipfile

import desenho as Q
import leitor
import pacote
import pedido

FORMATOS = {".pbip": 0, "pasta": 0, ".pbit": 1, ".pbix": 2}
FORA = {".pbids": "arquivo de conexão do Power BI: não tem relatório", ".rdl": "relatório paginado: a migração cobre o relatório interativo",
        ".pbiviz": "visual personalizado: não é relatório", ".pbir": "parte de um projeto: aponte a pasta do projeto"}
FORA |= dict.fromkeys((".7z", ".rar"), "compactado que não abro: descompacte, ou mande em .zip")
NIVEIS = 2          # zip dentro de zip: até aqui
SUFIXOS = re.compile(r"[\s_.-]*(\(\d+\)|c[oó]pia|copy|final|v\d+|vers[aã]o\s*\d+|com\s*dados|sem\s*dados|modelo|template|\d{4}-\d{2}-\d{2}|\d{8})$", re.I)


def chave(nome: str) -> str:
    """O mesmo relatório em nomes parecidos: 'Vendas (1)', 'vendas_v2', 'Vendas - cópia' → 'vendas'."""
    s = re.sub(r"\.(Report|SemanticModel)$", "", nome)
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).lower().strip()
    while True:
        t = SUFIXOS.sub("", s).strip(" _.-")
        if t == s or not t:
            return s
        s = t


def rotulo(a: dict, pasta: pathlib.Path) -> str:
    """O caminho que a pessoa reconhece: o de dentro do zip leva o nome do zip na frente."""
    return a.get("rotulo") or a["caminho"].relative_to(pasta).as_posix()


def _no_zip(p: pathlib.Path, pasta: pathlib.Path, nivel: int) -> tuple[list[dict], list[dict]]:
    nome = p.relative_to(pasta).as_posix()
    if nivel >= NIVEIS:
        return [], [{"arquivo": nome, "motivo": "zip dentro de zip demais: descompacte e aponte a pasta"}]
    try:
        aberta = pacote.abrir(p)
    except (pacote.Recusado, OSError) as e:
        return [], [{"arquivo": nome, "motivo": str(e) if isinstance(e, pacote.Recusado) else f"não consegui abrir ({type(e).__name__})"}]
    achados, fora = descobrir(aberta, nivel + 1)
    if not achados and not fora:
        fora = [{"arquivo": "", "motivo": "o .zip não tem relatório do Power BI"}]
    return ([{**a, "rotulo": f"{nome}/{rotulo(a, aberta)}"} for a in achados],
            [{**f, "arquivo": f"{nome}/{f['arquivo']}".rstrip("/")} for f in fora])


def descobrir(pasta: pathlib.Path, nivel: int = 0) -> tuple[list[dict], list[dict]]:
    """(arquivos de relatório, o que ficou de fora e por quê). Não entra em .Report/.SemanticModel de um .pbip achado."""
    achados, fora, dentro = [], [], set()
    for p in sorted(x for x in pasta.rglob("*") if x.suffix.lower() == ".pbip" and x.is_file()):
        achados.append({"caminho": p, "formato": ".pbip"})
        try:
            dentro |= {(p.parent / a["report"]["path"]).resolve() for a in json.loads(p.read_text(encoding="utf-8-sig")).get("artifacts", []) if "report" in a}
        except (OSError, ValueError, KeyError, TypeError):
            pass
    for p in sorted(pasta.rglob("*")):
        if any(x.startswith(".") for x in p.relative_to(pasta).parts) or any(x.endswith((".Report", ".SemanticModel")) for x in p.relative_to(pasta).parts[:-1]):
            continue
        if p.is_dir() and p.name.endswith(".Report") and p.resolve() not in dentro:
            achados.append({"caminho": p, "formato": "pasta"})
        elif p.is_dir() and p.name.endswith(".SemanticModel"):
            achados.append({"caminho": p, "formato": "pasta", "so_modelo": True})
        elif p.is_file() and p.suffix.lower() in (".pbix", ".pbit"):
            achados.append({"caminho": p, "formato": p.suffix.lower()})
        elif p.is_file() and pacote.eh(p):
            a, f = _no_zip(p, pasta, nivel)
            achados += a
            fora += f
        elif p.is_file() and p.suffix.lower() in FORA:
            fora.append({"arquivo": p.relative_to(pasta).as_posix(), "motivo": FORA[p.suffix.lower()]})
    return achados, fora


def _com_dados(p: pathlib.Path) -> bool | None:
    if p.suffix.lower() == ".pbit":
        return False
    if p.suffix.lower() != ".pbix":
        return None
    try:
        with zipfile.ZipFile(p) as z:
            return "DataModel" in z.namelist()
    except zipfile.BadZipFile:
        return None


def ler_versao(a: dict) -> dict:
    """Lê uma versão; o erro vira nota, não para o lote."""
    p = a["caminho"]
    out = {**a, "com_dados": _com_dados(p), "mtime": p.stat().st_mtime}
    try:
        inv = leitor.ler(str(p))
        import assessment as A
        out.update(inv=inv, tem_modelo=bool(inv["modelo"]["tabelas"]), tem_relatorio=bool(inv["relatorio"]["paginas"]), assinatura=A.assinatura(inv),
                   medidas=sum(len(t["medidas"]) for t in inv["modelo"]["tabelas"].values()), visuais=sum(len(pg["visuais"]) for pg in inv["relatorio"]["paginas"]))
    except (leitor.Erro, ValueError, KeyError, OSError) as e:
        out.update(erro=str(e)[:300])
    return out


def escolher(versoes: list[dict]) -> dict:
    """Escolhe a fonte do relatório e a do modelo, e diz se as versões diferem e por quê."""
    lidas = [v for v in versoes if "erro" not in v]
    rels = [v for v in lidas if v["tem_relatorio"]]
    mods = [v for v in lidas if v["tem_modelo"]]
    if not rels:
        return {"ok": False, "motivo": "nenhuma versão abriu com o relatório: " + "; ".join(f"{v['caminho'].name}: {v.get('erro', 'só o modelo')}" for v in versoes)}
    difs = []
    for k in ("modelo", "relatorio"):
        grupo = mods if k == "modelo" else rels
        if len({v["assinatura"][k] for v in grupo}) > 1:
            difs.append(f"o {'modelo' if k == 'modelo' else 'relatório'} difere entre " + ", ".join(f"{v['caminho'].name} ({v['medidas']} medidas, {v['visuais']} visuais)" for v in grupo))
    ordem = (lambda v: -v["mtime"]) if difs else (lambda v: (FORMATOS[v["formato"]], -v["mtime"]))      # noqa: E731
    rel = sorted(rels, key=ordem)[0]
    mod = rel if rel["tem_modelo"] else (sorted(mods, key=ordem)[0] if mods else None)
    porque = ("as versões diferem: usei a mais recente; confirme com o dono" if difs else
              f"uma versão só, em {rel['formato']}" if len(lidas) == 1 and len(versoes) == 1 else f"versões iguais: {rel['formato']} é a fonte mais completa do grupo") + ("" if mod is rel else f"; o modelo vem de {mod['caminho'].name}" if mod else "; nenhuma versão tem o modelo")
    return {"ok": mod is not None, "relatorio": rel, "modelo": mod, "diferencas": difs, "porque": porque,
            "motivo": None if mod else "o relatório está ligado a um modelo publicado e nenhuma versão da pasta traz o modelo: veja O_QUE_PEDIR.md"}


def nomear(nome: str, chaves) -> dict[str, str]:
    """{relatório: apelido}. O apelido tem até 40 letras: quando dois ficam iguais, os dois ganham um código tirado do nome inteiro."""
    curto = {k: Q.apelido(f"{nome}_{k}") for k in chaves}
    vezes = collections.Counter(curto.values())
    out = {k: a if vezes[a] == 1 else f"{a[:33].rstrip('_')}_{hashlib.sha256(k.encode()).hexdigest()[:6]}" for k, a in curto.items()}
    if len(set(out.values())) != len(out):
        raise SystemExit("dois relatórios do lote ficaram com o mesmo apelido: renomeie um dos arquivos")
    return out


def processar(origem: str, nome: str, executar_tudo=None) -> tuple[list[dict], list[dict], list[dict], pathlib.Path]:
    """Lê a pasta inteira e grava o LOTE.md. Devolve (relatórios, arquivos achados, o que ficou fora, pasta de saída)."""
    import assessment as A
    import migrar as M
    entrada = pasta = pathlib.Path(origem).expanduser()
    if pasta.is_file() and pacote.eh(pasta):
        try:
            pasta = pacote.abrir(pasta)
        except pacote.Recusado as e:
            raise SystemExit(f"{entrada.name}: {e}") from None
    if not pasta.is_dir():
        raise SystemExit(f"{origem} não é uma pasta nem um .zip")
    achados, fora = descobrir(pasta)
    grupos: dict[str, list[dict]] = {}
    for a in achados:
        grupos.setdefault(chave(a["caminho"].name.rsplit(".", 1)[0] if a["formato"] != "pasta" else a["caminho"].name), []).append(a)
    for k in [k for k, ms in grupos.items() if all(a.get("so_modelo") for a in ms)]:      # modelo de mais de um relatório, ou sem relatório na pasta
        fora += [{"arquivo": rotulo(a, pasta), "motivo": "modelo semântico sem relatório de mesmo nome: cada relatório lê o modelo que o projeto dele aponta"} for a in grupos.pop(k)]
    tudo = executar_tudo or M.tudo
    linhas, apelidos, pedir, nomes = [], [], [], nomear(nome, grupos)
    for k, membros in sorted(grupos.items()):
        versoes = [ler_versao(a) for a in membros]
        e = escolher(versoes)
        ap = nomes[k]
        linha = {"relatorio": k, "apelido": ap, "versoes": [{"arquivo": rotulo(v, pasta), "formato": v["formato"], "com_dados": v["com_dados"],
                                                              "erro": v.get("erro"), "medidas": v.get("medidas"), "visuais": v.get("visuais")} for v in versoes],
                 "diferencas": e.get("diferencas", []), "porque": e.get("porque") or e["motivo"], "situacao": "não migrado"}
        if e["ok"]:
            try:
                rel, mod = e["relatorio"], e["modelo"]
                _, r = tudo(str(rel["caminho"]), ap, None if mod is rel else str(mod["caminho"]))
                linha.update(situacao="migrado", fonte=rotulo(rel, pasta), visuais=r["total"], pendentes=r["pendente"], recomendacao=r["recomendacao"])
                apelidos.append(ap)
            except (leitor.Erro, SystemExit, ValueError, KeyError) as x:
                linha.update(situacao="falhou", porque=str(x)[:300])
        elif e.get("relatorio"):
            linha.update(situacao="falta o modelo")
            rel = e["relatorio"]
            pedir.append({"nome": rotulo(rel, pasta), "inv": rel["inv"], "comando": M.pedido_comando(rel["caminho"], ap)})
        linhas.append(linha)
    destino = M.SAIDA / Q.apelido(f"_lote_{nome}", 60)
    M.grava(destino / "lote.json", json.dumps({"origem": entrada.name, "relatorios": linhas, "fora": fora}, ensure_ascii=False, indent=1) + "\n")
    M.grava(destino / "LOTE.md", documento(nome, linhas, fora))
    (destino / "O_QUE_PEDIR.md").unlink(missing_ok=True)
    if pedir:
        M.grava(destino / "O_QUE_PEDIR.md", pedido.documento(nome, pedir))
    A.observar(M.SAIDA, apelidos, destino) if apelidos else None
    return linhas, achados, fora, destino


def rodar(origem: str, nome: str, executar_tudo=None) -> int:
    import migrar as M
    linhas, achados, fora, destino = processar(origem, nome, executar_tudo)
    mig = sum(x["situacao"] == "migrado" for x in linhas)
    print(f"{len(achados)} arquivo(s) em {len(linhas)} relatório(s): {mig} migrado(s), {sum(bool(x['diferencas']) for x in linhas)} com versões diferentes, {len(fora)} fora")
    for x in linhas:
        print(f"- {x['apelido']}: {x['situacao']} · {len(x['versoes'])} versão(ões) · {x['porque']}")
    print(f"LOTE.md e observabilidade em {destino.relative_to(M.RAIZ)}")
    sem = sum(x["situacao"] == "falta o modelo" for x in linhas)
    if sem:
        print(f"{sem} relatório(s) sem o modelo: o que pedir está em O_QUE_PEDIR.md")
    print("NEXT=" + ("confirme com o dono a versão dos relatórios com versões diferentes" if any(x["diferencas"] for x in linhas) else
                     "peça o modelo semântico dos relatórios de O_QUE_PEDIR.md" if sem else
                     "consultar e homologar cada relatório (usa o warehouse: peça o sim do dono)" if mig else "nenhum relatório migrado: veja LOTE.md"))
    return 0 if mig and all(x["situacao"] == "migrado" and not x["diferencas"] for x in linhas) else 1


def documento(nome, linhas, fora) -> str:
    import migrar as M
    o = [f"# Lote · {nome}", "", f"{len(linhas)} relatório(s), {sum(x['situacao'] == 'migrado' for x in linhas)} migrado(s). Cada um tem a sua pasta, com ASSESSMENT.md e a baseline.", "",
         "| Relatório | Versões | Fonte escolhida | Por quê | Situação | Visuais | Pendentes |", "|---|---|---|---|---|---:|---:|"]
    for x in linhas:
        vs = "<br>".join(f"{M.limpa(v['arquivo'])} ({v['formato']}{', com dados' if v['com_dados'] else ''}{', não abriu' if v['erro'] else ''})" for v in x["versoes"])
        o.append(f"| {x['apelido']} | {vs} | {M.limpa(x.get('fonte', ''))} | {M.limpa(x['porque'])} | {x['situacao']} | {x.get('visuais', '')} | {x.get('pendentes', '')} |")
    if any(x["situacao"] == "falta o modelo" for x in linhas):
        o += ["", "Os relatórios com \"falta o modelo\" já têm as páginas e os visuais lidos. O que pedir, e a quem, está em [O_QUE_PEDIR.md](O_QUE_PEDIR.md)."]
    dif = [x for x in linhas if x["diferencas"]]
    if dif:
        o += ["", "## Versões diferentes do mesmo relatório", ""] + [f"- **{x['apelido']}**: {M.limpa(d)}" for x in dif for d in x["diferencas"]]
    err = [(x, v) for x in linhas for v in x["versoes"] if v["erro"]]
    if err:
        o += ["", "## Versões que não abriram", ""] + [f"- {M.limpa(v['arquivo'])}: {M.limpa(v['erro'])}" for _, v in err]
    if fora:
        o += ["", "## Fora do lote", ""] + [f"- {M.limpa(f['arquivo'])}: {f['motivo']}" for f in fora]
    return "\n".join(o) + "\n"


if __name__ == "__main__":
    import sys
    import assessment
    sys.exit(assessment.testar() if sys.argv[1:] == ["testar"] else (print("uso: lote.py testar (o comando é `migrar.py lote <pasta> --nome <lote>`)") or 2))

#!/usr/bin/env python3
"""Melhorias do assessment do Power BI: quem aprovou cada uma, em que pé está e se a releitura da origem confirma.

  python3 powerbi_migracao/migrar.py melhorias <apelido>                                        a lista, em MELHORIAS.md
  python3 powerbi_migracao/migrar.py melhorias <apelido> aprovar <id>... --por <nome>           com --itens "a;b", só esses
  python3 powerbi_migracao/migrar.py melhorias <apelido> recusar <id>... --por <nome> --motivo "..."
  python3 powerbi_migracao/migrar.py melhorias <apelido> feita <id>... --por <nome> --evidencia "..." [--no-novo]
  python3 powerbi_migracao/migrar.py melhorias <apelido> pedido                                 rascunho do pedido.yml para o mudar.py

A decisão vale para os itens que a pessoa viu: item que aparece depois volta a pedir decisão. "Feita" é o que alguém disse; "resolvida"
só sai da releitura, quando o item não aparece mais. O que não deu para ler nunca conta como resolvido (L41)."""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "governanca"))
import aprovador  # noqa: E402

DECISOES, VISTAS, DOC, PEDIDO = "melhorias.yml", "melhorias.json", "MELHORIAS.md", "pedido_melhorias.yml"
CODIGO, DADOS, RELATORIO = "por código, com o mudar.py", "time de dados", "dono do relatório"
# id do achado -> (quem faz, a releitura prova que foi feito?). False: a origem continua mostrando o item mesmo depois de resolvido.
TIPOS = {
    "join-dois-sentidos": (DADOS, True), "indicador-complexo": (DADOS, True), "coluna-calculada": (DADOS, True), "tabela-calculada": (DADOS, True),
    "tabela-larga": (DADOS, True), "indicador-sem-uso": (RELATORIO, True), "pagina-cheia": (RELATORIO, True), "fora-do-databricks": (DADOS, True),
    "sql-no-relatorio": (DADOS, True), "sem-descricao": (CODIGO, True), "sem-formato": (CODIGO, True), "ficha-de-kpi": (DADOS, False),
    "saldo-semiaditivo": (DADOS, False), "formula-repetida": (CODIGO, True), "sem-calendario": (RELATORIO, True), "seguranca-por-linha": (DADOS, False),
    "dado-pessoal": (DADOS, False), "seguranca-dois-sentidos": (RELATORIO, True),
    "uc-objeto-nao-achado": (DADOS, True), "uc-coluna-ausente": (DADOS, True), "uc-camada-bruta": (DADOS, True), "uc-sem-contrato": (DADOS, True),
    "uc-sem-descricao": (DADOS, True), "uc-medida-pronta": (DADOS, False), "uc-pessoal-sem-tag": (DADOS, True),
    "pbi-dimensao-dual": (RELATORIO, True), "pbi-carga-completa": (RELATORIO, True), "pbi-integridade": (RELATORIO, True), "pbi-agregacao": (RELATORIO, True),
    "pbi-paralelismo": (RELATORIO, True), "pbi-botao-aplicar": (RELATORIO, True), "pbi-endereco-fixo": (RELATORIO, True)}
DECIDIR, FAZER, RECUSADA, RELER, VOLTOU, DECLARADA, RESOLVIDA, NAO_LIDA, SUMIU = (
    "a decidir", "aprovada, a fazer", "recusada", "feita, falta reler a origem", "dita feita, mas a leitura ainda mostra", "dita feita, sem prova automática",
    "resolvida: a releitura não mostra mais", "não lida desta vez", "sumiu sem decisão")
ORDEM = (VOLTOU, DECIDIR, FAZER, RELER, NAO_LIDA, DECLARADA, SUMIU, RESOLVIDA, RECUSADA)
VERBOS = {"aprovar": "aprovada", "recusar": "recusada", "feita": "feita"}


def _erro(t):
    raise SystemExit(t)


def _agora() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def _conferir(d, onde):
    por = str(d.get("por") or "").strip()
    if d.get("decisao") not in VERBOS.values() or not isinstance(d.get("itens"), list) or not d["itens"] or not d.get("id") or not d.get("em"):
        _erro(f"{onde}: cada decisão tem id, decisao ({', '.join(VERBOS.values())}), itens, por e em")
    if not aprovador.eh_pessoa(por):
        _erro(f"{onde}: diga em --por o nome da pessoa que decidiu; o agente propõe, não decide")
    if d["decisao"] == "recusada" and not str(d.get("motivo") or "").strip():
        _erro(f"{onde}: recusar pede --motivo, para ninguém propor de novo sem saber por quê")
    if d["decisao"] == "feita" and not str(d.get("evidencia") or "").strip():
        _erro(f"{onde}: feita pede --evidencia (o commit, a view, a tela): sem ela é só uma afirmação")
    return d


def ler(pasta: pathlib.Path) -> list[dict]:
    f = pasta / DECISOES
    d = (yaml.safe_load(f.read_text(encoding="utf-8")) or {}) if f.exists() else {}
    if not isinstance(d, dict) or not isinstance(d.get("decisoes") or [], list) or not all(isinstance(x, dict) for x in d.get("decisoes") or []):
        _erro(f"{DECISOES}: esperava a lista `decisoes`")
    return [_conferir({**x, "em": str(x.get("em") or "")}, DECISOES) for x in d.get("decisoes") or []]


def leitura(pasta: pathlib.Path) -> dict:
    """O que a última leitura mostra: {"achados": {id: achado}, "lido": {fonte: bool}, "quando": {fonte: data}}."""
    import assessment as A
    f = pasta / "assessment.json"
    a = json.loads(f.read_text(encoding="utf-8")) if f.exists() else _erro(f"não achei {pasta.name}: rode `tudo` antes")
    if "lido" not in a:
        _erro("este assessment é de uma versão anterior: rode `migrar.py assessment <apelido>` e tente de novo")
    achados = {x["id"]: x for x in [*a["melhorias"], *({**x, "area": "se ficar no Power BI", "pratica": "guia da Microsoft"} for x in a["se_ficar"] or [])]}
    ev = {e["etapa"]: e["quando"] for e in A.eventos(pasta)}
    return {"achados": achados, "lido": a["lido"], "quando": {"modelo": ev.get("leitura", ""), "catalogo": ev.get("catalogo", "")}}


def _fonte(i: str) -> str:
    return "catalogo" if i.startswith("uc-") else "modelo"


def lido(i: str, x: dict) -> bool:
    """A última leitura conseguiria mostrar este achado? O catálogo lido pela metade não prova que o item sumiu."""
    if i.startswith("pbi-"):
        return x["ajustes"]
    if i.startswith("uc-"):
        return x["catalogo"] if i == "uc-objeto-nao-achado" else x["catalogo_completo"]
    return x["modelo"]


def estado(i: str, presente: bool, foi_lido: bool, decisao: str | None, feita: dict | None, quando: str) -> str:
    if decisao == "recusada":
        return RECUSADA
    if not presente:
        return NAO_LIDA if not foi_lido else RESOLVIDA if decisao == "aprovada" else SUMIU
    if decisao is None:
        return DECIDIR
    if not feita:
        return FAZER
    if feita.get("no_novo") or not TIPOS[i][1]:
        return DECLARADA
    return VOLTOU if quando > feita["em"] else RELER


def situacao(pasta: pathlib.Path) -> list[dict]:
    """Uma linha por achado e estado, com os itens. Junta o que a leitura mostra, o que já mostrou e o que a pessoa decidiu."""
    le, vistas = leitura(pasta), {}
    if (pasta / VISTAS).exists():
        vistas = json.loads((pasta / VISTAS).read_text(encoding="utf-8"))
    dec, feitas, quem = {}, {}, {}
    for d in ler(pasta):
        if d["id"] not in TIPOS:
            _erro(f"{DECISOES}: não conheço a melhoria {d['id']}")
        for it in d["itens"]:
            k = (d["id"], it)
            if d["decisao"] == "feita":
                if dec.get(k) != "aprovada":
                    _erro(f"{DECISOES}: {d['id']} / {it} consta como feita sem ter sido aprovada")
                feitas[k] = d
            else:
                dec[k] = d["decisao"]
                feitas.pop(k, None)
            quem[k] = d
    out = []
    for i in sorted({*le["achados"], *vistas, *(k for k, _ in dec)}):
        x = le["achados"].get(i) or vistas.get(i) or {"area": "—", "prioridade": "baixa", "recomendacao": "", "pratica": "", "itens": []}
        agora, grupos = set((le["achados"].get(i) or {}).get("itens") or []), {}
        for it in sorted({*agora, *(vistas.get(i) or {}).get("itens", []), *(t for k, t in dec if k == i)}):
            e = estado(i, it in agora, lido(i, le["lido"]), dec.get((i, it)), feitas.get((i, it)), le["quando"][_fonte(i)])
            grupos.setdefault(e, []).append(it)
        for e, its in grupos.items():
            ds = [quem[i, it] for it in its if (i, it) in quem]
            out.append({"id": i, "estado": e, "itens": its, "area": x["area"], "prioridade": x["prioridade"], "recomendacao": x["recomendacao"], "pratica": x["pratica"],
                        "quem_faz": TIPOS[i][0], "decisao": max(ds, key=lambda d: d["em"]) if ds else None,
                        "itens_novos": e == DECIDIR and any(k == i for k, _ in dec)})
    pr = {"alta": 0, "média": 1, "baixa": 2}
    return sorted(out, key=lambda r: (ORDEM.index(r["estado"]), pr[r["prioridade"]], r["id"]))


def decidir(pasta, verbo, ids, por, itens=None, motivo=None, evidencia=None, no_novo=False) -> list[dict]:
    """Grava a decisão da pessoa, com os itens que ela viu. Nada do que já estava escrito é apagado."""
    rs, novas, antes = situacao(pasta), [], ler(pasta)
    if not ids:
        _erro(f"diga qual melhoria {verbo}: o id está em {DOC}")
    for i in dict.fromkeys(ids):
        por_estado = {r["estado"]: r["itens"] for r in rs if r["id"] == i}
        if not por_estado:
            _erro(f"não achei a melhoria {i}; os ids estão em {DOC}")
        valem = (FAZER, VOLTOU, RELER, DECLARADA) if verbo == "feita" else (DECIDIR, FAZER, RECUSADA, RELER, VOLTOU, DECLARADA)
        podem = {it for e in valem for it in por_estado.get(e, [])}
        alvo = itens or [it for e in ((FAZER, VOLTOU) if verbo == "feita" else (DECIDIR,)) for it in por_estado.get(e, [])]
        if fora := [it for it in alvo if it not in podem]:
            _erro(f"{i}: " + ("só o que foi aprovado e ainda aparece pode ser dado como feito" if verbo == "feita" else "não está na leitura") + f": {', '.join(fora[:5])}")
        if not alvo:
            _erro(f"{i}: " + ("nada aprovado esperando ser feito" if verbo == "feita" else "nada a decidir; para mudar uma decisão, diga quais em --itens"))
        novas.append(_conferir({"id": i, "decisao": VERBOS[verbo], "por": por, "em": _agora(), **({"motivo": motivo} if motivo else {}),
                                **({"evidencia": evidencia} if evidencia else {}), **({"no_novo": True} if no_novo and verbo == "feita" else {}), "itens": list(dict.fromkeys(alvo))}, i))
    (pasta / DECISOES).write_text("# Decisões sobre as melhorias do assessment. Só entra pelo comando `migrar.py melhorias`; linha antiga não se apaga.\n"
                                  + yaml.safe_dump({"decisoes": antes + novas}, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
    return novas


def atualizar(pasta: pathlib.Path) -> list[dict]:
    """Guarda o que a leitura mostrou, para perceber o que some depois, e regrava o MELHORIAS.md."""
    import migrar as M
    le, f = leitura(pasta), pasta / VISTAS
    v = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    for i, x in le["achados"].items():
        v[i] = {**{k: x[k] for k in ("area", "prioridade", "recomendacao", "pratica")}, "itens": sorted({*(v.get(i) or {}).get("itens", []), *x["itens"]})}
    M.grava(f, json.dumps(v, ensure_ascii=False, indent=1) + "\n")
    rs = situacao(pasta)
    M.grava(pasta / DOC, documento(pasta.name, rs))
    return rs


def _lista(xs, n=6) -> str:
    return "; ".join(xs[:n]) + (f"; e mais {len(xs) - n}" if len(xs) > n else "")


def documento(nome, rs) -> str:
    from migrar import limpa
    o = [f"# Melhorias · {nome}", "", "O que o assessment apontou, quem decidiu e o que a releitura confirma. Decide-se pelo comando, com o nome da pessoa:", "",
         "```bash", f"python3 powerbi_migracao/migrar.py melhorias {nome} aprovar <id> --por <nome>", "```", "", "| Situação | Itens |", "|---|---:|"]
    o += [f"| {e} | {n} |" for e in ORDEM if (n := sum(len(r["itens"]) for r in rs if r["estado"] == e))]
    for e in ORDEM:
        ls = [r for r in rs if r["estado"] == e]
        if not ls:
            continue
        o += ["", f"## {e[0].upper()}{e[1:]}", ""]
        if e == DECIDIR:
            o += ["| Id | Área | Prioridade | Itens | O que fazer | Quem faz | Prática |", "|---|---|---|---|---|---|---|"]
            o += [f"| `{r['id']}` | {r['area']} | {r['prioridade']} | {'**novos desde a decisão:** ' if r['itens_novos'] else ''}{len(r['itens'])}: {limpa(_lista(r['itens']))} | {limpa(r['recomendacao'])} | {r['quem_faz']} | {r['pratica']} |" for r in ls]
        else:
            o += ["| Id | Prioridade | Itens | Quem faz | Decisão | Motivo ou evidência |", "|---|---|---|---|---|---|"]
            for r in ls:
                d = r["decisao"] or {}
                o.append(f"| `{r['id']}` | {r['prioridade']} | {len(r['itens'])}: {limpa(_lista(r['itens']))} | {r['quem_faz']} | " + (f"{d['decisao']} por {limpa(d['por'])}, {d['em'][:16].replace('T', ' ')}" if d else "—")
                         + f" | {limpa(d.get('evidencia') or d.get('motivo') or '')} |")
    return "\n".join(o + ["", "\"Resolvida\" quer dizer que a origem relida não mostra mais o item: ele pode ter sido corrigido, renomeado ou apagado. O valor dos números se confere na homologação "
                               "e na regressão (`mudar.py regressao`).", ""])


def pedido(pasta: pathlib.Path) -> tuple[pathlib.Path, list[str]]:
    """Rascunho do pedido.yml com o que foi aprovado e o mudar.py sabe fazer. Texto que depende de gente fica vazio, e o mudar.py recusa vazio."""
    f = pasta / PEDIDO
    if f.exists():
        _erro(f"{PEDIDO} já existe e pode ter texto seu: use-o, ou apague antes de gerar outro")
    inv = json.loads((pasta / "inventario.json").read_text(encoding="utf-8"))
    med = {n: x for t in inv["modelo"]["tabelas"].values() for n, x in t["medidas"].items()}
    fazer = {r["id"]: r["itens"] for r in situacao(pasta) if r["estado"] in (FAZER, VOLTOU) and r["quem_faz"] == CODIGO}
    usadas = {c["nome"] for p in inv["relatorio"]["paginas"] for v in p["visuais"] for cs in (v.get("papeis") or {}).values() for c in cs if c.get("t") == "med"}
    mud, notas = {}, []

    def por(n, **k):
        mud.setdefault(n, {"acao": "alterar", "nome": n}).update(k)
    igual = lambda n: " ".join((med[n]["dax"] or "").split()).upper()      # noqa: E731
    rep = [n for n in fazer.get("formula-repetida", []) if n in med]
    for chave in dict.fromkeys(map(igual, rep)):
        grupo, minhas = [n for n in med if igual(n) == chave], [n for n in rep if igual(n) == chave]
        fica = min(grupo, key=lambda n: (n in minhas, n not in usadas, n.casefold()))       # a que a pessoa não pôs na lista; senão, a que já aparece no relatório
        for n in minhas:
            if n != fica:
                por(n, formula=f"[{fica}]")
        notas.append(f"a conta fica em {fica}; passa(m) a ler dela: {', '.join(n for n in minhas if n != fica) or 'nenhuma'}")
    for n in fazer.get("sem-formato", []):
        por(n, formato="")
    ds = fazer.get("sem-descricao", [])
    for n in (x[1:-1] for x in ds if x.startswith("[")):
        por(n, descricao="")
    if resto := [x for x in ds if not x.startswith("[")]:
        notas.append(f"{len(resto)} tabela(s) ou coluna(s) sem descrição ficam de fora: o mudar.py só descreve medida")
    if not mud:
        _erro("nada aprovado que o mudar.py saiba fazer: ele muda fórmula, formato e descrição de medida")
    vazios = sum(v == "" for x in mud.values() for v in x.values())
    if vazios:
        notas.append(f"{vazios} campo(s) vazio(s) para preencher: descrição e formato são de quem conhece o indicador")
    f.write_text("".join(f"# {' '.join(n.split())}\n" for n in notas) + yaml.safe_dump({"motivo": "Melhorias do assessment aprovadas", "mudancas": list(mud.values())}, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
    return f, notas


def comando(pasta: pathlib.Path, args: list[str], op: dict) -> int:
    from migrar import onde
    acao, ids = (args[0], args[1:]) if args else (None, [])
    if acao not in (None, "pedido", *VERBOS):
        _erro(f"não conheço `{acao}`: use aprovar, recusar, feita ou pedido")
    if acao is None and any(op.get(k) for k in ("por", "itens", "motivo", "evidencia")):
        _erro("diga a ação: aprovar, recusar ou feita")
    atualizar(pasta)
    if acao == "pedido":
        f, notas = pedido(pasta)
        print("\n".join([*(f"- {n}" for n in notas), f"rascunho em {onde(f)}: complete, e rode `mudar.py propor <projeto .pbip> {onde(f)} --nome <nome>` e `mudar.py regressao <nome>`"]))
        return 0
    if acao:
        its = [x.strip() for x in op["itens"].split(";") if x.strip()] if op.get("itens") else None
        for d in decidir(pasta, acao, ids, op.get("por"), its, op.get("motivo"), op.get("evidencia"), op.get("no_novo", False)):
            print(f"{d['decisao']}: {d['id']}, {len(d['itens'])} item(ns), por {d['por']}")
    rs = atualizar(pasta)
    n = {e: sum(len(r["itens"]) for r in rs if r["estado"] == e) for e in ORDEM}
    print(" · ".join(f"{v} {e}" for e, v in n.items() if v) or "nenhuma melhoria apontada")
    for r in rs:
        if r["estado"] == VOLTOU:
            print(f"ATENÇÃO, {VOLTOU}: {r['id']}: {_lista(r['itens'])}")
    print(f"leia {onde(pasta / DOC)}")
    print("NEXT=" + ("refaça ou explique o que a leitura ainda mostra" if n[VOLTOU] else f"o dono decide em {DOC}" if n[DECIDIR] else "faça o que foi aprovado; `melhorias <apelido> pedido` prepara o que é por código" if n[FAZER]
                     else "releia a origem com `tudo`" if n[RELER] else "releia o catálogo com `linhagem`, ou peça o modelo" if n[NAO_LIDA] else "nada pendente"))
    return 1 if n[VOLTOU] else 0

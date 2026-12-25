#!/usr/bin/env python3
"""Regressão de um projeto do Power BI (.pbip): os números de antes e de depois de uma mudança, com o mesmo dado fictício.

  python3 powerbi_migracao/mudar.py regressao <nome da proposta>            compara antes/ e depois/ da proposta e grava REGRESSAO.md nela
  python3 powerbi_migracao/mudar.py regressao <projeto antes> <projeto depois>   duas pastas, para mudança feita no Power BI Desktop

Refaz as consultas de todos os relatórios da pasta no DuckDB, visual a visual, e separa o que mudou em três grupos: a medida pedida, a que
depende dela e o que ninguém pediu. Só a última reprova. Não usa o Databricks nem o Power BI: prova o alcance da mudança, não o valor certo.
"""
from __future__ import annotations

import copy
import datetime as dt
import json
import pathlib
import re
import tempfile
from collections import defaultdict

import desenho as Q
import leitor as L

LINHAS = 5_000
PEDIDA, LIGADA, SOLTA = "pedida", "consequência", "sem explicação"
OK, PARCIAL, REPROVADA, SEM_PROVA = "ok", "parcial", "reprovada", "não avaliada"


def _num(v):
    return float(v) if type(v).__name__ == "Decimal" else v


def iguais(a, b) -> bool:
    a, b = _num(a), _num(b)
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b or a != a and b != b or abs(a - b) <= 1e-9 * max(1, abs(a))
    return a == b


def _medidas(m) -> dict:
    return {n: x["dax"] for t in m["tabelas"].values() for n, x in t["medidas"].items()}


def _limpa(d) -> str:
    return re.sub(r"\s+", " ", d or "").strip()


def estrutura(m) -> dict:
    """O que o dado inventado precisa ter igual nos dois lados."""
    return {(t, c): (y.get("tipo"), y.get("fonte")) for t, x in m["tabelas"].items() for c, y in x["colunas"].items() if not y["dax"]}


def alcance(antes, depois, pedidas=None) -> dict:
    """{medida: grupo} do que pode mudar. Sem pedido, a fórmula que difere faz o papel dele."""
    import mudar as M
    a, d = _medidas(antes), _medidas(depois)
    mexidas = set(pedidas) if pedidas is not None else {n for n in d if n in a and _limpa(a[n]) != _limpa(d[n])}
    chaves = {n.casefold() for n in mexidas}
    r = {n: LIGADA for n in d if chaves & M.depende(depois, n)}
    return {**r, **{n: PEDIDA for n in d if n.casefold() in chaves}}


def _intrusas(antes, depois, pedidas, nomes) -> set:
    """Medidas com fórmula diferente que o pedido não cita, e quem depende delas. Sem pedido, não há como saber."""
    if pedidas is None:
        return set()
    import mudar as M

    def renomeada(d):
        for a, b in nomes.items():
            d = re.sub(rf"\[{re.escape(a)}\]", lambda _: f"[{b}]", d or "", flags=re.I)
        return _limpa(d)
    a, d, ok = {nomes.get(n, n): x for n, x in _medidas(antes).items()}, _medidas(depois), {nomes.get(p, p).casefold() for p in pedidas}
    r = {n for n in d if n in a and n.casefold() not in ok and renomeada(a[n]) != _limpa(d[n])}
    chaves = {n.casefold() for n in r}
    return r | {n for n in d if chaves & M.depende(depois, n)}


def _uniao(antes, depois) -> dict:
    """Um inventário só, para o dado conter os valores que as fórmulas e os filtros dos dois lados citam."""
    inv = copy.deepcopy(depois)
    for t, x in antes["modelo"]["tabelas"].items():
        for n, y in x["medidas"].items():
            inv["modelo"]["tabelas"][t]["medidas"][f"{n} (antes)"] = copy.deepcopy(y)
    inv["relatorio"]["paginas"] = inv["relatorio"]["paginas"] + copy.deepcopy(antes["relatorio"]["paginas"])
    inv["relatorio"]["filtros"] = inv["relatorio"]["filtros"] + copy.deepcopy(antes["relatorio"]["filtros"])
    return inv


def _visuais(inv, rodar, nomes) -> tuple[dict, list]:
    """{(página, id do visual, parte): {"titulo", "chaves", "medidas", "linhas"}} e os visuais que não deram número, com o motivo."""
    plano, out, fora, feitas = Q.Plano(inv, {}).dic(), {}, [], {}
    paginas = [p for p in inv["relatorio"]["paginas"] if not p.get("dica")]
    for pg, p in zip(paginas, plano["paginas"]):
        ordem = sorted(pg["visuais"], key=lambda v: (v["y"], v["x"]))
        for v in p["visuais"]:
            m = re.fullmatch(r"p\d+_(\d+)", v["id"])
            origem = ordem[int(m[1]) - 1]
            nome = f"{pg['titulo']} › {v.get('titulo') or origem['id']}"
            if v.get("pendente"):
                fora.append(((pg["id"], origem["id"]), nome, v["pendente"], {c["nome"] for cs in origem["papeis"].values() for c in cs if c["t"] == "med"}))
                continue
            if not v.get("dataset"):
                continue
            cols = [(c["nome"], c["origem"]) for c in v["colunas"]]
            if v.get("sub_coluna"):
                cols.append((v["sub_coluna"], {k: origem["subtitulo"].get(k) for k in ("t", "tabela", "nome")}))
            for parte in ("dataset", "total"):
                if not v.get(parte):
                    continue
                d = plano["datasets"][v[parte]]
                if v[parte] not in feitas:
                    feitas[v[parte]] = rodar(d["sql_html"])
                estado, erro, linhas = feitas[v[parte]]
                if estado != "SUCCEEDED":
                    fora.append(((pg["id"], origem["id"]), nome, f"a consulta falhou: {erro}", {o["nome"] for _, o in cols if o["t"] == "med"}))
                    break
                tem = [(c, o) for c, o in cols if c in d["colunas"]]
                grupos = [c for c, o in tem if o["t"] in ("col", "nivel") and c in d["colunas"][:d["chaves"]]]
                filtros, medidas, usadas = [f"filtro_{i + 1}" for i in range(len(d["filtros"]))], {}, defaultdict(int)
                for c, o in tem:
                    if c in grupos:
                        continue
                    n = nomes.get(o["nome"], o["nome"]) if o["t"] == "med" else o["nome"]
                    usadas[n] += 1
                    medidas[n, usadas[n]] = (c, o["t"] == "med")
                out[pg["id"], origem["id"], parte] = {
                    "corta": bool('"t": "med"' in json.dumps(origem.get("filtros") or [], default=str)),
                    "titulo": nome + (" (total)" if parte == "total" else ""), "filtros": d["filtros"], "chaves": [(o["tabela"], o["nome"]) for c, o in tem if c in grupos], "medidas": medidas,
                    "linhas": [(tuple(str(ln[c]) for c in filtros + grupos), {k: _num(ln[c]) for k, (c, _) in medidas.items()}) for ln in linhas]}
    return out, fora


def comparar(a: dict, b: dict, grupo: dict, novas: set) -> tuple[list[dict], dict]:
    """As diferenças de um lado para o outro, cada uma com o grupo, e a contagem do que foi comparado."""
    r, n = [], {"visuais": 0, "iguais": 0, "vazios": [], "novos": [], "vistas": set()}

    def dif(v, medida, tipo, linhas, total, de=None, para=None):
        r.append({"visual": v, "medida": medida, "grupo": tipo, "linhas": linhas, "total": total, "antes": de, "depois": para})
    for k in sorted({*a, *b}):
        if k not in a:
            n["novos"].append(b[k]["titulo"])
            n["vistas"] |= {m for m, _ in b[k]["medidas"]}
            continue
        if k not in b:
            dif(a[k]["titulo"], "o visual", SOLTA, 0, 0, "existia", "sumiu")
            continue
        x, y = a[k], b[k]
        n["vistas"] |= {m for m, _ in y["medidas"]}
        if (x["filtros"], x["chaves"]) != (y["filtros"], y["chaves"]):
            dif(y["titulo"], "os campos ou os filtros", SOLTA, 0, 0, "outros", "trocados")
            continue
        lx, ly = defaultdict(list), defaultdict(list)
        for lado, ls in ((lx, x["linhas"]), (ly, y["linhas"])):
            for c, vs in ls:
                lado[c].append(vs)
        medidas = {m for m, _ in y["medidas"]}
        solto = SOLTA if not (medidas & (set(grupo) | novas)) else LIGADA
        so = [c for c in {*lx, *ly} if len(lx[c]) != len(ly[c])]
        alheias = [m for m in x["medidas"] if m in y["medidas"] and m[0] not in grupo and m[0] not in novas]
        if so and solto == LIGADA and not (x.get("corta") or y.get("corta")) and any(v[m] is not None for c in so for v in lx[c] + ly[c] for m in alheias):
            solto = SOLTA                   # a linha tinha número de quem não mudou: ela não podia sumir nem aparecer
        if so:
            dif(y["titulo"], "as linhas do visual", solto, len(so), len({*lx, *ly}), f"{len(x['linhas'])} linhas", f"{len(y['linhas'])} linhas")
        algum = False
        for m in sorted({*x["medidas"], *y["medidas"]}):
            if m not in x["medidas"]:
                if m[0] not in novas:
                    n["novos"].append(f"{y['titulo']}: {m[0]}")
                continue
            if m not in y["medidas"]:
                dif(y["titulo"], m[0], SOLTA, 0, 0, "existia", "sumiu do visual")
                continue
            mudou, total = [], 0
            for c in lx:
                if len(lx[c]) != len(ly[c]):
                    continue
                va, vb = ([v[m] for v in lado[c]] for lado in (lx, ly))
                if len(va) > 1:
                    va, vb = sorted(va, key=repr), sorted(vb, key=repr)
                for p, q in zip(va, vb):
                    total += 1
                    algum = algum or p is not None or q is not None
                    if not iguais(p, q):
                        mudou.append((c, p, q))
            if mudou:
                c, p, q = min(mudou, key=lambda t: t[0])
                dif(y["titulo"], m[0], grupo.get(m[0], SOLTA) if y["medidas"][m][1] else SOLTA, len(mudou), total, p, q)
            else:
                n["iguais"] += 1
        if y["medidas"] and not algum:
            n["vazios"].append(y["titulo"])
        elif y["medidas"]:
            n["visuais"] += 1
    return r, n


def um_relatorio(antes: pathlib.Path, depois: pathlib.Path, pedidas=None, nomes=None, hoje=None, linhas=LINHAS) -> dict:
    import ficticio as F
    ia, ib, nomes, hoje = L.ler_pbip(antes), L.ler_pbip(depois), nomes or {}, hoje or dt.date.today()
    r = {"relatorio": depois.name, "erro": None, "difs": [], "fora": [], "visuais": 0, "iguais": 0, "vazios": [], "novos": [], "vistas": set(), "grupo": {}, "modelo": []}
    if not ia["modelo"]["tabelas"] or not ib["modelo"]["tabelas"]:
        return {**r, "erro": "o relatório usa um modelo publicado, que não está na pasta: sem as fórmulas não dá para calcular"}
    if estrutura(ia["modelo"]) != estrutura(ib["modelo"]):
        return {**r, "erro": "as tabelas ou as colunas do modelo mudaram: o dado não seria o mesmo dos dois lados"}
    r["grupo"] = grupo = alcance(ia["modelo"], ib["modelo"], pedidas)
    ma, mb = _medidas(ia["modelo"]), _medidas(ib["modelo"])
    novas = set(mb) - {nomes.get(n, n) for n in ma}
    r["modelo"] = [f"a medida {n} sumiu do modelo" for n in ma if nomes.get(n, n) not in mb]
    r["modelo"] += ["as relações do modelo mudaram"] if ia["modelo"]["relacoes"] != ib["modelo"]["relacoes"] else []
    dados, onde, _ = F.apontar(_uniao(ia, ib))
    (fa, oa, _), (fb, ob, _) = F.apontar(ia), F.apontar(ib)
    if not oa == ob == onde:
        return {**r, "erro": "a origem das tabelas mudou: o dado não seria o mesmo dos dois lados"}
    con = F.banco(F.ctas(F.Motor(dados, hoje, linhas), onde))
    rodar = F.executor(con)
    (va, pa), (vb, pb) = _visuais(fa, rodar, nomes), _visuais(fb, rodar, {})
    con.close()
    ids = {i for i, *_ in pa} | {i for i, *_ in pb}
    for i, nome, motivo, meds in {i: (i, *x) for i, *x in pa + pb}.values():
        r["fora"].append({"visual": nome, "motivo": motivo, "toca": bool({nomes.get(m, m) for m in meds} & set(grupo))})
        r["vistas"] |= {nomes.get(m, m) for m in meds}
    intrusas = _intrusas(ia["modelo"], ib["modelo"], pedidas, nomes)
    quebrou = []
    for i, nome, motivo, meds in pb:        # calculava antes e agora não: só o pedido explica
        if set(meds) & intrusas or i not in {k for k, *_ in pa} and any(k[:2] == i for k in va) and not set(meds) & set(grupo):
            quebrou.append({"visual": nome, "medida": ", ".join(sorted(set(meds) & intrusas)) or "o visual", "grupo": SOLTA, "linhas": 0, "total": 0, "antes": "calculava", "depois": motivo})
    difs, n = comparar(*({k: v for k, v in x.items() if k[:2] not in ids} for x in (va, vb)), grupo, novas)
    r["vistas"] |= n.pop("vistas")
    return {**r, **n, "difs": quebrou + difs}


def parecer(rs: list[dict]) -> str:
    if any(d["grupo"] == SOLTA for r in rs for d in r["difs"]) or any(r["modelo"] for r in rs):
        return REPROVADA
    if not any(r["visuais"] for r in rs):
        return SEM_PROVA
    return PARCIAL if any(r["erro"] or r["fora"] or r["vazios"] for r in rs) else OK


def comparar_pastas(antes, depois, pedido=None, hoje=None, linhas=LINHAS) -> dict:
    """antes e depois: {arquivo: conteúdo}, como o `mudar.carregar` devolve. Todos os relatórios da pasta entram, não só o que mudou."""
    import mudar as M
    try:
        import duckdb  # noqa: F401
    except ImportError:
        raise M.Erro("falta o DuckDB, que faz as contas nesta máquina: rode bootstrap.py instalar") from None
    pedidas = nomes = None
    if pedido is not None:
        pedidas = {x["nome"] for x in pedido["mudancas"] if x["acao"] == "alterar" and x.get("formula")}
        nomes = {x["nome"]: x["novo_nome"] for x in pedido["mudancas"] if x["acao"] == "renomear"}
        modelo = {n.casefold(): n for mod in M.modelos(antes) for n in _medidas(M.ler_modelo(antes, mod))}
        nomes = {modelo.get(k.casefold(), k): v for k, v in nomes.items()}
        pedidas = {modelo.get(k.casefold(), k) for k in pedidas}
    ra, rb = M.relatorios(antes) + M.antigos(antes), M.relatorios(depois) + M.antigos(depois)
    if not rb and not ra:
        raise M.Erro("a pasta não tem relatório (.Report): sem visual, não há número para comparar")
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t)
        M.gravar(t / "a", antes)
        M.gravar(t / "b", depois)
        rs = [um_relatorio(t / "a" / x, t / "b" / x, pedidas, nomes, hoje, linhas) for x in rb if x in ra]
    vazio = {"erro": None, "difs": [], "fora": [], "visuais": 0, "iguais": 0, "vazios": [], "novos": [], "vistas": set(), "grupo": {}, "modelo": []}
    rs += [{**vazio, "relatorio": x, "modelo": ["o relatório sumiu da pasta"]} for x in ra if x not in rb]
    rs += [{**vazio, "relatorio": x, "erro": "relatório novo: não há antes para comparar"} for x in rb if x not in ra]
    alvo = {m for r in rs for m, g in r["grupo"].items() if g == PEDIDA}
    vistas, mudaram = {m for r in rs for m in r["vistas"]}, {d["medida"] for r in rs for d in r["difs"]}
    avisos = [f"{m} mudou de fórmula e não aparece em nenhum visual: o número dela não foi comparado" for m in sorted(alvo - vistas)]
    avisos += [f"{m} mudou de fórmula e nenhum número mudou com este dado: confira se era o esperado" for m in sorted((alvo & vistas) - mudaram)]
    return {"parecer": parecer(rs), "relatorios": rs, "avisos": avisos, "pedidas": sorted(alvo), "com_pedido": pedido is not None}


def _v(x) -> str:
    x = _num(x)
    return "vazio" if x is None else f"{x:.6g}" if isinstance(x, float) else str(x)


def documento(r: dict) -> str:
    import mudar as M
    frase = {OK: "nada mudou além do que a mudança explica", PARCIAL: "nada mudou sem explicação no que foi comparado, mas parte não foi comparada",
             REPROVADA: "algo mudou sem ninguém pedir", SEM_PROVA: "nenhum número foi comparado"}[r["parecer"]]
    o = ["# Regressão da mudança", "", f"**Parecer: {r['parecer']}.** {frase[0].upper()}{frase[1:]}.", "",
         "Os números abaixo são de **dado fictício**, o mesmo dos dois lados. Servem para ver o que a mudança alcança, não para conferir o valor.", "",
         f"| Relatório | Visuais comparados | Números iguais | {'Pedidos' if r['com_pedido'] else 'Fórmula mudou'} | Consequência | Sem explicação | Não comparados |", "|---|---|---|---|---|---|---|"]
    for x in r["relatorios"]:
        q = [sum(d["grupo"] == g for d in x["difs"]) for g in (PEDIDA, LIGADA, SOLTA)]
        o.append(f"| {M._md(x['relatorio'].split('/')[-1])} | {x['visuais']} | {x['iguais']} | {q[0]} | {q[1]} | {q[2] + len(x['modelo'])} | {'tudo' if x['erro'] else len(x['fora']) + len(x['vazios'])} |")
    if not r["com_pedido"]:
        o += ["", f"**Fórmulas diferentes entre as duas pastas:** {', '.join(map(M._md, r['pedidas'])) or 'nenhuma'}." + (" Confira se cada uma foi de propósito: aqui não há pedido para comparar." if r["pedidas"] else "")]
    if r["avisos"]:
        o += ["", "## Avisos", ""] + [f"- {M._md(a)}" for a in r["avisos"]]
    for g, titulo in ((SOLTA, "Mudou sem ninguém pedir"), (PEDIDA, "Mudou porque foi pedido" if r["com_pedido"] else "Mudou porque a fórmula mudou"),
                      (LIGADA, "Mudou porque depende " + ("do que foi pedido" if r["com_pedido"] else "de fórmula que mudou"))):
        ls = [f"| {M._md(x['relatorio'].split('/')[-1])} | {M._md(d['visual'])} | {M._md(d['medida'])} | {str(d['linhas']) + ' de ' + str(d['total']) if d['total'] else '—'} | {M._md(_v(d['antes']))} | {M._md(_v(d['depois']))} |"
              for x in r["relatorios"] for d in x["difs"] if d["grupo"] == g]
        ls += [f"| {M._md(x['relatorio'].split('/')[-1])} | — | {M._md(m)} | — | — | — |" for x in r["relatorios"] for m in x["modelo"]] if g == SOLTA else []
        if ls:
            o += ["", f"## {titulo}", "", "| Relatório | Visual | O que | Linhas | Antes (exemplo) | Depois (exemplo) |", "|---|---|---|---|---|---|", *ls]
    fora = [f"- {M._md(x['relatorio'].split('/')[-1])}: {M._md(t)}" for x in r["relatorios"] for t in (
        [x["erro"]] if x["erro"] else [f"{f['visual']}: {f['motivo']}" + (" **Usa a medida que mudou.**" if f["toca"] else "") for f in x["fora"]] + [f"{v}: sem valor com este dado" for v in x["vazios"]])]
    novos = [f"- {M._md(x['relatorio'].split('/')[-1])}: {M._md(v)}" for x in r["relatorios"] for v in dict.fromkeys(x["novos"])]
    o += (["", "## Não comparado", ""] + fora if fora else []) + (["", "## Novo, sem antes", ""] + novos if novos else [])
    o += ["", "## O que falta conferir", "", "- O valor de verdade e a aparência, no Power BI, contra a fonte.", ""]
    return "\n".join(o)


def codigo(r: dict) -> int:
    return 1 if r["parecer"] in (REPROVADA, SEM_PROVA) else 0


def resumo(r: dict) -> str:
    ds = [d["grupo"] for x in r["relatorios"] for d in x["difs"]]
    o = [f"regressão {r['parecer']}: {sum(x['visuais'] for x in r['relatorios'])} visuais de {len(r['relatorios'])} relatório(s) · "
         f"{ds.count(PEDIDA)} mudança(s) pedida(s), {ds.count(LIGADA)} por consequência, {ds.count(SOLTA) + sum(len(x['modelo']) for x in r['relatorios'])} sem explicação"]
    o += [f"  SEM EXPLICAÇÃO {d['visual']}: {d['medida']}, de {_v(d['antes'])} para {_v(d['depois'])}" for x in r["relatorios"] for d in x["difs"] if d["grupo"] == SOLTA]
    o += [f"  SEM EXPLICAÇÃO {m}" for x in r["relatorios"] for m in x["modelo"]]
    return "\n".join(o + [f"  aviso: {a}" for a in r["avisos"]] + [f"  não comparado: {x['relatorio'].split('/')[-1]}: {x['erro']}" for x in r["relatorios"] if x["erro"]])

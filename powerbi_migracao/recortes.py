#!/usr/bin/env python3
"""Confere o relatório migrado contra o Power BI em vários recortes, e não só na tela como ela abre.

Três tipos: cada opção de cada filtro (os números já vêm do `consultar`, sem consulta nova), um mês por vez e uma
combinação de filtros (estes consultam o warehouse, pelo comando `migrar.py recortes`). Recorte em que nenhum dos dois
lados tem número não conta como conferido, e o que passou do limite fica escrito.

Uso: python3 powerbi_migracao/recortes.py testar"""
from __future__ import annotations

import calendar
import csv
import datetime as dt
import hashlib
import json
import pathlib
import re
import sys

import desenho as Q

MAX_VALORES, MAX_PERGUNTAS, MAX_CONSULTAS, MAX_PLANILHA = 12, 100, 40, 6
ARQUIVO = "recortes.json"
PARAMETRO = re.compile(r"'(?:[^'\\]|\\.|'')*'|`[^`]*`|(?<![\w:)\]]):([A-Za-z_]\w*)")


# ---------- quais recortes ----------

def _peso(dados, d_nome, i, valor) -> float:
    d = dados["datasets"][d_nome]
    n = len(d["filtros"])
    return sum(abs(x) for ln in d["linhas"] if ln[i] == valor and all(z == Q.X.TODOS for k, z in enumerate(ln[:n]) if k != i) for x in ln[n:] if isinstance(x, (int, float)) and not isinstance(x, bool))


def _opcoes(plano, dados, p) -> list[str]:
    """As opções de um filtro, da que mais pesa nos números para a que menos pesa."""
    peso = {}
    for n, d in dados["datasets"].items():
        if n in plano["datasets"] and p in d["filtros"]:
            i = d["filtros"].index(p)
            for v in {ln[i] for ln in d["linhas"]} - {Q.X.TODOS}:
                peso[v] = peso.get(v, 0) + _peso(dados, n, i, v)
    return sorted(peso, key=lambda v: (-peso[v], str(v)))


def por_filtro(plano, dados) -> tuple[list[dict], list[str]]:
    """(recortes de uma opção por vez, o que ficou de fora). Reveza os filtros, para o limite não gastar tudo num só."""
    filas, fora = [], []
    for p in dados.get("escolhas") or {}:                  # filtro com cara de dado pessoal não está aqui
        vs = _opcoes(plano, dados, p)
        if len(vs) > MAX_VALORES:
            fora.append(f"{plano['escolhas'][p]['rotulo']}: {len(vs) - MAX_VALORES} de {len(vs)} opções, acima do limite de {MAX_VALORES}")
            vs = vs[:MAX_VALORES - 1] + vs[-1:]            # as que mais pesam e a menor de todas
        filas.append([{"id": f"{p}={v}", "filtros": {p: v}, "periodos": {}} for v in vs])
    return [f[k] for k in range(max(map(len, filas), default=0)) for f in filas if k < len(f)], fora


def meses(e: dict, com_dado: list[str]) -> list[tuple[str, str]]:
    """O primeiro, o do meio e o último mês com dado, sem sair do período em que o original abre."""
    ms = sorted({str(m)[:7] for m in com_dado if m})
    out = []
    for m in dict.fromkeys(ms[k] for k in (0, len(ms) // 2, -1)) if ms else []:
        a, b = map(int, m.split("-"))
        de, ate = f"{m}-01", f"{m}-{calendar.monthrange(a, b)[1]:02d}"
        out.append((max(de, e.get("de") or de), min(ate, e.get("ate") or ate)))
    return out


def com_consulta(plano, dados, executar) -> list[dict]:
    """Os recortes que o HTML não tem pronto: um mês por vez e uma combinação de filtros."""
    out, ultimo = [], {}
    for p, e in plano["escolhas"].items():
        if e["periodo"] and e.get("sql_meses") and any(p in d["periodos"] for d in plano["datasets"].values()):
            estado, _, linhas = executar(_leitura(e["sql_meses"]))
            for de, ate in meses(e, [ln["mes"] for ln in linhas]) if estado == "SUCCEEDED" else []:
                out.append({"id": f"{p}={de}..{ate}", "filtros": {}, "periodos": {p: [de, ate]}})
                ultimo[p] = [de, ate]
    vistos = set()
    for n in dados["datasets"]:                            # uma combinação por conjunto de filtros que andam juntos
        d = plano["datasets"].get(n)
        if not d:
            continue
        fs = {p: vs[0] for p in d["filtros"] if p in (dados.get("escolhas") or {}) and (vs := _opcoes(plano, dados, p))}
        ps = {p: ultimo[p] for p in d["periodos"] if p in ultimo}
        chave = tuple([*fs, *ps])
        if len(chave) > 1 and chave not in vistos:
            vistos.add(chave)
            out.append({"id": "+".join([*(f"{p}={v}" for p, v in fs.items()), *(f"{p}={a}..{b}" for p, (a, b) in ps.items())]), "filtros": fs, "periodos": ps})
    return out


def usa(d: dict, r: dict) -> bool:
    """A consulta recebe todos os filtros do recorte? Se falta um, ela é outra pergunta. O subtotal fica fora: sem recorte ele já é
    conferido, e aqui gastaria o limite de perguntas dos outros visuais."""
    return not d.get("subtotal") and all(p in d["filtros"] for p in r["filtros"]) and all(p in d["periodos"] for p in r["periodos"])


# ---------- os dois lados ----------

def _leitura(sql: str) -> str:
    import migrar as M
    limpo = re.sub(r"'(?:[^']|'')*'|`[^`]*`", "", sql)
    if not M.SO_LEITURA.match(sql) or ";" in limpo or M.ESCRITA.search(limpo):
        raise SystemExit("recorte: só rodo consulta de leitura (SELECT), uma por vez")
    return sql


def fixar(plano: dict, d: dict, r: dict) -> str:
    """A consulta do React com os parâmetros no lugar. Texto entre aspas não é parâmetro."""
    vs = {p: r["filtros"].get(p, Q.X.TODOS) for p in d["filtros"]}
    for p in d["periodos"]:
        e = plano["escolhas"][p]
        vs[f"{p}_de"], vs[f"{p}_ate"] = r["periodos"].get(p) or (e.get("de") or "1900-01-01", e.get("ate") or "2999-12-31")
    return PARAMETRO.sub(lambda m: Q.X.lit(str(vs[m.group(1)])) if m.group(1) in vs else m.group(0), d["sql"])


def _dax_lit(v, tipo):
    if tipo == "txt":
        return '"' + str(v).replace('"', '""') + '"'
    if tipo == "num" and re.fullmatch(r"-?\d+(\.0+)?", str(v)):
        return str(v).split(".")[0]
    return {"true": "TRUE()", "false": "FALSE()"}.get(str(v).lower()) if tipo == "bool" else None


def pergunta(plano: dict, d: dict, r: dict) -> str | None:
    """A mesma pergunta do visual, em DAX, com os filtros do recorte. None quando não dá para escrever igual."""
    if not d.get("dax_recorte"):
        return None
    fs = []
    for p, v in r["filtros"].items():
        c = plano["escolhas"][p].get("dax")
        x = _dax_lit(v, c["tipo"]) if c else None
        if x is None:
            return None
        fs.append(f"TREATAS({{{x}}}, {c['ref']})")
    for p, (de, ate) in r["periodos"].items():
        c = plano["escolhas"][p].get("dax")
        if not c:
            return None
        dia = lambda x: f"DATE({', '.join(str(int(z)) for z in x.isoformat().split('-'))})"      # noqa: E731
        a, b = dt.date.fromisoformat(de), dt.date.fromisoformat(ate) + dt.timedelta(1)
        fs.append(f"FILTER(ALL({c['ref']}), {c['ref']} >= {dia(a)} && {c['ref']} < {dia(b)})")
    return d["dax_recorte"].replace(Q.MARCA_RECORTE, ", ".join(fs))


def _prontas(dados, n, r) -> list[list]:
    """Linhas que o HTML já tem para uma opção de filtro."""
    d = dados["datasets"][n]
    k = len(d["filtros"])
    alvo = [r["filtros"].get(p, Q.X.TODOS) for p in d["filtros"]]
    return [ln[k:] for ln in d["linhas"] if ln[:k] == alvo]


def assinatura(plano, dados) -> str:
    """Os recortes valem para a leitura e os números com que foram feitos."""
    return hashlib.sha256(json.dumps([{n: d["sql"] for n, d in plano["datasets"].items()}, dados.get("gerado_em")], sort_keys=True).encode()).hexdigest()[:16]


def _ler(pasta):
    return tuple(json.loads((pasta / f).read_text(encoding="utf-8")) for f in ("plano.json", "dados.json"))


def consultar(pasta: pathlib.Path, executar) -> dict:
    """Roda no Databricks os recortes de mês e de combinação e guarda em recortes.json. Só leitura."""
    import migrar as M
    plano, dados = _ler(pasta)
    so = M.S.so_migrado(plano)
    out, fora, feitas = [], [], 0
    for r in com_consulta(so, dados, executar):
        ds = {}
        for n in dados["datasets"]:
            d = so["datasets"].get(n)
            if not d or not usa(d, r):
                continue
            if feitas >= MAX_CONSULTAS:
                fora.append(f"{nome(so, n, r)} · {n}: acima do limite de {MAX_CONSULTAS} consultas")
                continue
            feitas += 1
            estado, erro, linhas = executar(_leitura(fixar(so, d, r)))
            if estado != "SUCCEEDED":
                fora.append(f"{nome(so, n, r)} · {n}: a consulta falhou: {M.limpa(erro)[:200]}")
                continue
            ds[n] = [[M.valor(ln[c], j < d["chaves"]) for j, c in enumerate(d["colunas"])] for ln in linhas]
        if ds:
            out.append({**r, "datasets": ds})
    res = {"assinatura": assinatura(plano, dados), "recortes": out, "fora": fora, "consultas": feitas}
    M.grava(pasta / ARQUIVO, json.dumps(res, ensure_ascii=False, default=str) + "\n")
    planilha(pasta)
    return res


def nome(plano, n, r) -> str:
    return Q.contexto(plano, n, r)


def todos(pasta) -> tuple[dict, dict, list[dict], list[str]]:
    """(plano, dados, recortes com as linhas do Databricks, o que ficou de fora)"""
    import migrar as M
    plano, dados = _ler(pasta)
    so = M.S.so_migrado(plano)
    rs, fora = por_filtro(so, dados)
    for r in rs:
        r["datasets"] = {n: _prontas(dados, n, r) for n in dados["datasets"] if n in so["datasets"] and usa(so["datasets"][n], r)}
    f = pasta / ARQUIVO
    if f.exists():
        x = json.loads(f.read_text(encoding="utf-8"))
        if x["assinatura"] == assinatura(plano, dados):
            rs, fora = x["recortes"] + rs, fora + x["fora"]
        else:
            fora.append("meses e combinações: são de uma consulta anterior; rode `migrar.py recortes` de novo")
    elif any(d["periodos"] or len(d["filtros"]) > 1 for d in so["datasets"].values()):
        fora.append("meses e combinações: ainda não consultados (`migrar.py recortes`)")
    return so, dados, rs, fora


def _pontos(so, dados, rs) -> list[dict]:
    """Para quem confere à mão: os números soltos (cartões e totais) de alguns recortes."""
    import migrar as M
    base = [x for x in M.linhas_da_planilha(so, dados) if not x["chave"]]
    out = []
    for r in rs[:MAX_PLANILHA]:
        for x in base:
            ls = r["datasets"].get(x["dataset"])
            y = ls[0][so["datasets"][x["dataset"]]["colunas"].index(x["coluna"])] if ls else None
            if isinstance(y, (int, float)):
                out.append({**x, "x": y, "recorte": M.limpa(nome(so, x["dataset"], r)), "id": r["id"]})
    return out


def _chave(r):
    return r["recorte"], r["pagina"], r["visual"], r["valor"]


def _anotado(pasta) -> dict:
    f = pasta / "RECORTES.csv"
    if not f.exists():
        return {}
    with f.open(encoding="utf-8-sig", newline="") as a:
        return {_chave(r): (r["power_bi"] or "").strip() for r in csv.DictReader(a, delimiter=";")}


def planilha(pasta):
    """RECORTES.csv: só para o relatório que veio de arquivo. O que já foi anotado no mesmo recorte continua."""
    import migrar as M
    so, dados, rs, _ = todos(pasta)
    antes, ps = _anotado(pasta), _pontos(so, dados, rs)
    if not ps:                             # sem recorte nesta leitura, o que ficou no arquivo é de outra
        if antes:
            (pasta / "RECORTES.csv").replace(pasta / "RECORTES.anterior.csv")
        else:
            (pasta / "RECORTES.csv").unlink(missing_ok=True)
        return
    with (pasta / "RECORTES.csv").open("w", encoding="utf-8-sig", newline="") as a:
        w = csv.writer(a, delimiter=";")
        w.writerow(["recorte", "pagina", "visual", "valor", "databricks", "power_bi"])
        for r in ps:
            w.writerow([*(M.limpa(x) for x in _chave(r)), f"{r['x']:.6f}".rstrip("0").rstrip(".").replace(".", ","), antes.get(tuple(M.limpa(x) for x in _chave(r)), "")])


def comparar(pasta: pathlib.Path, perguntar=None) -> tuple[list[dict], list[str]]:
    """[{id, nome, iguais, diferentes, consultas, exemplo}] e o que não foi conferido. Pelo link, pergunta sozinho."""
    import migrar as M
    so, dados, rs, fora = todos(pasta)
    out, feitas, estourou, sem = [], 0, 0, set()
    if not perguntar:
        dito, por = _anotado(pasta), {}
        for r in rs:
            for n, ls in r["datasets"].items():
                d = so["datasets"][n]
                for k, q in M.repetidas(d, ls).items():
                    por.setdefault(r["id"], (M.limpa(nome(so, n, r)), []))[1].extend(M._repetida(n, d, j, k, q, 1) for j in range(d["chaves"], len(d["colunas"])))
        for x in _pontos(so, dados, rs):
            v = dito.get(tuple(M.limpa(z) for z in _chave(x)), "")
            if v.strip().casefold() in M.VAZIOS:      # aqui o Databricks sempre tem número
                por.setdefault(x["id"], (x["recorte"], []))[1].append({"rotulo": x["valor"], "chave": [], "databricks": x["x"], "power_bi": None, "igual": False})
                continue
            try:
                y, casas = M.numero(v)
            except M.leitor.Erro as e:
                raise M.leitor.Erro(f"RECORTES.csv, {x['recorte']} · {x['valor']}: {e}") from None
            if y is not None:
                por.setdefault(x["id"], (x["recorte"], []))[1].append({"rotulo": x["valor"], "chave": [], "databricks": x["x"], "power_bi": y, "igual": M._bate(x["x"], y, 0.5000001 * 10 ** -casas)})
        for i, (n, cs) in por.items():
            out.append(_resumo(i, n, cs, len({c["rotulo"] for c in cs})))
        if rs and len(out) < len(rs):
            fora.append(f"{len(rs) - len(out)} recorte(s) sem valor do Power BI: use o link ou anote em RECORTES.csv")
        return out, fora
    for r in rs:
        cs, n_ds, rot, falhou = [], 0, r["id"], False
        for n, nossas in r["datasets"].items():
            d = so["datasets"][n]
            q = pergunta(so, d, r)
            if not q:
                sem.add(n)
                continue
            if feitas >= MAX_PERGUNTAS:
                estourou += 1
                continue
            feitas += 1
            rot = max(rot if n_ds else "", nome(so, n, r), key=len)
            try:
                certo = perguntar(q)
            except M.leitor.Erro as e:
                fora.append(f"{nome(so, n, r)} · {n}: {e}")
                falhou = True
                continue
            n_ds += 1
            cs += [c for c in M.lado_a_lado(n, d, nossas, certo) if c["databricks"] is not None or c["power_bi"] is not None]
        if cs:
            out.append(_resumo(r["id"], rot, cs, n_ds))
        elif n_ds and not falhou:
            fora.append(f"{rot}: nenhum dos dois lados tem número neste recorte, então ele não prova nada")
    fora += [f"{n}: a pergunta não tem tradução direta para DAX" for n in sorted(sem)]
    if estourou:
        fora.append(f"{estourou} pergunta(s) acima do limite de {MAX_PERGUNTAS} por rodada")
    return out, fora


def _resumo(i, n, cs, consultas) -> dict:
    dif = [c for c in cs if not c["igual"]]
    return {"id": i, "nome": n, "iguais": len(cs) - len(dif), "diferentes": len(dif), "consultas": consultas,
            "exemplo": {k: dif[0][k] for k in ("rotulo", "chave", "databricks", "power_bi")} if dif else None}


if __name__ == "__main__":
    if sys.argv[1:] != ["testar"]:
        sys.exit(print("uso: recortes.py testar") or 2)
    import testes_recortes
    sys.exit(1 if testes_recortes.testar() else 0)

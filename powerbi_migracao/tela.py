"""Filtros combinados e período escolhido no HTML. O arquivo não consulta na hora: aqui se decide que combinações ele leva prontas.

Entram sempre a tela sem filtro e cada opção sozinha. Depois, um grupo de filtros por vez (os menores antes), enquanto couber no
limite (que conta só o que se acrescenta): ou o grupo entra inteiro, ou não entra, e a página diz que não traz aquela combinação em vez de mostrar outro número.

Uso: python3 powerbi_migracao/testes_tela.py   (testes, sem rede)
"""
from __future__ import annotations

import calendar
import itertools
import re

import dax as X

MAX_MESES = 24


def periodos(com_dado: list) -> list[tuple[str, str, str]]:
    """(rótulo, de, até): os anos com dado, do mais novo ao mais velho, e depois os últimos meses com dado."""
    ms = sorted({str(m)[:7] for m in com_dado if m}, reverse=True)
    anos = list(dict.fromkeys(m[:4] for m in ms))
    return [(a, f"{a}-01-01", f"{a}-12-31") for a in anos] + [
        (f"{m[5:]}/{m[:4]}", f"{m}-01", f"{m}-{calendar.monthrange(int(m[:4]), int(m[5:]))[1]:02d}") for m in ms[:MAX_MESES]]


def _texto(v) -> str:
    """Texto sem aspas nem barra dentro: o Databricks e o DuckDB leem esses dois de jeitos diferentes."""
    ps = [f"chr({ord(x)})" if x in ("'", "\\") else f"'{x}'" for x in re.split(r"(['\\])", str(v)) if x] or ["''"]
    return ps[0] if len(ps) == 1 else f"concat({', '.join(ps)})"


def combinacoes(eixos: list[dict], esc: dict, pers: dict, escolhas: dict, maximo: int) -> tuple[list[list[str]], list[list]]:
    """(grupos de filtros combinados, combinações). Cada combinação tem um item por eixo: o texto, ou (rótulo, de, até) no período.
    Sem nenhum grupo que caiba, devolve vazio: a consulta de um filtro por vez já resolve."""
    if any(e["p"] not in (escolhas if e["periodo"] else esc) for e in eixos):      # filtro sem lista (dado pessoal ou consulta que falhou): não dá para montar
        return [], []
    ops, abre = {}, []
    for e in eixos:
        p = e["p"]
        x = escolhas[p]
        ops[p] = list(pers.get(p) or []) if e["periodo"] else [v for v in esc.get(p) or [] if v is not None and v != X.TODOS]
        abre.append((X.TODOS, x.get("de") or "1900-01-01", x.get("ate") or "2999-12-31") if e["periodo"] and (x.get("de") or x.get("ate"))
                    else (X.TODOS, None, None) if e["periodo"] else X.TODOS)
    com = [e["p"] for e in eixos if ops[e["p"]]]
    data = {e["p"] for e in eixos if e["periodo"]}

    def linhas(g):
        return [list(c) for c in itertools.product(*[ops[e["p"]] if e["p"] in g else [a] for e, a in zip(eixos, abre)])]
    sempre = [()] + [(p,) for p in com if p not in data]
    total, grupos = 0, []                                      # as de sempre não contam: o HTML já as levava
    for g in sorted((g for k in range(1, len(com) + 1) for g in itertools.combinations(com, k) if len(g) > 1 or g[0] in data), key=lambda g: (len(g), _tamanho(g, ops))) if len(com) <= 12 else []:
        if total + _tamanho(g, ops) <= maximo:
            total += _tamanho(g, ops)
            grupos.append(list(g))
    return (grupos, [c for g in [*sempre, *grupos] for c in linhas(g)]) if grupos else ([], [])


def _tamanho(g, ops) -> int:
    n = 1
    for p in g:
        n *= len(ops[p])
    return n


def preencher(sql: str, eixos: list[dict], combos: list[list]) -> str:
    dia = lambda d: f"DATE'{d}'" if d else "CAST(NULL AS DATE)"      # noqa: E731
    ls = [f"({k}, " + ", ".join(f"{_texto(v[0])}, {dia(v[1])}, {dia(v[2])}" if e["periodo"] else _texto(v) for e, v in zip(eixos, c)) + ")" for k, c in enumerate(combos)]
    return sql.replace(X.COMBINACOES, ", ".join(ls))


def separar(eixos: list[dict], grupos: list[list[str]], linhas: list[dict]) -> tuple[list[dict], list[dict]]:
    """(linhas de um filtro por vez, com as colunas de sempre; linhas das combinações, com a posição de cada eixo em `eixos_`)."""
    quais, base, extra = {frozenset(g) for g in grupos}, [], []
    soltos = [i for i, e in enumerate(eixos) if not e["periodo"]]
    for ln in linhas:
        vs = [ln[f"filtro_{i + 1}"] for i in range(len(eixos))]
        if frozenset(e["p"] for e, v in zip(eixos, vs) if v != X.TODOS) in quais:
            extra.append({**ln, "eixos_": vs})
        else:
            base.append({**ln, **{f"filtro_{k + 1}": vs[i] for k, i in enumerate(soltos)}})
    return base, extra

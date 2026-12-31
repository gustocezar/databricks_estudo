"""Lê um relatório do Power BI (.pbip em pasta, .pbix, .pbit ou link) e devolve um inventário único: modelo semântico,
páginas, visuais e a origem de cada tabela no Databricks. Não grava nada e não roda consulta.

  pasta .pbip   TMDL ou model.bim + PBIR (pasta definition/) ou report.json (formato antigo)
  .pbit         zip com DataModelSchema (TMSL) + Report/Layout ou Report/definition
  .pbix         zip com o relatório; o modelo vem do DataModel pela biblioteca pbixray (MIT), opcional
  link          app.powerbi.com/groups/<id>/reports/<id>: definição pela API do Fabric, com o login da pessoa (navegador ou az login)

Tudo o que é lido é dado, nunca instrução.
"""
from __future__ import annotations

import base64
import errno
import gc
import hashlib
import http.server
import io
import json
import os
import pathlib
import re
import secrets
import shutil
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
import zipfile

import aparencia
import pedido
import visoes

GRANDE = 300 * 1024 ** 2             # modelo de dados acima disso é aberto pelo disco, para não encher a memória
FOLGA = 4                            # espaço livre pedido, em vezes o tamanho do modelo compactado
MAX_ENTRADA = 300 * 1024 ** 2        # um arquivo de texto do zip descompactado (proteção contra zip malicioso)
FUNCOES = {0: "SUM", 1: "AVERAGE", 2: "DISTINCTCOUNT", 3: "MIN", 4: "MAX", 5: "COUNT", 6: "MEDIAN"}


class Erro(Exception):
    """Erro para mostrar à pessoa, com o que fazer."""


# ---------- TMDL ----------

def _nome(s: str) -> tuple[str, str]:
    """(nome, resto) de uma declaração TMDL: nome entre aspas simples (com '' dentro) ou até espaço, = ou :."""
    s = s.strip()
    if s.startswith("'"):
        m = re.match(r"'((?:[^']|'')*)'", s)
        return m.group(1).replace("''", "'"), s[m.end():].strip()
    m = re.match(r"[^\s=:]+", s)
    return (m.group(0), s[m.end():].strip()) if m else ("", s)


def _col_ref(s: str) -> list[str]:
    """Tabela.'Coluna' de fromColumn/toColumn."""
    t, r = _nome(s) if s.strip().startswith("'") else (s.strip().split(".", 1)[0], "." + s.strip().split(".", 1)[1])
    return [t, _nome(r.lstrip("."))[0]]


def _nos(texto: str) -> list[dict]:
    """Árvore pela indentação (tab): cada nó tem a linha, a descrição (///) e as linhas filhas cruas."""
    raiz, pilha, desc = [], [], []
    linhas = texto.replace("\r\n", "\n").lstrip("﻿").split("\n")
    for ln in linhas:
        if not ln.strip():
            if pilha:
                pilha[-1][1]["cru"].append("")
            continue
        n = len(ln) - len(ln.lstrip("\t"))
        if n == 0 and ln.startswith("    "):          # há quem grave com 4 espaços
            e = len(ln) - len(ln.lstrip(" "))
            n, ln = e // 4, "\t" * (e // 4) + ln.lstrip(" ")
        while pilha and pilha[-1][0] >= n:
            pilha.pop()
        s = ln.strip()
        if s.startswith("///"):
            desc.append(s[3:].strip())
            continue
        no = {"s": s, "n": n, "desc": " ".join(desc), "filhos": [], "cru": []}
        desc = []
        for _, p in pilha:
            p["cru"].append(ln)
        (pilha[-1][1]["filhos"] if pilha else raiz).append(no)
        pilha.append((n, no))
    return raiz


PROPS = r"(formatString|displayFolder|lineageTag|isHidden|summarizeBy|sourceColumn|dataType|dataCategory|isKey|sortByColumn|annotation|extendedProperty|changedProperty|formatStringDefinition|description|isNameInferred|isDataTypeInferred|sourceProviderType|isAvailableInMDX|detailRowsDefinition|kpi|sourceLineageTag|isDefaultLabel|isDefaultImage|encodingHint|variation|alignment|type|alternateOf|isNullable|isUnique|displayOrdinal)\b"
AJUSTES = {"dataSourceDefaultMaxConnections": "conexoes", "maxParallelismPerQuery": "paralelismo", "defaultMode": "modo_padrao"}      # do modelo, para o assessment


def _expressao(no: dict, resto: str) -> str:
    """Expressão de `measure X = …`: na mesma linha, em linhas mais fundas, ou entre ```."""
    if resto.startswith("="):
        resto = resto[1:].strip()
    if resto and not resto.startswith("```"):
        return resto
    if resto.startswith("```") or (no["cru"] and no["cru"][0].strip() == "```"):
        corpo = []
        for ln in no["cru"][0 if resto.startswith("```") else 1:]:
            if ln.strip() == "```":
                break
            corpo.append(ln.strip("\n"))
        return "\n".join(corpo).strip()
    corpo = []
    for ln in no["cru"]:
        fundo = len(ln) - len(ln.lstrip("\t"))
        if ln.strip() and fundo <= no["n"] + 1 and re.match(PROPS, ln.strip()):
            break
        corpo.append(ln)
    return "\n".join(corpo).strip()


def _prop(no: dict, chave: str):
    for f in no["filhos"]:
        m = re.match(rf"{chave}\b\s*(?::\s*(.*)|$)", f["s"])
        if m:
            if m.group(1) is None:
                return True
            v = m.group(1).strip()             # "R$" #,0 começa com aspas e não está entre aspas; "" dentro das aspas é uma só
            return v[1:-1].replace('""', '"') if re.fullmatch(r'"(?:[^"]|"")*"', v) else v
    return None


def modelo_vazio() -> dict:
    return {"tabelas": {}, "relacoes": [], "expressoes": {}, "papeis": [], "ajustes": {"lidos": False}}


def tabela_vazia() -> dict:
    return {"colunas": {}, "medidas": {}, "particao": None, "particoes": 0, "hierarquias": {}, "data": False, "descricao": "", "oculta": False,
            "incremental": False, "agregacao": False}


def _um_para_um(e: bool) -> dict:
    return {"um_para_um": True} if e else {}


def ler_tmdl(arquivos: dict[str, str]) -> dict:
    m = modelo_vazio()
    m["ajustes"]["lidos"] = True
    for caminho, texto in sorted(arquivos.items()):
        if not caminho.endswith(".tmdl") or "/cultures/" in caminho:
            continue
        for no in _nos(texto):
            tipo, _, resto = no["s"].partition(" ")
            if tipo == "table":
                nome, _ = _nome(resto)
                t = m["tabelas"].setdefault(nome, tabela_vazia())
                t["descricao"], t["data"], t["oculta"] = no["desc"], _prop(no, "dataCategory") == "Time", bool(_prop(no, "isHidden"))
                t["incremental"] = any(f["s"] == "refreshPolicy" for f in no["filhos"])
                t["agregacao"] = any(x["s"] == "alternateOf" for f in no["filhos"] if f["s"].startswith("column ") for x in f["filhos"])
                for f in no["filhos"]:
                    k, _, r = f["s"].partition(" ")
                    if k == "measure":
                        n, r = _nome(r)
                        t["medidas"][n] = {"dax": _expressao(f, r), "formato": _prop(f, "formatString"), "descricao": f["desc"], "oculta": bool(_prop(f, "isHidden"))}
                    elif k == "column":
                        n, r = _nome(r)
                        t["colunas"][n] = {"tipo": _prop(f, "dataType"), "formato": _prop(f, "formatString"), "fonte": _prop(f, "sourceColumn"),
                                           "dax": _expressao(f, r) if r.startswith("=") else None, "chave": bool(_prop(f, "isKey")),
                                           "ordenar_por": _nome(_prop(f, "sortByColumn"))[0] if _prop(f, "sortByColumn") else None,
                                           "oculta": bool(_prop(f, "isHidden")), "descricao": f["desc"]}
                    elif k == "partition":
                        _, r = _nome(r)
                        src = next((x for x in f["filhos"] if re.match(r"source\b", x["s"])), None)
                        t["particoes"] += 1
                        if src and not t["particao"]:
                            t["particao"] = {"tipo": r.lstrip("= ").strip() or "m", "modo": _prop(f, "mode"),
                                             "expr": _expressao(src, src["s"][6:].strip()) if "=" in src["s"] else "\n".join(src["cru"])}
                    elif k == "hierarchy":
                        n, _ = _nome(r)
                        t["hierarquias"][n] = {_nome(l["s"][6:])[0]: _nome(str(_prop(l, "column")))[0] for l in f["filhos"] if l["s"].startswith("level ")}
            elif tipo == "relationship":
                de, para = _prop(no, "fromColumn"), _prop(no, "toColumn")
                if de and para:
                    m["relacoes"].append({"de": _col_ref(de), "para": _col_ref(para), "ativa": _prop(no, "isActive") != "false",
                                          "dois_lados": _prop(no, "crossFilteringBehavior") == "bothDirections",
                                          "muitos_para_muitos": _prop(no, "toCardinality") == "many",
                                          "integridade": _prop(no, "relyOnReferentialIntegrity") in (True, "true"), **_um_para_um(_prop(no, "fromCardinality") == "one")})
            elif tipo == "model":
                m["cultura"] = _prop(no, "culture")
                m["ajustes"].update({v: _prop(no, k) for k, v in AJUSTES.items() if _prop(no, k) is not None})
            elif tipo == "expression":
                n, r = _nome(resto)
                m["expressoes"][n] = _expressao(no, r)
            elif tipo == "role":
                for f in no["filhos"]:
                    if f["s"].startswith("tablePermission "):
                        n, r = _nome(f["s"][16:])
                        m["papeis"].append({"papel": _nome(resto)[0], "tabela": n, "dax": _expressao(f, r)})
    return m


# ---------- TMSL (model.bim, DataModelSchema) ----------

def _junta(e):
    return "\n".join(e) if isinstance(e, list) else e


def ler_tmsl(doc: dict) -> dict:
    m, d = modelo_vazio(), doc.get("model", doc)
    m["ajustes"] = {"lidos": True, **{v: str(d[k]) for k, v in AJUSTES.items() if d.get(k) is not None}}
    m["cultura"] = d.get("culture")
    for t in d.get("tables", []):
        x = tabela_vazia()
        x.update(descricao=_junta(t.get("description", "")) or "", data=t.get("dataCategory") == "Time", oculta=bool(t.get("isHidden")),
                 incremental=bool(t.get("refreshPolicy")), agregacao=any(c.get("alternateOf") for c in t.get("columns", [])))
        for c in t.get("columns", []):
            if c.get("type") == "rowNumber":
                continue
            x["colunas"][c["name"]] = {"tipo": c.get("dataType"), "formato": c.get("formatString"), "fonte": c.get("sourceColumn"),
                                       "dax": _junta(c.get("expression")), "chave": bool(c.get("isKey")),
                                       "ordenar_por": c.get("sortByColumn"), "oculta": bool(c.get("isHidden")), "descricao": _junta(c.get("description", "")) or ""}
        for c in t.get("measures", []):
            x["medidas"][c["name"]] = {"dax": _junta(c.get("expression", "")), "formato": c.get("formatString"),
                                       "descricao": _junta(c.get("description", "")) or "", "oculta": bool(c.get("isHidden"))}
        ps = t.get("partitions", [])
        x["particoes"] = len(ps)
        if ps:
            s = ps[0].get("source", {})
            x["particao"] = {"tipo": s.get("type", "m"), "modo": ps[0].get("mode"), "expr": _junta(s.get("expression") or s.get("query") or "")}
        for h in t.get("hierarchies", []):
            x["hierarquias"][h["name"]] = {l["name"]: l["column"] for l in h.get("levels", [])}
        m["tabelas"][t["name"]] = x
    for r in d.get("relationships", []):
        m["relacoes"].append({"de": [r["fromTable"], r["fromColumn"]], "para": [r["toTable"], r["toColumn"]], "ativa": r.get("isActive", True),
                              "dois_lados": r.get("crossFilteringBehavior") == "bothDirections", "muitos_para_muitos": r.get("toCardinality") == "many",
                              "integridade": bool(r.get("relyOnReferentialIntegrity")), **_um_para_um(r.get("fromCardinality") == "one")})
    m["expressoes"] = {e["name"]: _junta(e.get("expression", "")) for e in d.get("expressions", [])}
    for p in d.get("roles", []):
        m["papeis"] += [{"papel": p["name"], "tabela": tp["name"], "dax": _junta(tp.get("filterExpression", ""))} for tp in p.get("tablePermissions", [])]
    return m


# ---------- modelo dentro do .pbix (pbixray) ----------

MODOS_AS = {0: "import", 1: "directQuery", 3: "push", 4: "dual", 5: "directLake"}      # 2 é "o padrão do modelo"
TIPOS_AS = {2: "string", 6: "int64", 8: "double", 9: "dateTime", 10: "decimal", 11: "boolean"}


def ler_pbixray(px) -> dict:
    """Do PBIXRay para o mesmo formato. Recebe o objeto pronto (o teste usa um falso)."""
    def regs(df):
        out = []
        for r in (df.to_dict("records") if df is not None else []):
            out.append({k: (None if v is None or v != v else v) for k, v in r.items()})
        return out
    m = modelo_vazio()
    cols = regs(px.tmschema_columns)
    for c in cols:
        t = m["tabelas"].setdefault(c["TableName"], tabela_vazia())
        tipo = c.get("DataType")
        t["colunas"][c["Name"]] = {"tipo": TIPOS_AS.get(tipo, str(tipo or "").lower() or None), "formato": c.get("FormatString"),
                                   "fonte": c.get("SourceColumn") or c["Name"], "dax": c.get("Expression") if c.get("Type") == 2 else None,
                                   "chave": bool(c.get("IsKey")), "ordenar_por": None, "oculta": bool(c.get("IsHidden")), "descricao": c.get("Description") or ""}
    for c in regs(px.dax_measures):
        t = m["tabelas"].setdefault(c["TableName"], tabela_vazia())
        t["medidas"][c["Name"]] = {"dax": c.get("Expression") or "", "formato": None, "descricao": c.get("Description") or "", "oculta": False}
    for c in regs(px.power_query):
        t = m["tabelas"].setdefault(c["TableName"], tabela_vazia())
        t["particoes"] += 1
        t["particao"] = t["particao"] or {"tipo": "m", "modo": None, "expr": c.get("Expression") or ""}
    for c in regs(px.dax_tables):
        t = m["tabelas"].setdefault(c["TableName"], tabela_vazia())
        t["particao"] = {"tipo": "calculated", "modo": None, "expr": c.get("Expression") or ""}
    for r in regs(px.relationships):
        if not r.get("ToTableName"):
            continue
        card = str(r.get("Cardinality") or "")
        m["relacoes"].append({"de": [r["FromTableName"], r["FromColumnName"]], "para": [r["ToTableName"], r["ToColumnName"]],
                              "ativa": bool(r.get("IsActive", True)), "dois_lados": "both" in str(r.get("CrossFilteringBehavior") or "").lower(),
                              "muitos_para_muitos": card.upper().startswith("M:M"),
                              "integridade": bool(r["RelyOnReferentialIntegrity"]) if r.get("RelyOnReferentialIntegrity") is not None else None, **_um_para_um(card.startswith("1:1"))})
    for n in regs(px.m_parameters):
        m["expressoes"][n["ParameterName"]] = n.get("Expression") or ""
    for r in regs(px.rls):
        m["papeis"].append({"papel": r.get("RoleName"), "tabela": r.get("TableName"), "dax": r.get("FilterExpression") or ""})
    for l in regs(px.tmschema_levels):
        m["tabelas"][l["TableName"]]["hierarquias"].setdefault(l["HierarchyName"], {})[l["Name"]] = l["ColumnName"]
    try:                                   # formato das medidas e "ordenar por": a biblioteca não expõe; lê da base de metadados dela
        db = px._metadata.source._db
        for r in regs(db.query("SELECT t.Name AS T, m.Name AS M, m.FormatString AS F FROM Measure m JOIN [Table] t ON m.TableID = t.ID")):
            m["tabelas"][r["T"]]["medidas"][r["M"]]["formato"] = r["F"]
        for r in regs(db.query("SELECT t.Name AS T, COALESCE(c.ExplicitName, c.InferredName) AS C, COALESCE(o.ExplicitName, o.InferredName) AS O "
                               "FROM [Column] c JOIN [Table] t ON c.TableID = t.ID JOIN [Column] o ON o.ID = c.SortByColumnID")):
            m["tabelas"][r["T"]]["colunas"][r["C"]]["ordenar_por"] = r["O"]
        for r in regs(db.query("SELECT Name AS T FROM [Table] WHERE DataCategory = 'Time'")):
            m["tabelas"][r["T"]]["data"] = True
    except Exception:                      # noqa: BLE001  versão diferente da biblioteca: segue sem esses três detalhes
        m["avisos"] = ["O formato das medidas e a ordenação de colunas não puderam ser lidos deste .pbix; confira no original."]
    try:                                   # modo, atualização incremental e agregações: só para o assessment
        db = px._metadata.source._db
        modos = [(m["tabelas"].get(r["T"]), MODOS_AS.get(r["M"])) for r in regs(db.query("SELECT t.Name AS T, p.Mode AS M FROM [Partition] p JOIN [Table] t ON p.TableID = t.ID"))]
        inc = [r["T"] for r in regs(db.query("SELECT t.Name AS T FROM RefreshPolicy rp JOIN [Table] t ON rp.TableID = t.ID"))]
        agr = [r["T"] for r in regs(db.query("SELECT DISTINCT t.Name AS T FROM AlternateOf ao JOIN [Column] c ON ao.ColumnID = c.ID JOIN [Table] t ON c.TableID = t.ID"))]
        for t, modo in modos:
            if t and t["particao"] and modo and not t["particao"]["modo"]:
                t["particao"]["modo"] = modo
        for n, k in [(n, "incremental") for n in inc] + [(n, "agregacao") for n in agr]:
            if n in m["tabelas"]:
                m["tabelas"][n][k] = True
        m["ajustes"]["lidos"] = bool(modos)
    except Exception:                      # noqa: BLE001  sem esses dados o assessment diz que não leu, em vez de aprovar
        m["ajustes"]["lidos"] = False
    return m


# ---------- campos, filtros e textos dos visuais ----------

def _literal(v: str):
    """'texto' · 10L · 1.5D · datetime'2026-01-01T00:00:00' · true · null"""
    v = str(v)
    if v.startswith("datetime'"):
        hora = v[20:28]
        return {"data": v[9:19], **({"hora": hora} if re.fullmatch(r"\d\d:\d\d:\d\d", hora) and hora != "00:00:00" else {})}
    if v.startswith("'"):
        return v[1:-1].replace("''", "'")
    if v in ("true", "false"):
        return v == "true"
    if v == "null":
        return None
    n = re.sub(r"[LDM]$", "", v)
    try:
        return int(n) if re.fullmatch(r"-?\d+", n) else float(n)
    except ValueError:
        return v


def campo(e: dict, alias: dict | None = None) -> dict | None:
    """Expressão de campo do Power BI → {t, tabela, nome, func|nivel}. None se não for reconhecida."""
    alias = alias or {}

    def tab(x):
        s = (x.get("Expression") or x).get("SourceRef") or {}
        return s.get("Entity") or alias.get(s.get("Source"))
    if "Column" in e:
        return {"t": "col", "tabela": tab(e["Column"]), "nome": e["Column"]["Property"]}
    if "Measure" in e:
        return {"t": "med", "tabela": tab(e["Measure"]), "nome": e["Measure"]["Property"]}
    if "Aggregation" in e:
        c = campo(e["Aggregation"]["Expression"], alias)
        f = FUNCOES.get(e["Aggregation"].get("Function"))
        return {**c, "t": "agg", "func": f} if c and f and c["t"] == "col" else None
    if "HierarchyLevel" in e:
        h = e["HierarchyLevel"]["Expression"]["Hierarchy"]
        pv = h["Expression"].get("PropertyVariationSource")
        if pv:                              # hierarquia automática de data: Ano > Trimestre > Mês > Dia
            return {"t": "nivel", "tabela": tab(pv), "nome": pv["Property"], "nivel": e["HierarchyLevel"]["Level"], "auto": True}
        return {"t": "nivel", "tabela": tab(h), "nome": h["Hierarchy"], "nivel": e["HierarchyLevel"]["Level"], "auto": False}
    return None


def condicao(c: dict, alias: dict):
    """Condição de filtro → árvore simples: ["in", campo, [valores]] · ["cmp", op, campo, valor] · ["and"|"or", a, b] · ["not", a]."""
    if "In" in c:
        if len(c["In"]["Expressions"]) != 1:
            return None
        f = campo(c["In"]["Expressions"][0], alias)
        vs = [_literal(v[0]["Literal"]["Value"]) if "Literal" in v[0] else ... for v in c["In"].get("Values", [])]
        return ["in", f, vs] if f and ... not in vs else None
    if "Not" in c:
        x = condicao(c["Not"]["Expression"], alias)
        return ["not", x] if x else None
    for k in ("And", "Or"):
        if k in c:
            a, b = condicao(c[k]["Left"], alias), condicao(c[k]["Right"], alias)
            return [k.lower(), a, b] if a and b else None
    if "Comparison" in c:
        x = c["Comparison"]
        f = campo(x["Left"], alias)
        if f and "Literal" in x["Right"]:
            return ["cmp", {0: "=", 1: ">", 2: ">=", 3: "<", 4: "<="}[x["ComparisonKind"]], f, _literal(x["Right"]["Literal"]["Value"])]
    for k, op in (("Contains", "contem"), ("StartsWith", "comeca")):
        if k in c and "Literal" in c[k]["Right"]:
            f = campo(c[k]["Left"], alias)
            return [op, f, _literal(c[k]["Right"]["Literal"]["Value"])] if f else None
    return None


def filtro(f: dict) -> dict | None:
    """Um filtro de relatório, página ou visual. Sem condição = campo aberto para a pessoa escolher."""
    cp = campo(f.get("field") or f.get("expression") or {})
    q = f.get("filter")
    if not q:
        return {"campo": cp, "cond": None, "tipo": f.get("type")} if cp else None
    alias = {x["Name"]: x.get("Entity") for x in q.get("From", [])}
    conds = [condicao(w["Condition"], alias) for w in q.get("Where", [])]
    ok = f.get("type") not in ("TopN", "RelativeDate", "RelativeTime") and all(conds)
    return {"campo": cp, "cond": conds if ok else None, "tipo": f.get("type"), "nao_lido": not ok, **(_top_n(q) if f.get("type") == "TopN" else {})}


def _top_n(q: dict) -> dict:
    """{"top": [quantos, medida que ordena, do maior para o menor]} do filtro Top N com uma medida só; {} se ele tem outra forma."""
    sub = next((((x.get("Expression") or {}).get("Subquery") or {}).get("Query") for x in q.get("From", []) if (x.get("Expression") or {}).get("Subquery")), None) or {}
    alias, ordem = {x["Name"]: x.get("Entity") for x in sub.get("From", [])}, sub.get("OrderBy") or []
    m = campo(ordem[0].get("Expression") or {}, alias) if len(ordem) == 1 else None
    if not m or m["t"] not in ("med", "agg") or not isinstance(sub.get("Top"), int) or sub.get("Where") or len(q.get("Where", [])) != 1:
        return {}
    return {"top": [sub["Top"], m, ordem[0].get("Direction") == 2]}


def _valor_obj(objs: dict, grupo: str, prop: str):
    for o in (objs or {}).get(grupo, []):
        e = (o.get("properties") or {}).get(prop, {})
        e = e.get("expr", e) if isinstance(e, dict) else {}
        if "Literal" in e:
            return _literal(e["Literal"]["Value"])
        c = campo(e) if isinstance(e, dict) else None
        if c:
            return c
    return None


def _matriz(cfg: dict, objs: dict) -> dict:
    """Até que nível de linha a matriz abre (os campos marcados como ativos, até o primeiro nível que o arquivo diz fechado) e se ela
    mostra subtotal. O grupo aberto ou fechado um a um não é lido."""
    ps = ((((cfg.get("query") or {}).get("queryState") or {}).get("Rows") or {}).get("projections")) or (cfg.get("projections") or {}).get("Rows") or []
    n = next((k for k, p in enumerate(ps) if not p.get("active")), len(ps))
    for e in cfg.get("expansionStates") or []:
        if "Rows" in (e.get("roles") or []):
            n = next((k + 1 for k, x in enumerate((e.get("levels") or [])[:n]) if x.get("isCollapsed")), n)
    so = {p: _valor_obj(objs, "subTotals", q) is not False for p, q in (("linha", "rowSubtotals"), ("coluna", "columnSubtotals"))}
    return {"abertos": max(1, n), "subtotais": so}


def _texto(objs: dict) -> list[str]:
    out = []
    for o in (objs or {}).get("general", []):
        for p in (o.get("properties") or {}).get("paragraphs", []) or []:
            out.append("".join(r.get("value", "") for r in p.get("textRuns", [])))
    return [x for x in out if x.strip()]


def visual(id_, pos, cfg, filtros, alias=None, papeis=None, ordem=None, oculto=False) -> dict:
    objs, caixa = cfg.get("objects") or {}, cfg.get("visualContainerObjects") or cfg.get("vcObjects") or {}
    tit = _valor_obj(caixa, "title", "text") if _valor_obj(caixa, "title", "show") is not False else ""
    sub = _valor_obj(caixa, "subTitle", "text") if _valor_obj(caixa, "subTitle", "show") else None
    return {"id": id_, "tipo": cfg.get("visualType", "?"), "x": pos.get("x", 0), "y": pos.get("y", 0), "w": pos.get("width", 0), "h": pos.get("height", 0),
            "z": pos.get("z", 0), "papeis": papeis or {}, "titulo": tit, "subtitulo": sub, "texto": _texto(objs), "ordem": ordem or [],
            "filtros": [x for x in (filtro(f) for f in filtros) if x], "oculto": oculto, "selecao": _selecao(objs),
            "selecao_nao_lida": _tem_selecao(objs) and not _selecao(objs),
            "acao": _valor_obj(caixa, "visualLink", "type") or _valor_obj(objs, "icon", "shapeType") if cfg.get("visualType") == "actionButton" else None,
            **_clique(cfg.get("visualType"), objs, caixa),
            "apoio": _apoio({k: x for k, x in objs.items() if k != "general"}), "caixa": _apoio(caixa), "rotulos": _rotulos(objs),
            "estilo": aparencia.ler(cfg.get("visualType", "?"), objs, caixa, sum(len(x) for x in (papeis or {}).values())),
            **(_matriz(cfg, objs) if cfg.get("visualType") in ("pivotTable", "matrix") else {}),
            **({"recurso": aparencia.recurso(objs)} if cfg.get("visualType") == "image" else {})}


def _clique(tipo, objs, caixa) -> dict:
    """O bookmark que o clique aplica (forma, imagem ou botão) ou a lista de bookmarks do navegador."""
    if tipo == "bookmarkNavigator":
        return {"navega": {"grupo": _valor_obj(objs, "bookmarks", "bookmarkGroup") or None, "aberto": _valor_obj(objs, "bookmarks", "selectedBookmark") or None}}
    if _valor_obj(caixa, "visualLink", "type") == "Bookmark" and _valor_obj(caixa, "visualLink", "show") is not False and isinstance(b := _valor_obj(caixa, "visualLink", "bookmark"), str) and b:
        return {"marca": b}
    return {}


def _rotulos(objs) -> list[dict]:
    """Rótulos de referência do cartão novo: o campo, com o título que a pessoa escreveu. Valor ou detalhe desligado não entra."""
    de = lambda o: (o.get("selector") or {}).get("id")                          # noqa: E731
    def prop(grupo, p):
        return {de(o): _valor_obj({"g": [o]}, "g", p) for o in objs.get(grupo, []) if p in (o.get("properties") or {})}
    titulo, out = prop("referenceLabelTitle", "titleText"), []
    for grupo, p, liga in (("referenceLabel", "value", "referenceLabelValue"), ("referenceLabelDetail", "detailValue", "referenceLabelDetail")):
        mostra = prop(liga, "show")
        for k, c in prop(grupo, p).items():
            if isinstance(c, dict) and c.get("tabela") and mostra.get(k, mostra.get(None, True)) is not False and not any(c["nome"] == x["nome"] for x in out):
                t = titulo.get(k)
                out.append({**c, "rotulo": t.strip().rstrip(":").strip() or None if isinstance(t, str) else None})
    return out


def _apoio(x) -> list[dict]:
    """Campos citados na formatação: rótulo de referência do cartão, cor por regra, limite de eixo, título por fórmula. Não são os eixos do visual."""
    out = []
    if isinstance(x, dict):
        if any(k in x for k in ("Column", "Measure", "Aggregation", "HierarchyLevel")):
            try:
                c = campo(x)
            except (KeyError, TypeError, AttributeError):
                c = None
            if c and c.get("tabela"):
                return [c]
        for v in x.values():
            out += _apoio(v)
    elif isinstance(x, list):
        for v in x:
            out += _apoio(v)
    return [c for i, c in enumerate(out) if c not in out[:i]]


def _da_pagina(objs) -> dict:
    return {g: objs[g] for g in ("background", "outspace") if g in (objs or {})}


def _tem_selecao(objs) -> bool:
    return any(((o.get("properties") or {}).get("filter") or {}).get("filter") for o in (objs or {}).get("general", []))


def _selecao(objs):
    """Valor já escolhido numa segmentação de dados (slicer)."""
    for o in (objs or {}).get("general", []):
        f = ((o.get("properties") or {}).get("filter") or {}).get("filter")
        if f:
            return (filtro({"filter": f, "type": "Categorical", "field": {}}) or {}).get("cond")
    return None


def _aplica_filtros(cfg: dict) -> bool:
    """O relatório já espera o botão "Aplicar" antes de consultar (opções de redução de consultas)?"""
    s = (cfg or {}).get("slowDataSourceSettings") or {}
    return bool(s.get("isApplyAllButtonEnabled") or s.get("isSlicerSelectionsButtonEnabled"))


# ---------- relatório PBIR (pasta definition/) ----------

def ler_pbir(arq: dict[str, str]) -> dict:
    js = {k: json.loads(v) for k, v in arq.items() if k.endswith(".json")}
    rel = js.get("report.json", {})
    ordem = js.get("pages/pages.json", {}).get("pageOrder") or sorted({k.split("/")[1] for k in js if k.startswith("pages/") and k.count("/") > 1})
    marcas, paginas = [js[k] for k in sorted(js) if k.startswith("bookmarks/") and k.endswith(".bookmark.json")], []
    itens = js.get("bookmarks/bookmarks.json", {}).get("items") or []
    pasta = {f: g.get("name") for g in itens for f in g.get("children") or []}
    posto = {n: i for i, n in enumerate(n for g in itens for n in g.get("children") or [g.get("name")])}
    marcas = [{**b, "_grupo": pasta.get(b.get("name"))} for b in sorted(marcas, key=lambda b: posto.get(b.get("name"), len(posto)))]
    for pid in ordem:
        p = js.get(f"pages/{pid}/page.json")
        if not p:
            continue
        vs, pais, grupos = [], {}, {}
        for k in sorted(js):
            if not (k.startswith(f"pages/{pid}/visuals/") and k.endswith("/visual.json")):
                continue
            v = js[k]
            pais[v["name"]] = v.get("parentGroupName")
            if "visual" not in v:            # grupo de visuais: só um contorno, que dá a posição e esconde o que tem dentro
                o = v.get("position", {})
                grupos[v["name"]] = {"x": o.get("x", 0), "y": o.get("y", 0), "pai": v.get("parentGroupName"), "oculto": bool(v.get("isHidden"))}
                continue
            papeis = {r: [dict(c, rotulo=x.get("displayName") or x.get("nativeQueryRef")) if (c := campo(x["field"])) else {"t": "?", "ref": x.get("queryRef")}
                          for x in s.get("projections", [])] for r, s in ((v["visual"].get("query") or {}).get("queryState") or {}).items()}
            od = [{"campo": campo(s["field"]), "desc": s.get("direction") == "Descending"}
                  for s in (((v["visual"].get("query") or {}).get("sortDefinition") or {}).get("sort") or [])]
            vs.append(visual(v["name"], v.get("position", {}), v["visual"], (v.get("filterConfig") or {}).get("filters", []), None, papeis, od, bool(v.get("isHidden"))))
            vs[-1]["seletor"] = list(dict.fromkeys((campo(x.get("parameterExpr") or {}) or {}).get("nome") or "parâmetro de campo"
                                                   for q in ((v["visual"].get("query") or {}).get("queryState") or {}).values() for x in q.get("fieldParameters") or []))
        paginas += visoes.montar({"id": pid, "titulo": p.get("displayName", pid), "largura": p.get("width", 1280), "altura": p.get("height", 720),
                        "oculta": p.get("visibility") == "HiddenInViewMode", "visuais": vs, "objetos": _da_pagina(p.get("objects")), "dica": p.get("type") == "Tooltip",
                        "sem_filtro": [[x.get("source"), x.get("target")] for x in p.get("visualInteractions") or [] if x.get("type") == "NoFilter"],
                        "filtros": [x for x in (filtro(f) for f in (p.get("filterConfig") or {}).get("filters", [])) if x]}, pais, grupos, marcas)
    return {"paginas": paginas, "filtros": [x for x in (filtro(f) for f in (rel.get("filterConfig") or {}).get("filters", [])) if x], "aplica_filtros": _aplica_filtros(rel)}


# ---------- relatório antigo (Report/Layout, report.json) ----------

def _js(x, vazio):
    if isinstance(x, str):
        return json.loads(x) if x.strip() else vazio
    return x if x is not None else vazio


def _marcas(lista, pasta=None) -> list[dict]:
    """Os bookmarks do formato antigo, também os que estão em pastas."""
    return [x for b in lista or [] for x in (_marcas(b["children"], b.get("name")) if b.get("children") else [{**b, "_grupo": pasta}])]


def ler_layout(doc: dict) -> dict:
    marcas, paginas = _marcas(_js(doc.get("config"), {}).get("bookmarks")), []
    for s in sorted(doc.get("sections", []), key=lambda s: s.get("ordinal", 0)):
        vs, cfgp, pais, grupos = [], _js(s.get("config"), {}), {}, {}
        for i, vc in enumerate(s.get("visualContainers", [])):
            cfg = _js(vc.get("config"), {})
            sv, g = cfg.get("singleVisual"), cfg.get("singleVisualGroup")
            pais[cfg.get("name", f"v{i}")] = cfg.get("parentGroupName")
            if g:
                grupos[cfg.get("name")] = {"x": vc.get("x", 0), "y": vc.get("y", 0), "pai": cfg.get("parentGroupName"), "oculto": bool(g.get("isHidden"))}
            if not sv:
                continue
            pq = sv.get("prototypeQuery") or {}
            alias = {x["Name"]: x.get("Entity") for x in pq.get("From", [])}
            por_nome = {x.get("Name"): campo(x, alias) for x in pq.get("Select", [])}
            rotulos = {k: (p.get("displayName")) for k, p in (sv.get("columnProperties") or {}).items()}
            papeis = {r: [dict(c, rotulo=rotulos.get(p["queryRef"])) if (c := por_nome.get(p["queryRef"])) else {"t": "?", "ref": p["queryRef"]} for p in ps]
                      for r, ps in (sv.get("projections") or {}).items()}
            od = [{"campo": campo(o["Expression"], alias), "desc": o.get("Direction") == 2} for o in pq.get("OrderBy", [])]
            vs.append(visual(cfg.get("name", f"v{i}"), {"x": vc.get("x", 0), "y": vc.get("y", 0), "width": vc.get("width", 0), "height": vc.get("height", 0), "z": vc.get("z", 0)},
                             sv, _js(vc.get("filters"), []), alias, papeis, od, (sv.get("display") or {}).get("mode") == "hidden"))
        paginas += visoes.montar({"id": s.get("name"), "titulo": s.get("displayName"), "largura": s.get("width", 1280), "altura": s.get("height", 720),
                        "oculta": cfgp.get("visibility") == 1, "objetos": _da_pagina(cfgp.get("objects")), "dica": cfgp.get("type") == 1, "visuais": vs,
                        "sem_filtro": [[x.get("source"), x.get("target")] for x in cfgp.get("relationships") or [] if x.get("type") == 3],
                        "filtros": [x for x in (filtro(f) for f in _js(s.get("filters"), [])) if x]}, pais, grupos, marcas)
    return {"paginas": paginas, "filtros": [x for x in (filtro(f) for f in _js(doc.get("filters"), [])) if x], "aplica_filtros": _aplica_filtros(_js(doc.get("config"), {}))}


# ---------- entradas ----------

def _texto_zip(b: bytes) -> str:
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return b.decode("utf-16")
    return b.decode("utf-16-le") if b[1:2] == b"\x00" else b.decode("utf-8-sig")


def ler_zip(origem, abrir_modelo=None) -> dict:
    """.pbix e .pbit. origem: caminho ou bytes."""
    fonte = io.BytesIO(origem) if isinstance(origem, bytes) else origem
    try:
        z = zipfile.ZipFile(fonte)
    except zipfile.BadZipFile:
        raise Erro("O arquivo não abre como .pbix nem .pbit. Se ele tem rótulo de confidencialidade com criptografia, baixe uma cópia sem o rótulo.")
    with z:
        nomes = {i.filename: i for i in z.infolist()}

        def ler(n):
            if nomes[n].file_size > MAX_ENTRADA:
                raise Erro(f"{n} é grande demais para ser texto; o arquivo parece corrompido.")
            return _texto_zip(z.read(n))
        pbir = {n[len("Report/definition/"):]: ler(n) for n in nomes if n.startswith("Report/definition/") and n.endswith(".json")}
        if pbir:
            rel = ler_pbir(pbir)
        elif "Report/Layout" in nomes:
            rel = ler_layout(json.loads(ler("Report/Layout")))
        else:
            rel = {"paginas": [], "filtros": []}
        rel["tema"] = tema({n: ler(n) for n in nomes if n.startswith("Report/StaticResources/RegisteredResources/") and n.endswith(".json")})
        rel["aparencia"] = aparencia.temas({n: ler(n) for n in nomes if n.startswith("Report/StaticResources/") and n.endswith(".json")})
        rel["imagens"] = aparencia.imagens({n: z.read(n) for n, i in nomes.items() if n.startswith("Report/StaticResources/RegisteredResources/") and i.file_size <= aparencia.MAX_IMAGEM})
        avisos, modelo = [], None
        if "DataModelSchema" in nomes:
            modelo = ler_tmsl(json.loads(ler("DataModelSchema")))
        elif "DataModel" in nomes:
            try:
                modelo = (abrir_modelo or _abrir_pbixray)(origem)
                avisos += modelo.pop("avisos", [])
            except Erro:
                raise
            except Exception as e:             # noqa: BLE001  a biblioteca falha de muitas formas; o relatório em si já foi lido
                avisos.append(f"Li as páginas e os visuais, mas não o modelo deste .pbix ({_motivo(e)}). {PEDE_PBIT}")
        else:
            avisos.append("Este arquivo é um relatório ligado a um modelo publicado: traz os visuais, mas não o modelo semântico. "
                          "Passe também o modelo (--modelo, com o .pbix, o .pbit ou a pasta do modelo) ou use o link.")
        liga = {}
        if modelo is None and "Connections" in nomes:
            try:
                liga = pedido.conexao(json.loads(ler("Connections"))["Connections"][0]["ConnectionString"])
            except (ValueError, KeyError, IndexError, TypeError):
                pass                         # sem o nome do modelo, o pedido sai assim mesmo
    return {"modelo": modelo or modelo_vazio(), "relatorio": rel, "avisos": avisos, **({"conexao": liga} if liga else {})}


PEDE_PBIT = ("No Power BI Desktop, use Arquivo > Exportar > Modelo do Power BI (.pbit), que leva medidas, relações e origem sem os dados, "
             "e rode de novo com ele (ou junte os dois, com --modelo).")


class ModeloNaoLido(Exception):
    """O modelo não abriu, por um motivo que a pessoa entende."""


def _motivo(e: Exception) -> str:
    if isinstance(e, ModeloNaoLido):
        return str(e)
    if isinstance(e, MemoryError):
        return "faltou memória"
    if isinstance(e, OSError) and e.errno == errno.ENOSPC:
        return "faltou espaço em disco"
    return f"a biblioteca pbixray não conseguiu abrir: {type(e).__name__}"          # sem o texto do erro, que pode trazer dado


def _gb(n: int) -> str:
    return f"{n / 1024 ** 3:.1f} GB".replace(".", ",")


def _abrir_grande(PBIXRay, caminho: pathlib.Path, tamanho: int, ler=None) -> dict:
    """Modelo grande: descompacta numa pasta temporária, que some no fim mesmo se der erro."""
    livre, preciso = shutil.disk_usage(tempfile.gettempdir()).free, tamanho * FOLGA
    if livre < preciso:
        raise ModeloNaoLido(f"ele precisa de até {_gb(preciso)} livres para abrir, e há {_gb(livre)}; para usar outro disco, aponte a variável TMPDIR ou, no Windows, TEMP")
    with tempfile.TemporaryDirectory(prefix="pbix_", ignore_cleanup_errors=True) as pasta:
        try:
            with PBIXRay(str(caminho), on_disk=True, temp_dir=pasta) as px:
                return (ler or ler_pbixray)(px)
        except Exception as e:                 # noqa: BLE001
            motivo = _motivo(e)
        gc.collect()                           # solta o arquivo que a biblioteca deixou aberto: no Windows, aberto não se apaga
    raise ModeloNaoLido(motivo)


def _abrir_pbixray(origem, ler=None) -> dict:
    """ler: o que fazer com o modelo aberto; o normal é o inventário, e o converter.py passa o dele."""
    try:
        from pbixray import PBIXRay
    except ImportError:
        raise Erro("Para ler o modelo de um .pbix é preciso a biblioteca pbixray (MIT): rode `python3 bootstrap.py instalar`, ou o comando com `uv run --with pbixray --with pyyaml python …` "
                   "ou salve o relatório como modelo (.pbit) no Power BI Desktop, que dispensa a biblioteca.")
    if isinstance(origem, bytes):
        with tempfile.TemporaryDirectory(prefix="pbix_", ignore_cleanup_errors=True) as pasta:
            f = pathlib.Path(pasta) / "r.pbix"
            f.write_bytes(origem)              # escreve e fecha: no Windows, a biblioteca não abre um arquivo ainda aberto aqui
            try:
                return (ler or ler_pbixray)(PBIXRay(str(f)))
            finally:
                gc.collect()                   # solta o arquivo, senão a pasta não some no Windows
    with zipfile.ZipFile(origem) as z:
        tamanho = z.getinfo("DataModel").compress_size
    return _abrir_grande(PBIXRay, origem, tamanho, ler) if tamanho > GRANDE else (ler or ler_pbixray)(PBIXRay(str(origem)))


COR = re.compile(r"#[0-9a-fA-F]{6}")


def tema(partes: dict[str, str]) -> dict | None:
    """Cores do tema próprio do relatório (StaticResources/RegisteredResources/*.json). Só entra o que for mesmo uma cor."""
    for k, v in sorted(partes.items()):
        if "RegisteredResources" in k and k.endswith(".json"):
            try:
                t = json.loads(v)
            except ValueError:
                continue
            cores = [c for c in t.get("dataColors", []) if isinstance(c, str) and COR.fullmatch(c)] if isinstance(t, dict) else []
            if cores:
                return {"cores": cores, **{n: t[c] for n, c in (("cartao", "background"), ("texto", "foreground"), ("selecao", "tableAccent")) if isinstance(t.get(c), str) and COR.fullmatch(t[c])}}
    return None


def ler_partes(partes: dict[str, str]) -> dict:
    """Arquivos de texto de uma pasta .pbip, ou as partes devolvidas pela API do Fabric (caminho → texto)."""
    tmdl = {k: v for k, v in partes.items() if k.endswith(".tmdl")}
    bim = next((v for k, v in partes.items() if k.endswith("model.bim")), None)
    pbir = {k.split("definition/", 1)[1]: v for k, v in partes.items() if "definition/" in k and k.endswith(".json")}
    antigo = next((v for k, v in partes.items() if k.split("/")[-1] == "report.json" and "definition/" not in k), None)
    return {"modelo": ler_tmdl(tmdl) if tmdl else ler_tmsl(json.loads(bim)) if bim else modelo_vazio(),
            "relatorio": {**(ler_pbir(pbir) if pbir else ler_layout(json.loads(antigo)) if antigo else {"paginas": [], "filtros": []}), "tema": tema(partes), "aparencia": aparencia.temas(partes)}, "avisos": []}


def _partes_pasta(p: pathlib.Path) -> dict[str, str]:
    return {f.relative_to(p).as_posix(): f.read_text(encoding="utf-8-sig") for f in sorted(p.rglob("*"))
            if f.is_file() and f.suffix in (".tmdl", ".json", ".bim", ".pbir") and ".pbi" not in f.parts}


def ler_pbip(caminho: pathlib.Path) -> dict:
    """Um .pbip, a pasta .Report, a pasta .SemanticModel ou a pasta que tem as duas."""
    if caminho.suffix.lower() == ".pbip":
        rel = caminho.parent / json.loads(caminho.read_text(encoding="utf-8-sig"))["artifacts"][0]["report"]["path"]
    elif caminho.name.endswith(".Report") or caminho.name.endswith(".SemanticModel"):
        rel = caminho
    else:
        rels = sorted(caminho.glob("*.Report"))
        if len(rels) > 1:
            raise Erro("A pasta tem mais de um relatório; aponte um: " + ", ".join(r.name for r in rels))
        rel = rels[0] if rels else caminho
    partes, liga = _partes_pasta(rel), {}
    if rel.name.endswith(".Report"):
        ref = json.loads((rel / "definition.pbir").read_text(encoding="utf-8-sig")).get("datasetReference", {}) if (rel / "definition.pbir").exists() else {}
        if "byPath" in ref:
            partes.update({"modelo/" + k: v for k, v in _partes_pasta((rel / ref["byPath"]["path"]).resolve()).items()})
        liga = pedido.conexao((ref.get("byConnection") or {}).get("connectionString") or "")
    inv = ler_partes(partes)
    inv["relatorio"]["imagens"] = aparencia.imagens({f.relative_to(rel).as_posix(): f.read_bytes() for f in sorted(rel.glob("StaticResources/RegisteredResources/*"))
                                                     if f.is_file() and f.stat().st_size <= aparencia.MAX_IMAGEM})
    if liga:
        inv["conexao"] = liga
    if not inv["modelo"]["tabelas"]:
        inv["avisos"].append("O relatório aponta para um modelo publicado, que não está na pasta: passe o modelo com --modelo ou use o link.")
    return inv


# ---------- link (API do Fabric, com o login da pessoa) ----------

LINK = re.compile(r"^https://app\.(?:powerbi|fabric\.microsoft)\.com/groups/([0-9a-f-]{36}|me)/(?:reports|rdlreports)/([0-9a-f-]{36})", re.I)
FABRIC, PBI = "https://api.fabric.microsoft.com", "https://api.powerbi.com"


LOGIN = "https://login.microsoftonline.com"
CLIENTE = "04b07795-8ddb-461a-bbee-02f9e1bf7b46"      # o aplicativo público do Azure CLI, o mesmo que o `az login` usa; PBI_CLIENT_ID troca pelo da empresa
esperando_login = lambda url: None                    # noqa: E731 · o estúdio troca: mostra o endereço na tela e para se a pessoa cancelar
ESPERA_LOGIN = 180                                    # segundos para a pessoa entrar na página da Microsoft
SEM_LINK = ("Outra forma, sem login aqui: abra o relatório no Power BI, use Arquivo > Baixar este arquivo e aponte o .pbix; "
            "ou peça o .pbit a quem tem o Power BI Desktop.")
_sessao, _trava = {}, threading.Lock()                # só na memória: some quando o comando ou o estúdio fecha


def token_az(recurso: str) -> str | None:
    """O token do `az login` que a pessoa já fez; None se não há Azure CLI ou login válido."""
    az = shutil.which("az")                           # no Windows é az.cmd, e só o nome não abre
    if not az:
        return None
    try:
        r = subprocess.run([az, "account", "get-access-token", "--resource", recurso, "--query", "accessToken", "-o", "tsv"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return (r.stdout.strip() or None) if r.returncode == 0 else None


CERTIFICADOS = ("/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt")


def _tls() -> ssl.SSLContext:
    """A verificação do certificado fica sempre ligada. O Python do site oficial, no Mac, vem sem a lista: usa a do sistema."""
    c = ssl.create_default_context()
    if not c.cert_store_stats()["x509_ca"]:
        for f in filter(os.path.exists, CERTIFICADOS):
            c.load_verify_locations(f)
            break
    return c


def _abrir(req, prazo: int):
    return urllib.request.build_opener(SemRedirecionar, urllib.request.HTTPSHandler(context=_tls())).open(req, timeout=prazo)


def _sem_rede(e: OSError) -> str:
    if "CERTIFICATE_VERIFY_FAILED" in str(e):
        return ("O certificado da conexão com a Microsoft não foi reconhecido, comum em rede de empresa. Peça à TI o arquivo de certificados (.pem) "
                "e aponte a variável SSL_CERT_FILE para ele. ") + SEM_LINK
    return "Não consegui falar com a Microsoft. Confira a rede ou o proxy e tente de novo. " + SEM_LINK


def _trocar(campos: dict) -> dict:
    """Troca o código (ou a renovação) pelo token, direto com a Microsoft."""
    req = urllib.request.Request(f"{LOGIN}/{_empresa()}/oauth2/v2.0/token", data=urllib.parse.urlencode({"client_id": _cliente(), **campos}).encode())
    try:
        with _abrir(req, 60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise Erro(_recusa(e.read().decode("utf-8", "replace")))
    except OSError as e:
        raise Erro(_sem_rede(e))


def _cliente() -> str:
    return os.environ.get("PBI_CLIENT_ID") or CLIENTE


def _empresa() -> str:
    t = os.environ.get("PBI_TENANT_ID") or "organizations"
    if not re.fullmatch(r"[\w.-]+", t):
        raise Erro("PBI_TENANT_ID deve ser o id ou o domínio da empresa na Microsoft.")
    return t


def _recusa(texto: str) -> str:
    c = re.search(r"AADSTS\d+", texto)                 # só o código: o texto da Microsoft traz conta e empresa
    return (f"A Microsoft não aceitou o login ({c.group(0) if c else 'sem código'}). Se a empresa bloqueia este aplicativo, peça ao administrador um "
            "aplicativo próprio e informe o id em PBI_CLIENT_ID. " + SEM_LINK)


def _esperar_codigo(estado: str, abrir) -> tuple[str, str]:
    """Abre a página da Microsoft e espera a volta em localhost. Devolve (código, endereço de volta)."""
    volta = {}

    class Volta(http.server.BaseHTTPRequestHandler):
        def do_GET(self):                             # noqa: N802
            q = {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).items()}
            meu = secrets.compare_digest(q.get("state", "").encode(), estado.encode())
            if meu:
                volta.update(q)
            txt = ("Login recebido. Pode fechar esta aba." if "code" in q else "O login não foi concluído. Volte à ferramenta.") if meu else "Nada aqui."
            self.send_response(200 if meu else 404)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(txt.encode())

        def log_message(self, *a):                    # o endereço da volta traz o código: não vai para o terminal
            pass

    class Servidor(http.server.HTTPServer):
        def handle_error(self, *a):
            pass

    with Servidor(("127.0.0.1", 0), Volta) as srv:
        uri = f"http://localhost:{srv.server_port}"
        abrir(uri)
        fim = time.monotonic() + ESPERA_LOGIN
        while not volta and time.monotonic() < fim:
            esperando_login(None)
            srv.timeout = max(0.1, min(1, fim - time.monotonic()))
            srv.handle_request()
    esperando_login("")
    if "code" not in volta:
        raise Erro(_recusa(volta.get("error_description", "")) if volta else "O login na página da Microsoft não terminou a tempo. Tente de novo. " + SEM_LINK)
    return volta["code"], uri


def _navegar(url: str) -> None:
    print("Abri a página de login da Microsoft no seu navegador. Se ela não apareceu, copie este endereço:\n" + url, file=sys.stderr, flush=True)
    esperando_login(url)
    try:
        webbrowser.open(url)
    except webbrowser.Error:
        pass


def token_navegador(recurso: str, navegar=_navegar, trocar=_trocar) -> str:
    """Login na página da Microsoft, sem instalar nada (código com PKCE). A senha nunca passa por aqui, e nada vai para o disco."""
    escopo = f"{recurso}/.default offline_access"
    with _trava:
        tk = _sessao.get(recurso)
        if tk and tk[1] > time.time() + 60:
            return tk[0]
        r = None
        if _sessao.get("renova"):                     # o segundo serviço (Fabric) não pede outro login
            try:
                r = trocar({"grant_type": "refresh_token", "refresh_token": _sessao["renova"], "scope": escopo})
            except Erro:
                _sessao.clear()
        if not r:
            segredo, estado = secrets.token_urlsafe(64), secrets.token_urlsafe(24)
            prova = base64.urlsafe_b64encode(hashlib.sha256(segredo.encode()).digest()).rstrip(b"=").decode()
            codigo, uri = _esperar_codigo(estado, lambda uri: navegar(f"{LOGIN}/{_empresa()}/oauth2/v2.0/authorize?" + urllib.parse.urlencode(
                {"client_id": _cliente(), "response_type": "code", "redirect_uri": uri, "scope": escopo, "state": estado, "code_challenge": prova,
                 "code_challenge_method": "S256", "prompt": "select_account"})))
            r = trocar({"grant_type": "authorization_code", "code": codigo, "redirect_uri": uri, "code_verifier": segredo, "scope": escopo})
        if not r.get("access_token"):
            raise Erro("A Microsoft respondeu sem o acesso pedido. " + SEM_LINK)
        _sessao[recurso] = (r["access_token"], time.time() + int(r.get("expires_in") or 0))
        _sessao["renova"] = r.get("refresh_token") or _sessao.get("renova")
        return r["access_token"]


def entrar(recurso: str) -> str:
    """O login da pessoa: o do Azure CLI, se já existe; senão, pelo navegador. O token nunca é pedido, mostrado nem gravado."""
    return token_az(recurso) or token_navegador(recurso)


class SemRedirecionar(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):      # o token só vai para as duas APIs da Microsoft
        return None


def pedir_http(metodo: str, url: str, token: str, corpo: dict | None = None):
    """(status, cabeçalhos, corpo em bytes)"""
    if not url.startswith((FABRIC + "/", PBI + "/")):
        raise Erro("O serviço devolveu um endereço fora da API da Microsoft; parei.")
    req = urllib.request.Request(url, method=metodo, data=(json.dumps(corpo).encode() if corpo else b"") if metodo == "POST" else None,
                                 headers={"Authorization": f"Bearer {token}", **({"Content-Type": "application/json"} if corpo else {})})
    try:
        with _abrir(req, 120) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()
    except OSError as e:
        raise Erro(_sem_rede(e))


def _definicao(tipo, ws, item, token, http, esperar, formato="") -> dict[str, str]:
    st, cab, corpo = http("POST", f"{FABRIC}/v1/workspaces/{ws}/{tipo}/{item}/getDefinition{formato}", token)
    cab = {k.lower(): v for k, v in cab.items()}
    if st == 202:
        op = cab.get("x-ms-operation-id") or cab.get("location", "").rstrip("/").split("/")[-1]
        for _ in range(60):
            esperar(min(int(cab.get("retry-after", 5) or 5), 30))
            st, _, corpo = http("GET", f"{FABRIC}/v1/operations/{op}", token)
            estado = json.loads(corpo or b"{}").get("status") if st == 200 else None
            if estado in ("Succeeded", "Failed") or st not in (200, 202):
                break
        if estado != "Succeeded":
            raise Erro("O Fabric não terminou de preparar a definição. Tente de novo em alguns minutos ou baixe o .pbix.")
        st, _, corpo = http("GET", f"{FABRIC}/v1/operations/{op}/result", token)
    if st in (401, 403, 404):
        raise PermissionError(st)
    if st != 200:
        raise Erro(f"A API do Fabric respondeu {st} ao pedir {tipo}. Baixe o .pbix no Power BI e aponte o arquivo.")
    doc = json.loads(corpo).get("definition") or {}
    return {p["path"]: base64.b64decode(p["payload"]).decode("utf-8-sig", "replace") for p in doc.get("parts", [])
            if p["path"].endswith((".tmdl", ".json", ".bim", ".pbir"))}


def ler_link(url: str, token=entrar, http=pedir_http, esperar=time.sleep, abrir_modelo=None) -> dict:
    url = url.strip()
    if "/view?r=" in url:
        raise Erro("Este é um link público de incorporação: ele mostra o relatório, mas não dá acesso ao modelo. Use o link de dentro do workspace ou o .pbix.")
    if "/groups/me/apps/" in url or "/apps/" in url:
        raise Erro("Este é um link de aplicativo do Power BI. Abra o relatório no workspace de origem e copie o link de lá (…/groups/<workspace>/reports/<relatório>).")
    m = LINK.match(url)
    if not m:
        raise Erro("Não reconheci o link. Ele deve ser como https://app.powerbi.com/groups/<workspace>/reports/<relatório>.")
    ws, rep = m.groups()
    tk = token("https://analysis.windows.net/powerbi/api")
    grupo = "" if ws.lower() == "me" else f"/groups/{ws}"
    st, _, corpo = http("GET", f"{PBI}/v1.0/myorg{grupo}/reports/{rep}", tk)
    if st != 200:
        raise Erro(f"O Power BI respondeu {st} para este relatório: confira se o seu login tem acesso a ele." if st in (401, 403, 404) else f"O Power BI respondeu {st}. Tente de novo.")
    meta = json.loads(corpo)
    try:
        if ws.lower() == "me":
            raise PermissionError(403)
        tf = token("https://api.fabric.microsoft.com")
        partes = {"rel/" + k: v for k, v in _definicao("reports", ws, rep, tf, http, esperar).items()}
        ds, dsw = meta.get("datasetId"), meta.get("datasetWorkspaceId") or ws
        avisos = []
        if ds:
            try:
                partes.update({"mod/" + k: v for k, v in _definicao("semanticModels", dsw, ds, tf, http, esperar, "?format=TMDL").items()})
            except PermissionError:
                avisos.append("Sem permissão de leitura e escrita no modelo semântico: os visuais foram lidos, mas não as medidas. Peça ao dono do modelo ou o .pbix.")
        inv = ler_partes(partes)
        inv["avisos"] += avisos
    except PermissionError:                     # sem escrita no item ou sem Fabric: tenta baixar o .pbix
        st, _, corpo = http("GET", f"{PBI}/v1.0/myorg{grupo}/reports/{rep}/Export?downloadType=IncludeModel", tk)
        if st != 200:
            raise Erro("O seu login vê o relatório, mas não pode ler a definição (a Microsoft exige permissão de escrita no item ou papel de Colaborador). "
                       "Peça o arquivo .pbix ao dono do relatório e aponte o arquivo.")
        inv = ler_zip(corpo, abrir_modelo)
    inv["nome"] = meta.get("name")
    inv["api"] = {"grupo": "" if ws.lower() == "me" else f"/groups/{meta.get('datasetWorkspaceId') or ws}", "modelo": meta.get("datasetId")}
    return inv


# ---------- linhagem: da tabela do modelo à tabela do Databricks ----------

def _param(expr: str, expressoes: dict) -> str | None:
    """Valor de um parâmetro de texto: `"x" meta […]`."""
    m = re.match(r'\s*"((?:[^"]|"")*)"', expressoes.get(expr, ""))
    return m.group(1).replace('""', '"') if m else None


HOJE = "current_date()"      # Date.From(DateTime.LocalNow()): o dia em que a consulta roda, como no Power BI o dia da carga
PASSOS_OK = {"Table.TransformColumnTypes", "Table.RenameColumns", "Table.SelectColumns", "Table.RemoveColumns", "Table.ReorderColumns", "Table.SelectRows", "Table.Distinct", "Table.Buffer"}


def _junta_so_para_filtrar(e: str, r: dict) -> set[str]:
    """Table.NestedJoin interno cuja coluna nova é removida logo depois: só deixa passar a linha que tem par na outra consulta.
    Vai para r["juncoes"]. Devolve {"Table.NestedJoin"} só quando todas as junções da consulta são assim."""
    lista, nome = r'(\{[^}]*\}|"(?:[^"]|"")*")', r'(#"[^"]+"|[\w.]+)'
    achadas = re.findall(rf'Table\.NestedJoin\s*\(\s*{nome}\s*,\s*{lista}\s*,\s*{nome}\s*,\s*{lista}\s*,\s*"([^"]+)"\s*,\s*JoinKind\.(Inner|LeftSemi)\s*\)', e)
    out = []
    for _, minhas, outra, dela, nova, _ in achadas:
        a, b = re.findall(r'"((?:[^"]|"")*)"', minhas), re.findall(r'"((?:[^"]|"")*)"', dela)
        sai = any(f'"{nova}"' in x for x in re.findall(r"Table\.RemoveColumns\s*\(([^)]*)\)", e))
        if a and len(a) == len(b) and sai and e.count(f'"{nova}"') == 2:
            out.append({"minhas": a, "outra": re.sub(r'^#?"|"$', "", outra), "dela": b})
    if not out or len(out) != len(re.findall(r"\bTable\.NestedJoin\b", e)):
        return set()
    r["juncoes"] = out
    return {"Table.NestedJoin"}


PARTE_DA_DATA = {"Year": "YEAR({})", "Month": "MONTH({})", "Day": "DAY({})", "QuarterOfYear": "QUARTER({})", "StartOfMonth": "CAST(date_trunc('MONTH', {}) AS DATE)", "EndOfMonth": "last_day({})"}


def _colunas_novas(e: str, r: dict) -> set[str]:
    """Table.AddColumn que só tira uma parte de uma data (ano, mês, dia…) vai para r["novas"]: {coluna: [SQL com {}, coluna de origem]}.
    Devolve {"Table.AddColumn"} só quando todas são assim; senão a tabela continua pendente."""
    achadas = re.findall(r'Table\.AddColumn\s*\(\s*(?:#"[^"]+"|[\w.]+)\s*,\s*"([^"]+)"\s*,\s*each\s+Date\.(\w+)\s*\(\s*\[([^\]]+)\]\s*\)\s*(?:,\s*(?:type\s+)?[\w.]+\s*)?\)', e)
    novas = {n: [PARTE_DA_DATA[f], c.strip('#"')] for n, f, c in achadas if f in PARTE_DA_DATA}
    if not novas or len(novas) != len(re.findall(r"\bTable\.AddColumn\b", e)) or any(c in novas for _, c in novas.values()) or any(c in novas for c, _, _ in r["filtros"]):
        return set()
    r["novas"] = novas
    return {"Table.AddColumn"}


def _liga_juncoes(out: dict, expressoes: dict) -> None:
    """De onde lê a outra consulta da junção: uma tabela do modelo ou uma consulta que não foi carregada."""
    for n, o in out.items():
        for j in o.get("juncoes", []):
            x = out.get(j["outra"]) or (origem_m(expressoes[j["outra"]], expressoes) if j["outra"] in expressoes else None)
            if x and x["conector"] == "Databricks" and (x["objeto"] or x["sql"]) and not x["pendencias"] and not x.get("juncoes"):
                j["origem"] = {k: x[k] for k in ("objeto", "sql", "renomes", "filtros")}
            else:
                o["pendencias"].append(f"passo do Power Query a reproduzir: Table.NestedJoin com {j['outra']}")


def origem_m(expr: str, expressoes: dict, fundo: int = 0) -> dict:
    """{conector, objeto | sql, renomes, filtros, pendencias} lido da consulta M, sem executar."""
    r = {"conector": None, "objeto": None, "sql": None, "renomes": {}, "filtros": [], "pendencias": []}
    e = re.sub(r"//[^\n]*|/\*.*?\*/", " ", expr or "", flags=re.S) if '"//' not in (expr or "") else expr or ""
    dbx = re.search(r"\b(Databricks(?:MultiCloud)?)\.(Catalogs|Query)\s*\(", e)
    nq = re.search(r'Value\.NativeQuery\s*\([^"]*?,\s*"((?:[^"]|"")*)"', e) or (re.search(r'Databricks(?:MultiCloud)?\.Query\s*\([^"]*"?[^"]*"?[^"]*,\s*"((?:[^"]|"")*)"', e) if dbx and dbx.group(2) == "Query" else None)
    if dbx:
        r["conector"] = "Databricks"
        h = re.match(r'\s*("(?:[^"]|"")*"|#"[^"]+"|[\w.]+)', e[dbx.end():])        # o workspace: só para comparar com o do perfil
        r["host"] = (h.group(1).strip('"') if h.group(1).startswith('"') else _param(h.group(1).strip('#"'), expressoes)) if h else None
        if nq:
            r["sql"] = nq.group(1).replace('""', '"').replace("#(lf)", "\n").replace("#(cr)", "").replace("#(tab)", "\t")
        else:
            partes = []
            for nome in re.findall(r'\[\s*Name\s*=\s*("(?:[^"]|"")*"|#"[^"]+"|[\w.]+)', e):
                v = nome.strip('"').replace('""', '"') if nome.startswith('"') else _param(nome.strip('#"'), expressoes)
                if v is None:
                    r["pendencias"].append(f"parâmetro {nome} sem valor fixo")
                    v = nome
                partes.append(v)
            if len(partes) >= 2:
                r["objeto"] = ".".join(partes[-3:])
                if len(partes) == 2:
                    cat = re.search(r"Catalog\s*=\s*\"([^\"]+)\"", e)
                    r["objeto"] = f"{cat.group(1)}.{r['objeto']}" if cat else r["objeto"]
            else:
                r["pendencias"].append("a navegação até a tabela não foi reconhecida")
    else:
        outro = re.search(r"\b([A-Z]\w+)\.(Database|Databases|Contents|Files|Workbook|Document|Catalogs|Feed|Tables|FromRows|DataSource|Query)\b", e)
        if fundo < 5:                           # a consulta pode só apontar para outra consulta do modelo
            for n in expressoes:
                if re.search(rf'(?<![\w"#.]){re.escape(n)}(?![\w"])|#"{re.escape(n)}"', e) and "let" in expressoes[n]:
                    r = origem_m(expressoes[n], expressoes, fundo + 1)
                    break
        if not r["conector"]:
            r["conector"] = {"Table": "digitada no Power BI", "Json": "digitada no Power BI"}.get(outro.group(1), outro.group(1)) if outro else "desconhecido"
            r["pendencias"].append(f"os dados vêm de {r['conector']}, não do Databricks")
    for bloco in re.findall(r"Table\.RenameColumns\s*\((.*?\}\s*\})", e, re.S):
        r["renomes"].update({b: a for a, b in re.findall(r'\{\s*"([^"]+)"\s*,\s*"([^"]+)"\s*\}', bloco)})
    for cond in re.findall(r"Table\.SelectRows\s*\([^,]+,\s*each\s*(.*?)\)\s*(?:,|\n|in\b|$)", e, re.S):
        cond = re.sub(r"\b(?:Date\.From|DateTime\.Date)\s*\(\s*DateTime\.LocalNow\s*\(\s*\)\s*\)", HOJE, cond)
        c = re.fullmatch(rf'\(?\s*\[([^\]]+)\]\s*(=|<>|>=|<=|>|<)\s*("(?:[^"]|"")*"|-?\d+(?:\.\d+)?|null|true|false|{re.escape(HOJE)})\s*\)?', cond.strip())
        if c:
            r["filtros"].append([c.group(1).strip('#"'), c.group(2), c.group(3)])
        else:
            r["pendencias"].append(f"filtro do Power Query a reproduzir: {cond.strip()[:120]}")
    feitas = _junta_so_para_filtrar(e, r)
    feitas = feitas | _colunas_novas(e, r)
    for passo in sorted(set(re.findall(r"\bTable\.\w+", e)) - PASSOS_OK - feitas):
        r["pendencias"].append(f"passo do Power Query a reproduzir: {passo}")
    return r


def _datatable(expr: str) -> dict | None:
    """Tabela escrita à mão em DAX (DATATABLE) → o SQL com as mesmas linhas, e a primeira coluna sem repetição, que serve de chave."""
    import dax as X
    try:
        t = X.fichas(expr.strip())
    except X.NaoTraduz:
        return None
    tipos, i, cols = {"STRING": "STRING", "INTEGER": "BIGINT", "DOUBLE": "DOUBLE", "CURRENCY": "DOUBLE", "BOOLEAN": "BOOLEAN"}, 2, []
    if [x.upper() for _, x in t[:2]] != ["DATATABLE", "("]:
        return None
    while i + 3 < len(t) and t[i][0] == "txt":
        if t[i + 1][1] not in (",", ";") or t[i + 2][1].upper() not in tipos:
            return None
        cols.append((t[i][1][1:-1].replace('""', '"'), tipos[t[i + 2][1].upper()]))
        i += 4
    linhas, atual, resto = [], None, t[i:]
    if not cols or [x for _, x in resto[:1]] != ["{"] or [x for _, x in resto[-2:]] != ["}", ")"]:
        return None
    j, meio = 0, resto[1:-2]
    while j < len(meio):
        tipo, x = meio[j]
        if x == "{" and atual is None:
            atual = []
        elif x == "}" and atual is not None:
            linhas.append(atual)
            atual = None
        elif x in (",", ";"):
            pass
        elif atual is None:
            return None
        elif tipo == "txt":
            atual.append(X.lit(x[1:-1].replace('""', '"')))
        elif x == "-" and j + 1 < len(meio) and meio[j + 1][0] == "num":
            atual.append("-" + meio[j + 1][1])
            j += 1
        elif tipo == "num" or x.upper() in ("TRUE", "FALSE"):
            atual.append(x.upper())
        elif x.upper() == "BLANK":
            atual.append("NULL")
            j += 2 if [y for _, y in meio[j + 1:j + 3]] == ["(", ")"] else 0
        else:
            return None
        j += 1
    if atual is not None or not linhas or any(len(x) != len(cols) for x in linhas):
        return None
    sel = ", ".join(f"CAST(c{i} AS {tp}) AS {X.q(n)}" for i, (n, tp) in enumerate(cols))
    sql = f"SELECT {sel} FROM (VALUES {', '.join('(' + ', '.join(x) + ')' for x in linhas)}) AS v({', '.join(f'c{i}' for i in range(len(cols)))})"
    chave = next((n for i, (n, _) in enumerate(cols) if len({x[i] for x in linhas}) == len(linhas) and "NULL" not in {x[i] for x in linhas}), None)
    return {"sql": sql, "renomes": {f"[{n}]": n for n, _ in cols}, "pendencias": [], "chave": chave}


def linhagem(modelo: dict) -> dict:
    out = {}
    for n, t in modelo["tabelas"].items():
        p = t["particao"]
        if not p:
            out[n] = {"conector": "só medidas" if t["medidas"] else "desconhecido", "objeto": None, "sql": None, "renomes": {}, "filtros": [], "pendencias": []}
        elif p["tipo"] in ("calculated", "calculationGroup"):
            out[n] = {"conector": "calculada em DAX", "objeto": None, "sql": None, "renomes": {}, "filtros": [],
                      "pendencias": [f"tabela calculada em DAX a reproduzir em SQL: {' '.join(p['expr'].split())[:160]}"], **(_datatable(p["expr"] or "") or {})}
        else:
            out[n] = origem_m(p["expr"], modelo["expressoes"])
            if t["particoes"] > 1:
                out[n]["pendencias"].append(f"{t['particoes']} partições; li a origem da primeira, confirme que as outras leem a mesma tabela")
    _liga_juncoes(out, modelo["expressoes"])
    return out


def _do_zip(p: pathlib.Path) -> pathlib.Path:
    """O único relatório de um .zip. Com mais de um, quem escolhe é o lote."""
    import lote
    import pacote
    try:
        achados, _ = lote.descobrir(pacote.abrir(p))
    except pacote.Recusado as e:
        raise Erro(f"{p.name}: {e}.") from None
    rels = [a for a in achados if not a.get("so_modelo")]
    if not rels:
        raise Erro(f"{p.name} não tem relatório do Power BI (.pbix, .pbit ou .pbip).")
    if len(rels) > 1:
        raise Erro(f"{p.name} tem {len(rels)} arquivos de relatório. Use `migrar.py lote` com o mesmo .zip.")
    return rels[0]["caminho"]


def ler(origem: str, modelo: str | None = None, **k) -> dict:
    """Entrada única: link, .pbix, .pbit, .pbip, pasta ou .zip com um relatório."""
    if re.match(r"https?://", origem.strip(), re.I):
        inv = ler_link(origem, **k)
    else:
        p = pathlib.Path(os.path.expanduser(origem))
        if not p.exists():
            raise Erro(f"Não achei {p.name}. Confira o caminho.")
        if p.is_file() and p.suffix.lower() == ".zip":
            p = _do_zip(p)
        if p.is_file() and p.suffix.lower() in (".pbix", ".pbit"):
            inv = ler_zip(p, (lambda _: modelo_vazio()) if modelo else None)         # com --modelo, não abre à toa o de dentro
        elif p.is_dir() or p.suffix.lower() == ".pbip":
            inv = ler_pbip(p)
        else:
            raise Erro("Aponte um .pbix, um .pbit, um .pbip, a pasta do projeto, um .zip com eles ou o link do relatório.")
        inv.setdefault("nome", p.stem.replace(".Report", ""))
    inv["avisos"] += visoes.avisos(inv["relatorio"]["paginas"])
    if modelo:
        outro = ler(modelo)
        inv["modelo"] = outro["modelo"]
        inv["avisos"] = [a for a in inv["avisos"] if "--modelo" not in a] + outro["avisos"]
    for n, l in linhagem(inv["modelo"]).items():
        inv["modelo"]["tabelas"][n]["origem"] = l
    return inv


if __name__ == "__main__":
    import testes
    sys.exit(testes.testar_grandes() if sys.argv[1:] == ["testar"] else (print("uso: leitor.py testar (o comando é `migrar.py tudo <origem> --nome <apelido>`)") or 2))

#!/usr/bin/env python3
"""Converte um .pbix ou .pbit em projeto do Power BI (.pbip), com o modelo em TMDL, para poder mudar por código.

  python3 powerbi_migracao/converter.py <arquivo> [--nome <nome>] [--modelo <arquivo com o modelo>]
  python3 powerbi_migracao/converter.py testar                    casos sem rede (CI, pelo mudar.py testar)

O arquivo original não é tocado. O projeto fica em specs/.local/powerbi/projetos/<nome>/, fora do Git, com um CONVERSAO.md ao
lado que diz o que veio e o que ficou de fora. O modelo escrito é lido de volta e comparado com o original: se uma medida,
coluna, relação, origem ou regra de acesso sair diferente, nada é gravado. O projeto não leva dados: ele abre vazio no Power BI
Desktop, e a pessoa clica em Atualizar.

  .pbit    o modelo já vem inteiro em texto (TMSL)
  .pbix    o modelo vem compactado e é lido pela biblioteca pbixray (MIT)
"""
from __future__ import annotations

import json
import pathlib
import re
import shutil
import sys
import tempfile
import unicodedata
import urllib.parse
import uuid
import zipfile

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import leitor as L  # noqa: E402
import mudar as M  # noqa: E402

RAIZ = AQUI.parent
PROJETOS = RAIZ / "specs" / ".local" / "powerbi" / "projetos"
ESQUEMA = "https://developer.microsoft.com/json-schemas/fabric/"
SALVE = "Abra no Power BI Desktop e use Arquivo > Salvar como > Projeto do Power BI (.pbip)."


class Erro(Exception):
    pass


# ---------- TMSL → TMDL ----------

FILHOS = {"tables": "table", "columns": "column", "measures": "measure", "partitions": "partition", "hierarchies": "hierarchy", "levels": "level",
          "variations": "variation", "relationships": "relationship", "expressions": "expression", "roles": "role", "tablePermissions": "tablePermission",
          "queryGroups": "queryGroup", "cultures": "cultureInfo", "calculationItems": "calculationItem", "functions": "function"}
BLOCOS = {"dataAccessOptions", "refreshPolicy", "calculationGroup", "linguisticMetadata", "relatedColumnDetails"}
EXPRESSOES = {"formatStringDefinition", "detailRowsDefinition", "pollingExpression", "sourceExpression"}
REFERENCIAS = {"sortByColumn", "column", "expressionSource", "queryGroup", "relationship", "defaultColumn"}
# o que não sabemos escrever: nome para a pessoa. O que muda acesso ou origem do dado não vira aviso: a conversão para.
PERDE = {"kpi": "KPI da medida", "alternateOf": "agregação", "perspectives": "perspectiva", "translations": "tradução dos nomes", "calendars": "calendário do modelo",
         "sets": "conjunto", "attributeHierarchy": "ajuste interno da coluna", "analyticsAIMetadata": "configuração de IA", "bindingInfoCollection": "ligação de dados",
         "noSelectionExpression": "expressão do grupo de cálculo sem seleção", "multipleOrEmptySelectionExpression": "expressão do grupo de cálculo com várias seleções",
         "dataCoverageDefinition": "cobertura de dados da partição"}
GRAVE = {"dataSources": "fonte de dados no formato antigo", "columnPermissions": "regra de acesso por coluna", "metadataPermission": "regra de acesso por tabela", "members": "pessoas dentro de um papel de acesso"}


def nome_tmdl(n: str) -> str:
    return n if re.fullmatch(r"[A-Za-z_]\w*", n) else "'" + n.replace("'", "''") + "'"


def _valor(v) -> str:
    """Texto que começa com aspas, tem espaço na ponta ou é vazio vai entre aspas, com as de dentro dobradas."""
    v = str(v).lower() if isinstance(v, bool) else str(v)
    return '"' + v.replace('"', '""') + '"' if v == "" or v[0] == '"' or v != v.strip() else v


def _expr(texto: str, fundo: int) -> list[str]:
    """[o que vai depois do =, linhas seguintes…]. Com espaço que o formato comeria, vai entre ```."""
    texto = texto.replace("\r\n", "\n").replace("\r", "\n")
    ls = texto.split("\n")
    if "```" in texto:
        raise Erro("Uma fórmula do modelo tem três crases seguidas, e o formato de projeto não aceita. " + SALVE)
    if len(ls) == 1 and texto == texto.strip():
        return [" " + texto if texto else ""]
    t = "\t" * fundo
    if any(x != x.rstrip() for x in ls) or ls[0] != ls[0].lstrip() or not ls[0] or not ls[-1]:
        return [" ```", *(t + x for x in ls), t + "```"]
    return ["", *(t + x if x else "" for x in ls)]


def _tira(e) -> str:
    return "\n".join(e) if isinstance(e, list) else "" if e is None else str(e)


def _propriedade(k, v, n, onde, perdas):
    t = "\t" * n
    if v is None or k in ("name", "description"):
        return []
    if k in REFERENCIAS:
        return [f"{t}{k}: {nome_tmdl(v)}"]
    if isinstance(v, bool):
        return [f"{t}{k}" if v else f"{t}{k}: false"]
    if isinstance(v, (str, int, float)):
        if "\n" in str(v):
            perdas.append(f"{onde}: {k} com mais de uma linha")
            return []
        return [f"{t}{k}: {_valor(v)}"]
    perdas.append(f"{onde}: {PERDE.get(k, k)}")
    return []


def _corpo(d: dict, n: int, onde: str, perdas: list, pular=()) -> list[str]:
    """As linhas de dentro de um objeto: propriedades, expressões, filhos e anotações."""
    t, props, exprs, filhos, fim = "\t" * n, [], [], [], []
    for k, v in d.items():
        if k in pular or v is None or v == []:
            continue
        if k in GRAVE:
            raise Erro(f"Este modelo tem {GRAVE[k]} ({onde}), que ainda não sei levar para o projeto sem risco. {SALVE}")
        if k in EXPRESSOES:
            e = _expr(_tira(v.get("expression") if isinstance(v, dict) else v), n + 2)
            exprs += [f"{t}{k} ={e[0]}", *e[1:]]
        elif k in BLOCOS:
            if k == "relatedColumnDetails":
                dentro = [f"{t}\tgroupByColumn: {nome_tmdl(c['groupingColumn'])}" for c in v.get("groupByColumns", [])]
            elif k == "linguisticMetadata":
                c = v.get("content", "")
                e = _expr(json.dumps(c, ensure_ascii=False, indent=2) if isinstance(c, (dict, list)) else str(c), n + 2)
                exprs += [f"{t}{k} ={e[0]}", *e[1:], *([f"{t}\tcontentType: {v['contentType']}"] if v.get("contentType") else [])]
                continue
            else:
                dentro = _corpo(v, n + 1, onde, perdas)
            exprs += [f"{t}{k}", *dentro]
        elif k == "defaultHierarchy":
            props.append(f"{t}{k}: {nome_tmdl(v['table'])}.{nome_tmdl(v['hierarchy'])}")
        elif k in FILHOS:
            for x in v:
                filhos += ["", *objeto(FILHOS[k], x, n, onde, perdas)]
        elif k == "changedProperties":
            fim += [ln for x in v for ln in ("", f"{t}changedProperty = {x['property']}")]
        elif k in ("annotations", "extendedProperties"):
            for x in v:
                a = x.get("value")
                a = json.dumps(a, ensure_ascii=False, indent=2) if isinstance(a, (dict, list)) else _tira(a)
                e = _expr(a, n + 2)
                fim += ["", f"{t}{'annotation' if k == 'annotations' else 'extendedProperty'} {nome_tmdl(x['name'])} ={e[0]}", *e[1:]]
        else:
            props += _propriedade(k, v, n, onde, perdas)
    return exprs + props + filhos + fim


def objeto(tipo: str, d: dict, n: int, onde: str, perdas: list) -> list[str]:
    t, nome = "\t" * n, d["name"]
    aqui = f"{onde}[{nome}]" if n else f"{nome}"
    ini = [f"{t}/// {x}".rstrip() for x in _tira(d.get("description")).splitlines()]
    cab, pular, cauda = f"{t}{tipo} {nome_tmdl(nome)}", {"name", "description", "type"} if tipo == "column" else {"name", "description"}, []
    if tipo == "partition":
        s = d.get("source") or {}
        cab += f" = {s.get('type', 'm')}"
        pular.add("source")
        if s.get("type") == "query" or "query" in s:
            raise Erro(f"A tabela {onde} lê os dados por uma fonte no formato antigo, que ainda não sei levar para o projeto. {SALVE}")
        if s.get("expression") is not None and s.get("type", "m") in ("m", "calculated"):
            e = _expr(_tira(s["expression"]), n + 3)
            cauda = [f"{t}\tsource ={e[0]}", *e[1:]]
        elif s.get("type") != "calculationGroup":
            cauda = [f"{t}\tsource", *_corpo(s, n + 2, onde, perdas, {"type"})]
    elif tipo == "relationship":
        pular |= {"fromTable", "fromColumn", "toTable", "toColumn"}
        cauda = [f"{t}\t{k}Column: {nome_tmdl(d[k + 'Table'])}.{nome_tmdl(d[k + 'Column'])}" for k in ("from", "to")]
    elif tipo in ("measure", "column", "expression", "calculationItem", "tablePermission", "function"):
        k = "filterExpression" if tipo == "tablePermission" else "expression"
        if d.get(k) is not None:
            e = _expr(_tira(d[k]), n + 2)
            ini += [f"{cab} ={e[0]}", *e[1:]]
            cab = None
        pular |= {k, "kind"}
    return ini + ([cab] if cab else []) + _corpo(d, n + 1, aqui, perdas, pular) + cauda


def tmdl(doc: dict) -> tuple[dict[str, str], list[str]]:
    """O modelo em TMSL (DataModelSchema, model.bim) → {arquivo: texto} e o que não coube."""
    m, perdas = doc.get("model", doc), []
    if not m.get("tables"):
        raise Erro("O modelo veio sem nenhuma tabela. " + SALVE)
    texto = lambda ls: "\n".join(ls).strip("\n") + "\n"      # noqa: E731
    out = {"database.tmdl": f"database\n\tcompatibilityLevel: {doc.get('compatibilityLevel') or 1567}\n"}
    fora = {"tables", "relationships", "expressions", "roles", "cultures", "annotations", "queryGroups", "functions", "name", "description"}
    ls = ["model Model", *_corpo(m, 1, "modelo", perdas, fora)]
    for g in m.get("queryGroups", []):                                                    # o nome do grupo é a pasta dele
        ls += ["", *objeto("queryGroup", {"name": g.get("folder", g.get("name")), **{k: v for k, v in g.items() if k not in ("folder", "name")}}, 0, "modelo", perdas)]
    ls += _corpo({"annotations": m.get("annotations", [])}, 0, "modelo", perdas)
    ls += ["", *(f"ref table {nome_tmdl(t['name'])}" for t in m["tables"]), "", *(f"ref cultureInfo {nome_cultura(c['name'])}" for c in m.get("cultures", []))]
    out["model.tmdl"] = texto(ls)
    usados = set()
    for pasta, tipo, itens in (("tables", "table", m["tables"]), ("roles", "role", m.get("roles", [])), ("cultures", "cultureInfo", m.get("cultures", []))):
        for x in itens:
            f = f"{pasta}/{_arquivo(x['name'])}"
            while f.casefold() in usados:
                f += "_"
            usados.add(f.casefold())
            corpo = objeto(tipo, x, 0, x["name"], perdas)
            if tipo == "cultureInfo":
                corpo[0] = f"cultureInfo {nome_cultura(x['name'])}"
            out[f + ".tmdl"] = texto(corpo)
    for k, tipo in (("relationships", "relationship"), ("expressions", "expression"), ("functions", "function")):
        if m.get(k):
            out[k + ".tmdl"] = texto([ln for x in m[k] for ln in ("", *objeto(tipo, x, 0, x["name"], perdas))])
    return out, perdas


def nome_cultura(n: str) -> str:
    return n if re.fullmatch(r"[A-Za-z0-9-]+", n) else nome_tmdl(n)


def _arquivo(n: str) -> str:
    """Nome que serve em qualquer sistema: o nome de verdade está dentro do arquivo."""
    s = re.sub(r'[<>:"/\\|?*%\x00-\x1f]', "_", n).rstrip(". ")[:100] or "tabela"
    return s + "_" if re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?", s) else s


def _limpo(x):
    """Para comparar: sem quebra nem recuo de linha, e sem o que cada formato escreve de um jeito."""
    if isinstance(x, dict):
        return {k: _limpo(v) for k, v in x.items() if k not in ("avisos", "ajustes")}
    if isinstance(x, list):
        return [_limpo(v) for v in x]
    return re.sub(r"\s+", " ", x).strip() if isinstance(x, str) else x


def diferencas(a, b, onde="") -> list[str]:
    if isinstance(a, dict) and isinstance(b, dict):
        return [d for k in sorted({*a, *b}, key=str) for d in (diferencas(a[k], b[k], f"{onde} > {k}" if onde else str(k)) if k in a and k in b else [f"{onde} > {k}: só em um dos lados"])]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [d for i, (x, y) in enumerate(zip(a, b)) for d in diferencas(x, y, f"{onde} {i + 1}")]
    return [] if a == b or (a in (None, "") and b in (None, "")) else [onde]


def conferir(doc: dict, arquivos: dict[str, str]) -> list[str]:
    """Lê de volta o que foi escrito e compara com o original."""
    a, b = _limpo(L.ler_tmsl(doc)), _limpo(L.ler_tmdl(arquivos))
    for m in (a, b):
        for t in m["tabelas"].values():      # sem fórmula, o leitor devolve a origem de um jeito em cada formato
            if t["particao"] is None or t["particao"]["tipo"] not in ("m", "calculated"):
                t["particao"] = None
        m["relacoes"] = sorted(m["relacoes"], key=lambda r: json.dumps(r, ensure_ascii=False, sort_keys=True))
        m["papeis"] = sorted(m["papeis"], key=lambda r: json.dumps(r, ensure_ascii=False, sort_keys=True))
    return diferencas(a, b)


# ---------- .pbix: a base de metadados → TMSL ----------

TIPOS = {**L.TIPOS_AS, 17: "binary", 20: "variant"}
SOMA = {2: "none", 3: "sum", 4: "min", 5: "max", 6: "count", 7: "average", 8: "distinctCount"}
MODO = {0: "import", 1: "directQuery", 3: "push", 4: "dual", 5: "directLake"}
PERIODO = {0: "day", 1: "month", 2: "quarter", 3: "year"}
AVISA = {"KPI": "KPI", "AlternateOf": "agregação", "Perspective": "perspectiva", "ObjectTranslation": "tradução dos nomes", "Calendar": "calendário do modelo", "Set": "conjunto",
         "CalculationExpression": "expressão do grupo de cálculo", "DataCoverageDefinition": "cobertura de dados", "AnalyticsAIMetadata": "configuração de IA", "BindingInfo": "ligação de dados"}
PARA = {"ColumnPermission": GRAVE["columnPermissions"], "RoleMembership": GRAVE["members"]}


def tmsl_do_pbix(consulta) -> tuple[dict, list[str]]:
    """consulta(sql) → lista de dicts, sobre a base de metadados do modelo. Devolve o TMSL e o que não coube."""
    existem = {r["name"] for r in consulta("SELECT name FROM sqlite_master WHERE type = 'table'")}
    q = lambda t: consulta(f"SELECT * FROM [{t}]") if t in existem else []      # noqa: E731
    por = lambda t, k: _agrupa(q(t), k)      # noqa: E731
    for t, oque in PARA.items():
        if q(t):
            raise Erro(f"Este modelo tem {oque}, que ainda não sei levar para o projeto sem risco. {SALVE}")
    perdas = [f"modelo: {oque} ({len(q(t))})" for t, oque in AVISA.items() if q(t)]
    anot, ext, mudou = por("Annotation", "ObjectID"), por("ExtendedProperty", "ObjectID"), por("ChangedProperty", "ObjectID")
    fmt, det = por("FormatStringDefinition", "ObjectID"), por("DetailRowsDefinition", "ObjectID")
    cols = q("Column")
    nome_col = {c["ID"]: c.get("ExplicitName") or c.get("InferredName") for c in cols}
    tabs = [t for t in q("Table") if not int(t.get("SystemFlags") or 0) & 1]
    nome_tab, hier = {t["ID"]: t["Name"] for t in tabs}, {h["ID"]: h for h in q("Hierarchy")}
    rel_nome = {r["ID"]: r["Name"] for r in q("Relationship")}
    grupos = {g["ID"]: g.get("Folder") for g in q("QueryGroup")}

    def cod(mapa, v, neutro, onde):
        """Código da biblioteca → palavra do TMSL. Código que não conhecemos aparece no que ficou de fora."""
        if v is not None and v not in mapa and v not in neutro:
            perdas.append(f"{onde}: ajuste que não conheço (código {v})")
        return mapa.get(v)

    def base(x, *campos, **troca):
        """As propriedades preenchidas de uma linha: campos pelo nome do TMSL."""
        d = {"name": x.get("Name")}
        for c in ("Description", "LineageTag", "SourceLineageTag", "DisplayFolder", "FormatString", "DataCategory", *campos):
            v = x.get(c)
            if v not in (None, ""):
                d[c[0].lower() + c[1:]] = v
        d |= {k: v for k, v in troca.items() if v is not None}
        d |= {c[0].lower() + c[1:]: True for c in ("IsHidden", "IsPrivate", "IsKey", "IsUnique", "ShowAsVariationsOnly", "IsDefaultLabel", "IsDefaultImage", "IsDefault") if x.get(c)}
        i = x.get("ID")
        if anot.get(i):
            d["annotations"] = [{"name": a["Name"], "value": a.get("Value") or ""} for a in anot[i]]
        if ext.get(i):
            d["extendedProperties"] = [{"name": a["Name"], "value": _json(a.get("Value"))} for a in ext[i]]
        if mudou.get(i):
            d["changedProperties"] = [{"property": a["Property"]} for a in mudou[i]]
        for lista, k in ((fmt, "formatStringDefinition"), (det, "detailRowsDefinition")):
            if lista.get(i):
                d[k] = {"expression": lista[i][0].get("Expression") or ""}
        return d

    det_col, grupo_col = {r["ID"]: r["ColumnID"] for r in q("RelatedColumnDetails")}, {}
    for g in q("GroupByColumn"):
        grupo_col.setdefault(det_col.get(g["RelatedColumnDetailsID"]), []).append({"groupingColumn": nome_col[g["GroupingColumnID"]]})
    variacoes = {}
    for v in q("Variation"):
        h = hier.get(v.get("DefaultHierarchyID"))
        variacoes.setdefault(v["ColumnID"], []).append(base(v, relationship=rel_nome.get(v.get("RelationshipID")), defaultColumn=nome_col.get(v.get("DefaultColumnID")),
                                                            defaultHierarchy={"table": nome_tab[h["TableID"]], "hierarchy": h["Name"]} if h else None))
    niveis, politica = por("Level", "HierarchyID"), por("RefreshPolicy", "TableID")
    calc, itens = por("CalculationGroup", "TableID"), por("CalculationItem", "CalculationGroupID")
    c_tab, m_tab, p_tab, h_tab = _agrupa(cols, "TableID"), por("Measure", "TableID"), por("Partition", "TableID"), por("Hierarchy", "TableID")
    fontes = {e["ID"]: e["Name"] for e in q("Expression")}

    def coluna(c):
        tipo = c.get("Type", c.get("BindingType"))
        if tipo == 3:
            return None
        dado = c.get("ExplicitDataType") if c.get("ExplicitDataType") not in (None, 1) else c.get("InferredDataType")      # 1 é "automático"
        onde = f"{nome_tab.get(c['TableID'])}[{nome_col[c['ID']]}]"
        d = base({**c, "Name": nome_col[c["ID"]]}, "SourceColumn", dataType=cod(TIPOS, dado, (), onde), summarizeBy=cod(SOMA, c.get("SummarizeBy"), (1,), onde),
                 sortByColumn=nome_col.get(c.get("SortByColumnID")), variations=variacoes.get(c["ID"]), encodingHint=cod({1: "hash", 2: "value"}, c.get("EncodingHint"), (0,), onde),
                 isNameInferred=True if tipo == 4 and not c.get("ExplicitName") else None, isDataTypeInferred=True if tipo in (2, 4) and c.get("ExplicitDataType") in (None, 1) else None,
                 isAvailableInMDX=False if c.get("IsAvailableInMDX") == 0 else None, relatedColumnDetails={"groupByColumns": grupo_col[c["ID"]]} if c["ID"] in grupo_col else None)
        if tipo == 2:
            d["expression"] = c.get("Expression") or ""
        return d

    def particao(p, tabela):
        tipo, expr = p.get("Type"), p.get("QueryDefinition") or ""
        if tipo not in (2, 4, 7):
            raise Erro(f"A tabela {tabela} lê os dados de um jeito que ainda não sei levar para o projeto. {SALVE}")
        fonte = {"type": "calculationGroup"} if tipo == 7 else {"type": "calculated" if tipo == 2 else "m", "expression": expr}
        return base(p, mode=cod(MODO, p.get("Mode"), (2,), tabela), queryGroup=grupos.get(p.get("QueryGroupID")), source=fonte)

    tabelas = []
    for t in tabs:
        i = t["ID"]
        d = base(t, columns=[x for c in sorted(c_tab.get(i, []), key=lambda c: c["ID"]) if (x := coluna(c))],
                 measures=[base(x, expression=x.get("Expression") or "") for x in m_tab.get(i, [])],
                 partitions=[particao(p, t["Name"]) for p in p_tab.get(i, [])],
                 hierarchies=[base(h, levels=[base(n, column=nome_col[n["ColumnID"]], ordinal=int(n.get("Ordinal", n.get("Index")) or 0))
                                              for n in sorted(niveis.get(h["ID"], []), key=lambda n: n.get("Ordinal", n.get("Index")) or 0)]) for h in h_tab.get(i, [])])
        for r in politica.get(i, []):
            d["refreshPolicy"] = {"policyType": "basic", **({"mode": "hybrid"} if r.get("Mode") == 1 else {}),
                                  "rollingWindowGranularity": PERIODO.get(r.get("RollingWindowGranularity")), "rollingWindowPeriods": r.get("RollingWindowPeriods"),
                                  "incrementalGranularity": PERIODO.get(r.get("IncrementalGranularity")), "incrementalPeriods": r.get("IncrementalPeriods"),
                                  "incrementalPeriodsOffset": r.get("IncrementalPeriodsOffset") or None, "pollingExpression": r.get("PollingExpression") or None, "sourceExpression": r.get("SourceExpression") or None}
        for g in calc.get(i, []):
            d["calculationGroup"] = {"precedence": g.get("Precedence"), "calculationItems": [base(x, expression=x.get("Expression") or "", ordinal=x.get("Ordinal")) for x in itens.get(g["ID"], [])]}
        tabelas.append(d)

    relacoes = []
    for r in q("Relationship"):
        lado = lambda l, c: r.get(l + c, r.get(l + "End" + c))      # noqa: E731,B023  o esquema antigo tem End no meio
        if lado("From", "TableID") not in nome_tab or lado("To", "TableID") not in nome_tab:
            continue
        relacoes.append({"name": r["Name"], "fromTable": nome_tab[lado("From", "TableID")], "fromColumn": nome_col[lado("From", "ColumnID")],
                         "toTable": nome_tab[lado("To", "TableID")], "toColumn": nome_col[lado("To", "ColumnID")],
                         "isActive": False if r.get("IsActive") == 0 else None, "fromCardinality": "one" if lado("From", "Cardinality") == 1 else None,
                         "toCardinality": "many" if lado("To", "Cardinality") == 2 else None, "relyOnReferentialIntegrity": True if r.get("RelyOnReferentialIntegrity") else None,
                         "crossFilteringBehavior": cod({2: "bothDirections", 3: "automatic"}, r.get("CrossFilteringBehavior"), (1,), "relação"), "joinOnDateBehavior": "datePartOnly" if r.get("JoinOnDateBehavior") == 2 else None,
                         "securityFilteringBehavior": cod({2: "bothDirections", 3: "none"}, r.get("SecurityFilteringBehavior"), (1,), "relação")})
    relacoes = [{k: v for k, v in r.items() if v is not None} for r in relacoes]
    permissoes, papeis = por("TablePermission", "RoleID"), []
    for r in q("Role"):
        for p in permissoes.get(r["ID"], []):
            if p.get("MetadataPermission"):
                raise Erro(f"Este modelo tem {GRAVE['metadataPermission']}, que ainda não sei levar para o projeto sem risco. {SALVE}")
        papeis.append(base(r, modelPermission={1: "none", 2: "read", 3: "readRefresh", 4: "refresh", 5: "administrator"}.get(r.get("ModelPermission")),
                           tablePermissions=[{"name": nome_tab[p["TableID"]], "filterExpression": p.get("FilterExpression") or ""} for p in permissoes.get(r["ID"], [])]))
    lingua = por("LinguisticMetadata", "CultureID")
    md = (q("Model") or [{}])[0]
    modelo = {**base({**md, "Name": "Model", "Description": None}), "culture": md.get("Culture") or None, "sourceQueryCulture": md.get("SourceQueryCulture") or None,
              "defaultPowerBIDataSourceVersion": "powerBI_V3",
              "discourageImplicitMeasures": True if md.get("DiscourageImplicitMeasures") else None, "dataAccessOptions": {"legacyRedirects": True, "returnErrorValuesAsNull": True},
              "tables": tabelas, "relationships": relacoes, "roles": papeis,
              "expressions": [base(e, expression=e.get("Expression") or "", queryGroup=grupos.get(e.get("QueryGroupID"))) for e in q("Expression")],
              "functions": [base(f, expression=f.get("Expression") or "") for f in q("Function")],
              "queryGroups": [{**base(g), "name": g.get("Folder")} for g in q("QueryGroup")],
              "cultures": [base(c, linguisticMetadata={"content": _json(lingua[c["ID"]][0].get("Content")), "contentType": "json"} if c["ID"] in lingua and _json(lingua[c["ID"]][0].get("Content")) != lingua[c["ID"]][0].get("Content") else None)
                           for c in q("Culture")]}
    if fontes and any(p.get("ExpressionSourceID") for p in q("Partition")):
        perdas.append("modelo: ligação de uma tabela a uma consulta compartilhada")
    return {"compatibilityLevel": 1601 if modelo["functions"] else 1600, "model": {k: v for k, v in modelo.items() if v is not None}}, perdas


def _json(v):
    try:
        return json.loads(v)
    except (TypeError, ValueError):
        return v or ""


def _agrupa(linhas, k):
    d = {}
    for x in linhas:
        d.setdefault(x.get(k), []).append(x)
    return d


def _abrir_pbix(caminho) -> tuple[dict, list[str]]:
    """O modelo de um .pbix de verdade: a biblioteca descompacta, e aqui se lê a base de metadados dela."""
    def ler(px):
        db = px._metadata.source._db

        def consulta(sql):
            # número inteiro com vazio na coluna volta da biblioteca como 3.0
            return [{k: None if v is None or v != v else int(v) if isinstance(v, float) and v.is_integer() else v for k, v in r.items()} for r in db.query(sql).to_dict("records")]
        return tmsl_do_pbix(consulta)
    return L._abrir_pbixray(caminho, ler)


# ---------- o projeto ----------

def _pasta_segura(nome: str) -> str:
    """Nome de um arquivo dentro do .pbix → caminho relativo que não sai da pasta."""
    partes = [urllib.parse.unquote(x) for x in nome.split("/")]
    if any(x in ("", ".", "..") or re.search(r'[\\/:\x00-\x1f]', x) for x in partes):
        raise Erro("O arquivo tem um caminho interno que não reconheço. Ele pode estar corrompido.")
    return "/".join(partes)


def _abrir(caminho: pathlib.Path) -> zipfile.ZipFile:
    if caminho.suffix.lower() not in (".pbix", ".pbit"):
        raise Erro("Aponte um .pbix ou um .pbit.")
    try:
        return zipfile.ZipFile(caminho)
    except FileNotFoundError:
        raise Erro(f"não achei o arquivo: {caminho}") from None
    except (zipfile.BadZipFile, OSError):
        raise Erro("O arquivo não abre como .pbix nem .pbit. Se ele tem rótulo de confidencialidade com criptografia, baixe uma cópia sem o rótulo.") from None


def ler_modelo(caminho: pathlib.Path, abrir_pbix=None) -> tuple[dict, list[str]]:
    with _abrir(caminho) as z:
        nomes = {i.filename: i for i in z.infolist()}
        if "DataModelSchema" in nomes:
            if nomes["DataModelSchema"].file_size > L.MAX_ENTRADA:
                raise Erro("O modelo é grande demais para ser texto; o arquivo parece corrompido.")
            return json.loads(L._texto_zip(z.read("DataModelSchema")).lstrip("\ufeff")), []
        if "DataModel" not in nomes:
            raise Erro("Este arquivo só tem as páginas: o relatório usa um modelo publicado, e as fórmulas ficam lá. Peça ao dono do modelo o arquivo dele (.pbix ou .pbit)"
                       " e use os dois juntos: converter.py <relatório> --modelo <modelo>.")
    try:
        return (abrir_pbix or _abrir_pbix)(caminho)
    except (Erro, L.Erro):
        raise
    except Exception as e:             # noqa: BLE001  a biblioteca falha de muitas formas
        raise Erro(f"Não consegui ler o modelo deste .pbix ({L._motivo(e)}). No Power BI Desktop, use Arquivo > Exportar > Modelo do Power BI (.pbit) e envie o .pbit.") from None


def ler_relatorio(caminho: pathlib.Path) -> tuple[dict[str, bytes], bool]:
    """Os arquivos da pasta .Report e se as páginas estão no formato antigo."""
    out = {}
    with _abrir(caminho) as z:
        nomes = z.namelist()
        novo = any(n.startswith("Report/definition/") for n in nomes)
        for i in z.infolist():
            n = i.filename
            if n.endswith("/") or not n.startswith(("Report/definition/", "Report/StaticResources/", "Report/CustomVisuals/")):
                continue
            if i.file_size > L.MAX_ENTRADA:
                raise Erro("Um arquivo de dentro do relatório é grande demais; ele parece corrompido.")
            dado = z.read(n)
            if n.startswith("Report/definition/") and n.endswith(".json"):      # no arquivo vem numa linha só; no projeto, o Power BI escreve com recuo
                try:
                    dado = M.gravar_json(dado, M.ler_json(dado))
                except ValueError:
                    raise Erro("Uma página do relatório não pôde ser lida; o arquivo parece corrompido.") from None
            out[_pasta_segura(n[len("Report/"):])] = dado
        if not novo:
            if "Report/Layout" not in nomes:
                raise Erro("O arquivo não tem páginas de relatório.")
            out["report.json"] = (json.dumps(json.loads(L._texto_zip(z.read("Report/Layout")).lstrip("\ufeff")), ensure_ascii=False, indent=2) + "\n").encode()
    return out, not novo


def _plataforma(tipo, nome):
    return {"$schema": ESQUEMA + "gitIntegration/platformProperties/2.0.0/schema.json", "metadata": {"type": tipo, "displayName": nome},
            "config": {"version": "2.0", "logicalId": str(uuid.uuid5(uuid.NAMESPACE_URL, f"{tipo}/{nome}"))}}


def montar(caminho, nome: str, modelo=None, abrir_pbix=None) -> tuple[dict[str, bytes], dict]:
    """{arquivo do projeto: conteúdo} e o resumo. Não grava nada."""
    caminho = pathlib.Path(caminho)
    rel, antigo = ler_relatorio(caminho)
    try:
        doc, perdas = ler_modelo(pathlib.Path(modelo) if modelo else caminho, abrir_pbix)
        textos, mais = tmdl(doc)
        ruins = conferir(doc, textos)
    except L.Erro as e:
        raise Erro(str(e)) from None
    except (KeyError, TypeError, AttributeError, ValueError) as e:
        raise Erro(f"O modelo deste arquivo tem um formato que não conheço ({type(e).__name__}). {SALVE}") from None
    if ruins:
        raise Erro(f"O modelo escrito não ficou igual ao original em {len(ruins)} ponto{'s' if len(ruins) > 1 else ''} ({ruins[0]}). Nada foi gravado. {SALVE}")
    js = lambda d: (json.dumps(d, ensure_ascii=False, indent=2) + "\n").encode()      # noqa: E731
    arq = {f"{nome}.pbip": js({"$schema": ESQUEMA + "pbip/pbipProperties/1.0.0/schema.json", "version": "1.0", "artifacts": [{"report": {"path": f"{nome}.Report"}}], "settings": {"enableAutoRecovery": True}}),
           ".gitignore": b"**/.pbi/localSettings.json\n**/.pbi/cache.abf\n",
           f"{nome}.Report/.platform": js(_plataforma("Report", nome)), f"{nome}.SemanticModel/.platform": js(_plataforma("SemanticModel", nome)),
           f"{nome}.Report/definition.pbir": js({"$schema": ESQUEMA + "item/report/definitionProperties/2.0.0/schema.json", "version": "4.0", "datasetReference": {"byPath": {"path": f"../{nome}.SemanticModel"}}}),
           f"{nome}.SemanticModel/definition.pbism": js({"$schema": ESQUEMA + "item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.0", "settings": {}})}
    arq |= {f"{nome}.Report/{k}": v for k, v in rel.items()}
    arq |= {f"{nome}.SemanticModel/definition/{k}": v.encode() for k, v in textos.items()}
    m = L.ler_tmdl(textos)
    paginas = [k for k in rel if re.fullmatch(r"definition/pages/[^/]+/page\.json", k)] if not antigo else json.loads(rel["report.json"]).get("sections", [])
    return arq, {"nome": nome, "antigo": antigo, "fora": sorted(set(perdas + mais)), "paginas": len(paginas), "tabelas": len(m["tabelas"]),
                 "medidas": sum(len(t["medidas"]) for t in m["tabelas"].values()), "relacoes": len(m["relacoes"])}


def documento(r: dict, origem: str) -> str:
    o = [f"# Conversão de {origem} em projeto", "", "O arquivo original não foi tocado. O projeto foi lido de volta, e tabelas, colunas, fórmulas, relações, origem dos dados e papéis saíram iguais aos do original.", "",
         "| O que veio | Quantos |", "|---|---|", *(f"| {t} | {r[k]} |" for t, k in (("Páginas", "paginas"), ("Tabelas", "tabelas"), ("Indicadores", "medidas"), ("Relações", "relacoes"))), "", "## O que ficou de fora", "",
         *([f"- {x}" for x in r["fora"]] or ["- nada do modelo"]), "- os dados: o projeto abre vazio, e a atualização busca de novo na origem", "- o desenho do diagrama de relações"]
    if r["antigo"]:
        o += ["", "## Páginas no formato antigo", "", "Dá para criar e mudar indicador, mas não para pôr um visual na página nem trocar nome por código. Para liberar tudo, abra o projeto no Power BI Desktop e salve uma vez: ele oferece o formato novo."]
    return "\n".join([*o, "", "## Para usar", "", f"1. Mude o indicador por código (`mudar.py`) ou pela tela.\n2. Abra `{r['nome']}.pbip` no Power BI Desktop.\n3. Clique em Atualizar e confira os números com o arquivo original.", ""])


def nome_simples(texto: str) -> str:
    s = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")[:30].strip("_") or "relatorio"      # curto: o Windows recusa caminho com mais de 260 letras


def converter(caminho, nome: str | None = None, modelo=None, origem: str | None = None, abrir_pbix=None) -> dict:
    """Grava o projeto numa pasta nova e devolve o resumo com o caminho. Nunca escreve por cima de um projeto."""
    caminho = pathlib.Path(caminho).expanduser()
    base = nome_simples(nome or caminho.stem)
    arq, r = montar(caminho, base, modelo and pathlib.Path(modelo).expanduser(), abrir_pbix)
    PROJETOS.mkdir(parents=True, exist_ok=True)
    pasta, k = PROJETOS / base, 1
    with tempfile.TemporaryDirectory(dir=PROJETOS, prefix=".meio_") as t:      # só aparece inteiro: se parar no meio, não sobra metade
        t = pathlib.Path(t) / "x"
        for f, b in arq.items():
            p = t / "projeto" / f
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b)
        (t / "CONVERSAO.md").write_text(documento(r, origem or caminho.name), encoding="utf-8")
        while pasta.exists():
            k += 1
            pasta = PROJETOS / f"{base}_{k}"
        shutil.move(str(t), str(pasta))
    return {**r, "projeto": str(pasta / "projeto")}


def main(a) -> int:
    def op(nome):
        return a[a.index(nome) + 1] if nome in a and a.index(nome) + 1 < len(a) else None
    if a[:1] == ["testar"]:
        import testes_converter
        return 0 if testes_converter.testar() else 1
    if not a or a[0].startswith("-"):
        print(__doc__)
        return 2
    try:
        r = converter(a[0], op("--nome"), op("--modelo"))
    except (Erro, OSError) as e:
        print(f"ERRO: {e}")
        return 1
    print(f"projeto em {r['projeto']}\n{r['paginas']} páginas, {r['tabelas']} tabelas, {r['medidas']} indicadores e {r['relacoes']} relações")
    print("\n".join(f"ficou de fora: {x}" for x in r["fora"]) or "nada do modelo ficou de fora")
    if r["antigo"]:
        print("as páginas estão no formato antigo: dá para mudar indicador, mas não pôr visual na página (veja o CONVERSAO.md)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

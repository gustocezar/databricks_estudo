#!/usr/bin/env python3
"""Mapa do modelo do Power BI ligado ao Unity Catalog: o desenho de entidade e relacionamento, a lista única de tabelas
(está no catálogo ou não, e por quê), a linhagem da base bruta aos visuais e as relações conferidas com as chaves.

  python3 powerbi_migracao/migrar.py mapa <apelido>      grava MAPA.md e mapa.html na pasta do relatório
  python3 powerbi_migracao/mapa.py testar                testes sem rede

Não usa rede nem warehouse: junta o que `tudo` leu do Power BI com o que `linhagem` leu do catálogo. Sem `linhagem`, o
desenho sai do mesmo jeito, e as tabelas do Databricks ficam como "não conferida".

Honestidade (L41): "não achada" pode ser falta de permissão; nome achado em outro workspace não prova que é a mesma
tabela; chave no catálogo é a declarada, e o Databricks não a impõe. O que não deu para conferir sai dito assim."""
from __future__ import annotations

import collections
import datetime as dt
import html as H
import json
import pathlib
import re
import sys

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import catalogo_uc as C  # noqa: E402
import desenho as Q  # noqa: E402

UC, NAO_ACHADA, NAO_CONFERIDA, FORA, PBI, DESCONHECIDA = "no Unity Catalog", "não achada", "não conferida", "fora do Databricks", "criada no Power BI", "origem não reconhecida"
SITUACOES = {
    UC: "a tabela que o Power BI lê existe no catálogo",
    NAO_ACHADA: "aponta para o Databricks, mas o catálogo não a mostrou: não existe ou falta permissão",
    NAO_CONFERIDA: "aponta para o Databricks, e ninguém olhou o catálogo ainda, ou ele é de outro workspace",
    FORA: "vem de arquivo, site ou outro banco",
    PBI: "calculada em DAX, digitada ou só com medidas: não tem tabela de origem",
    DESCONHECIDA: "o leitor não entendeu de onde vem",
}
NO_PBI = {"calculada em DAX", "digitada no Power BI", "só medidas"}
PODE_SER_DATABRICKS = {"Odbc", "OleDb", "Spark", "PowerBI", "PowerPlatform", "AnalysisServices"}      # o Databricks pode estar por trás
FK, CHAVE, COMPOSTA, SEM_CHAVE, VISAO, NAO_DA = "relação declarada no catálogo", "chave confere, relação não declarada", "chave do catálogo tem mais colunas", "chave não declarada no catálogo", "é uma view: não guarda chave", "não dá para conferir"
LARGURA, PASSO, FOLGA = 250, 370, 26


# ---------- situação de cada tabela ----------

def situacao(nome: str, t: dict, cat: dict | None) -> tuple[str, str]:
    """(situação, motivo) de uma tabela do modelo."""
    o = t.get("origem") or {}
    con = o.get("conector") or "desconhecido"
    if con in NO_PBI:
        return PBI, con
    if con != "Databricks":
        if con == "desconhecido" or con in PODE_SER_DATABRICKS:
            return DESCONHECIDA, "o conector não foi reconhecido" if con == "desconhecido" else f"vem por {con}, que pode ler o Databricks por trás: confirme"
        return FORA, f"vem de {con}"
    objs = objetos(t)
    if not objs:
        return DESCONHECIDA, "lê o Databricks, mas a tabela não foi reconhecida" + (": o SQL usa nome curto" if o.get("sql") else "")
    if cat is None:
        return NAO_CONFERIDA, "rode `linhagem` para olhar o catálogo"
    lidos = cat["objetos"]
    if any(x not in lidos for x in objs):
        return NAO_CONFERIDA, "o catálogo foi lido antes desta versão do relatório: rode `linhagem` de novo"
    nao = [x for x in objs if not lidos[x]["achado"]]
    if nao:
        return NAO_ACHADA, "; ".join(f"{x}: {lidos[x].get('erro') or 'não achada'}" for x in nao)
    if cat.get("mesmo_workspace") is False:
        return NAO_CONFERIDA, "o nome existe no workspace lido, mas o Power BI aponta para outro: use o perfil certo"
    tc = cat["tabelas"].get(nome) or {}
    if tc.get("ausentes"):
        return UC, f"faltam {len(tc['ausentes'])} coluna(s) no catálogo: {', '.join(tc['ausentes'][:6])}" + ("; podem ser criadas no Power Query" if tc.get("ausencia_duvidosa") else "")
    return UC, "colunas não conferidas: SQL escrito no Power BI" if o.get("sql") else "todas as colunas lidas existem"


def objetos(t: dict) -> list[str]:
    o = t.get("origem") or {}
    return ([o["objeto"]] if o.get("objeto") else C.tabelas_do_sql(o.get("sql"))) if o.get("conector") == "Databricks" else []


def fisica(t: dict, coluna: str) -> str | None:
    """O nome da coluna no Databricks; None se o Power BI a calcula."""
    c = t["colunas"].get(coluna) or {}
    f = c.get("fonte") or coluna
    return None if c.get("dax") else ((t.get("origem") or {}).get("renomes") or {}).get(f, f)


def conferir_relacao(r: dict, tabelas: dict, sit: dict, cat: dict | None) -> tuple[str, str]:
    """A relação do Power BI contra a chave primária e a relação declaradas no catálogo."""
    (a, ca), (b, cb) = r["de"], r["para"]
    for n in (a, b):
        if n not in tabelas or sit[n][0] != UC:
            return NAO_DA, f"{n}: {sit[n][0] if n in sit else 'tabela não lida'}"
    if r["muitos_para_muitos"]:
        return NAO_DA, "muitos para muitos: não há lado com chave única"
    oa, ob = objetos(tabelas[a]), objetos(tabelas[b])
    if len(oa) != 1 or len(ob) != 1 or any((tabelas[n].get("origem") or {}).get("sql") for n in (a, b)):
        return NAO_DA, "a tabela vem de SQL escrito no Power BI"
    fa, fb = fisica(tabelas[a], ca), fisica(tabelas[b], cb)
    if not fa or not fb:
        return NAO_DA, "a coluna é calculada no Power BI"
    lidos = (cat or {}).get("objetos") or {}
    x, y = lidos.get(oa[0]) or {}, lidos.get(ob[0]) or {}
    pk = [c.lower() for c in y.get("pk") or []]
    if "fks" not in x:
        return NAO_DA, "o catálogo foi lido por uma versão antiga: rode `linhagem` de novo"
    if any([c.lower() for c in f["colunas"]] == [fa.lower()] and f["referencia"].lower() == ob[0].lower() for f in x["fks"]) and pk == [fb.lower()]:
        return FK, f"{fa} → {fb}"
    if pk == [fb.lower()]:
        return CHAVE, f"{fb} é a chave de {ob[0]}"
    if fb.lower() in pk:
        return COMPOSTA, f"a chave é {', '.join(y['pk'])}: só por {fb}, pode haver mais de uma linha"
    if "VIEW" in (y.get("tipo") or "").upper():
        return VISAO, f"confira na origem se {fb} se repete"
    return SEM_CHAVE, f"a chave declarada é {', '.join(y['pk'])}" if pk else f"nada garante que {fb} não se repete"


# ---------- uso nos visuais ----------

def _tabelas_do_filtro(x) -> set[str]:
    if isinstance(x, dict):
        return ({x["tabela"]} if isinstance(x.get("tabela"), str) else set()).union(*(_tabelas_do_filtro(v) for v in x.values()), set())
    return set().union(*(_tabelas_do_filtro(v) for v in x), set()) if isinstance(x, (list, tuple)) else set()


def citadas(dax: str, tabelas) -> list[str]:
    """Tabelas do modelo escritas numa fórmula: 'Nome' ou Nome[coluna]. Texto entre aspas duplas não conta."""
    s = re.sub(r'"(?:[^"]|"")*"|//[^\n]*|--[^\n]*|/\*.*?\*/', " ", dax or "", flags=re.S)
    return [n for n in tabelas if f"'{n.lower()}'" in s.lower() or re.search(rf"(?<![\w'\[.]){re.escape(n)}(?![\w'\].])", s, re.I)]


def da_medida(m: dict, medida: str) -> set[str]:
    """Tabelas de uma medida. A fórmula que o tradutor não lê cai na busca pelo nome: melhor sobrar que dar por sem uso."""
    d = Q.dependencias(m, medida)
    out = set(d["tabelas"])
    for n in d["medidas"]:
        f = next(t["medidas"][n]["dax"] for t in m["tabelas"].values() if n in t["medidas"])
        try:
            Q.X.ler(f)
        except Q.X.NaoTraduz:
            out |= set(citadas(f, m["tabelas"]))
    return out


def usos(inv: dict) -> tuple[dict[str, list[str]], set[str]]:
    """({tabela: [página › visual]}, tabelas que só entram em filtro)."""
    m, out, filtro = inv["modelo"], collections.defaultdict(list), _tabelas_do_filtro(inv["relatorio"].get("filtros") or [])
    for pg in inv["relatorio"]["paginas"]:
        filtro |= _tabelas_do_filtro(pg.get("filtros") or [])
        for v in pg["visuais"]:
            filtro |= _tabelas_do_filtro(v.get("filtros") or [])
            ts = set()
            for c in (c for cs in (v.get("papeis") or {}).values() for c in cs):
                if c.get("t") == "med":
                    ts |= da_medida(m, c["nome"])
                else:
                    ts |= _tabelas_do_filtro(c)
            nome = v["titulo"] if isinstance(v.get("titulo"), str) and v["titulo"] else v["tipo"]
            for t in ts:
                if (x := f"{pg['titulo']} › {nome}") not in out[t]:
                    out[t].append(x)
    return dict(out), filtro - set(out)


# ---------- montagem ----------

def montar(inv: dict, cat: dict | None, nome: str) -> dict:
    m = inv["modelo"]
    ts = m["tabelas"]
    sit = {n: situacao(n, t, cat) for n, t in ts.items()}
    onde, so_filtro = usos(inv)
    rel = []
    for r in m["relacoes"]:
        s, p = conferir_relacao(r, ts, sit, cat)
        rel.append({"de": r["de"], "para": r["para"], "ativa": r["ativa"], "dois_lados": r["dois_lados"], "mm": r["muitos_para_muitos"], "situacao": s, "motivo": p})
    ligadas = {n for r in rel for n in (r["de"][0], r["para"][0])}
    tabs = {}
    for n, t in ts.items():
        chaves = list(dict.fromkeys(c for r in rel for x, c in (r["para"], r["de"]) if x == n))
        o = t.get("origem") or {}
        objs = objetos(t)
        expr = ((t.get("particao") or {}).get("expr") or "") if o.get("conector") == "calculada em DAX" else ""
        cam = []
        for x in objs:
            u = (cat or {"objetos": {}})["objetos"].get(x) or {}
            cam.append({"objeto": x, "tipo": u.get("tipo") or "", "niveis": u["niveis"][1:] if u.get("achado") else [],
                        "aviso": "" if not u.get("achado") else f"linhagem não lida: {u['linhagem_erro']}" if u.get("linhagem_erro") else "sem acesso a parte da origem" if u.get("sem_acesso")
                        else "" if len(u["niveis"]) > 1 else "o catálogo não registrou de onde ela vem"})
        tabs[n] = {"situacao": sit[n][0], "motivo": sit[n][1], "conector": o.get("conector") or "desconhecido", "caminho": cam,
                   "junta": [f"{j['outra']}" + (f" ({j['origem']['objeto']})" if (j.get("origem") or {}).get("objeto") else "") for j in o.get("juncoes") or []],
                   "chaves": chaves, "vem_de": [x for x in citadas(expr, ts) if x != n], "param_campo": bool(re.search(r"\bNAMEOF\s*\(", expr, re.I)), "colunas": sum(not c.startswith("RowNumber") for c in t["colunas"]), "medidas": len(t["medidas"]), "usos": onde.get(n, []), "so_filtro": n in so_filtro,
                   "solta": n not in ligadas and bool(t["colunas"]) and not (t["medidas"] and o.get("conector") in NO_PBI), "oculta": bool(t.get("oculta"))}
    d = {"nome": nome, "quando": dt.datetime.now().strftime("%d/%m/%Y %H:%M"), "catalogo": (cat or {}).get("quando"), "outro_workspace": bool(cat) and cat.get("mesmo_workspace") is False,
         "workspace_incerto": bool(cat) and cat.get("mesmo_workspace") is None, "cortou": bool((cat or {}).get("cortou")), "tabelas": tabs, "relacoes": rel}
    d["posicao"] = desenhar(tabs, rel)
    return d


def altura(t: dict) -> int:
    return 62 + 20 * min(len(t["chaves"]), 8)


def desenhar(tabs: dict, rel: list[dict]) -> dict[str, list[int]]:
    """Posição de cada caixa: no centro, quem só aponta (os fatos); em volta, quem é apontado. Tabela sem relação vai embaixo."""
    viz = collections.defaultdict(list)
    for r in rel:
        a, b = r["de"][0], r["para"][0]
        if a != b and a in tabs and b in tabs:
            viz[a].append(b)
            viz[b].append(a)
    apontadas = {r["para"][0] for r in rel if r["de"][0] != r["para"][0]}
    pos, topo, vistos = {}, 0, set()
    for raiz in sorted(viz, key=lambda n: (-len(viz[n]), n)):
        if raiz in vistos:
            continue
        grupo, fila = {raiz}, [raiz]
        while fila:
            for v in viz[fila.pop()]:
                if v not in grupo:
                    grupo.add(v)
                    fila.append(v)
        vistos |= grupo
        centro = sorted((n for n in grupo if n not in apontadas), key=lambda n: (-len(viz[n]), n)) or [raiz]
        lado, camadas, nivel, feitas = {n: 0 for n in centro}, {0: centro}, centro, set(centro)
        while nivel:                                                   # em volta, camada a camada; o primeiro nível se divide nos dois lados
            prox = list(dict.fromkeys(v for n in nivel for v in viz[n] if v not in feitas))
            for v in prox:
                pai = next(p for p in viz[v] if p in lado and p in nivel)
                s = lado[pai] and (1 if lado[pai] > 0 else -1)
                if not s:
                    peso = {x: sum(altura(tabs[n]) + FOLGA for n in camadas.get(x, [])) for x in (-1, 1)}
                    s = -1 if peso[-1] < peso[1] else 1
                lado[v] = lado[pai] + s
                camadas.setdefault(lado[v], []).append(v)
            feitas |= set(prox)
            nivel = prox
        alt = {c: sum(altura(tabs[n]) + FOLGA for n in ns) for c, ns in camadas.items()}
        maior, menor = max(alt.values()), min(camadas)
        for c, ns in camadas.items():
            sobra = (maior - alt[c]) / (len(ns) + 1)
            y = topo + sobra
            for n in ns:
                pos[n] = [(c - menor) * PASSO, round(y)]
                y += altura(tabs[n]) + FOLGA + sobra
        topo += round(maior) + 60
    soltas = [n for n in tabs if n not in pos]
    x = y = linha = 0
    for n in soltas:
        if x >= 4 * PASSO:
            x, y, linha = 0, y + linha + FOLGA, 0
        pos[n] = [x, topo + y]
        linha = max(linha, altura(tabs[n]))
        x += PASSO
    return pos


# ---------- documento ----------

def resumo(d: dict) -> dict[str, int]:
    n = collections.Counter(t["situacao"] for t in d["tabelas"].values())
    return {s: n[s] for s in SITUACOES if n[s]}


def avisos(d: dict) -> list[str]:
    o = []
    if any(t["situacao"] == NAO_CONFERIDA for t in d["tabelas"].values()) and not d["outro_workspace"]:
        o.append("O Unity Catalog ainda não foi lido para todas as tabelas do Databricks: rode `migrar.py linhagem` (só API, sem warehouse) e este comando de novo.")
    if d["outro_workspace"]:
        o.append("O Power BI aponta para outro workspace que não o do perfil usado: nada foi dado como achado.")
    if d["workspace_incerto"]:
        o.append("Não deu para saber se o Power BI e o perfil usado são do mesmo workspace. O nome pode ser igual e a tabela, outra.")
    if d["catalogo"]:
        o.append("A linhagem é a que o catálogo registrou nas execuções: caminho vazio não prova que não há origem. Chave no catálogo é a declarada, e o Databricks não impede repetição.")
    if d["cortou"]:
        o.append("A leitura da linhagem parou no limite: há mais origem acima.")
    return o


def _txt(s) -> str:
    return re.sub(r'["`\[\]{}|<>\n\r]', " ", str(s)).strip() or "sem nome"


def mermaid(d: dict) -> list[str]:
    ids = {n: f"t{i}" for i, n in enumerate(d["tabelas"])}
    o = ["```mermaid", "erDiagram"]
    for n, t in d["tabelas"].items():
        cols = [f'    coluna {re.sub(r"[^A-Za-z0-9_]", "_", c) if re.match(r"[A-Za-z]", c) else "c_" + re.sub(r"[^A-Za-z0-9_]", "_", c)} "{_txt(c)}"' for c in t["chaves"][:8]]
        o += [f'  {ids[n]}["{_txt(n)} · {t["situacao"]}"] {{', *cols, "  }"] if cols else [f'  {ids[n]}["{_txt(n)} · {t["situacao"]}"]']
    for r in d["relacoes"]:
        a, b = r["de"][0], r["para"][0]
        if a in ids and b in ids:
            o.append(f'  {ids[a]} }}o{"--" if r["ativa"] else ".."}{"o{" if r["mm"] else "||"} {ids[b]} : "{_txt(r["de"][1])}"')
    return o + ["```"]


def _origem(t: dict) -> str:
    return "<br>".join(x["objeto"] for x in t["caminho"]) or t["conector"]


def documento(d: dict) -> str:
    import migrar as M
    L = M.limpa
    o = [f"# Mapa do modelo e do Unity Catalog · {L(d['nome'])}", "", f"Gerado em {d['quando']}" + (f"; catálogo lido em {d['catalogo']}" if d["catalogo"] else "; catálogo ainda não lido") + ". O desenho interativo está em `mapa.html`.", "",
         "| Situação | Tabelas | O que quer dizer |", "|---|---:|---|"] + [f"| {s} | {n} | {SITUACOES[s]} |" for s, n in resumo(d).items()] + [f"| **total** | **{len(d['tabelas'])}** | |", ""]
    o += [f"- {a}" for a in avisos(d)]
    o += ["", "## Todas as tabelas", "", "| Tabela do Power BI | Situação | Por quê | Origem | Visuais que a usam | Relações |", "|---|---|---|---|---:|---:|"]
    ordem = list(SITUACOES)
    nrel = collections.Counter(n for r in d["relacoes"] for n in {r["de"][0], r["para"][0]})
    for n, t in sorted(d["tabelas"].items(), key=lambda x: (ordem.index(x[1]["situacao"]), x[0].lower())):
        o.append(f"| {L(n)} | {t['situacao']} | {L(t['motivo'])} | {'<br>'.join(L(x) for x in _origem(t).split('<br>'))} | {len(t['usos']) or ('só em filtro' if t['so_filtro'] else 0)} | {nrel[n]} |")
    jun = [(n, t["junta"]) for n, t in d["tabelas"].items() if t["junta"]]
    if jun:
        o += ["", "**Junções feitas no Power Query.** A tabela abaixo também lê outra consulta, que o catálogo não conferiu:", ""] + [f"- {L(n)}: {L(', '.join(j))}" for n, j in jun]
    o += ["", "## Entidade e relacionamento", "", *mermaid(d), "", "## Relações conferidas com o catálogo", ""]
    if d["relacoes"]:
        o += ["| De (muitos) | Para (um) | Ativa | No catálogo | Detalhe |", "|---|---|---|---|---|"]
        o += [f"| {L('.'.join(r['de']))} | {L('.'.join(r['para']))} | {'sim' if r['ativa'] else 'não'} | {r['situacao']} | {L(r['motivo'])} |" for r in d["relacoes"]]
    else:
        o.append("O modelo não tem relações.")
    soltas = [n for n, t in d["tabelas"].items() if t["solta"]]
    if soltas:
        o += ["", "**Tabelas sem relação com nenhuma outra:** " + ", ".join(L(n) for n in soltas) + "."]
    par = [n for n, t in d["tabelas"].items() if t["param_campo"] and not t["usos"]]
    if par:
        o += ["", "**Parâmetros de campo:** " + ", ".join(L(n) for n in par) + ". O arquivo guarda o campo escolhido, e não o parâmetro: não dá para dizer se um visual os usa."]
    sem = [n for n, t in d["tabelas"].items() if not t["usos"] and not t["so_filtro"] and not t["medidas"] and not t["param_campo"]]
    if sem:
        o += ["", "**Tabelas que nenhum visual nem filtro usa:** " + ", ".join(L(n) for n in sem) + ". Confira antes de tirar: uma relação ou uma regra de acesso pode depender delas."]
    o += ["", "## Da base bruta aos visuais", ""]
    for n, t in d["tabelas"].items():
        for x in t["caminho"] or [None]:
            passos = [", ".join(f"`{y}`" for y in ns) for ns in reversed(x["niveis"])] + [f"`{x['objeto']}`"] if x else [t["conector"] + (f" ({L(chr(44).join(t['vem_de'])).replace(chr(44), ', ')})" if t["vem_de"] else "")]
            o.append(f"- {' → '.join(passos)} → **{L(n)}** → {'uso não identificado (parâmetro de campo)' if t['param_campo'] and not t['usos'] else str(len(t['usos'])) + ' visual(is)'}" + (f" ({x['aviso']})" if x and x["aviso"] else ""))
    return "\n".join(o) + "\n"


# ---------- página ----------

def cores() -> dict:
    """Só da fonte única do projeto (docs/marca/marca.json)."""
    m = json.loads((AQUI.parent / "docs" / "marca" / "marca.json").read_text(encoding="utf-8"))
    s, a = m["status"], m["apresentacao"]
    return {**{k: a[k] for k in ("dark", "light", "card", "line", "accent", "blue", "ink", "body", "muted", "neutral")},
            "situacao": {UC: s["bom"], NAO_ACHADA: s["critico"], NAO_CONFERIDA: a["neutral"], FORA: s["serio"], PBI: m["series"]["claro"][6], DESCONHECIDA: s["alerta"]}}


def pagina(d: dict) -> str:
    c = cores()
    dados = {**d, "situacoes": SITUACOES, "cores": c["situacao"], "avisos": [a.replace("`", "") for a in avisos(d)], "largura": LARGURA, "altura": {n: altura(t) for n, t in d["tabelas"].items()}}
    var = ";".join(f"--{k}:{v}" for k, v in c.items() if k != "situacao")
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'"><title>Mapa · {H.escape(d['nome'])}</title>
<style>:root{{{var}}}{(AQUI / 'mapa.css').read_text(encoding='utf-8')}</style></head><body>
<header><div><h1>{H.escape(d['nome'])}</h1><p id="quando"></p></div><input id="busca" type="search" placeholder="Procurar tabela" aria-label="Procurar tabela"></header>
<div id="filtros" role="group" aria-label="Mostrar por situação"></div><ul id="avisos"></ul>
<nav role="tablist"><button role="tab" data-aba="desenho" aria-selected="true">Desenho</button><button role="tab" data-aba="tabelas" aria-selected="false">Tabelas</button><button role="tab" data-aba="relacoes" aria-selected="false">Relações</button><button role="tab" data-aba="linhagem" aria-selected="false">Linhagem</button></nav>
<main><section id="desenho"><div class="barra"><button id="menos" aria-label="Diminuir">−</button><button id="mais" aria-label="Aumentar">+</button><button id="caber">Caber na tela</button><span>Clique numa tabela para ver o detalhe. Arraste para mover.</span></div>
<div class="lado"><div id="quadro"><svg id="svg" role="img" aria-label="Desenho das tabelas e relações"></svg></div><aside id="detalhe" aria-live="polite"></aside></div>
<p class="leg">N e 1 marcam os lados da relação · tracejada: inativa · seta nos dois lados: filtra nos dois sentidos · linha azul: a chave confere no catálogo</p></section>
<section id="tabelas" hidden></section><section id="relacoes" hidden></section><section id="linhagem" hidden></section></main>
<script type="application/json" id="dados">{Q._json(dados)}</script><script>{(AQUI / 'mapa.js').read_text(encoding='utf-8')}</script></body></html>
"""


def gravar(pasta: pathlib.Path) -> dict:
    import migrar as M
    inv = json.loads((pasta / "inventario.json").read_text(encoding="utf-8"))
    if not inv["modelo"]["tabelas"]:
        raise ValueError("o relatório foi lido sem o modelo: peça o .pbit ou o projeto e rode `tudo` com --modelo")
    d = montar(inv, C.ler(pasta), json.loads((pasta / "plano.json").read_text(encoding="utf-8"))["nome"])
    M.grava(pasta / "MAPA.md", documento(d))
    M.grava(pasta / "mapa.html", pagina(d))
    return d


# ---------- testes sem rede ----------

def _modelo():
    def col(fonte=None, dax=None):
        return {"fonte": fonte, "dax": dax}

    def tab(con, objeto=None, sql=None, cols=(), medidas=None, **k):
        return {"colunas": {c: col() if isinstance(c, str) else c for c in cols} if not isinstance(cols, dict) else cols, "medidas": medidas or {}, "particao": None,
                "origem": {"conector": con, "objeto": objeto, "sql": sql, "renomes": {}, "pendencias": [], **k}} | ({"particao": k["particao"]} if "particao" in k else {})
    ts = {"Vendas": tab("Databricks", "c.g.fato", cols={"Loja Id": col("loja_id"), "Dia": col("dia"), "Prod": col("prod"), "Calc": col(None, "1+1"), "Cli": col("cli"), "V": col("v")}, medidas={"Total": {"dax": "SUM(Vendas[V])"}}),
          "Lojas": tab("Databricks", "c.g.loja", cols={"Cod": col("Cod")}, renomes={"Cod": "loja_id"}), "Dias": tab("Databricks", "c.g.dia", cols=["dia"]), "Produto": tab("Databricks", "c.g.v_prod", cols=["prod"]),
          "Cliente": tab("Databricks", "c.g.cli", cols=["cli"]), "Sumida": tab("Databricks", "c.g.sumida", cols=["x"]), "Meta": tab("Excel", cols=["loja"]), "Param": tab("calculada em DAX", cols=["p"], particao={"expr": "{(\"Produto\", NAMEOF('Lojas'[Cod]), 0)}"}), "Resumo": tab("calculada em DAX", cols=["p"], particao={"expr": "SUMMARIZE(Vendas, Dias[dia]) // Cliente"}),
          "Medidas": tab("só medidas", medidas={"M": {"dax": "[Total]"}, "Ruim": {"dax": "FOO('Odb'[a],"}}), "Odb": tab("Odbc", cols=["a"]), "Curta": tab("Databricks", sql="select * from tab", cols=["a"]), "Sql": tab("Databricks", sql="select * from c.g.fato join c.g.sumida", cols=["a"])}

    def rel(a, ca, b, cb, **k):
        return {"de": [a, ca], "para": [b, cb], "ativa": True, "dois_lados": False, "muitos_para_muitos": False, **k}
    rs = [rel("Vendas", "Loja Id", "Lojas", "Cod"), rel("Vendas", "Dia", "Dias", "dia"), rel("Vendas", "Prod", "Produto", "prod"), rel("Vendas", "Cli", "Cliente", "cli", ativa=False),
          rel("Meta", "loja", "Lojas", "Cod"), rel("Vendas", "Calc", "Dias", "dia"), rel("Vendas", "Dia", "Cliente", "cli", muitos_para_muitos=True)]
    vis = [{"tipo": "kpi", "titulo": "Total </script><b>", "papeis": {"v": [{"t": "med", "nome": "Total"}]}, "filtros": [{"tabela": "Meta"}]}, {"tipo": "tabela", "titulo": None, "papeis": {"l": [{"t": "col", "tabela": "Lojas", "nome": "Cod"}]}}, {"tipo": "kpi", "titulo": "Quebrada", "papeis": {"v": [{"t": "med", "nome": "Ruim"}]}}]
    return {"modelo": {"tabelas": ts, "relacoes": rs}, "relatorio": {"filtros": [], "paginas": [{"titulo": "P1", "filtros": [], "visuais": vis}]}}


def _catalogo():
    def ob(tipo="MANAGED", pk=(), fks=(), niveis=None, x="", **k):
        return {"achado": True, "tipo": tipo, "pk": list(pk), "fks": [{"colunas": a, "referencia": b} for a, b in fks], "niveis": niveis or [[x]], "linhagem_erro": None, "sem_acesso": [], **k}
    os_ = {"c.g.fato": ob(fks=[(["loja_id"], "c.g.loja")], niveis=[["c.g.fato"], ["c.s.vendas"], ["c.bronze.vendas"]]), "c.g.loja": ob(pk=["LOJA_ID"], x="c.g.loja"), "c.g.dia": ob(pk=["dia"], x="c.g.dia"),
           "c.g.v_prod": ob("VIEW", x="c.g.v_prod"), "c.g.cli": ob(pk=["cli", "versao"], x="c.g.cli"), "c.g.sumida": {"achado": False, "erro": "não existe ou sem permissão de leitura"}}
    return {"quando": "01/01/2026 08:00", "mesmo_workspace": True, "objetos": os_, "tabelas": {"Dias": {"ausentes": ["feriado"], "ausencia_duvidosa": False}}, "cortou": False}


def testar() -> int:
    import copy
    feitos, falhas = [], []

    def ok(n, c):
        feitos.append(n)
        if not c:
            falhas.append(n)
            print(f"FALHA {n}")
    inv, cat = _modelo(), _catalogo()
    d = montar(inv, cat, "Teste")
    s = {n: t["situacao"] for n, t in d["tabelas"].items()}
    ok("toda tabela do modelo tem uma situação", list(s) == list(inv["modelo"]["tabelas"]) and set(s.values()) <= set(SITUACOES))
    ok("tabela lida e achada está no catálogo", s["Vendas"] == s["Lojas"] == UC)
    ok("tabela que o catálogo não mostrou é não achada, com o motivo", s["Sumida"] == NAO_ACHADA and "permissão" in d["tabelas"]["Sumida"]["motivo"])
    ok("SQL com uma das tabelas sem achar não conta como no catálogo", s["Sql"] == NAO_ACHADA)
    ok("Excel é fora; DAX e só medidas são do Power BI", (s["Meta"], s["Param"], s["Medidas"]) == (FORA, PBI, PBI))
    ok("ODBC pode ter o Databricks por trás: não é dado como fora", s["Odb"] == DESCONHECIDA and "confirme" in d["tabelas"]["Odb"]["motivo"])
    ok("SQL com nome curto é origem não reconhecida", s["Curta"] == DESCONHECIDA)
    ok("coluna que falta no catálogo é dita", "feriado" in d["tabelas"]["Dias"]["motivo"])
    d0 = montar(inv, None, "Teste")
    ok("sem ler o catálogo, nada é dado como achado nem como ausente", {t["situacao"] for t in d0["tabelas"].values()} == {NAO_CONFERIDA, FORA, PBI, DESCONHECIDA} and "linhagem" in " ".join(avisos(d0)))
    outro = montar(inv, {**cat, "mesmo_workspace": False}, "T")
    ok("nome igual em outro workspace não é dado como achado", UC not in {t["situacao"] for t in outro["tabelas"].values()} and avisos(outro))
    ok("workspace incerto sai com aviso", any("mesmo workspace" in a for a in avisos(montar(inv, {**cat, "mesmo_workspace": None}, "T"))))
    velho = copy.deepcopy(cat)
    del velho["objetos"]["c.g.dia"]
    ok("catálogo lido antes do relatório atual não vale para a tabela nova", montar(inv, velho, "T")["tabelas"]["Dias"]["situacao"] == NAO_CONFERIDA)
    r = [x["situacao"] for x in d["relacoes"]]
    ok("relação declarada confere, com renome do Power Query e maiúscula", r[0] == FK)
    ok("só a chave confere quando a relação não foi declarada", r[1] == CHAVE)
    ok("view não guarda chave", r[2] == VISAO)
    ok("chave com mais colunas avisa que a linha pode se repetir", r[3] == COMPOSTA and "mais de uma linha" in d["relacoes"][3]["motivo"])
    ok("tabela fora do catálogo não tem relação conferida", r[4] == NAO_DA and "Meta" in d["relacoes"][4]["motivo"])
    ok("coluna calculada e muitos para muitos não se conferem", r[5] == r[6] == NAO_DA)
    errada = copy.deepcopy(cat)
    errada["objetos"]["c.g.fato"]["fks"][0]["referencia"] = "c.g.outra"
    errada["objetos"]["c.g.dia"]["pk"] = []
    e = [x["situacao"] for x in montar(inv, errada, "T")["relacoes"]]
    ok("relação declarada para outra tabela não vale, e sem chave é dito", e[0] == CHAVE and e[1] == SEM_CHAVE)
    antigo = copy.deepcopy(cat)
    del antigo["objetos"]["c.g.fato"]["fks"]
    ok("catálogo lido por versão antiga pede nova leitura", montar(inv, antigo, "T")["relacoes"][0]["situacao"] == NAO_DA)
    ok("o uso segue a medida até a tabela", d["tabelas"]["Vendas"]["usos"] == ["P1 › Total </script><b>"] and d["tabelas"]["Lojas"]["usos"] == ["P1 › tabela"])
    ok("tabela só em filtro não é dada como sem uso", d["tabelas"]["Meta"]["so_filtro"] and "sem uso" not in documento(d) and "Meta" not in documento(d).split("nem filtro usa:** ")[1].split("\n")[0])
    ok("tabela solta é apontada; a só de medidas, não", d["tabelas"]["Sumida"]["solta"] and not d["tabelas"]["Medidas"]["solta"] and not d["tabelas"]["Lojas"]["solta"])
    sem = documento(d).split("nem filtro usa:** ")[1].split("\n")[0]
    ok("fórmula que o tradutor não lê ainda conta como uso", d["tabelas"]["Odb"]["usos"] == ["P1 › Quebrada"] and "Odb" not in sem)
    ok("parâmetro de campo não é dado como sem uso", "Param" not in sem and "Parâmetros de campo:** Param." in documento(d))
    ok("tabela calculada diz de quais tabelas nasce, sem contar comentário nem texto", d["tabelas"]["Resumo"]["vem_de"] == ["Vendas", "Dias"] and d["tabelas"]["Param"]["vem_de"] == ["Lojas"]
       and "calculada em DAX (Vendas, Dias)" in documento(d))
    pos = d["posicao"]
    caixas = [(x, y, x + LARGURA, y + altura(d["tabelas"][n])) for n, (x, y) in pos.items()]
    ok("toda tabela aparece no desenho, sem uma em cima da outra", set(pos) == set(d["tabelas"])
       and not any(a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3] for i, a in enumerate(caixas) for b in caixas[i + 1:]))
    ok("o fato fica no meio das dimensões", min(pos[n][0] for n in ("Lojas", "Dias", "Produto", "Cliente")) < pos["Vendas"][0] < max(pos[n][0] for n in ("Lojas", "Dias", "Produto", "Cliente")))
    volta = desenhar({n: {"chaves": ["k"]} for n in "ABC"}, [{"de": [a, "k"], "para": [b, "k"]} for a, b in ("AB", "BC", "CA", "AA")])
    ok("relações em círculo não travam o desenho", len(volta) == 3)
    doc = documento(d)
    ok("a linhagem vai da base bruta ao visual, nessa ordem", "`c.bronze.vendas` → `c.s.vendas` → `c.g.fato` → **Vendas** → 1 visual" in doc)
    ok("sem origem registrada é dito, e não escondido", "não registrou de onde ela vem" in doc)
    ok("o desenho do documento tem todas as tabelas e relações", doc.count("}o--") + doc.count("}o..") == len(d["relacoes"]) and all(f't{i}["' in doc for i in range(len(d["tabelas"]))) and "}o..|| t4" in doc)
    p = pagina(d)
    ok("nome com código não vira código na página", "Total </script>" not in p and p.count("</script>") == 2 and "default-src 'none'" in p)
    js = (AQUI / "mapa.js").read_text(encoding="utf-8")
    ok("a página não põe texto do modelo como HTML", not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write", js))
    ok("a soma das situações é o total", sum(resumo(d).values()) == len(d["tabelas"]))
    print(f"mapa: {len(feitos) - len(falhas)}/{len(feitos)}")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(testar() if sys.argv[1:] == ["testar"] else (print(__doc__) or 2))

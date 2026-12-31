"""Do inventário do Power BI ao plano de migração, e do plano às três entregas: HTML, app React (AppKit) e painel AI/BI.

O plano mantém página, posição, tamanho, título, ordem, formato e cores do original. O que muda é registrado na
fidelidade; o que não dá para converter com certeza fica como pendência à vista, nunca como um número aproximado."""
from __future__ import annotations

import copy
import datetime as dt
import json
import pathlib
import re
import sys
import unicodedata

import aparencia
import dax as X

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "docs" / "marca"))
import marca  # noqa: E402
import visoes  # noqa: E402

IGUAL, TROCADO, AGENTE, PENDENTE, FORA = "igual", "trocado", "pelo agente", "pendente", "sem dado"
NOVO, ESCOLHA = "novo", "fora por escolha"          # de escopo.yml: nenhum dos dois conta como migrado

# tipo do Power BI → (tipo aqui, opções, o que muda)
TIPOS = {
    "card": ("kpi", {}, None), "cardVisual": ("kpi", {}, None), "multiRowCard": ("kpi", {}, None),
    "gauge": ("kpi", {}, "o medidor vira um número com uma barra e o traço da meta"), "kpi": ("kpi", {}, None),
    "lineChart": ("linha", {}, None), "areaChart": ("area", {}, None), "stackedAreaChart": ("area", {"empilhada": True}, None),
    "columnChart": ("barra", {"empilhada": True}, None), "clusteredColumnChart": ("barra", {}, None), "hundredPercentStackedColumnChart": ("barra", {"empilhada": True, "pct100": True}, None),
    "barChart": ("barra_h", {"empilhada": True}, None), "clusteredBarChart": ("barra_h", {}, None), "hundredPercentStackedBarChart": ("barra_h", {"empilhada": True, "pct100": True}, None),
    "lineClusteredColumnComboChart": ("barra", {}, None), "lineStackedColumnComboChart": ("barra", {"empilhada": True}, None),
    "pieChart": ("pizza", {}, None), "donutChart": ("pizza", {"rosca": True}, None), "scatterChart": ("dispersao", {}, None),
    "tableEx": ("tabela", {}, None), "table": ("tabela", {}, None), "pivotTable": ("matriz", {}, None), "matrix": ("matriz", {}, None),
    "treemap": ("barra_h", {}, "o mapa de árvore vira barras, com os mesmos valores"), "funnel": ("barra_h", {}, "o funil vira barras, com os mesmos valores"),
    "map": ("barra_h", {}, "o mapa vira barras por local"), "filledMap": ("barra_h", {}, "o mapa vira barras por local"), "azureMap": ("barra_h", {}, "o mapa vira barras por local"), "shapeMap": ("barra_h", {}, "o mapa vira barras por local"),
    "ribbonChart": ("barra", {"empilhada": True}, "o gráfico de faixas vira colunas empilhadas"), "waterfallChart": ("cascata", {}, None),
    "calor": ("calor", {}, None), "barraMeta": ("meta", {}, None), "multiplos": ("multiplos", {}, None),      # só de escopo.yml: o Power BI não tem esses tipos
    "textbox": ("texto", {}, None), "slicer": ("filtro", {}, None), "advancedSlicerVisual": ("filtro", {}, None), "listSlicer": ("filtro", {}, None),
}
ENFEITE = {"image": "imagem", "shape": "forma", "basicShape": "forma", "actionButton": "botão", "pageNavigator": "navegador de páginas", "bookmarkNavigator": "navegador de indicadores"}
PAPEL = {"Category": "eixo", "Series": "serie", "Y": "valor", "Y2": "linha2", "Values": "valor", "Rows": "linha", "Columns": "coluna", "X": "x", "Size": "tamanho", "Group": "eixo", "Details": "eixo",
         "Location": "eixo", "Legend": "serie", "Data": "valor", "Fields": "valor", "Indicator": "valor", "Goal": "meta", "TargetValue": "meta", "TrendLine": "eixo", "Breakdown": "serie", "Play": "eixo"}


def apelido(s: str, n=40) -> str:
    b = re.sub(r"[^a-z0-9]+", "_", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()).strip("_")[:n].strip("_")
    return b if b and b[0].isalpha() else "x_" + b if b else "x"


def formato(fs: str | None, tipo: str) -> dict:
    """Máscara do Power BI → formato de tela."""
    fs = (fs or "").split(";")[0]
    if tipo == "data":
        return {"t": "data", **({"mes": True} if re.search(r"m", fs, re.I) and not re.search(r"d", fs, re.I) else {})}
    if tipo in ("txt", "bool"):
        return {"t": "texto"}
    g = re.search(r"[0#][0#,.]*", fs)
    if not g:
        return {"t": "numero"}
    casas = len(g[0].split(".")[1].rstrip("#")) if "." in g[0] else 0
    if "%" in fs:
        return {"t": "percentual", "casas": casas}
    limpa = lambda x: re.sub(r"\[\$([^\]-]*)[^\]]*\]", r"\1", x).replace('"', "").replace("\\", "")      # noqa: E731
    if g[0] == "0" and not fs[:g.start()].strip():
        return {"t": "ano"}
    return {"t": "numero", "casas": casas, "pre": limpa(fs[:g.start()]), "suf": limpa(fs[g.end():])}


def _chave(c: dict) -> str:
    return f"{c.get('tabela')}[{c.get('nome')}]" + (f".{c['nivel']}" if c.get("nivel") else "")


def periodo_de(sel) -> tuple | None:
    """(de, até) do que está escolhido num filtro de datas; ponta aberta é None. Devolve None quando não é um intervalo só."""
    folhas, de, ate = [], None, None

    def anda(c):
        if c[0] == "and":
            anda(c[1])
            anda(c[2])
        else:
            folhas.append(c)
    for c in sel or []:
        anda(c)
    for c in folhas:
        op, v = ("=", c[2][0]) if c[0] == "in" and len(c[2]) == 1 else (c[1], c[3]) if c[0] == "cmp" else (None, None)
        if op is None or not isinstance(v, dict):
            return None
        dia, um = dt.date.fromisoformat(v["data"]), dt.timedelta(1)
        if op in ("=", ">=") and v.get("hora"):                # começa no meio do dia: o filtro por dia não representa
            return None
        a = dia if op in ("=", ">=") else dia + um if op == ">" else None
        b = dia if op in ("=", "<=") or op == "<" and v.get("hora") else dia - um if op == "<" else None
        de, ate = max(filter(None, (de, a)), default=None), min(filter(None, (ate, b)), default=None)
    return (de and de.isoformat(), ate and ate.isoformat()) if folhas else None


def periodo_texto(e: dict) -> str:
    br = lambda d: "/".join(reversed(d.split("-")))      # noqa: E731
    de, ate = e.get("de"), e.get("ate")
    return f"{br(de)} a {br(ate)}" if de and ate else f"a partir de {br(de)}" if de else f"até {br(ate)}" if ate else "período inteiro"


def contexto(plano: dict, dataset: str, recorte: dict | None = None) -> str:
    """Com que filtros o número de uma consulta foi calculado: é assim que se lê o Power BI para comparar."""
    fs, ps = (recorte or {}).get("filtros") or {}, (recorte or {}).get("periodos") or {}
    d = plano["datasets"].get(dataset) or {}
    return "; ".join(f"{e['rotulo']}: {(periodo_texto(dict(zip(('de', 'ate'), ps[p]))) if p in ps else periodo_texto(e)) if e['periodo'] else fs.get(p, X.TODOS)}" for p in [*d.get("periodos", []), *d.get("filtros", [])] if (e := plano["escolhas"].get(p)))


def _escolha_magra(e: dict) -> dict:
    import migrar as M
    so = {x: e[x] for x in ("rotulo", "periodo", "padrao", "de", "ate") if e.get(x) is not None}
    return {**so, "padrao": X.TODOS} if any(map(M.pessoal, e.get("campos", []))) else so      # o filtro salvo pode ser o CPF de alguém


MARCA_RECORTE = "/*recorte*/"


def _ref(c: dict) -> str:
    return "'" + c["tabela"].replace("'", "''") + "'[" + c["nome"].replace("]", "]]") + "]"


def _agg(c: dict) -> dict:
    """Coluna solta num cartão: o Power BI mostra o primeiro valor."""
    return {**c, "t": "agg", "func": "MIN"} if c["t"] == "col" else c


COM_DICA = {"linha", "area", "barra", "barra_h", "pizza", "dispersao", "cascata", "meta", "tendencia"}      # formas que mostram, ao passar o mouse, os campos extras do original
MAX_SUBTOTAIS = 2          # níveis de linha da matriz que ganham subtotal: cada um é uma consulta a mais, e a do nível seguinte é bem maior


class Plano:
    def __init__(self, inv: dict, decisoes: dict | None = None):
        self.inv, self.m, self.dec = inv, copy.deepcopy(inv["modelo"]), decisoes or {}
        self.datasets, self.escolhas, self.fid, self.paginas, self.nomes, self.marcas = {}, {}, [], [], set(), []
        self.fontes = {t: d["sql"] for t, d in (self.dec.get("fontes") or {}).items()}
        self.trocas = self.dec.get("medidas") or {}
        for n, d in self.trocas.items():
            alvo = next((x["medidas"] for x in self.m["tabelas"].values() if n in x["medidas"]), None)
            if alvo is None:
                raise X.NaoTraduz(f"decisoes.yml fala da medida {n}, que não está no modelo")
            alvo[n]["dax"] = d["dax"]
        tema = inv["relatorio"].get("tema") or {}
        p = marca.M["painel"]
        self.cores = tema.get("cores") or marca.SERIES
        self.tema = {"origem": "tema do relatório original" if tema else "docs/marca/marca.json", "fundo": p["fundo"]["light"], "cartao": tema.get("cartao") or p["cartao"]["light"],
                     "texto": tema.get("texto") or p["texto"]["light"], "selecao": tema.get("selecao") or p["selecao"]["light"]}
        rel = inv["relatorio"]
        self.ap, self.imgs = rel.get("aparencia") or {}, rel.get("imagens") or {}
        for i, pg in enumerate(x for x in rel["paginas"] if not x.get("dica")):
            self._pagina(i + 1, pg, rel["filtros"])
        self._fecha_visoes()
        self.fid += [{"pagina": f["pagina"], "visual": f["visual"], "de": f["de"], "para": "—", "estado": ESCOLHA, "nota": f["nota"]} for f in inv.get("fora_por_escolha", [])]
        for pg in rel["paginas"]:
            if pg.get("dica"):
                self.fid.append({"pagina": pg["titulo"], "visual": "página de dica de ferramenta", "de": "tooltip", "para": "—", "estado": FORA, "nota": "a dica ao passar o mouse mostra os valores do próprio gráfico"})

    # --- filtros

    def _troca_campo(self, c) -> list[str]:
        """Parâmetro de campo do Power BI: as opções que ele oferece. Vazio se a tabela é outra coisa."""
        e = (self.m["tabelas"].get(c.get("tabela"), {}).get("particao") or {}).get("expr") or ""
        return [x.replace('""', '"') for x in re.findall(r'\(\s*"((?:[^"]|"")*)"\s*,\s*NAMEOF\s*\(', e)]

    def _param(self, campo: dict, rotulo=None, padrao=None, periodo=None) -> str:
        k = _chave(campo) + (f"|{periodo['de']}|{periodo['ate']}" if periodo else "")      # outro período, outro filtro: cada página abre no seu
        for p, e in self.escolhas.items():
            if e["chave"] == k:
                return p
        p = apelido(campo.get("nivel") or campo["nome"], 24)
        while p in self.escolhas:
            p += "_2"
        col = X.Tradutor(self.m, self.fontes)
        t, c, tipo = X._coluna_de(col, campo)
        e = {"chave": k, "rotulo": rotulo or campo.get("rotulo") or campo.get("nivel") or campo["nome"], "campo": campo, "periodo": tipo == "data", "padrao": padrao or X.TODOS, **(periodo or {})}
        if campo["t"] == "col":
            e["dax"] = {"ref": _ref(campo), "tipo": tipo}
            e["campos"] = sorted({campo["nome"], *self._na_fonte(campo["tabela"], campo["nome"])})      # por onde se acha dado pessoal
        if tipo != "data":
            r = X.traduzir_visual(self.m, [campo], [], fontes=self.fontes)
            v = r["colunas"][0]["nome"]
            e["sql"] = f"SELECT '{X.TODOS}' AS valor, 0 AS ordem UNION ALL SELECT DISTINCT CAST({v} AS STRING), 1 FROM ({r['sql']}) WHERE {v} IS NOT NULL ORDER BY ordem, valor"
        self.escolhas[p] = e
        return p

    def _filtros(self, lista, onde) -> tuple[list, list, list]:
        """(com condição, abertos, problemas)"""
        com, abertos, ruins = [], [], []
        for f in lista:
            k = _chave(f["campo"]) if f.get("campo") else "?"
            d = (self.dec.get("filtros") or {}).get(k)
            if f["cond"]:
                com.append(f)
            elif f.get("nao_lido") and d:
                if not d.get("ignorar"):
                    com.append({"campo": f["campo"], "cond": [["dax", d["dax"]]]})
            elif f.get("nao_lido"):
                ruins.append(f"filtro {onde} em {k} do tipo {f.get('tipo')}")
            elif f.get("campo") and f["campo"]["t"] in ("col", "nivel"):
                abertos.append(f["campo"])
        return com, abertos, ruins

    @staticmethod
    def _top_n(v) -> int | None:
        """O N do filtro Top N, quando ele escolhe a única categoria do visual pela única medida dele: aí o corte cabe na própria consulta."""
        top = [f for f in v["filtros"] if f.get("tipo") == "TopN"]
        campos = [c for cs in v["papeis"].values() for c in cs]
        cats, meds = [c for c in campos if c["t"] in ("col", "nivel")], [c for c in campos if c["t"] in ("med", "agg")]
        if len(top) != 1 or not top[0].get("top") or not top[0]["top"][2] or len(cats) != 1 or len(meds) != 1:
            return None
        n, m, _ = top[0]["top"]
        so = lambda c: tuple(c.get(k) for k in ("t", "tabela", "nome", "func"))      # noqa: E731
        return n if so(cats[0]) == so(top[0]["campo"]) and so(meds[0]) == so(m) else None

    # --- páginas e visuais

    def _periodo(self, c, v) -> tuple[dict | None, str | None]:
        """(período em que o original abre, problema). Uma resposta em decisoes.yml vale mais que o arquivo."""
        d = (self.dec.get("filtros") or {}).get(_chave(c)) or {}
        if d.get("de") or d.get("ate"):
            p = {x: str(d[x]) if d.get(x) else None for x in ("de", "ate")}
            for x in filter(None, p.values()):
                try:
                    certa = dt.date.fromisoformat(x).isoformat() == x
                except ValueError:
                    certa = False
                if not certa:
                    raise X.NaoTraduz(f"decisoes.yml: a data {x} do filtro {_chave(c)} precisa estar como aaaa-mm-dd")
            return {**p, "conds": [["cmp", op, c, {"data": p[x]}] for x, op in (("de", ">="), ("ate", "<=")) if p[x]], "dito": True}, None
        if d.get("ignorar"):
            return None, None
        p = periodo_de(v.get("selecao"))
        if p:
            return {"de": p[0], "ate": p[1], "conds": v["selecao"]}, None
        if v.get("selecao") or v.get("selecao_nao_lida"):
            return None, f"o original abre com um período que não deu para ler (relativo a hoje ou datas soltas). Escreva as datas em decisoes.yml: filtros: {{\"{_chave(c)}\": {{de: aaaa-mm-dd, ate: aaaa-mm-dd, motivo: ...}}}}"
        return None, None

    def _traduz(self, a: dict, ps: list[str]) -> tuple[dict, str, dict]:
        """(consulta com parâmetros, SQL do HTML, pergunta do HTML). O HTML não consulta na hora: o período do original entra fixo.
        A consulta das combinações de filtro e período vai junto, em `tela`; se ela não sair, o HTML fica com um filtro por vez."""
        h = {**a, "filtros": a["filtros"] + [{"campo": self.escolhas[p]["campo"], "cond": self.escolhas[p]["conds"]} for p in ps if self.escolhas[p].get("conds")]}
        r = X.traduzir_visual(self.m, **a)
        sql = X.traduzir_visual(self.m, **h, modo="html")["sql"]
        if any(e["periodo"] for e in a["escolhas"]) or len(a["escolhas"]) > 1:
            try:
                t = X.traduzir_visual(self.m, **a, modo="tela")
                r["tela"] = {"sql": t["sql"], "eixos": t["eixos"]}
            except X.NaoTraduz:
                pass
        return r, sql, h

    def _pagina(self, i, pg, do_rel):
        self.visao = pg.get("visao")
        self.marcas = pg.get("botoes") or (self.marcas if self.visao else [])                  # a página criada usa os botões da de origem
        ap, nossa = {} if pg.get("arrumada") else self.ap, pg.get("arrumada")
        rc, ra, rr = self._filtros(do_rel, "do relatório")
        pc, pa, pr = self._filtros(pg["filtros"], "da página")
        ps, vis, kpis = [], [], []
        enfeites, lugares, filtra, navegadores = [], {}, {}, []
        donos, sem = {}, {tuple(x) for x in pg.get("sem_filtro") or []}
        com_data = {_chave(c) for v in pg["visuais"] if TIPOS.get(v["tipo"], ("",))[0] == "filtro" and v.get("selecao") for cs in v["papeis"].values() for c in cs
                    if c["t"] == "col" and periodo_de(v["selecao"])}
        for c in ra + pa:
            if _chave(c) in com_data:                      # o filtro da tela já traz este campo, com as datas
                continue
            try:
                ps.append(self._param(c))
                donos[ps[-1]] = None
            except X.NaoTraduz as e:
                self._anota(pg, {"titulo": c["nome"], "tipo": "filtro"}, "filtro", PENDENTE, str(e))
        for v in pg["visuais"]:
            if TIPOS.get(v["tipo"], ("",))[0] == "filtro" and (not v["oculto"] or v.get("no_botao") or periodo_de(v.get("selecao"))):
                for c in [c for cs in v["papeis"].values() for c in cs if c["t"] in ("col", "nivel")][:1]:
                    trocas = self._troca_campo(c)
                    if trocas:
                        self._anota(pg, v, "—", TROCADO, f"o seletor trocava o campo dos visuais e não vai: cada visual fica com o campo que estava escolhido. Opções do original: {', '.join(trocas)}")
                        continue
                    sel, nota = v.get("selecao"), None
                    pad = str(sel[0][2][0]) if sel and len(sel) == 1 and sel[0][0] == "in" and len(sel[0][2]) == 1 else None
                    if sel and not pad:
                        nota = "o original abre com mais de um valor escolhido; aqui abre em Todos"
                    try:
                        data = X._coluna_de(X.Tradutor(self.m, self.fontes), c)[2] == "data"
                        per, ruim = self._periodo(c, v) if data else (None, None)
                        p = self._param(c, v["titulo"] or None, None if data else pad, per)
                        if p not in ps:
                            ps.append(p)
                        filtra[v["id"]] = p
                        if p not in lugares and not nossa and not v["oculto"] and v["w"] and v["h"]:
                            lugares[p] = {"o": v["id"], **{k: round(v[k]) for k in "xywh"}, "z": v.get("z", 0), "estilo": aparencia.estilo(v["tipo"], v.get("estilo"), ap)}
                        if donos.get(p, []) is not None:
                            donos.setdefault(p, []).append(v["id"])
                        if ruim:
                            self._anota(pg, v, "filtro", PENDENTE, ruim)
                            continue
                        if per:
                            nota = f"abre em {periodo_texto(per)}, como o original; no React e no AI/BI dá para mudar o dia; no HTML, escolhe-se um mês ou um ano" + ("; no original este filtro fica escondido" if v["oculto"] else "")
                        elif data:
                            nota = "filtro de período (de/até) no React e no AI/BI; no HTML, escolhe-se um mês ou um ano"
                        self._anota(pg, v, "filtro", AGENTE if per and per.get("dito") else TROCADO if nota else IGUAL, nota or "um valor por vez")
                    except X.NaoTraduz as e:
                        self._anota(pg, v, "filtro", PENDENTE, str(e))
        ps = list(dict.fromkeys(ps))
        if self.marcas:                                                      # a mesma ordem na página e nas visões dela: consulta igual não se repete
            ps.sort(key=list(self.escolhas).index)
        comuns, ruins = rc + pc, rr + pr
        for j, v in enumerate(sorted(pg["visuais"], key=lambda v: (v["y"], v["x"]))):
            para, op, muda = TIPOS.get(v["tipo"], (None, {}, None))
            if para == "filtro":
                continue
            if v["oculto"]:
                self._anota(pg, v, "—", FORA, f"abre escondido e aparece por um botão (bookmark): está na página {v['mostrado_em']}" if v.get("mostrado_em") else "está oculto no original")
                continue
            if v.get("navega") and not nossa and (bs := [b["id"] for b in self.marcas if not v["navega"]["grupo"] or b["grupo"] == v["navega"]["grupo"]]):
                navegadores.append({"o": v["id"], **{k: round(v[k]) for k in "xywh"}, "z": v.get("z", 0), "botoes": bs, "aberto": v["navega"]["aberto"]})
                self._anota(pg, v, "botões", IGUAL, "no HTML e no React; no AI/BI, cada botão que mostra algo novo é uma página")
                continue
            if v["tipo"] in ENFEITE:
                e, porque = (None, "a página foi reorganizada") if nossa else aparencia.enfeite(v, ap, self.imgs)
                if e:
                    enfeites.append({**e, "o": v["id"], **({"marca": v["marca"]} if any(b["id"] == v.get("marca") for b in self.marcas) else {})})
                    self._anota(pg, v, ENFEITE[v["tipo"]], IGUAL, "no HTML e no React; o AI/BI não tem formas soltas")
                    continue
                if v["tipo"] in ("image", "shape", "basicShape"):
                    self._anota(pg, v, "—", FORA, f"{ENFEITE[v['tipo']]}, sem dado: {porque}")
                    continue
                self._anota(pg, v, "—", FORA, f"{ENFEITE[v['tipo']]}: enfeite ou navegação, sem dado")
                continue
            base = {"id": f"p{i}_{j + 1}", "_v": v["id"], **({"o": v["id"]} if self.marcas and not nossa else {}), "tipo": para or "tabela", **{k: round(v[k]) for k in "xywh"}, "titulo": v["titulo"] if isinstance(v["titulo"], str) else None, "subtitulo": v["subtitulo"] if isinstance(v["subtitulo"], str) else None, **op, **({"novo": True} if v.get("novo") else {})}
            if not v.get("novo") and not nossa and (e := aparencia.estilo(v["tipo"], v.get("estilo"), ap)):
                base["estilo"], base["z"] = e, v.get("z", 0)
            if para == "texto":
                if v["texto"]:
                    vis.append({**base, "texto": v["texto"]})
                    self._anota(pg, v, "texto", IGUAL)
                continue
            if v["titulo"] is None:
                base["titulo"] = self._titulo_padrao(v)
            vc, _, vr = self._filtros(v["filtros"], "do visual")
            d = (self.dec.get("visuais") or {}).get(f"{pg['titulo']}/{base['titulo']}") or (self.dec.get("visuais") or {}).get(v["id"]) or {}
            if (topo := self._top_n(v)) and not d.get("limite") and not d.get("sql"):
                d = {**d, "limite": topo, "empates": True}
            if d.get("ignorar"):
                self._anota(pg, v, "—", FORA, d.get("motivo", "fora da migração por decisão"))
                continue
            try:
                if not para and not d.get("sql"):
                    if not any(c["t"] != "?" for cs in v["papeis"].values() for c in cs):
                        raise X.NaoTraduz(f"visual do tipo {v['tipo']}, sem equivalente")
                    muda = f"o tipo {v['tipo']} não tem equivalente: vira tabela com os mesmos campos"
                probs = [x for x in ruins + vr if not (d.get("sql") or d.get("limite") and "TopN" in x)]
                if probs:
                    raise X.NaoTraduz("; ".join(probs))
                meus = [p for p in ps if not donos.get(p) or not all((s, v["id"]) in sem for s in donos[p])]      # o original deixa um visual ignorar um filtro
                self._visual(i, pg, v, base, comuns + vc, meus, d, muda, kpis if not vc and not v.get("novo") and meus == ps else None)
                vis.append(base)
            except X.NaoTraduz as e:
                base["pendente"] = str(e)
                base["colunas"] = []
                vis.append(base)
                self._anota(pg, v, base["tipo"], PENDENTE, str(e), base["titulo"])
        if kpis:
            self._indicadores(i, kpis, comuns, ps)
        self._meses(ps, pg, comuns)
        # o clique num item filtra os outros visuais quando o campo dele também é filtro da página
        por_campo = {(e["campo"].get("tabela"), e["campo"].get("nome")): p for p in ps if not (e := self.escolhas[p])["periodo"]}
        nomes = {b["_v"]: b["id"] for b in vis}
        for b in vis:
            alvo = b.pop("_v")
            if surdo := sorted(nomes[s] for s, a in sem if a == alvo and s in nomes):      # no original, este visual não ouve aquele
                b["imune"] = surdo
            for c in b.get("colunas") or []:
                o = c.get("origem") or {}
                if c["papel"] in ("eixo", "serie", "linha") and o.get("t") == "col" and (p := por_campo.get((o.get("tabela"), o.get("nome")))):
                    c["clica"] = p
        for b in vis:
            if cs := (b.get("estilo") or {}).get("cores"):            # a cor vem pelo nome do campo; na tela a série aparece pelo rótulo
                por = {c["origem"]["nome"]: c["rotulo"] for c in b.get("colunas") or [] if c.get("origem")}
                b["estilo"]["cores"] = {("*" if k == "*" else por.get(k[6:], k[6:]) if k.startswith("campo:") else k[6:]): c for k, c in cs.items()}
        extra = {"lugares": lugares, "enfeites": enfeites, "navegadores": navegadores, **({} if nossa else aparencia.pagina(pg.get("objetos") or {}, ap, self.imgs))}
        self.paginas.append({"id": f"p{i}", "titulo": pg["titulo"], "largura": pg["largura"], "altura": pg["altura"], "oculta": pg["oculta"], "filtros": ps, "visuais": vis, **{k: x for k, x in extra.items() if x}, **({"novo": True} if pg.get("novo") else {})})
        if not nossa and self.visao:
            mae = next((p for p in self.paginas if p.get("_id") == pg["mae"]), None)
            if mae:
                self.paginas[-1].update(mae=mae["id"], marca=pg["marca"], visao=self.visao)
        elif not nossa and self.marcas:
            self.paginas[-1].update(_id=pg["id"], esconde=pg["esconde"], botoes=[{**{k: b[k] for k in ("id", "nome", "vis", "gru")}, **self._escolhe(b, filtra)} for b in self.marcas])

    def _escolhe(self, b, filtra) -> dict:
        """{filtro da tela: valor que o botão põe}. O que não cabe num valor só, ou é período, fica como está, e o botão diz."""
        fs, nao = {}, b["sobra"]
        for s, cond in b["escolhe"].items():
            p = filtra.get(s)
            if not p or self.escolhas[p]["periodo"]:
                nao = nao or bool(cond)
            elif not cond:
                fs.setdefault(p, X.TODOS)
            elif len(cond) == 1 and cond[0][0] == "in" and len(cond[0][2]) == 1:
                fs[p] = str(cond[0][2][0])
            else:
                nao = True
        return {**({"filtros": fs} if fs else {}), **({"nao": True} if nao else {})}

    def _fecha_visoes(self):
        """Depois de todas as páginas: que botões vão em cima da página, por não terem lugar nela. Página sem botão que se use volta a ser só página."""
        for p in self.paginas:
            if not p.pop("_id", None):
                continue
            filhas = [f for f in self.paginas if f.get("mae") == p["id"]]
            p["barra"] = visoes.barra(p, filhas)
            usa = {*p["barra"], *(e["marca"] for q in (p, *filhas) for e in q.get("enfeites") or [] if e.get("marca")), *(b for q in (p, *filhas) for n in q.get("navegadores") or [] for b in n["botoes"])}
            p["botoes"] = [b for b in p["botoes"] if b["id"] in usa]
            if not p["botoes"]:
                for k in ("botoes", "esconde", "barra"):
                    p.pop(k)

    def _titulo_padrao(self, v) -> str:
        """O título automático do Power BI: medidas por categoria."""
        ms = [c.get("rotulo") or c["nome"] for cs in v["papeis"].values() for c in cs if c["t"] in ("med", "agg")]
        gs = [c.get("rotulo") or c["nome"] for cs in v["papeis"].values() for c in cs if c["t"] in ("col", "nivel")]
        if TIPOS.get(v["tipo"], ("",))[0] in ("tabela", "matriz", "kpi"):
            return ", ".join(ms[:1]) if len(ms) == 1 and not gs else ""
        return " e ".join(ms[:3]) + (" por " + " e ".join(gs[:2]) if gs else "")

    def _visual(self, i, pg, v, base, filtros, ps, d, muda, kpis):
        campos, grupos, medidas, extras = [], [], [], []
        for papel, cs in v["papeis"].items():
            if papel in ("Tooltips", "Gradient", "MinValue", "MaxValue"):
                extras += cs if papel == "Tooltips" else []
                continue
            for c in cs:
                if c["t"] == "?":
                    raise X.NaoTraduz(f"campo não lido em {papel}")
                p = PAPEL.get(papel, "valor")
                if base["tipo"] == "kpi" and papel != "TrendLine":
                    c = _agg(c)
                elif base["tipo"] in ("tabela", "matriz") and c["t"] in ("col", "nivel") and p != "coluna":
                    p = "linha"
                elif p in ("valor", "linha2", "x", "tamanho", "meta") and c["t"] in ("col", "nivel"):
                    if base["tipo"] == "dispersao":
                        raise X.NaoTraduz(f"dispersão com a coluna {c['nome']} sem agregação")
                    p = "eixo"
                campos.append((p, c))
        if base["tipo"] == "kpi" and any(p == "eixo" for p, _ in campos):
            if sum(p == "valor" for p, _ in campos) == 1 and sum(p == "eixo" for p, _ in campos) == 1:
                base["tipo"], muda = "tendencia", None if v.get("novo") else "o KPI mostra o último valor, a meta e a tendência, sem a cor de bom ou ruim"
            else:
                base["tipo"], muda = "linha", "o KPI com tendência vira um gráfico de linha"
                campos = [("valor" if p == "meta" else p, c) for p, c in campos]
        if base["tipo"] == "cascata" and (any(p == "serie" for p, _ in campos) or sum(p == "valor" for p, _ in campos) != 1 or not any(p == "eixo" for p, _ in campos)):
            base["tipo"], muda = "barra", "a cascata com detalhamento vira colunas com a variação de cada item, sem o encadeamento"
        vistos = {}
        for p, c in campos:
            k = (_chave(c), c["t"], c.get("func"))
            if k not in vistos:
                vistos[k] = p
                (grupos if c["t"] in ("col", "nivel") else medidas).append(dict(c, _p=p))
        if not grupos and not medidas:
            raise X.NaoTraduz("visual sem campos")
        perdeu = []
        for c in extras:                                               # os campos extras da dica vão na mesma consulta; o que não traduz fica de fora, e a nota diz
            if (_chave(c), c["t"], c.get("func")) in vistos:
                continue
            try:
                if c["t"] not in ("med", "agg") or not medidas or not grupos or base["tipo"] not in COM_DICA or d.get("sql"):
                    raise X.NaoTraduz("sem lugar na dica")
                X.traduzir_visual(self.m, grupos=[dict(g) for g in grupos], medidas=[c], filtros=filtros, fontes=self.fontes)
            except X.NaoTraduz:
                perdeu.append(c.get("rotulo") or c.get("nome") or "campo não lido")
                continue
            vistos[(_chave(c), c["t"], c.get("func"))] = "dica"
            medidas.append(dict(c, _p="dica"))
        if perdeu:
            muda = "; ".join(filter(None, [muda, f"fica de fora da dica: {', '.join(dict.fromkeys(perdeu))}"]))
        sub = v["subtitulo"] if isinstance(v["subtitulo"], dict) else None
        if sub and sub["t"] == "med" and not grupos:
            medidas.append(dict(sub, _p="sub", rotulo=None))
        elif sub:
            muda = "; ".join(filter(None, [muda, "o subtítulo calculado fica de fora"]))
        ja = {c.get("nome") for cs in v["papeis"].values() for c in cs}
        for c in v.get("rotulos", []) if base["tipo"] == "kpi" and not grupos and not d.get("sql") else []:
            if c["t"] == "med" and c["nome"] not in ja:
                try:                                                   # um rótulo que não traduz não derruba o cartão: fica de fora, e a nota diz
                    X.traduzir_visual(self.m, grupos=[], medidas=[c], filtros=filtros, fontes=self.fontes)
                except X.NaoTraduz:
                    continue
                medidas.append(dict(c, _p="apoio"))
                ja.add(c["nome"])
        apoio = list(dict.fromkeys(c["nome"] for c in v.get("apoio", []) if c["nome"] not in ja))
        if apoio:
            muda = "; ".join(filter(None, [muda, f"ficam de fora os valores de apoio (rótulo, cor por regra ou limite de eixo): {', '.join(apoio)}"]))
        if v.get("seletor"):
            muda = "; ".join(filter(None, [muda, f"no original, um seletor ({', '.join(v['seletor'])}) troca o campo; aqui ele é fixo"]))
        ordem = v["ordem"]
        if not ordem and grupos and medidas and base["tipo"] in ("barra", "barra_h", "pizza"):
            ordem = [{"campo": medidas[0], "desc": True}]          # o padrão do Power BI: do maior para o menor
        if base["tipo"] == "tendencia":
            ordem = [{"campo": grupos[0], "desc": False}]           # o número grande é o do último ponto: a ordem é a do tempo
        feito = [n for n in self.trocas if self._usa(medidas, n)] + [t for t in self.fontes if self._le(medidas + grupos, t)] + (["SQL do visual"] if d.get("sql") else []) + (["limite"] if d.get("limite") and not d.get("empates") else [])
        estado = AGENTE if feito or any(c[0] == "dax" for f in filtros for c in f["cond"]) else TROCADO if muda else IGUAL
        nota = "; ".join(filter(None, [muda, f"traduzido pelo agente, confira: {', '.join(feito)}" if feito else None]))
        esc = [{"campo": self.escolhas[p]["campo"], "parametro": p, "periodo": self.escolhas[p]["periodo"]} for p in ps]
        a = {"grupos": grupos, "medidas": medidas, "filtros": filtros, "escolhas": esc, "ordem": ordem, "fontes": self.fontes, "limite": d.get("limite"), **({"empates": True} if d.get("empates") else {})}
        if kpis is not None and base["tipo"] == "kpi" and not grupos and not d:
            X.traduzir_visual(self.m, **a)                         # falha aqui, sozinho, antes de entrar na consulta conjunta
            kpis.append((base, medidas))
        elif d.get("sql"):
            if any(self.escolhas[p].get("conds") for p in ps):
                nota = "; ".join(filter(None, [nota, "o SQL próprio não recebe o período da tela: confira se as datas estão nele"]))
            cols = self._cols_sql(grupos, medidas)
            base["dataset"] = self._dataset(i, base, {"sql": d["sql"].strip().rstrip(";"), "colunas": cols, "filtros": [], "periodos": [], "tabelas": []}, None)
            self._papeis(base, cols, grupos + medidas)
        else:
            r, sql, h = self._traduz(a, ps)
            base["dataset"] = self._dataset(i, base, r, sql, h)
            self._papeis(base, r["colunas"], grupos + medidas)
            nomes = {id(c): col["nome"] for c, col in zip(grupos + medidas, r["colunas"])}
            if base["tipo"] in ("tabela", "matriz") and medidas and grupos:
                a.update(grupos=[g for g in grupos if g["_p"] == "coluna"], ordem=[], limite=None)
                if not d.get("limite"):
                    r, sql, h = self._traduz(a, ps)
                    base["total"] = self._dataset(i, {**base, "titulo": (base["titulo"] or "tabela") + " total"}, r, sql, h)
                if base["tipo"] == "matriz" and (falta := self._subtotais(i, base, v, {**a, "ordem": ordem}, grupos, nomes, ps, bool(d.get("limite")))):
                    nota, estado = "; ".join(filter(None, [nota, falta])), TROCADO if estado == IGUAL else estado
        self._anota(pg, v, base["tipo"], estado, nota, base["titulo"])

    def _subtotais(self, i, base, v, a, grupos, nomes, ps, cortada) -> str | None:
        """Cada nível da matriz tem a sua consulta: percentual, média e contagem de distintos não se somam a partir das linhas de baixo.
        Põe em base["subtotais"] [{linhas: quantos níveis, coluna: aberta por coluna ou não, dataset}]. Devolve o que ficou de fora."""
        lin, col = ([g for g in grupos if (g["_p"] == "coluna") == c] for c in (False, True))
        so = v.get("subtotais") or {"linha": True, "coluna": True}
        com_sub = range(1, min(len(lin), MAX_SUBTOTAIS + 1))
        pede = [(k, bool(col)) for k in com_sub]
        if col and so["coluna"]:
            pede += [(k, False) for k in (0, *com_sub, len(lin))]
        if not so["linha"]:
            base["sem_subtotal"] = True
        falta = "; ".join(filter(None, ["sem subtotal entre os níveis de coluna" if len(col) > 1 and so["coluna"] else "",
                                        f"subtotal até o {MAX_SUBTOTAIS}º nível; os de baixo aparecem juntos, na mesma linha" if len(lin) > MAX_SUBTOTAIS + 1 else ""])) or None
        if not pede:
            return falta
        sem = "sem subtotais por nível e sem expandir ou recolher; a linha de total geral fica"
        if cortada:
            return sem
        feitas = []
        try:
            for k, com in pede:
                gs = lin[:k] + (col if com else [])
                r, sql, h = self._traduz({**a, "grupos": gs}, ps)
                if [c["nome"] for c in r["colunas"]] != [nomes[id(c)] for c in gs + a["medidas"]]:      # nome repetido muda de coluna sem os outros níveis
                    return sem
                feitas.append((k, com, r, sql, h))
        except X.NaoTraduz:
            return sem
        base["subtotais"] = [{"linhas": k, "coluna": com, "dataset": self._dataset(i, {**base, "titulo": f"{base['titulo'] or 'tabela'} nivel {k}{' geral' if col and not com else ''}"}, r, sql, h)} for k, com, r, sql, h in feitas]
        for s in base["subtotais"]:
            self.datasets[s["dataset"]]["subtotal"] = True
        base["abertos"] = v.get("abertos") or (len(lin) if v.get("novo") else 1)
        return falta

    def _cols_sql(self, grupos, medidas):
        usados = set()
        return [{"nome": X.apelido_sql(c.get("rotulo") or c.get("nivel") or c["nome"], usados), "rotulo": c.get("rotulo") or c.get("nivel") or c["nome"], "papel": "", "formato": self._fmt(c),
                 "tipo": "num" if c["t"] in ("med", "agg") else X.TIPO.get((self.m["tabelas"].get(c["tabela"], {}).get("colunas", {}).get(c["nome"]) or {}).get("tipo") or "", "?")} for c in grupos + medidas]

    def _desc(self, c) -> str:
        """A descrição do modelo de origem vai junto: aparece ao passar o mouse e é conferida na homologação."""
        if c["t"] not in ("med", "col"):
            return ""
        t = self.m["tabelas"].get(c.get("tabela"), {})
        return ((t.get("medidas") if c["t"] == "med" else t.get("colunas")) or {}).get(c["nome"], {}).get("descricao") or ""

    def _fmt(self, c):
        t = self.m["tabelas"].get(c.get("tabela"), {})
        return ((t.get("medidas") if c["t"] == "med" else t.get("colunas")) or {}).get(c["nome"], {}).get("formato")

    def _papeis(self, base, cols, campos):
        out = []
        for col, c in zip(cols, campos):
            if c["_p"] == "sub":
                base["sub_coluna"] = col["nome"]
            else:
                f = formato(col["formato"], col["tipo"])
                inteiro = c["t"] == "col" and not col["formato"] and (self.m["tabelas"].get(c["tabela"], {}).get("colunas", {}).get(c["nome"]) or {}).get("tipo") == "int64"
                if f["t"] == "numero" and (c.get("nivel") or inteiro and c["_p"] != "valor"):      # ano ou código sem máscara: 2026, não 2.026
                    f = {"t": "ano"}
                orig = {"t": c["t"], "tabela": c.get("tabela"), "nome": c["nome"]}
                out.append({"nome": col["nome"], "rotulo": col["rotulo"], "papel": c["_p"], "f": f, "origem": orig, "descricao": self._desc(c)})
        base["colunas"] = out

    def _indicadores(self, i, kpis, filtros, ps):
        """Os cartões de uma página saem de uma consulta só: menos consultas no warehouse."""
        todas = [m for _, ms in kpis for m in ms]
        esc = [{"campo": self.escolhas[p]["campo"], "parametro": p, "periodo": self.escolhas[p]["periodo"]} for p in ps]
        a = {"grupos": [], "medidas": todas, "filtros": filtros, "escolhas": esc, "fontes": self.fontes}
        r, sql, h = self._traduz(a, ps)
        ds, k = self._dataset(i, {"titulo": "indicadores"}, r, sql, h), 0
        for base, ms in kpis:
            base["dataset"] = ds
            self._papeis(base, r["colunas"][k:k + len(ms)], ms)
            k += len(ms)

    def _meses(self, ps, pg, comuns):
        """Consulta dos meses com dado, com a primeira medida da página que traduz: `sql_meses` fica no período do original (recortes da
        homologação) e `sql_periodos` traz todos (as opções de período do HTML)."""
        ms = [c for v in pg["visuais"] for cs in v["papeis"].values() for c in cs if c["t"] == "med"]
        for p in ps:
            e = self.escolhas[p]
            for m in ms if e["periodo"] and not e.get("sql_meses") else []:
                try:
                    for k, cond in (("sql_periodos", None), ("sql_meses", e.get("conds"))):
                        r = X.traduzir_visual(self.m, [e["campo"]], [m], comuns + ([{"campo": e["campo"], "cond": cond}] if cond else []), fontes=self.fontes, modo="html")
                        g, v = (c["nome"] for c in r["colunas"])
                        e[k] = f"SELECT CAST(date_trunc('MONTH', {g}) AS DATE) AS mes FROM ({r['sql']}) WHERE {v} IS NOT NULL AND {g} IS NOT NULL GROUP BY 1 ORDER BY 1"
                except X.NaoTraduz:
                    continue
                break

    def _dax(self, a, recorte=False) -> str | None:
        """A mesma pergunta em DAX, para conferir contra o modelo de origem. None quando o visual tem algo além de campo e lista."""
        ref = _ref
        if (a.get("limite") and not a["medidas"]) or any(g["t"] != "col" for g in a["grupos"]) or any(m.get("func") == "DISTINCT" for m in a["medidas"]):
            return None
        fs = []
        dia = lambda v: f"DATE({', '.join(str(int(x)) for x in v['data'].split('-'))})" + (f" + TIME({', '.join(str(int(x)) for x in v['hora'].split(':'))})" if v.get("hora") else "")     # noqa: E731

        def datas(c):                                      # (coluna, expressão) de um filtro de datas; None se for outra coisa
            if c[0] == "and":
                x, y = datas(c[1]), datas(c[2])
                return (x[0], f"{x[1]} && {y[1]}") if x and y and x[0] == y[0] else None
            if c[0] == "in" and c[1]["t"] == "col" and c[2] and all(isinstance(v, dict) for v in c[2]):
                return ref(c[1]), f"{ref(c[1])} IN {{{', '.join(map(dia, c[2]))}}}"
            return (ref(c[2]), f"{ref(c[2])} {c[1]} {dia(c[3])}") if c[0] == "cmp" and c[2]["t"] == "col" and isinstance(c[3], dict) else None
        for f in a["filtros"]:
            for c in f["cond"]:
                x = datas(c)
                if x:
                    fs.append(f"FILTER(ALL({x[0]}), {x[1]})")
                    continue
                if c[0] != "in" or c[1]["t"] != "col" or not all(isinstance(v, (str, int)) and not isinstance(v, bool) for v in c[2]):
                    return None
                fs.append("TREATAS({" + ", ".join('"' + v.replace('"', '""') + '"' if isinstance(v, str) else str(v) for v in c[2]) + "}, " + ref(c[1]) + ")")
        ms = [f'"v{k}", ' + (f"{m['func']}({ref(m)})" if m["t"] == "agg" else "[" + m["nome"].replace("]", "]]") + "]") for k, m in enumerate(a["medidas"])]
        fs += [MARCA_RECORTE] if recorte else []
        q = f"SUMMARIZECOLUMNS({', '.join([ref(g) for g in a['grupos']] + fs + ms)})" if a["grupos"] or fs else f"ROW({', '.join(ms)})"
        return f"EVALUATE TOPN({int(a['limite'])}, {q}, [v0], DESC)" if a.get("limite") else f"EVALUATE {q}"

    def _campos(self, a) -> list[str]:
        """Nomes, no modelo e na tabela, das colunas que aparecem com o próprio valor: é por eles que se acha dado pessoal."""
        cs = [g for g in a["grupos"] if g["t"] == "col"] + [m for m in a["medidas"] if m.get("func") in ("MIN", "MAX") or m.get("func") in ("SUM", "AVERAGE") and not self._so_conta(m["tabela"], m["nome"])]
        return sorted({x for c in cs for x in (c["nome"], *self._na_fonte(c["tabela"], c["nome"]))})

    def _so_conta(self, tabela, coluna) -> bool:
        """`cpf_invalido` e `qtd_email` são marca ou quantidade: somar não mostra ninguém. Número do tamanho de um documento continua barrado."""
        import migrar as M
        return all(M.padroes_pii.so_conta(x) or NUMERO_DE.search(apelido(x)) for x in (coluna, *self._na_fonte(tabela, coluna)) if M.pessoal(x))

    def _de_pessoal(self, a, colunas) -> dict:
        """{coluna: mostra o próprio campo?} das medidas que leem dado pessoal, também por outra medida: o nome da medida não avisa."""
        import migrar as M
        out = {}
        for m, c in zip(a["medidas"], [c for c in colunas if c["papel"] != "grupo"]):
            if m["t"] != "med":
                continue
            d = dependencias(self.m, m["nome"], trocado=True)
            alvo = {(t, y) for t, _, y in (x[:-1].partition("[") for x in d["colunas"]) if any(M.pessoal(x) for x in (y, *self._na_fonte(t, y)))}
            if alvo:
                contas = {x for x in alvo if self._so_conta(*x)}
                eu = ("col", None, m["nome"])
                out[c["nome"]] = _mostra(self.m, eu, alvo - contas) or ("documento" if _mostra(self.m, eu, contas) else False)
        return out

    def _na_fonte(self, tabela, coluna, visto=None) -> list[str]:
        """De onde a coluna do modelo vem: o nome na tabela de origem, antes do renome da carga, no SQL próprio (`cpf AS codigo`) e, na
        coluna calculada, as colunas que a fórmula lê."""
        visto = visto if visto is not None else set()
        tabela = _escrito(self.m["tabelas"], tabela)      # o DAX não diferencia maiúsculas: lojas[DOC] é Lojas[Doc]
        t = self.m["tabelas"].get(tabela, {})
        coluna = _escrito(t.get("colunas", {}), coluna)
        if (tabela, coluna) in visto:
            return []
        visto.add((tabela, coluna))
        c = t.get("colunas", {}).get(coluna) or {}
        if c.get("dax"):
            lidas = [(a or b or tabela, y.replace("]]", "]")) for a, b, y in re.findall(r"(?:'([^']+)'|(\w+))?\s*\[((?:[^\]]|\]\])+)\]", c["dax"])]
            return sorted({x for a, y in lidas for x in (y, *self._na_fonte(a, y, visto))})
        f = c.get("fonte")
        f = (t.get("origem") or {}).get("renomes", {}).get(f or coluna, f)
        sql = self.fontes.get(tabela) or (t.get("origem") or {}).get("sql") or ""
        from migrar import padroes_pii                     # o migrar põe governanca/ no caminho
        dono = [f"{tabela} {coluna}"] if not padroes_pii.identifica_pessoa(coluna) and padroes_pii.identifica_pessoa(coluna, tabela) else []      # Clientes[Nome]: quem avisa é a tabela
        return [x for x in (f, *(a for n in {coluna, f} - {None} for a in _apelidado(sql, n)), *dono) if x]

    def _do_sql(self, r) -> dict:
        """O visual com SQL próprio não passa pelo modelo: o que ele mostra se lê no próprio SQL."""
        de = lambda c: [c["nome"], *_apelidado(r["sql"], c["nome"])]      # noqa: E731
        import migrar as M
        return {"campos": sorted({x for c in r["colunas"] if c["papel"] == "grupo" for x in de(c)}), "de_pessoal": {c["nome"]: True for c in r["colunas"] if c["papel"] != "grupo" and any(map(M.pessoal, de(c)))}}

    def _dataset(self, i, base, r, sql_html, a=None) -> str:
        novo = {"sql": r["sql"], "sql_html": sql_html or r["sql"], "filtros": r["filtros"], "periodos": r["periodos"], "colunas": [c["nome"] for c in r["colunas"]], "tabelas": r["tabelas"],
                "chaves": sum(c["papel"] == "grupo" for c in r["colunas"]), **({"campos": self._campos(a), "de_pessoal": self._de_pessoal(a, r["colunas"])} if a else self._do_sql(r)), "dax": self._dax(a) if a else None, "dax_recorte": self._dax(a, True) if a else None, "rotulos": [c["rotulo"] for c in r["colunas"]], **({"tela": r["tela"]} if r.get("tela") else {})}
        if self.visao:                                                       # a página criada por um bookmark repete visuais: a mesma pergunta roda uma vez só
            igual = next((n for n, d in self.datasets.items() if d == novo), None)
            if igual:
                return igual
        n = b = f"p{i}_{apelido(base['titulo'] or base.get('tipo', 'x'), 36)}"
        k = 2
        while n in self.datasets:
            n, k = f"{b}_{k}", k + 1
        self.datasets[n] = novo
        return n

    def _usa(self, campos, medida) -> bool:
        return any(medida in dependencias(self.m, c["nome"])["medidas"] for c in campos if c["t"] == "med")

    def _le(self, campos, tabela) -> bool:
        return any(tabela in (dependencias(self.m, c["nome"])["tabelas"] if c["t"] == "med" else [c.get("tabela")]) for c in campos)

    def _anota(self, pg, v, para, estado, nota=None, titulo=None):
        if v.get("repetido"):                                                # já contou na página em que aparece primeiro
            return
        novo = v.get("novo") or pg.get("novo")
        if novo and estado in (IGUAL, TROCADO, AGENTE):
            estado, nota = NOVO, "; ".join(filter(None, ["não existe no Power BI de origem", nota]))
        self.fid.append({**({"novo": True} if novo else {}), "pagina": pg["titulo"], "visual": titulo or (v["titulo"] if isinstance(v.get("titulo"), str) and v["titulo"] else (v.get("texto") or [v["tipo"]])[0][:60]), "de": v["tipo"], "para": para, "estado": estado, "nota": nota or ""})

    def dic(self) -> dict:
        return {"nome": self.inv.get("nome") or "Relatório", "cores": self.cores, "tema": self.tema, "escolhas": self.escolhas, "paginas": self.paginas, "datasets": self.datasets, "fidelidade": self.fid}


# ---------- linhagem ----------

def _apelidado(sql, nome) -> list[str]:
    """O que vira `nome` num SQL: em `c.cpf AS codigo`, codigo vem de cpf."""
    return [x.strip("`").split(".")[-1].strip("`") for x in re.findall(rf"([\w.`]+)\W{{0,3}}\s+AS\s+`?{re.escape(nome)}`?(?!\w)", sql or "", re.I)]


NUMERO_DE = re.compile(r"^(num|numero)_", re.I)      # somado, é quantidade; o número do tamanho de um documento continua barrado. O resto é padroes_pii.so_conta


def _escrito(nomes, nome):
    """O nome como o modelo o escreve; o próprio, se o modelo não o tem."""
    return nome if nome in nomes else next((n for n in nomes if n.lower() == (nome or "").lower()), nome)


NAO_MOSTRA = {"COUNT", "COUNTA", "COUNTX", "COUNTAX", "COUNTROWS", "COUNTBLANK", "DISTINCTCOUNT", "DISTINCTCOUNTNOBLANK", "HASONEVALUE", "HASONEFILTER", "ISBLANK", "ISEMPTY", "ISFILTERED", "ISCROSSFILTERED",
              "ISINSCOPE", "CONTAINS", "CONTAINSSTRING", "LEN", "RANKX"}


def _mostra(modelo, e, alvo, var=None, visto=()) -> bool:
    """A conta devolve o próprio valor de uma das colunas `alvo`? Contar pessoas ou filtrar por documento não mostra ninguém."""
    var = var or {}
    vai = lambda *xs: any(_mostra(modelo, x, alvo, var, visto) for x in xs)      # noqa: E731
    if not isinstance(e, tuple) or not e:
        return isinstance(e, list) and vai(*e)
    if e[0] == "col":
        if (e[1], e[2]) in alvo or e[1] is None and any(y.lower() == e[2].lower() for _, y in alvo):
            return True
        med = next((x["medidas"][n] for x in modelo["tabelas"].values() for n in x["medidas"] if n.lower() == e[2].lower()), None)
        if not med or e[2].lower() in visto:
            return False
        try:
            return _mostra(modelo, X.ler(med.get("dax_trocado") or med["dax"]), alvo, {}, (*visto, e[2].lower()))
        except X.NaoTraduz:
            return True                        # não deu para ler: na dúvida, é pessoal
    if e[0] == "var":
        for n, x in e[1]:
            var = {**var, n: _mostra(modelo, x, alvo, var, visto)}
        return _mostra(modelo, e[2], alvo, var, visto)
    if e[0] == "nome":
        return bool(var.get(e[1].upper()))
    if e[0] == "op":
        return e[1] in ("+", "-", "*", "/", "&", "^") and vai(*e[2:])
    if e[0] == "fn":
        n, a = e[1], e[2]
        if n in NAO_MOSTRA:
            return False
        if n in ("CALCULATE", "CALCULATETABLE", "FILTER", "LOOKUPVALUE"):
            return vai(*a[:1])
        if n in ("SUMX", "MINX", "MAXX", "AVERAGEX", "CONCATENATEX", "PRODUCTX", "MEDIANX", "TOPN"):
            return vai(*a[1:2])
        if n == "IF":
            return vai(*a[1:])
        if n == "SWITCH":
            return vai(*a[2::2], *(a[-1:] if len(a) % 2 == 0 else []))
        return vai(*a)
    return vai(*e[1:])


def dependencias(modelo: dict, medida: str, visto=None, trocado=False) -> dict:
    """Medidas, tabelas e colunas de que uma medida depende, seguindo as medidas que ela chama. trocado: com a fórmula que o dono pôs no lugar."""
    visto = visto if visto is not None else set()
    out = {"medidas": [], "tabelas": [], "colunas": []}
    achada = next(((t, n) for t, x in modelo["tabelas"].items() for n in x["medidas"] if n.lower() == medida.lower()), None)
    if not achada or achada[1] in visto:
        return out
    visto.add(achada[1])
    out["medidas"].append(achada[1])
    try:
        med = modelo["tabelas"][achada[0]]["medidas"][achada[1]]
        arv = X.ler(trocado and med.get("dax_trocado") or med["dax"])
    except X.NaoTraduz:
        return out
    minha = {n.lower() for x in modelo["tabelas"].values() for n in x["medidas"]}

    def anda(e):
        if isinstance(e, (list, tuple)):
            if len(e) == 3 and e[0] == "col" and isinstance(e[2], str):
                if e[2].lower() in minha and (e[1] is None or e[2] not in modelo["tabelas"].get(e[1], {"colunas": {}})["colunas"]):
                    d = dependencias(modelo, e[2], visto, trocado)
                    for k in out:
                        out[k] += [x for x in d[k] if x not in out[k]]
                elif e[1]:
                    for k, x in (("tabelas", e[1]), ("colunas", f"{e[1]}[{e[2]}]")):
                        if x not in out[k]:
                            out[k].append(x)
                elif trocado:                  # MAXX(Lojas, [Doc]): sem a tabela na frente, pode ser de qualquer uma que tenha a coluna
                    out["colunas"] += [x for x in (f"{t}[{n}]" for t, v in modelo["tabelas"].items() for n in v["colunas"] if n.lower() == e[2].lower()) if x not in out["colunas"]]
                return
            if len(e) == 2 and e[0] in ("tab", "nome") and e[1] in modelo["tabelas"] and e[1] not in out["tabelas"]:
                out["tabelas"].append(e[1])
            for x in e:
                anda(x)
    anda(arv)
    return out


# ---------- HTML ----------

def consultas_de(v: dict) -> list[str]:
    """As consultas de um visual: a principal, a do total e as dos subtotais."""
    return [n for n in (v.get("dataset"), v.get("total"), *(s["dataset"] for s in v.get("subtotais") or [])) if n]


def _json(x) -> str:
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"), default=str).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def _esc(s) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


PAGINA_JS = r"""
const P = JSON.parse(document.getElementById('plano').textContent), D = JSON.parse(document.getElementById('dados').textContent);
const foto = /^#foto=(\d+)$/.exec(location.hash);      // só a página, no tamanho do original: é o que a conferência de layout fotografa
let estilo = foto ? 'fiel' : Motor.lembrado(), CORES = P.cores;      // a foto da conferência é sempre a fiel
function vestir() {
  const novo = estilo !== 'fiel', escuro = estilo === 'escuro', r = document.documentElement.style, c = escuro ? P.escuro : {};
  for (const k of ['fundo', 'cartao', 'texto', 'sel']) if (c[k]) r.setProperty('--pm-' + k, c[k]); else r.removeProperty('--pm-' + k);
  r.colorScheme = escuro ? 'dark' : ''; document.body.classList.toggle('pm-moderno', novo); document.body.classList.toggle('pm-escuro', escuro);
  CORES = escuro ? (P.escuro.cores || P.cores).map((x) => Motor.legivel(x, P.escuro.cartao)) : P.cores; Motor.modo({ moderno: novo, escuro });
}
let aba = foto ? +foto[1] : 0, filtros = {}, vistas = {};           // {filtro: opção escolhida}; sem a chave, vale Todos (ou o período do original)
if (foto) document.body.classList.add('foto');
const $ = (id) => document.getElementById(id), inteiras = P.paginas.filter((p) => !p.oculta), paginas = foto ? inteiras : Motor.juntar(inteiras);
let cliques = {};      // {página: {de: visual, k: filtro, v: valor}}: o item clicado, que filtra os outros visuais
function acha(nome, fs = filtros) {      // de onde sai o número com estes filtros; null quando o arquivo não traz essa combinação
  const d = nome && D.datasets[nome]; if (!d) return null;
  const meus = [...d.filtros, ...(d.periodos || [])].filter((p) => fs[p] !== undefined);
  if (!meus.length || (meus.length === 1 && d.filtros.includes(meus[0]))) return { eixos: d.filtros, linhas: d.linhas };
  const c = d.combinadas; return c && c.grupos.some((g) => g.length === meus.length && meus.every((p) => g.includes(p))) ? c : null;
}
function linhas(nome, fs = filtros) {
  const d = nome && D.datasets[nome], o = d && acha(nome, fs); if (!o) return null;
  const n = o.eixos.length, alvo = o.eixos.map((p) => (fs[p] === undefined ? 'Todos' : fs[p]));
  return o.linhas.filter((l) => alvo.every((x, k) => l[k] === x)).map((l) => Object.fromEntries(d.colunas.map((c, k) => [c, l[n + k]])));
}
const opcoes = (k) => (P.escolhas[k].periodo ? (D.periodos || {})[k] : D.escolhas[k]) || [];
function escolher(k, v) {
  if (v === 'Todos') delete filtros[k]; else filtros[k] = v;
  const c = cliques[paginas[aba].id]; if (c && c.k === k) delete cliques[paginas[aba].id];
  desenhar(); const q = document.querySelector(`[data-k="${k}"]`); if (q) q.focus();
}
const br = (d) => d.split('-').reverse().join('/');
const periodo = (e) => (e.de && e.ate ? `${br(e.de)} a ${br(e.ate)}` : e.de ? `a partir de ${br(e.de)}` : e.ate ? `até ${br(e.ate)}` : 'período inteiro');
function desenhar() {
  const toda = paginas[aba], est = vistas[toda.id], crua = foto ? toda : Motor.vista(toda, est), p = estilo === 'fiel' ? crua : Motor.moderno(crua, estilo === 'escuro' && P.escuro.cartao), tela = $('tela');
  const cq = Motor.clique(p, foto ? null : cliques[toda.id]), clicar = (c) => { if (c) cliques[toda.id] = c; else delete cliques[toda.id]; desenhar(); };
  const responde = (v, k) => p.visuais.some((o) => Motor.cruza(o, { de: v.id }) && [o.dataset, o.total].some((n) => n && D.datasets[n] && D.datasets[n].filtros.includes(k) && acha(n, { ...filtros, [k]: '' }))), sabe = {};
  const apertar = (id, dono) => { delete cliques[toda.id]; if (id === null) for (const k of toda.filtros) delete filtros[k]; vistas[toda.id] = id === null ? undefined : Motor.apertar(toda, est, id, dono); for (const [k, v] of Object.entries((toda.botoes.find((b) => b.id === id) || {}).filtros || {})) if (v === 'Todos') delete filtros[k]; else filtros[k] = v; desenhar(); };
  [...$('abas').children].forEach((b, i) => b.setAttribute('aria-selected', i === aba));
  tela.textContent = ''; tela.style.cssText = `width:${p.largura}px;height:${p.altura}px;zoom:${foto ? 1 : Math.max(0.6, Math.min(1.4, $('area').clientWidth / p.largura))}`;
  Motor.pagina(tela, p, foto ? null : apertar); Motor.botoes($('visoes'), foto ? {} : toda, est, apertar, toda.filtros.filter((k) => !p.filtros.includes(k) && filtros[k] !== undefined).map((k) => P.escolhas[k].rotulo + ' = ' + filtros[k]));
  const barra = $('filtros'); barra.textContent = '';
  const onde = (k) => {      // o filtro fica onde estava no original; o que não tinha lugar na tela vai para a barra de cima
    const g = p.lugares && p.lugares[k]; if (!g) return barra;
    const d = document.createElement('section'); d.className = 'pm-v pm-lugar pm-filtros'; Motor.lugar(d, g); tela.appendChild(d); return d;
  };
  for (const k of p.filtros) {
    const e = P.escolhas[k], alvo = onde(k);
    if (e.periodo && !opcoes(k).length) {
      const n = document.createElement('span'); n.className = 'pm-sub';
      n.textContent = `${e.rotulo}: ${periodo(e)}${e.de || e.ate ? ' (fixo neste arquivo)' : ''}`;
      alvo.appendChild(n); continue;
    }
    const l = document.createElement('label'); l.textContent = e.rotulo;
    const s = document.createElement('select'); s.dataset.k = k;
    const op = (v, t) => { const o = document.createElement('option'); o.value = v; o.textContent = t; s.appendChild(o); };
    if (e.periodo) op('Todos', periodo(e) + (e.de || e.ate ? ' (como no original)' : ''));
    for (const v of e.periodo || opcoes(k).length ? opcoes(k) : ['Todos']) op(v, v);
    s.value = filtros[k] === undefined ? 'Todos' : filtros[k];
    s.onchange = () => escolher(k, s.value);
    l.appendChild(s); alvo.appendChild(l);
  }
  if (p.filtros.some((k) => filtros[k] !== undefined)) { const b = document.createElement('button'); b.textContent = 'Limpar filtros'; b.onclick = () => { for (const k of p.filtros) delete filtros[k]; desenhar(); }; barra.appendChild(b); }
  if (cq) { const b = document.createElement('button'); b.className = 'pm-clicado'; b.textContent = `Clique: ${P.escolhas[cq.k].rotulo} = ${cq.v} ✕`; b.title = 'Tirar o filtro do clique'; b.onclick = () => clicar(null); barra.appendChild(b); }
  for (const v of p.visuais) {
    const fs = Motor.cruza(v, cq) ? { ...filtros, [cq.k]: cq.v } : filtros;
    const d = document.createElement('section'); d.className = 'pm-v' + (v.tipo === 'texto' ? ' pm-t' : '');
    d.style.cssText = `left:${v.x}px;top:${v.y}px;width:${v.w}px;height:${v.h}px${v.z === undefined ? '' : `;z-index:${v.z}`}`; tela.appendChild(d);
    if ([v.dataset, v.total].some((n) => n && D.datasets[n] && !acha(n, fs))) {      // nunca mostra o número de outro filtro
      const h = document.createElement('h3'), a = document.createElement('p'); h.textContent = typeof v.titulo === 'string' ? v.titulo : ''; a.className = 'pm-pendente';
      a.textContent = 'Este arquivo não traz esta combinação de filtros. Limpe um deles, ou use o React ou o AI/BI.'; d.append(h, a); continue;
    }
    Motor.visual(d, v, linhas(v.dataset, fs), linhas(v.total, fs), CORES, (v.subtotais || []).map((s) => linhas(s.dataset, fs)),
      foto ? null : { agora: cq, pode: (k, x) => opcoes(k).includes(x) && (sabe[v.id + k] ??= responde(v, k)), ir: clicar });
  }
}
paginas.forEach((p, i) => { const b = document.createElement('button'); b.textContent = p.titulo; b.setAttribute('role', 'tab'); b.onclick = () => { aba = i; desenhar(); }; $('abas').appendChild(b); });
for (const [k, e] of Object.entries(P.escolhas)) if (e.padrao !== 'Todos' && !e.periodo && opcoes(k).includes(e.padrao)) {      // abre como o original, até onde o arquivo tem os números
  const com = { ...filtros, [k]: e.padrao }; if (Object.keys(D.datasets).every((n) => acha(n, com))) filtros = com;
}
let larg = 0; addEventListener('resize', () => { if (innerWidth !== larg) { larg = innerWidth; desenhar(); } });
const trocar = (k) => { estilo = k; vestir(); Motor.estilos($('estilos'), estilo, trocar); desenhar(); };
vestir(); Motor.estilos($('estilos'), estilo, trocar); desenhar();
"""


POR_PESSOA = '<span class="aviso" role="note">No Power BI, cada pessoa via só a sua parte. Neste arquivo, quem abre vê tudo: confira antes de enviar.</span>'


def _escuro(plano) -> dict:
    """As cores do estilo moderno escuro. As séries do tema do original continuam: a página as clareia só se sumirem no cartão."""
    p = marca.M["painel"]
    return {"fundo": p["fundo"]["dark"], "cartao": p["cartao"]["dark"], "texto": p["texto"]["dark"], "sel": p["selecao"]["dark"],
            **({"cores": marca.M["series"]["escuro"]} if plano["cores"] == marca.SERIES else {})}


def html(plano: dict, dados: dict) -> str:
    t, ficticio = plano["tema"], dados.get("ficticio")
    fontes = "".join(f"<details><summary><b>{_esc(n)}</b></summary><pre>{_esc(d['sql_html'])}</pre></details>" for n, d in plano["datasets"].items())
    fid = "".join(f"<tr><td>{_esc(f['pagina'])}</td><td>{_esc(f['visual'])}</td><td>{_esc(f['estado'])}</td><td>{_esc(f['nota'])}</td></tr>" for f in plano["fidelidade"] if f["estado"] != IGUAL)
    magro = {**{k: plano[k] for k in ("nome", "cores", "paginas")}, "escuro": _escuro(plano), "escolhas": {k: _escolha_magra(e) for k, e in plano["escolhas"].items()}}
    css = (AQUI / "motor.css").read_text(encoding="utf-8")
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:">
<title>{_esc(plano['nome'])}</title><style>
:root{{--pm-fundo:{t['fundo']};--pm-cartao:{t['cartao']};--pm-texto:{t['texto']};--pm-sel:{t['selecao']};color-scheme:light}}
body{{margin:0;background:var(--pm-fundo)}}.quadro{{max-width:1800px;margin:0 auto;padding:16px 20px 32px}}
header{{display:flex;gap:6px 16px;align-items:baseline;flex-wrap:wrap}}h1{{font-size:18px;margin:0}}
#abas{{display:flex;gap:2px;flex-wrap:wrap;margin:10px 0 12px;border-bottom:1px solid var(--pm-linha)}}
#abas button{{background:none;border:0;border-bottom:2px solid transparent;color:inherit;font:inherit;padding:8px 12px;cursor:pointer}}#abas button[aria-selected=true]{{border-color:var(--pm-sel);font-weight:600}}
#area{{overflow-x:auto}}footer{{margin-top:20px;font-size:12px}}footer details{{margin:6px 0}}footer pre{{white-space:pre-wrap;font-size:11px}}.aviso{{font-weight:600;font-size:12px}}
.foto header,.foto #abas,.foto #visoes,.foto #filtros,.foto footer{{display:none}}.foto .quadro{{padding:0;max-width:none;margin:0}}.foto #area{{overflow:hidden}}
{css}</style></head><body><div class="pm quadro">
<header><h1>{_esc(plano['nome'])}</h1><span class="pm-sub">Migrado do Power BI · {_esc('dados de ' + dados['gerado_em'] if dados.get('gerado_em') else 'ainda sem números')}</span>{'<span class="aviso">Dados fictícios</span>' if ficticio else ''}{POR_PESSOA if plano.get('por_pessoa') else ''}<div id="estilos" class="pm-estilos" role="group" aria-label="Estilo"></div></header>
<nav id="abas" role="tablist"></nav><div id="visoes" class="pm-botoes"></div><div id="filtros" class="pm-filtros"></div><div id="area"><div id="tela" class="pm-tela"></div></div>
<footer><details><summary>O que mudou em relação ao original ({sum(f['estado'] != IGUAL for f in plano['fidelidade'])} de {len(plano['fidelidade'])} itens)</summary><div class="pm-rolagem"><table><thead><tr><th>Página</th><th>Visual</th><th>Situação</th><th>Nota</th></tr></thead><tbody>{fid}</tbody></table></div></details>
<details><summary>De onde vem cada número: as consultas</summary>{fontes}</details></footer></div>
<script type="application/json" id="plano">{_json(magro)}</script><script type="application/json" id="dados">{_json(dados)}</script>
<script>{(AQUI / 'motor.js').read_text(encoding='utf-8')}</script><script>{PAGINA_JS}</script></body></html>
"""


# ---------- React (AppKit) ----------

GERADO = "Gerado por powerbi_migracao/migrar.py: não edite, gere de novo."


def react(plano: dict) -> dict[str, str]:
    arqs, cab = {}, f"// {GERADO}\n"
    for n, d in plano["datasets"].items():
        ps = "".join(f"-- @param {p} STRING\n" for p in d["filtros"]) + "".join(f"-- @param {p}_{x} DATE\n" for p in d["periodos"] for x in ("de", "ate"))
        arqs[f"config/queries/{n}.obo.sql"] = f"-- {GERADO} Roda como a pessoa que abriu o app.\n{ps}{d['sql']}\n"
    for p, e in plano["escolhas"].items():
        if not e["periodo"]:
            arqs[f"config/queries/opcoes_{p}.obo.sql"] = f"-- {GERADO}\n{e['sql']}\n"
    magro = {"nome": plano["nome"], "cores": plano["cores"], "tema": plano["tema"], "escuro": _escuro(plano), "paginas": [p for p in plano["paginas"] if not p["oculta"]],
             "escolhas": {k: _escolha_magra(e) for k, e in plano["escolhas"].items()},
             "datasets": {n: {"filtros": d["filtros"], "periodos": d["periodos"]} for n, d in plano["datasets"].items()}}
    base = "client/src/pages/migrado/"
    arqs[base + "plano.ts"] = cab + "import type { Plano } from './motor';\n\nexport const PLANO: Plano = " + json.dumps(magro, ensure_ascii=False, indent=1) + ";\n"
    arqs[base + "motor.js"] = "/* eslint-disable */\n" + cab + (AQUI / "motor.js").read_text(encoding="utf-8") + "export default Motor;\n"
    arqs[base + "motor.css"] = f"/* {GERADO} */\n" + (AQUI / "motor.css").read_text(encoding="utf-8")
    for n in ("motor.d.ts", "PainelMigrado.tsx"):
        arqs[base + n] = cab + (AQUI / "react_modelo" / n).read_text(encoding="utf-8")
    nome = re.sub(r"[^a-z0-9]+", "-", apelido(plano["nome"], 26)).strip("-")
    arqs["LEIA.md"] = (AQUI / "react_modelo" / "LEIA.md").read_text(encoding="utf-8").replace("{nome}", plano["nome"]).replace("{app}", nome)
    return arqs


# ---------- AI/BI (Lakeview) ----------

def _grade(vs: list[dict], largura: float) -> list[tuple[dict, dict]]:
    """Posições em pixels → grade de 12 colunas, sem sobreposição e sem buraco: faixas na ordem do original."""
    out, y, resto = [], 0, sorted(vs, key=lambda v: (v["y"], v["x"]))
    alt = lambda v: {"kpi": 3, "texto": 2}.get(v["tipo"], max(5, min(12, round(v["h"] / 42))))      # noqa: E731
    while resto:
        topo = resto[0]
        faixa = [v for v in resto if v["y"] < topo["y"] + topo["h"] * 0.6]
        resto = [v for v in resto if v not in faixa]
        pilhas: list[list] = []
        for v in sorted(faixa, key=lambda v: (v["x"], v["y"])):     # um embaixo do outro = mesma coluna
            for p in pilhas:
                if min(v["x"] + v["w"], p[0]["x"] + p[0]["w"]) - max(v["x"], p[0]["x"]) > 0.5 * min(v["w"], p[0]["w"]):
                    p.append(v)
                    break
            else:
                pilhas.append([v])
        for k in range(0, len(pilhas), 6):
            lote = pilhas[k:k + 6]
            tot, larg = sum(p[0]["w"] for p in lote), []
            larg = [max(2, int(12 * p[0]["w"] / tot)) for p in lote]
            while sum(larg) > 12:
                larg[larg.index(max(larg))] -= 1
            for j in sorted(range(len(lote)), key=lambda j: -(12 * lote[j][0]["w"] / tot - larg[j])):
                if sum(larg) < 12:
                    larg[j] += 1
            larg[-1] += 12 - sum(larg)
            h, x = max(sum(alt(v) for v in p) for p in lote), 0
            for p, w in zip(lote, larg):
                yy = y
                for n, v in enumerate(p):
                    hh = y + h - yy if n == len(p) - 1 else alt(v)
                    out.append((v, {"x": x, "y": yy, "width": w, "height": hh}))
                    yy += hh
                x += w
            y += h
    return out


def _fmt_aibi(f: dict, curto=True) -> dict | None:
    casas = f.get("casas", 2)
    d = {"type": "exact", "places": casas}
    if f["t"] == "percentual":
        return {"type": "number-percent", "decimalPlaces": d}
    if f["t"] != "numero":
        return None
    moeda = next((m for s, m in (("R$", "BRL"), ("US$", "USD"), ("$", "USD"), ("€", "EUR"), ("£", "GBP")) if s in f.get("pre", "")), None)
    base = {"type": "number-currency", "currencyCode": moeda} if moeda else {"type": "number"}
    return {**base, **({"abbreviation": "compact", "decimalPlaces": {"type": "max", "places": 2}} if curto else {"decimalPlaces": d})}


def aibi(plano: dict) -> tuple[dict, dict, list[str]]:
    """(painel, {catalogo, schema}, notas). Nome de tabela sem catálogo e schema quando todos são os mesmos (P22)."""
    notas: list[str] = []
    objs = sorted({o for d in plano["datasets"].values() for o in re.findall(r"\bFROM ((?:`[^`]+`|[A-Za-z_]\w*)(?:\.(?:`[^`]+`|[A-Za-z_]\w*)){2})", d["sql"])})
    cat, sch = ({o.split(".")[k] for o in objs if "`" not in o} for k in (0, 1))
    so_cat, so_sch = len(cat) == 1 and not any("`" in o for o in objs), len(cat) == 1 and len(sch) == 1 and not any("`" in o for o in objs)

    def curto(sql):
        for o in objs:
            p = o.split(".")
            sql = re.sub(rf"\bFROM {re.escape(o)}(?![\w.])", "FROM " + (p[2] if so_sch else f"{p[1]}.{p[2]}" if so_cat else o), sql)
        return sql

    def linhas(sql):
        return [x + "\n" for x in sql.split("\n")]
    ds, paginas = [], []
    for n, d in plano["datasets"].items():
        sql, ps = curto(d["sql"]), []
        for p in d["filtros"]:
            ps.append({"displayName": plano["escolhas"][p]["rotulo"], "keyword": p, "dataType": "STRING", "defaultSelection": {"values": {"dataType": "STRING", "values": [{"value": plano["escolhas"][p]["padrao"]}]}}})
        for p in d["periodos"]:
            sql = sql.replace(f"CAST(:{p}_de AS DATE)", f":{p}.min").replace(f"CAST(:{p}_ate AS DATE)", f":{p}.max")
            e = plano["escolhas"][p]
            ps.append({"displayName": e["rotulo"], "keyword": p, "dataType": "DATE", "complexType": "RANGE",
                       "defaultSelection": {"range": {"dataType": "DATE", "min": {"value": f"{e.get('de') or '1900-01-01'}T00:00:00.000"}, "max": {"value": f"{e.get('ate') or '2999-12-31'}T00:00:00.000"}}}})
        ds.append({"name": n, "displayName": n, "queryLines": linhas(sql), **({"parameters": ps} if ps else {})})
    usadas = {p for pg in plano["paginas"] if not pg["oculta"] for p in pg["filtros"]}
    ds += [{"name": f"opcoes_{p}", "displayName": f"Opções de {e['rotulo']}", "queryLines": linhas(curto(e["sql"]))} for p, e in plano["escolhas"].items() if not e["periodo"] and p in usadas]
    vistos = set()
    for pg in plano["paginas"]:
        if pg["oculta"]:
            continue
        vis = [v for v in pg["visuais"] if not v.get("pendente")]
        if not any(v["tipo"] == "texto" and v["y"] <= min(u["y"] for u in vis) for v in vis):
            vis.insert(0, {"id": pg["id"] + "_cab", "tipo": "texto", "texto": [pg["titulo"]], "x": 0, "y": -50, "w": pg["largura"], "h": 40})
        grade, lay, df = _grade(vis, pg["largura"]), [], 0
        meus = {v["dataset"] for v in vis if v.get("dataset")}
        vistos |= meus
        fs = [p for p in pg["filtros"] if any(p in plano["datasets"][d]["filtros"] + plano["datasets"][d]["periodos"] for d in meus)]
        if fs:
            topo = next((pos["height"] for v, pos in grade if pos["y"] == 0 and v["tipo"] == "texto" and pos["width"] == 12), 0)
            for k, p in enumerate(fs):
                lote = fs[k // 4 * 4:k // 4 * 4 + 4]
                w = 12 // len(lote)
                pos = {"x": k % 4 * w, "y": topo + k // 4 * 2, "width": w if k % 4 < len(lote) - 1 else 12 - w * (len(lote) - 1), "height": 2}
                lay.append({"widget": _filtro_aibi(pg["id"], p, plano, sorted(meus)), "position": pos})
            df = (len(fs) + 3) // 4 * 2
        for v, pos in grade:
            w = _widget(v, plano, notas, pg)
            lay.append({"widget": w, "position": {**pos, "y": pos["y"] + (df if not (pos["y"] == 0 and v["tipo"] == "texto" and pos["width"] == 12) else 0)}})
        paginas.append({"name": pg["id"], "displayName": pg["titulo"], "pageType": "PAGE_TYPE_CANVAS", "layoutVersion": "GRID_V1", "layout": lay})
    tema = marca.tema_aibi()
    if plano["cores"] != marca.SERIES:
        tema["visualizationColors"] = plano["cores"]
        notas.append("cores das séries: as do tema do relatório original")
    ds = [d for d in ds if d["name"] in vistos or d["name"].startswith("opcoes_")]
    if any(v.get("subtotais") for pg in plano["paginas"] for v in pg["visuais"]):
        notas.append("a matriz do AI/BI sai sem subtotal por nível e com tudo aberto: o subtotal dele parte das linhas já prontas, e percentual ou média sairia errado. No HTML e no React, cada nível tem a sua consulta")
    if any(v.get("total") for pg in plano["paginas"] for v in pg["visuais"]):
        notas.append("a tabela do AI/BI não tem linha de total calculada pela medida: o total fica no HTML e no React")
    return {"datasets": ds, "pages": paginas, "uiSettings": {"theme": tema}}, {"catalogo": cat.pop() if so_cat else None, "schema": sch.pop() if so_sch else None}, list(dict.fromkeys(notas))


def _filtro_aibi(pid, p, plano, datasets):
    e = plano["escolhas"][p]
    k = "periodos" if e["periodo"] else "filtros"
    qs = [{"name": f"q_{d}", "query": {"datasetName": d, "parameters": [{"name": p, "keyword": p}], "disaggregated": False}} for d in datasets if p in plano["datasets"][d][k]]
    campos = [{"parameterName": p, "queryName": q["name"]} for q in qs]
    if not e["periodo"]:
        qs.insert(0, {"name": "q_opcoes", "query": {"datasetName": f"opcoes_{p}", "fields": [{"name": "valor", "expression": "`valor`"}], "disaggregated": False}})
        campos.insert(0, {"fieldName": "valor", "displayName": e["rotulo"], "queryName": "q_opcoes"})
    spec = {"version": 2, "widgetType": "filter-date-range-picker" if e["periodo"] else "filter-single-select", "encodings": {"fields": campos}, "frame": {"showTitle": True, "title": e["rotulo"]}}
    if not e["periodo"]:
        spec["selection"] = {"defaultSelection": {"values": {"dataType": "STRING", "values": [{"value": e["padrao"]}]}}}
    return {"name": f"{pid}_filtro_{p}", "queries": qs, "spec": spec}


EM_OUTRA_FORMA = {"tendencia": "o cartão com tendência vira linha no AI/BI", "multiplos": "os gráficos lado a lado viram um gráfico só, com uma linha por item, no AI/BI",
                  "meta": "a meta vira uma segunda coluna no AI/BI, e não um traço"}


def _widget(v, plano, notas, pg):
    if v["tipo"] == "texto":
        ls = [f"## {v['texto'][0]}\n"] + ["\n" + t + "\n" for t in v["texto"][1:]] if len(v["texto"]) > 1 or v["h"] <= 60 else [v["texto"][0]]
        return {"name": v["id"], "multilineTextboxSpec": {"lines": ls}}
    cols, t = v["colunas"], v["tipo"]
    de = lambda *p: [c for c in cols if c["papel"] in p]           # noqa: E731
    cp = lambda c: {"name": c["nome"], "expression": f"`{c['nome']}`"}      # noqa: E731
    descs = list(dict.fromkeys(c.get("descricao") for c in cols if c["papel"] in ("valor", "meta") and c.get("descricao")))
    desc = v.get("subtitulo") or " · ".join(descs)
    frame = {"showTitle": True, "title": v["titulo"] or cols[0]["rotulo"], **({"showDescription": True, "description": desc} if desc else {})}
    onde = f"{pg['titulo']} / {frame['title']}"
    if de("dica"):
        notas.append(f"{onde}: os campos extras da dica ({', '.join(c['rotulo'] for c in de('dica'))}) ficam só no HTML e no React")

    def eixo(c, tipo=None):
        return {"fieldName": c["nome"], "displayName": c["rotulo"], "scale": {"type": tipo or ("temporal" if c["f"]["t"] == "data" else "categorical")}}

    def medidas(cs):
        f = _fmt_aibi(cs[0]["f"])
        b = {"fieldName": cs[0]["nome"], "displayName": cs[0]["rotulo"]} if len(cs) == 1 else {"fields": [{"fieldName": c["nome"], "displayName": c["rotulo"]} for c in cs]}
        return {**b, "scale": {"type": "quantitative"}, **({"format": f} if f else {})}
    usa, spec = cols, {}
    if t == "kpi":
        c, mt = de("valor")[0], de("meta")
        f = _fmt_aibi(c["f"])
        enc = {"value": {"fieldName": c["nome"], "displayName": c["rotulo"], **({"format": f} if f else {})}}
        if mt:
            enc["target"] = {"fieldName": mt[0]["nome"], "displayName": mt[0]["rotulo"], **({"format": f} if f else {})}
        usa = [c] + mt[:1]
        if len(de("valor")) > 1:
            spec, usa = {"version": 2, "widgetType": "table", "encodings": {"columns": _cols_tab(de("valor", "meta"))}}, de("valor", "meta")
            notas.append(f"{onde}: cartão com vários valores vira tabela de uma linha")
        else:
            spec = {"version": 2, "widgetType": "counter", "encodings": enc}
        if de("apoio"):
            notas.append(f"{onde}: o rótulo de apoio do cartão ({', '.join(c['rotulo'] for c in de('apoio'))}) fica só no HTML e no React")
        if v.get("sub_coluna"):
            notas.append(f"{onde}: o subtítulo calculado não existe no contador do AI/BI; ele fica no HTML e no React")
    elif t == "matriz" and de("coluna"):
        spec = {"version": 3, "widgetType": "pivot", "encodings": {"rows": [{"fieldName": c["nome"], "displayName": c["rotulo"]} for c in de("linha")], "columns": [{"fieldName": c["nome"], "displayName": c["rotulo"]} for c in de("coluna")],
                "cell": {"type": "multi-cell", "fields": [{"fieldName": f"max({c['nome']})", "displayName": c["rotulo"], "cellType": "text", **({"format": _fmt_aibi(c["f"], False)} if _fmt_aibi(c["f"], False) else {})} for c in de("valor")]}}}
        q = [cp(c) for c in de("linha", "coluna")] + [{"name": f"max({c['nome']})", "expression": f"MAX(`{c['nome']}`)"} for c in de("valor")]
        return {"name": v["id"], "queries": [{"name": "main_query", "query": {"datasetName": v["dataset"], "fields": q, "disaggregated": False}}], "spec": {**spec, "frame": frame}}
    elif t in ("tabela", "matriz"):
        spec = {"version": 2, "widgetType": "table", "encodings": {"columns": _cols_tab(cols)}}
    elif t == "pizza" and len(de("valor")) == 1 and de("eixo", "serie"):
        c = de("eixo", "serie")[0]
        spec = {"version": 3, "widgetType": "pie", "encodings": {"angle": {"fieldName": de("valor")[0]["nome"], "displayName": de("valor")[0]["rotulo"], "scale": {"type": "quantitative"}}, "color": eixo(c, "categorical"), "label": {"show": True}}}
    elif t == "dispersao":
        enc = {"x": medidas(de("x")), "y": medidas(de("valor")[:1])}
        if de("tamanho"):
            enc["size"] = {"fieldName": de("tamanho")[0]["nome"], "displayName": de("tamanho")[0]["rotulo"], "scale": {"type": "quantitative"}}
        if de("serie"):
            enc["color"] = eixo(de("serie")[0], "categorical")
        if de("eixo"):
            enc["extra"] = [{"fieldName": c["nome"], "displayName": c["rotulo"]} for c in de("eixo")]
        spec = {"version": 3, "widgetType": "scatter", "encodings": enc}
    elif not de("eixo") or not de("valor"):
        spec = {"version": 2, "widgetType": "table", "encodings": {"columns": _cols_tab(cols)}}
        notas.append(f"{onde}: gráfico sem categoria ou sem valor vira tabela")
    elif t == "cascata":
        c, (y,) = de("eixo")[0], de("valor")
        spec, usa = {"version": 3, "widgetType": "waterfall", "encodings": {"x": eixo(c), "y": medidas([y])}}, [c, y]
    elif t == "calor":
        ramo = {"mode": "custom-sequential", "start": marca.SEQ_INICIO, "end": marca.SEQ_FIM}
        usa = [de("serie")[0], de("eixo")[0], de("valor")[0]]
        spec = {"version": 3, "widgetType": "heatmap", "encodings": {"x": eixo(usa[0], "categorical"), "y": eixo(usa[1], "categorical"), "color": {"fieldName": usa[2]["nome"], "displayName": usa[2]["rotulo"], "scale": {"type": "quantitative", "colorRamp": ramo}}}}
    elif de("linha2"):
        spec = {"version": 1, "widgetType": "combo", "encodings": {"x": eixo(de("eixo")[0]), "y": {"scale": {"type": "quantitative"}, "primary": {"fields": [{"fieldName": c["nome"], "displayName": c["rotulo"]} for c in de("valor")]},
                "secondary": {"fields": [{"fieldName": c["nome"], "displayName": c["rotulo"]} for c in de("linha2")]}}, "label": {"show": False}}}
        usa = de("eixo")[:1] + de("valor", "linha2")
    else:
        if t in EM_OUTRA_FORMA:
            notas.append(f"{onde}: {EM_OUTRA_FORMA[t]}")
            de = lambda *p: [c for c in cols if c["papel"] in p or c["papel"] == "meta" and "valor" in p]           # noqa: E731
        x, y, tipo = eixo(de("eixo")[0]), medidas(de("valor")), {"linha": "line", "area": "area", "tendencia": "line", "multiplos": "line"}.get(t, "bar")
        if t in ("barra", "barra_h") and x["scale"]["type"] == "categorical":
            x["scale"]["sort"] = {"by": "natural-order"}
        enc = {"x": y, "y": x} if t == "barra_h" else {"x": x, "y": y}
        if de("serie"):
            enc["color"] = eixo(de("serie")[0], "categorical")
            enc["x" if t == "barra_h" else "y"] = medidas(de("valor")[:1])
        usa = de("eixo")[:1] + (de("valor")[:1] if de("serie") else de("valor")) + de("serie")[:1]
        spec = {"version": 3, "widgetType": tipo, "encodings": enc}
        if tipo == "bar" and not v.get("empilhada"):
            spec["mark"] = {"layout": "group"}
        elif v.get("pct100"):
            spec["mark"] = {"layout": "stack-100"}
        if len(de("eixo")) > 1:
            notas.append(f"{onde}: só o primeiro nível do eixo vai para o AI/BI")
            spec, usa = {"version": 2, "widgetType": "table", "encodings": {"columns": _cols_tab(cols)}}, cols
    return {"name": v["id"], "queries": [{"name": "main_query", "query": {"datasetName": v["dataset"], "fields": [cp(c) for c in usa], "disaggregated": True}}], "spec": {**spec, "frame": frame}}


def _cols_tab(cols):
    return [{"fieldName": c["nome"], "displayName": c["rotulo"], **({"format": _fmt_aibi(c["f"], False)} if _fmt_aibi(c["f"], False) else {})} for c in cols]

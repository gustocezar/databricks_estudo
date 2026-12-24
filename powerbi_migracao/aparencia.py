"""A aparência do relatório original: fonte, cor, rótulo, fundo, borda, eixo, legenda, forma e imagem de cada visual.

ler()    lê o que o arquivo diz de cada visual, sem interpretar (a cor do tema fica como referência);
temas()  lê o tema do relatório e o tema-base do Power BI, que valem para o que o visual não diz;
estilo() junta os dois, na ordem do Power BI (tema-base, tema do relatório, visual), no formato que o motor.js desenha.

O que o arquivo pede e o painel não desenha volta na lista `fora`: a conferência de layout mostra, em vez de calar."""
from __future__ import annotations
import base64
import json
import re

COR = re.compile(r"#[0-9a-fA-F]{6}")
PT = 4 / 3                                             # o Power BI mede a letra em pontos; a tela, em pixels
MAX_IMAGEM = 400_000
MIME = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "gif": "image/gif", "svg": "image/svg+xml"}
# não é aparência, ou só aparece ao editar, passar o mouse ou clicar
NAO_E_LAYOUT = {"general", "data", "selection", "pendingChangesIcon", "visualHeader", "visualHeaderTooltip", "visualTooltip", "visualLink", "pages", "lockAspect", "filters", "subTotals",
                "stylePreset", "date", "sentimentLegend", "drillControl", "image"}
TEXTO = {"fontColor": "cor", "fontSize": "tam", "bold": "negrito", "italic": "italico", "fontFamily": "fonte", "alignment": "alinha", "horizontalAlignment": "alinha"}
EIXO = {"show": "mostra", "labelColor": "cor", "fontSize": "tam", "fontFamily": "fonte", "gridlineShow": "grade", "gridlineColor": "cor_grade"}
ROTULOS = {"show": "mostra", "color": "cor", "fontSize": "tam", "fontFamily": "fonte", "labelDisplayUnits": "unidade", "labelPrecision": "casas", "bold": "negrito"}
# grupo do Power BI → (grupo do painel, {propriedade: nome}); o que não está aqui vai para `fora`
MAPA = {
    "title": ("titulo", {**TEXTO, "show": "mostra", "text": None, "background": "fundo", "titleWrap": "quebra", "heading": None}),
    "subTitle": ("sub", {**TEXTO, "show": None, "text": None, "titleWrap": "quebra", "heading": None}),
    "background": ("fundo", {"show": "mostra", "color": "cor", "transparency": "transp"}),
    "border": ("borda", {"show": "mostra", "color": "cor", "radius": "raio", "width": "larg"}),
    "dropShadow": ("sombra", {"show": "mostra", "color": "cor", "transparency": "transp", "shadowBlur": "borrao", "shadowDistance": "dist", "shadowSpread": "abre", "angle": "angulo", "position": None, "preset": None}),
    "padding": ("margem", {"top": "t", "right": "r", "bottom": "b", "left": "l"}),
    "categoryAxis": ("eixo_cat", EIXO), "valueAxis": ("eixo_val", EIXO),
    "legend": ("legenda", {"show": "mostra", "position": "pos", "labelColor": "cor", "fontSize": "tam", "fontFamily": "fonte", "showTitle": None, "titleText": None}),
    "labels": ("rotulos", ROTULOS),
    "columnHeaders": ("cabecalho", {**TEXTO, "backColor": "fundo"}),
    "values": ("celulas", {**TEXTO, "fontColorPrimary": "cor", "backColorPrimary": "fundo", "backColorSecondary": "fundo2", "fontColorSecondary": "cor2"}),
    "total": ("total", {**TEXTO, "backColor": "fundo", "totals": "mostra"}),
    "grid": ("grade_tabela", {"textSize": "tam"}),
    "header": ("filtro_titulo", {**TEXTO, "show": "mostra", "textSize": "tam", "text": None}), "items": ("filtro_itens", {**TEXTO, "textSize": "tam", "background": "fundo"}),
}
CARTAO = {"value": ("valor", {**TEXTO, "show": None, "labelDisplayUnits": "unidade", "labelPrecision": "casas", "textWrap": None}),
          "label": ("nome", {**TEXTO, "show": "mostra", "position": "pos", "textWrap": None}), "layout": ("grade", {"columnCount": "colunas"})}
ANTIGO = {"labels": ("valor", {**ROTULOS, "show": None}), "categoryLabels": ("nome", {"show": "mostra", "color": "cor", "fontSize": "tam", "fontFamily": "fonte", "bold": "negrito"})}
FORMA = {"shape": ("forma", {"tileShape": "tipo", "rectangleRoundedCurve": "raio", "roundEdge": "raio"}), "fill": ("miolo", {"show": "mostra", "fillColor": "cor", "transparency": "transp"}),
         "outline": ("contorno", {"show": "mostra", "lineColor": "cor", "weight": "larg", "transparency": "transp"}), "line": ("contorno", {"show": "mostra", "lineColor": "cor", "weight": "larg", "roundEdge": "raio"}),
         "rotation": ("giro", {"shapeAngle": "graus", "angle": "graus"}), "text": ("letra", {**TEXTO, "show": "mostra", "text": "texto"})}


def _mapa(tipo: str) -> dict:
    return {**MAPA, **(CARTAO if tipo == "cardVisual" else ANTIGO if tipo in ("card", "multiRowCard", "kpi", "gauge") else FORMA if tipo in ("shape", "basicShape") else {})}


def literal(v):
    v = str(v)
    if v.startswith("'"):
        return v[1:-1].replace("''", "'")
    if v in ("true", "false"):
        return v == "true"
    try:
        return float(re.sub(r"[LDM]$", "", v))
    except ValueError:
        return None


def valor(p):
    """O valor de uma propriedade, do visual ({expr}) ou do tema (direto). Cor do tema vira 'tema:<id>:<percentual>'. None = por regra ou por medida."""
    if isinstance(p, dict) and "solid" in p:
        return valor((p["solid"] or {}).get("color"))
    if isinstance(p, dict):
        e = p.get("expr", p)
        if isinstance(e, dict) and "Literal" in e:
            return literal(e["Literal"].get("Value"))
        if isinstance(e, dict) and "ThemeDataColor" in e:
            t = e["ThemeDataColor"]
            return f"tema:{t.get('ColorId', 0)}:{t.get('Percent', 0)}"
        return None
    return p if isinstance(p, (str, int, float, bool)) else None


def _alvo(sel: dict) -> str | None:
    """A série ou a categoria que recebe a cor: o campo (metadata) ou o valor da coluna (data)."""
    if sel.get("metadata"):
        return "campo:" + re.sub(r"\)$", "", str(sel["metadata"])).split(".")[-1]
    try:
        v = sel["data"][0]["scopeId"]["Comparison"]["Right"]["Literal"]["Value"]
    except (KeyError, IndexError, TypeError):
        return None
    x = literal(v)
    return "valor:" + (str(int(x)) if isinstance(x, float) and x.is_integer() else str(x)) if x is not None else None


def ler(tipo: str, objs: dict, caixa: dict, campos: int = 1) -> dict:
    """{grupo: {nome: valor}}, com `cores` por série e `fora` com o que o painel não desenha."""
    mapa, out, fora, cores = _mapa(tipo), {}, [], {}
    for origem in (caixa or {}, objs or {}):
        for g, lista in origem.items():
            if g in NAO_E_LAYOUT or not isinstance(lista, list):
                continue
            desligado = any(valor((o.get("properties") or {}).get("show")) is False for o in lista if not (o.get("selector") or {}).get("metadata"))
            for o in lista:
                props, sel = o.get("properties") or {}, o.get("selector") or {}
                if g == "dataPoint":
                    c, a = valor(props.get("fill") or props.get("defaultColor")), _alvo(sel) if sel else "*"
                    if isinstance(c, str) and a:
                        cores[a] = c
                    elif "fill" in props:
                        fora.append("cor por regra")
                    fora += [f"{g}.{p}" for p in props if p not in ("fill", "defaultColor", "showAllDataPoints") and valor(props[p]) not in (False, None)]
                    continue
                if sel.get("id") not in (None, "default") or "data" in sel:                  # ao passar o mouse, ao clicar, ou só de um valor
                    if "data" in sel:
                        fora.append(f"{g} de um valor só")
                    continue
                destino, nomes = mapa.get(g, (None, {}))
                if sel.get("metadata") and campos > 1:
                    fora.append(f"{g} por campo")
                    continue
                for p, x in props.items():
                    v = valor(x)
                    if p in nomes:
                        if nomes[p] and v is not None:
                            out.setdefault(destino, {})[nomes[p]] = v
                        elif nomes[p]:
                            fora.append(f"{g}.{p} por regra")
                    elif not desligado and v is not False:
                        fora.append(f"{g}.{p}")
    if tipo == "textbox" and any(ps := paragrafos(objs)):
        out["paragrafos"] = ps
    return {**out, **({"cores": cores} if cores else {}), **({"fora": sorted(set(fora))} if fora else {})}


def paragrafos(objs: dict) -> list[dict]:
    """A letra de cada parágrafo da caixa de texto, na mesma ordem dos textos (parágrafo vazio não conta). Vale a do primeiro trecho escrito."""
    out = []
    for o in (objs or {}).get("general") or []:
        for p in (o.get("properties") or {}).get("paragraphs") or []:
            trechos = [r for r in p.get("textRuns") or [] if str(r.get("value") or "").strip()]
            if not trechos:
                continue
            s, x = trechos[0].get("textStyle") or {}, {}
            c, t = s.get("color"), re.fullmatch(r"([\d.]+)(pt|px)?", str(s.get("fontSize") or ""))
            x["cor"] = c if isinstance(c, str) else valor(c) if c else None
            x["tam"] = float(t[1]) / (PT if t[2] == "px" else 1) if t else None
            x["negrito"] = str(s["fontWeight"]).lower() in ("bold", "700", "600") if s.get("fontWeight") else None
            x["italico"], x["fonte"], x["alinha"] = s.get("fontStyle") == "italic" or None, s.get("fontFamily"), p.get("horizontalTextAlignment")
            out.append({k: v for k, v in x.items() if v is not None})
    return out


def recurso(x) -> str | None:
    """O nome do arquivo de imagem que o visual ou a página usa."""
    if isinstance(x, dict):
        r = x.get("ResourcePackageItem")
        if isinstance(r, dict) and r.get("ItemName"):
            return r["ItemName"]
        x = list(x.values())
    return next((r for y in x if (r := recurso(y))), None) if isinstance(x, list) else None


def imagens(partes: dict[str, bytes]) -> dict[str, str]:
    """{nome: data URI}: a imagem vai dentro do painel, sem buscar nada na rede."""
    out = {}
    for k, b in sorted(partes.items()):
        nome = k.split("/")[-1]
        mime = MIME.get(nome.rsplit(".", 1)[-1].lower())
        if mime and "RegisteredResources" in k and len(b) <= MAX_IMAGEM:
            out[nome] = f"data:{mime};base64," + base64.b64encode(b).decode()
    return out


# ---------- tema ----------

def temas(partes: dict[str, str]) -> dict:
    """O tema-base e o do relatório, já juntos: {cores, nomes, classes, padrao: {tipo: {grupo: {...}}}}. Vazio quando o arquivo não traz tema."""
    lidos = []
    for k, t in sorted(partes.items(), key=lambda x: "RegisteredResources" in x[0]):          # o do relatório vem depois e vale mais
        if k.endswith(".json") and ("RegisteredResources" in k or "BaseThemes" in k):
            try:
                d = json.loads(t)
            except ValueError:
                continue
            if isinstance(d, dict) and any(x in d for x in ("dataColors", "visualStyles", "textClasses")):
                lidos.append(d)
    if not lidos:
        return {}
    out = {"cores": [], "nomes": {}, "classes": {}, "padrao": {}}
    for d in lidos:
        out["cores"] = [c for c in d.get("dataColors") or [] if isinstance(c, str) and COR.fullmatch(c)] or out["cores"]
        out["nomes"].update({k: c for k, c in d.items() if isinstance(c, str) and COR.fullmatch(c)})
        for n, c in (d.get("textClasses") or {}).items():
            if isinstance(c, dict):
                out["classes"].setdefault(n, {}).update({a: c[p] for p, a in (("color", "cor"), ("fontSize", "tam"), ("fontFace", "fonte")) if isinstance(c.get(p), (str, int, float))})
        for tipo, x in (d.get("visualStyles") or {}).items():
            grupos = x.get("*") if isinstance(x, dict) else None
            if isinstance(grupos, dict):
                lido = ler(tipo, {g: [{"properties": p} for p in ps if isinstance(p, dict)] for g, ps in grupos.items() if isinstance(ps, list)}, {})
                for g, ps in lido.items():
                    if g not in ("fora", "cores"):
                        out["padrao"].setdefault(tipo, {}).setdefault(g, {}).update(ps)
    return out


def cor(c, tm: dict) -> str | None:
    """'#rrggbb' de uma cor escrita, de uma cor do tema ou de um nome do tema. 0 é o fundo, 1 é o texto, 2 em diante são as cores das séries."""
    if not isinstance(c, str):
        return None
    if COR.fullmatch(c):
        return c.lower()
    nomes = tm.get("nomes") or {}
    if not c.startswith("tema:"):
        return nomes.get(c)
    _, i, p = c.split(":")
    i, p, series = int(i), float(p), tm.get("cores") or []
    base = nomes.get("background", "#FFFFFF") if i == 0 else nomes.get("foreground", "#000000") if i == 1 else series[i - 2] if i - 2 < len(series) else None
    if not base:
        return None
    rgb = [int(base[k:k + 2], 16) for k in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (255 - x) * p if p > 0 else x * (1 + p)):02x}" for x in rgb)


def _rgba(c, transp) -> str:
    a = 1 - max(0, min(100, float(transp or 0))) / 100
    return c if a >= 1 else "transparent" if a <= 0 else f"rgba({', '.join(str(int(c[k:k + 2], 16)) for k in (1, 3, 5))}, {a:.2f})"


def _fonte(f) -> str | None:
    f = re.sub(r"[^\w ,'\-]", "", str(f or "")).strip()
    if not f or f.count("'") % 2:
        return None
    return ("'" + f + "'" if "," not in f and " " in f and "'" not in f else f) + ", 'Segoe UI', system-ui, sans-serif"


def _letra(d: dict, tm: dict, classe: str | None = None) -> dict:
    d = {**((tm.get("classes") or {}).get(classe) or {}), **{k: v for k, v in d.items() if v is not None}}
    out = {}
    for k in ("cor", "fundo", "cor2", "fundo2", "cor_grade"):
        if c := cor(d.get(k), tm):
            out[k] = c
    if isinstance(d.get("tam"), (int, float)) and d["tam"] > 0:
        out["tam"] = round(d["tam"] * PT, 1)
    if f := _fonte(d.get("fonte")):
        out["fonte"] = f
    if str(d.get("alinha", "")).lower() in ("left", "center", "right"):
        out["alinha"] = d["alinha"].lower()
    return {**out, **{k: d[k] for k in ("negrito", "italico", "quebra", "mostra", "grade", "pos", "colunas") if k in d}}


def _numero(d: dict, tm: dict, classe=None) -> dict:
    """Letra mais o jeito de escrever o número: unidade (0 = automática, 1 = nenhuma, 1000, 1000000...) e casas."""
    out = _letra(d, tm, classe)
    if isinstance(d.get("unidade"), (int, float)):
        out["unidade"] = int(d["unidade"])
    if isinstance(d.get("casas"), (int, float)) and 0 <= d["casas"] <= 10:
        out["casas"] = int(d["casas"])
    return out


def junta(tipo: str, dito: dict, tm: dict) -> dict:
    """Tema-base e tema do relatório para todos, depois para o tipo, depois o que o visual diz."""
    out = {}
    for fonte in ((tm.get("padrao") or {}).get("*") or {}, (tm.get("padrao") or {}).get(tipo) or {}, dito or {}):
        for g, ps in fonte.items():
            if g not in ("fora", "cores", "paragrafos"):
                out.setdefault(g, {}).update(ps)
    return out


def _caixa(d: dict, tm: dict) -> dict:
    out, f, b, s = {}, d.get("fundo") or {}, d.get("borda") or {}, d.get("sombra") or {}
    if f.get("mostra") is False:
        out["fundo"] = "transparent"
    elif c := cor(f.get("cor"), tm) or (tm and (tm["nomes"].get("background") or "#ffffff")):
        out["fundo"] = _rgba(c, f.get("transp"))
    if b.get("mostra"):
        out["borda"] = f"{b.get('larg') or 1:g}px solid {cor(b.get('cor'), tm) or '#c8c8c8'}"
        out["larg"] = float(b.get("larg") or 1)
    if "raio" in b or tm:
        out["raio"] = float(b.get("raio") or 0)
    if s.get("mostra"):
        out["sombra"] = f"0 {s.get('dist') or 2:g}px {s.get('borrao') or 8:g}px {s.get('abre') or 0:g}px {_rgba(cor(s.get('cor'), tm) or '#000000', s.get('transp', 70))}"
    if (m := d.get("margem")) or tm:
        m = m or {}
        out["margem"] = [float(m.get(k, 5)) for k in "trbl"]
    return out


def estilo(tipo: str, dito: dict, tm: dict) -> dict:
    """O estilo pronto para o motor.js, em pixels e com a cor resolvida. {} quando nem o arquivo nem o tema dizem nada."""
    if not tm and not {k for k in dito or {} if k != "fora"}:
        return {}
    d, cartao = junta(tipo, dito, tm), tipo in ("card", "cardVisual", "multiRowCard", "kpi", "gauge")
    out = {"caixa": _caixa(d, tm), "titulo": _letra(d.get("titulo") or {}, tm, "title"), "sub": _letra(d.get("sub") or {}, tm, "label"),
           "legenda": _letra(d.get("legenda") or {}, tm, "label"), "eixo_cat": _letra(d.get("eixo_cat") or {}, tm, "label"), "eixo_val": _letra(d.get("eixo_val") or {}, tm, "label"),
           "cabecalho": _letra(d.get("cabecalho") or {}, tm, "label"), "celulas": _letra(d.get("celulas") or {}, tm, "label"), "total": _letra(d.get("total") or {}, tm, "label"),
           "filtro_titulo": _letra(d.get("filtro_titulo") or {}, tm, "label"), "filtro_itens": _letra(d.get("filtro_itens") or {}, tm, "label")}
    if cartao:
        out["valor"], out["nome"] = _numero(d.get("valor") or {}, tm, "callout"), _letra(d.get("nome") or {}, tm, "label")
        if tipo in ("card", "gauge"):
            out["valor"].setdefault("alinha", "center")
        if (n := (d.get("grade") or {}).get("colunas")) and n >= 1:
            out["colunas"] = int(n)
    else:
        out["rotulos"] = _numero(d.get("rotulos") or {}, tm, "label")
        if tm:
            out["rotulos"].setdefault("mostra", False)                                     # no Power BI, o número no gráfico nasce desligado
    if tipo == "textbox" and (dito or {}).get("paragrafos"):
        out["paragrafos"] = [_letra(p, tm, "label") for p in dito["paragrafos"]]
    if tipo in ("tableEx", "table", "pivotTable"):                  # o total e o cabeçalho seguem o tamanho das células quando não dizem o seu
        t = (d.get("celulas") or {}).get("tam") or (d.get("grade_tabela") or {}).get("tam")
        for k in ("cabecalho", "celulas", "total") if t else ():
            if not (d.get(k) or {}).get("tam"):
                out[k]["tam"] = round(t * PT, 1)
    cores = {k: c for k, x in ((dito or {}).get("cores") or {}).items() if (c := cor(x, tm))}
    usa = {"tabela": ("tableEx", "table", "pivotTable"), "filtro": ("slicer", "advancedSlicerVisual", "listSlicer")}
    if tipo not in usa["tabela"]:
        for k in ("cabecalho", "celulas", "total"):
            out.pop(k)
    if tipo not in usa["filtro"]:
        out.pop("filtro_titulo"), out.pop("filtro_itens")
    if cartao or tipo in usa["tabela"] + usa["filtro"] + ("textbox",):
        for k in ("legenda", "eixo_cat", "eixo_val", "rotulos"):
            out.pop(k, None)
    return {**{k: v for k, v in out.items() if v}, **({"cores": cores} if cores else {})}


# ---------- formas, imagens e página ----------

CANTO = {"rectangle": 0, "rectangleRounded": None, "roundedRectangle": None, "oval": "50%", "ellipse": "50%", "line": 0, "pill": 999}


def enfeite(v: dict, tm: dict, imgs: dict) -> tuple[dict | None, str]:
    """(o que desenhar, por que não): formas simples e imagens. Seta, estrela e outras formas não têm desenho aqui."""
    dito = v.get("estilo") or {}
    base = {"id": v["id"], **{k: round(v[k]) for k in "xywh"}, "z": v.get("z", 0), "caixa": _caixa({k: x for k, x in dito.items() if k in ("borda", "sombra")} | {"fundo": dito.get("fundo") or {"mostra": False}}, tm)}
    if v["tipo"] == "image":
        src = imgs.get(v.get("recurso") or "")
        return ({**base, "imagem": src}, "") if src else (None, "a imagem não está no arquivo, ou passa de 400 KB")
    if v["tipo"] not in ("shape", "basicShape"):
        return None, "botão ou navegação"
    d = junta(v["tipo"], dito, tm)
    f = d.get("forma") or {}
    tipo = f.get("tipo") or "rectangle"
    if tipo not in CANTO:
        return None, f"a forma {tipo} não tem desenho aqui"
    m, c, t = d.get("miolo") or {}, d.get("contorno") or {}, d.get("letra") or {}
    raio = CANTO[tipo] if CANTO[tipo] is not None else float(f.get("raio") or 10)
    base["raio"] = raio if isinstance(raio, str) else f"{raio:g}px"
    tom = cor(m.get("cor"), tm) or ((tm.get("cores") or [None])[0])
    if m.get("mostra") is not False and tipo != "line" and tom:
        base["fundo"] = _rgba(tom, m.get("transp"))
    if c.get("mostra") is not False and (c or tipo == "line") and (tom := cor(c.get("cor"), tm) or (tom if tipo == "line" else None)):
        base["linha" if tipo == "line" else "borda"] = f"{c.get('larg') or 1:g}px solid {_rgba(tom, c.get('transp'))}"
    if g := (d.get("giro") or {}).get("graus"):
        base["giro"] = float(g)
    if isinstance(t.get("texto"), str) and t.get("mostra") is not False:
        base["texto"], base["letra"] = t["texto"], _letra(t, tm, "label")
    return base, ""


def pagina(objs: dict, tm: dict, imgs: dict) -> dict:
    """Fundo da página: a cor dela por cima do papel de parede, que nasce branco."""
    if not tm and not objs:
        return {}
    pad = ((tm.get("padrao") or {}).get("page") or {}).get("fundo") or {}

    def de(g):
        return {MAPA["background"][1][p]: valor(x) for o in (objs or {}).get(g, []) for p, x in (o.get("properties") or {}).items() if p in ("color", "transparency") and valor(x) is not None}
    parede, frente = de("outspace"), {**pad, **de("background")}
    chao = cor(parede.get("cor"), tm) if float(parede.get("transp") or 0) < 100 else None
    chao, c = chao or "#ffffff", cor(frente.get("cor"), tm)
    a = 1 - float(frente.get("transp", 0) or 0) / 100
    if c and a > 0:
        chao = "#" + "".join(f"{round(int(c[k:k + 2], 16) * a + int(chao[k:k + 2], 16) * (1 - a)):02x}" for k in (1, 3, 5))
    img = imgs.get(recurso((objs or {}).get("background")) or "") or imgs.get(recurso((objs or {}).get("outspace")) or "")
    return {"fundo": chao, **({"imagem": img} if img else {})}

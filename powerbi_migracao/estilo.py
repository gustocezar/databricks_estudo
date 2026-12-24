"""A formatação de cada visual do Power BI (fundo, borda, título, letras, cores, legenda, eixos, rótulos, imagem e forma),
lida do arquivo e reduzida ao que o motor.js sabe desenhar.

A ordem é a do Power BI: o que está no visual vale mais que o tema do relatório, que vale mais que o padrão. O que o arquivo
formata e o motor não desenha sai em `ficou`, para aparecer na conferência do layout: nada some em silêncio.

  python3 powerbi_migracao/estilo.py testar"""
from __future__ import annotations

import re
import sys

HEX = re.compile(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})")
FONTE = re.compile(r"[\w ,'\"().-]{1,120}")
# A paleta com que o Power BI abre um relatório sem tema próprio.
PADRAO = {"cores": ["#118DFF", "#12239E", "#E66C37", "#6B007B", "#E044A7", "#744EC2", "#D9B300", "#D64550"], "cartao": "#FFFFFF", "texto": "#252423", "selecao": "#118DFF"}
CARTOES = ("card", "cardVisual", "multiRowCard")
SEM_TITULO = CARTOES + ("slicer", "advancedSlicerVisual", "listSlicer", "textbox", "image", "shape", "basicShape", "actionButton", "tableEx", "pivotTable", "pageNavigator", "bookmarkNavigator")
IMAGENS = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".svg": "image/svg+xml", ".webp": "image/webp"}
MAX_IMAGEM = 4 * 1024 ** 2
# Não mudam o que se vê parado na tela: cabeçalho do visual, dica, texto alternativo, ação.
INVISIVEL = ("general.filter", "general.altText", "general.keepLayerOrder", "visualHeader", "visualTooltip", "visualHeaderTooltip", "visualLink", "stylePreset", "lockAspect", "zoom", "general.selfFilterEnabled", "selection")
FORMAS = {"rectangle": "retangulo", "rectangleRounded": "retangulo", "oval": "oval", "ellipse": "oval", "line": "linha"}


def px(pt) -> float | None:
    """Pontos do Power BI ("12", 12, "12pt") em pixels de tela."""
    try:
        n = float(str(pt).lower().replace("pt", "").replace("px", "").strip())
    except ValueError:
        return None
    return round(n if "px" in str(pt).lower() else n * 4 / 3, 1) if 0 < n < 400 else None


def tom(cor: str, pct: float) -> str:
    """Tom mais claro (pct > 0) ou mais escuro (pct < 0) de uma cor do tema."""
    r = [int(cor[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{max(0, min(255, round(c + (255 - c) * pct if pct > 0 else c * (1 + pct)))):02X}" for c in r)


def cor(e, tema: dict | None) -> str | None:
    """Cor do Power BI (fixa ou do tema) em #RRGGBB. Cor por regra ou por medida devolve None."""
    if isinstance(e, str):
        e = e.strip("'")
        return ("#" + "".join(c * 2 for c in e[1:]) if len(e) == 4 else e).upper() if HEX.fullmatch(e) else None
    if not isinstance(e, dict):
        return None
    for k in ("solid", "color", "expr"):
        if k in e:
            return cor(e[k], tema)
    if "Literal" in e:
        return cor(str(e["Literal"].get("Value")), tema)
    if "ThemeDataColor" in e:
        t, x = {**PADRAO, **{k: v for k, v in (tema or {}).items() if v}}, e["ThemeDataColor"]
        lista = [t["cartao"], t["texto"], *t["cores"]]
        try:
            i, p = int(x.get("ColorId", 0)), float(x.get("Percent") or 0)
        except (TypeError, ValueError):
            return None
        base = cor(lista[i], None) if 0 <= i < len(lista) else None
        return base and tom(base[:7], p)
    return None


def _simples(e):
    """Valor de texto, número ou sim/não, do arquivo ({"expr": {"Literal": ...}}) ou do tema (valor direto)."""
    if isinstance(e, dict):
        e = e.get("expr", e)
        if "Literal" not in e:
            return None
        v = str(e["Literal"].get("Value"))
        if v.startswith("'"):
            return v[1:-1].replace("''", "'")
        if v in ("true", "false"):
            return v == "true"
        try:
            return float(re.sub(r"[LDM]$", "", v))
        except ValueError:
            return None
    return e if isinstance(e, (str, int, float, bool)) else None


def recurso(x) -> str | None:
    """Nome do arquivo de imagem que o relatório leva junto (ResourcePackageItem), onde quer que ele esteja na formatação."""
    if isinstance(x, dict):
        if isinstance(x.get("ResourcePackageItem"), dict):
            return x["ResourcePackageItem"].get("ItemName")
        return next((r for v in x.values() if (r := recurso(v))), None)
    return next((r for v in x if (r := recurso(v))), None) if isinstance(x, list) else None


class Leitor:
    """Busca uma propriedade no visual, depois no tema, e anota o que foi usado."""

    def __init__(self, objs, tipo: str, tema: dict | None):
        self.objs, self.tipo, self.tema, self.usadas = objs or {}, tipo, tema or {}, set()

    def _camadas(self, grupo):
        yield from ((o.get("properties") or {}) for o in self.objs.get(grupo) or [] if isinstance(o, dict) and (o.get("selector") or {}).get("id") in (None, "default") and not ({"data", "metadata"} & set(o.get("selector") or {})))
        for t in (self.tipo, "*"):
            for x in (((self.tema.get("estilos") or {}).get(t) or {}).get("*") or {}).get(grupo) or []:
                if isinstance(x, dict):
                    yield x

    def cru(self, grupo, *props):
        for p in props:
            self.usadas.add(f"{grupo}.{p}")
        for c in self._camadas(grupo):
            for p in props:
                if p in c:
                    return c[p]
        return None

    def v(self, grupo, *props, tipo=None):
        x = _simples(self.cru(grupo, *props))
        return x if x is not None and (tipo is None or isinstance(x, tipo)) else None

    def cor(self, grupo, *props):
        return cor(self.cru(grupo, *props), self.tema)

    def letra(self, grupo, tam=("fontSize", "textSize"), cores=("fontColor", "color", "labelColor"), classe=None) -> dict:
        c = (self.tema.get("classes") or {}).get(classe) or {}
        f = self.v(grupo, "fontFamily", tipo=str) or c.get("fontFace")
        out = {"cor": self.cor(grupo, *cores) or cor(c.get("color"), None), "tam": px(self.v(grupo, *tam) or c.get("fontSize")),
               "fonte": f if isinstance(f, str) and FONTE.fullmatch(f) else None, "negrito": self.v(grupo, "bold"), "italico": self.v(grupo, "italic")}
        return {k: x for k, x in out.items() if x is not None}


def _alfa(c: str | None, transp) -> str | None:
    """A transparência do Power BI (0 a 100) vira o canal alfa."""
    if not c or not isinstance(transp, (int, float)) or not transp:
        return c
    return None if transp >= 100 else c[:7] + f"{round(255 * (1 - transp / 100)):02X}"


def _limpo(d: dict) -> dict:
    return {k: v for k, v in d.items() if v not in (None, {}, [])}


def _pontos(objs, tema) -> tuple[dict, dict]:
    """({valor da categoria ou da legenda: cor}, {referência da medida: cor}) escolhidas à mão."""
    dado, med = {}, {}
    for o in objs.get("dataPoint") or []:
        c, s = cor((o.get("properties") or {}).get("fill"), tema), o.get("selector") or {}
        if not c:
            continue
        if s.get("metadata"):
            med[s["metadata"]] = c
        for d in s.get("data") or []:
            r = (((d or {}).get("scopeId") or {}).get("Comparison") or {}).get("Right")
            x = _simples(r) if r else None
            if x is not None:
                dado[str(int(x)) if isinstance(x, float) and x == int(x) else str(x)] = c
    return dado, med


def _paragrafos(objs, tema) -> list[dict]:
    out = []
    for o in objs.get("general") or []:
        for p in (o.get("properties") or {}).get("paragraphs") or []:
            ts = []
            for r in p.get("textRuns") or []:
                s = r.get("textStyle") or {}
                f = s.get("fontFamily")
                ts.append(_limpo({"t": str(r.get("value") or ""), "cor": cor(s.get("color"), tema), "tam": px(s.get("fontSize")) if s.get("fontSize") else None, "negrito": True if s.get("fontWeight") in ("bold", "700", 700) else None,
                                  "italico": True if s.get("fontStyle") == "italic" else None, "fonte": f if isinstance(f, str) and FONTE.fullmatch(f) else None}))
            out.append(_limpo({"trechos": ts, "alinha": {"center": "center", "right": "right"}.get(str(p.get("horizontalTextAlignment") or "").lower())}))
    return out if any(t.get("t", "").strip() for p in out for t in p.get("trechos", [])) else []


def _presentes(objs) -> set[str]:
    return {f"{g}.{p}" for g, os in (objs or {}).items() if isinstance(os, list) for o in os if isinstance(o, dict) for p in (o.get("properties") or {})}


def _unidade(v) -> int | None:
    return int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and v in (1, 1e3, 1e6, 1e9, 1e12) else None


def ler(tipo: str, objs: dict, caixa: dict, tema: dict | None = None) -> dict:
    """O estilo de um visual. Chave ausente quer dizer: o motor usa o padrão do Power BI para ela."""
    c, o = Leitor(caixa, tipo, tema), Leitor(objs, tipo, tema)
    fundo = _alfa(c.cor("background", "color") or cor((tema or PADRAO).get("cartao"), None) or "#FFFFFF", c.v("background", "transparency"))
    sem_caixa = tipo in ("textbox", "image", "shape", "basicShape", "actionButton", "pageNavigator", "bookmarkNavigator")
    mostra = c.v("background", "show")
    borda = (c.cor("border", "color") or "#B3B0AD") if c.v("border", "show") else None
    largura, raio = c.v("border", "width"), c.v("border", "radius")
    pad = [c.v("padding", k) for k in ("top", "right", "bottom", "left")]
    tit, sub = c.letra("title", classe="title"), c.letra("subTitle", classe="label")
    texto = c.cru("title", "text")
    show = c.v("title", "show")
    e = {"caixa": _limpo({"fundo": fundo if (mostra if mostra is not None else not sem_caixa) else None, "borda": borda, "largura": largura if borda else None, "raio": raio,
                          "sombra": True if c.v("dropShadow", "show") else None, "pad": pad if any(isinstance(p, (int, float)) for p in pad) else None}),
         "titulo": _limpo({**tit, "mostra": show if show is not None else texto is not None or tipo not in SEM_TITULO, "alinha": {"center": "center", "right": "right"}.get(c.v("title", "alignment")),
                           "fundo": c.cor("title", "background"), "quebra": c.v("title", "titleWrap")}),
         "subtitulo": _limpo({**sub, "alinha": {"center": "center", "right": "right"}.get(c.v("subTitle", "alignment"))})}
    for g, p in (("subTitle", "show"), ("subTitle", "text"), ("title", "text")):
        c.usadas.add(f"{g}.{p}")
    if tipo in CARTOES + ("kpi", "gauge"):
        g = {"cardVisual": "value", "kpi": "indicator", "gauge": "calloutValue", "multiRowCard": "dataLabels"}.get(tipo, "labels")
        r = "label" if tipo == "cardVisual" else "categoryLabels"
        e["valor"] = _limpo({**o.letra(g, classe="callout", cores=("fontColor", "color", "indicatorFontColor"), tam=("fontSize", "indicatorFontSize")), "unidade": _unidade(o.v(g, "labelDisplayUnits", "indicatorDisplayUnits")), "casas": o.v(g, "labelPrecision", "indicatorPrecision")})
        e["rotulo"] = _limpo({**o.letra(r, classe="label"), "mostra": o.v(r, "show") if o.v(r, "show") is not None else True})
        if tipo == "cardVisual" and o.v("fillCustom", "show") is not False and (f := o.cor("fillCustom", "fillColor")):
            e["caixa"]["fundo"] = _alfa(f, o.v("fillCustom", "transparency"))
    elif tipo in ("tableEx", "pivotTable", "table", "matrix"):
        e["cab"] = _limpo({**o.letra("columnHeaders", classe="header"), "fundo": o.cor("columnHeaders", "backColor")})
        e["celula"] = _limpo({**o.letra("values", cores=("fontColorPrimary", "fontColor"), classe="label"), "fundo": o.cor("values", "backColorPrimary", "backColor"), "fundo2": o.cor("values", "backColorSecondary")})
        e["celula"].setdefault("tam", px(o.v("grid", "textSize"))) if o.v("grid", "textSize") else None
        g = "total" if tipo in ("tableEx", "table") else "subTotals"
        mt = o.v(g, "totals") if g == "total" else o.v(g, "rowSubtotals")
        e["total"] = _limpo({**o.letra(g), "fundo": o.cor(g, "backColor"), "mostra": False if mt is False else None})
        e["linhas"] = _limpo({"h": o.v("grid", "gridHorizontal"), "v": o.v("grid", "gridVertical"), "cor": o.cor("grid", "gridHorizontalColor"), "pad": o.v("grid", "rowPadding")})
    elif tipo in ("slicer", "advancedSlicerVisual", "listSlicer"):
        e["filtro"] = _limpo({"modo": o.v("data", "mode", tipo=str), "deitado": True if o.v("general", "orientation") == 1 else None, "cab": _limpo({**o.letra("header"), "mostra": o.v("header", "show"), "texto": o.v("header", "text", tipo=str)}),
                              "item": _limpo({**o.letra("items"), "fundo": o.cor("items", "background")})})
    elif tipo == "textbox":
        e["paragrafos"] = _paragrafos(objs or {}, tema)
        o.usadas.add("general.paragraphs")
    elif tipo == "image":
        x = o.v("imageScaling", "imageScalingType", tipo=str) or o.v("image", "scaling", tipo=str)
        e["imagem"] = _limpo({"recurso": recurso(objs), "ajuste": {"Fill": "cover", "Fit": "contain", "Normal": "contain"}.get(x, "contain")})
        o.usadas |= {p for p in _presentes(objs) if p.startswith(("general.imageUrl", "image."))}
    elif tipo in ("shape", "basicShape", "actionButton"):
        nome = o.v("shape", "tileShape", tipo=str) if tipo == "shape" else o.v("general", "shapeType", tipo=str) if tipo == "basicShape" else "rectangle"
        nome = nome or "rectangle"
        linha = o.cor("outline", "lineColor") or o.cor("line", "lineColor")
        e["forma"] = _limpo({"tipo": FORMAS.get(nome), "nome": nome, "raio": o.v("shape", "rectangleRoundedCurve", "roundEdge") or o.v("line", "roundEdge"),
                             "fundo": _alfa(o.cor("fill", "fillColor") or (None if tipo == "actionButton" else cor((tema or PADRAO)["cores"][0], None)), o.v("fill", "transparency")) if o.v("fill", "show") is not False else None,
                             "borda": linha if (o.v("outline", "show") is not False) else None, "largura": o.v("outline", "weight") or o.v("line", "weight"), "giro": o.v("rotation", "shapeAngle", "angle"),
                             "texto": o.v("text", "text", tipo=str) if o.v("text", "show") is not False else None, "letra": _limpo({**o.letra("text"), "alinha": o.v("text", "horizontalAlignment", tipo=str)})})
        if tipo == "actionButton" and c.v("visualLink", "type", tipo=str) == "PageNavigation":
            e["forma"]["vai"] = c.v("visualLink", "navigationSection", tipo=str)
    else:
        pos = o.v("legend", "position", tipo=str)
        e["legenda"] = _limpo({**o.letra("legend"), "mostra": o.v("legend", "show"), "pos": pos if pos in ("Top", "Bottom", "Left", "Right", "TopCenter", "BottomCenter", "LeftCenter", "RightCenter", "TopRight", "BottomRight", "RightTop", "LeftTop") else None})
        e["dados"] = _limpo({**o.letra("labels"), "mostra": o.v("labels", "show") if o.v("labels", "show") is not None else tipo in ("pieChart", "donutChart", "funnel"), "unidade": _unidade(o.v("labels", "labelDisplayUnits")), "casas": o.v("labels", "labelPrecision")})
        for n, g in (("eixo", "categoryAxis"), ("medida", "valueAxis")):
            e[n] = _limpo({**o.letra(g), "mostra": o.v(g, "show"), "grade": o.v(g, "gridlineShow"), "corgrade": o.cor(g, "gridlineColor"), "titulo": o.v(g, "titleText", tipo=str) if o.v(g, "showAxisTitle") else None,
                           **({"min": o.v(g, "start", tipo=(int, float)), "max": o.v(g, "end", tipo=(int, float)), "unidade": _unidade(o.v(g, "labelDisplayUnits"))} if n == "medida" else {})})
        e["linha"] = _limpo({"larg": o.v("lineStyles", "strokeWidth"), "marca": o.v("lineStyles", "showMarker")})
        dado, med = _pontos(objs or {}, tema)
        e["cores"] = _limpo({"padrao": o.cor("dataPoint", "defaultColor", "fill"), "dado": dado, "medida": med})
        o.usadas.add("dataPoint.fill")
    ficou = sorted((_presentes(caixa) - c.usadas) | (_presentes(objs) - o.usadas))
    e["ficou"] = [x for x in ficou if x not in INVISIVEL and x.split(".")[0] not in INVISIVEL]
    return {k: v for k, v in e.items() if v}


def pagina(objs: dict, tema: dict | None = None) -> dict:
    """O fundo da página. Sem transparência escrita, o Power BI usa 100: a cor escolhida não aparece."""
    o = Leitor(objs, "page", tema)
    t, img = o.v("background", "transparency"), recurso((objs or {}).get("background"))
    c, fora = o.cor("background", "color"), o.cor("outspace", "color")
    tf = o.v("outspace", "transparency")
    return _limpo({"fundo": _alfa(c, 100 if t is None else t) or _alfa(fora, tf or 0) or cor((tema or PADRAO).get("cartao"), None) or "#FFFFFF", "imagem": img if img and (t is None or t < 100) else None})


# O que o agente pode ajustar em decisoes.yml/estilos, depois de olhar as duas imagens. Posição e tamanho não: valem os do arquivo.
AJUSTAVEL = ("caixa", "titulo", "subtitulo", "valor", "rotulo", "cab", "celula", "total", "linhas", "legenda", "dados", "eixo", "medida", "linha", "cores", "filtro", "forma")


def ajustar(e: dict, a: dict) -> dict:
    """Soma o ajuste de decisoes.yml ao estilo lido. Só formatação, com cor e fonte válidas."""
    def soma(x, y, onde):
        if not isinstance(y, dict):
            raise SystemExit(f"decisoes.yml: estilos/{onde} precisa ser uma lista de propriedade: valor")
        x = dict(x or {})
        for k, v in y.items():
            if isinstance(v, dict):
                x[k] = soma(x.get(k), v, f"{onde}/{k}")
                continue
            if (k in ("cor", "fundo", "fundo2", "borda", "corgrade", "padrao") or onde.endswith(("/dado", "/medida")) and "cores" in onde) and v is not None and not (isinstance(v, str) and HEX.fullmatch(v)):
                raise SystemExit(f"decisoes.yml: estilos/{onde}/{k} precisa de uma cor como #1A2B3C")
            x[k] = v
        return x
    a = {k: v for k, v in a.items() if k != "motivo"}
    if fora := set(a) - set(AJUSTAVEL):
        raise SystemExit(f"decisoes.yml: estilos não aceita {', '.join(sorted(fora))}; use {', '.join(AJUSTAVEL)}. Posição e tamanho vêm do Power BI")
    return {**e, **{k: soma(e.get(k), v, k) for k, v in a.items()}}


if __name__ == "__main__":
    import testes_layout
    sys.exit(testes_layout.testar("estilo") if sys.argv[1:] == ["testar"] else __doc__)

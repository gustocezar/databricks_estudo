#!/usr/bin/env python3
"""Apresentações com os números de um painel: o mesmo dado contado para públicos e objetivos diferentes.

  python3 paineis_html/apresentacao.py sugerir  <pasta>            lista os indicadores, marca os fora do padrão e pergunta qual usar
  python3 paineis_html/apresentacao.py gerar    <pasta> [modelo]   gera <pasta>/apresentacoes/<modelo>.html (sem modelo: todos)
  python3 paineis_html/apresentacao.py conferir <pasta>            refaz cada apresentação do dados.json e compara byte a byte
  python3 paineis_html/apresentacao.py exemplo                     (re)gera as apresentações do exemplo fictício
  python3 paineis_html/apresentacao.py testar                      casos sem rede (CI)

Opções do gerar:
  --indicador ID        qual indicador defender ou alertar (o ID sai no sugerir); sem ele, vale a sugestão
  --meta V --fonte-meta "texto"   a meta e de onde ela veio; sem a fonte, a meta não entra
  --direcao subir|descer          o que é bom para o indicador, quando o projeto não sabe
  --mensagem "texto"    o argumento de quem apresenta, sem número; sai marcado como fala da pessoa

A pasta é a mesma do painel (painel.yml e dados.json, veja painel_html.py). Nada é consultado: não gasta cota. Cada arquivo é
autocontido; as setas do teclado passam os slides, e imprimir gera o PDF. As regras A01 a A07 estão em REGRAS.

Período incompleto: se falta o valor de um item (nulo ou linha que não veio), o total daquele período não é calculado. Os itens esperados são
todos os que aparecem no dataset. Se o que falta é zero de verdade, a consulta precisa trazer 0.
"""
from __future__ import annotations

import contextlib
import io
import json
import pathlib
import re
import statistics
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import painel_html as P  # noqa: E402

marca = P.marca
MODELOS = {
    "executiva": ("Executiva", "diretoria: o que mudou, o destaque, o risco e o que decidir"),
    "mista": ("Mista", "negócio e técnica na mesma sala: resultado, gráficos e como cada número é calculado"),
    "tecnica": ("Técnica", "time de dados: definição, método, fonte, consulta e limites"),
    "conquista": ("Conquista", "defender um indicador que melhorou ou bateu a meta"),
    "alerta": ("Alerta", "mostrar um indicador que piorou, e aonde o ritmo leva"),
    "acompanhamento": ("Acompanhamento", "reunião periódica: o que mudou em cada indicador desde o período anterior"),
}
REGRAS = {
    "A01": "o dado não sustenta a mensagem do modelo",
    "A02": "meta sem fonte (diga de onde ela veio com --fonte-meta)",
    "A03": "número escrito na mensagem (número só vem do dado)",
    "A04": "indicador que não existe neste painel",
    "A05": "não sei se é bom este indicador subir ou descer (diga com --direcao)",
    "A06": "o painel tem erro na especificação ou no dado; corrija antes",
    "A07": "falta dado num dos dois períodos da comparação",
}
# o que é bom para cada indicador das fichas: 1 subir, -1 descer. O ticket médio fica de fora: subir não é bom nem ruim por si
DIRECAO = {"saldo_em_aberto": -1, "pendencias_em_aberto": -1, "pct_saldo_acima_60_dias": -1, "multa_juros_em_aberto": -1,
           "clientes_com_pendencia": -1, "taxa_barrados": -1, "valor_recuperado": 1, "taxa_recuperacao": 1}
TEMPO = re.compile(r"^\d{4}-\d{2}(-\d{2})?")
MIN_BASE = 5            # variações anteriores para dizer que a última está fora do padrão
LIMITE_Z = 3            # distância da mediana, em desvios robustos (MAD × 1,4826)
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()


class Recusa(Exception):
    def __init__(self, cod, detalhe=""):
        super().__init__(f"{cod}: {REGRAS[cod]}{' · ' + detalhe if detalhe else ''}")
        self.codigo = cod


# ---------- indicadores e fora do padrão ----------

def periodo(x, coluna="mes") -> str:
    a, m, *d = str(x)[:10].split("-")
    return f"{d[0]}/{m}/{a}" if d and coluna not in ("mes", "mês") else f"{MESES[int(m) - 1]}/{a}"


def fora_do_padrao(ys: list[float]):
    """(z, fora) da última variação contra as anteriores. Sem histórico que baste, (None, False): falta de dado não é normalidade."""
    ds = [b - a for a, b in zip(ys, ys[1:]) if a is not None and b is not None]      # buraco não vira variação de dois períodos
    base = ds[:-1]
    if len(base) < MIN_BASE:
        return None, False
    med = statistics.median(base)
    mad = statistics.median(abs(d - med) for d in base) * 1.4826
    if not mad:
        return None, False
    z = (ds[-1] - med) / mad
    return z, abs(z) >= LIMITE_Z


def indicadores(spec: dict, dados: dict, direcao: dict | None = None) -> list[dict]:
    """Uma série no tempo por indicador e, quando há corte, uma por item do corte. Safra não entra: safra nova teve menos tempo."""
    proprio = not spec.get("sem_fichas")          # relatório migrado: indicador de mesmo nome pode ter outra conta e outra direção
    fic, direcao, r = P.fichas() if proprio else {}, {**(spec.get("direcoes") or {}), **(direcao or {})}, []
    aberto = spec.get("em_andamento") or {}
    usos = {}
    for _, w in P.widgets(spec):
        for c in P.colunas_do_widget(w):
            u = usos.setdefault((w.get("dataset"), c), {})
            if w.get("kpi"):
                u["kpi"] = w["kpi"]
            rot = next((q for q in w.get("colunas", []) if isinstance(q, dict) and q["coluna"] == c), {})
            u["formato"] = u.get("formato") or rot.get("formato") or w.get("formato")
            u["nome"] = u.get("nome") or rot.get("rotulo") or w.get("rotulos", {}).get(c)
    for n, ds in dados["datasets"].items():
        ls = P.linhas_dict(ds)
        if not ls or n in (spec.get("so_tabela") or []):
            continue
        txt = [c for c in ds["colunas"] if any(isinstance(l[c], str) for l in ls)]
        tempo = next((c for c in txt if "safra" not in c and all(TEMPO.match(str(l[c])) for l in ls)), None)
        if not tempo:
            continue
        if n in aberto:          # o período que não acabou aparece no gráfico, mas não se compara com um inteiro
            ls = [l for l in ls if str(l[tempo]) < aberto[n]]
        cortes = [c for c in txt if c != tempo]
        for c in ds["colunas"]:
            if c in txt or (n, c) not in usos or not any(l[c] is not None for l in ls):
                continue
            u = usos[n, c]
            k = fic.get(u.get("kpi") or c, {})
            nome = k.get("nome") or u.get("nome") or c.replace("_", " ").capitalize()
            grupos, tempos = {}, sorted({l[tempo] for l in ls})
            for l in ls:
                grupos.setdefault(" · ".join(str(l[q]) for q in cortes), {}).setdefault(l[tempo], []).append(l[c])
            ausente = {t: [g for g, s in grupos.items() if None in s.get(t, [None])] for t in tempos}      # nulo ou linha que não veio
            series = [(g, s) for g, s in grupos.items() if all(len(v) == 1 for v in s.values())]
            if cortes and k.get("aditividade") == "aditivo":          # só o aditivo se soma entre os itens
                series.insert(0, ("", {t: [None if ausente[t] else sum(v for s in grupos.values() for v in s[t])] for t in tempos}))
            for g, s in series:
                total = bool(cortes) and not g
                xs, ys = tempos, [s.get(x, [None])[0] for x in tempos]
                if len(xs) < 2 or not total and sum(y is not None for y in ys) < 2:
                    continue
                falta = {x: ausente[x] if total else ["o valor"] for x, y in zip(xs, ys) if y is None}
                incompleto = None in ys[-2:]
                ident = c + (f"@{g}" if g else "")
                if any(i["id"] == ident for i in r):
                    ident = f"{n}.{ident}"
                z, fora = fora_do_padrao(ys)
                if incompleto:
                    z, fora = None, False
                d = None if incompleto else ys[-1] - ys[-2]
                sent = direcao.get(ident) or direcao.get(c) or (DIRECAO.get(k.get("id") or c) if proprio else None)
                r.append({"id": ident, "nome": nome + (f" · {g}" if g else ""), "total": not g, "coluna": c, "dataset": n, "tempo": tempo,
                          "kpi": k.get("id"), "formato": u.get("formato") or "numero", "xs": xs, "ys": ys, "d": d, "z": z, "fora": fora, "falta": falta, "incompleto": incompleto,
                          "sentido": sent, "favor": None if not sent or not d else (d > 0) == (sent > 0)})
    return r


def peso(i: dict) -> tuple:
    return i["fora"], i["total"], abs(i["d"] / i["ys"][-2]) if i["d"] is not None and i["ys"][-2] else 0


def sugestao(inds: list[dict], favor: bool):
    return max((i for i in inds if i["favor"] is favor), key=peso, default=None)


def buracos(i: dict, so_comparacao=False) -> str:
    """'boleto em dez/2026': o que falta, e em que período."""
    xs = i["xs"][-2:] if so_comparacao else i["xs"]
    return "; ".join(f"{', '.join(i['falta'][x])} em {periodo(x, i['tempo'])}" for x in xs if x in i["falta"])


def mov(i: dict, a: float | None = None) -> str:
    """'alta de 3,1% (R$ 1,20 mi)': concorda com qualquer nome. Percentual varia em pontos percentuais."""
    if i["incompleto"]:
        return f"sem comparação: falta {buracos(i, True)}"
    a = i["ys"][-2] if a is None else a
    d = i["ys"][-1] - a
    if not d:
        return "sem mudança"
    v = "alta de" if d > 0 else "queda de"
    if i["formato"] == "percentual":
        return f"{v} {P.fmt_delta(abs(d), 'percentual')}"
    rel = f"{P.fmt(abs(d / a) * 100, 'numero_1')}% " if a else ""
    return f"{v} {rel}({P.fmt(abs(d), i['formato'])})"


def ref(i, n=-2):
    return periodo(i["xs"][n], i["tempo"])


# ---------- slides ----------

CSS = """
*{box-sizing:border-box}html,body{margin:0;height:100%%;background:#0b0f13;overflow:hidden;font:20px/1.45 %(corpo)s,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.s{position:absolute;left:50%%;top:50%%;width:1280px;height:720px;margin:-360px 0 0 -640px;padding:52px 60px 60px;background:%(cartao)s;color:%(texto)s;display:none;flex-direction:column;transform:scale(var(--z,1))}
.s.on{display:flex}h1{font:700 52px/1.12 %(titulo)s,system-ui,sans-serif;margin:0;max-width:1080px}h2{font:700 32px/1.2 %(titulo)s,system-ui,sans-serif;margin:0 0 8px}
.capa{justify-content:center;border-left:16px solid %(cor)s}.m{color:color-mix(in srgb,%(texto)s 66%%,transparent)}.p{font-size:16px}p{margin:8px 0}
.corpo{flex:1;min-height:0;display:flex;flex-direction:column;justify-content:center;gap:14px}.g{zoom:1.4}.ks{display:flex;gap:20px}.k{flex:1;padding:22px 24px;border-radius:12px;background:%(fundo)s}
.k b{display:block;font-size:38px;line-height:1.25;white-space:nowrap}.k div{font-size:19px}.num{font:700 120px/1.05 %(titulo)s,system-ui,sans-serif}
table{border-collapse:collapse;width:100%%;font-size:19px;font-variant-numeric:tabular-nums}th,td{text-align:left;padding:8px 10px;border-bottom:1px solid color-mix(in srgb,%(texto)s 14%%,transparent)}.n{text-align:right;white-space:nowrap}
.g table{font-size:inherit}li{margin:18px 0}.corpo li,.corpo>p{font-size:26px}.corpo>p.p{font-size:16px}pre{font-size:13px;line-height:1.4;white-space:pre-wrap;background:%(fundo)s;padding:14px;border-radius:8px;margin:0;overflow:hidden}
.pe{position:absolute;left:60px;right:60px;bottom:20px;display:flex;justify-content:space-between;gap:24px;font-size:13px}.pe>span:last-child{white-space:nowrap}.fic{background:%(texto)s;color:%(cartao)s;border-radius:4px;padding:1px 7px;font-weight:600}
blockquote{margin:0;padding-left:20px;border-left:5px solid %(cor)s;font-size:26px}.pm{--pm-texto:%(texto)s;--pm-cartao:%(cartao)s}
@page{size:1280px 720px;margin:0}@media print{html,body{overflow:visible;height:auto;background:none}.s{display:flex;position:relative;left:0;top:0;margin:0;transform:none;break-after:page;print-color-adjust:exact;-webkit-print-color-adjust:exact}}
"""
JS = """
const V=JSON.parse(document.getElementById('graficos').textContent),S=[...document.querySelectorAll('.s')];let n=0;
for(const e of document.querySelectorAll('.g')){const g=V[e.dataset.g];Motor.visual(e,g.v,g.linhas,null,g.cores)}
const ir=(k)=>{n=Math.max(0,Math.min(S.length-1,k));S.forEach((s,i)=>s.classList.toggle('on',i===n));history.replaceState(null,'','#'+(n+1))};
const z=()=>document.documentElement.style.setProperty('--z',Math.min(innerWidth/1280,innerHeight/720));
addEventListener('resize',z);z();ir((parseInt(location.hash.slice(1))||1)-1);
addEventListener('keydown',(e)=>{if(['ArrowRight','PageDown',' '].includes(e.key))ir(n+1);if(['ArrowLeft','PageUp'].includes(e.key))ir(n-1);if(e.key==='Home')ir(0);if(e.key==='End')ir(S.length-1)});
addEventListener('click',(e)=>{if(!e.target.closest('.g,a,table'))ir(n+(e.clientX<innerWidth/3?-1:1))});
"""
e_ = P._esc


class Baralho:
    def __init__(self, spec, dados):
        self.spec, self.dados, self.slides, self.graf, self.inds = spec, dados, [], [], []

    def capa(self, titulo, sub):
        s = self.spec
        self.slides.append(("capa", f'<p class="m">{e_(s["titulo"])}</p><h1>{e_(titulo)}</h1><p class="m">{e_(sub)}</p>'
                            f'<p class="m p">Dados de {e_(self.dados.get("gerado_em", "—"))}</p>'))

    def slide(self, titulo, corpo, sub=""):
        self.slides.append(("", f'<h2>{e_(titulo)}</h2>' + (f'<p class="m">{e_(sub)}</p>' if sub else "") + f'<div class="corpo">{corpo}</div>'))

    def grafico(self, v, linhas, cores=None, alto=316):
        self.graf.append({"v": {**v, "w": 856, "h": alto}, "linhas": linhas, "cores": cores or self.spec.get("cores") or marca.SERIES})
        return f'<div class="g pm" data-g="{len(self.graf) - 1}"></div>'

    def widget(self, w, alto=316):
        ls = P.linhas_dict(self.dados["datasets"][w["dataset"]])
        ls = ls if w["tipo"] in ("tabela", "barra_h") else P.no_tempo(ls)
        fm = lambda f: {"t": "texto"} if f == "texto" else P.FORMATO_MOTOR.get(f, {"t": "numero"})      # noqa: E731
        nota = ""
        if w["tipo"] == "tabela":
            cols = [c if isinstance(c, dict) else {"coluna": c} for c in w["colunas"]]
            v = {"tipo": "tabela", "colunas": [{"nome": c["coluna"], "rotulo": c.get("rotulo", c["coluna"]), "f": fm(c.get("formato", "texto")),
                                                "papel": "linha" if c.get("formato", "texto") == "texto" else "valor"} for c in cols]}
            if len(ls) > 9:
                nota, ls = f'<p class="m p">As primeiras 9 de {len(ls)} linhas.</p>', ls[:9]
        elif w["tipo"] in P.FORMAS_MOTOR:
            v = P.do_motor(w)
        else:
            x, ys = w.get("x") or w.get("categoria"), w["y"] if isinstance(w["y"], list) else [w["y"]]
            rots = w.get("rotulos", {})
            v = {"tipo": w["tipo"], "empilhada": bool(w.get("empilhada")), "colunas": [{"nome": x, "rotulo": x, "papel": "eixo", "f": {"t": "texto"}}]
                 + ([{"nome": w["serie"], "rotulo": w["serie"], "papel": "serie", "f": {"t": "texto"}}] if w.get("serie") else [])
                 + [{"nome": y, "rotulo": rots.get(y) or w.get("rotulo") or y, "papel": "valor", "f": fm(w.get("formato"))} for y in ys]}
            if w["tipo"] == "barra_h" and w.get("ordenar") != "nao":
                ls = sorted(ls, key=lambda l: -(l[ys[0]] or 0))
        return self.grafico(v, ls, alto=alto) + nota

    def serie(self, i, meta=None):
        cols = [{"nome": "x", "rotulo": "Período", "papel": "eixo", "f": {"t": "texto"}},
                {"nome": "y", "rotulo": i["nome"], "papel": "valor", "f": P.FORMATO_MOTOR.get(i["formato"], {"t": "numero"})}]
        ls = [{"x": periodo(x, i["tempo"]), "y": y} for x, y in zip(i["xs"], i["ys"])]
        if meta is not None:
            cols.append({"nome": "m", "rotulo": "Meta", "papel": "valor", "f": cols[1]["f"]})
            ls = [{**l, "m": meta} for l in ls]
        return self.grafico({"tipo": "linha", "colunas": cols}, ls)

    def html(self, modelo, titulo) -> str:
        p, t = marca.M["painel"], marca.M["tipografia"]
        st = marca.M["status"]
        css = CSS % dict(corpo=f'"{t["corpo"]}"', titulo=f'"{t["titulo"]}"', cartao=p["cartao"]["light"], fundo=p["fundo"]["light"],
                         texto=p["texto"]["light"], cor={"conquista": st["bom"], "alerta": st["critico"]}.get(modelo, marca.SERIES[0]))
        fic = '<span class="fic">DADOS FICTÍCIOS</span>' if self.dados.get("ficticio") else ""
        corpo = "".join(f'<section class="s {c}">{h}<div class="pe m"><span>{fic} {e_(self.dados.get("origem", ""))}</span><span>{k} de {len(self.slides)}</span></div></section>'
                        for k, (c, h) in enumerate(self.slides, 1))
        return (f'<!DOCTYPE html>\n<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                f'<meta name="gerador" content="paineis_html/apresentacao.py"><meta name="hash-dados" content="{P.hash_dados(self.dados)}">'
                f'<title>{e_(titulo)}</title><style>{(P.MOTOR / "motor.css").read_text(encoding="utf-8")}{css}</style></head><body>{corpo}'
                f'{P._json_script("graficos", self.graf)}<script>{(P.MOTOR / "motor.js").read_text(encoding="utf-8")}</script><script>{JS}</script></body></html>\n')


def tab(cab, linhas, num=()):
    c = lambda i: ' class="n"' if i in num else ""      # noqa: E731
    return ("<table><tr>" + "".join(f"<th{c(i)}>{e_(x)}</th>" for i, x in enumerate(cab)) + "</tr>"
            + "".join("<tr>" + "".join(f"<td{c(i)}>{e_(x)}</td>" for i, x in enumerate(l)) + "</tr>" for l in linhas) + "</table>")


def juizo(i):
    if i["incompleto"]:
        return "incompleto"
    return {True: "▲ melhorou", False: "▼ piorou", None: "sem juízo" if i["d"] else "igual"}[i["favor"]]


def padrao(i):
    return "não avaliado" if i["incompleto"] else "fora do padrão" if i["fora"] else "pouco histórico" if i["z"] is None else "no padrão"


def tabela_ind(inds):
    return tab(["Indicador", "Último", "Mudança frente ao período anterior", "Leitura", "Histórico"],
               [[i["nome"], "incompleto" if i["ys"][-1] is None else P.fmt(i["ys"][-1], i["formato"]), mov(i), juizo(i), padrao(i)] for i in inds], (1,))


def paginado(b, titulo, itens, desenho, sub="", por=9):
    for k in range(0, len(itens), por):
        b.slide(titulo + (" (continuação)" if k else ""), desenho(itens[k:k + por]), sub)


def eixo(ys) -> str:
    """O motor corta o eixo da linha quando a série varia pouco; numa apresentação que defende algo, isso precisa estar escrito."""
    ys = [y for y in ys if y is not None]
    return " O eixo não começa em zero: a mudança parece maior do que é." if ys and min(ys) >= max(ys) * 0.6 > 0 else ""


def cartao_incompleto(b, w) -> str:
    """O que falta para o número do cartão valer: na soma, qualquer valor; no último, ele e o anterior com que se compara."""
    ls, c = P.no_tempo(P.linhas_dict(b.dados["datasets"][w["dataset"]])), w["coluna"]
    ag = w.get("agregacao", "ultimo")
    if ag == "soma":
        tot = next((i for i in b.inds if i["dataset"] == w["dataset"] and i["coluna"] == c and i["total"] and i["falta"]), None)
        if tot:
            return f"falta {buracos(tot)}"
        usados = ls
    else:
        usados = ls[:1] if ag == "unico" else ls[-2:] if w.get("comparacao") == "anterior" else ls[-1:]
    n = sum(l[c] is None for l in usados)
    return f"falta o valor em {n} de {len(usados)} linha(s)" if n else ""


def nota_de_falta(b, w) -> str:
    """No gráfico, o pedaço ausente some sem avisar, e a barra empilhada parece uma queda."""
    ys = w.get("y") if isinstance(w.get("y"), list) else [w.get("y")]
    do = [i for i in b.inds if i["dataset"] == w["dataset"] and i["coluna"] in ys and i["falta"]]
    itens = [i for i in do if not i["total"]] or do
    partes = [f"{i['id'].split('@', 1)[1] if '@' in i['id'] else i['nome']} em {', '.join(periodo(x, i['tempo']) for x in i['falta'])}" for i in itens]
    return f" Sem valor: {'; '.join(partes[:4])}{f' e mais {len(partes) - 4}' if len(partes) > 4 else ''}." if partes else ""


def kpis(b, titulo):
    cs = []
    for _, w in P.widgets(b.spec):
        if w["tipo"] == "kpi":
            f = w.get("formato", "numero")
            nome = w.get("titulo") or P.fichas().get(w.get("kpi"), {}).get("nome", w["coluna"])
            falta = cartao_incompleto(b, w)
            if falta:
                cs.append(f'<div class="k"><div>{e_(nome)}</div><b>Incompleto</b><div class="m">{e_(falta)}</div></div>')
                continue
            v, ant = P.valor_kpi(w, b.dados["datasets"][w["dataset"]])
            d = "" if ant is None else f'{"▲" if v > ant else "▼" if v < ant else "■"} {P.fmt_delta(abs(v - ant), f)} {w.get("rotulo_comparacao", "frente ao período anterior")}'
            cs.append(f'<div class="k"><div>{e_(nome)}</div><b>{e_(P.fmt(v, f))}</b><div class="m">{e_(d)}</div></div>')
    for k in range(0, len(cs), 4):
        b.slide(titulo, f'<div class="ks">{"".join(cs[k:k + 4])}</div>')


def graficos(b, so_um=False):
    ws = [w for _, w in P.widgets(b.spec) if w["tipo"] not in ("kpi", "texto")]
    if so_um:
        ws = [w for w in ws if w["tipo"] in ("linha", "tendencia")][:1] or ws[:1]
    for w in ws:
        b.slide(w.get("titulo", "Detalhe"), b.widget(w), w.get("nota", "") + (eixo([l[w["y"]] for l in P.linhas_dict(b.dados["datasets"][w["dataset"]])]) if w["tipo"] == "linha" and isinstance(w["y"], str) else "") + nota_de_falta(b, w))


def calculo(b):
    if b.spec.get("calculos"):
        return paginado(b, "Como cada número é calculado", b.spec["calculos"],
                        lambda ks: tab(["Indicador", "O que é", "Conta no Power BI"], [[k["nome"], k["definicao"], k["formula"]] for k in ks]), por=4)
    fic = P.fichas()
    ids = dict.fromkeys(w["kpi"] for _, w in P.widgets(b.spec) if w.get("kpi") in fic)
    if ids:
        paginado(b, "Como cada número é calculado", [fic[k] for k in ids],
                 lambda ks: tab(["Indicador", "O que é", "Conta", "Soma?"], [[k["nome"], k["definicao"], k["formula"], k["aditividade"]] for k in ks]), por=4)


def fontes(b):
    ds = b.dados["datasets"]
    paginado(b, "De onde vem cada número", list(b.spec["datasets"].items()),
             lambda xs: tab(["Consulta", "Fonte", "Executada em", "Linhas", "Hash"], [[n, d["fonte"], ds[n].get("executado_em", "—")[:16].replace("T", " "), len(ds[n]["linhas"]), ds[n].get("hash", "—")] for n, d in xs], (3,)),
             por=5 if b.spec.get("sem_fichas") else 9)      # a fonte do relatório migrado ocupa até três linhas


def destaque_risco(b, inds):
    bom, ruim = sugestao(inds, True), sugestao(inds, False)
    t = lambda i, r: f'<div class="k"><div>{r}</div><b>{e_(P.fmt(i["ys"][-1], i["formato"]))}</b><div>{e_(i["nome"])}: {e_(mov(i))} frente a {ref(i)}</div><div class="m">{padrao(i)}</div></div>' if i else \
        f'<div class="k"><div>{r}</div><div class="m">Nenhum indicador nesta situação no último período.</div></div>'      # noqa: E731
    fora = [f"{i['nome']} (falta {buracos(i, True)})" for i in sorted(inds, key=peso, reverse=True) if i["incompleto"]]
    av = f'<p class="p">Fora desta escolha, por dado incompleto: {e_("; ".join(fora[:4]))}{f" e mais {len(fora) - 4}" if len(fora) > 4 else ""}.</p>' if fora else ""
    sem = [i["nome"] for i in inds if not i["sentido"]] if b.spec.get("sem_fichas") else []
    if sem:
        av += f'<p class="p">Ninguém disse se é bom subir ou descer: {e_("; ".join(dict.fromkeys(sem[:4])))}{f" e mais {len(sem) - 4}" if len(sem) > 4 else ""}.</p>'
    b.slide("O destaque e o ponto de atenção", f'<div class="ks">{t(bom, "Melhorou")}{t(ruim, "Piorou")}</div>{av}', "Escolhidos pelo tamanho da mudança e por estarem ou não fora do padrão do histórico.")


def executiva(b, inds, **_):
    b.capa(b.spec["titulo"], b.spec.get("descricao", ""))
    kpis(b, "Os números de hoje")
    graficos(b, so_um=True)
    destaque_risco(b, inds)
    b.slide("O que decidir", "<ul><li>O que explica a mudança do ponto de atenção?</li><li>Quem responde por ele, e até quando?</li><li>O destaque se mantém no próximo período, ou foi um caso isolado?</li></ul>")


def mista(b, inds, **_):
    b.capa(b.spec["titulo"], b.spec.get("descricao", ""))
    kpis(b, "Os números de hoje")
    destaque_risco(b, inds)
    graficos(b)
    calculo(b)
    fontes(b)


def tecnica(b, inds, **_):
    b.capa(b.spec["titulo"], "Definição, método, fonte e limites de cada número")
    kpis(b, "Os números de hoje")
    calculo(b)
    graficos(b)
    paginado(b, "O que está fora do padrão", inds, lambda xs: tab(["Indicador", "Pontos", "Última variação", "Desvios da mediana", "Leitura"], [
        [i["nome"], sum(y is not None for y in i["ys"]), "—" if i["incompleto"] else P.fmt_delta(i["d"], i["formato"]), "—" if i["z"] is None else P.fmt(i["z"], "numero_1"), padrao(i)] for i in xs], (1, 2, 3)),
        f"A última variação contra a mediana das anteriores, em desvios robustos (MAD × 1,4826). Limite: {LIMITE_Z}. Mínimo: {MIN_BASE} variações.")
    fontes(b)
    for n, d in b.spec["datasets"].items():
        b.slide(f"Consulta {n}", f'<pre>{e_(d["sql"].strip())}</pre>', d["fonte"])
    b.slide("Limites", "<ul><li>Fora do padrão é uma conta sobre o histórico curto deste painel; não diz a causa.</li><li>Indicador com pouco histórico não é avaliado, e isso não quer dizer que está normal.</li><li>Safra fica fora da comparação no tempo: a mais nova teve menos tempo para pagar.</li></ul>")


def acompanhamento(b, inds, **_):
    b.capa("O que mudou desde o período anterior", b.spec["titulo"])
    ord_ = sorted(inds, key=peso, reverse=True)
    paginado(b, "Mudança em cada indicador", ord_, tabela_ind)
    for i in [i for i in ord_ if i["fora"]][:3] or [i for i in ord_ if not i["incompleto"]][:1]:
        b.slide(f'{i["nome"]}: {mov(i)}', b.serie(i), f"Frente a {ref(i)} · {padrao(i)}." + eixo(i["ys"]) + vazio(i))
    b.slide("Para a próxima reunião", "<ul><li>O que ficou combinado para cada indicador que piorou?</li><li>Que indicador falta neste acompanhamento?</li></ul>")


def vazio(i) -> str:
    return f" Período sem ponto, por dado incompleto: {buracos(i)}." if i["falta"] else ""


def bateu(i, meta):
    return i["ys"][-1] >= meta if i["sentido"] > 0 else i["ys"][-1] <= meta


def caso(b, inds, quer_bom, indicador=None, meta=None, fonte_meta=None, mensagem=None):
    i = next((x for x in inds if x["id"] == indicador), None) if indicador else sugestao(inds, quer_bom)
    if not i:
        raise Recusa("A04", f"{indicador}; use: {', '.join(x['id'] for x in inds)}") if indicador else Recusa("A01", "nenhum indicador " + ("melhorou" if quer_bom else "piorou") + " no último período" + (f"; sem comparação por dado incompleto: {', '.join(fora)}" if (fora := [x['id'] for x in inds if x['incompleto']]) else ""))
    if i["incompleto"]:
        raise Recusa("A07", f"{i['nome']}: {buracos(i, True)}. Se o valor é zero, a consulta precisa trazer 0")
    if not i["sentido"]:
        raise Recusa("A05", i["id"])
    if meta is not None and not (fonte_meta or "").strip():
        raise Recusa("A02")
    if mensagem and P.NUMERO_SOLTO.search(mensagem):
        raise Recusa("A03", mensagem)
    v = P.fmt(i["ys"][-1], i["formato"])
    if meta is not None:
        if bateu(i, meta) is not quer_bom:
            raise Recusa("A01", f"{i['nome']} está em {v}, e a meta é {P.fmt(meta, i['formato'])}: " + ("não bateu" if quer_bom else "bateu"))
        tit = f'{"Meta batida" if quer_bom else "Meta não batida"}: {i["nome"]}'
    else:
        if i["favor"] is not quer_bom:
            raise Recusa("A01", f"{i['nome']}: {mov(i)} frente a {ref(i)}")
        tit = f'{i["nome"]}: {"melhora" if quer_bom else "piora"}, com {mov(i)}'
    b.capa(tit, f"{ref(i, -1)}, frente a {ref(i)}")
    ini = next(k for k, y in enumerate(i["ys"]) if y is not None)
    ls = [f"{mov(i)[0].upper()}{mov(i)[1:]} frente a {ref(i)}.", f"Desde {ref(i, ini)}, {mov(i, i['ys'][ini])}."]
    if meta is not None:
        ls.insert(0, f"Meta: {P.fmt(meta, i['formato'])}. Fonte da meta: {fonte_meta}.")
    ls.append({"fora do padrão": "A última mudança está fora do padrão do histórico.", "no padrão": "A última mudança está dentro do padrão do histórico."}.get(padrao(i), "O histórico é curto demais para dizer se a mudança é fora do padrão."))
    b.slide(i["nome"], f'<div class="num">{e_(v)}</div>' + "".join(f"<p>{e_(x)}</p>" for x in ls), f"Em {ref(i, -1)}")
    b.slide("A evolução", b.serie(i, meta), f'{i["nome"]}, de {ref(i, ini)} a {ref(i, -1)}.' + eixo(i["ys"]) + vazio(i))
    if mensagem:
        b.slide("O argumento", f'<blockquote>{e_(mensagem)}</blockquote><p class="m">Fala de quem apresenta. O dado mostra a mudança, não a causa.</p>')
    partes = [x for x in inds if x["coluna"] == i["coluna"] and not x["total"] and x is not i and not x["incompleto"]] if i["total"] else []
    if len(partes) > 1:
        partes.sort(key=lambda x: x["d"] * (1 if i["d"] > 0 else -1), reverse=True)
        b.slide("Onde a mudança aconteceu", tabela_ind(partes[:8]), "Os itens que mais puxaram no mesmo sentido vêm primeiro.")
    if not quer_bom:
        ds = [y - x for x, y in zip(i["ys"], i["ys"][1:]) if x is not None and y is not None][-6:]
        med = statistics.median(ds)
        if med and (med > 0) != (i["sentido"] > 0):
            f = i["ys"][-1] + 3 * med
            if f >= 0 and (i["formato"] != "percentual" or f <= 1):
                b.slide("Aonde este ritmo leva", f'<div class="num">{e_(P.fmt(f, i["formato"]))}</div><p>Em três períodos, se a variação mediana dos últimos {len(ds)} se repetir ({e_(P.fmt_delta(med, i["formato"]))} por período).</p><p class="m">É uma conta simples, não uma previsão.</p>')
    outros = sorted([x for x in inds if x["favor"] is (not quer_bom) and x is not i], key=peso, reverse=True)[:6]
    b.slide("O outro lado", tabela_ind(outros) if outros else "<p>Nenhum outro indicador do painel foi no sentido contrário no último período.</p>",
            "O que piorou no mesmo período." if quer_bom else "O que melhorou no mesmo período.")
    b.slide("O que pedimos", "<ul>" + "".join(f"<li>{x}</li>" for x in (
        ("Confirmar com a área o que causou a melhora.", "Manter o que funcionou e dizer quem cuida.", "Conferir de novo no próximo período antes de tratar como tendência.") if quer_bom else
        ("Confirmar com a área a causa da piora.", "Definir a ação, quem responde e o prazo.", "Combinar o valor que aciona a próxima medida."))) + "</ul>")
    fontes(b)


MONTAR = {"executiva": executiva, "mista": mista, "tecnica": tecnica, "acompanhamento": acompanhamento,
          "conquista": lambda b, inds, **o: caso(b, inds, True, **o), "alerta": lambda b, inds, **o: caso(b, inds, False, **o)}


def sem_erro(spec, dados) -> None:
    """A mesma trava para sugerir e para montar: número de painel com erro não vira conselho nem slide."""
    erros = [a for a in P.checar(spec, dados) if a["nivel"] == "erro"]
    if erros:
        raise Recusa("A06", "; ".join(f"{a['codigo']} {a['onde']}: {a['texto']}{' · ' + a['detalhe'] if a['detalhe'] else ''}" for a in erros[:3]))


def candidatos(spec, dados) -> list[dict]:
    """Os indicadores que a pessoa pode escolher, do mais ao menos importante. Quem sugere passa sempre por aqui."""
    sem_erro(spec, dados)
    return sorted(indicadores(spec, dados), key=peso, reverse=True)


def montar(spec, dados, modelo, op=None) -> str:
    sem_erro(spec, dados)
    op = dict(op or {})
    d = op.pop("direcao", None)
    inds = indicadores(spec, dados, {op["indicador"]: d} if d and op.get("indicador") else None)
    b = Baralho(spec, dados)
    b.inds = inds
    MONTAR[modelo](b, inds, **op)
    return b.html(modelo, f"{spec['titulo']} · {MODELOS[modelo][0]}")


def indice(spec, feitos) -> str:
    p = marca.M["painel"]
    return (f'<!DOCTYPE html>\n<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Apresentações · {e_(spec["titulo"])}</title>'
            f'<style>body{{font:17px/1.5 system-ui,sans-serif;max-width:760px;margin:40px auto;padding:0 16px;color:{p["texto"]["light"]};background:{p["fundo"]["light"]}}}li{{margin:14px 0}}</style></head>'
            f'<body><h1>{e_(spec["titulo"])}</h1><p>Os mesmos números em apresentações diferentes. Use as setas do teclado; para PDF, imprima.</p><ul>'
            + "".join(f'<li><a href="{m}.html"><b>{MODELOS[m][0]}</b></a><br>{MODELOS[m][1]}</li>' for m in MODELOS if m in feitos) + "</ul></body></html>\n")


# ---------- comandos ----------

def gerar(pasta: pathlib.Path, modelo=None, op=None) -> dict:
    """Sem modelo, gera todos; conquista ou alerta que o dado não sustenta fica de fora, com o motivo."""
    spec, dados = P.ler(pasta)
    if dados is None:
        sys.exit("falta o dados.json")
    dest = pasta / "apresentacoes"
    arq = dest / "escolha.json"
    esc = json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}
    fora = {}
    for m in [modelo] if modelo else list(MODELOS):
        o = op if m in ("conquista", "alerta") else {}
        try:
            h = montar(spec, dados, m, o)
        except Recusa as e:
            if modelo:
                raise
            fora[m] = str(e)
            esc.pop(m, None)
            (dest / f"{m}.html").unlink(missing_ok=True)
            continue
        dest.mkdir(exist_ok=True)
        (dest / f"{m}.html").write_text(h, encoding="utf-8")
        esc[m] = o or {}
    arq.write_text(json.dumps(esc, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (dest / "index.html").write_text(indice(spec, esc), encoding="utf-8")
    return fora


def conferir(pasta: pathlib.Path) -> list[str]:
    spec, dados = P.ler(pasta)
    dest, ruins = pasta / "apresentacoes", []
    esc = json.loads((dest / "escolha.json").read_text(encoding="utf-8")) if (dest / "escolha.json").exists() else {}
    if not esc:
        return ["nenhuma apresentação gerada nesta pasta"]
    for m, o in esc.items():
        try:
            if (dest / f"{m}.html").read_text(encoding="utf-8") != montar(spec, dados, m, o):
                ruins.append(f"{m}: diferente do que o dados.json gera")
        except (Recusa, OSError) as e:
            ruins.append(f"{m}: {e}")
    idx = dest / "index.html"
    if not idx.exists():
        ruins.append("index.html: não existe")
    elif idx.read_text(encoding="utf-8") != indice(spec, esc):
        ruins.append("index.html: diferente do que o escolha.json gera")
    ruins += P.dado_mexido(dados)
    return ruins + [f"{a.name}: fora do escolha.json" for a in dest.glob("*.html") if a.stem not in esc and a.stem != "index"]


def sugerir(pasta: pathlib.Path) -> str:
    inds = candidatos(*P.ler(pasta))
    r = [f"{i['id']}: {i['nome']}: {mov(i)}{'' if i['incompleto'] else f' frente a {ref(i)}'} · {juizo(i)} · {padrao(i)}" for i in inds]
    for m, favor in (("conquista", True), ("alerta", False)):
        s = sugestao(inds, favor)
        r.append(f"SUGESTAO {m}: {s['id'] if s else 'nenhum indicador nesta situação'}")
    return "\n".join(r + ["PERGUNTA: qual indicador você quer defender ou alertar, e existe uma meta com fonte?"])


def opcoes(a: list[str]):
    pos, op, k = [], {}, 0
    nomes = {"--indicador": "indicador", "--meta": "meta", "--fonte-meta": "fonte_meta", "--direcao": "direcao", "--mensagem": "mensagem"}
    while k < len(a):
        if a[k] in nomes:
            if k + 1 >= len(a):
                sys.exit(f"falta o valor de {a[k]}")
            op[nomes[a[k]]] = a[k + 1]
            k += 2
        elif a[k].startswith("--"):
            sys.exit(f"opção desconhecida: {a[k]}")
        else:
            pos.append(a[k])
            k += 1
    if "meta" in op:
        try:
            op["meta"] = float(op["meta"])
        except ValueError:
            sys.exit("--meta pede um número com ponto decimal, sem separador de milhar (percentual: 0.3)")
    if "direcao" in op:
        if op["direcao"] not in ("subir", "descer") or "indicador" not in op:
            sys.exit("--direcao pede subir ou descer, junto com --indicador")
        op["direcao"] = 1 if op["direcao"] == "subir" else -1
    return pos, op


def testar() -> bool:
    spec, dados = P.ler(P.EXEMPLO)
    casos = []

    def recusa(cod, modelo, op=None, s=spec, d=dados):
        try:
            montar(s, d, modelo, op)
        except Recusa as e:
            return e.codigo == cod
        return False

    def com(ys):
        d = json.loads(json.dumps(dados))
        for l, y in zip(d["datasets"]["ds_evolucao"]["linhas"], ys):
            l[1] = y
        return d
    sobe, cai = com([100 + k for k in range(12)]), com([200 - k for k in range(12)])
    salto = com([100, 101, 103, 104, 106, 107, 109, 110, 112, 113, 115, 160])
    alvo = {"indicador": "saldo_em_aberto"}
    ind = lambda d, i="saldo_em_aberto": next(x for x in indicadores(spec, d) if x["id"] == i)      # noqa: E731
    casos += [
        ("salto da série é fora do padrão", ind(salto)["fora"]),
        ("variação de sempre não é fora do padrão", not ind(com([100, 101, 103, 104, 106, 107, 109, 110, 112, 113, 115, 116]))["fora"]),
        ("pouco histórico não é avaliado, nem dito normal", fora_do_padrao([1, 2, 3, 50]) == (None, False) and padrao({"incompleto": False, "fora": False, "z": None}) == "pouco histórico"),
        ("saldo que cai melhora; saldo que sobe piora", (ind(cai)["favor"], ind(sobe)["favor"]) == (True, False)),
        ("saldo não se soma entre faixas; valor recuperado, sim", not any(i["total"] and i["dataset"] == "ds_faixa" for i in indicadores(spec, dados))
         and abs(ind(dados, "valor_recuperado")["ys"][-1] - sum(l[2] for l in dados["datasets"]["ds_recuperacao"]["linhas"][-4:])) < 0.01),
        ("safra não vira série no tempo", not any(i["dataset"] == "ds_safra" for i in indicadores(spec, dados))),
        ("A01: conquista de indicador que piorou é recusada", recusa("A01", "conquista", alvo, d=sobe)),
        ("A01: alerta de indicador que melhorou é recusado", recusa("A01", "alerta", alvo, d=cai)),
        ("A01: meta não batida não vira conquista, mesmo melhorando", recusa("A01", "conquista", {**alvo, "meta": 150.0, "fonte_meta": "plano"}, d=cai)),
        ("meta de saldo se bate ficando abaixo", "Meta batida" in montar(spec, cai, "conquista", {**alvo, "meta": 195.0, "fonte_meta": "plano"})),
        ("A02: meta sem fonte é recusada", recusa("A02", "conquista", {**alvo, "meta": 195.0}, d=cai)),
        ("A03: número na mensagem é recusado", recusa("A03", "conquista", {**alvo, "mensagem": "economia de 30 milhões"}, d=cai)),
        ("A04: indicador que não existe é recusado", recusa("A04", "alerta", {"indicador": "lucro"})),
        ("A06: painel com erro não vira apresentação", recusa("A06", "executiva", s={**spec, "titulo": "Alta de 30"})),
        ("a conquista mostra o outro lado", "O outro lado" in montar(spec, cai, "conquista", alvo)),
        ("o alerta diz que a conta não é previsão", "não uma previsão" in montar(spec, sobe, "alerta", alvo)),
        ("a mensagem sai como fala da pessoa, com escape", "&lt;b&gt;régua nova" in (h := montar(spec, cai, "conquista", {**alvo, "mensagem": "<b>régua nova"})) and "não a causa" in h),
        ("o eixo que não começa em zero é avisado", "não começa em zero" in montar(spec, cai, "conquista", alvo) and not eixo([1, 100])),
        ("a frase mantém o R$", "(R$ " in montar(spec, cai, "conquista", alvo) and "(r$" not in montar(spec, cai, "conquista", alvo)),
        ("percentual varia em p.p.", "p.p." in mov(ind(dados, "pct_saldo_acima_60_dias"))),
    ]
    # revisão de 22/12: total com parte ausente não é o total
    def sem(meses, valor=None, linha=False, forma="boleto"):
        d = json.loads(json.dumps(dados))
        ds = d["datasets"]["ds_recuperacao"]
        for l in [l for l in ds["linhas"] if l[0] in meses and l[1] == forma]:
            if linha:
                ds["linhas"].remove(l)
            else:
                l[2] = valor
        return d
    rec = {"indicador": "valor_recuperado"}
    dup = json.loads(json.dumps(dados))
    ls = dup["datasets"]["ds_recuperacao"]["linhas"]
    ls.append(list(next(l for l in ls if l[:2] == ["2026-12", "boleto"])))
    casos.append(("linha repetida não vira apresentação, em nenhum modelo (23/12)", all(recusa("A06", m, rec if m in ("conquista", "alerta") else None, d=dup) for m in MODELOS)))
    sai = lambda m, d, op=None: montar(spec, d, m, op)      # noqa: E731

    def firme(f):
        try:
            return bool(f())
        except (TypeError, IndexError, StopIteration, KeyError):
            return False
    ult, pen, ini = sem(["2026-12"]), sem(["2026-11"]), sem(["2026-07"])
    casos += [
        ("com tudo presente, a queda segue em 9,2%", "com queda de 9,2%" in sai("alerta", dados, rec)),
        ("A07: parte sem valor no último período recusa alerta e conquista do total", firme(lambda: recusa("A07", "alerta", rec, d=ult) and recusa("A07", "conquista", rec, d=ult))),
        ("A07: linha que não veio vale como parte ausente", firme(lambda: recusa("A07", "alerta", rec, d=sem(["2026-12"], linha=True)))),
        ("A07: período anterior incompleto também não compara", firme(lambda: recusa("A07", "conquista", rec, d=pen))),
        ("A07: o próprio item sem valor não usa o mês anterior como último", firme(lambda: recusa("A07", "alerta", {"indicador": "valor_recuperado@boleto"}, d=ult))),
        ("A07: vale também com meta", firme(lambda: recusa("A07", "alerta", {**rec, "meta": 9e6, "fonte_meta": "plano"}, d=ult))),
        ("zero de verdade é valor, e entra na soma", firme(lambda: not ind(sem(["2026-12"], 0), "valor_recuperado")["incompleto"])),
        ("buraco antigo não impede a comparação, e o slide avisa", firme(lambda: "com queda de 9,2%" in (h := sai("alerta", ini, rec)) and "boleto em jul/2026" in h and "Desde ago/2026" in h)),
        ("buraco no meio não vira variação de dois meses no fora do padrão", firme(lambda: fora_do_padrao([100, 101, 103, 106, None, 160, 162, 166]) == (None, False))),
        ("total incompleto não é sugerido, e o sugerir diz o que falta", firme(lambda: all((sugestao(indicadores(spec, ult), f) or {}).get("id") != "valor_recuperado" for f in (True, False))
         and ind(ult, "valor_recuperado")["incompleto"] and "falta boleto em dez/2026" in mov(ind(ult, "valor_recuperado")))),
        ("executiva e mista avisam o que ficou incompleto", firme(lambda: all("Fora desta escolha, por dado incompleto: Valor recuperado (falta boleto em dez/2026)" in sai(m, ult) for m in ("executiva", "mista")))),
        ("cartão que soma com valor ausente não mostra o total", firme(lambda: "R$ 29" not in (h := sai("executiva", ult)) and "Incompleto" in h)),
        ("cartão que soma com linha ausente também não", firme(lambda: "Incompleto" in sai("executiva", sem(["2026-12"], linha=True)))),
        ("o gráfico por item avisa o pedaço que falta", firme(lambda: "Sem valor: boleto em dez/2026" in sai("tecnica", ult))),
        ("acompanhamento mostra o total como incompleto", firme(lambda: "incompleto" in sai("acompanhamento", ult) and "falta boleto em dez/2026" in sai("acompanhamento", ult))),
        ("sem nada faltando, nenhum aviso aparece", all("falta boleto" not in sai(m, dados) and "Sem valor:" not in sai(m, dados) for m in ("executiva", "mista", "tecnica", "acompanhamento"))),
    ]
    dire, DIRECAO_ = DIRECAO.pop("saldo_em_aberto"), DIRECAO
    casos.append(("A05: sem saber o que é bom, recusa em vez de adivinhar", recusa("A05", "conquista", alvo, d=cai)))
    casos.append(("--direcao resolve o que o projeto não sabe", "melhora, com queda" in montar(spec, cai, "conquista", {**alvo, "direcao": -1})))
    DIRECAO_["saldo_em_aberto"] = dire
    with tempfile.TemporaryDirectory() as t:
        p = pathlib.Path(t)
        for n in ("painel.yml", "dados.json"):
            (p / n).write_text((P.EXEMPLO / n).read_text(encoding="utf-8"), encoding="utf-8")
        fora = gerar(p)
        hs = {a.stem: a.read_text(encoding="utf-8") for a in (p / "apresentacoes").glob("*.html")}
        casos.append(("gera os seis modelos e o índice", not fora and set(hs) == {*MODELOS, "index"}))
        casos.append(("autocontido, e fictício marcado em todo slide", all(not re.search(r'(src|href)="https?:|@import|<link ', h) for h in hs.values())
                      and all(h.count('class="fic"') == h.count('<section') for m, h in hs.items() if m != "index")))
        casos.append(("conferir passa no que acabou de sair", conferir(p) == []))
        d = json.loads(json.dumps(dados))
        d["datasets"]["ds_recuperacao"]["hash"] = "0" * 16
        (p / "dados.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        gerar(p)
        casos.append(("conferir pega dado mudado depois da consulta", any("hash das linhas" in x for x in conferir(p))))
        (p / "dados.json").write_text((P.EXEMPLO / "dados.json").read_text(encoding="utf-8"), encoding="utf-8")
        gerar(p)
        idx = p / "apresentacoes" / "index.html"
        certo = idx.read_text(encoding="utf-8")
        idx.write_text(certo.replace("alerta.html", "inexistente.html"), encoding="utf-8")
        casos.append(("conferir pega índice com link quebrado", any("index" in x for x in conferir(p))))
        idx.unlink()
        casos.append(("conferir pega índice ausente", any("index" in x for x in conferir(p))))
        idx.write_text(certo, encoding="utf-8")
        a = p / "apresentacoes" / "executiva.html"
        a.write_text(hs["executiva"].replace("R$ ", "R$ 9", 1), encoding="utf-8")
        casos.append(("conferir pega número adulterado", any("executiva" in x for x in conferir(p))))
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                main(["conferir", str(p)])
                cod = 0
            except SystemExit as e:
                cod = e.code
        casos.append(("o comando conferir sai com erro", cod == 1))
        certo = sugerir(p)
        (p / "dados.json").write_text(json.dumps(dup, ensure_ascii=False), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()) as dito:
            try:
                main(["sugerir", str(p)])
                fim = ""
            except SystemExit as e:
                fim = str(e.code)
        casos.append(("linha repetida: o sugerir sai com erro, diz a linha e não indica nada (23/12)", "A06" in fim and "2026-12 · boleto" in fim and not dito.getvalue()))
        casos.append(("dado certo: o sugerir mostra a queda e não a indica como conquista", "valor_recuperado: Valor recuperado: queda de 9,2%" in certo and "SUGESTAO conquista: valor_recuperado" not in certo))
    casos.append(("exemplo do Git em dia", conferir(P.EXEMPLO) == []))
    ruins = 0
    for nome, ok in casos:
        print(f"{'ok   ' if ok else 'FALHA'} {nome}")
        ruins += not ok
    print(f"{len(casos) - ruins}/{len(casos)} testes passaram")
    return not ruins


def main(a=None):
    a, op = opcoes(sys.argv[1:] if a is None else a)
    cmd, pasta = a[0] if a else "", pathlib.Path(a[1]) if len(a) > 1 else None
    if cmd == "testar":
        sys.exit(0 if testar() else 1)
    if cmd == "exemplo":
        cmd, pasta = "gerar", P.EXEMPLO
    if cmd == "sugerir" and pasta:
        try:
            return print(sugerir(pasta))
        except Recusa as e:
            sys.exit(f"sem sugestão: {e}")
    if cmd == "conferir" and pasta:
        ruins = conferir(pasta)
        print("\n".join(ruins) or "conferência ok: cada apresentação é a que o dados.json gera")
        sys.exit(1 if ruins else 0)
    if cmd == "gerar" and pasta:
        modelo = a[2] if len(a) > 2 else None
        if modelo and modelo not in MODELOS:
            sys.exit(f"modelo desconhecido: {modelo}; use {', '.join(MODELOS)}")
        try:
            fora = gerar(pasta, modelo, op)
        except Recusa as e:
            sys.exit(str(e))
        for m, por in fora.items():
            print(f"fora: {m} · {por}")
        return print(f"{pasta / 'apresentacoes' / 'index.html'} gerado")
    sys.exit(__doc__)


if __name__ == "__main__":
    main()

"""Galeria de modelos de relatório: o mesmo pedido e os mesmos números em modelos animados, para a pessoa escolher.

Cada modelo se monta sozinho a partir do painel.yml e do dados.json, sem consulta nova. As contas são feitas aqui; a página só desenha
(Apache ECharts, embutido no arquivo). Modelo sem o dado de que precisa aparece apagado, dizendo o que falta.

Uso: python3 paineis_html/galeria.py gerar <pasta>              # escreve <pasta>/galeria.html
     python3 paineis_html/galeria.py sugerir <pasta> "<pedido>"  # que modelo combina com o pedido, em JSON
     python3 paineis_html/galeria.py conferir <pasta>            # o HTML é o que o dados.json de agora gera
     python3 paineis_html/galeria.py exemplo | testar
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
import sys
import unicodedata

AQUI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent / "governanca")]
import painel_html as P  # noqa: E402

WEB = AQUI / "galeria_web"
ECHARTS = {"versao": "6.1.0", "sha256": "b66b25aeb4df84e33199dc21694014d336d222cbd9deb0e5a7c14bd6aa0d0fd0"}      # pacote echarts do npm, licença Apache-2.0
MES = re.compile(r"^\d{4}-\d{2}(-\d{2})?")
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()


def periodo(v) -> str:
    v = str(v)
    return f"{MESES[int(v[5:7]) - 1]}/{v[2:4]}" if MES.match(v) and 1 <= int(v[5:7]) <= 12 else v


def _y(w):
    y = w.get("y")
    return (y[0] if len(y) == 1 else None) if isinstance(y, list) else y


def _rotulo(w, c):
    return (w.get("rotulos") or {}).get(c) or w.get("rotulo") or c.replace("_", " ")


def _dias(nome: str):
    """A posição de uma faixa de atraso: “1 a 30 dias” → 1; “acima de 180 dias” → 180,5. None quando não é faixa."""
    m = re.search(r"\d+", nome)
    if not m or "dia" not in nome.lower():
        return None
    return int(m.group()) + (0.5 if re.search(r"acima|mais de|>", nome.lower()) else 0)


# ---------- o que o pedido traz ----------

def cartoes(spec, dados) -> list[dict]:
    fic, out = P.fichas(), []
    for _, w in P.widgets(spec):
        if w["tipo"] != "kpi":
            continue
        ds, f = dados["datasets"][w["dataset"]], w.get("formato", "numero")
        v, ant = P.valor_kpi(w, ds)
        hist = [x[w["coluna"]] for x in P.linhas_dict(ds)] if w.get("agregacao", "ultimo") == "ultimo" else []
        d = None if v is None or ant is None else v - ant
        out.append({"titulo": w.get("titulo") or fic.get(w.get("kpi"), {}).get("nome", w["coluna"]), "valor": v, "formato": f, "texto": "Incompleto" if v is None else P.fmt(v, f), "aviso": P.aviso_kpi(w, ds), "historia": hist,
                    "delta": None if d is None else {"valor": d, "texto": P.fmt_delta(abs(d), f), "frente": w.get("rotulo_comparacao", "frente ao período anterior")}})
    return out


def tendencia(spec, dados):
    for _, w in P.widgets(spec):
        y = _y(w)
        if w["tipo"] in ("linha", "tendencia") and y and not w.get("serie"):
            ls = P.linhas_dict(dados["datasets"][w["dataset"]])
            if sum(x[y] is not None for x in ls) >= 3:
                return {"titulo": w.get("titulo") or _rotulo(w, y), "nome": _rotulo(w, y), "formato": w.get("formato", "numero"), "x": [periodo(x[w["x"]]) for x in ls], "y": [x[y] for x in ls]}
    return None


def composicoes(spec, dados) -> list[dict]:
    """Um valor que se soma, aberto por item em cada período. Percentual fica de fora: partes de percentual não se somam."""
    out = []
    for _, w in P.widgets(spec):
        y = _y(w)
        if w["tipo"] not in ("barra", "linha", "multiplos", "calor") or not y or not w.get("serie") or w.get("formato") in ("percentual", None):
            continue
        ls = P.linhas_dict(dados["datasets"][w["dataset"]])
        if not ls or not all(MES.match(str(x[w["x"]])) for x in ls):
            continue
        xs, itens = sorted({str(x[w["x"]]) for x in ls}), list(dict.fromkeys(str(x[w["serie"]]) for x in ls))
        pos = [_dias(i) for i in itens]
        faixas = all(p is not None for p in pos)
        if faixas:
            itens = [i for _, i in sorted(zip(pos, itens))]
        val = {(str(x[w["x"]]), str(x[w["serie"]])): x[y] for x in ls}
        m = [[val.get((x, i)) for x in xs] for i in itens]
        somas = [None if any(v is None for v in c) else sum(c) for c in zip(*m)]
        partes = [[None if v is None or not somas[k] else v / somas[k] for k, v in enumerate(l)] for l in m]
        out.append({"titulo": w.get("titulo") or _rotulo(w, y), "nome": _rotulo(w, y), "coluna": y, "fim": xs[-1], "formato": w["formato"], "faixas": faixas, "x": [periodo(x) for x in xs], "itens": itens, "valores": m, "somas": somas, "partes": partes,
                    "variacao": [None if len(xs) < 2 or None in l[-2:] else l[-1] - l[-2] for l in m]})
    return out


def grupos(spec, dados):
    """A tabela que diz onde está o valor: um nome, um valor que se soma e, se houver, uma quantidade."""
    for _, w in P.widgets(spec):
        if w["tipo"] == "tabela":
            cs = [c for c in w.get("colunas", []) if isinstance(c, dict)]
            de = lambda f: [c for c in cs if c.get("formato") == f]      # noqa: E731
            nome, soma, qtd = de("texto"), de("moeda"), de("quantidade")
            if len(nome) != 1 or not (soma or qtd):
                continue
            v, q = (soma or qtd)[0], (qtd[0] if soma and qtd else None)
            ls = [x for x in P.linhas_dict(dados["datasets"][w["dataset"]])]
            bons = sorted((x for x in ls if x[v["coluna"]] is not None and x[v["coluna"]] > 0), key=lambda x: -x[v["coluna"]])
            if len(bons) < 3:
                continue
            total, ac, linhas = sum(x[v["coluna"]] for x in bons), 0, []
            for x in bons:
                ac += x[v["coluna"]]
                qv = x[q["coluna"]] if q else None
                linhas.append({"nome": str(x[nome[0]["coluna"]]), "valor": x[v["coluna"]], "parte": x[v["coluna"]] / total, "acumulado": ac / total, "quantidade": qv, "medio": x[v["coluna"]] / qv if qv else None})
            return {"titulo": w.get("titulo") or "", "quem": nome[0].get("rotulo", nome[0]["coluna"]), "nome": v.get("rotulo", v["coluna"]), "formato": v["formato"], "quantidade": q and q.get("rotulo", q["coluna"]), "linhas": linhas, "fora": len(ls) - len(bons)}
    return None


def nao_fecha(spec, dados, c) -> list[str]:
    """O mesmo valor, no mesmo mês, tem de ser igual no cartão e na soma das partes. Diferença acima de meio por cento vira aviso na tela."""
    for _, w in P.widgets(spec):
        if c and w["tipo"] == "kpi" and w["coluna"] == c["coluna"] and w.get("agregacao", "ultimo") == "ultimo" and c["somas"][-1]:
            ls = P.linhas_dict(dados["datasets"][w["dataset"]])
            v = ls[-1][w["coluna"]]
            if v is not None and any(str(x) == c["fim"] for x in ls[-1].values()) and abs(v - c["somas"][-1]) > abs(v) * 0.005:
                return [f"⚠ Os números não fecham em {c['x'][-1]}: o cartão diz {P.fmt(v, c['formato'])}, e “{c['titulo']}” soma {P.fmt(c['somas'][-1], c['formato'])}."]
    return []


# ---------- os modelos ----------

def _sobe(d, sobe="subiu", cai="caiu"):
    return sobe if d > 0 else cai


def m_executivo(spec, dados):
    ks, t = cartoes(spec, dados), tendencia(spec, dados)
    falta = [x for x, tem in (("um cartão de indicador", ks), ("uma linha com três períodos ou mais", t)) if not tem]
    if falta:
        return None, falta
    cs, frases, k = composicoes(spec, dados), [], ks[0]
    if d := k["delta"]:
        frases.append(f"{k['titulo']}: {k['texto']}. " + (f"{_sobe(d['valor']).capitalize()} {d['texto']} {d['frente']}." if d["valor"] else f"Sem mudança {d['frente']}."))
    else:
        frases.append(f"{k['titulo']}: {k['texto']}.")
    c = cs[0] if cs else None
    if c and (vs := [(v, i) for v, i in zip(c["variacao"], c["itens"]) if v]):
        v, i = max(vs, key=lambda a: abs(a[0]))
        frases.append(f"Em {c['x'][-1]}, a maior mudança veio de “{i}”: {_sobe(v)} {P.fmt(abs(v), c['formato'])} frente a {c['x'][-2]}.")
    return {"cartoes": ks, "tendencia": t, "composicao": c, "frases": frases + nao_fecha(spec, dados, c)}, []


def m_atraso(spec, dados):
    c = next((c for c in composicoes(spec, dados) if c["faixas"] and len(c["x"]) >= 2), None)
    if not c:
        return None, ["um valor por faixa de atraso, em dias, em dois meses ou mais"]
    frases, a, b = [], [l[0] for l in c["partes"]], [l[-1] for l in c["partes"]]
    if None not in a + b:
        i = max(range(len(b)), key=lambda k: b[k])
        frases.append(f"Em {c['x'][-1]}, a faixa com mais saldo é “{c['itens'][i]}”, com {P.fmt(b[i], 'percentual')} do total.")
        j = max(range(len(b)), key=lambda k: b[k] - a[k])
        if b[j] > a[j]:
            frases.append(f"Desde {c['x'][0]}, a que mais ganhou espaço foi “{c['itens'][j]}”: {P.fmt_delta(b[j] - a[j], 'percentual')} a mais.")
    else:
        frases.append("Falta o valor de alguma faixa em pelo menos um mês: a parte de cada uma não é calculada nesse mês.")
    return {"composicao": c, "frases": frases + nao_fecha(spec, dados, c)}, []


def m_fila(spec, dados):
    g = grupos(spec, dados)
    if not g:
        return None, ["uma tabela com um nome e um valor que se soma, com três linhas ou mais"]
    n = next(i for i, x in enumerate(g["linhas"], 1) if x["acumulado"] >= 0.5)
    quem = [f"“{x['nome']}”" for x in g["linhas"][:n]]
    frases = [f"Comece por {quem[0] if n == 1 else ', '.join(quem[:-1]) + ' e ' + quem[-1]}: {P.fmt(g['linhas'][n - 1]['acumulado'], 'percentual')} do total está aí."] if n <= 4 else [f"O valor está espalhado: a metade só se junta em {n} grupos."]
    if g["fora"]:
        frases.append(f"{g['fora']} linha(s) sem valor positivo ficaram fora da ordem.")
    return {"grupos": g, "frases": frases}, []


MODELOS = {      # nome: (função, título, prateleira, para quem, o que mostra, palavras do pedido)
    "executivo": (m_executivo, "Resumo executivo", "Executiva", "diretoria", "O número principal, a tendência e de onde veio a mudança do mês.",
                  "resumo executiv diretor gestor presiden visao geral tendencia evolucao subindo caindo mes comparar meta indicador kpi"),
    "atraso": (m_atraso, "Inadimplência por atraso", "Seguros", "produto e cobrança", "Um filme mês a mês: quanto do saldo está em cada faixa de atraso.",
               "atraso inadimpl faixa aging vencid dias composicao envelhec cobranca pendencia seguro risco"),
    "fila": (m_fila, "Fila de prioridade", "Operacional", "quem age no dia a dia", "Por onde começar: os grupos em ordem de valor, com o quanto cada um pesa.",
             "fila prioridad operac onde comecar ranking produto quadro lista maior acao agir equipe time dia a dia pareto concentr"),
}
PADRAO = "executivo"


def palavras(texto: str) -> list[str]:
    t = "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")
    return [p for p in re.findall(r"[a-z]+", t) if len(p) >= 3]


def ordem(pedido: str, disponiveis: list[str]) -> list[dict]:
    """Os modelos que o dado permite, do que mais combina com o pedido para o que menos combina. Sem palavra conhecida, vale a ordem do catálogo."""
    ps = palavras(pedido)
    out = [{"modelo": n, "por": sorted({p for p in ps for r in palavras(MODELOS[n][5]) if p.startswith(r)})} for n in MODELOS if n in disponiveis]
    return sorted(out, key=lambda x: -len(x["por"]))


def montar(spec: dict, dados: dict) -> dict:
    ms = {}
    for n, (f, titulo, prateleira, quem, oque, voc) in MODELOS.items():
        r, falta = f(spec, dados)
        ms[n] = {"titulo": titulo, "prateleira": prateleira, "quem": quem, "oque": oque, "palavras": palavras(voc), "falta": falta, "dados": r}
    return {"titulo": spec["titulo"], "pedido": spec.get("pedido", ""), "ficticio": bool(dados.get("ficticio")), "gerado_em": dados.get("gerado_em", "—"), "modelos": ms}


# ---------- a página ----------

def _mistura(a: str, b: str, t: float) -> str:
    return "#" + "".join(f"{round(int(a[k:k + 2], 16) * (1 - t) + int(b[k:k + 2], 16) * t):02x}" for k in (1, 3, 5))


def cores() -> dict:
    """Tudo de docs/marca/marca.json. As faixas são uma escala só, do claro ao escuro; no fundo escuro, ao contrário."""
    m, p = P.marca.M, P.marca.M["painel"]
    a, b = m["sequencial"]["inicio"], m["sequencial"]["fim"]
    tom = lambda t: {k: p[k][t] for k in ("fundo", "cartao", "texto", "selecao")}      # noqa: E731
    return {"claro": {**tom("light"), "series": m["series"]["claro"], "escala": [_mistura(a, b, 0.2), b]}, "escuro": {**tom("dark"), "series": m["series"]["escuro"], "escala": [_mistura(b, a, 0.25), a]}}


def biblioteca() -> str:
    b = (WEB / "echarts.min.js").read_bytes()
    if hashlib.sha256(b).hexdigest() != ECHARTS["sha256"]:
        raise SystemExit("galeria_web/echarts.min.js não é o arquivo conferido: baixe de novo o pacote echarts " + ECHARTS["versao"] + " do npm")
    return b.decode("utf-8").replace("</script", "<\\/script")


def pagina(spec: dict, dados: dict) -> str:
    erros = [a for a in P.checar(spec, dados) if a["nivel"] == "erro"]
    if erros:
        raise SystemExit("não desenho com erro na especificação: " + "; ".join(f"{a['codigo']} {a['onde']}" for a in erros))
    g, e = montar(spec, dados), P._esc
    if not any(m["dados"] for m in g["modelos"].values()):
        raise SystemExit("nenhum modelo cabe neste pedido: " + "; ".join(f"{m['titulo']} pede {' e '.join(m['falta'])}" for m in g["modelos"].values()))
    fontes = "".join(f"<details><summary><b>{e(n)}</b> · {e(d['fonte'])} · {e(dados['datasets'][n].get('executado_em', '—'))}</summary><pre>{e(d['sql'].strip())}</pre></details>" for n, d in spec["datasets"].items())
    fonte = P.marca.M["tipografia"]
    return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:">
<meta name="gerador" content="paineis_html/galeria.py"><meta name="hash-dados" content="{P.hash_dados(dados)}">
<title>Galeria · {e(spec['titulo'])}</title><style>:root{{--corpo:"{fonte['corpo']}";--titulo:"{fonte['titulo']}"}}
{(WEB / 'galeria.css').read_text(encoding='utf-8')}</style></head><body>
<header id="topo"><button id="voltar" type="button" hidden>← Galeria</button><h1>{e(spec['titulo'])}</h1>{'<span class="ficticio">Dados fictícios</span>' if g['ficticio'] else ''}<button id="tema" type="button">Claro</button></header>
<main id="tela"></main>
<footer><details><summary>De onde vem cada número</summary>{fontes}</details><p>Dados de {e(g['gerado_em'])}. Gráficos: Apache ECharts {ECHARTS['versao']}, licença Apache 2.0. Cores de docs/marca/marca.json.</p></footer>
{P._json_script('galeria', g)}
{P._json_script('cores', cores())}
<script>{biblioteca()}</script>
<script>{(WEB / 'galeria.js').read_text(encoding='utf-8')}</script></body></html>
"""


def gerar(pasta: pathlib.Path) -> pathlib.Path:
    spec, dados = P.ler(pasta)
    if dados is None:
        raise SystemExit(f"{pasta}: falta o dados.json (rode painel_html.py consultar antes)")
    arq = pasta / "galeria.html"
    arq.write_text(pagina(spec, dados), encoding="utf-8")
    return arq


def conferir(pasta: pathlib.Path) -> list[str]:
    spec, dados = P.ler(pasta)
    arq = pasta / "galeria.html"
    if not arq.exists():
        return ["falta a galeria.html"]
    return P.dado_mexido(dados) + ([] if arq.read_text(encoding="utf-8") == pagina(spec, dados) else ["a galeria.html não é a que o painel.yml e o dados.json de agora geram: gere de novo"])


def main(a=None) -> int:
    a = sys.argv[1:] if a is None else a
    if a[:1] == ["testar"]:
        import testes_galeria
        return testes_galeria.rodar()
    if a[:1] == ["exemplo"]:
        print(f"{gerar(P.EXEMPLO).relative_to(P.RAIZ)} gerado")
        return 0
    if len(a) == 2 and a[0] == "gerar":
        print(f"{gerar(pathlib.Path(a[1]))} gerado")
        return 0
    if len(a) == 2 and a[0] == "conferir":
        ruins = conferir(pathlib.Path(a[1]))
        print("\n".join(ruins) or "conferência ok: a galeria é a do dado de agora")
        return bool(ruins)
    if len(a) == 3 and a[0] == "sugerir":
        spec, dados = P.ler(pathlib.Path(a[1]))
        if dados is None:
            raise SystemExit("falta o dados.json")
        ms = montar(spec, dados)["modelos"]
        print(json.dumps({"ordem": ordem(a[2], [n for n, m in ms.items() if m["dados"]]), "sem_dado": {n: m["falta"] for n, m in ms.items() if not m["dados"]}}, ensure_ascii=False, indent=1))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())

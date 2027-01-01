#!/usr/bin/env python3
"""Painel HTML a partir de um pedido em texto livre: o agente especifica, o warehouse dá os números, o código desenha.

  python3 paineis_html/painel_html.py checar   <pasta>    confere o painel.yml (e o dados.json, se houver)
  python3 paineis_html/painel_html.py desenhar <pasta>    gera <pasta>/painel.html a partir de painel.yml e dados.json
  python3 paineis_html/painel_html.py conferir <pasta>    todo número do HTML vem do dados.json (hash e KPIs refeitos)
  python3 paineis_html/painel_html.py consultar <pasta>   roda o SQL de cada dataset no warehouse (só leitura) e grava
                                                          o dados.json com os agregados, a hora e o hash (H2)
  python3 paineis_html/painel_html.py variantes <pasta>   gera <pasta>/variantes/: o mesmo dado em modelos diferentes
                                                          (executivo, gráficos alternativos, relatório) e uma galeria
  python3 paineis_html/painel_html.py escolher <pasta> <variante>   adota o modelo escolhido como o painel.yml da pasta
  python3 paineis_html/painel_html.py appkit   <pasta>    gera <pasta>/appkit/: o mesmo painel como app React do AppKit,
                                                          com as consultas em config/queries/<dataset>.obo.sql (R1)
  python3 paineis_html/painel_html.py exemplo             (re)gera o exemplo fictício em paineis_html/exemplos/carteira
  python3 paineis_html/painel_html.py testar              casos sem rede (CI)

A pasta de um painel tem:
  painel.yml  a especificação, escrita pelo agente a partir do pedido (título, pedido, datasets com SQL e fonte, páginas
              e widgets). Texto livre da especificação não pode ter número: número só vem do dado (regra H07).
  dados.json  o resultado das consultas, só agregados, com a consulta, a hora e o hash de cada dataset. Na H2 ele vem do
              warehouse; no exemplo, de um gerador fictício marcado como tal.
  painel.html gerado: autocontido (sem rede, sem fonte externa), com as cores de docs/marca/marca.json, dica ao passar o
              mouse, tabela por trás de cada gráfico, modo escuro e a fonte de cada número no rodapé.

Painéis com dado real ficam fora do Git, em specs/.local/paineis/<nome>/ (decisão do dono em 15/12); só o exemplo
fictício vai para o repositório. A skill /painel-html (.agents/skills/painel-html) leva o pedido até aqui.

Desenho e motivos: referencias/fabrica_agentica/PAINEL_HTML.md. Regras H01 a H16 em REGRAS (as de painel AI/BI de
governanca/paineis.py, adaptadas, mais as de KPI semiaditivo, dado pessoal e número escrito pelo modelo).
"""
from __future__ import annotations

import collections
import hashlib
import html
import json
import math
import pathlib
import random
import re
import subprocess
import sys
import tempfile

import yaml

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "docs" / "marca"))
import marca  # noqa: E402
sys.path.insert(0, str(RAIZ / "governanca"))
import padroes_pii  # noqa: E402

FICHAS = RAIZ / "governanca" / "kpis" / "kpis.json"
EXEMPLO = RAIZ / "paineis_html" / "exemplos" / "carteira"
LOCAIS = RAIZ / "specs" / ".local" / "paineis"     # painéis com dado real: fora do Git (.gitignore cobre specs/.local/)
MAX_LINHAS = 2000                                   # agregado de painel; mais que isso é dado linha a linha
SO_LEITURA = re.compile(r"^\s*(--[^\n]*\n\s*)*(SELECT|WITH)\b", re.I)
ESCRITA = re.compile(r"\b(INSERT|UPDATE|DELETE|MERGE|CREATE|DROP|ALTER|TRUNCATE|GRANT|REVOKE|COPY|OPTIMIZE|VACUUM|CALL)\b", re.I)
# formas desenhadas pelo motor.js da migração do Power BI: um desenho só para os dois geradores. Valor: os campos que cada uma pede
FORMAS_MOTOR = {"cascata": ("x", "y"), "calor": ("x", "y", "serie"), "meta": ("x", "y", "meta"), "multiplos": ("x", "y", "serie"), "tendencia": ("x", "y")}
TIPOS = {"kpi", "linha", "barra", "barra_h", "tabela", "texto", *FORMAS_MOTOR}
MOTOR = RAIZ / "powerbi_migracao"
FORMATOS = {"moeda", "quantidade", "percentual", "numero", "texto"}
AGREGACOES = {"ultimo", "soma", "unico"}
MAX_CATEGORIAS = 8
# identificador pessoal não sai do Databricks (R11): nome de coluna e trecho de SQL
# a regra é de governanca/padroes_pii.py, a mesma da migração do Power BI. Aqui `nome` sozinho também não entra.
def pessoais(texto: str, sql=False) -> list[str]:
    """Os nomes que identificam alguém, numa coluna ou num SQL. Marca e quantidade (pct_cpf_invalido) passam."""
    nomes = re.findall(r"[^\W\d]\w*(?:-\w+)?", texto or "") if sql else [texto or ""]
    return [n for n in nomes if re.search(r"\bnome\b", n, re.I) or padroes_pii.identifica_pessoa(n, sozinho=not sql) and not padroes_pii.so_conta(n)]


# número escrito à mão em texto livre: qualquer dígito, salvo ano (19xx/20xx) e nome de coluna/código (com _ ou letra colada)
NUMERO_SOLTO = re.compile(r"(?<![\w.])(?!(?:19|20)\d\d\b)\d[\d.,]*(?![\w])")

REGRAS = {
    "H01": ("erro", "widget aponta para dataset que não existe"),
    "H02": ("erro", "dataset sem linhas"),
    "H03": ("erro", "widget usa coluna que o dataset não devolve"),
    "H04": ("erro", "KPI sem ficha (governanca/kpis/FICHAS.md) e sem motivo em fora_das_fichas"),
    "H05": ("erro", "agregação proibida pela aditividade do KPI (saldo é semiaditivo; razão e contagem distinta não somam)"),
    "H06": ("erro", "identificador pessoal no dataset ou no SQL (só agregados saem do Databricks, R11)"),
    "H07": ("erro", "número escrito em texto livre da especificação (número só vem do dado)"),
    "H08": ("aviso", "mais de 8 categorias na cor"),
    "H09": ("erro", "percentual fora de 0 a 1"),
    "H10": ("erro", "tipo de widget, formato ou agregação desconhecido"),
    "H11": ("erro", "dataset sem fonte ou sem SQL (de onde veio o número)"),
    "H12": ("erro", "dados.json diferente do que o painel.html carrega (hash)"),
    "H13": ("erro", "SQL que não é só leitura (só SELECT ou WITH, um comando, sem escrita)"),
    "H14": ("erro", "dataset com mais linhas que o limite de agregado (MAX_LINHAS)"),
    "H15": ("erro", "forma sem um campo que ela pede (calor e multiplos: serie; meta: meta), ou com mais de um valor"),
    "H16": ("erro", "linha repetida no dataset: o total somaria a mesma parte duas vezes (corrija o SQL, ou declare a chave)"),
}


# ---------- leitura ----------

def ler(pasta: pathlib.Path):
    spec = yaml.safe_load((pasta / "painel.yml").read_text(encoding="utf-8"))
    dados_arq = pasta / "dados.json"
    dados = json.loads(dados_arq.read_text(encoding="utf-8")) if dados_arq.exists() else None
    return spec, dados


def fichas() -> dict:
    return {k["id"]: k for k in json.loads(FICHAS.read_text(encoding="utf-8"))}


def hash_dados(dados: dict) -> str:
    return hashlib.sha256(json.dumps(dados, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def linhas_dict(ds: dict) -> list[dict]:
    return [dict(zip(ds["colunas"], l)) for l in ds["linhas"]]


PERIODO = re.compile(r"^(?:19|20)\d{2}(?:-\d{2}.*)?$")


def no_tempo(ls: list[dict]) -> list[dict]:
    """As linhas do período mais antigo para o mais novo, qualquer que seja o ORDER BY. Sem coluna de período, a ordem do SQL fica.
    O JS do painel e o formato.ts fazem a mesma conta."""
    tempo = next((c for c in ls[0] if all(PERIODO.match(str(l[c])) for l in ls)), None) if ls else None
    return sorted(ls, key=lambda l: str(l[tempo])) if tempo else ls


SOMAVEIS = ("aditivo", "semiaditivo")      # o semiaditivo soma entre itens do mesmo dia, e nunca entre meses


def soma_itens(w: dict, coluna: str, fic: dict, declarado=False) -> bool:
    """Se o valor da coluna se soma entre itens. Vale a ficha do kpi do widget e a da coluna; sem nenhuma, só com `somavel: true`."""
    ks = [fic[i] for i in {w.get("kpi"), coluna} if i in fic]
    return all(k["aditividade"] in SOMAVEIS for k in ks) if ks else declarado is True


def widgets(spec):
    for p in spec.get("paginas", []):
        for w in p.get("widgets", []):
            yield p, w


def colunas_do_widget(w: dict) -> list[str]:
    cols = [w.get(k) for k in ("x", "serie", "categoria", "coluna", "meta")]
    y = w.get("y")
    cols += y if isinstance(y, list) else [y]
    cols += [c["coluna"] if isinstance(c, dict) else c for c in w.get("colunas", [])]
    return [c for c in cols if c]


def hash_linhas(linhas: list) -> str:
    return hashlib.sha256(json.dumps(linhas, ensure_ascii=False).encode()).hexdigest()[:16]


def dado_mexido(dados: dict) -> list[str]:
    """Dataset cujas linhas não são mais as que a consulta gravou."""
    return [f"dataset {n}: hash das linhas não confere com o registrado na consulta"
            for n, ds in dados["datasets"].items() if ds.get("hash") and ds["hash"] != hash_linhas(ds["linhas"])]


def repetidas(spec: dict, nome: str, ds: dict) -> str:
    """O grão de um dataset: a `chave` declarada no painel.yml ou, sem ela, as colunas de texto e as que os widgets usam como eixo
    ou mostram como texto (a versão de uma regra, por exemplo). Devolve o que está errado nele, ou ''."""
    usos = [w for _, w in widgets(spec) if w.get("dataset") == nome]
    if not usos:      # ninguém mostra: o modelo executivo deixa a tabela de fora e guarda o dataset
        return ""
    chave = ((spec.get("datasets") or {}).get(nome) or {}).get("chave")
    if chave:
        chave = [chave] if isinstance(chave, str) else list(chave)
        valores = {c for w in usos for c in [w.get("coluna"), w.get("meta"), *(w["y"] if isinstance(w.get("y"), list) else [w.get("y")])] if c}
        ruins = [str(c) for c in chave if c not in ds["colunas"] or c in valores]
        if ruins:
            return f"chave com coluna que não existe ou que é o valor medido: {', '.join(ruins)}"
    else:
        eixos = {w.get(k) for w in usos for k in ("x", "serie", "categoria")}
        eixos |= {c["coluna"] for w in usos for c in w.get("colunas", []) if isinstance(c, dict) and c.get("formato") == "texto"}
        chave = [c for i, c in enumerate(ds["colunas"]) if c in eixos or any(isinstance(l[i], str) for l in ds["linhas"])]
    pos = [ds["colunas"].index(c) for c in chave]
    vezes = collections.Counter(tuple(l[i] for i in pos) for l in ds["linhas"])
    dup = [k for k, n in vezes.items() if n > 1]
    if not dup:
        return ""
    if not chave:
        return "mais de uma linha, e nenhuma coluna diz o que cada uma é"
    return "; ".join(" · ".join(str(v) for v in k) for k in dup[:3]) + (f" e mais {len(dup) - 3}" if len(dup) > 3 else "") + f" (chave: {', '.join(chave)})"


# ---------- regras ----------

def achado(cod, onde, detalhe=""):
    nivel, texto = REGRAS[cod]
    return {"codigo": cod, "nivel": nivel, "onde": onde, "texto": texto, "detalhe": detalhe}


def checar(spec: dict, dados: dict | None = None, fic: dict | None = None) -> list[dict]:
    fic = fichas() if fic is None else fic
    r = []
    ds_spec = spec.get("datasets", {}) or {}
    solto = not spec.get("sem_fichas")          # no relatório migrado, o nome com número ("acima de 60 dias") veio do Power BI, e não de um modelo
    for campo in ("titulo", "descricao"):
        if solto and spec.get(campo) and NUMERO_SOLTO.search(str(spec[campo])):
            r.append(achado("H07", campo, str(spec[campo])[:80]))
    for nome, d in ds_spec.items():
        if not d.get("fonte") or not d.get("sql"):
            r.append(achado("H11", f"dataset {nome}"))
        sql = d.get("sql", "") or ""
        if sql and (not SO_LEITURA.match(sql) or ESCRITA.search(sql) or ";" in sql.strip().rstrip(";")):
            r.append(achado("H13", f"dataset {nome}"))
        if pessoais(d.get("sql"), sql=True):
            r.append(achado("H06", f"dataset {nome}", pessoais(d["sql"], sql=True)[0]))
    for pag, w in widgets(spec):
        onde = f"{pag.get('nome', '?')} › {w.get('titulo', w.get('tipo', '?'))}"
        for campo in ("titulo", "nota", "texto"):
            if solto and w.get(campo) and NUMERO_SOLTO.search(str(w[campo])):
                r.append(achado("H07", onde, f"{campo}: {str(w[campo])[:60]}"))
        if w.get("tipo") not in TIPOS:
            r.append(achado("H10", onde, f"tipo {w.get('tipo')}"))
            continue
        if w["tipo"] == "texto":
            continue
        if w.get("formato", "numero") not in FORMATOS:
            r.append(achado("H10", onde, f"formato {w.get('formato')}"))
        nome = w.get("dataset")
        if nome not in ds_spec:
            r.append(achado("H01", onde, str(nome)))
            continue
        if w["tipo"] in FORMAS_MOTOR:
            falta = [c for c in FORMAS_MOTOR[w["tipo"]] if not w.get(c)] + (["um y só"] if isinstance(w.get("y"), list) else [])
            if falta:
                r.append(achado("H15", onde, ", ".join(falta)))
                continue
        if w["tipo"] == "cascata" and w.get("formato") != "percentual":       # a cascata mostra o total: só serve para o que se soma
            k = fic.get(w.get("kpi"))
            if not k and not w.get("fora_das_fichas"):
                r.append(achado("H04", onde, f"a cascata soma os itens: diga o kpi ({w.get('kpi')})"))
            if k and k["aditividade"] != "aditivo":
                r.append(achado("H05", onde, f"a cascata soma os itens, e {k['id']} é {k['aditividade']}"))
        for c in [w.get("y")] if w.get("empilhada") and isinstance(w.get("y"), str) else []:      # a pilha mostra o total das partes
            if c in fic and not soma_itens(w, c, fic):
                r.append(achado("H05", onde, f"a pilha soma as partes, e {c} é {fic[c]['aditividade']}"))
        if w["tipo"] == "kpi":
            if w.get("agregacao", "ultimo") not in AGREGACOES:
                r.append(achado("H10", onde, f"agregação {w.get('agregacao')}"))
            k = fic.get(w.get("kpi"))
            if not k and not w.get("fora_das_fichas"):
                r.append(achado("H04", onde, str(w.get("kpi"))))
            if k and w.get("agregacao", "ultimo") == "soma" and k["aditividade"] != "aditivo":
                r.append(achado("H05", onde, f"{k['id']} é {k['aditividade']}"))
        if dados is None:
            continue
        ds = dados.get("datasets", {}).get(nome)
        if not ds or not ds.get("linhas"):
            r.append(achado("H02", f"dataset {nome}"))
            continue
        if len(ds["linhas"]) > MAX_LINHAS:
            r.append(achado("H14", f"dataset {nome}", f"{len(ds['linhas'])} linhas"))
        faltam = [c for c in colunas_do_widget(w) if c not in ds["colunas"]]
        if faltam:
            r.append(achado("H03", onde, ", ".join(faltam)))
            continue
        if w.get("serie") and w["tipo"] not in ("calor", "multiplos"):      # nestas duas, a série não vira cor
            n = len({l[w["serie"]] for l in linhas_dict(ds)})
            if n > MAX_CATEGORIAS:
                r.append(achado("H08", onde, f"{n} categorias em {w['serie']}"))
        if w.get("formato") == "percentual" and not spec.get("sem_fichas"):      # no relatório migrado, o formato já é o do Power BI, e variação cai ou passa de cem
            ys = w.get("y") or w.get("coluna")
            ys = ys if isinstance(ys, list) else [ys]
            fora = [l[c] for l in linhas_dict(ds) for c in ys if isinstance(l.get(c), (int, float)) and not 0 <= l[c] <= 1]
            if fora:
                r.append(achado("H09", onde, f"ex.: {fora[0]}"))
    if dados is not None:
        for nome, ds in dados.get("datasets", {}).items():
            ruins = [c for c in ds.get("colunas", []) if pessoais(c)]
            if ruins:
                r.append(achado("H06", f"dataset {nome}", ", ".join(ruins)))
            rep = repetidas(spec, nome, ds)
            if rep:
                r.append(achado("H16", f"dataset {nome}", rep))
    return r


FORMATO_MOTOR = {"moeda": {"t": "numero", "casas": 2, "pre": "R$ "}, "quantidade": {"t": "numero", "casas": 0}, "percentual": {"t": "percentual", "casas": 1}}


def do_motor(w: dict) -> dict:
    """O widget no formato que o motor.js lê: cada coluna com o papel dela."""
    f, rotulos = FORMATO_MOTOR.get(w.get("formato"), {"t": "numero"}), w.get("rotulos", {})
    col = lambda papel, fm: [{"nome": w[papel], "rotulo": rotulos.get(w[papel], w[papel]), "f": fm}] if w.get(papel) else []      # noqa: E731
    return {"tipo": w["tipo"], "colunas": [{**c, "papel": p} for campo, p, fm in (("x", "eixo", {"t": "texto"}), ("serie", "serie", {"t": "texto"}), ("y", "valor", f), ("meta", "meta", f)) for c in col(campo, fm)]}


# ---------- formato e KPI (a mesma conta roda aqui e no navegador) ----------

def fmt(v, formato="numero"):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "—"
    if formato == "texto" or not isinstance(v, (int, float)):
        return str(v)
    def br(x, casas):
        s = f"{x:,.{casas}f}"
        return s.replace(",", "§").replace(".", ",").replace("§", ".")
    if formato == "percentual":
        return br(v * 100, 1) + "%"
    if formato == "moeda":
        a = abs(v)
        if a >= 1e9:
            return "R$ " + br(v / 1e9, 2) + " bi"
        if a >= 1e6:
            return "R$ " + br(v / 1e6, 2) + " mi"
        if a >= 1e3:
            return "R$ " + br(v / 1e3, 1) + " mil"
        return "R$ " + br(v, 2)
    if formato == "quantidade":
        return br(v, 0)
    if formato == "numero_1":
        return br(v, 1)
    return br(v, 2) if isinstance(v, float) and v != int(v) else br(v, 0)


def fmt_delta(d, formato):
    """Variação de percentual sai em pontos percentuais (p.p.), não em percentual."""
    if formato == "percentual":
        return fmt(d * 100, "numero_1") + " p.p."
    return fmt(d, formato)


def valor_kpi(w: dict, ds: dict):
    """(valor, anterior) do KPI. ultimo: a linha do período mais novo (sem período, a última do dataset); soma: todas; unico: a única linha.

    Valor nulo não vira zero nem some da soma: o KPI sai None (Incompleto na tela), e aviso_kpi diz o motivo.
    """
    ls = linhas_dict(ds)
    c = w["coluna"]
    ag = w.get("agregacao", "ultimo")
    if ag == "soma":
        return (None if any(l[c] is None for l in ls) else sum(l[c] for l in ls)), None
    if ag == "unico":
        return ls[0][c], None
    ls = no_tempo(ls)
    return ls[-1][c], (ls[-2][c] if ls[-1][c] is not None and w.get("comparacao") == "anterior" and len(ls) > 1 else None)


def aviso_kpi(w: dict, ds: dict) -> str:
    """O que falta no dado do cartão, ou "". O formato.ts do app React faz a mesma conta (casos_cartao compara os dois).

    Na soma, a linha esperada é a de cada item do corte em cada período do dataset. Linha que não veio pode ser zero de verdade:
    o número fica, com o aviso. Valor nulo é desconhecido: o número não sai.
    """
    ls, c, ag = linhas_dict(ds), w["coluna"], w.get("agregacao", "ultimo")
    if ag == "unico":
        return "A consulta veio sem valor." if ls[0][c] is None else ""
    if ag != "soma":
        ls = no_tempo(ls)
        if ls[-1][c] is None:
            return "A última linha veio sem valor."
        return "Sem comparação: a linha anterior veio sem valor." if w.get("comparacao") == "anterior" and len(ls) > 1 and ls[-2][c] is None else ""
    n = sum(l[c] is None for l in ls)
    if n:
        return f"Falta o valor em {n} de {len(ls)} linhas."
    txt = [q for q in ds["colunas"] if q != c and any(isinstance(l[q], str) for l in ls)]
    tempo = next((q for q in txt if all(re.match(r"\d{4}-\d{2}", str(l[q])) for l in ls)), None)
    cortes = [q for q in txt if q != tempo]
    if not tempo or not cortes:
        return ""
    item = lambda l: " · ".join(str(l[q]) for q in cortes)      # noqa: E731
    vieram = {(str(l[tempo]), item(l)) for l in ls}
    faltam = [f"{i} em {t[:10]}" for t in sorted({str(l[tempo]) for l in ls}) for i in dict.fromkeys(map(item, ls)) if (t, i) not in vieram]
    if not faltam:
        return ""
    return f"Falta a linha de {'; '.join(faltam[:3])}{f' e mais {len(faltam) - 3}' if len(faltam) > 3 else ''}. Se é zero, a consulta precisa trazer 0."


# ---------- desenho ----------

CSS = """
:root{--fundo:%(fundo_l)s;--cartao:%(cartao_l)s;--texto:%(texto_l)s;--selecao:%(sel_l)s;color-scheme:light}
:root[data-tema=escuro]{--fundo:%(fundo_d)s;--cartao:%(cartao_d)s;--texto:%(texto_d)s;--selecao:%(sel_d)s;color-scheme:dark}
@media (prefers-color-scheme:dark){:root:not([data-tema=claro]){--fundo:%(fundo_d)s;--cartao:%(cartao_d)s;--texto:%(texto_d)s;--selecao:%(sel_d)s;color-scheme:dark}}
*{box-sizing:border-box}
body{margin:0;background:var(--fundo);color:var(--texto);font:14px/1.45 %(corpo)s,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.mudo{color:color-mix(in srgb,var(--texto) 62%%,transparent)}
.linha-fina{border-color:color-mix(in srgb,var(--texto) 12%%,transparent)}
header{padding:28px 32px 8px;max-width:1400px;margin:0 auto}
h1{font:600 26px/1.2 %(titulo)s,system-ui,sans-serif;margin:0 0 6px}
.pedido{margin:10px 0 0;padding:10px 14px;border-left:3px solid var(--selecao);background:var(--cartao);border-radius:0 8px 8px 0;font-size:13px}
.ficticio{display:inline-block;margin-left:10px;padding:2px 8px;border-radius:99px;font-size:11px;font-weight:600;border:1px solid currentColor}
nav{display:flex;gap:4px;padding:16px 32px 0;max-width:1400px;margin:0 auto;flex-wrap:wrap;align-items:center}
nav button{background:none;border:0;border-bottom:2px solid transparent;color:inherit;font:inherit;padding:8px 12px;cursor:pointer;opacity:.7}
nav button[aria-selected=true]{border-bottom-color:var(--selecao);opacity:1;font-weight:600}
nav .tema{margin-left:auto;border:1px solid color-mix(in srgb,var(--texto) 20%%,transparent);border-radius:8px;padding:6px 10px;opacity:1}
main{max-width:1400px;margin:0 auto;padding:16px 32px 32px}
.pagina{display:none;grid-template-columns:repeat(12,1fr);gap:16px}.pagina.ativa{display:grid}
.w{background:var(--cartao);border-radius:12px;padding:16px 18px;min-width:0;position:relative}
.w h2{font:600 14px/1.3 %(titulo)s,system-ui,sans-serif;margin:0 0 2px}
.w .nota{font-size:12px;margin:0 0 8px}
.kpi .valor{font:600 30px/1.1 %(titulo)s,system-ui,sans-serif;margin:6px 0 4px;font-variant-numeric:tabular-nums}
.kpi .delta,.kpi .aviso{font-size:12px}.kpi .aviso{margin-top:4px;font-weight:600}
.grafico svg{display:block;width:100%%;height:auto;overflow:visible}
.legenda{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:12px;margin:2px 0 6px}
.legenda span{display:inline-flex;align-items:center;gap:6px}.legenda i{width:10px;height:10px;border-radius:3px;display:inline-block}
.alternar{position:absolute;top:12px;right:14px;background:none;border:1px solid color-mix(in srgb,var(--texto) 18%%,transparent);color:inherit;border-radius:6px;font-size:11px;padding:3px 8px;cursor:pointer}
table{border-collapse:collapse;width:100%%;font-size:12.5px;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:6px 8px;border-bottom:1px solid color-mix(in srgb,var(--texto) 10%%,transparent)}
th{font-weight:600}td.n,th.n{text-align:right}
.tabela-scroll{max-height:340px;overflow:auto}
.dica{position:fixed;pointer-events:none;background:var(--cartao);color:var(--texto);border:1px solid color-mix(in srgb,var(--texto) 18%%,transparent);border-radius:8px;padding:8px 10px;font-size:12px;box-shadow:0 6px 24px rgba(0,0,0,.18);display:none;z-index:9;min-width:140px}
.dica b{display:block;margin-bottom:4px}.dica div{display:flex;gap:8px;justify-content:space-between}.dica i{width:8px;height:8px;border-radius:2px;display:inline-block;margin-right:6px}
footer{max-width:1400px;margin:0 auto;padding:0 32px 40px;font-size:12px}
footer details{background:var(--cartao);border-radius:10px;padding:10px 14px;margin-top:8px}
footer pre{white-space:pre-wrap;font-size:11.5px;margin:6px 0 0}
@media (max-width:900px){.w{grid-column:span 12!important}}
@media print{nav .tema,.alternar{display:none}.pagina{display:grid!important;break-inside:avoid}}
"""

JS = r"""
const D = JSON.parse(document.getElementById('dados').textContent);
const S = JSON.parse(document.getElementById('spec').textContent);
const P = JSON.parse(document.getElementById('paleta').textContent);
const escuro = () => document.documentElement.dataset.tema === 'escuro' ||
  (!document.documentElement.dataset.tema && matchMedia('(prefers-color-scheme: dark)').matches);
const cores = () => escuro() ? P.escuro : P.claro;
const NS = 'http://www.w3.org/2000/svg';
const el = (t, a = {}, pai) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); if (pai) pai.appendChild(e); return e; };
const MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];
// data no primeiro dia do mês (ISO) vira mês/ano curto; o resto fica como veio
function rot(x) { const m = /^(\d{4})-(\d{2})-01$/.exec(String(x)); return m ? MESES[+m[2] - 1] + '/' + m[1].slice(2) : x; }
function br(x, c) { return x.toLocaleString('pt-BR', {minimumFractionDigits: c, maximumFractionDigits: c}); }
function fmt(v, f) {
  if (v === null || v === undefined || Number.isNaN(v)) return '—';
  if (f === 'texto' || typeof v !== 'number') return String(rot(v));
  if (f === 'percentual') return br(v * 100, 1) + '%';
  if (f === 'moeda') { const a = Math.abs(v);
    if (a >= 1e9) return 'R$ ' + br(v / 1e9, 2) + ' bi'; if (a >= 1e6) return 'R$ ' + br(v / 1e6, 2) + ' mi';
    if (a >= 1e3) return 'R$ ' + br(v / 1e3, 1) + ' mil'; return 'R$ ' + br(v, 2); }
  if (f === 'quantidade') return br(v, 0);
  return Number.isInteger(v) ? br(v, 0) : br(v, 2);
}
function linhas(nome) { const d = D.datasets[nome]; return d.linhas.map(l => Object.fromEntries(d.colunas.map((c, i) => [c, l[i]]))); }
// do período mais antigo para o mais novo, qualquer que seja o ORDER BY (a mesma conta de no_tempo)
function noTempo(ls) { const t = ls.length && Object.keys(ls[0]).find(c => ls.every(l => /^(?:19|20)\d{2}(?:-\d{2}.*)?$/.test(String(l[c]))));
  return t ? [...ls].sort((a, b) => String(a[t]) < String(b[t]) ? -1 : String(a[t]) > String(b[t]) ? 1 : 0) : ls; }
// nome que vem do banco é texto: nunca vira HTML
const seguro = x => String(x).replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';');
function unicos(ls, c) { const v = []; for (const l of ls) if (!v.includes(l[c])) v.push(l[c]); return v; }
// a cor segue a entidade: ordem de primeira aparição no dataset inteiro, nunca a posição num filtro ou ranking
function series(w, ls) {
  if (w.serie) { const nomes = unicos(ls, w.serie);
    return nomes.map((n, i) => ({nome: String(n), cor: i, val: x => { const l = ls.find(l => l[w.x] === x && l[w.serie] === n); return l ? l[w.y] : null; }})); }
  const ys = Array.isArray(w.y) ? w.y : [w.y];
  return ys.map((c, i) => ({nome: (w.rotulos && w.rotulos[c]) || c, cor: i, val: x => { const l = ls.find(l => l[w.x] === x); return l ? l[c] : null; }}));
}
function escala(max, min = 0) {
  const span = max - min || 1, passo0 = span / 4, mag = Math.pow(10, Math.floor(Math.log10(passo0)));
  const passo = [1, 2, 2.5, 5, 10].map(m => m * mag).find(p => p >= passo0);
  const lo = Math.floor(min / passo) * passo, hi = Math.ceil(max / passo) * passo, ticks = [];
  for (let t = lo; t <= hi + passo / 2; t += passo) ticks.push(+t.toFixed(10));
  return {lo, hi, ticks};
}
const dica = document.querySelector('.dica');
function mostrarDica(ev, titulo, itens, f) {
  dica.innerHTML = '<b>' + seguro(rot(titulo)) + '</b>' + itens.map(s => '<div><span><i style="background:' + (s.cor < 0 ? 'transparent' : cores()[s.cor % cores().length]) + '"></i>' + seguro(s.nome) + '</span><span>' + fmt(s.v, f) + '</span></div>').join('');
  dica.style.display = 'block';
  const x = Math.min(ev.clientX + 14, innerWidth - dica.offsetWidth - 8), y = Math.min(ev.clientY + 14, innerHeight - dica.offsetHeight - 8);
  dica.style.left = x + 'px'; dica.style.top = y + 'px';
}
const esconderDica = () => dica.style.display = 'none';
function legenda(alvo, ss) {
  alvo.innerHTML = ss.length < 2 ? '' : ss.map(s => '<span><i style="background:' + cores()[s.cor % cores().length] + '"></i>' + seguro(s.nome) + '</span>').join('');
}
function eixos(svg, W, H, m, esc, xs, f, xPos) {
  const g = el('g', {}, svg), tinta = 'currentColor';
  for (const t of esc.ticks) { const y = m.t + (H - m.t - m.b) * (1 - (t - esc.lo) / (esc.hi - esc.lo));
    el('line', {x1: m.l, x2: W - m.r, y1: y, y2: y, stroke: tinta, 'stroke-opacity': t === 0 ? .35 : .1, 'stroke-width': 1}, g);
    const tx = el('text', {x: m.l - 8, y: y + 4, 'text-anchor': 'end', 'font-size': 11, fill: tinta, 'fill-opacity': .62}, g); tx.textContent = fmt(t, f); }
  const cada = Math.ceil(xs.length / Math.max(1, Math.floor((W - m.l - m.r) / 64)));
  xs.forEach((x, i) => { if (i % cada) return; const tx = el('text', {x: xPos(i), y: H - m.b + 18, 'text-anchor': 'middle', 'font-size': 11, fill: tinta, 'fill-opacity': .62}, g); tx.textContent = rot(x); });
}
function grafLinha(alvo, w, ls) {
  const W = alvo.clientWidth || 600, H = w.altura || 260, m = {t: 10, r: 14, b: 30, l: 64};
  const xs = unicos(ls, w.x), ss = series(w, ls), vals = ss.flatMap(s => xs.map(s.val)).filter(v => v !== null);
  const esc = escala(Math.max(...vals), w.eixo_zero === false ? Math.min(...vals) : Math.min(0, ...vals)), svg = el('svg', {viewBox: `0 0 ${W} ${H}`, role: 'img'});
  const X = i => m.l + (W - m.l - m.r) * (xs.length < 2 ? .5 : i / (xs.length - 1));
  const Y = v => m.t + (H - m.t - m.b) * (1 - (v - esc.lo) / (esc.hi - esc.lo));
  eixos(svg, W, H, m, esc, xs, w.formato, X);
  for (const s of ss) { const c = cores()[s.cor % cores().length], pts = xs.map((x, i) => [X(i), s.val(x)]).filter(p => p[1] !== null);
    el('path', {d: pts.map((p, i) => (i ? 'L' : 'M') + p[0] + ',' + Y(p[1])).join(''), fill: 'none', stroke: c, 'stroke-width': 2, 'stroke-linejoin': 'round'}, svg);
    const ult = pts[pts.length - 1]; if (ult) el('circle', {cx: ult[0], cy: Y(ult[1]), r: 4, fill: c, stroke: 'var(--cartao)', 'stroke-width': 2}, svg); }
  const cruz = el('line', {y1: m.t, y2: H - m.b, stroke: 'currentColor', 'stroke-opacity': 0, 'stroke-width': 1}, svg);
  const pontos = ss.map(s => el('circle', {r: 4, fill: cores()[s.cor % cores().length], stroke: 'var(--cartao)', 'stroke-width': 2, opacity: 0}, svg));
  const zona = el('rect', {x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: 'transparent'}, svg);
  zona.addEventListener('mousemove', ev => { const r = svg.getBoundingClientRect(), px = (ev.clientX - r.left) * W / r.width;
    const i = Math.max(0, Math.min(xs.length - 1, Math.round((px - m.l) / ((W - m.l - m.r) / Math.max(1, xs.length - 1)))));
    cruz.setAttribute('x1', X(i)); cruz.setAttribute('x2', X(i)); cruz.setAttribute('stroke-opacity', .35);
    ss.forEach((s, k) => { const v = s.val(xs[i]); pontos[k].setAttribute('opacity', v === null ? 0 : 1); if (v !== null) { pontos[k].setAttribute('cx', X(i)); pontos[k].setAttribute('cy', Y(v)); } });
    mostrarDica(ev, xs[i], ss.map(s => ({nome: s.nome, cor: s.cor, v: s.val(xs[i])})), w.formato); });
  zona.addEventListener('mouseleave', () => { esconderDica(); cruz.setAttribute('stroke-opacity', 0); pontos.forEach(p => p.setAttribute('opacity', 0)); });
  alvo.replaceChildren(svg); return ss;
}
function grafBarra(alvo, w, ls) {
  const W = alvo.clientWidth || 600, H = w.altura || 260, m = {t: 10, r: 14, b: 30, l: 64};
  const xs = unicos(ls, w.x), ss = series(w, ls), emp = !!w.empilhada;
  const tot = xs.map(x => ss.reduce((a, s) => a + (s.val(x) || 0), 0));
  const esc = escala(emp ? Math.max(...tot) : Math.max(...ss.flatMap(s => xs.map(s.val)).filter(v => v !== null)));
  const svg = el('svg', {viewBox: `0 0 ${W} ${H}`, role: 'img'}), banda = (W - m.l - m.r) / xs.length;
  const X = i => m.l + banda * (i + .5), Y = v => m.t + (H - m.t - m.b) * (1 - (v - esc.lo) / (esc.hi - esc.lo));
  eixos(svg, W, H, m, esc, xs, w.formato, X);
  const larg = emp ? Math.min(48, banda * .6) : Math.min(ss.length * 24, banda * .8), sub = emp ? larg : larg / ss.length;
  xs.forEach((x, i) => { let base = 0;
    ss.forEach((s, k) => { const v = s.val(x); if (v === null) return; const c = cores()[s.cor % cores().length];
      const x0 = emp ? X(i) - larg / 2 : X(i) - larg / 2 + k * sub, y1 = Y(base + v), y0 = Y(base), topo = !emp || k === ss.length - 1;
      const h = Math.max(0, y0 - y1 - (emp && k ? 2 : 0)), lw = Math.max(1, sub - (emp ? 0 : 2)), rr = topo ? Math.min(4, lw / 2, h) : 0;
      el('path', {d: `M${x0},${y0 - (emp && k ? 2 : 0)}V${y1 + rr}q0,-${rr} ${rr},-${rr}H${x0 + lw - rr}q${rr},0 ${rr},${rr}V${y0 - (emp && k ? 2 : 0)}Z`, fill: c}, svg);
      if (emp) base += v; }); });
  const zona = el('rect', {x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: 'transparent'}, svg);
  zona.addEventListener('mousemove', ev => { const r = svg.getBoundingClientRect(), px = (ev.clientX - r.left) * W / r.width;
    const i = Math.max(0, Math.min(xs.length - 1, Math.floor((px - m.l) / banda)));
    const itens = ss.map(s => ({nome: s.nome, cor: s.cor, v: s.val(xs[i])})); if (emp && ss.length > 1) itens.push({nome: 'Total', cor: -1, v: tot[i]});
    mostrarDica(ev, xs[i], itens, w.formato); });
  zona.addEventListener('mouseleave', esconderDica);
  alvo.replaceChildren(svg); return ss;
}
function grafBarraH(alvo, w, ls) {
  const ord = [...ls].sort((a, b) => w.ordenar === 'nao' ? 0 : b[w.y] - a[w.y]), lin = 30, W = alvo.clientWidth || 600;
  // a margem segue o rótulo mais longo, até 45% da largura; o que passar disso é cortado com reticências (inteiro na dica)
  const nomeDe = l => String(rot(l[w.categoria])), m = {t: 4, r: 90, b: 4, l: Math.min(W * .45, Math.max(150, 16 + 6.6 * Math.max(0, ...ord.map(l => nomeDe(l).length))))};
  const cabe = Math.floor((m.l - 16) / 6.6), H = m.t + m.b + lin * ord.length, max = Math.max(...ord.map(l => l[w.y]));
  const svg = el('svg', {viewBox: `0 0 ${W} ${H}`, role: 'img'}), c = cores()[0];
  ord.forEach((l, i) => { const y = m.t + i * lin, larg = Math.max(2, (W - m.l - m.r) * l[w.y] / (max || 1));
    const t = el('text', {x: m.l - 10, y: y + lin / 2 + 4, 'text-anchor': 'end', 'font-size': 12, fill: 'currentColor'}, svg); t.textContent = nomeDe(l).length > cabe ? nomeDe(l).slice(0, cabe - 1) + '…' : nomeDe(l);
    const b = el('path', {d: `M${m.l},${y + 6}H${m.l + larg - 4}q4,0 4,4V${y + lin - 10}q0,4 -4,4H${m.l}Z`, fill: c}, svg);
    const v = el('text', {x: m.l + larg + 6, y: y + lin / 2 + 4, 'font-size': 12, fill: 'currentColor', 'fill-opacity': .75}, svg); v.textContent = fmt(l[w.y], w.formato);
    const z = el('rect', {x: 0, y, width: W, height: lin, fill: 'transparent'}, svg);
    z.addEventListener('mousemove', ev => mostrarDica(ev, rot(l[w.categoria]), [{nome: w.rotulo || w.y, cor: 0, v: l[w.y]}], w.formato));
    z.addEventListener('mouseleave', esconderDica); });
  alvo.replaceChildren(svg); return [];
}
function tabela(w, ls, colsW) {
  const cols = (colsW || Object.keys(ls[0] || {}).map(c => ({coluna: c}))).map(c => typeof c === 'string' ? {coluna: c} : c);
  const num = c => ls.some(l => typeof l[c.coluna] === 'number');
  return '<div class="tabela-scroll"><table><thead><tr>' + cols.map(c => `<th class="${num(c) ? 'n' : ''}">${seguro(c.rotulo || c.coluna)}</th>`).join('') +
    '</tr></thead><tbody>' + ls.map(l => '<tr>' + cols.map(c => `<td class="${num(c) ? 'n' : ''}">${seguro(fmt(l[c.coluna], c.formato || (num(c) ? w.formato : 'texto')))}</td>`).join('') + '</tr>').join('') + '</tbody></table></div>';
}
function desenhar() {
  document.querySelectorAll('[data-widget]').forEach(box => {
    const w = S.widgets[box.dataset.widget], bruto = linhas(w.dataset), ls = w.tipo === 'tabela' || w.tipo === 'barra_h' ? bruto : noTempo(bruto), alvo = box.querySelector('.grafico'), leg = box.querySelector('.legenda');
    if (w.tipo === 'tabela') { alvo.innerHTML = tabela(w, ls, w.colunas); return; }
    if (box.dataset.modo === 'tabela') { alvo.innerHTML = tabela(w, ls); if (leg) leg.innerHTML = ''; return; }
    if (w.motor) {
      const eixos = w.motor.colunas.filter(c => c.f.t === 'texto').map(c => c.nome);
      const ls2 = ls.map(l => ({...l, ...Object.fromEntries(eixos.map(c => [c, rot(l[c])]))}));
      alvo.innerHTML = ''; const m = document.createElement('div'); m.className = 'pm'; alvo.appendChild(m);
      Motor.visual(m, {...w.motor, w: (alvo.clientWidth || 560) + 28, h: (w.altura || (w.tipo === 'tendencia' ? 120 : 300)) + 24}, ls2, null, P[escuro() ? 'escuro' : 'claro']); return;
    }
    const ss = (w.tipo === 'linha' ? grafLinha : w.tipo === 'barra' ? grafBarra : grafBarraH)(alvo, w, ls);
    if (leg) legenda(leg, ss);
  });
}
document.querySelectorAll('.alternar').forEach(b => b.addEventListener('click', () => {
  const box = b.closest('[data-widget]'); box.dataset.modo = box.dataset.modo === 'tabela' ? 'grafico' : 'tabela';
  b.textContent = box.dataset.modo === 'tabela' ? 'ver gráfico' : 'ver tabela'; desenhar(); }));
document.querySelectorAll('nav button[data-pagina]').forEach(b => b.addEventListener('click', () => {
  document.querySelectorAll('nav button[data-pagina]').forEach(x => x.setAttribute('aria-selected', x === b));
  document.querySelectorAll('.pagina').forEach(p => p.classList.toggle('ativa', p.id === 'pagina-' + b.dataset.pagina)); desenhar(); }));
document.querySelector('nav .tema').addEventListener('click', () => {
  document.documentElement.dataset.tema = escuro() ? 'claro' : 'escuro'; desenhar(); });
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', desenhar);
let pendente; addEventListener('resize', () => { clearTimeout(pendente); pendente = setTimeout(desenhar, 120); });
// link direto: #p1 abre a segunda aba, #escuro ou #claro escolhe o tema (pode juntar: #p1&escuro)
for (const t of decodeURIComponent(location.hash.slice(1)).split('&').filter(Boolean)) {
  if (t === 'escuro' || t === 'claro') document.documentElement.dataset.tema = t;
  const b = document.querySelector(`nav button[data-pagina="${t}"]`); if (b) b.click();
}
desenhar();
"""


def _esc(s):
    return html.escape(str(s), quote=True)


def _json_script(id_, obj):
    txt = json.dumps(obj, ensure_ascii=False, sort_keys=True).replace("</", "<\\/")
    return f'<script type="application/json" id="{id_}">{txt}</script>'


def desenhar(spec: dict, dados: dict) -> str:
    """HTML autocontido. Os KPIs saem calculados aqui (legíveis sem JavaScript); os gráficos, pelo script, do mesmo dado."""
    p = marca.M["painel"]
    css = CSS % dict(fundo_l=p["fundo"]["light"], fundo_d=p["fundo"]["dark"], cartao_l=p["cartao"]["light"],
                     cartao_d=p["cartao"]["dark"], texto_l=p["texto"]["light"], texto_d=p["texto"]["dark"],
                     sel_l=p["selecao"]["light"], sel_d=p["selecao"]["dark"],
                     titulo=f'"{marca.M["tipografia"]["titulo"]}"', corpo=f'"{marca.M["tipografia"]["corpo"]}"')
    fic = fichas()
    todos, paginas, abas = {}, [], []
    for i, pag in enumerate(spec["paginas"]):
        pid = f"p{i}"
        abas.append(f'<button data-pagina="{pid}" aria-selected="{str(i == 0).lower()}">{_esc(pag["nome"])}</button>')
        blocos = []
        for j, w in enumerate(pag["widgets"]):
            wid = f"w{i}_{j}"
            larg = int(w.get("largura", 12 if w["tipo"] in ("tabela", "texto") else 6))
            tit = f'<h2>{_esc(w["titulo"])}</h2>' if w.get("titulo") else ""
            nota = f'<p class="nota mudo">{_esc(w["nota"])}</p>' if w.get("nota") else ""
            if w["tipo"] == "texto":
                blocos.append(f'<section class="w" style="grid-column:span {larg}">{tit}<p>{_esc(w["texto"])}</p></section>')
                continue
            if w["tipo"] == "kpi":
                v, ant = valor_kpi(w, dados["datasets"][w["dataset"]])
                k = fic.get(w.get("kpi"), {})
                delta = ""
                if ant is not None:
                    d = v - ant
                    seta = "▲" if d > 0 else "▼" if d < 0 else "■"
                    quanto = fmt_delta(abs(d), w.get("formato", "numero"))
                    delta = (f'<div class="delta mudo" data-delta="{d!r}">{seta} {_esc(quanto)} '
                             f'{_esc(w.get("rotulo_comparacao", "frente ao período anterior"))}</div>')
                aviso = aviso_kpi(w, dados["datasets"][w["dataset"]])
                if aviso:
                    delta += f'<div class="aviso" data-aviso="{wid}">⚠ {_esc(aviso)}</div>'
                titulo = w.get("titulo") or k.get("nome", w["coluna"])
                rodape = f'<div class="mudo" style="font-size:11px;margin-top:6px">ficha: {_esc(k["id"])} · {_esc(k["aditividade"])}</div>' if k else \
                    f'<div class="mudo" style="font-size:11px;margin-top:6px">fora das fichas: {_esc(w.get("fora_das_fichas"))}</div>'
                blocos.append(f'<section class="w kpi" style="grid-column:span {larg}"><h2>{_esc(titulo)}</h2>'
                              f'<div class="valor" data-kpi="{wid}" data-valor="{v!r}">{"Incompleto" if v is None else _esc(fmt(v, w.get("formato", "numero")))}</div>'
                              f'{delta}{rodape}</section>')
                continue
            todos[wid] = {c: w[c] for c in w if c not in ("titulo", "nota", "largura")} | ({"motor": do_motor(w)} if w["tipo"] in FORMAS_MOTOR else {})
            alt = '' if w["tipo"] == "tabela" else '<button class="alternar">ver tabela</button>'
            leg = '' if w["tipo"] in ("tabela", "barra_h", *FORMAS_MOTOR) else '<div class="legenda"></div>'
            blocos.append(f'<section class="w" style="grid-column:span {larg}" data-widget="{wid}">{alt}{tit}{nota}{leg}'
                          f'<div class="grafico" aria-label="{_esc(w.get("titulo", ""))}"></div></section>')
        paginas.append(f'<div class="pagina{" ativa" if i == 0 else ""}" id="pagina-{pid}">{"".join(blocos)}</div>')
    motor = ""
    if any("motor" in w for w in todos.values()):                # só o painel que usa uma destas formas leva o motor
        css += (MOTOR / "motor.css").read_text(encoding="utf-8") + ".w .pm{--pm-texto:var(--texto);--pm-cartao:var(--cartao)}"
        motor = f"<script>{(MOTOR / 'motor.js').read_text(encoding='utf-8')}</script>\n"
    fontes = "".join(
        f'<details><summary><b>{_esc(n)}</b> · {_esc(d["fonte"])} · {_esc(dados["datasets"][n].get("executado_em", "—"))} · '
        f'{len(dados["datasets"][n]["linhas"])} linha(s)</summary><pre>{_esc(d["sql"].strip())}</pre>'
        f'<div class="mudo">hash do resultado: {_esc(dados["datasets"][n].get("hash", "—"))}</div></details>'
        for n, d in spec["datasets"].items())
    ficticio = '<span class="ficticio">DADOS FICTÍCIOS</span>' if dados.get("ficticio") else ""
    h = hash_dados(dados)
    return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="gerador" content="paineis_html/painel_html.py"><meta name="hash-dados" content="{h}">
<title>{_esc(spec["titulo"])}</title><style>{css}</style></head>
<body>
<header><h1>{_esc(spec["titulo"])}{ficticio}</h1>
<div class="mudo">{_esc(spec.get("descricao", ""))}</div>
<div class="pedido"><span class="mudo">Pedido:</span> {_esc(spec.get("pedido", ""))}</div>
<div class="mudo" style="margin-top:8px;font-size:12px">Dados de {_esc(dados.get("gerado_em", "—"))} · {_esc(dados.get("origem", ""))} · cores de docs/marca/marca.json{" (paleta do projeto, não é a marca da empresa)" if not marca.M.get("eh_marca_da_empresa") else ""}</div>
</header>
<nav>{"".join(abas)}<button class="tema" type="button">claro / escuro</button></nav>
<main>{"".join(paginas)}</main>
<footer><h2 style="font-size:13px">De onde vem cada número</h2>{fontes}
<p class="mudo">Gerado por paineis_html/painel_html.py. Os números vêm só do resultado das consultas acima; o texto da especificação não tem número (regra H07). Conferência: <code>python3 paineis_html/painel_html.py conferir &lt;pasta&gt;</code>.</p></footer>
<div class="dica" role="tooltip"></div>
{_json_script("dados", dados)}
{_json_script("spec", {"widgets": todos})}
{_json_script("paleta", {"claro": marca.SERIES, "escuro": marca.SERIES_ESCURO})}
{motor}<script>{JS}</script>
</body></html>
"""


# ---------- conferência ----------

def conferir(pasta: pathlib.Path) -> list[str]:
    """O HTML carrega exatamente o dados.json (hash) e cada KPI escrito no HTML é a conta refeita do dado."""
    spec, dados = ler(pasta)
    texto = (pasta / "painel.html").read_text(encoding="utf-8")
    ruins = []
    m = re.search(r'<script type="application/json" id="dados">(.*?)</script>', texto, re.S)
    embutido = json.loads(m.group(1).replace("<\\/", "</")) if m else None
    if embutido is None or hash_dados(embutido) != hash_dados(dados):
        ruins.append("H12: o dado embutido no HTML difere do dados.json")
    meta = re.search(r'name="hash-dados" content="([0-9a-f]+)"', texto)
    if not meta or meta.group(1) != hash_dados(dados):
        ruins.append("H12: o hash declarado no HTML difere do dados.json")
    escritos = dict(re.findall(r'data-kpi="(w\d+_\d+)" data-valor="([^"]+)"', texto))
    avisos = dict(re.findall(r'<div class="aviso" data-aviso="(w\d+_\d+)">⚠ (.*?)</div>', texto))
    for i, pag in enumerate(spec["paginas"]):
        for j, w in enumerate(pag["widgets"]):
            if w.get("tipo") != "kpi":
                continue
            wid = f"w{i}_{j}"
            v, _ = valor_kpi(w, dados["datasets"][w["dataset"]])
            if escritos.get(wid) != repr(v):
                ruins.append(f"KPI {w.get('titulo', wid)}: HTML {escritos.get(wid)} ≠ dado {v!r}")
            if avisos.get(wid, "") != _esc(aviso_kpi(w, dados["datasets"][w["dataset"]])):
                ruins.append(f"KPI {w.get('titulo', wid)}: o aviso de dado faltando no HTML não é o do dado")
    ruins += [f"H16: dataset {n}: linha repetida: {rep}" for n, ds in dados["datasets"].items() if (rep := repetidas(spec, n, ds))]
    return ruins + dado_mexido(dados)


# ---------- consulta no warehouse (H2) ----------

def tipar(linhas: list[dict], colunas: list[str]) -> list[list]:
    """A API devolve texto: coluna em que todo valor não nulo é número vira número (int quando inteiro)."""
    numericas = set()
    for c in colunas:
        vals = [l[c] for l in linhas if l[c] is not None]
        try:
            [float(v) for v in vals]
            numericas.add(c) if vals else None
        except (TypeError, ValueError):
            pass
    def conv(c, v):
        if v is None or c not in numericas:
            return v
        f = float(v)
        return int(f) if re.fullmatch(r"-?\d+", str(v)) else f
    return [[conv(c, l[c]) for c in colunas] for l in linhas]


def consultar(pasta: pathlib.Path, executar=None, agora=None) -> dict:
    """Roda o SQL de cada dataset (só leitura) e devolve o dados.json. Barra antes de rodar o que o checador barra."""
    spec, _ = ler(pasta)
    previos = [a for a in checar(spec) if a["nivel"] == "erro" and a["codigo"] in ("H06", "H11", "H13")]
    if previos:
        raise SystemExit("não consulto: " + "; ".join(f"{a['codigo']} {a['onde']}" for a in previos))
    if executar is None:
        sys.path.insert(0, str(RAIZ / "governanca"))
        import sql_util
        executar = sql_util.executar
    import datetime
    agora = agora or datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).isoformat(timespec="seconds")
    ds = {}
    for nome, d in spec["datasets"].items():
        estado, erro, linhas = executar(d["sql"].strip().rstrip(";"))
        if estado != "SUCCEEDED":
            raise SystemExit(f"dataset {nome}: {estado} {erro[:300]}")
        colunas = list(linhas[0].keys()) if linhas else []
        ruins = [c for c in colunas if pessoais(c)]
        if ruins:
            raise SystemExit(f"dataset {nome}: coluna pessoal {ruins}, nada gravado (H06)")
        if len(linhas) > MAX_LINHAS:
            raise SystemExit(f"dataset {nome}: {len(linhas)} linhas, acima de {MAX_LINHAS}; agregue (H14)")
        vals = tipar(linhas, colunas)
        ds[nome] = {"colunas": colunas, "linhas": vals, "executado_em": agora,
                    "hash": hash_linhas(vals)}
    return {"gerado_em": agora[:10], "origem": "warehouse do projeto (consulta só leitura)", "ficticio": False, "datasets": ds}


# ---------- variantes: o mesmo dado em modelos diferentes, para a pessoa escolher ----------
# Cada variante é uma função do painel.yml para outro painel.yml: muda o arranjo e a forma dos gráficos, nunca o SQL.
# Então todas usam o mesmo dados.json, passam no mesmo checador e na mesma conferência.

def _graficos(spec):
    return [w for _, w in widgets(spec) if w["tipo"] in ("linha", "barra", "barra_h", "tabela", *FORMAS_MOTOR)]


def _kpis(spec):
    return [w for _, w in widgets(spec) if w["tipo"] == "kpi"]


def var_executivo(spec: dict) -> dict:
    """Uma tela: os indicadores, a tendência principal em destaque e no máximo dois gráficos de apoio."""
    import copy
    ks = [dict(copy.deepcopy(w), largura=12 // max(1, min(4, len(_kpis(spec))))) for w in _kpis(spec)[:4]]
    gs = [copy.deepcopy(w) for w in _graficos(spec) if w["tipo"] != "tabela"]
    principal = next((w for w in gs if w["tipo"] == "linha"), gs[0] if gs else None)
    apoio = [w for w in gs if w is not principal][:2]
    ws = ks + ([dict(principal, largura=12)] if principal else []) + [dict(w, largura=6 if len(apoio) > 1 else 12) for w in apoio]
    return {**spec, "paginas": [{"nome": "Resumo", "widgets": ws}]}


def _trocar(w: dict) -> dict:
    w = dict(w)
    t = w["tipo"]
    if t == "linha":
        w["tipo"] = "barra"                          # tendência vira colunas por período
        if w.get("serie"):
            w["empilhada"] = False
    elif t == "barra" and w.get("serie") and w.get("empilhada"):
        w["tipo"], w["empilhada"] = "linha", False   # composição vira a tendência de cada parte
    elif t == "barra" and w.get("serie"):
        w["empilhada"] = True                        # comparação lado a lado vira o total com as partes
    elif t == "barra_h":
        y = w.pop("y")
        w.update(tipo="barra", x=w.pop("categoria"), y=y, rotulos={y: w.pop("rotulo", y)})
    return w


def var_graficos(spec: dict) -> dict:
    """Mesmas abas, outra forma em cada gráfico: linha ↔ coluna, empilhada ↔ linhas por parte, barra deitada ↔ coluna."""
    return {**spec, "paginas": [{**p, "widgets": [_trocar(w) if w["tipo"] in ("linha", "barra", "barra_h") else w
                                                   for w in p["widgets"]]} for p in spec["paginas"]]}


def var_relatorio(spec: dict) -> dict:
    """Relatório para ler de cima a baixo, imprimir ou mandar em PDF: uma página, sem abas, cada gráfico com a tabela."""
    ws = [dict(w, largura=12 // max(1, min(4, len(_kpis(spec))))) for w in _kpis(spec)]
    for w in _graficos(spec):
        ws.append(dict(w, largura=12))
        if w["tipo"] != "tabela":
            rot = dict(w.get("rotulos", {}))
            if w.get("rotulo"):
                rot[w["y"]] = w["rotulo"]
            cols = [{"coluna": c, "rotulo": rot.get(c, c.replace("_", " ")),
                     **({"formato": w.get("formato", "numero")} if c in (w["y"] if isinstance(w["y"], list) else [w["y"]]) else {"formato": "texto"})}
                    for c in colunas_do_widget(w)]
            ws.append({"tipo": "tabela", "titulo": f"Dados de: {w.get('titulo', '')}", "dataset": w["dataset"],
                       "colunas": cols, "largura": 12})
    return {**spec, "paginas": [{"nome": "Relatório", "widgets": ws}]}


VARIANTES = {
    # nome: (função, para quem, o que muda)
    "original": (lambda s: s, "quem pediu", "o painel como a especificação foi escrita, com abas"),
    "executivo": (var_executivo, "diretoria, numa tela só",
                  "os indicadores, a tendência principal em destaque e no máximo dois gráficos de apoio"),
    "graficos": (var_graficos, "quem quer comparar formas de ver o mesmo número",
                 "as mesmas abas com outra forma em cada gráfico: linha vira coluna, composição vira tendência de cada parte"),
    "relatorio": (var_relatorio, "quem lê de cima a baixo, imprime ou manda em PDF",
                  "uma página só, sem abas, cada gráfico seguido da tabela com os números"),
}


def _yaml(spec: dict) -> str:
    class D(yaml.SafeDumper):
        pass
    D.add_representer(str, lambda d, v: d.represent_scalar("tag:yaml.org,2002:str", v, style="|" if "\n" in v else None))
    return ("# Variante gerada por paineis_html/painel_html.py variantes: mesmo SQL e mesmo dado do painel de origem.\n"
            + yaml.dump(spec, Dumper=D, allow_unicode=True, sort_keys=False, width=120))


def galeria(spec: dict, nomes: list[str], htmls: dict[str, str] | None = None) -> str:
    """Galeria autocontida: cada modelo vai embutido no iframe (srcdoc), então abre de qualquer lugar, até por e-mail."""
    htmls = htmls or {}
    p = marca.M["painel"]
    cartoes = "".join(
        f'<article><header><h2>{_esc(n)}</h2><p><b>Para:</b> {_esc(VARIANTES[n][1])}</p><p>{_esc(VARIANTES[n][2])}</p>'
        f'<p><a href="{n}/painel.html" target="_blank">abrir</a> · escolher: '
        f'<code>painel_html.py escolher &lt;pasta&gt; {n}</code></p></header>'
        f'<div class="moldura"><iframe srcdoc="{_esc(htmls.get(n, ""))}" loading="lazy" title="{_esc(n)}"></iframe></div></article>'
        for n in nomes)
    return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Modelos para escolher · {_esc(spec["titulo"])}</title>
<style>
body{{margin:0;padding:24px;font-family:"{marca.M["tipografia"]["corpo"]}",system-ui,sans-serif;background:{p["fundo"]["light"]};color:{p["texto"]["light"]}}}
h1{{font-size:22px;margin:0 0 4px}} .mudo{{opacity:.7}}
main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(520px,1fr));gap:20px;margin-top:20px}}
article{{background:{p["cartao"]["light"]};border-radius:10px;box-shadow:0 1px 3px rgba(0,0,0,.12);overflow:hidden}}
article header{{padding:14px 16px}} article h2{{margin:0 0 6px;font-size:16px}} article p{{margin:4px 0;font-size:13px}}
a{{color:{p["selecao"]["light"]}}} code{{font-size:12px}}
.moldura{{height:360px;overflow:hidden;border-top:1px solid rgba(0,0,0,.08);position:relative}}
.moldura iframe{{width:1280px;height:900px;border:0;transform:scale(.42);transform-origin:0 0;pointer-events:none}}
.app{{padding:14px 16px}}
</style></head><body>
<h1>{_esc(spec["titulo"])}: modelos para escolher</h1>
<p class="mudo">Todos usam o mesmo resultado das consultas (mesmo dados.json e mesmo SQL); muda só o arranjo e a forma dos gráficos.
Escolha um e o agente adota a especificação dele. Cores de docs/marca/marca.json.</p>
<main>{cartoes}
<article class="app"><h2>app React (AppKit)</h2><p><b>Para:</b> quem quer o painel vivo, com o acesso de cada pessoa</p>
<p>Qualquer modelo acima vira um app do Databricks que consulta na hora, como a pessoa que abre (on-behalf-of-user):
<code>painel_html.py appkit &lt;pasta&gt;</code>. Ocupa uma vaga de app no workspace: só com o sim do dono.</p></article>
</main></body></html>
"""


def cmd_variantes(pasta: pathlib.Path) -> list[str]:
    spec, dados = ler(pasta)
    if dados is None:
        raise SystemExit(f"{pasta}: falta o dados.json (rode consultar antes)")
    feitos, htmls = [], {}
    for nome, (f, _, _) in VARIANTES.items():
        v = f(spec)
        erros = [a for a in checar(v, dados) if a["nivel"] == "erro"]
        if erros:
            raise SystemExit(f"variante {nome} com erro: " + "; ".join(f"{a['codigo']} {a['onde']}" for a in erros))
        d = pasta / "variantes" / nome
        d.mkdir(parents=True, exist_ok=True)
        (d / "painel.yml").write_text(_yaml(v), encoding="utf-8")
        (d / "dados.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
        htmls[nome] = desenhar(v, dados)
        (d / "painel.html").write_text(htmls[nome], encoding="utf-8")
        feitos.append(nome)
    (pasta / "variantes" / "index.html").write_text(galeria(spec, feitos, htmls), encoding="utf-8")
    print(f"{pasta / 'variantes' / 'index.html'}: {len(feitos)} modelos ({', '.join(feitos)}) e a opção de app React")
    return feitos


def cmd_escolher(pasta: pathlib.Path, nome: str):
    d = pasta / "variantes" / nome
    if not (d / "painel.yml").exists():
        raise SystemExit(f"variante {nome} não existe em {pasta / 'variantes'} (rode variantes antes)")
    (pasta / "painel.yml").write_text((d / "painel.yml").read_text(encoding="utf-8"), encoding="utf-8")
    spec, dados = ler(pasta)
    (pasta / "painel.html").write_text(desenhar(spec, dados), encoding="utf-8")
    print(f"{pasta}: painel.yml e painel.html agora seguem a variante {nome}")


# ---------- app React com AppKit (R1) ----------

MODELO_APPKIT = RAIZ / "paineis_html" / "appkit_modelo"
CAMPOS_WIDGET = ("tipo", "titulo", "nota", "texto", "dataset", "coluna", "agregacao", "comparacao", "rotulo_comparacao",
                 "formato", "x", "y", "serie", "categoria", "rotulo", "rotulos", "empilhada", "colunas", "altura", "largura", "eixo_zero", "ordenar", "meta")
CABECALHO_TS = "// Gerado por paineis_html/painel_html.py appkit a partir do painel.yml: não edite, gere de novo.\n"

LEIA_APPKIT = """# {titulo} · app React com AppKit

Gerado por `paineis_html/painel_html.py appkit` a partir do `painel.yml`. É uma camada para pôr sobre um projeto do
AppKit criado pelo CLI. Cada consulta roda **como a pessoa que abriu o app** (on-behalf-of-user): o Unity Catalog aplica
as permissões dela, e a auditoria registra quem consultou. Nenhum número está escrito no código.

## Arquivos

| Arquivo | O que é |
|---|---|
{arquivos}

## Como montar (local, sem deploy)

1. Crie o projeto do AppKit com a consulta como a pessoa:

   ```bash
   databricks apps init --name {nome_app} --features=analytics --auth-mode obo --set analytics.sql-warehouse.id=<warehouse> --run none --profile <perfil>
   ```

2. Copie esta pasta por cima do projeto (`config/` e `client/`).
3. Em `client/src/App.tsx`, importe `PainelPage` de `./pages/painel/PainelPage` e acrescente a rota
   `{{ path: '/painel', element: <PainelPage /> }}` e um link para ela.
4. Rode `npm run typecheck` e `npm run build`.

## Como implantar (R2, só com o sim do dono)

O deploy (`databricks bundle deploy`) cria um app no workspace: no Free Edition, ocupa uma das três vagas. O que a R2
ensinou (L150):

- **Tipos gerados na sua máquina.** O `npm run build` do Databricks roda o `appkit generate-types` como a conta do
  app, que não lê o catálogo (de propósito), e o build falha. Rode `npx appkit generate-types --wait` com o seu perfil,
  troque o `prebuild` do `package.json` por `npm run sync` e envie a pasta `shared/`.
- **Pasta ignorada pelo Git.** O deploy segue o `.gitignore` (L74). Se o projeto estiver em `specs/.local/`, liste os
  arquivos em `sync.include` do `databricks.yml` (`app.yaml`, `package*.json`, `client/**`, `config/**`, `server/**`,
  `shared/**` e os `tsconfig*.json`), senão nada sobe. Ponha também `node_modules/**` em `sync.exclude`: nome sem
  caminho casa dentro dela, sobem mais de mil arquivos e o deploy falha por tempo (L160). Antes do deploy, confira a lista
  com `databricks bundle sync --dry-run --full --output json`.
- **Política de uso.** Ponha `budget_policy_id` da política do perfil (`governanca/tags_obrigatorias.yml`) no app.
- **Consentimento.** Na primeira abertura, cada pessoa autoriza o app a consultar em nome dela (OAuth).
- **Warehouse parado.** A primeira consulta espera o warehouse ligar (cerca de 1 minuto).
"""


def spec_ts(spec: dict, fic: dict) -> str:
    """O painel.yml sem o SQL nos widgets, com a ficha de cada KPI; o SQL vai à parte para o rodapé."""
    paginas = []
    for pag in spec["paginas"]:
        ws = []
        for w in pag["widgets"]:
            x = {k: w[k] for k in CAMPOS_WIDGET if k in w}
            x.setdefault("largura", 12 if w["tipo"] in ("tabela", "texto") else 6)
            if w["tipo"] == "kpi":
                k = fic.get(w.get("kpi"))
                x.setdefault("titulo", k["nome"] if k else w["coluna"])
                x["ficha"] = f"ficha: {k['id']} · {k['aditividade']}" if k else f"fora das fichas: {w.get('fora_das_fichas')}"
            if w["tipo"] in FORMAS_MOTOR:
                x["motor"] = do_motor(w)
            ws.append(x)
        paginas.append({"nome": pag["nome"], "widgets": ws})
    painel = {"titulo": spec["titulo"], "descricao": spec.get("descricao", ""), "pedido": spec.get("pedido", ""),
              "paginas": paginas,
              "datasets": [{"nome": n, "fonte": d["fonte"], "sql": d["sql"].strip()} for n, d in spec["datasets"].items()]}
    tipo = ("export type Widget = {\n  tipo: string; titulo?: string; nota?: string; texto?: string; dataset?: string;\n"
            "  coluna?: string; agregacao?: string; comparacao?: string; rotulo_comparacao?: string; formato?: string;\n"
            "  x?: string; y?: string | string[]; serie?: string; categoria?: string; rotulo?: string;\n"
            "  rotulos?: Record<string, string>; empilhada?: boolean; eixo_zero?: boolean; ordenar?: string; altura?: number; largura: number; ficha?: string;\n"
            "  colunas?: {{ coluna: string; rotulo?: string; formato?: string }}[];\n  meta?: string;\n"
            "  motor?: {{ tipo: string; colunas: {{ nome: string; rotulo: string; papel: string; f: {{ t: string; casas?: number; pre?: string }} }}[] }};\n}};\n").replace("{{", "{").replace("}}", "}")
    return (CABECALHO_TS + tipo
            + "\n// Cores de docs/marca/marca.json (paleta do projeto), na ordem fixa: a cor segue a entidade.\n"
            + f"export const CORES: string[] = {json.dumps(marca.SERIES)};\n\n"
            + "export const PAINEL: {\n  titulo: string; descricao: string; pedido: string;\n"
            + "  paginas: { nome: string; widgets: Widget[] }[];\n  datasets: { nome: string; fonte: string; sql: string }[];\n} = "
            + json.dumps(painel, ensure_ascii=False, indent=2) + ";\n")


def gerar_appkit(spec: dict, fic: dict | None = None) -> dict[str, str]:
    """Arquivos do app (caminho relativo → conteúdo). Barra a especificação com erro, como o desenho do HTML."""
    fic = fichas() if fic is None else fic
    erros = [a for a in checar(spec, None, fic) if a["nivel"] == "erro"]
    if erros:
        raise SystemExit("não gero o app com erro na especificação: " + "; ".join(f"{a['codigo']} {a['onde']}" for a in erros))
    arqs = {}
    for n, d in spec["datasets"].items():
        if not re.fullmatch(r"[a-z][a-z0-9_]*", n):
            raise SystemExit(f"dataset {n}: o nome vira arquivo e chave do AppKit; use letras minúsculas, dígitos e _")
        arqs[f"config/queries/{n}.obo.sql"] = (f"-- Gerado por paineis_html/painel_html.py appkit a partir do painel.yml (dataset {n}).\n"
                                               f"-- Fonte: {d['fonte']}. Roda como a pessoa que abriu o app (.obo.sql).\n"
                                               + d["sql"].strip().rstrip(";") + "\n")
    arqs["client/src/pages/painel/spec.ts"] = spec_ts(spec, fic)
    for nome in ("formato.ts", "PainelPage.tsx", "Forma.tsx"):
        arqs[f"client/src/pages/painel/{nome}"] = (MODELO_APPKIT / nome).read_text(encoding="utf-8")
    for nome, pre, fim in (("motor.js", "/* eslint-disable */\n" + CABECALHO_TS, "export default Motor;\n"), ("motor.css", "", ""), ("react_modelo/motor.d.ts", "", "")):
        arqs[f"client/src/pages/painel/{pathlib.Path(nome).name}"] = pre + (MOTOR / nome).read_text(encoding="utf-8") + fim
    descr = {"config/queries": "a consulta do dataset, igual ao `painel.yml`; roda como a pessoa",
             "spec.ts": "páginas, widgets, cores e o SQL para o rodapé (sem número de dado)",
             "formato.ts": "formato pt-BR, valor do KPI e pivô das séries (mesmas regras do HTML)",
             "Forma.tsx": "cascata, mapa de calor, barra com meta, gráficos lado a lado e cartão com tendência",
             "motor.": "o desenho dessas formas, o mesmo do HTML",
             "PainelPage.tsx": "a página: abas, KPIs, gráficos do AppKit, \"ver tabela\" e de onde vem cada número"}
    linhas = [f"| `{c}` | {next(v for k, v in descr.items() if k in c)} |" for c in sorted(arqs)]
    nome_app = re.sub(r"[^a-z0-9-]+", "-", spec["titulo"].lower().encode("ascii", "ignore").decode()).strip("-")[:30] or "painel"
    arqs["LEIA.md"] = LEIA_APPKIT.format(titulo=spec["titulo"], arquivos="\n".join(linhas), nome_app=nome_app)
    return arqs


def cmd_appkit(pasta: pathlib.Path):
    spec, _ = ler(pasta)
    destino = pasta / "appkit"
    for rel, txt in gerar_appkit(spec).items():
        f = destino / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(txt, encoding="utf-8")
    print(f"{destino} gerado")


# ---------- exemplo fictício ----------

def _repartir(nomes, pesos, fim) -> list:
    """Reparte o saldo e a quantidade do último mês entre os produtos, sem sobra."""
    sv, sq = sum(v for v, _ in pesos), sum(q for _, q in pesos)
    vs, qs = [round(fim[1] * v / sv, 2) for v, _ in pesos], [round(fim[2] * q / sq) for _, q in pesos]
    vs[0], qs[0] = round(fim[1] - sum(vs[1:]), 2), fim[2] - sum(qs[1:])
    return list(zip(nomes, vs, qs))


def dados_exemplo() -> dict:
    """Números fictícios e determinísticos, só para mostrar o desenho (a H2 troca isso pelo warehouse)."""
    rnd = random.Random(20261215)
    meses = [f"{a}-{m:02d}" for a, m in [(2026, k) for k in range(1, 13)]]
    faixas = ["1 a 30 dias", "31 a 60 dias", "61 a 90 dias", "91 a 180 dias", "acima de 180 dias"]
    formas = ["boleto", "cartão de crédito", "débito em conta", "PIX"]
    safras = [f"2025-{m:02d}" for m in range(1, 13, 2)]
    ds = {}

    def add(nome, colunas, linhas, sql_fonte):
        ds[nome] = {"colunas": colunas, "linhas": linhas, "executado_em": "2026-12-15T21:00:00-03:00",
                    "hash": hashlib.sha256(json.dumps(linhas, ensure_ascii=False).encode()).hexdigest()[:16]}

    saldo, pend, ev = 41_500_000.0, 18_200, []
    for m in meses:
        saldo *= 1 + rnd.uniform(-0.035, 0.05)
        pend = int(pend * (1 + rnd.uniform(-0.03, 0.045)))
        ev.append([m, round(saldo, 2), pend, round(rnd.uniform(0.27, 0.36), 4)])
    pesos = [0.38, 0.22, 0.14, 0.14, 0.12]
    fx = []
    for e in ev[-6:]:      # as faixas somam o saldo do mês, e o percentual acima de 60 dias sai delas
        partes = [p * rnd.uniform(0.9, 1.1) for p in pesos]
        vs = [round(e[1] * p / sum(partes), 2) for p in partes]
        vs[0] = round(e[1] - sum(vs[1:]), 2)
        e[3] = round(sum(vs[2:]) / e[1], 4)
        fx += [[e[0], f, v] for f, v in zip(faixas, vs)]
    add("ds_evolucao", ["mes", "saldo_em_aberto", "pendencias_em_aberto", "pct_saldo_acima_60_dias"], ev, None)
    add("ds_faixa", ["mes", "faixa_atraso", "saldo_em_aberto"], fx, None)
    rec = []
    for m in meses[-6:]:
        for c, base in zip(formas, [2.1e6, 1.4e6, 0.9e6, 0.6e6]):
            rec.append([m, c, round(base * rnd.uniform(0.8, 1.25), 2)])
    add("ds_recuperacao", ["mes", "forma_pagamento", "valor_recuperado"], rec, None)
    add("ds_safra", ["safra", "taxa_recuperacao"], [[s, round(rnd.uniform(0.42, 0.78), 4)] for s in safras], None)
    prod = ["Vida Individual", "Vida Prestamista", "Vida em Grupo", "Acidentes Pessoais", "Funeral"]
    add("ds_produto", ["produto", "saldo_em_aberto", "pendencias_em_aberto", "ticket_medio_pendencia"],
        [[p, v, q, round(v / q, 2)] for p, v, q in _repartir(prod, [(rnd.uniform(3e6, 16e6), rnd.randint(1500, 7000)) for _ in prod], ev[-1])], None)
    return {"gerado_em": "2026-12-15", "origem": "gerador fictício (painel_html.py exemplo)", "ficticio": True, "datasets": ds}


def cmd_exemplo():
    EXEMPLO.mkdir(parents=True, exist_ok=True)
    dados = dados_exemplo()
    (EXEMPLO / "dados.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    spec, _ = ler(EXEMPLO)
    achados = [a for a in checar(spec, dados) if a["nivel"] == "erro"]
    if achados:
        sys.exit("exemplo com erro: " + "; ".join(f"{a['codigo']} {a['onde']}" for a in achados))
    (EXEMPLO / "painel.html").write_text(desenhar(spec, dados), encoding="utf-8")
    cmd_appkit(EXEMPLO)
    cmd_variantes(EXEMPLO)
    print(f"exemplo gerado em {EXEMPLO.relative_to(RAIZ)}")


# ---------- testes ----------

JS_AUSENTE = """
const ls = [{d: '2027-01-12', f: 'código', v: 0.9}, {d: '2027-01-12', f: 'barreira', v: 1}, {d: '2027-01-13', f: 'barreira', v: 1}];
const p = F.pivotar(ls, 'd', 'f', 'v');
const l = F.opcoesVertical(p.dados, 'd', p.series, ['a', 'b'], {linha: true, eixo_zero: false});
const b = F.opcoesVertical(p.dados, 'd', p.series, ['a', 'b'], {linha: false, empilhada: true, eixo_zero: false});
const h = F.opcoesDeitada([{c: 'x', v: 1}, {c: 'y', v: 3}, {c: 'z', v: null}], 'c', 'v', 'V', 'a', {});
const n = F.opcoesDeitada([{c: 'x', v: 1}, {c: 'y', v: 3}], 'c', 'v', 'V', 'a', {ordenar: 'nao'});
console.log(JSON.stringify([l.series[0].data, l.series[0].name, l.yAxis.scale, b.yAxis.scale, b.series[0].stack,
  h.yAxis.data, h.series[0].data, n.yAxis.data]));
"""


def casos_cartao(formato: str) -> list[tuple[str, bool]]:
    """Cartão com dado faltando (22/12): a conta e o aviso, iguais no Python e no formato.ts."""
    cols, soma = ["mes", "forma", "v"], {"coluna": "v", "agregacao": "soma"}
    cheio = [["2026-11", "boleto", 10], ["2026-11", "PIX", 5], ["2026-12", "boleto", 8], ["2026-12", "PIX", 4]]
    serie, comp = [["2026-10", 7], ["2026-11", 9], ["2026-12", 6]], {"coluna": "v", "comparacao": "anterior"}
    SE_ZERO = " Se é zero, a consulta precisa trazer 0."
    itens = [
        ("completo soma sem aviso", soma, cols, cheio, [27, None, ""]),
        ("valor nulo na soma não vira total", soma, cols, cheio[:3] + [["2026-12", "PIX", None]], [None, None, "Falta o valor em 1 de 4 linhas."]),
        ("linha que não veio é avisada", soma, cols, cheio[:3], [23, None, "Falta a linha de PIX em 2026-12." + SE_ZERO]),
        ("zero de verdade não é falta", soma, cols, cheio[:3] + [["2026-12", "PIX", 0]], [23, None, ""]),
        ("sem coluna de período, não há linha esperada", soma, ["forma", "v"], [["boleto", 10], ["PIX", 5]], [15, None, ""]),
        ("sem corte, não há linha esperada", soma, ["mes", "v"], serie, [22, None, ""]),
        ("mais de 3 faltas são resumidas", soma, cols, cheio[:1] + [[f"2026-0{k}", "PIX", 1] for k in range(1, 6)],
         [15, None, "Falta a linha de boleto em 2026-01; boleto em 2026-02; boleto em 2026-03 e mais 3." + SE_ZERO]),
        ("último valor nulo fica incompleto", comp, ["mes", "v"], serie[:2] + [["2026-12", None]], [None, None, "A última linha veio sem valor."]),
        ("anterior nulo tira a comparação, e diz", comp, ["mes", "v"], [serie[0], ["2026-11", None], serie[2]], [6, None, "Sem comparação: a linha anterior veio sem valor."]),
        ("último com anterior compara sem aviso", comp, ["mes", "v"], serie, [6, 9, ""]),
        ("do mês mais novo para o mais antigo, o último ainda é o mais novo", comp, ["mes", "v"], serie[::-1], [6, 9, ""]),
        ("consulta de linha única sem valor", {"coluna": "v", "agregacao": "unico"}, ["v"], [[None]], [None, None, "A consulta veio sem valor."]),
    ]
    casos, pares = [], []
    for nome, w, cs, ls, espera in itens:
        ds = {"colunas": cs, "linhas": ls}
        try:
            r = [*valor_kpi(w, ds), aviso_kpi(w, ds)]
        except (TypeError, NameError):
            r = None
        casos.append((f"cartão: {nome}", r == espera))
        pares.append([linhas_dict(ds), w["coluna"], w.get("agregacao", "ultimo"), w.get("comparacao")])
    js = "console.log(JSON.stringify(" + json.dumps(pares, ensure_ascii=False) + ".map(([l, c, a, p]) => { const r = F.valorKpi(l, c, a, p ?? undefined); return [r.valor, r.anterior, r.aviso]; })));"
    r = rodar_formato_ts(formato, js)
    if r is not None:
        casos.append(("cartão: o app React dá os mesmos valores e avisos (Node)", r == [e for *_, e in itens]))
    return casos


def rodar_formato_ts(formato: str, js: str):
    """O que o script imprime, rodando o formato.ts no Node; None quando a máquina não tem Node que leia TypeScript."""
    with tempfile.TemporaryDirectory() as t:
        f = pathlib.Path(t) / "formato.ts"
        f.write_text(formato, encoding="utf-8")
        try:
            r = subprocess.run(["node", "--input-type=module", "-e", f"import * as F from {json.dumps(f.as_uri())};\n{js}"], capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired):
            return None
    if "ERR_UNKNOWN_FILE_EXTENSION" in r.stderr:
        return None
    return json.loads(r.stdout) if r.returncode == 0 else r.stderr[-300:]


def casos_formato_ts(formato: str, pagina: str) -> list[tuple[str, bool]]:
    """Dado ausente é ausente (L159). Roda o formato.ts de verdade quando o Node da máquina lê TypeScript (22.18 ou mais)."""
    casos = [("appkit: todo gráfico usa as séries prontas, sem o zero que o AppKit põe no dado ausente",
              "options: opcoesVertical(" in pagina and "options={opcoesDeitada(" in pagina and "data: dados.map((d) => num(d[s]))" in formato)]
    with tempfile.TemporaryDirectory() as t:
        f = pathlib.Path(t) / "formato.ts"
        f.write_text(formato, encoding="utf-8")
        js = f"import * as F from {json.dumps(f.as_uri())};\n{JS_AUSENTE}"
        try:
            r = subprocess.run(["node", "--input-type=module", "-e", js], capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired):
            r = None
    if r is None or "ERR_UNKNOWN_FILE_EXTENSION" in r.stderr:
        print("aviso: sem Node que leia TypeScript; o formato.ts foi conferido só pelo texto")
        return casos
    casos.append(("appkit: no Node, dia sem medição é null, a série guarda o nome e a barra segue a ordem do HTML",
                  r.returncode == 0 and json.loads(r.stdout) == [[0.9, None], "código", True, False, "total",
                                                                 ["z", "x", "y"], [None, 1, 3], ["y", "x"]]))
    return casos


def testar() -> bool:
    casos = []
    spec = yaml.safe_load((EXEMPLO / "painel.yml").read_text(encoding="utf-8"))
    dados = dados_exemplo()
    cods = lambda s, d=dados: {a["codigo"] for a in checar(s, d) if a["nivel"] == "erro"}
    casos.append(("exemplo passa sem erro", cods(spec) == set()))

    def muda(f):
        s = json.loads(json.dumps(spec))
        f(s)
        return s
    casos.append(("H01 dataset inexistente", "H01" in cods(muda(lambda s: s["paginas"][0]["widgets"][0].update(dataset="ds_nao")))))
    casos.append(("H03 coluna que o dataset não tem", "H03" in cods(muda(lambda s: s["paginas"][0]["widgets"][0].update(coluna="xx")))))
    casos.append(("H04 KPI sem ficha", "H04" in cods(muda(lambda s: s["paginas"][0]["widgets"][0].update(kpi="inventado")))))
    casos.append(("H05 saldo semiaditivo somado", "H05" in cods(muda(lambda s: s["paginas"][0]["widgets"][0].update(agregacao="soma")))))
    h06 = lambda c, sql=None: "H06" in {a["codigo"] for a in checar({"datasets": {"d": {"sql": sql or f"SELECT {c}, count(*) AS qtd FROM t GROUP BY 1"}}}, {"datasets": {"d": {"colunas": [c, "qtd"], "linhas": [["x", 1]]}}})}      # noqa: E731
    casos.append(("H06 pega cliente_nome, CEP e nome completo, como a migração", all(map(h06, ("cliente_nome", "corretor_nome", "cep", "logradouro", "nome_completo", "e_mail")))))
    casos.append(("H06 pega a coluna que o SELECT * trouxe", h06("cliente_nome", "SELECT * FROM t") and not h06("uf", "SELECT * FROM t")))
    casos.append(("H06 deixa passar o que não é de pessoa e a contagem de inválidos", not any(map(h06, ("produto_nome", "canal_nome", "pct_cpf_invalido", "clientes"))) and not h06("uf", "SELECT uf, count(DISTINCT cliente_sk) AS qtd FROM cliente GROUP BY 1")))
    casos.append(("H06 identificador pessoal no SQL", "H06" in cods(muda(lambda s: s["datasets"]["ds_evolucao"].update(sql="select cliente_id from x")))))
    casos.append(("H07 número escrito no título", "H07" in cods(muda(lambda s: s["paginas"][0]["widgets"][0].update(titulo="Saldo de R$ 42 mi")))))
    casos.append(("H07 aceita ano e nome de coluna", "H07" not in cods(muda(lambda s: s["paginas"][0]["widgets"][0].update(titulo="Saldo em 2026 (faixa_60)")))))
    casos.append(("H10 tipo desconhecido (pizza)", "H10" in cods(muda(lambda s: s["paginas"][0]["widgets"][0].update(tipo="pizza")))))
    def com(**w):
        base = {"titulo": "t", "dataset": "ds_recuperacao", "x": "mes", "y": "valor_recuperado", "formato": "moeda", "largura": 6}
        return muda(lambda s: s["paginas"][0]["widgets"].append({**base, **w}))
    aditivo = next(k for k, v in fichas().items() if v["aditividade"] == "aditivo")
    saldo = next(k for k, v in fichas().items() if v["aditividade"] == "semiaditivo")
    boas = {"cascata": {"kpi": aditivo}, "calor": {"serie": "forma_pagamento"}, "meta": {"meta": "valor_recuperado"}, "multiplos": {"serie": "forma_pagamento"}, "tendencia": {}}
    casos.append(("formas novas passam no checador, com os campos que pedem", all(cods(com(tipo=t, **c)) == set() for t, c in boas.items())))
    casos.append(("H15 forma sem o campo que ela pede, ou com dois valores", all("H15" in cods(com(tipo=t)) for t in ("calor", "meta", "multiplos"))
                  and "H15" in cods(com(tipo="tendencia", y=["valor_recuperado", "mes"]))))
    casos.append(("H05 cascata de saldo, que não se soma", "H05" in cods(com(tipo="cascata", kpi=saldo)) and "H04" in cods(com(tipo="cascata"))))
    casos.append(("H03 meta que o dataset não devolve", "H03" in cods(com(tipo="meta", meta="nao_tem"))))
    nova = desenhar(com(tipo="meta", meta="valor_recuperado", rotulos={"valor_recuperado": "Recuperado"}), dados)
    casos.append(("só o painel com forma nova leva o motor", "const Motor" in nova and '"papel": "meta"' in nova and "const Motor" not in desenhar(spec, dados)))
    casos.append(("H11 dataset sem fonte", "H11" in cods(muda(lambda s: s["datasets"]["ds_evolucao"].pop("fonte")))))
    d2 = json.loads(json.dumps(dados))
    d2["datasets"]["ds_evolucao"]["linhas"] = []
    casos.append(("H02 dataset vazio", "H02" in cods(spec, d2)))
    d3 = json.loads(json.dumps(dados))
    d3["datasets"]["ds_safra"]["linhas"][0][1] = 63.5
    casos.append(("H09 percentual fora de 0 a 1", "H09" in cods(spec, d3)))
    d4 = json.loads(json.dumps(dados))
    d4["datasets"]["ds_recuperacao"]["linhas"] += [["2026-12", f"forma {k}", 1.0] for k in range(6)]
    casos.append(("H08 mais de 8 categorias avisa", any(a["codigo"] == "H08" for a in checar(spec, d4))))
    casos.append(("H13 SQL com escrita", "H13" in cods(muda(lambda s: s["datasets"]["ds_evolucao"].update(sql="DROP TABLE x")))))
    casos.append(("H13 dois comandos", "H13" in cods(muda(lambda s: s["datasets"]["ds_evolucao"].update(sql="SELECT 1; SELECT 2")))))
    casos.append(("H13 aceita WITH e comentário", "H13" not in cods(muda(lambda s: s["datasets"]["ds_evolucao"].update(sql="-- nota\nWITH a AS (SELECT 1) SELECT * FROM a")))))
    d6 = json.loads(json.dumps(dados))
    d6["datasets"]["ds_safra"]["linhas"] = [["s", 0.5]] * (MAX_LINHAS + 1)
    casos.append(("H14 dataset grande demais", "H14" in cods(spec, d6)))
    casos.append(("tipar converte número e mantém texto",
                  tipar([{"m": "2026-01-01", "v": "10", "p": "0.25"}], ["m", "v", "p"]) == [["2026-01-01", 10, 0.25]]))
    # contraprova de 23/12: a linha repetida virava queda em alta
    def repete(valor=None, hash_novo=True):
        d = json.loads(json.dumps(dados))
        ds = d["datasets"]["ds_recuperacao"]
        nova_linha = list(next(l for l in ds["linhas"] if l[:2] == ["2026-12", "boleto"]))
        nova_linha[2] = nova_linha[2] if valor is None else valor
        ds["linhas"].append(nova_linha)
        if hash_novo:
            ds["hash"] = hash_linhas(ds["linhas"])
        return d
    chave = lambda *c: muda(lambda s: s["datasets"]["ds_recuperacao"].update(chave=list(c)))
    det = [a["detalhe"] for a in checar(spec, repete()) if a["codigo"] == "H16"]
    casos.append(("H16 linha repetida, dizendo qual", det == ["2026-12 · boleto (chave: mes, forma_pagamento)"]))
    casos.append(("H16 mesma parte com dois valores também é repetida", "H16" in cods(spec, repete(1.0))))
    fino = repete(1.0)
    ds_f = fino["datasets"]["ds_recuperacao"]
    ds_f["colunas"] = ds_f["colunas"] + ["loja"]
    ds_f["linhas"] = [l + [k] for k, l in enumerate(ds_f["linhas"])]
    casos.append(("H16 grão mais fino passa quando a chave é declarada, e só então",
                  "H16" in cods(spec, fino) and cods(chave("mes", "forma_pagamento", "loja"), fino) == set()))
    casos.append(("H16 chave declarada também pega a repetição", "H16" in cods(chave("mes", "forma_pagamento"), repete())))
    casos.append(("H16 chave não aceita o valor medido nem coluna que não existe",
                  "H16" in cods(chave("mes", "forma_pagamento", "valor_recuperado"), repete(1.0)) and "H16" in cods(chave("mes", "xx"))))
    sem_uso = muda(lambda s: [p.update(widgets=[w for w in p["widgets"] if w.get("dataset") != "ds_recuperacao"]) for p in s["paginas"]])
    casos.append(("H16 não olha dataset que nenhum widget mostra", "H16" not in cods(sem_uso, repete())))
    ano = json.loads(json.dumps(dados))
    ano["datasets"]["ds_evolucao"]["linhas"] = [[2020 + k, *l[1:]] for k, l in enumerate(ano["datasets"]["ds_evolucao"]["linhas"])]
    casos.append(("H16 eixo em número, como o ano, identifica a linha", "H16" not in cods(spec, ano)))
    como_texto = muda(lambda s: s["paginas"][0]["widgets"].append(
        {"tipo": "tabela", "titulo": "Lojas", "dataset": "ds_recuperacao", "colunas": ["mes", {"coluna": "loja", "formato": "texto"}]}))
    casos.append(("H16 número que a tabela mostra como texto identifica a linha", "H16" not in cods(como_texto, fino)))
    ano["datasets"]["ds_evolucao"]["linhas"][1][0] = 2020
    casos.append(("H16 eixo em número repetido é pego", "H16" in cods(spec, ano)))
    with tempfile.TemporaryDirectory() as t:
        p = pathlib.Path(t)
        (p / "painel.yml").write_text((EXEMPLO / "painel.yml").read_text(encoding="utf-8"), encoding="utf-8")
        for d8, cod, nome in ((repete(), "H16", "conferir reprova painel já desenhado com linha repetida"),
                              (repete(hash_novo=False), "hash das linhas", "conferir pega dado mudado depois da consulta")):
            (p / "dados.json").write_text(json.dumps(d8, ensure_ascii=False), encoding="utf-8")
            (p / "painel.html").write_text(desenhar(spec, d8), encoding="utf-8")
            casos.append((nome, any(cod in x for x in conferir(p))))
        falso = lambda sql: ("SUCCEEDED", "", [{"mes": "2026-01-01", "saldo_em_aberto": "1.5"}])
        d7 = consultar(p, executar=falso, agora="2026-12-15T22:00:00-03:00")
        casos.append(("consultar grava só o agregado, tipado e com hash",
                      d7["datasets"]["ds_evolucao"]["linhas"] == [["2026-01-01", 1.5]] and not d7["ficticio"]
                      and len(d7["datasets"]["ds_evolucao"]["hash"]) == 16))
        pessoal = lambda sql: ("SUCCEEDED", "", [{"cpf": "1", "v": "2"}])
        try:
            consultar(p, executar=pessoal)
            barrou = False
        except SystemExit:
            barrou = True
        casos.append(("consultar barra coluna pessoal no resultado", barrou))
    app = gerar_appkit(spec)
    casos.append(("appkit: um .obo.sql por dataset, com o SQL do painel.yml",
                  all(app[f"config/queries/{n}.obo.sql"].endswith(d["sql"].strip().rstrip(";") + "\n") for n, d in spec["datasets"].items())
                  and len([k for k in app if k.startswith("config/queries/")]) == len(spec["datasets"])))
    numeros = {repr(v) for ds in dados["datasets"].values() for l in ds["linhas"] for v in l
               if isinstance(v, float) or (isinstance(v, int) and abs(v) >= 1000 and not 1900 <= v <= 2100)}
    codigo = "".join(v for k, v in app.items() if k.endswith((".ts", ".tsx")))
    casos.append(("appkit: nenhum número do dado no código React", not any(n in codigo for n in numeros)))
    casos.append(("appkit: cores da marca e ficha do KPI no spec.ts",
                  all(c in app["client/src/pages/painel/spec.ts"] for c in marca.SERIES) and "ficha: saldo_em_aberto" in app["client/src/pages/painel/spec.ts"]))
    solto = json.loads(json.dumps(spec, ensure_ascii=False))
    next(w for _, w in widgets(solto) if w["tipo"] == "linha")["eixo_zero"] = False
    casos.append(("eixo_zero: false chega ao app React e muda o eixo da linha, e sem ele nada muda",
                  '"eixo_zero": false' in gerar_appkit(solto)["client/src/pages/painel/spec.ts"]
                  and '"eixo_zero"' not in app["client/src/pages/painel/spec.ts"]
                  and "o.eixo_zero === false" in app["client/src/pages/painel/formato.ts"]))
    casos.append(("appkit: determinístico", gerar_appkit(spec) == app))
    for nome_v, (f_v, _, _) in VARIANTES.items():
        v = f_v(spec)
        casos.append((f"variante {nome_v}: sem erro no checador e o mesmo SQL",
                      not [x for x in checar(v, dados) if x["nivel"] == "erro"] and v["datasets"] == spec["datasets"]))
    ex = var_executivo(spec)
    casos.append(("variante executivo: uma página, com todos os KPIs até quatro",
                  len(ex["paginas"]) == 1 and len(_kpis(ex)) == min(4, len(_kpis(spec)))))
    gr = var_graficos(spec)
    casos.append(("variante graficos: muda a forma de todo gráfico",
                  all(a["tipo"] != b["tipo"] or a.get("empilhada") != b.get("empilhada")
                      for (_, a), (_, b) in zip(widgets(spec), widgets(gr)) if a["tipo"] in ("linha", "barra", "barra_h"))))
    re_ = var_relatorio(spec)
    casos.append(("variante relatorio: uma página e uma tabela para cada gráfico",
                  len(re_["paginas"]) == 1 and len([w for _, w in widgets(re_) if w["tipo"] == "tabela"])
                  == len(_graficos(spec))
                  and all(any(t["dataset"] == g["dataset"] and t["tipo"] == "tabela" for _, t in widgets(re_))
                          for g in _graficos(spec))))
    casos.append(("variante: o yaml gerado relê igual", yaml.safe_load(_yaml(re_)) == re_))
    pag = app["client/src/pages/painel/PainelPage.tsx"]
    casos.append(("appkit: barra vertical explícita e barra_h horizontal (o 0.84 deita a barra sem orientation)",
                  'orientation="vertical"' in pag and 'orientation="horizontal"' in pag and "stack: 'total'" in app["client/src/pages/painel/formato.ts"]))
    casos.append(("appkit: o LEIA.md manda excluir node_modules do envio (L160)",
                  "`node_modules/**` em `sync.exclude`" in app["LEIA.md"]))
    casos += casos_formato_ts(app["client/src/pages/painel/formato.ts"], pag)
    sys.modules.setdefault("painel_html", sys.modules[__name__])
    import testes_desenho
    casos += testes_desenho.casos(spec, dados)
    casos += casos_cartao(app["client/src/pages/painel/formato.ts"])
    casos.append(("appkit: o cartão mostra o aviso e troca o número por Incompleto", "{aviso && (" in pag and "valor === null ? 'Incompleto'" in pag))
    try:
        gerar_appkit(muda(lambda s: s["datasets"]["ds_evolucao"].update(sql="DELETE FROM x")))
        barrou = False
    except SystemExit:
        barrou = True
    casos.append(("appkit: barra especificação com erro (H13)", barrou))
    casos.append(("variação de percentual em p.p.", fmt_delta(0.029, "percentual") == "2,9 p.p."))
    casos.append(("formato brasileiro", (fmt(41_234_567.0, "moeda"), fmt(0.3125, "percentual"), fmt(18234, "quantidade"))
                  == ("R$ 41,23 mi", "31,2%", "18.234")))
    with tempfile.TemporaryDirectory() as t:
        p = pathlib.Path(t)
        (p / "painel.yml").write_text((EXEMPLO / "painel.yml").read_text(encoding="utf-8"), encoding="utf-8")
        (p / "dados.json").write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
        h = desenhar(spec, dados)
        (p / "painel.html").write_text(h, encoding="utf-8")
        casos.append(("HTML autocontido (sem http em src, link ou import)",
                      not re.search(r'(src|href)="https?:|@import|<link ', h)))
        casos.append(("conferir passa no HTML recém-gerado", conferir(p) == []))
        (p / "painel.html").write_text(h.replace('data-valor="', 'data-valor="9', 1), encoding="utf-8")
        for nome, f, tem, nao in (("valor nulo", lambda ls, l: l.__setitem__(2, None), ">Incompleto</div>", None),
                                  ("linha ausente", lambda ls, l: ls.remove(l), "Falta a linha de boleto em 2026-12.", ">Incompleto</div>")):
            d2 = json.loads(json.dumps(dados))
            ls = d2["datasets"]["ds_recuperacao"]["linhas"]
            f(ls, next(l for l in ls if l[:2] == ["2026-12", "boleto"]))
            d2["datasets"]["ds_recuperacao"].pop("hash", None)
            q = pathlib.Path(t) / nome.replace(" ", "_")
            q.mkdir()
            (q / "painel.yml").write_text((EXEMPLO / "painel.yml").read_text(encoding="utf-8"), encoding="utf-8")
            (q / "dados.json").write_text(json.dumps(d2, ensure_ascii=False), encoding="utf-8")
            try:
                hf = desenhar(spec, d2)
                (q / "painel.html").write_text(hf, encoding="utf-8")
                ok = tem in hf and not (nao and nao in hf) and conferir(q) == []
                (q / "painel.html").write_text(re.sub(r'<div class="aviso".*?</div>', "", hf), encoding="utf-8")
                sem = any("aviso" in x for x in conferir(q))
            except TypeError:
                ok = sem = False
            casos.append((f"painel com {nome} sai com o aviso no cartão", ok))
            casos.append((f"conferir pega o aviso de {nome} apagado do HTML", sem))
        casos.append(("painel completo não tem aviso", 'class="aviso"' not in desenhar(spec, dados)))
        casos.append(("conferir pega KPI adulterado no HTML", any("KPI" in x for x in conferir(p))))
        d5 = json.loads(json.dumps(dados))
        d5["datasets"]["ds_safra"]["linhas"][0][1] = 0.5
        (p / "painel.html").write_text(h, encoding="utf-8")
        (p / "dados.json").write_text(json.dumps(d5, ensure_ascii=False), encoding="utf-8")
        casos.append(("conferir pega dado trocado depois do desenho", any("H12" in x for x in conferir(p))))
        casos.append(("desenho determinístico", desenhar(spec, dados) == h))
    falhas = 0
    for nome, ok in casos:
        print(f"{'ok   ' if ok else 'FALHA'} {nome}")
        falhas += not ok
    print(f"{len(casos) - falhas}/{len(casos)} testes passaram")
    return falhas == 0


def main():
    a = sys.argv[1:]
    cmd = a[0] if a else ""
    if cmd == "testar":
        sys.exit(0 if testar() else 1)
    if cmd == "exemplo":
        return cmd_exemplo()
    if cmd == "variantes" and len(a) > 1:
        return cmd_variantes(pathlib.Path(a[1]))
    if cmd == "escolher" and len(a) > 2:
        return cmd_escolher(pathlib.Path(a[1]), a[2])
    if cmd == "appkit" and len(a) > 1:
        return cmd_appkit(pathlib.Path(a[1]))
    if cmd == "consultar" and len(a) > 1:
        pasta = pathlib.Path(a[1])
        dados = consultar(pasta)
        (pasta / "dados.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        for n, d in dados["datasets"].items():
            print(f"{n}: {len(d['linhas'])} linha(s), hash {d['hash']}")
        return
    if cmd in ("checar", "desenhar", "conferir") and len(a) > 1:
        pasta = pathlib.Path(a[1])
        if cmd == "conferir":
            ruins = conferir(pasta)
            print("\n".join(ruins) if ruins else "conferência ok: o HTML carrega o dados.json e os KPIs batem")
            sys.exit(1 if ruins else 0)
        spec, dados = ler(pasta)
        achados = checar(spec, dados)
        for x in achados:
            print(f"{x['nivel'].upper():5} {x['codigo']} {x['onde']}: {x['texto']}{' (' + x['detalhe'] + ')' if x['detalhe'] else ''}")
        erros = [x for x in achados if x["nivel"] == "erro"]
        if cmd == "checar":
            print(f"{len(erros)} erro(s), {len(achados) - len(erros)} aviso(s)")
            sys.exit(1 if erros else 0)
        if erros:
            sys.exit("não desenho com erro na especificação")
        if dados is None:
            sys.exit("falta o dados.json")
        (pasta / "painel.html").write_text(desenhar(spec, dados), encoding="utf-8")
        print(f"{pasta / 'painel.html'} gerado")
        return
    sys.exit(__doc__)


if __name__ == "__main__":
    main()

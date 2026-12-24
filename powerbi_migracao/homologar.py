"""Homologação do relatório migrado contra o Power BI de origem: valores, indicadores, descrições e estrutura, numa
matriz de validação com parecer. Quando um valor não bate, o diagnóstico diz por que, com a evidência, e o que fazer;
o `refazer` relê a origem com as correções e homologa de novo, até um limite de rodadas.

Regras do parecer (nunca se aprova o que não foi conferido, L41):
- REPROVADO: algum item que bloqueia reprovou e não tem aceite do dono;
- NÃO CONCLUSIVO: nada reprovou, mas algum item que bloqueia não foi conferido (por exemplo, sem acesso ao Power BI);
- HOMOLOGADO COM RESSALVAS: só reprovou o que não bloqueia, há aceite do dono, ou falta uma prova do layout (layout.py);
- HOMOLOGADO: tudo o que bloqueia foi conferido e aprovado, e não há ressalva.

O aceite é do dono: `aceites` em decisoes.yml, com `motivo` e `aprovado_por`. O agente propõe; não aceita.

Toda diferença recebe uma classe (governanca/classes_diferenca.py). O código só sugere as que bloqueiam (defeito nosso,
contrato ambíguo, sem explicação); as que explicam (defeito na origem, defeito no antigo, mudança aprovada) são do dono,
em `classe` no aceite. Aceite sem `classe` é mudança aprovada."""
from __future__ import annotations

import csv
import datetime as dt
import json
import pathlib
import re
import sys
from collections import defaultdict

import desenho as Q

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "governanca"))
import classes_diferenca as K  # noqa: E402

APROVADO, REPROVADO, NAO_CONFERIDO, ACEITO, INFO = "aprovado", "reprovado", "não conferido", "aceito pelo dono", "informativo"
HOMOLOGADO, RESSALVAS, NAO_CONCLUSIVO, REPROVADO_P = "HOMOLOGADO", "HOMOLOGADO COM RESSALVAS", "NÃO CONCLUSIVO", "REPROVADO"
MAX_RODADAS = 3
# o que a causa já permite dizer; as outras causas são hipótese e ficam sem explicação
CLASSE_DA_CAUSA = {**dict.fromkeys(("sinal invertido", "escala de percentual", "linhas duplicadas na junção", "membro em branco", "total que não é a soma", "filtro aplicado diferente"), K.NOSSO),
                   "fórmula traduzida": K.NOSSO, "dados de dias diferentes": K.AMBIGUO, "dado diferente na origem": K.AMBIGUO}
CLASSE_DA_CATEGORIA = {"estrutura": K.NOSSO, "layout": K.NOSSO, "descrição": K.NOSSO, "descrição no catálogo": K.AMBIGUO}
VAZIO = (None, "", "(Blank)", "(Em branco)", "(blank)")


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def _casas(f: dict) -> int:
    """Casas que a tela mostra: é até aí que a pessoa compara os dois relatórios."""
    return (f.get("casas", 2) + 2) if f.get("t") == "percentual" else f.get("casas", 2) if f.get("t") == "numero" else 6


def _igual_na_tela(x, y, f) -> bool:
    a, b = _num(x), _num(y)
    return a is not None and b is not None and round(a, _casas(f)) == round(b, _casas(f))


def _texto(s) -> str:
    return re.sub(r"\s+", " ", str(s or "")).strip().rstrip(".").lower()


# ---------- o que cada coluna de consulta mostra ----------

def mapa_colunas(plano: dict) -> dict:
    """(dataset, coluna) → a coluna do visual, com a origem no modelo (medida ou coluna), o formato e a descrição."""
    m = {}
    for pg in plano["paginas"]:
        for v in pg["visuais"]:
            for ds in (v.get("dataset"), v.get("total")):
                for c in v.get("colunas", []):
                    if ds:
                        m.setdefault((ds, c["nome"]), {**c, "pagina": pg["titulo"], "visual": v.get("titulo") or c["rotulo"]})
    return m


# ---------- diagnóstico: por que não bate ----------

def diagnosticar(dif: list[dict], f: dict, extra: dict | None = None) -> dict:
    """Uma causa por visual, a partir dos números. dif: [{chave, databricks, power_bi}]. extra: sondas (datas)."""
    extra = extra or {}
    so_nosso = [d for d in dif if d["power_bi"] is None and d["databricks"] is not None]
    so_deles = [d for d in dif if d["databricks"] is None and d["power_bi"] is not None]
    pares = [(d, _num(d["databricks"]), _num(d["power_bi"])) for d in dif if _num(d["databricks"]) is not None and _num(d["power_bi"]) is not None]
    vaz = lambda ds: [d for d in ds if any(k in VAZIO for k in d["chave"])]      # noqa: E731

    def causa(c, ev, conf, quem, acao):
        return {"causa": c, "evidencia": ev, "confianca": conf, "quem": quem, "acao": acao}
    if extra.get("pbi_ultima_data") and extra.get("db_ultima_data") and str(extra["pbi_ultima_data"])[:10] != str(extra["db_ultima_data"])[:10]:
        return causa("dados de dias diferentes", f"último dia no Power BI {str(extra['pbi_ultima_data'])[:10]}, no Databricks {str(extra['db_ultima_data'])[:10]}", "alta", "dono",
                     "atualize o modelo do Power BI (ou espere a carga) e rode `refazer`; não mude a tradução por isso")
    if dif and len(vaz(so_nosso) + vaz(so_deles)) == len(so_nosso) + len(so_deles) and so_nosso + so_deles and not pares:
        return causa("membro em branco", f"{len(so_nosso) + len(so_deles)} linha(s) com chave vazia só de um lado", "alta", "agente",
                     "o Power BI esconde (ou mostra como 'Em branco') a linha sem dimensão: alinhe em decisoes.yml/filtros e rode `refazer`")
    if so_nosso or so_deles:
        return causa("linhas a mais ou a menos", f"{len(so_nosso)} só no Databricks, {len(so_deles)} só no Power BI (ex.: {(so_nosso + so_deles)[0]['chave']})", "média", "agente",
                     "filtro de página, de relatório ou de visual traduzido diferente, ou relação inativa: compare os filtros na LINHAGEM e corrija em decisoes.yml")
    if not pares:
        return causa("sem número para comparar", "valor vazio de um dos lados", "baixa", "agente", "confira se a medida devolve vazio no Power BI para este corte")
    if all(_igual_na_tela(a, b, f) for _, a, b in pares):
        return causa("arredondamento", f"{len(pares)} diferença(s) menores que a última casa mostrada ({_casas(f)} casas)", "alta", "ninguém",
                     "a tela mostra o mesmo número; nada a refazer")
    if all(abs(a + b) <= 1e-6 * max(abs(b), 1) for _, a, b in pares):
        return causa("sinal invertido", "cada valor é o oposto do outro", "alta", "agente", "a medida traduzida troca o sinal (estorno, débito × crédito): corrija em decisoes.yml/medidas")
    razoes = [a / b for _, a, b in pares if b]
    if razoes and max(razoes) - min(razoes) <= 1e-6 * max(abs(r) for r in razoes):
        k = razoes[0]
        if abs(k - 100) < 1e-6 or abs(k - 0.01) < 1e-9:
            return causa("escala de percentual", f"o Databricks é {k:g} × o Power BI em todas as linhas", "alta", "agente", "a medida já sai em fração no Power BI e a máscara multiplica por 100: ajuste o formato ou a conta")
        if abs(k - round(k)) < 1e-6 and round(k) >= 2:
            return causa("linhas duplicadas na junção", f"o Databricks é {round(k)} × o Power BI em todas as linhas", "alta", "agente",
                         "a junção com uma dimensão repete linhas (chave não única ou relação muitos-para-muitos): confira a chave na LINHAGEM e corrija a fonte em decisoes.yml/fontes")
        return causa("fator constante", f"o Databricks é {k:.6g} × o Power BI em todas as linhas", "média", "agente", "unidade, moeda ou filtro proporcional: confira a coluna de origem e a medida")
    total = [p for p in pares if not p[0]["chave"]]
    if total and len(pares) == len(total) and extra.get("cortes_iguais"):
        return causa("total que não é a soma", "os cortes batem e só o total difere", "alta", "agente",
                     "a medida não soma no total (semiaditiva, distinta ou com ALL): traduza o total à parte em decisoes.yml/medidas")
    return causa("tradução da medida", f"{len(pares)} valor(es) diferentes sem padrão (ex.: {pares[0][1]} × {pares[0][2]})", "média", "agente",
                 "reescreva a medida em decisoes.yml/medidas, com o DAX e o SQL ao lado, e rode `refazer`; a resposta entra marcada para conferir")


def triangulo(dif: list[dict], d: dict) -> dict:
    """Terceiro lado: a mesma consulta sobre os dados de dentro do .pbix. Diz se o erro é do dado ou da fórmula."""
    import migrar as M
    if d["causa"] == "arredondamento" or not dif or not all("arquivo" in c for c in dif):
        return d
    if all(M._bate(c["arquivo"], c["power_bi"]) for c in dif):
        return {"causa": "dado diferente na origem", "evidencia": f"com os dados de dentro do .pbix, a mesma consulta dá o número do Power BI nos {len(dif)} valor(es)", "confianca": "alta", "quem": "dono",
                "acao": "a fórmula está certa; o Databricks tem outro dado: compare a carga e a data da última atualização do modelo"}
    if all(M._bate(c["arquivo"], c["databricks"]) for c in dif):
        ev = "com os dados de dentro do .pbix, a consulta repete o número do Databricks: o dado é igual, e a diferença é da fórmula"
        return {**d, "confianca": "alta", "quem": "agente", "evidencia": f"{d['evidencia']}; {ev}", **({"causa": "fórmula traduzida"} if d["causa"] in ("tradução da medida", "fator constante") else {}),
                **({"acao": "reescreva a medida em decisoes.yml/medidas e rode `refazer`"} if d["quem"] != "agente" else {})}
    return d


# ---------- a matriz ----------

def _item(id_, cat, alvo, pbi, db, res, bloqueia, ev="", diag=None):
    return {"id": id_, "categoria": cat, "item": alvo, "power_bi": "" if pbi is None else str(pbi), "databricks": "" if db is None else str(db),
            "resultado": res, "bloqueia": bloqueia, "evidencia": ev, "diagnostico": diag}


def valores(plano, comps, fora, mapa) -> list[dict]:
    """Um item por coluna de valor de cada visual: 'n de n iguais', e o diagnóstico quando não bate."""
    grupos = defaultdict(list)
    for c in comps:
        grupos[(c["dataset"], c["coluna"])].append(c)
    out = []
    for (ds, col), cs in grupos.items():
        info = mapa.get((ds, col), {"rotulo": col, "f": {}, "pagina": "", "visual": ds})
        alvo = f"{info['pagina']} / {info['visual']} · {info['rotulo']}"
        dif = [c for c in cs if not c["igual"]]
        if not dif:
            out.append(_item(f"V:{ds}:{col}", "valor", alvo, f"{len(cs)} valores", f"{len(cs)} valores", APROVADO, True, f"{len(cs)} de {len(cs)} iguais"))
            continue
        cortes = [c for c in cs if c["chave"]]
        d = triangulo(dif, diagnosticar(dif, info.get("f") or {}, {**(plano.get("_sondas") or {}), "cortes_iguais": cortes and all(c["igual"] for c in cortes)}))
        res, bloq = (APROVADO, True) if d["causa"] == "arredondamento" else (REPROVADO, True)
        ex = dif[0]
        out.append(_item(f"V:{ds}:{col}", "valor", alvo, ex["power_bi"], ex["databricks"], res, bloq,
                         f"{len(cs) - len(dif)} de {len(cs)} iguais; ex.: {' · '.join(map(str, ex['chave'])) or 'total'}", d))
    for x in fora:
        out.append(_item(f"V:{x.split(':')[0]}", "valor", x, None, None, NAO_CONFERIDO, True, x))
    return out


def indicadores(inv, plano, mapa, itens_valor) -> list[dict]:
    """Cada medida do Power BI usada no relatório: migrada, com o mesmo formato e o mesmo nome, e com valores conferidos."""
    usadas = {}
    for (ds, _), c in mapa.items():
        o = c.get("origem") or {}
        if o.get("t") == "med":
            usadas.setdefault(o["nome"], []).append((ds, c))
    pend = {f["visual"] for f in plano["fidelidade"] if f["estado"] == Q.PENDENTE}
    medidas = {n: x for t in inv["modelo"]["tabelas"].values() for n, x in t["medidas"].items()}
    em_visual = {c["nome"] for pg in inv["relatorio"]["paginas"] for v in pg["visuais"] for cs in v.get("papeis", {}).values() for c in cs if c.get("t") == "med"}
    out = []
    for n in sorted(em_visual - set(usadas)):
        out.append(_item(f"I:{n}:migrada", "indicador", n, "no relatório", "fora", REPROVADO, True, "a medida aparece num visual do Power BI e em nenhum visual migrado" + (" (visual pendente)" if pend else "")))
    por_id = {i["id"]: i for i in itens_valor}
    for n, us in sorted(usadas.items()):
        out.append(_item(f"I:{n}:migrada", "indicador", n, "no relatório", f"{len({d for d, _ in us})} consulta(s)", APROVADO, True))
        fs = medidas.get(n, {}).get("formato")
        esperado = Q.formato(fs, "num")
        r = [c["f"] for _, c in us if c["f"].get("t") not in ("ano",)]
        ok = all({k: v for k, v in f.items()} == esperado for f in r)
        out.append(_item(f"I:{n}:formato", "indicador", n, fs or "(sem máscara)", json.dumps(r[0], ensure_ascii=False) if r else "", APROVADO if ok else REPROVADO, False,
                         "" if ok else f"esperado {json.dumps(esperado, ensure_ascii=False)}"))
        rot = {c["rotulo"] for _, c in us}
        out.append(_item(f"I:{n}:nome", "indicador", n, n, " · ".join(sorted(rot)), INFO, False, "o rótulo do visual pode renomear a medida; confira se o nome que a pessoa lê é o mesmo"))
        vs = [por_id.get(f"V:{d}:{c['nome']}") for d, c in us]
        vs = [v for v in vs if v]
        if not vs:
            out.append(_item(f"I:{n}:valor", "indicador", n, None, None, NAO_CONFERIDO, True, "nenhum valor desta medida foi comparado"))
        else:
            rs = {v["resultado"] for v in vs}
            res = next((r for r in (REPROVADO, NAO_CONFERIDO, ACEITO) if r in rs), APROVADO)
            out.append(_item(f"I:{n}:valor", "indicador", n, "", "", res, True, f"{sum(v['resultado'] == APROVADO for v in vs)} de {len(vs)} visuais com os valores iguais"))
            out[-1]["vem_de"] = next((v["id"] for v in vs if v["resultado"] == res), None)
    return out


def descricoes(inv, plano, mapa, html: str, painel: str, catalogo=None) -> list[dict]:
    """Descrição de cada medida e coluna usada: chegou às entregas? E a descrição do Power BI bate com a do Unity Catalog?"""
    out, vistos = [], set()
    for (_, _), c in mapa.items():
        o = c.get("origem") or {}
        if o.get("t") not in ("med", "col") or (o["t"], o["tabela"], o["nome"]) in vistos:
            continue
        vistos.add((o["t"], o["tabela"], o["nome"]))
        t = inv["modelo"]["tabelas"].get(o["tabela"], {})
        x = ((t.get("medidas") if o["t"] == "med" else t.get("colunas")) or {}).get(o["nome"], {})
        d = x.get("descricao") or ""
        alvo = f"{o['tabela']}[{o['nome']}]"
        if not d:
            out.append(_item(f"D:{alvo}", "descrição", alvo, "(sem descrição)", c.get("descricao") or "", INFO, False, "o Power BI não descreve este campo"))
        else:
            esc = json.dumps(d, ensure_ascii=False)[1:-1]
            no_html = c.get("descricao") == d and (d in html or esc in html)
            no_aibi = o["t"] == "col" or d in painel or esc in painel          # o AI/BI descreve o visual pelas medidas; coluna de eixo não tem onde
            onde = "no HTML (ao passar o mouse)" + (" e no AI/BI (descrição do visual)" if o["t"] == "med" else "")
            out.append(_item(f"D:{alvo}", "descrição", alvo, d, c.get("descricao") or "", APROVADO if no_html and no_aibi else REPROVADO, False,
                             onde if no_html and no_aibi else "a descrição do Power BI não chegou " + ("ao HTML" if not no_html else "ao AI/BI")))
        if o["t"] == "col" and catalogo:
            obj = (inv.get("linhagem") or {}).get(o["tabela"], {}).get("objeto") or (t.get("origem") or {}).get("objeto")
            if obj:
                out.append(_uc(f"U:{alvo}", alvo, d, catalogo, obj, x.get("fonte") or o["nome"]))
    if catalogo:
        for n, t in sorted(inv["modelo"]["tabelas"].items()):
            obj = (t.get("origem") or {}).get("objeto")
            if obj and any(o[1] == n for o in vistos):
                out.append(_uc(f"U:{n}", n, t.get("descricao") or "", catalogo, obj, None))
    return out


def _uc(id_, alvo, d, catalogo, obj, coluna):
    try:
        uc = catalogo(obj)
    except Exception as e:          # noqa: BLE001 — sem acesso ao catálogo é "não conferido", nunca "igual"
        return _item(id_, "descrição no catálogo", alvo, d, None, NAO_CONFERIDO, False, f"{obj}: {str(e)[:120]}")
    c = (uc.get("colunas") or {}).get(coluna) if coluna else uc.get("comentario")
    onde = f"{obj}.{coluna}" if coluna else obj
    if not d and not c:
        return _item(id_, "descrição no catálogo", alvo, "", "", INFO, False, f"{onde}: sem descrição dos dois lados")
    if _texto(d) == _texto(c):
        return _item(id_, "descrição no catálogo", alvo, d, c, APROVADO, False, onde)
    if not c:
        return _item(id_, "descrição no catálogo", alvo, d, "", REPROVADO, False, f"{onde}: só o Power BI descreve; leve a descrição ao Unity Catalog")
    if not d:
        return _item(id_, "descrição no catálogo", alvo, "", c, INFO, False, f"{onde}: só o Unity Catalog descreve; o relatório novo usa a do catálogo")
    return _item(id_, "descrição no catálogo", alvo, d, c, REPROVADO, False, f"{onde}: as duas descrições diferem; o dono escolhe uma")


def baseline(pasta) -> list[dict]:
    """A origem é a mesma da baseline do assessment? Se mudou no meio da migração, o relatório novo pode estar velho."""
    f = pasta / "assessment.json"
    if not f.exists():
        return [_item("B:baseline", "baseline", "assessment da origem", None, None, NAO_CONFERIDO, False, "sem assessment: rode `tudo` de novo")]
    d = json.loads(f.read_text(encoding="utf-8")).get("deriva") or []
    if not d:
        return [_item("B:baseline", "baseline", "origem igual à baseline", "", "", APROVADO, False, "assinatura do modelo e do relatório iguais às da primeira leitura")]
    return [_item(f"B:{k}", "baseline", x, "", "", REPROVADO, False, "a origem mudou desde a baseline: confira se a migração ainda vale; `assessment --nova-baseline` com o sim do dono")
            for k, x in enumerate(d)]


def ligacao(pasta, inv) -> list[dict]:
    """A origem do Power BI existe no Unity Catalog, com as colunas que ele lê? Não bloqueia: quem prova o número é o valor."""
    import catalogo_uc as C
    if not C.fontes(inv["modelo"]):
        return []
    r = C.ler(pasta)
    if not r:
        return [_item("L:catalogo", "linhagem", "origem no Unity Catalog", None, None, NAO_CONFERIDO, False, "rode `migrar.py linhagem` (só API)")]
    out = []
    if r["mesmo_workspace"] is False:
        out.append(_item("L:workspace", "linhagem", "workspace", "", "", NAO_CONFERIDO, False, "o Power BI aponta para outro workspace: confirme que a tabela é a mesma"))
    for x, u in r["objetos"].items():
        if not u["achado"]:
            out.append(_item(f"L:{x}", "linhagem", x, x, None, NAO_CONFERIDO, False, u["erro"]))
        else:
            out.append(_item(f"L:{x}", "linhagem", x, x, u["tipo"], APROVADO, False, f"linhagem não lida: {u['linhagem_erro']}" if u["linhagem_erro"] else C._camadas(u["niveis"])))
    for n, t in r["tabelas"].items():
        if t["ausentes"] is None:
            out.append(_item(f"C:{n}", "linhagem", f"colunas de {n}", "", "", NAO_CONFERIDO, False, "SQL próprio ou objeto não achado: as colunas não foram comparadas"))
        else:
            out.append(_item(f"C:{n}", "linhagem", f"colunas de {n}", "", "", (NAO_CONFERIDO if t["ausencia_duvidosa"] else REPROVADO) if t["ausentes"] else APROVADO, False,
                             "não existem no objeto: " + ", ".join(t["ausentes"]) if t["ausentes"] else "todas existem no objeto"))
    return out


def estrutura(inv, plano) -> list[dict]:
    pgs = [p for p in inv["relatorio"]["paginas"] if not p.get("oculta") and not p.get("dica")]
    out = [_item("E:paginas", "estrutura", "páginas", len(pgs), len(plano["paginas"]), APROVADO if len(pgs) == len(plano["paginas"]) else REPROVADO, True)]
    for f in plano["fidelidade"]:
        alvo = f"{f['pagina']} / {f['visual']}"
        if f["estado"] == Q.PENDENTE:
            out.append(_item(f"E:{alvo}", "estrutura", alvo, f["de"], "pendente", REPROVADO, True, f["nota"]))
        elif f["estado"] == Q.AGENTE:
            out.append(_item(f"E:{alvo}", "estrutura", alvo, f["de"], f["para"], INFO, False, "traduzido pelo agente: vale o que os valores mostrarem"))
        elif f["estado"] == Q.ESCOLHA:
            out.append(_item(f"E:{alvo}:escolha", "estrutura", alvo, f["de"], "fora", INFO, False, f["nota"]))
        elif f["estado"] == Q.TROCADO:
            out.append(_item(f"E:{alvo}", "estrutura", alvo, f["de"], f["para"], INFO, False, f["nota"]))
    return out


def classificar(itens, aceites=None):
    """Classe de cada diferença: a do dono no que ele aceitou, a sugerida pela causa no resto. Sem causa conhecida, é sem explicação."""
    por_id = {i["id"]: i for i in itens}
    for i in itens:
        fonte = por_id.get(i.get("vem_de")) or i
        a = (aceites or {}).get(i["id"]) or (aceites or {}).get(fonte["id"])
        if i["resultado"] == ACEITO:
            i["classe"] = (a or {}).get("classe") or K.MUDANCA
        elif i["resultado"] == REPROVADO:
            i["classe"] = CLASSE_DA_CAUSA.get((fonte.get("diagnostico") or {}).get("causa")) or CLASSE_DA_CATEGORIA.get(i["categoria"]) \
                or (K.NOSSO if i["id"].endswith((":migrada", ":formato")) else K.SEM)


def aplicar_aceites(itens, aceites):
    for i in itens:
        a = (aceites or {}).get(i["id"])
        if i["resultado"] == REPROVADO and a:
            i["resultado"], i["evidencia"] = ACEITO, f"{i['evidencia']} · aceite de {a['aprovado_por']}: {a['motivo']}"


def parecer(itens: list[dict], aceites: dict | None = None) -> str:
    aplicar_aceites(itens, aceites)
    if any(i["bloqueia"] and i["resultado"] == REPROVADO for i in itens):
        return REPROVADO_P
    if any(i["bloqueia"] and i["resultado"] == NAO_CONFERIDO for i in itens) or not any(i["categoria"] == "valor" and i["resultado"] == APROVADO for i in itens):
        return NAO_CONCLUSIVO
    if any(i["resultado"] in (REPROVADO, ACEITO) for i in itens):
        return RESSALVAS
    if any(i["categoria"] == "layout" and i["resultado"] == NAO_CONFERIDO for i in itens):
        return RESSALVAS                       # os números batem, mas ninguém provou que a página é igual
    return HOMOLOGADO


def codigo(p: str) -> int:
    """Código de saída: 0 só com HOMOLOGADO. Ressalva, dúvida ou reprovação param o fluxo para alguém olhar."""
    return 0 if p == HOMOLOGADO else 1


def pode_refazer(feitas: int, mais: bool) -> bool:
    """O laço do agente para no limite de rodadas: daí em diante, as causas vão ao dono."""
    return feitas < MAX_RODADAS or mais


def validar_aceites(aceites) -> dict:
    """Aceite é do dono: motivo e quem aprovou. 'agente' não aprova."""
    out = {}
    for k, a in (aceites or {}).items():
        if not isinstance(a, dict) or not a.get("motivo") or not a.get("aprovado_por") or str(a["aprovado_por"]).strip().lower() in ("agente", "claude", "copilot", "codex", "ia"):
            raise SystemExit(f"decisoes.yml: aceites/{k} precisa de motivo e de aprovado_por (uma pessoa; o agente não aceita)")
        if a.get("classe"):
            K.validar(f"decisoes.yml: aceites/{k}", a)
        out[k] = a
    return out


def itens_desempenho(d: dict | None) -> list[dict]:
    """Tempo não bloqueia a homologação: vai à matriz como informação, página a página."""
    out = []
    for p in (d or {}).get("paginas", []):
        if p["databricks_ms"] is None and p["power_bi_ms"] is None:
            continue
        ev = "sem o tempo do Power BI" if p["power_bi_ms"] is None else f"ganho de {p['ganho_pct']}%" if p["ganho_pct"] is not None else ""
        out.append(_item(f"T:{p['pagina']}", "desempenho", f"abertura de {p['pagina']}", p["power_bi_ms"], p["databricks_ms"], INFO, False, ev))
    return out


def itens_recortes(feitos: list[dict], fora: list[str], itens_valor: list[dict]) -> list[dict]:
    """Um item por recorte. Diferença reprova; o que não foi conferido aparece, sem virar aprovado."""
    inteiro = all(i["resultado"] in (APROVADO, INFO) for i in itens_valor)
    out = []
    for r in feitos:
        n, ex = r["iguais"] + r["diferentes"], r["exemplo"]
        d = None
        if ex:
            d = {"causa": "filtro aplicado diferente" if inteiro else "já difere sem o recorte", "confianca": "média", "quem": "agente",
                 "evidencia": f"{r['diferentes']} de {n} diferentes" + (", com a tela inicial igual" if inteiro else ""),
                 "acao": "veja na LINHAGEM como a medida trata este filtro (relação, REMOVEFILTERS, ALL) e corrija em decisoes.yml" if inteiro else "resolva antes a diferença da tela inicial"}
        out.append(_item(f"R:{r['id']}", "recorte", r["nome"], ex["power_bi"] if ex else f"{n} valores", ex["databricks"] if ex else f"{n} valores", REPROVADO if ex else APROVADO, True,
                         f"{r['iguais']} de {n} iguais" + (f"; ex.: {ex['rotulo']} {' · '.join(ex['chave'])}".rstrip() if ex else ""), d))
    return out + [_item(f"R:fora:{k + 1}", "recorte", x, None, None, NAO_CONFERIDO, False, x) for k, x in enumerate(fora)]


def homologar(pasta: pathlib.Path, comps, fora, catalogo=None, aceites=None, sondas=None, rodada=None, extras=(), fonte="", recortes=((), ())) -> tuple[str, list[dict]]:
    import migrar as M
    inv, plano = (json.loads((pasta / f).read_text(encoding="utf-8")) for f in ("inventario.json", "plano.json"))
    import escopo as S
    if json.loads((pasta / "dados.json").read_text(encoding="utf-8")).get("ficticio") if (pasta / "dados.json").exists() else False:
        raise SystemExit("estes números são fictícios: dado inventado não homologa relatório. Rode `consultar` com a origem de verdade.")
    plano, inv = S.so_migrado(plano), S.aplicar(inv, S.ler(pasta), com_novos=False)      # o novo não tem par no Power BI; o que ficou de fora foi escolha
    inv["linhagem"] = inv.get("linhagem") or {n: t.get("origem") or {} for n, t in inv["modelo"]["tabelas"].items()}
    plano["_sondas"] = sondas or {}
    html = (pasta / "html" / "relatorio.html").read_text(encoding="utf-8") if (pasta / "html" / "relatorio.html").exists() else ""
    painel = (pasta / "aibi" / "painel.lvdash.json").read_text(encoding="utf-8") if (pasta / "aibi" / "painel.lvdash.json").exists() else ""
    mapa = mapa_colunas(plano)
    aceites = validar_aceites(aceites)
    iv = valores(plano, comps, fora, mapa)
    aplicar_aceites(iv, aceites)              # antes dos indicadores: a medida do valor aceito fica aceita, não reprovada
    itens = baseline(pasta) + ligacao(pasta, inv) + estrutura(inv, plano) + iv + indicadores(inv, plano, mapa, iv) + descricoes(inv, plano, mapa, html, painel, catalogo)
    ir = itens_recortes(*recortes, iv)
    itens += ir + list(extras)
    p = parecer(itens, aceites)
    classificar(itens, aceites)
    rodadas = json.loads((pasta / "rodadas.json").read_text(encoding="utf-8")) if (pasta / "rodadas.json").exists() else []
    cont = lambda r: sum(i["resultado"] == r for i in itens)      # noqa: E731
    resumo = {"quando": dt.datetime.now().strftime("%d/%m/%Y %H:%M"), "rodada": rodada or (len(rodadas) or 1), "parecer": p, "fonte": fonte,
              "aprovados": cont(APROVADO), "reprovados": cont(REPROVADO), "nao_conferidos": cont(NAO_CONFERIDO), "aceitos": cont(ACEITO),
              "causas": sorted({i["diagnostico"]["causa"] for i in itens if i.get("diagnostico") and i["resultado"] == REPROVADO}),
              "classes": {c: n for c in (*K.BLOQUEIAM, *K.EXPLICADAS) if (n := sum(i.get("classe") == c for i in itens))}}
    resumo["recortes"] = {"iguais": sum(i["resultado"] == APROVADO for i in ir), "conferidos": sum(i["bloqueia"] for i in ir), "fora": [i["item"] for i in ir if not i["bloqueia"]]}
    resumo["contexto"] = list(dict.fromkeys(f"{pg['titulo']}: {c}" for pg in plano["paginas"] for v in pg["visuais"] if (c := Q.contexto(plano, v.get("dataset")))))
    if rodada:
        rodadas = [r for r in rodadas if r["rodada"] != rodada] + [resumo]
        M.grava(pasta / "rodadas.json", json.dumps(rodadas, ensure_ascii=False, indent=1) + "\n")
    M.grava(pasta / "homologacao.json", json.dumps({"resumo": resumo, "itens": itens}, ensure_ascii=False, indent=1) + "\n")
    with (pasta / "HOMOLOGACAO.csv").open("w", encoding="utf-8-sig", newline="") as a:
        w = csv.writer(a, delimiter=";")
        w.writerow(["id", "categoria", "item", "power_bi", "databricks", "resultado", "bloqueia", "evidencia", "causa", "acao", "classe"])
        for i in itens:
            d = i.get("diagnostico") or {}
            w.writerow([i["id"], i["categoria"], i["item"], i["power_bi"], i["databricks"], i["resultado"], "sim" if i["bloqueia"] else "não", i["evidencia"], d.get("causa", ""), d.get("acao", ""), i.get("classe", "")])
    M.grava(pasta / "HOMOLOGACAO.md", documento(plano["nome"], p, itens, resumo, rodadas))
    return p, itens


PROVAS = (("números: Power BI", lambda i: i["categoria"] == "valor"), ("números: dados do .pbix", lambda i: i["categoria"] == "dados do .pbix"),
          *((f"layout: {n}", lambda i, n=n: i["id"].startswith(f"Y:{n}")) for n in ("arquivo", "tela", "imagem")))


def tabela_provas(itens, fonte="") -> list[str]:
    """Que provas rodaram, e o que falta para as outras: uma prova só não basta para dizer que está igual."""
    o = ["## Provas independentes", "", "| Prova | Conferidos | Iguais | Diferentes | O que falta |", "|---|---|---|---|---|"]
    for n, e in PROVAS:
        xs = [i for i in itens if e(i) and i["resultado"] != INFO]
        fez, nao = [i for i in xs if i["resultado"] != NAO_CONFERIDO], [i for i in xs if i["resultado"] == NAO_CONFERIDO]
        falta = str(nao[0]["evidencia"]).replace("|", "/")[:220] + (f" (e mais {len(nao) - 1})" if len(nao) > 1 else "") if nao else "" if xs else "não rodou"
        o.append(f"| {n}{f' ({fonte})' if fonte and n.endswith('Power BI') else ''} | {len(fez)} | {sum(i['resultado'] == APROVADO for i in fez)} | {sum(i['resultado'] != APROVADO for i in fez)} | {falta} |")
    return o + [""]


def documento(nome, p, itens, resumo, rodadas) -> str:
    import migrar as M
    o = [f"# Homologação · {nome}", "", f"**Parecer: {p}** · rodada {resumo['rodada']} · {resumo['quando']}", "",
         f"{resumo['aprovados']} aprovados, {resumo['reprovados']} reprovados, {resumo['nao_conferidos']} não conferidos e {resumo['aceitos']} aceitos pelo dono.", "",
         "Item que **bloqueia** precisa estar aprovado para homologar; não conferido nunca conta como aprovado. A matriz inteira está em `HOMOLOGACAO.csv`.", "", *tabela_provas(itens, resumo.get("fonte", ""))]
    if resumo.get("contexto"):
        o += ["Filtros da comparação, iguais dos dois lados:", "", *(f"- {M.limpa(c)}" for c in resumo["contexto"]), ""]
    if (rc := resumo.get("recortes")) and (rc["conferidos"] or rc["fora"]):
        o += ["## Recortes", "", f"{rc['iguais']} de {rc['conferidos']} recortes conferidos deram iguais." if rc["conferidos"] else "Nenhum recorte foi conferido: o parecer vale só para a tela como ela abre.", ""]
        o += [f"- não conferido: {M.limpa(x)}" for x in rc["fora"]] + ([""] if rc["fora"] else [])
    if resumo.get("classes"):
        o += ["## De quem é cada diferença", "", "| Classe | Itens | O que fazer |", "|---|---|---|"]
        faz = {K.NOSSO: "corrigir em `decisoes.yml` e rodar `refazer`", K.AMBIGUO: "o dono diz qual regra ou qual dia vale", K.SEM: "investigar antes de aceitar: ninguém sabe ainda qual lado está certo"}
        o += [f"| {c} | {n} | {faz.get(c, 'nada: o dono já explicou, no aceite')} |" for c, n in resumo["classes"].items()]
        o += ["", "A classe é sugestão do código. Para explicar uma diferença, o dono põe `classe` no aceite: " + ", ".join(K.EXPLICADAS) + ".", ""]
    diag = [i for i in itens if i.get("diagnostico") and i["resultado"] == REPROVADO]
    if diag:
        o += ["## Por que não bate", "", "| Item | Causa | Classe | Confiança | Evidência | Quem | O que fazer |", "|---|---|---|---|---|---|---|"]
        o += [f"| {M.limpa(i['item'])} | {i['diagnostico']['causa']} | {i.get('classe', '')} | {i['diagnostico']['confianca']} | {M.limpa(i['diagnostico']['evidencia'])} | {i['diagnostico']['quem']} | {M.limpa(i['diagnostico']['acao'])} |" for i in diag]
        o += ["", "Corrija em `decisoes.yml` (com `motivo`) e rode `migrar.py refazer <apelido>`: ele relê a origem, aplica as correções, consulta e homologa de novo.", ""]
    o += ["## Matriz de validação", "", "| Categoria | Item | Power BI | Databricks | Resultado | Bloqueia | Evidência |", "|---|---|---|---|---|---|---|"]
    ordem = {REPROVADO: 0, NAO_CONFERIDO: 1, ACEITO: 2, APROVADO: 3, INFO: 4}
    for i in sorted(itens, key=lambda i: (ordem[i["resultado"]], i["categoria"])):
        o.append(f"| {i['categoria']} | {M.limpa(i['item'])} | {M.limpa(i['power_bi'])[:80]} | {M.limpa(i['databricks'])[:80]} | {i['resultado']} | {'sim' if i['bloqueia'] else 'não'} | {M.limpa(i['evidencia'])[:160]} |")
    if len(rodadas) > 1:
        o += ["", "## Rodadas", "", "| Rodada | Quando | Parecer | Reprovados | Não conferidos | Causas |", "|---|---|---|---|---|---|"]
        o += [f"| {r['rodada']} | {r['quando']} | {r['parecer']} | {r['reprovados']} | {r['nao_conferidos']} | {', '.join(r['causas']) or '—'} |" for r in rodadas]
    return "\n".join(o) + "\n"


# ---------- testes sem rede e sem DuckDB (os mutantes do portão rodam este `testar`) ----------

def casos() -> list[tuple[str, bool]]:
    import copy
    import tempfile
    import migrar as M
    import testes as T
    out = []

    def ok(n, c):
        out.append((n, bool(c)))
    inv = T.lido(T.arquivo(T.layout(T.visuais_teste()), T.tmsl()))
    inv["modelo"]["tabelas"]["Vendas"]["medidas"]["V"]["descricao"] = "Soma do valor vendido."
    inv["modelo"]["tabelas"]["Lojas"]["colunas"]["uf"]["descricao"] = "Estado da loja."
    dec = {"medidas": {"Rk": {"dax": "[V]", "motivo": "t"}}, "visuais": {"Vendas/Topo": {"limite": 1, "motivo": "t"}}}
    with tempfile.TemporaryDirectory() as tmp:
        pasta = pathlib.Path(tmp)
        M.gerar(copy.deepcopy(inv), pasta, dec)
        (pasta / "inventario.json").write_text(json.dumps(inv, default=str), encoding="utf-8")
        plano = json.loads((pasta / "plano.json").read_text(encoding="utf-8"))
        mapa = mapa_colunas(plano)

        def comps(f=lambda x, k: x, so=None):
            """Um valor por coluna de valor de cada consulta: o Databricks ao lado do 'Power BI', que é f(valor, chave)."""
            cs = []
            for n, d in plano["datasets"].items():
                for j, c in enumerate(d["colunas"][d["chaves"]:]):
                    if (n, c) in mapa:
                        for k, x in ((["SP"], 420.0), (["RJ"], 130.0)) if d["chaves"] else (([], 560.0),):
                            y = f(x, k) if (so is None or so == (n, c)) else x
                            cs.append({"dataset": n, "coluna": c, "chave": k, "rotulo": c, "databricks": x, "power_bi": y, "igual": M._bate(x, y)})
            return cs
        uc = lambda o: {"comentario": "", "colunas": {"uf": "Estado da loja"}}      # noqa: E731
        rodar = lambda cs, fora=(), cat=uc, ac=None, so=None: homologar(pasta, cs, list(fora), cat, ac, so)      # noqa: E731
        p, it = rodar(comps())
        ok("homologação: tudo igual e conferido dá HOMOLOGADO, com código 0", p == HOMOLOGADO and codigo(p) == 0 and all((pasta / f).exists() for f in ("HOMOLOGACAO.md", "HOMOLOGACAO.csv", "homologacao.json")))
        lay = lambda res, bl=True: homologar(pasta, comps(), [], uc, extras=[_item("Y:tela:P/V", "layout", "P / V", "", "", res, bl)])[0]      # noqa: E731
        ok("layout: igual homologa, diferente na tela reprova, diferente só na foto dá ressalva", [lay(APROVADO), lay(REPROVADO), lay(REPROVADO, False)] == [HOMOLOGADO, REPROVADO_P, RESSALVAS])
        ok("layout: prova que não rodou nunca sai como homologado limpo", lay(NAO_CONFERIDO, False) == RESSALVAS)
        ok("homologação: ressalva, dúvida e reprovação saem com código 1", {codigo(x) for x in (RESSALVAS, NAO_CONCLUSIVO, REPROVADO_P)} == {1})
        ok("homologação: valor que não foi conferido nunca homologa", rodar(comps(), ["p1_x: sem acesso"])[0] == NAO_CONCLUSIVO)
        ok("homologação: sem nenhum valor comparado, não conclui", rodar([])[0] == NAO_CONCLUSIVO
           and parecer([_item("E:paginas", "estrutura", "páginas", 1, 1, APROVADO, True)]) == NAO_CONCLUSIVO)
        alvo = next(k for k, c in mapa.items() if c["origem"]["t"] == "med" and plano["datasets"][k[0]]["chaves"])
        p, it = rodar(comps(lambda x, k: x + 7, alvo))
        ok("homologação: um valor diferente reprova, com a causa e o que fazer", p == REPROVADO_P and any(i.get("diagnostico") and i["diagnostico"]["acao"] for i in it))
        ok("homologação: a medida do valor reprovado também reprova como indicador", any(i["id"] == f"I:{mapa[alvo]['origem']['nome']}:valor" and i["resultado"] == REPROVADO for i in it))
        ok("homologação: aceite do agente é recusado", "aceita" in str(_erro(rodar, comps(lambda x, k: x + 7, alvo), ac={f"V:{alvo[0]}:{alvo[1]}": {"motivo": "m", "aprovado_por": "agente"}})))
        ok("homologação: aceite sem motivo é recusado", "motivo" in str(_erro(rodar, comps(), ac={"x": {"aprovado_por": "Ana"}})))
        p, it = rodar(comps(lambda x, k: x + 7, alvo), ac={f"V:{alvo[0]}:{alvo[1]}": {"motivo": "carga de ontem", "aprovado_por": "Ana"}})
        ok("homologação: com o aceite do dono, homologa com ressalvas, não limpo", p == RESSALVAS)
        vid = f"V:{alvo[0]}:{alvo[1]}"
        classe = lambda its: {i["id"]: i.get("classe") for i in its}      # noqa: E731
        ac = lambda **k: {vid: {"motivo": "m", "aprovado_por": "Ana", **k}}      # noqa: E731
        ok("classe: a do dono fica no valor e no indicador; sem ela, é mudança aprovada", classe(rodar(comps(lambda x, k: x + 7, alvo), ac=ac(classe=K.ANTIGO))[1])[vid] == K.ANTIGO
           and classe(rodar(comps(lambda x, k: x + 7, alvo), ac=ac(classe=K.ANTIGO))[1])[f"I:{mapa[alvo]['origem']['nome']}:valor"] == K.ANTIGO and classe(it)[vid] == K.MUDANCA)
        ok("classe: o que bloqueia não se aceita, nem pelo dono", all("não se aceitam" in str(_erro(rodar, comps(lambda x, k: x + 7, alvo), ac=ac(classe=c))) for c in K.BLOQUEIAM))
        p, it = rodar(comps(lambda x, k: x + 7, alvo))
        ok("classe: diferença sem padrão fica sem explicação, em destaque, e nunca homologa", p == REPROVADO_P and classe(it)[vid] == K.SEM and "| sem explicação |" in (pasta / "HOMOLOGACAO.md").read_text(encoding="utf-8"))
        ok("classe: o dobro é defeito nosso, e dia diferente é contrato ambíguo", classe(rodar(comps(lambda x, k: x / 2, alvo))[1])[vid] == K.NOSSO
           and classe(rodar(comps(lambda x, k: x + 7, alvo), so={"pbi_ultima_data": "2026-12-16", "db_ultima_data": "2026-12-17"})[1])[vid] == K.AMBIGUO)
        ok("classe: toda diferença tem uma, e o que é igual não tem", all(bool(i.get("classe")) == (i["resultado"] in (REPROVADO, ACEITO)) for i in it))
        diag = lambda f, so=alvo, s=None: {i["diagnostico"]["causa"] for i in rodar(comps(f, so), so=s)[1] if i.get("diagnostico")}       # noqa: E731
        ok("diagnóstico: o dobro em todas as linhas é junção que duplica", diag(lambda x, k: x / 2) == {"linhas duplicadas na junção"})
        ok("diagnóstico: sinal trocado", diag(lambda x, k: -x) == {"sinal invertido"})
        ok("diagnóstico: percentual em escala trocada", diag(lambda x, k: x / 100) == {"escala de percentual"})
        ok("diagnóstico: diferença abaixo da casa mostrada é arredondamento e aprova", diag(lambda x, k: x + 0.004) == {"arredondamento"} and rodar(comps(lambda x, k: x + 0.004, alvo))[0] == HOMOLOGADO)
        ok("diagnóstico: diferença acima da casa mostrada reprova", rodar(comps(lambda x, k: x + 0.5, alvo))[0] == REPROVADO_P)
        ok("diagnóstico: dias diferentes vão ao dono, não à tradução", diag(lambda x, k: x + 7, s={"pbi_ultima_data": "2026-12-16", "db_ultima_data": "2026-12-17"}) == {"dados de dias diferentes"})
        so_db = [c for c in comps() if not (c["dataset"] == alvo[0] and c["chave"] == ["RJ"])] + [{**next(c for c in comps() if c["dataset"] == alvo[0] and c["coluna"] == alvo[1]), "chave": [""], "power_bi": None, "igual": False}]
        ok("diagnóstico: linha em branco só de um lado", "membro em branco" in {i["diagnostico"]["causa"] for i in rodar(so_db)[1] if i.get("diagnostico")})
        it = rodar(comps())[1]
        d = {i["id"]: i for i in it}
        ok("descrição da medida chega ao HTML e ao AI/BI", d["D:Vendas[V]"]["resultado"] == APROVADO)
        ok("descrição da coluna é conferida com o Unity Catalog", d["U:Lojas[uf]"]["resultado"] == APROVADO and d["U:Lojas[uf]"]["evidencia"] == "c.s.lojas.uf")
        (pasta / "html" / "relatorio.html").write_text("sem descrição", encoding="utf-8")
        ok("descrição que não chegou ao HTML reprova", {i["id"]: i for i in rodar(comps())[1]}["D:Vendas[V]"]["resultado"] == REPROVADO)

        def recusa(_):
            raise RuntimeError("sem permissão")
        ok("catálogo que não responde fica como não conferido", {i["id"]: i for i in rodar(comps(), cat=recusa)[1]}["U:Lojas[uf]"]["resultado"] == NAO_CONFERIDO)
        uc2 = lambda o: {"comentario": "", "colunas": {"uf": "Unidade da federação"}}        # noqa: E731
        ok("descrições diferentes no Power BI e no catálogo aparecem", {i["id"]: i for i in rodar(comps(), cat=uc2)[1]}["U:Lojas[uf]"]["resultado"] == REPROVADO)
        inv2 = copy.deepcopy(inv)
        inv2["relatorio"]["paginas"][0]["visuais"].append({"tipo": "card", "papeis": {"Values": [{"t": "med", "tabela": "Vendas", "nome": "Margem nova"}]}})
        (pasta / "inventario.json").write_text(json.dumps(inv2, default=str), encoding="utf-8")
        p, it = rodar(comps())
        ok("medida de um visual do Power BI que não foi migrada reprova", p == REPROVADO_P and any(i["id"] == "I:Margem nova:migrada" and i["resultado"] == REPROVADO for i in it))
        (pasta / "inventario.json").write_text(json.dumps(inv, default=str), encoding="utf-8")
        a = json.loads((pasta / "assessment.json").read_text(encoding="utf-8"))
        (pasta / "assessment.json").write_text(json.dumps({**a, "deriva": ["o modelo do Power BI mudou desde a baseline"]}), encoding="utf-8")
        p, it = rodar(comps())
        ok("homologação: origem que mudou desde a baseline dá ressalva, não homologação limpa", p == RESSALVAS and any(i["categoria"] == "baseline" and i["resultado"] == REPROVADO for i in it))
        (pasta / "assessment.json").write_text(json.dumps(a), encoding="utf-8")
        antigos = (pasta / "dados.json").read_text(encoding="utf-8") if (pasta / "dados.json").exists() else None
        (pasta / "dados.json").write_text('{"ficticio": true}', encoding="utf-8")
        ok("homologação: dado fictício não homologa", "fictícios" in str(_erro(rodar, comps())))
        (pasta / "dados.json").write_text(antigos, encoding="utf-8") if antigos else (pasta / "dados.json").unlink()
        import escopo as S
        guardado = {f: (pasta / f).read_text(encoding="utf-8") for f in (S.ARQUIVO, "plano.json")}
        alvo_nome = next(n for n in S.menu(inv)["visuais"] if n.endswith("/Topo"))
        (pasta / S.ARQUIVO).write_text(json.dumps({"modo": "parcial", "visuais": {alvo_nome: "nao"}, "novos": {"visuais": [{"pagina": "Vendas", "titulo": "Extra", "tipo": "cartao", "valores": ["V"]}]}}), encoding="utf-8")
        M.gerar(copy.deepcopy(inv), pasta, dec)
        novo_plano = json.loads((pasta / "plano.json").read_text(encoding="utf-8"))
        fica = S.so_migrado(novo_plano)["datasets"]
        p, it = rodar([c for c in comps() if c["dataset"] in fica])
        ok("homologação parcial: o que saiu por escolha não reprova e fica escrito; o visual novo não entra", p in (HOMOLOGADO, RESSALVAS) and any(i["id"].endswith(":escolha") for i in it) and not any("Extra" in str(i["item"]) for i in it)
           and len(novo_plano["datasets"]) > len(fica))
        for f, t in guardado.items():
            (pasta / f).write_text(t, encoding="utf-8")
        p, it = homologar(pasta, comps(), [], uc, None, None, rodada=1)
        p, it = homologar(pasta, comps(lambda x, k: x / 2, alvo), [], uc, None, None, rodada=2)
        md = (pasta / "HOMOLOGACAO.md").read_text(encoding="utf-8")
        ok("as rodadas ficam registradas, com a causa de cada uma", "## Rodadas" in md and "linhas duplicadas na junção" in md and len(json.loads((pasta / "rodadas.json").read_text(encoding="utf-8"))) == 2)
    import catalogo_uc as C
    alvos = C.fontes(inv["modelo"])
    tab = next(iter(alvos))
    with tempfile.TemporaryDirectory() as tmp:
        def com(achado, ausentes):
            o = {"achado": True, "tipo": "TABLE", "niveis": [["a.b.c"]], "linhagem_erro": None} if achado else {"achado": False, "erro": "sem permissão"}
            (pathlib.Path(tmp) / "catalogo_uc.json").write_text(json.dumps({"mesmo_workspace": None, "objetos": {"a.b.c": o}, "tabelas": {tab: {"ausentes": ausentes, "ausencia_duvidosa": False}}}), encoding="utf-8")
            return {i["id"]: i["resultado"] for i in ligacao(pathlib.Path(tmp), inv)}
        ok("homologação: tabela não achada no catálogo fica não conferida; achada, aprovada", com(False, None)["L:a.b.c"] == NAO_CONFERIDO and com(True, [])["L:a.b.c"] == APROVADO)
        ok("homologação: coluna que o Power BI lê e a origem não tem reprova", com(True, ["x"])[f"C:{tab}"] == REPROVADO and com(True, [])[f"C:{tab}"] == APROVADO)
    its = itens_desempenho({"paginas": [{"pagina": "P", "databricks_ms": 900.0, "power_bi_ms": 100.0, "ganho_pct": -800}]})
    ok("tempo pior que o do Power BI vai à matriz como informação, sem barrar", its and its[0]["resultado"] == INFO and not its[0]["bloqueia"])
    ok("o laço do agente para no limite de rodadas, salvo com o sim do dono", pode_refazer(MAX_RODADAS - 1, False) and not pode_refazer(MAX_RODADAS, False) and pode_refazer(MAX_RODADAS, True))
    return out


def _erro(f, *a, **k):
    try:
        f(*a, **k)
    except SystemExit as e:
        return e
    return ""


def testar() -> int:
    cs = casos()
    for n, c in cs:
        print(f"{'ok   ' if c else 'FALHA'} {n}")
    ruins = sum(not c for _, c in cs)
    print(f"{len(cs) - ruins} de {len(cs)} testes da homologação passaram")
    return 1 if ruins else 0


if __name__ == "__main__":
    sys.exit(testar() if sys.argv[1:] == ["testar"] else (print("uso: homologar.py testar (o comando de uso é `migrar.py homologar <apelido>`)") or 2))

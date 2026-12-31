"""Assessment do Power BI na leitura: os big numbers do que existe (tabelas, colunas, joins, regras, indicadores, páginas e
visuais), a complexidade do DAX e a assinatura da origem. A primeira leitura vira a baseline (`baseline.json`), que não
se reescreve sozinha: as leituras seguintes e a homologação comparam com ela e dizem se a origem mudou no meio da migração.

Também guarda o diário da migração (`eventos.jsonl`: leitura, consulta, homologação, cada rodada) e monta a
observabilidade de um relatório ou de todos os da pasta de saída (`OBSERVABILIDADE.md`, `.json` e `.html`)."""
from __future__ import annotations

import datetime as dt
import hashlib
import html as H
import json
import pathlib
import re
from collections import Counter

import desenho as Q

FUNCOES = {
    "contexto": {"CALCULATE", "CALCULATETABLE", "ALL", "ALLEXCEPT", "ALLSELECTED", "REMOVEFILTERS", "KEEPFILTERS", "USERELATIONSHIP", "CROSSFILTER", "TREATAS"},
    "tempo": {"DATEADD", "SAMEPERIODLASTYEAR", "TOTALYTD", "TOTALMTD", "TOTALQTD", "DATESYTD", "DATESMTD", "DATESQTD", "PARALLELPERIOD", "DATESINPERIOD",
              "DATESBETWEEN", "PREVIOUSMONTH", "PREVIOUSYEAR", "NEXTMONTH", "ENDOFMONTH", "STARTOFMONTH", "OPENINGBALANCEMONTH", "CLOSINGBALANCEMONTH"},
    "iteradores": {"SUMX", "AVERAGEX", "MINX", "MAXX", "COUNTX", "PRODUCTX", "CONCATENATEX", "RANKX"},
    "tabela virtual": {"SUMMARIZE", "SUMMARIZECOLUMNS", "ADDCOLUMNS", "SELECTCOLUMNS", "FILTER", "TOPN", "VALUES", "DISTINCT", "GENERATE", "CROSSJOIN", "UNION", "EXCEPT", "INTERSECT"},
}
ETAPAS = ["leitura", "catalogo", "consulta", "homologacao"]


def _funcoes(dax: str) -> list[str]:
    return re.findall(r"\b([A-Z][A-Z0-9.]*)\s*\(", re.sub(r'"[^"]*"|//[^\n]*|--[^\n]*', "", dax or "").upper())


def complexidade(modelo: dict, nome: str, dax: str) -> str:
    """simples (agregação direta), média (contexto, tempo ou até 2 medidas encadeadas) ou complexa (iterador, tabela virtual,
    ou cadeia longa)."""
    fs = set(_funcoes(dax))
    cadeia = len(Q.dependencias(modelo, nome)["medidas"]) - 1
    if fs & (FUNCOES["iteradores"] | FUNCOES["tabela virtual"]) or cadeia > 2 or len(fs) > 5:
        return "complexa"
    if fs & (FUNCOES["contexto"] | FUNCOES["tempo"]) or cadeia > 0:
        return "média"
    return "simples"


def _filtros(rel: dict) -> dict:
    pg = sum(len(p.get("filtros") or []) for p in rel["paginas"])
    vs = sum(len(v.get("filtros") or []) for p in rel["paginas"] for v in p["visuais"])
    return {"relatório": len(rel.get("filtros") or []), "página": pg, "visual": vs}


def assinatura(inv: dict) -> dict:
    """Hash do modelo e do relatório, sem o que muda à toa (posição, ordem dos arquivos)."""
    m = inv["modelo"]
    mod = {"t": {n: {"c": sorted((c, x.get("tipo"), x.get("dax")) for c, x in t["colunas"].items()), "m": sorted((k, x["dax"]) for k, x in t["medidas"].items()),
                     "o": (t.get("origem") or {}).get("objeto")} for n, t in sorted(m["tabelas"].items())},
           "r": sorted(json.dumps({k: v for k, v in r.items() if k not in ("integridade", "um_para_um")}, sort_keys=True) for r in m["relacoes"])      # fora: mudaria toda baseline já gravada
          , "p": sorted(json.dumps(p, sort_keys=True) for p in m.get("papeis") or [])}
    rel = sorted((p["titulo"], sorted((v["tipo"], json.dumps(v.get("papeis"), sort_keys=True)) for v in p["visuais"])) for p in inv["relatorio"]["paginas"] if not p.get("visao"))
    h = lambda x: hashlib.sha256(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()[:16]      # noqa: E731
    return {"modelo": h(mod), "relatorio": h(rel)}


def avaliar(inv: dict, plano: dict | None = None) -> dict:
    """Os big numbers da origem e, com o plano, o que a migração cobre."""
    m, rel = inv["modelo"], {**inv["relatorio"], "paginas": [p for p in inv["relatorio"]["paginas"] if not p.get("visao")]}      # sem as páginas criadas por bookmark
    ts = m["tabelas"]
    medidas = {n: (t, x) for t, tb in ts.items() for n, x in tb["medidas"].items()}
    usadas = {c["nome"] for p in rel["paginas"] for v in p["visuais"] for cs in (v.get("papeis") or {}).values() for c in cs if c.get("t") == "med"}
    usadas_tudo = set()
    for n in usadas:
        usadas_tudo |= set(Q.dependencias(m, n)["medidas"])
    cx = Counter(complexidade(m, n, x["dax"]) for n, (_, x) in medidas.items())
    fun = Counter(f for _, x in medidas.values() for f in set(_funcoes(x["dax"])))
    cat = {k: sum(fun[f] for f in fs) for k, fs in FUNCOES.items()}
    modos = Counter(((t.get("particao") or {}).get("modo") or ("calculada" if (t.get("particao") or {}).get("tipo") in ("calculated", "calculationGroup") else "só medidas" if not t.get("particao") else "import")) for t in ts.values())
    objetos = sorted({(t.get("origem") or {}).get("objeto") for t in ts.values()} - {None})
    cols = [c for t in ts.values() for c in t["colunas"].values()]
    rs = m["relacoes"]
    visuais = [v for p in rel["paginas"] for v in p["visuais"]]
    b = {
        "tabelas": {"total": len(ts), "por modo": dict(modos), "de data": sum(bool(t.get("data")) for t in ts.values()), "ocultas": sum(bool(t.get("oculta")) for t in ts.values()),
                    "com descrição": sum(bool(t.get("descricao")) for t in ts.values())},
        "fontes no Databricks": {"objetos": len(objetos), "conectores": dict(Counter((t.get("origem") or {}).get("conector") or "?" for t in ts.values())),
                                 "com SQL próprio": sum(bool((t.get("origem") or {}).get("sql")) for t in ts.values()),
                                 "com pendência": sum(bool((t.get("origem") or {}).get("pendencias")) for t in ts.values())},
        "colunas": {"total": len(cols), "calculadas": sum(bool(c.get("dax")) for c in cols), "ocultas": sum(bool(c.get("oculta")) for c in cols),
                    "com descrição": sum(bool(c.get("descricao")) for c in cols), "hierarquias": sum(len(t.get("hierarquias") or {}) for t in ts.values())},
        "joins": {"total": len(rs), "ativos": sum(r["ativa"] for r in rs), "inativos": sum(not r["ativa"] for r in rs), "dois sentidos": sum(r["dois_lados"] for r in rs),
                  "muitos para muitos": sum(r["muitos_para_muitos"] for r in rs), "integridade assumida": sum(bool(r.get("integridade")) for r in _joins_diretos(m))},
        "indicadores": {"total": len(medidas), "usados nos visuais": len(usadas & set(medidas)), "usados com as que eles chamam": len(usadas_tudo),
                        "sem uso": len(set(medidas) - usadas_tudo), "ocultos": sum(bool(x.get("oculta")) for _, x in medidas.values()),
                        "com descrição": sum(bool(x.get("descricao")) for _, x in medidas.values()), "com formato": sum(bool(x.get("formato")) for _, x in medidas.values()),
                        "complexidade": {k: cx.get(k, 0) for k in ("simples", "média", "complexa")}, "funções DAX": cat},
        "regras": {"filtros": _filtros(rel), "segurança por linha (papéis)": len({p["papel"] for p in m.get("papeis") or []}),
                   "parâmetros e expressões": len(m.get("expressoes") or {})},
        "relatório": {"páginas": sum(not p.get("oculta") and not p.get("dica") for p in rel["paginas"]), "páginas ocultas ou de dica": sum(bool(p.get("oculta") or p.get("dica")) for p in rel["paginas"]),
                      "visuais": len(visuais), "por tipo": dict(Counter(v["tipo"] for v in visuais).most_common())},
        "assinatura": assinatura(inv),
    }
    if plano:
        f = Counter(x["estado"] for x in plano["fidelidade"])
        migradas = {(c.get("origem") or {}).get("nome") for pg in plano["paginas"] for v in pg["visuais"] for c in v.get("colunas", []) if (c.get("origem") or {}).get("t") == "med"}
        b["migração"] = {"visuais": dict(f), "consultas": len(plano["datasets"]), "indicadores migrados": len(migradas & usadas),
                         "cobertura dos indicadores usados": round(100 * len(migradas & usadas) / len(usadas)) if usadas else 100,
                         "consultas conferíveis pelo link": sum(bool(d.get("dax")) for d in plano["datasets"].values())}
    return b


def riscos(b: dict) -> list[str]:
    o = []
    j, i, r = b["joins"], b["indicadores"], b["regras"]
    if j["dois sentidos"] or j["muitos para muitos"]:
        o.append(f"{j['dois sentidos']} join(s) nos dois sentidos e {j['muitos para muitos']} muitos-para-muitos: o resultado depende do filtro e é o que mais diverge no SQL")
    if j["inativos"]:
        o.append(f"{j['inativos']} join(s) inativo(s): só valem com USERELATIONSHIP; confira as medidas que os usam")
    if j.get("integridade assumida"):
        o.append(f"{j['integridade assumida']} join(s) com integridade referencial assumida: o Power BI esconde as linhas órfãs; se houver alguma, o total novo sai maior. Conte as órfãs antes de culpar a tradução")
    if i["complexidade"]["complexa"]:
        o.append(f"{i['complexidade']['complexa']} indicador(es) complexo(s) (iterador, tabela virtual ou cadeia longa): é onde o agente mais trabalha e onde a homologação mais acha diferença")
    if r["segurança por linha (papéis)"]:
        o.append("segurança por linha: não migra; recrie no Unity Catalog antes de abrir o relatório novo")
    if i["sem uso"]:
        o.append(f"{i['sem uso']} indicador(es) sem uso em visual: ficam fora da migração (confira se outro relatório usa o mesmo modelo)")
    if b["fontes no Databricks"]["com pendência"]:
        o.append(f"{b['fontes no Databricks']['com pendência']} tabela(s) com origem que o leitor não resolveu sozinho: veja LINHAGEM.md")
    if b["indicadores"]["total"] and not b["indicadores"]["com descrição"]:
        o.append("nenhum indicador tem descrição no Power BI: a homologação não terá o que conferir nas descrições")
    return o


def comparar(base: dict, agora: dict) -> list[str]:
    """O que mudou na origem desde a baseline: [] quando nada."""
    out = []
    for k in ("modelo", "relatorio"):
        if base["assinatura"][k] != agora["assinatura"][k]:
            out.append(f"o {'modelo' if k == 'modelo' else 'relatório'} do Power BI mudou desde a baseline")
    for g, ks in (("tabelas", ["total"]), ("joins", ["total", "ativos"]), ("indicadores", ["total", "usados nos visuais"]), ("relatório", ["páginas", "visuais"])):
        for k in ks:
            if base[g][k] != agora[g][k]:
                out.append(f"{g} · {k}: {base[g][k]} na baseline, {agora[g][k]} agora")
    return out


def gravar(pasta: pathlib.Path, inv: dict, plano: dict | None, nova_baseline=False) -> tuple[dict, list[str]]:
    """Grava ASSESSMENT.md e assessment.json; a baseline só na primeira vez (ou com nova_baseline). Devolve (big numbers, deriva)."""
    import migrar as M
    b = avaliar(inv, plano)
    fb = pasta / "baseline.json"
    vazia = fb.exists() and b["tabelas"]["total"] and not json.loads(fb.read_text(encoding="utf-8"))["tabelas"]["total"]      # a primeira leitura veio sem o modelo
    if nova_baseline or vazia or not fb.exists():
        M.grava(fb, json.dumps({"criada_em": dt.datetime.now().strftime("%d/%m/%Y %H:%M"), **{k: v for k, v in b.items() if k != "migração"}}, ensure_ascii=False, indent=1) + "\n")
    base = json.loads(fb.read_text(encoding="utf-8"))
    deriva = comparar(base, b)
    import catalogo_uc as C
    uc = C.ler(pasta)
    ms = melhorias(inv, b, uc)
    sf = se_ficar(inv)
    lido = {"modelo": bool(inv["modelo"]["tabelas"]), "ajustes": sf is not None, "catalogo": bool(uc), "catalogo_completo": bool(uc) and C.completo(uc)}      # o que não foi lido não some da lista (L41)
    M.grava(pasta / "assessment.json", json.dumps({**b, "deriva": deriva, "riscos": riscos(b), "melhorias": ms, "se_ficar": sf, "lido": lido}, ensure_ascii=False, indent=1) + "\n")
    M.grava(pasta / "ASSESSMENT.md", documento(inv.get("nome") or "Relatório", b, base, deriva, ms, C.resumo(uc) if uc else None, sf, inv.get("arquivos")))
    return b, deriva


def big_numbers(b: dict) -> list[tuple[str, object, str]]:
    i, j = b["indicadores"], b["joins"]
    return [("tabelas", b["tabelas"]["total"], f"{b['fontes no Databricks']['objetos']} objetos no Databricks"),
            ("colunas", b["colunas"]["total"], f"{b['colunas']['calculadas']} calculadas"),
            ("joins", j["total"], f"{j['inativos']} inativos, {j['dois sentidos']} nos dois sentidos"),
            ("indicadores", i["total"], f"{i['usados nos visuais']} nos visuais, {i['complexidade']['complexa']} complexos"),
            ("regras", sum(b["regras"]["filtros"].values()) + b["regras"]["segurança por linha (papéis)"], f"{sum(b['regras']['filtros'].values())} filtros, {b['regras']['segurança por linha (papéis)']} papéis de RLS"),
            ("páginas", b["relatório"]["páginas"], f"{b['relatório']['visuais']} visuais")]


def documento(nome, b, base, deriva, ms=(), uc=None, sf=None, arquivos=None) -> str:
    import migrar as M
    o = [f"# Assessment · {nome}", "", f"O que existe no Power BI lido. A baseline é de {base['criada_em']}: a homologação compara com ela.", "", "## Big numbers", "",
         "| | Total | Detalhe |", "|---|---:|---|"]
    o += [f"| {k} | {v} | {d} |" for k, v, d in big_numbers(b)]
    if arquivos:
        o += ["", "## Arquivos lidos", "", "O sha256 diz qual arquivo foi lido, mesmo que outro tenha o mesmo nome.", "", "| | Arquivo | Modificado em | Bytes | sha256 |", "|---|---|---|---:|---|"]
        o += [f"| {k} | {M.limpa(x['nome'])} | {x['modificado']} | {x['bytes']} | `{x['sha256'][:16]}` |" for k, x in arquivos.items()]
    con = b["fontes no Databricks"]["conectores"]
    o += ["", "## Origem no Databricks", ""]
    if uc:
        o += [f"- {x}" for x in uc] + ["", "O caminho de cada tabela até a base bruta está no `LINHAGEM.md`."]
    elif con.get("Databricks"):
        o += [f"{con['Databricks']} de {b['tabelas']['total']} tabelas do modelo leem o Databricks, de {b['fontes no Databricks']['objetos']} objeto(s) reconhecidos. "
              "Ainda não ligadas ao Unity Catalog: rode `migrar.py linhagem <apelido>` (só API, sem warehouse)."]
    else:
        o += ["Nenhuma tabela do modelo lê o Databricks."]
    if "migração" in b:
        mg = b["migração"]
        o += ["", "## O que a migração cobre", "", "| | |", "|---|---|",
              f"| visuais | {', '.join(f'{v} {k}' for k, v in mg['visuais'].items())} |",
              f"| indicadores usados que foram migrados | {mg['indicadores migrados']} ({mg['cobertura dos indicadores usados']}%) |",
              f"| consultas | {mg['consultas']}, {mg['consultas conferíveis pelo link']} conferíveis pelo link |"]
    o += ["", "## Mudou desde a baseline?", ""] + ([f"- {x}" for x in deriva] or ["Não: a origem é a mesma da baseline."])
    o += ["", "## Riscos", ""] + ([f"- {M.limpa(x)}" for x in riscos(b)] or ["Nenhum dos riscos conhecidos."])
    if ms:
        o += ["", "## Melhorias propostas", "", "Boas práticas do framework (docs/04_FRAMEWORK.md) para aplicar na migração. Nada aqui muda o workspace: cada uma pede o sim do dono, que se registra com `migrar.py melhorias <apelido>`.", "",
              "| Id | Área | Prioridade | O que a leitura mostra | Recomendação | Prática |", "|---|---|---|---|---|---|"]
        o += [f"| `{x['id']}` | {x['area']} | {x['prioridade']} | {M.limpa(x['achado'])} | {M.limpa(x['recomendacao'])} | {x['pratica']} |" for x in ms]
    o += ["", "## Se ficar no Power BI", "", f"Ajustes do [guia da Microsoft para Power BI no Databricks]({GUIA}), com o que muda na migração.", ""]
    if sf is None:
        o += ["**Não avaliado:** este arquivo não deixou ler os modos de armazenamento. Exporte o `.pbit` ou salve como `.pbip` e leia de novo."]
    elif not sf:
        o += ["Nenhum ajuste do guia a apontar."]
    else:
        o += ["| Prioridade | O que a leitura mostra | No Power BI | Na migração |", "|---|---|---|---|"]
        o += [f"| {x['prioridade']} | {M.limpa(x['achado'])} | {M.limpa(x['recomendacao'])} | {M.limpa(x['na_migracao'])} |" for x in sf]
    o += ["", "## Detalhe", ""]
    for g in ("tabelas", "fontes no Databricks", "colunas", "joins", "indicadores", "regras", "relatório"):
        o += [f"### {g.capitalize()}", "", "| | |", "|---|---|"] + [f"| {k} | {M.limpa(json.dumps(v, ensure_ascii=False) if isinstance(v, dict) else v)} |" for k, v in b[g].items()] + [""]
    o += [f"Assinatura: modelo `{b['assinatura']['modelo']}`, relatório `{b['assinatura']['relatorio']}`."]
    return "\n".join(o) + "\n"


# ---------- melhorias propostas (boas práticas do framework) ----------

SEMIADITIVAS = {"LASTDATE", "LASTNONBLANK", "LASTNONBLANKVALUE", "CLOSINGBALANCEMONTH", "OPENINGBALANCEMONTH", "ENDOFMONTH"}
PRIORIDADE = {"alta": 0, "média": 1, "baixa": 2}


def _ex(xs, n=3) -> str:
    xs = list(xs)
    return ", ".join(xs[:n]) + (f" e mais {len(xs) - n}" if len(xs) > n else "")


def melhorias(inv: dict, b: dict, uc: dict | None = None) -> list[dict]:
    """O que vale melhorar ao migrar, em desempenho, governança, ontologia e segurança, cada um com a prática do framework
    (docs/04_FRAMEWORK.md). Só aponta o que a leitura mostra; nada aqui muda o workspace."""
    import catalogo_uc as C
    m = inv["modelo"]
    ts = m["tabelas"]
    med = {n: (t, x) for t, tb in ts.items() for n, x in tb["medidas"].items()}
    usadas = {c["nome"] for p in inv["relatorio"]["paginas"] for v in p["visuais"] for cs in (v.get("papeis") or {}).values() for c in cs if c.get("t") == "med"}
    o = []

    def mel(i, itens, area, prio, achado, rec, pratica):      # i e itens: por onde a decisão do dono acha o achado (melhorias.py)
        o.append({"id": i, "itens": sorted(set(itens)), "area": area, "prioridade": prio, "achado": achado, "recomendacao": rec, "pratica": pratica})
    j = b["joins"]
    joins = [f"{r['de'][0]}[{r['de'][1]}] → {r['para'][0]}[{r['para'][1]}]" for r in m["relacoes"] if r["dois_lados"] or r["muitos_para_muitos"]]
    if j["dois sentidos"] or j["muitos para muitos"]:
        mel("join-dois-sentidos", joins, "desempenho", "alta", f"{j['dois sentidos']} join(s) nos dois sentidos e {j['muitos para muitos']} muitos-para-muitos",
            "modele em estrela com chaves substitutas e filtro num sentido só; o muitos-para-muitos vira tabela-ponte na gold", "P05, P08")
    comp = [n for n, (_, x) in med.items() if complexidade(m, n, x["dax"]) == "complexa" and n in usadas]
    if comp:
        mel("indicador-complexo", comp, "desempenho", "alta", f"{len(comp)} indicador(es) complexo(s) nos visuais: {_ex(comp)}",
            "leve o cálculo para a gold ou para uma metric view, em vez de repetir o iterador a cada consulta", "P18, P19")
    calc = [f"{t}[{c}]" for t, tb in ts.items() for c, x in tb["colunas"].items() if x.get("dax")]
    if calc:
        mel("coluna-calculada", calc, "desempenho", "média", f"{len(calc)} coluna(s) calculada(s) em DAX: {_ex(calc)}", "calcule na view ou na tabela da gold: uma vez na carga, não a cada abertura", "P05")
    virt = [n for n, t in ts.items() if (t.get("particao") or {}).get("tipo") == "calculated"]
    if virt:
        mel("tabela-calculada", virt, "desempenho", "média", f"{len(virt)} tabela(s) calculada(s) em DAX: {_ex(virt)}", "crie a tabela na gold: a do Power BI fica em memória e só o relatório a enxerga", "P05")
    largas = [n for n, t in ts.items() if len(t["colunas"]) > 32]
    if largas:
        mel("tabela-larga", largas, "desempenho", "média", f"{len(largas)} tabela(s) com mais de 32 colunas: {_ex(largas)}",
            "filtro em coluna depois da 32ª fica sem estatística: meça o uso com `tuning/tuning.py uso` antes de reordenar", "P47")
    chamadas = set()
    for n in usadas:
        chamadas |= set(Q.dependencias(m, n)["medidas"])
    sem_uso = sorted(set(med) - chamadas)
    if sem_uso:
        mel("indicador-sem-uso", sem_uso, "desempenho", "baixa", f"{len(sem_uso)} indicador(es) sem uso: {_ex(sem_uso)}", "não migre; se outro relatório usa o modelo, confirme antes de apagar", "P29")
    pags = [p["titulo"] for p in inv["relatorio"]["paginas"] if len(p["visuais"]) > 15]
    if pags:
        mel("pagina-cheia", pags, "desempenho", "média", f"{len(pags)} página(s) com mais de 15 visuais: {_ex(pags)}", "cada visual é uma consulta: junte cartões numa consulta só (o plano já faz) e divida a página", "P22")
    fora_uc = [n for n, t in ts.items() if (t.get("origem") or {}).get("conector") not in (None, "Databricks", "calculada em DAX", "só medidas")]
    if fora_uc:
        mel("fora-do-databricks", fora_uc, "governança", "alta", f"{len(fora_uc)} tabela(s) fora do Databricks: {_ex(fora_uc)}", "traga a fonte para o Unity Catalog antes da migração; sem isso o relatório novo não tem de onde ler", "P02, P42")
    sql = [n for n, t in ts.items() if (t.get("origem") or {}).get("sql")]
    if sql:
        mel("sql-no-relatorio", sql, "governança", "média", f"{len(sql)} tabela(s) com SQL escrito no Power BI: {_ex(sql)}", "transforme a consulta numa view da gold, com descrição e dono: a regra sai do relatório e vale para todos", "P05, P16")
    sd_t, sd_c, sd_m = b["tabelas"]["total"] - b["tabelas"]["com descrição"], b["colunas"]["total"] - b["colunas"]["com descrição"], b["indicadores"]["total"] - b["indicadores"]["com descrição"]
    nus = [f"tabela {n}" for n, t in ts.items() if not t.get("descricao")] + [f"{n}[{c}]" for n, t in ts.items() for c, x in t["colunas"].items() if not x.get("descricao")] + [f"[{n}]" for n, (_, x) in med.items() if not x.get("descricao")]
    if sd_c or sd_m or sd_t:
        mel("sem-descricao", nus, "governança", "média", f"sem descrição: {sd_t} tabela(s), {sd_c} coluna(s) e {sd_m} indicador(es)",
            "descreva no Unity Catalog (comentário e Wiki) e use a mesma descrição no relatório novo; a homologação confere as duas", "P13, P14")
    if not b["indicadores"]["com formato"] and b["indicadores"]["total"]:
        mel("sem-formato", med, "governança", "baixa", "nenhum indicador com formato", "declare o formato na ficha do KPI (moeda, percentual, casas)", "P52")
    usados = [n for n in sorted(usadas) if n in med]
    if usados:
        mel("ficha-de-kpi", usados, "ontologia", "alta", f"{len(usados)} indicador(es) usados no relatório", "registre cada um numa ficha de KPI (definição, dono, versão) e numa metric view com sinônimos, para a Genie, o painel e o Power BI darem o mesmo número",
            "P18, P52")
    semi = [n for n, (_, x) in med.items() if set(_funcoes(x["dax"])) & SEMIADITIVAS]
    if semi:
        mel("saldo-semiaditivo", semi, "ontologia", "alta", f"{len(semi)} indicador(es) de saldo (semiaditivos): {_ex(semi)}", "declare o fechamento semiaditivo na metric view: nunca some dias diferentes; vale o último dia do contexto", "P07, P19")
    conta = lambda v: " ".join((v["dax"] or "").split()).upper()      # noqa: E731
    rep = [x for x, n in Counter(conta(v) for _, v in med.values()).items() if n > 1 and x and not re.fullmatch(r"\[[^\]]+\]", x)]      # só repassar outra medida é o conserto, não a repetição
    if rep:
        mel("formula-repetida", [n for n, (_, v) in med.items() if conta(v) in rep], "ontologia", "média", f"{len(rep)} fórmula(s) repetida(s) com nomes diferentes", "uma fórmula, um KPI: unifique o nome e deixe os outros como sinônimos", "P52")
    sem_data = not any(t.get("data") for t in ts.values())
    if sem_data and any(set(_funcoes(x["dax"])) & FUNCOES["tempo"] for _, x in med.values()):
        mel("sem-calendario", ["modelo"], "ontologia", "média", "inteligência de tempo sem tabela de datas marcada", "use a dimensão de calendário da gold, marcada como data, nos acumulados e no mês anterior", "P19")
    if m.get("papeis"):
        mel("seguranca-por-linha", [p["papel"] for p in m["papeis"]], "segurança", "alta", f"segurança por linha em {len({p['papel'] for p in m['papeis']})} papel(éis)", "recrie como filtro de linha no Unity Catalog (ou como permissão por grupo) antes de abrir o relatório novo; ela não migra sozinha", "P15")
    pess = sorted({f"{t}[{c}]" for t, tb in ts.items() for c, x in tb["colunas"].items() if C.pessoal(x.get("fonte") or c) or C.pessoal(c)})
    if pess:
        mel("dado-pessoal", pess, "segurança", "alta", f"{len(pess)} coluna(s) com cara de dado pessoal: {_ex(pess)}",
            "marque com a tag `dado_pessoal` no Unity Catalog e não leve ao HTML (a migração já bloqueia); a ontologia liga entidades por chave substituta, nunca pelo identificador", "P15, P17")
    if (j["dois sentidos"] or j["muitos para muitos"]) and m.get("papeis"):
        mel("seguranca-dois-sentidos", joins, "segurança", "alta", "segurança por linha com join nos dois sentidos", "o filtro em dois sentidos pode abrir linhas que o papel deveria esconder: revise antes de recriar a regra", "P15")
    if uc:
        for x in C.melhorias(uc):
            mel(*x)
    o.sort(key=lambda x: (PRIORIDADE[x["prioridade"]], x["area"]))
    return o


GUIA = "https://learn.microsoft.com/pt-br/azure/databricks/cheat-sheet/power-bi"


def _modo(m: dict, t: str) -> str:
    """import, directquery, dual…; sem modo na tabela, vale o padrão do modelo (import, quando ele não diz)."""
    return str((m["tabelas"][t].get("particao") or {}).get("modo") or (m.get("ajustes") or {}).get("modo_padrao") or "import").lower()


def _le_databricks(m: dict, t: str) -> bool:
    return (m["tabelas"].get(t, {}).get("origem") or {}).get("conector") == "Databricks"


def _joins_diretos(m: dict) -> list[dict]:
    """Joins ativos que o Power BI manda para o Databricks: um lado em DirectQuery e o outro em DirectQuery ou Dual."""
    out = []
    for r in m["relacoes"]:
        ts = (r["de"][0], r["para"][0])
        if r["ativa"] and all(t in m["tabelas"] and _le_databricks(m, t) for t in ts):
            ms = {_modo(m, t) for t in ts}
            if "directquery" in ms and ms <= {"directquery", "dual"}:
                out.append(r)
    return out


def se_ficar(inv: dict) -> list[dict] | None:
    """Ajustes do guia da Microsoft para o Power BI sobre o Databricks (GUIA): valem se o relatório ficar no Power BI, e
    cada um diz o que muda na migração. None quando o arquivo não deixou ler os modos: não avaliado não é aprovado (L41)."""
    m, rel = inv["modelo"], inv["relatorio"]
    if not (m.get("ajustes") or {}).get("lidos"):
        return None
    ts, o = m["tabelas"], []

    def mel(i, itens, prio, achado, rec, migracao):
        o.append({"id": i, "itens": sorted(set(itens)), "prioridade": prio, "achado": achado, "recomendacao": rec, "na_migracao": migracao})
    dbx = [t for t in ts if _le_databricks(m, t)]
    diretas = [t for t in dbx if _modo(m, t) == "directquery"]
    um, muitos = {r["para"][0] for r in m["relacoes"] if r["ativa"]}, {r["de"][0] for r in m["relacoes"] if r["ativa"]}
    dims = sorted({r["para"][0] for r in _joins_diretos(m) if _modo(m, r["para"][0]) == "directquery" and _modo(m, r["de"][0]) == "directquery"} - muitos)
    if dims:
        mel("pbi-dimensao-dual", dims, "alta", f"{len(dims)} dimensão(ões) em DirectQuery: {_ex(dims)}", "ponha a dimensão no modo Dual e deixe o fato em DirectQuery: os filtros saem da memória e o join continua no Databricks",
            "não se aplica: o painel novo consulta tudo no Databricks")
    imp = sorted(t for t in dbx if t in muitos - um and _modo(m, t) == "import" and not ts[t].get("incremental") and ts[t]["particoes"] <= 1)
    if imp:
        mel("pbi-carga-completa", imp, "média", f"{len(imp)} fato(s) em Import, com carga completa a cada atualização: {_ex(imp)}", "avalie o DirectQuery no fato; se ficar em Import, ligue a atualização incremental",
            "não há cópia para atualizar: o painel lê a gold")
    sem = [r for r in _joins_diretos(m) if r.get("integridade") is False and not r["muitos_para_muitos"]]
    if sem:
        mel("pbi-integridade", [f"{r['de'][0]}[{r['de'][1]}] → {r['para'][0]}[{r['para'][1]}]" for r in sem], "média", f"{len(sem)} join(s) em DirectQuery sem integridade referencial: {_ex('.'.join(r['de']) for r in sem)}",
            "teste se há órfãs e chave vazia; só com zero marque \"Assumir integridade referencial\": o join passa de externo a interno e fica mais rápido. Com órfãs, marcar esconde linhas",
            "o mesmo teste decide se o join novo pode ser interno")
    if diretas and not any(t.get("agregacao") for t in ts.values()):
        mel("pbi-agregacao", ["modelo"], "baixa", f"{len(diretas)} tabela(s) em DirectQuery e nenhuma tabela de agregação", "se os cartões e totais forem lentos, crie uma agregação na gold ou ligue as agregações automáticas",
            "a metric view materializada faz esse papel")
    aj = m["ajustes"]
    if diretas and not (aj.get("conexoes") and aj.get("paralelismo")):
        falta = [n for k, n in (("conexoes", "máximo de conexões por fonte"), ("paralelismo", "paralelismo por consulta")) if not aj.get(k)]
        mel("pbi-paralelismo", falta, "baixa", f"paralelismo no padrão do Power BI ({' e '.join(falta)})", "ajuste junto com o tamanho do warehouse e meça: mais consultas ao mesmo tempo só ajudam se ele der conta",
            "não se aplica: o warehouse decide")
    if diretas and not rel.get("aplica_filtros"):
        pg = [p["titulo"] for p in rel["paginas"] if sum((Q.TIPOS.get(v["tipo"]) or ("",))[0] == "filtro" for v in p["visuais"]) >= 2
              and not any(str(v.get("acao") or "").lower() == "applyallslicers" for v in p["visuais"])]
        if pg:
            mel("pbi-botao-aplicar", pg, "média", f"{len(pg)} página(s) com 2 ou mais filtros e sem o botão de aplicar: {_ex(pg)}", "inclua os botões \"Aplicar todas as segmentações\" e \"Limpar todas as segmentações\": sem eles, cada clique dispara todas as consultas da página",
                "o HTML filtra sem nova consulta; no AI/BI, o filtro pode consultar de novo")
    fixo = sorted(t for t in dbx if re.search(r'\bDatabricks(?:MultiCloud)?\.(?:Catalogs|Query)\s*\(\s*"', (ts[t].get("particao") or {}).get("expr") or ""))
    if fixo:
        mel("pbi-endereco-fixo", fixo, "média", f"{len(fixo)} tabela(s) com o endereço do workspace fixo na consulta: {_ex(fixo)}", "use parâmetros para servidor, caminho e catálogo, um valor por ambiente",
            "no bundle, o ambiente é o target")
    o.sort(key=lambda x: PRIORIDADE[x["prioridade"]])
    return o


# ---------- desempenho: tempo de cada indicador e de abertura de cada página ----------

def ler_analisador(texto: str) -> dict[str, float]:
    """Exportação do Performance Analyzer do Power BI Desktop: ms por visual (id ou título), pela duração do ciclo do
    visual. Lido de forma tolerante: o formato não é documentado como contrato."""
    def t(s):
        return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    d = json.loads(texto)
    out = {}
    for e in d.get("events", []):
        if e.get("name") == "Visual Container Lifecycle" and e.get("start") and e.get("end"):
            mt = e.get("metrics") or {}
            ms = (t(e["end"]) - t(e["start"])).total_seconds() * 1000
            for k in (mt.get("visualId"), mt.get("visualTitle")):
                if k:
                    out[str(k)] = max(out.get(str(k), 0), ms)
    if not out:
        raise ValueError("não achei eventos 'Visual Container Lifecycle': exporte pelo Performance Analyzer (Exportar) depois de atualizar os visuais")
    return out


def desempenho(pasta: pathlib.Path, pbi_ms: dict | None = None, rodada=None) -> dict:
    """Junta os tempos: Databricks (cada consulta, medida no `consultar`) e Power BI (cada pergunta DAX pelo link, ou cada
    visual pelo Performance Analyzer). A abertura da página é o maior tempo entre as consultas dela: elas correm juntas."""
    import migrar as M
    plano = json.loads((pasta / "plano.json").read_text(encoding="utf-8"))
    db = (json.loads((pasta / "tempos.json").read_text(encoding="utf-8")) if (pasta / "tempos.json").exists() else {}).get("databricks_ms") or {}
    an = json.loads((pasta / "analisador.json").read_text(encoding="utf-8")) if (pasta / "analisador.json").exists() else {}
    pbi = dict(pbi_ms or {})
    fonte_pbi = "Performance Analyzer" if an else "pergunta DAX pelo link" if pbi else None
    inds, pags = [], []
    for pg in plano["paginas"]:
        pares = []
        for v in pg["visuais"]:
            ds = v.get("dataset")
            if not ds:
                continue
            x = db.get(ds)
            y = an.get(v.get("id") or "") or an.get(v.get("titulo") or "") if an else pbi.get(ds)
            inds.append({"pagina": pg["titulo"], "visual": v.get("titulo") or v["tipo"], "dataset": ds, "databricks_ms": x, "power_bi_ms": y})
            pares.append((x, y))
        pares = [p for p in pares if None not in p] or pares         # só o que foi medido nos dois lados se compara
        a_db, a_pbi = ([p[i] for p in pares if p[i] is not None] for i in (0, 1))
        pags.append({"pagina": pg["titulo"], "databricks_ms": max(a_db) if a_db else None, "power_bi_ms": max(a_pbi) if a_pbi else None})
    ganho = lambda p, d: round(100 * (p - d) / p) if p and d is not None else None      # noqa: E731
    for x in inds + pags:
        x["ganho_pct"] = ganho(x["power_bi_ms"], x["databricks_ms"])
    dois = [p for p in pags if p["databricks_ms"] is not None and p["power_bi_ms"] is not None]      # total e ganho só do que foi medido nos dois lados
    tot = {k: sum(p[k] for p in (dois or pags) if p[k] is not None) if any(p[k] is not None for p in pags) else None for k in ("databricks_ms", "power_bi_ms")}
    res = {"quando": dt.datetime.now().strftime("%d/%m/%Y %H:%M"), "rodada": rodada, "fonte_power_bi": fonte_pbi, "paginas": pags, "indicadores": inds,
           "total": {**tot, "ganho_pct": ganho(tot["power_bi_ms"], tot["databricks_ms"]) if dois else None, "comparadas": len(dois), "paginas": len(pags)}}
    hist_f = pasta / "desempenho.json"
    hist = json.loads(hist_f.read_text(encoding="utf-8")) if hist_f.exists() else []
    hist = [h for h in hist if h.get("rodada") != rodada or rodada is None] + [res]
    M.grava(hist_f, json.dumps(hist, ensure_ascii=False, indent=1) + "\n")
    M.grava(pasta / "DESEMPENHO.md", doc_desempenho(plano["nome"], res, hist))
    return res


def _ms(x):
    return "—" if x is None else f"{x:,.0f} ms".replace(",", ".")


def doc_desempenho(nome, r, hist) -> str:
    o = [f"# Desempenho · {nome}", "", f"Power BI medido por: {r['fonte_power_bi'] or 'não medido (dê o link ou o arquivo do Performance Analyzer)'}. "
         "Databricks: cada consulta do `consultar`, no warehouse. A abertura da página é a consulta mais lenta dela, porque elas correm juntas.", "",
         "Leia com cuidado: o tempo do Databricks é o da consulta do HTML, que já traz todos os valores de filtro, e muda com o warehouse frio ou com o cache. "
         "Meça mais de uma vez antes de concluir.", "",
         f"**Total das páginas{f' medidas nos dois lados ({r['total']['comparadas']} de {r['total']['paginas']})' if r['total'].get('comparadas') else ''}:** Power BI {_ms(r['total']['power_bi_ms'])} · Databricks {_ms(r['total']['databricks_ms'])}" +
         ("" if r["total"]["ganho_pct"] is None else f" · ganho {r['total']['ganho_pct']}%"), "",
         "## Abertura de cada página", "", "| Página | Power BI | Databricks | Ganho |", "|---|---:|---:|---:|"]
    o += [f"| {p['pagina']} | {_ms(p['power_bi_ms'])} | {_ms(p['databricks_ms'])} | {'' if p['ganho_pct'] is None else str(p['ganho_pct']) + '%'} |" for p in r["paginas"]]
    o += ["", "## Cada indicador (visual)", "", "| Página | Visual | Power BI | Databricks | Ganho |", "|---|---|---:|---:|---:|"]
    o += [f"| {i['pagina']} | {i['visual']} | {_ms(i['power_bi_ms'])} | {_ms(i['databricks_ms'])} | {'' if i['ganho_pct'] is None else str(i['ganho_pct']) + '%'} |"
          for i in sorted(r["indicadores"], key=lambda i: -(i["databricks_ms"] or 0))]
    if len(hist) > 1:
        o += ["", "## Entre as rodadas", "", "| Rodada | Quando | Power BI | Databricks | Ganho |", "|---|---|---:|---:|---:|"]
        o += [f"| {h.get('rodada') or '—'} | {h['quando']} | {_ms(h['total']['power_bi_ms'])} | {_ms(h['total']['databricks_ms'])} | {'' if h['total']['ganho_pct'] is None else str(h['total']['ganho_pct']) + '%'} |" for h in hist]
    return "\n".join(o) + "\n"


# ---------- diário e observabilidade ----------

def evento(pasta: pathlib.Path, etapa: str, resultado: str, **numeros):
    with (pasta / "eventos.jsonl").open("a", encoding="utf-8") as a:
        a.write(json.dumps({"quando": dt.datetime.now().isoformat(timespec="seconds"), "etapa": etapa, "resultado": resultado, **numeros}, ensure_ascii=False) + "\n")


def eventos(pasta: pathlib.Path) -> list[dict]:
    f = pasta / "eventos.jsonl"
    return [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()] if f.exists() else []


def situacao(pasta: pathlib.Path) -> dict:
    """Uma linha do painel: onde a migração está, com os big numbers e o último parecer."""
    a = json.loads((pasta / "assessment.json").read_text(encoding="utf-8")) if (pasta / "assessment.json").exists() else {}
    h = json.loads((pasta / "homologacao.json").read_text(encoding="utf-8"))["resumo"] if (pasta / "homologacao.json").exists() else {}
    ev = eventos(pasta)
    feitas = {e["etapa"] for e in ev}
    etapa = next((e for e in reversed(ETAPAS) if e in feitas), "lido" if a else "—")
    rod = [e for e in ev if e["etapa"] == "homologacao"]
    return {"apelido": pasta.name, "etapa": etapa, "parecer": h.get("parecer") or "—", "rodadas": len(rod),
            "tabelas": a.get("tabelas", {}).get("total"), "joins": a.get("joins", {}).get("total"), "indicadores": a.get("indicadores", {}).get("total"),
            "regras": (sum(a["regras"]["filtros"].values()) + a["regras"]["segurança por linha (papéis)"]) if a.get("regras") else None,
            "visuais": a.get("relatório", {}).get("visuais"), "pendentes": (a.get("migração") or {}).get("visuais", {}).get(Q.PENDENTE, 0),
            "cobertura": (a.get("migração") or {}).get("cobertura dos indicadores usados"), "mudou": bool(a.get("deriva")),
            "reprovados": h.get("reprovados"), "nao_conferidos": h.get("nao_conferidos"), "ultimo": ev[-1]["quando"] if ev else None,
            "causas": h.get("causas") or []}


def observar(saida: pathlib.Path, apelidos=None, destino: pathlib.Path | None = None) -> list[dict]:
    pastas = sorted(p for p in saida.iterdir() if p.is_dir() and (p / "plano.json").exists() and (not apelidos or p.name in apelidos)) if saida.exists() else []
    linhas = [situacao(p) for p in pastas]
    import migrar as M
    destino = destino or saida
    tot = {"relatórios": len(linhas), **{k: sum(x[k] or 0 for x in linhas) for k in ("tabelas", "joins", "indicadores", "regras", "visuais", "pendentes")},
           "homologados": sum(x["parecer"].startswith("HOMOLOGADO") for x in linhas), "reprovados": sum(x["parecer"] == "REPROVADO" for x in linhas),
           "sem homologação": sum(x["parecer"] == "—" for x in linhas), "origem mudou": sum(x["mudou"] for x in linhas)}
    causas = Counter(c for x in linhas for c in x["causas"])
    M.grava(destino / "OBSERVABILIDADE.json", json.dumps({"totais": tot, "relatorios": linhas, "causas": dict(causas)}, ensure_ascii=False, indent=1) + "\n")
    o = ["# Observabilidade da migração do Power BI", "", "## Big numbers", "", "| | |", "|---|---:|"] + [f"| {k} | {v} |" for k, v in tot.items()]
    o += ["", "## Por relatório", "", "| Relatório | Etapa | Parecer | Rodadas | Tabelas | Joins | Indicadores | Regras | Visuais | Pendentes | Cobertura | Origem mudou | Última ação |",
          "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|"]
    o += [f"| {x['apelido']} | {x['etapa']} | {x['parecer']} | {x['rodadas']} | {x['tabelas']} | {x['joins']} | {x['indicadores']} | {x['regras']} | {x['visuais']} | {x['pendentes']} | "
          f"{'' if x['cobertura'] is None else str(x['cobertura']) + '%'} | {'sim' if x['mudou'] else 'não'} | {x['ultimo'] or ''} |" for x in linhas]
    if causas:
        o += ["", "## Por que não bate (todas as homologações)", "", "| Causa | Relatórios |", "|---|---:|"] + [f"| {c} | {n} |" for c, n in causas.most_common()]
    M.grava(destino / "OBSERVABILIDADE.md", "\n".join(o) + "\n")
    M.grava(destino / "observabilidade.html", pagina(tot, linhas, causas))
    return linhas


def pagina(tot, linhas, causas) -> str:
    """Uma página só, sem rede, com as cores da fonte única do projeto (docs/marca/marca.json)."""
    try:
        cor = json.loads((pathlib.Path(__file__).resolve().parent.parent / "docs" / "marca" / "marca.json").read_text(encoding="utf-8"))
        c = {**{k: cor["painel"][k]["light"] for k in ("fundo", "cartao", "texto")}, "destaque": cor["painel"]["selecao"]["light"]}
    except (OSError, KeyError, IndexError, ValueError):
        c = {"fundo": "#ffffff", "cartao": "#ffffff", "texto": "#111111", "destaque": "#555555"}
    e = H.escape
    cards = "".join(f'<div class="c"><div class="n">{e(str(v))}</div><div class="r">{e(k)}</div></div>' for k, v in tot.items())
    cab = ["Relatório", "Etapa", "Parecer", "Rodadas", "Tabelas", "Joins", "Indicadores", "Regras", "Visuais", "Pendentes", "Cobertura", "Origem mudou"]
    lin = "".join("<tr>" + "".join(f"<td>{e(str(v))}</td>" for v in (x["apelido"], x["etapa"], x["parecer"], x["rodadas"], x["tabelas"], x["joins"], x["indicadores"], x["regras"],
                                                                     x["visuais"], x["pendentes"], "" if x["cobertura"] is None else f"{x['cobertura']}%", "sim" if x["mudou"] else "não")) + "</tr>" for x in linhas)
    cs = "".join(f"<tr><td>{e(k)}</td><td>{n}</td></tr>" for k, n in causas.most_common())
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'"><title>Observabilidade da migração do Power BI</title>
<style>body{{margin:0;background:{c['fundo']};color:{c['texto']};font:14px system-ui,sans-serif}}main{{max-width:1400px;margin:0 auto;padding:20px}}
.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px}}.c{{background:{c['cartao']};border-left:3px solid {c['destaque']};padding:10px 12px}}
.n{{font-size:26px;font-weight:600}}.r{{font-size:12px}}table{{border-collapse:collapse;width:100%;margin-top:12px;background:{c['cartao']}}}
th,td{{padding:6px 8px;border-bottom:1px solid #8883;text-align:left}}.w{{overflow-x:auto}}</style></head><body><main>
<h1>Observabilidade da migração do Power BI</h1><div class="g">{cards}</div>
<h2>Por relatório</h2><div class="w"><table><thead><tr>{''.join(f'<th scope="col">{h}</th>' for h in cab)}</tr></thead><tbody>{lin}</tbody></table></div>
{'<h2>Por que não bate</h2><table><thead><tr><th scope="col">Causa</th><th scope="col">Relatórios</th></tr></thead><tbody>' + cs + '</tbody></table>' if cs else ''}
</main></body></html>
"""


# ---------- testes sem rede e sem DuckDB (também os do lote; os mutantes dos dois portões rodam este `testar`) ----------

def casos() -> list[tuple[str, bool]]:
    import copy
    import os
    import tempfile
    import time
    import lote
    import migrar as M
    import testes as T
    out = []

    def ok(n, c):
        out.append((n, bool(c)))
    inv = T.lido(T.arquivo(T.layout(T.visuais_teste()), T.tmsl()))
    b = avaliar(inv, Q.Plano(inv).dic())
    ok("assessment: big numbers do modelo de teste (3 tabelas, 2 joins, 15 indicadores)", (b["tabelas"]["total"], b["joins"]["total"], b["indicadores"]["total"]) == (3, 2, 15)
       and b["relatório"]["visuais"] == 12 and sum(b["regras"]["filtros"].values()) == 2)
    ok("assessment: indicador com iterador é complexo; soma simples é simples", complexidade(inv["modelo"], "Receita", "SUMX(Vendas, Vendas[qtd] * Vendas[valor])") == "complexa"
       and complexidade(inv["modelo"], "V", "SUM(Vendas[valor])") == "simples")
    ok("assessment: cobertura dos indicadores usados", b["migração"]["indicadores migrados"] <= b["indicadores"]["usados nos visuais"] and 0 < b["migração"]["cobertura dos indicadores usados"] <= 100)
    i2 = copy.deepcopy(inv)
    i2["modelo"]["relacoes"][0].update(dois_lados=True, ativa=False)
    b2 = avaliar(i2)
    ok("assessment: join nos dois sentidos e inativo contam e viram risco", b2["joins"]["dois sentidos"] == 1 and b2["joins"]["inativos"] == 1 and any("dois sentidos" in r for r in riscos(b2)) and any("inativo" in r for r in riscos(b2)))
    i3 = copy.deepcopy(inv)
    i3["modelo"]["tabelas"]["Vendas"]["medidas"]["V"]["dax"] = "SUM(Vendas[custo])"
    ok("assessment: a assinatura muda quando só a fórmula muda", comparar(b, avaliar(i3)) and not comparar(b, avaliar(copy.deepcopy(inv))))
    with tempfile.TemporaryDirectory() as tmp:
        raiz = pathlib.Path(tmp)
        salvo = (M.SAIDA, M.RAIZ)
        M.SAIDA, M.RAIZ = raiz / "saida", raiz
        try:
            pasta = raiz / "saida" / "r1"
            M.gerar(copy.deepcopy(inv), pasta)
            (pasta / "inventario.json").write_text(json.dumps(inv, default=str), encoding="utf-8")
            base1 = (pasta / "baseline.json").read_text(encoding="utf-8")
            _, d = gravar(pasta, i3, None)
            ok("baseline: nasce na primeira leitura e não se reescreve sozinha", (pasta / "baseline.json").read_text(encoding="utf-8") == base1 and d)
            sem = copy.deepcopy(inv)
            sem["modelo"] = M.leitor.modelo_vazio()
            p2 = raiz / "saida" / "r2"
            p2.mkdir()
            gravar(p2, sem, None)
            _, d2 = gravar(p2, copy.deepcopy(inv), None)
            ok("baseline: feita sem o modelo, é refeita quando ele chega, sem acusar mudança", not d2 and json.loads((p2 / "baseline.json").read_text(encoding="utf-8"))["tabelas"]["total"])
            ok("baseline: a deriva aparece no ASSESSMENT.md", "mudou desde a baseline" in (pasta / "ASSESSMENT.md").read_text(encoding="utf-8"))
            import homologar as HO
            it = HO.baseline(pasta)
            ok("homologação: origem que mudou desde a baseline reprova (ressalva)", it and all(i["resultado"] == HO.REPROVADO and not i["bloqueia"] for i in it))
            _, d = gravar(pasta, i3, None, nova_baseline=True)
            ok("baseline: com --nova-baseline, a origem atual vira a referência", not d)
            # melhorias
            i4 = copy.deepcopy(inv)
            i4["modelo"]["relacoes"][0]["dois_lados"] = True
            i4["modelo"]["papeis"] = [{"papel": "Regional", "tabela": "Lojas", "dax": '[uf] = "SP"'}]
            i4["modelo"]["tabelas"]["Lojas"]["colunas"]["cpf_cliente"] = {"tipo": "string", "fonte": "cpf_cliente"}
            i4["modelo"]["tabelas"]["Vendas"]["medidas"]["Saldo"] = {"dax": "CALCULATE([V], LASTDATE(Cal[data]))", "formato": None, "descricao": "", "oculta": False}
            ms = melhorias(i4, avaliar(i4))
            areas = {(x["area"], x["pratica"]) for x in ms}
            ok("melhorias: join nos dois sentidos, RLS, dado pessoal, saldo e descrição, cada um com a prática",
               {("desempenho", "P05, P08"), ("segurança", "P15"), ("segurança", "P15, P17"), ("ontologia", "P07, P19"), ("governança", "P13, P14")} <= areas)
            ok("melhorias: RLS ganha a recomendação de recriar no Unity Catalog", any("filtro de linha no Unity Catalog" in x["recomendacao"] for x in ms))
            ok("melhorias: a alta prioridade vem primeiro", [PRIORIDADE[x["prioridade"]] for x in ms] == sorted(PRIORIDADE[x["prioridade"]] for x in ms))
            ok("melhorias: modelo sem RLS nem dado pessoal não recebe essas", not any(x["area"] == "segurança" for x in melhorias(inv, b)))
            ok("melhorias: vão ao ASSESSMENT.md", "## Melhorias propostas" in (pasta / "ASSESSMENT.md").read_text(encoding="utf-8"))

            # guia da Microsoft: se ficar no Power BI
            def guia(modos=None, rel_extra=None, **aj):
                x = copy.deepcopy(inv)
                for t, modo in (modos or {}).items():
                    x["modelo"]["tabelas"][t]["particao"]["modo"] = modo
                x["modelo"]["ajustes"].update(aj)
                x["relatorio"].update(rel_extra or {})
                return x
            tem = lambda x, s: any(s in y["achado"] for y in se_ficar(x))      # noqa: E731
            DQ = {"Vendas": "directQuery", "Lojas": "directQuery", "Cal": "dual"}
            dq = guia(DQ)
            ok("guia: dimensão em DirectQuery com fato em DirectQuery pede Dual; a que já é Dual, não", tem(dq, "1 dimensão(ões) em DirectQuery: Lojas") and not tem(guia({**DQ, "Lojas": "dual"}), "dimensão"))
            ok("guia: o modo padrão do modelo vale para a tabela sem modo", tem(guia(modo_padrao="directQuery"), "2 dimensão(ões)") and not tem(inv, "em DirectQuery"))
            ok("guia: fato em Import sem atualização incremental é apontado; com ela, não", tem(inv, "1 fato(s) em Import") and not tem(dq, "fato(s) em Import"))
            x = guia()
            x["modelo"]["tabelas"]["Vendas"]["incremental"] = True
            ok("guia: a atualização incremental tira o achado do Import", not tem(x, "fato(s) em Import"))
            x = guia(DQ)
            x["modelo"]["relacoes"][0]["integridade"] = True
            x["modelo"]["relacoes"][1]["integridade"] = None
            ok("guia: join sem integridade manda testar as órfãs antes; assumida ou não lida não é acusada", tem(dq, "2 join(s) em DirectQuery sem integridade") and not tem(x, "sem integridade")
               and any("teste se há órfãs" in y["recomendacao"] for y in se_ficar(dq)))
            ok("guia: integridade assumida vira risco da homologação, só em DirectQuery", any("esconde as linhas órfãs" in r for r in riscos(avaliar(x))) and not any("órfãs" in r for r in riscos(avaliar(dq))))
            ok("guia: a integridade não muda a assinatura, e a baseline antiga continua valendo", assinatura(x) == assinatura(dq))
            ok("guia: agregação e paralelismo só são cobrados em DirectQuery", tem(dq, "nenhuma tabela de agregação") and tem(dq, "paralelismo no padrão") and not tem(inv, "agregação") and not tem(inv, "paralelismo")
               and not tem(guia(DQ, conexoes="20", paralelismo="4"), "paralelismo"))
            bot = copy.deepcopy(dq)
            bot["relatorio"]["paginas"][0]["visuais"].append({"tipo": "actionButton", "acao": "ApplyAllSlicers", "papeis": {}})
            ok("guia: 2 filtros sem botão de aplicar; com o botão ou com a opção do relatório, não", tem(dq, "sem o botão de aplicar") and not tem(bot, "sem o botão") and not tem(guia(DQ, {"aplica_filtros": True}), "sem o botão"))
            x = guia()
            p = x["modelo"]["tabelas"]["Lojas"]["particao"]
            p["expr"] = p["expr"].replace("Catalogs(Servidor", 'Catalogs("exemplo"')
            ok("guia: endereço fixo na consulta é apontado sem mostrar o endereço", tem(x, "1 tabela(s) com o endereço") and "exemplo" not in json.dumps(se_ficar(x)) and not tem(inv, "endereço"))
            x = guia(lidos=False)
            ok("guia: sem ler os modos, o documento diz que não avaliou (L41)", se_ficar(x) is None and "Não avaliado" in documento("r", b, {**b, "criada_em": "-"}, [], sf=None))
            x = guia()
            x["modelo"]["tabelas"]["Cal"]["particao"]["tipo"] = "calculated"
            ok("melhorias: tabela calculada em DAX vai para a gold", any("tabela(s) calculada(s) em DAX: Cal" in y["achado"] for y in melhorias(x, avaliar(x))))
            ok("guia: as recomendações vão ao ASSESSMENT.md com o que muda na migração", "| Prioridade | O que a leitura mostra | No Power BI | Na migração |" in (pasta / "ASSESSMENT.md").read_text(encoding="utf-8"))

            # o que o leitor extrai para essas regras
            import leitor as L
            tm = L.ler_tmdl({"model.tmdl": "model Model\n\tdefaultMode: directQuery\n\tdataSourceDefaultMaxConnections: 20\n",
                             "relationships.tmdl": "relationship a\n\trelyOnReferentialIntegrity\n\tfromColumn: F.k\n\ttoColumn: D.k\n\nrelationship b\n\tfromColumn: F.j\n\ttoColumn: D.j\n",
                             "tables/F.tmdl": "table F\n\n\trefreshPolicy\n\t\tpolicyType: basic\n\n\tcolumn k\n\t\tsourceColumn: k\n\n\t\talternateOf\n\t\t\tbaseColumn: B.k\n\n\tpartition p = m\n\t\tmode: dual\n\t\tsource = 1\n",
                             "tables/D.tmdl": "table D\n\n\tcolumn k\n\t\tsourceColumn: k\n"})
            ok("leitor: TMDL traz integridade, incremental, agregação, modo e paralelismo", [r["integridade"] for r in tm["relacoes"]] == [True, False] and tm["tabelas"]["F"]["incremental"] and tm["tabelas"]["F"]["agregacao"]
               and not tm["tabelas"]["D"]["incremental"] and _modo(tm, "F") == "dual" and _modo(tm, "D") == "directquery" and tm["ajustes"] == {"lidos": True, "modo_padrao": "directQuery", "conexoes": "20"})
            tj = L.ler_tmsl({"model": {"maxParallelismPerQuery": 4, "tables": [{"name": "F", "refreshPolicy": {"policyType": "basic"}, "columns": [{"name": "k", "alternateOf": {"baseTable": "B"}}]}, {"name": "D"}],
                                       "relationships": [{"fromTable": "F", "fromColumn": "k", "toTable": "D", "toColumn": "k", "relyOnReferentialIntegrity": True}]}})
            ok("leitor: o modelo do .pbit traz os mesmos campos", tj["relacoes"][0]["integridade"] and tj["tabelas"]["F"]["incremental"] and tj["tabelas"]["F"]["agregacao"] and not tj["tabelas"]["D"]["agregacao"] and tj["ajustes"]["paralelismo"] == "4")
            lit = lambda v: {"expr": {"Literal": {"Value": v}}}      # noqa: E731
            bt = L.visual("b", {}, {"visualType": "actionButton", "visualContainerObjects": {"visualLink": [{"properties": {"type": lit("'ApplyAllSlicers'")}}]}}, [])
            ok("leitor: o botão de aplicar e a opção de reduzir consultas são reconhecidos", bt["acao"] == "ApplyAllSlicers"
               and L.ler_layout({"sections": [], "config": json.dumps({"slowDataSourceSettings": {"isApplyAllButtonEnabled": True}})})["aplica_filtros"]
               and L.ler_pbir({"report.json": '{"slowDataSourceSettings": {"isSlicerSelectionsButtonEnabled": true}}'})["aplica_filtros"] and not L.ler_layout({"sections": []})["aplica_filtros"])

            # desempenho
            plano = json.loads((pasta / "plano.json").read_text(encoding="utf-8"))
            dss = [v["dataset"] for v in plano["paginas"][0]["visuais"] if v.get("dataset")]
            (pasta / "tempos.json").write_text(json.dumps({"databricks_ms": {d: 100.0 * (k + 1) for k, d in enumerate(dict.fromkeys(dss))}}), encoding="utf-8")
            r = desempenho(pasta, {d: 1000.0 for d in dss}, rodada=1)
            pg = r["paginas"][0]
            ok("desempenho: a abertura da página é a consulta mais lenta, não a soma", pg["databricks_ms"] == 100.0 * len(dict.fromkeys(dss)) and pg["power_bi_ms"] == 1000.0)
            ok("desempenho: ganho em % sobre o Power BI", pg["ganho_pct"] == round(100 * (1000 - pg["databricks_ms"]) / 1000) and r["fonte_power_bi"] == "pergunta DAX pelo link")
            desempenho(pasta, {d: 2000.0 for d in dss}, rodada=2)
            md = (pasta / "DESEMPENHO.md").read_text(encoding="utf-8")
            ok("desempenho: cada rodada fica para o comparativo entre versões", "## Entre as rodadas" in md and len(json.loads((pasta / "desempenho.json").read_text(encoding="utf-8"))) == 2)
            uma = next(i["dataset"] for i in r["indicadores"] if i["databricks_ms"] is not None)
            guardado = (pasta / "plano.json").read_text(encoding="utf-8")                      # uma segunda página, medida só no Databricks
            (pasta / "plano.json").write_text(json.dumps({**plano, "paginas": plano["paginas"][:1] + [{"titulo": "Outra", "visuais": [{"tipo": "kpi", "titulo": "o", "dataset": "outra"}]}]}), encoding="utf-8")
            (pasta / "tempos.json").write_text(json.dumps({"databricks_ms": {**{d: 100.0 * (k + 1) for k, d in enumerate(dict.fromkeys(dss))}, "outra": 900.0}}), encoding="utf-8")
            so = desempenho(pasta, {uma: 1000.0})
            (pasta / "plano.json").write_text(guardado, encoding="utf-8")
            ok("desempenho: o ganho só compara a página e o visual medidos nos dois lados", so["total"]["databricks_ms"] == sum(p["databricks_ms"] for p in so["paginas"] if p["power_bi_ms"] is not None)
               and (so["total"]["comparadas"], so["total"]["paginas"]) == (1, 2)
               and all(p["databricks_ms"] == max(i["databricks_ms"] for i in so["indicadores"] if i["pagina"] == p["pagina"] and i["power_bi_ms"] is not None) for p in so["paginas"] if p["power_bi_ms"] is not None))
            sem = desempenho(pasta)
            ok("desempenho: sem o tempo do Power BI não há ganho inventado", sem["total"]["ganho_pct"] is None and sem["fonte_power_bi"] is None and all(x["ganho_pct"] is None for x in sem["paginas"] + sem["indicadores"]))
            v0 = next(v for v in plano["paginas"][0]["visuais"] if v.get("dataset"))
            ex = {"version": "1.1.0", "events": [{"name": "Visual Container Lifecycle", "start": "2026-12-17T10:00:00.000Z", "end": "2026-12-17T10:00:01.500Z", "metrics": {"visualId": v0["id"], "visualTitle": "x"}}]}
            an = ler_analisador(json.dumps(ex))
            (pasta / "analisador.json").write_text(json.dumps(an), encoding="utf-8")
            ra = desempenho(pasta)
            ok("desempenho: o Performance Analyzer dá o tempo por visual", an[v0["id"]] == 1500.0 and ra["fonte_power_bi"] == "Performance Analyzer" and ra["paginas"][0]["power_bi_ms"] == 1500.0)
            try:
                ler_analisador('{"events": []}')
                ok("desempenho: exportação sem eventos de visual é recusada", False)
            except ValueError:
                ok("desempenho: exportação sem eventos de visual é recusada", True)
            import homologar as HO
            its = HO.itens_desempenho(r)
            ok("desempenho: vai à matriz como informação e não barra a homologação", its and all(i["resultado"] == HO.INFO and not i["bloqueia"] for i in its)
               and HO.parecer([HO._item("V:x", "valor", "x", 1, 1, HO.APROVADO, True)] + its) == HO.HOMOLOGADO)

            evento(pasta, "leitura", "ok")
            evento(pasta, "homologacao", "REPROVADO")
            ok("diário: os eventos ficam em ordem e a etapa é a última feita", [e["etapa"] for e in eventos(pasta)] == ["leitura", "homologacao"] and situacao(pasta)["etapa"] == "homologacao")
            ls = observar(M.SAIDA)
            h = (M.SAIDA / "observabilidade.html").read_text(encoding="utf-8")
            ok("observabilidade: uma linha por relatório, em .md, .json e .html sem script", len(ls) == 1 and ls[0]["indicadores"] == 15 and "<script" not in h and "default-src 'none'" in h)

            # lote
            longos = ("relatorio_carteira_comercial_norte", "relatorio_carteira_comercial_sul", "resumo")

            def nomear(n, ks):
                try:
                    return lote.nomear(n, ks)
                except SystemExit:
                    return dict.fromkeys(ks, "x")
            ap = nomear("lote_financeiro_mensal", longos)
            ok("lote: nomes longos com o mesmo começo ganham apelidos diferentes, sempre os mesmos, e o nome sem conflito não muda",
               len(set(ap.values())) == 3 and all(len(a) <= 40 and Q.apelido(a) == a for a in ap.values()) and ap == nomear("lote_financeiro_mensal", longos[::-1]) and ap["resumo"] == "lote_financeiro_mensal_resumo")
            ok("lote: nomes que só diferem na pontuação também se separam", len(set(nomear("l", ("vendas a", "vendas-a")).values())) == 2)
            (raiz / "maiusculo").mkdir()
            (raiz / "maiusculo" / "MEU.PBIP").write_text("{}", encoding="utf-8")
            ok("lote: acha o .PBIP em maiúsculas", [a["formato"] for a in lote.descobrir(raiz / "maiusculo")[0]] == [".pbip"])
            dois = raiz / "dois"
            dois.mkdir()
            for n, m in (("Relatorio_Carteira_Comercial_Norte", "SoNorte"), ("Relatorio_Carteira_Comercial_Sul", "SoSul")):
                (dois / f"{n}.pbit").write_bytes(T.arquivo(T.layout(T.visuais_teste()), T.tmsl({m: "SUM(Vendas[qtd])"})))
            try:
                with contextlib_silencio():
                    r = lote.rodar(str(dois), "lote_financeiro_mensal")
                cada = [(M.SAIDA / x["apelido"] / "MODELO.md").read_text(encoding="utf-8") for x in json.loads((M.SAIDA / "lote_lote_financeiro_mensal" / "lote.json").read_text(encoding="utf-8"))["relatorios"]]
            except SystemExit:
                r, cada = 1, []
            ok("lote: um relatório não escreve por cima do outro", r == 0 and [("SoNorte" in d, "SoSul" in d) for d in cada] == [(True, False), (False, True)])
            ok("lote: nomes parecidos são o mesmo relatório", {lote.chave(x) for x in ("Vendas (1)", "vendas_v2", "Vendas - cópia", "VENDAS final", "Vendas.Report")} == {"vendas"})
            src = raiz / "entrada"
            (src / "sub").mkdir(parents=True)
            lay = T.layout(T.visuais_teste())
            (src / "Vendas.pbit").write_bytes(T.arquivo(lay, T.tmsl()))
            (src / "sub" / "Vendas (1).pbix").write_bytes(T.arquivo(lay))
            (src / "Painel.pbix").write_bytes(T.arquivo(lay))
            (src / "Painel modelo.pbit").write_bytes(T.arquivo({"sections": []}, T.tmsl()))
            (src / "conexao.pbids").write_text("{}", encoding="utf-8")
            (src / "Projeto.Report").mkdir()
            (src / "Projeto.Report" / "x.pbix").write_bytes(b"nao entra")
            ach, fora = lote.descobrir(src)
            ok("lote: acha .pbix, .pbit e pastas, ignora o que está dentro do projeto e diz o que fica de fora",
               len(ach) == 5 and not any("x.pbix" in str(a["caminho"]) for a in ach) and [f["arquivo"] for f in fora] == ["conexao.pbids"])
            import shutil
            shutil.rmtree(src / "Projeto.Report")          # pasta de projeto vazia não abre: fica fora deste caso
            with contextlib_silencio():
                r = lote.rodar(str(src), "t")
            lj = json.loads((M.SAIDA / "lote_t" / "lote.json").read_text(encoding="utf-8"))
            por = {x["relatorio"]: x for x in lj["relatorios"]}
            ok("lote: versões iguais usam a fonte mais completa (.pbit antes do .pbix)", por["vendas"]["fonte"] == "Vendas.pbit" and por["vendas"]["situacao"] == "migrado")
            ok("lote: relatório sem modelo pega o modelo de outra versão", por["painel"]["situacao"] == "migrado" and "o modelo vem de" in por["painel"]["porque"]
               and por["painel"]["pendentes"] < por["painel"]["visuais"])
            ok("lote: tudo migrado e sem diferença sai com 0, com observabilidade do lote", r == 0 and (M.SAIDA / "lote_t" / "OBSERVABILIDADE.md").exists())
            (src / "Vendas.pbit").write_bytes(T.arquivo(lay, T.tmsl({"Nova": "SUM(Vendas[qtd])"})))
            novo = src / "sub" / "Vendas (1).pbix"
            novo.write_bytes(T.arquivo(lay, T.tmsl()))
            os.utime(src / "Vendas.pbit", (time.time() - 100, time.time() - 100))
            with contextlib_silencio():
                r = lote.rodar(str(src), "t")
            lj = json.loads((M.SAIDA / "lote_t" / "lote.json").read_text(encoding="utf-8"))
            v = {x["relatorio"]: x for x in lj["relatorios"]}["vendas"]
            ok("lote: versões diferentes aparecem, usam a mais recente e param o lote para o dono", v["diferencas"] and v["fonte"].endswith("Vendas (1).pbix") and r == 1)
        finally:
            M.SAIDA, M.RAIZ = salvo
    return out


class contextlib_silencio:
    def __enter__(self):
        import contextlib
        import io
        self.c = contextlib.redirect_stdout(io.StringIO())
        return self.c.__enter__()

    def __exit__(self, *a):
        return self.c.__exit__(*a)


def testar() -> int:
    cs = casos()
    for n, c in cs:
        print(f"{'ok   ' if c else 'FALHA'} {n}")
    ruins = sum(not c for _, c in cs)
    print(f"{len(cs) - ruins} de {len(cs)} testes do assessment e do lote passaram")
    return 1 if ruins else 0


if __name__ == "__main__":
    import sys
    sys.exit(testar() if sys.argv[1:] == ["testar"] else (print("uso: assessment.py testar (os comandos são `migrar.py assessment`, `observar` e `lote`)") or 2))

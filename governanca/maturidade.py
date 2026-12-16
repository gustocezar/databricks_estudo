"""Medidor de maturidade do módulo de governança e consumo (docs/10_GOVERNANCA_E_CONSUMO.md, P53).

Mede 8 pilares (catálogo, modelo de dados, qualidade e completude, métricas, ontologia, painéis, Genie e apps,
operação) em 4 níveis, só com o que as etapas do projeto já gravaram no repositório. Não usa rede nem cota.

- nível 0 · ausente: o pilar não tem nem o critério do nível 1;
- nível 1 · existe: o código e os objetos existem;
- nível 2 · medido: uma conferência gravada prova que o pilar entrega o que promete;
- nível 3 · gerido: há meta, dono e rotina diária, e nada do pilar espera decisão.

O nível do pilar é o maior nível com todos os critérios dele e dos níveis de baixo atendidos. Critério sem fonte
gravada conta como não atendido ("sem fonte"): o medidor não supõe.

    python3 governanca/maturidade.py avaliar   # sem rede: governanca/maturidade/MATURIDADE.md e maturidade.json
    python3 governanca/maturidade.py testar    # sem rede, no CI

Para mudar um critério, edite a lista PILARES. A data de cada fonte entra na evidência: fonte velha se vê no quadro.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
PASTA = AQUI / "maturidade"
NIVEIS = {0: "ausente", 1: "existe", 2: "medido", 3: "gerido"}
META_GENIE = 0.9       # acerto mínimo da avaliação da Genie (P24)
META_PRONTIDAO = 90.0  # nota mínima de prontidão da ontologia (P25) para o nível 3
META_PRONTIDAO_2 = 80.0


def _json(rel):
    p = RAIZ / rel
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _texto(rel):
    p = RAIZ / rel
    return p.read_text(encoding="utf-8") if p.exists() else None


def _sem(fonte):
    return None, "sem fonte gravada", fonte


# ---------------------------------------------------------------- critérios: cada um devolve (ok, evidência, fonte)

def _principais():
    a = _json("governanca/auditoria_metadados.json")
    return None if a is None else [s for s in a["schemas"] if s.get("grupo") == "principal"]


def c_tabelas_descritas():
    f = "governanca/auditoria_metadados.json"
    ss = _principais()
    if ss is None:
        return _sem(f)
    ts = [t for s in ss for t in s["tabelas"]]
    ok = sum(bool((t.get("comentario") or "").strip()) for t in ts)
    return ok == len(ts) and ts != [], f"{ok} de {len(ts)} tabelas e visões principais com descrição", f


def c_colunas_descritas():
    f = "governanca/auditoria_metadados.json"
    ss = _principais()
    if ss is None:
        return _sem(f)
    cs = [c for s in ss for t in s["tabelas"] for c in t.get("colunas", [])]
    ok = sum(bool((c.get("comentario") or "").strip()) for c in cs)
    return ok == len(cs) and cs != [], f"{ok} de {len(cs)} colunas principais com descrição", f


def c_dado_pessoal():
    f = "governanca/auditoria_metadados.json"
    ss = _principais()
    if ss is None:
        return _sem(f)
    pii = [c for s in ss for t in s["tabelas"] for c in t.get("colunas", []) if c.get("pii")]
    marcadas = sum("dado_pessoal" in (c.get("tags") or {}) for c in pii)
    return pii != [] and marcadas == len(pii), f"{marcadas} de {len(pii)} colunas de dado pessoal com a tag dado_pessoal", f


def c_wikis():
    f = "governanca/semantica_aplicada.json"
    s = _json(f)
    if s is None:
        return _sem(f)
    ws = s.get("wikis", [])
    pub = sum(1 for w in ws if len(w) > 1 and w[1] == "publicada")
    return ws != [] and pub == len(ws), f"{pub} de {len(ws)} Wikis publicadas", f


def c_acesso_genie():
    f = "governanca/acesso_genie.json"
    a = _json(f)
    if a is None:
        return _sem(f)
    return bool(a.get("grants")), f"grupo {a.get('grupo')}: {len(a.get('grants', []))} permissões mínimas, só as fontes dos espaços", f


def _tags():
    return _json("governanca/tags_inventario.json")


def c_tags_obrigatorias():
    f = "governanca/tags_inventario.json"
    t = _tags()
    if t is None:
        return _sem(f)
    rs = [r for r in t["recursos"] if r["tipo"] in ("job", "pipeline")]
    ok = sum(not r["faltam"] for r in rs)
    return ok == len(rs) and rs != [], f"{ok} de {len(rs)} jobs e pipelines com as {len(t['obrigatorias'])} tags obrigatórias (em {t['gerado_em'][:10]})", f


def _conformidade():
    return _json("conformidade/conferencia.json")


def c_doc01_na_meta():
    f = "conformidade/conferencia.json"
    c = _conformidade()
    if c is None:
        return _sem(f)
    r = next((x for x in c["regras"] if x["regra_id"] == "DOC01"), None)
    if r is None:
        return None, "regra DOC01 ausente", f
    return float(r["pct_conforme"]) >= float(r["meta_pct"]), f"DOC01 (tabela descrita) {r['pct_conforme']}% no workspace inteiro, meta {r['meta_pct']}% (em {c['conferido_em'][:10]})", f


def c_modelo_chaves():
    f = "governanca/modelo_dados.json"
    m = _json(f)
    if m is None:
        return _sem(f)
    gold = {k: v for k, v in m.items() if k.startswith("gold.")}
    com = sum(bool(v.get("chave")) for v in gold.values())
    return gold != {} and com == len(gold), f"{com} de {len(gold)} ativos da gold com chave declarada", f


def c_contrato():
    f = "contratos/pos_venda_gold.odcs.yaml"
    t = _texto(f)
    if t is None:
        return _sem(f)
    tem = all(x in t for x in ("apiVersion: v3.1.0", "team:", "slaProperties:"))
    return tem, "contrato ODCS v3.1.0 da gold com dono (team) e prazo (slaProperties)" if tem else "contrato sem dono ou sem prazo", f


def _tarefas_sonda():
    t = _texto("conformidade/databricks.yml") or ""
    return set(re.findall(r"task_key:\s*(\w+)", t))


def c_sonda(tarefas, oque):
    def f():
        fonte = "conformidade/databricks.yml"
        ts = _tarefas_sonda()
        if not ts:
            return _sem(fonte)
        falta = [x for x in tarefas if x not in ts]
        return not falta, f"sonda diária das 06:45 com {oque}" + (f"; falta {', '.join(falta)}" if falta else ""), fonte
    return f


def _regras():
    import yaml
    p = RAIZ / "regras/catalogo/catalogo_regras.yml"
    return yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else None


def c_regras_vigencia():
    f = "regras/catalogo/catalogo_regras.yml"
    c = _regras()
    if c is None:
        return _sem(f)
    vs = [v for r in c["regras"] for v in r["versoes"]]
    ok = sum(all(k in v for k in ("vigente_de", "motivo", "origem", "aprovado_por")) for v in vs)
    return ok == len(vs) and vs != [], f"{len(c['regras'])} regras, {ok} de {len(vs)} versões com vigência, motivo, origem e aprovação", f


def c_dimensoes_com_regra():
    f = "regras/catalogo/catalogo_regras.yml"
    c = _regras()
    if c is None:
        return _sem(f)
    sys.path.insert(0, str(RAIZ / "regras/catalogo"))
    from gerar_catalogo import DIMENSOES_ESPERADAS  # noqa: E402
    tem = {r.get("dimensao") for r in c["regras"]}
    falta = [d for d in DIMENSOES_ESPERADAS if d not in tem]
    n = sum(r.get("dimensao") == "completude" for r in c["regras"])
    return not falta, f"as {len(DIMENSOES_ESPERADAS)} dimensões esperadas do score com regra" + (f"; falta {', '.join(falta)}" if falta else "") + f"; completude em {n} de {len(c['regras'])} regras", f


def c_completude_por_coluna():
    f = "governanca/qualidade_central.py"
    t = _texto(f)
    if t is None:
        return _sem(f)
    sys.path.insert(0, str(AQUI))
    import qualidade_central as qc  # noqa: E402
    n = sum(len(x["colunas"]) for x in qc.COMPLETUDE)
    return n > 0, f"v_completude: {len(qc.COMPLETUDE)} tabelas e {n} colunas críticas da bronze e da gold (N56)", f


def _item(i):
    d = _json("noturno/itens.json") or {"itens": []}
    return next((x for x in d["itens"] if x["id"] == i), None)


def c_backlog_feito(i, oque):
    def f():
        fonte = "noturno/itens.json"
        x = _item(i)
        if x is None:
            return None, f"{i} fora do backlog", fonte
        return x["estado"] == "feito", f"{i} ({oque}): {x['estado']}", fonte
    return f


def c_regra_p0():
    f = "regras/catalogo/catalogo_regras.yml"
    c = _regras()
    if c is None:
        return _sem(f)
    # N72: a severidade fica na regra (o mesmo formato do gerador e do score), e só a regra aprovada conta
    import importlib
    sys.path.insert(0, str(RAIZ / "regras" / "catalogo"))
    gc = importlib.import_module("gerar_catalogo")
    n = sum(1 for r in c["regras"] if gc.aprovadas(r) and gc.severidade(r) == ("P0", "declarada"))
    return n > 0, f"{n} regras aprovadas com severidade P0 declarada pelo dono (veto do dia, P51)", f


def c_metric_views():
    f = "governanca/ontologia.sql"
    t = _texto(f)
    if t is None:
        return _sem(f)
    n = t.count("WITH METRICS")
    return n > 0, f"{n} metric views na ontologia", f


def c_fichas_kpi():
    f = "governanca/kpis/kpis.json"
    k, fichas = _json(f), _texto("governanca/kpis/FICHAS.md") or ""
    if k is None:
        return _sem(f)
    completas = sum(all(x.get(c) for c in ("definicao", "formula", "aditividade", "versao", "consumidores")) for x in k)
    donos = fichas.count("**Dono:**")
    return completas == len(k) and donos == len(k), f"{len(k)} fichas de KPI, {completas} com definição, fórmula, aditividade, versão e consumidores; {donos} com dono", f


def c_paridade():
    f = "governanca/kpis/PARIDADE.md"
    t = _texto(f)
    if t is None:
        return _sem(f)
    sim, nao = t.count("| sim |"), t.count("| não |")
    data = re.search(r"em (\d{2}/\d{2}/\d{4})", t)
    # N71: os pares esperados (fichas × consumidores) têm de estar todos medidos e iguais, não só um
    ks = _json("governanca/kpis/kpis.json") or []
    esperados = {(k["id"], c) for k in ks for c in k.get("consumidores", [])}
    iguais = set(re.findall(r"^\| (\w+) \| (\w+) \|.*\| sim \|\s*$", t, re.M))
    faltam = sorted(esperados - iguais)
    ok = bool(esperados) and not faltam and nao == 0
    falta = f"; faltam {len(faltam)} de {len(esperados)} pares ({', '.join(f'{a}×{b}' for a, b in faltam[:3])}{'…' if len(faltam) > 3 else ''})" if faltam else ""
    return ok, (f"{len(esperados & iguais)} de {len(esperados)} pares KPI × consumidor iguais, {nao} diferentes "
                f"(em {data.group(1) if data else '?'}){falta}"), f


def c_caso_integrado():
    f = "governanca/caso_integrado/resposta.json"
    r = _json(f)
    if r is None:
        return _sem(f)
    cs = r["conferencias"]
    ok = sum(bool(c["ok"]) for c in cs)
    return ok == len(cs) and cs != [], f"caso integrado: {ok} de {len(cs)} conferências fecham", f


def c_ontologia_sem_id():
    f = "governanca/ontologia.sql"
    t = _texto(f)
    if t is None:
        return _sem(f)
    # cliente_id só pode aparecer dentro de um COMMENT (a explicação da chave substituta), nunca como coluna ou junção
    sem_comentario = re.sub(r"'(?:[^']|'')*'", "''", t)
    n = len(re.findall(r"\bcliente_id\b", sem_comentario))
    return n == 0, f"a ontologia liga as entidades por cliente_sk; cliente_id fora de comentário: {n}", f


def _prontidao():
    ps = sorted((RAIZ / "governanca/ontologia_readiness").glob("avaliacao_pos_venda*.json"),
                key=lambda p: int(re.search(r"_(\d+)\.json$", p.name).group(1)) if re.search(r"_(\d+)\.json$", p.name) else 1)
    return ps


def c_prontidao(meta, historico):
    def f():
        ps = _prontidao()
        if not ps:
            return _sem("governanca/ontologia_readiness/")
        ult = json.loads(ps[-1].read_text(encoding="utf-8"))["overall"]
        ok = ult["score"] >= meta and (len(ps) > 1 or not historico)
        ev = f"prontidão da ontologia {ult['score']} ({ult['readiness_stage']}), {len(ps)} avaliações, a última em {ult['assessed_at'][:10]}; meta {meta}"
        return ok, ev, f"governanca/ontologia_readiness/{ps[-1].name}"
    return f


def _paineis(nome):
    return _json(f"governanca/paineis/{nome}.json")


def c_paineis_gerados():
    # o caminho conta a partir da raiz: rodando num worktree, que mora em .claude/worktrees, a raiz inteira sairia
    srcs = [p for p in RAIZ.rglob("*.lvdash.json") if not {".claude", ".git"} & set(p.relative_to(RAIZ).parts)]
    marca = (RAIZ / "docs/marca/marca.json").exists()
    return srcs != [] and marca, f"{len(srcs)} painéis gerados por código; cores de docs/marca/marca.json" if marca else "sem marca.json", "*.lvdash.json"


def c_paineis(nome, oque):
    def f():
        fonte = f"governanca/paineis/{nome}.json"
        d = _paineis(nome)
        if d is None:
            return _sem(fonte)
        erros = sum(1 for p in d["paineis"] for a in p.get("achados", []) if a["nivel"] == "erro")
        return d["paineis"] != [] and erros == 0 and not d.get("interrompido"), f"{oque}: {len(d['paineis'])} painéis, {erros} erros (em {d['data']})", fonte
    return f


def c_powerbi():
    f = "paineis_financeiros/powerbi/auditoria/README.md"
    t = _texto(f)
    proj = (RAIZ / "paineis_financeiros/powerbi/projeto").exists()
    if t is None:
        return _sem(f)
    return proj, "projeto Power BI gerado por código, com auditoria e paridade na ficha dos KPIs" if proj else "sem projeto Power BI", f


def c_genie_espacos():
    f = "governanca/genie/espacos.json"
    d = _json(f)
    if d is None:
        return _sem(f)
    return bool(d), f"{len(d)} espaços Genie por público ({', '.join(d)})", f


def c_genie_avaliacao():
    f = "governanca/genie/avaliacao.json"
    d = _json(f)
    if d is None:
        return _sem(f)
    ok = sum(bool(x["acertou"]) for x in d)
    return d != [] and ok / len(d) >= META_GENIE, f"avaliação da Genie: {ok} de {len(d)} perguntas certas contra o gabarito SQL (meta {META_GENIE:.0%})", f


def c_genie_scanner():
    import glob
    fs = sorted(glob.glob(str(RAIZ / "governanca/genie/scanner/scan_*_*.json")))
    if not fs:
        return _sem("governanca/genie/scanner/")
    res = [json.loads(pathlib.Path(x).read_text(encoding="utf-8")) for x in fs[-2:]]
    ok = all(r["maturity"] != "Not Ready" for r in res)
    return ok, "scanner de boas práticas da Genie: " + "; ".join(f"{r['score']}/{r['total']} {r['maturity']}" for r in res), \
        "governanca/genie/scanner/TRIAGEM.md"


def c_apps(nivel):
    def f():
        fonte = "governanca/tags_inventario.json"
        t = _tags()
        if t is None:
            return _sem(fonte)
        apps = [r for r in t["recursos"] if r["tipo"] == "app"]
        if nivel == 1:
            return apps != [] and len(apps) <= 3, f"{len(apps)} apps no workspace ({', '.join(a['nome'] for a in apps)}), limite de 3", fonte
        com = sum(not a["faltam"] for a in apps)
        return com == len(apps), f"{com} de {len(apps)} apps com as tags obrigatórias", fonte
    return f


def c_conferencias(rel, oque):
    def f():
        d = _json(rel)
        if d is None:
            return _sem(rel)
        cs = d.get("checks", [])
        ok = sum(bool(c["ok"]) for c in cs)
        data = d.get("conferido_em", "")[:10]
        return cs != [] and ok == len(cs), f"{oque}: {ok} de {len(cs)} conferências ok" + (f" (em {data})" if data else ""), rel
    return f


def c_sonda_em_dia():
    f = "conformidade/conferencia.json"
    c = _conformidade()
    if c is None:
        return _sem(f)
    n = c["contagens"]
    ok = n.get("historico_atraso") == "0" and n.get("regras_sem_dados") == "0"
    return ok, f"histórico da conformidade sem atraso ({n.get('historico_atraso')} dias) e {n.get('regras_sem_dados')} regras sem dados; {n.get('pendencias')} pendências abertas", f


def c_sla():
    f = "sustentacao/conferencia.json"
    d = _json(f)
    if d is None:
        return _sem(f)
    n = d["contagens"]
    return n.get("jobs_com_sla", 0) >= 1 and n.get("desvios_invalidos", 1) == 0, \
        f"{n.get('jobs_com_sla')} job com SLA, alerta de sustentação disparado {n.get('alerta_30_dias')} vezes em 30 dias", f


# ---------------------------------------------------------------- os 8 pilares

PILARES = [
    dict(id="catalogo", nome="Catálogo, metadados e acesso", praticas="P13, P14, P15, P16, P44; C01",
         pergunta="Todo ativo se explica sozinho, o dado pessoal está marcado e só quem deve lê?",
         criterios=[(1, "tabelas e visões principais descritas", c_tabelas_descritas),
                    (1, "dado pessoal marcado por tag", c_dado_pessoal),
                    (2, "colunas principais descritas", c_colunas_descritas),
                    (2, "Wikis publicadas", c_wikis),
                    (2, "permissões mínimas da Genie geradas", c_acesso_genie),
                    (3, "tags obrigatórias em todo job e pipeline", c_tags_obrigatorias),
                    (3, "descrição na meta no workspace inteiro (DOC01)", c_doc01_na_meta)]),
    dict(id="modelo", nome="Modelo de dados e contratos", praticas="P05, P08, P42; contrato ODCS",
         pergunta="Cada ativo tem chave, relação e uma promessa escrita que se confere todo dia?",
         criterios=[(1, "ativos da gold com chave declarada", c_modelo_chaves),
                    (1, "contrato da gold com dono e prazo", c_contrato),
                    (2, "unicidade e contrato conferidos na sonda", c_sonda(["chaves", "contrato"], "teste de chaves e do contrato")),
                    (3, "mudança de layout vigiada todo dia", c_sonda(["drift"], "foto das colunas (schema drift)"))]),
    dict(id="qualidade", nome="Qualidade e completude", praticas="P09, P11, P41, P51; N56, N57",
         pergunta="Sabemos o que é dado certo, medimos todo dia e a completude se mede por coluna?",
         criterios=[(1, "regras com versão, vigência, motivo e aprovação", c_regras_vigencia),
                    (1, "completude por coluna crítica", c_completude_por_coluna),
                    (2, "as dimensões esperadas do score têm regra", c_dimensoes_com_regra),
                    (3, "completude por coluna ligada ao score", c_backlog_feito("N56", "completude no score")),
                    (3, "completude dos pilotos contada no score", c_backlog_feito("N57", "pilotos")),
                    (3, "regra crítica (P0) declarada pelo dono", c_regra_p0)]),
    dict(id="metricas", nome="Métricas e KPIs", praticas="P18, P19, P52",
         pergunta="Cada KPI tem ficha, dono e versão, e dá o mesmo número em todo consumidor?",
         criterios=[(1, "metric views como fonte das métricas", c_metric_views),
                    (1, "fichas de KPI completas e com dono", c_fichas_kpi),
                    (2, "paridade do KPI entre os consumidores", c_paridade),
                    (2, "a pergunta da diretoria fecha (caso integrado)", c_caso_integrado),
                    (3, "paridade conferida todo dia", c_sonda(["kpis"], "paridade dos KPIs"))]),
    dict(id="ontologia", nome="Ontologia e semântica", praticas="P17, P25",
         pergunta="As entidades se ligam sem identificador pessoal e a base está pronta para a ontologia?",
         criterios=[(1, "entidades ligadas por chave substituta", c_ontologia_sem_id),
                    (2, f"prontidão medida, nota {META_PRONTIDAO_2:g} ou mais", c_prontidao(META_PRONTIDAO_2, False)),
                    (3, f"prontidão {META_PRONTIDAO:g} ou mais, com histórico", c_prontidao(META_PRONTIDAO, True))]),
    dict(id="paineis", nome="Painéis e BI", praticas="P22, P23, P46",
         pergunta="Os painéis seguem a marca, estão publicados, têm dado e batem com os KPIs?",
         criterios=[(1, "painéis gerados por código, com a marca", c_paineis_gerados),
                    (1, "projeto Power BI gerado e auditado", c_powerbi),
                    (2, "estrutura e boas práticas (checar)", c_paineis("checar", "checar")),
                    (2, "publicação (api)", c_paineis("api", "api")),
                    (3, "dado e consultas sem erro (conferir)", c_paineis("conferir", "conferir"))]),
    dict(id="genie_apps", nome="Genie e apps", praticas="P21, P24, P26, P38",
         pergunta="A Genie acerta as perguntas de cada público e os apps cabem no limite, com dono e custo?",
         criterios=[(1, "espaços Genie por público", c_genie_espacos),
                    (1, "apps no limite do Free Edition", c_apps(1)),
                    (2, f"Genie com {META_GENIE:.0%} de acerto ou mais", c_genie_avaliacao),
                    (2, "apps com as tags obrigatórias", c_apps(2)),
                    (3, "boas práticas da Genie prontas no scanner", c_genie_scanner)]),
    dict(id="operacao", nome="Operação: conformidade, custo e sustentação", praticas="P28, P30, P35, P37, P40",
         pergunta="Sabemos se as regras continuam valendo, quanto custa e se a carga chega no prazo?",
         criterios=[(1, "conformidade conferida", c_conferencias("conformidade/conferencia.json", "conformidade")),
                    (2, "custo (FOCUS) conferido", c_conferencias("finops/conferencia.json", "FinOps")),
                    (2, "sustentação conferida", c_conferencias("sustentacao/conferencia.json", "sustentação")),
                    (3, "sonda em dia e toda regra com dado", c_sonda_em_dia),
                    (3, "SLA com alerta", c_sla)]),
]


def nivel(resultados):
    """resultados: lista de (nivel_do_criterio, ok). Devolve o maior nível com ele e os de baixo todos atendidos."""
    n = 0
    for alvo in (1, 2, 3):
        dos = [ok for nv, ok in resultados if nv == alvo]
        if dos and all(ok is True for ok in dos):
            n = alvo
        else:
            break
    return n


def avaliar_pilares():
    saida = []
    for p in PILARES:
        cs = []
        for nv, nome, fn in p["criterios"]:
            try:
                ok, ev, fonte = fn()
            except Exception as e:  # um critério quebrado não derruba os outros
                ok, ev, fonte = None, f"erro ao medir: {type(e).__name__}: {str(e)[:120]}", "—"
            cs.append(dict(nivel=nv, criterio=nome, ok=ok, evidencia=ev, fonte=fonte))
        n = nivel([(c["nivel"], c["ok"]) for c in cs])
        prox = [c for c in cs if c["nivel"] == n + 1 and c["ok"] is not True]
        saida.append(dict(id=p["id"], nome=p["nome"], praticas=p["praticas"], pergunta=p["pergunta"], nivel=n,
                          rotulo=NIVEIS[n], criterios=cs, para_subir=[c["criterio"] for c in prox]))
    return saida


def _marca(ok):
    return "sim" if ok is True else "sem fonte" if ok is None else "não"


def markdown(ps):
    media = sum(p["nivel"] for p in ps) / len(ps)
    L = ["# Maturidade do módulo de governança e consumo", "",
         "> Gerado por `python3 governanca/maturidade.py avaliar`, só com o que já está gravado no repositório (sem rede).",
         "> Não edite: rode de novo. O guia é o [docs/10_GOVERNANCA_E_CONSUMO.md](../../docs/10_GOVERNANCA_E_CONSUMO.md).", "",
         "Níveis: **0 ausente**, **1 existe** (código e objetos), **2 medido** (conferência gravada prova), **3 gerido** "
         "(meta, dono e rotina diária, nada esperando decisão). O pilar fica no maior nível com todos os critérios dele "
         "e dos de baixo atendidos.", "",
         f"**Média dos 8 pilares:** {media:.1f} de 3.".replace(".", ",", 1), "",
         "| Pilar | Nível | Para subir |", "|---|---|---|"]
    for p in ps:
        sobe = "; ".join(p["para_subir"]) if p["para_subir"] else ("—" if p["nivel"] == 3 else "ver critérios")
        L.append(f"| [{p['nome']}](#{p['id']}) | {p['nivel']} · {p['rotulo']} | {sobe} |")
    for p in ps:
        L += ["", f"## {p['nome']}", "", f"<a id=\"{p['id']}\"></a>**Pergunta:** {p['pergunta']} **Práticas:** {p['praticas']}. "
              f"**Nível:** {p['nivel']} · {p['rotulo']}.", "",
              "| Nível | Critério | Atende | Evidência | Fonte |", "|---|---|---|---|---|"]
        for c in p["criterios"]:
            L.append(f"| {c['nivel']} | {c['criterio']} | {_marca(c['ok'])} | {c['evidencia']} | `{c['fonte']}` |")
    return "\n".join(L) + "\n"


def cmd_avaliar():
    ps = avaliar_pilares()
    PASTA.mkdir(exist_ok=True)
    (PASTA / "MATURIDADE.md").write_text(markdown(ps), encoding="utf-8")
    (PASTA / "maturidade.json").write_text(json.dumps(ps, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for p in ps:
        print(f"{p['nivel']} {p['rotulo']:8} {p['nome']}" + (f"  (para subir: {'; '.join(p['para_subir'])})" if p["para_subir"] else ""))
    print(f"gravado em {PASTA.relative_to(RAIZ)}/")


def _criterios_de_teste():
    """(critério, fontes boas {arquivo: conteúdo}, [(o que falta, fontes que mudam)]): a boa atende, cada ruim não."""
    import yaml
    A, T, C = "governanca/auditoria_metadados.json", "governanca/tags_inventario.json", "conformidade/conferencia.json"
    S, K, R = "conformidade/databricks.yml", "governanca/kpis/", "regras/catalogo/catalogo_regras.yml"

    def aud(comentario="x", coluna="x", tags=("dado_pessoal",), pii=True):
        return {A: {"schemas": [{"grupo": "principal", "tabelas": [
            {"comentario": "x", "colunas": [{"comentario": "x", "pii": pii, "tags": {"dado_pessoal": "sim"}}]},
            {"comentario": comentario, "colunas": [{"comentario": coluna, "pii": pii, "tags": dict.fromkeys(tags, "sim")}]}]}]}}

    def inv(tipo, *faltas):
        return {T: {"gerado_em": "2026-12-16", "obrigatorias": ["a"], "recursos": [
            {"tipo": tipo, "nome": f"r{i}", "faltam": f} for i, f in enumerate(faltas)]}}

    def conf(pct=99, atraso="0", sem="0"):
        return {C: {"conferido_em": "2026-12-16", "regras": [{"regra_id": "DOC01", "pct_conforme": pct, "meta_pct": 95}],
                    "contagens": {"historico_atraso": atraso, "regras_sem_dados": sem, "pendencias": 0}}}

    def regras(dims, **versao):
        v = {"vigente_de": "x", "motivo": "x", "origem": "x", "aprovado_por": "x"}
        return {R: yaml.safe_dump({"regras": [{"dimensao": d, "versoes": [v]} for d in dims]
                                   + [{"dimensao": dims[0], "versoes": [versao or v]}]})}

    def kpis(fichas="**Dono:**\n", extra="", **k):
        return {K + "kpis.json": [{"id": "k1", "definicao": "x", "formula": "x", "aditividade": "x", "versao": 1,
                                   "consumidores": ["genie"], **k}],
                K + "FICHAS.md": fichas, K + "PARIDADE.md": "em 16/12/2026\n| k1 | genie | 1 | 1 | sim |\n" + extra}

    def pront(*notas):
        return {f"governanca/ontologia_readiness/avaliacao_pos_venda_{i}.json": {"overall": {
            "score": n, "readiness_stage": "x", "assessed_at": "2026-12-16"}} for i, n in enumerate(notas, 1)}

    def pain(niveis, **k):
        return {"governanca/paineis/api.json": {"data": "x", "paineis": [{"achados": [{"nivel": n}]} for n in niveis], **k}}

    def scan(m):
        return {"governanca/genie/scanner/scan_a_1.json": {"score": 1, "total": 1, "maturity": m}}

    def checks(*oks):
        return {"finops/conferencia.json": {"checks": [{"ok": o} for o in oks]}}

    def sla(jobs, desvios):
        return {"sustentacao/conferencia.json": {"contagens": {"jobs_com_sla": jobs, "desvios_invalidos": desvios}}}
    W, M, B = "governanca/semantica_aplicada.json", "governanca/modelo_dados.json", "noturno/itens.json"
    ct, O = "contratos/pos_venda_gold.odcs.yaml", "governanca/ontologia.sql"
    caso_i, av = "governanca/caso_integrado/resposta.json", "governanca/genie/avaliacao.json"
    contrato = "apiVersion: v3.1.0\nteam: x\nslaProperties: x\n"
    sys.path.insert(0, str(RAIZ / "regras/catalogo"))
    from gerar_catalogo import DIMENSOES_ESPERADAS as dims
    dims = list(dims)
    vazio = {A: {"schemas": []}}
    return [
        (c_tabelas_descritas, aud(), [("tabela sem descrição", aud(comentario=" ")), ("nenhuma tabela", vazio)]),
        (c_colunas_descritas, aud(), [("coluna sem descrição", aud(coluna="")), ("nenhuma coluna", vazio)]),
        (c_dado_pessoal, aud(), [("coluna pessoal sem a tag", aud(tags=())), ("nenhuma coluna pessoal", aud(pii=False))]),
        (c_wikis, {W: {"wikis": [["a", "publicada"]]}}, [
            ("Wiki por publicar", {W: {"wikis": [["a", "publicada"], ["b", "erro"]]}}), ("nenhuma Wiki", {W: {"wikis": []}})]),
        (c_acesso_genie, {"governanca/acesso_genie.json": {"grupo": "g", "grants": ["x"]}}, [
            ("nenhuma permissão", {"governanca/acesso_genie.json": {"grupo": "g", "grants": []}})]),
        (c_tags_obrigatorias, inv("job", []), [("job sem tag", inv("job", [], ["a"])), ("nenhum job", inv("job"))]),
        (c_doc01_na_meta, conf(), [("DOC01 abaixo da meta", conf(pct=94.9))]),
        (c_modelo_chaves, {M: {"gold.a": {"chave": "x"}}}, [
            ("ativo da gold sem chave", {M: {"gold.a": {"chave": "x"}, "gold.b": {}}}), ("nenhum ativo da gold", {M: {}})]),
        (c_contrato, {ct: contrato}, [("contrato sem dono", {ct: contrato.replace("team", "x")}),
                                      ("contrato sem prazo", {ct: contrato.replace("sla", "x")})]),
        (c_sonda(["a", "b"], "x"), {S: "task_key: a\ntask_key: b\n"}, [("sonda sem uma tarefa", {S: "task_key: a\n"})]),
        (c_regras_vigencia, regras(dims), [("versão sem aprovação", regras(dims, vigente_de="x", motivo="x", origem="x"))]),
        (c_dimensoes_com_regra, regras(dims), [("dimensão sem regra", regras(dims[:-1]))]),
        (c_backlog_feito("N1", "x"), {B: {"itens": [{"id": "N1", "estado": "feito"}]}}, [
            ("item aberto", {B: {"itens": [{"id": "N1", "estado": "aberto"}]}}), ("item fora do backlog", {B: {"itens": []}})]),
        (c_metric_views, {O: "WITH METRICS"}, [("nenhuma metric view", {O: "SELECT 1"})]),
        (c_fichas_kpi, kpis(), [("ficha sem fórmula", kpis(formula="")), ("ficha sem dono", kpis(fichas="x"))]),
        (c_paridade, kpis(), [("par diferente", kpis(extra="| k1 | genie | 1 | 2 | não |\n")),
                              ("par não medido", kpis(consumidores=["genie", "painel"]))]),
        (c_caso_integrado, {caso_i: {"conferencias": [{"ok": True}]}}, [
            ("conferência que não fecha", {caso_i: {"conferencias": [{"ok": True}, {"ok": False}]}}),
            ("nenhuma conferência", {caso_i: {"conferencias": []}})]),
        (c_ontologia_sem_id, {O: "SELECT cliente_sk COMMENT 'no lugar de cliente_id'"}, [
            ("cliente_id como coluna", {O: "SELECT cliente_id"})]),
        (c_prontidao(80, True), pront(70, 85), [("nota abaixo da meta", pront(85, 79)), ("sem histórico", pront(85))]),
        (c_paineis_gerados, {"a.lvdash.json": "{}", "docs/marca/marca.json": "{}"}, [
            ("painel só na cópia de um worktree", {".claude/worktrees/x/a.lvdash.json": "{}", "docs/marca/marca.json": "{}"}),
            ("sem a marca", {"a.lvdash.json": "{}"})]),
        (c_paineis("api", "x"), pain(["aviso"]), [("painel com erro", pain(["aviso", "erro"])), ("nenhum painel", pain([])),
                                                  ("conferência interrompida", pain(["aviso"], interrompido="cota"))]),
        (c_genie_espacos, {"governanca/genie/espacos.json": {"a": 1}}, [
            ("nenhum espaço", {"governanca/genie/espacos.json": {}})]),
        (c_genie_avaliacao, {av: [{"acertou": True}] * 9 + [{"acertou": False}]}, [
            ("acerto abaixo da meta", {av: [{"acertou": True}] * 8 + [{"acertou": False}] * 2}), ("nenhuma pergunta", {av: []})]),
        (c_genie_scanner, scan("Ready"), [("espaço Not Ready", scan("Not Ready"))]),
        (c_apps(1), inv("app", [], [], []), [("4 apps", inv("app", [], [], [], [])), ("nenhum app", inv("app"))]),
        (c_apps(2), inv("app", []), [("app sem tag", inv("app", [], ["a"]))]),
        (c_conferencias("finops/conferencia.json", "x"), checks(True), [("conferência reprovada", checks(True, False)),
                                                                        ("nenhuma conferência", checks())]),
        (c_sonda_em_dia, conf(), [("histórico atrasado", conf(atraso="2")), ("regra sem dado", conf(sem="1"))]),
        (c_sla, sla(1, 0), [("nenhum job com SLA", sla(0, 0)), ("desvio inválido", sla(1, 1))]),
    ]


def _casos_criterios():
    """[(nome, passou)]: cada critério com fonte boa, com cada fonte ruim e sem fonte nenhuma, numa raiz temporária."""
    import tempfile
    global RAIZ
    raiz_real, out = RAIZ, []

    def medir(fn, fontes):
        global RAIZ
        with tempfile.TemporaryDirectory() as tmp:
            RAIZ = pathlib.Path(tmp) / ".claude" / "worktrees" / "raiz"   # o medidor tem de dar o mesmo num worktree
            RAIZ.mkdir(parents=True)
            try:
                for rel, c in fontes.items():
                    (RAIZ / rel).parent.mkdir(parents=True, exist_ok=True)
                    (RAIZ / rel).write_text(c if isinstance(c, str) else json.dumps(c), encoding="utf-8")
                return fn()[0]
            finally:
                RAIZ = raiz_real
    for fn, boa, ruins in _criterios_de_teste():
        nome = fn.__qualname__.split(".")[0]
        out.append((f"{nome}: fonte boa atende", medir(fn, boa) is True))
        out.append((f"{nome}: sem a fonte, não atende", medir(fn, {}) is not True))
        out += [(f"{nome}: {falta} não atende", medir(fn, ruim) is not True)
                for falta, ruim in ruins]
    return out


def _pilar_quebrado():
    """Um pilar cujo único critério dá erro de código."""
    global PILARES
    reais = PILARES
    PILARES = [dict(reais[0], criterios=[(1, "quebra", lambda: 1 / 0)])]
    try:
        return avaliar_pilares()[0]
    finally:
        PILARES = reais


def cmd_testar():
    falhas = 0

    def caso(nome, cond):
        nonlocal falhas
        falhas += not cond
        print(f"{'ok   ' if cond else 'FALHA'} {nome}")

    caso("nível: tudo atendido = 3", nivel([(1, True), (2, True), (3, True)]) == 3)
    caso("nível: falha no 2 para no 1, mesmo com o 3 atendido", nivel([(1, True), (2, False), (3, True)]) == 1)
    caso("nível: sem fonte não conta como atendido", nivel([(1, None), (2, True)]) == 0)
    caso("nível: nível sem critério interrompe a subida", nivel([(1, True), (3, True)]) == 1)
    caso("8 pilares, ids únicos", len(PILARES) == 8 and len({p["id"] for p in PILARES}) == 8)
    caso("todo pilar tem critério nos níveis 1, 2 e 3", all({c[0] for c in p["criterios"]} == {1, 2, 3} for p in PILARES))
    ps = avaliar_pilares()
    caso("todo critério mede sem erro de código", all(not c["evidencia"].startswith("erro ao medir") for p in ps for c in p["criterios"]))
    caso("toda evidência cita a fonte", all(c["fonte"] for p in ps for c in p["criterios"]))
    md = markdown(ps)
    import tempfile, shutil, yaml
    global RAIZ
    raiz_real = RAIZ
    with tempfile.TemporaryDirectory() as tmp:
        RAIZ = pathlib.Path(tmp)
        shutil.copytree(raiz_real / "governanca/kpis", RAIZ / "governanca/kpis")
        par = RAIZ / "governanca/kpis/PARIDADE.md"
        linhas = par.read_text(encoding="utf-8").splitlines()
        caso("paridade: o quadro gravado cobre os pares esperados (N71)", bool(c_paridade()[0]))
        i = next(n for n, l in enumerate(linhas) if "| sim |" in l)
        par.write_text("\n".join(linhas[:i + 1]) + "\n", encoding="utf-8")
        ok, ev, _ = c_paridade()
        caso("paridade: com um par só, não atende e diz quantos faltam (N71)", ok is False and "faltam 37 de 38" in ev)
        (RAIZ / "regras/catalogo").mkdir(parents=True)
        sys.path.insert(0, str(raiz_real / "regras" / "catalogo"))
        import gerar_catalogo as gc
        cat = gc.carregar(raiz_real / "regras/catalogo/catalogo_regras.yml")


        def p0():
            (RAIZ / "regras/catalogo/catalogo_regras.yml").write_text(yaml.safe_dump(cat, allow_unicode=True), encoding="utf-8")
            return c_regra_p0()[0]
        for r in cat["regras"]:
            r.pop("severidade", None)
        caso("P0: catálogo sem P0 declarada não atende (N72)", p0() is False)
        regra = next(r for r in cat["regras"] if r["tipo"] == "erro" and gc.aprovadas(r))
        regra["severidade"] = "P0"
        caso("P0: regra aprovada com severidade P0 na regra atende (N72)", p0() is True)
        for v in regra["versoes"]:
            v["status"] = "proposta"
        caso("P0: regra só proposta não atende (N72)", p0() is False)
    RAIZ = raiz_real
    for nome, cond in _casos_criterios():
        caso(nome, cond)
    quebrado = _pilar_quebrado()
    caso("critério que quebra não atende e o pilar fica no nível 0",
         quebrado["criterios"][0]["ok"] is None and quebrado["nivel"] == 0)
    caso("quadro sem e-mail nem caminho local", not re.search(r"[\w.]+@[\w.]+\.\w+|/Users/|/home/", md))
    # só a forma: o nível muda quando uma conferência ou o backlog mudam, e o quadro se refaz com `avaliar`
    caso("quadro gravado com os 8 pilares", (PASTA / "MATURIDADE.md").exists()
         and [x["id"] for x in json.loads((PASTA / "maturidade.json").read_text(encoding="utf-8"))] == [p["id"] for p in PILARES])
    print("todos os testes passaram" if not falhas else f"{falhas} teste(s) falharam")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    {"avaliar": cmd_avaliar, "testar": cmd_testar}[sys.argv[1] if len(sys.argv) > 1 else "testar"]()

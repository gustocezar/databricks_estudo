"""Eval da vigência das regras (P41): cada linha é julgada pela versão da regra que vale na data do dado.

Sem rede e sem cota. Para cada conjunto de regras (o pós-venda, o ensaio fictício e as 4 bases do piloto C08), confere
o que cada parte do fluxo faz com a vigência, numa linha sintética em cada fronteira de versão (o dia antes da troca, o
dia da troca, e os extremos do tempo):

  V1 · catálogo     em cada dia, exatamente uma versão aprovada por regra (sem buraco nem sobreposição);
  V2 · DQX          o arquivo de checagens que o job lê aplica, em cada dia, só a checagem da versão daquele dia: o
                    `filter` está na coluna de data do catálogo, com início inclusive e fim exclusive, e o conteúdo da
                    checagem é o da versão;
  V3 · barreira     uma regra cujas versões aprovadas julgam diferente só é certa na barreira se ela ler a vigência.
                    No pós-venda, desde 09/12/2026 (D01), a barreira gerada (silver_bronze_avaliado.sql) traz essa regra
                    versão a versão; a eval confere, por conta própria, que cada versão aprovada está lá com as suas
                    datas e a sua checagem. Sem isso, a eval falha;
  V4 · visões       a visão de falhas escolhe a versão (e o limite aceito) pela data do dado, não pela data da execução.
  V5 · impressão    cada versão aprovada tem no arquivo do DQX uma checagem com impressão digital (`rule_fingerprint`)
                    própria, que não colide com a de outra regra ou versão. É ela que liga as métricas por checagem do
                    DQX (`check_metrics`, desde a 0.17.0) à regra e à versão do catálogo (N91). A conta replica a do DQX
                    0.17.2 (`rule.compute_rule_fingerprint`); conferir com as métricas reais espera o dado do dia
                    simulado 11/01/2027, o primeiro com a versão 2 (item D).

    python3 regras/catalogo/eval_vigencia.py avaliar     # os conjuntos reais; sai com erro se um conjunto de produção falha
    python3 regras/catalogo/eval_vigencia.py testar      # mutações: a eval tem de pegar cada defeito plantado
    python3 regras/catalogo/eval_vigencia.py impressoes  # impressão digital → regra e versão, por conjunto e base
    python3 regras/catalogo/eval_vigencia.py metricas    # (warehouse) V5 contra as métricas reais do DQX como código (N95)

O ensaio fictício (`regras/catalogo/ensaio/`) muda a checagem da periodicidade a partir de 05/01/2027. Ela é um aviso:
fica fora da barreira e só o DQX a decide, pelo `filter` da vigência. Por isso o ensaio passa nos quatro.
"""
import copy
import datetime as dt
import hashlib
import json
import pathlib
import re
import sys

import yaml

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(RAIZ / "dominios" / "piloto_credito"))

import gerar_catalogo as gc  # noqa: E402

PILOTO_REGRAS = RAIZ / "specs" / "piloto_credito" / "regras"
PILOTO_DQX = RAIZ / "dominios" / "piloto_credito" / "src" / "dqx"
PILOTO_SQL = RAIZ / "dominios" / "piloto_credito" / "src" / "regras" / "catalogo_regras.sql"
MIN, MAX = dt.date(1900, 1, 1), dt.date(2999, 12, 31)
FILTRO = re.compile(r"^(?P<col>.+?) (?P<op>>=|<) DATE'(?P<d>\d{4}-\d{2}-\d{2})'$")
# a visão de falhas casa o dia do dado com a vigência da versão (gerar_catalogo.ddl)
VIGENCIA_SQL = re.compile(r"dia >= coalesce\(c\.vigente_de, [^)]+\) AND d\.dia < coalesce\(c\.vigente_ate, [^)]+\)")


def _d(x):
    return gc.data(x)


def aprovadas(regra):
    return sorted((v for v in regra["versoes"] if v.get("status") == "aprovada"), key=lambda v: v["versao"])


def versao_no_dia(regra, dia):
    """As versões aprovadas que valem no dia (de inclusive, até exclusive)."""
    return [v for v in aprovadas(regra)
            if (_d(v.get("vigente_de")) or dt.date.min) <= dia < (_d(v.get("vigente_ate")) or dt.date.max)]


def dias_de_prova(cat):
    """Uma linha sintética por fronteira: o dia antes da troca, o dia da troca e os extremos do tempo."""
    dias = {MIN, MAX}
    for r in cat["regras"]:
        for v in aprovadas(r):
            for b in (_d(v.get("vigente_de")), _d(v.get("vigente_ate"))):
                if b:
                    dias |= {b - dt.timedelta(days=1), b}
    return sorted(dias)


def aplica(filtro, coluna, dia):
    """Diz se o `filter` do DQX deixa a checagem rodar numa linha do dia. Só aceita o formato que os geradores gravam:
    `<coluna de data> >= DATE'..'` e `< DATE'..'`, unidos por AND; qualquer outro vira erro de formato."""
    if not filtro:
        return True, None
    ok = True
    for parte in filtro.split(" AND "):
        m = FILTRO.match(parte.strip())
        if not m:
            return None, f"filtro fora do formato da vigência: {filtro}"
        if m["col"] != coluna:
            return None, f"filtro em outra coluna ({m['col']}), não na data do dado ({coluna})"
        lim = dt.date.fromisoformat(m["d"])
        ok &= dia >= lim if m["op"] == ">=" else dia < lim
    return ok, None


def ramos_falhas(t):
    """Cada ramo da v_falhas_regras que lê o catálogo, com a cláusula ON e se ela traz a vigência (N62).

    Uma ocorrência da vigência no bloco não basta: com dois ramos (barreira e DQX), o ramo sem o filtro julgaria o dia
    por todas as versões aprovadas.
    """
    m = re.search(r"CREATE OR REPLACE VIEW \S*v_falhas_regras\b", t)
    if not m:
        return []
    fim = t.find("CREATE OR REPLACE", m.end())
    visao = t[m.end():fim if fim >= 0 else len(t)]
    ramos = []
    for j in re.finditer(r"JOIN \S*catalogo_regras c ON ", visao):
        resto = visao[j.end():]
        corte = min([k for k in (resto.find(x) for x in ("LEFT JOIN", "UNION ALL", "\n)", "\nSELECT")) if k >= 0] or [len(resto)])
        clausula = resto[:corte]
        ramos.append((clausula.strip(), bool(VIGENCIA_SQL.search(clausula))))
    return ramos


BARREIRA_SQL = RAIZ / "carga_diaria" / "src" / "pipeline" / "transformations" / "silver_bronze_avaliado.sql"


def clausulas_barreira(sql):
    """{regra_id: condição} das linhas WHEN ... THEN 'regra' da barreira gerada (espaços normalizados)."""
    bloco = sql.split("CASE", 1)[1].rsplit("END", 1)[0]
    return {rid: re.sub(r"\s+", " ", cond).strip() for cond, rid in re.findall(r"WHEN (.*?) THEN '([a-z_]+)'", bloco, re.S)}


def le_vigencia(clausula, versoes, coluna):
    """A cláusula da barreira julga cada versão aprovada só na sua vigência? Montado aqui, sem usar o gerador."""
    if clausula is None:
        return False
    col = f"coalesce({coluna}, DATE'0001-01-01')"
    for v in versoes:
        ck = v["check"]
        ok = ck["arguments"]["expression"] if ck["function"] == "sql_expression" else f"{ck['arguments'].get('column')} IS NOT NULL"
        lim = ([f"{col} >= DATE'{v['vigente_de']}'"] if v.get("vigente_de") else []) + \
              ([f"{col} < DATE'{v['vigente_ate']}'"] if v.get("vigente_ate") else [])
        ok, limite = re.sub(r"\s+", " ", ok), " AND ".join(lim) or "true"
        if f"({limite} AND NOT ({ok}))" not in clausula:
            return False
    return clausula.count(" AND NOT (") == len(versoes)


def impressao_dqx(check):
    """A impressão digital (`rule_fingerprint`) que o DQX 0.17.2 dá a uma checagem do arquivo YAML.

    Réplica de `databricks.labs.dqx.rule.compute_rule_fingerprint` sobre `DQRule.to_dict()`: nome, criticidade, função,
    argumentos (só os informados, como `bind_partial`), filtro e `for_each_column`, em JSON com chaves ordenadas, SHA-256.
    O `user_metadata` e a mensagem ficam fora da conta: duas versões só se distinguem pelo filtro ou pela checagem."""
    interno = check.get("check") or {}
    fec = interno.get("for_each_column")
    dados = {"name": check.get("name"), "criticality": check.get("criticality", "error"),
             "function": interno.get("function"), "arguments": interno.get("arguments"),
             "filter": check.get("filter"), "for_each_column": sorted(fec) if fec else None}
    return hashlib.sha256(json.dumps(dados, sort_keys=True, default=str).encode()).hexdigest()


def impressoes(base):
    """{impressão: [(regra, versão)]} das checagens do arquivo do DQX de uma base."""
    mapa = {}
    for c in base["dqx"]:
        mapa.setdefault(impressao_dqx(c), []).append((c["name"], str((c.get("user_metadata") or {}).get("versao"))))
    return mapa


def avaliar(conj):
    """Roda V1 a V5 num conjunto. Devolve a lista de (código, ok, detalhe)."""
    res = []
    for base, b in conj["bases"].items():
        cat, dias = b["catalogo"], dias_de_prova(b["catalogo"])
        # V1 · catálogo
        ruins = [(r["regra_id"], d.isoformat(), len(versao_no_dia(r, d))) for r in cat["regras"] if aprovadas(r)
                 for d in dias if len(versao_no_dia(r, d)) != 1]
        res.append(("V1", base, not ruins, f"{len(dias)} dias de prova" if not ruins else f"regra × dia sem uma versão só: {ruins[:3]}"))
        # V2 · DQX
        por_nome = {}
        for c in b["dqx"]:
            por_nome.setdefault(c["name"], []).append(c)
        esperado = {(c["name"], c["user_metadata"]["versao"]): c for c in b["dqx_esperado"]}
        erros = []
        for r in cat["regras"]:
            if not aprovadas(r):
                continue
            for d in dias:
                rodam = []
                for c in por_nome.get(r["regra_id"], []):
                    ok, e = aplica(c.get("filter"), b["coluna_data"], d)
                    if e:
                        erros.append(f"{r['regra_id']}: {e}")
                    elif ok:
                        rodam.append(c)
                certa = versao_no_dia(r, d)
                if len(rodam) != 1:
                    erros.append(f"{r['regra_id']} em {d}: {len(rodam)} checagens rodam")
                elif certa and rodam[0]["user_metadata"]["versao"] != str(certa[0]["versao"]):
                    erros.append(f"{r['regra_id']} em {d}: roda a versão {rodam[0]['user_metadata']['versao']}, vale a {certa[0]['versao']}")
                elif certa:
                    esp = esperado.get((r["regra_id"], str(certa[0]["versao"])))
                    if esp is None or {k: rodam[0][k] for k in ("criticality", "check")} != {k: esp[k] for k in ("criticality", "check")}:
                        erros.append(f"{r['regra_id']} em {d}: a checagem do arquivo não é a da versão {certa[0]['versao']}")
        erros = sorted(set(erros))
        res.append(("V2", base, not erros, f"{len(b['dqx'])} checagens × {len(dias)} dias" if not erros else "; ".join(erros[:3])))
        # V3 · barreira (sem vigência: só é certa se as versões julgam igual)
        difs = []
        for r in cat["regras"]:
            if r["regra_id"] not in b["barreira"]:
                continue
            vs = aprovadas(r)
            if len({yaml.safe_dump(v["check"], sort_keys=True) for v in vs}) > 1 and not (
                    "barreira_sql" in b and le_vigencia(b["barreira_sql"].get(r["regra_id"]), vs, b["coluna_data"])):
                difs.append(f"{r['regra_id']}: {len(vs)} versões com checagens diferentes, e a barreira aplica uma só a todos os dias")
            usada = b["barreira"][r["regra_id"]]
            if usada is not None and vs and usada != vs[-1]["check"]:
                difs.append(f"{r['regra_id']}: a barreira não usa a checagem da versão atual")
        multi = sum(1 for r in cat["regras"] if r["regra_id"] in b["barreira"] and len(aprovadas(r)) > 1)
        res.append(("V3", base, not difs, f"{len(b['barreira'])} regras na barreira, {multi} com mais de uma versão, "
                    "julgando igual ou com a vigência lida na barreira"
                    if not difs else "; ".join(difs[:3])))
        # V5 · impressão digital: uma por versão aprovada, sem colisão
        mapa = impressoes(b)
        colisoes = [f"{imp[:12]}… em {pares}" for imp, pares in mapa.items() if len(set(pares)) > 1 or len(pares) > 1]
        com_imp = {par for pares in mapa.values() for par in pares}
        sem_imp = [f"{r['regra_id']} v{v['versao']}" for r in cat["regras"] for v in aprovadas(r)
                   if (r["regra_id"], str(v["versao"])) not in com_imp]
        multi_v = sum(1 for r in cat["regras"] if len(aprovadas(r)) > 1)
        res.append(("V5", base, not colisoes and not sem_imp,
                    f"{len(mapa)} impressões, uma por regra e versão ({multi_v} regra(s) com mais de uma versão)"
                    if not colisoes and not sem_imp else "; ".join((colisoes + [f"sem checagem: {x}" for x in sem_imp])[:3])))
    # V4 · visões: a versão e o limite saem da data do dado
    for nome, sql in conj["sql"].items():
        t = sql.read_text(encoding="utf-8") if isinstance(sql, pathlib.Path) else sql
        ramos = ramos_falhas(t)
        sem = [i + 1 for i, (_, ok) in enumerate(ramos) if not ok]
        ok = bool(ramos) and not sem
        res.append(("V4", nome, ok,
                    f"v_falhas_regras casa o dia do dado com a vigência nos {len(ramos)} ramos" if ok
                    else "v_falhas_regras sem ramo que leia o catálogo" if not ramos
                    else f"v_falhas_regras não escolhe a versão pela data do dado no(s) ramo(s) {sem} de {len(ramos)}"))
    return res


# --------------------------------------------------------------------------------------------------------- conjuntos
def conj_pos_venda(ensaio=False):
    cat = gc.carregar(sobrepor=gc.ENSAIO if ensaio else None)
    arq = gc.DQX_ENSAIO if ensaio else gc.DQX_YAML
    erros = {r["regra_id"] for r in cat["regras"] if r["tipo"] == "erro"} & gc.nomes_da_barreira()
    return {"nome": "pos_venda (ensaio fictício)" if ensaio else "pos_venda", "producao": not ensaio,
            "bases": {"pendencias": {"catalogo": cat, "coluna_data": cat["padrao"]["coluna_data"],
                                     "dqx": yaml.safe_load(arq.read_text(encoding="utf-8")),
                                     "dqx_esperado": gc.checks_dqx(cat),
                                     # a barreira do pós-venda é SQL escrito à mão (MOTIVO_REJEICAO): só os nomes;
                                     # a regra com mais de uma versão vem do catálogo, lida na barreira gerada (D01)
                                     "barreira": {n: None for n in erros},
                                     "barreira_sql": clausulas_barreira(BARREIRA_SQL.read_text(encoding="utf-8"))}},
            "sql": {"pos_venda.regras": gc.SQL}}


def conj_piloto(mutar=None):
    import gerar_medalhao as gm
    bases = {}
    for ap in gm.BASES:
        cat = yaml.safe_load((PILOTO_REGRAS / f"{ap}.yml").read_text(encoding="utf-8"))
        if mutar:
            mutar(ap, cat)
        # a barreira lê o catálogo como carregar_regras(): a versão sem fim; erros e avisos de unicidade
        atuais = [dict(r, check=v["check"]) for r in cat["regras"]
                  for v in [x for x in r["versoes"] if x["status"] == "aprovada" and not x.get("vigente_ate")][:1]]
        erros, _ = gm.barreira(atuais)
        usadas = {r["regra_id"]: r["check"] for r in atuais
                  if r["regra_id"] in {e for e, _ in erros}
                  or (r["tipo"] == "aviso" and r["check"]["function"] == "is_unique")}
        arq = PILOTO_DQX / f"checks_origem_{ap[-1]}.yml"
        bases[ap] = {"catalogo": cat, "coluna_data": gm.DATA_PAGAMENTO if ap == "origem_d" else gm.BASES[ap]["data"],
                     "dqx": yaml.safe_load(arq.read_text(encoding="utf-8")) if not mutar else _dqx_piloto(gm, ap, cat),
                     "dqx_esperado": _dqx_piloto(gm, ap, cat), "barreira": usadas}
    return {"nome": "piloto_credito", "producao": True, "bases": bases, "sql": {"piloto_credito.regras": PILOTO_SQL}}


def _dqx_piloto(gm, ap, cat):
    """As checagens que gerar_medalhao.py grava para a base, a partir de um catálogo (real ou mutado)."""
    regras = [r for r in cat["regras"] if aprovadas(r)]
    orig = gm.REGRAS
    with _catalogo_temporario(ap, cat) as pasta:
        gm.REGRAS = pasta
        try:
            return gm.checks_dqx(ap, regras)
        finally:
            gm.REGRAS = orig


class _catalogo_temporario:
    def __init__(self, ap, cat):
        import tempfile
        self.tmp, self.ap, self.cat = tempfile.TemporaryDirectory(), ap, cat

    def __enter__(self):
        p = pathlib.Path(self.tmp.name)
        (p / f"{self.ap}.yml").write_text(yaml.safe_dump(self.cat, allow_unicode=True, sort_keys=False), encoding="utf-8")
        return p

    def __exit__(self, *a):
        self.tmp.cleanup()


def conjuntos():
    return [conj_pos_venda(), conj_pos_venda(ensaio=True), conj_piloto()]


# ---------------------------------------------------------------------------------------------------------- comandos
def cmd_avaliar():
    falha_prod = 0  # todo conjunto é de produção, menos o ensaio fictício
    for conj in conjuntos():
        res = avaliar(conj)
        ok = all(r[2] for r in res)
        rot = "ok" if ok else ("FALHA" if conj["producao"] else "falha no ensaio (não barra a produção)")
        print(f"== {conj['nome']}: {rot}")
        for cod, alvo, bom, det in res:
            print(f"  {'ok   ' if bom else 'FALHA'} {cod} {alvo:<20} {det}")
        falha_prod += conj["producao"] and not ok
    print("eval de vigência:", "ok" if not falha_prod else f"{falha_prod} conjunto(s) de produção com falha")
    sys.exit(1 if falha_prod else 0)


def cmd_impressoes():
    for conj in conjuntos():
        for base, b in conj["bases"].items():
            print(f"== {conj['nome']} · {base}")
            for imp, pares in sorted(impressoes(b).items(), key=lambda x: x[1]):
                print(f"  {imp}  " + ", ".join(f"{n} v{v}" for n, v in pares))


ENTRADA_DQX = "pos_venda.bronze.pagamentos_pendentes_eventos"
METRICAS_DQX = f"{gc.DQX_DESTINO}.dq_metricas_checagens"


def conferir_metricas(esperado, medidas, contagens):
    """Compara as impressões calculadas pela V5 com as gravadas pelo DQX numa execução (N95).

    esperado: {impressão: [(regra, versão)]}; medidas: [{regra, versao, rule_fingerprint, checked_count}];
    contagens: {impressão: linhas que o filtro da checagem seleciona}. Devolve a lista de problemas (vazia = ok)."""
    prob, vistas = [], {}
    for m in medidas:
        vistas.setdefault(m["rule_fingerprint"], []).append(m)
    for imp, pares in esperado.items():
        ms = vistas.get(imp)
        if not ms:
            prob.append(f"impressão calculada sem métrica do DQX: {pares}")
            continue
        for m in ms:
            if (m["regra"], str(m["versao"])) not in pares:
                prob.append(f"{imp[:12]}: o DQX diz {m['regra']} v{m['versao']}, a V5 diz {pares}")
            if int(m["checked_count"]) != contagens[imp]:
                prob.append(f"{m['regra']} v{m['versao']}: checou {m['checked_count']} linhas, o filtro da vigência dá {contagens[imp]}")
    for imp in set(vistas) - set(esperado):
        prob.append(f"métrica do DQX sem impressão calculada: {[(m['regra'], m['versao']) for m in vistas[imp]]}")
    return prob


def cmd_metricas():
    """V5 contra a última execução do DQX como código: cada impressão = a do DQX, e cada versão checou só as linhas da
    sua vigência (checked_count = contagem do filtro na mesma tabela). Gasta cota do warehouse."""
    sys.path.insert(0, str(RAIZ / "governanca"))
    from sql_util import executar  # noqa: E402

    def linhas(sql):
        estado, erro, ls = executar(sql)
        if estado != "SUCCEEDED":
            sys.exit(f"{sql[:90]}... -> {estado}: {erro[:300]}")
        return ls

    base = conj_pos_venda()["bases"]["pendencias"]
    esperado = impressoes(base)
    ult = linhas(f"SELECT max_by(execucao_id, executado_em) AS e, max(executado_em) AS q FROM {METRICAS_DQX} WHERE tabela = '{ENTRADA_DQX}'")
    if not ult or not ult[0]["e"]:
        sys.exit(f"sem execução em {METRICAS_DQX}: rode o job do DQX como código")
    execucao, quando = ult[0]["e"], ult[0]["q"]
    medidas = linhas(f"SELECT regra, versao, rule_fingerprint, checked_count FROM {METRICAS_DQX} WHERE execucao_id = '{execucao}'")
    filtros = {impressao_dqx(c): c.get("filter") for c in base["dqx"]}
    partes = [(f"count_if({f})" if f else "count(*)") + f" AS c{i}" for i, f in enumerate(filtros.values())]
    conta = linhas(f"SELECT {', '.join(partes)} FROM {ENTRADA_DQX}")[0]
    contagens = {imp: int(conta[f"c{i}"]) for i, imp in enumerate(filtros)}
    prob = conferir_metricas(esperado, medidas, contagens)
    print(f"execução {execucao} ({quando}): {len(medidas)} checagens medidas, {len(esperado)} impressões calculadas")
    for imp, pares in sorted(esperado.items(), key=lambda x: x[1]):
        m = next((x for x in medidas if x["rule_fingerprint"] == imp), None)
        print(f"  {'ok   ' if m and int(m['checked_count']) == contagens[imp] else 'FALHA'} "
              f"{', '.join(f'{n} v{v}' for n, v in pares):<42} checou {m['checked_count'] if m else '-':>9} | filtro {contagens[imp]:>9}"
              f" | {filtros[imp] or 'sem filtro'}")
    for p_ in prob:
        print("  FALHA", p_)
    print("V5 contra as métricas do DQX:", "ok" if not prob else f"{len(prob)} problema(s)")
    sys.exit(1 if prob else 0)


def cmd_testar():
    casos = []

    def caso(nome, cond):
        casos.append((nome, cond))

    def falhas(conj, cod):
        return [r for r in avaliar(conj) if r[0] == cod and not r[2]]

    # 1 · os conjuntos reais
    pv, ens, pil = conjuntos()
    caso("pós-venda: V1 a V5 ok", all(r[2] for r in avaliar(pv)))
    caso("piloto: V1 a V4 ok nas 4 bases", all(r[2] for r in avaliar(pil)))
    caso("ensaio fictício: V1 a V4 ok (a periodicidade é aviso, decidida só pelo DQX com a vigência)",
         all(r[2] for r in avaliar(ens)))
    caso("ensaio fictício: a periodicidade tem 2 versões com checagens diferentes e entra na prova do DQX",
         len({str(v["check"]) for r in ens["bases"]["pendencias"]["catalogo"]["regras"]
              if r["regra_id"] == "periodicidade_fora_do_dominio" for v in aprovadas(r)}) == 2)

    erro_v2 = copy.deepcopy(pv)
    r = next(x for x in erro_v2["bases"]["pendencias"]["catalogo"]["regras"] if x["regra_id"] == "uf_invalida")
    v2 = copy.deepcopy(r["versoes"][-1])
    r["versoes"][-1]["vigente_ate"] = dt.date(2027, 1, 5)
    v2.update(versao=v2["versao"] + 1, vigente_de=dt.date(2027, 1, 5), vigente_ate=None,
              check={"function": "sql_expression", "arguments": {"expression": "uf IS NOT NULL"}})
    r["versoes"].append(v2)
    caso("mutação no pós-venda: regra de erro ganha versão 2 com outra checagem → V3 falha (a barreira não lê a vigência)",
         [x[1] for x in falhas(erro_v2, "V3")] == ["pendencias"] and "uf_invalida" in falhas(erro_v2, "V3")[0][3])
    # D01 (09/12/2026): a barreira do pós-venda lê a vigência da status_cobranca_invalido, que tem 2 versões
    caso("D01: status_cobranca_invalido com 2 versões que julgam diferente, e a barreira gerada lê a vigência (V3 ok)",
         not falhas(pv, "V3") and "CANCELADO" in pv["bases"]["pendencias"]["barreira_sql"]["status_cobranca_invalido"])
    data_errada = copy.deepcopy(pv)
    bs = data_errada["bases"]["pendencias"]["barreira_sql"]
    bs["status_cobranca_invalido"] = bs["status_cobranca_invalido"].replace("2027-01-11", "2027-01-12")
    caso("mutação D01: a barreira troca de versão no dia errado → V3 falha",
         any("status_cobranca_invalido" in x[3] for x in falhas(data_errada, "V3")))
    sem_v2 = copy.deepcopy(pv)
    sem_v2["bases"]["pendencias"]["barreira_sql"]["status_cobranca_invalido"] = (
        "b.status_cobranca IS NULL OR b.status_cobranca NOT IN ('PENDENTE', 'EM_COBRANCA', 'PROMESSA_PAGAMENTO', 'NEGOCIADO', "
        "'COBRANCA_EXTERNA', 'PAGA')")
    caso("mutação D01: a barreira volta ao SQL escrito à mão, sem a vigência → V3 falha",
         any("status_cobranca_invalido" in x[3] for x in falhas(sem_v2, "V3")))
    caso("piloto: 6 regras com 2 versões entram na prova",
         sum(len(aprovadas(r)) > 1 for b in pil["bases"].values() for r in b["catalogo"]["regras"]) == 6)

    # 2 · mutações: cada defeito plantado tem de ser pego
    def mut_checagem(ap, cat):
        if ap == "origem_c":
            r = next(x for x in cat["regras"] if x["regra_id"] == "posicao_duplicada")
            r["versoes"][1]["check"] = {"function": "is_unique", "arguments": {"columns": ["data_base", "contrato_id", "numero_parcela"]}}
    caso("mutação: versão 2 muda a checagem de uma regra que a barreira aplica → V3 falha",
         [r[1] for r in falhas(conj_piloto(mut_checagem), "V3")] == ["origem_c"])

    def mut_aviso_simples(ap, cat):
        if ap == "origem_a":
            r = next(x for x in cat["regras"] if x["regra_id"] == "cpf_nulo")
            r["versoes"][1]["check"] = {"function": "sql_expression", "arguments": {"expression": "cpf IS NOT NULL AND length(cpf) = 11"}}
    caso("mutação: aviso fora da barreira muda a checagem → só o DQX decide, e ele segue a vigência (V2 e V3 ok)",
         not falhas(conj_piloto(mut_aviso_simples), "V3") and not falhas(conj_piloto(mut_aviso_simples), "V2"))

    def mut_sobreposicao(ap, cat):
        if ap == "origem_a":
            next(x for x in cat["regras"] if x["regra_id"] == "cpf_nulo")["versoes"][1]["vigente_de"] = "2026-12-05"
    caso("mutação: versões sobrepostas no catálogo → V1 falha", bool(falhas(conj_piloto(mut_sobreposicao), "V1")))

    def mut_buraco(ap, cat):
        if ap == "origem_b":
            next(x for x in cat["regras"] if x["regra_id"] == "contrato_sem_cliente")["versoes"][1]["vigente_de"] = "2026-12-08"
    caso("mutação: buraco entre versões → V1 falha", bool(falhas(conj_piloto(mut_buraco), "V1")))

    def dqx(alterar):
        c = copy.deepcopy(pil)
        alterar(c["bases"]["origem_a"]["dqx"])
        return falhas(c, "V2")

    def sem_filtro(lst):
        for c in lst:
            if c["name"] == "cpf_nulo":
                c.pop("filter", None)
    caso("mutação: arquivo do DQX sem o filtro da vigência → V2 falha (duas versões no mesmo dia)", bool(dqx(sem_filtro)))

    def fronteira(lst):
        for c in lst:
            if c["name"] == "cpf_nulo" and c.get("filter", "").startswith("data_cadastro <"):
                c["filter"] = "data_cadastro < DATE'2026-12-07'"
    caso("mutação: fim da versão 1 um dia depois → V2 falha na fronteira", bool(dqx(fronteira)))

    def troca_versao(lst):
        for c in lst:
            if c["name"] == "cpf_nulo":
                c["user_metadata"]["versao"] = "2" if c["user_metadata"]["versao"] == "1" else "1"
    caso("mutação: versões trocadas no user_metadata → V2 falha", bool(dqx(troca_versao)))

    def outra_coluna(lst):
        for c in lst:
            if c["name"] == "cpf_nulo" and c.get("filter"):
                c["filter"] = c["filter"].replace("data_cadastro", "data_nascimento")
    caso("mutação: filtro na coluna errada (não na data do dado) → V2 falha", bool(dqx(outra_coluna)))

    def checagem_velha(lst):
        for c in lst:
            if c["name"] == "cpf_nulo" and c["user_metadata"]["versao"] == "2":
                c["check"] = {"function": "is_not_null", "arguments": {"column": "nome"}}
    caso("mutação: checagem do arquivo diferente da versão → V2 falha", bool(dqx(checagem_velha)))

    sem_vig = copy.deepcopy(pv)
    sem_vig["sql"] = {"visao sem vigência": "CREATE VIEW v_falhas_regras AS SELECT * FROM f JOIN catalogo_regras c ON c.regra_id = f.regra_id"}
    caso("mutação: visão de falhas que não olha a data do dado → V4 falha", bool(falhas(sem_vig, "V4")))
    t_pil = PILOTO_SQL.read_text(encoding="utf-8")
    pred = " AND d.dia >= coalesce(c.vigente_de, DATE'0001-01-01') AND d.dia < coalesce(c.vigente_ate, DATE'9999-12-31')"
    ancora = "FROM dqx_dias d JOIN {catalogo_piloto}.regras.catalogo_regras c ON c.base = d.base AND c.status = 'aprovada'"
    caso("piloto: a v_falhas_regras tem 2 ramos que leem o catálogo, os 2 com a vigência (N62)",
         [ok for _, ok in ramos_falhas(t_pil)] == [True, True])
    t_sin = (RAIZ / "dominios" / "piloto_sinistros" / "src" / "regras" / "catalogo_regras.sql").read_text(encoding="utf-8")
    caso("sinistros: o único ramo (DQX) da v_falhas_regras traz a vigência (N62)", [ok for _, ok in ramos_falhas(t_sin)] == [True])
    so_dqx = {"bases": {}, "sql": {"credito": t_pil.replace(ancora + pred, ancora)}}
    caso("mutação: vigência só no ramo da barreira, fora do ramo DQX → V4 falha e aponta o ramo 2 (N62)",
         t_pil.count(ancora + pred) == 1 and "ramo(s) [2]" in (falhas(so_dqx, "V4") or [("", "", False, "")])[0][3])

    # V5 contra as métricas reais (N95), sem rede: a comparação pega impressão trocada, versão errada e contagem fora
    imp = {"a": [("r", "1")], "b": [("r", "2")]}
    med = [{"regra": "r", "versao": "1", "rule_fingerprint": "a", "checked_count": 10},
           {"regra": "r", "versao": "2", "rule_fingerprint": "b", "checked_count": 5}]
    caso("métricas: impressões e contagens iguais → sem problema", conferir_metricas(imp, med, {"a": 10, "b": 5}) == [])
    caso("métricas: versão checando linhas fora da vigência → problema",
         any("checou" in p_ for p_ in conferir_metricas(imp, med, {"a": 10, "b": 4})))
    caso("métricas: impressão do DQX que a V5 não calcula → problema",
         any("sem impressão calculada" in p_ for p_ in conferir_metricas(imp, med + [{"regra": "x", "versao": "1", "rule_fingerprint": "c", "checked_count": 1}], {"a": 10, "b": 5})))
    caso("métricas: impressão calculada sem métrica → problema",
         any("sem métrica" in p_ for p_ in conferir_metricas(imp, med[:1], {"a": 10, "b": 5})))

    # V5 · impressão digital (N91)
    caso("pós-venda: V5 dá uma impressão por regra e versão, e a v1 e a v2 da status_cobranca_invalido diferem",
         (lambda m: len({i for i, ps in m.items() for n, _ in ps if n == "status_cobranca_invalido"}) == 2)(
             impressoes(pv["bases"]["pendencias"])))
    caso("impressão: a conta ignora o user_metadata e muda com o filtro",
         impressao_dqx({"name": "r", "check": {"function": "f", "arguments": {}}, "user_metadata": {"versao": "1"}})
         == impressao_dqx({"name": "r", "check": {"function": "f", "arguments": {}}, "user_metadata": {"versao": "2"}})
         and impressao_dqx({"name": "r", "check": {"function": "f", "arguments": {}}, "filter": "d >= DATE'2027-01-11'"})
         != impressao_dqx({"name": "r", "check": {"function": "f", "arguments": {}}, "filter": "d < DATE'2027-01-11'"}))
    sem_filtro5 = copy.deepcopy(pv)
    for c in sem_filtro5["bases"]["pendencias"]["dqx"]:
        c.pop("filter", None)
    caso("mutação: sem o filtro, as versões 1 e 2 da email_ausente (mesma checagem) colidem → V5 falha",
         any("email_ausente" in r[3] for r in falhas(sem_filtro5, "V5")))
    sem_v2 = copy.deepcopy(pv)
    sem_v2["bases"]["pendencias"]["dqx"] = [c for c in sem_v2["bases"]["pendencias"]["dqx"]
                                            if not (c["name"] == "status_cobranca_invalido"
                                                    and str(c["user_metadata"]["versao"]) == "2")]
    caso("mutação: arquivo do DQX sem a versão 2 de uma regra → V5 falha (versão sem impressão)",
         any("sem checagem: status_cobranca_invalido v2" in r[3] for r in falhas(sem_v2, "V5")))

    caso("formato: filtro com OR é recusado, não interpretado", aplica("d >= DATE'2026-01-01' OR d < DATE'2025-01-01'", "d", MIN)[1] is not None)

    ok = sum(1 for _, c in casos if c)
    for nome, c in casos:
        print(("ok    " if c else "FALHA ") + nome)
    print(f"{ok}/{len(casos)}")
    sys.exit(0 if ok == len(casos) else 1)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "avaliar"
    {"avaliar": cmd_avaliar, "testar": cmd_testar, "impressoes": cmd_impressoes, "metricas": cmd_metricas}.get(cmd, lambda: sys.exit(__doc__))()

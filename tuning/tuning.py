#!/usr/bin/env python3
"""Tuning e performance das tabelas largas (P47): colunas depois da janela de estatística do Delta.

O Delta guarda, por arquivo, mínimo, máximo e nulos só das primeiras 32 colunas da tabela
(`delta.dataSkippingNumIndexedCols`) ou só das colunas listadas em `delta.dataSkippingStatsColumns`. Filtro ou junção
numa coluna fora dessa janela não poda arquivo: a consulta lê todos os arquivos. Numa tabela de origem com 90 colunas,
a data ou a chave que todo mundo filtra pode estar na 60ª. Este módulo acha essas colunas, mede o uso delas nas
consultas e recomenda o ajuste, para o dono da tabela decidir (a origem é só leitura, R1).

Comandos (o ciclo é inventário → uso → recomendar → ajuste do dono → uso de novo → comparar):

  inventario [ALVO...]  só API do Unity Catalog, sem warehouse (N0): colunas, janela, regime (fixa, PO, lista,
                        todas), colunas fora da janela, chaves de clustering sem estatística, struct antes da janela.
                        ALVO = catalogo.schema ou catalogo.schema.tabela.
  uso [--dias 30] [--executar]
                        gera o SQL que lê system.query.history dentro do Databricks e devolve só agregados (R11): em
                        quantas consultas cada coluna aparece em filtro, junção e agrupamento, e por tabela os arquivos
                        lidos e podados e o p50/p95 do tempo, separando as consultas que filtram coluna fora da janela.
                        Sem --executar só escreve o SQL. Com --executar roda no warehouse (gasta cota: peça ao dono).
  recomendar            sem rede: junta inventário e uso, escreve as recomendações e o SQL para o dono.
  comparar ANTES DEPOIS sem rede: poda e tempo antes e depois do ajuste (dois uso.json).
  publicar              warehouse (com o sim do dono): grava pos_venda.tuning.tabelas, colunas e recomendacoes, por
                        data de coleta, com descrição e as tags obrigatórias. O painel lê daí.
  descrever             warehouse, só metadados: grava a descrição das colunas das 3 tabelas (DOC03), sem tocar nos
                        dados; o publicar também grava.
  painel                sem rede: gera o painel AI/BI do módulo e o recurso do bundle, e valida pelo P46.
  testar                sem rede.

Base: `--ensaio` usa o domínio sintético deste projeto (padrão: pos_venda.fonte, landing e bronze; relatório em
tuning/pos_venda/). `--base <apelido>` usa as tabelas registradas em specs/.local/origens.yml: o relatório sai com
apelidos em specs/<apelido>/ e o que tem nome real (JSON de trabalho, SQL do uso e das recomendações) fica em
specs/.local/tuning/<apelido>/, fora do Git (R10). O agente nunca escolhe a base sozinho (R9).

Sai com 1 em erro e 2 quando a cota do warehouse acabou.
"""
import argparse
import datetime
import json
import pathlib
import re
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[1]
AQUI = RAIZ / "tuning"
sys.path.insert(0, str(RAIZ / "governanca"))
sys.path.insert(0, str(RAIZ / "docs" / "marca"))
import apelidos  # noqa: E402
import sql_util  # noqa: E402

# ------------------------------------------------------------------------------------------------- parâmetros
JANELA = 32               # colunas com estatística por padrão (delta.dataSkippingNumIndexedCols)
ENSAIO_ALVOS = ["pos_venda.fonte", "pos_venda.landing", "pos_venda.bronze"]
ENSAIO_PASTA = AQUI / "pos_venda"
DIAS = 30                 # janela do histórico de consultas
PESOS = {"filtro": 4, "juncao": 4, "agrupamento": 2, "consultas": 1}   # só filtro e junção ganham com a poda
LIMIAR_ALTA = 5           # consultas com filtro ou junção na coluna fora da janela para a prioridade alta
MAX_CHAVES = 4            # liquid clustering aceita até 4 chaves
CATALOGO, SCHEMA = "pos_venda", "tuning"
PIPELINE = {"MATERIALIZED_VIEW", "STREAMING_TABLE"}
FISICA = {"MANAGED", "EXTERNAL", "MANAGED_SHALLOW_CLONE", "EXTERNAL_SHALLOW_CLONE"} | PIPELINE
# tipos aceitos como chave de liquid clustering (documentação: data, timestamp, texto e numéricos)
TIPOS_CLUSTER = {"DATE", "TIMESTAMP", "TIMESTAMP_NTZ", "STRING", "BYTE", "SHORT", "INT", "LONG", "FLOAT", "DOUBLE", "DECIMAL"}
# sem medir o uso, candidata a filtro pelo tipo ou pelo nome (mesma ideia da regra SKIPPING de analisar_origens.py)
NOME_CANDIDATO = re.compile(r"(^data_|_data$|^dt_|_dt$|_id$|_sk$|^id_|_em$|^dia$|^mes$|^ano$|competencia)")
TIPOS_CANDIDATOS = {"DATE", "TIMESTAMP", "TIMESTAMP_NTZ"}
ORDEM = {"alta": 0, "media": 1, "baixa": 2, "a_medir": 3, "info": 4}

# limpeza do texto da consulta, na ordem: comentários, literais (somem com qualquer dado pessoal) e crases. O mesmo
# padrão vai para o SQL (Java regex) e para os testes (Python re).
LIMPEZA = [
    (r"/\*[\s\S]*?\*/", " "),
    (r"--[^\n]*", " "),
    (r"'(?:[^'\\]|\\.)*'", "''"),
    (r'"(?:[^"\\]|\\.)*"', '""'),
    (r"`", ""),
]
_FIM = (r"group\s+by|order\s+by|sort\s+by|cluster\s+by|distribute\s+by|limit|union|intersect|except|minus|window|"
        r"having|qualify")
# trechos de cada papel da coluna; o grupo 1 é o trecho
CLAUSULAS = {
    "filtro": [rf"\b(?:where|having|qualify)\b([\s\S]*?)(?=\b(?:{_FIM})\b|$)"],
    "juncao": [rf"\bon\b([\s\S]*?)(?=\b(?:where|join|left|right|inner|full|cross|natural|lateral|when|{_FIM})\b|$)",
               r"\busing\s*\(([^)]*)\)"],
    "agrupamento": [r"\b(?:group\s+by|partition\s+by|cluster\s+by|distribute\s+by)\b([\s\S]*?)"
                    r"(?=\b(?:having|order\s+by|limit|union|window|qualify|rows|range)\b|\)|$)"],
}
NAO_CONSULTA = r"^\s*(describe|show|explain|analyze|optimize|vacuum|alter|set|use|refresh|comment|grant|revoke|create\s+(schema|catalog|volume|function))\b"


# ---------------------------------------------------------------------------------------------- inventário (API)
def api_json(args):
    out = subprocess.run(["databricks", *args, "--profile", sql_util.PERFIL, "-o", "json"], capture_output=True, text=True)
    if out.returncode:
        raise RuntimeError(f"databricks {' '.join(args[:2])}: {out.stderr.strip()[:300]}")
    return json.loads(out.stdout or "null")


def ler_alvo(alvo):
    partes = alvo.split(".")
    if len(partes) == 2:
        return api_json(["tables", "list", *partes]) or []
    return [api_json(["tables", "get", alvo])]


def chaves_cluster(valor):
    """clusteringColumns vem como texto JSON: [["a"], ["b", "c"]] (caminho de struct) ou ["a", "b"]."""
    if not valor:
        return []
    try:
        dados = json.loads(valor) if isinstance(valor, str) else valor
    except json.JSONDecodeError:
        return []
    return [".".join(k) if isinstance(k, list) else str(k) for k in dados or []]


def analisar_tabela(t):
    """Uma tabela da API do Unity Catalog -> janela de estatística e colunas fora dela. Não guarda dono nem criador."""
    props = t.get("properties") or {}
    tipo, fmt = t.get("table_type"), t.get("data_source_format")
    cols = sorted(t.get("columns") or [], key=lambda c: int(c.get("position", 0)))
    base = min((int(c.get("position", 0)) for c in cols), default=0)   # a API conta de 0; normaliza se vier de 1
    po = (t.get("effective_predictive_optimization_flag") or {}).get("value")
    lista = [x.strip().strip("`") for x in str(props.get("delta.dataSkippingStatsColumns", "")).split(",") if x.strip()]
    n_idx = props.get("delta.dataSkippingNumIndexedCols")
    avisos = []
    if tipo not in FISICA or (fmt and fmt != "DELTA"):
        regime, janela = "nao_se_aplica", None
    elif lista:
        regime, janela = "lista", len(lista)
    elif n_idx is not None and int(n_idx) < 0:
        regime, janela = "todas", None
    else:
        janela = int(n_idx) if n_idx is not None else JANELA
        # com a propriedade fixada à mão, não contamos com a escolha automática da otimização preditiva
        regime = "po" if po == "ENABLE" and tipo != "EXTERNAL" and n_idx is None else "fixa"

    def na_janela(nome, pos0):
        if regime == "nao_se_aplica":
            return None
        if regime == "todas":
            return True
        if regime == "lista":
            return any(x == nome or x.startswith(nome + ".") for x in lista)
        return pos0 < janela

    todas = []
    for c in cols:
        pos0 = int(c.get("position", 0)) - base
        todas.append({"nome": c["name"], "posicao": pos0, "tipo": c.get("type_name") or "",
                      "na_janela": na_janela(c["name"], pos0)})
    chaves = chaves_cluster(props.get("clusteringColumns"))
    dentro = {c["nome"] for c in todas if c["na_janela"]}
    chaves_fora = [k for k in chaves if regime != "nao_se_aplica" and k not in lista and k.split(".")[0] not in dentro]
    structs = [c["nome"] for c in todas if c["tipo"] == "STRUCT" and c["na_janela"] and regime in ("fixa", "po")]
    if structs:
        avisos.append("struct antes da janela: a documentação não diz se cada campo do struct conta como coluna; "
                      "a janela real pode ser menor (a confirmar)")
    return {"tabela": t.get("full_name") or f"{t.get('catalog_name')}.{t.get('schema_name')}.{t.get('name')}",
            "tipo": tipo, "formato": fmt or ("DELTA" if tipo in PIPELINE else None), "colunas": len(todas),
            "regime": regime, "janela": janela, "lista": lista, "po": po, "pipeline": tipo in PIPELINE,
            "cluster": chaves, "cluster_auto": str(props.get("clusterByAuto", "")).lower() == "true",
            "particao": [c["name"] for c in cols if c.get("partition_index") is not None],
            "fora": [c for c in todas if c["na_janela"] is False], "chaves_fora": chaves_fora,
            "structs_antes": structs, "avisos": avisos, "todas_colunas": todas}


# ------------------------------------------------------------------------------------------- base e pastas (R10)
def resolver_base(args):
    """-> (rótulo, pasta pública, pasta local, mapa de apelidos, alvos)."""
    if args.ensaio:
        pasta = pathlib.Path(args.saida) if args.saida else ENSAIO_PASTA
        return "pos_venda", pasta, pasta, {}, list(getattr(args, "alvos", None) or ENSAIO_ALVOS)
    if not args.base:
        sys.exit("escolha a base: --base <apelido registrado em specs/.local/origens.yml> ou --ensaio (R9: o agente "
                 "nunca escolhe a base sozinho)")
    mapa = apelidos.carregar_mapa()
    if args.base not in mapa:
        sys.exit(f"R10: o apelido {args.base} não está em specs/.local/origens.yml; registre a base antes")
    alvos = list(getattr(args, "alvos", None) or [r for r in mapa[args.base] if r.count(".") == 2])
    reais = {r.lower() for rs in mapa.values() for r in rs}
    soltos = [a for a in alvos if a.lower() not in reais]
    if soltos:
        sys.exit("R10: fora do --ensaio, cada alvo é uma tabela registrada no mapa local (catalogo.schema.tabela); "
                 f"{len(soltos)} alvo(s) sem registro")
    publica = pathlib.Path(args.saida) if args.saida else RAIZ / "specs" / args.base
    return args.base, publica, apelidos.MAPA.parent / "tuning" / args.base, mapa, alvos


def gravar(pasta, nome, texto, mapa=None):
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / nome).write_text(apelidos.anonimizar(texto, mapa) if mapa else texto, encoding="utf-8")


def ler_json(pasta, nome, obrigatorio=True):
    arq = pasta / nome
    if not arq.exists():
        if obrigatorio:
            sys.exit(f"falta {arq.relative_to(RAIZ) if arq.is_relative_to(RAIZ) else arq.name}: rode o passo anterior")
        return None
    return json.loads(arq.read_text(encoding="utf-8"))


def cmd_inventario(args, ler=None, agora=None):
    rotulo, publica, local, mapa, alvos = resolver_base(args)
    for a in alvos:
        if not re.fullmatch(r"[A-Za-z0-9_]+\.[A-Za-z0-9_]+(\.[A-Za-z0-9_]+)?", a):
            sys.exit(f"alvo inválido: {a} (use catalogo.schema ou catalogo.schema.tabela)")
    tabelas = [analisar_tabela(t) for a in alvos for t in (ler or ler_alvo)(a)]
    tabelas.sort(key=lambda x: (-len(x["fora"]), x["tabela"]))
    inv = {"gerado_em": agora or datetime.date.today().isoformat(), "base": rotulo, "alvos": alvos,
           "janela_padrao": JANELA, "tabelas": tabelas}
    texto = json.dumps(inv, ensure_ascii=False, indent=1) + "\n"
    gravar(local, "inventario.json", texto)
    if publica != local:
        gravar(publica, "inventario.json", texto, mapa)
    gravar(publica, "TUNING.md", relatorio(inv, ler_json(local, "uso.json", False), ler_json(local, "recomendacoes.json", False)), mapa)
    largas = [t for t in tabelas if t["fora"]]
    print(f"{len(tabelas)} tabela(s) lida(s); {len(largas)} com coluna fora da janela "
          f"({sum(len(t['fora']) for t in largas)} colunas); chaves de clustering sem estatística: "
          f"{sum(len(t['chaves_fora']) for t in tabelas)}; escrito em {publica.relative_to(RAIZ) if publica.is_relative_to(RAIZ) else publica}")
    return inv


# ---------------------------------------------------------------------------------------------- uso (warehouse)
def lit(s):
    """Literal de texto do Spark SQL (as barras são processadas no literal)."""
    return "'" + str(s).replace("\\", "\\\\").replace("'", "\\'") + "'"


def padrao_coluna(nome):
    return rf"(^|[^a-z0-9_]){re.escape(nome.lower())}([^a-z0-9_]|$)"


def padrao_tabela(fqn):
    cat, sch, tab = (re.escape(p) for p in fqn.lower().split("."))
    return rf"(^|[^a-z0-9_.])(?:{cat}\.)?{sch}\.{tab}([^a-z0-9_]|$)"


def limpar(texto):
    """Espelho em Python da limpeza feita no SQL (para os testes)."""
    for pad, troca in LIMPEZA:
        texto = re.sub(pad, troca, texto)
    return texto.lower()


def trechos(texto, papel):
    return " ".join(m for pad in CLAUSULAS[papel] for m in re.findall(pad, texto))


def classificar(texto, coluna):
    """Papel da coluna numa consulta, como o SQL do uso faz (para os testes): mencao, filtro, juncao, agrupamento."""
    t, p = limpar(texto), padrao_coluna(coluna)
    r = {"mencao": bool(re.search(p, t))}
    r.update({k: bool(re.search(p, trechos(t, k))) for k in CLAUSULAS})
    return r


def sql_uso(largas, dias=DIAS):
    alvo = [f"({lit(t['tabela'].lower())}, {lit(c['nome'].lower())}, {int(c['posicao'])}, "
            f"{'true' if c['na_janela'] else 'false'}, {lit(padrao_coluna(c['nome']))})"
            for t in largas for c in t["todas_colunas"]]
    tabs = [f"({lit(t['tabela'].lower())}, {lit(padrao_tabela(t['tabela']))})" for t in largas]
    texto = "statement_text"
    for pad, troca in LIMPEZA:
        texto = f"regexp_replace({texto}, {lit(pad)}, {lit(troca)})"

    def extrair(papel):
        return "concat_ws(' ', " + ", ".join(f"regexp_extract_all(t, {lit(p)}, 1)" for p in CLAUSULAS[papel]) + ")"
    sep = ",\n    "
    return f"""-- Gerado por tuning/tuning.py uso: não edite à mão. Uso das colunas das tabelas largas em {int(dias)} dias de
-- system.query.history (warehouses SQL e serverless). Só agregados saem do Databricks (R11): o texto das consultas
-- perde comentários e literais antes de qualquer comparação e não é devolvido.
WITH alvo AS (
  SELECT * FROM VALUES
    {sep.join(alvo)}
  AS a(tabela, coluna, posicao, na_janela, padrao)
),
tabelas AS (
  SELECT * FROM VALUES
    {sep.join(tabs)}
  AS tb(tabela, padrao)
),
q AS (
  SELECT statement_id, coalesce(total_duration_ms, 0) AS ms, coalesce(read_files, 0) AS lidos,
         coalesce(pruned_files, 0) AS podados, coalesce(read_bytes, 0) AS bytes,
         lower({texto}) AS t
  FROM system.query.history
  WHERE start_time >= current_timestamp() - INTERVAL {int(dias)} DAYS
    AND execution_status = 'FINISHED'
    AND statement_text IS NOT NULL
    AND lower(statement_text) NOT LIKE '%system.query.history%'
),
cl AS (
  SELECT q.statement_id, q.ms, q.lidos, q.podados, q.bytes, q.t, tb.tabela,
         {extrair('filtro')} AS c_filtro,
         {extrair('juncao')} AS c_juncao,
         {extrair('agrupamento')} AS c_agrupamento
  FROM q JOIN tabelas tb ON q.t RLIKE tb.padrao
  WHERE NOT q.t RLIKE {lit(NAO_CONSULTA)}
),
uso AS (
  SELECT cl.tabela, a.coluna, a.na_janela, cl.statement_id, cl.ms, cl.lidos, cl.podados, cl.bytes,
         cl.t RLIKE a.padrao AS mencao, cl.c_filtro RLIKE a.padrao AS filtro,
         cl.c_juncao RLIKE a.padrao AS juncao, cl.c_agrupamento RLIKE a.padrao AS agrupamento
  FROM cl JOIN alvo a ON a.tabela = cl.tabela
),
por_consulta AS (
  SELECT tabela, statement_id, max(ms) AS ms, max(lidos) AS lidos, max(podados) AS podados, max(bytes) AS bytes,
         max(CASE WHEN NOT na_janela AND (filtro OR juncao) THEN 1 ELSE 0 END) AS filtra_fora
  FROM uso GROUP BY tabela, statement_id
)
SELECT 'coluna' AS nivel, tabela, coluna AS chave, count_if(mencao) AS consultas, count_if(filtro) AS filtro,
       count_if(juncao) AS juncao, count_if(agrupamento) AS agrupamento,
       CAST(NULL AS BIGINT) AS arquivos_lidos, CAST(NULL AS BIGINT) AS arquivos_podados, CAST(NULL AS BIGINT) AS bytes_lidos,
       CAST(NULL AS DOUBLE) AS p50_ms, CAST(NULL AS DOUBLE) AS p95_ms
FROM uso GROUP BY tabela, coluna HAVING count_if(mencao) > 0
UNION ALL
SELECT 'tabela', tabela, CASE WHEN filtra_fora = 1 THEN 'filtra_fora' ELSE 'demais' END, count(*),
       CAST(NULL AS BIGINT), CAST(NULL AS BIGINT), CAST(NULL AS BIGINT),
       sum(lidos), sum(podados), sum(bytes), percentile(ms, 0.5), percentile(ms, 0.95)
FROM por_consulta GROUP BY tabela, filtra_fora
ORDER BY nivel, tabela, chave
"""


def _n(v, conv=int):
    return conv(float(v)) if v not in (None, "") else None


def montar_uso(linhas, dias, agora=None):
    uso = {"gerado_em": agora or datetime.date.today().isoformat(), "dias": dias, "tabelas": {}}
    for l in linhas:
        t = uso["tabelas"].setdefault(l["tabela"], {"colunas": {}, "consultas": {}})
        if l["nivel"] == "coluna":
            t["colunas"][l["chave"]] = {k: _n(l[k]) or 0 for k in ("consultas", "filtro", "juncao", "agrupamento")}
        else:
            t["consultas"][l["chave"]] = {"consultas": _n(l["consultas"]) or 0, "arquivos_lidos": _n(l["arquivos_lidos"]),
                                          "arquivos_podados": _n(l["arquivos_podados"]), "bytes_lidos": _n(l["bytes_lidos"]),
                                          "p50_ms": _n(l["p50_ms"], float), "p95_ms": _n(l["p95_ms"], float)}
    return uso


def poda_pct(g):
    if not g or not ((g.get("arquivos_lidos") or 0) + (g.get("arquivos_podados") or 0)):
        return None
    return round(100.0 * (g["arquivos_podados"] or 0) / ((g["arquivos_lidos"] or 0) + (g["arquivos_podados"] or 0)), 1)


def cmd_uso(args, rodar=None, agora=None):
    rotulo, publica, local, mapa, _ = resolver_base(args)
    inv = ler_json(local, "inventario.json")
    largas = [t for t in inv["tabelas"] if t["fora"]]
    if not largas:
        print("nenhuma tabela com coluna fora da janela: nada a medir")
        return None
    sql = sql_uso(largas, args.dias)
    gravar(local, "uso.sql", sql)
    if not args.executar:
        print(f"SQL do uso escrito ({len(largas)} tabela(s), {sum(t['colunas'] for t in largas)} colunas). Para rodar no "
              "warehouse (gasta cota; peça ao dono): acrescente --executar")
        return None
    try:
        estado, erro, linhas = (rodar or sql_util.executar)(sql)
    except sql_util.CotaEsgotada as e:
        print(f"cota do warehouse esgotada: {e}")
        sys.exit(2)
    if estado != "SUCCEEDED":
        sys.exit(f"o SQL do uso falhou ({estado}): {erro[:400]}")
    uso = montar_uso(linhas, args.dias, agora)
    texto = json.dumps(uso, ensure_ascii=False, indent=1) + "\n"
    gravar(local, "uso.json", texto)
    if publica != local:
        gravar(publica, "uso.json", texto, mapa)
    gravar(publica, "TUNING.md", relatorio(inv, uso, ler_json(local, "recomendacoes.json", False)), mapa)
    print(f"uso medido em {args.dias} dias: {len(uso['tabelas'])} tabela(s) com consulta; rode `recomendar`")
    return uso


# --------------------------------------------------------------------------------------------- recomendações
def pontuacao(u):
    return sum(PESOS[k] * (u or {}).get(k, 0) for k in PESOS)


def nome_sql(n):
    return n if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*", n) else f"`{n}`"


def lista_estatistica(t, extras):
    """Lista conservadora: o que já tem estatística + as colunas usadas fora da janela + as chaves de clustering."""
    base = list(t["lista"]) if t["regime"] == "lista" else [c["nome"] for c in t["todas_colunas"] if c["na_janela"]]
    for n in list(extras) + list(t["cluster"]):
        if n not in base:
            base.append(n)
    return base


def sql_estatistica(t, nomes):
    valor = ",".join(nome_sql(n) for n in nomes)
    return [f"ALTER TABLE {t['tabela']} SET TBLPROPERTIES ('delta.dataSkippingStatsColumns' = '{valor}');",
            f"-- recalcula a estatística dos arquivos que já existem (a propriedade só vale para os arquivos novos)",
            f"ANALYZE TABLE {t['tabela']} COMPUTE DELTA STATISTICS;"]


def recomendar(inv, uso=None):
    recs = []
    for t in inv["tabelas"]:
        if t["regime"] == "nao_se_aplica" or not (t["fora"] or t["chaves_fora"]):
            continue
        u = (uso or {}).get("tabelas", {}).get(t["tabela"].lower()) if uso else None
        cu = (u or {}).get("colunas", {})
        por_nome = {c["nome"].lower(): c for c in t["todas_colunas"]}

        def poda(c):
            x = cu.get(c.lower(), {})
            return x.get("filtro", 0) + x.get("juncao", 0)
        usadas = sorted((c["nome"] for c in t["fora"] if poda(c["nome"])), key=lambda n: -pontuacao(cu.get(n.lower())))
        candidatas = [c["nome"] for c in t["fora"] if c["tipo"] in TIPOS_CANDIDATOS or NOME_CANDIDATO.search(c["nome"].lower())]
        topo = max((poda(n) for n in usadas), default=0)
        prio = "alta" if topo >= LIMIAR_ALTA else "media"

        def rec(regra, prioridade, acao, motivo, colunas=(), sql=()):
            recs.append({"tabela": t["tabela"], "regra": regra, "prioridade": prioridade, "acao": acao, "motivo": motivo,
                         "colunas": list(colunas), "sql": list(sql)})
        if t["chaves_fora"]:
            rec("T3", "alta", "pôr as chaves de clustering na lista de estatística",
                "chave de clustering precisa de estatística; fora da janela, o clustering não poda arquivo",
                t["chaves_fora"], [] if t["pipeline"] else sql_estatistica(t, lista_estatistica(t, [])))
        if t["pipeline"]:
            if usadas or (u is None and candidatas):
                nomes = lista_estatistica(t, usadas or candidatas)
                rec("T6", prio if usadas else "a_medir",
                    "fixar delta.dataSkippingStatsColumns nas table_properties da tabela, no código do pipeline",
                    "tabela de pipeline (materialized view ou streaming table): a propriedade vai no código, não em ALTER"
                    + ("" if usadas else "; uso ainda não medido, candidatas pelo nome ou tipo"),
                    usadas or candidatas,
                    [f"-- no código do pipeline: table_properties={{'delta.dataSkippingStatsColumns': '{','.join(nomes)}'}}"])
        elif t["regime"] == "po":
            if usadas:
                rec("T2", prio, "conferir se a otimização preditiva já escolheu as colunas; se não, fixar a lista",
                    "com a otimização preditiva, a operação DATA_SKIPPING_COLUMN_SELECTION pode pôr estatística em coluna "
                    "depois da 32ª que aparece em filtro; confira o histórico antes de fixar a lista à mão",
                    usadas, [f"SELECT start_time, operation_type, operation_status FROM system.storage.predictive_optimization_operations_history "
                             f"WHERE catalog_name = '{t['tabela'].split('.')[0]}' AND schema_name = '{t['tabela'].split('.')[1]}' "
                             f"AND table_name = '{t['tabela'].split('.')[2]}' AND operation_type = 'DATA_SKIPPING_COLUMN_SELECTION' "
                             f"ORDER BY start_time DESC LIMIT 10;",
                             "-- se a coluna não foi escolhida, a alternativa manual:"]
                    + ["-- " + s for s in sql_estatistica(t, lista_estatistica(t, usadas))])
            elif u is None and candidatas:
                rec("T0", "a_medir", "medir o uso (comando uso) antes de mexer",
                    "otimização preditiva ligada; candidatas a filtro pelo nome ou tipo", candidatas)
        elif usadas:
            rec("T1", prio, "pôr na estatística as colunas fora da janela usadas em filtro ou junção",
                f"{len(usadas)} coluna(s) depois da janela aparecem em filtro ou junção; sem estatística, a consulta lê "
                "todos os arquivos", usadas, sql_estatistica(t, lista_estatistica(t, usadas)))
        elif u is None and candidatas:
            rec("T0", "a_medir", "medir o uso (comando uso) antes de mexer",
                "colunas fora da janela com cara de filtro pelo nome ou tipo; sem medir, não dá para dizer se alguém filtra",
                candidatas)
        # liquid clustering: só com uso medido, sem clustering e sem partição
        if u and not t["cluster"] and not t["cluster_auto"] and not t["particao"]:
            chaves = sorted((n for n, x in cu.items() if x.get("filtro", 0) + x.get("juncao", 0) and
                             por_nome.get(n, {}).get("tipo") in TIPOS_CLUSTER), key=lambda n: -pontuacao(cu[n]))[:MAX_CHAVES]
            if chaves and max(poda(n) for n in chaves) >= LIMIAR_ALTA:
                nomes = [por_nome[n]["nome"] for n in chaves]
                if t["pipeline"]:
                    sql = [f"-- no código do pipeline: cluster_by={nomes!r}  (ou cluster_by_auto=True com a otimização preditiva)"]
                elif t["po"] == "ENABLE" and t["tipo"] != "EXTERNAL":
                    sql = [f"ALTER TABLE {t['tabela']} CLUSTER BY AUTO;", f"-- ou chaves fixas: ALTER TABLE {t['tabela']} CLUSTER BY ({', '.join(map(nome_sql, nomes))});"]
                else:
                    sql = [f"ALTER TABLE {t['tabela']} CLUSTER BY ({', '.join(map(nome_sql, nomes))});",
                           f"-- reorganiza os arquivos que já existem (gasta cota): OPTIMIZE {t['tabela']} FULL;"]
                rec("T4", "media", "liquid clustering pelas colunas mais filtradas",
                    "sem clustering, a poda depende da ordem de chegada dos dados; as chaves precisam de estatística"
                    + (" (inclua-as na lista)" if any(not por_nome[n]["na_janela"] for n in chaves) else ""), nomes, sql)
        # reordenar: alternativa quando as últimas colunas da janela não são usadas
        if u and t["regime"] == "fixa" and not t["pipeline"] and usadas and len(usadas) <= 3:
            cauda = [c for c in t["todas_colunas"] if t["janela"] - len(usadas) <= c["posicao"] < t["janela"]]
            if cauda and not any(cu.get(c["nome"].lower()) for c in cauda):
                rec("T5", "baixa", "alternativa: trazer as colunas usadas para o começo da tabela",
                    f"as {len(cauda)} última(s) coluna(s) da janela não aparecem nas consultas e sairiam dela; muda a "
                    "ordem do SELECT * para quem lê a tabela", usadas,
                    [f"ALTER TABLE {t['tabela']} ALTER COLUMN {nome_sql(n)} FIRST;" for n in usadas]
                    + [f"ANALYZE TABLE {t['tabela']} COMPUTE DELTA STATISTICS;"])
        for a in t["avisos"]:
            rec("T7", "info", "confirmar a janela real", a, t["structs_antes"])
    recs.sort(key=lambda r: (ORDEM[r["prioridade"]], r["tabela"], r["regra"]))
    return recs


def cmd_recomendar(args, agora=None):
    rotulo, publica, local, mapa, _ = resolver_base(args)
    inv, uso = ler_json(local, "inventario.json"), ler_json(local, "uso.json", False)
    recs = recomendar(inv, uso)
    dados = {"gerado_em": agora or datetime.date.today().isoformat(), "base": rotulo, "uso_medido": uso is not None,
             "recomendacoes": recs}
    texto = json.dumps(dados, ensure_ascii=False, indent=1) + "\n"
    gravar(local, "recomendacoes.json", texto)
    linhas = ["-- Gerado por tuning/tuning.py recomendar: não edite à mão.",
              "-- NÃO rode sem o sim do dono da tabela: a origem é só leitura para este projeto (R1), e ALTER, ANALYZE e",
              "-- OPTIMIZE gastam cota. Rode o comando uso de novo depois do ajuste e compare (tuning.py comparar).", ""]
    for r in recs:
        if r["sql"]:
            linhas += [f"-- {r['regra']} ({r['prioridade']}) {r['tabela']}: {r['acao']}", *r["sql"], ""]
    gravar(local, "recomendacoes.sql", "\n".join(linhas))
    if publica != local:
        gravar(publica, "recomendacoes.json", texto, mapa)
    gravar(publica, "TUNING.md", relatorio(inv, uso, dados), mapa)
    cont = {}
    for r in recs:
        cont[r["prioridade"]] = cont.get(r["prioridade"], 0) + 1
    print(f"{len(recs)} recomendação(ões): " + (", ".join(f"{k} {v}" for k, v in sorted(cont.items(), key=lambda x: ORDEM[x[0]])) or "nenhuma")
          + ("" if uso else " (uso não medido: rode `uso --executar` com o sim do dono)"))
    return dados


# ------------------------------------------------------------------------------------------------- comparar
def comparar(antes, depois):
    linhas = []
    for tab in sorted(set(antes["tabelas"]) | set(depois["tabelas"])):
        a = antes["tabelas"].get(tab, {}).get("consultas", {})
        d = depois["tabelas"].get(tab, {}).get("consultas", {})
        for grupo in ("filtra_fora", "demais"):
            ga, gd = a.get(grupo), d.get(grupo)
            if not ga and not gd:
                continue
            pa, pd = poda_pct(ga), poda_pct(gd)
            linhas.append({"tabela": tab, "grupo": grupo, "consultas_antes": (ga or {}).get("consultas"),
                           "consultas_depois": (gd or {}).get("consultas"), "poda_antes_pct": pa, "poda_depois_pct": pd,
                           "poda_ganho_pp": round(pd - pa, 1) if pa is not None and pd is not None else None,
                           "p95_antes_s": round(ga["p95_ms"] / 1000, 2) if ga and ga.get("p95_ms") is not None else None,
                           "p95_depois_s": round(gd["p95_ms"] / 1000, 2) if gd and gd.get("p95_ms") is not None else None})
    return linhas


def cmd_comparar(args):
    rotulo, publica, local, mapa, _ = resolver_base(args)
    antes, depois = (json.loads(pathlib.Path(p).read_text(encoding="utf-8")) for p in (args.antes, args.depois))
    linhas = comparar(antes, depois)
    md = [f"# Tuning · antes e depois · {rotulo}", "",
          f"> Gerado por `tuning/tuning.py comparar` ({antes.get('gerado_em')} → {depois.get('gerado_em')}). Não edite à mão.",
          "", "| Tabela | Consultas | Antes | Depois | Poda antes | Poda depois | Ganho (p.p.) | p95 antes (s) | p95 depois (s) |",
          "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for l in linhas:
        md.append(f"| `{l['tabela']}` | {'filtram coluna fora da janela' if l['grupo'] == 'filtra_fora' else 'demais'} | "
                  + " | ".join("—" if l[k] is None else str(l[k]) for k in ("consultas_antes", "consultas_depois", "poda_antes_pct",
                                                                         "poda_depois_pct", "poda_ganho_pp", "p95_antes_s", "p95_depois_s")) + " |")
    md += ["", "Arquivos lidos e podados são os da consulta inteira (todas as tabelas dela). Compare janelas parecidas: "
           "volume e consultas diferentes mudam o tempo sem relação com o ajuste."]
    gravar(publica, "COMPARACAO.md", "\n".join(md) + "\n", mapa)
    gravar(publica, "comparacao.json", json.dumps(linhas, ensure_ascii=False, indent=1) + "\n", mapa)
    print(f"{len(linhas)} linha(s) comparada(s); escrito em COMPARACAO.md")
    return linhas


# -------------------------------------------------------------------------------------------------- relatório
REGIMES = {"fixa": "fixa (primeiras N colunas)", "po": "fixa + otimização preditiva", "lista": "lista própria",
           "todas": "todas as colunas", "nao_se_aplica": "não se aplica"}
REGRAS = {"T0": "medir antes de mexer", "T1": "estatística nas colunas usadas fora da janela",
          "T2": "conferir a otimização preditiva", "T3": "chave de clustering sem estatística",
          "T4": "liquid clustering", "T5": "reordenar colunas (alternativa)", "T6": "tabela de pipeline: no código",
          "T7": "janela a confirmar (struct)"}


def relatorio(inv, uso=None, recs=None):
    tabs = inv["tabelas"]
    largas = [t for t in tabs if t["fora"]]
    md = [f"# Tuning e performance · {inv['base']}", "",
          f"> Gerado por `tuning/tuning.py` em {inv['gerado_em']} (P47). Não edite à mão: rode o comando de novo.", "",
          "O Delta só guarda estatística (mínimo, máximo e nulos por arquivo) das primeiras "
          f"{inv['janela_padrao']} colunas, ou das colunas listadas em `delta.dataSkippingStatsColumns`. Filtro ou junção "
          "numa coluna fora dessa janela não poda arquivo. A otimização preditiva, nas tabelas gerenciadas, pode pôr "
          "estatística em coluna depois da 32ª que aparece em filtro (`DATA_SKIPPING_COLUMN_SELECTION`).", "",
          "## Resumo", "",
          f"- Alvos: {', '.join(f'`{a}`' for a in inv['alvos'])}",
          f"- Tabelas lidas: **{len(tabs)}**; com coluna fora da janela: **{len(largas)}**; colunas fora: "
          f"**{sum(len(t['fora']) for t in largas)}**",
          f"- Chaves de clustering sem estatística: **{sum(len(t['chaves_fora']) for t in tabs)}**",
          f"- Uso medido: **{'sim, ' + str(uso['dias']) + ' dias até ' + uso['gerado_em'] if uso else 'não'}**"
          + ("" if uso else " (rode `uso --executar` com o sim do dono)")]
    if recs:
        cont = {}
        for r in recs["recomendacoes"]:
            cont[r["prioridade"]] = cont.get(r["prioridade"], 0) + 1
        md.append("- Recomendações: " + (", ".join(f"{k} **{v}**" for k, v in sorted(cont.items(), key=lambda x: ORDEM[x[0]])) or "nenhuma"))
    md += ["", "## Tabelas com coluna fora da janela", "",
           "| Tabela | Tipo | Regime | Colunas | Janela | Fora | Chaves sem estatística | Clustering |",
           "|---|---|---|---:|---:|---:|---|---|"]
    for t in largas or []:
        md.append(f"| `{t['tabela']}` | {t['tipo']} | {REGIMES[t['regime']]} | {t['colunas']} | {t['janela'] or '—'} | "
                  f"{len(t['fora'])} | {', '.join(t['chaves_fora']) or '—'} | "
                  f"{'AUTO' if t['cluster_auto'] else (', '.join(t['cluster']) or '—')} |")
    if not largas:
        md.append("| — | | | | | | | |")
    outras = [t for t in tabs if not t["fora"]]
    if outras:
        md += ["", f"As outras {len(outras)} tabela(s) cabem na janela ou não se aplicam (view, metric view, formato que "
               "não é Delta)."]
    if uso:
        md += ["", "## Uso medido", "",
               "| Tabela | Consultas que filtram fora da janela | Poda nelas | p95 nelas (s) | Demais consultas | Poda nas demais |",
               "|---|---:|---:|---:|---:|---:|"]
        for tab, x in sorted(uso["tabelas"].items()):
            ff, de = x["consultas"].get("filtra_fora") or {}, x["consultas"].get("demais") or {}
            p95 = round(ff["p95_ms"] / 1000, 2) if ff.get("p95_ms") is not None else "—"
            md.append(f"| `{tab}` | {ff.get('consultas', 0)} | {poda_pct(ff) if poda_pct(ff) is not None else '—'} | {p95} | "
                      f"{de.get('consultas', 0)} | {poda_pct(de) if poda_pct(de) is not None else '—'} |")
        md += ["", "Colunas fora da janela mais usadas (pontuação: filtro e junção 4, agrupamento 2, menção 1):", "",
               "| Tabela | Coluna | Posição | Filtro | Junção | Agrupamento | Menções | Pontuação |",
               "|---|---|---:|---:|---:|---:|---:|---:|"]
        top = []
        for t in largas:
            cu = uso["tabelas"].get(t["tabela"].lower(), {}).get("colunas", {})
            for c in t["fora"]:
                x = cu.get(c["nome"].lower())
                if x:
                    top.append((pontuacao(x), t["tabela"], c, x))
        for p, tab, c, x in sorted(top, key=lambda z: -z[0])[:15]:
            md.append(f"| `{tab}` | `{c['nome']}` | {c['posicao'] + 1}ª | {x['filtro']} | {x['juncao']} | {x['agrupamento']} | "
                      f"{x['consultas']} | {p} |")
        if not top:
            md.append("| — | nenhuma coluna fora da janela apareceu nas consultas | | | | | | |")
    if recs:
        md += ["", "## Recomendações", "",
               "Para o dono de cada tabela decidir: a origem é só leitura para este projeto (R1). O SQL com os nomes fica "
               "em `recomendacoes.sql`, na pasta de trabalho (`specs/.local/tuning/<apelido>/` numa base real).", "",
               "| Prioridade | Tabela | Regra | Ação | Colunas |", "|---|---|---|---|---|"]
        for r in recs["recomendacoes"]:
            md.append(f"| {r['prioridade']} | `{r['tabela']}` | {r['regra']} {REGRAS[r['regra']]} | {r['acao']} | "
                      f"{', '.join(f'`{c}`' for c in r['colunas'][:6])}{' …' if len(r['colunas']) > 6 else ''} |")
        if not recs["recomendacoes"]:
            md.append("| — | nenhuma | | | |")
    md += ["", "## Limites", "",
           "- O uso é lido do texto das consultas (`system.query.history`: warehouses SQL e serverless; notebooks em "
           "cluster clássico ficam de fora). É heurística: coluna de nome comum a duas tabelas da mesma consulta conta "
           "para as duas, e o nome da tabela precisa vir com o schema (`schema.tabela`); só o nome solto não conta.",
           "- Arquivos lidos e podados são os da consulta inteira, não só da tabela.",
           "- Struct antes da 32ª coluna: a documentação não diz se cada campo conta como coluna (a confirmar).",
           "- Estatística em mais colunas deixa a escrita um pouco mais cara; a lista sugerida é a conservadora (mantém "
           "o que já tinha estatística e acrescenta as usadas).",
           "- Mudar a propriedade não recalcula os arquivos antigos: o SQL sugerido traz o `ANALYZE ... COMPUTE DELTA "
           "STATISTICS`, que gasta cota."]
    return "\n".join(md) + "\n"


# ---------------------------------------------------------------------------------------------- publicar (UC)
def tags_tabela():
    from ontologia import DOMINIO_PADRAO, RESPONSAVEL   # mesma fonte das tags governadas do projeto
    return {"domain": DOMINIO_PADRAO, "data_owner": RESPONSAVEL, "subject_area": "qualidade"}


TABELAS_UC = {
    "tabelas": ("Tabelas largas: janela de estatística do Delta, colunas fora dela e poda das consultas, por coleta (P47).",
                "coleta DATE, base STRING, tabela STRING, tipo STRING, regime STRING, colunas INT, janela INT, colunas_fora INT, "
                "chaves_fora STRING, otimizacao_preditiva STRING, consultas BIGINT, consultas_filtra_fora BIGINT, "
                "poda_filtra_fora_pct DOUBLE, poda_demais_pct DOUBLE, p95_filtra_fora_s DOUBLE, fora_usadas INT"),
    "colunas": ("Colunas das tabelas largas: posição, se tem estatística e uso em filtro, junção e agrupamento, por coleta (P47).",
                "coleta DATE, base STRING, tabela STRING, coluna STRING, posicao INT, na_janela BOOLEAN, tipo STRING, "
                "consultas BIGINT, filtro BIGINT, juncao BIGINT, agrupamento BIGINT, pontuacao BIGINT"),
    "recomendacoes": ("Recomendações de tuning por tabela, para o dono decidir (P47). O SQL sugerido fica no repositório ou na pasta local.",
                      "coleta DATE, base STRING, tabela STRING, regra STRING, prioridade STRING, acao STRING, motivo STRING, colunas STRING"),
    # gravada por último: a coleta só conta como publicada quando as 3 tabelas acima já a têm (N68)
    "publicacoes": ("Coletas publicadas por inteiro, com as linhas gravadas em cada tabela. O painel só mostra a última coleta "
                    "daqui cujas contagens batem com as 3 tabelas (N68, P47).",
                    "coleta DATE, base STRING, tabelas INT, colunas INT, recomendacoes INT"),
}

# descrição de cada coluna das tabelas de TABELAS_UC (regra DOC03 da conformidade): gravada por publicar e por descrever
_COMUNS = {
    "coleta": "Dia da coleta do inventário e do uso (a publicação troca as linhas da mesma coleta e base).",
    "base": "Base analisada: ensaio (domínio sintético pos_venda) ou o apelido da base registrado fora do Git (R10).",
    "tabela": "Tabela analisada (catalogo.schema.tabela).",
}
DESCRICOES_UC = {
    "tabelas": {**_COMUNS,
                "tipo": "Tipo do objeto no Unity Catalog (MANAGED, EXTERNAL, STREAMING_TABLE ou MATERIALIZED_VIEW).",
                "regime": "Regime da estatística do Delta: fixa (primeiras N colunas), po (fixa com otimização preditiva), lista (delta.dataSkippingStatsColumns), todas ou nao_se_aplica.",
                "colunas": "Total de colunas da tabela.",
                "janela": "Quantas colunas têm estatística por arquivo (mínimo, máximo e nulos): a janela do data skipping.",
                "colunas_fora": "Colunas fora da janela de estatística: filtro nelas não poda arquivo.",
                "chaves_fora": "Chaves de clustering fora da janela de estatística, separadas por vírgula (vazio quando nenhuma).",
                "otimizacao_preditiva": "Estado efetivo da otimização preditiva da tabela (ENABLE ou DISABLE).",
                "consultas": "Consultas que leram a tabela na janela do histórico (vazio sem uso medido).",
                "consultas_filtra_fora": "Consultas que filtram ou juntam por coluna fora da janela (vazio sem uso medido).",
                "poda_filtra_fora_pct": "Percentual de arquivos podados nas consultas que filtram coluna fora da janela.",
                "poda_demais_pct": "Percentual de arquivos podados nas demais consultas da tabela.",
                "p95_filtra_fora_s": "Percentil 95 do tempo, em segundos, das consultas que filtram coluna fora da janela.",
                "fora_usadas": "Colunas fora da janela que aparecem em filtro ou junção (vazio sem uso medido)."},
    "colunas": {**_COMUNS,
                "coluna": "Nome da coluna (só as fora da janela e as usadas nas consultas).",
                "posicao": "Posição da coluna na tabela, a partir de 1.",
                "na_janela": "true quando a coluna tem estatística por arquivo (está na janela do data skipping).",
                "tipo": "Tipo de dado da coluna no Unity Catalog.",
                "consultas": "Consultas que citam a coluna na janela do histórico (vazio sem uso medido).",
                "filtro": "Consultas que usam a coluna em filtro (WHERE).",
                "juncao": "Consultas que usam a coluna em junção (JOIN).",
                "agrupamento": "Consultas que usam a coluna em agrupamento (GROUP BY).",
                "pontuacao": "Pontuação de uso: 4 por filtro, 4 por junção, 2 por agrupamento e 1 por consulta (PESOS)."},
    "recomendacoes": {**_COMUNS,
                      "regra": "Regra do tuning que gerou a recomendação (T0 a T7, descritas em tuning/README.md).",
                      "prioridade": "Prioridade da recomendação: alta, media ou baixa.",
                      "acao": "O que o dono da tabela deve fazer.",
                      "motivo": "Por que a recomendação existe, com os números medidos.",
                      "colunas": "Colunas envolvidas na recomendação, separadas por vírgula."},
    "publicacoes": {"coleta": _COMUNS["coleta"], "base": _COMUNS["base"],
                    "tabelas": "Linhas gravadas em tabelas para esta coleta e base.",
                    "colunas": "Linhas gravadas em colunas para esta coleta e base.",
                    "recomendacoes": "Linhas gravadas em recomendacoes para esta coleta e base."},
}


def sql_descricoes():
    """Só metadados: um ALTER TABLE ... ALTER COLUMN ... COMMENT por tabela (idempotente, não toca nos dados)."""
    fq = f"{CATALOGO}.{SCHEMA}"
    return [f"ALTER TABLE {fq}.{nome} ALTER COLUMN " + ", ".join(f"`{c}` COMMENT {lit(d)}" for c, d in DESCRICOES_UC[nome].items())
            for nome in TABELAS_UC]


def _v(x):
    if x is None:
        return "NULL"
    if isinstance(x, bool):
        return "true" if x else "false"
    if isinstance(x, (int, float)):
        return str(x)
    return lit(x)


def linhas_publicar(inv, uso, recs, coleta):
    base = inv["base"]
    tabs, cols = [], []
    for t in inv["tabelas"]:
        if not t["fora"]:
            continue
        u = (uso or {}).get("tabelas", {}).get(t["tabela"].lower(), {}) if uso else {}
        cu, cq = u.get("colunas", {}), u.get("consultas", {})
        ff, de = cq.get("filtra_fora") or {}, cq.get("demais") or {}
        usadas = sum(1 for c in t["fora"] if cu.get(c["nome"].lower(), {}).get("filtro", 0) + cu.get(c["nome"].lower(), {}).get("juncao", 0))
        tabs.append([coleta, base, t["tabela"], t["tipo"], t["regime"], t["colunas"], t["janela"], len(t["fora"]),
                     ", ".join(t["chaves_fora"]) or None, t["po"],
                     (ff.get("consultas", 0) + de.get("consultas", 0)) if uso else None, ff.get("consultas", 0) if uso else None,
                     poda_pct(ff), poda_pct(de), round(ff["p95_ms"] / 1000, 2) if ff.get("p95_ms") is not None else None,
                     usadas if uso else None])
        for c in t["todas_colunas"]:
            x = cu.get(c["nome"].lower())
            if c["na_janela"] and not x:
                continue          # só as colunas fora da janela e as usadas
            cols.append([coleta, base, t["tabela"], c["nome"], c["posicao"] + 1, c["na_janela"], c["tipo"],
                         *((x or {}).get(k, 0) if uso else None for k in ("consultas", "filtro", "juncao", "agrupamento")),
                         pontuacao(x) if uso else None])
    rs = [[coleta, base, r["tabela"], r["regra"], r["prioridade"], r["acao"], r["motivo"], ", ".join(r["colunas"])]
          for r in (recs or {}).get("recomendacoes", [])]
    return {"tabelas": tabs, "colunas": cols, "recomendacoes": rs,
            "publicacoes": [[coleta, base, len(tabs), len(cols), len(rs)]]}


def sql_publicar(inv, uso, recs, coleta):
    fq = f"{CATALOGO}.{SCHEMA}"
    tags = ", ".join(f"'{k}' = '{v}'" for k, v in tags_tabela().items())
    sqls = [f"CREATE SCHEMA IF NOT EXISTS {fq} COMMENT 'Tuning e performance das tabelas largas (P47): tuning/tuning.py publicar.'"]
    dados = linhas_publicar(inv, uso, recs, coleta)
    for nome, (comentario, colunas) in TABELAS_UC.items():
        sqls.append(f"CREATE TABLE IF NOT EXISTS {fq}.{nome} ({colunas}) COMMENT {lit(comentario)}")
        # uma escrita por tabela: o REPLACE WHERE troca as linhas da coleta num commit só do Delta. Com DELETE e INSERT
        # separados, uma falha entre os dois deixava a coleta sem linhas até a próxima publicação (N43, L102)
        mesma_coleta = f"coleta = DATE'{coleta}' AND base = {lit(inv['base'])}"
        if dados[nome]:
            valores = ",\n  ".join("(" + ", ".join(f"DATE'{v}'" if i == 0 else _v(v) for i, v in enumerate(l)) + ")" for l in dados[nome])
            sqls.append(f"INSERT INTO {fq}.{nome} REPLACE WHERE {mesma_coleta} VALUES\n  {valores}")
        else:
            sqls.append(f"DELETE FROM {fq}.{nome} WHERE {mesma_coleta}")
        sqls.append(f"ALTER TABLE {fq}.{nome} SET TAGS ({tags})")
    return sqls + sql_descricoes()


def cmd_publicar(args, rodar=None):
    rotulo, publica, local, mapa, _ = resolver_base(args)
    inv = ler_json(local, "inventario.json")
    uso, recs = ler_json(local, "uso.json", False), ler_json(local, "recomendacoes.json", False)
    coleta = (uso or inv)["gerado_em"]
    for s in sql_publicar(inv, uso, recs, coleta):
        try:
            estado, erro, _ = (rodar or sql_util.executar)(s)
        except sql_util.CotaEsgotada as e:
            print(f"cota do warehouse esgotada: {e}")
            sys.exit(2)
        if estado != "SUCCEEDED":
            sys.exit(f"falhou ({estado}): {s.splitlines()[0][:100]} -> {erro[:300]}")
    print(f"publicado em {CATALOGO}.{SCHEMA} (coleta {coleta}, base {rotulo})")


def cmd_descrever(_args, rodar=None):
    # só a descrição das colunas (DOC03), sem tocar nos dados: para tabelas publicadas antes das descrições
    for s in sql_descricoes():
        try:
            estado, erro, _ = (rodar or sql_util.executar)(s)
        except sql_util.CotaEsgotada as e:
            print(f"cota do warehouse esgotada: {e}")
            sys.exit(2)
        if estado != "SUCCEEDED":
            sys.exit(f"falhou ({estado}): {s[:100]} -> {erro[:300]}")
    print(f"descrições gravadas em {sum(len(d) for d in DESCRICOES_UC.values())} colunas de {CATALOGO}.{SCHEMA}")


# ------------------------------------------------------------------------------------------------ painel AI/BI
PAINEL = AQUI / "src" / "pos_venda_tuning.lvdash.json"
RECURSO = AQUI / "resources" / "tuning.yml"


def _campo(c):
    return {"name": c, "expression": f"`{c}`"}


def _pos(x, y, w, h):
    return {"x": x, "y": y, "width": w, "height": h}


def _frame(titulo, descricao=None):
    f = {"showTitle": True, "title": titulo}
    if descricao:
        f.update({"showDescription": True, "description": descricao})
    return f


def _texto(nome, linhas, p):
    return {"widget": {"name": nome, "multilineTextboxSpec": {"lines": linhas}}, "position": p}


def _contador(nome, ds, coluna, titulo, p, descricao=None):
    return {"widget": {"name": nome, "queries": [{"name": "main_query", "query": {"datasetName": ds, "fields": [_campo(coluna)],
                                                                                "disaggregated": True}}],
                       "spec": {"version": 2, "widgetType": "counter",
                                "encodings": {"value": {"fieldName": coluna, "displayName": titulo}}, "frame": _frame(titulo, descricao)}},
            "position": p}


def _tabela(nome, ds, colunas, titulo, p, descricao=None):
    enc = {"columns": [{"fieldName": c, "displayName": r} for c, r in colunas]}
    return {"widget": {"name": nome, "queries": [{"name": "main_query", "query": {"datasetName": ds, "fields": [_campo(c) for c, _ in colunas],
                                                                                "disaggregated": True}}],
                       "spec": {"version": 2, "widgetType": "table", "encodings": enc, "frame": _frame(titulo, descricao)}},
            "position": p}


def _barras(nome, ds, categoria, medida, titulo, p, rotulo_cat, rotulo_medida, descricao=None):
    fm = {"name": f"sum({medida})", "expression": f"SUM(`{medida}`)"}
    enc = {"x": {"fieldName": fm["name"], "scale": {"type": "quantitative"}, "displayName": rotulo_medida},
           "y": {"fieldName": categoria, "scale": {"type": "categorical", "sort": {"by": "x-reversed"}}, "displayName": rotulo_cat}}
    return {"widget": {"name": nome, "queries": [{"name": "main_query", "query": {"datasetName": ds, "fields": [_campo(categoria), fm],
                                                                                "disaggregated": False}}],
                       "spec": {"version": 3, "widgetType": "bar", "encodings": enc, "frame": _frame(titulo, descricao)}},
            "position": p}


def _linhas(nome, ds, x, y, cor, titulo, p, rx, ry, rc, descricao=None):
    fy = {"name": f"avg({y})", "expression": f"AVG(`{y}`)"}
    enc = {"x": {"fieldName": x, "scale": {"type": "temporal"}, "displayName": rx},
           "y": {"fieldName": fy["name"], "scale": {"type": "quantitative"}, "displayName": ry},
           "color": {"fieldName": cor, "scale": {"type": "categorical"}, "displayName": rc}}
    return {"widget": {"name": nome, "queries": [{"name": "main_query", "query": {"datasetName": ds, "fields": [_campo(x), fy, _campo(cor)],
                                                                                "disaggregated": False}}],
                       "spec": {"version": 3, "widgetType": "line", "encodings": enc, "frame": _frame(titulo, descricao)}},
            "position": p}


def _filtro(nome, coluna, datasets, titulo, p):
    qs = [{"name": f"f_{coluna}_{ds}", "query": {"datasetName": ds, "fields": [_campo(coluna)], "disaggregated": False}} for ds in datasets]
    enc = {"fields": [{"fieldName": coluna, "displayName": titulo, "queryName": q["name"]} for q in qs]}
    return {"widget": {"name": nome, "queries": qs,
                       "spec": {"version": 2, "widgetType": "filter-multi-select", "encodings": enc, "frame": _frame(titulo)}},
            "position": p}


# coleta publicada por inteiro (N68): está em publicacoes e as contagens batem com as 3 tabelas. Uma publicação que
# parou no meio (coleta nova só em tabelas, por exemplo) não muda o que o painel mostra: ele fica na coleta anterior.
# N75 (reavaliação de 08/12): a chave é o par coleta e base, não só a data. Com várias bases, a marca de uma base não
# libera as linhas de outra no mesmo dia, e cada base aparece na sua última coleta inteira.
# Sem subconsulta correlacionada: no warehouse, a correlacionada dentro da subconsulta escalar do resumo dá INTERNAL_ERROR
# no otimizador do Spark (08/12, L142). As contagens vêm agregadas e o LEFT JOIN com coalesce aceita a coleta com 0 linhas.
COMPLETAS = """(SELECT p.coleta, p.base FROM publicacoes p
  LEFT JOIN (SELECT coleta, base, count(*) AS n FROM tabelas GROUP BY coleta, base) a ON a.coleta = p.coleta AND a.base = p.base
  LEFT JOIN (SELECT coleta, base, count(*) AS n FROM colunas GROUP BY coleta, base) c ON c.coleta = p.coleta AND c.base = p.base
  LEFT JOIN (SELECT coleta, base, count(*) AS n FROM recomendacoes GROUP BY coleta, base) r ON r.coleta = p.coleta AND r.base = p.base
  WHERE p.tabelas = coalesce(a.n, 0) AND p.colunas = coalesce(c.n, 0) AND p.recomendacoes = coalesce(r.n, 0))"""
# última coleta inteira de cada base
ULTIMAS = "(SELECT max(u.coleta) AS coleta, u.base FROM " + COMPLETAS + " u GROUP BY u.base)"
# a coleta mais recente mostrada (para o teste)
COMPLETA = "(SELECT max(coleta) FROM " + ULTIMAS + " m)"
ULTIMA = "(coleta, base) IN (SELECT coleta, base FROM " + ULTIMAS.replace("{", "{{").replace("}", "}}") + " x)"
DATASETS = [
    ("ds_resumo", "Resumo da última coleta", f"""SELECT
  (SELECT count(*) FROM tabelas WHERE {ULTIMA.format(t='tabelas')}) AS tabelas_largas,
  (SELECT coalesce(sum(colunas_fora), 0) FROM tabelas WHERE {ULTIMA.format(t='tabelas')}) AS colunas_fora,
  (SELECT coalesce(sum(fora_usadas), 0) FROM tabelas WHERE {ULTIMA.format(t='tabelas')}) AS fora_usadas,
  (SELECT count(*) FROM recomendacoes WHERE {ULTIMA.format(t='recomendacoes')} AND prioridade = 'alta') AS recomendacoes_altas"""),
    ("ds_colunas", "Colunas fora da janela mais usadas", f"""SELECT concat(split(tabela, '[.]')[2], '.', coluna) AS coluna_tabela, tabela, coluna, posicao,
  filtro, juncao, agrupamento, consultas, pontuacao
FROM colunas
WHERE {ULTIMA.format(t='colunas')} AND NOT na_janela AND pontuacao > 0
ORDER BY pontuacao DESC
LIMIT 15"""),
    ("ds_recomendacoes", "Recomendações da última coleta", f"""SELECT prioridade, tabela, regra, acao, motivo, colunas
FROM recomendacoes
WHERE {ULTIMA.format(t='recomendacoes')}
ORDER BY CASE prioridade WHEN 'alta' THEN 0 WHEN 'media' THEN 1 WHEN 'baixa' THEN 2 WHEN 'a_medir' THEN 3 ELSE 4 END, tabela"""),
    ("ds_tabelas", "Tabelas largas na última coleta", f"""SELECT tabela, tipo, regime, colunas, janela, colunas_fora, chaves_fora, otimizacao_preditiva,
  consultas, consultas_filtra_fora, poda_filtra_fora_pct, poda_demais_pct, p95_filtra_fora_s
FROM tabelas
WHERE {ULTIMA.format(t='tabelas')}
ORDER BY colunas_fora DESC, tabela"""),
    ("ds_evolucao", "Poda das consultas que filtram coluna fora da janela, por coleta", """SELECT coleta, tabela, poda_filtra_fora_pct, p95_filtra_fora_s
FROM tabelas
WHERE poda_filtra_fora_pct IS NOT NULL AND (coleta, base) IN (SELECT coleta, base FROM """ + COMPLETAS + """ e)
ORDER BY coleta, tabela"""),
]


def painel():
    import marca as M
    linhas = lambda s: [l + "\n" for l in s.split("\n")]  # noqa: E731
    ds = [{"name": n, "displayName": d, "queryLines": linhas(s)} for n, d, s in DATASETS]
    L = [
        _texto("titulo", ["## Tuning e performance · colunas fora da janela de estatística"], _pos(0, 0, 12, 1)),
        _texto("subtitulo", [
            f"O Delta só guarda estatística das primeiras {JANELA} colunas (ou da lista em `delta.dataSkippingStatsColumns`). "
            "Filtro ou junção numa coluna fora dessa janela não poda arquivo. Fonte: `tuning/tuning.py` (inventário pela API do "
            "Unity Catalog, uso lido de `system.query.history`, só agregados). As recomendações são para o dono de cada tabela decidir."],
            _pos(0, 1, 12, 2)),
        _contador("k_largas", "ds_resumo", "tabelas_largas", "Tabelas com coluna fora da janela", _pos(0, 3, 3, 3)),
        _contador("k_fora", "ds_resumo", "colunas_fora", "Colunas fora da janela", _pos(3, 3, 3, 3)),
        _contador("k_usadas", "ds_resumo", "fora_usadas", "Fora da janela e usadas em filtro ou junção", _pos(6, 3, 3, 3),
                  "Colunas sem estatística que aparecem em WHERE, HAVING, QUALIFY, ON ou USING nas consultas da janela medida."),
        _contador("k_altas", "ds_resumo", "recomendacoes_altas", "Recomendações de prioridade alta", _pos(9, 3, 3, 3)),
        _filtro("f_tabela", "tabela", ["ds_colunas", "ds_recomendacoes", "ds_tabelas", "ds_evolucao"], "Tabela", _pos(0, 6, 12, 1)),
        _barras("g_colunas", "ds_colunas", "coluna_tabela", "pontuacao", "Colunas fora da janela mais usadas", _pos(0, 7, 6, 7),
                "Tabela.coluna", "Pontuação", "Filtro e junção valem 4, agrupamento 2 e menção 1. Só filtro e junção ganham com a poda."),
        _tabela("t_recomendacoes", "ds_recomendacoes", [("prioridade", "Prioridade"), ("tabela", "Tabela"), ("regra", "Regra"),
                                                         ("acao", "Ação"), ("colunas", "Colunas"), ("motivo", "Motivo")],
                "Recomendações", _pos(6, 7, 6, 7), "O SQL sugerido fica em recomendacoes.sql. A origem é só leitura: quem decide é o dono da tabela."),
        _tabela("t_tabelas", "ds_tabelas", [("tabela", "Tabela"), ("tipo", "Tipo"), ("regime", "Regime"), ("colunas", "Colunas"),
                                             ("janela", "Janela"), ("colunas_fora", "Fora"), ("chaves_fora", "Chaves sem estatística"),
                                             ("otimizacao_preditiva", "Otimização preditiva"), ("consultas", "Consultas"),
                                             ("consultas_filtra_fora", "Filtram fora"), ("poda_filtra_fora_pct", "Poda nelas (%)"),
                                             ("poda_demais_pct", "Poda nas demais (%)"), ("p95_filtra_fora_s", "p95 nelas (s)")],
                "Tabelas largas", _pos(0, 14, 12, 6),
                "Regime: fixa (primeiras N colunas), po (fixa, mas a otimização preditiva pode escolher colunas a mais), lista ou todas."),
        _linhas("g_evolucao", "ds_evolucao", "coleta", "poda_filtra_fora_pct", "tabela",
                "Poda nas consultas que filtram coluna fora da janela", _pos(0, 20, 12, 6), "Coleta", "Arquivos podados (%)", "Tabela",
                "Antes e depois do ajuste: cada coleta é uma rodada do comando uso. Arquivos lidos e podados são os da consulta inteira."),
    ]
    return {"datasets": ds,
            "pages": [{"name": "tuning", "displayName": "Tuning e performance", "pageType": "PAGE_TYPE_CANVAS",
                       "layoutVersion": "GRID_V1", "layout": L}],
            "uiSettings": {"theme": M.tema_aibi()}}


RECURSO_YML = """# Gerado por tuning/tuning.py painel: não edite à mão.
resources:
  dashboards:
    painel_tuning:
      display_name: "pos_venda · Tuning e performance"
      file_path: ../src/pos_venda_tuning.lvdash.json
      warehouse_id: ${var.warehouse_id}
      # as consultas usam nomes simples; catálogo e schema vêm daqui
      dataset_catalog: pos_venda
      dataset_schema: tuning
      embed_credentials: true
"""


def cmd_painel(_args=None):
    import paineis
    p = painel()
    achados = paineis.checar(p)
    PAINEL.parent.mkdir(parents=True, exist_ok=True)
    PAINEL.write_text(json.dumps(p, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    RECURSO.parent.mkdir(parents=True, exist_ok=True)
    RECURSO.write_text(RECURSO_YML, encoding="utf-8")
    nivel = {}
    for a in achados:
        nivel[a["nivel"]] = nivel.get(a["nivel"], 0) + 1
    print(f"painel escrito em {PAINEL.relative_to(RAIZ)}; P46: " + (", ".join(f"{k} {v}" for k, v in sorted(nivel.items())) or "sem achado"))
    for a in achados:
        print(f"  {a['nivel']} {a['codigo']} {a['onde']}: {a.get('detalhe', '')}")
    if any(a["nivel"] == "erro" for a in achados):
        sys.exit(1)


# ---------------------------------------------------------------------------------------------------- testes
def _tabela_teste(n=40, inicio=0, tipo="MANAGED", props=None, po="DISABLE", tipos=None):
    tipos = tipos or {}
    return {"full_name": "pos_venda.landing.larga", "table_type": tipo, "data_source_format": None if tipo in PIPELINE else "DELTA",
            "properties": props or {}, "effective_predictive_optimization_flag": {"value": po},
            "owner": "alguem", "created_by": "alguem",
            "columns": [{"name": f"c{i:02d}", "position": i + inicio, "type_name": tipos.get(i, "STRING")} for i in range(n)]}


def testar():
    casos = []
    ok = lambda nome, cond: casos.append((nome, bool(cond)))  # noqa: E731
    # inventário
    t = analisar_tabela(_tabela_teste())
    ok("40 colunas, janela 32: 8 fora, da 33ª à 40ª", t["regime"] == "fixa" and [c["posicao"] for c in t["fora"]] == list(range(32, 40)))
    ok("posição que começa em 1 é normalizada", [c["nome"] for c in analisar_tabela(_tabela_teste(inicio=1))["fora"]] == [f"c{i}" for i in range(32, 40)])
    ok("não guarda dono nem criador", "owner" not in json.dumps(t) and "alguem" not in json.dumps(t))
    t = analisar_tabela(_tabela_teste(po="ENABLE"))
    ok("gerenciada com otimização preditiva: regime po", t["regime"] == "po")
    t = analisar_tabela(_tabela_teste(po="ENABLE", props={"delta.dataSkippingNumIndexedCols": "35"}))
    ok("NumIndexedCols fixado: regime fixa com a janela da propriedade", t["regime"] == "fixa" and t["janela"] == 35 and len(t["fora"]) == 5)
    t = analisar_tabela(_tabela_teste(props={"delta.dataSkippingNumIndexedCols": "-1"}))
    ok("-1: todas as colunas, nada fora", t["regime"] == "todas" and not t["fora"])
    t = analisar_tabela(_tabela_teste(props={"delta.dataSkippingStatsColumns": "c00,c39"}))
    ok("lista própria: fora = o que não está na lista", t["regime"] == "lista" and len(t["fora"]) == 38 and "c39" not in {c["nome"] for c in t["fora"]})
    t = analisar_tabela(_tabela_teste(props={"clusteringColumns": '[["c35"],["c01"]]'}))
    ok("chave de clustering fora da janela", t["chaves_fora"] == ["c35"] and t["cluster"] == ["c35", "c01"])
    t = analisar_tabela(dict(_tabela_teste(), table_type="VIEW"))
    ok("view não se aplica", t["regime"] == "nao_se_aplica" and not t["fora"])
    t = analisar_tabela(_tabela_teste(tipos={3: "STRUCT"}))
    ok("struct antes da janela: aviso a confirmar", t["structs_antes"] == ["c03"] and t["avisos"])
    ok("streaming table é tabela de pipeline", analisar_tabela(_tabela_teste(tipo="STREAMING_TABLE"))["pipeline"])
    # texto das consultas
    c = classificar("SELECT a FROM s.t WHERE c35 = 1 -- c36 = 2\nAND x = 'c37'", "c35")
    ok("filtro no WHERE", c["filtro"] and c["mencao"] and not c["juncao"])
    ok("comentário não conta", not classificar("SELECT a FROM s.t -- WHERE c36 = 2\n", "c36")["mencao"])
    ok("literal não conta", not classificar("SELECT a FROM s.t WHERE x = 'c37'", "c37")["mencao"])
    ok("junção no ON", classificar("SELECT * FROM s.t a JOIN s.u b ON a.c35 = b.k WHERE b.z > 0", "c35")["juncao"])
    ok("junção no USING", classificar("SELECT * FROM s.t JOIN s.u USING (c35)", "c35")["juncao"])
    ok("coluna só no SELECT: menção, sem filtro", classificar("SELECT c35 FROM s.t WHERE x = 1 GROUP BY c35", "c35") ==
       {"mencao": True, "filtro": False, "juncao": False, "agrupamento": True})
    ok("nome parecido não conta", not classificar("SELECT c350 FROM s.t WHERE c350 = 1", "c35")["mencao"])
    ok("HAVING conta como filtro", classificar("SELECT k, sum(v) FROM s.t GROUP BY k HAVING max(c35) > 1", "c35")["filtro"])
    pt = padrao_tabela("pos_venda.landing.larga")
    ok("tabela com e sem catálogo, com crase", all(re.search(pt, limpar(s)) for s in
       ["select * from pos_venda.landing.larga", "select * from landing.larga where 1=1", "select * from `pos_venda`.`landing`.`larga`"]))
    ok("outro catálogo e nome parecido não contam", not any(re.search(pt, limpar(s)) for s in
       ["select * from outro.landing.larga", "select * from landing.larga_2", "select * from landing.larga2"]))
    # SQL do uso
    inv_t = analisar_tabela(_tabela_teste())
    s = sql_uso([inv_t], 30)
    sel = s.split("\n)\nSELECT", 1)[1] if "\n)\nSELECT" in s else s[s.rindex("SELECT 'coluna'"):]
    ok("SQL do uso devolve só agregados", "statement_text" not in sel and "executed_by" not in s and "count_if(filtro)" in sel)
    ok("SQL do uso: 30 dias e só consultas terminadas", "INTERVAL 30 DAYS" in s and "execution_status = 'FINISHED'" in s)
    ok("literal SQL escapa barra e aspas", lit("a\\b'c") == "'a\\\\b\\'c'")
    # uso e recomendações
    linhas = [{"nivel": "coluna", "tabela": "pos_venda.landing.larga", "chave": "c35", "consultas": "9", "filtro": "7", "juncao": "0",
               "agrupamento": "1", "arquivos_lidos": None, "arquivos_podados": None, "bytes_lidos": None, "p50_ms": None, "p95_ms": None},
              {"nivel": "coluna", "tabela": "pos_venda.landing.larga", "chave": "c01", "consultas": "3", "filtro": "3", "juncao": "0",
               "agrupamento": "0", "arquivos_lidos": None, "arquivos_podados": None, "bytes_lidos": None, "p50_ms": None, "p95_ms": None},
              {"nivel": "tabela", "tabela": "pos_venda.landing.larga", "chave": "filtra_fora", "consultas": "7", "filtro": None,
               "juncao": None, "agrupamento": None, "arquivos_lidos": "90", "arquivos_podados": "10", "bytes_lidos": "1000",
               "p50_ms": "800.0", "p95_ms": "2000.0"}]
    uso = montar_uso(linhas, 30, "2026-12-03")
    ok("uso montado com a poda", poda_pct(uso["tabelas"]["pos_venda.landing.larga"]["consultas"]["filtra_fora"]) == 10.0)
    inv = {"base": "pos_venda", "gerado_em": "2026-12-03", "alvos": ["pos_venda.landing"], "janela_padrao": 32, "tabelas": [inv_t]}
    recs = recomendar(inv, uso)
    t1 = [r for r in recs if r["regra"] == "T1"]
    ok("T1 alta com a lista conservadora e o ANALYZE", t1 and t1[0]["prioridade"] == "alta" and t1[0]["colunas"] == ["c35"]
       and "'c00,c01," in t1[0]["sql"][0] and "c31,c35')" in t1[0]["sql"][0] and "ANALYZE" in t1[0]["sql"][-1])
    ok("T4 clustering pelas colunas mais filtradas", any(r["regra"] == "T4" and r["colunas"][0] == "c35" for r in recs))
    ok("T5 reordenar quando a cauda da janela não é usada", any(r["regra"] == "T5" for r in recs))
    ok("sem uso medido: T0 a medir com candidatas pelo nome", [r["regra"] for r in recomendar(
        {**inv, "tabelas": [analisar_tabela(dict(_tabela_teste(), columns=_tabela_teste()["columns"][:33] + [
            {"name": "data_pagamento", "position": 33, "type_name": "DATE"}]))]}, None)] == ["T0"])
    inv_po = {**inv, "tabelas": [analisar_tabela(_tabela_teste(po="ENABLE"))]}
    ok("otimização preditiva: T2 com a conferência do histórico", any(r["regra"] == "T2" and "DATA_SKIPPING_COLUMN_SELECTION" in r["sql"][0]
                                                                     for r in recomendar(inv_po, uso)))
    inv_pl = {**inv, "tabelas": [analisar_tabela(_tabela_teste(tipo="STREAMING_TABLE"))]}
    rp = recomendar(inv_pl, uso)
    ok("tabela de pipeline: T6 no código, sem ALTER", any(r["regra"] == "T6" for r in rp) and not any("ALTER TABLE" in s for r in rp for s in r["sql"]))
    inv_ch = {**inv, "tabelas": [analisar_tabela(_tabela_teste(props={"clusteringColumns": '[["c36"]]'}))]}
    ok("chave fora da janela: T3 alta", any(r["regra"] == "T3" and r["prioridade"] == "alta" for r in recomendar(inv_ch, None)))
    # comparar
    depois = json.loads(json.dumps(uso))
    depois["tabelas"]["pos_venda.landing.larga"]["consultas"]["filtra_fora"].update(arquivos_lidos=20, arquivos_podados=80, p95_ms=500.0)
    cmp_ = comparar(uso, depois)
    ok("comparar: ganho de poda e p95", cmp_[0]["poda_ganho_pp"] == 70.0 and cmp_[0]["p95_antes_s"] == 2.0 and cmp_[0]["p95_depois_s"] == 0.5)
    # publicar
    sqls = sql_publicar(inv, uso, {"recomendacoes": recs}, "2026-12-03")
    ok("publicar: idempotente por coleta, com tags", any(x.startswith("INSERT INTO pos_venda.tuning.tabelas REPLACE WHERE coleta = DATE'2026-12-03'") for x in sqls)
       and sum("SET TAGS" in x for x in sqls) == len(TABELAS_UC) == 4 and not any("CREATE OR REPLACE" in x for x in sqls))
    ok("publicar: uma escrita por tabela, sem DELETE antes do INSERT (N43)",
       all(sum(x.startswith((f"INSERT INTO pos_venda.tuning.{n} ", f"DELETE FROM pos_venda.tuning.{n} ")) for x in sqls) == 1
           for n in TABELAS_UC) and not any(x.startswith("DELETE") for x in sqls))
    ok("publicar e descrever: toda coluna de TABELAS_UC tem descrição (DOC03)",
       all([c.split()[0] for c in TABELAS_UC[n][1].split(", ")] == list(DESCRICOES_UC[n]) for n in TABELAS_UC)
       and sum(x.startswith("ALTER TABLE pos_venda.tuning.") and " ALTER COLUMN " in x for x in sqls) == len(TABELAS_UC))
    # N43 (reavaliação de 04/12): republicar a mesma coleta e falhar em qualquer instrução nunca deixa a coleta sem
    # linhas. O SQLite faz o papel do Delta: cada instrução é um commit, e o REPLACE WHERE vira apagar e inserir na
    # mesma transação
    import re as _re
    import sqlite3

    def banco_simulado():
        con = sqlite3.connect(":memory:", isolation_level=None)

        def rodar(s, falhar=False):
            if falhar:
                return "FAILED", "falha simulada", []
            if s.startswith(("CREATE SCHEMA ", "ALTER TABLE ")):
                return "SUCCEEDED", "", []
            s = s.replace("pos_venda.tuning.", "").replace("DATE'", "'").replace("\\'", "''")
            if s.startswith("CREATE TABLE "):
                s = s.split(") COMMENT ", 1)[0] + ")"
            r = _re.match(r"INSERT INTO (\w+) REPLACE WHERE (.+?) VALUES\n(.*)", s, _re.S)
            con.execute("BEGIN")
            if r:
                con.execute(f"DELETE FROM {r[1]} WHERE {r[2]}")
                con.execute(f"INSERT INTO {r[1]} VALUES {r[3]}")
            else:
                con.execute(s)
            con.execute("COMMIT")
            return "SUCCEEDED", "", []
        return con, rodar

    def contagens(con):
        return tuple(con.execute(f"SELECT COUNT(*) FROM {n}").fetchone()[0] for n in TABELAS_UC)

    resultados = []
    for k in range(len(sqls)):
        con, rodar = banco_simulado()
        for s in sqls:
            rodar(s)
        inicial = contagens(con)
        for i, s in enumerate(sqls):          # a republicação para na primeira falha, como o cmd_publicar
            if rodar(s, falhar=i == k)[0] != "SUCCEEDED":
                break
        resultados.append(contagens(con) == inicial and all(inicial))
        con.close()
    ok(f"publicar: falha em qualquer das {len(sqls)} instruções da republicação não esvazia a coleta (N43)", all(resultados))
    ok("painel: a coleta inteira sai sem subconsulta correlacionada (INTERNAL_ERROR no warehouse, L142)",
       not re.search(r"\(SELECT count\(\*\) FROM \w+ \w+ WHERE \w+\.coleta = p\.coleta", COMPLETA))
    # N68: coleta nova que para no meio (falha em qualquer instrução, inclusive na tabela de colunas): o painel continua
    # inteiro na coleta anterior; só a publicação que chega ao fim troca a coleta mostrada
    nova = sql_publicar(inv, uso, {"recomendacoes": recs[:1]}, "2026-12-04")
    consultas = {n: q for n, _, q in DATASETS if n in ("ds_resumo", "ds_tabelas", "ds_recomendacoes")}

    def visto(con):
        coleta = con.execute("SELECT " + COMPLETA).fetchone()[0]
        return coleta, tuple(tuple(con.execute(q).fetchall()) for q in consultas.values())

    vistos, colunas_falhou = [], False
    for k in range(len(nova) + 1):
        con, rodar = banco_simulado()
        for s in sqls:
            rodar(s)
        antes = visto(con)
        parou = False
        for i, s in enumerate(nova):
            if rodar(s, falhar=i == k)[0] != "SUCCEEDED":
                parou = True
                colunas_falhou |= s.startswith("INSERT INTO pos_venda.tuning.colunas ")
                break
        depois = visto(con)
        marcou = any(x.startswith("INSERT INTO pos_venda.tuning.publicacoes ") for x in nova[:k])
        if parou and not marcou:
            vistos.append(depois == antes and antes[0] == "2026-12-03")
        else:   # chegou à marca (só faltaram tags ou descrições, que não mudam dado): a coleta nova aparece inteira
            vistos.append(depois[0] == "2026-12-04" and depois != antes)
        con.close()
    ok(f"painel: coleta nova que para em qualquer das {len(nova)} instruções (colunas incluída) fica na coleta anterior "
       "inteira; a que termina troca (N68)", all(vistos) and colunas_falhou and antes[1][0][0][0] > 0)
    # N75 (reavaliação de 08/12): várias bases no mesmo banco; a chave da coleta inteira é o par coleta e base
    mb = sqlite3.connect(":memory:")
    mb.executescript("""
        CREATE TABLE publicacoes(coleta, base, tabelas, colunas, recomendacoes);
        CREATE TABLE tabelas(coleta, base, colunas_fora, fora_usadas, poda_filtra_fora_pct, tabela, p95_filtra_fora_s);
        CREATE TABLE colunas(coleta, base);
        CREATE TABLE recomendacoes(coleta, base, prioridade);
        INSERT INTO publicacoes VALUES ('2026-12-08', 'a', 1, 1, 1), ('2026-12-01', 'b', 1, 0, 0);
        INSERT INTO tabelas VALUES ('2026-12-08', 'a', 20, 3, 50, 't1', 1), ('2026-12-01', 'b', 5, 1, 40, 't2', 1);
        INSERT INTO colunas VALUES ('2026-12-08', 'a');
        INSERT INTO recomendacoes VALUES ('2026-12-08', 'a', 'alta');""")
    q_res = next(q for n, _, q in DATASETS if n == "ds_resumo")
    q_evo = next(q for n, _, q in DATASETS if n == "ds_evolucao")
    controle = mb.execute(q_res).fetchone()
    mb.execute("INSERT INTO tabelas VALUES ('2026-12-08', 'b', 90, 9, 10, 't3', 1)")   # b começa a coleta nova e para
    parcial = mb.execute(q_res).fetchone()
    evo = mb.execute(q_evo).fetchall()
    mb.close()
    ok("painel: com várias bases, cada uma aparece na sua última coleta inteira e a coleta parcial de outra base no mesmo "
       "dia não entra no resumo nem na evolução (N75)", controle == (2, 25, 4, 1) and parcial == controle
       and sorted(r[1] for r in evo) == ["t1", "t2"])
    # relatório e painel
    md = relatorio(inv, uso, {"recomendacoes": recs})
    ok("relatório com as seções", all(x in md for x in ("## Resumo", "## Uso medido", "## Recomendações", "## Limites")))
    ok("relatório anonimizado pelo mapa", "origem_a" in apelidos.anonimizar(md, {"origem_a": ["pos_venda.landing.larga"]})
       and "landing.larga" not in apelidos.anonimizar(md, {"origem_a": ["pos_venda.landing.larga", "landing.larga"]}))
    import paineis
    achados = paineis.checar(painel())
    ok("painel passa no P46 sem erro nem aviso", not [a for a in achados if a["nivel"] in ("erro", "aviso")])
    falhas = sum(not v for _, v in casos)
    for nome, v in casos:
        print(f"{'ok   ' if v else 'FALHA'} {nome}")
    print(f"{len(casos) - falhas}/{len(casos)} testes passaram")
    if falhas:
        sys.exit(1)


# ------------------------------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def base(p):
        p.add_argument("--ensaio", action="store_true", help="domínio sintético deste projeto (pos_venda)")
        p.add_argument("--base", help="apelido registrado em specs/.local/origens.yml")
        p.add_argument("--saida", help="pasta do relatório público (padrão: tuning/pos_venda ou specs/<apelido>)")
    p = sub.add_parser("inventario")
    p.add_argument("alvos", nargs="*")
    base(p)
    p = sub.add_parser("uso")
    p.add_argument("--dias", type=int, default=DIAS)
    p.add_argument("--executar", action="store_true", help="roda no warehouse (gasta cota)")
    base(p)
    base(sub.add_parser("recomendar"))
    p = sub.add_parser("comparar")
    p.add_argument("antes")
    p.add_argument("depois")
    base(p)
    base(sub.add_parser("publicar"))
    sub.add_parser("descrever")
    sub.add_parser("painel")
    sub.add_parser("testar")
    args = ap.parse_args()
    {"inventario": cmd_inventario, "uso": cmd_uso, "recomendar": cmd_recomendar, "comparar": cmd_comparar,
     "publicar": cmd_publicar, "descrever": cmd_descrever, "painel": cmd_painel, "testar": lambda _a: testar()}[args.cmd](args)


if __name__ == "__main__":
    main()

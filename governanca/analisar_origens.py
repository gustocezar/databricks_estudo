"""Análise física das bases de origem e das tabelas do medalhão: o que melhorar no layout (só leitura).

Para cada tabela (views ficam de fora): tamanho, arquivos e tamanho médio, partição, clustering, colunas com
estatística de data skipping, otimização preditiva e leituras nos últimos 30 dias. Daí saem as recomendações:

  CLUSTER     tabela grande (1 GB ou mais) sem liquid clustering: CLUSTER BY AUTO (a otimização preditiva escolhe as
              chaves pelo uso) ou CLUSTER BY nas colunas de filtro, em geral a data e a chave principal
  PARTICAO    tabela particionada abaixo de 1 TB: a Databricks recomenda trocar partição por liquid clustering
  ARQUIVOS    muitos arquivos pequenos (média abaixo de 32 MB numa tabela de 64 MB ou mais): OPTIMIZE ou auto
              compaction, que a otimização preditiva faz sozinha quando está ligada
  SKIPPING    coluna de data ou de chave depois da 32ª: o Delta só guarda estatística das 32 primeiras colunas, e o
              filtro nela não pula arquivo; use delta.dataSkippingStatsColumns. Não vale quando a otimização preditiva
              já escolhe as colunas sozinha (operação DATA_SKIPPING_COLUMN_SELECTION nos últimos 30 dias)
  BROADCAST   dimensão (dim_, bridge_) de até 10 MB cabe no broadcast automático (spark.sql.autoBroadcastJoinThreshold);
              de 10 a 200 MB, vai com o hint /*+ BROADCAST(t) */ no join com a fato; acima, clustering na chave
  OTIMIZACAO  nenhuma operação da otimização preditiva em 30 dias numa tabela com escrita

Nada é aplicado. A base de origem é só leitura (R1 do spec); as recomendações dela vão para o dono. Nas tabelas que
o framework cria (bronze, silver e gold), elas entram no gerador do projeto.

O relatório passa pelos apelidos (governanca/apelidos.py): nome real de base de trabalho não entra no Git.

Uso:
  python3 governanca/analisar_origens.py analisar <catalogo.schema|catalogo.schema.tabela>... --saida <pasta>
"""
import concurrent.futures as cf
import datetime
import json
import pathlib
import re
import sys

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
import apelidos  # noqa: E402
from sql_util import CotaEsgotada, executar  # noqa: E402

MB = 1024 * 1024
LIMITE_BROADCAST_MB = 10          # spark.sql.autoBroadcastJoinThreshold padrão
LIMITE_HINT_MB = 200              # até aqui, a dimensão pequena do join pode ir com hint
MIN_CLUSTER_MB = 1024             # abaixo de 1 GB, liquid clustering ganha pouco
MAX_PARTICAO_MB = 1024 * 1024     # abaixo de 1 TB, a Databricks recomenda não particionar
ARQUIVO_PEQUENO_MB = 32
MIN_TAMANHO_ARQUIVOS_MB = 64
COLUNAS_COM_ESTATISTICA = 32      # delta.dataSkippingNumIndexedCols padrão
JANELA_DIAS = 30
TIPOS_TABELA = ("MANAGED", "EXTERNAL", "STREAMING_TABLE", "MATERIALIZED_VIEW")


def sql(s):
    estado, erro, linhas = executar(s)
    if estado != "SUCCEEDED":
        raise RuntimeError(f"{s[:80]}... -> {estado}: {erro[:200]}")
    return linhas


def lista(v):
    if v in (None, "", "null"):
        return []
    try:
        x = json.loads(v)
        return x if isinstance(x, list) else []
    except (TypeError, ValueError):
        return []


def tabelas_alvo(alvos):
    """[(catalogo, schema, tabela, tipo)] dos alvos: schema inteiro ou tabela."""
    saida = []
    for alvo in alvos:
        partes = alvo.split(".")
        if len(partes) not in (2, 3) or not all(re.fullmatch(r"[A-Za-z0-9_]+", p) for p in partes):
            sys.exit(f"alvo inválido: {alvo} (use catalogo.schema ou catalogo.schema.tabela)")
        filtro = f"table_schema = '{partes[1]}'" + (f" AND table_name = '{partes[2]}'" if len(partes) == 3 else "")
        for r in sql(f"SELECT table_name, table_type FROM {partes[0]}.information_schema.tables WHERE {filtro} ORDER BY 1"):
            if r["table_type"] in TIPOS_TABELA and not r["table_name"].startswith(("__", "event_log_")):
                saida.append((partes[0], partes[1], r["table_name"], r["table_type"]))
    return saida


def colunas(cat, sch, tab):
    return sql(f"""SELECT column_name, data_type, ordinal_position FROM {cat}.information_schema.columns
WHERE table_schema = '{sch}' AND table_name = '{tab}' ORDER BY ordinal_position""")


def detalhe(cat, sch, tab):
    estado, erro, linhas = executar(f"DESCRIBE DETAIL `{cat}`.`{sch}`.`{tab}`")
    return (linhas[0] if linhas else {}) if estado == "SUCCEEDED" else {"_erro": erro[:160]}


def otimizacao(cats_schemas):
    """{(cat, schema, tabela): {operação: n}} da otimização preditiva em 30 dias."""
    cond = " OR ".join(f"(catalog_name = '{c}' AND schema_name = '{s}')" for c, s in cats_schemas)
    estado, _, linhas = executar(f"""SELECT catalog_name, schema_name, table_name, operation_type, count(*) AS n
FROM system.storage.predictive_optimization_operations_history
WHERE ({cond}) AND start_time >= current_timestamp() - INTERVAL {JANELA_DIAS} DAYS GROUP BY ALL""")
    po = {}
    for r in linhas if estado == "SUCCEEDED" else []:
        po.setdefault((r["catalog_name"], r["schema_name"], r["table_name"]), {})[r["operation_type"]] = int(r["n"])
    return po, estado == "SUCCEEDED"


def leituras(nomes):
    estado, _, linhas = executar(f"""SELECT source_table_full_name AS t, count(*) AS n, count(DISTINCT entity_id) AS quem
FROM system.access.table_lineage WHERE event_date >= current_date() - {JANELA_DIAS}
  AND source_table_full_name IN ({', '.join(f"'{n}'" for n in nomes)}) GROUP BY 1""")
    if estado != "SUCCEEDED":
        return None          # falha de leitura é "não lida", nunca zero (L53)
    return {r["t"]: (int(r["n"]), int(r["quem"])) for r in linhas}


def recomendar(t):
    rec = []
    mb, arquivos = t["tamanho_mb"], t["arquivos"]
    if t["tipo"] in ("STREAMING_TABLE", "MATERIALIZED_VIEW"):
        nota = "gerida pelo pipeline: o layout se declara no código (CLUSTER BY na definição da tabela)"
    else:
        nota = ""
    if mb is not None and mb >= MIN_CLUSTER_MB and not t["clustering"]:
        chaves = ", ".join(t["candidatas_filtro"][:2]) or "a data e a chave principal"
        rec.append(("CLUSTER", f"{mb / 1024:.1f} GB sem liquid clustering: CLUSTER BY AUTO, ou CLUSTER BY ({chaves})"))
    if t["particao"] and (mb or 0) < MAX_PARTICAO_MB:
        rec.append(("PARTICAO", f"particionada por {', '.join(t['particao'])} com menos de 1 TB: trocar por liquid clustering"))
    if mb is not None and arquivos and mb >= MIN_TAMANHO_ARQUIVOS_MB and mb / arquivos < ARQUIVO_PEQUENO_MB:
        rec.append(("ARQUIVOS", f"{arquivos} arquivos de {mb / arquivos:.1f} MB em média: OPTIMIZE ou auto compaction"))
    # a otimização preditiva escolhe sozinha as colunas de estatística (DATA_SKIPPING_COLUMN_SELECTION): aí não há o que pedir
    auto_skipping = "DATA_SKIPPING_COLUMN_SELECTION" in t["otimizacao"]
    if t["fora_estatistica"] and not t["stats_columns"] and not auto_skipping:
        rec.append(("SKIPPING", f"{', '.join(t['fora_estatistica'][:4])} depois da 32ª coluna, sem estatística: se forem "
                                f"filtro ou junção, liste-as em delta.dataSkippingStatsColumns"))
    dimensao = t["tabela"].startswith(("dim_", "bridge_"))      # só dimensão é o lado pequeno de um join (P05)
    if dimensao and mb is not None and mb <= LIMITE_BROADCAST_MB:
        rec.append(("BROADCAST", f"{mb:.2f} MB: cabe no broadcast automático no join com a fato (até {LIMITE_BROADCAST_MB} MB)"))
    elif dimensao and mb is not None and mb <= LIMITE_HINT_MB:
        rec.append(("BROADCAST", f"dimensão de {mb:.0f} MB: no join com a fato, /*+ BROADCAST({t['tabela']}) */"))
    elif dimensao and mb is not None:
        rec.append(("BROADCAST", f"dimensão de {mb:.0f} MB, grande demais para broadcast: clustering na chave da junção"))
    if t["po_disponivel"] and not t["otimizacao"] and t["tipo"] in ("MANAGED", "EXTERNAL") and (mb or 0) >= MIN_TAMANHO_ARQUIVOS_MB:
        rec.append(("OTIMIZACAO", "nenhuma operação da otimização preditiva em 30 dias: conferir se está ligada no schema"))
    return rec, nota


def analisar(alvos, saida):
    alvos_t = tabelas_alvo(alvos)
    if not alvos_t:
        sys.exit("nenhuma tabela nos alvos")
    with cf.ThreadPoolExecutor(6) as ex:
        dets = list(ex.map(lambda x: detalhe(*x[:3]), alvos_t))
        cols = list(ex.map(lambda x: colunas(*x[:3]), alvos_t))
    po, po_ok = otimizacao(sorted({(c, s) for c, s, _, _ in alvos_t}))
    lidas = leituras([f"{c}.{s}.{t}" for c, s, t, _ in alvos_t])
    resultado = []
    for (cat, sch, tab, tipo), d, cs in zip(alvos_t, dets, cols):
        props = d.get("properties")
        props = json.loads(props) if isinstance(props, str) and props.startswith("{") else (props or {})
        n_idx = int(props.get("delta.dataSkippingNumIndexedCols", COLUNAS_COM_ESTATISTICA))
        filtro = [c["column_name"] for c in cs if c["data_type"].startswith(("DATE", "TIMESTAMP"))
                  or re.search(r"(_sk|_id)$", c["column_name"])]
        # ordinal_position começa em 0 ou em 1 conforme a página da documentação: conta a partir da menor posição (L127)
        base = min((int(c["ordinal_position"]) for c in cs), default=0)
        fora = [c["column_name"] for c in cs if int(c["ordinal_position"]) - base >= n_idx and c["column_name"] in filtro]
        tam = d.get("sizeInBytes")
        t = {"tabela_completa": f"{cat}.{sch}.{tab}", "schema": sch, "tabela": tab, "tipo": tipo,
             "tamanho_mb": round(int(tam) / MB, 2) if tam not in (None, "") else None,
             "arquivos": int(d["numFiles"]) if d.get("numFiles") not in (None, "") else None,
             "particao": lista(d.get("partitionColumns")), "clustering": lista(d.get("clusteringColumns")),
             "colunas": len(cs), "candidatas_filtro": filtro, "fora_estatistica": fora,
             "stats_columns": props.get("delta.dataSkippingStatsColumns"),
             "otimizacao": po.get((cat, sch, tab), {}), "po_disponivel": po_ok,
             "leituras_30d": None if lidas is None else lidas.get(f"{cat}.{sch}.{tab}", (0, 0))[0],
             "erro_detalhe": d.get("_erro")}
        t["recomendacoes"], t["nota"] = recomendar(t)
        resultado.append(t)
    escrever(resultado, saida, alvos)
    return resultado


def escrever(res, saida, alvos):
    saida = pathlib.Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    mapa = apelidos.carregar_mapa()
    hoje = datetime.date.today().strftime("%d/%m/%Y")
    cont = {}
    for t in res:
        for cod, _ in t["recomendacoes"]:
            cont[cod] = cont.get(cod, 0) + 1
    md = [f"# Análise física das origens · {hoje}", "",
          "> Gerado por `governanca/analisar_origens.py analisar` (só leitura). Não edite: rode de novo. As regras de cada",
          "> código estão no início do script. Nada foi aplicado: a base de origem é só leitura (R1 do spec), e as",
          "> recomendações dela vão para o dono.", "",
          f"**Alvos:** {', '.join(f'`{a}`' for a in alvos)} · **Tabelas:** {len(res)} · "
          f"**Recomendações:** {', '.join(f'{k} {v}' for k, v in sorted(cont.items())) or 'nenhuma'}", "",
          "| Tabela | Tipo | Tamanho | Arquivos | Média por arquivo | Partição | Clustering | Leituras (30 dias) | Recomendações |",
          "|---|---|---|---|---|---|---|---|---|"]
    for t in sorted(res, key=lambda x: (x["schema"], -(x["tamanho_mb"] or 0))):
        mb, arq = t["tamanho_mb"], t["arquivos"]
        tam = "—" if mb is None else (f"{mb / 1024:.2f} GB" if mb >= 1024 else f"{mb:.1f} MB")
        media = "—" if not (mb and arq) else f"{mb / arq:.1f} MB"
        md.append(f"| `{t['schema']}.{t['tabela']}` | {t['tipo'].lower()} | {tam} | {arq if arq is not None else '—'} | {media} | "
                  f"{', '.join(t['particao']) or '—'} | {', '.join(t['clustering']) or '—'} | {'não lida' if t['leituras_30d'] is None else t['leituras_30d']} | "
                  f"{', '.join(c for c, _ in t['recomendacoes']) or '—'} |")
    md += ["", "## Recomendações por tabela", ""]
    com = [t for t in res if t["recomendacoes"] or t["erro_detalhe"]]
    for t in com:
        md.append(f"- **`{t['schema']}.{t['tabela']}`**" + (f" ({t['nota']})" if t["nota"] else ""))
        for cod, txt in t["recomendacoes"]:
            md.append(f"  - {cod}: {txt}")
        if t["erro_detalhe"]:
            md.append(f"  - sem DESCRIBE DETAIL: {t['erro_detalhe']}")
    if not com:
        md.append("Nenhuma tabela pede mudança de layout.")
    md += ["", "## Como ler", "",
           "- **Tamanho e arquivos** vêm do `DESCRIBE DETAIL`; **leituras** de `system.access.table_lineage`; a otimização",
           "  preditiva de `system.storage.predictive_optimization_operations_history`.",
           "- **Otimização preditiva:** quando ela já faz `DATA_SKIPPING_COLUMN_SELECTION` numa tabela, a recomendação",
           "  SKIPPING não aparece: a plataforma escolhe as colunas de estatística sozinha.",
           "- **Leituras \"não lida\"** quer dizer que a consulta de linhagem falhou, não que ninguém leu (L53).",
           "- **Candidatas a filtro** são as colunas de data e as que terminam em `_id` ou `_sk`. É uma heurística: a",
           "  escolha final das chaves de clustering é do dono da tabela, ou do `CLUSTER BY AUTO`."]
    texto = apelidos.anonimizar("\n".join(md) + "\n", mapa)
    (saida / "ANALISE_ORIGENS.md").write_text(texto, encoding="utf-8")
    js = apelidos.anonimizar(json.dumps(res, ensure_ascii=False, indent=1, default=str), mapa)
    (saida / "analise_origens.json").write_text(js + "\n", encoding="utf-8")
    print(f"{len(res)} tabelas; recomendações: {cont or 'nenhuma'}; escrito em {saida}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args or args[0] != "analisar" or "--saida" not in args:
        sys.exit(__doc__)
    i = args.index("--saida")
    pasta, alvos = args[i + 1], [a for a in args[1:i] + args[i + 2:]]
    try:
        analisar(alvos, pasta)
    except CotaEsgotada as e:
        sys.exit(f"warehouse indisponível (cota diária do Free Edition): {e}")

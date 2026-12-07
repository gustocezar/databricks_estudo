# Databricks notebook source
# GERADO por dominios/piloto_sinistros/gerar_qualidade.py: não edite. Adaptado de dqx_codigo/aplicar_dqx.py (trilha A):
# avalia as 2 bases de origem com as checagens de src/dqx/checks_<base>.yml e grava, no schema sinistros_dq,
# dqx_quarentena_<base> (linhas com erro), dq_metricas_regras (uma linha por execução, base e regra, mesmo com zero)
# e dqx_falhas_dia (uma linha por execução, base, dia do dado e regra: base da v_falhas_regras do catálogo, T4.8).
# Sem medalhão neste plano (P50): o DQX roda direto sobre a base bruta e a quarentena só marca, não barra.

# COMMAND ----------

# MAGIC %pip install databricks-labs-dqx==0.17.2 pyyaml

# COMMAND ----------

dbutils.library.restartPython()  # noqa: F821

# COMMAND ----------

import pathlib, re, uuid
from datetime import datetime, timezone

import yaml
from databricks.labs.dqx.engine import DQEngine
from databricks.sdk import WorkspaceClient
from pyspark.sql import functions as F

PARAMETROS = ['catalogo_piloto', 'origem_e', 'origem_f']
BASES = ['origem_e', 'origem_f']
DIAS = {'origem_e': 'data_aviso', 'origem_f': 'data_pagamento'}
dbutils.widgets.text("pasta_checks", "")  # noqa: F821
for p in PARAMETROS:
    dbutils.widgets.text(p, "")  # noqa: F821
valores = {p: dbutils.widgets.get(p).strip() for p in PARAMETROS}  # noqa: F821
faltam = [p for p, v in valores.items() if not re.fullmatch(r"[A-Za-z0-9_]+(\.[A-Za-z0-9_]+)*", v)]
if faltam:
    raise ValueError(f"parâmetros vazios ou inválidos: {faltam}")
DESTINO = valores["catalogo_piloto"] + ".sinistros_dq"
pasta = pathlib.Path(dbutils.widgets.get("pasta_checks"))  # noqa: F821
dq_engine = DQEngine(WorkspaceClient())
execucao, agora = str(uuid.uuid4()), datetime.now(timezone.utc)
metricas = []

# COMMAND ----------

for base in BASES:
    texto = (pasta / f"checks_{base}.yml").read_text(encoding="utf-8")
    for p, v in valores.items():
        texto = texto.replace("{" + p + "}", v)
    checks = yaml.safe_load(texto)
    validacao = DQEngine.validate_checks(checks)
    if validacao.has_errors:
        raise ValueError(f"{base}: checagens inválidas: {validacao.errors}")
    df = spark.table(valores[base])  # noqa: F821
    avaliado = dq_engine.apply_checks_by_metadata(df, checks)
    col_erro = next(c for c in ("_errors", "_error") if c in avaliado.columns)
    col_aviso = next(c for c in ("_warnings", "_warning") if c in avaliado.columns)
    tem_erro = F.coalesce(F.size(F.col(col_erro)), F.lit(0)) > 0
    avaliado.where(tem_erro).write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(f"{DESTINO}.dqx_quarentena_{base}")
    total = df.count()
    # falhas por dia do dado (T4.8): base da v_falhas_regras do catálogo, que decide a versão pela data do dado (P41)
    dia = F.expr(DIAS[base]).cast("date").alias("dia")
    nomes_r = F.explode(F.concat(F.coalesce(F.col(col_erro), F.array()), F.coalesce(F.col(col_aviso), F.array()))).alias("r")
    por_dia = avaliado.groupBy(dia).agg(F.count(F.lit(1)).alias("avaliadas"))
    falhas_dia = (avaliado.select(dia, nomes_r).select("dia", F.col("r.name").alias("regra"))
                  .groupBy("dia", "regra").agg(F.count(F.lit(1)).alias("reprovadas")))
    nomes = spark.createDataFrame([(n,) for n in sorted({c["name"] for c in checks})], "regra string")  # noqa: F821
    a, b = por_dia.crossJoin(nomes).alias("a"), falhas_dia.alias("b")
    (a.join(b, F.col("a.dia").eqNullSafe(F.col("b.dia")) & (F.col("a.regra") == F.col("b.regra")), "left")
      .select(F.lit(execucao).alias("execucao_id"), F.lit(agora).cast("timestamp").alias("executado_em"), F.lit(base).alias("base"),
              F.col("a.dia").alias("dia"), F.col("a.regra").alias("regra"), F.col("a.avaliadas").alias("avaliadas"),
              F.coalesce(F.col("b.reprovadas"), F.lit(0)).cast("bigint").alias("reprovadas"))
      .write.mode("append").saveAsTable(f"{DESTINO}.dqx_falhas_dia"))
    violacoes = (avaliado.select(F.explode(F.concat(F.coalesce(F.col(col_erro), F.array()), F.coalesce(F.col(col_aviso), F.array()))).alias("r"))
                 .select(F.col("r.name").alias("regra"), F.col("r.user_metadata").getItem("versao").alias("versao"))
                 .groupBy("regra", "versao").count().collect())
    contagem = {(r["regra"], r["versao"]): r["count"] for r in violacoes}
    for c in checks:
        md = c.get("user_metadata") or {}
        avaliadas = df.where(c["filter"]).count() if c.get("filter") else total
        reprovadas = contagem.get((c["name"], md.get("versao")), 0)
        metricas.append((execucao, agora, base, c["name"], c.get("criticality", "error"), md.get("dimensao"), md.get("versao"),
                         avaliadas, reprovadas, reprovadas / avaliadas if avaliadas else None))
    print(f"{base}: {total} linhas, {len(checks)} checagens")

# COMMAND ----------

esquema = ("execucao_id string, executado_em timestamp, base string, regra string, criticidade string, dimensao string, "
           "versao string, linhas_avaliadas bigint, reprovadas bigint, taxa double")
spark.createDataFrame(metricas, esquema).write.mode("append").saveAsTable(f"{DESTINO}.dq_metricas_regras")  # noqa: F821
COMENTARIOS = {
    "execucao_id": "Identificador da execução do DQX como código; agrupa as métricas da mesma rodada",
    "executado_em": "Quando a execução aplicou as checagens (UTC)",
    "base": "Apelido da base avaliada (origem_e e origem_f); o nome real não entra aqui (R10)",
    "regra": "Nome estável da regra (P09)",
    "criticidade": "error reprova a linha (vai para a quarentena do DQX); warn só marca",
    "dimensao": "Dimensão de qualidade da regra no catálogo (unicidade, completude, validade, consistencia, tempestividade)",
    "versao": "Versão da regra no catálogo (P41)",
    "linhas_avaliadas": "Linhas avaliadas nesta execução (as da vigência da versão)",
    "reprovadas": "Linhas que reprovaram a regra; zero aparece para mostrar que foi checada. Na unicidade, todas as linhas do grupo repetido",
    "taxa": "Reprovadas / avaliadas, entre 0 e 1 (o painel mostra 1 - taxa como o percentual que atende)",
}
alvo = f"{DESTINO}.dq_metricas_regras"
spark.sql(f"COMMENT ON TABLE {alvo} IS 'Piloto de sinistros (P50): histórico do DQX como código (trilha A), uma linha por execução, base e regra. Base do painel de qualidade por regra (T4A.4) e do plano de ação.'")  # noqa: F821
for col, txt in COMENTARIOS.items():
    spark.sql(f"ALTER TABLE {alvo} ALTER COLUMN {col} COMMENT '{txt}'")  # noqa: F821
COLUNAS_QUARENTENA = {'origem_e': {}, 'origem_f': {}}
TAGS_QUARENTENA = {}
for base in BASES:
    for col, txt in COLUNAS_QUARENTENA[base].items():   # T5.1: a tabela é recriada a cada execução e perde os comentários
        spark.sql(f"ALTER TABLE {DESTINO}.dqx_quarentena_{base} ALTER COLUMN {col} COMMENT '{txt}'")  # noqa: F821
    for col, tags in TAGS_QUARENTENA.get(base, {}).items():   # T5.2: e perde as tags de dado pessoal
        lista = ", ".join(f"'{k}' = '{v}'" for k, v in tags.items())
        spark.sql(f"ALTER TABLE {DESTINO}.dqx_quarentena_{base} ALTER COLUMN {col} SET TAGS ({lista})")  # noqa: F821
    if base in TAGS_QUARENTENA:
        spark.sql(f"ALTER TABLE {DESTINO}.dqx_quarentena_{base} SET TAGS ('contem_dado_pessoal' = 'sim')")  # noqa: F821
    spark.sql(f"COMMENT ON TABLE {DESTINO}.dqx_quarentena_{base} IS 'Piloto de sinistros (P50): linhas de {base} com ao menos um erro no DQX como código, com cada regra violada. Sem barreira neste plano: é a lista do que a regra de erro reprovou.'")  # noqa: F821
display(spark.table(alvo).where(F.col("execucao_id") == execucao).orderBy("base", "regra"))  # noqa: F821

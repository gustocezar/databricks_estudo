# Databricks notebook source
# GERADO por dominios/piloto_credito/gerar_medalhao.py: não edite. Adaptado de dqx_codigo/aplicar_dqx.py (trilha A):
# avalia as 4 bases de origem com as checagens de src/dqx/checks_<base>.yml e grava, no schema dq do piloto,
# dqx_quarentena_<base> (linhas com erro) e dq_metricas_regras (uma linha por execução, base e regra, mesmo com zero).
# A tabela de válidos do modelo não é gravada: a silver já é o dado apto (E3).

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

PARAMETROS = ['catalogo_piloto', 'origem_a', 'origem_b', 'origem_c', 'origem_d']
BASES = ['origem_a', 'origem_b', 'origem_c', 'origem_d']
dbutils.widgets.text("pasta_checks", "")  # noqa: F821
for p in PARAMETROS:
    dbutils.widgets.text(p, "")  # noqa: F821
valores = {p: dbutils.widgets.get(p).strip() for p in PARAMETROS}  # noqa: F821
faltam = [p for p, v in valores.items() if not re.fullmatch(r"[A-Za-z0-9_]+(\.[A-Za-z0-9_]+)*", v)]
if faltam:
    raise ValueError(f"parâmetros vazios ou inválidos: {faltam}")
DESTINO = valores["catalogo_piloto"] + ".dq"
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
    "base": "Apelido da base avaliada (origem_a a origem_d); o nome real não entra aqui (R10)",
    "regra": "Nome estável da regra (P09); nas regras de erro, é o mesmo motivo da dq.quarentena",
    "criticidade": "error barra a linha na silver; warn deixa entrar e marca",
    "dimensao": "Dimensão de qualidade da regra no catálogo (unicidade, completude, validade, consistencia, tempestividade)",
    "versao": "Versão da regra no catálogo (P41)",
    "linhas_avaliadas": "Linhas avaliadas nesta execução (as da vigência da versão)",
    "reprovadas": "Linhas que reprovaram a regra; zero aparece para mostrar que foi checada. Na unicidade, todas as linhas do grupo repetido",
    "taxa": "Reprovadas / avaliadas, entre 0 e 1 (o painel mostra 1 - taxa como o percentual que atende)",
}
alvo = f"{DESTINO}.dq_metricas_regras"
spark.sql(f"COMMENT ON TABLE {alvo} IS 'Piloto C08: histórico do DQX como código (trilha A), uma linha por execução, base e regra. Base do painel de qualidade por regra (T4A.4) e do plano de ação.'")  # noqa: F821
for col, txt in COMENTARIOS.items():
    spark.sql(f"ALTER TABLE {alvo} ALTER COLUMN {col} COMMENT '{txt}'")  # noqa: F821
for base in BASES:
    spark.sql(f"COMMENT ON TABLE {DESTINO}.dqx_quarentena_{base} IS 'Piloto C08: linhas de {base} com ao menos um erro no DQX como código, com cada regra violada. Deve bater com dq.quarentena (barreira).'")  # noqa: F821
display(spark.table(alvo).where(F.col("execucao_id") == execucao).orderBy("base", "regra"))  # noqa: F821

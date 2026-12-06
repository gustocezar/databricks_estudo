# Databricks notebook source
# GERADO por dominios/piloto_credito/gerar_medalhao.py: não edite. Adaptado de dqx_codigo/aplicar_dqx.py (trilha A):
# avalia as 4 bases de origem com as checagens de src/dqx/checks_<base>.yml e grava, no schema dq do piloto,
# dqx_quarentena_<base> (linhas com erro), dq_metricas_regras (uma linha por execução, base e regra, mesmo com zero)
# e dqx_falhas_dia (uma linha por execução, base, dia do dado e regra: base da v_falhas_regras do catálogo, T4.8).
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
DIAS = {'origem_a': 'data_cadastro', 'origem_b': 'data_contratacao', 'origem_c': 'data_base', 'origem_d': "coalesce(try_to_date(data_pagamento, 'dd/MM/yyyy'), try_to_date(data_pagamento, 'yyyy-MM-dd'))"}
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
COLUNAS_QUARENTENA = {'origem_a': {'cliente_id': 'Identificador do cliente na origem', 'cpf': 'CPF (dado pessoal); nulo é aviso cpf_nulo', 'nome': 'Nome (dado pessoal)', 'data_nascimento': 'Data de nascimento (dado pessoal)', 'uf': 'UF do cliente', 'renda_mensal': 'Renda mensal declarada, em BRL', 'data_cadastro': 'Data do cadastro', 'segmento': 'Segmento do cliente', '_errors': 'Regras de erro que a linha violou no DQX (nome, mensagem, versão no user_metadata)', '_warnings': 'Regras de aviso que a linha violou no DQX'}, 'origem_b': {'contrato_id': 'Identificador do contrato', 'cliente_id': 'Cliente do contrato; sem cadastro vira o membro não identificado na gold', 'produto': 'Produto de crédito', 'data_contratacao': 'Data da contratação', 'valor_contratado': 'Valor contratado, em BRL', 'taxa_mensal': 'Taxa de juros ao mês', 'prazo_meses': 'Prazo em meses', 'valor_parcela': 'Valor da parcela, em BRL', 'canal': 'Canal de venda', 'moeda': 'Moeda (só BRL passa na barreira)', '_errors': 'Regras de erro que a linha violou no DQX (nome, mensagem, versão no user_metadata)', '_warnings': 'Regras de aviso que a linha violou no DQX'}, 'origem_c': {'data_base': 'Data da foto', 'contrato_id': 'Contrato da parcela', 'numero_parcela': 'Número da parcela em aberto', 'data_vencimento': 'Vencimento da parcela', 'valor_principal': 'Principal em aberto, em BRL', 'valor_juros': 'Juros, em BRL', 'valor_multa': 'Multa, em BRL', 'valor_saldo_devedor': 'Saldo devedor = principal + juros + multa (semiaditivo: não some entre dias)', 'dias_atraso': 'Dias de atraso na data da foto', 'status': 'EM_DIA, ATRASADO ou RENEGOCIADO', '_errors': 'Regras de erro que a linha violou no DQX (nome, mensagem, versão no user_metadata)', '_warnings': 'Regras de aviso que a linha violou no DQX'}, 'origem_d': {'pagamento_id': 'Identificador do pagamento', 'contrato_id': 'Contrato pago', 'numero_parcela': 'Parcela paga', 'data_pagamento': 'Data do pagamento como texto da origem (dd/MM/yyyy ou yyyy-MM-dd)', 'valor_pago': 'Valor pago como vem da origem, em BRL; negativo no estorno', 'forma_pagamento': 'Forma de pagamento como vem da origem; ESTORNO marca o estorno', '_errors': 'Regras de erro que a linha violou no DQX (nome, mensagem, versão no user_metadata)', '_warnings': 'Regras de aviso que a linha violou no DQX'}}
TAGS_QUARENTENA = {'origem_a': {'cpf': {'class.br_cpf': '', 'dado_pessoal': 'identificacao'}, 'nome': {'class.name': '', 'dado_pessoal': 'identificacao'}, 'data_nascimento': {'class.date_of_birth': '', 'dado_pessoal': 'perfil'}, 'renda_mensal': {'class.compensation': '', 'dado_pessoal': 'perfil'}}}
for base in BASES:
    for col, txt in COLUNAS_QUARENTENA[base].items():   # T5.1: a tabela é recriada a cada execução e perde os comentários
        spark.sql(f"ALTER TABLE {DESTINO}.dqx_quarentena_{base} ALTER COLUMN {col} COMMENT '{txt}'")  # noqa: F821
    for col, tags in TAGS_QUARENTENA.get(base, {}).items():   # T5.2: e perde as tags de dado pessoal
        lista = ", ".join(f"'{k}' = '{v}'" for k, v in tags.items())
        spark.sql(f"ALTER TABLE {DESTINO}.dqx_quarentena_{base} ALTER COLUMN {col} SET TAGS ({lista})")  # noqa: F821
    if base in TAGS_QUARENTENA:
        spark.sql(f"ALTER TABLE {DESTINO}.dqx_quarentena_{base} SET TAGS ('contem_dado_pessoal' = 'sim')")  # noqa: F821
    spark.sql(f"COMMENT ON TABLE {DESTINO}.dqx_quarentena_{base} IS 'Piloto C08: linhas de {base} com ao menos um erro no DQX como código, com cada regra violada. Deve bater com dq.quarentena (barreira).'")  # noqa: F821
display(spark.table(alvo).where(F.col("execucao_id") == execucao).orderBy("base", "regra"))  # noqa: F821

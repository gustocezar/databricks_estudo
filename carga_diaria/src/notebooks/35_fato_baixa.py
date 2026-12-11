# Databricks notebook source
# MAGIC %md
# MAGIC # pos_venda · 35 · Gold · fato das baixas (transacional)
# MAGIC **Grão:** 1 linha por pendência paga (`PK = pendencia_id`), o primeiro evento BAIXA apto de cada pendência.
# MAGIC Medidas aditivas no tempo (valor pago, multa e juros na baixa), com as mesmas chaves substitutas da fato snapshot:
# MAGIC as atuais e as da versão de apólice e cliente vigente no dia da baixa (SCD2). É a fonte da entidade Pagamento da ontologia
# MAGIC e do valor recuperado (`mv_recuperacao`). Antes, a ontologia lia os eventos da silver direto, sem dimensões conformadas.
# MAGIC As chaves seguem as regras da fato snapshot: a faixa de atraso sai da função `pos_venda.regras.faixa_atraso` (a faixa
# MAGIC malformada do evento não passa), e forma ou motivo fora do cadastro ficam como chave órfã, sem RELY na FK.
# MAGIC Regrava a tabela inteira numa transação só (`INSERT OVERWRITE`): idempotente, e as constraints ficam.

# COMMAND ----------

import json

CAT = "pos_venda"
EV = f"{CAT}.silver.pendencia_evento"
FACT = f"{CAT}.gold.fact_baixa"
REGRAS = f"{CAT}.regras"   # a mesma faixa da fato snapshot (contrato: pos_venda/regras/features)

spark.sql(f"""
CREATE TABLE IF NOT EXISTS {FACT} (
  pendencia_id STRING NOT NULL COMMENT 'Pendencia paga (uma linha por pendencia)',
  numero_apolice STRING, numero_parcela INT,
  data_baixa_sk INT NOT NULL COMMENT 'Dia da baixa (yyyyMMdd)', data_vencimento_sk INT,
  cliente_sk BIGINT, cliente_versao_sk BIGINT, apolice_sk BIGINT, apolice_versao_sk BIGINT, produto_sk BIGINT, corretor_sk BIGINT,
  ponto_venda_sk BIGINT, periodicidade_sk BIGINT, forma_pagamento_sk BIGINT, motivo_pendencia_sk BIGINT, faixa_atraso_sk BIGINT,
  qtd_baixas INT, valor_parcela DECIMAL(14,2), valor_multa DECIMAL(14,2), valor_juros DECIMAL(14,2), valor_pago DECIMAL(14,2),
  dias_atraso_na_baixa INT,
  _carga_ts TIMESTAMP,
  CONSTRAINT pk_fact_baixa PRIMARY KEY (pendencia_id) RELY
)
CLUSTER BY (data_baixa_sk)
COMMENT 'Fato transacional das baixas: 1 linha por pendencia paga, com as mesmas chaves da fato snapshot (atuais e versoes SCD2 no dia da baixa). Medidas aditivas no tempo; fonte da entidade Pagamento e do valor recuperado.'
""")

def dsk(c):
    return f"CAST(date_format({c}, 'yyyyMMdd') AS INT)"

spark.sql(f"""
INSERT OVERWRITE TABLE {FACT}
WITH est AS (   -- ESTORNO desfaz a baixa (N88): conta so a baixa que veio depois do ultimo estorno da pendencia
  SELECT pendencia_id, max(data_extracao) AS ultimo_estorno FROM {EV} WHERE tipo_evento = 'ESTORNO' GROUP BY pendencia_id
),
b AS (
  SELECT e.* FROM {EV} e LEFT JOIN est ON est.pendencia_id = e.pendencia_id
  WHERE e.tipo_evento = 'BAIXA' AND (est.ultimo_estorno IS NULL OR e.data_extracao > est.ultimo_estorno)
  QUALIFY row_number() OVER (PARTITION BY e.pendencia_id ORDER BY e._silver_ts) = 1
)
SELECT
  b.pendencia_id, b.numero_apolice, CAST(b.numero_parcela AS INT),
  {dsk('b.data_baixa')}, {dsk('b.data_vencimento')},
  xxhash64(b.cliente_id), cv.cliente_versao_sk, xxhash64(b.numero_apolice), av.apolice_versao_sk,
  xxhash64(b.produto_codigo), xxhash64(coalesce(b.corretor_id, 'NAO_INFORMADO')), xxhash64(b.ponto_venda_codigo),
  xxhash64(b.periodicidade_pagamento), xxhash64(b.forma_pagamento), xxhash64(b.motivo_pendencia),
  xxhash64({REGRAS}.faixa_atraso(CAST(b.dias_atraso AS INT))),
  1,
  CAST(b.valor_parcela AS DECIMAL(14,2)), CAST(b.valor_multa AS DECIMAL(14,2)), CAST(b.valor_juros AS DECIMAL(14,2)),
  CAST(b.valor_pago AS DECIMAL(14,2)), CAST(b.dias_atraso AS INT),
  current_timestamp()
FROM b
LEFT JOIN {CAT}.gold.dim_apolice_versao av
  ON av.numero_apolice = b.numero_apolice AND b.data_extracao >= av.vigente_de AND (av.vigente_ate IS NULL OR b.data_extracao < av.vigente_ate)
LEFT JOIN {CAT}.gold.dim_cliente_versao cv
  ON cv.cliente_sk = xxhash64(b.cliente_id) AND b.data_extracao >= cv.vigente_de AND (cv.vigente_ate IS NULL OR b.data_extracao < cv.vigente_ate)
""")

# chaves estrangeiras informativas, sem RELY, pela mesma razao da fato snapshot (forma de pagamento tem orfas de proposito)
FKS = [("cliente_sk", "dim_cliente", "cliente_sk"), ("cliente_versao_sk", "dim_cliente_versao", "cliente_versao_sk"),
       ("apolice_sk", "dim_apolice", "apolice_sk"), ("apolice_versao_sk", "dim_apolice_versao", "apolice_versao_sk"),
       ("produto_sk", "dim_produto", "produto_sk"), ("corretor_sk", "dim_corretor", "corretor_sk"),
       ("ponto_venda_sk", "dim_ponto_venda", "ponto_venda_sk"), ("periodicidade_sk", "dim_periodicidade", "periodicidade_sk"),
       ("forma_pagamento_sk", "dim_forma_pagamento", "forma_pagamento_sk"), ("motivo_pendencia_sk", "dim_motivo_pendencia", "motivo_pendencia_sk"),
       ("faixa_atraso_sk", "dim_faixa_atraso", "faixa_atraso_sk"), ("data_baixa_sk", "dim_data", "data_sk"),
       ("data_vencimento_sk", "dim_data", "data_sk")]
fk_status = {}
for col, dim, dcol in FKS:
    nome = f"fk_baixa_{col}"
    try:
        spark.sql(f"ALTER TABLE {FACT} ADD CONSTRAINT {nome} FOREIGN KEY ({col}) REFERENCES {CAT}.gold.{dim}({dcol})")
        fk_status[nome] = "criada"
    except Exception as e:
        msg = str(e)
        fk_status[nome] = "ja existia" if ("already exists" in msg or "ALREADY_EXISTS" in msg) else "ERRO: " + msg[:160]

n = spark.sql(f"SELECT count(*) AS n, sum(valor_pago) AS pago, count_if(apolice_versao_sk IS NULL) AS sem_versao_apolice, "
              f"count_if(cliente_versao_sk IS NULL) AS sem_versao_cliente FROM {FACT}").first()
dbutils.notebook.exit(json.dumps({"baixas": n["n"], "valor_pago": str(n["pago"]), "sem_versao_apolice": n["sem_versao_apolice"],
                                  "sem_versao_cliente": n["sem_versao_cliente"], "fks": fk_status}))

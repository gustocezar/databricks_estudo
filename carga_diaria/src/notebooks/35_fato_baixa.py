# Databricks notebook source
# MAGIC %md
# MAGIC # pos_venda · 35 · Gold · fato de movimentos financeiros e visão das baixas
# MAGIC **Grão:** 1 linha por movimento (`PK = movimento_sk`): um pagamento (evento BAIXA) ou um estorno, sem as cópias
# MAGIC duplicadas. A tabela **só acrescenta linhas**: o estorno espelha o pagamento que desfaz, com sinal negativo, no dia em
# MAGIC que chegou; um estorno de mês fechado cai no mês do estorno e o mês original não muda. Pagamento parcial vira outra
# MAGIC linha. `data_registro_sk` (dia em que o evento chegou) reproduz o valor de um mês como estava numa data.
# MAGIC As chaves das versões (SCD2) são conferidas em todas as linhas e corrigidas por MERGE só onde mudaram (C19, L120):
# MAGIC são chaves substitutas, nenhum valor financeiro muda.
# MAGIC `gold.fact_baixa` é uma **visão** sobre esta fato (1 linha por pendência paga, a regra de antes: o primeiro pagamento
# MAGIC depois do último estorno), com as mesmas colunas da tabela que existia até 12/12/2026. Código: `carga_diaria/movimentos.py`.

# COMMAND ----------

import json

dbutils.widgets.text("execucao_id", "")
_EXEC = dbutils.widgets.get("execucao_id").strip()
EXEC_SQL = f"CAST({int(_EXEC)} AS BIGINT)" if _EXEC.isdigit() else "CAST(NULL AS BIGINT)"   # N107: run_id do job

CAT = "pos_venda"
MOV = "pos_venda.gold.fact_movimento_financeiro"
BAIXA = f"{CAT}.gold.fact_baixa"

spark.sql("CREATE TABLE IF NOT EXISTS pos_venda.gold.fact_movimento_financeiro (\n  movimento_sk BIGINT NOT NULL COMMENT 'Chave do movimento financeiro: xxhash64 da pendência, do tipo do movimento e da data de registro (o evento da silver, sem as cópias duplicadas).',\n  pendencia_id STRING NOT NULL COMMENT 'Identificador da pendência: PD + número da apólice sem prefixo + parcela com 3 dígitos.',\n  tipo_movimento STRING NOT NULL COMMENT 'Tipo do movimento: PAGAMENTO (evento BAIXA) ou ESTORNO (evento ESTORNO, que desfaz o último pagamento ativo da pendência).',\n  sinal INT NOT NULL COMMENT 'Sinal do movimento: +1 no pagamento, -1 no estorno. As medidas da linha já vêm com o sinal.',\n  movimento_estornado_sk BIGINT COMMENT 'No estorno, o movimento_sk do pagamento que ele desfaz; nulo no pagamento e no estorno sem pagamento ativo (que não move valor).',\n  numero_apolice STRING COMMENT 'Número da apólice de vida (ex.: VID000289125).',\n  numero_parcela INT COMMENT 'Número sequencial da parcela do prêmio dentro da apólice.',\n  data_movimento_sk INT NOT NULL COMMENT 'Dia em que o movimento vale (yyyyMMdd) para dim_data: no pagamento, a data da baixa; no estorno, o dia em que o estorno chegou. Um estorno de mês fechado cai no mês do estorno.',\n  data_registro_sk INT NOT NULL COMMENT 'Dia em que o evento chegou da origem (data de extração, yyyyMMdd) para dim_data. Com ela, o valor de um mês é reproduzível como estava numa data: some os movimentos com data_registro_sk até essa data.',\n  data_vencimento_sk INT COMMENT 'Data de vencimento da parcela (yyyyMMdd) para dim_data.',\n  cliente_sk BIGINT COMMENT 'Chave substituta do cliente (xxhash64 de cliente_id) para dim_cliente.',\n  cliente_versao_sk BIGINT COMMENT 'Chave da versão do perfil do cliente (xxhash64 de cliente_id e do início da vigência) para dim_cliente_versao: a versão vigente no dia da linha (SCD2).',\n  apolice_sk BIGINT COMMENT 'Chave substituta da apólice (xxhash64 do número) para dim_apolice.',\n  apolice_versao_sk BIGINT COMMENT 'Chave da versão da apólice (xxhash64 do número e do início da vigência) para dim_apolice_versao: a versão vigente no dia da linha (SCD2).',\n  produto_sk BIGINT COMMENT 'Chave substituta do produto para dim_produto.',\n  corretor_sk BIGINT COMMENT 'Chave substituta do corretor para dim_corretor (NAO_INFORMADO quando não há corretor).',\n  ponto_venda_sk BIGINT COMMENT 'Chave substituta do ponto de venda para dim_ponto_venda.',\n  periodicidade_sk BIGINT COMMENT 'Chave substituta da periodicidade para dim_periodicidade.',\n  forma_pagamento_sk BIGINT COMMENT 'Chave substituta da forma de pagamento para dim_forma_pagamento (pode ficar órfã se a forma não for cadastrada).',\n  motivo_pendencia_sk BIGINT COMMENT 'Chave substituta do motivo para dim_motivo_pendencia.',\n  faixa_atraso_sk BIGINT COMMENT 'Chave da faixa de atraso no dia do pagamento para dim_faixa_atraso (função pos_venda.regras.faixa_atraso); no estorno, a do pagamento desfeito.',\n  qtd_baixas INT COMMENT 'Baixas líquidas do movimento: +1 no pagamento, -1 no estorno que desfaz um pagamento, 0 no estorno sem pagamento ativo.',\n  valor_parcela DECIMAL(14,2) COMMENT 'Valor da parcela em R$, com sinal (negativo no estorno), para somar a parcela recuperada líquida.',\n  valor_multa DECIMAL(14,2) COMMENT 'Multa paga em R$, com sinal (negativa no estorno).',\n  valor_juros DECIMAL(14,2) COMMENT 'Juros pagos em R$, com sinal (negativos no estorno).',\n  valor_pago DECIMAL(14,2) COMMENT 'Valor pago em R$, com sinal: positivo no pagamento, negativo no estorno (o valor do pagamento desfeito). Aditivo: a soma é o recuperado líquido.',\n  dias_atraso_na_baixa INT COMMENT 'Dias de atraso no dia do pagamento; no estorno, os do pagamento desfeito. Não somar.',\n  _carga_ts TIMESTAMP COMMENT 'Momento em que a linha foi gravada pela carga (na fato de movimentos, quando o movimento entrou; nas dimensões, a última regravação).',\n  _execucao_id BIGINT COMMENT 'Execução do job de carga que gravou a linha (run_id do Lakeflow Jobs); casa com pos_venda.sustentacao.execucoes_tarefa. Nulo nas linhas gravadas antes de 12/12/2026 (N107).',\n  CONSTRAINT pk_fact_movimento_financeiro PRIMARY KEY (movimento_sk) RELY\n)\nCLUSTER BY (data_movimento_sk)\nCOMMENT 'Fato de movimentos financeiros: 1 linha por pagamento ou estorno, so acrescenta linhas (o estorno de mes fechado entra como linha negativa no mes do estorno). Mesmas chaves da fato snapshot. Fonte da visao fact_baixa (N101).'")

# migração (12/12/2026): a fact_baixa era tabela; vira visão sobre a fato de movimentos. Só derruba a tabela depois que a
# fato de movimentos tem linhas (a primeira carga traz todos os pagamentos e estornos da silver).
tipo = spark.sql(f"SELECT table_type FROM {CAT}.information_schema.tables WHERE table_schema = 'gold' AND table_name = 'fact_baixa'").collect()

# COMMAND ----------

antes = spark.table(MOV).count()
spark.sql("INSERT INTO pos_venda.gold.fact_movimento_financeiro (movimento_sk, pendencia_id, tipo_movimento, sinal, movimento_estornado_sk, numero_apolice, numero_parcela, data_movimento_sk, data_registro_sk, data_vencimento_sk, cliente_sk, cliente_versao_sk, apolice_sk, apolice_versao_sk, produto_sk, corretor_sk, ponto_venda_sk, periodicidade_sk, forma_pagamento_sk, motivo_pendencia_sk, faixa_atraso_sk, qtd_baixas, valor_parcela, valor_multa, valor_juros, valor_pago, dias_atraso_na_baixa, _carga_ts, _execucao_id)\nSELECT n.* FROM (\nWITH ev AS (   -- eventos financeiros sem as cópias duplicadas (mesma pendência, tipo e dia de extração)\n  SELECT pendencia_id, tipo_evento, data_extracao, _silver_ts, numero_apolice, numero_parcela, data_vencimento, data_baixa, cliente_id, produto_codigo, corretor_id, ponto_venda_codigo, periodicidade_pagamento, forma_pagamento, motivo_pendencia, dias_atraso, valor_parcela, valor_multa, valor_juros, valor_pago\n  FROM pos_venda.silver.pendencia_evento WHERE tipo_evento IN ('BAIXA', 'ESTORNO')\n  QUALIFY row_number() OVER (PARTITION BY pendencia_id, tipo_evento, data_extracao ORDER BY _silver_ts) = 1\n),\no AS (\n  SELECT ev.*, CASE tipo_evento WHEN 'BAIXA' THEN 'PAGAMENTO' ELSE 'ESTORNO' END AS tipo_movimento,\n    xxhash64(pendencia_id, CASE tipo_evento WHEN 'BAIXA' THEN 'PAGAMENTO' ELSE 'ESTORNO' END, data_extracao) AS movimento_sk,\n    row_number() OVER (PARTITION BY pendencia_id\n                       ORDER BY data_extracao, CASE tipo_evento WHEN 'BAIXA' THEN 0 ELSE 1 END, _silver_ts) AS ordem\n  FROM ev\n),\nr AS (   -- o último pagamento e o último estorno antes de cada movimento da pendência\n  SELECT o.*,\n    max(CASE WHEN tipo_movimento = 'PAGAMENTO' THEN ordem END) OVER w AS ult_pag,\n    max(CASE WHEN tipo_movimento = 'ESTORNO' THEN ordem END) OVER w AS ult_est\n  FROM o WINDOW w AS (PARTITION BY pendencia_id ORDER BY ordem ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING)\n),\na AS (   -- o estorno desfaz o último pagamento, se nenhum estorno veio depois dele\n  SELECT r.*, CASE WHEN tipo_movimento = 'ESTORNO' AND ult_pag IS NOT NULL AND (ult_est IS NULL OR ult_pag > ult_est)\n                   THEN ult_pag END AS ordem_estornada\n  FROM r\n),\nm AS (\n  SELECT a.movimento_sk, a.pendencia_id, a.tipo_movimento, a.data_extracao AS registro, p.movimento_sk AS estornado_sk,\n    CASE WHEN a.tipo_movimento = 'PAGAMENTO' THEN 1 ELSE -1 END AS sinal,\n    CASE WHEN a.tipo_movimento = 'PAGAMENTO' OR p.movimento_sk IS NOT NULL THEN 1 ELSE 0 END AS efetivo,\n    CASE WHEN p.movimento_sk IS NOT NULL THEN p.numero_apolice ELSE a.numero_apolice END AS b_numero_apolice,\n    CASE WHEN p.movimento_sk IS NOT NULL THEN p.numero_parcela ELSE a.numero_parcela END AS b_numero_parcela,\n    CASE WHEN p.movimento_sk IS NOT NULL THEN p.data_vencimento ELSE a.data_vencimento END AS b_data_vencimento,\n    CASE WHEN p.movimento_sk IS NOT NULL THEN p.data_baixa ELSE a.data_baixa END AS b_data_baixa,\n    CASE WHEN p.movimento_sk IS NOT NULL THEN p.data_extracao ELSE a.data_extracao END AS b_data_extracao,\n    CASE WHEN p.movimento_sk IS NOT NULL THEN p.cliente_id ELSE a.cliente_id END AS b_cliente_id,\n    CASE WHEN p.movimento_sk IS NOT NULL THEN p.produto_codigo ELSE a.produto_codigo END AS b_produto_codigo,\n    CASE WHEN p.movimento_sk IS NOT NULL THEN p.corretor_id ELSE a.corretor_id END AS b_corretor_id,\n    CASE WHEN p.movimento_sk IS NOT NULL THEN p.ponto_venda_codigo ELSE a.ponto_venda_codigo END AS b_ponto_venda_codigo,\n    CASE WHEN p.movimento_sk IS NOT NULL THEN p.periodicidade_pagamento ELSE a.periodicidade_pagamento END AS b_periodicidade_pagamento,\n    CASE WHEN p.movimento_sk IS NOT NULL THEN p.forma_pagamento ELSE a.forma_pagamento END AS b_forma_pagamento,\n    CASE WHEN p.movimento_sk IS NOT NULL THEN p.motivo_pendencia ELSE a.motivo_pendencia END AS b_motivo_pendencia,\n    CASE WHEN p.movimento_sk IS NOT NULL THEN p.dias_atraso ELSE a.dias_atraso END AS b_dias_atraso,\n    CASE WHEN p.movimento_sk IS NOT NULL THEN p.valor_parcela ELSE a.valor_parcela END AS b_valor_parcela,\n    CASE WHEN p.movimento_sk IS NOT NULL THEN p.valor_multa ELSE a.valor_multa END AS b_valor_multa,\n    CASE WHEN p.movimento_sk IS NOT NULL THEN p.valor_juros ELSE a.valor_juros END AS b_valor_juros,\n    CASE WHEN p.movimento_sk IS NOT NULL THEN p.valor_pago ELSE a.valor_pago END AS b_valor_pago\n  FROM a LEFT JOIN o p ON p.pendencia_id = a.pendencia_id AND p.ordem = a.ordem_estornada\n)\nSELECT\n  m.movimento_sk, m.pendencia_id, m.tipo_movimento, m.sinal, m.estornado_sk AS movimento_estornado_sk,\n  m.b_numero_apolice AS numero_apolice, CAST(m.b_numero_parcela AS INT) AS numero_parcela,\n  CAST(date_format(CASE WHEN m.tipo_movimento = 'PAGAMENTO' THEN coalesce(m.b_data_baixa, m.registro) ELSE m.registro END, 'yyyyMMdd') AS INT) AS data_movimento_sk,\n  CAST(date_format(m.registro, 'yyyyMMdd') AS INT) AS data_registro_sk, CAST(date_format(m.b_data_vencimento, 'yyyyMMdd') AS INT) AS data_vencimento_sk,\n  xxhash64(m.b_cliente_id) AS cliente_sk, cv.cliente_versao_sk, xxhash64(m.b_numero_apolice) AS apolice_sk, av.apolice_versao_sk,\n  xxhash64(m.b_produto_codigo) AS produto_sk, xxhash64(coalesce(m.b_corretor_id, 'NAO_INFORMADO')) AS corretor_sk,\n  xxhash64(m.b_ponto_venda_codigo) AS ponto_venda_sk, xxhash64(m.b_periodicidade_pagamento) AS periodicidade_sk,\n  xxhash64(m.b_forma_pagamento) AS forma_pagamento_sk, xxhash64(m.b_motivo_pendencia) AS motivo_pendencia_sk,\n  xxhash64(pos_venda.regras.faixa_atraso(CAST(m.b_dias_atraso AS INT))) AS faixa_atraso_sk,\n  CAST(m.sinal * m.efetivo AS INT) AS qtd_baixas,\n  CAST(m.sinal * m.efetivo * coalesce(m.b_valor_parcela, 0) AS DECIMAL(14,2)) AS valor_parcela, CAST(m.sinal * m.efetivo * coalesce(m.b_valor_multa, 0) AS DECIMAL(14,2)) AS valor_multa,\n  CAST(m.sinal * m.efetivo * coalesce(m.b_valor_juros, 0) AS DECIMAL(14,2)) AS valor_juros, CAST(m.sinal * m.efetivo * coalesce(m.b_valor_pago, 0) AS DECIMAL(14,2)) AS valor_pago,\n  CAST(m.b_dias_atraso AS INT) AS dias_atraso_na_baixa,\n  current_timestamp() AS _carga_ts, @@EXEC@@ AS _execucao_id\nFROM m\nLEFT JOIN pos_venda.gold.dim_apolice_versao av\n  ON av.numero_apolice = m.b_numero_apolice AND m.b_data_extracao >= av.vigente_de AND (av.vigente_ate IS NULL OR m.b_data_extracao < av.vigente_ate)\nLEFT JOIN pos_venda.gold.dim_cliente_versao cv\n  ON cv.cliente_sk = xxhash64(m.b_cliente_id) AND m.b_data_extracao >= cv.vigente_de AND (cv.vigente_ate IS NULL OR m.b_data_extracao < cv.vigente_ate)\n) n\nWHERE NOT EXISTS (SELECT 1 FROM pos_venda.gold.fact_movimento_financeiro x WHERE x.movimento_sk = n.movimento_sk)".replace("@@EXEC@@", EXEC_SQL))
depois = spark.table(MOV).count()

# coerência das chaves das versões (SCD2): conta, corrige só as que mudaram e confere de novo; se sobrar, a tarefa falha
incoerentes = spark.sql("SELECT count(*) AS incoerentes FROM pos_venda.gold.fact_movimento_financeiro t JOIN (SELECT mv.movimento_sk, cv.cliente_versao_sk AS cv_sk, av.apolice_versao_sk AS av_sk\n  FROM (SELECT x.movimento_sk, x.cliente_sk, x.numero_apolice,\n               to_date(CAST(coalesce(p.data_registro_sk, x.data_registro_sk) AS STRING), 'yyyyMMdd') AS d\n        FROM pos_venda.gold.fact_movimento_financeiro x LEFT JOIN pos_venda.gold.fact_movimento_financeiro p ON p.movimento_sk = x.movimento_estornado_sk) mv\n  LEFT JOIN pos_venda.gold.dim_apolice_versao av\n    ON av.numero_apolice = mv.numero_apolice AND mv.d >= av.vigente_de AND (av.vigente_ate IS NULL OR mv.d < av.vigente_ate)\n  LEFT JOIN pos_venda.gold.dim_cliente_versao cv\n    ON cv.cliente_sk = mv.cliente_sk AND mv.d >= cv.vigente_de AND (cv.vigente_ate IS NULL OR mv.d < cv.vigente_ate)) s ON s.movimento_sk = t.movimento_sk WHERE (NOT (t.cliente_versao_sk <=> s.cv_sk) OR NOT (t.apolice_versao_sk <=> s.av_sk))").first()["incoerentes"]
if incoerentes:
    spark.sql("MERGE INTO pos_venda.gold.fact_movimento_financeiro t USING (SELECT mv.movimento_sk, cv.cliente_versao_sk AS cv_sk, av.apolice_versao_sk AS av_sk\n  FROM (SELECT x.movimento_sk, x.cliente_sk, x.numero_apolice,\n               to_date(CAST(coalesce(p.data_registro_sk, x.data_registro_sk) AS STRING), 'yyyyMMdd') AS d\n        FROM pos_venda.gold.fact_movimento_financeiro x LEFT JOIN pos_venda.gold.fact_movimento_financeiro p ON p.movimento_sk = x.movimento_estornado_sk) mv\n  LEFT JOIN pos_venda.gold.dim_apolice_versao av\n    ON av.numero_apolice = mv.numero_apolice AND mv.d >= av.vigente_de AND (av.vigente_ate IS NULL OR mv.d < av.vigente_ate)\n  LEFT JOIN pos_venda.gold.dim_cliente_versao cv\n    ON cv.cliente_sk = mv.cliente_sk AND mv.d >= cv.vigente_de AND (cv.vigente_ate IS NULL OR mv.d < cv.vigente_ate)) s ON t.movimento_sk = s.movimento_sk\nWHEN MATCHED AND (NOT (t.cliente_versao_sk <=> s.cv_sk) OR NOT (t.apolice_versao_sk <=> s.av_sk)) THEN UPDATE SET t.cliente_versao_sk = s.cv_sk, t.apolice_versao_sk = s.av_sk")
sobra = spark.sql("SELECT count(*) AS incoerentes FROM pos_venda.gold.fact_movimento_financeiro t JOIN (SELECT mv.movimento_sk, cv.cliente_versao_sk AS cv_sk, av.apolice_versao_sk AS av_sk\n  FROM (SELECT x.movimento_sk, x.cliente_sk, x.numero_apolice,\n               to_date(CAST(coalesce(p.data_registro_sk, x.data_registro_sk) AS STRING), 'yyyyMMdd') AS d\n        FROM pos_venda.gold.fact_movimento_financeiro x LEFT JOIN pos_venda.gold.fact_movimento_financeiro p ON p.movimento_sk = x.movimento_estornado_sk) mv\n  LEFT JOIN pos_venda.gold.dim_apolice_versao av\n    ON av.numero_apolice = mv.numero_apolice AND mv.d >= av.vigente_de AND (av.vigente_ate IS NULL OR mv.d < av.vigente_ate)\n  LEFT JOIN pos_venda.gold.dim_cliente_versao cv\n    ON cv.cliente_sk = mv.cliente_sk AND mv.d >= cv.vigente_de AND (cv.vigente_ate IS NULL OR mv.d < cv.vigente_ate)) s ON s.movimento_sk = t.movimento_sk WHERE (NOT (t.cliente_versao_sk <=> s.cv_sk) OR NOT (t.apolice_versao_sk <=> s.av_sk))").first()["incoerentes"]
if sobra:
    raise Exception(f"{sobra} movimentos com a chave de versao incoerente depois do MERGE")

fk_status = {}
for col, dim, dcol in [('cliente_sk', 'dim_cliente', 'cliente_sk'), ('cliente_versao_sk', 'dim_cliente_versao', 'cliente_versao_sk'), ('apolice_sk', 'dim_apolice', 'apolice_sk'), ('apolice_versao_sk', 'dim_apolice_versao', 'apolice_versao_sk'), ('produto_sk', 'dim_produto', 'produto_sk'), ('corretor_sk', 'dim_corretor', 'corretor_sk'), ('ponto_venda_sk', 'dim_ponto_venda', 'ponto_venda_sk'), ('periodicidade_sk', 'dim_periodicidade', 'periodicidade_sk'), ('forma_pagamento_sk', 'dim_forma_pagamento', 'forma_pagamento_sk'), ('motivo_pendencia_sk', 'dim_motivo_pendencia', 'motivo_pendencia_sk'), ('faixa_atraso_sk', 'dim_faixa_atraso', 'faixa_atraso_sk'), ('data_movimento_sk', 'dim_data', 'data_sk'), ('data_registro_sk', 'dim_data', 'data_sk'), ('data_vencimento_sk', 'dim_data', 'data_sk')]:
    nome = f"fk_mov_{col}"
    try:
        spark.sql(f"ALTER TABLE {MOV} ADD CONSTRAINT {nome} FOREIGN KEY ({col}) REFERENCES {CAT}.gold.{dim}({dcol})")
        fk_status[nome] = "criada"
    except Exception as e:
        msg = str(e)
        fk_status[nome] = "ja existia" if ("already exists" in msg or "ALREADY_EXISTS" in msg) else "ERRO: " + msg[:160]

# COMMAND ----------

# a visão das baixas: CREATE OR REPLACE VIEW apaga tags e Wiki, então só recria quando a definição muda (views_preservadas)
"""Cria ou atualiza views do Unity Catalog sem perder a governança.

`CREATE OR REPLACE VIEW` apaga as tags da view, as tags das colunas e a Wiki (as descrições de coluna de um
`SELECT *` são herdadas da tabela de origem e sobrevivem). Teste de 20/11/2026: `CREATE OR REPLACE TABLE ... AS
SELECT` mantém tudo; a view perde as tags. Por isso:

  - se a view já existe com a mesma definição, não faz nada (o caso de todo dia);
  - se não existe, cria;
  - se a definição mudou, guarda tags, tags de coluna, descrições explícitas e Wiki, recria e devolve tudo. A exceção é
    a coluna que o DDL descreve: vale a descrição do DDL, que é a do código (17/12/2026).

Usado pelo job diário (embutido no notebook 25 por gerar_carga.py), pelo replay (dqx_studio/regras/rodar_ciclos.py)
e pelas views do painel (dqx_studio/painel/aplicar_e_testar.py).

  sql(texto) -> list[dict]                     executa SQL e devolve as linhas
  api(metodo, caminho, corpo=None) -> (status, dict)   REST do workspace; opcional (sem ela, tags e Wiki não voltam)
"""
import json
import re
import subprocess
import urllib.parse


def _norm(s):
    return re.sub(r"\s+", " ", (s or "")).strip().rstrip(";").strip()


def _q(s):
    return (s or "").replace("\\", "\\\\").replace("'", "\\'")


def _foto(nome, sql, api):
    cat, sch, tab = nome.split(".")
    f = {
        "descricoes": {r["column_name"]: r["comment"] for r in sql(
            f"SELECT column_name, comment FROM {cat}.information_schema.columns "
            f"WHERE table_schema = '{sch}' AND table_name = '{tab}' AND comment IS NOT NULL")},
        "tags": [(r["tag_name"], r["tag_value"]) for r in sql(
            f"SELECT tag_name, tag_value FROM {cat}.information_schema.table_tags "
            f"WHERE schema_name = '{sch}' AND table_name = '{tab}'")],
        "tags_coluna": [(r["column_name"], r["tag_name"], r["tag_value"]) for r in sql(
            f"SELECT column_name, tag_name, tag_value FROM {cat}.information_schema.column_tags "
            f"WHERE schema_name = '{sch}' AND table_name = '{tab}'")],
        "wiki": None,
    }
    if api:
        st, w = api("GET", f"/api/2.0/knowledge/tables/{nome}/page")
        if st == 200 and w.get("body"):
            f["wiki"] = {"body": w["body"], "description": w.get("description") or "", "state": w.get("state") or "PUBLISHED"}
    return f


def _tag(api, tipo, entidade, chave, valor):
    corpo = {"entity_type": tipo, "entity_name": entidade, "tag_key": chave}
    if valor not in (None, ""):
        corpo["tag_value"] = valor
    st, r = api("POST", "/api/2.1/unity-catalog/entity-tag-assignments", corpo)
    return st == 200 or "already" in json.dumps(r).lower()


def _descritas(ddl, consulta):
    """As colunas que o DDL descreve (`coluna COMMENT '...'` na lista antes do AS)."""
    lista = re.sub(r"'(?:[^'\\]|\\.)*'", "''", (ddl or "").split(consulta)[0], flags=re.S)     # o texto das descrições não conta
    return set(re.findall(r"[(,]\s*`?(\w+)`?\s+COMMENT\s+''", lista))


def _devolver(nome, foto, sql, api, log, do_ddl=frozenset()):
    cat, sch, tab = nome.split(".")
    agora = {r["column_name"]: r["comment"] for r in sql(
        f"SELECT column_name, comment FROM {cat}.information_schema.columns WHERE table_schema = '{sch}' AND table_name = '{tab}'")}
    n_desc = 0
    for col, txt in foto["descricoes"].items():
        if col in agora and col not in do_ddl and agora[col] != txt:
            sql(f"COMMENT ON COLUMN {nome}.`{col}` IS '{_q(txt)}'")
            n_desc += 1
    ok_tags = ok_col = 0
    wiki = "sem Wiki"
    if api:
        ok_tags = sum(_tag(api, "tables", nome, k, v) for k, v in foto["tags"])
        ok_col = sum(_tag(api, "columns", f"{nome}.{c}", k, v) for c, k, v in foto["tags_coluna"] if c in agora)
        if foto["wiki"]:
            st, _ = api("PATCH", f"/api/2.0/knowledge/tables/{nome}/page?update_mask=body,description,state", foto["wiki"])
            wiki = "Wiki devolvida" if st == 200 else f"Wiki falhou ({st})"
    log(f"  {nome}: recriada; devolvidas {n_desc} descrições, {ok_tags}/{len(foto['tags'])} tags, "
        f"{ok_col}/{len(foto['tags_coluna'])} tags de coluna, {wiki}")


def garantir_view(nome, comentario, consulta, sql, api=None, log=print, ddl=None):
    """Cria a view se não existe, recria só se a definição mudou (devolvendo a governança). Retorna o que fez.

    ddl: DDL completo a executar no lugar do `CREATE OR REPLACE VIEW nome COMMENT .. AS consulta` montado aqui
    (por exemplo, com a lista de colunas e seus COMMENT). A comparação de definição continua usando `consulta`: mudar só
    uma descrição do DDL devolve "igual" e não chega à view.
    """
    cat, sch, tab = nome.split(".")
    atual = sql(f"SELECT view_definition FROM {cat}.information_schema.views WHERE table_schema = '{sch}' AND table_name = '{tab}'")
    if atual and _norm(atual[0]["view_definition"]) == _norm(consulta):
        return "igual"
    foto = _foto(nome, sql, api) if atual else None
    sql(ddl or f"CREATE OR REPLACE VIEW {nome} COMMENT '{_q(comentario)}' AS {consulta}")
    if foto is None:
        log(f"  {nome}: criada (rode governanca/aplicar_semantica.py para tags e Wiki)")
        return "criada"
    _devolver(nome, foto, sql, api, log, _descritas(ddl, consulta))
    return "recriada"


def descrever_colunas(nome, descricoes, sql):
    """Grava a descrição das colunas que ainda não a têm igual (views com colunas calculadas não herdam descrição)."""
    cat, sch, tab = nome.split(".")
    agora = {r["column_name"]: r["comment"] for r in sql(
        f"SELECT column_name, comment FROM {cat}.information_schema.columns WHERE table_schema = '{sch}' AND table_name = '{tab}'")}
    n = 0
    for col, txt in descricoes.items():
        if col in agora and agora[col] != txt:
            sql(f"COMMENT ON COLUMN {nome}.`{col}` IS '{_q(txt)}'")
            n += 1
    return n, [c for c in agora if c not in descricoes and not agora[c]]


def api_cli(perfil):
    """REST do workspace pelo Databricks CLI (uso local: replay e painel)."""
    def api(metodo, caminho, corpo=None):
        cmd = ["databricks", "api", metodo.lower(), caminho, "--profile", perfil]
        if corpo is not None:
            cmd += ["--json", json.dumps(corpo)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            return 400, {"erro": (r.stderr or r.stdout)[:300]}
        try:
            return 200, json.loads(r.stdout or "{}")
        except ValueError:
            return 200, {}
    return api


def api_sdk():
    """REST do workspace pelo SDK (uso no notebook do job, com a identidade do job)."""
    from databricks.sdk import WorkspaceClient
    w = WorkspaceClient()

    def api(metodo, caminho, corpo=None):
        base, _, qs = caminho.partition("?")
        try:
            return 200, w.api_client.do(metodo, base, query=dict(urllib.parse.parse_qsl(qs)) or None, body=corpo) or {}
        except Exception as e:  # noqa: BLE001 - devolve o erro para o log em vez de parar a carga
            return 400, {"erro": str(e)[:300]}
    return api


def _sql(q):
    return [r.asDict() for r in spark.sql(q).collect()]

if tipo and tipo[0]["table_type"] != "VIEW":
    if depois == 0:
        raise Exception("fato de movimentos vazia: a fact_baixa (tabela) nao e trocada pela visao")
    spark.sql(f"DROP TABLE {BAIXA}")
    print("fact_baixa: tabela derrubada; a visao sobre a fato de movimentos entra no lugar (rode aplicar_semantica.py)")
acao_baixa = garantir_view(BAIXA, "", "WITH est AS (SELECT pendencia_id, max(data_registro_sk) AS ultimo_estorno FROM pos_venda.gold.fact_movimento_financeiro WHERE tipo_movimento = 'ESTORNO' GROUP BY pendencia_id), p AS (SELECT m.* FROM pos_venda.gold.fact_movimento_financeiro m LEFT JOIN est ON est.pendencia_id = m.pendencia_id WHERE m.tipo_movimento = 'PAGAMENTO' AND (est.ultimo_estorno IS NULL OR m.data_registro_sk > est.ultimo_estorno) QUALIFY row_number() OVER (PARTITION BY m.pendencia_id ORDER BY m.data_registro_sk, m.movimento_sk) = 1) SELECT pendencia_id, numero_apolice, numero_parcela, data_movimento_sk AS data_baixa_sk, data_vencimento_sk, cliente_sk, cliente_versao_sk, apolice_sk, apolice_versao_sk, produto_sk, corretor_sk, ponto_venda_sk, periodicidade_sk, forma_pagamento_sk, motivo_pendencia_sk, faixa_atraso_sk, qtd_baixas, valor_parcela, valor_multa, valor_juros, valor_pago, dias_atraso_na_baixa, _carga_ts, _execucao_id FROM p", _sql, api_sdk(), ddl="CREATE OR REPLACE VIEW pos_venda.gold.fact_baixa (\n  pendencia_id COMMENT 'Identificador da pendência: PD + número da apólice sem prefixo + parcela com 3 dígitos.',\n  numero_apolice COMMENT 'Número da apólice de vida (ex.: VID000289125).',\n  numero_parcela COMMENT 'Número sequencial da parcela do prêmio dentro da apólice.',\n  data_baixa_sk COMMENT 'Dia da baixa (yyyyMMdd) para dim_data: a data_movimento_sk do pagamento ativo na fato de movimentos.',\n  data_vencimento_sk COMMENT 'Data de vencimento da parcela (yyyyMMdd) para dim_data.',\n  cliente_sk COMMENT 'Chave substituta do cliente (xxhash64 de cliente_id) para dim_cliente.',\n  cliente_versao_sk COMMENT 'Chave da versão do perfil do cliente (xxhash64 de cliente_id e do início da vigência) para dim_cliente_versao: a versão vigente no dia da linha (SCD2).',\n  apolice_sk COMMENT 'Chave substituta da apólice (xxhash64 do número) para dim_apolice.',\n  apolice_versao_sk COMMENT 'Chave da versão da apólice (xxhash64 do número e do início da vigência) para dim_apolice_versao: a versão vigente no dia da linha (SCD2).',\n  produto_sk COMMENT 'Chave substituta do produto para dim_produto.',\n  corretor_sk COMMENT 'Chave substituta do corretor para dim_corretor (NAO_INFORMADO quando não há corretor).',\n  ponto_venda_sk COMMENT 'Chave substituta do ponto de venda para dim_ponto_venda.',\n  periodicidade_sk COMMENT 'Chave substituta da periodicidade para dim_periodicidade.',\n  forma_pagamento_sk COMMENT 'Chave substituta da forma de pagamento para dim_forma_pagamento (pode ficar órfã se a forma não for cadastrada).',\n  motivo_pendencia_sk COMMENT 'Chave substituta do motivo para dim_motivo_pendencia.',\n  faixa_atraso_sk COMMENT 'Chave da faixa de atraso no dia da baixa para dim_faixa_atraso, calculada pela função pos_venda.regras.faixa_atraso (como na fato snapshot).',\n  qtd_baixas COMMENT 'Quantidade de baixas da linha (sempre 1: grão pendência paga).',\n  valor_parcela COMMENT 'Valor da parcela do prêmio em R$ (prêmio periódico).',\n  valor_multa COMMENT 'Multa paga na baixa em R$ (2% da parcela).',\n  valor_juros COMMENT 'Juros pagos na baixa em R$ (1% ao mês pro rata dia sobre a parcela).',\n  valor_pago COMMENT 'Valor pago na baixa em R$ (valor total pendente no dia do pagamento; só em eventos BAIXA).',\n  dias_atraso_na_baixa COMMENT 'Dias de atraso no dia do pagamento: data da baixa - data de vencimento.',\n  _carga_ts COMMENT 'Momento em que a linha foi gravada pela carga (na fato de movimentos, quando o movimento entrou; nas dimensões, a última regravação).',\n  _execucao_id COMMENT 'Execução do job de carga que gravou a linha (run_id do Lakeflow Jobs); casa com pos_venda.sustentacao.execucoes_tarefa. Nulo nas linhas gravadas antes de 12/12/2026 (N107).'\n)\nCOMMENT 'Baixas: 1 linha por pendencia paga (o primeiro pagamento depois do ultimo estorno), visao sobre a fact_movimento_financeiro. Mesmas colunas da tabela de antes (N101).'\nAS WITH est AS (SELECT pendencia_id, max(data_registro_sk) AS ultimo_estorno FROM pos_venda.gold.fact_movimento_financeiro WHERE tipo_movimento = 'ESTORNO' GROUP BY pendencia_id), p AS (SELECT m.* FROM pos_venda.gold.fact_movimento_financeiro m LEFT JOIN est ON est.pendencia_id = m.pendencia_id WHERE m.tipo_movimento = 'PAGAMENTO' AND (est.ultimo_estorno IS NULL OR m.data_registro_sk > est.ultimo_estorno) QUALIFY row_number() OVER (PARTITION BY m.pendencia_id ORDER BY m.data_registro_sk, m.movimento_sk) = 1) SELECT pendencia_id, numero_apolice, numero_parcela, data_movimento_sk AS data_baixa_sk, data_vencimento_sk, cliente_sk, cliente_versao_sk, apolice_sk, apolice_versao_sk, produto_sk, corretor_sk, ponto_venda_sk, periodicidade_sk, forma_pagamento_sk, motivo_pendencia_sk, faixa_atraso_sk, qtd_baixas, valor_parcela, valor_multa, valor_juros, valor_pago, dias_atraso_na_baixa, _carga_ts, _execucao_id FROM p")

n = spark.sql(f"SELECT count(*) AS n, sum(valor_pago) AS liquido, sum(qtd_baixas) AS baixas, count_if(tipo_movimento = 'ESTORNO') AS estornos, "
              f"count_if(apolice_versao_sk IS NULL) AS sem_versao_apolice FROM {MOV}").first()
b = spark.sql(f"SELECT count(*) AS n, sum(valor_pago) AS pago FROM {BAIXA}").first()
dbutils.notebook.exit(json.dumps({"movimentos": n["n"], "acrescentados": depois - antes, "liquido": str(n["liquido"]),
                                  "baixas_liquidas": n["baixas"], "estornos": n["estornos"], "versoes_corrigidas": incoerentes,
                                  "fact_baixa": {"acao": acao_baixa, "linhas": b["n"], "valor_pago": str(b["pago"])},
                                  "sem_versao_apolice": n["sem_versao_apolice"], "fks": fk_status, "execucao_id": _EXEC or None}))

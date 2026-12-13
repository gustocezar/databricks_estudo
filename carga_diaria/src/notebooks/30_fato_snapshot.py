# Databricks notebook source
# MAGIC %md
# MAGIC # pos_venda · 30 · Gold · fato histórica (snapshot diário)
# MAGIC **Grão:** 1 linha por pendência **em aberto** por dia (`PK = pendencia_id + data_referencia_sk`).
# MAGIC A foto de cada dia vem da `silver.pendencia_hist` (SCD2): vale a versão da pendência vigente naquele dia.
# MAGIC Dias de atraso, multa, juros, faixa e tentativas são recalculados **as-of** o dia da foto; faixa, multa, juros e
# MAGIC total vêm das funções `pos_venda.regras.*` (as mesmas testadas pelo portão `05_portao_regras`).
# MAGIC Idempotente: troca só as fotos do intervalo, numa transação só (`INSERT INTO ... REPLACE WHERE`). Se a gravação falhar,
# MAGIC as fotos antigas continuam para quem lê (L102). A tabela é agrupada (liquid clustering) por `data_referencia_sk`.
# MAGIC Depois da troca, confere a versão do cliente e da apólice gravada em **todas** as fotos (C19, L120): um evento atrasado
# MAGIC pode mover o início de uma versão e trocar a chave dela. As linhas incoerentes são corrigidas por MERGE e a conferência
# MAGIC roda de novo; se sobrar alguma, a tarefa falha.

# COMMAND ----------

import json

dbutils.widgets.text("data_inicio", "2026-11-18")
dbutils.widgets.text("data_fim", "2026-11-18")
INI = dbutils.widgets.get("data_inicio").strip()
FIM = dbutils.widgets.get("data_fim").strip()
if "proximo" in (INI, FIM):   # v1.6.1: o dia que a tarefa gerar_eventos resolveu e carregou
    INI = dbutils.jobs.taskValues.get(taskKey="gerar_eventos", key="data_inicio")
    FIM = dbutils.jobs.taskValues.get(taskKey="gerar_eventos", key="data_fim")
    print(f"proximo: dia resolvido pela gerar_eventos {INI} a {FIM}")
INI_SK, FIM_SK = int(INI.replace("-", "")), int(FIM.replace("-", ""))
dbutils.widgets.text("execucao_id", "")
_EXEC = dbutils.widgets.get("execucao_id").strip()
EXEC_SQL = f"CAST({int(_EXEC)} AS BIGINT)" if _EXEC.isdigit() else "CAST(NULL AS BIGINT)"   # N107: run_id do job

CAT = "pos_venda"
SEED = 20261118
HIST = f"{CAT}.silver.pendencia_hist"
FACT = f"{CAT}.gold.fact_pagamento_pendente_snapshot"

spark.sql(f"""
CREATE TABLE IF NOT EXISTS {FACT} (
  data_referencia_sk INT NOT NULL COMMENT 'Dia da foto (yyyyMMdd)',
  pendencia_id STRING NOT NULL,
  numero_apolice STRING, numero_parcela INT,
  cliente_sk BIGINT, apolice_sk BIGINT, produto_sk BIGINT, corretor_sk BIGINT, ponto_venda_sk BIGINT,
  periodicidade_sk BIGINT, forma_pagamento_sk BIGINT, status_cobranca_sk BIGINT, motivo_pendencia_sk BIGINT, faixa_atraso_sk BIGINT,
  data_vencimento_sk INT, data_emissao_apolice_sk INT, data_entrada_pendencia_sk INT, data_ultima_tentativa_sk INT,
  canal_ultimo_contato STRING, parcela_afetada_por_endosso BOOLEAN,
  qtd_pendencias INT, valor_parcela DECIMAL(14,2), valor_multa DECIMAL(14,2), valor_juros DECIMAL(14,2),
  valor_total_pendente DECIMAL(14,2), dias_atraso INT, tentativas_cobranca INT,
  _carga_ts TIMESTAMP,
  apolice_versao_sk BIGINT COMMENT 'Versao da apolice vigente no dia da foto (gold.dim_apolice_versao, SCD2)',
  cliente_versao_sk BIGINT COMMENT 'Versao do perfil do cliente vigente no dia da foto (gold.dim_cliente_versao, SCD2)',
  _execucao_id BIGINT COMMENT 'Execucao do job de carga que gravou a foto (run_id); nulo nas fotos anteriores a 12/12/2026 (N107)',
  CONSTRAINT pk_fact_pagamento_pendente_snapshot PRIMARY KEY (data_referencia_sk, pendencia_id) RELY
)
CLUSTER BY (data_referencia_sk)
COMMENT 'Fato historica (snapshot diario): pendencias de pagamento em aberto por dia. Grao: pendencia x dia.'
""")

# chaves das versoes (SCD2, 28/11): a tabela criada antes ganha as duas colunas no fim, na mesma ordem do CREATE acima
_cols = {f.name for f in spark.table(FACT).schema}
if "apolice_versao_sk" not in _cols:
    spark.sql(f"""ALTER TABLE {FACT} ADD COLUMNS (
  apolice_versao_sk BIGINT COMMENT 'Versao da apolice vigente no dia da foto (gold.dim_apolice_versao, SCD2)',
  cliente_versao_sk BIGINT COMMENT 'Versao do perfil do cliente vigente no dia da foto (gold.dim_cliente_versao, SCD2)')""")
if "_execucao_id" not in {f.name for f in spark.table(FACT).schema}:   # N107: a tabela criada antes ganha a coluna no fim
    spark.sql(f"ALTER TABLE {FACT} ADD COLUMNS (_execucao_id BIGINT COMMENT 'Execucao do job de carga que gravou a foto (run_id); nulo nas fotos anteriores a 12/12/2026 (N107)')")

REGRAS = f"{CAT}.regras"   # faixa, multa, juros e total vêm das funções de regra (contrato: pos_venda/regras/features)

def dsk(c):
    return f"CAST(date_format({c}, 'yyyyMMdd') AS INT)"

# troca atômica do intervalo: o DELETE seguido de INSERT eram duas transações, e uma falha entre as duas deixava o
# intervalo sem foto (L102). REPLACE WHERE também recusa linha fora do intervalo.
spark.sql(f"""
INSERT INTO {FACT} REPLACE WHERE data_referencia_sk BETWEEN {INI_SK} AND {FIM_SK}
WITH v AS (
  SELECT h.*,
         greatest(h.__START_AT, DATE'{INI}') AS _d_ini,
         least(date_sub(coalesce(h.__END_AT, date_add(DATE'{FIM}', 1)), 1), DATE'{FIM}') AS _d_fim
  FROM {HIST} h
  WHERE h.status_cobranca <> 'PAGA'
),
s AS (SELECT v.*, explode(sequence(_d_ini, _d_fim)) AS _d FROM v WHERE _d_ini <= _d_fim),
c0 AS (SELECT s.*, datediff(_d, data_vencimento) AS _x FROM s),
c AS (
  SELECT c0.*, av.apolice_versao_sk AS _apolice_versao_sk, cv.cliente_versao_sk AS _cliente_versao_sk
  FROM c0
  LEFT JOIN {CAT}.gold.dim_apolice_versao av
    ON av.numero_apolice = c0.numero_apolice AND c0._d >= av.vigente_de AND (av.vigente_ate IS NULL OR c0._d < av.vigente_ate)
  LEFT JOIN {CAT}.gold.dim_cliente_versao cv
    ON cv.cliente_sk = xxhash64(c0.cliente_id) AND c0._d >= cv.vigente_de AND (cv.vigente_ate IS NULL OR c0._d < cv.vigente_ate)
)
SELECT
  {dsk('_d')} AS data_referencia_sk,
  pendencia_id, numero_apolice, CAST(numero_parcela AS INT) AS numero_parcela,
  xxhash64(cliente_id) AS cliente_sk,
  xxhash64(numero_apolice) AS apolice_sk,
  xxhash64(produto_codigo) AS produto_sk,
  xxhash64(coalesce(corretor_id, 'NAO_INFORMADO')) AS corretor_sk,
  xxhash64(ponto_venda_codigo) AS ponto_venda_sk,
  xxhash64(periodicidade_pagamento) AS periodicidade_sk,
  xxhash64(forma_pagamento) AS forma_pagamento_sk,
  xxhash64(status_cobranca) AS status_cobranca_sk,
  xxhash64(motivo_pendencia) AS motivo_pendencia_sk,
  xxhash64({REGRAS}.faixa_atraso(CAST(_x AS INT))) AS faixa_atraso_sk,
  {dsk('data_vencimento')} AS data_vencimento_sk,
  {dsk('data_emissao')} AS data_emissao_apolice_sk,
  {dsk('date_add(data_vencimento, 1)')} AS data_entrada_pendencia_sk,
  {dsk('date_add(data_vencimento, CAST(floor((pmod(xxhash64(numero_apolice, numero_parcela, ' + str(SEED + 209) + '), 1000000) / 1000000.0) * _x) AS INT))')} AS data_ultima_tentativa_sk,
  canal_ultimo_contato,
  parcela_afetada_por_endosso,
  1 AS qtd_pendencias,
  CAST(valor_parcela AS DECIMAL(14,2)) AS valor_parcela,
  CASE WHEN _d >= DATE'2027-01-11' THEN {REGRAS}.valor_multa_v2(CAST(valor_parcela AS DECIMAL(14,2)), CAST(_x AS INT))
       ELSE {REGRAS}.valor_multa(CAST(valor_parcela AS DECIMAL(14,2))) END AS valor_multa,
  {REGRAS}.valor_juros(CAST(valor_parcela AS DECIMAL(14,2)), CAST(_x AS INT)) AS valor_juros,
  CASE WHEN _d >= DATE'2027-01-11' THEN {REGRAS}.valor_total_pendente_v2(CAST(valor_parcela AS DECIMAL(14,2)), CAST(_x AS INT))
       ELSE {REGRAS}.valor_total_pendente(CAST(valor_parcela AS DECIMAL(14,2)), CAST(_x AS INT)) END AS valor_total_pendente,
  CAST(_x AS INT) AS dias_atraso,
  CAST(least(10, 1 + floor(_x / 10) + CASE WHEN status_cobranca = 'PENDENTE' THEN 0 ELSE 1 END) AS INT) AS tentativas_cobranca,
  current_timestamp() AS _carga_ts,
  _apolice_versao_sk AS apolice_versao_sk,
  _cliente_versao_sk AS cliente_versao_sk,
  {EXEC_SQL} AS _execucao_id
FROM c
""")

# chaves estrangeiras (informativas) para as dimensoes; criadas uma vez e SEM RELY: a de forma de pagamento tem orfas de
# proposito (NAO_CADASTRADA), e RELY numa estrangeira deixaria o otimizador trocar LEFT JOIN por INNER JOIN
FKS = [("cliente_sk", "dim_cliente", "cliente_sk"), ("apolice_sk", "dim_apolice", "apolice_sk"), ("produto_sk", "dim_produto", "produto_sk"),
       ("corretor_sk", "dim_corretor", "corretor_sk"), ("ponto_venda_sk", "dim_ponto_venda", "ponto_venda_sk"),
       ("periodicidade_sk", "dim_periodicidade", "periodicidade_sk"), ("forma_pagamento_sk", "dim_forma_pagamento", "forma_pagamento_sk"),
       ("status_cobranca_sk", "dim_status_cobranca", "status_cobranca_sk"), ("motivo_pendencia_sk", "dim_motivo_pendencia", "motivo_pendencia_sk"),
       ("faixa_atraso_sk", "dim_faixa_atraso", "faixa_atraso_sk"), ("data_referencia_sk", "dim_data", "data_sk"),
       ("data_vencimento_sk", "dim_data", "data_sk"), ("data_emissao_apolice_sk", "dim_data", "data_sk"),
       ("data_entrada_pendencia_sk", "dim_data", "data_sk"), ("data_ultima_tentativa_sk", "dim_data", "data_sk"),
       ("apolice_versao_sk", "dim_apolice_versao", "apolice_versao_sk"), ("cliente_versao_sk", "dim_cliente_versao", "cliente_versao_sk")]
fk_status = {}
for col, dim, dcol in FKS:
    nome = f"fk_fact_{col}"
    try:
        spark.sql(f"ALTER TABLE {FACT} ADD CONSTRAINT {nome} FOREIGN KEY ({col}) REFERENCES {CAT}.gold.{dim}({dcol})")
        fk_status[nome] = "criada"
    except Exception as e:
        msg = str(e)
        fk_status[nome] = "ja existia" if ("already exists" in msg or "ALREADY_EXISTS" in msg) else "ERRO: " + msg[:160]

# COMMAND ----------

# coerência das versões (C19, L120): as dimensões de versão acabaram de ser recalculadas (notebook 20) e a chave de uma versão
# depende do dia em que ela começa; um evento atrasado pode trocá-la, e as fotos fora do intervalo regravado ficariam
# apontando para uma versão que saiu da dimensão. Confere a fato inteira (só junção por igualdade), corrige por MERGE só as
# linhas incoerentes e confere de novo: se sobrar alguma, a tarefa falha. Código de pos_venda/carga_diaria/coerencia_versoes.py:
"""Coerência das versões (SCD2) gravadas na fato histórica (C19, L120; achado 1 da reavaliação de 02/12).

Cada foto da fato guarda a versão do cliente e a da apólice vigentes no dia (`cliente_versao_sk`, `apolice_versao_sk`).
As dimensões de versão são recalculadas inteiras a cada carga, e a chave de uma versão depende do dia em que ela começa
(`xxhash64(id, data_extracao)`). Um evento atrasado pode mover esse início: a chave muda, e as fotos fora do intervalo
regravado ficam apontando para uma versão que saiu da dimensão. O saldo continua certo, mas a consulta por perfil histórico
perde a linha, sem erro nenhum.

Três passos, logo depois da troca do intervalo no notebook 30:
  1. conferência da fato inteira, só com junções por igualdade (sem junção por intervalo nas 34 milhões de linhas);
     uma linha é incoerente quando
       - tem versão gravada, mas a versão não existe, é de outro dono ou não cobre o dia da foto; ou
       - não tem versão gravada, mas o dono já tinha versão naquele dia (as versões de um dono cobrem, sem buraco,
         do primeiro início em diante: `vigente_ate` de uma é o `vigente_de` da seguinte);
  2. reconciliação: MERGE só nas linhas incoerentes, com a mesma junção por intervalo do notebook 30, restrita a elas;
     se a dimensão tivesse duas versões cobrindo o mesmo dia, o MERGE recusa a fonte duplicada e a tarefa falha;
  3. portão: confere de novo e falha a tarefa se sobrar qualquer linha incoerente. Estado não provado não passa (L119).

Este módulo só monta o SQL. O gerador copia o arquivo para dentro do notebook 30; o mesmo SQL roda em SQLite no teste
sem rede (`carga_diaria/ensaios/coerencia_versoes.py testar`) e numa cópia pequena no workspace (`... rodar`).
"""

import json

# coluna da versão na fato, dimensão de versão, coluna do dono na dimensão, coluna do dono na fato
# (as mesmas junções do notebook 30: cliente por cliente_sk = xxhash64(cliente_id), apólice por numero_apolice)
VERSOES = (
    ("cliente_versao_sk", "dim_cliente_versao", "cliente_sk", "cliente_sk"),
    ("apolice_versao_sk", "dim_apolice_versao", "numero_apolice", "numero_apolice"),
)
CHAVE = ("data_referencia_sk", "pendencia_id")


def _dia(coluna):
    """Dia da foto como data. Em SQLite o teste registra uma função to_date com o mesmo resultado."""
    return f"to_date(CAST({coluna} AS STRING), 'yyyyMMdd')"


def _donos():
    return list(dict.fromkeys(df for _, _, _, df in VERSOES))


def _alguma():
    return "(" + " + ".join(f"m._inc{i}" for i in range(len(VERSOES))) + ") > 0"


def _marcadas(fato, gold):
    """CTE m: uma linha por foto (chave, donos, dia) com _inc0, _inc1... = 1 quando a versão daquela coluna está incoerente."""
    cols = ", ".join(dict.fromkeys([*CHAVE, *(c for c, _, _, _ in VERSOES), *_donos()]))
    ctes = [f"f AS (SELECT {cols}, {_dia('data_referencia_sk')} AS _d FROM {fato})"]
    juncoes, marcas = [], []
    for i, (col, dim, dono_dim, dono_fato) in enumerate(VERSOES):
        ctes.append(f"i{i} AS (SELECT {dono_dim} AS _dono, min(vigente_de) AS _ini FROM {gold}.{dim} GROUP BY {dono_dim})")
        juncoes.append(f"LEFT JOIN {gold}.{dim} d{i} ON d{i}.{col} = f.{col}\n"
                       f"  LEFT JOIN i{i} ON i{i}._dono = f.{dono_fato}")
        marcas.append(
            f"CASE WHEN (f.{col} IS NOT NULL AND (d{i}.{col} IS NULL OR f.{dono_fato} IS NULL OR d{i}.{dono_dim} <> f.{dono_fato}\n"
            f"                 OR f._d < d{i}.vigente_de OR (d{i}.vigente_ate IS NOT NULL AND f._d >= d{i}.vigente_ate)))\n"
            f"         OR (f.{col} IS NULL AND i{i}._ini IS NOT NULL AND f._d >= i{i}._ini) THEN 1 ELSE 0 END AS _inc{i}")
    sel = ", ".join(f"f.{c}" for c in [*CHAVE, *_donos(), "_d"])
    return ("WITH " + ",\n".join(ctes) + ",\nm AS (\n  SELECT " + sel + ",\n  "
            + ",\n  ".join(marcas) + "\n  FROM f\n  " + "\n  ".join(juncoes) + "\n)\n")


def sql_conferencia(fato, gold):
    """Contagem: linhas conferidas, incoerentes por coluna de versão e linhas com alguma incoerência."""
    por_coluna = ", ".join(f"coalesce(sum(m._inc{i}), 0) AS {col}" for i, (col, _, _, _) in enumerate(VERSOES))
    return (_marcadas(fato, gold) + f"SELECT count(*) AS conferidas, (SELECT count(*) FROM {fato}) AS total, {por_coluna},\n"
            f"       coalesce(sum(CASE WHEN {_alguma()} THEN 1 ELSE 0 END), 0) AS incoerentes\nFROM m")


def sql_contagem_incoerentes(fato, gold):
    """Uma coluna só (incoerentes): a forma de regra SQL do contrato de dados (contratos/, mustBe: 0)."""
    return _marcadas(fato, gold) + f"SELECT count(*) AS incoerentes FROM m WHERE {_alguma()}"


def sql_fonte_reconciliacao(fato, gold):
    """Só as linhas incoerentes, com as versões de novo resolvidas pela vigência (a junção do notebook 30)."""
    juncoes = "\n".join(
        f"LEFT JOIN {gold}.{dim} v{i} ON v{i}.{dono_dim} = m.{dono_fato} AND m._d >= v{i}.vigente_de"
        f" AND (v{i}.vigente_ate IS NULL OR m._d < v{i}.vigente_ate)"
        for i, (col, dim, dono_dim, dono_fato) in enumerate(VERSOES))
    novas = ", ".join(f"v{i}.{col} AS _novo_{col}" for i, (col, _, _, _) in enumerate(VERSOES))
    return (_marcadas(fato, gold) + f"SELECT {', '.join(f'm.{c}' for c in CHAVE)}, {novas}\nFROM m\n{juncoes}\n"
            f"WHERE {_alguma()}")


def sql_reconciliar(fato, gold):
    """MERGE (Delta) que troca só as colunas de versão das linhas incoerentes."""
    on = " AND ".join(f"t.{c} = s.{c}" for c in CHAVE)
    sets = ", ".join(f"t.{col} = s._novo_{col}" for col, _, _, _ in VERSOES)
    return (f"MERGE INTO {fato} AS t\nUSING (\n{sql_fonte_reconciliacao(fato, gold)}\n) AS s\nON {on}\n"
            f"WHEN MATCHED THEN UPDATE SET {sets}")


def sql_reconciliar_sqlite(fato, gold):
    """O mesmo passo para o teste em SQLite, que não tem MERGE (UPDATE ... FROM, SQLite 3.33 ou mais novo)."""
    on = " AND ".join(f"{fato}.{c} = s.{c}" for c in CHAVE)
    sets = ", ".join(f"{col} = s._novo_{col}" for col, _, _, _ in VERSOES)
    return f"UPDATE {fato} SET {sets}\nFROM (\n{sql_fonte_reconciliacao(fato, gold)}\n) AS s\nWHERE {on}"


class VersoesIncoerentes(Exception):
    """A fato tem versão que não confere com as dimensões de versão, ou a conferência não conseguiu provar que tem."""


def _numeros(linha):
    return {k: int(v) for k, v in dict(linha).items()}


def garantir_coerencia(fato, gold, consultar, reconciliar, sql_merge=sql_reconciliar):
    """Confere a fato inteira, reconcilia só as linhas incoerentes e reconfere (o portão).

    consultar(sql) devolve a primeira linha como dicionário; reconciliar(sql) executa o MERGE e devolve quantas linhas
    trocou. Falha (VersoesIncoerentes) quando:
      - a conferência não viu todas as linhas da fato (versão duplicada na dimensão multiplicaria linhas);
      - o MERGE trocou um número de linhas diferente do que a conferência apontou;
      - sobrou alguma linha incoerente depois da reconciliação.
    Devolve o relatório que vai para a saída da tarefa.
    """
    cols = [c for c, _, _, _ in VERSOES]
    antes = _numeros(consultar(sql_conferencia(fato, gold)))
    rel = {"conferidas": antes["conferidas"], "total_da_fato": antes["total"],
           "incoerentes_antes": {c: antes[c] for c in cols}, "linhas_incoerentes_antes": antes["incoerentes"],
           "corrigidas": 0}
    if antes["conferidas"] != antes["total"]:
        raise VersoesIncoerentes(f"conferência viu {antes['conferidas']} de {antes['total']} linhas: " + json.dumps(rel))
    depois = antes
    if antes["incoerentes"]:
        rel["corrigidas"] = int(reconciliar(sql_merge(fato, gold)))
        depois = _numeros(consultar(sql_conferencia(fato, gold)))
        if rel["corrigidas"] != antes["incoerentes"]:
            raise VersoesIncoerentes(f"MERGE trocou {rel['corrigidas']} linhas, a conferência apontou {antes['incoerentes']}: "
                                     + json.dumps(rel))
    rel["incoerentes_depois"] = {c: depois[c] for c in cols}
    rel["linhas_incoerentes_depois"] = depois["incoerentes"]
    if depois["incoerentes"] != 0 or depois["conferidas"] != depois["total"]:
        raise VersoesIncoerentes("versões incoerentes depois da reconciliação: " + json.dumps(rel))
    return rel


versoes_rel = garantir_coerencia(FACT, f"{CAT}.gold", lambda q: spark.sql(q).first().asDict(),
                                 lambda q: spark.sql(q).first()["num_updated_rows"])
print(json.dumps(versoes_rel, ensure_ascii=False))

# COMMAND ----------

n = spark.sql(f"SELECT count(*) AS n, count(DISTINCT data_referencia_sk) AS dias FROM {FACT} WHERE data_referencia_sk BETWEEN {INI_SK} AND {FIM_SK}").first()
dbutils.notebook.exit(json.dumps({"intervalo": [INI, FIM], "linhas_no_intervalo": n["n"], "dias": n["dias"], "fks": fk_status,
                                  "versoes": versoes_rel}))

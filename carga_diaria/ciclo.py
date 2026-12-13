"""Snapshot acumulado do ciclo da pendência (N102, Kimball accumulating snapshot).

Grão: 1 linha por pendência (PK pendencia_id), com as datas-marco do ciclo de cobrança e os intervalos entre elas.
A linha é revisitada a cada carga, enquanto o ciclo anda: a tabela inteira é recalculada da silver (INSERT OVERWRITE,
numa transação), sem varrer a fato snapshot diária.

Datas-marco (todas da silver.pendencia_evento, pela data em que o evento chegou, salvo a baixa):
- entrada: o primeiro evento da pendência;
- primeira tentativa: o primeiro evento com status de cobrança (EM_COBRANCA, PROMESSA_PAGAMENTO, NEGOCIADO ou
  COBRANCA_EXTERNA);
- cobrança externa: o primeiro evento com status COBRANCA_EXTERNA;
- baixa: a data do pagamento ativo (a visão gold.fact_baixa: o primeiro pagamento depois do último estorno);
- cancelamento: o primeiro evento com status CANCELADO.

`etapa_ciclo` diz onde a pendência está ou parou: PAGA, CANCELADA, COBRANCA_EXTERNA, EM_COBRANCA ou SEM_TENTATIVA.
`dias_em_aberto` conta da entrada até a baixa, o cancelamento ou o último dia carregado na silver (data de corte).
As chaves das dimensões são as do estado atual da pendência (silver.pendencia_atual, SCD1); a versão vigente num dia
está na fato snapshot.
"""

TABELA = "fact_ciclo_pendencia"
COBRANCA = ("EM_COBRANCA", "PROMESSA_PAGAMENTO", "NEGOCIADO", "COBRANCA_EXTERNA")

# (coluna, tipo SQL, NOT NULL) na ordem da tabela
COLUNAS = [
    ("pendencia_id", "STRING", True), ("numero_apolice", "STRING", False), ("numero_parcela", "INT", False),
    ("cliente_sk", "BIGINT", False), ("apolice_sk", "BIGINT", False), ("produto_sk", "BIGINT", False),
    ("corretor_sk", "BIGINT", False), ("ponto_venda_sk", "BIGINT", False), ("periodicidade_sk", "BIGINT", False),
    ("forma_pagamento_sk", "BIGINT", False), ("motivo_pendencia_sk", "BIGINT", False), ("status_cobranca_sk", "BIGINT", False),
    ("data_vencimento_sk", "INT", False), ("data_entrada_sk", "INT", True), ("data_primeira_tentativa_sk", "INT", False),
    ("data_cobranca_externa_sk", "INT", False), ("data_baixa_sk", "INT", False), ("data_cancelamento_sk", "INT", False),
    ("data_ultimo_evento_sk", "INT", True), ("etapa_ciclo", "STRING", True),
    ("qtd_pendencias", "INT", True), ("qtd_eventos", "INT", True), ("qtd_estornos", "INT", True),
    ("valor_parcela", "DECIMAL(14,2)", False), ("valor_pago", "DECIMAL(14,2)", False),
    ("dias_ate_primeira_tentativa", "INT", False), ("dias_ate_cobranca_externa", "INT", False),
    ("dias_ate_baixa", "INT", False), ("dias_atraso_na_baixa", "INT", False), ("dias_em_aberto", "INT", True),
    ("_carga_ts", "TIMESTAMP", False), ("_execucao_id", "BIGINT", False),
]

# chaves estrangeiras informativas, sem RELY (forma de pagamento tem órfãs de propósito)
FKS = [("cliente_sk", "dim_cliente", "cliente_sk"), ("apolice_sk", "dim_apolice", "apolice_sk"),
       ("produto_sk", "dim_produto", "produto_sk"), ("corretor_sk", "dim_corretor", "corretor_sk"),
       ("ponto_venda_sk", "dim_ponto_venda", "ponto_venda_sk"), ("periodicidade_sk", "dim_periodicidade", "periodicidade_sk"),
       ("forma_pagamento_sk", "dim_forma_pagamento", "forma_pagamento_sk"),
       ("motivo_pendencia_sk", "dim_motivo_pendencia", "motivo_pendencia_sk"),
       ("status_cobranca_sk", "dim_status_cobranca", "status_cobranca_sk"),
       ("data_vencimento_sk", "dim_data", "data_sk"), ("data_entrada_sk", "dim_data", "data_sk"),
       ("data_primeira_tentativa_sk", "dim_data", "data_sk"), ("data_cobranca_externa_sk", "dim_data", "data_sk"),
       ("data_baixa_sk", "dim_data", "data_sk"), ("data_cancelamento_sk", "dim_data", "data_sk"),
       ("data_ultimo_evento_sk", "dim_data", "data_sk")]


def _dsk(c):
    return f"CAST(date_format({c}, 'yyyyMMdd') AS INT)"


def _d(sk):
    return f"to_date(CAST({sk} AS STRING), 'yyyyMMdd')"


def sql_ciclo(eventos, atual, baixa, execucao="CAST(NULL AS BIGINT)"):
    """SELECT de todas as linhas (as colunas de COLUNAS). `eventos`, `atual` e `baixa` são tabelas ou subconsultas."""
    cob = ", ".join(f"'{s}'" for s in COBRANCA)
    return f"""WITH m AS (
  SELECT pendencia_id,
    min(data_extracao) AS entrada,
    min(CASE WHEN status_cobranca IN ({cob}) THEN data_extracao END) AS primeira_tentativa,
    min(CASE WHEN status_cobranca = 'COBRANCA_EXTERNA' THEN data_extracao END) AS cobranca_externa,
    min(CASE WHEN status_cobranca = 'CANCELADO' THEN data_extracao END) AS cancelamento,
    max(data_extracao) AS ultimo_evento,
    count(DISTINCT tipo_evento, data_extracao) AS qtd_eventos,
    count(DISTINCT CASE WHEN tipo_evento = 'ESTORNO' THEN data_extracao END) AS qtd_estornos
  FROM {eventos} GROUP BY pendencia_id
),
corte AS (SELECT max(data_extracao) AS dia FROM {eventos}),
j AS (
  SELECT m.*, a.numero_apolice, a.numero_parcela, a.cliente_id, a.produto_codigo, a.corretor_id, a.ponto_venda_codigo,
    a.periodicidade_pagamento, a.forma_pagamento, a.motivo_pendencia, a.status_cobranca, a.data_vencimento, a.valor_parcela,
    {_d('b.data_baixa_sk')} AS baixa, b.valor_pago, b.dias_atraso_na_baixa, corte.dia AS corte
  FROM m
  CROSS JOIN corte
  LEFT JOIN {atual} a ON a.pendencia_id = m.pendencia_id
  LEFT JOIN {baixa} b ON b.pendencia_id = m.pendencia_id
)
SELECT
  pendencia_id, numero_apolice, CAST(numero_parcela AS INT) AS numero_parcela,
  xxhash64(cliente_id) AS cliente_sk, xxhash64(numero_apolice) AS apolice_sk, xxhash64(produto_codigo) AS produto_sk,
  xxhash64(coalesce(corretor_id, 'NAO_INFORMADO')) AS corretor_sk, xxhash64(ponto_venda_codigo) AS ponto_venda_sk,
  xxhash64(periodicidade_pagamento) AS periodicidade_sk, xxhash64(forma_pagamento) AS forma_pagamento_sk,
  xxhash64(motivo_pendencia) AS motivo_pendencia_sk, xxhash64(status_cobranca) AS status_cobranca_sk,
  {_dsk('data_vencimento')} AS data_vencimento_sk, {_dsk('entrada')} AS data_entrada_sk,
  {_dsk('primeira_tentativa')} AS data_primeira_tentativa_sk, {_dsk('cobranca_externa')} AS data_cobranca_externa_sk,
  {_dsk('baixa')} AS data_baixa_sk, {_dsk('cancelamento')} AS data_cancelamento_sk,
  {_dsk('ultimo_evento')} AS data_ultimo_evento_sk,
  CASE WHEN baixa IS NOT NULL THEN 'PAGA' WHEN cancelamento IS NOT NULL THEN 'CANCELADA'
       WHEN cobranca_externa IS NOT NULL THEN 'COBRANCA_EXTERNA' WHEN primeira_tentativa IS NOT NULL THEN 'EM_COBRANCA'
       ELSE 'SEM_TENTATIVA' END AS etapa_ciclo,
  1 AS qtd_pendencias, CAST(qtd_eventos AS INT) AS qtd_eventos, CAST(qtd_estornos AS INT) AS qtd_estornos,
  CAST(valor_parcela AS DECIMAL(14,2)) AS valor_parcela, CAST(valor_pago AS DECIMAL(14,2)) AS valor_pago,
  datediff(primeira_tentativa, entrada) AS dias_ate_primeira_tentativa,
  datediff(cobranca_externa, entrada) AS dias_ate_cobranca_externa,
  datediff(baixa, entrada) AS dias_ate_baixa, CAST(dias_atraso_na_baixa AS INT) AS dias_atraso_na_baixa,
  datediff(coalesce(baixa, cancelamento, corte), entrada) AS dias_em_aberto,
  current_timestamp() AS _carga_ts, {execucao} AS _execucao_id
FROM j"""


def sql_conferir(fato, eventos, baixa):
    """Conferência do item (N102): linhas = pendências da silver; datas coerentes; tempo médio até a baixa igual ao da
    silver, calculado por outro caminho (o pagamento ativo achado direto nos eventos, sem a visão fact_baixa)."""
    return f"""WITH s AS (
  SELECT pendencia_id, min(data_extracao) AS entrada,
    max(CASE WHEN tipo_evento = 'ESTORNO' THEN data_extracao END) AS ult_estorno
  FROM {eventos} GROUP BY pendencia_id
),
p AS (
  SELECT e.pendencia_id, min_by(e.data_baixa, struct(e.data_extracao, e._silver_ts)) AS data_baixa
  FROM {eventos} e JOIN s ON s.pendencia_id = e.pendencia_id
  WHERE e.tipo_evento = 'BAIXA' AND (s.ult_estorno IS NULL OR e.data_extracao > s.ult_estorno)
  GROUP BY e.pendencia_id
),
direto AS (SELECT count(*) AS pendencias, avg(datediff(coalesce(p.data_baixa, s.entrada), s.entrada)) FILTER (WHERE p.pendencia_id IS NOT NULL) AS media_dias_baixa,
                  count(p.pendencia_id) AS pagas
           FROM s LEFT JOIN p ON p.pendencia_id = s.pendencia_id),
f AS (SELECT count(*) AS linhas, count(DISTINCT pendencia_id) AS pendencias_distintas,
             avg(dias_ate_baixa) AS media_dias_baixa, count_if(etapa_ciclo = 'PAGA') AS pagas,
             count_if(data_primeira_tentativa_sk < data_entrada_sk) AS tentativa_antes_entrada,
             count_if(data_baixa_sk < data_primeira_tentativa_sk) AS baixa_antes_tentativa,
             count_if(data_baixa_sk < data_entrada_sk) AS baixa_antes_entrada,
             count_if(data_cobranca_externa_sk < data_primeira_tentativa_sk) AS externa_antes_tentativa
      FROM {fato})
SELECT f.*, direto.pendencias AS silver_pendencias, direto.pagas AS silver_pagas,
       round(direto.media_dias_baixa, 6) AS silver_media_dias_baixa, round(f.media_dias_baixa, 6) AS fato_media_dias_baixa
FROM f CROSS JOIN direto"""

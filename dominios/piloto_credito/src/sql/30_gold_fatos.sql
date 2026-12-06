-- GERADO por dominios/piloto_credito/gerar_medalhao.py: não edite, mude o gerador e rode `gerar`.
-- {catalogo_piloto} e {origem_a} a {origem_d} são apelidos (R10): o nome real entra só na execução.

CREATE TABLE IF NOT EXISTS {catalogo_piloto}.gold.fact_posicao_parcela (
  data_sk INT COMMENT 'Data da foto (dim_data)',
  data_base DATE COMMENT 'Data da foto',
  contrato_sk BIGINT COMMENT 'Contrato (dim_contrato; -1 = contrato inexistente, aviso contrato_inexistente)',
  cliente_sk BIGINT COMMENT 'Versão do cliente vigente na data da foto (dim_cliente; -1 = não identificado)',
  contrato_id STRING COMMENT 'Contrato na origem (dimensão degenerada, para rastrear)',
  numero_parcela INT COMMENT 'Parcela em aberto',
  vencimento_sk INT COMMENT 'Vencimento da parcela (dim_data)',
  data_vencimento DATE COMMENT 'Vencimento da parcela',
  status STRING COMMENT 'EM_DIA, ATRASADO ou RENEGOCIADO',
  dias_atraso INT COMMENT 'Dias de atraso na data da foto',
  valor_principal DECIMAL(18,2) COMMENT 'Principal em aberto, em BRL (semiaditivo)',
  valor_juros DECIMAL(18,2) COMMENT 'Juros, em BRL (semiaditivo)',
  valor_multa DECIMAL(18,2) COMMENT 'Multa, em BRL (semiaditivo)',
  valor_saldo_devedor DECIMAL(18,2) COMMENT 'Saldo devedor, em BRL: semiaditivo, vale o último dia do contexto e nunca a soma entre dias'
) CLUSTER BY (data_base, contrato_sk)
COMMENT 'Piloto C08: fato snapshot diária da posição das parcelas em aberto, uma linha por (data_base, contrato)';

INSERT OVERWRITE {catalogo_piloto}.gold.fact_posicao_parcela
SELECT cast(date_format(p.data_base, 'yyyyMMdd') AS INT), p.data_base, coalesce(k.contrato_sk, -1),
       coalesce(d.cliente_sk, -1),
       p.contrato_id, p.numero_parcela, cast(date_format(p.data_vencimento, 'yyyyMMdd') AS INT), p.data_vencimento,
       p.status, p.dias_atraso, p.valor_principal, p.valor_juros, p.valor_multa, p.valor_saldo_devedor
  FROM {catalogo_piloto}.silver.posicao p
  LEFT JOIN {catalogo_piloto}.gold.dim_contrato k ON k.contrato_id = p.contrato_id AND k.contrato_sk <> -1
  LEFT JOIN {catalogo_piloto}.gold.dim_cliente d ON d.cliente_id = k.cliente_id AND d.cliente_sk <> -1
    AND p.data_base BETWEEN d.vigente_de AND d.vigente_ate;

CREATE TABLE IF NOT EXISTS {catalogo_piloto}.gold.fact_pagamento (
  pagamento_id STRING COMMENT 'Identificador do pagamento (chave do fato)',
  data_sk INT COMMENT 'Data do pagamento (dim_data)',
  data_pagamento DATE COMMENT 'Data do pagamento',
  contrato_sk BIGINT COMMENT 'Contrato (dim_contrato; -1 = contrato fora da dimensão)',
  cliente_sk BIGINT COMMENT 'Versão do cliente vigente na data do pagamento (dim_cliente; -1 = não identificado)',
  contrato_id STRING COMMENT 'Contrato na origem (dimensão degenerada)',
  numero_parcela INT COMMENT 'Parcela paga',
  tipo_movimento STRING COMMENT 'PAGAMENTO ou ESTORNO',
  forma_pagamento STRING COMMENT 'Forma de pagamento; nula no estorno',
  valor_pago DECIMAL(18,2) COMMENT 'Valor pago, em BRL (aditivo; negativo no estorno)'
) CLUSTER BY (data_pagamento)
COMMENT 'Piloto C08: fato transacional dos pagamentos e estornos, uma linha por pagamento';

INSERT OVERWRITE {catalogo_piloto}.gold.fact_pagamento
SELECT p.pagamento_id, cast(date_format(p.data_pagamento, 'yyyyMMdd') AS INT), p.data_pagamento,
       coalesce(k.contrato_sk, -1), coalesce(d.cliente_sk, -1),
       p.contrato_id, p.numero_parcela, p.tipo_movimento, p.forma_pagamento, p.valor_pago
  FROM {catalogo_piloto}.silver.pagamento p
  LEFT JOIN {catalogo_piloto}.gold.dim_contrato k ON k.contrato_id = p.contrato_id AND k.contrato_sk <> -1
  LEFT JOIN {catalogo_piloto}.gold.dim_cliente d ON d.cliente_id = k.cliente_id AND d.cliente_sk <> -1
    AND p.data_pagamento BETWEEN d.vigente_de AND d.vigente_ate;

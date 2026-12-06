-- GERADO por dominios/piloto_credito/gerar_medalhao.py: não edite, mude o gerador e rode `gerar`.
-- {catalogo_piloto} e {origem_a} a {origem_d} são apelidos (R10): o nome real entra só na execução.

CREATE TABLE IF NOT EXISTS {catalogo_piloto}.dq.quarentena (
  origem STRING COMMENT 'Apelido da base de origem (origem_a a origem_d)',
  regras ARRAY<STRING> COMMENT 'Regras de erro do catálogo que a linha reprovou (nome estável, P09)',
  data_ref DATE COMMENT 'Data de referência da linha (coluna_data do catálogo da base)',
  chave STRING COMMENT 'Chave natural da linha, como texto',
  registro STRING COMMENT 'A linha inteira da origem, em JSON',
  processado_em TIMESTAMP COMMENT 'Quando a barreira rodou'
) CLUSTER BY (origem, data_ref)
COMMENT 'Piloto C08: linhas barradas pelas regras de erro, uma por linha de origem, com todos os motivos';

INSERT OVERWRITE {catalogo_piloto}.dq.quarentena
SELECT 'origem_a' AS origem, regras, data_cadastro AS data_ref, coalesce(cast(cliente_id AS STRING), '') AS chave,
         to_json(struct(cliente_id, cpf, nome, data_nascimento, uf, renda_mensal, data_cadastro, segmento)) AS registro, current_timestamp() AS processado_em
  FROM (SELECT *, filter(array(IF(coalesce((data_nascimento <= current_date()), false), NULL, 'nascimento_no_futuro')), x -> x IS NOT NULL) AS regras FROM {origem_a})
  WHERE size(regras) > 0
UNION ALL
SELECT 'origem_b' AS origem, regras, data_contratacao AS data_ref, coalesce(cast(contrato_id AS STRING), '') AS chave,
         to_json(struct(contrato_id, cliente_id, produto, data_contratacao, valor_contratado, taxa_mensal, prazo_meses, valor_parcela, canal, moeda)) AS registro, current_timestamp() AS processado_em
  FROM (SELECT *, filter(array(IF(coalesce((moeda = 'BRL'), false), NULL, 'moeda_invalida'), IF(coalesce((valor_contratado > 0), false), NULL, 'valor_contratado_negativo')), x -> x IS NOT NULL) AS regras FROM {origem_b})
  WHERE size(regras) > 0
UNION ALL
SELECT 'origem_c' AS origem, regras, data_base AS data_ref, coalesce(cast(data_base AS STRING), '') || '|' || coalesce(cast(contrato_id AS STRING), '') AS chave,
         to_json(struct(data_base, contrato_id, numero_parcela, data_vencimento, valor_principal, valor_juros, valor_multa, valor_saldo_devedor, dias_atraso, status)) AS registro, current_timestamp() AS processado_em
  FROM (SELECT *, filter(array(IF(coalesce(contrato_id IS NOT NULL, false), NULL, 'contrato_nulo'), IF(coalesce((abs(valor_saldo_devedor - (valor_principal + valor_juros + valor_multa)) <= 0.01), false), NULL, 'saldo_inconsistente'), IF(coalesce((dias_atraso >= 0), false), NULL, 'atraso_negativo')), x -> x IS NOT NULL) AS regras FROM {origem_c})
  WHERE size(regras) > 0
UNION ALL
SELECT 'origem_d' AS origem, regras, coalesce(try_to_date(data_pagamento, 'dd/MM/yyyy'), try_to_date(data_pagamento, 'yyyy-MM-dd')) AS data_ref, coalesce(cast(pagamento_id AS STRING), '') AS chave,
         to_json(struct(pagamento_id, contrato_id, numero_parcela, data_pagamento, valor_pago, forma_pagamento)) AS registro, current_timestamp() AS processado_em
  FROM (SELECT *, filter(array(IF(coalesce((coalesce(try_to_date(data_pagamento, 'dd/MM/yyyy'), try_to_date(data_pagamento, 'yyyy-MM-dd')) IS NOT NULL), false), NULL, 'data_pagamento_invalida'), IF(coalesce((valor_pago >= 0 OR forma_pagamento = 'ESTORNO'), false), NULL, 'pagamento_negativo_sem_estorno'), IF(coalesce((coalesce(try_to_date(data_pagamento, 'dd/MM/yyyy'), try_to_date(data_pagamento, 'yyyy-MM-dd')) <= current_date()), false), NULL, 'pagamento_no_futuro')), x -> x IS NOT NULL) AS regras FROM {origem_d})
  WHERE size(regras) > 0;

CREATE TABLE IF NOT EXISTS {catalogo_piloto}.silver.cliente (
  cliente_id STRING COMMENT 'Identificador do cliente na origem',
  cpf STRING COMMENT 'CPF (dado pessoal); nulo é aviso cpf_nulo',
  nome STRING COMMENT 'Nome (dado pessoal)',
  data_nascimento DATE COMMENT 'Data de nascimento (dado pessoal)',
  uf STRING COMMENT 'UF do cliente',
  renda_mensal DECIMAL(18,2) COMMENT 'Renda mensal declarada, em BRL',
  data_cadastro DATE COMMENT 'Data do cadastro',
  segmento STRING COMMENT 'Segmento do cliente'
) CLUSTER BY (cliente_id)
COMMENT 'Piloto C08: Clientes aptos (sem regra de erro), uma linha por cliente_id: a duplicata do cadastro sai pela ordem da data de cadastro mais recente';

INSERT OVERWRITE {catalogo_piloto}.silver.cliente
SELECT cliente_id, cpf, nome, data_nascimento, uf, cast(renda_mensal AS DECIMAL(18,2)), data_cadastro, segmento
  FROM (SELECT * FROM (SELECT *, row_number() OVER (PARTITION BY cliente_id ORDER BY data_cadastro DESC, cpf IS NULL, nome, data_nascimento) AS _n
    FROM (SELECT * FROM {origem_a} WHERE coalesce((data_nascimento <= current_date()), false))) WHERE _n = 1);

CREATE TABLE IF NOT EXISTS {catalogo_piloto}.silver.contrato (
  contrato_id STRING COMMENT 'Identificador do contrato',
  cliente_id STRING COMMENT 'Cliente do contrato; sem cadastro vira o membro não identificado na gold',
  produto STRING COMMENT 'Produto de crédito',
  data_contratacao DATE COMMENT 'Data da contratação',
  valor_contratado DECIMAL(18,2) COMMENT 'Valor contratado, em BRL',
  taxa_mensal DECIMAL(10,6) COMMENT 'Taxa de juros ao mês',
  prazo_meses INT COMMENT 'Prazo em meses',
  valor_parcela DECIMAL(18,2) COMMENT 'Valor da parcela, em BRL',
  canal STRING COMMENT 'Canal de venda',
  moeda STRING COMMENT 'Moeda (só BRL passa na barreira)'
) CLUSTER BY (contrato_id)
COMMENT 'Piloto C08: Contratos aptos (moeda BRL e valor contratado positivo), um por contrato_id';

INSERT OVERWRITE {catalogo_piloto}.silver.contrato
SELECT contrato_id, cliente_id, produto, data_contratacao, cast(valor_contratado AS DECIMAL(18,2)), cast(taxa_mensal AS DECIMAL(10,6)), prazo_meses, cast(valor_parcela AS DECIMAL(18,2)), canal, moeda
  FROM (SELECT * FROM {origem_b} WHERE coalesce((moeda = 'BRL'), false) AND coalesce((valor_contratado > 0), false));

CREATE TABLE IF NOT EXISTS {catalogo_piloto}.silver.posicao (
  data_base DATE COMMENT 'Data da foto',
  contrato_id STRING COMMENT 'Contrato da parcela',
  numero_parcela INT COMMENT 'Número da parcela em aberto',
  data_vencimento DATE COMMENT 'Vencimento da parcela',
  valor_principal DECIMAL(18,2) COMMENT 'Principal em aberto, em BRL',
  valor_juros DECIMAL(18,2) COMMENT 'Juros, em BRL',
  valor_multa DECIMAL(18,2) COMMENT 'Multa, em BRL',
  valor_saldo_devedor DECIMAL(18,2) COMMENT 'Saldo devedor = principal + juros + multa (semiaditivo: não some entre dias)',
  dias_atraso INT COMMENT 'Dias de atraso na data da foto',
  status STRING COMMENT 'EM_DIA, ATRASADO ou RENEGOCIADO'
) CLUSTER BY (data_base, contrato_id)
COMMENT 'Piloto C08: Posição diária das parcelas em aberto, apta, uma linha por (data_base, contrato_id)';

INSERT OVERWRITE {catalogo_piloto}.silver.posicao
SELECT data_base, contrato_id, numero_parcela, data_vencimento, cast(valor_principal AS DECIMAL(18,2)), cast(valor_juros AS DECIMAL(18,2)), cast(valor_multa AS DECIMAL(18,2)), cast(valor_saldo_devedor AS DECIMAL(18,2)), dias_atraso, status
  FROM (SELECT * FROM (SELECT *, row_number() OVER (PARTITION BY data_base, contrato_id ORDER BY numero_parcela, valor_saldo_devedor DESC, data_vencimento) AS _n
    FROM (SELECT * FROM {origem_c} WHERE coalesce(contrato_id IS NOT NULL, false) AND coalesce((abs(valor_saldo_devedor - (valor_principal + valor_juros + valor_multa)) <= 0.01), false) AND coalesce((dias_atraso >= 0), false))) WHERE _n = 1);

CREATE TABLE IF NOT EXISTS {catalogo_piloto}.silver.pagamento (
  pagamento_id STRING COMMENT 'Identificador do pagamento',
  contrato_id STRING COMMENT 'Contrato pago',
  numero_parcela INT COMMENT 'Parcela paga',
  data_pagamento DATE COMMENT 'Data do pagamento (dd/MM/yyyy ou yyyy-MM-dd na origem)',
  tipo_movimento STRING COMMENT 'PAGAMENTO ou ESTORNO (a origem marca o estorno na forma de pagamento)',
  forma_pagamento STRING COMMENT 'Forma de pagamento; nula no estorno',
  valor_pago DECIMAL(18,2) COMMENT 'Valor pago, em BRL; negativo só no estorno'
) CLUSTER BY (data_pagamento)
COMMENT 'Piloto C08: Pagamentos e estornos aptos, um por pagamento_id, com a data convertida e o tipo do movimento';

INSERT OVERWRITE {catalogo_piloto}.silver.pagamento
SELECT pagamento_id, contrato_id, numero_parcela, coalesce(try_to_date(data_pagamento, 'dd/MM/yyyy'), try_to_date(data_pagamento, 'yyyy-MM-dd')), CASE WHEN forma_pagamento = 'ESTORNO' THEN 'ESTORNO' ELSE 'PAGAMENTO' END, CASE WHEN forma_pagamento = 'ESTORNO' THEN NULL ELSE forma_pagamento END, cast(round(valor_pago, 2) AS DECIMAL(18,2))
  FROM (SELECT * FROM (SELECT *, row_number() OVER (PARTITION BY pagamento_id ORDER BY data_pagamento, valor_pago DESC, forma_pagamento) AS _n
    FROM (SELECT * FROM {origem_d} WHERE coalesce((coalesce(try_to_date(data_pagamento, 'dd/MM/yyyy'), try_to_date(data_pagamento, 'yyyy-MM-dd')) IS NOT NULL), false) AND coalesce((valor_pago >= 0 OR forma_pagamento = 'ESTORNO'), false) AND coalesce((coalesce(try_to_date(data_pagamento, 'dd/MM/yyyy'), try_to_date(data_pagamento, 'yyyy-MM-dd')) <= current_date()), false))) WHERE _n = 1);

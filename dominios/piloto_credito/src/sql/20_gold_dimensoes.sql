-- GERADO por dominios/piloto_credito/gerar_medalhao.py: não edite, mude o gerador e rode `gerar`.
-- {catalogo_piloto} e {origem_a} a {origem_d} são apelidos (R10): o nome real entra só na execução.

CREATE TABLE IF NOT EXISTS {catalogo_piloto}.gold.dim_data (
  data_sk INT COMMENT 'Chave da data, no formato AAAAMMDD',
  data DATE COMMENT 'Data',
  ano INT COMMENT 'Ano',
  mes INT COMMENT 'Mês (1 a 12)',
  dia INT COMMENT 'Dia do mês',
  ano_mes STRING COMMENT 'Ano e mês, AAAA-MM',
  dia_semana STRING COMMENT 'Dia da semana, em português',
  fim_de_mes BOOLEAN COMMENT 'Último dia do mês'
) COMMENT 'Piloto C08: dimensão de datas, do menor ao maior dia usado pelos fatos e pelos contratos';

INSERT OVERWRITE {catalogo_piloto}.gold.dim_data
SELECT cast(date_format(d, 'yyyyMMdd') AS INT), d, year(d), month(d), day(d), date_format(d, 'yyyy-MM'),
       element_at(array('domingo', 'segunda', 'terça', 'quarta', 'quinta', 'sexta', 'sábado'), dayofweek(d)),
       d = last_day(d)
  FROM (SELECT explode(sequence(min(d), max(d))) AS d FROM (
    SELECT data_base AS d FROM {catalogo_piloto}.silver.posicao UNION ALL SELECT data_vencimento FROM {catalogo_piloto}.silver.posicao
    UNION ALL SELECT data_pagamento FROM {catalogo_piloto}.silver.pagamento UNION ALL SELECT data_contratacao FROM {catalogo_piloto}.silver.contrato));

CREATE TABLE IF NOT EXISTS {catalogo_piloto}.gold.dim_cliente (
  cliente_sk BIGINT COMMENT 'Chave substituta da versão do cliente (-1 = não identificado, L87); a ontologia liga por ela, nunca pelo CPF',
  cliente_id STRING COMMENT 'Identificador do cliente na origem (chave natural e durável)',
  cpf STRING COMMENT 'CPF (dado pessoal)',
  nome STRING COMMENT 'Nome (dado pessoal)',
  data_nascimento DATE COMMENT 'Data de nascimento (dado pessoal)',
  uf STRING COMMENT 'UF do cliente',
  segmento STRING COMMENT 'Segmento do cliente',
  renda_mensal DECIMAL(18,2) COMMENT 'Renda mensal declarada, em BRL',
  data_cadastro DATE COMMENT 'Data do cadastro',
  hash_atributos STRING COMMENT 'Hash dos atributos, para detectar mudança (SCD2)',
  vigente_de DATE COMMENT 'Início da vigência da versão',
  vigente_ate DATE COMMENT 'Fim da vigência (9999-12-31 na versão atual)',
  atual BOOLEAN COMMENT 'Versão atual do cliente'
) CLUSTER BY (cliente_id)
COMMENT 'Piloto C08: dimensão conformada de clientes, SCD2 (D-003); a primeira versão vale desde 1900-01-01';

MERGE INTO {catalogo_piloto}.gold.dim_cliente d
USING {catalogo_piloto}.silver.cliente s
  ON d.cliente_id = s.cliente_id AND d.atual AND d.cliente_sk <> -1
WHEN MATCHED AND d.hash_atributos <> sha2(to_json(struct(s.cpf, s.nome, s.data_nascimento, s.uf, s.segmento, s.renda_mensal, s.data_cadastro)), 256)
  THEN UPDATE SET atual = false, vigente_ate = date_sub(current_date(), 1);

INSERT INTO {catalogo_piloto}.gold.dim_cliente
SELECT xxhash64(s.cliente_id, v.vigente_de), s.cliente_id, s.cpf, s.nome, s.data_nascimento, s.uf, s.segmento,
       s.renda_mensal, s.data_cadastro, sha2(to_json(struct(s.cpf, s.nome, s.data_nascimento, s.uf, s.segmento, s.renda_mensal, s.data_cadastro)), 256), v.vigente_de, DATE'9999-12-31', true
  FROM {catalogo_piloto}.silver.cliente s
  LEFT JOIN (SELECT cliente_id, max(atual) AS tem_atual FROM {catalogo_piloto}.gold.dim_cliente WHERE cliente_sk <> -1 GROUP BY 1) h
    ON h.cliente_id = s.cliente_id
  JOIN LATERAL (SELECT IF(h.cliente_id IS NULL, DATE'1900-01-01', current_date()) AS vigente_de) v
  WHERE h.tem_atual IS NULL OR NOT h.tem_atual;

INSERT INTO {catalogo_piloto}.gold.dim_cliente
SELECT -1, 'NAO_IDENTIFICADO', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, DATE'1900-01-01', DATE'9999-12-31', true
  WHERE NOT EXISTS (SELECT 1 FROM {catalogo_piloto}.gold.dim_cliente WHERE cliente_sk = -1);

CREATE TABLE IF NOT EXISTS {catalogo_piloto}.gold.dim_contrato (
  contrato_sk BIGINT COMMENT 'Chave substituta do contrato (-1 = não identificado, L87)',
  contrato_id STRING COMMENT 'Identificador do contrato na origem',
  cliente_id STRING COMMENT 'Cliente do contrato (chave natural); o fato liga pela versão da dim_cliente',
  cliente_identificado BOOLEAN COMMENT 'O cliente do contrato existe na dim_cliente (falso = aviso contrato_sem_cliente)',
  produto STRING COMMENT 'Produto de crédito',
  canal STRING COMMENT 'Canal de venda',
  data_contratacao DATE COMMENT 'Data da contratação',
  valor_contratado DECIMAL(18,2) COMMENT 'Valor contratado, em BRL',
  taxa_mensal DECIMAL(10,6) COMMENT 'Taxa de juros ao mês',
  prazo_meses INT COMMENT 'Prazo em meses',
  valor_parcela DECIMAL(18,2) COMMENT 'Valor da parcela, em BRL'
) CLUSTER BY (contrato_id)
COMMENT 'Piloto C08: dimensão conformada de contratos, SCD1, com o produto como atributo';

INSERT OVERWRITE {catalogo_piloto}.gold.dim_contrato
SELECT xxhash64(c.contrato_id), c.contrato_id, c.cliente_id, d.cliente_id IS NOT NULL,
       c.produto, c.canal, c.data_contratacao, c.valor_contratado, c.taxa_mensal, c.prazo_meses, c.valor_parcela
  FROM {catalogo_piloto}.silver.contrato c
  LEFT JOIN (SELECT DISTINCT cliente_id FROM {catalogo_piloto}.gold.dim_cliente WHERE cliente_sk <> -1) d ON d.cliente_id = c.cliente_id
UNION ALL
SELECT -1, 'NAO_IDENTIFICADO', NULL, false, NULL, NULL, NULL, NULL, NULL, NULL, NULL;

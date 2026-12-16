# Databricks notebook source
# MAGIC %md
# MAGIC # pos_venda · 20 · Gold · dimensões do star schema
# MAGIC Atualiza as dimensões a partir da `silver.pendencia_atual`. Na primeira execução cria cada tabela e declara a **PRIMARY KEY**
# MAGIC (informativa no Unity Catalog) com **RELY**: a chave é única por construção (`xxhash64` da chave de negócio, conferido por
# MAGIC `governanca/aplicar_rely.py verificar`), e o RELY deixa o otimizador eliminar junções com dimensões que a consulta não usa.
# MAGIC Nas execuções seguintes faz `INSERT OVERWRITE`, que mantém a tabela e as constraints. Toda dimensão termina com
# MAGIC `_carga_ts`, o momento da regravação (N107).
# MAGIC As chaves substitutas são `xxhash64(chave de negócio)`: estáveis entre execuções, então a fato histórica continua válida.

# COMMAND ----------

import json

CAT = "pos_venda"
DIMS = [
    ('dim_cliente', 'cliente_sk', 'Dimensao cliente (cadastro padronizado). SK = xxhash64(cliente_id).', """
SELECT
  xxhash64(cliente_id) AS cliente_sk,
  cliente_id, cliente_nome, cliente_cpf, NOT dq_cpf_invalido AS cliente_cpf_valido,
  cliente_rg, cliente_rg_orgao_emissor, cliente_rg_uf_emissor, cliente_rg_data_emissao,
  cliente_data_nascimento, cliente_idade,
  CASE WHEN cliente_idade < 30 THEN '18-29' WHEN cliente_idade < 40 THEN '30-39' WHEN cliente_idade < 50 THEN '40-49'
       WHEN cliente_idade < 60 THEN '50-59' ELSE '60+' END AS cliente_faixa_etaria,
  cliente_sexo, cliente_estado_civil, cliente_profissao, cliente_renda_faixa, cliente_fumante,
  cliente_email, cliente_celular, cliente_telefone_fixo,
  cliente_logradouro, cliente_numero, cliente_complemento, cliente_bairro, cliente_cidade, cliente_uf, cliente_cep,
  cliente_endereco_completo, cliente_data_cadastro
FROM pos_venda.silver.pendencia_atual
QUALIFY row_number() OVER (PARTITION BY cliente_id ORDER BY data_extracao DESC, pendencia_id) = 1
"""),
    ('dim_apolice', 'apolice_sk', 'Dimensao apolice de vida (vigencia, capital, premio, endossos, beneficiarios).', """
SELECT
  xxhash64(numero_apolice) AS apolice_sk,
  numero_apolice, status_apolice, data_emissao, data_inicio_vigencia, data_fim_vigencia_atual, dia_vencimento,
  capital_segurado_principal, capital_segurado_total, valor_premio_periodico,
  possui_ipta, possui_ifpd, possui_doencas_graves, possui_dit, possui_assistencia_funeral, qtd_coberturas,
  qtd_endossos, numero_ultimo_endosso, tipo_ultimo_endosso, data_ultimo_endosso,
  qtd_beneficiarios, parentesco_beneficiario_principal
FROM pos_venda.silver.pendencia_atual
QUALIFY row_number() OVER (PARTITION BY numero_apolice ORDER BY data_extracao DESC, pendencia_id) = 1
"""),
    ('dim_produto', 'produto_sk', 'Dimensao produto de seguro de vida.', """
SELECT xxhash64(produto_codigo) AS produto_sk, produto_codigo, produto_nome, categoria_produto, ramo,
       cobertura_principal_codigo, cobertura_principal_nome
FROM pos_venda.silver.pendencia_atual
QUALIFY row_number() OVER (PARTITION BY produto_codigo ORDER BY data_extracao DESC, pendencia_id) = 1
"""),
    ('dim_cobertura', 'cobertura_sk', 'Dimensao cobertura (catalogo fixo de coberturas de vida).', """
SELECT xxhash64(cobertura_codigo) AS cobertura_sk, cobertura_codigo, cobertura_nome, grupo_cobertura
FROM VALUES
  ('MORTE', 'Morte (natural ou acidental)', 'MORTE'),
  ('IPTA', 'Invalidez Permanente Total por Acidente', 'INVALIDEZ'),
  ('IFPD', 'Invalidez Funcional Permanente Total por Doenca', 'INVALIDEZ'),
  ('DGR', 'Doencas Graves', 'DOENCAS_GRAVES'),
  ('DIT', 'Diaria por Incapacidade Temporaria', 'INCAPACIDADE_TEMPORARIA'),
  ('AFU', 'Assistencia Funeral', 'ASSISTENCIA')
  AS t(cobertura_codigo, cobertura_nome, grupo_cobertura)
"""),
    ('bridge_apolice_cobertura', 'apolice_sk, cobertura_sk, papel_cobertura', 'Ponte N:N entre apolice e cobertura, com papel (principal/adicional) e capital da cobertura. PK composta.', """
WITH ap AS (
  SELECT numero_apolice, cobertura_principal_codigo, capital_segurado_principal,
         possui_ipta, possui_ifpd, possui_doencas_graves, possui_dit, possui_assistencia_funeral
  FROM pos_venda.silver.pendencia_atual
  QUALIFY row_number() OVER (PARTITION BY numero_apolice ORDER BY data_extracao DESC, pendencia_id) = 1
)
SELECT xxhash64(numero_apolice) AS apolice_sk, xxhash64(cobertura_principal_codigo) AS cobertura_sk,
       'PRINCIPAL' AS papel_cobertura, CAST(capital_segurado_principal AS DECIMAL(14,2)) AS capital_segurado_cobertura FROM ap
UNION ALL SELECT xxhash64(numero_apolice), xxhash64('IPTA'), 'ADICIONAL', CAST(capital_segurado_principal * 1.0 AS DECIMAL(14,2)) FROM ap WHERE possui_ipta
UNION ALL SELECT xxhash64(numero_apolice), xxhash64('IFPD'), 'ADICIONAL', CAST(capital_segurado_principal * 0.5 AS DECIMAL(14,2)) FROM ap WHERE possui_ifpd
UNION ALL SELECT xxhash64(numero_apolice), xxhash64('DGR'), 'ADICIONAL', CAST(capital_segurado_principal * 0.3 AS DECIMAL(14,2)) FROM ap WHERE possui_doencas_graves
UNION ALL SELECT xxhash64(numero_apolice), xxhash64('DIT'), 'ADICIONAL', CAST(NULL AS DECIMAL(14,2)) FROM ap WHERE possui_dit
UNION ALL SELECT xxhash64(numero_apolice), xxhash64('AFU'), 'ADICIONAL', CAST(NULL AS DECIMAL(14,2)) FROM ap WHERE possui_assistencia_funeral
"""),
    ('dim_corretor', 'corretor_sk', 'Dimensao corretor, com membro NAO_INFORMADO para vendas sem corretor (digital e televendas).', """
SELECT * FROM (
  SELECT xxhash64(corretor_id) AS corretor_sk, corretor_id, corretor_nome, corretor_tipo_pessoa, corretor_documento,
         corretor_registro_susep, corretor_regional, corretor_comissao_pct, corretor_status, corretor_data_credenciamento
  FROM pos_venda.silver.pendencia_atual
  WHERE corretor_id IS NOT NULL
  QUALIFY row_number() OVER (PARTITION BY corretor_id ORDER BY data_extracao DESC, pendencia_id) = 1
)
UNION ALL
SELECT xxhash64('NAO_INFORMADO'), 'NAO_INFORMADO', 'Venda sem corretor', CAST(NULL AS STRING), CAST(NULL AS STRING),
       CAST(NULL AS STRING), CAST(NULL AS STRING), CAST(NULL AS DECIMAL(5,2)), CAST(NULL AS STRING), CAST(NULL AS DATE)
"""),
    ('dim_ponto_venda', 'ponto_venda_sk', 'Dimensao ponto de venda (escritorio, agencia bancaria, plataforma digital, televendas).', """
SELECT xxhash64(ponto_venda_codigo) AS ponto_venda_sk, ponto_venda_codigo, ponto_venda_nome, ponto_venda_tipo, canal_venda,
       ponto_venda_cidade, ponto_venda_uf, ponto_venda_regional
FROM pos_venda.silver.pendencia_atual
QUALIFY row_number() OVER (PARTITION BY ponto_venda_codigo ORDER BY data_extracao DESC, pendencia_id) = 1
"""),
    ('dim_periodicidade', 'periodicidade_sk', 'Dimensao periodicidade de pagamento do premio (catalogo fixo).', """
SELECT xxhash64(periodicidade_pagamento) AS periodicidade_sk, periodicidade_pagamento, meses_periodicidade,
       CAST(12 / meses_periodicidade AS INT) AS parcelas_por_ano
FROM VALUES ('MENSAL', 1), ('TRIMESTRAL', 3), ('SEMESTRAL', 6), ('ANUAL', 12) AS t(periodicidade_pagamento, meses_periodicidade)
"""),
    ('dim_forma_pagamento', 'forma_pagamento_sk', 'Dimensao forma de pagamento (catalogo fixo).', """
SELECT xxhash64(forma_pagamento) AS forma_pagamento_sk, forma_pagamento, grupo_forma_pagamento
FROM VALUES ('DEBITO_CONTA', 'AUTOMATICO'), ('PIX_AUTOMATICO', 'AUTOMATICO'), ('CARTAO_CREDITO', 'CARTAO'), ('BOLETO', 'BOLETO')
  AS t(forma_pagamento, grupo_forma_pagamento)
"""),
    ('dim_status_cobranca', 'status_cobranca_sk', 'Dimensao status de cobranca (ciclo de vida da pendencia, incluindo PAGA).', """
SELECT xxhash64(status_cobranca) AS status_cobranca_sk, status_cobranca, fase_cobranca, ordem_fase, em_aberto
FROM VALUES
  ('PENDENTE', 'INICIAL', 1, true), ('EM_COBRANCA', 'INTERNA', 2, true), ('PROMESSA_PAGAMENTO', 'NEGOCIACAO', 3, true),
  ('NEGOCIADO', 'NEGOCIACAO', 4, true), ('COBRANCA_EXTERNA', 'EXTERNA', 5, true), ('PAGA', 'ENCERRADA', 6, false),
  ('CANCELADO', 'ENCERRADA', 7, false)
  AS t(status_cobranca, fase_cobranca, ordem_fase, em_aberto)
"""),
    ('dim_motivo_pendencia', 'motivo_pendencia_sk', 'Dimensao motivo da pendencia (catalogo fixo, com agrupamento).', """
SELECT xxhash64(motivo_pendencia) AS motivo_pendencia_sk, motivo_pendencia, grupo_motivo
FROM VALUES
  ('SALDO_INSUFICIENTE', 'FINANCEIRO'), ('LIMITE_INSUFICIENTE', 'FINANCEIRO'), ('CARTAO_RECUSADO', 'FINANCEIRO'),
  ('BOLETO_NAO_PAGO', 'FINANCEIRO'), ('DADOS_BANCARIOS_INVALIDOS', 'CADASTRAL'), ('CONTA_ENCERRADA', 'CADASTRAL'),
  ('CARTAO_EXPIRADO', 'CADASTRAL'), ('AUTORIZACAO_DEBITO_CANCELADA', 'AUTORIZACAO'), ('AUTORIZACAO_PIX_REVOGADA', 'AUTORIZACAO'),
  ('BOLETO_NAO_RECEBIDO', 'OPERACIONAL') AS t(motivo_pendencia, grupo_motivo)
"""),
    ('dim_faixa_atraso', 'faixa_atraso_sk', 'Dimensao faixa de atraso (catalogo fixo, ordenado).', """
SELECT xxhash64(faixa_atraso) AS faixa_atraso_sk, faixa_atraso, descricao_faixa, dias_min, dias_max, ordem_faixa
FROM VALUES
  ('00_VENCE_HOJE', 'Vence hoje', 0, 0, 0), ('01_1_A_15', '1 a 15 dias', 1, 15, 1), ('02_16_A_30', '16 a 30 dias', 16, 30, 2),
  ('03_31_A_60', '31 a 60 dias', 31, 60, 3), ('04_61_A_90', '61 a 90 dias', 61, 90, 4),
  ('05_91_A_120', '91 a 120 dias', 91, 120, 5), ('06_ACIMA_120', 'Acima de 120 dias', 121, CAST(NULL AS INT), 6)
  AS t(faixa_atraso, descricao_faixa, dias_min, dias_max, ordem_faixa)
"""),
    ('dim_data', 'data_sk', 'Dimensao data (calendario 2015-2030), com feriado nacional, dia util e periodo contabil (N103). Papeis na fato: referencia, vencimento, emissao, entrada, ultima tentativa.', """
SELECT CAST(date_format(d, 'yyyyMMdd') AS INT) AS data_sk, d AS data, year(d) AS ano,
  CASE WHEN month(d) <= 6 THEN 1 ELSE 2 END AS semestre, quarter(d) AS trimestre, month(d) AS mes,
  element_at(array('Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'), month(d)) AS nome_mes,
  date_format(d, 'yyyy-MM') AS ano_mes, day(d) AS dia, ((dayofweek(d) + 5) % 7) + 1 AS dia_semana,
  element_at(array('Segunda-feira', 'Terça-feira', 'Quarta-feira', 'Quinta-feira', 'Sexta-feira', 'Sábado', 'Domingo'), ((dayofweek(d) + 5) % 7) + 1) AS nome_dia_semana,
  weekofyear(d) AS semana_ano, dayofweek(d) IN (1, 7) AS fim_de_semana, d = last_day(d) AS ultimo_dia_mes,
  feriado_nacional, ponto_facultativo, nome_feriado, dia_util,
  CASE WHEN dia_util THEN CAST(count_if(dia_util) OVER (PARTITION BY date_format(d, 'yyyy-MM') ORDER BY d) AS INT) END AS numero_dia_util_mes,
  dia_util AND d = max(CASE WHEN dia_util THEN d END) OVER (PARTITION BY date_format(d, 'yyyy-MM')) AS ultimo_dia_util_mes,
  date_format(d, 'yyyy-MM') AS periodo_contabil
FROM (
  SELECT c.d, coalesce(f.feriado_nacional, false) AS feriado_nacional, coalesce(f.ponto_facultativo, false) AS ponto_facultativo,
    f.nome_feriado, dayofweek(c.d) NOT IN (1, 7) AND NOT coalesce(f.feriado_nacional, false) AS dia_util
  FROM (SELECT explode(sequence(DATE'2015-01-01', DATE'2030-12-31', INTERVAL 1 DAY)) AS d) c
  LEFT JOIN (   -- feriados nacionais e pontos facultativos federais (carga_diaria/calendario.py, N103)
    SELECT data, bool_or(feriado_nacional) AS feriado_nacional, bool_or(NOT feriado_nacional) AS ponto_facultativo,
      array_join(collect_list(nome_feriado), ' / ') AS nome_feriado
    FROM (SELECT * FROM VALUES
    (DATE'2015-01-01', 'Confraternização Universal', true),
    (DATE'2015-02-16', 'Carnaval (ponto facultativo)', false),
    (DATE'2015-02-17', 'Carnaval (ponto facultativo)', false),
    (DATE'2015-02-18', 'Quarta-feira de Cinzas (ponto facultativo até as 14h)', false),
    (DATE'2015-04-03', 'Paixão de Cristo', true),
    (DATE'2015-04-21', 'Tiradentes', true),
    (DATE'2015-05-01', 'Dia Mundial do Trabalho', true),
    (DATE'2015-06-04', 'Corpus Christi (ponto facultativo)', false),
    (DATE'2015-09-07', 'Independência do Brasil', true),
    (DATE'2015-10-12', 'Nossa Senhora Aparecida', true),
    (DATE'2015-11-02', 'Finados', true),
    (DATE'2015-11-15', 'Proclamação da República', true),
    (DATE'2015-12-25', 'Natal', true),
    (DATE'2016-01-01', 'Confraternização Universal', true),
    (DATE'2016-02-08', 'Carnaval (ponto facultativo)', false),
    (DATE'2016-02-09', 'Carnaval (ponto facultativo)', false),
    (DATE'2016-02-10', 'Quarta-feira de Cinzas (ponto facultativo até as 14h)', false),
    (DATE'2016-03-25', 'Paixão de Cristo', true),
    (DATE'2016-04-21', 'Tiradentes', true),
    (DATE'2016-05-01', 'Dia Mundial do Trabalho', true),
    (DATE'2016-05-26', 'Corpus Christi (ponto facultativo)', false),
    (DATE'2016-09-07', 'Independência do Brasil', true),
    (DATE'2016-10-12', 'Nossa Senhora Aparecida', true),
    (DATE'2016-11-02', 'Finados', true),
    (DATE'2016-11-15', 'Proclamação da República', true),
    (DATE'2016-12-25', 'Natal', true),
    (DATE'2017-01-01', 'Confraternização Universal', true),
    (DATE'2017-02-27', 'Carnaval (ponto facultativo)', false),
    (DATE'2017-02-28', 'Carnaval (ponto facultativo)', false),
    (DATE'2017-03-01', 'Quarta-feira de Cinzas (ponto facultativo até as 14h)', false),
    (DATE'2017-04-14', 'Paixão de Cristo', true),
    (DATE'2017-04-21', 'Tiradentes', true),
    (DATE'2017-05-01', 'Dia Mundial do Trabalho', true),
    (DATE'2017-06-15', 'Corpus Christi (ponto facultativo)', false),
    (DATE'2017-09-07', 'Independência do Brasil', true),
    (DATE'2017-10-12', 'Nossa Senhora Aparecida', true),
    (DATE'2017-11-02', 'Finados', true),
    (DATE'2017-11-15', 'Proclamação da República', true),
    (DATE'2017-12-25', 'Natal', true),
    (DATE'2018-01-01', 'Confraternização Universal', true),
    (DATE'2018-02-12', 'Carnaval (ponto facultativo)', false),
    (DATE'2018-02-13', 'Carnaval (ponto facultativo)', false),
    (DATE'2018-02-14', 'Quarta-feira de Cinzas (ponto facultativo até as 14h)', false),
    (DATE'2018-03-30', 'Paixão de Cristo', true),
    (DATE'2018-04-21', 'Tiradentes', true),
    (DATE'2018-05-01', 'Dia Mundial do Trabalho', true),
    (DATE'2018-05-31', 'Corpus Christi (ponto facultativo)', false),
    (DATE'2018-09-07', 'Independência do Brasil', true),
    (DATE'2018-10-12', 'Nossa Senhora Aparecida', true),
    (DATE'2018-11-02', 'Finados', true),
    (DATE'2018-11-15', 'Proclamação da República', true),
    (DATE'2018-12-25', 'Natal', true),
    (DATE'2019-01-01', 'Confraternização Universal', true),
    (DATE'2019-03-04', 'Carnaval (ponto facultativo)', false),
    (DATE'2019-03-05', 'Carnaval (ponto facultativo)', false),
    (DATE'2019-03-06', 'Quarta-feira de Cinzas (ponto facultativo até as 14h)', false),
    (DATE'2019-04-19', 'Paixão de Cristo', true),
    (DATE'2019-04-21', 'Tiradentes', true),
    (DATE'2019-05-01', 'Dia Mundial do Trabalho', true),
    (DATE'2019-06-20', 'Corpus Christi (ponto facultativo)', false),
    (DATE'2019-09-07', 'Independência do Brasil', true),
    (DATE'2019-10-12', 'Nossa Senhora Aparecida', true),
    (DATE'2019-11-02', 'Finados', true),
    (DATE'2019-11-15', 'Proclamação da República', true),
    (DATE'2019-12-25', 'Natal', true),
    (DATE'2020-01-01', 'Confraternização Universal', true),
    (DATE'2020-02-24', 'Carnaval (ponto facultativo)', false),
    (DATE'2020-02-25', 'Carnaval (ponto facultativo)', false),
    (DATE'2020-02-26', 'Quarta-feira de Cinzas (ponto facultativo até as 14h)', false),
    (DATE'2020-04-10', 'Paixão de Cristo', true),
    (DATE'2020-04-21', 'Tiradentes', true),
    (DATE'2020-05-01', 'Dia Mundial do Trabalho', true),
    (DATE'2020-06-11', 'Corpus Christi (ponto facultativo)', false),
    (DATE'2020-09-07', 'Independência do Brasil', true),
    (DATE'2020-10-12', 'Nossa Senhora Aparecida', true),
    (DATE'2020-11-02', 'Finados', true),
    (DATE'2020-11-15', 'Proclamação da República', true),
    (DATE'2020-12-25', 'Natal', true),
    (DATE'2021-01-01', 'Confraternização Universal', true),
    (DATE'2021-02-15', 'Carnaval (ponto facultativo)', false),
    (DATE'2021-02-16', 'Carnaval (ponto facultativo)', false),
    (DATE'2021-02-17', 'Quarta-feira de Cinzas (ponto facultativo até as 14h)', false),
    (DATE'2021-04-02', 'Paixão de Cristo', true),
    (DATE'2021-04-21', 'Tiradentes', true),
    (DATE'2021-05-01', 'Dia Mundial do Trabalho', true),
    (DATE'2021-06-03', 'Corpus Christi (ponto facultativo)', false),
    (DATE'2021-09-07', 'Independência do Brasil', true),
    (DATE'2021-10-12', 'Nossa Senhora Aparecida', true),
    (DATE'2021-11-02', 'Finados', true),
    (DATE'2021-11-15', 'Proclamação da República', true),
    (DATE'2021-12-25', 'Natal', true),
    (DATE'2022-01-01', 'Confraternização Universal', true),
    (DATE'2022-02-28', 'Carnaval (ponto facultativo)', false),
    (DATE'2022-03-01', 'Carnaval (ponto facultativo)', false),
    (DATE'2022-03-02', 'Quarta-feira de Cinzas (ponto facultativo até as 14h)', false),
    (DATE'2022-04-15', 'Paixão de Cristo', true),
    (DATE'2022-04-21', 'Tiradentes', true),
    (DATE'2022-05-01', 'Dia Mundial do Trabalho', true),
    (DATE'2022-06-16', 'Corpus Christi (ponto facultativo)', false),
    (DATE'2022-09-07', 'Independência do Brasil', true),
    (DATE'2022-10-12', 'Nossa Senhora Aparecida', true),
    (DATE'2022-11-02', 'Finados', true),
    (DATE'2022-11-15', 'Proclamação da República', true),
    (DATE'2022-12-25', 'Natal', true),
    (DATE'2023-01-01', 'Confraternização Universal', true),
    (DATE'2023-02-20', 'Carnaval (ponto facultativo)', false),
    (DATE'2023-02-21', 'Carnaval (ponto facultativo)', false),
    (DATE'2023-02-22', 'Quarta-feira de Cinzas (ponto facultativo até as 14h)', false),
    (DATE'2023-04-07', 'Paixão de Cristo', true),
    (DATE'2023-04-21', 'Tiradentes', true),
    (DATE'2023-05-01', 'Dia Mundial do Trabalho', true),
    (DATE'2023-06-08', 'Corpus Christi (ponto facultativo)', false),
    (DATE'2023-09-07', 'Independência do Brasil', true),
    (DATE'2023-10-12', 'Nossa Senhora Aparecida', true),
    (DATE'2023-11-02', 'Finados', true),
    (DATE'2023-11-15', 'Proclamação da República', true),
    (DATE'2023-12-25', 'Natal', true),
    (DATE'2024-01-01', 'Confraternização Universal', true),
    (DATE'2024-02-12', 'Carnaval (ponto facultativo)', false),
    (DATE'2024-02-13', 'Carnaval (ponto facultativo)', false),
    (DATE'2024-02-14', 'Quarta-feira de Cinzas (ponto facultativo até as 14h)', false),
    (DATE'2024-03-29', 'Paixão de Cristo', true),
    (DATE'2024-04-21', 'Tiradentes', true),
    (DATE'2024-05-01', 'Dia Mundial do Trabalho', true),
    (DATE'2024-05-30', 'Corpus Christi (ponto facultativo)', false),
    (DATE'2024-09-07', 'Independência do Brasil', true),
    (DATE'2024-10-12', 'Nossa Senhora Aparecida', true),
    (DATE'2024-11-02', 'Finados', true),
    (DATE'2024-11-15', 'Proclamação da República', true),
    (DATE'2024-11-20', 'Dia Nacional de Zumbi e da Consciência Negra', true),
    (DATE'2024-12-25', 'Natal', true),
    (DATE'2025-01-01', 'Confraternização Universal', true),
    (DATE'2025-03-03', 'Carnaval (ponto facultativo)', false),
    (DATE'2025-03-04', 'Carnaval (ponto facultativo)', false),
    (DATE'2025-03-05', 'Quarta-feira de Cinzas (ponto facultativo até as 14h)', false),
    (DATE'2025-04-18', 'Paixão de Cristo', true),
    (DATE'2025-04-21', 'Tiradentes', true),
    (DATE'2025-05-01', 'Dia Mundial do Trabalho', true),
    (DATE'2025-06-19', 'Corpus Christi (ponto facultativo)', false),
    (DATE'2025-09-07', 'Independência do Brasil', true),
    (DATE'2025-10-12', 'Nossa Senhora Aparecida', true),
    (DATE'2025-11-02', 'Finados', true),
    (DATE'2025-11-15', 'Proclamação da República', true),
    (DATE'2025-11-20', 'Dia Nacional de Zumbi e da Consciência Negra', true),
    (DATE'2025-12-25', 'Natal', true),
    (DATE'2026-01-01', 'Confraternização Universal', true),
    (DATE'2026-02-16', 'Carnaval (ponto facultativo)', false),
    (DATE'2026-02-17', 'Carnaval (ponto facultativo)', false),
    (DATE'2026-02-18', 'Quarta-feira de Cinzas (ponto facultativo até as 14h)', false),
    (DATE'2026-04-03', 'Paixão de Cristo', true),
    (DATE'2026-04-21', 'Tiradentes', true),
    (DATE'2026-05-01', 'Dia Mundial do Trabalho', true),
    (DATE'2026-06-04', 'Corpus Christi (ponto facultativo)', false),
    (DATE'2026-09-07', 'Independência do Brasil', true),
    (DATE'2026-10-12', 'Nossa Senhora Aparecida', true),
    (DATE'2026-11-02', 'Finados', true),
    (DATE'2026-11-15', 'Proclamação da República', true),
    (DATE'2026-11-20', 'Dia Nacional de Zumbi e da Consciência Negra', true),
    (DATE'2026-12-25', 'Natal', true),
    (DATE'2027-01-01', 'Confraternização Universal', true),
    (DATE'2027-02-08', 'Carnaval (ponto facultativo)', false),
    (DATE'2027-02-09', 'Carnaval (ponto facultativo)', false),
    (DATE'2027-02-10', 'Quarta-feira de Cinzas (ponto facultativo até as 14h)', false),
    (DATE'2027-03-26', 'Paixão de Cristo', true),
    (DATE'2027-04-21', 'Tiradentes', true),
    (DATE'2027-05-01', 'Dia Mundial do Trabalho', true),
    (DATE'2027-05-27', 'Corpus Christi (ponto facultativo)', false),
    (DATE'2027-09-07', 'Independência do Brasil', true),
    (DATE'2027-10-12', 'Nossa Senhora Aparecida', true),
    (DATE'2027-11-02', 'Finados', true),
    (DATE'2027-11-15', 'Proclamação da República', true),
    (DATE'2027-11-20', 'Dia Nacional de Zumbi e da Consciência Negra', true),
    (DATE'2027-12-25', 'Natal', true),
    (DATE'2028-01-01', 'Confraternização Universal', true),
    (DATE'2028-02-28', 'Carnaval (ponto facultativo)', false),
    (DATE'2028-02-29', 'Carnaval (ponto facultativo)', false),
    (DATE'2028-03-01', 'Quarta-feira de Cinzas (ponto facultativo até as 14h)', false),
    (DATE'2028-04-14', 'Paixão de Cristo', true),
    (DATE'2028-04-21', 'Tiradentes', true),
    (DATE'2028-05-01', 'Dia Mundial do Trabalho', true),
    (DATE'2028-06-15', 'Corpus Christi (ponto facultativo)', false),
    (DATE'2028-09-07', 'Independência do Brasil', true),
    (DATE'2028-10-12', 'Nossa Senhora Aparecida', true),
    (DATE'2028-11-02', 'Finados', true),
    (DATE'2028-11-15', 'Proclamação da República', true),
    (DATE'2028-11-20', 'Dia Nacional de Zumbi e da Consciência Negra', true),
    (DATE'2028-12-25', 'Natal', true),
    (DATE'2029-01-01', 'Confraternização Universal', true),
    (DATE'2029-02-12', 'Carnaval (ponto facultativo)', false),
    (DATE'2029-02-13', 'Carnaval (ponto facultativo)', false),
    (DATE'2029-02-14', 'Quarta-feira de Cinzas (ponto facultativo até as 14h)', false),
    (DATE'2029-03-30', 'Paixão de Cristo', true),
    (DATE'2029-04-21', 'Tiradentes', true),
    (DATE'2029-05-01', 'Dia Mundial do Trabalho', true),
    (DATE'2029-05-31', 'Corpus Christi (ponto facultativo)', false),
    (DATE'2029-09-07', 'Independência do Brasil', true),
    (DATE'2029-10-12', 'Nossa Senhora Aparecida', true),
    (DATE'2029-11-02', 'Finados', true),
    (DATE'2029-11-15', 'Proclamação da República', true),
    (DATE'2029-11-20', 'Dia Nacional de Zumbi e da Consciência Negra', true),
    (DATE'2029-12-25', 'Natal', true),
    (DATE'2030-01-01', 'Confraternização Universal', true),
    (DATE'2030-03-04', 'Carnaval (ponto facultativo)', false),
    (DATE'2030-03-05', 'Carnaval (ponto facultativo)', false),
    (DATE'2030-03-06', 'Quarta-feira de Cinzas (ponto facultativo até as 14h)', false),
    (DATE'2030-04-19', 'Paixão de Cristo', true),
    (DATE'2030-04-21', 'Tiradentes', true),
    (DATE'2030-05-01', 'Dia Mundial do Trabalho', true),
    (DATE'2030-06-20', 'Corpus Christi (ponto facultativo)', false),
    (DATE'2030-09-07', 'Independência do Brasil', true),
    (DATE'2030-10-12', 'Nossa Senhora Aparecida', true),
    (DATE'2030-11-02', 'Finados', true),
    (DATE'2030-11-15', 'Proclamação da República', true),
    (DATE'2030-11-20', 'Dia Nacional de Zumbi e da Consciência Negra', true),
    (DATE'2030-12-25', 'Natal', true)
    AS f(data, nome_feriado, feriado_nacional)) GROUP BY data
  ) f ON f.data = c.d
)
"""),
    ('dim_apolice_versao', 'apolice_versao_sk', 'Dimensao apolice versionada (SCD2): uma linha por versao, com a vigencia [vigente_de, vigente_ate). A fato grava a versao vigente no dia (apolice_versao_sk) e a atual (apolice_sk).', """
WITH dia AS (
  SELECT numero_apolice, data_extracao, status_apolice, data_emissao, data_inicio_vigencia, data_fim_vigencia_atual, dia_vencimento, capital_segurado_principal, capital_segurado_total, valor_premio_periodico, possui_ipta, possui_ifpd, possui_doencas_graves, possui_dit, possui_assistencia_funeral, qtd_coberturas, qtd_endossos, numero_ultimo_endosso, tipo_ultimo_endosso, data_ultimo_endosso, qtd_beneficiarios, parentesco_beneficiario_principal
  FROM pos_venda.silver.pendencia_evento
  WHERE numero_apolice IS NOT NULL
  QUALIFY row_number() OVER (PARTITION BY numero_apolice, data_extracao ORDER BY pendencia_id, _silver_ts DESC) = 1
),
mudou AS (
  SELECT dia.*, lag(struct(status_apolice, data_emissao, data_inicio_vigencia, data_fim_vigencia_atual, dia_vencimento, capital_segurado_principal, capital_segurado_total, valor_premio_periodico, possui_ipta, possui_ifpd, possui_doencas_graves, possui_dit, possui_assistencia_funeral, qtd_coberturas, qtd_endossos, numero_ultimo_endosso, tipo_ultimo_endosso, data_ultimo_endosso, qtd_beneficiarios, parentesco_beneficiario_principal)) OVER (PARTITION BY numero_apolice ORDER BY data_extracao) AS _anterior FROM dia
),
inicio AS (
  SELECT * FROM mudou WHERE _anterior IS NULL OR NOT (struct(status_apolice, data_emissao, data_inicio_vigencia, data_fim_vigencia_atual, dia_vencimento, capital_segurado_principal, capital_segurado_total, valor_premio_periodico, possui_ipta, possui_ifpd, possui_doencas_graves, possui_dit, possui_assistencia_funeral, qtd_coberturas, qtd_endossos, numero_ultimo_endosso, tipo_ultimo_endosso, data_ultimo_endosso, qtd_beneficiarios, parentesco_beneficiario_principal) <=> _anterior)
)
SELECT xxhash64(numero_apolice, data_extracao) AS apolice_versao_sk, xxhash64(numero_apolice) AS apolice_sk, numero_apolice,
  status_apolice, data_emissao, data_inicio_vigencia, data_fim_vigencia_atual, dia_vencimento, capital_segurado_principal, capital_segurado_total, valor_premio_periodico, possui_ipta, possui_ifpd, possui_doencas_graves, possui_dit, possui_assistencia_funeral, qtd_coberturas, qtd_endossos, numero_ultimo_endosso, tipo_ultimo_endosso, data_ultimo_endosso, qtd_beneficiarios, parentesco_beneficiario_principal,
  data_extracao AS vigente_de,
  lead(data_extracao) OVER w AS vigente_ate,
  CAST(row_number() OVER w AS INT) AS versao,
  lead(data_extracao) OVER w IS NULL AS versao_atual
FROM inicio
WINDOW w AS (PARTITION BY numero_apolice ORDER BY data_extracao)
"""),
    ('dim_cliente_versao', 'cliente_versao_sk', 'Dimensao cliente versionada (SCD2), so com o perfil que muda no tempo e sem identificador pessoal: uma linha por versao, com a vigencia [vigente_de, vigente_ate).', """
WITH dia AS (
  SELECT cliente_id, data_extracao, CASE WHEN cliente_idade < 30 THEN '18-29' WHEN cliente_idade < 40 THEN '30-39' WHEN cliente_idade < 50 THEN '40-49'
       WHEN cliente_idade < 60 THEN '50-59' ELSE '60+' END AS cliente_faixa_etaria, cliente_sexo, cliente_estado_civil, cliente_profissao, cliente_renda_faixa, cliente_fumante, cliente_cidade, cliente_uf
  FROM pos_venda.silver.pendencia_evento
  WHERE cliente_id IS NOT NULL
  QUALIFY row_number() OVER (PARTITION BY cliente_id, data_extracao ORDER BY pendencia_id, _silver_ts DESC) = 1
),
mudou AS (
  SELECT dia.*, lag(struct(cliente_faixa_etaria, cliente_sexo, cliente_estado_civil, cliente_profissao, cliente_renda_faixa, cliente_fumante, cliente_cidade, cliente_uf)) OVER (PARTITION BY cliente_id ORDER BY data_extracao) AS _anterior FROM dia
),
inicio AS (
  SELECT * FROM mudou WHERE _anterior IS NULL OR NOT (struct(cliente_faixa_etaria, cliente_sexo, cliente_estado_civil, cliente_profissao, cliente_renda_faixa, cliente_fumante, cliente_cidade, cliente_uf) <=> _anterior)
)
SELECT xxhash64(cliente_id, data_extracao) AS cliente_versao_sk, xxhash64(cliente_id) AS cliente_sk,
  cliente_faixa_etaria, cliente_sexo, cliente_estado_civil, cliente_profissao, cliente_renda_faixa, cliente_fumante, cliente_cidade, cliente_uf,
  data_extracao AS vigente_de,
  lead(data_extracao) OVER w AS vigente_ate,
  CAST(row_number() OVER w AS INT) AS versao,
  lead(data_extracao) OVER w IS NULL AS versao_atual
FROM inicio
WINDOW w AS (PARTITION BY cliente_id ORDER BY data_extracao)
"""),
]
# descrição das colunas, de governanca/descricoes_colunas.py (L152)
DESCRICOES = {
    'dim_cliente': {
        '_carga_ts': 'Momento em que a linha foi gravada pela carga (na fato de movimentos, quando o movimento entrou; nas dimensões, a última regravação).',
        'cliente_bairro': 'Bairro do cliente. Dado pessoal (class.location).',
        'cliente_celular': 'Celular do cliente. Dado pessoal (class.phone_number): não exponha.',
        'cliente_cep': 'CEP do cliente (8 dígitos). Dado pessoal (class.location).',
        'cliente_cidade': 'Cidade do cliente. Dado pessoal (class.location); use em agregados.',
        'cliente_complemento': 'Complemento do endereço do cliente. Dado pessoal (class.street_address).',
        'cliente_cpf': 'CPF do cliente. Dado pessoal (class.br_cpf): não exponha.',
        'cliente_cpf_valido': 'Verdadeiro se o dígito verificador do CPF confere.',
        'cliente_data_cadastro': 'Data de cadastro do cliente.',
        'cliente_data_nascimento': 'Data de nascimento do cliente. Dado pessoal (class.date_of_birth).',
        'cliente_email': 'E-mail do cliente. Dado pessoal (class.email_address): não exponha.',
        'cliente_endereco_completo': 'Endereço completo do cliente. Dado pessoal (class.street_address): não exponha.',
        'cliente_estado_civil': 'Estado civil do cliente. Dado pessoal (class.marital_status).',
        'cliente_faixa_etaria': 'Faixa etária do cliente (preferir a idade exata em análises agregadas).',
        'cliente_fumante': 'Cliente declarou ser fumante. Dado de saúde (class.health_data): uso restrito.',
        'cliente_id': 'Identificador técnico do cliente (use para ligar pendências ao mesmo cliente).',
        'cliente_idade': 'Idade do cliente em anos no dia do evento (precisa ser 18 ou mais). Dado pessoal (class.age).',
        'cliente_logradouro': 'Logradouro do endereço do cliente. Dado pessoal (class.street_address).',
        'cliente_nome': 'Nome do cliente. Dado pessoal (class.name): não exponha em respostas.',
        'cliente_numero': 'Número do endereço do cliente. Dado pessoal (class.street_address).',
        'cliente_profissao': 'Profissão do cliente. Dado pessoal (class.employment_status).',
        'cliente_renda_faixa': 'Faixa de renda em salários mínimos. Dado pessoal (class.compensation).',
        'cliente_rg': 'RG do cliente. Dado pessoal (class.br_rg): não exponha.',
        'cliente_rg_data_emissao': 'Data de emissão do RG.',
        'cliente_rg_orgao_emissor': 'Órgão emissor do RG.',
        'cliente_rg_uf_emissor': 'UF emissora do RG.',
        'cliente_sexo': 'Sexo do cliente. Dado pessoal (class.gender): não use para decidir cobrança.',
        'cliente_sk': 'Chave substituta do cliente (xxhash64 de cliente_id) para dim_cliente.',
        'cliente_telefone_fixo': 'Telefone fixo do cliente. Dado pessoal (class.phone_number): não exponha.',
        'cliente_uf': 'UF do cliente (uma das 27 siglas; outra é barrada).',
        'data_extracao': 'Dia em que o evento foi extraído do sistema de origem (dia do evento).',
        'dq_cpf_invalido': 'Aviso de qualidade: CPF com dígito verificador inválido.',
        'pendencia_id': 'Identificador da pendência: PD + número da apólice sem prefixo + parcela com 3 dígitos.',
    },
    'dim_apolice': {
        '_carga_ts': 'Momento em que a linha foi gravada pela carga (na fato de movimentos, quando o movimento entrou; nas dimensões, a última regravação).',
        'apolice_sk': 'Chave substituta da apólice (xxhash64 do número) para dim_apolice.',
        'capital_segurado_principal': 'Capital segurado da cobertura principal em R$.',
        'capital_segurado_total': 'Capital segurado somando todas as coberturas em R$.',
        'data_emissao': 'Data de emissão da apólice.',
        'data_extracao': 'Dia em que o evento foi extraído do sistema de origem (dia do evento).',
        'data_fim_vigencia_atual': 'Fim da vigência atual da apólice.',
        'data_inicio_vigencia': 'Início da vigência da apólice.',
        'data_ultimo_endosso': 'Data do último endosso da apólice.',
        'dia_vencimento': 'Dia do mês em que as parcelas da apólice vencem.',
        'numero_apolice': 'Número da apólice de vida (ex.: VID000289125).',
        'numero_ultimo_endosso': 'Número do último endosso da apólice.',
        'parentesco_beneficiario_principal': 'Parentesco do beneficiário principal com o segurado.',
        'pendencia_id': 'Identificador da pendência: PD + número da apólice sem prefixo + parcela com 3 dígitos.',
        'possui_assistencia_funeral': 'Apólice tem assistência funeral.',
        'possui_dit': 'Apólice tem a cobertura DIT (diária por incapacidade temporária).',
        'possui_doencas_graves': 'Apólice tem a cobertura de doenças graves.',
        'possui_ifpd': 'Apólice tem a cobertura IFPD (invalidez funcional permanente por doença).',
        'possui_ipta': 'Apólice tem a cobertura IPTA (invalidez permanente total ou parcial por acidente).',
        'qtd_beneficiarios': 'Quantidade de beneficiários da apólice.',
        'qtd_coberturas': 'Quantidade de coberturas da apólice.',
        'qtd_endossos': 'Quantidade de endossos (alterações) da apólice.',
        'status_apolice': 'Status da apólice: ATIVA, SUSPENSA, REDUZIDA ou CANCELADA_INADIMPLENCIA.',
        'tipo_ultimo_endosso': 'Tipo do último endosso (ex.: ALTERACAO_CAPITAL, REAJUSTE_ANUAL).',
        'valor_premio_periodico': 'Valor do prêmio por parcela em R$.',
    },
    'dim_produto': {
        '_carga_ts': 'Momento em que a linha foi gravada pela carga (na fato de movimentos, quando o movimento entrou; nas dimensões, a última regravação).',
        'categoria_produto': 'Categoria do produto: TEMPORARIO, VITALICIO, FAMILIAR, RENDA, DOENCAS_GRAVES, PREMIUM ou RESGATAVEL.',
        'cobertura_principal_codigo': 'Código da cobertura principal do produto.',
        'cobertura_principal_nome': 'Nome da cobertura principal do produto.',
        'data_extracao': 'Dia em que o evento foi extraído do sistema de origem (dia do evento).',
        'pendencia_id': 'Identificador da pendência: PD + número da apólice sem prefixo + parcela com 3 dígitos.',
        'produto_codigo': 'Código do produto de vida (ex.: VID-ESS).',
        'produto_nome': 'Nome do produto de vida (ex.: Vida Essencial).',
        'produto_sk': 'Chave substituta do produto para dim_produto.',
        'ramo': 'Ramo de seguro (vida).',
    },
    'dim_cobertura': {
        '_carga_ts': 'Momento em que a linha foi gravada pela carga (na fato de movimentos, quando o movimento entrou; nas dimensões, a última regravação).',
        'cobertura_codigo': 'Código da cobertura.',
        'cobertura_nome': 'Nome da cobertura.',
        'cobertura_sk': 'Chave substituta da cobertura para dim_cobertura.',
        'grupo_cobertura': 'Grupo da cobertura (morte, invalidez, doença, renda, assistência).',
    },
    'bridge_apolice_cobertura': {
        '_carga_ts': 'Momento em que a linha foi gravada pela carga (na fato de movimentos, quando o movimento entrou; nas dimensões, a última regravação).',
        'apolice_sk': 'Chave substituta da apólice (xxhash64 do número) para dim_apolice.',
        'capital_segurado_cobertura': 'Capital segurado desta cobertura na apólice em R$.',
        'capital_segurado_principal': 'Capital segurado da cobertura principal em R$.',
        'cobertura_principal_codigo': 'Código da cobertura principal do produto.',
        'cobertura_sk': 'Chave substituta da cobertura para dim_cobertura.',
        'data_extracao': 'Dia em que o evento foi extraído do sistema de origem (dia do evento).',
        'numero_apolice': 'Número da apólice de vida (ex.: VID000289125).',
        'papel_cobertura': 'Papel da cobertura na apólice: PRINCIPAL ou ADICIONAL.',
        'pendencia_id': 'Identificador da pendência: PD + número da apólice sem prefixo + parcela com 3 dígitos.',
        'possui_assistencia_funeral': 'Apólice tem assistência funeral.',
        'possui_dit': 'Apólice tem a cobertura DIT (diária por incapacidade temporária).',
        'possui_doencas_graves': 'Apólice tem a cobertura de doenças graves.',
        'possui_ifpd': 'Apólice tem a cobertura IFPD (invalidez funcional permanente por doença).',
        'possui_ipta': 'Apólice tem a cobertura IPTA (invalidez permanente total ou parcial por acidente).',
    },
    'dim_corretor': {
        '_carga_ts': 'Momento em que a linha foi gravada pela carga (na fato de movimentos, quando o movimento entrou; nas dimensões, a última regravação).',
        'corretor_comissao_pct': 'Percentual de comissão do corretor.',
        'corretor_data_credenciamento': 'Data de credenciamento do corretor.',
        'corretor_documento': 'CPF ou CNPJ do corretor. Dado classificado: não exponha.',
        'corretor_id': 'Identificador do corretor (nulo em vendas DIGITAL e TELEVENDAS; NAO_INFORMADO na gold).',
        'corretor_nome': 'Nome do corretor. Dado classificado (class.name): não exponha em relatórios.',
        'corretor_regional': 'Regional do corretor.',
        'corretor_registro_susep': 'Registro do corretor na SUSEP.',
        'corretor_sk': 'Chave substituta do corretor para dim_corretor (NAO_INFORMADO quando não há corretor).',
        'corretor_status': 'Situação do corretor no credenciamento.',
        'corretor_tipo_pessoa': 'Tipo de pessoa do corretor: PF ou PJ.',
        'data_extracao': 'Dia em que o evento foi extraído do sistema de origem (dia do evento).',
        'pendencia_id': 'Identificador da pendência: PD + número da apólice sem prefixo + parcela com 3 dígitos.',
    },
    'dim_ponto_venda': {
        '_carga_ts': 'Momento em que a linha foi gravada pela carga (na fato de movimentos, quando o movimento entrou; nas dimensões, a última regravação).',
        'canal_venda': 'Canal de venda da apólice: CORRETOR, BANCASSURANCE, DIGITAL ou TELEVENDAS.',
        'data_extracao': 'Dia em que o evento foi extraído do sistema de origem (dia do evento).',
        'pendencia_id': 'Identificador da pendência: PD + número da apólice sem prefixo + parcela com 3 dígitos.',
        'ponto_venda_cidade': 'Cidade do ponto de venda.',
        'ponto_venda_codigo': 'Código do ponto de venda.',
        'ponto_venda_nome': 'Nome do ponto de venda (escritório, agência, plataforma ou central).',
        'ponto_venda_regional': 'Regional comercial do ponto de venda.',
        'ponto_venda_sk': 'Chave substituta do ponto de venda para dim_ponto_venda.',
        'ponto_venda_tipo': 'Tipo do ponto de venda: ESCRITORIO_CORRETOR, AGENCIA_BANCARIA, plataforma digital ou televendas.',
        'ponto_venda_uf': 'UF do ponto de venda.',
    },
    'dim_periodicidade': {
        '_carga_ts': 'Momento em que a linha foi gravada pela carga (na fato de movimentos, quando o movimento entrou; nas dimensões, a última regravação).',
        'meses_periodicidade': 'Meses entre parcelas (1, 3, 6 ou 12).',
        'parcelas_por_ano': 'Parcelas por ano (12, 4, 2 ou 1).',
        'periodicidade_pagamento': 'Periodicidade do prêmio: MENSAL, TRIMESTRAL, SEMESTRAL ou ANUAL.',
        'periodicidade_sk': 'Chave substituta da periodicidade para dim_periodicidade.',
    },
    'dim_forma_pagamento': {
        '_carga_ts': 'Momento em que a linha foi gravada pela carga (na fato de movimentos, quando o movimento entrou; nas dimensões, a última regravação).',
        'forma_pagamento': 'Forma de pagamento: DEBITO_CONTA, BOLETO, CARTAO_CREDITO ou PIX_AUTOMATICO (valores fora disso são inválidos).',
        'forma_pagamento_sk': 'Chave substituta da forma de pagamento para dim_forma_pagamento (pode ficar órfã se a forma não for cadastrada).',
        'grupo_forma_pagamento': 'Grupo da forma de pagamento: AUTOMATICO, CARTAO ou BOLETO.',
    },
    'dim_status_cobranca': {
        '_carga_ts': 'Momento em que a linha foi gravada pela carga (na fato de movimentos, quando o movimento entrou; nas dimensões, a última regravação).',
        'em_aberto': 'Verdadeiro se o status mantém a pendência em aberto (todos menos PAGA).',
        'fase_cobranca': 'Fase da cobrança: INICIAL, INTERNA, NEGOCIACAO, EXTERNA ou ENCERRADA.',
        'ordem_fase': 'Ordem da fase no ciclo de cobrança (1 = PENDENTE ... 6 = PAGA).',
        'status_cobranca': 'Status da cobrança: PENDENTE, EM_COBRANCA, PROMESSA_PAGAMENTO, NEGOCIADO, COBRANCA_EXTERNA ou PAGA.',
        'status_cobranca_sk': 'Chave substituta do status de cobrança para dim_status_cobranca.',
    },
    'dim_motivo_pendencia': {
        '_carga_ts': 'Momento em que a linha foi gravada pela carga (na fato de movimentos, quando o movimento entrou; nas dimensões, a última regravação).',
        'grupo_motivo': 'Grupo do motivo: FINANCEIRO, CADASTRAL, AUTORIZACAO ou OPERACIONAL.',
        'motivo_pendencia': 'Motivo do não pagamento (depende da forma de pagamento). Ver dim_motivo_pendencia.',
        'motivo_pendencia_sk': 'Chave substituta do motivo para dim_motivo_pendencia.',
    },
    'dim_faixa_atraso': {
        '_carga_ts': 'Momento em que a linha foi gravada pela carga (na fato de movimentos, quando o movimento entrou; nas dimensões, a última regravação).',
        'descricao_faixa': 'Descrição legível da faixa de atraso.',
        'dias_max': 'Maior número de dias de atraso da faixa (nulo na última faixa).',
        'dias_min': 'Menor número de dias de atraso da faixa.',
        'faixa_atraso': 'Código da faixa de atraso (aging), ex.: 03_31_A_60.',
        'faixa_atraso_sk': 'Chave substituta da faixa de atraso para dim_faixa_atraso (calculada no dia da foto).',
        'ordem_faixa': 'Ordem da faixa de atraso, para ordenar o aging.',
    },
    'dim_data': {
        '_carga_ts': 'Momento em que a linha foi gravada pela carga (na fato de movimentos, quando o movimento entrou; nas dimensões, a última regravação).',
        'ano': 'Ano do calendário (ex.: 2026).',
        'ano_mes': 'Ano e mês (yyyy-MM).',
        'data': 'Data do calendário.',
        'data_sk': 'Chave da data (yyyyMMdd).',
        'dia': 'Dia do mês (1 a 31).',
        'dia_semana': 'Dia da semana (número).',
        'dia_util': 'Verdadeiro de segunda a sexta, fora dos feriados nacionais. Ponto facultativo conta como dia útil (use ponto_facultativo para tirar).',
        'feriado_nacional': 'Verdadeiro nos feriados nacionais da lei federal (portaria anual do Ministério da Gestão): 8 fixos, Paixão de Cristo e, desde 2024, 20/11 (Lei 14.759/2023).',
        'fim_de_semana': 'Verdadeiro em sábado e domingo.',
        'mes': 'Mês do ano, de 1 a 12.',
        'nome_dia_semana': 'Nome do dia da semana.',
        'nome_feriado': 'Nome do feriado nacional ou do ponto facultativo do dia; nulo nos outros dias.',
        'nome_mes': 'Nome do mês por extenso.',
        'numero_dia_util_mes': 'Ordem do dia útil dentro do mês (1 = primeiro dia útil); nulo em dia não útil. Para prazos em D+N úteis.',
        'periodo_contabil': 'Período contábil no formato yyyy-MM. Hoje é o mês civil; a coluna existe para o dono trocar a regra sem mudar as consultas.',
        'ponto_facultativo': 'Verdadeiro nos pontos facultativos federais que não são feriado: Carnaval (segunda e terça), Quarta-feira de Cinzas e Corpus Christi.',
        'semana_ano': 'Número da semana no ano (1 a 53).',
        'semestre': 'Semestre (1 ou 2).',
        'trimestre': 'Trimestre (1 a 4).',
        'ultimo_dia_mes': 'Verdadeiro no último dia do mês (útil para saldo de fim de mês).',
        'ultimo_dia_util_mes': 'Verdadeiro no último dia útil do mês.',
    },
    'dim_apolice_versao': {
        '_carga_ts': 'Momento em que a linha foi gravada pela carga (na fato de movimentos, quando o movimento entrou; nas dimensões, a última regravação).',
        '_silver_ts': 'Momento em que o evento foi processado na silver.',
        'apolice_sk': 'Chave substituta da apólice (xxhash64 do número) para dim_apolice.',
        'apolice_versao_sk': 'Chave da versão da apólice (xxhash64 do número e do início da vigência) para dim_apolice_versao: a versão vigente no dia da linha (SCD2).',
        'capital_segurado_principal': 'Capital segurado da cobertura principal em R$.',
        'capital_segurado_total': 'Capital segurado somando todas as coberturas em R$.',
        'data_emissao': 'Data de emissão da apólice.',
        'data_extracao': 'Dia em que o evento foi extraído do sistema de origem (dia do evento).',
        'data_fim_vigencia_atual': 'Fim da vigência atual da apólice.',
        'data_inicio_vigencia': 'Início da vigência da apólice.',
        'data_ultimo_endosso': 'Data do último endosso da apólice.',
        'dia': 'Dia de extração dos eventos.',
        'dia_vencimento': 'Dia do mês em que as parcelas da apólice vencem.',
        'numero_apolice': 'Número da apólice de vida (ex.: VID000289125).',
        'numero_ultimo_endosso': 'Número do último endosso da apólice.',
        'parentesco_beneficiario_principal': 'Parentesco do beneficiário principal com o segurado.',
        'pendencia_id': 'Identificador da pendência: PD + número da apólice sem prefixo + parcela com 3 dígitos.',
        'possui_assistencia_funeral': 'Apólice tem assistência funeral.',
        'possui_dit': 'Apólice tem a cobertura DIT (diária por incapacidade temporária).',
        'possui_doencas_graves': 'Apólice tem a cobertura de doenças graves.',
        'possui_ifpd': 'Apólice tem a cobertura IFPD (invalidez funcional permanente por doença).',
        'possui_ipta': 'Apólice tem a cobertura IPTA (invalidez permanente total ou parcial por acidente).',
        'qtd_beneficiarios': 'Quantidade de beneficiários da apólice.',
        'qtd_coberturas': 'Quantidade de coberturas da apólice.',
        'qtd_endossos': 'Quantidade de endossos (alterações) da apólice.',
        'status_apolice': 'Status da apólice: ATIVA, SUSPENSA, REDUZIDA ou CANCELADA_INADIMPLENCIA.',
        'tipo_ultimo_endosso': 'Tipo do último endosso (ex.: ALTERACAO_CAPITAL, REAJUSTE_ANUAL).',
        'valor_premio_periodico': 'Valor do prêmio por parcela em R$.',
        'versao': 'Número da versão da chave, em ordem de vigência (1 = a primeira vista).',
        'versao_atual': 'Verdadeiro na versão em vigor hoje (vigente_ate nulo); é a que bate com a dimensão atual.',
        'vigente_ate': 'Dia em que a versão deixou de valer, exclusivo (o vigente_de da versão seguinte). Nulo na versão atual.',
        'vigente_de': 'Primeiro dia em que a versão vale (dia do evento em que algum atributo mudou). Vigência fechada à esquerda: [vigente_de, vigente_ate).',
    },
    'dim_cliente_versao': {
        '_carga_ts': 'Momento em que a linha foi gravada pela carga (na fato de movimentos, quando o movimento entrou; nas dimensões, a última regravação).',
        '_silver_ts': 'Momento em que o evento foi processado na silver.',
        'cliente_cidade': 'Cidade do cliente. Dado pessoal (class.location); use em agregados.',
        'cliente_estado_civil': 'Estado civil do cliente. Dado pessoal (class.marital_status).',
        'cliente_faixa_etaria': 'Faixa etária do cliente (preferir a idade exata em análises agregadas).',
        'cliente_fumante': 'Cliente declarou ser fumante. Dado de saúde (class.health_data): uso restrito.',
        'cliente_id': 'Identificador técnico do cliente (use para ligar pendências ao mesmo cliente).',
        'cliente_idade': 'Idade do cliente em anos no dia do evento (precisa ser 18 ou mais). Dado pessoal (class.age).',
        'cliente_profissao': 'Profissão do cliente. Dado pessoal (class.employment_status).',
        'cliente_renda_faixa': 'Faixa de renda em salários mínimos. Dado pessoal (class.compensation).',
        'cliente_sexo': 'Sexo do cliente. Dado pessoal (class.gender): não use para decidir cobrança.',
        'cliente_sk': 'Chave substituta do cliente (xxhash64 de cliente_id) para dim_cliente.',
        'cliente_uf': 'UF do cliente (uma das 27 siglas; outra é barrada).',
        'cliente_versao_sk': 'Chave da versão do perfil do cliente (xxhash64 de cliente_id e do início da vigência) para dim_cliente_versao: a versão vigente no dia da linha (SCD2).',
        'data_extracao': 'Dia em que o evento foi extraído do sistema de origem (dia do evento).',
        'dia': 'Dia de extração dos eventos.',
        'pendencia_id': 'Identificador da pendência: PD + número da apólice sem prefixo + parcela com 3 dígitos.',
        'versao': 'Número da versão da chave, em ordem de vigência (1 = a primeira vista).',
        'versao_atual': 'Verdadeiro na versão em vigor hoje (vigente_ate nulo); é a que bate com a dimensão atual.',
        'vigente_ate': 'Dia em que a versão deixou de valer, exclusivo (o vigente_de da versão seguinte). Nulo na versão atual.',
        'vigente_de': 'Primeiro dia em que a versão vale (dia do evento em que algum atributo mudou). Vigência fechada à esquerda: [vigente_de, vigente_ate).',
    },
}

resultado = {}
sem_descricao = []   # coluna nova fora do dicionário: entra na tabela, e o resultado avisa


def comentar(tabela, coluna):
    """COMMENT com a descrição da coluna; vazio se o dicionário não a tem."""
    texto = DESCRICOES[tabela].get(coluna)
    return " COMMENT '" + texto.replace("'", "\\'") + "'" if texto else ""


CARGA_TS = "Momento em que a linha foi gravada pela carga (na dimensao, a ultima regravacao; N107)."
for nome, pk, comentario, sql in DIMS:
    fq = f"{CAT}.gold.{nome}"
    sql = f"SELECT d.*, current_timestamp() AS _carga_ts FROM (\n{sql}\n) d"   # N107: quando a linha foi gravada
    if spark.catalog.tableExists(fq) and "_carga_ts" not in {f.name for f in spark.table(fq).schema}:
        spark.sql(f"ALTER TABLE {fq} ADD COLUMNS (_carga_ts TIMESTAMP COMMENT '{CARGA_TS}')")
    if spark.catalog.tableExists(fq):   # coluna nova na consulta (N103): entra na tabela depois da coluna que a antecede
        tem = {f.name for f in spark.table(fq).schema}
        campos = spark.sql(f"SELECT * FROM ({sql}) LIMIT 0").schema.fields
        for i, f in enumerate(campos):
            if f.name not in tem:
                spark.sql(f"ALTER TABLE {fq} ADD COLUMNS ({f.name} {f.dataType.simpleString()}{comentar(nome, f.name)} AFTER {campos[i - 1].name})")
                tem.add(f.name)
                if not comentar(nome, f.name):
                    sem_descricao.append(f"{nome}.{f.name}")
    if not spark.catalog.tableExists(fq):
        spark.sql(f"CREATE TABLE {fq} COMMENT '{comentario}' AS {sql}")
        for c in [x.strip() for x in pk.split(",")]:
            spark.sql(f"ALTER TABLE {fq} ALTER COLUMN {c} SET NOT NULL")
        spark.sql(f"ALTER TABLE {fq} ADD CONSTRAINT pk_{nome} PRIMARY KEY ({pk}) RELY")
        for f in spark.table(fq).schema:
            if comentar(nome, f.name):
                spark.sql(f"ALTER TABLE {fq} ALTER COLUMN {f.name}{comentar(nome, f.name)}")
        acao = "criada"
    else:
        spark.sql(f"INSERT OVERWRITE TABLE {fq} BY NAME {sql}")
        acao = "atualizada"
    resultado[nome] = [acao, spark.table(fq).count()]
if sem_descricao:
    print("Colunas novas sem descrição (inclua em governanca/descricoes_colunas.py):", ", ".join(sem_descricao))
    resultado["sem_descricao"] = sem_descricao

dbutils.notebook.exit(json.dumps(resultado))

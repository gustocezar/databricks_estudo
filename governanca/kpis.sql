-- Gerado por governanca/kpis.py gerar: não edite.

CREATE OR REPLACE VIEW pos_venda.ontologia.kpi_fichas (
  kpi COMMENT 'Identificador do KPI.', nome COMMENT 'Nome de negócio (o mesmo da medida).',
  versao COMMENT 'Versão da definição; sobe quando a definição muda.', desde COMMENT 'Início da versão.',
  definicao COMMENT 'O que o KPI mede, em linguagem de negócio.', formula COMMENT 'Como se calcula.',
  unidade COMMENT 'BRL, quantidade ou percentual.', aditividade COMMENT 'Aditivo, semiaditivo ou não aditivo.',
  contexto COMMENT 'Recorte em que todos os consumidores são comparados.', dono COMMENT 'Papel responsável pela definição.',
  metric_view COMMENT 'Metric view da ontologia que governa a medida.', medida COMMENT 'Nome da medida na metric view.',
  referencia COMMENT 'Consumidor que dá o valor de referência (gold, ou a metric view quando não há gold simples).',
  consumidores COMMENT 'Consumidores conferidos todo dia.')
COMMENT 'Fichas dos KPIs (observabilidade semântica, P52): definição, fórmula, dono, versão e consumidores. Gerado por governanca/kpis.py.'
AS SELECT * FROM VALUES
  ('saldo_em_aberto', 'Saldo em aberto', 1, DATE'2026-12-07', 'Quanto os clientes devem hoje: parcelas pendentes mais multa e juros, na foto do dia.', 'soma de valor_total_pendente na foto mais recente; nunca some dias diferentes', 'BRL', 'semiaditivo', 'foto mais recente (o último dia da carteira)', 'financeiro_pos_venda', 'mv_carteira_em_aberto', 'Saldo em aberto', 'gold', 'gold, metric_view, painel, powerbi, genie'),
  ('pendencias_em_aberto', 'Pendências em aberto', 1, DATE'2026-12-07', 'Parcelas pendentes na foto do dia.', 'contagem de linhas da fato na foto mais recente', 'quantidade', 'semiaditivo', 'foto mais recente (o último dia da carteira)', 'financeiro_pos_venda', 'mv_carteira_em_aberto', 'Pendências em aberto', 'gold', 'gold, metric_view, painel, powerbi, genie'),
  ('pct_saldo_acima_60_dias', 'Percentual do saldo acima de 60 dias', 1, DATE'2026-12-07', 'Indicador de risco: parte do saldo com mais de 60 dias de atraso.', 'saldo com dias_atraso > 60 dividido pelo saldo em aberto, na foto mais recente', 'percentual', 'não aditivo (razão)', 'foto mais recente (o último dia da carteira)', 'financeiro_pos_venda', 'mv_carteira_em_aberto', 'Percentual do saldo acima de 60 dias', 'gold', 'gold, metric_view, painel, powerbi, genie'),
  ('ticket_medio_pendencia', 'Ticket médio da pendência', 1, DATE'2026-12-07', 'Valor médio de uma pendência em aberto.', 'saldo em aberto dividido por pendências em aberto, na foto mais recente', 'BRL', 'não aditivo (razão)', 'foto mais recente (o último dia da carteira)', 'financeiro_pos_venda', 'mv_carteira_em_aberto', 'Ticket médio da pendência', 'gold', 'gold, metric_view, painel, powerbi'),
  ('multa_juros_em_aberto', 'Multa e juros em aberto', 1, DATE'2026-12-07', 'Encargos por atraso acumulados nas pendências em aberto.', 'soma de valor_multa + valor_juros na foto mais recente', 'BRL', 'semiaditivo', 'foto mais recente (o último dia da carteira)', 'financeiro_pos_venda', 'mv_carteira_em_aberto', 'Multa e juros em aberto', 'gold', 'gold, metric_view, painel, powerbi'),
  ('clientes_com_pendencia', 'Clientes com pendência', 1, DATE'2026-12-07', 'Clientes com ao menos uma pendência em aberto, pela chave substituta (sem dado pessoal).', 'contagem distinta de cliente_sk na foto mais recente', 'quantidade', 'não aditivo (contagem distinta)', 'foto mais recente (o último dia da carteira)', 'financeiro_pos_venda', 'mv_carteira_em_aberto', 'Clientes com pendência', 'gold', 'gold, metric_view, painel, genie'),
  ('valor_recuperado', 'Valor recuperado', 1, DATE'2026-12-07', 'Quanto foi pago nas baixas de pendências.', 'soma de valor_pago das baixas', 'BRL', 'aditivo', 'todo o período', 'financeiro_pos_venda', 'mv_recuperacao', 'Valor recuperado', 'gold', 'gold, metric_view, painel, powerbi'),
  ('taxa_recuperacao', 'Taxa de recuperação', 1, DATE'2026-12-07', 'Parte das pendências que entraram e já foram pagas.', 'pendências pagas da safra dividido por pendências que entraram', 'percentual', 'não aditivo (razão)', 'todo o período (todas as safras)', 'financeiro_pos_venda', 'mv_safra_recuperacao', 'Taxa de recuperação', 'metric_view', 'metric_view, painel, powerbi'),
  ('taxa_barrados', 'Taxa de barrados', 1, DATE'2026-12-07', 'Parte dos eventos do sistema de origem que a barreira de qualidade segurou.', 'eventos barrados dividido por eventos recebidos', 'percentual', 'não aditivo (razão)', 'todo o período', 'financeiro_pos_venda', 'mv_qualidade_dados', 'Taxa de barrados', 'gold', 'gold, metric_view, painel, powerbi')
AS t(kpi, nome, versao, desde, definicao, formula, unidade, aditividade, contexto, dono, metric_view, medida, referencia, consumidores);

CREATE OR REPLACE VIEW pos_venda.ontologia.kpi_consultas (
  kpi COMMENT 'Identificador do KPI (kpi_fichas).', versao COMMENT 'Versão da ficha.',
  consumidor COMMENT 'gold, metric_view, painel, powerbi ou genie.', referencia COMMENT 'Verdadeiro no consumidor de referência.',
  tolerancia COMMENT 'Diferença absoluta aceita: 0,005 em R$, 0 em contagem e 1e-6 em percentual (mais 1e-9 relativo).',
  sql COMMENT 'Consulta que devolve o valor do KPI como o consumidor o calcula (coluna v), no contexto da ficha.')
COMMENT 'Consultas de cada KPI por consumidor, lidas pela tarefa kpis da sonda diária (P52). Gerado por governanca/kpis.py.'
AS SELECT * FROM VALUES
  ('saldo_em_aberto', 1, 'gold', true, CAST(0.005 AS DOUBLE), 'SELECT SUM(valor_total_pendente) AS v FROM pos_venda.gold.fact_pagamento_pendente_snapshot WHERE data_referencia_sk = (SELECT max(data_referencia_sk) FROM pos_venda.gold.fact_pagamento_pendente_snapshot)'),
  ('saldo_em_aberto', 1, 'metric_view', false, CAST(0.005 AS DOUBLE), 'SELECT MEASURE(`Saldo em aberto`) AS v FROM pos_venda.ontologia.mv_carteira_em_aberto WHERE `Foto mais recente` = true'),
  ('saldo_em_aberto', 1, 'painel', false, CAST(0.005 AS DOUBLE), 'SELECT saldo AS v FROM (
WITH d AS (
  SELECT `Data de referência` AS data, `Fim de mês` AS fim_mes, `Foto mais recente` AS atual,
         MEASURE(`Saldo em aberto`) AS saldo, MEASURE(`Pendências em aberto`) AS pendencias,
         MEASURE(`Saldo acima de 60 dias`) AS saldo_60, MEASURE(`Saldo em cobrança externa`) AS saldo_externo,
         MEASURE(`Multa e juros em aberto`) AS encargos, MEASURE(`Clientes com pendência`) AS clientes
  FROM mv_carteira_em_aberto GROUP BY ALL
),
m AS (SELECT d.*, saldo_60 / saldo AS pct_60, saldo / pendencias AS ticket FROM d)
SELECT m.*, a.saldo AS saldo_30d, a.pct_60 AS pct_60_30d, a.pendencias AS pendencias_30d, a.ticket AS ticket_30d,
       a.encargos AS encargos_30d
FROM m LEFT JOIN m a ON a.data = m.data - INTERVAL 30 DAYS ORDER BY m.data
) AS ds WHERE atual = true'),
  ('saldo_em_aberto', 1, 'powerbi', false, CAST(0.005 AS DOUBLE), 'SELECT SUM(saldo_em_aberto) AS v FROM pos_venda.bi.carteira_diaria WHERE data_referencia = (SELECT max(data_referencia) FROM pos_venda.bi.carteira_diaria)'),
  ('saldo_em_aberto', 1, 'genie', false, CAST(0.005 AS DOUBLE), 'SELECT saldo AS v FROM (
SELECT MEASURE(`Saldo em aberto`) AS saldo FROM pos_venda.ontologia.mv_carteira_em_aberto WHERE `Foto mais recente` = true
) AS g'),
  ('pendencias_em_aberto', 1, 'gold', true, CAST(0.0 AS DOUBLE), 'SELECT COUNT(1) AS v FROM pos_venda.gold.fact_pagamento_pendente_snapshot WHERE data_referencia_sk = (SELECT max(data_referencia_sk) FROM pos_venda.gold.fact_pagamento_pendente_snapshot)'),
  ('pendencias_em_aberto', 1, 'metric_view', false, CAST(0.0 AS DOUBLE), 'SELECT MEASURE(`Pendências em aberto`) AS v FROM pos_venda.ontologia.mv_carteira_em_aberto WHERE `Foto mais recente` = true'),
  ('pendencias_em_aberto', 1, 'painel', false, CAST(0.0 AS DOUBLE), 'SELECT pendencias AS v FROM (
WITH d AS (
  SELECT `Data de referência` AS data, `Fim de mês` AS fim_mes, `Foto mais recente` AS atual,
         MEASURE(`Saldo em aberto`) AS saldo, MEASURE(`Pendências em aberto`) AS pendencias,
         MEASURE(`Saldo acima de 60 dias`) AS saldo_60, MEASURE(`Saldo em cobrança externa`) AS saldo_externo,
         MEASURE(`Multa e juros em aberto`) AS encargos, MEASURE(`Clientes com pendência`) AS clientes
  FROM mv_carteira_em_aberto GROUP BY ALL
),
m AS (SELECT d.*, saldo_60 / saldo AS pct_60, saldo / pendencias AS ticket FROM d)
SELECT m.*, a.saldo AS saldo_30d, a.pct_60 AS pct_60_30d, a.pendencias AS pendencias_30d, a.ticket AS ticket_30d,
       a.encargos AS encargos_30d
FROM m LEFT JOIN m a ON a.data = m.data - INTERVAL 30 DAYS ORDER BY m.data
) AS ds WHERE atual = true'),
  ('pendencias_em_aberto', 1, 'powerbi', false, CAST(0.0 AS DOUBLE), 'SELECT SUM(pendencias_em_aberto) AS v FROM pos_venda.bi.carteira_diaria WHERE data_referencia = (SELECT max(data_referencia) FROM pos_venda.bi.carteira_diaria)'),
  ('pendencias_em_aberto', 1, 'genie', false, CAST(0.0 AS DOUBLE), 'SELECT pendencias AS v FROM (
SELECT MEASURE(`Pendências em aberto`) AS pendencias, MEASURE(`Clientes com pendência`) AS clientes FROM pos_venda.ontologia.mv_carteira_em_aberto WHERE `Foto mais recente` = true
) AS g'),
  ('pct_saldo_acima_60_dias', 1, 'gold', true, CAST(1e-06 AS DOUBLE), 'SELECT SUM(valor_total_pendente) FILTER (WHERE dias_atraso > 60) / SUM(valor_total_pendente) AS v FROM pos_venda.gold.fact_pagamento_pendente_snapshot WHERE data_referencia_sk = (SELECT max(data_referencia_sk) FROM pos_venda.gold.fact_pagamento_pendente_snapshot)'),
  ('pct_saldo_acima_60_dias', 1, 'metric_view', false, CAST(1e-06 AS DOUBLE), 'SELECT MEASURE(`Percentual do saldo acima de 60 dias`) AS v FROM pos_venda.ontologia.mv_carteira_em_aberto WHERE `Foto mais recente` = true'),
  ('pct_saldo_acima_60_dias', 1, 'painel', false, CAST(1e-06 AS DOUBLE), 'SELECT pct_60 AS v FROM (
WITH d AS (
  SELECT `Data de referência` AS data, `Fim de mês` AS fim_mes, `Foto mais recente` AS atual,
         MEASURE(`Saldo em aberto`) AS saldo, MEASURE(`Pendências em aberto`) AS pendencias,
         MEASURE(`Saldo acima de 60 dias`) AS saldo_60, MEASURE(`Saldo em cobrança externa`) AS saldo_externo,
         MEASURE(`Multa e juros em aberto`) AS encargos, MEASURE(`Clientes com pendência`) AS clientes
  FROM mv_carteira_em_aberto GROUP BY ALL
),
m AS (SELECT d.*, saldo_60 / saldo AS pct_60, saldo / pendencias AS ticket FROM d)
SELECT m.*, a.saldo AS saldo_30d, a.pct_60 AS pct_60_30d, a.pendencias AS pendencias_30d, a.ticket AS ticket_30d,
       a.encargos AS encargos_30d
FROM m LEFT JOIN m a ON a.data = m.data - INTERVAL 30 DAYS ORDER BY m.data
) AS ds WHERE atual = true'),
  ('pct_saldo_acima_60_dias', 1, 'powerbi', false, CAST(1e-06 AS DOUBLE), 'SELECT SUM(saldo_acima_60_dias) / SUM(saldo_em_aberto) AS v FROM pos_venda.bi.carteira_diaria WHERE data_referencia = (SELECT max(data_referencia) FROM pos_venda.bi.carteira_diaria)'),
  ('pct_saldo_acima_60_dias', 1, 'genie', false, CAST(1e-06 AS DOUBLE), 'SELECT pct AS v FROM (
SELECT MEASURE(`Percentual do saldo acima de 60 dias`) AS pct FROM pos_venda.ontologia.mv_carteira_em_aberto WHERE `Foto mais recente` = true
) AS g'),
  ('ticket_medio_pendencia', 1, 'gold', true, CAST(0.005 AS DOUBLE), 'SELECT SUM(valor_total_pendente) / COUNT(1) AS v FROM pos_venda.gold.fact_pagamento_pendente_snapshot WHERE data_referencia_sk = (SELECT max(data_referencia_sk) FROM pos_venda.gold.fact_pagamento_pendente_snapshot)'),
  ('ticket_medio_pendencia', 1, 'metric_view', false, CAST(0.005 AS DOUBLE), 'SELECT MEASURE(`Ticket médio da pendência`) AS v FROM pos_venda.ontologia.mv_carteira_em_aberto WHERE `Foto mais recente` = true'),
  ('ticket_medio_pendencia', 1, 'painel', false, CAST(0.005 AS DOUBLE), 'SELECT ticket AS v FROM (
WITH d AS (
  SELECT `Data de referência` AS data, `Fim de mês` AS fim_mes, `Foto mais recente` AS atual,
         MEASURE(`Saldo em aberto`) AS saldo, MEASURE(`Pendências em aberto`) AS pendencias,
         MEASURE(`Saldo acima de 60 dias`) AS saldo_60, MEASURE(`Saldo em cobrança externa`) AS saldo_externo,
         MEASURE(`Multa e juros em aberto`) AS encargos, MEASURE(`Clientes com pendência`) AS clientes
  FROM mv_carteira_em_aberto GROUP BY ALL
),
m AS (SELECT d.*, saldo_60 / saldo AS pct_60, saldo / pendencias AS ticket FROM d)
SELECT m.*, a.saldo AS saldo_30d, a.pct_60 AS pct_60_30d, a.pendencias AS pendencias_30d, a.ticket AS ticket_30d,
       a.encargos AS encargos_30d
FROM m LEFT JOIN m a ON a.data = m.data - INTERVAL 30 DAYS ORDER BY m.data
) AS ds WHERE atual = true'),
  ('ticket_medio_pendencia', 1, 'powerbi', false, CAST(0.005 AS DOUBLE), 'SELECT SUM(saldo_em_aberto) / SUM(pendencias_em_aberto) AS v FROM pos_venda.bi.carteira_diaria WHERE data_referencia = (SELECT max(data_referencia) FROM pos_venda.bi.carteira_diaria)'),
  ('multa_juros_em_aberto', 1, 'gold', true, CAST(0.005 AS DOUBLE), 'SELECT SUM(valor_multa + valor_juros) AS v FROM pos_venda.gold.fact_pagamento_pendente_snapshot WHERE data_referencia_sk = (SELECT max(data_referencia_sk) FROM pos_venda.gold.fact_pagamento_pendente_snapshot)'),
  ('multa_juros_em_aberto', 1, 'metric_view', false, CAST(0.005 AS DOUBLE), 'SELECT MEASURE(`Multa e juros em aberto`) AS v FROM pos_venda.ontologia.mv_carteira_em_aberto WHERE `Foto mais recente` = true'),
  ('multa_juros_em_aberto', 1, 'painel', false, CAST(0.005 AS DOUBLE), 'SELECT encargos AS v FROM (
WITH d AS (
  SELECT `Data de referência` AS data, `Fim de mês` AS fim_mes, `Foto mais recente` AS atual,
         MEASURE(`Saldo em aberto`) AS saldo, MEASURE(`Pendências em aberto`) AS pendencias,
         MEASURE(`Saldo acima de 60 dias`) AS saldo_60, MEASURE(`Saldo em cobrança externa`) AS saldo_externo,
         MEASURE(`Multa e juros em aberto`) AS encargos, MEASURE(`Clientes com pendência`) AS clientes
  FROM mv_carteira_em_aberto GROUP BY ALL
),
m AS (SELECT d.*, saldo_60 / saldo AS pct_60, saldo / pendencias AS ticket FROM d)
SELECT m.*, a.saldo AS saldo_30d, a.pct_60 AS pct_60_30d, a.pendencias AS pendencias_30d, a.ticket AS ticket_30d,
       a.encargos AS encargos_30d
FROM m LEFT JOIN m a ON a.data = m.data - INTERVAL 30 DAYS ORDER BY m.data
) AS ds WHERE atual = true'),
  ('multa_juros_em_aberto', 1, 'powerbi', false, CAST(0.005 AS DOUBLE), 'SELECT SUM(multa_juros_em_aberto) AS v FROM pos_venda.bi.carteira_diaria WHERE data_referencia = (SELECT max(data_referencia) FROM pos_venda.bi.carteira_diaria)'),
  ('clientes_com_pendencia', 1, 'gold', true, CAST(0.0 AS DOUBLE), 'SELECT COUNT(DISTINCT cliente_sk) AS v FROM pos_venda.gold.fact_pagamento_pendente_snapshot WHERE data_referencia_sk = (SELECT max(data_referencia_sk) FROM pos_venda.gold.fact_pagamento_pendente_snapshot)'),
  ('clientes_com_pendencia', 1, 'metric_view', false, CAST(0.0 AS DOUBLE), 'SELECT MEASURE(`Clientes com pendência`) AS v FROM pos_venda.ontologia.mv_carteira_em_aberto WHERE `Foto mais recente` = true'),
  ('clientes_com_pendencia', 1, 'painel', false, CAST(0.0 AS DOUBLE), 'SELECT clientes AS v FROM (
WITH d AS (
  SELECT `Data de referência` AS data, `Fim de mês` AS fim_mes, `Foto mais recente` AS atual,
         MEASURE(`Saldo em aberto`) AS saldo, MEASURE(`Pendências em aberto`) AS pendencias,
         MEASURE(`Saldo acima de 60 dias`) AS saldo_60, MEASURE(`Saldo em cobrança externa`) AS saldo_externo,
         MEASURE(`Multa e juros em aberto`) AS encargos, MEASURE(`Clientes com pendência`) AS clientes
  FROM mv_carteira_em_aberto GROUP BY ALL
),
m AS (SELECT d.*, saldo_60 / saldo AS pct_60, saldo / pendencias AS ticket FROM d)
SELECT m.*, a.saldo AS saldo_30d, a.pct_60 AS pct_60_30d, a.pendencias AS pendencias_30d, a.ticket AS ticket_30d,
       a.encargos AS encargos_30d
FROM m LEFT JOIN m a ON a.data = m.data - INTERVAL 30 DAYS ORDER BY m.data
) AS ds WHERE atual = true'),
  ('clientes_com_pendencia', 1, 'genie', false, CAST(0.0 AS DOUBLE), 'SELECT clientes AS v FROM (
SELECT MEASURE(`Pendências em aberto`) AS pendencias, MEASURE(`Clientes com pendência`) AS clientes FROM pos_venda.ontologia.mv_carteira_em_aberto WHERE `Foto mais recente` = true
) AS g'),
  ('valor_recuperado', 1, 'gold', true, CAST(0.005 AS DOUBLE), 'SELECT SUM(valor_pago) AS v FROM pos_venda.gold.fact_baixa'),
  ('valor_recuperado', 1, 'metric_view', false, CAST(0.005 AS DOUBLE), 'SELECT MEASURE(`Valor recuperado`) AS v FROM pos_venda.ontologia.mv_recuperacao'),
  ('valor_recuperado', 1, 'painel', false, CAST(0.005 AS DOUBLE), 'SELECT SUM(recuperado) AS v FROM (
SELECT `Mês da baixa` AS mes, `Produto` AS produto, `Canal de venda` AS canal,
       CASE WHEN `Forma de pagamento` IN (\'DEBITO_CONTA\', \'BOLETO\', \'CARTAO_CREDITO\', \'PIX_AUTOMATICO\') THEN `Forma de pagamento` ELSE \'NAO_CADASTRADA\' END AS forma_pagamento,
       `Faixa de atraso na baixa` AS faixa_baixa,
       MEASURE(`Valor recuperado`) AS recuperado, MEASURE(`Pendências pagas`) AS pagas,
       MEASURE(`Multa e juros recebidos`) AS encargos_recebidos
FROM mv_recuperacao GROUP BY ALL
) AS ds'),
  ('valor_recuperado', 1, 'powerbi', false, CAST(0.005 AS DOUBLE), 'SELECT SUM(valor_recuperado) AS v FROM pos_venda.bi.recuperacao_diaria'),
  ('taxa_recuperacao', 1, 'metric_view', true, CAST(1e-06 AS DOUBLE), 'SELECT MEASURE(`Taxa de recuperação`) AS v FROM pos_venda.ontologia.mv_safra_recuperacao'),
  ('taxa_recuperacao', 1, 'painel', false, CAST(1e-06 AS DOUBLE), 'SELECT SUM(pagas) / SUM(entradas) AS v FROM (
SELECT `Safra de entrada` AS safra, `Produto` AS produto, `Canal de venda` AS canal,
       CASE WHEN `Forma de pagamento` IN (\'DEBITO_CONTA\', \'BOLETO\', \'CARTAO_CREDITO\', \'PIX_AUTOMATICO\') THEN `Forma de pagamento` ELSE \'NAO_CADASTRADA\' END AS forma_pagamento,
       MEASURE(`Pendências que entraram`) AS entradas, MEASURE(`Pendências pagas da safra`) AS pagas,
       MEASURE(`Valor das parcelas que entraram`) AS valor_entrada, MEASURE(`Valor recuperado da safra`) AS valor_recuperado
FROM mv_safra_recuperacao GROUP BY ALL
) AS ds'),
  ('taxa_recuperacao', 1, 'powerbi', false, CAST(1e-06 AS DOUBLE), 'SELECT SUM(pendencias_pagas) / SUM(pendencias_entraram) AS v FROM pos_venda.bi.safras'),
  ('taxa_barrados', 1, 'gold', true, CAST(1e-06 AS DOUBLE), 'SELECT SUM(eventos_barrados) / SUM(eventos_recebidos) AS v FROM pos_venda.gold.dq_qualidade_diaria'),
  ('taxa_barrados', 1, 'metric_view', false, CAST(1e-06 AS DOUBLE), 'SELECT MEASURE(`Taxa de barrados`) AS v FROM pos_venda.ontologia.mv_qualidade_dados'),
  ('taxa_barrados', 1, 'painel', false, CAST(1e-06 AS DOUBLE), 'SELECT SUM(barrados) / SUM(recebidos) AS v FROM (
SELECT `Dia` AS dia, MEASURE(`Eventos recebidos`) AS recebidos, MEASURE(`Eventos aptos`) AS aptos,
       MEASURE(`Eventos barrados`) AS barrados, MEASURE(`Eventos duplicados`) AS duplicados,
       MEASURE(`E-mail ausente`) AS email_ausente, MEASURE(`CPF inválido`) AS cpf_invalido,
       MEASURE(`CEP malformado`) AS cep_malformado, MEASURE(`Forma de pagamento não cadastrada`) AS vazamento
FROM mv_qualidade_dados GROUP BY ALL ORDER BY dia
) AS ds'),
  ('taxa_barrados', 1, 'powerbi', false, CAST(1e-06 AS DOUBLE), 'SELECT SUM(eventos_barrados) / SUM(eventos_recebidos) AS v FROM pos_venda.bi.qualidade_diaria')
AS t(kpi, versao, consumidor, referencia, tolerancia, sql);

CREATE TABLE IF NOT EXISTS pos_venda.ontologia.kpi_paridade (
  verificado_em TIMESTAMP COMMENT 'Momento da conferência (UTC).',
  kpi STRING COMMENT 'Identificador do KPI.', versao INT COMMENT 'Versão da ficha conferida.',
  consumidor STRING COMMENT 'gold, metric_view, painel, powerbi ou genie.',
  valor DOUBLE COMMENT 'Valor que o consumidor calcula.', valor_referencia DOUBLE COMMENT 'Valor do consumidor de referência.',
  diferenca DOUBLE COMMENT 'valor menos valor_referencia.',
  igual BOOLEAN COMMENT 'Verdadeiro quando a diferença cabe na tolerância da consulta (kpi_consultas) ou em 1e-9 relativo.',
  erro STRING COMMENT 'Erro da consulta, quando o consumidor não respondeu.')
COMMENT 'Histórico da paridade dos KPIs entre os consumidores (P52): uma linha por KPI, consumidor e conferência. Gravado pela sonda diária e por governanca/kpis.py conferir --gravar.';

CREATE OR REPLACE VIEW pos_venda.ontologia.v_kpi_paridade (
  kpi COMMENT 'Identificador do KPI.', nome COMMENT 'Nome de negócio.', consumidor COMMENT 'Consumidor conferido.',
  verificado_em COMMENT 'Última conferência.', valor COMMENT 'Valor do consumidor.', valor_referencia COMMENT 'Valor de referência.',
  diferenca COMMENT 'Diferença para a referência.', igual COMMENT 'Dentro da tolerância.', erro COMMENT 'Erro da consulta.',
  situacao COMMENT 'igual, diferente, erro ou sem_conferencia.')
COMMENT 'Última conferência de cada KPI em cada consumidor, na versão atual da ficha (P52). Um KPI sem conferência da versão atual aparece como sem_conferencia, não como saudável: a medição de uma versão anterior não vale para a nova (N69).'
AS WITH u AS (
  SELECT * FROM pos_venda.ontologia.kpi_paridade QUALIFY row_number() OVER (PARTITION BY kpi, consumidor, versao ORDER BY verificado_em DESC) = 1
)
SELECT c.kpi, f.nome, c.consumidor, u.verificado_em, u.valor, u.valor_referencia, u.diferenca, u.igual, u.erro,
       CASE WHEN u.kpi IS NULL THEN 'sem_conferencia' WHEN u.erro IS NOT NULL THEN 'erro' WHEN u.igual THEN 'igual' ELSE 'diferente' END
FROM pos_venda.ontologia.kpi_consultas c JOIN pos_venda.ontologia.kpi_fichas f ON f.kpi = c.kpi
LEFT JOIN u ON u.kpi = c.kpi AND u.consumidor = c.consumidor AND u.versao = c.versao;

CREATE OR REPLACE VIEW pos_venda.ontologia.v_kpi_divergencias (
  kpi COMMENT 'Identificador do KPI.', nome COMMENT 'Nome de negócio.', consumidor COMMENT 'Consumidor que diverge.',
  verificado_em COMMENT 'Última conferência.', valor COMMENT 'Valor do consumidor.', valor_referencia COMMENT 'Valor de referência.',
  diferenca COMMENT 'Diferença para a referência.', erro COMMENT 'Erro da consulta.', situacao COMMENT 'diferente, erro ou sem_conferencia.')
COMMENT 'KPIs que hoje não dão o mesmo número em todo consumidor (P52): o que a sonda acusa. Vazia quando está tudo igual.'
AS SELECT kpi, nome, consumidor, verificado_em, valor, valor_referencia, diferenca, erro, situacao
FROM pos_venda.ontologia.v_kpi_paridade WHERE situacao <> 'igual';

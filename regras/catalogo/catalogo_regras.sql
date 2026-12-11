-- Gerado por regras/catalogo/gerar_catalogo.py a partir de catalogo_regras.yml. Não edite.

CREATE OR REPLACE TABLE pos_venda.regras.catalogo_regras (
  regra_id STRING NOT NULL COMMENT 'Nome estável da regra: é o motivo de rejeição na quarentena e o nome da checagem no DQX.',
  versao INT NOT NULL COMMENT 'Número da versão da regra (1, 2, ...). Versão aprovada nunca é reescrita nem apagada.',
  titulo STRING COMMENT 'A regra em linguagem de negócio, como respondida no questionário.',
  tipo STRING COMMENT 'erro (barra o evento e o manda para a quarentena) ou aviso (o evento entra marcado).',
  area STRING COMMENT 'Área de negócio da regra (mesmos valores de subject_area): cobranca, carteira ou qualidade.',
  dimensao STRING COMMENT 'Dimensão de qualidade da regra (completude, validade, consistencia, unicidade, tempestividade, integridade, volume, reconciliacao, estabilidade, acuracia, conformidade, consistencia_semantica). É da regra, não da versão.',
  severidade STRING COMMENT 'P0 (crítica: violada acima do limite, veta a certificação do dia), P1 (alta), P2 (média) ou P3 (baixa). É o peso da regra no score (4, 3, 2 e 1).',
  severidade_origem STRING COMMENT 'declarada (o dono classificou a regra) ou derivada do tipo (erro = P1, aviso = P2, enquanto o dono não classifica).',
  dono STRING COMMENT 'Área dona da regra: aprova versões novas e responde pela triagem das falhas.',
  coluna_data STRING COMMENT 'Coluna do dado que decide a versão vigente (a data do dado, não a da execução).',
  status STRING COMMENT 'proposta (ainda não vale), aprovada (vale na sua vigência) ou recusada.',
  vigente_de DATE COMMENT 'Primeiro dia do dado em que a versão vale (inclusive); nulo = desde sempre.',
  vigente_ate DATE COMMENT 'Dia do dado em que a versão deixa de valer (exclusive); nulo = sem fim.',
  limite_taxa DOUBLE COMMENT 'Taxa de reprovação que o negócio aceita sem abrir ação; 0 = qualquer falha pede ação; nulo = ainda não definido.',
  funcao STRING COMMENT 'Função de checagem do DQX usada pela versão (is_not_null, sql_expression...).',
  argumentos STRING COMMENT 'Argumentos da checagem em JSON; em sql_expression, a expressão que dá TRUE no dado bom.',
  motivo STRING COMMENT 'Por que a versão existe ou o que mudou em relação à versão anterior.',
  origem STRING COMMENT 'De onde veio a versão: código, pergunta do questionário, triagem ou decisão registrada.',
  aprovado_por STRING COMMENT 'Papel de quem aprovou a versão (área ou cargo; nunca o e-mail da pessoa).',
  aprovado_em DATE COMMENT 'Dia em que a versão foi aprovada ou registrada no catálogo.',
  CONSTRAINT catalogo_regras_pk PRIMARY KEY (regra_id, versao)
)
COMMENT 'Catálogo das regras de qualidade do pos_venda, com versão e vigência pela data do dado (P41). Gerado por regras/catalogo/gerar_catalogo.py a partir de catalogo_regras.yml; não edite aqui.';

INSERT INTO pos_venda.regras.catalogo_regras VALUES
('pendencia_id_nulo', 1, 'Toda pendência tem identificador', 'erro', 'cobranca', 'completude', 'P1', 'derivada do tipo', 'financeiro_pos_venda', 'data_extracao', 'aprovada', NULL, NULL, 0.0, 'is_not_null', '{"column": "pendencia_id"}', 'regra original da barreira da silver', 'carga_diaria/gerar_carga.py (MOTIVO_REJEICAO)', 'dono do projeto', DATE'2026-11-26'),
('tipo_evento_invalido', 1, 'O evento é NOVA, ATUALIZACAO ou BAIXA', 'erro', 'cobranca', 'validade', 'P1', 'derivada do tipo', 'financeiro_pos_venda', 'data_extracao', 'aprovada', NULL, DATE'2027-01-11', 0.0, 'sql_expression', '{"expression": "coalesce(tipo_evento IN (''NOVA'', ''ATUALIZACAO'', ''BAIXA''), false)", "msg": "tipo_evento nulo ou fora de NOVA, ATUALIZACAO, BAIXA"}', 'regra original da barreira da silver', 'carga_diaria/gerar_carga.py (MOTIVO_REJEICAO)', 'dono do projeto', DATE'2026-11-26'),
('tipo_evento_invalido', 2, 'O evento é NOVA, ATUALIZACAO ou BAIXA', 'erro', 'cobranca', 'validade', 'P1', 'derivada do tipo', 'financeiro_pos_venda', 'data_extracao', 'aprovada', DATE'2027-01-11', NULL, 0.0, 'sql_expression', '{"expression": "coalesce(tipo_evento IN (''NOVA'', ''ATUALIZACAO'', ''BAIXA'', ''ESTORNO''), false)", "msg": "tipo_evento nulo ou fora de NOVA, ATUALIZACAO, BAIXA, ESTORNO"}', 'ESTORNO é evento válido: desfaz a baixa e reabre a pendência (fluxo de reabertura na silver, N88)', 'questionário do negócio, pergunta 2, respondida por especialista financeiro simulado (agente) em 09/12/2026', 'dono do projeto', DATE'2026-12-10'),
('status_cobranca_invalido', 1, 'O status de cobrança é um dos 6 aceitos', 'erro', 'cobranca', 'validade', 'P1', 'derivada do tipo', 'financeiro_pos_venda', 'data_extracao', 'aprovada', NULL, DATE'2027-01-11', 0.0, 'sql_expression', '{"expression": "coalesce(status_cobranca IN (''PENDENTE'', ''EM_COBRANCA'', ''PROMESSA_PAGAMENTO'', ''NEGOCIADO'', ''COBRANCA_EXTERNA'', ''PAGA''), false)", "msg": "status_cobranca nulo ou fora do domínio"}', 'regra original da barreira da silver', 'carga_diaria/gerar_carga.py (MOTIVO_REJEICAO)', 'dono do projeto', DATE'2026-11-26'),
('status_cobranca_invalido', 2, 'O status de cobrança é um dos 6 aceitos', 'erro', 'cobranca', 'validade', 'P1', 'derivada do tipo', 'financeiro_pos_venda', 'data_extracao', 'aprovada', DATE'2027-01-11', NULL, 0.0, 'sql_expression', '{"expression": "coalesce(status_cobranca IN (''PENDENTE'', ''EM_COBRANCA'', ''PROMESSA_PAGAMENTO'', ''NEGOCIADO'', ''COBRANCA_EXTERNA'', ''PAGA'', ''CANCELADO''), false)", "msg": "status_cobranca nulo ou fora do domínio"}', 'CANCELADO é status válido (apólice cancelada encerra a cobrança da parcela)', 'questionário do negócio, pergunta 3, respondida por especialista financeiro simulado (agente) em 09/12/2026', 'dono do projeto', DATE'2026-12-09'),
('valor_parcela_nao_positivo', 1, 'A parcela tem valor maior que zero', 'erro', 'cobranca', 'validade', 'P1', 'derivada do tipo', 'financeiro_pos_venda', 'data_extracao', 'aprovada', NULL, NULL, 0.0, 'sql_expression', '{"expression": "coalesce(valor_parcela > 0, false)", "msg": "valor_parcela nulo, zero ou negativo"}', 'regra original da barreira da silver', 'carga_diaria/gerar_carga.py (MOTIVO_REJEICAO)', 'dono do projeto', DATE'2026-11-26'),
('valor_total_inconsistente', 1, 'O total pendente é parcela + multa + juros informados', 'erro', 'cobranca', 'consistencia', 'P1', 'derivada do tipo', 'financeiro_pos_venda', 'data_extracao', 'aprovada', NULL, NULL, 0.0, 'sql_expression', '{"expression": "coalesce(abs(valor_total_pendente - (valor_parcela + valor_multa + valor_juros)) < 0.01, true)", "msg": "valor_total_pendente diferente de parcela + multa + juros"}', 'regra original da barreira da silver', 'carga_diaria/gerar_carga.py (MOTIVO_REJEICAO)', 'dono do projeto', DATE'2026-11-26'),
('vencimento_nao_anterior_ao_evento', 1, 'O vencimento é anterior à data do evento', 'erro', 'cobranca', 'consistencia', 'P1', 'derivada do tipo', 'financeiro_pos_venda', 'data_extracao', 'aprovada', NULL, NULL, 0.0, 'sql_expression', '{"expression": "coalesce(data_vencimento < data_extracao, true)", "msg": "data_vencimento igual ou depois da data do evento"}', 'regra original da barreira da silver', 'carga_diaria/gerar_carga.py (MOTIVO_REJEICAO)', 'dono do projeto', DATE'2026-11-26'),
('atraso_nao_confere_com_as_datas', 1, 'Os dias de atraso batem com as datas', 'erro', 'cobranca', 'consistencia', 'P1', 'derivada do tipo', 'financeiro_pos_venda', 'data_extracao', 'aprovada', NULL, NULL, 0.0, 'sql_expression', '{"expression": "coalesce(dias_atraso = datediff(data_extracao, data_vencimento), true)", "msg": "dias_atraso não confere com as datas"}', 'regra original da barreira da silver', 'carga_diaria/gerar_carga.py (MOTIVO_REJEICAO)', 'dono do projeto', DATE'2026-11-26'),
('valores_fora_da_regra', 1, 'Multa, juros e total seguem a regra de cálculo', 'erro', 'cobranca', 'consistencia', 'P1', 'derivada do tipo', 'financeiro_pos_venda', 'data_extracao', 'aprovada', NULL, DATE'2027-01-11', 0.0, 'sql_expression', '{"expression": "coalesce((valor_multa <=> pos_venda.regras.valor_multa(valor_parcela)) AND (valor_juros <=> pos_venda.regras.valor_juros(valor_parcela, dias_atraso)) AND (valor_total_pendente <=> pos_venda.regras.valor_total_pendente(valor_parcela, dias_atraso)), false)", "msg": "multa, juros ou total fora da regra de cálculo"}', 'regra original da barreira da silver', 'carga_diaria/gerar_carga.py (MOTIVO_REJEICAO)', 'dono do projeto', DATE'2026-11-26'),
('valores_fora_da_regra', 2, 'Multa, juros e total seguem a regra de cálculo', 'erro', 'cobranca', 'consistencia', 'P1', 'derivada do tipo', 'financeiro_pos_venda', 'data_extracao', 'aprovada', DATE'2027-01-11', NULL, 0.0, 'sql_expression', '{"expression": "coalesce((valor_multa <=> pos_venda.regras.valor_multa_v2(valor_parcela, dias_atraso)) AND (valor_juros <=> pos_venda.regras.valor_juros(valor_parcela, dias_atraso)) AND (valor_total_pendente <=> pos_venda.regras.valor_total_pendente_v2(valor_parcela, dias_atraso)), false)", "msg": "multa, juros ou total fora da regra de cálculo (multa v2)"}', 'sem multa no dia do vencimento: pagar no vencimento não é atraso (valor_multa_v2)', 'questionário do negócio, pergunta 5, respondida por especialista financeiro simulado (agente) em 09/12/2026', 'dono do projeto', DATE'2026-12-10'),
('baixa_sem_data_ou_valor_pago', 1, 'Toda baixa tem data e valor pago', 'erro', 'cobranca', 'completude', 'P0', 'declarada', 'financeiro_pos_venda', 'data_extracao', 'aprovada', NULL, NULL, 0.0, 'sql_expression', '{"expression": "coalesce(NOT (tipo_evento = ''BAIXA'' AND (data_baixa IS NULL OR valor_pago IS NULL)), true)", "msg": "baixa sem data ou sem valor pago"}', 'regra original da barreira da silver', 'carga_diaria/gerar_carga.py (MOTIVO_REJEICAO)', 'dono do projeto', DATE'2026-11-26'),
('uf_invalida', 1, 'A UF do cliente é uma das 27', 'erro', 'carteira', 'validade', 'P1', 'derivada do tipo', 'financeiro_pos_venda', 'data_extracao', 'aprovada', NULL, NULL, 0.0, 'sql_expression', '{"expression": "coalesce(upper(trim(cliente_uf)) IN (''AC'', ''AL'', ''AP'', ''AM'', ''BA'', ''CE'', ''DF'', ''ES'', ''GO'', ''MA'', ''MT'', ''MS'', ''MG'', ''PA'', ''PB'', ''PR'', ''PE'', ''PI'', ''RJ'', ''RN'', ''RS'', ''RO'', ''RR'', ''SC'', ''SP'', ''SE'', ''TO''), true)", "msg": "UF do cliente fora das 27 UFs"}', 'regra original da barreira da silver', 'carga_diaria/gerar_carga.py (MOTIVO_REJEICAO)', 'dono do projeto', DATE'2026-11-26'),
('cliente_menor_de_idade', 1, 'O cliente tem 18 anos ou mais', 'erro', 'carteira', 'validade', 'P1', 'derivada do tipo', 'financeiro_pos_venda', 'data_extracao', 'aprovada', NULL, NULL, 0.0, 'sql_expression', '{"expression": "coalesce(cliente_idade >= 18, true)", "msg": "cliente com menos de 18 anos"}', 'regra original da barreira da silver', 'carga_diaria/gerar_carga.py (MOTIVO_REJEICAO)', 'dono do projeto', DATE'2026-11-26'),
('email_ausente', 1, 'O cliente tem e-mail cadastrado', 'aviso', 'carteira', 'completude', 'P2', 'derivada do tipo', 'financeiro_pos_venda', 'data_extracao', 'aprovada', NULL, DATE'2027-01-11', NULL, 'is_not_null', '{"column": "cliente_email"}', 'aviso original do DQX como código', 'dqx_codigo/checks_pendencias.yml', 'dono do projeto', DATE'2026-11-26'),
('email_ausente', 2, 'O cliente tem e-mail cadastrado', 'aviso', 'carteira', 'completude', 'P2', 'derivada do tipo', 'financeiro_pos_venda', 'data_extracao', 'aprovada', DATE'2027-01-11', NULL, 0.1, 'is_not_null', '{"column": "cliente_email"}', 'até 10% de e-mail ausente é aceitável numa carteira com legado; a meta é 5%', 'questionário do negócio, pergunta 6, respondida por especialista financeiro simulado (agente) em 09/12/2026', 'dono do projeto', DATE'2026-12-09'),
('forma_pagamento_ausente', 1, 'A pendência tem forma de pagamento', 'aviso', 'cobranca', 'completude', 'P2', 'derivada do tipo', 'financeiro_pos_venda', 'data_extracao', 'aprovada', NULL, NULL, NULL, 'is_not_null', '{"column": "forma_pagamento"}', 'aviso original do DQX como código', 'dqx_codigo/checks_pendencias.yml', 'dono do projeto', DATE'2026-11-26'),
('periodicidade_fora_do_dominio', 1, 'A periodicidade é mensal, trimestral, semestral ou anual', 'aviso', 'carteira', 'validade', 'P2', 'derivada do tipo', 'financeiro_pos_venda', 'data_extracao', 'aprovada', NULL, NULL, NULL, 'sql_expression', '{"expression": "coalesce(periodicidade_pagamento IN (''MENSAL'', ''TRIMESTRAL'', ''SEMESTRAL'', ''ANUAL''), true)", "msg": "periodicidade fora do domínio (ex.: QUINZENAL, BIMESTRAL)"}', 'aviso original do DQX como código', 'dqx_codigo/checks_pendencias.yml', 'dono do projeto', DATE'2026-11-26'),
('evento_repetido', 1, 'O evento não se repete (mesma pendência, tipo e data)', 'aviso', 'qualidade', 'unicidade', 'P2', 'derivada do tipo', 'financeiro_pos_venda', 'data_extracao', 'aprovada', NULL, NULL, 0.01, 'is_unique', '{"columns": ["pendencia_id", "tipo_evento", "data_extracao"]}', 'nenhuma regra do catálogo cobria a dimensão unicidade (C13); a duplicata só era medida no DQX Studio e na mv_qualidade_dados', 'decisão do dono em 02/12/2026 (C13): proposta e aprovada no mesmo dia', 'dono do projeto', DATE'2026-12-02'),
('ponto_venda_sem_codigo', 1, 'A pendência tem o código do ponto de venda', 'aviso', 'carteira', 'completude', 'P2', 'derivada do tipo', 'financeiro_pos_venda', 'data_extracao', 'aprovada', NULL, NULL, NULL, 'is_not_null', '{"column": "ponto_venda_codigo"}', 'o incidente I38 (ponto de venda sem código) não tinha regra, e a gold não enxerga o vazio (C33)', 'decisão do dono em 08/12/2026 (C33): aviso, proposto e aprovado no mesmo dia', 'dono do projeto', DATE'2026-12-08'),
('baixa_informada_no_prazo', 1, 'A baixa chega até 1 dia depois de acontecer', 'aviso', 'cobranca', 'tempestividade', 'P2', 'derivada do tipo', 'financeiro_pos_venda', 'data_extracao', 'aprovada', NULL, NULL, NULL, 'sql_expression', '{"expression": "coalesce(tipo_evento <> ''BAIXA'' OR datediff(data_extracao, data_baixa) BETWEEN 0 AND 1, true)", "msg": "baixa informada mais de 1 dia depois de acontecer"}', 'a dimensão tempestividade não tinha regra; baixa informada tarde atrasa a recuperação e infla a carteira em aberto', 'decisão do dono em 08/12/2026: aviso, proposto e aprovado no mesmo dia', 'dono do projeto', DATE'2026-12-08');

CREATE TABLE IF NOT EXISTS pos_venda.regras.triagem_regras (
  triagem_id STRING NOT NULL COMMENT 'Identificador da triagem, por exemplo T-2026-11-30-01.',
  regra_id STRING NOT NULL COMMENT 'Regra triada (regra_id do catálogo).',
  versao INT COMMENT 'Versão triada; nula vale para todas as versões no período.',
  periodo_de DATE NOT NULL COMMENT 'Primeiro dia do dado coberto pela triagem (inclusive).',
  periodo_ate DATE NOT NULL COMMENT 'Último dia do dado coberto pela triagem (inclusive).',
  classificacao STRING NOT NULL COMMENT 'dado_ruim (corrigir na origem), regra_errada (nova versão), fora_da_vigencia (versão errada aplicada) ou esperado (falha conhecida e aceita).',
  decisao STRING COMMENT 'O que foi decidido, em uma frase de negócio.',
  acao STRING COMMENT 'Ação do plano de ação, ou a pergunta do questionário que vai gerar a nova versão.',
  dono STRING COMMENT 'Área responsável pela ação (nunca o e-mail da pessoa).',
  registrado_em TIMESTAMP COMMENT 'Quando a triagem foi registrada.'
)
COMMENT 'Triagem das falhas de regra: cada semana com falha recebe uma classificação e uma ação. Fecha o ciclo de retroalimentação (P41): regra errada vira versão nova; dado ruim vira ação no plano.';

ALTER TABLE pos_venda.regras.triagem_regras DROP CONSTRAINT IF EXISTS classificacao_valida;

ALTER TABLE pos_venda.regras.triagem_regras ADD CONSTRAINT classificacao_valida CHECK (classificacao IN ('dado_ruim', 'regra_errada', 'fora_da_vigencia', 'esperado'));

CREATE OR REPLACE FUNCTION pos_venda.regras.versao_vigente(
  regra STRING COMMENT 'regra_id do catálogo, por exemplo uf_invalida',
  dia DATE COMMENT 'data do dado (data_extracao do evento)')
RETURNS INT
COMMENT 'Versão aprovada da regra que vale para o dado do dia informado (P41); nula quando a regra não vale nesse dia.'
RETURN (SELECT max(c.versao) FROM pos_venda.regras.catalogo_regras c
        WHERE c.regra_id = regra AND c.status = 'aprovada'
          AND dia >= coalesce(c.vigente_de, DATE'0001-01-01') AND dia < coalesce(c.vigente_ate, DATE'9999-12-31'));

CREATE OR REPLACE VIEW pos_venda.regras.v_falhas_regras (
  dia COMMENT 'Dia do dado (data_extracao do evento).',
  fonte COMMENT 'barreira (quarentena diária da silver, só erros) ou dqx_codigo (última execução do DQX como código, erros e avisos).',
  regra_id COMMENT 'Nome estável da regra.',
  versao COMMENT 'Versão vigente no dia do dado, pelo catálogo.',
  titulo COMMENT 'A regra em linguagem de negócio.',
  tipo COMMENT 'erro (barra o evento) ou aviso (o evento entra marcado).',
  dimensao COMMENT 'Dimensão de qualidade da regra: completude, validade, consistencia, unicidade ou tempestividade.',
  dono COMMENT 'Área dona da regra.',
  limite_taxa COMMENT 'Taxa de reprovação aceita pelo negócio; nulo = ainda não definida.',
  avaliados COMMENT 'Eventos do dia avaliados pela fonte.',
  reprovados COMMENT 'Eventos do dia reprovados pela regra; zero aparece, para mostrar que a regra foi checada (L84).',
  taxa COMMENT 'Reprovados dividido por avaliados, entre 0 e 1.',
  acima_do_limite COMMENT 'Verdadeiro quando a taxa passa do limite aceito (limite nulo conta como zero).'
)
COMMENT 'Falhas por dia, fonte, regra e versão vigente (P41). Na barreira, cada evento barrado conta só no primeiro motivo; no DQX, em todas as regras que violou. Base da triagem e da retroalimentação.'
AS WITH dias AS (SELECT data_extracao AS dia, count(*) AS avaliados FROM pos_venda.bronze.pagamentos_pendentes_eventos GROUP BY 1),
barreira AS (SELECT data_extracao AS dia, motivo_rejeicao AS regra_id, count(*) AS reprovados FROM pos_venda.silver.pendencia_evento_quarentena GROUP BY 1, 2),
dqx_linhas AS (   -- só o nome de cada regra violada: erros e avisos
  SELECT data_extracao AS dia, concat(coalesce(transform(_errors, v -> v.name), array()), coalesce(transform(_warnings, v -> v.name), array())) AS nomes
  FROM pos_venda.dqx_codigo.eventos_quarentena
  UNION ALL
  SELECT data_extracao, coalesce(transform(_warnings, v -> v.name), array()) FROM pos_venda.dqx_codigo.eventos_validos),
dqx_dias AS (SELECT dia, count(*) AS avaliados FROM dqx_linhas GROUP BY 1),
dqx AS (SELECT dia, regra_id, count(*) AS reprovados FROM (SELECT dia, explode(nomes) AS regra_id FROM dqx_linhas) GROUP BY 1, 2),
base AS (
  SELECT d.dia, 'barreira' AS fonte, c.regra_id, c.versao, c.titulo, c.tipo, c.dimensao, c.dono, c.limite_taxa, d.avaliados,
         coalesce(b.reprovados, 0) AS reprovados
  FROM dias d JOIN pos_venda.regras.catalogo_regras c ON c.tipo = 'erro' AND c.status = 'aprovada' AND d.dia >= coalesce(c.vigente_de, DATE'0001-01-01') AND d.dia < coalesce(c.vigente_ate, DATE'9999-12-31')
  LEFT JOIN barreira b ON b.dia = d.dia AND b.regra_id = c.regra_id
  UNION ALL
  SELECT d.dia, 'dqx_codigo', c.regra_id, c.versao, c.titulo, c.tipo, c.dimensao, c.dono, c.limite_taxa, d.avaliados,
         coalesce(x.reprovados, 0)
  FROM dqx_dias d JOIN pos_venda.regras.catalogo_regras c ON c.status = 'aprovada' AND d.dia >= coalesce(c.vigente_de, DATE'0001-01-01') AND d.dia < coalesce(c.vigente_ate, DATE'9999-12-31')
  LEFT JOIN dqx x ON x.dia = d.dia AND x.regra_id = c.regra_id)
SELECT dia, fonte, regra_id, versao, titulo, tipo, dimensao, dono, limite_taxa, avaliados, reprovados,
       reprovados / avaliados AS taxa, reprovados / avaliados > coalesce(limite_taxa, 0) AS acima_do_limite
FROM base;

CREATE OR REPLACE VIEW pos_venda.regras.v_triagem_pendente (
  semana COMMENT 'Segunda-feira da semana do dado.',
  fonte COMMENT 'barreira ou dqx_codigo.',
  regra_id COMMENT 'Nome estável da regra.',
  versao COMMENT 'Versão vigente no dado da semana.',
  titulo COMMENT 'A regra em linguagem de negócio.',
  tipo COMMENT 'erro (barra o evento) ou aviso (o evento entra marcado).',
  dono COMMENT 'Área que precisa triar.',
  avaliados COMMENT 'Eventos da semana avaliados pela fonte.',
  reprovados COMMENT 'Eventos da semana reprovados pela regra.',
  taxa COMMENT 'Reprovados dividido por avaliados na semana.',
  limite_taxa COMMENT 'Taxa aceita pelo negócio; nulo = ainda não definida (pergunta B3 do questionário).',
  dias_com_falha COMMENT 'Dias da semana com ao menos uma reprovação.'
)
COMMENT 'O que falta triar (P41): semanas em que a regra passou do limite aceito e nenhuma triagem cobre o período. Cada linha pede uma classificação em triagem_regras.'
AS SELECT date_trunc('WEEK', f.dia)::DATE AS semana, f.fonte, f.regra_id, f.versao, f.titulo, f.tipo, f.dono,
       sum(f.avaliados) AS avaliados, sum(f.reprovados) AS reprovados, sum(f.reprovados) / sum(f.avaliados) AS taxa,
       max(f.limite_taxa) AS limite_taxa, count_if(f.reprovados > 0) AS dias_com_falha
FROM pos_venda.regras.v_falhas_regras f
WHERE NOT EXISTS (SELECT 1 FROM pos_venda.regras.triagem_regras t
                  WHERE t.regra_id = f.regra_id AND (t.versao IS NULL OR t.versao = f.versao)
                    AND f.dia BETWEEN t.periodo_de AND t.periodo_ate)
GROUP BY ALL
HAVING sum(f.reprovados) / sum(f.avaliados) > coalesce(max(f.limite_taxa), 0);

CREATE OR REPLACE VIEW pos_venda.regras.v_mudancas_regras (
  regra_id COMMENT 'Nome estável da regra.',
  versao COMMENT 'Versão que começou a valer.',
  mudou_em COMMENT 'Primeiro dia do dado julgado pela versão nova: a marca no eixo do tempo dos painéis.',
  titulo COMMENT 'A regra em linguagem de negócio.',
  motivo COMMENT 'O que mudou em relação à versão anterior.',
  origem COMMENT 'De onde veio a mudança: pergunta do questionário, triagem ou decisão.',
  aprovado_por COMMENT 'Papel de quem aprovou a versão.',
  aprovado_em COMMENT 'Dia da aprovação.'
)
COMMENT 'Mudanças de regra no tempo (P41): uma linha por versão com início de vigência. Os painéis marcam essas datas para explicar saltos na taxa de reprovação.'
AS SELECT regra_id, versao, vigente_de AS mudou_em, titulo, motivo, origem, aprovado_por, aprovado_em
FROM pos_venda.regras.catalogo_regras WHERE status = 'aprovada' AND vigente_de IS NOT NULL;

CREATE OR REPLACE VIEW pos_venda.regras.v_retroalimentacao (
  regra_id COMMENT 'Nome estável da regra.',
  titulo COMMENT 'A regra em linguagem de negócio.',
  tipo COMMENT 'erro (barra o evento) ou aviso (o evento entra marcado).',
  dimensao COMMENT 'Dimensão de qualidade da regra: completude, validade, consistencia, unicidade ou tempestividade.',
  dono COMMENT 'Área dona da regra.',
  versoes COMMENT 'Versões aprovadas da regra até hoje.',
  versao_atual COMMENT 'Versão aprovada mais recente.',
  reprovados COMMENT 'Reprovações em todas as fontes e versões.',
  dias_com_falha COMMENT 'Dias do dado com ao menos uma reprovação.',
  semanas_pendentes COMMENT 'Semanas acima do limite que ainda não foram triadas.',
  triagens COMMENT 'Triagens registradas para a regra.',
  dado_ruim COMMENT 'Triagens que apontaram dado ruim (ação na origem).',
  regra_errada COMMENT 'Triagens que apontaram a regra errada (falso positivo; gera versão nova).',
  fora_da_vigencia COMMENT 'Triagens em que a versão aplicada não era a do período.',
  esperado COMMENT 'Triagens de falha conhecida e aceita.',
  taxa_falso_positivo COMMENT 'regra_errada dividido por triagens: quanto a regra acusa sem razão.',
  ultima_triagem COMMENT 'Quando a regra foi triada pela última vez.'
)
COMMENT 'Indicadores da retroalimentação por regra (P41): quanto falha, quanto falta triar, o que a triagem concluiu e a taxa de falso positivo. Uma regra com falso positivo alto volta para o questionário.'
AS WITH c AS (SELECT regra_id, max_by(titulo, versao) AS titulo, max_by(tipo, versao) AS tipo,
                     max_by(dimensao, versao) AS dimensao, max_by(dono, versao) AS dono,
                     count(*) AS versoes, max(versao) AS versao_atual
              FROM pos_venda.regras.catalogo_regras WHERE status = 'aprovada' GROUP BY 1),
f AS (SELECT regra_id, sum(reprovados) AS reprovados, count(DISTINCT CASE WHEN reprovados > 0 THEN dia END) AS dias_com_falha
      FROM pos_venda.regras.v_falhas_regras GROUP BY 1),
p AS (SELECT regra_id, count(*) AS semanas_pendentes FROM pos_venda.regras.v_triagem_pendente GROUP BY 1),
t AS (SELECT regra_id, count(*) AS triagens, count_if(classificacao = 'dado_ruim') AS dado_ruim,
             count_if(classificacao = 'regra_errada') AS regra_errada, count_if(classificacao = 'fora_da_vigencia') AS fora_da_vigencia,
             count_if(classificacao = 'esperado') AS esperado, max(registrado_em) AS ultima_triagem
      FROM pos_venda.regras.triagem_regras GROUP BY 1)
SELECT c.regra_id, c.titulo, c.tipo, c.dimensao, c.dono, c.versoes, c.versao_atual, coalesce(f.reprovados, 0) AS reprovados,
       coalesce(f.dias_com_falha, 0) AS dias_com_falha, coalesce(p.semanas_pendentes, 0) AS semanas_pendentes,
       coalesce(t.triagens, 0) AS triagens, coalesce(t.dado_ruim, 0) AS dado_ruim, coalesce(t.regra_errada, 0) AS regra_errada,
       coalesce(t.fora_da_vigencia, 0) AS fora_da_vigencia, coalesce(t.esperado, 0) AS esperado,
       t.regra_errada / t.triagens AS taxa_falso_positivo, t.ultima_triagem
FROM c LEFT JOIN f USING (regra_id) LEFT JOIN p USING (regra_id) LEFT JOIN t USING (regra_id);

CREATE OR REPLACE VIEW pos_venda.regras.v_score_dimensao (
  dia COMMENT 'Dia do dado.',
  fonte COMMENT 'Fonte da medição, a mesma de v_falhas_regras.',
  dimensao COMMENT 'Dimensão de qualidade.',
  esperada COMMENT 'Verdadeiro quando a dimensão é esperada para o domínio (padrao.dimensoes_esperadas do catálogo).',
  score COMMENT 'Nota de 0 a 100: média de (1 - taxa de reprovação) das regras da dimensão, com peso pela severidade (P0 = 4, P1 = 3, P2 = 2, P3 = 1). Nula quando nenhuma regra mede a dimensão.',
  regras COMMENT 'Regras avaliadas na dimensão nesse dia e fonte.',
  regras_criticas_violadas COMMENT 'Regras P0 da dimensão acima do limite aceito.',
  status COMMENT 'medido, vetado (regra crítica violada) ou desconhecido (dimensão esperada sem regra: não conta como saudável).'
)
COMMENT 'Data Quality Score por dia, fonte e dimensão (P51). Dimensão esperada sem regra aparece como desconhecido, não como saudável. Gerado por regras/catalogo/gerar_catalogo.py a partir de catalogo_regras.yml; não edite aqui.'
AS WITH f AS (SELECT f.dia, f.fonte, f.regra_id, f.dimensao, f.taxa, f.acima_do_limite, c.severidade, CASE c.severidade WHEN 'P0' THEN 4 WHEN 'P1' THEN 3 WHEN 'P2' THEN 2 WHEN 'P3' THEN 1 END AS peso
           FROM pos_venda.regras.v_falhas_regras f
           JOIN (SELECT DISTINCT regra_id, severidade FROM pos_venda.regras.catalogo_regras) c ON c.regra_id = f.regra_id),
chaves AS (SELECT DISTINCT dia, fonte FROM f),
grade AS (SELECT k.*, e.dimensao FROM chaves k CROSS JOIN (SELECT explode(array('completude', 'validade', 'consistencia', 'unicidade', 'tempestividade')) AS dimensao) e
          UNION SELECT DISTINCT dia, fonte, dimensao FROM f),
m AS (SELECT dia, fonte, dimensao, round(100 * sum(peso * (1 - taxa)) / sum(peso), 2) AS score, count(*) AS regras,
             array_sort(collect_set(CASE WHEN severidade = 'P0' AND acima_do_limite THEN regra_id END)) AS criticas
      FROM f GROUP BY ALL)
SELECT g.dia, g.fonte, g.dimensao, array_contains(array('completude', 'validade', 'consistencia', 'unicidade', 'tempestividade'), g.dimensao) AS esperada, m.score,
       coalesce(m.regras, 0) AS regras, coalesce(m.criticas, array()) AS regras_criticas_violadas,
       CASE WHEN m.regras IS NULL THEN 'desconhecido' WHEN size(m.criticas) > 0 THEN 'vetado' ELSE 'medido' END AS status
FROM grade g LEFT JOIN m ON m.dia = g.dia AND m.fonte = g.fonte AND m.dimensao = g.dimensao;

CREATE OR REPLACE VIEW pos_venda.regras.v_score_qualidade (
  dia COMMENT 'Dia do dado.',
  fonte COMMENT 'Fonte da medição, a mesma de v_falhas_regras.',
  score COMMENT 'Data Quality Score de 0 a 100: média de (1 - taxa de reprovação) de todas as regras avaliadas, com peso pela severidade (P0 = 4, P1 = 3, P2 = 2, P3 = 1).',
  regras_avaliadas COMMENT 'Regras avaliadas no dia e na fonte.',
  cobertura COMMENT 'Fração das dimensões esperadas medidas por ao menos uma regra (0 a 1).',
  dimensoes_sem_regra COMMENT 'Dimensões esperadas sem nenhuma regra: o que está desconhecido, não saudável.',
  regras_criticas_violadas COMMENT 'Regras P0 acima do limite aceito: vetam a certificação, mesmo com score alto.',
  meta_score COMMENT 'Meta aprovada pelo dono (padrao.meta_score do catálogo); nula enquanto não houver meta.',
  status COMMENT 'vetado (regra crítica violada), parcial (cobertura abaixo de 1), sem_meta, certificavel ou abaixo_da_meta, nessa ordem de precedência.'
)
COMMENT 'Data Quality Score por dia e fonte (P51): nota ponderada pela severidade, cobertura das dimensões esperadas e veto da regra crítica. Status certificavel só com cobertura completa, sem veto e com meta aprovada.'
AS WITH f AS (SELECT f.dia, f.fonte, f.regra_id, f.dimensao, f.taxa, f.acima_do_limite, c.severidade, CASE c.severidade WHEN 'P0' THEN 4 WHEN 'P1' THEN 3 WHEN 'P2' THEN 2 WHEN 'P3' THEN 1 END AS peso
           FROM pos_venda.regras.v_falhas_regras f
           JOIN (SELECT DISTINCT regra_id, severidade FROM pos_venda.regras.catalogo_regras) c ON c.regra_id = f.regra_id)
SELECT dia, fonte, round(100 * sum(peso * (1 - taxa)) / sum(peso), 2) AS score, count(*) AS regras_avaliadas,
       size(array_intersect(collect_set(dimensao), array('completude', 'validade', 'consistencia', 'unicidade', 'tempestividade'))) / 5 AS cobertura,
       array_sort(array_except(array('completude', 'validade', 'consistencia', 'unicidade', 'tempestividade'), collect_set(dimensao))) AS dimensoes_sem_regra,
       array_sort(collect_set(CASE WHEN severidade = 'P0' AND acima_do_limite THEN regra_id END)) AS regras_criticas_violadas,
       CAST(NULL AS DOUBLE) AS meta_score,
       CASE WHEN count_if(severidade = 'P0' AND acima_do_limite) > 0 THEN 'vetado'
            WHEN size(array_except(array('completude', 'validade', 'consistencia', 'unicidade', 'tempestividade'), collect_set(dimensao))) > 0 THEN 'parcial'
            WHEN CAST(NULL AS DOUBLE) IS NULL THEN 'sem_meta'
            WHEN round(100 * sum(peso * (1 - taxa)) / sum(peso), 2) >= CAST(NULL AS DOUBLE) THEN 'certificavel' ELSE 'abaixo_da_meta' END AS status
FROM f GROUP BY ALL;

-- GERADO por dominios/piloto_credito/gerar_medalhao.py: não edite, mude o gerador e rode `gerar`.
-- {catalogo_piloto} e {origem_a} a {origem_d} são apelidos (R10): o nome real entra só na execução.

CREATE SCHEMA IF NOT EXISTS {catalogo_piloto}.regras COMMENT 'Piloto C08: catálogo das regras de qualidade com versão e vigência, triagem das falhas e visões da retroalimentação (T4.8, P41)';

CREATE TABLE IF NOT EXISTS {catalogo_piloto}.dq.dqx_falhas_dia (
  execucao_id STRING COMMENT 'Execução do DQX como código; agrupa as linhas da mesma rodada',
  executado_em TIMESTAMP COMMENT 'Quando a execução aplicou as checagens (UTC)',
  base STRING COMMENT 'Apelido da base avaliada (origem_a a origem_d; R10)',
  dia DATE COMMENT 'Dia do dado (coluna_data do catálogo da base): decide a versão vigente da regra (P41)',
  regra STRING COMMENT 'Nome estável da regra (P09)',
  avaliadas BIGINT COMMENT 'Linhas da base nesse dia',
  reprovadas BIGINT COMMENT 'Linhas do dia que reprovaram a regra; zero aparece. Na unicidade, todas as linhas do grupo'
) COMMENT 'Piloto C08: falhas do DQX como código por execução, base, dia do dado e regra. Gravada pela tarefa dqx do job; lida pela regras.v_falhas_regras (T4.8)';

CREATE OR REPLACE TABLE {catalogo_piloto}.regras.catalogo_regras (
  base STRING NOT NULL COMMENT 'Base (tabela de origem, por apelido) que a regra julga.',
  regra_id STRING NOT NULL COMMENT 'Nome estável da regra: é o motivo de rejeição na quarentena e o nome da checagem no DQX.',
  versao INT NOT NULL COMMENT 'Número da versão da regra (1, 2, ...). Versão aprovada nunca é reescrita nem apagada.',
  titulo STRING COMMENT 'A regra em linguagem de negócio, como respondida no questionário.',
  tipo STRING COMMENT 'erro (barra a linha e o manda para a quarentena) ou aviso (a linha entra marcada).',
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
COMMENT 'Catálogo das regras de qualidade do piloto C08 (4 bases, uma regra julga uma base), com versão e vigência pela data do dado (P41). Gerado por dominios/piloto_credito/gerar_medalhao.py a partir de specs/piloto_credito/regras/*.yml; não edite aqui.';

INSERT INTO {catalogo_piloto}.regras.catalogo_regras VALUES
('origem_a', 'cliente_duplicado', 1, 'Cada cliente aparece uma vez no cadastro', 'aviso', 'carteira', 'unicidade', 'P2', 'derivada do tipo', 'credito_piloto', 'data_cadastro', 'aprovada', NULL, DATE'2026-12-06', NULL, 'is_unique', '{"columns": ["cliente_id"]}', 'resposta do dono ao G3 e aprovação das regras no G4 (piloto C08)', 'specs/piloto_credito/MAPEAMENTO.md', 'dono do projeto', DATE'2026-12-06'),
('origem_a', 'cliente_duplicado', 2, 'Cada cliente aparece uma vez no cadastro', 'aviso', 'carteira', 'unicidade', 'P2', 'derivada do tipo', 'credito_piloto', 'data_cadastro', 'aprovada', DATE'2026-12-06', NULL, 0.01, 'is_unique', '{"columns": ["cliente_id"]}', 'limite de 1% aceito pelo dono na T4.9; na versão 1 o limite era nulo e qualquer falha pedia triagem', 'specs/piloto_credito/DECISOES.md § Plano de ação (T4.9)', 'dono do projeto', DATE'2026-12-06'),
('origem_a', 'cpf_nulo', 1, 'Todo cliente tem CPF', 'aviso', 'carteira', 'completude', 'P2', 'derivada do tipo', 'credito_piloto', 'data_cadastro', 'aprovada', NULL, DATE'2026-12-06', NULL, 'is_not_null', '{"column": "cpf"}', 'resposta do dono ao G3 e aprovação das regras no G4 (piloto C08)', 'specs/piloto_credito/MAPEAMENTO.md', 'dono do projeto', DATE'2026-12-06'),
('origem_a', 'cpf_nulo', 2, 'Todo cliente tem CPF', 'aviso', 'carteira', 'completude', 'P2', 'derivada do tipo', 'credito_piloto', 'data_cadastro', 'aprovada', DATE'2026-12-06', NULL, 0.01, 'is_not_null', '{"column": "cpf"}', 'limite de 1% aceito pelo dono na T4.9; na versão 1 o limite era nulo e qualquer falha pedia triagem', 'specs/piloto_credito/DECISOES.md § Plano de ação (T4.9)', 'dono do projeto', DATE'2026-12-06'),
('origem_a', 'nascimento_no_futuro', 1, 'A data de nascimento não está no futuro', 'erro', 'carteira', 'validade', 'P1', 'derivada do tipo', 'credito_piloto', 'data_cadastro', 'aprovada', NULL, NULL, 0.0, 'sql_expression', '{"expression": "data_nascimento <= current_date()"}', 'resposta do dono ao G3 e aprovação das regras no G4 (piloto C08)', 'specs/piloto_credito/MAPEAMENTO.md', 'dono do projeto', DATE'2026-12-06'),
('origem_b', 'moeda_invalida', 1, 'O contrato é em reais', 'erro', 'carteira', 'validade', 'P1', 'derivada do tipo', 'credito_piloto', 'data_contratacao', 'aprovada', NULL, NULL, 0.0, 'sql_expression', '{"expression": "moeda = ''BRL''"}', 'resposta do dono ao G3 e aprovação das regras no G4 (piloto C08)', 'specs/piloto_credito/MAPEAMENTO.md', 'dono do projeto', DATE'2026-12-06'),
('origem_b', 'valor_contratado_negativo', 1, 'O valor contratado é positivo', 'erro', 'carteira', 'validade', 'P1', 'derivada do tipo', 'credito_piloto', 'data_contratacao', 'aprovada', NULL, NULL, 0.0, 'sql_expression', '{"expression": "valor_contratado > 0"}', 'resposta do dono ao G3 e aprovação das regras no G4 (piloto C08)', 'specs/piloto_credito/MAPEAMENTO.md', 'dono do projeto', DATE'2026-12-06'),
('origem_b', 'contrato_sem_cliente', 1, 'O cliente do contrato está no cadastro', 'aviso', 'carteira', 'consistencia', 'P2', 'derivada do tipo', 'credito_piloto', 'data_contratacao', 'aprovada', NULL, DATE'2026-12-06', NULL, 'sql_expression', '{"expression": "cliente_id IN (SELECT cliente_id FROM {origem_a})"}', 'resposta do dono ao G3 e aprovação das regras no G4 (piloto C08)', 'specs/piloto_credito/MAPEAMENTO.md', 'dono do projeto', DATE'2026-12-06'),
('origem_b', 'contrato_sem_cliente', 2, 'O cliente do contrato está no cadastro', 'aviso', 'carteira', 'consistencia', 'P2', 'derivada do tipo', 'credito_piloto', 'data_contratacao', 'aprovada', DATE'2026-12-06', NULL, 0.01, 'sql_expression', '{"expression": "cliente_id IN (SELECT cliente_id FROM {origem_a})"}', 'limite de 1% aceito pelo dono na T4.9; na versão 1 o limite era nulo e qualquer falha pedia triagem', 'specs/piloto_credito/DECISOES.md § Plano de ação (T4.9)', 'dono do projeto', DATE'2026-12-06'),
('origem_c', 'posicao_duplicada', 1, 'Uma parcela em aberto por contrato por dia', 'aviso', 'cobranca', 'unicidade', 'P2', 'derivada do tipo', 'credito_piloto', 'data_base', 'aprovada', NULL, DATE'2026-12-06', NULL, 'is_unique', '{"columns": ["data_base", "contrato_id"]}', 'resposta do dono ao G3 e aprovação das regras no G4 (piloto C08)', 'specs/piloto_credito/MAPEAMENTO.md', 'dono do projeto', DATE'2026-12-06'),
('origem_c', 'posicao_duplicada', 2, 'Uma parcela em aberto por contrato por dia', 'aviso', 'cobranca', 'unicidade', 'P2', 'derivada do tipo', 'credito_piloto', 'data_base', 'aprovada', DATE'2026-12-06', NULL, 0.01, 'is_unique', '{"columns": ["data_base", "contrato_id"]}', 'limite de 1% aceito pelo dono na T4.9; na versão 1 o limite era nulo e qualquer falha pedia triagem', 'specs/piloto_credito/DECISOES.md § Plano de ação (T4.9)', 'dono do projeto', DATE'2026-12-06'),
('origem_c', 'contrato_nulo', 1, 'Toda linha da posição tem contrato', 'erro', 'cobranca', 'completude', 'P1', 'derivada do tipo', 'credito_piloto', 'data_base', 'aprovada', NULL, NULL, 0.0, 'is_not_null', '{"column": "contrato_id"}', 'resposta do dono ao G3 e aprovação das regras no G4 (piloto C08)', 'specs/piloto_credito/MAPEAMENTO.md', 'dono do projeto', DATE'2026-12-06'),
('origem_c', 'contrato_inexistente', 1, 'O contrato da posição existe', 'aviso', 'cobranca', 'consistencia', 'P2', 'derivada do tipo', 'credito_piloto', 'data_base', 'aprovada', NULL, DATE'2026-12-06', NULL, 'sql_expression', '{"expression": "contrato_id IS NULL OR contrato_id IN (SELECT contrato_id FROM {origem_b})"}', 'resposta do dono ao G3 e aprovação das regras no G4 (piloto C08)', 'specs/piloto_credito/MAPEAMENTO.md', 'dono do projeto', DATE'2026-12-06'),
('origem_c', 'contrato_inexistente', 2, 'O contrato da posição existe', 'aviso', 'cobranca', 'consistencia', 'P2', 'derivada do tipo', 'credito_piloto', 'data_base', 'aprovada', DATE'2026-12-06', NULL, 0.01, 'sql_expression', '{"expression": "contrato_id IS NULL OR contrato_id IN (SELECT contrato_id FROM {origem_b})"}', 'limite de 1% aceito pelo dono na T4.9; na versão 1 o limite era nulo e qualquer falha pedia triagem', 'specs/piloto_credito/DECISOES.md § Plano de ação (T4.9)', 'dono do projeto', DATE'2026-12-06'),
('origem_c', 'saldo_inconsistente', 1, 'O saldo devedor é principal + juros + multa', 'erro', 'cobranca', 'consistencia', 'P1', 'derivada do tipo', 'credito_piloto', 'data_base', 'aprovada', NULL, NULL, 0.0, 'sql_expression', '{"expression": "abs(valor_saldo_devedor - (valor_principal + valor_juros + valor_multa)) <= 0.01"}', 'resposta do dono ao G3 e aprovação das regras no G4 (piloto C08)', 'specs/piloto_credito/MAPEAMENTO.md', 'dono do projeto', DATE'2026-12-06'),
('origem_c', 'atraso_negativo', 1, 'Os dias de atraso não são negativos', 'erro', 'cobranca', 'validade', 'P1', 'derivada do tipo', 'credito_piloto', 'data_base', 'aprovada', NULL, NULL, 0.0, 'sql_expression', '{"expression": "dias_atraso >= 0"}', 'resposta do dono ao G3 e aprovação das regras no G4 (piloto C08)', 'specs/piloto_credito/MAPEAMENTO.md', 'dono do projeto', DATE'2026-12-06'),
('origem_d', 'pagamento_duplicado', 1, 'Cada pagamento aparece uma vez', 'aviso', 'cobranca', 'unicidade', 'P2', 'derivada do tipo', 'credito_piloto', 'data_pagamento', 'aprovada', NULL, DATE'2026-12-06', NULL, 'is_unique', '{"columns": ["pagamento_id"]}', 'resposta do dono ao G3 e aprovação das regras no G4 (piloto C08)', 'specs/piloto_credito/MAPEAMENTO.md', 'dono do projeto', DATE'2026-12-06'),
('origem_d', 'pagamento_duplicado', 2, 'Cada pagamento aparece uma vez', 'aviso', 'cobranca', 'unicidade', 'P2', 'derivada do tipo', 'credito_piloto', 'data_pagamento', 'aprovada', DATE'2026-12-06', NULL, 0.01, 'is_unique', '{"columns": ["pagamento_id"]}', 'limite de 1% aceito pelo dono na T4.9; na versão 1 o limite era nulo e qualquer falha pedia triagem', 'specs/piloto_credito/DECISOES.md § Plano de ação (T4.9)', 'dono do projeto', DATE'2026-12-06'),
('origem_d', 'data_pagamento_invalida', 1, 'A data do pagamento é dd/MM/yyyy ou yyyy-MM-dd', 'erro', 'cobranca', 'validade', 'P1', 'derivada do tipo', 'credito_piloto', 'data_pagamento', 'aprovada', NULL, NULL, 0.0, 'sql_expression', '{"expression": "coalesce(try_to_date(data_pagamento, ''dd/MM/yyyy''), try_to_date(data_pagamento, ''yyyy-MM-dd'')) IS NOT NULL"}', 'resposta do dono ao G3 e aprovação das regras no G4 (piloto C08)', 'specs/piloto_credito/MAPEAMENTO.md', 'dono do projeto', DATE'2026-12-06'),
('origem_d', 'pagamento_negativo_sem_estorno', 1, 'Valor negativo só em estorno', 'erro', 'cobranca', 'consistencia', 'P1', 'derivada do tipo', 'credito_piloto', 'data_pagamento', 'aprovada', NULL, NULL, 0.0, 'sql_expression', '{"expression": "valor_pago >= 0 OR forma_pagamento = ''ESTORNO''"}', 'resposta do dono ao G3 e aprovação das regras no G4 (piloto C08)', 'specs/piloto_credito/MAPEAMENTO.md', 'dono do projeto', DATE'2026-12-06'),
('origem_d', 'pagamento_no_futuro', 1, 'O pagamento não está no futuro', 'erro', 'cobranca', 'tempestividade', 'P1', 'derivada do tipo', 'credito_piloto', 'data_pagamento', 'aprovada', NULL, NULL, 0.0, 'sql_expression', '{"expression": "coalesce(try_to_date(data_pagamento, ''dd/MM/yyyy''), try_to_date(data_pagamento, ''yyyy-MM-dd'')) <= current_date()"}', 'resposta do dono ao G3 e aprovação das regras no G4 (piloto C08)', 'specs/piloto_credito/MAPEAMENTO.md', 'dono do projeto', DATE'2026-12-06');

CREATE TABLE IF NOT EXISTS {catalogo_piloto}.regras.triagem_regras (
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

ALTER TABLE {catalogo_piloto}.regras.triagem_regras DROP CONSTRAINT IF EXISTS classificacao_valida;

ALTER TABLE {catalogo_piloto}.regras.triagem_regras ADD CONSTRAINT classificacao_valida CHECK (classificacao IN ('dado_ruim', 'regra_errada', 'fora_da_vigencia', 'esperado'));

CREATE OR REPLACE FUNCTION {catalogo_piloto}.regras.versao_vigente(
  regra STRING COMMENT 'regra_id do catálogo, por exemplo cpf_nulo',
  dia DATE COMMENT 'data do dado (coluna_data do catálogo da base)')
RETURNS INT
COMMENT 'Versão aprovada da regra que vale para o dado do dia informado (P41); nula quando a regra não vale nesse dia.'
RETURN (SELECT max(c.versao) FROM {catalogo_piloto}.regras.catalogo_regras c
        WHERE c.regra_id = regra AND c.status = 'aprovada'
          AND dia >= coalesce(c.vigente_de, DATE'0001-01-01') AND dia < coalesce(c.vigente_ate, DATE'9999-12-31'));

CREATE OR REPLACE VIEW {catalogo_piloto}.regras.v_falhas_regras (
  base COMMENT 'Base de origem (apelido) que a regra julga.',
  dia COMMENT 'Dia do dado (coluna_data do catálogo da base).',
  fonte COMMENT 'barreira (dq.quarentena, só erros) ou dqx (última execução do DQX como código, erros e avisos).',
  regra_id COMMENT 'Nome estável da regra.',
  versao COMMENT 'Versão vigente no dia do dado, pelo catálogo.',
  titulo COMMENT 'A regra em linguagem de negócio.',
  tipo COMMENT 'erro (barra a linha) ou aviso (a linha entra marcada).',
  dimensao COMMENT 'Dimensão de qualidade da regra: completude, validade, consistencia, unicidade ou tempestividade.',
  dono COMMENT 'Área dona da regra.',
  limite_taxa COMMENT 'Taxa de reprovação aceita pelo negócio; nulo = ainda não definida.',
  avaliados COMMENT 'Linhas do dia avaliadas pela fonte.',
  reprovados COMMENT 'Linhas do dia reprovadas pela regra; zero aparece, para mostrar que a regra foi checada (L84).',
  taxa COMMENT 'Reprovados dividido por avaliados, entre 0 e 1.',
  acima_do_limite COMMENT 'Verdadeiro quando a taxa passa do limite aceito (limite nulo conta como zero).'
)
COMMENT 'Piloto C08: falhas por base, dia do dado, fonte, regra e versão vigente (P41). Na barreira e no DQX, a linha conta em todas as regras que reprovou; na unicidade, o DQX conta todas as linhas do grupo repetido. Base da triagem e do plano de ação (T4.9).'
AS WITH dias AS (
  SELECT 'origem_a' AS base, data_cadastro AS dia, count(*) AS avaliados FROM {origem_a} GROUP BY 1, 2
  UNION ALL
  SELECT 'origem_b' AS base, data_contratacao AS dia, count(*) AS avaliados FROM {origem_b} GROUP BY 1, 2
  UNION ALL
  SELECT 'origem_c' AS base, data_base AS dia, count(*) AS avaliados FROM {origem_c} GROUP BY 1, 2
  UNION ALL
  SELECT 'origem_d' AS base, coalesce(try_to_date(data_pagamento, 'dd/MM/yyyy'), try_to_date(data_pagamento, 'yyyy-MM-dd')) AS dia, count(*) AS avaliados FROM {origem_d} GROUP BY 1, 2),
barreira AS (SELECT origem AS base, data_ref AS dia, r AS regra_id, count(*) AS reprovados
             FROM {catalogo_piloto}.dq.quarentena LATERAL VIEW explode(regras) t AS r GROUP BY 1, 2, 3),
dqx AS (SELECT f.base, f.dia, f.regra AS regra_id, f.avaliadas, f.reprovadas
        FROM {catalogo_piloto}.dq.dqx_falhas_dia f
        JOIN (SELECT base, max_by(execucao_id, executado_em) AS id FROM {catalogo_piloto}.dq.dqx_falhas_dia GROUP BY 1) u
          ON f.base = u.base AND f.execucao_id = u.id),
dqx_dias AS (SELECT DISTINCT base, dia, avaliadas AS avaliados FROM dqx),
base AS (
  SELECT d.base, d.dia, 'barreira' AS fonte, c.regra_id, c.versao, c.titulo, c.tipo, c.dimensao, c.dono, c.limite_taxa,
         d.avaliados, coalesce(b.reprovados, 0) AS reprovados
  FROM dias d JOIN {catalogo_piloto}.regras.catalogo_regras c ON c.base = d.base AND c.tipo = 'erro' AND c.status = 'aprovada' AND d.dia >= coalesce(c.vigente_de, DATE'0001-01-01') AND d.dia < coalesce(c.vigente_ate, DATE'9999-12-31')
  LEFT JOIN barreira b ON b.base = d.base AND b.dia = d.dia AND b.regra_id = c.regra_id
  UNION ALL
  SELECT d.base, d.dia, 'dqx', c.regra_id, c.versao, c.titulo, c.tipo, c.dimensao, c.dono, c.limite_taxa, d.avaliados,
         coalesce(x.reprovadas, 0)
  FROM dqx_dias d JOIN {catalogo_piloto}.regras.catalogo_regras c ON c.base = d.base AND c.status = 'aprovada' AND d.dia >= coalesce(c.vigente_de, DATE'0001-01-01') AND d.dia < coalesce(c.vigente_ate, DATE'9999-12-31')
  LEFT JOIN dqx x ON x.base = d.base AND x.dia = d.dia AND x.regra_id = c.regra_id)
SELECT base, dia, fonte, regra_id, versao, titulo, tipo, dimensao, dono, limite_taxa, avaliados, reprovados,
       reprovados / avaliados AS taxa, reprovados / avaliados > coalesce(limite_taxa, 0) AS acima_do_limite
FROM base;

CREATE OR REPLACE VIEW {catalogo_piloto}.regras.v_triagem_pendente (
  semana COMMENT 'Segunda-feira da semana do dado.',
  fonte COMMENT 'barreira (dq.quarentena) ou dqx (DQX como código).',
  regra_id COMMENT 'Nome estável da regra.',
  versao COMMENT 'Versão vigente no dado da semana.',
  titulo COMMENT 'A regra em linguagem de negócio.',
  tipo COMMENT 'erro (barra a linha) ou aviso (a linha entra marcada).',
  dono COMMENT 'Área que precisa triar.',
  avaliados COMMENT 'Linhas da semana avaliados pela fonte.',
  reprovados COMMENT 'Linhas da semana reprovados pela regra.',
  taxa COMMENT 'Reprovados dividido por avaliados na semana.',
  limite_taxa COMMENT 'Taxa aceita pelo negócio; nulo = ainda não definida (pergunta B3 do questionário).',
  dias_com_falha COMMENT 'Dias da semana com ao menos uma reprovação.'
)
COMMENT 'O que falta triar (P41): semanas em que a regra passou do limite aceito e nenhuma triagem cobre o período. Cada linha pede uma classificação em triagem_regras.'
AS SELECT date_trunc('WEEK', f.dia)::DATE AS semana, f.fonte, f.regra_id, f.versao, f.titulo, f.tipo, f.dono,
       sum(f.avaliados) AS avaliados, sum(f.reprovados) AS reprovados, sum(f.reprovados) / sum(f.avaliados) AS taxa,
       max(f.limite_taxa) AS limite_taxa, count_if(f.reprovados > 0) AS dias_com_falha
FROM {catalogo_piloto}.regras.v_falhas_regras f
WHERE NOT EXISTS (SELECT 1 FROM {catalogo_piloto}.regras.triagem_regras t
                  WHERE t.regra_id = f.regra_id AND (t.versao IS NULL OR t.versao = f.versao)
                    AND f.dia BETWEEN t.periodo_de AND t.periodo_ate)
GROUP BY ALL
HAVING sum(f.reprovados) / sum(f.avaliados) > coalesce(max(f.limite_taxa), 0);

CREATE OR REPLACE VIEW {catalogo_piloto}.regras.v_mudancas_regras (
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
FROM {catalogo_piloto}.regras.catalogo_regras WHERE status = 'aprovada' AND vigente_de IS NOT NULL;

CREATE OR REPLACE VIEW {catalogo_piloto}.regras.v_retroalimentacao (
  regra_id COMMENT 'Nome estável da regra.',
  titulo COMMENT 'A regra em linguagem de negócio.',
  tipo COMMENT 'erro (barra a linha) ou aviso (a linha entra marcada).',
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
              FROM {catalogo_piloto}.regras.catalogo_regras WHERE status = 'aprovada' GROUP BY 1),
f AS (SELECT regra_id, sum(reprovados) AS reprovados, count(DISTINCT CASE WHEN reprovados > 0 THEN dia END) AS dias_com_falha
      FROM {catalogo_piloto}.regras.v_falhas_regras GROUP BY 1),
p AS (SELECT regra_id, count(*) AS semanas_pendentes FROM {catalogo_piloto}.regras.v_triagem_pendente GROUP BY 1),
t AS (SELECT regra_id, count(*) AS triagens, count_if(classificacao = 'dado_ruim') AS dado_ruim,
             count_if(classificacao = 'regra_errada') AS regra_errada, count_if(classificacao = 'fora_da_vigencia') AS fora_da_vigencia,
             count_if(classificacao = 'esperado') AS esperado, max(registrado_em) AS ultima_triagem
      FROM {catalogo_piloto}.regras.triagem_regras GROUP BY 1)
SELECT c.regra_id, c.titulo, c.tipo, c.dimensao, c.dono, c.versoes, c.versao_atual, coalesce(f.reprovados, 0) AS reprovados,
       coalesce(f.dias_com_falha, 0) AS dias_com_falha, coalesce(p.semanas_pendentes, 0) AS semanas_pendentes,
       coalesce(t.triagens, 0) AS triagens, coalesce(t.dado_ruim, 0) AS dado_ruim, coalesce(t.regra_errada, 0) AS regra_errada,
       coalesce(t.fora_da_vigencia, 0) AS fora_da_vigencia, coalesce(t.esperado, 0) AS esperado,
       t.regra_errada / t.triagens AS taxa_falso_positivo, t.ultima_triagem
FROM c LEFT JOIN f USING (regra_id) LEFT JOIN p USING (regra_id) LEFT JOIN t USING (regra_id);

CREATE OR REPLACE VIEW {catalogo_piloto}.regras.v_score_dimensao (
  base COMMENT 'Base de origem (apelido) que a regra julga.',
  dia COMMENT 'Dia do dado.',
  fonte COMMENT 'Fonte da medição, a mesma de v_falhas_regras.',
  dimensao COMMENT 'Dimensão de qualidade.',
  esperada COMMENT 'Verdadeiro quando a dimensão é esperada para o domínio (padrao.dimensoes_esperadas do catálogo).',
  score COMMENT 'Nota de 0 a 100: média de (1 - taxa de reprovação) das regras da dimensão, com peso pela severidade (P0 = 4, P1 = 3, P2 = 2, P3 = 1). Nula quando nenhuma regra mede a dimensão.',
  regras COMMENT 'Regras avaliadas na dimensão nesse dia e fonte.',
  regras_criticas_violadas COMMENT 'Regras P0 da dimensão acima do limite aceito.',
  status COMMENT 'medido, vetado (regra crítica violada) ou desconhecido (dimensão esperada sem regra: não conta como saudável).'
)
COMMENT 'Data Quality Score por dia, fonte e dimensão (P51). Dimensão esperada sem regra aparece como desconhecido, não como saudável. Gerado por dominios/piloto_credito/gerar_medalhao.py a partir de specs/piloto_credito/regras/*.yml; não edite aqui.'
AS WITH f AS (SELECT f.base, f.dia, f.fonte, f.regra_id, f.dimensao, f.taxa, f.acima_do_limite, c.severidade, CASE c.severidade WHEN 'P0' THEN 4 WHEN 'P1' THEN 3 WHEN 'P2' THEN 2 WHEN 'P3' THEN 1 END AS peso
           FROM {catalogo_piloto}.regras.v_falhas_regras f
           JOIN (SELECT DISTINCT base, regra_id, severidade FROM {catalogo_piloto}.regras.catalogo_regras) c ON c.regra_id = f.regra_id AND c.base = f.base),
chaves AS (SELECT DISTINCT base, dia, fonte FROM f),
grade AS (SELECT k.*, e.dimensao FROM chaves k CROSS JOIN (SELECT explode(array('completude', 'validade', 'consistencia', 'unicidade', 'tempestividade')) AS dimensao) e
          UNION SELECT DISTINCT base, dia, fonte, dimensao FROM f),
m AS (SELECT base, dia, fonte, dimensao, round(100 * sum(peso * (1 - taxa)) / sum(peso), 2) AS score, count(*) AS regras,
             array_sort(collect_set(CASE WHEN severidade = 'P0' AND acima_do_limite THEN regra_id END)) AS criticas
      FROM f GROUP BY ALL)
SELECT g.base, g.dia, g.fonte, g.dimensao, array_contains(array('completude', 'validade', 'consistencia', 'unicidade', 'tempestividade'), g.dimensao) AS esperada, m.score,
       coalesce(m.regras, 0) AS regras, coalesce(m.criticas, array()) AS regras_criticas_violadas,
       CASE WHEN m.regras IS NULL THEN 'desconhecido' WHEN size(m.criticas) > 0 THEN 'vetado' ELSE 'medido' END AS status
FROM grade g LEFT JOIN m ON m.base = g.base AND m.dia = g.dia AND m.fonte = g.fonte AND m.dimensao = g.dimensao;

CREATE OR REPLACE VIEW {catalogo_piloto}.regras.v_score_qualidade (
  base COMMENT 'Base de origem (apelido) que a regra julga.',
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
AS WITH f AS (SELECT f.base, f.dia, f.fonte, f.regra_id, f.dimensao, f.taxa, f.acima_do_limite, c.severidade, CASE c.severidade WHEN 'P0' THEN 4 WHEN 'P1' THEN 3 WHEN 'P2' THEN 2 WHEN 'P3' THEN 1 END AS peso
           FROM {catalogo_piloto}.regras.v_falhas_regras f
           JOIN (SELECT DISTINCT base, regra_id, severidade FROM {catalogo_piloto}.regras.catalogo_regras) c ON c.regra_id = f.regra_id AND c.base = f.base)
SELECT base, dia, fonte, round(100 * sum(peso * (1 - taxa)) / sum(peso), 2) AS score, count(*) AS regras_avaliadas,
       size(array_intersect(collect_set(dimensao), array('completude', 'validade', 'consistencia', 'unicidade', 'tempestividade'))) / 5 AS cobertura,
       array_sort(array_except(array('completude', 'validade', 'consistencia', 'unicidade', 'tempestividade'), collect_set(dimensao))) AS dimensoes_sem_regra,
       array_sort(collect_set(CASE WHEN severidade = 'P0' AND acima_do_limite THEN regra_id END)) AS regras_criticas_violadas,
       CAST(NULL AS DOUBLE) AS meta_score,
       CASE WHEN count_if(severidade = 'P0' AND acima_do_limite) > 0 THEN 'vetado'
            WHEN size(array_except(array('completude', 'validade', 'consistencia', 'unicidade', 'tempestividade'), collect_set(dimensao))) > 0 THEN 'parcial'
            WHEN CAST(NULL AS DOUBLE) IS NULL THEN 'sem_meta'
            WHEN round(100 * sum(peso * (1 - taxa)) / sum(peso), 2) >= CAST(NULL AS DOUBLE) THEN 'certificavel' ELSE 'abaixo_da_meta' END AS status
FROM f GROUP BY ALL;

-- Gerado por governanca/qualidade_central.py. Não edite. {catalogo_piloto} vem do mapa local (R10).

CREATE SCHEMA IF NOT EXISTS pos_venda.qualidade_central COMMENT 'Visão central da qualidade de todos os domínios (N50): score e falhas com os campos padrão, lidos das visões de regras de cada domínio, sem copiar dado.';

CREATE OR REPLACE VIEW pos_venda.qualidade_central.v_falhas (
  dominio COMMENT 'Domínio dono do produto de dados (pos_venda, piloto_credito, piloto_sinistros).',
  produto_dados COMMENT 'Produto de dados medido: a base de origem, por apelido nos pilotos (R10).',
  ambiente COMMENT 'Ambiente da medição (target dos bundles).',
  dia COMMENT 'Dia do dado: decide a versão vigente da regra (P41).',
  fonte COMMENT 'Quem mediu: barreira, dqx ou dqx_codigo, conforme o domínio.',
  regra_id COMMENT 'Nome estável da regra.',
  versao COMMENT 'Versão vigente no dia do dado.',
  dimensao COMMENT 'Dimensão de qualidade da regra.',
  severidade COMMENT 'P0 a P3 (P51); derivada do tipo enquanto o dono não classifica.',
  dono COMMENT 'Área dona da regra.',
  avaliados COMMENT 'Registros do dia avaliados pela fonte.',
  reprovados COMMENT 'Registros do dia reprovados pela regra; zero aparece.',
  taxa COMMENT 'Reprovados dividido por avaliados.',
  acima_do_limite COMMENT 'Verdadeiro quando a taxa passa do limite aceito pelo negócio.'
)
COMMENT 'Visão central das falhas de regra de todos os domínios (N50, lacuna 3 da diretoria de dados): a união das v_falhas_regras de cada domínio, com domínio, produto de dados, ambiente e severidade. Não copia dado. Gerado por governanca/qualidade_central.py.'
AS SELECT 'pos_venda' AS dominio, 'eventos_pendencias' AS produto_dados, 'dev' AS ambiente, f.dia, f.fonte,
       f.regra_id, f.versao, f.dimensao, c.severidade, f.dono, f.avaliados, f.reprovados, f.taxa, f.acima_do_limite
FROM pos_venda.regras.v_falhas_regras f
JOIN (SELECT DISTINCT regra_id, severidade FROM pos_venda.regras.catalogo_regras) c
  ON c.regra_id = f.regra_id
UNION ALL
SELECT 'piloto_credito' AS dominio, f.base AS produto_dados, 'dev' AS ambiente, f.dia, f.fonte,
       f.regra_id, f.versao, f.dimensao, c.severidade, f.dono, f.avaliados, f.reprovados, f.taxa, f.acima_do_limite
FROM {catalogo_piloto}.regras.v_falhas_regras f
JOIN (SELECT DISTINCT base, regra_id, severidade FROM {catalogo_piloto}.regras.catalogo_regras) c
  ON c.regra_id = f.regra_id AND c.base = f.base
UNION ALL
SELECT 'piloto_sinistros' AS dominio, f.base AS produto_dados, 'dev' AS ambiente, f.dia, f.fonte,
       f.regra_id, f.versao, f.dimensao, c.severidade, f.dono, f.avaliados, f.reprovados, f.taxa, f.acima_do_limite
FROM {catalogo_piloto}.sinistros_regras.v_falhas_regras f
JOIN (SELECT DISTINCT base, regra_id, severidade FROM {catalogo_piloto}.sinistros_regras.catalogo_regras) c
  ON c.regra_id = f.regra_id AND c.base = f.base;

CREATE OR REPLACE VIEW pos_venda.qualidade_central.v_score (
  dominio COMMENT 'Domínio dono do produto de dados.',
  produto_dados COMMENT 'Produto de dados medido (a base, por apelido nos pilotos).',
  ambiente COMMENT 'Ambiente da medição.',
  dia COMMENT 'Dia do dado.',
  fonte COMMENT 'Quem mediu.',
  score COMMENT 'Data Quality Score de 0 a 100, ponderado pela severidade (P51).',
  regras_avaliadas COMMENT 'Regras avaliadas no dia e na fonte.',
  cobertura COMMENT 'Fração das dimensões esperadas medidas (0 a 1).',
  dimensoes_sem_regra COMMENT 'Dimensões esperadas sem regra: desconhecidas, não saudáveis.',
  regras_criticas_violadas COMMENT 'Regras P0 acima do limite: vetam a certificação.',
  meta_score COMMENT 'Meta aprovada pelo dono; nula enquanto não houver.',
  status COMMENT 'vetado, parcial, sem_meta, certificavel ou abaixo_da_meta.'
)
COMMENT 'Visão central do Data Quality Score de todos os domínios (N50): a união das v_score_qualidade, com domínio, produto de dados e ambiente. Gerado por governanca/qualidade_central.py.'
AS SELECT 'pos_venda' AS dominio, 'eventos_pendencias' AS produto_dados, 'dev' AS ambiente, s.dia, s.fonte,
       s.score, s.regras_avaliadas, s.cobertura, s.dimensoes_sem_regra, s.regras_criticas_violadas, s.meta_score, s.status
FROM pos_venda.regras.v_score_qualidade s
UNION ALL
SELECT 'piloto_credito' AS dominio, s.base AS produto_dados, 'dev' AS ambiente, s.dia, s.fonte,
       s.score, s.regras_avaliadas, s.cobertura, s.dimensoes_sem_regra, s.regras_criticas_violadas, s.meta_score, s.status
FROM {catalogo_piloto}.regras.v_score_qualidade s
UNION ALL
SELECT 'piloto_sinistros' AS dominio, s.base AS produto_dados, 'dev' AS ambiente, s.dia, s.fonte,
       s.score, s.regras_avaliadas, s.cobertura, s.dimensoes_sem_regra, s.regras_criticas_violadas, s.meta_score, s.status
FROM {catalogo_piloto}.sinistros_regras.v_score_qualidade s;

CREATE OR REPLACE VIEW pos_venda.qualidade_central.v_resumo (
  dominio COMMENT 'Domínio dono do produto de dados.',
  produto_dados COMMENT 'Produto de dados medido.',
  fonte COMMENT 'Quem mediu.',
  ultimo_dia COMMENT 'Último dia do dado com medição.',
  score COMMENT 'Score do último dia.',
  cobertura COMMENT 'Cobertura do último dia.',
  status COMMENT 'Status do último dia.',
  dias_medidos COMMENT 'Dias com medição.',
  dias_vetados COMMENT 'Dias com regra crítica violada.',
  score_medio_30d COMMENT 'Média do score nos 30 últimos dias medidos do produto e da fonte.'
)
COMMENT 'Uma linha por domínio, produto de dados e fonte: a foto do último dia e o histórico curto (N50). É a entrada para quem decide.'
AS WITH r AS (SELECT *, row_number() OVER (PARTITION BY dominio, produto_dados, fonte ORDER BY dia DESC) AS n FROM pos_venda.qualidade_central.v_score)
SELECT dominio, produto_dados, fonte, max_by(dia, -n) AS ultimo_dia, max_by(score, -n) AS score, max_by(cobertura, -n) AS cobertura,
       max_by(status, -n) AS status, count(*) AS dias_medidos, count_if(status = 'vetado') AS dias_vetados,
       round(avg(CASE WHEN n <= 30 THEN score END), 2) AS score_medio_30d
FROM r GROUP BY dominio, produto_dados, fonte;

CREATE OR REPLACE VIEW pos_venda.qualidade_central.v_reconciliacao (
  dominio COMMENT 'Domínio dono do produto de dados.',
  produto_dados COMMENT 'Produto de dados reconciliado.',
  etapa COMMENT 'Passagem reconciliada: de onde para onde o dado vai.',
  dia COMMENT 'Dia do dado.',
  linhas_origem COMMENT 'Linhas do dia na origem da etapa.',
  linhas_aceitas COMMENT 'Linhas do dia que passaram.',
  linhas_barradas COMMENT 'Linhas do dia barradas (quarentena).',
  diferenca_linhas COMMENT 'Origem menos aceitas menos barradas: zero quando nada se perdeu nem duplicou.',
  valor_origem COMMENT 'Soma do valor do dia na origem.',
  valor_destino COMMENT 'Soma do valor das aceitas e das barradas.',
  diferenca_valor COMMENT 'Valor da origem menos o do destino, arredondado a centavos: zero quando a conta fecha.',
  fecha COMMENT 'Verdadeiro quando as duas diferenças são zero.'
)
COMMENT 'Reconciliação recorrente por dia do dado (N51, lacuna 4 da diretoria de dados): origem = aceitas + barradas, em linhas e em valor. Atualiza a cada consulta, sobre as tabelas de cada etapa; o histórico é o de todos os dias da origem e do destino: o dia que só aparece no destino não fecha (N70).'
AS SELECT *, diferenca_linhas = 0 AND diferenca_valor = 0 AS fecha FROM (
SELECT 'pos_venda' AS dominio, 'eventos_pendencias' AS produto_dados, 'bronze → silver + quarentena' AS etapa, d.dia,
       coalesce(o.n, 0) AS linhas_origem, coalesce(a.n, 0) AS linhas_aceitas, coalesce(b.n, 0) AS linhas_barradas,
       coalesce(o.n, 0) - coalesce(a.n, 0) - coalesce(b.n, 0) AS diferenca_linhas,
       coalesce(o.v, 0) AS valor_origem, coalesce(a.v, 0) + coalesce(b.v, 0) AS valor_destino,
       round(coalesce(o.v, 0) - coalesce(a.v, 0) - coalesce(b.v, 0), 2) AS diferenca_valor
FROM (SELECT data_extracao AS dia FROM pos_venda.bronze.pagamentos_pendentes_eventos UNION SELECT data_extracao FROM pos_venda.silver.pendencia_evento
      UNION SELECT data_extracao FROM pos_venda.silver.pendencia_evento_quarentena) d
LEFT JOIN (SELECT data_extracao AS dia, count(*) AS n, sum(valor_total_pendente) AS v FROM pos_venda.bronze.pagamentos_pendentes_eventos GROUP BY 1) o ON o.dia = d.dia
LEFT JOIN (SELECT data_extracao AS dia, count(*) AS n, sum(valor_total_pendente) AS v FROM pos_venda.silver.pendencia_evento GROUP BY 1) a ON a.dia = d.dia
LEFT JOIN (SELECT data_extracao AS dia, count(*) AS n, sum(valor_total_pendente) AS v FROM pos_venda.silver.pendencia_evento_quarentena GROUP BY 1) b ON b.dia = d.dia);

CREATE OR REPLACE VIEW pos_venda.qualidade_central.v_incidentes (
  dominio COMMENT 'Domínio dono do produto de dados.',
  produto_dados COMMENT 'Produto de dados em que a regra falhou.',
  fonte COMMENT 'Quem mediu.',
  regra_id COMMENT 'Regra que passou do limite aceito.',
  severidade COMMENT 'P0 a P3 da regra (P51).',
  semana COMMENT 'Segunda-feira da semana do dado com a falha: o incidente.',
  dias_acima COMMENT 'Dias da semana acima do limite aceito.',
  reprovados COMMENT 'Registros reprovados na semana.',
  classificacao COMMENT 'Classificação da triagem que cobre a semana; nula quando ninguém triou.',
  estado COMMENT 'detectado (sem triagem), em_acao (triado como dado_ruim ou regra_errada e ainda acima do limite na semana seguinte) ou encerrado (aceito, fora da vigência ou corrigido).',
  incidentes_anteriores COMMENT 'Quantas semanas anteriores a mesma regra, produto e fonte passaram do limite.',
  reincidente COMMENT 'Verdadeiro quando o incidente anterior da mesma regra, produto e fonte foi há até 4 semanas.'
)
COMMENT 'Ciclo de incidente de qualidade (N52, lacuna 6 da diretoria de dados): uma linha por semana em que a regra passou do limite, com o estado tirado da triagem (P41) e a recorrência. Só lê: a triagem continua sendo gravada pelo dono em triagem_regras.'
AS WITH sem AS (
  SELECT dominio, produto_dados, fonte, regra_id, max(severidade) AS severidade, date_trunc('WEEK', dia)::DATE AS semana,
         count_if(acima_do_limite) AS dias_acima, sum(reprovados) AS reprovados
  FROM pos_venda.qualidade_central.v_falhas GROUP BY dominio, produto_dados, fonte, regra_id, date_trunc('WEEK', dia)::DATE),
seq AS (
  SELECT *, lead(dias_acima) OVER w AS dias_acima_seguinte, lead(semana) OVER w AS semana_seguinte FROM sem
  WINDOW w AS (PARTITION BY dominio, produto_dados, fonte, regra_id ORDER BY semana)),
tri AS (SELECT 'pos_venda' AS dominio, regra_id, periodo_de, periodo_ate, classificacao, registrado_em FROM pos_venda.regras.triagem_regras
UNION ALL
SELECT 'piloto_credito' AS dominio, regra_id, periodo_de, periodo_ate, classificacao, registrado_em FROM {catalogo_piloto}.regras.triagem_regras
UNION ALL
SELECT 'piloto_sinistros' AS dominio, regra_id, periodo_de, periodo_ate, classificacao, registrado_em FROM {catalogo_piloto}.sinistros_regras.triagem_regras),
inc AS (
  SELECT s.*, (SELECT max_by(t.classificacao, t.registrado_em) FROM tri t
               WHERE t.dominio = s.dominio AND t.regra_id = s.regra_id
                 AND t.periodo_de <= date_add(s.semana, 6) AND t.periodo_ate >= s.semana) AS classificacao
  FROM seq s WHERE s.dias_acima > 0)
SELECT dominio, produto_dados, fonte, regra_id, severidade, semana, dias_acima, reprovados, classificacao,
       CASE WHEN classificacao IS NULL THEN 'detectado'
            WHEN classificacao IN ('esperado', 'fora_da_vigencia') THEN 'encerrado'
            WHEN semana_seguinte = date_add(semana, 7) AND dias_acima_seguinte = 0 THEN 'encerrado'
            ELSE 'em_acao' END AS estado,
       row_number() OVER w - 1 AS incidentes_anteriores,
       coalesce(datediff(semana, lag(semana) OVER w) <= 28, false) AS reincidente
FROM inc
WINDOW w AS (PARTITION BY dominio, produto_dados, fonte, regra_id ORDER BY semana);

CREATE OR REPLACE VIEW pos_venda.qualidade_central.v_qualidade_negocio (
  dominio COMMENT 'Domínio dono do produto de dados.',
  produto_dados COMMENT 'Produto de dados medido.',
  dia COMMENT 'Dia do dado.',
  atributo COMMENT 'Atributo de negócio: produto_nome, canal_venda, ponto_venda_regional, corretor_regional, sistema_origem. Sem dado pessoal.',
  valor COMMENT 'Valor do atributo; (vazio) quando nulo.',
  avaliados COMMENT 'Registros do dia com esse valor na origem.',
  barrados COMMENT 'Registros do dia com esse valor barrados pela qualidade (quarentena).',
  taxa_barrados COMMENT 'Barrados dividido por avaliados.',
  regra_mais_frequente COMMENT 'A regra que mais barrou registros com esse valor no dia; nula sem barrados.'
)
COMMENT 'Qualidade por dimensão de negócio (N53, lacuna 8 da diretoria de dados): a taxa de barrados por produto, canal, regional e sistema de origem, por dia. Em cada atributo, os avaliados somam o total do dia.'
AS WITH o AS (SELECT data_extracao AS dia, atributo, valor, count(*) AS avaliados
              FROM pos_venda.bronze.pagamentos_pendentes_eventos LATERAL VIEW stack(5, 'produto_nome', coalesce(cast(produto_nome AS STRING), '(vazio)'), 'canal_venda', coalesce(cast(canal_venda AS STRING), '(vazio)'), 'ponto_venda_regional', coalesce(cast(ponto_venda_regional AS STRING), '(vazio)'), 'corretor_regional', coalesce(cast(corretor_regional AS STRING), '(vazio)'), 'sistema_origem', coalesce(cast(sistema_origem AS STRING), '(vazio)')) t AS atributo, valor GROUP BY 1, 2, 3),
b AS (SELECT data_extracao AS dia, atributo, valor, count(*) AS barrados, mode(motivo_rejeicao) AS regra_mais_frequente
      FROM pos_venda.silver.pendencia_evento_quarentena LATERAL VIEW stack(5, 'produto_nome', coalesce(cast(produto_nome AS STRING), '(vazio)'), 'canal_venda', coalesce(cast(canal_venda AS STRING), '(vazio)'), 'ponto_venda_regional', coalesce(cast(ponto_venda_regional AS STRING), '(vazio)'), 'corretor_regional', coalesce(cast(corretor_regional AS STRING), '(vazio)'), 'sistema_origem', coalesce(cast(sistema_origem AS STRING), '(vazio)')) t AS atributo, valor GROUP BY 1, 2, 3)
SELECT 'pos_venda' AS dominio, 'eventos_pendencias' AS produto_dados, o.dia, o.atributo, o.valor, o.avaliados,
       coalesce(b.barrados, 0) AS barrados, coalesce(b.barrados, 0) / o.avaliados AS taxa_barrados, b.regra_mais_frequente
FROM o LEFT JOIN b ON b.dia = o.dia AND b.atributo = o.atributo AND b.valor = o.valor;

CREATE OR REPLACE VIEW pos_venda.qualidade_central.v_custo (
  dominio COMMENT 'Domínio dono do job de qualidade.',
  job COMMENT 'Job de qualidade, sem o prefixo do target.',
  fonte COMMENT 'Fonte da v_falhas que o job mede; nula quando o job não grava lá.',
  execucoes COMMENT 'Execuções nos últimos 30 dias.',
  custo_usd COMMENT 'Custo a preço de lista nos últimos 30 dias, em USD (FOCUS ListCost; no Free Edition não há fatura).',
  custo_por_execucao_usd COMMENT 'Custo médio de uma execução, em USD.',
  linhas_medidas COMMENT 'Linhas que uma execução mede: na v_falhas, a soma dos avaliados por dia e produto (cada execução relê a base inteira); no DQX Studio, a média de total_rows por validação com sucesso.',
  custo_por_mil_linhas_usd COMMENT 'Custo de uma execução por mil linhas medidas, em USD; nulo sem linhas medidas.',
  inclui_carga COMMENT 'Verdadeiro quando o job também faz a carga: o custo é um teto, não o da qualidade sozinha.',
  observacao COMMENT 'Como ler a linha.'
)
COMMENT 'Custo da qualidade por domínio e job nos últimos 30 dias (lacunas 9 e 3 da diretoria de dados): execuções, custo a preço de lista e custo por mil linhas medidas. Lê pos_venda.finops.uso_jobs_diario e a v_falhas; não copia dado. Gerado por governanca/qualidade_central.py.'
AS WITH m AS (
  SELECT * FROM VALUES
    ('pos_venda', '%dqx-studio-task-runner%', 'dqx_studio', false, 'DQX Studio (trilha B): os resultados ficam nas tabelas do app, fora da v_falhas_regras; as linhas são a média de total_rows por validação com sucesso em main.dqx_studio.dq_validation_runs'),
    ('pos_venda', '%pos_venda_dqx_codigo%', 'dqx_codigo', false, 'DQX como código (trilha A): cada execução relê a bronze inteira'),
    ('piloto_credito', '%piloto_credito_medalhao%', 'dqx', true, 'medalhão do piloto: carga, barreira e DQX no mesmo job; o custo é um teto'),
    ('piloto_sinistros', '%piloto_sinistros_qualidade%', 'dqx', false, 'DQX como código do piloto de sinistros: cada execução relê a base inteira')
  AS t(dominio, padrao, fonte, inclui_carga, observacao)
), u AS (
  SELECT m.dominio, regexp_replace(u.job, '^\\[[^]]*\\] ', '') AS job, m.fonte, m.inclui_carga, m.observacao,
         sum(u.execucoes) AS execucoes, sum(u.custo_lista_usd) AS custo_usd
  FROM m LEFT JOIN pos_venda.finops.uso_jobs_diario u ON u.job LIKE m.padrao AND u.dia >= date_sub(current_date(), 30)
  GROUP BY ALL
), l AS (
  SELECT dominio, fonte, sum(av) AS linhas
  FROM (SELECT dominio, produto_dados, fonte, dia, max(avaliados) AS av FROM pos_venda.qualidade_central.v_falhas GROUP BY ALL)
  GROUP BY ALL
  UNION ALL
  SELECT 'pos_venda', 'dqx_studio', round(avg(total_rows)) FROM main.dqx_studio.dq_validation_runs
  WHERE status = 'SUCCESS' AND created_at >= date_sub(current_date(), 30)
)
SELECT u.dominio, u.job, u.fonte, coalesce(u.execucoes, 0), round(coalesce(u.custo_usd, 0), 4),
       round(u.custo_usd / nullif(u.execucoes, 0), 4), l.linhas,
       round(u.custo_usd / nullif(u.execucoes, 0) / nullif(l.linhas, 0) * 1000, 6), u.inclui_carga, u.observacao
FROM u LEFT JOIN l ON l.dominio = u.dominio AND l.fonte = u.fonte;

CREATE OR REPLACE VIEW pos_venda.qualidade_central.v_completude (
  dominio COMMENT 'Domínio dono da tabela.',
  produto_dados COMMENT 'Produto de dados medido.',
  camada COMMENT 'Camada da tabela (bronze ou gold).',
  tabela COMMENT 'Tabela medida (catálogo.schema.tabela).',
  dia COMMENT 'Dia do dado (extração na bronze, foto ou baixa na gold); nas dimensões, o dia da consulta.',
  coluna COMMENT 'Coluna crítica: chave, medida ou atributo que regra, KPI, painel ou Genie leem.',
  condicao COMMENT 'Quando a coluna só existe em parte das linhas (por exemplo, só nas baixas), a condição; nula quando vale para todas.',
  linhas COMMENT 'Linhas do dia em que a coluna deveria estar preenchida.',
  preenchidas COMMENT 'Linhas com a coluna preenchida (não nula e não vazia).',
  taxa_preenchimento COMMENT 'Preenchidas divididas por linhas; nula sem linhas.'
)
COMMENT 'Completude por coluna crítica (N56): a taxa de preenchimento por tabela, coluna e dia, na bronze e na gold do pos_venda. Só contagens, sem valor de coluna. Gerado por governanca/qualidade_central.py.'
AS SELECT *, preenchidas / nullif(linhas, 0) AS taxa_preenchimento FROM (
SELECT 'pos_venda' AS dominio, 'eventos_pendencias' AS produto_dados, 'bronze' AS camada, 'pos_venda.bronze.pagamentos_pendentes_eventos' AS tabela, dia, coluna, condicao, linhas, preenchidas
FROM (SELECT data_extracao AS dia, count_if(true) AS l0, count_if(true AND coalesce(trim(CAST(pendencia_id AS STRING)), '') <> '') AS p0, count_if(true) AS l1, count_if(true AND coalesce(trim(CAST(tipo_evento AS STRING)), '') <> '') AS p1, count_if(true) AS l2, count_if(true AND coalesce(trim(CAST(numero_apolice AS STRING)), '') <> '') AS p2, count_if(true) AS l3, count_if(true AND coalesce(trim(CAST(numero_parcela AS STRING)), '') <> '') AS p3, count_if(true) AS l4, count_if(true AND coalesce(trim(CAST(cliente_id AS STRING)), '') <> '') AS p4, count_if(true) AS l5, count_if(true AND coalesce(trim(CAST(produto_codigo AS STRING)), '') <> '') AS p5, count_if(true) AS l6, count_if(true AND coalesce(trim(CAST(data_vencimento AS STRING)), '') <> '') AS p6, count_if(true) AS l7, count_if(true AND coalesce(trim(CAST(valor_parcela AS STRING)), '') <> '') AS p7, count_if(true) AS l8, count_if(true AND coalesce(trim(CAST(valor_total_pendente AS STRING)), '') <> '') AS p8, count_if(true) AS l9, count_if(true AND coalesce(trim(CAST(status_cobranca AS STRING)), '') <> '') AS p9, count_if(true) AS l10, count_if(true AND coalesce(trim(CAST(forma_pagamento AS STRING)), '') <> '') AS p10, count_if(true) AS l11, count_if(true AND coalesce(trim(CAST(canal_venda AS STRING)), '') <> '') AS p11, count_if(true) AS l12, count_if(true AND coalesce(trim(CAST(cliente_cpf AS STRING)), '') <> '') AS p12, count_if(true) AS l13, count_if(true AND coalesce(trim(CAST(cliente_data_nascimento AS STRING)), '') <> '') AS p13, count_if(true) AS l14, count_if(true AND coalesce(trim(CAST(cliente_email AS STRING)), '') <> '') AS p14, count_if(true) AS l15, count_if(true AND coalesce(trim(CAST(ponto_venda_codigo AS STRING)), '') <> '') AS p15, count_if(true) AS l16, count_if(true AND coalesce(trim(CAST(motivo_pendencia AS STRING)), '') <> '') AS p16, count_if(true) AS l17, count_if(true AND coalesce(trim(CAST(periodicidade_pagamento AS STRING)), '') <> '') AS p17, count_if(true) AS l18, count_if(true AND coalesce(trim(CAST(valor_multa AS STRING)), '') <> '') AS p18, count_if(true) AS l19, count_if(true AND coalesce(trim(CAST(valor_juros AS STRING)), '') <> '') AS p19, count_if(true) AS l20, count_if(true AND coalesce(trim(CAST(sistema_origem AS STRING)), '') <> '') AS p20, count_if(true) AS l21, count_if(true AND coalesce(trim(CAST(data_extracao AS STRING)), '') <> '') AS p21, count_if(tipo_evento = 'BAIXA') AS l22, count_if(tipo_evento = 'BAIXA' AND coalesce(trim(CAST(data_baixa AS STRING)), '') <> '') AS p22, count_if(tipo_evento = 'BAIXA') AS l23, count_if(tipo_evento = 'BAIXA' AND coalesce(trim(CAST(valor_pago AS STRING)), '') <> '') AS p23 FROM pos_venda.bronze.pagamentos_pendentes_eventos GROUP BY 1)
LATERAL VIEW stack(24, 'pendencia_id', CAST(NULL AS STRING), l0, p0, 'tipo_evento', CAST(NULL AS STRING), l1, p1, 'numero_apolice', CAST(NULL AS STRING), l2, p2, 'numero_parcela', CAST(NULL AS STRING), l3, p3, 'cliente_id', CAST(NULL AS STRING), l4, p4, 'produto_codigo', CAST(NULL AS STRING), l5, p5, 'data_vencimento', CAST(NULL AS STRING), l6, p6, 'valor_parcela', CAST(NULL AS STRING), l7, p7, 'valor_total_pendente', CAST(NULL AS STRING), l8, p8, 'status_cobranca', CAST(NULL AS STRING), l9, p9, 'forma_pagamento', CAST(NULL AS STRING), l10, p10, 'canal_venda', CAST(NULL AS STRING), l11, p11, 'cliente_cpf', CAST(NULL AS STRING), l12, p12, 'cliente_data_nascimento', CAST(NULL AS STRING), l13, p13, 'cliente_email', CAST(NULL AS STRING), l14, p14, 'ponto_venda_codigo', CAST(NULL AS STRING), l15, p15, 'motivo_pendencia', CAST(NULL AS STRING), l16, p16, 'periodicidade_pagamento', CAST(NULL AS STRING), l17, p17, 'valor_multa', CAST(NULL AS STRING), l18, p18, 'valor_juros', CAST(NULL AS STRING), l19, p19, 'sistema_origem', CAST(NULL AS STRING), l20, p20, 'data_extracao', CAST(NULL AS STRING), l21, p21, 'data_baixa', 'tipo_evento = \'BAIXA\'', l22, p22, 'valor_pago', 'tipo_evento = \'BAIXA\'', l23, p23) s AS coluna, condicao, linhas, preenchidas
UNION ALL
SELECT 'pos_venda' AS dominio, 'carteira_em_aberto' AS produto_dados, 'gold' AS camada, 'pos_venda.gold.fact_pagamento_pendente_snapshot' AS tabela, dia, coluna, condicao, linhas, preenchidas
FROM (SELECT to_date(CAST(data_referencia_sk AS STRING), 'yyyyMMdd') AS dia, count_if(true) AS l0, count_if(true AND coalesce(trim(CAST(cliente_sk AS STRING)), '') <> '') AS p0, count_if(true) AS l1, count_if(true AND coalesce(trim(CAST(apolice_sk AS STRING)), '') <> '') AS p1, count_if(true) AS l2, count_if(true AND coalesce(trim(CAST(produto_sk AS STRING)), '') <> '') AS p2, count_if(true) AS l3, count_if(true AND coalesce(trim(CAST(corretor_sk AS STRING)), '') <> '') AS p3, count_if(true) AS l4, count_if(true AND coalesce(trim(CAST(ponto_venda_sk AS STRING)), '') <> '') AS p4, count_if(true) AS l5, count_if(true AND coalesce(trim(CAST(forma_pagamento_sk AS STRING)), '') <> '') AS p5, count_if(true) AS l6, count_if(true AND coalesce(trim(CAST(status_cobranca_sk AS STRING)), '') <> '') AS p6, count_if(true) AS l7, count_if(true AND coalesce(trim(CAST(motivo_pendencia_sk AS STRING)), '') <> '') AS p7, count_if(true) AS l8, count_if(true AND coalesce(trim(CAST(faixa_atraso_sk AS STRING)), '') <> '') AS p8, count_if(true) AS l9, count_if(true AND coalesce(trim(CAST(data_vencimento_sk AS STRING)), '') <> '') AS p9, count_if(true) AS l10, count_if(true AND coalesce(trim(CAST(numero_apolice AS STRING)), '') <> '') AS p10, count_if(true) AS l11, count_if(true AND coalesce(trim(CAST(valor_parcela AS STRING)), '') <> '') AS p11, count_if(true) AS l12, count_if(true AND coalesce(trim(CAST(valor_total_pendente AS STRING)), '') <> '') AS p12, count_if(true) AS l13, count_if(true AND coalesce(trim(CAST(dias_atraso AS STRING)), '') <> '') AS p13, count_if(true) AS l14, count_if(true AND coalesce(trim(CAST(canal_ultimo_contato AS STRING)), '') <> '') AS p14 FROM pos_venda.gold.fact_pagamento_pendente_snapshot GROUP BY 1)
LATERAL VIEW stack(15, 'cliente_sk', CAST(NULL AS STRING), l0, p0, 'apolice_sk', CAST(NULL AS STRING), l1, p1, 'produto_sk', CAST(NULL AS STRING), l2, p2, 'corretor_sk', CAST(NULL AS STRING), l3, p3, 'ponto_venda_sk', CAST(NULL AS STRING), l4, p4, 'forma_pagamento_sk', CAST(NULL AS STRING), l5, p5, 'status_cobranca_sk', CAST(NULL AS STRING), l6, p6, 'motivo_pendencia_sk', CAST(NULL AS STRING), l7, p7, 'faixa_atraso_sk', CAST(NULL AS STRING), l8, p8, 'data_vencimento_sk', CAST(NULL AS STRING), l9, p9, 'numero_apolice', CAST(NULL AS STRING), l10, p10, 'valor_parcela', CAST(NULL AS STRING), l11, p11, 'valor_total_pendente', CAST(NULL AS STRING), l12, p12, 'dias_atraso', CAST(NULL AS STRING), l13, p13, 'canal_ultimo_contato', CAST(NULL AS STRING), l14, p14) s AS coluna, condicao, linhas, preenchidas
UNION ALL
SELECT 'pos_venda' AS dominio, 'recuperacao' AS produto_dados, 'gold' AS camada, 'pos_venda.gold.fact_baixa' AS tabela, dia, coluna, condicao, linhas, preenchidas
FROM (SELECT to_date(CAST(data_baixa_sk AS STRING), 'yyyyMMdd') AS dia, count_if(true) AS l0, count_if(true AND coalesce(trim(CAST(cliente_sk AS STRING)), '') <> '') AS p0, count_if(true) AS l1, count_if(true AND coalesce(trim(CAST(apolice_sk AS STRING)), '') <> '') AS p1, count_if(true) AS l2, count_if(true AND coalesce(trim(CAST(produto_sk AS STRING)), '') <> '') AS p2, count_if(true) AS l3, count_if(true AND coalesce(trim(CAST(forma_pagamento_sk AS STRING)), '') <> '') AS p3, count_if(true) AS l4, count_if(true AND coalesce(trim(CAST(data_vencimento_sk AS STRING)), '') <> '') AS p4, count_if(true) AS l5, count_if(true AND coalesce(trim(CAST(valor_pago AS STRING)), '') <> '') AS p5, count_if(true) AS l6, count_if(true AND coalesce(trim(CAST(dias_atraso_na_baixa AS STRING)), '') <> '') AS p6 FROM pos_venda.gold.fact_baixa GROUP BY 1)
LATERAL VIEW stack(7, 'cliente_sk', CAST(NULL AS STRING), l0, p0, 'apolice_sk', CAST(NULL AS STRING), l1, p1, 'produto_sk', CAST(NULL AS STRING), l2, p2, 'forma_pagamento_sk', CAST(NULL AS STRING), l3, p3, 'data_vencimento_sk', CAST(NULL AS STRING), l4, p4, 'valor_pago', CAST(NULL AS STRING), l5, p5, 'dias_atraso_na_baixa', CAST(NULL AS STRING), l6, p6) s AS coluna, condicao, linhas, preenchidas
UNION ALL
SELECT 'pos_venda' AS dominio, 'cadastro_cliente' AS produto_dados, 'gold' AS camada, 'pos_venda.gold.dim_cliente' AS tabela, dia, coluna, condicao, linhas, preenchidas
FROM (SELECT current_date() AS dia, count_if(true) AS l0, count_if(true AND coalesce(trim(CAST(cliente_cpf AS STRING)), '') <> '') AS p0, count_if(true) AS l1, count_if(true AND coalesce(trim(CAST(cliente_data_nascimento AS STRING)), '') <> '') AS p1, count_if(true) AS l2, count_if(true AND coalesce(trim(CAST(cliente_faixa_etaria AS STRING)), '') <> '') AS p2, count_if(true) AS l3, count_if(true AND coalesce(trim(CAST(cliente_sexo AS STRING)), '') <> '') AS p3, count_if(true) AS l4, count_if(true AND coalesce(trim(CAST(cliente_uf AS STRING)), '') <> '') AS p4, count_if(true) AS l5, count_if(true AND coalesce(trim(CAST(cliente_email AS STRING)), '') <> '') AS p5, count_if(true) AS l6, count_if(true AND coalesce(trim(CAST(cliente_celular AS STRING)), '') <> '') AS p6 FROM pos_venda.gold.dim_cliente GROUP BY 1)
LATERAL VIEW stack(7, 'cliente_cpf', CAST(NULL AS STRING), l0, p0, 'cliente_data_nascimento', CAST(NULL AS STRING), l1, p1, 'cliente_faixa_etaria', CAST(NULL AS STRING), l2, p2, 'cliente_sexo', CAST(NULL AS STRING), l3, p3, 'cliente_uf', CAST(NULL AS STRING), l4, p4, 'cliente_email', CAST(NULL AS STRING), l5, p5, 'cliente_celular', CAST(NULL AS STRING), l6, p6) s AS coluna, condicao, linhas, preenchidas
UNION ALL
SELECT 'pos_venda' AS dominio, 'cadastro_apolice' AS produto_dados, 'gold' AS camada, 'pos_venda.gold.dim_apolice' AS tabela, dia, coluna, condicao, linhas, preenchidas
FROM (SELECT current_date() AS dia, count_if(true) AS l0, count_if(true AND coalesce(trim(CAST(status_apolice AS STRING)), '') <> '') AS p0, count_if(true) AS l1, count_if(true AND coalesce(trim(CAST(data_emissao AS STRING)), '') <> '') AS p1, count_if(true) AS l2, count_if(true AND coalesce(trim(CAST(data_inicio_vigencia AS STRING)), '') <> '') AS p2, count_if(true) AS l3, count_if(true AND coalesce(trim(CAST(valor_premio_periodico AS STRING)), '') <> '') AS p3, count_if(true) AS l4, count_if(true AND coalesce(trim(CAST(capital_segurado_total AS STRING)), '') <> '') AS p4 FROM pos_venda.gold.dim_apolice GROUP BY 1)
LATERAL VIEW stack(5, 'status_apolice', CAST(NULL AS STRING), l0, p0, 'data_emissao', CAST(NULL AS STRING), l1, p1, 'data_inicio_vigencia', CAST(NULL AS STRING), l2, p2, 'valor_premio_periodico', CAST(NULL AS STRING), l3, p3, 'capital_segurado_total', CAST(NULL AS STRING), l4, p4) s AS coluna, condicao, linhas, preenchidas
UNION ALL
SELECT 'pos_venda' AS dominio, 'cadastro_produto' AS produto_dados, 'gold' AS camada, 'pos_venda.gold.dim_produto' AS tabela, dia, coluna, condicao, linhas, preenchidas
FROM (SELECT current_date() AS dia, count_if(true) AS l0, count_if(true AND coalesce(trim(CAST(produto_nome AS STRING)), '') <> '') AS p0, count_if(true) AS l1, count_if(true AND coalesce(trim(CAST(categoria_produto AS STRING)), '') <> '') AS p1, count_if(true) AS l2, count_if(true AND coalesce(trim(CAST(ramo AS STRING)), '') <> '') AS p2, count_if(true) AS l3, count_if(true AND coalesce(trim(CAST(cobertura_principal_codigo AS STRING)), '') <> '') AS p3 FROM pos_venda.gold.dim_produto GROUP BY 1)
LATERAL VIEW stack(4, 'produto_nome', CAST(NULL AS STRING), l0, p0, 'categoria_produto', CAST(NULL AS STRING), l1, p1, 'ramo', CAST(NULL AS STRING), l2, p2, 'cobertura_principal_codigo', CAST(NULL AS STRING), l3, p3) s AS coluna, condicao, linhas, preenchidas
);

CREATE OR REPLACE VIEW pos_venda.qualidade_central.v_nota_preenchimento (
  dominio COMMENT 'Domínio dono do produto de dados.',
  produto_dados COMMENT 'Produto de dados medido.',
  camada COMMENT 'Camada da tabela (bronze ou gold).',
  dia COMMENT 'Dia do dado, como na v_completude.',
  colunas COMMENT 'Colunas críticas do produto na v_completude.',
  colunas_medidas COMMENT 'Colunas com linhas no dia; as outras ficam fora da média.',
  nota_preenchimento COMMENT 'Nota de 0 a 100: média simples das taxas de preenchimento das colunas medidas, cada coluna com o mesmo peso.',
  menor_taxa COMMENT 'A menor taxa de preenchimento entre as colunas medidas, para achar a coluna que puxa a nota.',
  versao_conta COMMENT 'Versão da conta da nota (P51); muda se a conta mudar.'
)
COMMENT 'Nota de preenchimento por produto de dados e dia (N56): a média simples das taxas das colunas críticas da v_completude. Não substitui a nota das regras de completude do score. Gerado por governanca/qualidade_central.py.'
AS SELECT dominio, produto_dados, camada, dia, count(*) AS colunas, count(taxa_preenchimento) AS colunas_medidas,
  round(100 * avg(taxa_preenchimento), 2) AS nota_preenchimento, min(taxa_preenchimento) AS menor_taxa,
  'v1: média simples das colunas críticas (dono, 08/12/2026)' AS versao_conta
FROM pos_venda.qualidade_central.v_completude
GROUP BY dominio, produto_dados, camada, dia;

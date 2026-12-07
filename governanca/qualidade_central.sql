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
COMMENT 'Reconciliação recorrente por dia do dado (N51, lacuna 4 da diretoria de dados): origem = aceitas + barradas, em linhas e em valor. Atualiza a cada consulta, sobre as tabelas de cada etapa; o histórico é o de todos os dias da origem.'
AS SELECT *, diferenca_linhas = 0 AND diferenca_valor = 0 AS fecha FROM (
SELECT 'pos_venda' AS dominio, 'eventos_pendencias' AS produto_dados, 'bronze → silver + quarentena' AS etapa, o.dia,
       o.n AS linhas_origem, coalesce(a.n, 0) AS linhas_aceitas, coalesce(b.n, 0) AS linhas_barradas,
       o.n - coalesce(a.n, 0) - coalesce(b.n, 0) AS diferenca_linhas,
       o.v AS valor_origem, coalesce(a.v, 0) + coalesce(b.v, 0) AS valor_destino,
       round(coalesce(o.v, 0) - coalesce(a.v, 0) - coalesce(b.v, 0), 2) AS diferenca_valor
FROM (SELECT data_extracao AS dia, count(*) AS n, sum(valor_total_pendente) AS v FROM pos_venda.bronze.pagamentos_pendentes_eventos GROUP BY 1) o
LEFT JOIN (SELECT data_extracao AS dia, count(*) AS n, sum(valor_total_pendente) AS v FROM pos_venda.silver.pendencia_evento GROUP BY 1) a ON a.dia = o.dia
LEFT JOIN (SELECT data_extracao AS dia, count(*) AS n, sum(valor_total_pendente) AS v FROM pos_venda.silver.pendencia_evento_quarentena GROUP BY 1) b ON b.dia = o.dia);

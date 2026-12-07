-- Gerado por governanca/schema_drift.py gerar: não edite.

CREATE TABLE IF NOT EXISTS pos_venda.conformidade.colunas_foto (
  dia DATE COMMENT 'Dia da foto (uma por dia).',
  catalogo STRING COMMENT 'Catálogo do ativo.', esquema STRING COMMENT 'Schema do ativo.', ativo STRING COMMENT 'Tabela ou visão.',
  tipo_ativo STRING COMMENT 'Tipo do ativo no Unity Catalog.', camada STRING COMMENT 'Camada do schema (config_camadas).',
  coluna STRING COMMENT 'Nome da coluna.', posicao INT COMMENT 'Posição da coluna no ativo.', tipo_dado STRING COMMENT 'Tipo da coluna.')
COMMENT 'Foto diária das colunas dos catálogos do projeto (schema drift), gravada pela tarefa drift da sonda a partir de conformidade.colunas. Uma foto por dia; nada é apagado.';

CREATE OR REPLACE VIEW pos_venda.conformidade.v_schema_drift (
  dia COMMENT 'Dia da foto em que a mudança apareceu.', dia_anterior COMMENT 'Foto com que foi comparada.',
  catalogo COMMENT 'Catálogo do ativo.', esquema COMMENT 'Schema do ativo.', ativo COMMENT 'Tabela ou visão.',
  camada COMMENT 'Camada do schema.', coluna COMMENT 'Coluna; nula quando o ativo inteiro entrou ou saiu.',
  tipo_mudanca COMMENT 'coluna_nova, coluna_removida, tipo_mudou, ativo_novo ou ativo_removido.',
  tipo_antes COMMENT 'Tipo da coluna na foto anterior.', tipo_depois COMMENT 'Tipo da coluna na foto do dia.',
  de_fora COMMENT 'Verdadeiro nas camadas que recebem a origem (fonte, landing, bronze): a mudança não veio de um deploy nosso.')
COMMENT 'Schema drift: cada mudança de layout entre duas fotos seguidas de conformidade.colunas_foto. Uma mudança em camada de fora pede atenção; nas outras, confira se houve deploy.'
AS WITH f AS (SELECT * FROM pos_venda.conformidade.colunas_foto),
par AS (
  SELECT dia, dia_anterior FROM (SELECT dia, lag(dia) OVER (ORDER BY dia) AS dia_anterior FROM (SELECT DISTINCT dia FROM f))
  WHERE dia_anterior IS NOT NULL
),
cur AS (SELECT p.dia, p.dia_anterior, f.* EXCEPT (dia) FROM par p JOIN f ON f.dia = p.dia),
prev AS (SELECT p.dia, p.dia_anterior, f.* EXCEPT (dia) FROM par p JOIN f ON f.dia = p.dia_anterior),
col AS (
  SELECT coalesce(n.dia, v.dia) AS dia, coalesce(n.dia_anterior, v.dia_anterior) AS dia_anterior,
         coalesce(n.catalogo, v.catalogo) AS catalogo, coalesce(n.esquema, v.esquema) AS esquema,
         coalesce(n.ativo, v.ativo) AS ativo, coalesce(n.camada, v.camada) AS camada, coalesce(n.coluna, v.coluna) AS coluna,
         v.tipo_dado AS tipo_antes, n.tipo_dado AS tipo_depois,
         CASE WHEN v.coluna IS NULL THEN 'coluna_nova' WHEN n.coluna IS NULL THEN 'coluna_removida' ELSE 'tipo_mudou' END AS tipo
  FROM cur n FULL OUTER JOIN prev v
    ON v.dia = n.dia AND v.catalogo = n.catalogo AND v.esquema = n.esquema AND v.ativo = n.ativo AND v.coluna = n.coluna
  WHERE n.coluna IS NULL OR v.coluna IS NULL OR n.tipo_dado <> v.tipo_dado
),
atv AS (
  SELECT coalesce(n.dia, v.dia) AS dia, coalesce(n.dia_anterior, v.dia_anterior) AS dia_anterior,
         coalesce(n.catalogo, v.catalogo) AS catalogo, coalesce(n.esquema, v.esquema) AS esquema,
         coalesce(n.ativo, v.ativo) AS ativo, coalesce(n.camada, v.camada) AS camada,
         CASE WHEN v.ativo IS NULL THEN 'ativo_novo' ELSE 'ativo_removido' END AS tipo
  FROM (SELECT DISTINCT dia, dia_anterior, catalogo, esquema, ativo, camada FROM cur) n
  FULL OUTER JOIN (SELECT DISTINCT dia, dia_anterior, catalogo, esquema, ativo, camada FROM prev) v
    ON v.dia = n.dia AND v.catalogo = n.catalogo AND v.esquema = n.esquema AND v.ativo = n.ativo
  WHERE n.ativo IS NULL OR v.ativo IS NULL
)
SELECT dia, dia_anterior, catalogo, esquema, ativo, camada, coluna, tipo, tipo_antes, tipo_depois, camada IN ('fonte', 'landing', 'bronze')
FROM col c
WHERE NOT EXISTS (SELECT 1 FROM atv x WHERE x.dia = c.dia AND x.catalogo = c.catalogo AND x.esquema = c.esquema AND x.ativo = c.ativo)
UNION ALL
SELECT dia, dia_anterior, catalogo, esquema, ativo, camada, NULL, tipo, NULL, NULL, camada IN ('fonte', 'landing', 'bronze') FROM atv;

CREATE OR REPLACE VIEW pos_venda.conformidade.v_schema_drift_resumo (
  dia COMMENT 'Dia da foto.', camada COMMENT 'Camada do schema.', tipo_mudanca COMMENT 'Tipo da mudança.',
  de_fora COMMENT 'Camada que recebe a origem.', ativos COMMENT 'Ativos afetados.', mudancas COMMENT 'Mudanças.')
COMMENT 'Schema drift por dia, camada e tipo de mudança: o painel de leitura rápida da v_schema_drift.'
AS SELECT dia, camada, tipo_mudanca, de_fora, count(DISTINCT catalogo, esquema, ativo), count(*)
FROM pos_venda.conformidade.v_schema_drift GROUP BY ALL;

INSERT INTO pos_venda.conformidade.colunas_foto
SELECT current_date() AS dia, catalogo, esquema, ativo, tipo_ativo, camada, coluna, posicao, tipo_dado
FROM pos_venda.conformidade.colunas
WHERE NOT EXISTS (SELECT 1 FROM pos_venda.conformidade.colunas_foto WHERE dia = current_date());

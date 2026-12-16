-- Gerado por paineis_html/painel_html.py appkit a partir do painel.yml (dataset ds_recuperacao).
-- Fonte: pos_venda.ontologia.mv_recuperacao. Roda como a pessoa que abriu o app (.obo.sql).
WITH r AS (
  SELECT `Mês da baixa` AS mes, initcap(lower(replace(`Forma de pagamento`, '_', ' '))) AS forma_pagamento,
         MEASURE(`Valor recuperado`) AS valor_recuperado
  FROM pos_venda.ontologia.mv_recuperacao
  GROUP BY ALL)
SELECT * FROM r
WHERE mes < (SELECT max(mes) FROM r) AND mes >= (SELECT add_months(max(mes), -6) FROM r)
ORDER BY mes, forma_pagamento

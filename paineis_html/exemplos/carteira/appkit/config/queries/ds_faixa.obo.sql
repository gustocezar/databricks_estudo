-- Gerado por paineis_html/painel_html.py appkit a partir do painel.yml (dataset ds_faixa).
-- Fonte: pos_venda.ontologia.mv_carteira_em_aberto. Roda como a pessoa que abriu o app (.obo.sql).
WITH f AS (
  SELECT `Mês de referência` AS mes,
         lower(replace(substr(`Faixa de atraso`, 4), '_', ' ')) || ' dias' AS faixa_atraso,
         MEASURE(`Saldo de fechamento`) AS saldo_em_aberto
  FROM pos_venda.ontologia.mv_carteira_em_aberto
  WHERE `Fim de mês`
  GROUP BY ALL)
SELECT * FROM f WHERE mes > (SELECT add_months(max(mes), -6) FROM f) ORDER BY mes, faixa_atraso

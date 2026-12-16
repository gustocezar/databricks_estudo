-- Gerado por paineis_html/painel_html.py appkit a partir do painel.yml (dataset ds_evolucao).
-- Fonte: pos_venda.ontologia.mv_carteira_em_aberto. Roda como a pessoa que abriu o app (.obo.sql).
SELECT `Mês de referência` AS mes,
       MEASURE(`Saldo de fechamento`) AS saldo_em_aberto,
       MEASURE(`Pendências em aberto no fechamento`) AS pendencias_em_aberto,
       MEASURE(`Percentual do saldo acima de 60 dias`) AS pct_saldo_acima_60_dias
FROM pos_venda.ontologia.mv_carteira_em_aberto
WHERE `Fim de mês`
GROUP BY ALL ORDER BY mes

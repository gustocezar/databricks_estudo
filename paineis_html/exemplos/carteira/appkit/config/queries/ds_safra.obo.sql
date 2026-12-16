-- Gerado por paineis_html/painel_html.py appkit a partir do painel.yml (dataset ds_safra).
-- Fonte: pos_venda.ontologia.mv_safra_recuperacao. Roda como a pessoa que abriu o app (.obo.sql).
SELECT `Safra de entrada` AS safra, MEASURE(`Taxa de recuperação`) AS taxa_recuperacao
FROM pos_venda.ontologia.mv_safra_recuperacao
WHERE `Safra de entrada` IS NOT NULL
GROUP BY ALL ORDER BY safra

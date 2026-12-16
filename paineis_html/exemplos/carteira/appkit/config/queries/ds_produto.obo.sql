-- Gerado por paineis_html/painel_html.py appkit a partir do painel.yml (dataset ds_produto).
-- Fonte: pos_venda.ontologia.mv_carteira_em_aberto. Roda como a pessoa que abriu o app (.obo.sql).
SELECT `Produto` AS produto,
       MEASURE(`Saldo em aberto`) AS saldo_em_aberto,
       MEASURE(`Pendências em aberto`) AS pendencias_em_aberto,
       MEASURE(`Ticket médio da pendência`) AS ticket_medio_pendencia
FROM pos_venda.ontologia.mv_carteira_em_aberto
WHERE `Foto mais recente`
GROUP BY ALL ORDER BY saldo_em_aberto DESC

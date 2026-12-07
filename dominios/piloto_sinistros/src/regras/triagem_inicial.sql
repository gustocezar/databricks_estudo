-- GERADO por dominios/piloto_sinistros/gerar_qualidade.py: não edite, mude o gerador e rode `gerar`.
-- {catalogo_piloto}, {origem_e} e {origem_f} são apelidos (R10): o nome real entra só na execução.

MERGE INTO {catalogo_piloto}.sinistros_regras.triagem_regras t
USING (
  SELECT concat('T-2026-12-06-', f.regra_id) AS triagem_id, f.regra_id, min(f.dia) AS periodo_de,
         DATE'2026-12-06' AS periodo_ate, CASE f.base WHEN 'origem_e' THEN 'regulacao_sinistros' WHEN 'origem_f' THEN 'pagamento_indenizacoes' END AS dono
    FROM {catalogo_piloto}.sinistros_regras.v_falhas_regras f
   WHERE f.reprovados > 0 AND f.dia <= DATE'2026-12-06'
   GROUP BY f.base, f.regra_id) s
ON t.triagem_id = s.triagem_id
WHEN NOT MATCHED THEN INSERT (triagem_id, regra_id, versao, periodo_de, periodo_ate, classificacao, decisao, acao, dono, registrado_em)
VALUES (s.triagem_id, s.regra_id, NULL, s.periodo_de, s.periodo_ate, 'esperado', 'Defeito plantado pelo gerador da base fictícia (gabarito em specs/aplicar-base-bruta/base_ficticia_sinistros.py): falha esperada no piloto', 'Nenhuma na origem fictícia; com dado real, a área dona corrige na origem e a regra continua medindo',
        s.dono, current_timestamp());

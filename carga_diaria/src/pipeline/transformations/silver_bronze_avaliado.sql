-- Gerado por gerar_carga.py | visao temporaria: bronze + motivo de rejeicao (NULL = evento apto)
CREATE TEMPORARY VIEW bronze_avaliado AS
SELECT b.*, CASE
    WHEN b.pendencia_id IS NULL THEN 'pendencia_id_nulo'
    WHEN ((coalesce(data_extracao, DATE'0001-01-01') < DATE'2027-01-11' AND NOT (coalesce(tipo_evento IN ('NOVA', 'ATUALIZACAO', 'BAIXA'), false))) OR (coalesce(data_extracao, DATE'0001-01-01') >= DATE'2027-01-11' AND NOT (coalesce(tipo_evento IN ('NOVA', 'ATUALIZACAO', 'BAIXA', 'ESTORNO'), false)))) THEN 'tipo_evento_invalido'
    WHEN ((coalesce(data_extracao, DATE'0001-01-01') < DATE'2027-01-11' AND NOT (coalesce(status_cobranca IN ('PENDENTE', 'EM_COBRANCA', 'PROMESSA_PAGAMENTO', 'NEGOCIADO', 'COBRANCA_EXTERNA', 'PAGA'), false))) OR (coalesce(data_extracao, DATE'0001-01-01') >= DATE'2027-01-11' AND NOT (coalesce(status_cobranca IN ('PENDENTE', 'EM_COBRANCA', 'PROMESSA_PAGAMENTO', 'NEGOCIADO', 'COBRANCA_EXTERNA', 'PAGA', 'CANCELADO'), false)))) THEN 'status_cobranca_invalido'
    WHEN b.valor_parcela IS NULL OR b.valor_parcela <= 0 THEN 'valor_parcela_nao_positivo'
    WHEN abs(b.valor_total_pendente - (b.valor_parcela + b.valor_multa + b.valor_juros)) >= 0.01 THEN 'valor_total_inconsistente'
    WHEN b.data_vencimento >= b.data_extracao THEN 'vencimento_nao_anterior_ao_evento'
    WHEN b.dias_atraso <> datediff(b.data_extracao, b.data_vencimento) THEN 'atraso_nao_confere_com_as_datas'
    WHEN ((coalesce(data_extracao, DATE'0001-01-01') < DATE'2027-01-11' AND NOT (coalesce((valor_multa <=> pos_venda.regras.valor_multa(valor_parcela)) AND (valor_juros <=> pos_venda.regras.valor_juros(valor_parcela, dias_atraso)) AND (valor_total_pendente <=> pos_venda.regras.valor_total_pendente(valor_parcela, dias_atraso)), false))) OR (coalesce(data_extracao, DATE'0001-01-01') >= DATE'2027-01-11' AND NOT (coalesce((valor_multa <=> pos_venda.regras.valor_multa_v2(valor_parcela, dias_atraso)) AND (valor_juros <=> pos_venda.regras.valor_juros(valor_parcela, dias_atraso)) AND (valor_total_pendente <=> pos_venda.regras.valor_total_pendente_v2(valor_parcela, dias_atraso)), false)))) THEN 'valores_fora_da_regra'
    WHEN b.tipo_evento = 'BAIXA' AND (b.data_baixa IS NULL OR b.valor_pago IS NULL) THEN 'baixa_sem_data_ou_valor_pago'
    WHEN upper(trim(b.cliente_uf)) NOT IN ('AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MT', 'MS', 'MG', 'PA', 'PB', 'PR', 'PE', 'PI', 'RJ', 'RN', 'RS', 'RO', 'RR', 'SC', 'SP', 'SE', 'TO') THEN 'uf_invalida'
    WHEN b.cliente_idade < 18 THEN 'cliente_menor_de_idade'
  END AS _motivo_rejeicao
FROM (
  -- grafia do status normalizada desde 2027-01-11 (questionario, resposta 3; N88): EM COBRANCA -> EM_COBRANCA,
  -- pendente -> PENDENTE. PAGO continua PAGO (e barrado). A barreira e a silver leem o status normalizado; a quarentena
  -- devolve o original (_status_cobranca_origem), na ordem de colunas do bronze.
  SELECT e.* EXCEPT (status_cobranca),
         CASE WHEN e.data_extracao >= DATE'2027-01-11' AND e.status_cobranca IS NOT NULL
              THEN upper(regexp_replace(trim(e.status_cobranca), '[ ]+', '_')) ELSE e.status_cobranca END AS status_cobranca,
         e.status_cobranca AS _status_cobranca_origem
  FROM STREAM(pos_venda.bronze.pagamentos_pendentes_eventos) e
) b;

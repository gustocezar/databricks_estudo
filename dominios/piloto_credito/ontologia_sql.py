"""Ontologia do piloto C08 (T5.3, P17): entidades de negócio sem identificadores pessoais, relações e glossário.

Lido por `governanca/gerar_ontologia_sql.py --dominio piloto_credito`, que grava
`dominios/piloto_credito/src/ontologia/ontologia.sql`. O catálogo fica como apelido (`{catalogo_piloto}`, R10) e o
nome real entra só no `gerar_medalhao.py aplicar ontologia`.

Regra da ontologia (decisão do projeto): as entidades se ligam por `cliente_sk`, nunca por `cliente_id`, e nenhuma
coluna de saída traz CPF, nome, data de nascimento, renda ou a linha bruta da quarentena. Idade e renda entram só como
faixa. `PROIBIDAS` é a lista que o gerador confere em toda coluna de saída.
"""
C = "{catalogo_piloto}"
S = f"{C}.ontologia"
NOME = "Crédito (piloto)"

# colunas de saída que nunca entram numa entidade (dado pessoal ou chave natural do cliente)
PROIBIDAS = {"cpf", "nome", "data_nascimento", "renda_mensal", "cliente_id", "registro", "email", "telefone", "endereco"}

FAIXA_ATRASO = """CASE WHEN {d} <= 0 THEN '0_EM_DIA' WHEN {d} <= 30 THEN '1_01_A_30' WHEN {d} <= 60 THEN '2_31_A_60'
            WHEN {d} <= 90 THEN '3_61_A_90' ELSE '4_ACIMA_DE_90' END"""

# (nome, comentário, [(coluna, descrição)], SELECT)
VIEWS = [
    ("cliente",
     "Entidade Cliente (tomador de crédito), sem identificadores pessoais: ligue por cliente_sk. Uma linha por versão "
     "do cadastro (SCD2); atual = verdadeiro é a versão de hoje.",
     [("cliente_sk", "Chave da versão do cliente (-1 = não identificado). É a única ligação com fatos e contratos."),
      ("uf", "UF do cliente."), ("segmento", "Segmento do cliente."),
      ("faixa_etaria", "Faixa etária na data de hoje (a data de nascimento não sai da gold)."),
      ("faixa_renda", "Faixa da renda mensal declarada, em BRL (a renda não sai da gold)."),
      ("data_cadastro", "Data do cadastro."), ("vigente_de", "Início da vigência da versão."),
      ("vigente_ate", "Fim da vigência (9999-12-31 na versão atual)."), ("atual", "Verdadeiro na versão atual do cliente.")],
     f"""SELECT cliente_sk, uf, segmento,
       CASE WHEN data_nascimento IS NULL THEN 'NAO_INFORMADA'
            WHEN floor(months_between(current_date(), data_nascimento) / 12) < 25 THEN '1_ATE_24'
            WHEN floor(months_between(current_date(), data_nascimento) / 12) < 35 THEN '2_25_A_34'
            WHEN floor(months_between(current_date(), data_nascimento) / 12) < 45 THEN '3_35_A_44'
            WHEN floor(months_between(current_date(), data_nascimento) / 12) < 60 THEN '4_45_A_59'
            ELSE '5_60_OU_MAIS' END AS faixa_etaria,
       CASE WHEN renda_mensal IS NULL THEN 'NAO_INFORMADA' WHEN renda_mensal < 3000 THEN '1_ATE_3_MIL'
            WHEN renda_mensal < 10000 THEN '2_3_A_10_MIL' ELSE '3_ACIMA_DE_10_MIL' END AS faixa_renda,
       data_cadastro, vigente_de, vigente_ate, atual
FROM {C}.gold.dim_cliente"""),
    ("contrato",
     "Entidade Contrato de crédito: produto, canal, valor, taxa, prazo e parcela. O cliente vem pela versão atual "
     "(cliente_sk), sem a chave natural.",
     [("contrato_sk", "Chave do contrato (-1 = não identificado)."), ("contrato_id", "Identificador do contrato na origem."),
      ("cliente_sk", "Versão atual do cliente do contrato (-1 = cliente fora do cadastro, aviso contrato_sem_cliente)."),
      ("produto", "Produto de crédito."), ("canal", "Canal de venda."), ("data_contratacao", "Data da contratação."),
      ("valor_contratado", "Valor contratado, em BRL."), ("taxa_mensal", "Taxa de juros ao mês."),
      ("prazo_meses", "Prazo em meses."), ("valor_parcela", "Valor da parcela, em BRL.")],
     f"""SELECT k.contrato_sk, k.contrato_id, coalesce(c.cliente_sk, -1) AS cliente_sk, k.produto, k.canal,
       k.data_contratacao, k.valor_contratado, k.taxa_mensal, k.prazo_meses, k.valor_parcela
FROM {C}.gold.dim_contrato k
LEFT JOIN {C}.gold.dim_cliente c ON c.cliente_id = k.cliente_id AND c.atual AND c.cliente_sk <> -1"""),
    ("posicao_parcela",
     "Posição diária das parcelas em aberto, com rótulos legíveis. SALDO É SEMIADITIVO: some só dentro de um mesmo "
     "dia; num período, vale o último dia.",
     [("data_base", "Dia da foto."), ("foto_mais_recente", "Verdadeiro na foto mais recente disponível."),
      ("fim_de_mes", "Verdadeiro se o dia da foto é o último dia do mês."),
      ("contrato_sk", "Contrato (-1 = contrato inexistente, aviso contrato_inexistente)."),
      ("cliente_sk", "Versão do cliente vigente no dia da foto (-1 = não identificado)."),
      ("contrato_id", "Contrato na origem (dimensão degenerada)."), ("numero_parcela", "Parcela em aberto."),
      ("data_vencimento", "Vencimento da parcela."), ("status", "EM_DIA, ATRASADO ou RENEGOCIADO."),
      ("dias_atraso", "Dias de atraso no dia da foto."),
      ("faixa_atraso", "Faixa de atraso no dia da foto: em dia, 1 a 30, 31 a 60, 61 a 90 ou acima de 90 dias."),
      ("produto", "Produto de crédito do contrato."), ("canal", "Canal de venda do contrato."),
      ("valor_principal", "Principal em aberto, em BRL (semiaditivo)."), ("valor_juros", "Juros, em BRL (semiaditivo)."),
      ("valor_multa", "Multa, em BRL (semiaditivo)."),
      ("valor_saldo_devedor", "Saldo devedor, em BRL: semiaditivo, vale o último dia do contexto.")],
     f"""SELECT f.data_base, f.data_sk = (SELECT max(data_sk) FROM {C}.gold.fact_posicao_parcela) AS foto_mais_recente,
       coalesce(d.fim_de_mes, false) AS fim_de_mes, f.contrato_sk, f.cliente_sk, f.contrato_id, f.numero_parcela,
       f.data_vencimento, f.status, f.dias_atraso,
       {FAIXA_ATRASO.format(d='f.dias_atraso')} AS faixa_atraso,
       coalesce(k.produto, 'NAO_IDENTIFICADO') AS produto, coalesce(k.canal, 'NAO_IDENTIFICADO') AS canal,
       f.valor_principal, f.valor_juros, f.valor_multa, f.valor_saldo_devedor
FROM {C}.gold.fact_posicao_parcela f
LEFT JOIN {C}.gold.dim_data d ON d.data_sk = f.data_sk
LEFT JOIN {C}.gold.dim_contrato k ON k.contrato_sk = f.contrato_sk"""),
    ("pagamento",
     "Entidade Pagamento: pagamentos (positivos) e estornos (negativos) de cada parcela. Recebimento líquido = soma "
     "de valor_pago (aditivo).",
     [("pagamento_id", "Identificador do pagamento."), ("data_pagamento", "Data do pagamento."),
      ("contrato_sk", "Contrato (-1 = contrato fora da dimensão)."),
      ("cliente_sk", "Versão do cliente vigente na data do pagamento (-1 = não identificado)."),
      ("contrato_id", "Contrato na origem (dimensão degenerada)."), ("numero_parcela", "Parcela paga."),
      ("tipo_movimento", "PAGAMENTO ou ESTORNO."), ("forma_pagamento", "Forma de pagamento; nula no estorno."),
      ("produto", "Produto de crédito do contrato."), ("canal", "Canal de venda do contrato."),
      ("valor_pago", "Valor pago, em BRL (negativo no estorno).")],
     f"""SELECT p.pagamento_id, p.data_pagamento, p.contrato_sk, p.cliente_sk, p.contrato_id, p.numero_parcela,
       p.tipo_movimento, p.forma_pagamento, coalesce(k.produto, 'NAO_IDENTIFICADO') AS produto,
       coalesce(k.canal, 'NAO_IDENTIFICADO') AS canal, p.valor_pago
FROM {C}.gold.fact_pagamento p
LEFT JOIN {C}.gold.dim_contrato k ON k.contrato_sk = p.contrato_sk"""),
    ("regra_qualidade",
     "Entidade Regra de qualidade: as versões do catálogo do piloto, com vigência pela data do dado (P41).",
     [("base", "Base de origem que a regra julga (apelido)."), ("regra_id", "Nome estável da regra."),
      ("versao", "Versão da regra."), ("titulo", "A regra em linguagem de negócio."),
      ("tipo", "erro (barra a linha) ou aviso (a linha entra marcada)."), ("area", "Área de negócio da regra."),
      ("dimensao", "Dimensão de qualidade."), ("dono", "Área dona da regra."), ("status", "proposta, aprovada ou recusada."),
      ("vigente_de", "Primeiro dia do dado em que a versão vale."), ("vigente_ate", "Dia do dado em que deixa de valer."),
      ("limite_taxa", "Taxa de reprovação que o negócio aceita sem abrir ação.")],
     f"""SELECT base, regra_id, versao, titulo, tipo, area, dimensao, dono, status, vigente_de, vigente_ate, limite_taxa
FROM {C}.regras.catalogo_regras"""),
    ("linha_barrada",
     "Entidade Linha barrada: cada linha de origem que uma regra de erro mandou para a quarentena, sem o conteúdo "
     "da linha (o JSON da quarentena tem dado pessoal e fica fora da ontologia).",
     [("origem", "Base de origem (apelido)."), ("regras", "Regras de erro que a linha reprovou."),
      ("data_ref", "Data de referência da linha."), ("chave", "Chave natural da linha, como texto."),
      ("processado_em", "Quando a barreira rodou.")],
     f"""SELECT origem, regras, data_ref, chave, processado_em
FROM {C}.dq.quarentena"""),
]

# (entidade, view, chave, descrição, origem sem catálogo)
ENTIDADES = [
    ("Cliente", "cliente", "cliente_sk", "Tomador de crédito (sem identificadores pessoais).", "gold.dim_cliente"),
    ("Contrato", "contrato", "contrato_sk", "Operação de crédito do cliente.", "gold.dim_contrato"),
    ("Posição da parcela", "posicao_parcela", "data_base, contrato_sk", "Foto diária das parcelas em aberto.",
     "gold.fact_posicao_parcela"),
    ("Pagamento", "pagamento", "pagamento_id", "Pagamento ou estorno de uma parcela.", "gold.fact_pagamento"),
    ("Regra de qualidade", "regra_qualidade", "regra_id, versao", "Versão de uma regra do catálogo do piloto.",
     "regras.catalogo_regras"),
    ("Linha barrada", "linha_barrada", "origem, chave", "Linha de origem reprovada por regra de erro.", "dq.quarentena"),
]
# (sujeito, predicado, objeto, cardinalidade, chave, descrição)
RELACOES = [
    ("Cliente", "possui", "Contrato", "1:N", "cliente_sk", "Um cliente pode ter vários contratos; contrato sem cliente liga ao -1."),
    ("Contrato", "tem", "Posição da parcela", "1:N", "contrato_sk", "Uma linha por dia enquanto houver parcela em aberto."),
    ("Contrato", "recebe", "Pagamento", "1:N", "contrato_sk", "Pagamentos e estornos das parcelas do contrato."),
    ("Cliente", "aparece na", "Posição da parcela", "1:N", "cliente_sk", "Versão do cliente vigente no dia da foto."),
    ("Regra de qualidade", "barra", "Linha barrada", "N:N", "regra_id em regras", "Só as regras de erro barram linhas."),
]

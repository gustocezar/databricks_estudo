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
      ("primeira_foto_mes", "Verdadeiro na primeira foto do mês, na carteira inteira (L86: abertura no total)."),
      ("ultima_foto_mes", "Verdadeiro na última foto do mês, na carteira inteira (no mês corrente, a mais recente)."),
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
       coalesce(d.fim_de_mes, false) AS fim_de_mes,
       f.data_base = m.primeira AS primeira_foto_mes, f.data_base = m.ultima AS ultima_foto_mes, f.contrato_sk, f.cliente_sk, f.contrato_id, f.numero_parcela,
       f.data_vencimento, f.status, f.dias_atraso,
       {FAIXA_ATRASO.format(d='f.dias_atraso')} AS faixa_atraso,
       coalesce(k.produto, 'NAO_IDENTIFICADO') AS produto, coalesce(k.canal, 'NAO_IDENTIFICADO') AS canal,
       f.valor_principal, f.valor_juros, f.valor_multa, f.valor_saldo_devedor
FROM {C}.gold.fact_posicao_parcela f
LEFT JOIN {C}.gold.dim_data d ON d.data_sk = f.data_sk
LEFT JOIN {C}.gold.dim_contrato k ON k.contrato_sk = f.contrato_sk
JOIN (SELECT date_trunc('MONTH', data_base) AS mes, min(data_base) AS primeira, max(data_base) AS ultima
      FROM {C}.gold.fact_posicao_parcela GROUP BY 1) m ON m.mes = date_trunc('MONTH', f.data_base)"""),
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
    ("qualidade_regra_dia",
     "Qualidade por regra e dia do dado, na última execução do DQX como código: checagens avaliadas e reprovadas, com "
     "tipo, dimensão e dono da regra. Base da metric view de qualidade.",
     [("execucao_id", "Execução do DQX (a última)."), ("executado_em", "Quando a execução rodou."),
      ("base", "Base de origem (apelido)."), ("dia", "Dia do dado (coluna de data da base)."), ("regra", "Nome estável da regra."),
      ("tipo", "erro (barra a linha) ou aviso (a linha entra marcada)."), ("dimensao", "Dimensão de qualidade da regra."),
      ("dono", "Área dona da regra."), ("area", "Área de negócio da regra."),
      ("avaliadas", "Linhas que a regra avaliou nesse dia."), ("reprovadas", "Linhas que a regra reprovou nesse dia.")],
     f"""SELECT f.execucao_id, f.executado_em, f.base, f.dia, f.regra, r.tipo, r.dimensao, r.dono, r.area, f.avaliadas, f.reprovadas
FROM {C}.dq.dqx_falhas_dia f
JOIN (SELECT max_by(execucao_id, executado_em) AS id FROM {C}.dq.dqx_falhas_dia) u ON f.execucao_id = u.id
LEFT JOIN (SELECT regra_id, max(tipo) AS tipo, max(dimensao) AS dimensao, max(dono) AS dono, max(area) AS area
           FROM {C}.regras.catalogo_regras GROUP BY regra_id) r ON r.regra_id = f.regra"""),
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
    ("Qualidade por regra e dia", "qualidade_regra_dia", "base, regra, dia", "Checagens do DQX na última execução.",
     "dq.dqx_falhas_dia"),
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

# ------------------------------------------------------------------------------------------------ metric views (T5.4)
# Todo campo tem `comment` (o gerador confere). Saldo é SEMIADITIVO: abertura e fechamento do mês vêm das marcas
# primeira_foto_mes e ultima_foto_mes, calculadas na carteira inteira, e não de janela por grupo (L86: o grupo que
# surge no meio do mês entraria com o saldo do seu primeiro dia).
BRL = "format:\n      type: currency\n      currency_code: BRL\n      decimal_places:\n        type: exact\n        places: 2"
PCT = "format:\n      type: percentage\n      decimal_places:\n        type: max\n        places: 2"

_DIMS_FOTO = """  - name: Data da foto
    expr: data_base
    comment: "Dia da foto das parcelas em aberto."
    synonyms: [data, dia, posição em, data base]
  - name: Mês da foto
    expr: "CAST(DATE_TRUNC('MONTH', data_base) AS DATE)"
    comment: "Primeiro dia do mês da foto. Use com as medidas de abertura e fechamento do mês."
    synonyms: [mês, competência]
  - name: Foto mais recente
    expr: foto_mais_recente
    comment: "Verdadeiro na última foto disponível: use para hoje ou posição atual."
    synonyms: [hoje, atual, posição atual]
  - name: Fim de mês
    expr: fim_de_mes
    comment: "Verdadeiro no último dia do calendário do mês."
    synonyms: [último dia do mês]
  - name: Status da parcela
    expr: status
    comment: "EM_DIA, ATRASADO ou RENEGOCIADO."
    synonyms: [status, situação]
  - name: Faixa de atraso
    expr: faixa_atraso
    comment: "Aging no dia da foto: 0_EM_DIA, 1_01_A_30, 2_31_A_60, 3_61_A_90 ou 4_ACIMA_DE_90."
    synonyms: [aging, faixa de dias, bucket de atraso]
  - name: Produto
    expr: produto
    comment: "Produto de crédito do contrato; NAO_IDENTIFICADO quando o contrato não está na dimensão (L87)."
    synonyms: [produto de crédito, linha de crédito]
  - name: Canal de venda
    expr: canal
    comment: "Canal em que o contrato foi vendido; NAO_IDENTIFICADO quando o contrato não está na dimensão."
    synonyms: [canal]"""

MVS = [
    ("mv_carteira_em_aberto", f"""
version: 1.1
source: {S}.posicao_parcela
comment: "Carteira de crédito em aberto por dia (foto diária). O saldo devedor é SEMIADITIVO: filtre UMA data (ou a foto mais recente) ou agrupe por data; nunca some saldos de dias diferentes."
dimensions:
{_DIMS_FOTO}
measures:
  - name: Saldo devedor
    expr: SUM(valor_saldo_devedor)
    comment: "Principal + juros + multa das parcelas em aberto. Semiaditivo: use com uma data."
    synonyms: [saldo em aberto, carteira em aberto, exposição, saldo]
    {BRL}
  - name: Principal em aberto
    expr: SUM(valor_principal)
    comment: "Principal das parcelas em aberto. Semiaditivo: use com uma data."
    synonyms: [principal]
    {BRL}
  - name: Juros e multa em aberto
    expr: SUM(valor_juros + valor_multa)
    comment: "Juros e multa das parcelas em aberto. Semiaditivo: use com uma data."
    synonyms: [encargos, acréscimos]
    {BRL}
  - name: Parcelas em aberto
    expr: COUNT(1)
    comment: "Quantidade de parcelas em aberto (semiaditivo: use com uma data)."
    synonyms: [quantidade de parcelas]
  - name: Contratos com parcela em aberto
    expr: COUNT(DISTINCT contrato_sk)
    comment: "Contratos distintos com parcela em aberto."
    synonyms: [contratos ativos]
  - name: Clientes com parcela em aberto
    expr: COUNT(DISTINCT cliente_sk)
    comment: "Clientes distintos (cliente_sk, sem dado pessoal) com parcela em aberto."
    synonyms: [clientes ativos, tomadores]
  - name: Saldo médio diário
    expr: SUM(valor_saldo_devedor) / COUNT(DISTINCT data_base)
    comment: "Média dos saldos diários do período: forma correta de resumir o saldo de vários dias."
    synonyms: [saldo médio]
    {BRL}
  - name: Saldo da foto mais recente
    expr: SUM(valor_saldo_devedor) FILTER (WHERE foto_mais_recente)
    comment: "Saldo devedor na última foto disponível, mesmo sem filtro de data."
    synonyms: [saldo hoje, saldo atual]
    {BRL}
  - name: Saldo de abertura do mês
    expr: SUM(valor_saldo_devedor) FILTER (WHERE primeira_foto_mes)
    comment: "Saldo na primeira foto do mês, marcada na carteira inteira (L86): grupo que surge depois começa em zero. Use agrupado por Mês da foto."
    synonyms: [saldo inicial, saldo de abertura, início do mês]
    {BRL}
  - name: Saldo de fechamento do mês
    expr: SUM(valor_saldo_devedor) FILTER (WHERE ultima_foto_mes)
    comment: "Saldo na última foto do mês, marcada na carteira inteira; no mês corrente, a foto mais recente. Use agrupado por Mês da foto."
    synonyms: [saldo final, saldo de fechamento, fim do mês]
    {BRL}
  - name: Variação do saldo no mês
    expr: "MEASURE(`Saldo de fechamento do mês`) - MEASURE(`Saldo de abertura do mês`)"
    comment: "Fechamento menos abertura do mês, os dois no total da carteira (L86). Use agrupado por Mês da foto."
    synonyms: [crescimento da carteira no mês, variação mensal]
    {BRL}
"""),
    ("mv_atraso", f"""
version: 1.1
source: {S}.posicao_parcela
comment: "Atraso da carteira de crédito por dia: saldo e parcelas em atraso, por faixa. Semiaditivo: use com uma data ou agrupe por data."
dimensions:
{_DIMS_FOTO}
measures:
  - name: Saldo em atraso
    expr: SUM(valor_saldo_devedor) FILTER (WHERE dias_atraso > 0)
    comment: "Saldo devedor das parcelas com pelo menos 1 dia de atraso. Semiaditivo: use com uma data."
    synonyms: [saldo vencido, inadimplência em reais, atraso em reais]
    {BRL}
  - name: Percentual do saldo em atraso
    expr: "SUM(valor_saldo_devedor) FILTER (WHERE dias_atraso > 0) / SUM(valor_saldo_devedor)"
    comment: "Saldo em atraso dividido pelo saldo devedor total."
    synonyms: [taxa de inadimplência, percentual vencido]
    {PCT}
  - name: Saldo acima de 90 dias
    expr: SUM(valor_saldo_devedor) FILTER (WHERE dias_atraso > 90)
    comment: "Saldo das parcelas com mais de 90 dias de atraso. Semiaditivo: use com uma data."
    synonyms: [atraso longo, saldo crítico, over 90]
    {BRL}
  - name: Percentual do saldo acima de 90 dias
    expr: "SUM(valor_saldo_devedor) FILTER (WHERE dias_atraso > 90) / SUM(valor_saldo_devedor)"
    comment: "Saldo acima de 90 dias dividido pelo saldo devedor total: indicador de risco da carteira."
    synonyms: [over 90, NPL 90]
    {PCT}
  - name: Parcelas em atraso
    expr: COUNT(1) FILTER (WHERE dias_atraso > 0)
    comment: "Quantidade de parcelas em aberto com atraso (semiaditivo: use com uma data)."
    synonyms: [parcelas vencidas]
  - name: Contratos em atraso
    expr: COUNT(DISTINCT contrato_sk) FILTER (WHERE dias_atraso > 0)
    comment: "Contratos distintos com parcela em atraso."
    synonyms: [contratos inadimplentes]
  - name: Atraso médio das parcelas atrasadas
    expr: AVG(dias_atraso) FILTER (WHERE dias_atraso > 0)
    comment: "Média de dias de atraso só das parcelas atrasadas."
    synonyms: [dias de atraso médio, atraso médio]
  - name: Atraso médio ponderado pelo saldo
    expr: SUM(dias_atraso * valor_saldo_devedor) / SUM(valor_saldo_devedor)
    comment: "Dias de atraso médios, com peso do saldo devedor de cada parcela (inclui as em dia, com zero)."
    synonyms: [atraso ponderado]
"""),
    ("mv_recebimentos", f"""
version: 1.1
source: {S}.pagamento
comment: "Pagamentos e estornos das parcelas de crédito por data do pagamento. Aditivo no tempo."
dimensions:
  - name: Data do pagamento
    expr: data_pagamento
    comment: "Dia do pagamento ou do estorno."
    synonyms: [data, dia do recebimento]
  - name: Mês do pagamento
    expr: "CAST(DATE_TRUNC('MONTH', data_pagamento) AS DATE)"
    comment: "Primeiro dia do mês do pagamento."
    synonyms: [mês, mês do recebimento]
  - name: Ano do pagamento
    expr: "CAST(DATE_TRUNC('YEAR', data_pagamento) AS DATE)"
    comment: "Primeiro dia do ano do pagamento."
    synonyms: [ano]
  - name: Tipo de movimento
    expr: tipo_movimento
    comment: "PAGAMENTO ou ESTORNO."
    synonyms: [tipo]
  - name: Forma de pagamento
    expr: "COALESCE(forma_pagamento, 'ESTORNO')"
    comment: "Forma do pagamento; ESTORNO no estorno, que não tem forma."
    synonyms: [meio de pagamento]
  - name: Produto
    expr: produto
    comment: "Produto de crédito do contrato; NAO_IDENTIFICADO quando o contrato não está na dimensão (L87)."
    synonyms: [produto de crédito]
  - name: Canal de venda
    expr: canal
    comment: "Canal em que o contrato foi vendido; NAO_IDENTIFICADO quando o contrato não está na dimensão."
    synonyms: [canal]
measures:
  - name: Recebimento líquido
    expr: SUM(valor_pago)
    comment: "Pagamentos menos estornos no período."
    synonyms: [recebido, valor recebido, arrecadação]
    {BRL}
  - name: Valor pago
    expr: SUM(valor_pago) FILTER (WHERE tipo_movimento = 'PAGAMENTO')
    comment: "Soma dos pagamentos, sem descontar os estornos."
    synonyms: [recebimento bruto, pagamentos em reais]
    {BRL}
  - name: Valor estornado
    expr: -SUM(valor_pago) FILTER (WHERE tipo_movimento = 'ESTORNO')
    comment: "Soma dos estornos, em valor positivo."
    synonyms: [estornos em reais, devoluções]
    {BRL}
  - name: Pagamentos
    expr: COUNT(1) FILTER (WHERE tipo_movimento = 'PAGAMENTO')
    comment: "Quantidade de pagamentos."
    synonyms: [quantidade de pagamentos]
  - name: Estornos
    expr: COUNT(1) FILTER (WHERE tipo_movimento = 'ESTORNO')
    comment: "Quantidade de estornos."
    synonyms: [quantidade de estornos]
  - name: Taxa de estorno
    expr: "MEASURE(`Valor estornado`) / MEASURE(`Valor pago`)"
    comment: "Valor estornado dividido pelo valor pago."
    synonyms: [percentual estornado]
    {PCT}
  - name: Ticket médio do pagamento
    expr: "MEASURE(`Valor pago`) / MEASURE(`Pagamentos`)"
    comment: "Valor pago dividido pela quantidade de pagamentos."
    synonyms: [pagamento médio]
    {BRL}
  - name: Contratos que pagaram
    expr: COUNT(DISTINCT contrato_sk) FILTER (WHERE tipo_movimento = 'PAGAMENTO')
    comment: "Contratos distintos com pelo menos um pagamento no período."
    synonyms: [contratos pagantes]
"""),
    ("mv_qualidade", f"""
version: 1.1
source: {S}.qualidade_regra_dia
comment: "Qualidade do dado do piloto por regra, base e dia do dado, na última execução do DQX como código. Uma checagem é uma linha avaliada por uma regra."
dimensions:
  - name: Dia do dado
    expr: dia
    comment: "Dia do dado avaliado (coluna de data da base), não o dia da execução."
    synonyms: [data, dia]
  - name: Mês do dado
    expr: "CAST(DATE_TRUNC('MONTH', dia) AS DATE)"
    comment: "Primeiro dia do mês do dado."
    synonyms: [mês]
  - name: Base
    expr: base
    comment: "Base de origem avaliada (apelido origem_a a origem_d)."
    synonyms: [origem, tabela de origem]
  - name: Regra
    expr: regra
    comment: "Nome estável da regra do catálogo do piloto."
    synonyms: [checagem, validação]
  - name: Tipo da regra
    expr: tipo
    comment: "erro (barra a linha) ou aviso (a linha entra marcada)."
    synonyms: [criticidade, severidade]
  - name: Dimensão de qualidade
    expr: dimensao
    comment: "completude, validade, consistencia, unicidade ou tempestividade."
    synonyms: [dimensão]
  - name: Dono da regra
    expr: dono
    comment: "Área dona da regra, que aprova versões e responde pela triagem."
    synonyms: [responsável, dono]
measures:
  - name: Checagens avaliadas
    expr: SUM(avaliadas)
    comment: "Linhas avaliadas somadas em todas as regras (uma linha conta uma vez por regra)."
    synonyms: [avaliações, checagens]
  - name: Reprovações
    expr: SUM(reprovadas)
    comment: "Linhas reprovadas somadas em todas as regras."
    synonyms: [falhas, reprovadas]
  - name: Taxa de reprovação
    expr: "MEASURE(`Reprovações`) / MEASURE(`Checagens avaliadas`)"
    comment: "Reprovações divididas pelas checagens avaliadas."
    synonyms: [percentual reprovado, taxa de falha]
    {PCT}
  - name: Percentual que atende
    expr: "1 - MEASURE(`Reprovações`) / MEASURE(`Checagens avaliadas`)"
    comment: "1 menos a taxa de reprovação: quanto do dado atende as regras."
    synonyms: [conformidade, qualidade do dado]
    {PCT}
  - name: Reprovações de erro
    expr: SUM(reprovadas) FILTER (WHERE tipo = 'erro')
    comment: "Reprovações das regras de erro (as linhas vão para a quarentena)."
    synonyms: [erros, barradas]
  - name: Reprovações de aviso
    expr: SUM(reprovadas) FILTER (WHERE tipo = 'aviso')
    comment: "Reprovações das regras de aviso (as linhas entram marcadas)."
    synonyms: [avisos]
  - name: Regras com reprovação
    expr: COUNT(DISTINCT regra) FILTER (WHERE reprovadas > 0)
    comment: "Regras distintas com pelo menos uma linha reprovada."
    synonyms: [regras que falham]
"""),
]

# (nome, consulta na metric view, SQL de referência na gold): as duas devem dar o mesmo resultado, linha a linha
_G = f"{C}.gold"
_ULT = f"(SELECT max(data_base) FROM {_G}.fact_posicao_parcela)"
CONFERENCIAS = [
    ("carteira: saldo, parcelas e clientes na foto mais recente, por produto",
     f"SELECT `Produto` AS k, MEASURE(`Saldo devedor`) AS a, MEASURE(`Parcelas em aberto`) AS b, MEASURE(`Clientes com parcela em aberto`) AS c "
     f"FROM {S}.mv_carteira_em_aberto WHERE `Foto mais recente` GROUP BY ALL",
     f"SELECT coalesce(k.produto, 'NAO_IDENTIFICADO') AS k, sum(f.valor_saldo_devedor) AS a, count(1) AS b, count(DISTINCT f.cliente_sk) AS c "
     f"FROM {_G}.fact_posicao_parcela f LEFT JOIN {_G}.dim_contrato k ON k.contrato_sk = f.contrato_sk "
     f"WHERE f.data_base = {_ULT} GROUP BY 1"),
    ("carteira: abertura, fechamento e variação do mês, no total (L86)",
     f"SELECT `Mês da foto` AS k, MEASURE(`Saldo de abertura do mês`) AS a, MEASURE(`Saldo de fechamento do mês`) AS b, "
     f"MEASURE(`Variação do saldo no mês`) AS c FROM {S}.mv_carteira_em_aberto GROUP BY ALL",
     f"WITH m AS (SELECT date_trunc('MONTH', data_base) AS mes, min(data_base) AS p, max(data_base) AS u FROM {_G}.fact_posicao_parcela GROUP BY 1) "
     f"SELECT CAST(m.mes AS DATE) AS k, sum(f.valor_saldo_devedor) FILTER (WHERE f.data_base = m.p) AS a, "
     f"sum(f.valor_saldo_devedor) FILTER (WHERE f.data_base = m.u) AS b, "
     f"sum(f.valor_saldo_devedor) FILTER (WHERE f.data_base = m.u) - sum(f.valor_saldo_devedor) FILTER (WHERE f.data_base = m.p) AS c "
     f"FROM {_G}.fact_posicao_parcela f JOIN m ON m.mes = date_trunc('MONTH', f.data_base) GROUP BY 1"),
    ("carteira: abertura do mês por produto e canal soma o total (L86)",
     f"SELECT 'total' AS k, sum(a) AS a, sum(b) AS b, 0 AS c FROM (SELECT `Produto`, `Canal de venda`, MEASURE(`Saldo de abertura do mês`) AS a, "
     f"MEASURE(`Saldo de fechamento do mês`) AS b FROM {S}.mv_carteira_em_aberto GROUP BY ALL)",
     f"SELECT 'total' AS k, sum(valor_saldo_devedor) FILTER (WHERE data_base = (SELECT min(data_base) FROM {_G}.fact_posicao_parcela)) AS a, "
     f"sum(valor_saldo_devedor) FILTER (WHERE data_base = {_ULT}) AS b, 0 AS c FROM {_G}.fact_posicao_parcela"),
    ("atraso: saldo em atraso, acima de 90 e contratos, por dia",
     f"SELECT `Data da foto` AS k, MEASURE(`Saldo em atraso`) AS a, MEASURE(`Saldo acima de 90 dias`) AS b, MEASURE(`Contratos em atraso`) AS c "
     f"FROM {S}.mv_atraso GROUP BY ALL",
     f"SELECT data_base AS k, sum(valor_saldo_devedor) FILTER (WHERE dias_atraso > 0) AS a, "
     f"sum(valor_saldo_devedor) FILTER (WHERE dias_atraso > 90) AS b, count(DISTINCT contrato_sk) FILTER (WHERE dias_atraso > 0) AS c "
     f"FROM {_G}.fact_posicao_parcela GROUP BY 1"),
    ("atraso: percentuais e parcelas em atraso na foto mais recente, no total",
     f"SELECT 'total' AS k, MEASURE(`Percentual do saldo acima de 90 dias`) AS a, MEASURE(`Percentual do saldo em atraso`) AS b, "
     f"MEASURE(`Parcelas em atraso`) AS c FROM {S}.mv_atraso WHERE `Foto mais recente`",
     f"SELECT 'total' AS k, sum(valor_saldo_devedor) FILTER (WHERE dias_atraso > 90) / sum(valor_saldo_devedor) AS a, "
     f"sum(valor_saldo_devedor) FILTER (WHERE dias_atraso > 0) / sum(valor_saldo_devedor) AS b, count(1) FILTER (WHERE dias_atraso > 0) AS c "
     f"FROM {_G}.fact_posicao_parcela WHERE data_base = {_ULT}"),
    ("recebimentos: líquido, pago e estornado, por mês",
     f"SELECT `Mês do pagamento` AS k, MEASURE(`Recebimento líquido`) AS a, MEASURE(`Valor pago`) AS b, MEASURE(`Valor estornado`) AS c "
     f"FROM {S}.mv_recebimentos GROUP BY ALL",
     f"SELECT CAST(date_trunc('MONTH', data_pagamento) AS DATE) AS k, sum(valor_pago) AS a, "
     f"sum(valor_pago) FILTER (WHERE tipo_movimento = 'PAGAMENTO') AS b, -sum(valor_pago) FILTER (WHERE tipo_movimento = 'ESTORNO') AS c "
     f"FROM {_G}.fact_pagamento GROUP BY 1"),
    ("recebimentos: pagamentos, estornos e contratos que pagaram, no total",
     f"SELECT 'total' AS k, MEASURE(`Pagamentos`) AS a, MEASURE(`Estornos`) AS b, MEASURE(`Contratos que pagaram`) AS c FROM {S}.mv_recebimentos",
     f"SELECT 'total' AS k, count(1) FILTER (WHERE tipo_movimento = 'PAGAMENTO') AS a, count(1) FILTER (WHERE tipo_movimento = 'ESTORNO') AS b, "
     f"count(DISTINCT contrato_sk) FILTER (WHERE tipo_movimento = 'PAGAMENTO') AS c FROM {_G}.fact_pagamento"),
    ("qualidade: checagens, reprovações e regras com falha, por base",
     f"SELECT `Base` AS k, MEASURE(`Checagens avaliadas`) AS a, MEASURE(`Reprovações`) AS b, MEASURE(`Regras com reprovação`) AS c "
     f"FROM {S}.mv_qualidade GROUP BY ALL",
     f"WITH u AS (SELECT max_by(execucao_id, executado_em) AS id FROM {C}.dq.dqx_falhas_dia) "
     f"SELECT base AS k, sum(avaliadas) AS a, sum(reprovadas) AS b, count(DISTINCT regra) FILTER (WHERE reprovadas > 0) AS c "
     f"FROM {C}.dq.dqx_falhas_dia JOIN u ON execucao_id = u.id GROUP BY 1"),
    ("qualidade: reprovações por regra batem com as métricas do DQX (dq_metricas_regras)",
     f"SELECT `Regra` AS k, MEASURE(`Reprovações`) AS a, MEASURE(`Checagens avaliadas`) AS b, 0 AS c FROM {S}.mv_qualidade GROUP BY ALL",
     f"WITH u AS (SELECT max_by(execucao_id, executado_em) AS id FROM {C}.dq.dq_metricas_regras) "
     f"SELECT regra AS k, sum(reprovadas) AS a, sum(linhas_avaliadas) AS b, 0 AS c FROM {C}.dq.dq_metricas_regras JOIN u ON execucao_id = u.id GROUP BY 1"),
]

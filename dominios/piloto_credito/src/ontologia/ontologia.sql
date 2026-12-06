-- GERADO por governanca/gerar_ontologia_sql.py --dominio piloto_credito: não edite, mude dominios/piloto_credito/ontologia_sql.py e gere de novo.
-- {catalogo_piloto} é apelido (R10): o nome real entra só na execução.

CREATE SCHEMA IF NOT EXISTS {catalogo_piloto}.ontologia COMMENT 'Crédito (piloto): camada de ontologia, com entidades de negócio, relações e glossário. Sem identificadores pessoais.';

CREATE OR REPLACE VIEW {catalogo_piloto}.ontologia.cliente (
  cliente_sk COMMENT 'Chave da versão do cliente (-1 = não identificado). É a única ligação com fatos e contratos.',
  uf COMMENT 'UF do cliente.',
  segmento COMMENT 'Segmento do cliente.',
  faixa_etaria COMMENT 'Faixa etária na data de hoje (a data de nascimento não sai da gold).',
  faixa_renda COMMENT 'Faixa da renda mensal declarada, em BRL (a renda não sai da gold).',
  data_cadastro COMMENT 'Data do cadastro.',
  vigente_de COMMENT 'Início da vigência da versão.',
  vigente_ate COMMENT 'Fim da vigência (9999-12-31 na versão atual).',
  atual COMMENT 'Verdadeiro na versão atual do cliente.'
)
COMMENT 'Entidade Cliente (tomador de crédito), sem identificadores pessoais: ligue por cliente_sk. Uma linha por versão do cadastro (SCD2); atual = verdadeiro é a versão de hoje.'
AS
SELECT cliente_sk, uf, segmento,
       CASE WHEN data_nascimento IS NULL THEN 'NAO_INFORMADA'
            WHEN floor(months_between(current_date(), data_nascimento) / 12) < 25 THEN '1_ATE_24'
            WHEN floor(months_between(current_date(), data_nascimento) / 12) < 35 THEN '2_25_A_34'
            WHEN floor(months_between(current_date(), data_nascimento) / 12) < 45 THEN '3_35_A_44'
            WHEN floor(months_between(current_date(), data_nascimento) / 12) < 60 THEN '4_45_A_59'
            ELSE '5_60_OU_MAIS' END AS faixa_etaria,
       CASE WHEN renda_mensal IS NULL THEN 'NAO_INFORMADA' WHEN renda_mensal < 3000 THEN '1_ATE_3_MIL'
            WHEN renda_mensal < 10000 THEN '2_3_A_10_MIL' ELSE '3_ACIMA_DE_10_MIL' END AS faixa_renda,
       data_cadastro, vigente_de, vigente_ate, atual
FROM {catalogo_piloto}.gold.dim_cliente;

CREATE OR REPLACE VIEW {catalogo_piloto}.ontologia.contrato (
  contrato_sk COMMENT 'Chave do contrato (-1 = não identificado).',
  contrato_id COMMENT 'Identificador do contrato na origem.',
  cliente_sk COMMENT 'Versão atual do cliente do contrato (-1 = cliente fora do cadastro, aviso contrato_sem_cliente).',
  produto COMMENT 'Produto de crédito.',
  canal COMMENT 'Canal de venda.',
  data_contratacao COMMENT 'Data da contratação.',
  valor_contratado COMMENT 'Valor contratado, em BRL.',
  taxa_mensal COMMENT 'Taxa de juros ao mês.',
  prazo_meses COMMENT 'Prazo em meses.',
  valor_parcela COMMENT 'Valor da parcela, em BRL.'
)
COMMENT 'Entidade Contrato de crédito: produto, canal, valor, taxa, prazo e parcela. O cliente vem pela versão atual (cliente_sk), sem a chave natural.'
AS
SELECT k.contrato_sk, k.contrato_id, coalesce(c.cliente_sk, -1) AS cliente_sk, k.produto, k.canal,
       k.data_contratacao, k.valor_contratado, k.taxa_mensal, k.prazo_meses, k.valor_parcela
FROM {catalogo_piloto}.gold.dim_contrato k
LEFT JOIN {catalogo_piloto}.gold.dim_cliente c ON c.cliente_id = k.cliente_id AND c.atual AND c.cliente_sk <> -1;

CREATE OR REPLACE VIEW {catalogo_piloto}.ontologia.posicao_parcela (
  data_base COMMENT 'Dia da foto.',
  foto_mais_recente COMMENT 'Verdadeiro na foto mais recente disponível.',
  fim_de_mes COMMENT 'Verdadeiro se o dia da foto é o último dia do mês.',
  primeira_foto_mes COMMENT 'Verdadeiro na primeira foto do mês, na carteira inteira (L86: abertura no total).',
  ultima_foto_mes COMMENT 'Verdadeiro na última foto do mês, na carteira inteira (no mês corrente, a mais recente).',
  contrato_sk COMMENT 'Contrato (-1 = contrato inexistente, aviso contrato_inexistente).',
  cliente_sk COMMENT 'Versão do cliente vigente no dia da foto (-1 = não identificado).',
  contrato_id COMMENT 'Contrato na origem (dimensão degenerada).',
  numero_parcela COMMENT 'Parcela em aberto.',
  data_vencimento COMMENT 'Vencimento da parcela.',
  status COMMENT 'EM_DIA, ATRASADO ou RENEGOCIADO.',
  dias_atraso COMMENT 'Dias de atraso no dia da foto.',
  faixa_atraso COMMENT 'Faixa de atraso no dia da foto: em dia, 1 a 30, 31 a 60, 61 a 90 ou acima de 90 dias.',
  produto COMMENT 'Produto de crédito do contrato.',
  canal COMMENT 'Canal de venda do contrato.',
  valor_principal COMMENT 'Principal em aberto, em BRL (semiaditivo).',
  valor_juros COMMENT 'Juros, em BRL (semiaditivo).',
  valor_multa COMMENT 'Multa, em BRL (semiaditivo).',
  valor_saldo_devedor COMMENT 'Saldo devedor, em BRL: semiaditivo, vale o último dia do contexto.'
)
COMMENT 'Posição diária das parcelas em aberto, com rótulos legíveis. SALDO É SEMIADITIVO: some só dentro de um mesmo dia; num período, vale o último dia.'
AS
SELECT f.data_base, f.data_sk = (SELECT max(data_sk) FROM {catalogo_piloto}.gold.fact_posicao_parcela) AS foto_mais_recente,
       coalesce(d.fim_de_mes, false) AS fim_de_mes,
       f.data_base = m.primeira AS primeira_foto_mes, f.data_base = m.ultima AS ultima_foto_mes, f.contrato_sk, f.cliente_sk, f.contrato_id, f.numero_parcela,
       f.data_vencimento, f.status, f.dias_atraso,
       CASE WHEN f.dias_atraso <= 0 THEN '0_EM_DIA' WHEN f.dias_atraso <= 30 THEN '1_01_A_30' WHEN f.dias_atraso <= 60 THEN '2_31_A_60'
            WHEN f.dias_atraso <= 90 THEN '3_61_A_90' ELSE '4_ACIMA_DE_90' END AS faixa_atraso,
       coalesce(k.produto, 'NAO_IDENTIFICADO') AS produto, coalesce(k.canal, 'NAO_IDENTIFICADO') AS canal,
       f.valor_principal, f.valor_juros, f.valor_multa, f.valor_saldo_devedor
FROM {catalogo_piloto}.gold.fact_posicao_parcela f
LEFT JOIN {catalogo_piloto}.gold.dim_data d ON d.data_sk = f.data_sk
LEFT JOIN {catalogo_piloto}.gold.dim_contrato k ON k.contrato_sk = f.contrato_sk
JOIN (SELECT date_trunc('MONTH', data_base) AS mes, min(data_base) AS primeira, max(data_base) AS ultima
      FROM {catalogo_piloto}.gold.fact_posicao_parcela GROUP BY 1) m ON m.mes = date_trunc('MONTH', f.data_base);

CREATE OR REPLACE VIEW {catalogo_piloto}.ontologia.pagamento (
  pagamento_id COMMENT 'Identificador do pagamento.',
  data_pagamento COMMENT 'Data do pagamento.',
  contrato_sk COMMENT 'Contrato (-1 = contrato fora da dimensão).',
  cliente_sk COMMENT 'Versão do cliente vigente na data do pagamento (-1 = não identificado).',
  contrato_id COMMENT 'Contrato na origem (dimensão degenerada).',
  numero_parcela COMMENT 'Parcela paga.',
  tipo_movimento COMMENT 'PAGAMENTO ou ESTORNO.',
  forma_pagamento COMMENT 'Forma de pagamento; nula no estorno.',
  produto COMMENT 'Produto de crédito do contrato.',
  canal COMMENT 'Canal de venda do contrato.',
  valor_pago COMMENT 'Valor pago, em BRL (negativo no estorno).'
)
COMMENT 'Entidade Pagamento: pagamentos (positivos) e estornos (negativos) de cada parcela. Recebimento líquido = soma de valor_pago (aditivo).'
AS
SELECT p.pagamento_id, p.data_pagamento, p.contrato_sk, p.cliente_sk, p.contrato_id, p.numero_parcela,
       p.tipo_movimento, p.forma_pagamento, coalesce(k.produto, 'NAO_IDENTIFICADO') AS produto,
       coalesce(k.canal, 'NAO_IDENTIFICADO') AS canal, p.valor_pago
FROM {catalogo_piloto}.gold.fact_pagamento p
LEFT JOIN {catalogo_piloto}.gold.dim_contrato k ON k.contrato_sk = p.contrato_sk;

CREATE OR REPLACE VIEW {catalogo_piloto}.ontologia.regra_qualidade (
  base COMMENT 'Base de origem que a regra julga (apelido).',
  regra_id COMMENT 'Nome estável da regra.',
  versao COMMENT 'Versão da regra.',
  titulo COMMENT 'A regra em linguagem de negócio.',
  tipo COMMENT 'erro (barra a linha) ou aviso (a linha entra marcada).',
  area COMMENT 'Área de negócio da regra.',
  dimensao COMMENT 'Dimensão de qualidade.',
  dono COMMENT 'Área dona da regra.',
  status COMMENT 'proposta, aprovada ou recusada.',
  vigente_de COMMENT 'Primeiro dia do dado em que a versão vale.',
  vigente_ate COMMENT 'Dia do dado em que deixa de valer.',
  limite_taxa COMMENT 'Taxa de reprovação que o negócio aceita sem abrir ação.'
)
COMMENT 'Entidade Regra de qualidade: as versões do catálogo do piloto, com vigência pela data do dado (P41).'
AS
SELECT base, regra_id, versao, titulo, tipo, area, dimensao, dono, status, vigente_de, vigente_ate, limite_taxa
FROM {catalogo_piloto}.regras.catalogo_regras;

CREATE OR REPLACE VIEW {catalogo_piloto}.ontologia.qualidade_regra_dia (
  execucao_id COMMENT 'Execução do DQX (a última).',
  executado_em COMMENT 'Quando a execução rodou.',
  base COMMENT 'Base de origem (apelido).',
  dia COMMENT 'Dia do dado (coluna de data da base).',
  regra COMMENT 'Nome estável da regra.',
  tipo COMMENT 'erro (barra a linha) ou aviso (a linha entra marcada).',
  dimensao COMMENT 'Dimensão de qualidade da regra.',
  dono COMMENT 'Área dona da regra.',
  area COMMENT 'Área de negócio da regra.',
  avaliadas COMMENT 'Linhas que a regra avaliou nesse dia.',
  reprovadas COMMENT 'Linhas que a regra reprovou nesse dia.'
)
COMMENT 'Qualidade por regra e dia do dado, na última execução do DQX como código: checagens avaliadas e reprovadas, com tipo, dimensão e dono da regra. Base da metric view de qualidade.'
AS
SELECT f.execucao_id, f.executado_em, f.base, f.dia, f.regra, r.tipo, r.dimensao, r.dono, r.area, f.avaliadas, f.reprovadas
FROM {catalogo_piloto}.dq.dqx_falhas_dia f
JOIN (SELECT max_by(execucao_id, executado_em) AS id FROM {catalogo_piloto}.dq.dqx_falhas_dia) u ON f.execucao_id = u.id
LEFT JOIN (SELECT regra_id, max(tipo) AS tipo, max(dimensao) AS dimensao, max(dono) AS dono, max(area) AS area
           FROM {catalogo_piloto}.regras.catalogo_regras GROUP BY regra_id) r ON r.regra_id = f.regra;

CREATE OR REPLACE VIEW {catalogo_piloto}.ontologia.linha_barrada (
  origem COMMENT 'Base de origem (apelido).',
  regras COMMENT 'Regras de erro que a linha reprovou.',
  data_ref COMMENT 'Data de referência da linha.',
  chave COMMENT 'Chave natural da linha, como texto.',
  processado_em COMMENT 'Quando a barreira rodou.'
)
COMMENT 'Entidade Linha barrada: cada linha de origem que uma regra de erro mandou para a quarentena, sem o conteúdo da linha (o JSON da quarentena tem dado pessoal e fica fora da ontologia).'
AS
SELECT origem, regras, data_ref, chave, processado_em
FROM {catalogo_piloto}.dq.quarentena;

CREATE OR REPLACE TABLE {catalogo_piloto}.ontologia.entidades (entidade STRING COMMENT 'Nome da entidade de negócio', objeto STRING COMMENT 'View da entidade na ontologia', chave STRING COMMENT 'Chave da entidade', descricao STRING COMMENT 'Definição curta', origem STRING COMMENT 'Tabela de origem') COMMENT 'Catálogo das entidades da ontologia do Crédito (piloto).';

INSERT INTO {catalogo_piloto}.ontologia.entidades VALUES ('Cliente', '{catalogo_piloto}.ontologia.cliente', 'cliente_sk', 'Tomador de crédito (sem identificadores pessoais).', '{catalogo_piloto}.gold.dim_cliente'), ('Contrato', '{catalogo_piloto}.ontologia.contrato', 'contrato_sk', 'Operação de crédito do cliente.', '{catalogo_piloto}.gold.dim_contrato'), ('Posição da parcela', '{catalogo_piloto}.ontologia.posicao_parcela', 'data_base, contrato_sk', 'Foto diária das parcelas em aberto.', '{catalogo_piloto}.gold.fact_posicao_parcela'), ('Pagamento', '{catalogo_piloto}.ontologia.pagamento', 'pagamento_id', 'Pagamento ou estorno de uma parcela.', '{catalogo_piloto}.gold.fact_pagamento'), ('Regra de qualidade', '{catalogo_piloto}.ontologia.regra_qualidade', 'regra_id, versao', 'Versão de uma regra do catálogo do piloto.', '{catalogo_piloto}.regras.catalogo_regras'), ('Qualidade por regra e dia', '{catalogo_piloto}.ontologia.qualidade_regra_dia', 'base, regra, dia', 'Checagens do DQX na última execução.', '{catalogo_piloto}.dq.dqx_falhas_dia'), ('Linha barrada', '{catalogo_piloto}.ontologia.linha_barrada', 'origem, chave', 'Linha de origem reprovada por regra de erro.', '{catalogo_piloto}.dq.quarentena');

CREATE OR REPLACE TABLE {catalogo_piloto}.ontologia.relacoes (sujeito STRING COMMENT 'Entidade de origem', predicado STRING COMMENT 'Nome da relação entre as duas entidades (predicado)', objeto STRING COMMENT 'Entidade de destino', cardinalidade STRING COMMENT 'Cardinalidade da relação (1:N, N:1, N:N)', chave STRING COMMENT 'Chave da ligação', descricao STRING COMMENT 'Explicação da relação em linguagem de negócio') COMMENT 'Relações entre as entidades do Crédito (piloto) (triplas sujeito-predicado-objeto).';

INSERT INTO {catalogo_piloto}.ontologia.relacoes VALUES ('Cliente', 'possui', 'Contrato', '1:N', 'cliente_sk', 'Um cliente pode ter vários contratos; contrato sem cliente liga ao -1.'), ('Contrato', 'tem', 'Posição da parcela', '1:N', 'contrato_sk', 'Uma linha por dia enquanto houver parcela em aberto.'), ('Contrato', 'recebe', 'Pagamento', '1:N', 'contrato_sk', 'Pagamentos e estornos das parcelas do contrato.'), ('Cliente', 'aparece na', 'Posição da parcela', '1:N', 'cliente_sk', 'Versão do cliente vigente no dia da foto.'), ('Regra de qualidade', 'barra', 'Linha barrada', 'N:N', 'regra_id em regras', 'Só as regras de erro barram linhas.');

CREATE OR REPLACE TABLE {catalogo_piloto}.ontologia.glossario (termo STRING COMMENT 'Termo de negócio (título da Page)', subdominio STRING COMMENT 'Subdomínio do Discover', definicao STRING COMMENT 'Definição curta', sinonimos ARRAY<STRING> COMMENT 'Sinônimos usados pelas pessoas') COMMENT 'Glossário do Crédito (piloto): mesmo conteúdo das Pages do Discover.';

INSERT INTO {catalogo_piloto}.ontologia.glossario VALUES ('Saldo devedor (piloto)', 'Posição e recebimentos', 'Quanto o cliente ainda deve numa parcela em aberto, na data da foto: principal + juros + multa.', array('saldo devedor', 'saldo em aberto', 'carteira em aberto', 'exposição', 'outstanding balance')), ('Dias de atraso (piloto)', 'Posição e recebimentos', 'Quantos dias a parcela em aberto está vencida na data da foto; zero para a parcela em dia.', array('atraso', 'aging', 'dias em atraso', 'inadimplência', 'days past due')), ('Pagamento e estorno (piloto)', 'Posição e recebimentos', 'Movimento de dinheiro numa parcela: pagamento (positivo) ou estorno (negativo).', array('pagamento', 'recebimento', 'baixa', 'estorno', 'devolução', 'payment', 'chargeback')), ('Contrato de crédito (piloto)', 'Clientes e contratos', 'Operação de crédito de um cliente: produto, canal, valor contratado, taxa, prazo e parcela.', array('contrato', 'operação', 'empréstimo', 'financiamento', 'loan')), ('Cliente (piloto)', 'Clientes e contratos', 'Pessoa que tem contratos de crédito; o histórico do cadastro fica em versões (SCD2).', array('cliente', 'tomador', 'devedor', 'customer', 'borrower')), ('Regra de qualidade (piloto)', 'Qualidade de dados', 'Condição que uma linha da origem precisa cumprir; erro barra a linha, aviso deixa entrar marcado.', array('regra', 'checagem', 'validação', 'quarentena', 'barreira', 'data quality rule'));

CREATE OR REPLACE VIEW {catalogo_piloto}.ontologia.mv_carteira_em_aberto
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
source: {catalogo_piloto}.ontologia.posicao_parcela
comment: "Carteira de crédito em aberto por dia (foto diária). O saldo devedor é SEMIADITIVO: filtre UMA data (ou a foto mais recente) ou agrupe por data; nunca some saldos de dias diferentes."
dimensions:
  - name: Data da foto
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
    synonyms: [canal]
measures:
  - name: Saldo devedor
    expr: SUM(valor_saldo_devedor)
    comment: "Principal + juros + multa das parcelas em aberto. Semiaditivo: use com uma data."
    synonyms: [saldo em aberto, carteira em aberto, exposição, saldo]
    format:
      type: currency
      currency_code: BRL
      decimal_places:
        type: exact
        places: 2
  - name: Principal em aberto
    expr: SUM(valor_principal)
    comment: "Principal das parcelas em aberto. Semiaditivo: use com uma data."
    synonyms: [principal]
    format:
      type: currency
      currency_code: BRL
      decimal_places:
        type: exact
        places: 2
  - name: Juros e multa em aberto
    expr: SUM(valor_juros + valor_multa)
    comment: "Juros e multa das parcelas em aberto. Semiaditivo: use com uma data."
    synonyms: [encargos, acréscimos]
    format:
      type: currency
      currency_code: BRL
      decimal_places:
        type: exact
        places: 2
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
    format:
      type: currency
      currency_code: BRL
      decimal_places:
        type: exact
        places: 2
  - name: Saldo da foto mais recente
    expr: SUM(valor_saldo_devedor) FILTER (WHERE foto_mais_recente)
    comment: "Saldo devedor na última foto disponível, mesmo sem filtro de data."
    synonyms: [saldo hoje, saldo atual]
    format:
      type: currency
      currency_code: BRL
      decimal_places:
        type: exact
        places: 2
  - name: Saldo de abertura do mês
    expr: SUM(valor_saldo_devedor) FILTER (WHERE primeira_foto_mes)
    comment: "Saldo na primeira foto do mês, marcada na carteira inteira (L86): grupo que surge depois começa em zero. Use agrupado por Mês da foto."
    synonyms: [saldo inicial, saldo de abertura, início do mês]
    format:
      type: currency
      currency_code: BRL
      decimal_places:
        type: exact
        places: 2
  - name: Saldo de fechamento do mês
    expr: SUM(valor_saldo_devedor) FILTER (WHERE ultima_foto_mes)
    comment: "Saldo na última foto do mês, marcada na carteira inteira; no mês corrente, a foto mais recente. Use agrupado por Mês da foto."
    synonyms: [saldo final, saldo de fechamento, fim do mês]
    format:
      type: currency
      currency_code: BRL
      decimal_places:
        type: exact
        places: 2
  - name: Variação do saldo no mês
    expr: "MEASURE(`Saldo de fechamento do mês`) - MEASURE(`Saldo de abertura do mês`)"
    comment: "Fechamento menos abertura do mês, os dois no total da carteira (L86). Use agrupado por Mês da foto."
    synonyms: [crescimento da carteira no mês, variação mensal]
    format:
      type: currency
      currency_code: BRL
      decimal_places:
        type: exact
        places: 2
$$;

CREATE OR REPLACE VIEW {catalogo_piloto}.ontologia.mv_atraso
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
source: {catalogo_piloto}.ontologia.posicao_parcela
comment: "Atraso da carteira de crédito por dia: saldo e parcelas em atraso, por faixa. Semiaditivo: use com uma data ou agrupe por data."
dimensions:
  - name: Data da foto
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
    synonyms: [canal]
measures:
  - name: Saldo em atraso
    expr: SUM(valor_saldo_devedor) FILTER (WHERE dias_atraso > 0)
    comment: "Saldo devedor das parcelas com pelo menos 1 dia de atraso. Semiaditivo: use com uma data."
    synonyms: [saldo vencido, inadimplência em reais, atraso em reais]
    format:
      type: currency
      currency_code: BRL
      decimal_places:
        type: exact
        places: 2
  - name: Percentual do saldo em atraso
    expr: "SUM(valor_saldo_devedor) FILTER (WHERE dias_atraso > 0) / SUM(valor_saldo_devedor)"
    comment: "Saldo em atraso dividido pelo saldo devedor total."
    synonyms: [taxa de inadimplência, percentual vencido]
    format:
      type: percentage
      decimal_places:
        type: max
        places: 2
  - name: Saldo acima de 90 dias
    expr: SUM(valor_saldo_devedor) FILTER (WHERE dias_atraso > 90)
    comment: "Saldo das parcelas com mais de 90 dias de atraso. Semiaditivo: use com uma data."
    synonyms: [atraso longo, saldo crítico, over 90]
    format:
      type: currency
      currency_code: BRL
      decimal_places:
        type: exact
        places: 2
  - name: Percentual do saldo acima de 90 dias
    expr: "SUM(valor_saldo_devedor) FILTER (WHERE dias_atraso > 90) / SUM(valor_saldo_devedor)"
    comment: "Saldo acima de 90 dias dividido pelo saldo devedor total: indicador de risco da carteira."
    synonyms: [over 90, NPL 90]
    format:
      type: percentage
      decimal_places:
        type: max
        places: 2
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
$$;

CREATE OR REPLACE VIEW {catalogo_piloto}.ontologia.mv_recebimentos
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
source: {catalogo_piloto}.ontologia.pagamento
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
    format:
      type: currency
      currency_code: BRL
      decimal_places:
        type: exact
        places: 2
  - name: Valor pago
    expr: SUM(valor_pago) FILTER (WHERE tipo_movimento = 'PAGAMENTO')
    comment: "Soma dos pagamentos, sem descontar os estornos."
    synonyms: [recebimento bruto, pagamentos em reais]
    format:
      type: currency
      currency_code: BRL
      decimal_places:
        type: exact
        places: 2
  - name: Valor estornado
    expr: -SUM(valor_pago) FILTER (WHERE tipo_movimento = 'ESTORNO')
    comment: "Soma dos estornos, em valor positivo."
    synonyms: [estornos em reais, devoluções]
    format:
      type: currency
      currency_code: BRL
      decimal_places:
        type: exact
        places: 2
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
    format:
      type: percentage
      decimal_places:
        type: max
        places: 2
  - name: Ticket médio do pagamento
    expr: "MEASURE(`Valor pago`) / MEASURE(`Pagamentos`)"
    comment: "Valor pago dividido pela quantidade de pagamentos."
    synonyms: [pagamento médio]
    format:
      type: currency
      currency_code: BRL
      decimal_places:
        type: exact
        places: 2
  - name: Contratos que pagaram
    expr: COUNT(DISTINCT contrato_sk) FILTER (WHERE tipo_movimento = 'PAGAMENTO')
    comment: "Contratos distintos com pelo menos um pagamento no período."
    synonyms: [contratos pagantes]
$$;

CREATE OR REPLACE VIEW {catalogo_piloto}.ontologia.mv_qualidade
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
source: {catalogo_piloto}.ontologia.qualidade_regra_dia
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
    format:
      type: percentage
      decimal_places:
        type: max
        places: 2
  - name: Percentual que atende
    expr: "1 - MEASURE(`Reprovações`) / MEASURE(`Checagens avaliadas`)"
    comment: "1 menos a taxa de reprovação: quanto do dado atende as regras."
    synonyms: [conformidade, qualidade do dado]
    format:
      type: percentage
      decimal_places:
        type: max
        places: 2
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
$$;

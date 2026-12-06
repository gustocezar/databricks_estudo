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
       coalesce(d.fim_de_mes, false) AS fim_de_mes, f.contrato_sk, f.cliente_sk, f.contrato_id, f.numero_parcela,
       f.data_vencimento, f.status, f.dias_atraso,
       CASE WHEN f.dias_atraso <= 0 THEN '0_EM_DIA' WHEN f.dias_atraso <= 30 THEN '1_01_A_30' WHEN f.dias_atraso <= 60 THEN '2_31_A_60'
            WHEN f.dias_atraso <= 90 THEN '3_61_A_90' ELSE '4_ACIMA_DE_90' END AS faixa_atraso,
       coalesce(k.produto, 'NAO_IDENTIFICADO') AS produto, coalesce(k.canal, 'NAO_IDENTIFICADO') AS canal,
       f.valor_principal, f.valor_juros, f.valor_multa, f.valor_saldo_devedor
FROM {catalogo_piloto}.gold.fact_posicao_parcela f
LEFT JOIN {catalogo_piloto}.gold.dim_data d ON d.data_sk = f.data_sk
LEFT JOIN {catalogo_piloto}.gold.dim_contrato k ON k.contrato_sk = f.contrato_sk;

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

INSERT INTO {catalogo_piloto}.ontologia.entidades VALUES ('Cliente', '{catalogo_piloto}.ontologia.cliente', 'cliente_sk', 'Tomador de crédito (sem identificadores pessoais).', '{catalogo_piloto}.gold.dim_cliente'), ('Contrato', '{catalogo_piloto}.ontologia.contrato', 'contrato_sk', 'Operação de crédito do cliente.', '{catalogo_piloto}.gold.dim_contrato'), ('Posição da parcela', '{catalogo_piloto}.ontologia.posicao_parcela', 'data_base, contrato_sk', 'Foto diária das parcelas em aberto.', '{catalogo_piloto}.gold.fact_posicao_parcela'), ('Pagamento', '{catalogo_piloto}.ontologia.pagamento', 'pagamento_id', 'Pagamento ou estorno de uma parcela.', '{catalogo_piloto}.gold.fact_pagamento'), ('Regra de qualidade', '{catalogo_piloto}.ontologia.regra_qualidade', 'regra_id, versao', 'Versão de uma regra do catálogo do piloto.', '{catalogo_piloto}.regras.catalogo_regras'), ('Linha barrada', '{catalogo_piloto}.ontologia.linha_barrada', 'origem, chave', 'Linha de origem reprovada por regra de erro.', '{catalogo_piloto}.dq.quarentena');

CREATE OR REPLACE TABLE {catalogo_piloto}.ontologia.relacoes (sujeito STRING COMMENT 'Entidade de origem', predicado STRING COMMENT 'Nome da relação entre as duas entidades (predicado)', objeto STRING COMMENT 'Entidade de destino', cardinalidade STRING COMMENT 'Cardinalidade da relação (1:N, N:1, N:N)', chave STRING COMMENT 'Chave da ligação', descricao STRING COMMENT 'Explicação da relação em linguagem de negócio') COMMENT 'Relações entre as entidades do Crédito (piloto) (triplas sujeito-predicado-objeto).';

INSERT INTO {catalogo_piloto}.ontologia.relacoes VALUES ('Cliente', 'possui', 'Contrato', '1:N', 'cliente_sk', 'Um cliente pode ter vários contratos; contrato sem cliente liga ao -1.'), ('Contrato', 'tem', 'Posição da parcela', '1:N', 'contrato_sk', 'Uma linha por dia enquanto houver parcela em aberto.'), ('Contrato', 'recebe', 'Pagamento', '1:N', 'contrato_sk', 'Pagamentos e estornos das parcelas do contrato.'), ('Cliente', 'aparece na', 'Posição da parcela', '1:N', 'cliente_sk', 'Versão do cliente vigente no dia da foto.'), ('Regra de qualidade', 'barra', 'Linha barrada', 'N:N', 'regra_id em regras', 'Só as regras de erro barram linhas.');

CREATE OR REPLACE TABLE {catalogo_piloto}.ontologia.glossario (termo STRING COMMENT 'Termo de negócio (título da Page)', subdominio STRING COMMENT 'Subdomínio do Discover', definicao STRING COMMENT 'Definição curta', sinonimos ARRAY<STRING> COMMENT 'Sinônimos usados pelas pessoas') COMMENT 'Glossário do Crédito (piloto): mesmo conteúdo das Pages do Discover.';

INSERT INTO {catalogo_piloto}.ontologia.glossario VALUES ('Saldo devedor (piloto)', 'Posição e recebimentos', 'Quanto o cliente ainda deve numa parcela em aberto, na data da foto: principal + juros + multa.', array('saldo devedor', 'saldo em aberto', 'carteira em aberto', 'exposição', 'outstanding balance')), ('Dias de atraso (piloto)', 'Posição e recebimentos', 'Quantos dias a parcela em aberto está vencida na data da foto; zero para a parcela em dia.', array('atraso', 'aging', 'dias em atraso', 'inadimplência', 'days past due')), ('Pagamento e estorno (piloto)', 'Posição e recebimentos', 'Movimento de dinheiro numa parcela: pagamento (positivo) ou estorno (negativo).', array('pagamento', 'recebimento', 'baixa', 'estorno', 'devolução', 'payment', 'chargeback')), ('Contrato de crédito (piloto)', 'Clientes e contratos', 'Operação de crédito de um cliente: produto, canal, valor contratado, taxa, prazo e parcela.', array('contrato', 'operação', 'empréstimo', 'financiamento', 'loan')), ('Cliente (piloto)', 'Clientes e contratos', 'Pessoa que tem contratos de crédito; o histórico do cadastro fica em versões (SCD2).', array('cliente', 'tomador', 'devedor', 'customer', 'borrower')), ('Regra de qualidade (piloto)', 'Qualidade de dados', 'Condição que uma linha da origem precisa cumprir; erro barra a linha, aviso deixa entrar marcado.', array('regra', 'checagem', 'validação', 'quarentena', 'barreira', 'data quality rule'));

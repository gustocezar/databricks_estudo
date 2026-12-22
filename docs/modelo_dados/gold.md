# Base gold · modelo de entidade e relacionamento

> Gerado por `governanca/modelo_dados.py` a partir do Unity Catalog. Não edite: rode `python3 governanca/modelo_dados.py gerar`.
> Schemas: `pos_venda.gold` · papel: **principal**.

Star schema: a fato diária de pendências (snapshot), a fato de movimentos financeiros (pagamento e estorno, só acrescenta), o ciclo de cada pendência (snapshot acumulado), o fechamento mensal congelado e as dimensões conformadas, com PK e FK declaradas no Unity Catalog (P05, P07).

## Diagrama

Chave: `PK` (declarada no Unity Catalog ou lógica, ver a tabela abaixo) e `FK` (coluna que aponta para outra entidade).
Relacionamentos com outras bases aparecem com o nome completo da entidade (`schema__tabela`).

```mermaid
erDiagram
  gold__bridge_apolice_cobertura {
    long apolice_sk PK
    long cobertura_sk PK
    string papel_cobertura PK
    decimal capital_segurado_cobertura
    timestamp _carga_ts
  }
  gold__dim_apolice {
    long apolice_sk PK
    string numero_apolice
    string status_apolice
    date data_emissao
    date data_inicio_vigencia
    date data_fim_vigencia_atual
    string mais_17_colunas "veja a Wiki"
  }
  gold__dim_apolice_versao {
    long apolice_versao_sk PK
    long apolice_sk FK
    string numero_apolice
    string status_apolice
    date data_emissao
    date data_inicio_vigencia
    string mais_22_colunas "veja a Wiki"
  }
  gold__dim_cliente {
    long cliente_sk PK
    string cliente_id
    string cliente_nome
    string cliente_cpf
    boolean cliente_cpf_valido
    string cliente_rg
    string mais_24_colunas "veja a Wiki"
  }
  gold__dim_cliente_versao {
    long cliente_versao_sk PK
    long cliente_sk FK
    string cliente_faixa_etaria
    string cliente_sexo
    string cliente_estado_civil
    string cliente_profissao
    string mais_9_colunas "veja a Wiki"
  }
  gold__dim_cobertura {
    long cobertura_sk PK
    string cobertura_codigo
    string cobertura_nome
    string grupo_cobertura
    timestamp _carga_ts
  }
  gold__dim_corretor {
    long corretor_sk PK
    string corretor_id
    string corretor_nome
    string corretor_tipo_pessoa
    string corretor_documento
    string corretor_registro_susep
    string mais_5_colunas "veja a Wiki"
  }
  gold__dim_data {
    int data_sk PK
    date data
    int ano
    int semestre
    int trimestre
    int mes
    string mais_16_colunas "veja a Wiki"
  }
  gold__dim_faixa_atraso {
    long faixa_atraso_sk PK
    string faixa_atraso
    string descricao_faixa
    int dias_min
    int dias_max
    int ordem_faixa
    string mais_1_colunas "veja a Wiki"
  }
  gold__dim_forma_pagamento {
    long forma_pagamento_sk PK
    string forma_pagamento
    string grupo_forma_pagamento
    timestamp _carga_ts
  }
  gold__dim_motivo_pendencia {
    long motivo_pendencia_sk PK
    string motivo_pendencia
    string grupo_motivo
    timestamp _carga_ts
  }
  gold__dim_periodicidade {
    long periodicidade_sk PK
    string periodicidade_pagamento
    int meses_periodicidade
    int parcelas_por_ano
    timestamp _carga_ts
  }
  gold__dim_ponto_venda {
    long ponto_venda_sk PK
    string ponto_venda_codigo
    string ponto_venda_nome
    string ponto_venda_tipo
    string canal_venda
    string ponto_venda_cidade
    string mais_3_colunas "veja a Wiki"
  }
  gold__dim_produto {
    long produto_sk PK
    string produto_codigo
    string produto_nome
    string categoria_produto
    string ramo
    string cobertura_principal_codigo
    string mais_2_colunas "veja a Wiki"
  }
  gold__dim_status_cobranca {
    long status_cobranca_sk PK
    string status_cobranca
    string fase_cobranca
    int ordem_fase
    boolean em_aberto
    timestamp _carga_ts
  }
  gold__dq_barrados_por_motivo_dia {
    date dia PK
    string motivo_rejeicao PK,FK
    string tipo_evento PK
    long eventos
    long pendencias
    decimal valor_total
  }
  gold__dq_fato_orfas_diarias {
    int dia_sk PK,FK
    date dia
    long linhas_na_foto
    long fk_forma_pagamento_orfa
  }
  gold__dq_qualidade_diaria {
    date dia PK
    long eventos_recebidos
    long eventos_aptos
    long eventos_barrados
    decimal pct_aptos
    decimal pct_barrados
    string mais_15_colunas "veja a Wiki"
  }
  gold__fact_baixa {
    string pendencia_id PK,FK
    int data_baixa_sk FK
    int data_vencimento_sk FK
    long cliente_sk FK
    long cliente_versao_sk FK
    long apolice_sk FK
    long apolice_versao_sk FK
    long produto_sk FK
    long corretor_sk FK
    long ponto_venda_sk FK
    long periodicidade_sk FK
    long forma_pagamento_sk FK
    long motivo_pendencia_sk FK
    long faixa_atraso_sk FK
    string mais_10_colunas "veja a Wiki"
  }
  gold__fact_ciclo_pendencia {
    string pendencia_id PK,FK
    long cliente_sk FK
    long apolice_sk FK
    long produto_sk FK
    long corretor_sk FK
    long ponto_venda_sk FK
    long periodicidade_sk FK
    long forma_pagamento_sk FK
    long motivo_pendencia_sk FK
    long status_cobranca_sk FK
    int data_vencimento_sk FK
    int data_entrada_sk FK
    int data_primeira_tentativa_sk FK
    int data_cobranca_externa_sk FK
    int data_baixa_sk FK
    int data_cancelamento_sk FK
    int data_ultimo_evento_sk FK
    string mais_15_colunas "veja a Wiki"
  }
  gold__fact_fechamento_mensal {
    long fechamento_sk PK
    int data_fechamento_sk FK
    long produto_sk FK
    long faixa_atraso_sk FK
    string periodo_contabil
    int versao_fechamento
    string mais_8_colunas "veja a Wiki"
  }
  gold__fact_movimento_financeiro {
    long movimento_sk PK
    string pendencia_id FK
    int data_movimento_sk FK
    int data_registro_sk FK
    int data_vencimento_sk FK
    long cliente_sk FK
    long cliente_versao_sk FK
    long apolice_sk FK
    long apolice_versao_sk FK
    long produto_sk FK
    long corretor_sk FK
    long ponto_venda_sk FK
    long periodicidade_sk FK
    long forma_pagamento_sk FK
    long motivo_pendencia_sk FK
    long faixa_atraso_sk FK
    string mais_13_colunas "veja a Wiki"
  }
  gold__fact_pagamento_pendente_snapshot {
    int data_referencia_sk PK,FK
    string pendencia_id PK,FK
    long cliente_sk FK
    long apolice_sk FK
    long produto_sk FK
    long corretor_sk FK
    long ponto_venda_sk FK
    long periodicidade_sk FK
    long forma_pagamento_sk FK
    long status_cobranca_sk FK
    long motivo_pendencia_sk FK
    long faixa_atraso_sk FK
    int data_vencimento_sk FK
    int data_emissao_apolice_sk FK
    int data_entrada_pendencia_sk FK
    int data_ultima_tentativa_sk FK
    long apolice_versao_sk FK
    long cliente_versao_sk FK
    string mais_13_colunas "veja a Wiki"
  }
  gold__v_fechamento_diferencas {
    string periodo_contabil PK
    long produto_sk PK,FK
    long faixa_atraso_sk PK,FK
    int versao_fechamento
    timestamp congelado_em
    int qtd_pendencias_abertas_congelado
    string mais_14_colunas "veja a Wiki"
  }
  gold__v_fechamento_mensal {
    long fechamento_sk FK
    string periodo_contabil PK
    long produto_sk PK,FK
    long faixa_atraso_sk PK,FK
    int data_fechamento_sk
    int versao_fechamento
    string mais_8_colunas "veja a Wiki"
  }
  gold__fact_ciclo_pendencia }o--|| gold__dim_apolice : "apolice_sk"
  gold__fact_ciclo_pendencia }o--|| gold__dim_cliente : "cliente_sk"
  gold__fact_ciclo_pendencia }o--|| gold__dim_corretor : "corretor_sk"
  gold__fact_ciclo_pendencia }o--|| gold__dim_data : "data_baixa_sk"
  gold__fact_ciclo_pendencia }o--|| gold__dim_data : "data_cancelamento_sk"
  gold__fact_ciclo_pendencia }o--|| gold__dim_data : "data_cobranca_externa_sk"
  gold__fact_ciclo_pendencia }o--|| gold__dim_data : "data_entrada_sk"
  gold__fact_ciclo_pendencia }o--|| gold__dim_data : "data_primeira_tentativa_sk"
  gold__fact_ciclo_pendencia }o--|| gold__dim_data : "data_ultimo_evento_sk"
  gold__fact_ciclo_pendencia }o--|| gold__dim_data : "data_vencimento_sk"
  gold__fact_ciclo_pendencia }o--|| gold__dim_forma_pagamento : "forma_pagamento_sk"
  gold__fact_ciclo_pendencia }o--|| gold__dim_motivo_pendencia : "motivo_pendencia_sk"
  gold__fact_ciclo_pendencia }o--|| gold__dim_periodicidade : "periodicidade_sk"
  gold__fact_ciclo_pendencia }o--|| gold__dim_ponto_venda : "ponto_venda_sk"
  gold__fact_ciclo_pendencia }o--|| gold__dim_produto : "produto_sk"
  gold__fact_ciclo_pendencia }o--|| gold__dim_status_cobranca : "status_cobranca_sk"
  gold__fact_fechamento_mensal }o--|| gold__dim_data : "data_fechamento_sk"
  gold__fact_fechamento_mensal }o--|| gold__dim_faixa_atraso : "faixa_atraso_sk"
  gold__fact_fechamento_mensal }o--|| gold__dim_produto : "produto_sk"
  gold__fact_movimento_financeiro }o--|| gold__dim_apolice : "apolice_sk"
  gold__fact_movimento_financeiro }o--|| gold__dim_apolice_versao : "apolice_versao_sk"
  gold__fact_movimento_financeiro }o--|| gold__dim_cliente : "cliente_sk"
  gold__fact_movimento_financeiro }o--|| gold__dim_cliente_versao : "cliente_versao_sk"
  gold__fact_movimento_financeiro }o--|| gold__dim_corretor : "corretor_sk"
  gold__fact_movimento_financeiro }o--|| gold__dim_data : "data_movimento_sk"
  gold__fact_movimento_financeiro }o--|| gold__dim_data : "data_registro_sk"
  gold__fact_movimento_financeiro }o--|| gold__dim_data : "data_vencimento_sk"
  gold__fact_movimento_financeiro }o--|| gold__dim_faixa_atraso : "faixa_atraso_sk"
  gold__fact_movimento_financeiro }o--|| gold__dim_forma_pagamento : "forma_pagamento_sk"
  gold__fact_movimento_financeiro }o--|| gold__dim_motivo_pendencia : "motivo_pendencia_sk"
  gold__fact_movimento_financeiro }o--|| gold__dim_periodicidade : "periodicidade_sk"
  gold__fact_movimento_financeiro }o--|| gold__dim_ponto_venda : "ponto_venda_sk"
  gold__fact_movimento_financeiro }o--|| gold__dim_produto : "produto_sk"
  gold__fact_pagamento_pendente_snapshot }o--|| gold__dim_apolice : "apolice_sk"
  gold__fact_pagamento_pendente_snapshot }o--|| gold__dim_apolice_versao : "apolice_versao_sk"
  gold__fact_pagamento_pendente_snapshot }o--|| gold__dim_cliente : "cliente_sk"
  gold__fact_pagamento_pendente_snapshot }o--|| gold__dim_cliente_versao : "cliente_versao_sk"
  gold__fact_pagamento_pendente_snapshot }o--|| gold__dim_corretor : "corretor_sk"
  gold__fact_pagamento_pendente_snapshot }o--|| gold__dim_data : "data_emissao_apolice_sk"
  gold__fact_pagamento_pendente_snapshot }o--|| gold__dim_data : "data_entrada_pendencia_sk"
  gold__fact_pagamento_pendente_snapshot }o--|| gold__dim_data : "data_referencia_sk"
  gold__fact_pagamento_pendente_snapshot }o--|| gold__dim_data : "data_ultima_tentativa_sk"
  gold__fact_pagamento_pendente_snapshot }o--|| gold__dim_data : "data_vencimento_sk"
  gold__fact_pagamento_pendente_snapshot }o--|| gold__dim_faixa_atraso : "faixa_atraso_sk"
  gold__fact_pagamento_pendente_snapshot }o--|| gold__dim_forma_pagamento : "forma_pagamento_sk"
  gold__fact_pagamento_pendente_snapshot }o--|| gold__dim_motivo_pendencia : "motivo_pendencia_sk"
  gold__fact_pagamento_pendente_snapshot }o--|| gold__dim_periodicidade : "periodicidade_sk"
  gold__fact_pagamento_pendente_snapshot }o--|| gold__dim_ponto_venda : "ponto_venda_sk"
  gold__fact_pagamento_pendente_snapshot }o--|| gold__dim_produto : "produto_sk"
  gold__fact_pagamento_pendente_snapshot }o--|| gold__dim_status_cobranca : "status_cobranca_sk"
  gold__dq_barrados_por_motivo_dia }o--|| regras__catalogo_regras : "motivo_rejeicao"
  gold__dq_fato_orfas_diarias ||--|| gold__dim_data : "dia_sk"
  gold__fact_pagamento_pendente_snapshot }o--|| silver__pendencia_atual : "pendencia_id"
  gold__fact_baixa |o--|| silver__pendencia_atual : "pendencia_id"
  gold__fact_movimento_financeiro }o--|| silver__pendencia_atual : "pendencia_id"
  gold__fact_ciclo_pendencia ||--|| silver__pendencia_atual : "pendencia_id"
  gold__fact_ciclo_pendencia }o--|| gold__fact_baixa : "pendencia_id"
  gold__v_fechamento_mensal ||--|| gold__fact_fechamento_mensal : "fechamento_sk"
  gold__v_fechamento_mensal }o--|| gold__dim_produto : "produto_sk"
  gold__v_fechamento_mensal }o--|| gold__dim_faixa_atraso : "faixa_atraso_sk"
  gold__v_fechamento_diferencas }o--|| gold__dim_produto : "produto_sk"
  gold__v_fechamento_diferencas }o--|| gold__dim_faixa_atraso : "faixa_atraso_sk"
  gold__fact_baixa }o--|| gold__dim_cliente : "cliente_sk"
  gold__fact_baixa }o--|| gold__dim_cliente_versao : "cliente_versao_sk"
  gold__fact_baixa }o--|| gold__dim_apolice : "apolice_sk"
  gold__fact_baixa }o--|| gold__dim_apolice_versao : "apolice_versao_sk"
  gold__fact_baixa }o--|| gold__dim_produto : "produto_sk"
  gold__fact_baixa }o--|| gold__dim_corretor : "corretor_sk"
  gold__fact_baixa }o--|| gold__dim_ponto_venda : "ponto_venda_sk"
  gold__fact_baixa }o--|| gold__dim_periodicidade : "periodicidade_sk"
  gold__fact_baixa }o--|| gold__dim_forma_pagamento : "forma_pagamento_sk"
  gold__fact_baixa }o--|| gold__dim_motivo_pendencia : "motivo_pendencia_sk"
  gold__fact_baixa }o--|| gold__dim_faixa_atraso : "faixa_atraso_sk"
  gold__fact_baixa }o--|| gold__dim_data : "data_baixa_sk"
  gold__fact_baixa }o--|| gold__dim_data : "data_vencimento_sk"
  gold__dim_apolice_versao }o--|| gold__dim_apolice : "apolice_sk"
  gold__dim_cliente_versao }o--|| gold__dim_cliente : "cliente_sk"
  dq__v_fato_snapshot_janela ||--|| gold__fact_pagamento_pendente_snapshot : "pendencia_id+data_referencia_sk"
```

## Entidades

| Entidade | Tipo | Chave | Colunas | Descrição |
|---|---|---|---|---|
| `gold.bridge_apolice_cobertura` | managed | `apolice_sk`, `cobertura_sk`, `papel_cobertura` (PK no Unity Catalog) | 5 | Ponte N:N entre apolice e cobertura, com papel (principal/adicional) e capital da cobertura. PK composta. |
| `gold.dim_apolice` | managed | `apolice_sk` (PK no Unity Catalog) | 23 | Dimensao apolice de vida (vigencia, capital, premio, endossos, beneficiarios). |
| `gold.dim_apolice_versao` | managed | `apolice_versao_sk` (PK no Unity Catalog) | 28 | Dimensao apolice versionada (SCD2): uma linha por versao, com a vigencia [vigente_de, vigente_ate). A fato grava a versao vigente no dia (apolice_versao_sk) e a |
| `gold.dim_cliente` | managed | `cliente_sk` (PK no Unity Catalog) | 30 | Dimensao cliente (cadastro padronizado). SK = xxhash64(cliente_id). |
| `gold.dim_cliente_versao` | managed | `cliente_versao_sk` (PK no Unity Catalog) | 15 | Dimensao cliente versionada (SCD2), so com o perfil que muda no tempo e sem identificador pessoal: uma linha por versao, com a vigencia [vigente_de, vigente_ate |
| `gold.dim_cobertura` | managed | `cobertura_sk` (PK no Unity Catalog) | 5 | Dimensao cobertura (catalogo fixo de coberturas de vida). |
| `gold.dim_corretor` | managed | `corretor_sk` (PK no Unity Catalog) | 11 | Dimensao corretor, com membro NAO_INFORMADO para vendas sem corretor (digital e televendas). |
| `gold.dim_data` | managed | `data_sk` (PK no Unity Catalog) | 22 | Dimensao data (calendario 2015-2030). Papeis na fato: referencia, vencimento, emissao, entrada, ultima tentativa. |
| `gold.dim_faixa_atraso` | managed | `faixa_atraso_sk` (PK no Unity Catalog) | 7 | Dimensao faixa de atraso (catalogo fixo, ordenado). |
| `gold.dim_forma_pagamento` | managed | `forma_pagamento_sk` (PK no Unity Catalog) | 4 | Dimensao forma de pagamento (catalogo fixo). |
| `gold.dim_motivo_pendencia` | managed | `motivo_pendencia_sk` (PK no Unity Catalog) | 4 | Dimensao motivo da pendencia (catalogo fixo, com agrupamento). |
| `gold.dim_periodicidade` | managed | `periodicidade_sk` (PK no Unity Catalog) | 5 | Dimensao periodicidade de pagamento do premio (catalogo fixo). |
| `gold.dim_ponto_venda` | managed | `ponto_venda_sk` (PK no Unity Catalog) | 9 | Dimensao ponto de venda (escritorio, agencia bancaria, plataforma digital, televendas). |
| `gold.dim_produto` | managed | `produto_sk` (PK no Unity Catalog) | 8 | Dimensao produto de seguro de vida. |
| `gold.dim_status_cobranca` | managed | `status_cobranca_sk` (PK no Unity Catalog) | 6 | Dimensao status de cobranca (ciclo de vida da pendencia, incluindo PAGA). |
| `gold.dq_barrados_por_motivo_dia` | managed | `dia`, `motivo_rejeicao`, `tipo_evento` (lógica) | 6 | Eventos barrados na silver (quarentena) por dia, motivo da rejeicao e tipo de evento. |
| `gold.dq_fato_orfas_diarias` | managed | `dia_sk` (lógica) | 4 | Fato historica: linhas por foto diaria e quantas ficaram sem dimensao de forma de pagamento (dado nao cadastrado que vazou para a gold). |
| `gold.dq_qualidade_diaria` | managed | `dia` (lógica) | 21 | Qualidade diaria do fluxo bronze > silver: recebidos, aptos, barrados e metricas de aviso (valores e percentuais). |
| `gold.fact_baixa` | view | `pendencia_id` (lógica; visão: 1 linha por pendência paga (o pagamento ativo na fato de movimentos)) | 24 | Baixas: 1 linha por pendencia paga (o primeiro pagamento depois do ultimo estorno), visao sobre a fact_movimento_financeiro. Mesmas colunas da tabela de antes ( |
| `gold.fact_ciclo_pendencia` | managed | `pendencia_id` (PK no Unity Catalog) | 32 | Snapshot acumulado do ciclo da pendencia: 1 linha por pendencia com as datas-marco (entrada, primeira tentativa, cobranca externa, baixa, cancelamento) e os dia |
| `gold.fact_fechamento_mensal` | managed | `fechamento_sk` (PK no Unity Catalog) | 14 | Fechamento mensal congelado: saldo do ultimo dia e recuperado liquido do mes, por produto e faixa. So acrescenta linhas; reabrir um mes grava a versao seguinte  |
| `gold.fact_movimento_financeiro` | managed | `movimento_sk` (PK no Unity Catalog) | 29 | Fato de movimentos financeiros: 1 linha por pagamento ou estorno, so acrescenta linhas (o estorno de mes fechado entra como linha negativa no mes do estorno). M |
| `gold.fact_pagamento_pendente_snapshot` | managed | `data_referencia_sk`, `pendencia_id` (PK no Unity Catalog) | 31 | Fato historica (snapshot diario): pendencias de pagamento em aberto por dia. Grao: pendencia x dia. |
| `gold.v_fechamento_diferencas` | view | `periodo_contabil`, `produto_sk`, `faixa_atraso_sk` (lógica; visão: só as linhas que mudaram desde o congelamento) | 20 | Ajustes retroativos: o fechamento vigente de cada mes comparado com o mes recalculado agora; so as linhas que mudaram (N104). |
| `gold.v_fechamento_mensal` | view | `periodo_contabil`, `produto_sk`, `faixa_atraso_sk` (lógica; visão: a versão vigente de cada mês) | 14 | Fechamento mensal vigente: a maior versao de cada periodo contabil (N104). |

## Relacionamentos

| De | Para | Colunas | Cardinalidade | Tipo | O que significa |
|---|---|---|---|---|---|
| `gold.fact_ciclo_pendencia` | `gold.dim_apolice` | apolice_sk → apolice_sk | N:1 | FK no Unity Catalog | apolice_sk aponta para a dimensão |
| `gold.fact_ciclo_pendencia` | `gold.dim_cliente` | cliente_sk → cliente_sk | N:1 | FK no Unity Catalog | cliente_sk aponta para a dimensão |
| `gold.fact_ciclo_pendencia` | `gold.dim_corretor` | corretor_sk → corretor_sk | N:1 | FK no Unity Catalog | corretor_sk aponta para a dimensão |
| `gold.fact_ciclo_pendencia` | `gold.dim_data` | data_baixa_sk → data_sk | N:1 | FK no Unity Catalog | data_baixa_sk aponta para a dimensão |
| `gold.fact_ciclo_pendencia` | `gold.dim_data` | data_cancelamento_sk → data_sk | N:1 | FK no Unity Catalog | data_cancelamento_sk aponta para a dimensão |
| `gold.fact_ciclo_pendencia` | `gold.dim_data` | data_cobranca_externa_sk → data_sk | N:1 | FK no Unity Catalog | data_cobranca_externa_sk aponta para a dimensão |
| `gold.fact_ciclo_pendencia` | `gold.dim_data` | data_entrada_sk → data_sk | N:1 | FK no Unity Catalog | data_entrada_sk aponta para a dimensão |
| `gold.fact_ciclo_pendencia` | `gold.dim_data` | data_primeira_tentativa_sk → data_sk | N:1 | FK no Unity Catalog | data_primeira_tentativa_sk aponta para a dimensão |
| `gold.fact_ciclo_pendencia` | `gold.dim_data` | data_ultimo_evento_sk → data_sk | N:1 | FK no Unity Catalog | data_ultimo_evento_sk aponta para a dimensão |
| `gold.fact_ciclo_pendencia` | `gold.dim_data` | data_vencimento_sk → data_sk | N:1 | FK no Unity Catalog | data_vencimento_sk aponta para a dimensão |
| `gold.fact_ciclo_pendencia` | `gold.dim_forma_pagamento` | forma_pagamento_sk → forma_pagamento_sk | N:1 | FK no Unity Catalog | forma_pagamento_sk aponta para a dimensão |
| `gold.fact_ciclo_pendencia` | `gold.dim_motivo_pendencia` | motivo_pendencia_sk → motivo_pendencia_sk | N:1 | FK no Unity Catalog | motivo_pendencia_sk aponta para a dimensão |
| `gold.fact_ciclo_pendencia` | `gold.dim_periodicidade` | periodicidade_sk → periodicidade_sk | N:1 | FK no Unity Catalog | periodicidade_sk aponta para a dimensão |
| `gold.fact_ciclo_pendencia` | `gold.dim_ponto_venda` | ponto_venda_sk → ponto_venda_sk | N:1 | FK no Unity Catalog | ponto_venda_sk aponta para a dimensão |
| `gold.fact_ciclo_pendencia` | `gold.dim_produto` | produto_sk → produto_sk | N:1 | FK no Unity Catalog | produto_sk aponta para a dimensão |
| `gold.fact_ciclo_pendencia` | `gold.dim_status_cobranca` | status_cobranca_sk → status_cobranca_sk | N:1 | FK no Unity Catalog | status_cobranca_sk aponta para a dimensão |
| `gold.fact_fechamento_mensal` | `gold.dim_data` | data_fechamento_sk → data_sk | N:1 | FK no Unity Catalog | data_fechamento_sk aponta para a dimensão |
| `gold.fact_fechamento_mensal` | `gold.dim_faixa_atraso` | faixa_atraso_sk → faixa_atraso_sk | N:1 | FK no Unity Catalog | faixa_atraso_sk aponta para a dimensão |
| `gold.fact_fechamento_mensal` | `gold.dim_produto` | produto_sk → produto_sk | N:1 | FK no Unity Catalog | produto_sk aponta para a dimensão |
| `gold.fact_movimento_financeiro` | `gold.dim_apolice` | apolice_sk → apolice_sk | N:1 | FK no Unity Catalog | apolice_sk aponta para a dimensão |
| `gold.fact_movimento_financeiro` | `gold.dim_apolice_versao` | apolice_versao_sk → apolice_versao_sk | N:1 | FK no Unity Catalog | apolice_versao_sk aponta para a dimensão |
| `gold.fact_movimento_financeiro` | `gold.dim_cliente` | cliente_sk → cliente_sk | N:1 | FK no Unity Catalog | cliente_sk aponta para a dimensão |
| `gold.fact_movimento_financeiro` | `gold.dim_cliente_versao` | cliente_versao_sk → cliente_versao_sk | N:1 | FK no Unity Catalog | cliente_versao_sk aponta para a dimensão |
| `gold.fact_movimento_financeiro` | `gold.dim_corretor` | corretor_sk → corretor_sk | N:1 | FK no Unity Catalog | corretor_sk aponta para a dimensão |
| `gold.fact_movimento_financeiro` | `gold.dim_data` | data_movimento_sk → data_sk | N:1 | FK no Unity Catalog | data_movimento_sk aponta para a dimensão |
| `gold.fact_movimento_financeiro` | `gold.dim_data` | data_registro_sk → data_sk | N:1 | FK no Unity Catalog | data_registro_sk aponta para a dimensão |
| `gold.fact_movimento_financeiro` | `gold.dim_data` | data_vencimento_sk → data_sk | N:1 | FK no Unity Catalog | data_vencimento_sk aponta para a dimensão |
| `gold.fact_movimento_financeiro` | `gold.dim_faixa_atraso` | faixa_atraso_sk → faixa_atraso_sk | N:1 | FK no Unity Catalog | faixa_atraso_sk aponta para a dimensão |
| `gold.fact_movimento_financeiro` | `gold.dim_forma_pagamento` | forma_pagamento_sk → forma_pagamento_sk | N:1 | FK no Unity Catalog | forma_pagamento_sk aponta para a dimensão |
| `gold.fact_movimento_financeiro` | `gold.dim_motivo_pendencia` | motivo_pendencia_sk → motivo_pendencia_sk | N:1 | FK no Unity Catalog | motivo_pendencia_sk aponta para a dimensão |
| `gold.fact_movimento_financeiro` | `gold.dim_periodicidade` | periodicidade_sk → periodicidade_sk | N:1 | FK no Unity Catalog | periodicidade_sk aponta para a dimensão |
| `gold.fact_movimento_financeiro` | `gold.dim_ponto_venda` | ponto_venda_sk → ponto_venda_sk | N:1 | FK no Unity Catalog | ponto_venda_sk aponta para a dimensão |
| `gold.fact_movimento_financeiro` | `gold.dim_produto` | produto_sk → produto_sk | N:1 | FK no Unity Catalog | produto_sk aponta para a dimensão |
| `gold.fact_pagamento_pendente_snapshot` | `gold.dim_apolice` | apolice_sk → apolice_sk | N:1 | FK no Unity Catalog | apolice_sk aponta para a dimensão |
| `gold.fact_pagamento_pendente_snapshot` | `gold.dim_apolice_versao` | apolice_versao_sk → apolice_versao_sk | N:1 | FK no Unity Catalog | apolice_versao_sk aponta para a dimensão |
| `gold.fact_pagamento_pendente_snapshot` | `gold.dim_cliente` | cliente_sk → cliente_sk | N:1 | FK no Unity Catalog | cliente_sk aponta para a dimensão |
| `gold.fact_pagamento_pendente_snapshot` | `gold.dim_cliente_versao` | cliente_versao_sk → cliente_versao_sk | N:1 | FK no Unity Catalog | cliente_versao_sk aponta para a dimensão |
| `gold.fact_pagamento_pendente_snapshot` | `gold.dim_corretor` | corretor_sk → corretor_sk | N:1 | FK no Unity Catalog | corretor_sk aponta para a dimensão |
| `gold.fact_pagamento_pendente_snapshot` | `gold.dim_data` | data_emissao_apolice_sk → data_sk | N:1 | FK no Unity Catalog | data_emissao_apolice_sk aponta para a dimensão |
| `gold.fact_pagamento_pendente_snapshot` | `gold.dim_data` | data_entrada_pendencia_sk → data_sk | N:1 | FK no Unity Catalog | data_entrada_pendencia_sk aponta para a dimensão |
| `gold.fact_pagamento_pendente_snapshot` | `gold.dim_data` | data_referencia_sk → data_sk | N:1 | FK no Unity Catalog | data_referencia_sk aponta para a dimensão |
| `gold.fact_pagamento_pendente_snapshot` | `gold.dim_data` | data_ultima_tentativa_sk → data_sk | N:1 | FK no Unity Catalog | data_ultima_tentativa_sk aponta para a dimensão |
| `gold.fact_pagamento_pendente_snapshot` | `gold.dim_data` | data_vencimento_sk → data_sk | N:1 | FK no Unity Catalog | data_vencimento_sk aponta para a dimensão |
| `gold.fact_pagamento_pendente_snapshot` | `gold.dim_faixa_atraso` | faixa_atraso_sk → faixa_atraso_sk | N:1 | FK no Unity Catalog | faixa_atraso_sk aponta para a dimensão |
| `gold.fact_pagamento_pendente_snapshot` | `gold.dim_forma_pagamento` | forma_pagamento_sk → forma_pagamento_sk | N:1 | FK no Unity Catalog | forma_pagamento_sk aponta para a dimensão |
| `gold.fact_pagamento_pendente_snapshot` | `gold.dim_motivo_pendencia` | motivo_pendencia_sk → motivo_pendencia_sk | N:1 | FK no Unity Catalog | motivo_pendencia_sk aponta para a dimensão |
| `gold.fact_pagamento_pendente_snapshot` | `gold.dim_periodicidade` | periodicidade_sk → periodicidade_sk | N:1 | FK no Unity Catalog | periodicidade_sk aponta para a dimensão |
| `gold.fact_pagamento_pendente_snapshot` | `gold.dim_ponto_venda` | ponto_venda_sk → ponto_venda_sk | N:1 | FK no Unity Catalog | ponto_venda_sk aponta para a dimensão |
| `gold.fact_pagamento_pendente_snapshot` | `gold.dim_produto` | produto_sk → produto_sk | N:1 | FK no Unity Catalog | produto_sk aponta para a dimensão |
| `gold.fact_pagamento_pendente_snapshot` | `gold.dim_status_cobranca` | status_cobranca_sk → status_cobranca_sk | N:1 | FK no Unity Catalog | status_cobranca_sk aponta para a dimensão |
| `gold.dq_barrados_por_motivo_dia` | `regras.catalogo_regras` | motivo_rejeicao → regra_id | N:1 | lógico | barrados por uma regra de erro do catálogo |
| `gold.dq_fato_orfas_diarias` | `gold.dim_data` | dia_sk → data_sk | 1:1 | lógico | a foto diária de um dia do calendário |
| `gold.fact_pagamento_pendente_snapshot` | `silver.pendencia_atual` | pendencia_id → pendencia_id | N:1 | lógico | a foto diária vem da pendência da silver |
| `gold.fact_baixa` | `silver.pendencia_atual` | pendencia_id → pendencia_id | 0..1:1 | lógico | a baixa é de uma pendência da silver; nem toda pendência é paga |
| `gold.fact_movimento_financeiro` | `silver.pendencia_atual` | pendencia_id → pendencia_id | N:1 | lógico | pagamentos e estornos de uma pendência da silver (N101) |
| `gold.fact_ciclo_pendencia` | `silver.pendencia_atual` | pendencia_id → pendencia_id | 1:1 | lógico | o ciclo de cada pendência da silver (N102) |
| `gold.fact_ciclo_pendencia` | `gold.fact_baixa` | pendencia_id → pendencia_id | 1:0..1 | lógico | a baixa do ciclo é o pagamento ativo da visão (N102) |
| `gold.v_fechamento_mensal` | `gold.fact_fechamento_mensal` | fechamento_sk → fechamento_sk | 1:1 | lógico | a versão vigente de cada mês (N104) |
| `gold.v_fechamento_mensal` | `gold.dim_produto` | produto_sk → produto_sk | N:1 | lógico | chave do fechamento para dim_produto |
| `gold.v_fechamento_mensal` | `gold.dim_faixa_atraso` | faixa_atraso_sk → faixa_atraso_sk | N:1 | lógico | chave do fechamento para dim_faixa_atraso |
| `gold.v_fechamento_diferencas` | `gold.dim_produto` | produto_sk → produto_sk | N:1 | lógico | chave do fechamento para dim_produto |
| `gold.v_fechamento_diferencas` | `gold.dim_faixa_atraso` | faixa_atraso_sk → faixa_atraso_sk | N:1 | lógico | chave do fechamento para dim_faixa_atraso |
| `gold.fact_baixa` | `gold.dim_cliente` | cliente_sk → cliente_sk | N:1 | lógico | chave da baixa para dim_cliente |
| `gold.fact_baixa` | `gold.dim_cliente_versao` | cliente_versao_sk → cliente_versao_sk | N:1 | lógico | chave da baixa para dim_cliente_versao |
| `gold.fact_baixa` | `gold.dim_apolice` | apolice_sk → apolice_sk | N:1 | lógico | chave da baixa para dim_apolice |
| `gold.fact_baixa` | `gold.dim_apolice_versao` | apolice_versao_sk → apolice_versao_sk | N:1 | lógico | chave da baixa para dim_apolice_versao |
| `gold.fact_baixa` | `gold.dim_produto` | produto_sk → produto_sk | N:1 | lógico | chave da baixa para dim_produto |
| `gold.fact_baixa` | `gold.dim_corretor` | corretor_sk → corretor_sk | N:1 | lógico | chave da baixa para dim_corretor |
| `gold.fact_baixa` | `gold.dim_ponto_venda` | ponto_venda_sk → ponto_venda_sk | N:1 | lógico | chave da baixa para dim_ponto_venda |
| `gold.fact_baixa` | `gold.dim_periodicidade` | periodicidade_sk → periodicidade_sk | N:1 | lógico | chave da baixa para dim_periodicidade |
| `gold.fact_baixa` | `gold.dim_forma_pagamento` | forma_pagamento_sk → forma_pagamento_sk | N:1 | lógico | chave da baixa para dim_forma_pagamento |
| `gold.fact_baixa` | `gold.dim_motivo_pendencia` | motivo_pendencia_sk → motivo_pendencia_sk | N:1 | lógico | chave da baixa para dim_motivo_pendencia |
| `gold.fact_baixa` | `gold.dim_faixa_atraso` | faixa_atraso_sk → faixa_atraso_sk | N:1 | lógico | chave da baixa para dim_faixa_atraso |
| `gold.fact_baixa` | `gold.dim_data` | data_baixa_sk → data_sk | N:1 | lógico | chave da baixa para dim_data |
| `gold.fact_baixa` | `gold.dim_data` | data_vencimento_sk → data_sk | N:1 | lógico | chave da baixa para dim_data |
| `gold.dim_apolice_versao` | `gold.dim_apolice` | apolice_sk → apolice_sk | N:1 | lógico | cada versão (SCD2) é de uma apólice; a atual bate com a dim_apolice |
| `gold.dim_cliente_versao` | `gold.dim_cliente` | cliente_sk → cliente_sk | N:1 | lógico | cada versão (SCD2) é do perfil de um cliente |
| `dq.v_fato_snapshot_janela` | `gold.fact_pagamento_pendente_snapshot` | pendencia_id, data_referencia_sk → pendencia_id, data_referencia_sk | 1:1 | lógico | janela da fato |

## Linhagem (Unity Catalog, últimos 90 dias)

| Entidade | Vem de | Alimenta |
|---|---|---|
| `gold.bridge_apolice_cobertura` | `silver.pendencia_atual` | `ontologia.apolice_cobertura` |
| `gold.dim_apolice` | `silver.pendencia_atual` | `ontologia.apolice`, `ontologia.posicao_carteira`, `qualidade_central.v_completude` |
| `gold.dim_apolice_versao` | `silver.pendencia_evento` | `gold.fact_baixa`, `gold.fact_movimento_financeiro`, `gold.fact_pagamento_pendente_snapshot`, `ontologia.posicao_carteira` |
| `gold.dim_cliente` | `silver.pendencia_atual` | `ontologia.cliente`, `qualidade_central.v_completude` |
| `gold.dim_cliente_versao` | `silver.pendencia_evento` | `gold.fact_baixa`, `gold.fact_movimento_financeiro`, `gold.fact_pagamento_pendente_snapshot` |
| `gold.dim_cobertura` | gerada no código: carga_diaria/gerar_carga.py (dim com catálogo fixo) | `ontologia.apolice_cobertura` |
| `gold.dim_corretor` | `silver.pendencia_atual` | `ontologia.corretor` |
| `gold.dim_data` | gerada no código: carga_diaria/gerar_carga.py (dim com catálogo fixo) | `gold.fact_fechamento_mensal`, `ontologia.posicao_carteira` |
| `gold.dim_faixa_atraso` | gerada no código: carga_diaria/gerar_carga.py (dim com catálogo fixo) | `ontologia.pagamento`, `ontologia.posicao_carteira` |
| `gold.dim_forma_pagamento` | gerada no código: carga_diaria/gerar_carga.py (dim com catálogo fixo) | `bi.forma_pagamento`, `gold.dq_fato_orfas_diarias`, `ontologia.pagamento`, `ontologia.posicao_carteira` |
| `gold.dim_motivo_pendencia` | gerada no código: carga_diaria/gerar_carga.py (dim com catálogo fixo) | `ontologia.pagamento`, `ontologia.posicao_carteira` |
| `gold.dim_periodicidade` | gerada no código: carga_diaria/gerar_carga.py (dim com catálogo fixo) | `ontologia.posicao_carteira` |
| `gold.dim_ponto_venda` | `silver.pendencia_atual` | `bi.canal_venda`, `ontologia.pagamento`, `ontologia.ponto_venda`, `ontologia.posicao_carteira` |
| `gold.dim_produto` | `silver.pendencia_atual` | `bi.produto`, `ontologia.pagamento`, `ontologia.posicao_carteira`, `ontologia.produto`, `qualidade_central.v_completude` |
| `gold.dim_status_cobranca` | gerada no código: carga_diaria/gerar_carga.py (dim com catálogo fixo) | `ontologia.posicao_carteira` |
| `gold.dq_barrados_por_motivo_dia` | `silver.pendencia_evento_quarentena` | `dq.v_painel_barrados` |
| `gold.dq_fato_orfas_diarias` | `gold.dim_forma_pagamento`, `gold.fact_pagamento_pendente_snapshot` | `dq.v_painel_diario` |
| `gold.dq_qualidade_diaria` | `bronze.pagamentos_pendentes_eventos`, `silver.pendencia_evento`, `silver.pendencia_evento_quarentena` | `bi.calendario`, `dq.v_painel_diario`, `ontologia.mv_qualidade_dados` |
| `gold.fact_baixa` | `gold.dim_apolice_versao`, `gold.dim_cliente_versao`, `gold.fact_movimento_financeiro`, `silver.pendencia_evento` | `gold.fact_ciclo_pendencia`, `ontologia.pagamento`, `qualidade_central.v_completude` |
| `gold.fact_ciclo_pendencia` | `gold.fact_baixa`, `silver.pendencia_atual`, `silver.pendencia_evento` | — |
| `gold.fact_fechamento_mensal` | `gold.dim_data`, `gold.fact_movimento_financeiro`, `gold.fact_pagamento_pendente_snapshot` | `gold.v_fechamento_diferencas`, `gold.v_fechamento_mensal` |
| `gold.fact_movimento_financeiro` | `gold.dim_apolice_versao`, `gold.dim_cliente_versao`, `silver.pendencia_evento` | `gold.fact_baixa`, `gold.fact_fechamento_mensal`, `gold.v_fechamento_diferencas` |
| `gold.fact_pagamento_pendente_snapshot` | `gold.dim_apolice_versao`, `gold.dim_cliente_versao`, `silver.pendencia_hist` | `dq.v_fato_snapshot_7d`, `dq.v_fato_snapshot_janela`, `gold.dq_fato_orfas_diarias`, `gold.fact_fechamento_mensal`, `gold.v_fechamento_diferencas`, `ontologia.posicao_carteira`, `qualidade_central.v_completude`, `sustentacao.volume_diario` … |
| `gold.v_fechamento_diferencas` | `gold.fact_fechamento_mensal`, `gold.fact_movimento_financeiro`, `gold.fact_pagamento_pendente_snapshot` | — |
| `gold.v_fechamento_mensal` | `gold.fact_fechamento_mensal` | — |

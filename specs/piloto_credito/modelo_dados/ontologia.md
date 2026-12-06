# Base ontologia · modelo de entidade e relacionamento

> Gerado por `governanca/modelo_dados.py` a partir do Unity Catalog. Não edite: rode `python3 governanca/modelo_dados.py --dominio piloto_credito gerar`.
> Schemas: `catalogo_piloto.ontologia` · papel: **principal**.

Entidades de negócio sem identificador pessoal, catálogo de conceitos e as 4 metric views (P17, P18).

## Diagrama

Chave: `PK` (declarada no Unity Catalog ou lógica, ver a tabela abaixo) e `FK` (coluna que aponta para outra entidade).
Relacionamentos com outras bases aparecem com o nome completo da entidade (`schema__tabela`).

```mermaid
erDiagram
  ontologia__cliente {
    long cliente_sk FK
    string uf
    string segmento
    string faixa_etaria
    string faixa_renda
    date data_cadastro
    string mais_3_colunas "veja a Wiki"
  }
  ontologia__contrato {
    long contrato_sk FK
    long cliente_sk FK
    string contrato_id
    string produto
    string canal
    date data_contratacao
    string mais_4_colunas "veja a Wiki"
  }
  ontologia__entidades {
    string entidade PK
    string objeto
    string chave
    string descricao
    string origem
  }
  ontologia__glossario {
    string termo PK
    string subdominio
    string definicao
    array sinonimos
  }
  ontologia__linha_barrada {
    string origem
    array regras
    date data_ref
    string chave
    timestamp processado_em
  }
  ontologia__mv_atraso {
    date Data_da_foto
    date M_s_da_foto
    boolean Foto_mais_recente
    boolean Fim_de_m_s
    string Status_da_parcela
    string Faixa_de_atraso
    string mais_10_colunas "veja a Wiki"
  }
  ontologia__mv_carteira_em_aberto {
    date Data_da_foto
    date M_s_da_foto
    boolean Foto_mais_recente
    boolean Fim_de_m_s
    string Status_da_parcela
    string Faixa_de_atraso
    string mais_13_colunas "veja a Wiki"
  }
  ontologia__mv_qualidade {
    date Dia_do_dado
    date M_s_do_dado
    string Base
    string Regra
    string Tipo_da_regra
    string Dimens_o_de_qualidade
    string mais_8_colunas "veja a Wiki"
  }
  ontologia__mv_recebimentos {
    date Data_do_pagamento
    date M_s_do_pagamento
    date Ano_do_pagamento
    string Tipo_de_movimento
    string Forma_de_pagamento
    string Produto
    string mais_9_colunas "veja a Wiki"
  }
  ontologia__pagamento {
    long contrato_sk FK
    string pagamento_id
    date data_pagamento
    long cliente_sk
    string contrato_id
    int numero_parcela
    string mais_5_colunas "veja a Wiki"
  }
  ontologia__posicao_parcela {
    long contrato_sk FK
    date data_base
    boolean foto_mais_recente
    boolean fim_de_mes
    boolean primeira_foto_mes
    boolean ultima_foto_mes
    string mais_13_colunas "veja a Wiki"
  }
  ontologia__qualidade_regra_dia {
    string execucao_id
    timestamp executado_em
    string base
    date dia
    string regra
    string tipo
    string mais_5_colunas "veja a Wiki"
  }
  ontologia__regra_qualidade {
    string regra_id FK
    int versao FK
    string base
    string titulo
    string tipo
    string area
    string mais_6_colunas "veja a Wiki"
  }
  ontologia__relacoes {
    string sujeito
    string predicado
    string objeto
    string cardinalidade
    string chave
    string descricao
  }
  ontologia__cliente ||--|| gold__dim_cliente : "cliente_sk"
  ontologia__contrato ||--|| gold__dim_contrato : "contrato_sk"
  ontologia__contrato }o--|| ontologia__cliente : "cliente_sk"
  ontologia__posicao_parcela }o--|| ontologia__contrato : "contrato_sk"
  ontologia__pagamento }o--|| ontologia__contrato : "contrato_sk"
  ontologia__regra_qualidade ||--|| regras__catalogo_regras : "regra_id+versao"
```

## Entidades

| Entidade | Tipo | Chave | Colunas | Descrição |
|---|---|---|---|---|
| `ontologia.cliente` | view | sem chave declarada | 9 | Entidade Cliente (tomador de crédito), sem identificadores pessoais: ligue por cliente_sk. Uma linha por versão do cadastro (SCD2); atual = verdadeiro é a versã |
| `ontologia.contrato` | view | sem chave declarada | 10 | Entidade Contrato de crédito: produto, canal, valor, taxa, prazo e parcela. O cliente vem pela versão atual (cliente_sk), sem a chave natural. |
| `ontologia.entidades` | managed | `entidade` (lógica) | 5 | Catálogo das entidades da ontologia do Crédito (piloto). |
| `ontologia.glossario` | managed | `termo` (lógica) | 4 | Glossário do Crédito (piloto): mesmo conteúdo das Pages do Discover. |
| `ontologia.linha_barrada` | view | sem chave declarada | 5 | Entidade Linha barrada: cada linha de origem que uma regra de erro mandou para a quarentena, sem o conteúdo da linha (o JSON da quarentena tem dado pessoal e fi |
| `ontologia.mv_atraso` | metric view | sem chave declarada | 16 | Atraso da carteira de crédito por dia: saldo e parcelas em atraso, por faixa. Semiaditivo: use com uma data ou agrupe por data. |
| `ontologia.mv_carteira_em_aberto` | metric view | sem chave declarada | 19 | Carteira de crédito em aberto por dia (foto diária). O saldo devedor é SEMIADITIVO: filtre UMA data (ou a foto mais recente) ou agrupe por data; nunca some sald |
| `ontologia.mv_qualidade` | metric view | sem chave declarada | 14 | Qualidade do dado do piloto por regra, base e dia do dado, na última execução do DQX como código. Uma checagem é uma linha avaliada por uma regra. |
| `ontologia.mv_recebimentos` | metric view | sem chave declarada | 15 | Pagamentos e estornos das parcelas de crédito por data do pagamento. Aditivo no tempo. |
| `ontologia.pagamento` | view | sem chave declarada | 11 | Entidade Pagamento: pagamentos (positivos) e estornos (negativos) de cada parcela. Recebimento líquido = soma de valor_pago (aditivo). |
| `ontologia.posicao_parcela` | view | sem chave declarada | 19 | Posição diária das parcelas em aberto, com rótulos legíveis. SALDO É SEMIADITIVO: some só dentro de um mesmo dia; num período, vale o último dia. |
| `ontologia.qualidade_regra_dia` | view | sem chave declarada | 11 | Qualidade por regra e dia do dado, na última execução do DQX como código: checagens avaliadas e reprovadas, com tipo, dimensão e dono da regra. Base da metric v |
| `ontologia.regra_qualidade` | view | sem chave declarada | 12 | Entidade Regra de qualidade: as versões do catálogo do piloto, com vigência pela data do dado (P41). |
| `ontologia.relacoes` | managed | sem chave declarada | 6 | Relações entre as entidades do Crédito (piloto) (triplas sujeito-predicado-objeto). |

## Relacionamentos

| De | Para | Colunas | Cardinalidade | Tipo | O que significa |
|---|---|---|---|---|---|
| `ontologia.cliente` | `gold.dim_cliente` | cliente_sk → cliente_sk | 1:1 | lógico | a entidade é a dimensão sem dado pessoal |
| `ontologia.contrato` | `gold.dim_contrato` | contrato_sk → contrato_sk | 1:1 | lógico | a entidade é a dimensão do contrato |
| `ontologia.contrato` | `ontologia.cliente` | cliente_sk → cliente_sk | N:1 | lógico | versão atual do cliente do contrato |
| `ontologia.posicao_parcela` | `ontologia.contrato` | contrato_sk → contrato_sk | N:1 | lógico | posição de um contrato |
| `ontologia.pagamento` | `ontologia.contrato` | contrato_sk → contrato_sk | N:1 | lógico | pagamento de um contrato |
| `ontologia.regra_qualidade` | `regras.catalogo_regras` | regra_id, versao → regra_id, versao | 1:1 | lógico | a entidade é o catálogo de regras |

### Relacionamentos de negócio (`piloto_credito.ontologia.relacoes`)

| Sujeito | Predicado | Objeto | Cardinalidade | Chave | Descrição |
|---|---|---|---|---|---|
| Cliente | possui | Contrato | 1:N | `cliente_sk` | Um cliente pode ter vários contratos; contrato sem cliente liga ao -1. |
| Contrato | tem | Posição da parcela | 1:N | `contrato_sk` | Uma linha por dia enquanto houver parcela em aberto. |
| Contrato | recebe | Pagamento | 1:N | `contrato_sk` | Pagamentos e estornos das parcelas do contrato. |
| Cliente | aparece na | Posição da parcela | 1:N | `cliente_sk` | Versão do cliente vigente no dia da foto. |
| Regra de qualidade | barra | Linha barrada | N:N | `regra_id em regras` | Só as regras de erro barram linhas. |

## Linhagem (Unity Catalog, últimos 90 dias)

| Entidade | Vem de | Alimenta |
|---|---|---|
| `ontologia.cliente` | `gold.dim_cliente` | — |
| `ontologia.contrato` | `gold.dim_cliente`, `gold.dim_contrato` | — |
| `ontologia.entidades` | gerada no código: governanca/gerar_ontologia_sql.py --dominio piloto_credito (dominios/piloto_credito/ontologia_sql.py) | — |
| `ontologia.glossario` | gerada no código: governanca/gerar_ontologia_sql.py --dominio piloto_credito (dominios/piloto_credito/ontologia_sql.py) | — |
| `ontologia.linha_barrada` | `dq.quarentena` | — |
| `ontologia.mv_atraso` | `ontologia.posicao_parcela` | — |
| `ontologia.mv_carteira_em_aberto` | `ontologia.posicao_parcela` | — |
| `ontologia.mv_qualidade` | `ontologia.qualidade_regra_dia` | — |
| `ontologia.mv_recebimentos` | `ontologia.pagamento` | — |
| `ontologia.pagamento` | `gold.dim_contrato`, `gold.fact_pagamento` | `ontologia.mv_recebimentos` |
| `ontologia.posicao_parcela` | `gold.dim_contrato`, `gold.dim_data`, `gold.fact_posicao_parcela` | `ontologia.mv_atraso`, `ontologia.mv_carteira_em_aberto` |
| `ontologia.qualidade_regra_dia` | `dq.dqx_falhas_dia`, `regras.catalogo_regras` | `ontologia.mv_qualidade` |
| `ontologia.regra_qualidade` | `regras.catalogo_regras` | — |
| `ontologia.relacoes` | gerada no código: governanca/gerar_ontologia_sql.py --dominio piloto_credito (dominios/piloto_credito/ontologia_sql.py) | — |

# Linhagem da base e o que já existe a partir dela

> Gerado por `governanca/linhagem_base.py verificar` em 2026-12-02, pela API do Unity Catalog (até 6 níveis), sem warehouse e sem linha de dado. Papel com selo [UC] vem das chaves declaradas; [hipótese], só do nome. A linhagem só mostra o que o Unity Catalog registrou: ativo que ninguém leu nem escreveu no período que ele guarda, ou que copia a base por fora do Databricks, não aparece.

## Fontes

- `pos_venda.bronze.pagamentos_pendentes_eventos`

## O que já existe

| Papel | Quantos |
|---|---|
| fatos | 2 |
| dimensões | 7 |
| pontes | 1 |
| metric views | 4 |
| views | 39 |
| outras tabelas | 13 |
| espaços Genie que usam algum desses ativos | 3 |
| jobs | 6 |
| notebooks | 7 |
| paineis | 2 |
| pipelines | 1 |

## Modelo dimensional achado

| Ativo | Papel | Selo | Nível | PK | FKs | Vem de |
|---|---|---|---|---|---|---|
| `pos_venda.gold.dim_apolice` | dimensões | [UC] | 3 | apolice_sk | 0 | `pos_venda.silver.pendencia_atual` |
| `pos_venda.gold.dim_apolice_versao` | dimensões | [UC] | 2 | apolice_versao_sk | 0 | `pos_venda.silver.pendencia_evento` |
| `pos_venda.gold.dim_cliente` | dimensões | [UC] | 3 | cliente_sk | 0 | `pos_venda.silver.pendencia_atual` |
| `pos_venda.gold.dim_cliente_versao` | dimensões | [UC] | 2 | cliente_versao_sk | 0 | `pos_venda.silver.pendencia_evento` |
| `pos_venda.gold.dim_corretor` | dimensões | [UC] | 3 | corretor_sk | 0 | `pos_venda.silver.pendencia_atual` |
| `pos_venda.gold.dim_ponto_venda` | dimensões | [UC] | 3 | ponto_venda_sk | 0 | `pos_venda.silver.pendencia_atual` |
| `pos_venda.gold.dim_produto` | dimensões | [UC] | 3 | produto_sk | 0 | `pos_venda.silver.pendencia_atual` |
| `pos_venda.gold.fact_baixa` | fatos | [UC] | 2 | pendencia_id | 13 | `pos_venda.silver.pendencia_evento`, `pos_venda.gold.dim_cliente_versao`, `pos_venda.gold.dim_apolice_versao` |
| `pos_venda.gold.fact_pagamento_pendente_snapshot` | fatos | [UC] | 3 | data_referencia_sk, pendencia_id | 17 | `pos_venda.gold.dim_cliente_versao`, `pos_venda.gold.dim_apolice_versao`, `pos_venda.silver.pendencia_hist` |
| `pos_venda.ontologia.mv_carteira_em_aberto` | metric views | [UC] | 4 | — | 0 | `pos_venda.ontologia.posicao_carteira` |
| `pos_venda.ontologia.mv_qualidade_dados` | metric views | [UC] | 2 | — | 0 | `pos_venda.gold.dq_qualidade_diaria` |
| `pos_venda.ontologia.mv_recuperacao` | metric views | [UC] | 3 | — | 0 | `pos_venda.ontologia.pagamento` |
| `pos_venda.ontologia.mv_safra_recuperacao` | metric views | [UC] | 4 | — | 0 | `pos_venda.ontologia.pendencia` |
| `pos_venda.gold.bridge_apolice_cobertura` | pontes | [hipótese] | 3 | apolice_sk, cobertura_sk, papel_cobertura | 0 | `pos_venda.silver.pendencia_atual` |

## Espaços Genie

| Espaço | Ativos da linhagem | Perguntas de avaliação | Exemplos de SQL |
|---|---|---|---|
| Pós-venda · Diretor financeiro (visão executiva) | 4 | 16 | 9 |
| Pós-venda · Analista financeiro (cobrança e recuperação) | 6 | 14 | 8 |
| DQX Studio — DQ Results | 1 | 38 | 30 |

## Decisão do dono (D-007, G0)

Já existe modelo dimensional a partir desta base. O agente não escolhe: o dono decide entre

- **A · Avaliar o que existe (assessment):** compara cada fato e dimensão com as práticas do framework e lista o que melhorar, sem construir nada.
  - Como: `python3 governanca/linhagem_base.py avaliar --saida <pasta>`
  - Custo: só API; nenhum objeto novo.
- **B · Gerar tudo novo e comparar:** o framework constrói o modelo dele em schemas próprios (E1 a E6) e compara com o existente: estrutura, chaves, totais, métricas e Genie.
  - Como: `depois do E3: python3 governanca/linhagem_base.py comparar --saida <pasta> --novo <catalogo.schema> --executar`
  - Custo: o caminho inteiro do spec, mais a comparação no warehouse.
- **C · Seguir do zero, sem olhar o existente:** constrói o modelo do framework e não compara; registre em D-007 por que o existente não serve de régua.
  - Como: `seguir o spec a partir do G0`
  - Custo: o caminho inteiro do spec.

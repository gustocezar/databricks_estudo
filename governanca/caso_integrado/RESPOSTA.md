# Caso integrado · a pergunta da diretoria respondida da gold

> Gerado por `governanca/caso_integrado.py conferir --gravar`. Não edite: rode de novo.

**Pergunta:** quantos clientes ativos temos, em quais produtos, quantas parcelas foram pagas e quantos clientes
estão inadimplentes hoje, com evidência?

**Foto de referência:** 09/01/2027 (a mais recente da carteira). **A conta fecha:** sim (12 de 12 conferências).

## Resposta

| Pergunta | Resposta | Definição |
|---|---|---|
| Clientes ativos | 92.884 de 107.878 na carteira | ao menos uma apólice com `status_apolice = 'ATIVA'` (a carteira são os clientes com parcela nas fatos) |
| Produtos | 22 na carteira (21 cadastrados) | produtos com parcela nas fatos |
| Parcelas pagas | 384.241, R$ 47.321.709,37 | baixas em `fact_baixa`, todo o período |
| Inadimplentes hoje | 91.805 clientes (79.868 com apólice ativa), 265.252 pendências, R$ 33.213.719,68 | ao menos uma pendência na foto mais recente; saldo semiaditivo, só a foto do dia |

## Por categoria de produto

Clientes ativos somados por categoria passam do total quando o cliente tem apólices em mais de uma categoria.

| Categoria | Produtos | Clientes ativos | Parcelas pagas | Valor pago (R$) | Pendências em aberto | Saldo (R$) |
|---|---:|---:|---:|---:|---:|---:|
| TEMPORARIO | 6 | 59.292 | 192.833 | 17.945.915,09 | 132.627 | 12.599.394,17 |
| VITALICIO | 2 | 12.324 | 38.490 | 7.872.615,83 | 26.761 | 5.538.504,31 |
| FAMILIAR | 2 | 16.936 | 53.136 | 6.818.452,71 | 36.844 | 4.778.456,23 |
| DOENCAS_GRAVES | 2 | 9.996 | 30.536 | 4.776.762,47 | 20.851 | 3.345.652,30 |
| PREMIUM | 2 | 8.770 | 26.987 | 3.814.136,93 | 18.560 | 2.660.079,52 |
| RESGATAVEL | 3 | 6.407 | 19.514 | 3.595.059,42 | 13.476 | 2.467.210,25 |
| RENDA | 3 | 7.615 | 22.732 | 2.497.473,11 | 16.111 | 1.820.729,86 |
| SEM CATEGORIA | 1 | 29 | 13 | 1.293,81 | 22 | 3.693,04 |
| FORA DA DIMENSÃO | 1 | 2 | 0 | 0,00 | 0 | 0,00 |

## Conferências (a conta fecha)

| # | O que confere | Esperado | Obtido | |
|---|---|---:|---:|---|
| C1 | clientes ativos + sem apólice ativa = clientes da carteira | 107.878,00 | 107.878,00 | ok |
| C2 | inadimplentes ativos cabem nos inadimplentes | 91.805,00 | 91.805,00 | ok |
| C3 | soma por categoria das parcelas pagas = total | 384.241,00 | 384.241,00 | ok |
| C4 | soma por categoria do valor pago = total | 47.321.709,37 | 47.321.709,37 | ok |
| C5 | soma por categoria das pendências em aberto = total | 265.252,00 | 265.252,00 | ok |
| C6 | soma por categoria do saldo em aberto = total | 33.213.719,68 | 33.213.719,68 | ok |
| C7 | nenhuma pendência em aberto na foto já foi paga | 0,00 | 0,00 | ok |
| C8 | nenhuma parcela paga duas vezes | 0,00 | 0,00 | ok |
| C9 | inadimplentes = KPI clientes_com_pendencia (ficha P52) | 91.805,00 | 91.805,00 | ok |
| C10 | pendencias_em_aberto = KPI pendencias_em_aberto (ficha P52) | 265.252,00 | 265.252,00 | ok |
| C11 | saldo_em_aberto = KPI saldo_em_aberto (ficha P52) | 33.213.719,68 | 33.213.719,68 | ok |
| C12 | valor_pago = KPI valor_recuperado (ficha P52) | 47.321.709,37 | 47.321.709,37 | ok |

## Achados (não reprovam; a explicação é medida)

| # | O quê | Quantos | Explicação |
|---|---|---:|---|
| A1 | baixas de pendência que nunca apareceu numa foto | 372 | 350 com a entrada NOVA barrada na quarentena da silver, e 22 com a NOVA barrada sem id (`pendencia_id_nulo`, I05; achada pela apólice e parcela): a pendência não chegou à foto, o pagamento chegou |
| A2 | clientes das fatos fora da dim_cliente | 30 | 30 são a chave digitada errado na NOVA e corrigida depois (I34, sufixo -ERR na silver) |
| A3 | apólices das fatos fora da dim_apolice | 20 | 19 pela mesma causa (I34) e 1 por uma atualização sem número de apólice que passou a barreira (I19: o estado atual ficou sem apólice); sem a apólice, o cliente conta como sem apólice ativa |
| A4 | produtos das fatos fora da dim_produto | 1 | 1 pela mesma causa (I34); aparece como FORA DA DIMENSÃO |

Fontes: `pos_venda.gold` (fatos `fact_pagamento_pendente_snapshot` e `fact_baixa`; dimensões `dim_apolice`, `dim_cliente`, `dim_produto`), as fichas dos KPIs (`governanca/kpis.py`, P52) e os incidentes de `carga_diaria/gerar_carga.py`.

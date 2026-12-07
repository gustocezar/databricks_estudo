# Fichas dos KPIs · observabilidade semântica (P52)

Gerado por `python3 governanca/kpis.py gerar`: não edite. Cada KPI é conferido todo dia em cada consumidor, no
mesmo contexto; a diferença para a referência aparece em `pos_venda.ontologia.v_kpi_divergencias`.

| KPI | Unidade | Aditividade | Contexto | Referência | Consumidores |
|---|---|---|---|---|---|
| Saldo em aberto | BRL | semiaditivo | foto mais recente (o último dia da carteira) | gold | gold, metric_view, painel, powerbi, genie |
| Pendências em aberto | quantidade | semiaditivo | foto mais recente (o último dia da carteira) | gold | gold, metric_view, painel, powerbi, genie |
| Percentual do saldo acima de 60 dias | percentual | não aditivo (razão) | foto mais recente (o último dia da carteira) | gold | gold, metric_view, painel, powerbi, genie |
| Ticket médio da pendência | BRL | não aditivo (razão) | foto mais recente (o último dia da carteira) | gold | gold, metric_view, painel, powerbi |
| Multa e juros em aberto | BRL | semiaditivo | foto mais recente (o último dia da carteira) | gold | gold, metric_view, painel, powerbi |
| Clientes com pendência | quantidade | não aditivo (contagem distinta) | foto mais recente (o último dia da carteira) | gold | gold, metric_view, painel, genie |
| Valor recuperado | BRL | aditivo | todo o período | gold | gold, metric_view, painel, powerbi |
| Taxa de recuperação | percentual | não aditivo (razão) | todo o período (todas as safras) | metric_view | metric_view, painel, powerbi |
| Taxa de barrados | percentual | não aditivo (razão) | todo o período | gold | gold, metric_view, painel, powerbi |

## Saldo em aberto (`saldo_em_aberto`)

- **Definição:** Quanto os clientes devem hoje: parcelas pendentes mais multa e juros, na foto do dia.
- **Fórmula:** soma de valor_total_pendente na foto mais recente; nunca some dias diferentes.
- **Unidade:** BRL; **aditividade:** semiaditivo; **contexto:** foto mais recente (o último dia da carteira).
- **Medida governada:** `pos_venda.ontologia.mv_carteira_em_aberto`, medida `Saldo em aberto`.
- **Dono:** `financeiro_pos_venda`; **versão:** 1, desde 2026-12-07.
- **Testes:** paridade diária entre gold, metric_view, painel, powerbi, genie, com referência em `gold`; a resposta da própria Genie é julgada contra o gabarito por `genie.py avaliar`.

## Pendências em aberto (`pendencias_em_aberto`)

- **Definição:** Parcelas pendentes na foto do dia.
- **Fórmula:** contagem de linhas da fato na foto mais recente.
- **Unidade:** quantidade; **aditividade:** semiaditivo; **contexto:** foto mais recente (o último dia da carteira).
- **Medida governada:** `pos_venda.ontologia.mv_carteira_em_aberto`, medida `Pendências em aberto`.
- **Dono:** `financeiro_pos_venda`; **versão:** 1, desde 2026-12-07.
- **Testes:** paridade diária entre gold, metric_view, painel, powerbi, genie, com referência em `gold`; a resposta da própria Genie é julgada contra o gabarito por `genie.py avaliar`.

## Percentual do saldo acima de 60 dias (`pct_saldo_acima_60_dias`)

- **Definição:** Indicador de risco: parte do saldo com mais de 60 dias de atraso.
- **Fórmula:** saldo com dias_atraso > 60 dividido pelo saldo em aberto, na foto mais recente.
- **Unidade:** percentual; **aditividade:** não aditivo (razão); **contexto:** foto mais recente (o último dia da carteira).
- **Medida governada:** `pos_venda.ontologia.mv_carteira_em_aberto`, medida `Percentual do saldo acima de 60 dias`.
- **Dono:** `financeiro_pos_venda`; **versão:** 1, desde 2026-12-07.
- **Testes:** paridade diária entre gold, metric_view, painel, powerbi, genie, com referência em `gold`; a resposta da própria Genie é julgada contra o gabarito por `genie.py avaliar`.

## Ticket médio da pendência (`ticket_medio_pendencia`)

- **Definição:** Valor médio de uma pendência em aberto.
- **Fórmula:** saldo em aberto dividido por pendências em aberto, na foto mais recente.
- **Unidade:** BRL; **aditividade:** não aditivo (razão); **contexto:** foto mais recente (o último dia da carteira).
- **Medida governada:** `pos_venda.ontologia.mv_carteira_em_aberto`, medida `Ticket médio da pendência`.
- **Dono:** `financeiro_pos_venda`; **versão:** 1, desde 2026-12-07.
- **Testes:** paridade diária entre gold, metric_view, painel, powerbi, com referência em `gold`.

## Multa e juros em aberto (`multa_juros_em_aberto`)

- **Definição:** Encargos por atraso acumulados nas pendências em aberto.
- **Fórmula:** soma de valor_multa + valor_juros na foto mais recente.
- **Unidade:** BRL; **aditividade:** semiaditivo; **contexto:** foto mais recente (o último dia da carteira).
- **Medida governada:** `pos_venda.ontologia.mv_carteira_em_aberto`, medida `Multa e juros em aberto`.
- **Dono:** `financeiro_pos_venda`; **versão:** 1, desde 2026-12-07.
- **Testes:** paridade diária entre gold, metric_view, painel, powerbi, com referência em `gold`.

## Clientes com pendência (`clientes_com_pendencia`)

- **Definição:** Clientes com ao menos uma pendência em aberto, pela chave substituta (sem dado pessoal).
- **Fórmula:** contagem distinta de cliente_sk na foto mais recente.
- **Unidade:** quantidade; **aditividade:** não aditivo (contagem distinta); **contexto:** foto mais recente (o último dia da carteira).
- **Medida governada:** `pos_venda.ontologia.mv_carteira_em_aberto`, medida `Clientes com pendência`.
- **Dono:** `financeiro_pos_venda`; **versão:** 1, desde 2026-12-07.
- **Testes:** paridade diária entre gold, metric_view, painel, genie, com referência em `gold`; a resposta da própria Genie é julgada contra o gabarito por `genie.py avaliar`.

## Valor recuperado (`valor_recuperado`)

- **Definição:** Quanto foi pago nas baixas de pendências.
- **Fórmula:** soma de valor_pago das baixas.
- **Unidade:** BRL; **aditividade:** aditivo; **contexto:** todo o período.
- **Medida governada:** `pos_venda.ontologia.mv_recuperacao`, medida `Valor recuperado`.
- **Dono:** `financeiro_pos_venda`; **versão:** 1, desde 2026-12-07.
- **Testes:** paridade diária entre gold, metric_view, painel, powerbi, com referência em `gold`.

## Taxa de recuperação (`taxa_recuperacao`)

- **Definição:** Parte das pendências que entraram e já foram pagas.
- **Fórmula:** pendências pagas da safra dividido por pendências que entraram.
- **Unidade:** percentual; **aditividade:** não aditivo (razão); **contexto:** todo o período (todas as safras).
- **Medida governada:** `pos_venda.ontologia.mv_safra_recuperacao`, medida `Taxa de recuperação`.
- **Dono:** `financeiro_pos_venda`; **versão:** 1, desde 2026-12-07.
- **Testes:** paridade diária entre metric_view, painel, powerbi, com referência em `metric_view`.

## Taxa de barrados (`taxa_barrados`)

- **Definição:** Parte dos eventos do sistema de origem que a barreira de qualidade segurou.
- **Fórmula:** eventos barrados dividido por eventos recebidos.
- **Unidade:** percentual; **aditividade:** não aditivo (razão); **contexto:** todo o período.
- **Medida governada:** `pos_venda.ontologia.mv_qualidade_dados`, medida `Taxa de barrados`.
- **Dono:** `financeiro_pos_venda`; **versão:** 1, desde 2026-12-07.
- **Testes:** paridade diária entre gold, metric_view, painel, powerbi, com referência em `gold`.

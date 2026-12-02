# Rascunhos para o dono

> 30/11/2026. Versões prontas dos itens do [backlog](../BACKLOG.md) que dependem de outro dono, de um gatilho ou de uma
> decisão sua. **Nada aqui foi aplicado no workspace.** Cada arquivo diz quem aplica, como e como conferir. Quando um
> item for resolvido, o rascunho sai daqui e o CHANGELOG registra o que foi feito.

| Item | Rascunho | Quem aplica | O que já está provado |
|---|---|---|---|
| CF-USO03 (22 views quebradas) | [conserto_views_billing.sql](conserto_views_billing.sql) | dono de `finops.observability` e `workspace.default` | as 22 definições compilam hoje se as 2 views base forem recriadas ([prova](prova_conserto_views.json)) |
| CF-DOC01 (56 ativos sem descrição) | 22 no conserto acima e 34 em [descricoes_outros_donos.sql](descricoes_outros_donos.sql) | dono de cada catálogo | os 56 nomes batem com `pendencias` de 30/11 |
| C02, C09 e CF-PLT05 (tags) | [C02_C09_PLT05_tags.md](C02_C09_PLT05_tags.md) | você (conta, job do app e warehouse) | C09 aplicado em 30/11; o PLT05 é recusado no Free Edition (L116); o C02 continua com você |
| C03, com CF-PLT03 e CF-PLT06 | [C03_pedido_observabilidade.md](C03_pedido_observabilidade.md) | dono do bundle de observabilidade | custo e durações medidos em 30/11 |
| C07 e D02 (Power BI) | [C07_D02_power_bi.md](C07_D02_power_bi.md) | você, no Windows ou no Fabric | — |
| D01 (vigência na barreira) | [D01_vigencia_barreira.md](D01_vigencia_barreira.md) | o loop ou uma sessão, quando houver a versão 2 de uma regra de erro | — |
| C14 e D04 (o loop no framework e nos decks) | [C14_D04_loop_no_framework.md](C14_D04_loop_no_framework.md) | sessão com você, depois de 7 relatórios | — |
| C08 (spec numa base real) | [C08_base_real.md](C08_base_real.md) | sessão com você | — |
| C17 (app de prontidão) e C18 (linhagem externa; descartado em 02/12) | [C17_C18_app_e_linhagem.md](C17_C18_app_e_linhagem.md) | você | efeito estimado de cada PR na nota; o metastore é da Databricks (`System user`), então ninguém no workspace concede o privilégio |
| C04, C13, C15, C16 e PLT05 (C04, PLT05 e C16 aplicados em 02/12; C13 como proposta) | [C04_C13_C15_C16_PLT05.md](C04_C13_C15_C16_PLT05.md) | você | leituras dos legados em 30 dias, duplicatas (0,62%) e prazo das baixas medidos no bronze, tags da quarentena lidas |

## As 22 views quebradas: causa e conserto

- **Causa:** duas views base, `finops.observability.v_focus_cost_usage` e `workspace.default.vw_billing_custo_usd`,
  selecionam o `usage_metadata` inteiro de `system.billing.usage`. A view guarda o tipo do STRUCT da época em que foi
  criada. A tabela de sistema ganhou subcampos, e o cast falha nas 2 e em todas as 20 que dependem delas.
- **Conserto:** recriar as 22 na ordem de dependência, com a definição atual e `WITH SCHEMA EVOLUTION`. Com isso, a view
  acompanha as mudanças de tipo da origem e não quebra de novo. O roteiro também grava a descrição de cada uma (DOC01).
- **Prova, sem gravar nada (30/11):**
  - `DESCRIBE QUERY` de cada definição, com as dependências quebradas trocadas por CTEs com a definição delas;
  - as 22 falham hoje e as 22 compilam com o conserto;
  - a cláusula `WITH SCHEMA EVOLUTION` é reconhecida: o teste numa view temporária devolveu
    `TEMPORARY_VIEW_WITH_SCHEMA_BINDING_MODE`, que é a recusa para view temporária, não erro de sintaxe.
- **Como aplicar:** quem é dono roda o arquivo inteiro no SQL editor, de cima para baixo (ele tem os `USE CATALOG` e
  `USE SCHEMA`). Depois, a sonda das 06:45 deve mostrar a USO03 em 100%.

As 8 views do `main.dqx_studio_tmp` que também não respondem são temporárias do app DQX Studio e não contam na USO03.

## Como foi gerado

Os SQL saíram das definições lidas em `information_schema.views` e das pendências de `pos_venda.conformidade` de 30/11.
As descrições são em pt-BR e descrevem o que a view faz, lido da definição. Revise com o dono antes de aplicar.

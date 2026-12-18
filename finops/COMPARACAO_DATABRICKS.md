# Nosso custo × as tabelas de custo do Databricks

> Medido em **18/12/2026**, só com leitura, a preço de lista. As duas tabelas estão em **Beta**.
> Fontes: [cost](https://docs.databricks.com/aws/en/admin/system-tables/cost) e
> [attributed_cost](https://docs.databricks.com/aws/en/admin/system-tables/attributed-cost).

## Resposta curta

1. **O total está certo.** O nosso custo de lista bate com `system.billing.cost` em todos os registros de uso.
2. **O rateio do SQL responde a outra pergunta.** O nosso divide a hora inteira do warehouse entre as consultas, com o
   tempo parado junto. O `attributed_cost` conta só o tempo de trabalho: cerca de 10% do que o warehouse custou.
3. **Três pontos nossos a corrigir,** na seção "O que fazer". Os três foram corrigidos no mesmo dia.

## Total por produto: bate

| Conferência | Resultado |
|---|---|
| Registros de `system.billing.usage` com par em `cost` | 38.024 de 38.024, em 12 produtos |
| Registros com diferença acima de US$ 0,000001 | 0 |
| Custo de lista | US$ 1.768,15 nos dois |
| Registros só em `cost` | 38, todos de 18/12 (US$ 3,99): ainda não tinham chegado em `usage` |
| Genie sem preço na nossa base | 317 registros de `GENIE_FREE_USAGE`: o Databricks também dá custo zero |
| Custo efetivo | antes, US$ 53,46 a mais aqui, pela promoção de 50% no Lakebase; **corrigido:** a visão agora lê o valor do Databricks |

## SQL por consulta: duas perguntas diferentes

Período comum: 18/11, 23h, a 12/12, 19h.

| Medida | Nosso rateio | `attributed_cost` |
|---|---|---|
| Custo | US$ 388,53 | US$ 37,10 |
| Consultas com custo | 28.720 | 10.123 |
| O que entra | a hora inteira do warehouse, com o tempo parado | só o tempo de execução das tarefas |

| Projeto | Nosso | Parte | Databricks | Parte |
|---|---|---|---|---|
| observabilidade-framework | US$ 186,51 | 48,3% | US$ 14,80 | 39,9% |
| pos_venda | US$ 144,56 | 37,4% | US$ 18,35 | 49,5% |
| não atribuído | US$ 55,39 | 14,3% | US$ 3,95 | 10,7% |

| Origem | Nosso | Parte | Databricks | Parte |
|---|---|---|---|---|
| Alerta SQL | US$ 162,69 | 42,1% | US$ 2,37 | 6,4% |
| CLI/SDK | US$ 155,21 | 40,2% | US$ 30,05 | 81,0% |
| Genie | US$ 20,63 | 5,3% | US$ 3,11 | 8,4% |
| Painel AI/BI | US$ 4,28 | 1,1% | US$ 0,04 | 0,1% |

As outras origens (App, Catalog Explorer e Outro) ficam fora desta tabela, e as partes não somam 100%.

**Por que diferem:**

- **Tempo parado.** O warehouse espera 10 minutos antes de desligar. De 19/11 a 16/12, ele custou US$ 445,92 ligado e
  US$ 45,43 trabalhando.
- **Alertas.** Um alerta roda em segundos, mas acorda o warehouse. De 19/11 a 04/12, 321 execuções com erro receberam
  US$ 93,86 no nosso rateio e nada no do Databricks. A causa, o alerta de queries lentas, foi corrigida em 05/12 (C28).
- **Consultas sem tarefa.** Nenhuma consulta com tempo de tarefa zero tem registro lá: comandos de metadados, resultado
  em cache e erro antes de executar. A documentação só cita o cache; o resto é o que medimos.

**Qual usar:**

| Pergunta | Use |
|---|---|
| Quanto o projeto paga, com a conta fechando no total | o nosso rateio |
| Que consulta vale otimizar | `attributed_cost` |
| Quanto se ganha juntando agendas ou baixando a espera do warehouse | a diferença entre os dois |

## O que fazer

| # | Achado | Efeito | Proposta |
|---|---|---|---|
| 1 | O job do rateio está pausado, e a tabela parou em 12/12, às 19h | US$ 66,96 de SQL até 18/12 sem dono por consulta e projeto; o total geral está certo | **feito em 18/12:** tabela refeita e agenda das 07:00 ligada |
| 2 | O tempo parado aparece como custo da consulta | a lista de consultas caras aponta o alerta, e não a espera | **feito em 18/12:** o rateio, a `uso_consultas_diario` e o painel mostram `custo_ativo_usd` e `custo_parado_usd`; o total não mudou |
| 3 | `EffectiveCost` ignora a promoção do Lakebase | US$ 53,46 a mais no custo efetivo | **feito em 18/12:** lê `effective_cost` de `system.billing.cost`; registro que ainda não chegou lá usa a conta antiga |

**Depois da separação,** de 18/11, 23h, a 18/12: US$ 464,41 de SQL, dos quais US$ 45,79 trabalhando e US$ 415,88 parado. O
resto são 46 linhas de horas que o Databricks ainda não publicou: ficam vazias, e não zero, até a atualização seguinte.

**Limite do custo ativo.** Em 71 consultas, o Databricks dá um custo ativo maior que a parte da hora que coube a elas (US$ 0,29 no
total), quase sempre porque o custo da hora ainda não tinha chegado. O ativo não passa do custo da consulta, e por isso fica
um pouco abaixo do `attributed_cost`: US$ 42,62 de US$ 42,75 até D-2.

As tabelas são Beta: devem complementar a nossa base, não substituir. O `attributed_cost` só tem dados desde 18/11
neste workspace e, pela documentação, chega em até 24 horas.

## Como repetir

Total, registro a registro:

```sql
WITH p AS (
  SELECT sku_name, usage_unit, cloud, price_start_time, coalesce(price_end_time, TIMESTAMP '2999-12-31') AS fim,
    CAST(pricing.default AS DECIMAL(30, 15)) AS preco
  FROM system.billing.list_prices WHERE currency_code = 'USD'),
c AS (SELECT related_usage_record_id AS id, sum(list_cost) AS deles FROM system.billing.cost GROUP BY ALL)
SELECT u.billing_origin_product, count(*) AS registros, count(c.id) AS com_par,
  sum(u.usage_quantity * p.preco) AS nosso, sum(c.deles) AS deles,
  count_if(abs(u.usage_quantity * p.preco - c.deles) > 0.000001) AS diferencas
FROM system.billing.usage u
LEFT JOIN p ON p.sku_name = u.sku_name AND p.usage_unit = u.usage_unit AND p.cloud = u.cloud
  AND u.usage_end_time > p.price_start_time AND u.usage_end_time <= p.fim
LEFT JOIN c ON c.id = u.record_id
GROUP BY ALL;
```

SQL, consulta a consulta (troque `projeto` por `origem` para a outra tabela):

```sql
SELECT r.projeto, sum(r.custo_lista_usd) AS nosso, sum(a.active_usage_list_cost) AS deles,
  count(r.statement_id) AS consultas, count(a.record_id) AS com_par
FROM pos_venda.finops.rateio_sql_consulta r
LEFT JOIN system.billing.attributed_cost a ON a.usage_metadata.sql.statement_id = r.statement_id
WHERE r.hora >= TIMESTAMP '2026-11-18 23:00:00' AND r.hora < TIMESTAMP '2026-12-12 20:00:00'
GROUP BY ALL;
```

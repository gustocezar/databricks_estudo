# Rascunho · pedido ao dono do bundle de observabilidade (C03, com PLT03 e PLT06)

> **02/12/2026: os itens 1 e 2 foram feitos a pedido do dono, pela API** (alerta a cada 6 horas com janela de 6 horas;
> rightsizing pausado). O item 3, os timeouts, continua pendente (CF-PLT03-fora). Detalhes no CHANGELOG de 02/12 e na
> L121.

> 30/11/2026. Texto pronto para mandar a quem responde pelo bundle `observabilidade-framework`. O pos_venda só lê o
> bundle (decisão em vigor no [AGENTS.md](../../AGENTS.md)). Os números saíram de `pos_venda.finops` e de
> `system.lakeflow` em 30/11; a avaliação completa está em
> [AVALIACAO_OBSERVABILIDADE.md](../../conformidade/AVALIACAO_OBSERVABILIDADE.md).

---

**Assunto:** 3 ajustes no bundle `observabilidade-framework` para reduzir custo e falha no Free Edition

Olá. A conformidade do pos_venda mede os jobs e os alertas do workspace todo dia. Três pontos do bundle de
observabilidade aparecem como pendência, e os três são ajustes de configuração:

1. **Alerta "[Observabilidade] Alerta - Queries Lentas (> 5 min)" roda 24 vezes por dia.**
   - Nos últimos 30 dias, as consultas dos alertas do bundle custaram **US$ 97,99** (338 consultas), a preço de lista.
     É **43%** de todo o custo do warehouse no período (US$ 226,95).
   - Cada disparo acorda o warehouse, que fica ligado até o auto-stop de 10 minutos. Numa hora em que só o alerta
     roda, a hora inteira fica com ele.
   - **Pedido:** espaçar para até 4 disparos por dia (por exemplo 06:00, 12:00, 18:00 e 23:00), ou pausar enquanto o
     workspace for Free Edition.
2. **Job "Rightsizing Semanal — Clusters" falha em toda execução.**
   - As 2 execuções dos últimos 60 dias terminaram sem sucesso. Na avaliação de 23/11, o erro era
     `NameError: name 'null' is not defined`. No Free Edition não há cluster clássico para dimensionar.
   - **Pedido:** pausar a agenda. Consertar o notebook só quando houver cluster clássico.
3. **Seis jobs sem timeout** (`timeout_seconds = 0`).
   - Um job travado fica rodando até alguém perceber, e no Free Edition isso gasta a cota do dia.
   - **Pedido:** definir `timeout_seconds` no bundle. A proposta é 3 vezes a maior duração dos últimos 60 dias,
     arredondada para cima, com mínimo de 10 minutos:

   | Job | Execuções (60 dias) | Maior duração | Timeout proposto |
   |---|---|---|---|
   | Materializacao Diaria — System Tables | 12 | 17 min | 3600 s |
   | Deteccao de Anomalias — Audit e Seguranca | 13 | 2 min | 600 s |
   | Auto-Triagem de Falhas de Job | 11 | 2 min | 600 s |
   | Relatorio Executivo Semanal | 2 | 1 min 22 s | 600 s |
   | Rightsizing Semanal — Clusters | 2 | 1 min 16 s | 600 s (ou pausar, item 2) |
   | Aplica Views — System Tables (multi-regiao) | 0 (sem agenda) | — | 1800 s |

Os três ajustes são no `databricks.yml` ou nos `resources/` do bundle, seguidos de `bundle deploy`. Depois do deploy, a
sonda das 06:45 confere sozinha: a PLT03 e a PLT06 devem chegar a 100%.

Se quiser, a conformidade também acompanha as 22 views do `finops.observability` que pararam de responder. Há um
roteiro de conserto pronto e provado sem gravar nada (`noturno/rascunhos/conserto_views_billing.sql`).

---

## Como conferir depois da resposta

```bash
python3 conformidade/gerar_conformidade.py conferir
python3 noturno/noturno.py backlog coletar
```

PLT03 e PLT06 somem de `pos_venda.conformidade.pendencias`, e os itens `CF-PLT03-fora` e `CF-PLT06-fora` viram
"feito" sozinhos na coleta.

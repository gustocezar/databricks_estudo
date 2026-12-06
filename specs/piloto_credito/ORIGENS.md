# Bases de origem e desenho do modelo · piloto_credito

> Preenchido no G0 (T0.0), antes de qualquer outra tarefa. Contrato: [SPEC § 10 e 11](../aplicar-base-bruta/SPEC.md).
> **Só apelidos aqui.** O nome real de cada base fica em `specs/.local/origens.yml`, fora do Git (R10). O agente
> nunca escolhe a base sozinho (R9).
>
> Piloto C08: base **fictícia** de carteira de crédito, gerada por
> [`base_ficticia.py`](../aplicar-base-bruta/base_ficticia.py) a pedido do dono (05/12/2026). O gabarito dos defeitos
> plantados fica no gerador e **não** é lido nas etapas de descoberta: o grão e a chave saem da T1.2.

## Bases

| Apelido | O que registra | Papel (fato, dimensão ou os dois) | Grão (uma linha = …) | Chave natural | Chegada (eventos ou foto) e frequência | Dono (área) |
|---|---|---|---|---|---|---|
| `origem_a` | cadastro de clientes | dimensão | a descobrir (T1.2) | a descobrir (T1.2) | carga completa | crédito (fictício) |
| `origem_b` | contratos de crédito (produto, taxa, prazo, parcela) | dimensão | a descobrir (T1.2) | a descobrir (T1.2) | carga completa | crédito (fictício) |
| `origem_c` | posição diária das parcelas em aberto | fato (foto) | a descobrir (T1.2) | a descobrir (T1.2) | foto diária, 30 dias | cobrança (fictício) |
| `origem_d` | pagamentos e estornos | fato (transação) | a descobrir (T1.2) | a descobrir (T1.2) | eventos | cobrança (fictício) |

## Desenho escolhido (D-000)

- [ ] **1 · Uma base:** fatos e dimensões saem da mesma base.
- [ ] **2 · Várias bases, um modelo integrado:** dimensões conformadas, e o fato junta as bases com a origem numa coluna.
- [x] **3 · Dimensões compartilhadas, fatos por base:** um fato por base, e as dimensões conformadas entre eles.

**Motivo:** a posição e os pagamentos são processos diferentes (foto do saldo × evento de baixa), com grãos diferentes;
clientes e contratos são cadastros usados pelos dois. As perguntas que cruzam os dois fatos (quanto do saldo em atraso
foi pago) passam pelo contrato e pela data.

## Matriz de barramento (fatos × dimensões)

| Fato (base de origem) | Grão | Data | Cliente | Contrato | Produto |
|---|---|---|---|---|---|
| `fact_posicao_parcela` (`origem_c`) | a descobrir (T1.2) | X (data da foto) | X (pelo contrato) | X | X (pelo contrato) |
| `fact_pagamento` (`origem_d`) | a descobrir (T1.2) | X (data do pagamento) | X (pelo contrato) | X | X (pelo contrato) |

## Relações entre as bases (do `DESCOBERTA.md`)

| Origem · coluna | Destino · coluna | Órfãos [SQL] | Cardinalidade [SQL] | Confirmada pelo dono? |
|---|---|---|---|---|
| `origem_b` · `cliente_id` | `origem_a` · `cliente_id` | 205 (0,84% dos valores) | N:N pela duplicata do cadastro (N:1 sem ela) | não |
| `origem_c` · `contrato_id` | `origem_b` · `contrato_id` | 1.695 (7,81% dos valores) | N:1 | não |
| `origem_d` · `contrato_id` | `origem_b` · `contrato_id` | 0 | N:1 | não |

## Dimensões conformadas

| Dimensão | Base(s) de origem | Chave substituta e chave natural | Regra quando duas bases discordam | Histórico (SCD1 ou SCD2) |
|---|---|---|---|---|
| `dim_cliente` | `origem_a` | a definir na E2 | uma base só | a definir na E2 |
| `dim_contrato` | `origem_b` | a definir na E2 | uma base só | a definir na E2 |
| `dim_data` | gerada | data | — | — |

## Aprovação (G0)

| Data | Quem aprovou | O que foi aprovado (lista, desenho e matriz) |
|---|---|---|
| 06/12/2026 | dono do projeto, no chat | as 4 bases fictícias, os papéis e o desenho 3 |

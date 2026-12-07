# Bases de origem e desenho do modelo · piloto_sinistros

> Preenchido no G0 (T0.0), antes de qualquer outra tarefa. Contrato: [SPEC § 10 e 11](../aplicar-base-bruta/SPEC.md).
> **Só apelidos aqui.** O nome real de cada base fica em `specs/.local/origens.yml`, fora do Git (R10). O agente
> nunca escolhe a base sozinho (R9).

## Bases

| Apelido | O que registra | Papel (fato, dimensão ou os dois) | Grão (uma linha = …) | Chave natural | Chegada (eventos ou foto) e frequência | Dono (área) |
|---|---|---|---|---|---|---|
| `origem_e` | avisos de sinistro de seguro de vida | fato (evento de aviso) | uma linha por sinistro_id (T1.2) | sinistro_id (76 duplicadas) | carga completa | regulação de sinistros (fictício) |
| `origem_f` | indenizações pagas | fato (transação) | uma linha por indenizacao_id (T1.2) | indenizacao_id (30 duplicadas) | eventos | pagamento de indenizações (fictício) |

## Desenho escolhido (D-000)

- [ ] **1 · Uma base:** fatos e dimensões saem da mesma base.
- [ ] **2 · Várias bases, um modelo integrado:** dimensões conformadas, e o fato junta as bases com a origem numa coluna.
- [ ] **3 · Dimensões compartilhadas, fatos por base:** um fato por base, e as dimensões conformadas entre eles.

**Motivo:** não se aplica nesta prova. O dono escolheu só regras e qualidade (D-008, G11): sem medalhão, não há fato nem dimensão a desenhar. A matriz abaixo fica em branco de propósito.

## Matriz de barramento (fatos × dimensões)

Uma linha por fato, uma coluna por dimensão, X onde o fato usa a dimensão. As perguntas que cruzam fatos passam pelas
colunas com X nas duas linhas.

| Fato (base de origem) | Grão | Data | Cliente | Apólice | Produto | … |
|---|---|---|---|---|---|---|
| `fact_<processo>` (`origem_a`) | | X | | | | |

## Relações entre as bases (do `DESCOBERTA.md`)

| Origem · coluna | Destino · coluna | Órfãos [SQL] | Cardinalidade [SQL] | Confirmada pelo dono? |
|---|---|---|---|---|
| | | | | |

## Dimensões conformadas

| Dimensão | Base(s) de origem | Chave substituta e chave natural | Regra quando duas bases discordam | Histórico (SCD1 ou SCD2) |
|---|---|---|---|---|
| `dim_<entidade>` | | | | |

## Aprovação (G0)

| Data | Quem aprovou | O que foi aprovado (lista, desenho e matriz) |
|---|---|---|
| | | |

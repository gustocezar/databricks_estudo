# Comparação: modelo existente x modelo novo do framework

> Gerado por `governanca/linhagem_base.py comparar` em 2026-12-02. Estrutura pela API; paridade por SQL só com agregados (linhas, chaves distintas e somas), que roda no warehouse com `--executar`.

Novo: `pos_venda.gold_sql` · existente restrito a `pos_venda.gold`

## Pares

| Existente | Novo | Papel | Colunas em comum | Só no existente | Só no novo | Tipo diferente | PK (exist. → novo) | FKs |
|---|---|---|---|---|---|---|---|---|
| `pos_venda.gold.bridge_apolice_cobertura` | `pos_venda.gold_sql.bridge_apolice_cobertura` | ponte | 100% | 0 | 0 | 0 | apolice_sk, cobertura_sk, papel_cobertura → — | 0 → 0 |
| `pos_venda.gold.dim_apolice` | `pos_venda.gold_sql.dim_apolice` | dimensao | 100% | 0 | 0 | 0 | apolice_sk → — | 0 → 0 |
| `pos_venda.gold.dim_cliente` | `pos_venda.gold_sql.dim_cliente` | dimensao | 100% | 0 | 0 | 0 | cliente_sk → — | 0 → 0 |
| `pos_venda.gold.dim_cobertura` | `pos_venda.gold_sql.dim_cobertura` | dimensao | 100% | 0 | 0 | 0 | cobertura_sk → — | 0 → 0 |
| `pos_venda.gold.dim_corretor` | `pos_venda.gold_sql.dim_corretor` | dimensao | 100% | 0 | 0 | 0 | corretor_sk → — | 0 → 0 |
| `pos_venda.gold.dim_data` | `pos_venda.gold_sql.dim_data` | dimensao | 100% | 0 | 0 | 0 | data_sk → — | 0 → 0 |
| `pos_venda.gold.dim_faixa_atraso` | `pos_venda.gold_sql.dim_faixa_atraso` | dimensao | 100% | 0 | 0 | 0 | faixa_atraso_sk → — | 0 → 0 |
| `pos_venda.gold.dim_forma_pagamento` | `pos_venda.gold_sql.dim_forma_pagamento` | dimensao | 100% | 0 | 0 | 0 | forma_pagamento_sk → — | 0 → 0 |
| `pos_venda.gold.dim_motivo_pendencia` | `pos_venda.gold_sql.dim_motivo_pendencia` | dimensao | 100% | 0 | 0 | 0 | motivo_pendencia_sk → — | 0 → 0 |
| `pos_venda.gold.dim_periodicidade` | `pos_venda.gold_sql.dim_periodicidade` | dimensao | 100% | 0 | 0 | 0 | periodicidade_sk → — | 0 → 0 |
| `pos_venda.gold.dim_ponto_venda` | `pos_venda.gold_sql.dim_ponto_venda` | dimensao | 100% | 0 | 0 | 0 | ponto_venda_sk → — | 0 → 0 |
| `pos_venda.gold.dim_produto` | `pos_venda.gold_sql.dim_produto` | dimensao | 100% | 0 | 0 | 0 | produto_sk → — | 0 → 0 |
| `pos_venda.gold.dim_status_cobranca` | `pos_venda.gold_sql.dim_status_cobranca` | dimensao | 80% | 1 | 0 | 0 | status_cobranca_sk → — | 0 → 0 |
| `pos_venda.gold.fact_pagamento_pendente_snapshot` | `pos_venda.gold_sql.fact_pagamento_pendente` | fato | 73% | 6 | 3 | 0 | data_referencia_sk, pendencia_id → — | 17 → 0 |

## Paridade dos números

- `pos_venda.gold.bridge_apolice_cobertura` x `pos_venda.gold_sql.bridge_apolice_cobertura` (rodar com `--executar`):
  - `SELECT count(*) AS linhas, count(DISTINCT apolice_sk, cobertura_sk, papel_cobertura) AS chaves FROM pos_venda.gold.bridge_apolice_cobertura`
  - `SELECT count(*) AS linhas FROM pos_venda.gold_sql.bridge_apolice_cobertura`
- `pos_venda.gold.dim_apolice` x `pos_venda.gold_sql.dim_apolice` (rodar com `--executar`):
  - `SELECT count(*) AS linhas, count(DISTINCT apolice_sk) AS chaves, CAST(sum(capital_segurado_total) AS DECIMAL(38,2)) AS soma_capital_segurado_total, CAST(sum(valor_premio_periodico) AS DECIMAL(38,2)) AS soma_valor_premio_periodico FROM pos_venda.gold.dim_apolice`
  - `SELECT count(*) AS linhas, CAST(sum(capital_segurado_total) AS DECIMAL(38,2)) AS soma_capital_segurado_total, CAST(sum(valor_premio_periodico) AS DECIMAL(38,2)) AS soma_valor_premio_periodico FROM pos_venda.gold_sql.dim_apolice`
- `pos_venda.gold.dim_cliente` x `pos_venda.gold_sql.dim_cliente` (rodar com `--executar`):
  - `SELECT count(*) AS linhas, count(DISTINCT cliente_sk) AS chaves FROM pos_venda.gold.dim_cliente`
  - `SELECT count(*) AS linhas FROM pos_venda.gold_sql.dim_cliente`
- `pos_venda.gold.dim_cobertura` x `pos_venda.gold_sql.dim_cobertura` (rodar com `--executar`):
  - `SELECT count(*) AS linhas, count(DISTINCT cobertura_sk) AS chaves FROM pos_venda.gold.dim_cobertura`
  - `SELECT count(*) AS linhas FROM pos_venda.gold_sql.dim_cobertura`
- `pos_venda.gold.dim_corretor` x `pos_venda.gold_sql.dim_corretor` (rodar com `--executar`):
  - `SELECT count(*) AS linhas, count(DISTINCT corretor_sk) AS chaves FROM pos_venda.gold.dim_corretor`
  - `SELECT count(*) AS linhas FROM pos_venda.gold_sql.dim_corretor`
- `pos_venda.gold.dim_data` x `pos_venda.gold_sql.dim_data` (rodar com `--executar`):
  - `SELECT count(*) AS linhas, count(DISTINCT data_sk) AS chaves FROM pos_venda.gold.dim_data`
  - `SELECT count(*) AS linhas FROM pos_venda.gold_sql.dim_data`
- `pos_venda.gold.dim_faixa_atraso` x `pos_venda.gold_sql.dim_faixa_atraso` (rodar com `--executar`):
  - `SELECT count(*) AS linhas, count(DISTINCT faixa_atraso_sk) AS chaves FROM pos_venda.gold.dim_faixa_atraso`
  - `SELECT count(*) AS linhas FROM pos_venda.gold_sql.dim_faixa_atraso`
- `pos_venda.gold.dim_forma_pagamento` x `pos_venda.gold_sql.dim_forma_pagamento` (rodar com `--executar`):
  - `SELECT count(*) AS linhas, count(DISTINCT forma_pagamento_sk) AS chaves FROM pos_venda.gold.dim_forma_pagamento`
  - `SELECT count(*) AS linhas FROM pos_venda.gold_sql.dim_forma_pagamento`
- `pos_venda.gold.dim_motivo_pendencia` x `pos_venda.gold_sql.dim_motivo_pendencia` (rodar com `--executar`):
  - `SELECT count(*) AS linhas, count(DISTINCT motivo_pendencia_sk) AS chaves FROM pos_venda.gold.dim_motivo_pendencia`
  - `SELECT count(*) AS linhas FROM pos_venda.gold_sql.dim_motivo_pendencia`
- `pos_venda.gold.dim_periodicidade` x `pos_venda.gold_sql.dim_periodicidade` (rodar com `--executar`):
  - `SELECT count(*) AS linhas, count(DISTINCT periodicidade_sk) AS chaves FROM pos_venda.gold.dim_periodicidade`
  - `SELECT count(*) AS linhas FROM pos_venda.gold_sql.dim_periodicidade`
- `pos_venda.gold.dim_ponto_venda` x `pos_venda.gold_sql.dim_ponto_venda` (rodar com `--executar`):
  - `SELECT count(*) AS linhas, count(DISTINCT ponto_venda_sk) AS chaves FROM pos_venda.gold.dim_ponto_venda`
  - `SELECT count(*) AS linhas FROM pos_venda.gold_sql.dim_ponto_venda`
- `pos_venda.gold.dim_produto` x `pos_venda.gold_sql.dim_produto` (rodar com `--executar`):
  - `SELECT count(*) AS linhas, count(DISTINCT produto_sk) AS chaves FROM pos_venda.gold.dim_produto`
  - `SELECT count(*) AS linhas FROM pos_venda.gold_sql.dim_produto`
- `pos_venda.gold.dim_status_cobranca` x `pos_venda.gold_sql.dim_status_cobranca` (rodar com `--executar`):
  - `SELECT count(*) AS linhas, count(DISTINCT status_cobranca_sk) AS chaves FROM pos_venda.gold.dim_status_cobranca`
  - `SELECT count(*) AS linhas FROM pos_venda.gold_sql.dim_status_cobranca`
- `pos_venda.gold.fact_pagamento_pendente_snapshot` x `pos_venda.gold_sql.fact_pagamento_pendente` (rodar com `--executar`):
  - `SELECT count(*) AS linhas, count(DISTINCT data_referencia_sk, pendencia_id) AS chaves, CAST(sum(valor_juros) AS DECIMAL(38,2)) AS soma_valor_juros, CAST(sum(valor_multa) AS DECIMAL(38,2)) AS soma_valor_multa, CAST(sum(valor_parcela) AS DECIMAL(38,2)) AS soma_valor_parcela, CAST(sum(valor_total_pendente) AS DECIMAL(38,2)) AS soma_valor_total_pendente FROM pos_venda.gold.fact_pagamento_pendente_snapshot`
  - `SELECT count(*) AS linhas, CAST(sum(valor_juros) AS DECIMAL(38,2)) AS soma_valor_juros, CAST(sum(valor_multa) AS DECIMAL(38,2)) AS soma_valor_multa, CAST(sum(valor_parcela) AS DECIMAL(38,2)) AS soma_valor_parcela, CAST(sum(valor_total_pendente) AS DECIMAL(38,2)) AS soma_valor_total_pendente FROM pos_venda.gold_sql.fact_pagamento_pendente`

## Sem par

- existentes: `pos_venda.gold.dim_apolice_versao`, `pos_venda.gold.dim_cliente_versao`, `pos_venda.gold.fact_baixa`
- novos: nenhum

Fora da linhagem desta base, mas no schema existente (vêm de outra fonte): `pos_venda.gold.dim_cobertura`, `pos_venda.gold.dim_data`, `pos_venda.gold.dim_faixa_atraso`, `pos_venda.gold.dim_forma_pagamento`, `pos_venda.gold.dim_motivo_pendencia`, `pos_venda.gold.dim_periodicidade`, `pos_venda.gold.dim_status_cobranca`. Rode `verificar` com essas fontes também, para o assessment enxergá-las.

## Genie

- Pós-venda · Diretor financeiro (visão executiva): 16 pergunta(s) de avaliação.
- Pós-venda · Analista financeiro (cobrança e recuperação): 14 pergunta(s) de avaliação.
- DQX Studio — DQ Results: 38 pergunta(s) de avaliação.

Use as perguntas de avaliação do espaço existente como régua comum: rode as mesmas perguntas no espaço novo (`governanca/genie.py avaliar`, que compara linhas inteiras) e compare o acerto dos dois. Sem perguntas de avaliação no existente, escreva-as com o dono antes (P21, P24).

Diferença não é erro por si: decida com o dono, par a par, qual lado está certo e registre em D-007.

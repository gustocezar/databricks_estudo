# Assessment do modelo que já existe a partir da base

> Gerado por `governanca/linhagem_base.py avaliar` em 2026-12-02, só com a API do Unity Catalog (metadados; nenhuma linha). Cada item cita a prática do framework (`P##`, docs/04_FRAMEWORK.md).

## Nota por ativo

| Ativo | Papel | Atende | Falta |
|---|---|---|---|
| `pos_venda.gold.bridge_apolice_cobertura` | ponte | 8 de 9 | FKs declaradas para as dimensões (P08) |
| `pos_venda.gold.dim_apolice` | dimensao | 9 de 9 | — |
| `pos_venda.gold.dim_apolice_versao` | dimensao | 9 de 9 | — |
| `pos_venda.gold.dim_cliente` | dimensao | 9 de 9 | — |
| `pos_venda.gold.dim_cliente_versao` | dimensao | 9 de 9 | — |
| `pos_venda.gold.dim_corretor` | dimensao | 8 de 9 | história das mudanças (SCD2) [hipótese] (P06) |
| `pos_venda.gold.dim_ponto_venda` | dimensao | 8 de 9 | história das mudanças (SCD2) [hipótese] (P06) |
| `pos_venda.gold.dim_produto` | dimensao | 8 de 9 | história das mudanças (SCD2) [hipótese] (P06) |
| `pos_venda.gold.fact_baixa` | fato | 10 de 10 | — |
| `pos_venda.gold.fact_pagamento_pendente_snapshot` | fato | 10 de 10 | — |

## O que melhorar, por prática

- **história das mudanças (SCD2) [hipótese] (P06):** 3 ativo(s). Como: Auto CDC SCD2 na silver e dimensão de versão (P06, P07), se o negócio pergunta pelo atributo do dia. Ativos: `pos_venda.gold.dim_corretor`, `pos_venda.gold.dim_ponto_venda`, `pos_venda.gold.dim_produto`
- **FKs declaradas para as dimensões (P08):** 1 ativo(s). Como: FOREIGN KEY de cada _sk para a dimensão (sem RELY, P08). Ativos: `pos_venda.gold.bridge_apolice_cobertura`

## Consumo (Genie)

- Pós-venda · Diretor financeiro (visão executiva): 4 ativo(s) da linhagem; 16 pergunta(s) de avaliação, 9 exemplo(s) de SQL
- Pós-venda · Analista financeiro (cobrança e recuperação): 6 ativo(s) da linhagem; 14 pergunta(s) de avaliação, 8 exemplo(s) de SQL
- DQX Studio — DQ Results: 1 ativo(s) da linhagem; 38 pergunta(s) de avaliação, 30 exemplo(s) de SQL

## O que o processo do framework acrescenta (perguntar ao dono)

Metadados não mostram estes pontos; confirme com o dono antes de dizer que faltam:

- **P09:** barreira de qualidade antes da gold (erro barra, aviso entra com ressalva)?
- **P11:** monitoramento contínuo da qualidade (DQX), com histórico?
- **P41:** regras de qualidade com versão e vigência, aprovadas pelo negócio?
- **P20:** regras de cálculo (multa, juros, faixas) como funções testadas por cenários?
- **P21:** espaço Genie por público, com perguntas de avaliação e gabarito em SQL?
- **P40:** tempo de execução com linha de base, SLA e alerta de desvio?
- **P42:** modelo de entidade e relacionamento com unicidade das chaves testada todo dia?

# Colunas de auditoria da gold (N105)

> 12/12/2026. Leitura de `pos_venda.information_schema.columns` e de agregados de `_carga_ts` nas duas fatos
> (`governanca/sql_util.py`, só leitura). Relatório escrito à mão; não é gerado.

A pergunta do N105: as fatos e as dimensões da gold dizem **quando** a linha foi gravada, **por qual execução** e
**por qual versão da regra** ela passou?

| Tabela | Quando foi gravada | Por qual execução | Por qual versão da regra | Histórico da linha |
|---|---|---|---|---|
| `fact_pagamento_pendente_snapshot` | `_carga_ts`, um valor por foto (ex.: 20270113 → 12/12 08:10) | não tem | não tem coluna; deriva da data da foto × vigência do catálogo (P41) | a foto de cada dia fica; o MERGE de coerência das versões corrige sem mudar o `_carga_ts` |
| `fact_baixa` | `_carga_ts`, **um valor para a tabela inteira** (391.625 linhas, 12/12 08:10) | não tem | não tem coluna; deriva da data da baixa × vigência | nenhum: a tabela é regravada por inteiro a cada carga (`INSERT OVERWRITE`) |
| `dim_apolice`, `dim_cliente` (SCD1) | não tem | não tem | — | nenhum (estado atual, de propósito; o histórico está nas versões) |
| `dim_apolice_versao`, `dim_cliente_versao` (SCD2) | `vigente_de`, `vigente_ate` (vigência de negócio, não de carga) | não tem | — | `versao` e `versao_atual` |

## O que isso quer dizer

1. **Versão da regra:** não precisa de coluna. A regra vale pela data do dado (P41), e a versão sai da junção da data
   da linha com `pos_venda.regras.catalogo_regras` (`vigente_de`, `vigente_ate`). Uma coluna repetiria o catálogo e
   poderia divergir dele.
2. **Execução:** falta. Hoje, para saber qual execução gravou uma foto, é preciso casar o `_carga_ts` com
   `pos_venda.sustentacao.execucoes_tarefa` pelo horário. A proposta é gravar o `run_id` do job (`{{job.run_id}}`, já
   disponível como parâmetro da tarefa) numa coluna `_execucao_id` nas duas fatos.
3. **Quando a baixa chegou:** a `fact_baixa` perde essa informação a cada carga, porque é regravada inteira. Isso é
   resolvido pela fato de movimentos do N101 (C42, opção B), que só acrescenta linhas e grava o `_carga_ts` de cada uma.
4. **Dimensões:** um `_carga_ts` nas dimensões ajudaria a explicar mudanças de atributo de um dia para o outro; é
   opcional, porque as versões já guardam a vigência.

## Itens

- **N107** (backlog): `_execucao_id` nas duas fatos e `_carga_ts` nas dimensões, em `carga_diaria/gerar_carga.py`.
- **N101** (backlog, destravado pelo C42 opção B): fato de movimentos com `_carga_ts` por linha.

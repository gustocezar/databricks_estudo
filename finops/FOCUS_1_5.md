# FOCUS 1.5 × a base FOCUS 1.4 do projeto

Avaliação feita pelo loop noturno em 09/12/2026 (item N85). A FinOps Foundation publicou a FOCUS 1.5 em 03/12/2026
(release `v1.5` do repositório
[FOCUS_Spec](https://github.com/FinOps-Open-Cost-and-Usage-Spec/FOCUS_Spec/releases/tag/v1.5)). A
[`focus_custo_uso`](README.md) segue a 1.4. Este documento diz o que muda e o que uma migração exigiria. Nada foi
aplicado no workspace.

**Fonte de cada linha:** os arquivos de `specification/datasets/cost_and_usage/columns/` nas tags `v1.4` e `v1.5`,
lidos com `gh api` (só leitura), e o compare `v1.4...v1.5` (86 commits, 300 arquivos).

## Colunas do dataset Cost and Usage

A 1.4 tem 65 colunas; a 1.5 tem 69. Nenhuma coluna foi removida ou renomeada. As 4 novas são condicionais e dependem
de uma "condição do modelo de operação" (operating model condition), nova na 1.5:

| Coluna nova | Nível | Condição | Regra de nulo | Cabe nas tabelas de sistema? |
|---|---|---|---|---|
| `AllocatedServiceName` | condicional | Includes Split Cost Allocation | nula quando `AllocatedMethodId` é nula | sim, como NULL: a base não faz alocação dividida (`AllocatedMethodId` já é NULL) |
| `PrincipalId` | condicional | Includes Requester Attribution | nula quando a cobrança não tem principal com identificador publicado | só se o projeto quiser atribuir o custo a quem rodou (`identity_metadata.run_as`), que é e-mail: dado pessoal |
| `CredentialId` | condicional | Includes Requester Attribution | nula quando a cobrança não tem credencial com identificador publicado | não: as tabelas de sistema não trazem a credencial (token ou service principal usado) |
| `RequesterDetails` | condicional | Includes Requester Attribution | não pode ser nula se `PrincipalId` ou `CredentialId` não forem nulas | só junto com `PrincipalId` (array JSON) |

## Valores permitidos que a conferência da FinOps usa

| Coluna | 1.4 → 1.5 | Efeito na conferência |
|---|---|---|
| `ServiceCategory` | os mesmos 19 valores | nenhum: a checagem "só valores da FOCUS 1.4" continua valendo |
| `ServiceSubcategory` | entra `Compute / Bare Metal`; `Virtual Machines` ganha definição mais estreita | nenhum: a base não usa as duas |
| `ChargeCategory` | nova regra de coerência com o dataset SKU Price, fora da conformidade enquanto ele for prévia | nenhum hoje |
| `ChargeClass`, `PricingCategory`, `ConsumedUnit` | só texto, âncoras (`datasets.` → `datamodel.`) e o campo "Operating model conditions" na tabela de restrições | nenhum |

## Outras novidades da 1.5 fora do Cost and Usage

- Dataset **SKU Price** em prévia (exemplos em `specification/appendix/sku_price_examples/`).
- Apêndices novos de cobrança de modelos de IA (por token, cache de prompt, identidade do modelo) e de atribuição de
  quem pediu (`requester_attribution.md`).
- O exemplo de SaaS "virtual currency" virou "consumption currency".

## O que a migração exigiria

1. `gerar_finops.py`: as 4 colunas novas, NULL, com o comentário de cada uma, e o texto "FOCUS 1.4" trocado por
   "FOCUS 1.5" nas descrições e no README.
2. `gerar_finops.py aplicar` e `conferir`: recria as visões de `pos_venda.finops` (gasta warehouse; item B).
3. Framework (P30) e `docs/04_FRAMEWORK.md`: a origem passa a citar a 1.5.

A migração com as 4 colunas NULL não muda nenhum número. Preencher `PrincipalId` com quem rodou traria e-mail para
a base de custo, e isso é decisão do dono, não do loop.

## Não verificado

- Se a consulta FOCUS de referência da Databricks já segue a 1.5 (a base do projeto parte dela, ver o README).
- A conformidade completa da 1.5 (só as colunas e os valores acima foram comparados).

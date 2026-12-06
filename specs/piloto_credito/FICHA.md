# Ficha da base · piloto_credito

> Preenchida nas tarefas T0.1, T0.2 e T1.1 a T1.3 (contrato: [SPEC](../aplicar-base-bruta/SPEC.md)). Os números saem de
> consultas só de leitura; anote cada consulta usada.

## Ambiente

| Item | Valor |
|---|---|
| Workspace (perfil do CLI) | `dbx-workshop` (o mesmo do pos_venda) |
| Usuário | o dono do projeto (`current-user me` válido em 06/12; o e-mail não vai para o Git) |
| Plano | Free Edition |
| Serverless disponível? | sim (`CENARIO.md`) |
| Vagas de app livres | 1 de 3 (`CENARIO.md`) |

## Permissões

| Objeto | Privilégios que você tem | Fonte (`SHOW GRANTS …`) |
|---|---|---|
| catálogo da base | dono (`catalogo_piloto`) | consulta do dono |
| schema da base | dono (`schema_origem_piloto`) | consulta do dono |
| tabela da base | dono (criou as 4 tabelas) | `base_ficticia.py gerar` |
| catálogo de destino | o mesmo catálogo (D-001) | consulta do dono |
| sou dono do catálogo e do schema? (`SHOW GRANTS` não mostra o dono; L93) | sim | consulta do dono, abaixo (06/12: true, true) |
| pode conceder `USE CATALOG` e `CREATE SCHEMA` a um service principal? | sim (dono) | — |

## Descoberta pelos dados (T1.2)

O grão, a chave, a ótica financeira e os domínios saem do `DESCOBERTA.md`, gravado por `governanca/descobrir_base.py`
(SPEC § 13). Anote aqui as respostas do dono às perguntas dele:

| Pergunta da descoberta | Resposta do dono | Data |
|---|---|---|
| `origem_a`: Nenhuma combinação é única. (cliente_id) repete em 92 linhas: é duplicata (a silver descarta e vira regra de unicidade) ou são eventos legítimos (e falta uma coluna na chave)? | duplicata: a silver descarta, e vira regra de unicidade | 06/12/2026 |
| `origem_a`: `cpf` (identificador) tem 0.2% de nulos: a linha sem ele é aceita, vai para a quarentena, ou é preenchida por outra fonte? | aceita, com aviso (não barra) | 06/12/2026 |
| `origem_a`: Não há coluna de moeda. Todos os valores estão em reais? | sim, a renda está em reais | 06/12/2026 |
| `origem_b`: A chave proposta é (contrato_id). Ela representa o negócio, ou é coincidência dos dados? | sim, `contrato_id` é a chave do contrato | 06/12/2026 |
| `origem_b`: `moeda` tem 2 valores (BRL (49906), USD (94)): converte para uma moeda só na silver, separa por moeda, ou a outra moeda é erro? | USD é erro: quarentena | 06/12/2026 |
| `origem_b`: `valor_contratado` tem 48 valores negativos: é estorno, ajuste ou erro? Qual a convenção de sinal? | erro: quarentena | 06/12/2026 |
| `origem_c`: Nenhuma combinação é única. (data_base, contrato_id) repete em 1870 linhas: é duplicata (a silver descarta e vira regra de unicidade) ou são eventos legítimos (e falta uma coluna na chave)? | duplicata: a silver descarta; o grão é uma parcela em aberto por contrato por dia | 06/12/2026 |
| `origem_c`: dias_atraso negativo (contagem ou prazo): 302 linhas. É erro da origem (quarentena) ou tem significado? | erro: quarentena | 06/12/2026 |
| `origem_c`: `contrato_id`, da chave, tem 642 linha(s) nula(s): a linha sem chave vai para a quarentena, ou a chave é outra? | erro: quarentena | 06/12/2026 |
| `origem_c`: Não há coluna de moeda. Todos os valores estão em reais? | sim, reais | 06/12/2026 |
| `origem_c`: `valor_saldo_devedor` = valor_principal + valor_juros + valor_multa vale em 99.71% das linhas. As outras 1758 são erro ou outra regra? | erro: quarentena (regra de erro) | 06/12/2026 |
| `origem_c`: valor_saldo_devedor são saldo (posição): confirma que não se somam entre datas? | sim: saldo semiaditivo, nunca somar dias | 06/12/2026 |
| `origem_d`: Nenhuma combinação é única. (pagamento_id) repete em 196 linhas: é duplicata (a silver descarta e vira regra de unicidade) ou são eventos legítimos (e falta uma coluna na chave)? | duplicata: a silver descarta | 06/12/2026 |
| `origem_d`: data_pagamento é data guardada como texto (STRING): 992 no formato yyyy-MM-dd, 199204 no formato dd/MM/yyyy. Qual formato vale? A silver converte para DATE e manda o que não converte para a quarentena? | aceitar os dois formatos e converter para DATE; o que não converte vai para a quarentena | 06/12/2026 |
| `origem_d`: `valor_pago` tem 637 valores negativos: é estorno, ajuste ou erro? Qual a convenção de sinal? | estorno legítimo quando a forma é `ESTORNO`; negativo sem `ESTORNO` é erro | 06/12/2026 |
| `origem_d`: `valor_pago` é DOUBLE: pode virar DECIMAL(18,2) na silver, para não perder centavos? | sim, DECIMAL(18,2) na silver | 06/12/2026 |
| `origem_d`: Não há coluna de moeda. Todos os valores estão em reais? | sim, reais | 06/12/2026 |
| relações: 205 contratos sem cliente no cadastro e 1.695 contratos da posição que não existem | membro "não identificado" na dimensão (L87), com aviso | 06/12/2026 |
| achado da T1.2b: `ESTORNO` aparece como forma de pagamento | é o tipo do movimento: a silver separa em `tipo_movimento` (PAGAMENTO ou ESTORNO) | 06/12/2026 |

**Motor da análise (D-005):** script e LLM do agente (não há Claude no Model Serving). Respostas aprovadas pelo dono, no chat, em 06/12/2026.

## Consultas do perfil (modelo)

As consultas abaixo são as do pos_venda: um exemplo para o que a descoberta não cobrir (T1.2b).

Troque `<tabela>`, `<catalogo>` e `<schema>`. Todas são só leitura.

```sql
-- dono (decide se você pode conceder privilégios; L93)
SELECT (SELECT catalog_owner = current_user() FROM system.information_schema.catalogs WHERE catalog_name = '<catalogo>') AS sou_dono_catalogo, (SELECT schema_owner = current_user() FROM system.information_schema.schemata WHERE catalog_name = '<catalogo>' AND schema_name = '<schema>') AS sou_dono_schema;
-- volume e período
SELECT count(*) linhas, count(DISTINCT data_extracao) dias, min(data_extracao), max(data_extracao) FROM <tabela>;
-- linhas por dia
SELECT min(n), percentile(n, 0.5), max(n) FROM (SELECT data_extracao, count(*) n FROM <tabela> GROUP BY 1);
-- nulos nas obrigatórias
SELECT sum(CASE WHEN pendencia_id IS NULL THEN 1 ELSE 0 END) sem_id, sum(CASE WHEN data_vencimento IS NULL THEN 1 ELSE 0 END) sem_venc,
       sum(CASE WHEN valor_parcela IS NULL THEN 1 ELSE 0 END) sem_valor, sum(CASE WHEN status_cobranca IS NULL THEN 1 ELSE 0 END) sem_status FROM <tabela>;
-- chave repetida
SELECT count(*) FROM (SELECT pendencia_id, data_extracao, tipo_evento FROM <tabela> GROUP BY ALL HAVING count(*) > 1);
-- domínios (repita para tipo, forma e periodicidade)
SELECT status_cobranca, count(*) FROM <tabela> GROUP BY 1 ORDER BY 2 DESC;
-- faixas
SELECT min(data_vencimento), max(data_vencimento), min(valor_parcela), max(valor_parcela),
       sum(CASE WHEN valor_parcela <= 0 THEN 1 ELSE 0 END), min(dias_atraso), max(dias_atraso) FROM <tabela>;
```

## Colunas

Lidas do `information_schema` pela descoberta (T1.2), o mesmo que o `discover-schema` mostra, sem exemplo de valor (nenhum dado pessoal sai do Databricks).

| Base | Coluna | Tipo | Nulos | Distintos (aprox.) | Pessoal |
|---|---|---|---|---|---|
| `origem_a` | `cliente_id` | STRING | 0.0% | 29543 |  |
| `origem_a` | `cpf` | STRING | 0.2% | 28309 | sim |
| `origem_a` | `nome` | STRING | 0.0% | 397 | sim |
| `origem_a` | `data_nascimento` | DATE | 0.0% | 13362 | sim |
| `origem_a` | `uf` | STRING | 0.0% | 10 |  |
| `origem_a` | `renda_mensal` | DECIMAL | 0.0% | 29201 |  |
| `origem_a` | `data_cadastro` | DATE | 0.0% | 2861 |  |
| `origem_a` | `segmento` | STRING | 0.0% | 3 |  |
| `origem_b` | `contrato_id` | STRING | 0.0% | 47446 |  |
| `origem_b` | `cliente_id` | STRING | 0.0% | 23626 |  |
| `origem_b` | `produto` | STRING | 0.0% | 4 |  |
| `origem_b` | `data_contratacao` | DATE | 0.0% | 890 |  |
| `origem_b` | `valor_contratado` | DECIMAL | 0.0% | 48169 |  |
| `origem_b` | `taxa_mensal` | DECIMAL | 0.0% | 4 |  |
| `origem_b` | `prazo_meses` | INT | 0.0% | 4 |  |
| `origem_b` | `valor_parcela` | DECIMAL | 0.0% | 45557 |  |
| `origem_b` | `canal` | STRING | 0.0% | 4 |  |
| `origem_b` | `moeda` | STRING | 0.0% | 2 |  |
| `origem_c` | `data_base` | DATE | 0.0% | 31 |  |
| `origem_c` | `contrato_id` | STRING | 0.11% | 22363 |  |
| `origem_c` | `numero_parcela` | INT | 0.0% | 32 |  |
| `origem_c` | `data_vencimento` | DATE | 0.0% | 612 |  |
| `origem_c` | `valor_principal` | DECIMAL | 0.0% | 19025 |  |
| `origem_c` | `valor_juros` | DECIMAL | 0.0% | 15178 |  |
| `origem_c` | `valor_multa` | DECIMAL | 0.0% | 28969 |  |
| `origem_c` | `valor_saldo_devedor` | DECIMAL | 0.0% | 119725 |  |
| `origem_c` | `dias_atraso` | INT | 0.0% | 178 |  |
| `origem_c` | `status` | STRING | 0.0% | 3 |  |
| `origem_d` | `pagamento_id` | STRING | 0.0% | 191650 |  |
| `origem_d` | `contrato_id` | STRING | 0.0% | 46717 |  |
| `origem_d` | `numero_parcela` | INT | 0.0% | 12 |  |
| `origem_d` | `data_pagamento` | STRING | 0.0% | 349 |  |
| `origem_d` | `valor_pago` | DOUBLE | 0.0% | 182016 |  |
| `origem_d` | `forma_pagamento` | STRING | 0.0% | 5 |  |

## Perfil

| Medida | Valor | Consulta |
|---|---|---|
| linhas no total | `origem_a` 30.092 · `origem_b` 50.000 · `origem_c` 601.228 · `origem_d` 200.196 | `DESCOBERTA.md` |
| linhas por dia de extração (mín, mediana, máx) | `origem_c`: 30 fotos (01/11 a 30/11/2026), 20.029 · 20.040 · 20.054 por dia | volume e período, por `data_base` |
| chaves duplicadas no mesmo dia | `origem_c`: 1.870 em (dia, contrato), das quais 642 com contrato nulo | `DESCOBERTA.md` |
| nulos nas colunas obrigatórias | `origem_c.contrato_id` 642; `origem_a.cpf` 0,2% | `DESCOBERTA.md` |
| status distintos | `origem_c`: EM_DIA 454.102 · ATRASADO 104.724 · RENEGOCIADO 42.402 | domínio de `status` |
| formas de pagamento distintas | `origem_d`: PIX, DEBITO_AUTOMATICO, DESCONTO_FOLHA, BOLETO (~50 mil cada) e **ESTORNO 637**, que é tipo de movimento dentro da forma | domínio de `forma_pagamento` |
| periodicidades distintas | não se aplica: parcela mensal; prazo fixo por produto (consignado 84, veículo 48, pessoal 24, cartão 12) | domínio de `produto` |
| faixa de vencimento e de extração | vencimento de 15/05/2025 a 13/01/2027; contratação de 15/05/2024 a 31/10/2026; `data_pagamento` com 360 textos distintos para ~180 dias (dois formatos) | faixas |
| valores de parcela (mín, máx, ≤ 0) | parcela 23,11 a 10.742,60, nenhuma ≤ 0; saldo 23,11 a 11.553,68; atraso de −3 a 179 dias | faixas |

## Perguntas (Passo 0 do playbook)

| Pergunta | pos_venda (referência) | Esta base |
|---|---|---|
| Como chega? | eventos diários (`NOVA`, `ATUALIZACAO`, `BAIXA`), append-only | cadastros em carga completa; posição em foto diária; pagamentos como eventos |
| Tem chave da pendência? | `pendencia_id` | `contrato_id` + `numero_parcela`; pagamento por `pagamento_id` (com duplicata) |
| Tem data do evento ou da foto? | `data_extracao` | `data_base` (foto); `data_pagamento` em texto |
| O que muda no tempo? | status, valores e atraso | atraso, multa, saldo e status |
| Medidas | saldo (posição, semiaditivo) e recuperado (fluxo) | saldo devedor (semiaditivo) e valor pago (fluxo, com estorno negativo) |
| Dado pessoal | CPF, nome, contato, RG (sintéticos) | CPF, nome, nascimento (inventados) |
| O que torna o dado inutilizável? | as 11 regras de erro da barreira | a decidir no G4 (questionário) |
| Quem consome? | diretoria e analista financeiro | diretoria de crédito e analista de cobrança |
| Tem regulação ou auditoria? | SUSEP e LGPD (simulado) | LGPD (simulado) |
| Onde roda? | Free Edition | Free Edition |

**Perfil pronto escolhido (A a E):** D (posição) + C (pagamentos) + E (CPF e nome)   **Trilha do DQX (A ou B):** A (D-002)

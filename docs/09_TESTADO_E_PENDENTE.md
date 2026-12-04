# Testado × falta testar · o que já foi provado e o que ainda não

> Para quem precisa saber até onde confiar em cada bloco antes de usar, demonstrar ou reaplicar.
> **Última atualização:** 04/12/2026 (os 5 itens de cota rodados com o sim do dono).
>
> Fontes: o campo **Não verificado** de cada prova do [framework](04_FRAMEWORK.md), a tabela "Situação" de
> [docs/README.md](README.md), o [backlog](../noturno/BACKLOG.md) e o [CHANGELOG](CHANGELOG.md).
>
> `docs/validar_docs.py` barra o push se faltar o campo **Não verificado** numa prova, ou se uma prática com pendência
> não aparecer na [seção 3](#3--práticas-do-framework-com-algo-não-verificado).

## Como ler

- **Testado:** rodou de verdade, no workspace ou no CI, e o resultado está registrado, com a data e o número.
- **Só sem rede ou simulado:** teste sem rede, ensaio com dado fictício ou warehouse simulado. Prova a lógica, não o
  workspace.
- **Falta testar:** nunca rodou de verdade. A coluna "Espera" diz o motivo:

| Motivo | Quer dizer |
|---|---|
| cota | precisa do warehouse, e a cota diária do Free Edition acabou (L125) |
| dono | gasta cota ou muda o workspace, e espera o sim do dono (AGENTS.md) |
| negócio | espera uma resposta da área dona do dado |
| segredos | o CI só faz essa parte com `DATABRICKS_HOST` e `DATABRICKS_TOKEN` no GitHub (C06) |
| Windows | o Power BI Desktop só roda no Windows |
| base real | só se prova numa base que não seja o pos_venda |
| pessoas | depende de alguém usar ou ler |

## Em uma página

Os cinco buracos que mais importam hoje:

1. **Dia sem cota.** Nem a carga, nem a sonda, nem os alertas rodam, e nada registra falha (L125). Foi o que
   aconteceu em 03/12. Quem percebe é a rotina diária do [manual de sustentação](07_SUSTENTACAO.md). O
   reprocessamento do dia espera a cota e o sim do dono (C22). Depois de um dia assim, a tarefa
   `ligar_dqx_studio` religa o Lakebase do Studio, mas isso ainda não rodou de verdade (L130).
2. **CI sem os segredos do Databricks.** Em todo push rodam a varredura, a compilação, os YAML, os testes sem rede e
   os links. A validação dos bundles e os 36 cenários BDD não rodam no GitHub (C06). Os cenários rodam todo dia no
   portão da carga.
3. **O que só o warehouse prova** espera a cota:
   - o `conferir` dos painéis (C21);
   - a paridade da linhagem (P45).
4. **O que espera deploy com o sim do dono:**
   - as tags obrigatórias nos jobs da conformidade, do medalhão e do DQX como código (P44; os da carga já têm);
   - a tarefa `contrato` da sonda;
   - a publicação do tuning (C20).
5. **O que esta máquina não alcança:**
   - o Power BI Desktop (C07);
   - o spec numa base real (C08);
   - perguntas de pessoas reais à Genie (P33);
   - a leitura do manual e das apresentações pelo cliente (P48).

## 1 · Por bloco

| Bloco | Testado | Falta testar | Espera |
|---|---|---|---|
| Dados, medalhão e carga diária | job ligado às 05:00 desde 24/11; no prazo de 25 a 29/11 (5 de 5); o mesmo dia carregado duas vezes não duplica; fato das baixas = eventos BAIXA da silver (384.241 baixas, R$ 47.321.709,37); 17/17 chaves primárias únicas; coerência das versões na fato real em 04/12: 34.026.469 linhas, 0 incoerentes, 15,9 s; ensaio do backfill fora de ordem num schema temporário em 04/12 (o MERGE corrigiu 2 linhas e o portão reprovou o caso quebrado) | o dia 03/12, que ficou sem carga (C22); a coerência das versões dentro da carga, que começa em 05/12 | cota, dono |
| Qualidade: barreira e DQX | trilha A num job real em 24/11 (3.229 em quarentena, igual à barreira) e de novo em 28/11; Studio (trilha B) às 06:30 desde 24/11, com 8 semanas de histórico; 138 de 224 regras com exemplo, e as 86 em zero explicadas; a tarefa `ligar_dqx_studio` religando o Lakebase, só sem rede: 11 casos e 5 defeitos plantados, no CI desde 04/12 | a tarefa religando o Lakebase num job real (L130) | cota |
| Regras de cálculo (BDD) | 36/36 cenários no portão da carga, todo dia; paridade 100% em 29,9 milhões de linhas da gold | os cenários no CI (C06) | segredos |
| Catálogo de regras com vigência | `conferir` 11/11; BDD do catálogo 8/8; 17 testes sem rede; ensaio fictício de vigência: DQX = SQL nas 15 checagens; primeira triagem em 30/11; a regra `evento_repetido` aplicada e conferida no workspace em 04/12 (`conferir` 13/13) | as 7 perguntas do questionário e quem tria as falhas (C05) | negócio |
| Governança e metadados | 2.120 de 2.120 colunas principais e 682 de 682 legadas descritas; `dado_pessoal` em 387 colunas principais e 152 legadas, 0 sem tag (28/11) | nada em aberto | — |
| Modelo de dados e Wikis | Wiki em 160 de 160 ativos; unicidade das chaves testada todo dia na tarefa `chaves` da sonda | nada em aberto | — |
| Contrato de dados da gold | ODCS v3.1.0 válido no esquema oficial; 17 tabelas, 213 colunas e 87 regras lidas pela API (02/12); a leitura pelo warehouse igual à da API em 04/12, depois de acertar o nome do tipo (N33) | a tarefa `contrato` na sonda (está no código, sem deploy) | dono |
| Ontologia, metric views e Genie | Genie 30/30 no gabarito (01/12); nenhum `cliente_id` na ontologia; médias móveis iguais ao SQL direto | perguntas de pessoas reais: as 249 de novembro vieram da API (P33) | pessoas |
| Painéis AI/BI | `checar`: 0 erros e 0 avisos nos 4 painéis do projeto; `api`: os 4 publicados e iguais ao repositório (03/12) | `conferir`: dado e consulta no warehouse (C21) | cota, dono |
| Power BI | 104 arquivos válidos nos esquemas oficiais; paridade 23/23 com o painel (01/12) | abrir no Power BI Desktop (C07); o `powerbi-analyzer` depois da primeira atualização (D02) | Windows |
| Custo e uso (FinOps) | `conferir` ok em 30/11: base FOCUS = billing e o mesmo custo por funcionalidade, projeto e rateio | nada em aberto | — |
| Conformidade e observabilidade | sonda diária às 06:45 desde 26/11; 10.525 verificações em 259 ativos (02/12) | a versão nova da sonda, com a tarefa `contrato` e as tags (deploy) | dono |
| Sustentação | `conferir` ok em 04/12, com a matriz por tarefa e a linha da `gold_fato_snapshot` (N34); alerta das 06:20 ligado desde 24/11; SLA no prazo de 25 a 29/11 | o aviso no dia sem cota (L125); as metas definitivas, que pedem 20 execuções da agenda (9 em 04/12) | cota |
| Tags obrigatórias (P44) | `testar` 12/12; `checar` com 8 de 8 recursos no CI; no workspace, 3 de 16 jobs e pipelines com as 4 tags (os da carga, deploy de 04/12) | as tags nos outros 13 (5 esperam o deploy da conformidade, do medalhão e do DQX como código; 8 estão fora do repositório); as políticas de uso, que o dono cria pela tela | dono |
| Tuning das tabelas largas (P47) | `testar` 37/37 sem rede; `inventario` pela API nas 3 origens; painel sem erro nem aviso no P46; `uso --executar` em 04/12: 3 tabelas, 3 recomendações (N36) | `publicar` e deploy do painel (C20) | cota, dono |
| Linhagem da base (P45) | `testar` 22/22; `verificar` em 51 s, sem warehouse; `avaliar` com 88 de 92 checagens | a paridade dos números (`comparar --executar`) | cota |
| Cenário por nível de acesso (P43) | 38 testes sem rede; N0 provado com um service principal de teste, depois apagado | a semântica N0 e a Genie aplicadas por uma identidade sem privilégio | dono |
| Loop noturno | rodada de 30/11 no Mac; preparo para a nuvem pronto | a tarefa na nuvem: o teste e a troca das tarefas (C23) | dono |
| Entrega por público (P48) | 31 slides conferidos por script; `validar_docs.py` sem erro | a leitura pelo cliente e pelas diretorias; a revisão das apresentações na tela | pessoas |
| CI | varredura, compilação, YAML, testes sem rede e links em todo push | a validação dos bundles e os cenários BDD (C06) | segredos |

## 2 · Passo a passo do spec (outra base)

O [spec](../specs/aplicar-base-bruta/SPEC.md) e o [passo a passo](../specs/aplicar-base-bruta/PASSO_A_PASSO.md) saíram
do pos_venda, onde cada bloco roda (seção 1). O spec **nunca foi executado de ponta a ponta numa base real** (C08). Por
etapa, o que já foi ensaiado no pos_venda pelo caminho do spec:

| Etapa | Ensaiado no pos_venda | Falta |
|---|---|---|
| E0 · Acesso e permissões | T0.0b, linhagem (P45): 66 ativos a jusante; T0.2, cenário (P43): N2 neste workspace e N0 com o service principal; T0.6, tuning: o `inventario` e o `uso` (04/12) | T0.5, análise física das camadas (N26) |
| E1 · Ficha da base | — | T1.2, descoberta guiada na bronze (N27): a reavaliação de 02/12 achou 2 defeitos nas relações antes da rodada real; a descoberta pela Genie, com conferência automática (N28) |
| E2 · Mapeamento e regras | o questionário do negócio (P41) | as respostas do negócio (C05) |
| E3 · Medalhão, barreira e cálculo | construído e rodando todo dia | T3.7, `comparar --executar` (cota) |
| E4 · Qualidade | trilha A num job real (24/11 e 28/11); trilha B é a do pos_venda | nada em aberto |
| E5 · Governança, semântica e modelo | rodando no pos_venda | nada em aberto |
| E6 · Consumo | painéis no `checar` e na `api` | o `conferir` dos painéis (C21) |
| E7 · Operação, custo e conformidade | rodando no pos_venda | o deploy da sonda nova, com a tarefa `contrato` |
| E8 · Sustentação | rodando desde 24/11 | o aviso no dia sem cota (L125) |
| Fechamento · agendas | ligadas desde 24/11, com o sim do dono | nada em aberto |

## 3 · Práticas do framework com algo não verificado

Cada prova do [framework](04_FRAMEWORK.md) termina com o campo **Não verificado**. Estas têm pendência:

| Prática | Não verificado |
|---|---|
| P01 | a hora em que a cota volta (L125) |
| P02 | o deploy, com as tags novas, dos bundles do medalhão, da conformidade e do DQX como código; o `bundle validate` no CI (C06) |
| P03 | a validação dos bundles e os cenários BDD no CI (C06) |
| P05 | a coerência das versões dentro da carga, a partir de 05/12 |
| P06 | o reprocessamento do dia 03/12 (C22) |
| P11 | a tarefa `ligar_dqx_studio` religando o Lakebase num job real (L130) |
| P12 | o `conferir` do painel de qualidade (C21) |
| P20 | os cenários no CI (C06) |
| P21 | perguntas de pessoas reais à Genie (P33) |
| P22 | o `conferir` dos painéis financeiros (C21) |
| P23 | abrir no Power BI Desktop (C07) |
| P25 | a nota com a versão nova do app `genie-ontology-readiness` (C17) |
| P26 | os ajustes propostos nos itens 4, 7 e 8 do scanner da Genie |
| P28 | o aviso no dia sem cota (L125) |
| P39 | o spec numa base real (C08); descoberta guiada (N27), análise física (N26) e descoberta pela Genie (N28) |
| P40 | as metas definitivas; o aviso no dia sem cota (L125) |
| P41 | as respostas do negócio (C05) |
| P43 | a semântica N0 e a Genie aplicadas por uma identidade sem privilégio |
| P44 | as tags nos 13 jobs e pipelines fora da carga (5 esperam deploy, 8 estão fora do repositório) e as políticas de uso |
| P45 | a paridade dos números (`comparar --executar`) |
| P46 | o `conferir`: dado e consulta no warehouse (C21) |
| P47 | o `publicar` e o deploy do painel (C20) |
| P48 | a leitura pelo cliente e pelas diretorias; a revisão das apresentações na tela |

Das 48 práticas, as que não estão nesta tabela não têm nada em aberto no backlog nem na "Situação" em 03/12/2026.

## 4 · Como manter

- **Prova nova** no framework termina com `**Não verificado:**`. Sem pendência, escreva "nada em aberto". O validador
  exige o campo e cobra a prática nesta seção 3 quando há pendência.
- **Um item foi testado:** passe-o para "Testado" na seção 1, com a data e o número. Tire-o do campo **Não verificado**
  da prática e registre a conferência no CHANGELOG.
- **Toda pendência tem um item no [backlog](../noturno/BACKLOG.md)**, com o código entre parênteses. O loop noturno pega
  só o que cabe na autonomia dele; o resto espera o dono.

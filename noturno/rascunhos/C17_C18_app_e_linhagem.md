# Rascunho · atualizar o app de prontidão (C17) e a linhagem externa (C18)

> 01/12/2026. Os dois itens dependem de você: o C17 é redeploy de app, e o C18 é privilégio no metastore.
>
> **02/12/2026:** o dono aprovou o descarte do N13 e do C18 enquanto o workspace for Free Edition. O C17 continua
> esperando a release.

## C17 · app `genie-ontology-readiness`

### 04/12/2026 · a v1.5.2 saiu: triagem dos PRs (L41)

A release v1.5.2 (03/12) traz os PRs #155, #156, #157 e #158: os 4 commits estão atrás da tag (`gh api compare`). A
espera pela release acabou. A troca é da v1.5.0 para a v1.5.2, passando pela v1.5.1.

| Grupo | PRs | Efeito no pos_venda |
|---|---|---|
| Muda a nota (mudança de régua) | #155, #156, #158, #178; na v1.5.1, a nota de Domínios | #156 deve derrubar o pilar de métricas (7 metric views para 20 tabelas gold, 35%). #158 gradua a Genie pelo uso em 30 dias: aqui, 1 usuário e perguntas da avaliação automática. #178 conta a certificação herdada do schema e do catálogo e pode subir Domínios. O histórico fica incomparável: registrar como mudança de régua, não de qualidade |
| Opcionais, desligados por padrão | #179 (`ASSESS_UC_PAGES`), #189 (`PROBE_GENIE_MCP`) | ficam `false`. O #189 faria perguntas à Genie (cota); o #179 pede `MANAGE DISCOVER` na conta para o service principal |
| Escopo | #153, #176, #183 | "escopo" é o workspace da Databricks, não o catálogo `workspace`: o #183 impede varrer a conta inteira por engano. O app continua sem acesso a `main` e `workspace`, porque isso é grant no Unity Catalog, não código |
| Lakebase | #157 | o `post_deploy.py` novo cria ou reaproveita o Lakebase sozinho. Não usamos: o `implantar_app.py` cuida da database `ontology_readiness` no branch `dqx` do projeto compartilhado com o DQX Studio. A v1.5.1 diz que o histórico é mantido, sem migração |
| Diagnóstico, sem nota | #168, #181 | #181 conta os trechos de SQL de cada espaço (o filtro "foto mais recente" da v1.2 aparece aqui) |
| Não nos afeta | #145, #147, #154, #160, #162, #163, #164, #166, #167, #169, #170, #172, #173, #177, #180, #182, #188 | dependências, migração para o SDK, prévias de contribuidor (`gor-pr-`), interface |

**Conferido sem rede:** os 3 trechos que o `implantar_app.py` troca no `app.yaml` (`LAKEBASE_HOST`,
`LAKEBASE_DATABASE` e `LAKEBASE_ENDPOINT_NAME`) estão iguais na v1.5.2. A única outra mudança no arquivo são as 2
variáveis opcionais acima, com `false`. Trocar `TAG = "v1.5.0"` por `"v1.5.2"` basta; a troca entra junto com o
redeploy, para o repositório não dizer uma versão que o workspace não roda.

**Passos, com o seu sim e com cota** (o app de prontidão está parado; o religamento das 05:00 é só o do DQX Studio):
1. ligar o app e rodar `python3 governanca/ontologia_readiness/avaliar.py rodar antes_v152`;
2. trocar a `TAG` e rodar `python3 governanca/ontologia_readiness/implantar_app.py`;
3. `avaliar.py rodar depois_v152` e `avaliar.py comparar <id antes> <id depois>`;
4. registrar a diferença por pilar como mudança de régua. Critério da v1.2: nota igual ou maior, ou a queda explicada
   pelos PRs acima.

**Hoje:** o app roda a v1.5.0, implantada por `governanca/ontologia_readiness/implantar_app.py` (`TAG = "v1.5.0"`). A
nota é 94,7 (avaliação id 5, de 26/11).

**O que mudou na fonte:**
- **Release:** existe a v1.5.1 (23/11).
- **Ainda sem release, no `main` até `fa5816d`:**

| PR | O que muda | Efeito provável no pos_venda |
|---|---|---|
| #155 Unity Catalog | views e metric views saem da contagem de tabelas; streaming table e materialized view contam como gerenciadas | pequeno: o pilar já está em 100 |
| #156 Métricas | a nota passa a multiplicar a parte de quantidade pela cobertura da gold (`metric views / tabelas gold`, até 1) | **cai**. São 7 metric views para 20 tabelas na `gold` (35%). Pela fórmula do PR, o pilar sai de uns 88 para uns 70, e a nota geral perde perto de 3,6 pontos |
| #158 Agentes Genie | nota graduada pelo uso real em 30 dias: perguntas, usuários distintos e recência, só dos espaços avulsos | incerta. As perguntas são todas da avaliação automática, com 1 usuário só (0 de pessoas, `mv_finops_uso`) |
| #157 Lakebase | o `post_deploy.py` cria ou reaproveita o Lakebase Autoscaling sozinho | o `implantar_app.py` faz isso à mão hoje, porque a v1.5.0 não sabia; dá para simplificar, mas o projeto `dqx-studio-db` é compartilhado com o DQX Studio |

**Proposta:**
1. Esperar a release que traga os PRs #155, #156 e #158. O `main` não é versão fechada.
2. Antes de trocar, rodar `python3 governanca/ontologia_readiness/avaliar.py rodar antes_v16` para ter o "antes" no
   histórico.
3. Trocar a `TAG` em `implantar_app.py` e rodar o script, que é idempotente. Não use o `post_deploy.py` novo sem ler o
   que ele faz no projeto Lakebase compartilhado.
4. Rodar `avaliar.py rodar depois_v16` e `avaliar.py comparar <id antes> <id depois>`. Registrar a queda esperada nas
   métricas como mudança de régua, não de qualidade.
5. Se quiser recuperar as métricas, criar metric views para mais fatos da gold. Isso é item B novo, não parte deste.

**O que não muda:** o app continua sem acesso a `main` e `workspace`.

## C18 · `CREATE EXTERNAL METADATA` para a linhagem externa (N13)

**O que vimos em 01/12:**
- **Dono do metastore:** `metastore_aws_us_east_2`, cujo dono é `System user`, o usuário da própria Databricks no
  Free Edition.
- **Permissões efetivas no metastore:** o grupo de admins do workspace tem `CREATE_CATALOG`, `CREATE_CONNECTION` e
  outros, mas não tem `CREATE_EXTERNAL_METADATA`. Ninguém no workspace administra o metastore, então ninguém pode
  conceder.
- **Metadados externos:** a lista está vazia.

**Proposta:**
- **Descartar o N13 enquanto o workspace for Free Edition.** A origem externa (o sistema de cobrança) já está descrita
  no modelo de dados ([origem.md](../../docs/modelo_dados/origem.md)), e os 2 relatórios Power BI estão no
  [README do Power BI](../../paineis_financeiros/powerbi/README.md).
- **Num workspace pago,** o administrador do metastore concede
  `GRANT CREATE EXTERNAL METADATA ON METASTORE TO <grupo>`. O N13 volta a aberto, com um script idempotente que
  registra os 3 objetos externos e as ligações.

**Se aprovar o descarte:** `python3 noturno/noturno.py backlog marcar N13 descartado "<motivo>"` e o mesmo para o
C18.

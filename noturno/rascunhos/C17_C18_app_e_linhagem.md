# Rascunho · atualizar o app de prontidão (C17) e a linhagem externa (C18)

> 01/12/2026. Os dois itens dependem de você: o C17 é redeploy de app, e o C18 é privilégio no metastore.
>
> **02/12/2026:** o dono aprovou o descarte do N13 e do C18 enquanto o workspace for Free Edition. O C17 continua
> esperando a release.

## C17 · app `genie-ontology-readiness`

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

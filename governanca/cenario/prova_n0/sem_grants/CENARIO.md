# Cenário do workspace · 28/11/2026

> Gerado por `governanca/cenario.py detectar` (só leitura, P43). Não edite: rode de novo depois de ganhar um acesso.
> Destino: `pos_venda.cenario_n0` · base: `pos_venda.landing.pagamentos_pendentes_one_table` · warehouse: `5f010b8396e591fb`.

**Nível que cabe inteiro: abaixo do N0**. Os níveis: N0 só código, N1 plataforma, N2 apps.

Para o N0, falta:

- SELECT na base bruta: peça a dono da base: SELECT na tabela, USE SCHEMA e USE CATALOG.
- criar tabela e view no destino (CREATE TABLE, ou CREATE SCHEMA no catálogo): peça a dono do catálogo ou do schema de destino.
- criar função no destino (CREATE FUNCTION): peça a dono do catálogo ou do schema de destino.
- criar materialized view e streaming table no destino (CREATE MATERIALIZED VIEW): peça a dono do catálogo ou do schema de destino.
- pipelines Lakeflow (o serverless dispensa a permissão de criar cluster): peça a admin do workspace.

## Por bloco

| Bloco | Caminho escolhido | Nível | Modelo no repositório | Para o caminho completo, falta | Confirmar ao criar |
|---|---|---|---|---|---|
| Medalhão e barreira (E3) | **nenhum cabe** | — | — | `ler_base`, `criar_tabela`, `criar_mv`, `pipelines` (Pipeline Lakeflow com AUTO CDC e job diário, N0) | — |
| Funções de regra e catálogo de regras (P20, P41) | **nenhum cabe** | — | — | `criar_tabela`, `criar_funcao` (Funções de regra e catálogo com vigência, N0) | — |
| Qualidade (E4, P38) | **nenhum cabe** | — | — | `conceder_catalogo`, `service_principal` (Trilha B · DQX Studio como app, N2) | — |
| Governança e semântica (E5) | **nenhum cabe** | — | — | `criar_tabela`, `tags_governadas` (Metric views, tags governadas, Pages e Wikis, N1) | — |
| Modelo de dados e Wiki (P42) | **nenhum cabe** | — | — | `linhagem`, `criar_tabela` (Modelo ER, chaves e linhagem do Unity Catalog, N1) | — |
| Genie (E6, P21) | **nenhum cabe** | — | — | `criar_tabela` (Espaço Genie com perguntas de avaliação, N0) | — |
| Avaliação da Genie (P24, P26) | genie-agent-scanner, sem app | N0 | [`governanca/genie/scanner/`](../../../genie/scanner) | `conceder_catalogo` (Genie Workbench como app, N2) | `genie` |
| Prontidão da ontologia (P25) | **nenhum cabe** | — | — | `conceder_catalogo` (App genie-ontology-readiness, com histórico no Lakebase, N2) | — |
| Painéis e alertas (E6, E8) | **nenhum cabe** | — | — | `criar_tabela` (Painéis AI/BI e alertas SQL, N0) | — |
| Sustentação (E8, P40) | **nenhum cabe** | — | — | `sistema_sustentacao`, `criar_tabela` (Tabelas de sistema de jobs e pipelines, N1) | — |
| Custo e uso (E7, P30) | **nenhum cabe** | — | — | `sistema_finops`, `criar_tabela` (Custo no padrão FOCUS pelas tabelas de sistema, N1) | — |
| Conformidade (E7, P35) | **nenhum cabe** | — | — | `sistema_conformidade`, `criar_tabela` (Completa: tabelas de sistema e sonda diária, N1) | — |
| Identidade dos jobs | Jobs como o seu usuário | N0 | [`carga_diaria/`](../../../../carga_diaria) | `service_principal` (Jobs como service principal, N1) | — |

## Prova criando (`provar`)

Objetos de teste criados e apagados na hora, com a mesma identidade:

| Prova | Resultado | Evidência |
|---|---|---|
| `criar_tabela` | não | [INSUFFICIENT_PERMISSIONS] Insufficient privileges: Principal 'pos-venda-cenario-n0-teste' does not have USE CATALOG on Catalog 'pos_venda'. SQLSTATE: 42501 |
| `criar_funcao` | não | [SCHEMA_NOT_FOUND] The schema `pos_venda.cenario_n0` cannot be found. Verify the spelling and correctness of the schema and catalog. If you did not qualify the name with a catalog, verify the current_schema() output, or qualify the name wi… |
| `jobs` | sim | criou e apagou um job vazio |
| `pipelines` | não | Principal 'pos-venda-cenario-n0-teste' does not have USE CATALOG on Catalog 'pos_venda'. |
| `databricks_sql` | sim | criou um painel AI/BI e o mandou para a lixeira |

## Capacidades

| Capacidade | Nível | Estado | Como foi testado | Se faltar, peça a |
|---|---|---|---|---|
| `ler_base`: SELECT na base bruta | N0 | não | [INSUFFICIENT_PERMISSIONS] Insufficient privileges: Principal 'pos-venda-cenario-n0-teste' does not have USE CATALOG on Catalog 'pos_venda'. SQLSTATE: 42501 | dono da base: SELECT na tabela, USE SCHEMA e USE CATALOG |
| `criar_tabela`: criar tabela e view no destino (CREATE TABLE, ou CREATE SCHEMA no catálogo) | N0 | não | [INSUFFICIENT_PERMISSIONS] Insufficient privileges: Principal 'pos-venda-cenario-n0-teste' does not have USE CATALOG on Catalog 'pos_venda'. SQLSTATE: 42501 | dono do catálogo ou do schema de destino |
| `criar_funcao`: criar função no destino (CREATE FUNCTION) | N0 | não | [SCHEMA_NOT_FOUND] The schema `pos_venda.cenario_n0` cannot be found. Verify the spelling and correctness of the schema and catalog. If you did not qualify the name with a catalog, verify the current_schema() output, or qualify the name wi… | dono do catálogo ou do schema de destino |
| `criar_mv`: criar materialized view e streaming table no destino (CREATE MATERIALIZED VIEW) | N0 | não | o information_schema de pos_venda não respondeu: [INSUFFICIENT_PERMISSIONS] Insufficient privileges: Principal 'pos-venda-cenario-n0-teste' does not have USE CATALOG on Catalog 'pos_venda'. SQLSTATE: 42501 | dono do catálogo ou do schema de destino |
| `jobs`: criar e rodar jobs | N0 | sim | criou e apagou um job vazio | admin do workspace |
| `serverless`: computação serverless para jobs e pipelines | N0 | sim | este job rodou em computação serverless com a identidade testada | admin do workspace |
| `pipelines`: pipelines Lakeflow (o serverless dispensa a permissão de criar cluster) | N0 | não | Principal 'pos-venda-cenario-n0-teste' does not have USE CATALOG on Catalog 'pos_venda'. | admin do workspace |
| `warehouse`: um SQL warehouse que você pode usar (CAN USE) | N0 | sim | warehouse 5f010b8396e591fb usado nas consultas | admin do workspace ou dono do warehouse |
| `databricks_sql`: Databricks SQL: painéis AI/BI e alertas | N0 | sim | criou um painel AI/BI e o mandou para a lixeira | admin do workspace (entitlement Databricks SQL) |
| `genie`: Genie ligada no workspace | N0 | provável | a API da Genie respondeu | admin da conta (recursos de IA de parceiros) e admin do workspace |
| `information_schema`: system.information_schema (colunas, tags e chaves) | N0 | sim | SELECT … LIMIT 0 respondeu | admin do metastore |
| `linhagem`: linhagem do Unity Catalog (system.access.table_lineage) | N1 | não | [INSUFFICIENT_PERMISSIONS] Insufficient privileges: Principal 'pos-venda-cenario-n0-teste' does not have USE SCHEMA on Schema 'system.access'. SQLSTATE: 42501 | admin da conta ou do metastore |
| `sistema_sustentacao`: tabelas de sistema de jobs e pipelines (P40) | N1 | não | sem acesso a 5 de 5: system.lakeflow.job_run_timeline, system.lakeflow.job_task_run_timeline, system.lakeflow.jobs, system.lakeflow.pipeline_update_timeline, system.lakeflow.pipelines | admin da conta ou do metastore |
| `sistema_finops`: tabelas de sistema de custo e uso (P30) | N1 | não | sem acesso a 9 de 9: system.access.audit, system.access.workspaces_latest, system.billing.list_prices, system.billing.usage, system.compute.warehouses, system.lakeflow.job_run_timeline, system.lakeflow.jobs, system.lakeflow.pipelines, syst… | admin da conta ou do metastore |
| `sistema_conformidade`: tabelas de sistema da conformidade (P35) | N1 | não | sem acesso a 6 de 6: system.access.table_lineage, system.compute.node_timeline, system.compute.warehouses, system.lakeflow.jobs, system.query.history, system.storage.predictive_optimization_operations_history | admin da conta ou do metastore |
| `tags_governadas`: criar e atribuir tags governadas (CREATE e ASSIGN) | N1 | não testado | 16 tags governadas do workspace; ASSIGN só se prova atribuindo: peça a quem gerencia a tag | admin da conta ou do workspace (CREATE); quem gerencia a tag (ASSIGN) |
| `service_principal`: um service principal com você no papel de usuário (servicePrincipal.user) | N1 | não | nenhum service principal com você no papel de usuário | admin do workspace |
| `conceder_catalogo`: conceder privilégio no catálogo (dono, MANAGE ou admin do metastore) | N2 | não | o information_schema de pos_venda não respondeu: [INSUFFICIENT_PERMISSIONS] Insufficient privileges: Principal 'pos-venda-cenario-n0-teste' does not have USE CATALOG on Catalog 'pos_venda'. SQLSTATE: 42501 | dono do catálogo |
| `app_vaga`: criar app, com vaga livre | N2 | provável | 2 de 3 apps visíveis | admin do workspace (limite e permissão de apps) |
| `lakebase`: projeto Lakebase para o estado do app (reusar ou criar) | N2 | provável | 1 projeto(s) Lakebase visíveis; criar projeto é o padrão para todo usuário | admin do workspace |

## Como ler

- **sim:** provado por leitura (`SELECT … LIMIT 0`, privilégio no `information_schema` ou papel lido).
- **provável:** a API respondeu e a documentação diz que todo usuário pode; só se prova criando o objeto, no gate do spec (G5, G6 e G8).
- **não testado:** o detector não tem como ler sem gravar; vale como não até alguém confirmar.
- **não:** a leitura foi recusada ou o recurso não existe.
- **O detector diz o que cabe; quem decide é o dono:** `--sem-app` registra um bloco sem app, e `--nivel-max` simula um nível mais baixo (tudo em código no N0) para subir depois.
- **Subir de nível não refaz nada:** as regras nascem no catálogo de regras, e os schemas e os nomes das regras são os mesmos nos três níveis (P38, P43).

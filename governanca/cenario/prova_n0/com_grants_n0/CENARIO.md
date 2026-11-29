# Cenário do workspace · 28/11/2026

> Gerado por `governanca/cenario.py detectar` (só leitura, P43). Não edite: rode de novo depois de ganhar um acesso.
> Destino: `pos_venda.cenario_n0` · base: `pos_venda.landing.pagamentos_pendentes_one_table` · warehouse: `5f010b8396e591fb`.

**Nível que cabe inteiro: N0** (só código). Os níveis: N0 só código, N1 plataforma, N2 apps.

Para o N1, falta:

- linhagem do Unity Catalog (system.access.table_lineage): peça a admin da conta ou do metastore.
- tabelas de sistema de jobs e pipelines (P40): peça a admin da conta ou do metastore.
- tabelas de sistema de custo e uso (P30): peça a admin da conta ou do metastore.
- tabelas de sistema da conformidade (P35): peça a admin da conta ou do metastore.
- criar e atribuir tags governadas (CREATE e ASSIGN): peça a admin da conta ou do workspace (CREATE); quem gerencia a tag (ASSIGN).
- um service principal com você no papel de usuário (servicePrincipal.user): peça a admin do workspace.

## Por bloco

| Bloco | Caminho escolhido | Nível | Modelo no repositório | Para o caminho completo, falta | Confirmar ao criar |
|---|---|---|---|---|---|
| Medalhão e barreira (E3) | Pipeline Lakeflow com AUTO CDC e job diário | N0 | [`carga_diaria/`](../../../../carga_diaria) | nada | — |
| Funções de regra e catálogo de regras (P20, P41) | Funções de regra e catálogo com vigência | N0 | [`regras/`](../../../../regras) | nada | — |
| Qualidade (E4, P38) | Trilha A · DQX como código | N0 | [`dqx_codigo/`](../../../../dqx_codigo) | `conceder_catalogo`, `service_principal` (Trilha B · DQX Studio como app, N2) | — |
| Governança e semântica (E5) | Metric views e tags simples, sem domínio nem Pages | N0 | [`governanca/aplicar_semantica.py`](../../../aplicar_semantica.py) `--nivel N0` | `tags_governadas` (Metric views, tags governadas, Pages e Wikis, N1) | — |
| Modelo de dados e Wiki (P42) | Modelo ER, chaves e linhagem pela API do Unity Catalog | N0 | [`governanca/modelo_dados.py`](../../../modelo_dados.py) `--linhagem api` | `linhagem` (Modelo ER, chaves e linhagem do Unity Catalog, N1) | — |
| Genie (E6, P21) | Espaço Genie com perguntas de avaliação | N0 | [`governanca/genie.py`](../../../genie.py) | nada | `genie` |
| Avaliação da Genie (P24, P26) | genie-agent-scanner, sem app | N0 | [`governanca/genie/scanner/`](../../../genie/scanner) | `conceder_catalogo` (Genie Workbench como app, N2) | `genie` |
| Prontidão da ontologia (P25) | Conformidade como substituto parcial | N0 | [`conformidade/`](../../../../conformidade) | `conceder_catalogo` (App genie-ontology-readiness, com histórico no Lakebase, N2) | — |
| Painéis e alertas (E6, E8) | Painéis AI/BI e alertas SQL | N0 | [`paineis_financeiros/`](../../../../paineis_financeiros) | nada | — |
| Sustentação (E8, P40) | Tempos pela API de jobs e de pipelines | N0 | [`sustentacao/gerar_sustentacao.py`](../../../../sustentacao/gerar_sustentacao.py) `--nivel N0` | `sistema_sustentacao` (Tabelas de sistema de jobs e pipelines, N1) | — |
| Custo e uso (E7, P30) | **nenhum cabe** | — | — | `sistema_finops` (Custo no padrão FOCUS pelas tabelas de sistema, N1) | — |
| Conformidade (E7, P35) | Sem tabela de sistema: information_schema e API REST (USO02 e OTM01 sem dados) | N0 | [`conformidade/gerar_conformidade.py`](../../../../conformidade/gerar_conformidade.py) `--nivel N0` | `sistema_conformidade` (Completa: tabelas de sistema e sonda diária, N1) | — |
| Identidade dos jobs | Jobs como o seu usuário | N0 | [`carga_diaria/`](../../../../carga_diaria) | `service_principal` (Jobs como service principal, N1) | — |

## Prova criando (`provar`)

Objetos de teste criados e apagados na hora, com a mesma identidade:

| Prova | Resultado | Evidência |
|---|---|---|
| `criar_tabela` | sim | criou pos_venda.cenario_n0._cenario_prova a partir da base |
| `metric_view` | sim | metric view criada e consultada (10 linhas) |
| `criar_funcao` | sim | criou e chamou pos_venda.cenario_n0._cenario_prova_f (deu 2) |
| `jobs` | sim | criou e apagou um job vazio |
| `pipelines` | sim | criou e apagou um pipeline serverless, sem rodar |
| `databricks_sql` | sim | criou um painel AI/BI e o mandou para a lixeira |

## Capacidades

| Capacidade | Nível | Estado | Como foi testado | Se faltar, peça a |
|---|---|---|---|---|
| `ler_base`: SELECT na base bruta | N0 | sim | SELECT … LIMIT 0 respondeu | dono da base: SELECT na tabela, USE SCHEMA e USE CATALOG |
| `criar_tabela`: criar tabela e view no destino (CREATE TABLE, ou CREATE SCHEMA no catálogo) | N0 | sim | criou pos_venda.cenario_n0._cenario_prova a partir da base | dono do catálogo ou do schema de destino |
| `criar_funcao`: criar função no destino (CREATE FUNCTION) | N0 | sim | criou e chamou pos_venda.cenario_n0._cenario_prova_f (deu 2) | dono do catálogo ou do schema de destino |
| `criar_mv`: criar materialized view e streaming table no destino (CREATE MATERIALIZED VIEW) | N0 | sim | CREATE MATERIALIZED VIEW no schema pos_venda.cenario_n0: sim; USE CATALOG/USE SCHEMA: sim | dono do catálogo ou do schema de destino |
| `jobs`: criar e rodar jobs | N0 | sim | criou e apagou um job vazio | admin do workspace |
| `serverless`: computação serverless para jobs e pipelines | N0 | sim | este job rodou em computação serverless com a identidade testada | admin do workspace |
| `pipelines`: pipelines Lakeflow (o serverless dispensa a permissão de criar cluster) | N0 | sim | criou e apagou um pipeline serverless, sem rodar | admin do workspace |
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
| `conceder_catalogo`: conceder privilégio no catálogo (dono, MANAGE ou admin do metastore) | N2 | não | MANAGE no catálogo pos_venda: não | dono do catálogo |
| `app_vaga`: criar app, com vaga livre | N2 | provável | 2 de 3 apps visíveis | admin do workspace (limite e permissão de apps) |
| `lakebase`: projeto Lakebase para o estado do app (reusar ou criar) | N2 | provável | 1 projeto(s) Lakebase visíveis; criar projeto é o padrão para todo usuário | admin do workspace |

## Como ler

- **sim:** provado por leitura (`SELECT … LIMIT 0`, privilégio no `information_schema` ou papel lido).
- **provável:** a API respondeu e a documentação diz que todo usuário pode; só se prova criando o objeto, no gate do spec (G5, G6 e G8).
- **não testado:** o detector não tem como ler sem gravar; vale como não até alguém confirmar.
- **não:** a leitura foi recusada ou o recurso não existe.
- **O detector diz o que cabe; quem decide é o dono:** `--sem-app` registra um bloco sem app, e `--nivel-max` simula um nível mais baixo (tudo em código no N0) para subir depois.
- **Subir de nível não refaz nada:** as regras nascem no catálogo de regras, e os schemas e os nomes das regras são os mesmos nos três níveis (P38, P43).

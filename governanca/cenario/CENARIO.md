# Cenário do workspace · 28/11/2026

> Gerado por `governanca/cenario.py detectar` (só leitura, P43). Não edite: rode de novo depois de ganhar um acesso.
> Destino: `pos_venda` · base: `pos_venda.landing.pagamentos_pendentes_one_table` · warehouse: `5f010b8396e591fb`.

**Nível que cabe inteiro: N2** (apps). Os níveis: N0 só código, N1 plataforma, N2 apps.

**Decisão do dono:** sem app em `avaliacao_genie` (`--sem-app`).

## Por bloco

| Bloco | Caminho escolhido | Nível | Modelo no repositório | Para o caminho completo, falta | Confirmar ao criar |
|---|---|---|---|---|---|
| Medalhão e barreira (E3) | Pipeline Lakeflow com AUTO CDC e job diário | N0 | [`carga_diaria/`](../../carga_diaria) | nada | `pipelines`, `jobs`, `serverless` |
| Funções de regra e catálogo de regras (P20, P41) | Funções de regra e catálogo com vigência | N0 | [`regras/`](../../regras) | nada | — |
| Qualidade (E4, P38) | Trilha B · DQX Studio como app (app já instalado: dqx-studio) | N2 | [`dqx_studio/`](../../dqx_studio) | nada | `lakebase`, `jobs` |
| Governança e semântica (E5) | Metric views, tags governadas, Pages e Wikis | N1 | [`governanca/aplicar_semantica.py`](../aplicar_semantica.py) | nada | `tags_governadas` |
| Modelo de dados e Wiki (P42) | Modelo ER, chaves e linhagem do Unity Catalog | N1 | [`governanca/modelo_dados.py`](../modelo_dados.py) | nada | — |
| Genie (E6, P21) | Espaço Genie com perguntas de avaliação | N0 | [`governanca/genie.py`](../genie.py) | nada | `genie`, `databricks_sql` |
| Avaliação da Genie (P24, P26) | genie-agent-scanner, sem app (sem app por decisão do dono) | N0 | [`governanca/genie/scanner/`](../genie/scanner) | nada | `genie` |
| Prontidão da ontologia (P25) | App genie-ontology-readiness, com histórico no Lakebase (app já instalado: genie-ontology-readiness) | N2 | [`governanca/ontologia_readiness/`](../ontologia_readiness) | nada | `lakebase` |
| Painéis e alertas (E6, E8) | Painéis AI/BI e alertas SQL | N0 | [`paineis_financeiros/`](../../paineis_financeiros) | nada | `databricks_sql` |
| Sustentação (E8, P40) | Tabelas de sistema de jobs e pipelines | N1 | [`sustentacao/`](../../sustentacao) | nada | `databricks_sql` |
| Custo e uso (E7, P30) | Custo no padrão FOCUS pelas tabelas de sistema | N1 | [`finops/`](../../finops) | nada | — |
| Conformidade (E7, P35) | Completa: tabelas de sistema e sonda diária | N1 | [`conformidade/`](../../conformidade) | nada | `jobs` |
| Identidade dos jobs | Jobs como service principal | N1 | [`dqx_studio/`](../../dqx_studio) | nada | `jobs` |

## Capacidades

| Capacidade | Nível | Estado | Como foi testado | Se faltar, peça a |
|---|---|---|---|---|
| `ler_base`: SELECT na base bruta | N0 | sim | SELECT … LIMIT 0 respondeu | dono da base: SELECT na tabela, USE SCHEMA e USE CATALOG |
| `criar_tabela`: criar tabela e view no destino (CREATE TABLE, ou CREATE SCHEMA no catálogo) | N0 | sim | CREATE SCHEMA no catálogo pos_venda: sim (quem cria o schema é dono dele) | dono do catálogo ou do schema de destino |
| `criar_funcao`: criar função no destino (CREATE FUNCTION) | N0 | sim | CREATE SCHEMA no catálogo pos_venda: sim (quem cria o schema é dono dele) | dono do catálogo ou do schema de destino |
| `criar_mv`: criar materialized view e streaming table no destino (CREATE MATERIALIZED VIEW) | N0 | sim | CREATE SCHEMA no catálogo pos_venda: sim (quem cria o schema é dono dele) | dono do catálogo ou do schema de destino |
| `jobs`: criar e rodar jobs | N0 | provável | a API de jobs respondeu; criar job é o padrão para todo usuário | admin do workspace |
| `serverless`: computação serverless para jobs e pipelines | N0 | provável | padrão da documentação: todo usuário usa o serverless dos jobs, salvo restrição do admin | admin do workspace |
| `pipelines`: pipelines Lakeflow (o serverless dispensa a permissão de criar cluster) | N0 | provável | a API de pipelines respondeu | admin do workspace |
| `warehouse`: um SQL warehouse que você pode usar (CAN USE) | N0 | sim | warehouse 5f010b8396e591fb usado nas consultas | admin do workspace ou dono do warehouse |
| `databricks_sql`: Databricks SQL: painéis AI/BI e alertas | N0 | provável | a API de painéis respondeu | admin do workspace (entitlement Databricks SQL) |
| `genie`: Genie ligada no workspace | N0 | provável | a API da Genie respondeu | admin da conta (recursos de IA de parceiros) e admin do workspace |
| `information_schema`: system.information_schema (colunas, tags e chaves) | N0 | sim | SELECT … LIMIT 0 respondeu | admin do metastore |
| `linhagem`: linhagem do Unity Catalog (system.access.table_lineage) | N1 | sim | SELECT … LIMIT 0 respondeu | admin da conta ou do metastore |
| `sistema_sustentacao`: tabelas de sistema de jobs e pipelines (P40) | N1 | sim | 5 tabelas lidas por sustentacao/ responderam | admin da conta ou do metastore |
| `sistema_finops`: tabelas de sistema de custo e uso (P30) | N1 | sim | 9 tabelas lidas por finops/ responderam | admin da conta ou do metastore |
| `sistema_conformidade`: tabelas de sistema da conformidade (P35) | N1 | sim | 6 tabelas lidas por conformidade/ responderam | admin da conta ou do metastore |
| `tags_governadas`: criar e atribuir tags governadas (CREATE e ASSIGN) | N1 | provável | 16 tags governadas do workspace; admin do workspace cria por padrão | admin da conta ou do workspace (CREATE); quem gerencia a tag (ASSIGN) |
| `service_principal`: um service principal com você no papel de usuário (servicePrincipal.user) | N1 | sim | 1 de 3 service principals com você no papel de usuário | admin do workspace |
| `conceder_catalogo`: conceder privilégio no catálogo (dono, MANAGE ou admin do metastore) | N2 | sim | dono do catálogo | dono do catálogo |
| `app_vaga`: criar app, com vaga livre | N2 | provável | 2 de 3 apps em uso | admin do workspace (limite e permissão de apps) |
| `lakebase`: projeto Lakebase para o estado do app (reusar ou criar) | N2 | provável | 1 projeto(s) Lakebase visíveis; criar projeto é o padrão para todo usuário | admin do workspace |

## Como ler

- **sim:** provado por leitura (`SELECT … LIMIT 0`, privilégio no `information_schema` ou papel lido).
- **provável:** a API respondeu e a documentação diz que todo usuário pode; só se prova criando o objeto, no gate do spec (G5, G6 e G8).
- **não testado:** o detector não tem como ler sem gravar; vale como não até alguém confirmar.
- **não:** a leitura foi recusada ou o recurso não existe.
- **O detector diz o que cabe; quem decide é o dono:** `--sem-app` registra um bloco sem app, e `--nivel-max` simula um nível mais baixo (tudo em código no N0) para subir depois.
- **Subir de nível não refaz nada:** as regras nascem no catálogo de regras, e os schemas e os nomes das regras são os mesmos nos três níveis (P38, P43).

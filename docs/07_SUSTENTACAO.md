# Manual de sustentação · pos_venda

> Documento incremental. Última atualização: **07/12/2026**. É o manual de quem mantém o domínio funcionando no dia a
> dia: o que roda, as metas, onde olhar, a rotina, o que fazer quando algo falha e como mudar sem quebrar.
> A prática é a [P40](04_FRAMEWORK.md#p40--tempo-de-execução-com-linha-de-base-desvio-sla-e-volume-a-partir-das-tabelas-de-sistema),
> o módulo é o [M13](02_PLAYBOOK.md#m13--sustentação-tempo-de-execução-linha-de-base-e-sla) e os números vêm de
> `pos_venda.sustentacao` ([README](../sustentacao/README.md)).

**Agendas ligadas em 24/11/2026** (carga 05:00, Studio 06:30, alerta 06:20), a sonda em 26/11 e o piloto C08 em 06/12.
**Provisório:** em 06/12, a linha de base da carga chegou a 20 execuções (`base_suficiente`), mas parte delas ainda
são as manuais de 19 a 23/11, com intervalos de 1 a 184 dias. Toda meta marcada com **(provisório)** vale como ponto
de partida. Revise depois de 20 execuções **da agenda**.

---

## 1 · Catálogo do que roda

**Cadeia diária** (horário de Brasília; agendas ligadas desde 24/11, a sonda desde 26/11):

```
05:00 pos_venda_carga_diaria ─► portao_regras ─► gerar_eventos ─► silver_lakeflow (pipeline) ─► gold_dimensoes
                                ─► gold_fato_snapshot ─► dq_metricas ─► ligar_dqx_studio
06:15 meta: carga terminada (SLA)
06:20 alerta de sustentação (SLA estourado ou desvio)
06:30 DQX Studio avalia 12 tabelas (agendamentos do Studio)
06:45 sonda da conformidade: sonda ─► chaves ─► contrato ─► kpis ─► drift
07:00 piloto C08 (piloto_credito_medalhao); meta 07:30; alerta do piloto 07:35
depois painéis AI/BI, Genie e Power BI leem a gold, a ontologia, as metric views e o schema bi
noite  loop noturno (tarefa agendada da nuvem, 00:30 a 04:15): só código, docs e geradores, no teto do plano
```

| O que | Tipo | Agenda | Dono | Depende de | Se falhar |
|---|---|---|---|---|---|
| `pos_venda_carga_diaria` | job (8 tarefas) | 05:00, **ligada** desde 24/11 | squad pós-venda | funções `pos_venda.regras`, landing e cadastro em `fonte` | sem foto do dia: painéis, Genie e Studio mostram o dia anterior |
| `pos_venda_carga_silver_lakeflow` | pipeline Lakeflow (serverless) | pela tarefa `silver_lakeflow` | squad pós-venda | bronze | silver parada; dimensões e fato não andam |
| `dqx-studio` | app (Lakebase `dqx-studio-db`) | ligado pela tarefa `ligar_dqx_studio`; para sozinho após 24 h | squad pós-venda | Lakebase ligado, warehouse | sem avaliação de qualidade do dia |
| agendamentos do DQX Studio | 12 tabelas no Studio | 06:30, **ligados** desde 24/11 | squad pós-venda | app ligado, foto do dia | sem histórico de qualidade do dia |
| `dqx-studio-task-runner` | job gerido pelo app | sob demanda (cada execução do Studio) | app `dqx-studio` | warehouse | execução do Studio falha |
| `pos_venda_dqx_codigo` | job (trilha A, P38) | sob demanda; timeout de 1 h | squad pós-venda | bronze, YAML das checagens | sem métricas por regra da trilha A |
| `pos_venda_carga_setup` | job | uma vez (cria schemas e cadastro) | squad pós-venda | — | só na reconstrução |
| `pos_venda_medalhao_sql`, `pos_venda_medalhao_lakeflow_job` | jobs legados | sob demanda | squad pós-venda | one-table | nada no fluxo diário (schemas `*_sql`, `*_ldp`) |
| `genie-ontology-readiness` | app | sob demanda | squad pós-venda | espaços Genie, Lakebase | sem nota de prontidão |
| "pos_venda · Qualidade de dados" | painel AI/BI | lê na abertura | squad pós-venda | `pos_venda.dq`, Studio | painel desatualizado |
| "pos_venda · KPIs financeiros" (Diretoria e Analista) | painéis AI/BI | lê na abertura | squad pós-venda | metric views | números do dia anterior |
| "pos_venda · Sustentação" | painel AI/BI | lê na abertura | squad pós-venda | `pos_venda.sustentacao` | sem visão de tempo e SLA |
| Pós-venda · Analista financeiro e Diretor financeiro | espaços Genie | sob demanda | squad pós-venda | metric views e ontologia | respostas com o dia anterior |
| "pos_venda · Sustentação: SLA ou desvio da carga" | alerta SQL | 06:20, 1 vez por dia, **ligado** desde 24/11 | squad pós-venda | `alerta_sustentacao` | ninguém é avisado do atraso |
| `pos_venda_conformidade_sonda` | job (5 tarefas, serverless): `sonda`, `chaves`, `contrato`, `kpis` e `drift` | 06:45, **ligada** desde 26/11; timeout de 40 min | squad pós-venda | visões de `pos_venda.conformidade` (criadas pelo `aplicar` local), `chaves_declaradas` (de `modelo_dados.py aplicar`), objetos `kpi_*` de `pos_venda.ontologia` (de `kpis.py aplicar`) e `colunas_foto` (de `schema_drift.py`) | sem histórico do dia; USO03 fica com a sonda anterior; a tarefa `chaves` **falha** quando uma PK do Unity Catalog repete (RELY falso, L100): corrija o grão no gerador e rode `aplicar_rely.py aplicar`; a tarefa `contrato` **falha** quando o Unity Catalog quebra a promessa do contrato da gold (runbook 5.13); `kpis` grava a paridade (runbook 5.14) e `drift` grava a foto das colunas (runbook 5.15) |
| `piloto_credito_medalhao` (piloto C08) | job do domínio piloto | 07:00, **ligada** desde 06/12 (D-014); meta 07:30 | squad pós-venda | bases do piloto (apelidos) | sem foto do piloto; a primeira execução da agenda (07/12) terminou às 07:06, no prazo |
| alerta de sustentação do piloto | alerta SQL | 07:35, **ligado** desde 06/12 | squad pós-venda | `sustentacao` do piloto | atraso do piloto sem aviso |
| monitor de anomalia (Data Quality Monitoring) | monitor da plataforma no schema `pos_venda.gold` | gerenciada pela plataforma, desde 07/12 | squad pós-venda | tabelas da gold | sem aviso de frescor ou completude fora do padrão (runbook 5.17) |
| loop noturno | tarefa agendada da nuvem ([noturno/](../noturno/README.md)) | 00:30 a 04:15 | dono do projeto | GitHub e teto de cota do plano | nada no fluxo diário; o backlog não anda |
| 5 alertas `[Observabilidade]` | alertas SQL (jobs ocultos, L79) | de 4 vezes por dia (queries lentas, desde 02/12) a 1 vez por dia | dono do bundle `observabilidade-framework` | tabelas de sistema | só leitura para o pós-venda |

O inventário vivo dos jobs do projeto é `pos_venda.sustentacao.jobs_monitorados`. A lista completa de objetos fica no
[inventário](INVENTARIO.md).

## 2 · SLAs e metas

| Meta | Valor | Como medir | Situação |
|---|---|---|---|
| Carga terminada | até **06:15** (antes do Studio às 06:30) | `sustentacao.sla_diario` (só a execução da agenda conta, L91) | no prazo todos os dias de 25 a 29/11 (5 de 5 execuções da agenda) |
| Duração da carga | mediana de 15,37 min; p95 de 17,15 min **(provisório)** | `sustentacao.linha_base` (tipo job) | 20 execuções na base em 06/12 (em 30/11: 14,83 e 16,94 min, com 18; em 24/11: 14,53 e 16,05, com 12); a última, de 05/12, levou 17,49 min, com folga projetada de 57,9 min até a meta |
| Duração por tarefa | ver a tabela abaixo **(provisório)** | `sustentacao.linha_base` (tipo tarefa) | desvio = acima do p95 ou de 1,5 vez a mediana |
| Frescor | tabela com `atualizacao=diaria` escrita nos últimos 2 dias | regra USO01 em `conformidade.boas_praticas_dados` | atende desde que a agenda foi ligada: USO01 sem pendência em 26/11 |
| Disponibilidade do Studio | app `RUNNING` e "Application startup complete" antes das 06:30 | `databricks apps get dqx-studio`; tarefa `ligar_dqx_studio` | o app para após 24 h no Free Edition |
| Timeout do job | 2 vezes o p95 **(provisório)** | `sustentacao.ultima_execucao.timeout_sugerido_min`; regra PLT03 | 33 min no job de 24/11 a 07/12; a sugestão subiu para 34 min em 30/11 e para 35 min em 06/12; **35 min no job desde 08/12** (p95 de 17,15 min em 20 execuções, item N19) |

| Tarefa | Mediana (min) | p95 (min) | Em 24/11 (mediana · p95) | Setup normal |
|---|---|---|---|---|
| `portao_regras` | 3,74 | 4,38 | 3,59 · 3,73 | cerca de 3 min (primeira tarefa) |
| `gerar_eventos` | 0,78 | 3,77 | 3,05 · 4,37 | poucos segundos depois do portão |
| `silver_lakeflow` | 5,47 | 7,39 | 6,81 · 7,39 | cerca de 1,5 min até o update |
| `gold_dimensoes` | 3,79 | 4,06 | 3,65 · 4,17 | cerca de 2,5 min (depois do pipeline) |
| `gold_fato_snapshot` | 0,41 | 0,70 | 0,40 · 2,09 | segundos |
| `gold_fato_baixa` | 0,39 | 0,40 | não existia | segundos; 6 execuções na base (desde 28/11) |
| `dq_metricas` | 0,58 | 0,65 | 0,39 · 0,65 | segundos |
| `ligar_dqx_studio` | 2,08 | 2,42 | 0,11 · 2,11 | 2,3 min quando o app estava parado, o que agora é o normal |

Valores de `sustentacao.linha_base` em 06/12/2026 (de 6 a 20 execuções por tarefa, em `sustentacao/conferencia.json`), todos
**(provisório)**. O pipeline `silver_lakeflow` tem mediana de 4,88 min e p95 de 5,74 min no update. O que mudou desde 24/11: o `ligar_dqx_studio` passou a levar 2,3 min quase todo dia, porque o app para depois de 24 h e a tarefa
o liga de novo; o `gerar_eventos` caiu, provavelmente porque as cargas da agenda não acham dia novo (as fotos já vão até 09/01/2027).
Na semana de 23 a 29/11, os desvios da carga passaram do p95 por menos de 1 min, abaixo do piso de ruído do alerta. A duração não
acompanha o volume: 184 dias levaram 14,5 min, e 1 dia, cerca de 14 (L89).

## 3 · Onde olhar

| Pergunta | Onde | Quem recebe aviso |
|---|---|---|
| A carga rodou? Quanto demorou? Algo passou do normal? | painel "pos_venda · Sustentação"; `sustentacao.execucoes_tarefa`, `desvios`, `sla_diario`, `ultima_execucao` | alerta de sustentação: quem implantou o bundle (`workspace.current_user`), quando ligado |
| Por que demorou? | `sustentacao.volume_execucao`, `atualizacoes_pipeline` (espera e update), `execucoes_tarefa` (setup × execução) | — |
| O que fazer nesta tarefa? | `sustentacao.matriz_tarefas` e a [matriz de resiliência](02_PLAYBOOK.md#matriz-de-resiliência) | — |
| Quanto custou? Quantas falhas? | `finops.uso_jobs_diario` (execuções, falhas, custo e custo das falhas) | — |
| O dado está em dia e governado? | `conformidade.pendencias` (USO01, TAG, DOC, LGPD, PLT) | — |
| A qualidade do dia está boa? | painel "pos_venda · Qualidade de dados"; `gold.dq_qualidade_diaria`, `gold.dq_barrados_por_motivo_dia`, `gold.dq_fato_orfas_diarias`; DQX Studio | — |
| Jobs com falha no workspace, custo alto, recursos sem tag | os 5 alertas `[Observabilidade]` | o dono do bundle `observabilidade-framework` |
| Qual é a nota de qualidade de cada domínio? Que coluna crítica está vazia? | `pos_venda.qualidade_central`: `v_score`, `v_falhas`, `v_resumo`, `v_incidentes`, `v_custo` e `v_completude` (preenchimento por tabela, coluna e dia, N56) | — |
| O mesmo KPI dá o mesmo número na Genie, no painel e no Power BI? | `pos_venda.ontologia.v_kpi_divergencias` (vazia é o normal) e `v_kpi_paridade`, gravadas pela tarefa `kpis` da sonda; [fichas](../governanca/kpis/FICHAS.md) | — |
| O layout de alguma tabela mudou de um dia para o outro? | `pos_venda.conformidade.v_schema_drift` e `v_schema_drift_resumo`, a partir da foto da tarefa `drift` | — |
| A gold saiu do padrão de frescor ou completude? | monitor de anomalia do schema `pos_venda.gold`; `system.data_quality_monitoring.table_results` | quem criou o monitor |
| Em que nível está cada pilar de governança e consumo? | [quadro de maturidade](../governanca/maturidade/MATURIDADE.md), por `python3 governanca/maturidade.py avaliar` (sem rede) | — |

## 4 · Rotina

**Diária (5 min, depois das 06:30):**
0. Rodar `python3 carga_diaria/conferir_dia.py ler`, que só lê. Ele resume a carga do dia, a coerência das versões
   (C19) e o Studio, com o runbook ao lado do que pedir atenção. Saída 0 é tudo certo. Desde 04/12 (N37), só
   aprova o que é do dia pedido: fotos gravadas cujo intervalo contém o dia, contagens presentes e avaliações
   do Studio entre as 06:30 e a meia-noite. Para conferir um dia passado, rode com a data; se o Studio já
   avaliou depois, a visão só guarda a última avaliação, e o dia pedido precisa de outra prova.
1. Abrir a página Sustentação. `Ocorrências para o alerta` deve estar em 0 e o SLA do dia em "no prazo".
2. Na linha da carga em "Última execução", conferir que o resultado é `SUCCEEDED` e que a duração está perto da
   mediana.
3. No painel de qualidade, conferir que a foto do dia apareceu e que os barrados por motivo estão no padrão.
4. Conferir que o DQX Studio avaliou as 12 tabelas depois das 06:30. O app `RUNNING` não basta: com o Lakebase
   desligado, ele aparece `RUNNING` e não avalia nada (L130).
5. Depois das 06:45, conferir que a sonda terminou com sucesso, que `ontologia.v_kpi_divergencias` está vazia e
   o que apareceu em `conformidade.v_schema_drift` para o dia (runbooks 5.14 e 5.15).
6. Depois das 07:30, conferir o SLA do piloto C08 na `sla_diario` do piloto.
7. Se algo estiver fora, ir ao runbook da seção 5 e registrar no CHANGELOG.

**Semanal:**
- Rodar `python3 conformidade/gerar_conformidade.py registrar` e `conferir`, e ler `pendencias`.
- Rodar `python3 sustentacao/gerar_sustentacao.py conferir`. Revisar `desvios` e a linha de base: com 20 execuções da
  agenda, tirar o **(provisório)** das metas.
- Abrir `finops.uso_jobs_diario`: falhas e custo das falhas na semana.
- Conferir os disparos dos alertas (PLT06) e o custo da origem "Alerta SQL" em `finops.uso_consultas_diario`.
- Ler `qualidade_central.v_completude` da semana: coluna crítica com taxa caindo pede o runbook 5.16.
- Rodar `python3 governanca/maturidade.py avaliar` (sem rede) e ver se algum pilar desceu de nível (P53).

**Mensal:**
- Reconferir a Genie: `python3 governanca/genie.py avaliar` (meta: todas certas, 30/30 desde 01/12; gasta cota).
- Reconferir o Power BI: `gerar_powerbi.py referencia` (meta: todos iguais, 23/23 desde 01/12) e a paridade dos painéis.
- Rodar a auditoria de metadados (`governanca/auditar_metadados.py`): 100% descrito e 0 dado pessoal sem tag.
- Rever o custo do mês (`finops.squad_custo_mensal`) e o crescimento da fato (seção 9).
- Rever esta seção e a matriz por tarefa. Toda lição nova vira linha de runbook.

## 5 · Runbooks

Formato de cada runbook: **sintoma → onde ver → diagnóstico → ação → como confirmar**.

### 5.1 Portão BDD falhou
- **Sintoma:** a tarefa `portao_regras` termina `FAILED`, e as outras não rodam (sem foto do dia).
- **Onde ver:** `sustentacao.execucoes_tarefa` (resultado e `codigo_termino`); log da tarefa no job.
- **Diagnóstico:** qual cenário falhou. Mudou a função em `pos_venda.regras`? O cenário ficou velho porque a regra de
  negócio mudou? Ou foi o timeout da Statement Execution API (L58)?
- **Ação:** corrigir a função (`regras/funcoes.py`) ou o cenário (`regras/features/`). Depois, rodar os cenários e a
  paridade localmente ([regras/README.md](../regras/README.md)) e rodar o job de novo.
- **Como confirmar:** o portão volta a `SUCCEEDED` com 42/42 cenários, e a carga do dia termina.

### 5.2 Cota esgotada (L01)
- **Sintoma:** "free daily limit" ou "The request could not be processed by the warehouse"; o warehouse fica
  `STOPPED`, e os scripts param com `CotaEsgotada`.
- **Onde ver:** `databricks warehouses get 5f010b8396e591fb`; o consumo do dia em `finops.uso_consultas_diario`.
- **Diagnóstico:** o que gastou a cota. Os suspeitos são o alerta horário do bundle de observabilidade (L79), as
  avaliações da Genie e as cargas grandes.
- **Efeito nas agendas (L125):** a agenda não cria execução, nem com falha, e os alertas não avaliam. Por isso o
  alerta de sustentação não avisa, e `sla_diario` mostra "sem execução da agenda" quando a cota voltar.
- **Ação:**
  - Esperar a renovação. A documentação não diz a hora: fala do resto do dia e, em casos extremos, do resto do mês.
    Em 02 e 03/12, a cota não voltou à meia-noite UTC (L125).
  - Não forçar, e não rodar cargas no dia de uma demonstração. Aconteceu em 24/11, depois do `testar` da sustentação,
    e de novo em 02/12, às 21:05.
  - Quando a cota voltar, conferir o `databricks jobs list-runs` da carga e da sonda. Dia sem execução se refaz por
    backfill (L103), com o sim do dono.
- **Como confirmar:** `SELECT 1` pela Statement Execution API (`governanca/sql_util.py`). Enquanto a cota está
  esgotada, ele falha em 1 s e não gasta nada.
- **Antes de refazer a carga diária:** confira se há buraco no bronze. Com `proximo`, a noite perdida não deixa dia faltando (seção 6).

### 5.3 Carga não rodou (frescor)
- **Sintoma:** USO01 cai, `sla_diario` mostra "sem execução da agenda" ou "falhou", e os painéis mostram a foto do dia
  anterior.
- **Onde ver:** `sustentacao.sla_diario`, `ultima_execucao`; `conformidade.pendencias` (USO01).
- **Diagnóstico:** a agenda está pausada? O job falhou (veja 5.1 e 5.4)? A cota acabou (5.2)?
- **Ação:** rodar o dia que faltou:
  `databricks bundle run carga_diaria -t dev --profile dbx-workshop --params data_inicio=AAAA-MM-DD,data_fim=AAAA-MM-DD`
  (seção 6).
- **Como confirmar:** a execução fica `SUCCEEDED` em `execucoes_job`, `volume_execucao` mostra eventos gravados e USO01
  volta a atender.

### 5.4 Execução lenta (acima do p95)
- **Sintoma:** uma linha em `sustentacao.desvios`, ou o alerta de sustentação dispara. O alerta só avisa o desvio de
  60 s ou mais acima do limite que o volume não explica (L92).
- **Onde ver:** `desvios.provavel_causa`; `execucoes_tarefa` (`setup_s` × `execucao_s`); `atualizacoes_pipeline`
  (`espera_s`); `volume_execucao`.
- **Diagnóstico:** separe volume de lentidão (L89).
  - **Espera por computação:** o setup subiu e a execução não. É a fila do serverless, não o código.
  - **Volume maior:** o intervalo tem mais dias que a base, como num backfill.
  - **Lentidão com o mesmo volume:** a execução subiu com o mesmo volume. Ler o log da tarefa ou o event log do update.
- **Ação:**
  - espera por computação: nada a corrigir; acompanhar se repete;
  - volume maior: esperado, sem ação;
  - lentidão: corrigir a consulta ou a tabela. Se a carga corre risco de passar das 06:15, avisar quem usa a foto.
- **Como confirmar:** a próxima execução fica abaixo de `limite_desvio_s` em `linha_base`.

### 5.5 Quarentena acima do normal
- **Sintoma:** `gold.dq_barrados_por_motivo_dia` sobe, e o painel de qualidade mostra mais não aptos.
- **Onde ver:** `silver.pendencia_evento_quarentena` (linha original e motivo); `gold.dq_qualidade_diaria`; o DQX
  Studio.
- **Diagnóstico:** qual motivo subiu e desde quando. É dado novo na origem, código novo ou um incidente programado
  (`JANELAS` em `carga_diaria/gerar_carga.py`)?
- **Ação:** corrigir na origem; a barreira está certa em barrar (P09). Depois da correção, reprocessar conforme a
  seção 6.
- **Como confirmar:** os barrados voltam ao padrão do motivo, e aptos + quarentena = bronze no dia.

### 5.6 Órfãs na fato
- **Sintoma:** `gold.dq_fato_orfas_diarias` mostra linhas além das esperadas. A forma de pagamento `NAO_CADASTRADA` é
  órfã de propósito.
- **Onde ver:** `gold.dq_fato_orfas_diarias`; o painel de qualidade; a consulta 8 do
  [roteiro](../dqx_studio/demo/ROTEIRO.md).
- **Diagnóstico:** é um código novo sem cadastro (L83) ou uma chave digitada errado?
- **Ação:** cadastrar na origem ou na dimensão. Na ontologia, a chave órfã tem o membro "não identificado", para não
  sumir dinheiro na Genie (L87).
- **Como confirmar:** as órfãs zeram, ou ficam só as explicadas, e o total da fato bate com o painel.

### 5.7 DQX Studio parado ou com HTTP 502 (L85)
- **Sintoma:** o app está `STOPPED`, as submissões voltam HTTP 502 ou aparece `lakebase_connection_unavailable`. Ou
  o app está `RUNNING` e a API responde 503 "DQX Studio setup is required": é o Lakebase desligado, e o `/api/health`
  responde ok mesmo assim (L130).
- **Onde ver:** `databricks apps get dqx-studio`; `databricks apps logs dqx-studio`; a saída da tarefa
  `ligar_dqx_studio` (campo `lakebase`: `já ligado`, `religado` ou `não conferido`);
  `databricks postgres get-endpoint` (campo `disabled`).
- **Diagnóstico:** o app parou após 24 h, ainda está subindo (reinstala os pacotes por cerca de 1 min) ou o Lakebase
  está desligado. A tarefa `ligar_dqx_studio` religa o endpoint e reinicia o app sozinha (L130); se ela falhou com
  "não religou em 10 min", a cota do dia ainda não voltou.
- **Ação:** `databricks apps start dqx-studio --profile dbx-workshop`. Se o Lakebase estiver desligado,
  `databricks postgres update-endpoint ... spec.disabled=false` e reiniciar o app (`apps stop` e `apps start`).
  Esperar "Application startup complete" antes de submeter.
- **Como confirmar:** `GET /api/v1/registry-rules` responde 200, e o replay ou o agendamento roda sem nenhuma linha
  "erro submeter".

### 5.8 View recriada sem tags e Wiki (L31)
- **Sintoma:** TAG01 e TAG02 caem em `conformidade.pendencias`, e a Genie perde contexto da view.
- **Onde ver:** `conformidade.pendencias` filtrada pela view; a sonda `conformidade.sonda_views`.
- **Diagnóstico:** a view foi recriada com `CREATE OR REPLACE` fora de `garantir_view`.
- **Ação:** rodar `python3 governanca/aplicar_semantica.py` e republicar as Wikis. Em código novo, usar `garantir_view`
  (`carga_diaria/views_preservadas.py`).
- **Como confirmar:** as pendências de TAG somem no próximo `conformidade conferir`, e a auditoria fica em 100%.

### 5.9 Painel diferente do Power BI (L86)
- **Sintoma:** a paridade fica abaixo de 23/23 em `paineis_financeiros/powerbi/gerar_powerbi.py referencia`.
- **Onde ver:** `paineis_financeiros/powerbi/VALORES_DE_REFERENCIA.md`.
- **Diagnóstico:** uma medida semiaditiva (início ou fechamento) foi somada por grupo, e há grupos novos no meio do
  mês.
- **Ação:** calcular no total, com zero para o grupo que não existia, em `paineis_financeiros/gerar_paineis.py`. Depois,
  gerar e publicar no mesmo link.
- **Como confirmar:** 23/23 na referência.

### 5.10 Genie deixando dinheiro de fora (L87)
- **Sintoma:** a avaliação fica abaixo de 30/30, ou uma resposta traz um total menor que o do painel.
- **Onde ver:** `governanca/genie/avaliacao.json`; a SQL gerada pela Genie.
- **Diagnóstico:** um filtro de nulo numa chave órfã (produto, canal) tirou linhas.
- **Ação:** membro "não identificado" nas metric views (`governanca/gerar_ontologia_sql.py`); atualizar o gabarito e
  rodar `python3 governanca/genie.py avaliar` (gasta cota).
- **Como confirmar:** 30/30.

### 5.11 Checagem do DQX como código quebrando (L88)
- **Sintoma:** o job `pos_venda_dqx_codigo` falha ao validar as checagens.
- **Onde ver:** o log do job; `dqx_codigo/checks_pendencias.yml`.
- **Diagnóstico:** função de checagem com tipo que a versão do DQX não aceita. No DQX 0.17.2, `is_in_list` com texto
  falhou.
- **Ação:** usar `sql_expression` com `IN` para o domínio de texto. Validar o YAML e rodar o job
  ([dqx_codigo/README.md](../dqx_codigo/README.md)).
- **Como confirmar:** o job fica `SUCCESS`, e toda regra aparece nas métricas, mesmo com zero.

### 5.12 Alerta caro: mais de 4 disparos por dia (PLT06)
- **Sintoma:** PLT06 em "atenção", e o custo SQL da origem "Alerta SQL" sobe.
- **Onde ver:** `conformidade.recursos` e `conformidade/alertas.json`; `finops.uso_consultas_diario`.
- **Diagnóstico:** cada disparo acorda o warehouse por até 10 minutos (auto-stop), e o alerta horário custou
  US$ 29,73 em 7 dias (L79).
- **Ação:**
  - alerta do pós-venda: espaçar a agenda para até 4 por dia, ou pausar;
  - alertas `[Observabilidade]`: recomendar ao dono do bundle, que é só leitura para nós.
- **Como confirmar:** PLT06 atende depois de `gerar_conformidade.py alertas` e `aplicar`.

### 5.13 Contrato da gold quebrado (tarefa `contrato` da sonda)

**Sintoma:** a tarefa `contrato` do job `pos_venda_conformidade_sonda` falha com "quebra(s) do contrato da gold".

1. Veja o que divergiu: `SELECT * FROM pos_venda.conformidade.contrato_conferencia WHERE verificado_em = (SELECT
   max(verificado_em) FROM pos_venda.conformidade.contrato_conferencia) ORDER BY classe, tabela, coluna`.
2. Se a mudança no Unity Catalog foi um erro (coluna apagada, tipo trocado, tag `dado_pessoal` perdida ao recriar a
   tabela, L31), corrija pelo gerador da tabela e rode a carga ou o `aplicar` de novo.
3. Se a mudança é intencional, a promessa mudou: suba `VERSAO_CONTRATO` em `governanca/contratos.py`, rode `ler` e
   `gerar`, registre no CHANGELOG e faça o deploy do bundle da conformidade, que leva o notebook novo.

Aviso (coluna, FK ou tag nova) não falha a tarefa: gere o contrato de novo quando for conveniente.

### 5.14 KPI divergente entre consumidores (tarefa `kpis` da sonda, P52)

**Sintoma:** `pos_venda.ontologia.v_kpi_divergencias` tem linha depois das 06:45.

1. Veja a `situacao` de cada linha: `diferente` (o consumidor deu outro número), `erro` (a consulta falhou) ou
   `sem_conferencia` (o KPI não foi conferido no consumidor).
2. `diferente`: compare a consulta do consumidor com a [ficha do KPI](../governanca/kpis/FICHAS.md). A causa costuma
   estar na definição que só um lado mudou (metric view, painel, Genie ou Power BI). Corrija a fonte do lado errado e
   gere de novo; nunca ajuste a referência para bater.
3. `erro`: rode `python3 governanca/kpis.py conferir` (warehouse) e leia a mensagem. Se for cota, é o runbook 5.2.
4. `sem_conferencia`: a tarefa não rodou ou o KPI é novo; confira a execução da sonda.

**Como confirmar:** `kpis.py conferir` com todos iguais e a visão vazia na sonda seguinte.

### 5.15 Mudança de layout (schema drift)

**Sintoma:** `pos_venda.conformidade.v_schema_drift` tem linhas no dia.

1. `de_fora = true` (camada que recebe a origem): a mudança não veio de um deploy nosso. Confira com a origem e veja
   se o contrato da gold (runbook 5.13) ou o portão foram afetados.
2. `de_fora = false`: confira se houve deploy ou `aplicar` no dia (CHANGELOG). Se houve, é esperado; se não houve,
   descubra quem mudou o objeto.
3. `ativo_removido` ou `coluna_removida` numa visão que alimenta painel ou Genie: confira os consumidores (P46, P52).

**Como confirmar:** a próxima foto não traz a mudança de novo, e a sonda segue com sucesso.

### 5.16 Completude de coluna crítica caiu

**Sintoma:** em `pos_venda.qualidade_central.v_completude`, a `taxa_preenchimento` de uma coluna crítica caiu em
relação aos dias anteriores.

1. Veja a camada: se caiu na bronze, o dado já chegou assim da origem; se só na gold, a causa está na carga.
2. Confira se alguma regra do catálogo cobre a coluna (`regras/catalogo/README.md`). Se não cobre e a coluna importa
   para um KPI, proponha a regra ao dono do dado (P41); não crie regra sem o sim dele.
3. Na gold, confira o dia na quarentena e as órfãs (runbooks 5.5 e 5.6).

**Como confirmar:** a taxa volta ao padrão no dia seguinte ou a causa fica registrada no CHANGELOG. A causa das
lacunas da última medição (celular e e-mail na `dim_cliente`, apólice e valor na foto) ainda não foi medida.

### 5.17 Alerta do monitor de anomalia na gold

**Sintoma:** o monitor do Data Quality Monitoring marca uma tabela da gold fora do padrão de frescor ou completude.

1. Leia `system.data_quality_monitoring.table_results` da tabela e do dia.
2. Frescor: é o runbook 5.3 (carga não rodou). Completude: é o runbook 5.16.
3. Logo depois de criado, o monitor fica em treino (`Training`), e a completude aparece como `Unknown`; isso não é
   alerta.

**Como confirmar:** a próxima varredura do monitor volta a `Healthy`. A frequência das varreduras e o custo diário do
monitor ainda não foram conferidos.

## 6 · Reprocessamento

- **Intervalo:** o job recebe `data_inicio` e `data_fim`. Sem parâmetros (`proximo`), carrega o dia seguinte ao
  último do bronze (v1.6.1): noite sem execução não deixa buraco, só atrasa a simulação um dia. Para refazer um dia ou
  uma janela:
  `databricks bundle run carga_diaria -t dev --profile dbx-workshop --params data_inicio=AAAA-MM-DD,data_fim=AAAA-MM-DD`.
- **Idempotência por tarefa:**
  - `gerar_eventos` pula o dia que já está no bronze. A guarda filtra os nulos da subconsulta (L82).
  - O bronze só acrescenta (P06).
  - A silver anda pelo Auto CDC, com `SEQUENCE BY data_extracao`.
  - As dimensões são recriadas a partir da silver atual.
  - A fato troca as fotos do intervalo numa escrita só (`INSERT ... REPLACE WHERE`, L102): rodar de novo não duplica, e
    uma falha no meio deixa as fotos anteriores no lugar.
  - **Versões fora do intervalo:** as dimensões versionadas (SCD2) são recalculadas inteiras, mas a fato só regrava as
    fotos do intervalo. Se um evento atrasado muda o início de uma versão, as fotos dos dias seguintes ficariam
    apontando para uma chave de versão que saiu da dimensão (reavaliação de 02/12, achado 1). Por isso, depois da troca,
    o notebook 30 confere a versão de **todas** as fotos, corrige por `MERGE` só as incoerentes e confere de novo (C19,
    L120). A saída da tarefa traz `versoes`: `incoerentes_antes`, `corrigidas` e `incoerentes_depois`.
  - **Presença fora do intervalo (C26; por decisão do dono em 05/12, a proteção é este passo, sem conferência
    automática):** o portão confere a versão, não a presença da parcela. Se uma extração antiga
    chega depois das seguintes (um dia perdido e reprocessado mais tarde), a silver pode fechar uma parcela antes do fim
    do intervalo reposto, e as fotos dos dias seguintes continuam com ela em aberto. Nesse caso, reponha do dia afetado
    até o último dia carregado. A carga diária, com uma extração por dia, não produz o caso, porque a silver é
    sequenciada por `data_extracao` (reavaliação de 03/12).
  - **Se a tarefa `gold_fato_snapshot` falhar com `VersoesIncoerentes`:** sobrou foto com versão que não confere com as
    dimensões, ou a conferência não viu todas as linhas da fato. A mensagem traz o relatório. Causas prováveis: versão
    duplicada ou com buraco na dimensão (veja o notebook 20) ou escrita concorrente na fato. Corrija a dimensão e repare a
    execução a partir da tarefa das dimensões. Não desligue o portão para a carga passar.
- **Depois de corrigir na origem:** o evento corrigido chega numa extração seguinte e passa pela barreira. A linha que
  ficou na quarentena é evidência e não se apaga. Full refresh do pipeline só com decisão do dono, porque refaz a
  silver histórica a partir do bronze.
- **Reparar em vez de rodar tudo:** reparar a execução do job a partir da tarefa que falhou mantém as tarefas que já
  terminaram.
- **Replay do Studio:** com o app ligado e pronto (L85),
  `cd dqx_studio/regras && python3 -u rodar_ciclos.py <semanas> --replay`, que avalia todas as linhas. Para os
  agendamentos, `python3 registro_studio.py executar`.
- **Conferir depois:**
  - `sustentacao conferir`, com o volume por execução igual às tabelas;
  - `dqx_studio/painel/aplicar_e_testar.py`;
  - a paridade dos painéis.

## 7 · Mudança e deploy

1. Mudar a **fonte** (o gerador), nunca o arquivo gerado (AGENTS.md, fonte × gerado).
2. `gerar` e, onde houver, `testar` (só leitura).
3. `databricks bundle validate -t dev --profile dbx-workshop`.
4. Com aprovação (G6): `databricks bundle deploy -t dev --profile dbx-workshop`. Leia a linha de arquivos apagados do
   deploy (L74).
5. `aplicar` e `conferir` do módulo. Registrar no [CHANGELOG](CHANGELOG.md) com a conferência.
6. Commit e push com aprovação, depois da varredura de token, e-mail e caminho local (L70).

**Ligar as agendas** (decisão do dono, G9). Neste workspace, o target `dev` já liga a carga, o alerta e a sonda, e
`bundle deploy -t dev` sem `--var` as mantém ligadas (L106). Num workspace novo, com o bloco `variables` do target apagado, ligue com:
- carga: `cd carga_diaria && databricks bundle deploy -t dev --var="carga_schedule_status=UNPAUSED"`;
- Studio: `cd dqx_studio/regras && python3 registro_studio.py ligar`;
- alerta de sustentação: `cd sustentacao && databricks bundle deploy -t dev --var="alerta_status=UNPAUSED"`.

Ligue os três juntos: o alerta sem a agenda acusa "agenda pausada" como normal, e a agenda sem o alerta deixa o atraso
sem aviso.

**Rollback:**
- **Código e recursos:** `git revert` do commit, `gerar` e `bundle deploy` de novo. O bundle é declarativo e volta ao
  estado do commit.
- **Visões:** `aplicar` no commit anterior. Só recria o que mudou, e `garantir_view` devolve as tags (L31).
- **Dados:** rodar o intervalo afetado (seção 6). A fato regrava as fotos.
- **Agenda:** fazer o deploy com `PAUSED`.

## 8 · Escalonamento (RACI)

R = executa, A = responde, C = consultado, I = informado. No Free Edition todos os papéis são a mesma pessoa. A tabela
diz quem seria em produção.

| Situação | Origem (sistema de cobrança) | Dono do catálogo `pos_venda` | Squad pós-venda | Plataforma (engenharia de dados) | Dono do bundle de observabilidade |
|---|---|---|---|---|---|
| Carga falhou ou atrasou | I | I | R/A | C (warehouse, serverless) | — |
| Quarentena ou órfãs acima do normal | R (corrige o dado) | I | A (diagnóstico e reprocessamento) | — | — |
| Regra de negócio mudou (portão) | C | C | R/A | — | — |
| Cota ou warehouse | — | I | C | R/A | C (alertas que consomem) |
| Tags, descrição e dado pessoal | — | A | R | C | — |
| App do Studio ou Lakebase parado | — | — | R/A | C | — |
| Alerta caro ou quebrado do bundle | — | — | I | C | R/A |
| Ligar agendas, deploy em produção | — | A | R | C | — |

## 9 · Capacidade e custo

- **Warehouse:**
  - 1 SQL warehouse (`5f010b8396e591fb`), com cota diária de computação e auto-stop;
  - é o recurso escasso: painéis, Genie, alertas, conformidade, FinOps e sustentação disputam a mesma cota (L01);
  - o pipeline e os notebooks da carga usam computação serverless de job, não o warehouse.
- **Volume (24/11/2026):**
  - a fato tem **34,0 milhões de linhas** em 10 cargas (cerca de 250 mil linhas por foto);
  - o bronze tem **1,72 milhão de eventos** (cerca de 8,5 mil por dia).
  - Na agenda diária, a fato cresce cerca de 7,5 milhões de linhas por mês **(estimativa)**.
- **Tempo:** a duração é quase toda fixa: setup da computação e subida do pipeline (L89). O volume diário não é o
  gargalo hoje.
- **Custo:** a preço de lista, em `pos_venda.finops`.
  - US$ 0,09 por execução de job do pós-venda em novembro ([FinOps](../finops/README.md)).
  - O custo das execuções com falha fica em `finops.uso_jobs_diario.custo_falhas_usd`.
  - Cada disparo de alerta acorda o warehouse (L79).

## 10 · Indicadores da sustentação

| Indicador | Definição | Fonte | Hoje |
|---|---|---|---|
| % de dias no SLA | dias "no prazo" ÷ dias com execução da agenda | `sustentacao.sla_diario` | 5 de 5 de 25 a 29/11; o piloto C08, 1 de 1 em 07/12; recalcule na conferência semanal |
| Falhas | execuções com falha por semana | `finops.uso_jobs_diario` | 23 com sucesso em 24 execuções da carga (06/12, `sustentacao/conferencia.json`) |
| Tempo para resolver | fim da execução com falha → fim da próxima com sucesso | `sustentacao.execucoes_job` | sem incidente real ainda |
| Custo das falhas | custo a preço de lista das execuções com falha | `finops.uso_jobs_diario` | ver a visão |
| Frescor | % das tabelas diárias escritas em 2 dias (USO01) | `conformidade.boas_praticas_dados` | depende da agenda |
| Desvios | execuções acima do limite por semana, por causa provável | `sustentacao.desvios` | 10 da carga e 40 do task runner do Studio desde 19/11; o alerta só avisa os de 60 s ou mais sem ser volume (L92) |

## 11 · Incidentes

**Modelo sem culpa:** o registro descreve o sistema, não a pessoa. Copie para o CHANGELOG do dia:

```markdown
### Incidente: <o que o usuário viu>
- **Início e fim:** <horário de Brasília> · **Impacto:** <quem ficou sem o quê e por quanto tempo>
- **Linha do tempo:** detecção (alerta, painel, pessoa) → diagnóstico → ação → confirmação
- **Causa:** <a causa técnica, com a evidência (visão, log, consulta)>
- **O que funcionou e o que não funcionou:** <runbook, alerta, painel>
- **Ações:** <correção feita> · <prevenção, com dono e data>
- **Conferência:** <comando e resultado que provam a volta ao normal>
```

**Do incidente à lição:** se a causa pode voltar em outro lugar, ela vira o próximo `L##` em
[03_LICOES_APRENDIDAS.md](03_LICOES_APRENDIDAS.md), no formato "o que aconteceu → regra que fica". A lição entra
também como linha da [matriz de resiliência](02_PLAYBOOK.md#matriz-de-resiliência) e como runbook na seção 5. Se a
regra virou código (uma checagem, um `conferir`), diga onde.

## 12 · Em produção

O que muda quando o domínio sair do Free Edition:

- **Agendas ligadas** (carga, Studio e alerta juntos, seção 7). Depois de 20 execuções da agenda, tire o
  **(provisório)** das metas e revise a hora meta.
- **Grupos como donos** de jobs, tabelas, painéis e alertas (regra EST04), e o job rodando como service principal
  (`run_as`).
- **Alertas para um destino do time:** e-mail de grupo ou Slack, por destino de notificação (`destination_id` em vez de
  `user_email`). Tags `project` e `team` também nos alertas.
- **Timeout e regra de saúde no job:** `timeout_seconds` de 2 vezes o p95 (PLT03) e uma regra `RUN_DURATION_SECONDS`
  no p95. Assim o próprio Jobs avisa da lentidão.
- **Dev e prod:** targets separados nos bundles (`mode: production` em prod), catálogo de produção e deploy só pelo
  pipeline de CI.
- **CI/CD:** a cada pull request, `gerar` + `bundle validate` + `testar`. No merge, `bundle deploy` em prod com service
  principal e `conferir` dos módulos. A varredura de segredos (L70) roda no CI.
- **Warehouse sem cota diária:** dimensionar pelo pico das 06:00 às 07:00, quando rodam carga, Studio, painéis e
  alerta.

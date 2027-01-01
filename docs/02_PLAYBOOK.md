# Playbook · domínio de dados com qualidade, governança e IA no Databricks

> Documento incremental. Última atualização: **27/12/2026**. Cada módulo tem um **critério de saída** verificável;
> quando o projeto mudar, atualize o módulo afetado e registre no [CHANGELOG](CHANGELOG.md).

Este playbook transforma o que foi feito no pos_venda num **framework reaproveitável**. Ele serve para duas coisas:

1. **Recriar o pos_venda do zero**, de forma repetível: siga o [roteiro de reconstrução](#roteiro-de-reconstrução-do-pos_venda).
2. **Construir outro domínio** (outra base): comece pelo [perfil da base](#passo-0--perfil-da-base). As respostas dizem
   quais módulos usar e como configurar cada um.

---

## Princípios

| # | Princípio | Como aparece no pos_venda |
|---|---|---|
| 1 | **Tudo é código e idempotente**: gerar → aplicar → conferir. Rodar de novo não duplica nem quebra. | `gerar_carga.py`, `gerar_ontologia_sql.py`, `gerar_paineis.py`, `genie.py`; bundles DAB |
| 2 | **Definição única**: cada regra de negócio vive num lugar e é gerada para todos os consumidores. | metric views servem Genie e painéis; `gerar_sql.py` gera SQL e Lakeflow |
| 3 | **Toda etapa termina com uma checagem automática** (critério de saída). | `aplicar_e_testar.py`, `genie.py validar/avaliar`, `auditar_metadados.py` |
| 4 | **Governança é código, e nenhuma etapa pode desfazê-la.** | `aplicar_semantica.py`; `views_preservadas.garantir_view` no job |
| 5 | **Qualidade no começo e no fim**: barreira no pipeline (erro barra) e monitoramento (aviso alerta). | quarentena na silver + DQX Studio nas janelas |
| 6 | **A métrica respeita a natureza do dado** (aditiva, semiaditiva, coorte). | saldo de fechamento semiaditivo; recuperado aditivo; safra por coorte |
| 7 | **Preparado para falhar**: cota, token, rede e serviços desligados têm resposta prevista. | [matriz de resiliência](#matriz-de-resiliência) |
| 8 | **Documentação acompanha o código**, de forma incremental. | esta pasta `docs/` |

---

## Passo 0 · Perfil da base

Responda para cada base (tabela, sistema de origem ou domínio). As respostas escolhem os módulos e os parâmetros.
As perguntas de acesso (pode conceder no catálogo, há vaga de app, lê as tabelas de sistema) o detector de cenário
responde sozinho, só com leitura: `python3 governanca/cenario.py detectar` (P43).

Antes de construir, mais três perguntas:
- **O que já existe a partir da base?** `governanca/linhagem_base.py verificar` segue a linhagem só pela API. O dono
  escolhe avaliar o que existe, gerar novo e comparar, ou recomeçar (P45).
- **Que partes do framework esta base precisa?** `governanca/modulos.py avaliar` e `planejar` escolhem um, alguns ou
  todos os módulos do spec (P50).
- **Como o dono vai ver o ganho?** O antes × depois sai das etapas, sem número escrito à mão
  (`governanca/antes_depois.py`, P49).

| Pergunta | Respostas possíveis | O que muda no desenho |
|---|---|---|
| **Como os dados chegam?** | foto completa periódica · eventos incrementais · CDC de banco · arquivos | foto: compare fotos ou SCD; eventos: bronze append-only + Auto CDC; CDC: Lakeflow Connect ou Federation; arquivos: Auto Loader |
| **Frequência e volume por carga?** | diário pequeno · diário grande · contínuo | agenda do job; no DQX, janelas de 7 dias com todas as linhas ou amostra; streaming só se a latência exigir |
| **O que muda no tempo?** | nada · status · cadastro | nada: tabela simples; status: SCD1 (estado atual) + SCD2 (história); cadastro: dimensão SCD2 |
| **Natureza das medidas?** | fluxo (pagamentos, vendas) · posição (saldo, estoque, carteira) · coorte (safra) | fluxo: fato transacional, medidas aditivas, MoM/YTD; posição: fato snapshot diária, medidas semiaditivas; coorte: tabela por safra com taxa |
| **Tem dado pessoal?** | não · pseudônimo · identificável (CPF, nome, contato) | classificação LGPD por tag; ontologia sem identificadores; máscaras ABAC antes de abrir a Genie; exclusão de colunas na Genie |
| **O que torna o dado inutilizável?** | lista de problemas | vira **regra de erro** (barreira/quarentena); o resto vira **regra de aviso** |
| **Quem consome?** | diretoria · analista · operação · sistemas | um espaço Genie e um painel por público; API ou Lakebase para sistemas |
| **Tem regulação ou auditoria?** | não · sim (ex.: SUSEP, LGPD, BACEN) | severidade e aprovação de regras no Studio, histórico de execuções como evidência, linhagem |
| **Pode conceder privilégio no catálogo a um app?** | sim (dono ou `MANAGE`) · não | sim: DQX Studio como app (M5, trilha B) ou código; não: **DQX como código** (M5, trilha A, `dqx_codigo/`) |
| **Onde roda?** | Free Edition · workspace pago | Free: 1 warehouse, cota diária, sem Claude no Model Serving, até 3 apps; pago: warehouses separados, ABAC, Data Classification |

### Perfis prontos

| Perfil | Exemplo | Módulos | Configuração-chave |
|---|---|---|---|
| **A · Eventos de cobrança com carteira** | pagamentos pendentes (pos_venda) | M1–M9 | bronze append; silver SCD1+SCD2; fato snapshot diária; medidas semiaditivas; janelas DQX |
| **B · Cadastro** | apólices, clientes, corretores | M1–M4, M6 | dimensões SCD2 com chave `xxhash64`; classificação LGPD forte; sem metric view própria |
| **C · Fluxo transacional** | baixas, vendas, sinistros pagos | M1–M8 | fato transacional; medidas aditivas; MoM, MTD, YTD e ranking |
| **D · Posição e saldo** | estoque, saldo de conta, reservas | M1–M8 | fato snapshot; `Saldo de fechamento` (semiaditivo `last`); nunca somar dias |
| **E · Base sensível** | qualquer base com CPF e contato | M6 antes de M8 | ontologia sem identificadores; máscaras; Genie com colunas excluídas |

---

## Módulos

Cada módulo: **quando usar**, **passos**, **modelo no pos_venda** (para copiar), **critério de saída** e **armadilhas**.
O que cada módulo já provou no pos_venda e o que ainda falta testar está no
[quadro testado × falta testar](09_TESTADO_E_PENDENTE.md), seção 1.

### M1 · Ambiente e bundles

- **Quando usar:** sempre.
- **Passos:** perfil do CLI; warehouse definido; um bundle por bloco (carga, painel, painéis financeiros); agendas `PAUSED` por padrão (variável do bundle); projeto num repositório Git desde o início, com `.gitignore` para `.venv`, caches e `.databricks/`, e varredura de tokens e dados pessoais antes de enviar a um repositório público (L70).
- **Modelo:** `carga_diaria/databricks.yml` (variável `carga_schedule_status`); `.gitignore` da raiz.
- **Critério de saída:** `databricks bundle validate -t dev` sem erro; `git status` limpo depois do commit.
- **Armadilhas:** no Free Edition, só um warehouse: bundles oficiais que criam warehouse precisam de patch (ex.: DQX Studio).

### M2 · Ingestão e bronze

- **Quando usar:** sempre.
- **Passos:** bronze **append-only** com colunas técnicas (`_ingestao_ts`, `_lote_id`, `_origem`); carga idempotente (ignorar lote já carregado).
- **Modelo:** notebook `10_gerar_eventos` gerado por `carga_diaria/gerar_carga.py`.
- **Critério de saída:** rodar o mesmo dia duas vezes não muda a contagem.
- **Armadilhas:**
  - não padronize no bronze: ele é a prova do que chegou;
  - tabela de origem ou bronze com mais de 32 colunas: as colunas depois da 32ª não têm estatística e não podam
    arquivo. Meça o uso delas com `tuning/tuning.py` (P47) antes de pedir `delta.dataSkippingStatsColumns` ao dono, e
    use a lista conservadora: só as de fora tiraria a estatística das outras (L127).

### M3 · Silver: padronização, barreira e histórico

- **Quando usar:** sempre.
- **Passos:** padronizar (CPF, telefone, CEP, UF, e-mail); **barreira** com as regras de erro do perfil (o que falha vai para
  a quarentena com o motivo); SCD1 para estado atual e SCD2 para história (Auto CDC).
- **Modelo:** `carga_diaria/src/pipeline/transformations/*.sql`.
- **Critério de saída:** eventos recebidos = aptos + barrados (por dia); quarentena tem o motivo em toda linha.
- **Armadilhas:** regra que não está na barreira **vaza** e aparece depois como chave órfã.

### M4 · Gold: star schema

- **Quando usar:** perfis A, B, C, D.
- **Passos:** dimensões com chave `xxhash64(chave de negócio)`; membro `NAO_INFORMADO`; fato no grão do perfil (snapshot diária
  para posição, transacional para fluxo, as duas quando o negócio pergunta pelas duas); as fatos com as mesmas dimensões e as
  chaves calculadas pela mesma regra; atributo que muda no tempo com tipo 7 (a dimensão atual e a versionada, as duas
  chaves na fato, P05); PK e FK declaradas, a PK com `RELY` depois de provar unicidade e ausência de nulos (FK sem `RELY`
  quando houver órfãs de propósito); `dim_data` com papéis.
- **Modelo:** notebooks `20_gold_dims` (com `dim_apolice_versao` e `dim_cliente_versao`), `30_fato_snapshot` e
  `35_fato_baixa`; `governanca/aplicar_rely.py` para tabelas que já existem.
- **Critério de saída:** nenhuma FK órfã fora dos incidentes conhecidos (`gold.dq_fato_orfas_diarias`);
  `aplicar_rely.py conferir` = 17 PK com `RELY` e as FKs das duas fatos sem (17 e 13); o plano de uma consulta que não
  usa a dimensão não lê a dimensão; a versão atual bate com a dimensão atual em todos os atributos; a fato transacional
  soma o mesmo que os eventos de origem; toda coluna da gold descrita, também a que nasceu nesta carga.
- **Armadilhas:** chave substituta sequencial quebra a fato histórica quando a dimensão é reescrita; não existe `ALTER
  CONSTRAINT ... RELY`: a PK é removida e declarada de novo, e o `CASCADE` apaga as FKs que apontam para ela (L72); uma
  entidade que lê o evento direto, sem as dimensões, mostra rótulos diferentes dos da outra fato (L111); coluna nova numa
  fato gravada por posição vai no fim (L112); coluna criada pela carga nasce sem descrição, se a própria carga não a puser (L152).

### M5 · Qualidade: métricas, DQX e janelas

- **Quando usar:** sempre (perfil regulado: obrigatório com aprovação).
- **Escolha a trilha (P38):** a **A**, DQX como código, não precisa de app nem de privilégio no catálogo; a **B**, DQX
  Studio como app, precisa conceder `USE CATALOG` e `CREATE SCHEMA` ao service principal do app. As duas usam as
  mesmas regras, com os mesmos nomes da barreira.
- **Trilha A · DQX como código:**
  1. métricas diárias de qualidade na gold, como na trilha B;
  2. candidatas com `DQProfiler` e `DQGenerator`, revisadas; regras em YAML no repositório, com erro ou aviso;
  3. job (bundle `dqx_codigo/`) que avalia **todas as linhas** da janela e grava válidos, quarentena e
     `dq_metricas_regras`;
  4. painel de qualidade sobre `dq_metricas_regras`; o job vira tarefa no fim da carga.
  - **Modelo:** [`dqx_codigo/`](../dqx_codigo/README.md).
  - **Critério de saída:** job SUCCESS; erros do DQX = quarentena da barreira na mesma janela; toda regra aparece nas
    métricas, mesmo com zero.
- **Trilha B · DQX Studio como app** (a do pos_venda). **Passos:**
  1. métricas diárias de qualidade na gold (recebidos, aptos, barrados, avisos);
  2. regras do DQX geradas por código, com criticidade erro ou aviso;
  3. views de **janela** sobre uma tabela de controle (`dq.janela_avaliacao`), avaliadas com **todas as linhas**;
  4. Registro de Regras + tabelas monitoradas para aparecer no menu do Studio; recalcular notas;
  5. agendamento por tabela monitorada logo depois da carga (`registro_studio.py agendar`, nasce pausado; `ligar`/`pausar`
     junto com a agenda do job), e uma tarefa no fim do job que liga o app do Studio se ele estiver parado.
- **Modelo:** `carga_diaria/janela_avaliacao.py`, `dqx_studio/regras/` (`definir_regras.py`, `registro_studio.py`, `rodar_ciclos.py`).
- **Critério de saída:** `registro_studio.py executar` com todas as execuções SUCCESS e nota calculada; quarentena do pipeline = reprovados no Studio.
- **Armadilhas:** dry run com amostra lê as primeiras N linhas; `skip_duplicates` funde severidades; regras antigas na mesma tabela travam o Registro.
- **Regras que mudam com o tempo (P41):**
  - as regras de erro e de aviso nascem do [questionário do negócio](../regras/questionario/QUESTIONARIO_NEGOCIO.md) e
    ficam no [catálogo](../regras/catalogo/README.md), com versão e vigência pela data do dado;
  - o YAML do DQX é gerado do catálogo;
  - a triagem semanal (`v_triagem_pendente`) decide se a falha é dado ruim ou regra errada;
  - rode o modo `ensaio` antes de mudar uma regra.
- **Nota diária e completude (P51, N56):**
  - toda regra tem dimensão e severidade (P0 a P3), e a nota do dia tem veto da regra crítica;
  - a completude se mede de dois jeitos: por regra, no score, e por coluna crítica, na `v_completude` (taxa de
    preenchimento por tabela, coluna e dia);
  - a visão central (`governanca/qualidade_central.py`) junta todos os domínios: score, falhas, reconciliação,
    incidentes, qualidade por atributo, custo e completude;
  - critério de saída: `qualidade_central.py conferir` sem falha e as 5 dimensões esperadas do score com regra.

### M6 · Governança

- **Quando usar:** sempre; antes de M8 se houver dado pessoal.
- **Passos:**
  1. auditar (`auditar_metadados.py`);
  2. descrições por nome de coluna com exceções por tabela (`descricoes_colunas.py` → `aplicar_descricoes.py`); schemas
     antigos com as mesmas colunas reaproveitam o dicionário (`aplicar_descricoes.py legado`); não descreva objetos internos
     de pipeline (`__materialization_mat_*`, `event_log_*`);
  3. governed tags, domínio e subdomínios, tags por camada/tipo/entidade, certificação, classificação LGPD, Pages e Wikis (`aplicar_semantica.py`, conteúdo em `ontologia.py`);
  4. toda view recriada por job passa por `views_preservadas.garantir_view` (com `ddl=` quando a view tem lista de colunas com `COMMENT`);
  5. a camada de negócio (ontologia) não expõe identificadores pessoais, nem pseudônimos: ligue entidades pela chave substituta (`*_sk`);
  6. **dado pessoal: marcar sempre, mascarar quando o uso permitir.** Marque toda coluna com `dado_pessoal = <categoria>` e a
     tabela com `contem_dado_pessoal` (derivados da classificação `class.*`), em **todo** schema que continue no catálogo,
     inclusive os antigos (no pos_venda os legados recebem só essas tags). Máscara por tag (ABAC) é opcional: no pos_venda
     ficou sem máscara porque a validação de qualidade precisa dos valores reais. Se abrir a camadas com dado pessoal para
     mais gente, controle o acesso por grants ou máscaras com exceção para quem valida.
  7. **domínio e responsável em chaves padrão**, além da tag do Discover: `domain`, `subject_area` (subdomínio) e
     `data_owner` (papel responsável), como governed tags com valores permitidos (`DOMINIO_PADRAO`, `RESPONSAVEL` em
     `ontologia.py`). Ferramentas de avaliação e catálogos externos só leem essas chaves.
  8. **modelo de entidade e relacionamento e Wiki para toda base (P42):**
     - `governanca/modelo_dados.py gerar` lê do Unity Catalog as colunas, as PK/FK e a linhagem;
     - ele junta as chaves e os relacionamentos lógicos das bases sem constraint e escreve `docs/modelo_dados/`, com um
       diagrama por base;
     - `aplicar_semantica.py` publica a Wiki de **todo** ativo: escrita à mão onde existe (`W`), gerada por modelo de
       schema (`WIKI_BASE`) nas outras;
     - toda Wiki ganha a chave, os relacionamentos e a linhagem.
  9. **tags obrigatórias de custo (P44):** o dono decide a lista. Ela fica em `governanca/tags_obrigatorias.yml`, é
     travada no CI (`tags_obrigatorias.py checar`) e medida na conformidade (`inventario`);
  10. **contrato e layout:**
      - o contrato ODCS da gold (`governanca/contratos.py`) diz colunas, chave, relações, dado pessoal, dono e prazo,
        e a tarefa `contrato` da sonda confere tudo todo dia;
      - a tarefa `drift` tira a foto das colunas e acusa mudança de layout (`governanca/schema_drift.py`);
  11. **acesso de quem consome:** permissões mínimas por grupo, só nas fontes dos espaços Genie
      (`governanca/acesso_genie.py`, C01).
- **Critério de saída:**
  - auditoria com 100% de descrição nas camadas principais;
  - **0 PII sem tag em todos os schemas**, 0 tags não lidas e toda tabela principal com `domain` e `data_owner`;
  - `modelo_dados.py conferir` sem falha: toda tabela numa base, toda FK no modelo, chave lógica única nos dados e
    linhagem de entrada em toda tabela do fluxo;
  - o teste diário das chaves ligado: `modelo_dados.py aplicar` e a tarefa `chaves` no job da sonda;
  - Wiki publicada em todo ativo.
- **Armadilhas:** `CREATE OR REPLACE VIEW` apaga tags, tags de coluna e Wiki; tag de coluna de view só pela API.

### M7 · Camada semântica: ontologia e metric views

- **Quando usar:** quando houver consumo por Genie ou painel.
- **Passos:**
  1. schema de ontologia com entidades sem identificadores, relações e glossário;
  2. metric views por assunto, com descrição em **todo** campo e sinônimos;
  3. padrões do perfil (uc-semantics-patterns): semiaditivo `last`/`first`, `offset` para mês anterior, `cumulative` para MTD/YTD, `RANK()` para ranking;
  4. meses e semanas como `date`;
  5. **ficha de cada KPI e paridade (P52):** a ficha tem definição, fórmula, unidade, aditividade, dono, versão e
     consumidores (`governanca/kpis.py`). Uma consulta por consumidor (gold, metric view, painel, Power BI e Genie)
     é comparada todo dia pela tarefa `kpis` da sonda.
- **Modelo:** `governanca/gerar_ontologia_sql.py` (dicionário `DESCR` injeta descrições no YAML).
- **Critério de saída:** cada medida nova conferida contra SQL escrito à mão (no pos_venda: 64 de 64 combinações produto × mês); `kpis.py conferir` sem divergência e `v_kpi_divergencias` vazia.
- **Armadilhas:** semiaditivo é por fatia: aberta por um corte, a medida usa a última data de cada fatia, e não a da
  carteira. Confira a medida no total **e** em cada corte (L153); ranking não combina com medidas de janela; recriar metric view apaga tags e Wiki
  (rode `aplicar_semantica.py` depois).

### M8 · Consumo: Genie e painéis

- **Quando usar:** quando houver público definido no perfil.
- **Passos:**
  1. **Genie** por público: instruções < 2.000 caracteres (desambiguação, período, regra semiaditiva, privacidade), exemplos de SQL, perguntas de avaliação vindas das Pages; validar todo SQL antes de publicar.
  2. **Painéis** gerados por código sobre as metric views, com conferência da estrutura e teste de cada dataset; **uma página por fato** em cada público (diretoria abre numa visão executiva); KPI com comparação; link para a Genie do público.
  3. **Painel a partir de um pedido em texto livre**, quando a pessoa sabe o que quer ver e não há painel pronto:
     `paineis_html/estudio.py servir` abre a tela local, com dados fictícios ou com a Genie (só leitura, gasta cota). A
     pessoa escolhe o layout, troca os gráficos e vê como entregar pelo acesso que tem: HTML, app React, AI/BI. No agente
     de código, a skill `/painel-html` faz o mesmo e mostra quatro modelos com os mesmos dados antes de entregar
     (`painel_html.py variantes` e `escolher`). HTML para mandar e guardar; app React para consulta viva com o acesso de cada
     pessoa. O bot do Teams é opção e só rodou em simulação.
  4. **Outra ferramenta de BI (ex.: Power BI)**, quando pedirem para avaliar: visões agregadas em `bi` **a partir das mesmas metric views** + projeto PBIP gerado por código (modelo TMDL, relatórios PBIR com as mesmas páginas), validado contra os esquemas oficiais e com paridade de números contra o painel.
  5. **Relatório do Power BI que já existe**, quando pedirem para trazê-lo ao Databricks: a skill `/migrar-powerbi` ou
     `powerbi_migracao/migrar.py tudo <link ou arquivo> --nome <apelido>` (vários relatórios numa pasta: `lote <pasta>`). Nesta ordem:
     - leia o `ASSESSMENT.md`: big numbers, riscos e melhorias propostas em desempenho, governança, ontologia e
       segurança; a primeira leitura vira a baseline. No lote, se as versões do mesmo relatório diferem, o dono escolhe;
     - se ele lê o Databricks, rode `migrar.py linhagem` (só API): liga cada tabela ao Unity Catalog até a base bruta e
       mostra coluna que falta e indicador que já tem medida de mesmo nome em metric view;
     - quem não usa comandos faz os mesmos passos na tela (`paineis_html/estudio.py servir`);
     - leia a linhagem e a matriz de prós e contras, e deixe o dono escolher entre AI/BI, React, HTML, o `/importBI`
       oficial ou manter o Power BI;
     - diga em `escopo.yml` o que vai e o que entra de novo; sem acesso à origem, `migrar.py ficticio` mostra o relatório com
       dado inventado e diz o que pedir a quem tem o dado;
     - resolva as pendências com quem conhece a medida; o que não traduz com certeza não vira número;
     - recrie a segurança por linha no Unity Catalog antes de abrir o relatório novo;
     - consulte o warehouse (gasta cota: peça o sim do dono) e homologue (`migrar.py homologar`): valores, indicadores e
       descrições contra o Power BI. Quando não bate, o diagnóstico diz a causa; corrija em `decisoes.yml` e rode
       `refazer`, até 3 rodadas. Só o dono aceita uma divergência;
     - compare também com outros filtros (`migrar.py recortes`, gasta cota) e a aparência com a foto do original (`migrar.py layout`);
     - compare o tempo de cada indicador e de cada página (`DESEMPENHO.md`) e acompanhe tudo em `migrar.py observar`.

     Ainda não foi provado com um relatório real ([guia de teste](../powerbi_migracao/TESTE_NO_TRABALHO.md)).
  6. **Indicador novo ou mudado num relatório que continua no Power BI:** a skill `/mudar-powerbi` ou `powerbi_migracao/mudar.py`
     ([guia](../powerbi_migracao/MUDAR.md)), sempre numa cópia do projeto `.pbip`. De um `.pbix` ou `.pbit`, comece por
     `converter.py`. Depois: `propor`, ler o `MUDANCA.md`, `regressao` (o que mais mudou, com dado fictício) e `aplicar` com o nome
     de quem aprovou. `desfazer` devolve ao que era. Publicar continua com a pessoa.
  7. **Apresentação com os números já conferidos:** `paineis_html/apresentacao.py sugerir`, `gerar` e `conferir` na pasta do painel
     HTML; de um relatório migrado, antes `migrar.py apresentar <apelido>`. A pessoa escolhe o indicador, diz o que é bom subir ou
     descer e dá a fonte da meta. Nada é digitado de novo, e não gasta cota.
- **Marca:** antes de qualquer painel, relatório ou apresentação, procure a marca da empresa em
  [docs/marca/](marca/README.md). As cores do projeto saem de `docs/marca/marca.json`, e paleta nova de séries só entra
  depois do validador (L97).
- **Entrega por público (P48):** cada público recebe o que usa:
  - o time técnico: a documentação, com o guia 10 para governança e consumo;
  - o cliente: o [manual e playbook](08_MANUAL_DO_CLIENTE.md);
  - cada público: a sua apresentação (passo 7).
- **Modelo:** `governanca/genie.py`, `paineis_financeiros/gerar_paineis.py`, `paineis_financeiros/powerbi/gerar_powerbi.py`,
  `paineis_html/painel_html.py` e `paineis_html/estudio.py` ([manual](../paineis_html/MANUAL.md)),
  `powerbi_migracao/migrar.py` ([README](../powerbi_migracao/README.md)).
- **Critério de saída:** `genie.py avaliar` com 100%; `governanca/paineis.py checar`, `api` e `conferir` com 0 erros (P46): boas práticas, publicado, todo dataset com dado e toda consulta de widget compilando; `gerar_powerbi.py` com conferência ok e `referencia` com paridade 100%; painel em texto livre com `painel_html.py checar` e `conferir` sem erro e os números iguais aos da consulta direta; relatório migrado com `migrar.py homologar` em HOMOLOGADO (valores, indicadores, descrições e estrutura; divergência só com o aceite do dono, e aí HOMOLOGADO COM RESSALVAS) e sem pendência aberta; indicador mudado por código com a `regressao` sem diferença não explicada; apresentação com `apresentacao.py conferir` ok.
- **Armadilhas:** gabarito desatualizado reprova resposta certa; mês incompleto distorce variação de fluxo (compare só meses completos); texto de painel ou instrução com data fixa ("foto de 24/12") envelhece com a carga diária: diga "foto mais recente"; o Power BI abre com o filtro salvo, e a apresentação mostra o total: leia o rodapé antes de comparar; no Power BI o saldo semiaditivo precisa de medida com último dia do contexto (não `SUM`).

### M9 · Avaliação e operação

- **Quando usar:** antes de abrir para usuários e a cada mudança semântica.
- **Passos:**
  1. benchmarks oficiais (Genie Eval) e avaliação independente (genie-best-practices-agent, modo offline);
  2. triagem com veredito por achado;
  3. ligar agendas só depois dos critérios de saída;
  4. reauditar metadados após cada carga grande;
  5. prontidão da ontologia com o app genie-ontology-readiness, com a identidade do usuário (escopo `sql`) e os espaços
     Genie compartilhados com o app; registre a nota por pilar e as lacunas aceitas;
  6. histórico das avaliações no Lakebase: `implantar_app.py` (database própria no projeto Lakebase existente, versão
     fixa do app) e `avaliar.py rodar <rótulo>` antes e depois de cada mudança de governança, para comparar no app;
  7. régua de 12 itens do Genie Workbench sem o app (`genie-agent-scanner`, só leitura) e auditoria Power BI on Databricks
     (`pba`), com triagem: aprovação sem dado de entrada não é aprovação (L71, L73);
  8. **maturidade da governança e do consumo (P53):** `governanca/maturidade.py avaliar` mede os 8 pilares do
     [guia 10](10_GOVERNANCA_E_CONSUMO.md) de 0 a 3, só com evidências gravadas, e diz o que falta para subir;
  9. **fechamento da base:** o antes × depois (P49) e, no pós-venda, o caso integrado (a pergunta da diretoria
     respondida da gold, com as conferências).
- **Modelo:** `governanca/genie/avaliacao_boas_praticas/`, `governanca/ontologia_readiness/` (`RESULTADO.md`, `implantar_app.py`, `avaliar.py`),
  `governanca/genie/scanner/TRIAGEM.md`, `paineis_financeiros/powerbi/auditoria/README.md`.
- **Critério de saída:** triagem registrada; achados que procedem aplicados ou justificados; prontidão ≥ 90 ou lacunas
  justificadas (no pos_venda: 94,7 em 26/11); o quadro de maturidade refeito, com o motivo de todo pilar abaixo do nível 3.

### M10 · Regras de negócio testadas (BDD)

- **Quando usar:** quando uma regra de cálculo aparece em mais de um lugar (pipeline, barreira, gold, Genie) ou quando um
  erro dela custa caro (valores financeiros, documento do cliente).
- **Passos:**
  1. extraia a regra exatamente como o pipeline calcula hoje e escreva uma função SQL no Unity Catalog, com descrição da
     função e de cada parâmetro no próprio DDL;
  2. escreva cenários em português (Gherkin, `# language: pt`): exemplos do negócio, limites de cada faixa, arredondamento
     e os incidentes conhecidos;
  3. rode os cenários pela Statement Execution API (`behave`, sem Spark);
  4. meça a paridade linha a linha contra as tabelas que já calculam a regra e o impacto de cada decisão nova;
  5. só com 100% de paridade troque o cálculo do pipeline e da gold pela função; na barreira, **acrescente** a regra da
     função depois das regras que apontam a causa (não substitua no mesmo lugar) e meça a reclassificação na quarentena;
  6. ponha os cenários como portão no início do job (`05_portao_regras`) e dê as funções à Genie
     (`instructions.sql_functions`), com um exemplo e uma pergunta de avaliação por espaço; espelhe a regra no DQX Studio
     (`definir_regras.py` + `registro_studio.py aplicar <tabelas>`), com `USE SCHEMA` e `EXECUTE` no schema das funções
     para o service principal do app e o executor dos agendamentos, e teste com disparo agendado real;
  7. valide sem gerar dia novo: job só com portão, silver e gold de um intervalo, comparado linha a linha com uma cópia.
- **Modelo:** `regras/` (`funcoes.py`, `features/`, `paridade.py`).
- **Critério de saída:** 100% dos cenários (local e no portão do job); 0 divergência na paridade e na comparação
  antes/depois da gold; decisões novas registradas com o impacto medido; Genie e painéis sem regressão.
- **Armadilhas:** espera síncrona da API perto do timeout de leitura do SDK (60 s) quebra por rede; o `{}` do parse do
  behave não casa texto vazio (passo próprio para `""`).

### M11 · Custo e uso (FinOps)

- **Quando usar:** quando alguém precisa saber quanto custa cada funcionalidade e de quem é o custo, ou quando
  plataforma e squads dividem o mesmo workspace.
- **Passos:**
  1. Base FOCUS a partir de `system.billing.usage` e `list_prices`, escolhendo os campos do `usage_metadata` um a um.
  2. Regras de atribuição: tag, nome do recurso, compartilhado; o SQL warehouse é rateado por consulta.
  3. Visões por público: plataforma, squad e uso, com a Genie separando UI de API.
  4. Boas práticas com meta (Well-Architected CO-01 a CO-04).
  5. `conferir` depois de cada mudança.
- **Modelo:** `finops/gerar_finops.py` (`REGRAS`, `ativos`, `aplicar`, `conferir`) e `finops/README.md`.
- **Critério de saída:**
  - cada visão responde;
  - linhas e custo da base FOCUS = billing;
  - custo por funcionalidade e por projeto = base;
  - SQL rateado = SQL da base;
  - não atribuído medido e explicado.
- **Armadilhas:**
  - struct inteiro de tabela de sistema numa visão (L76);
  - job oculto de alerta SQL, sem nome (L77, L79);
  - contar avaliações automáticas como adoção (L78);
  - no Free Edition o `BilledCost` é 0 e a medida é o custo a preço de lista.

### M12 · Conformidade contínua e observabilidade

- **Quando usar:** quando as regras de governança (descrição, tags, dado pessoal) precisam continuar valendo depois
  da primeira aplicação, ou quando o workspace já tem observabilidade de outra pessoa.
- **Passos:**
  1. Dê um papel a cada schema (`CAMADAS`: principal, legado, apoio) e separe as tabelas internas do Lakeflow (L80).
  2. Escreva as regras com meta, severidade, origem e como corrigir (`REGRAS`). Prefira regras que já têm prática no
     framework (P08, P13 a P16, P31).
  3. Leia pela API o que as tabelas de sistema não têm: os valores das tags governadas (`politicas`) e os alertas SQL
     (`alertas`).
  4. `aplicar`; depois `registrar` (sonda das views e histórico do dia) e `conferir`.
  5. Faça a triagem das pendências antes de corrigir. Falso positivo vira ajuste no gerador, não exceção à mão.
  6. Avalie a observabilidade que já existe, ação por ação, com veredito e custo (`acoes_observabilidade`).
- **Modelo:** `conformidade/gerar_conformidade.py` e `conformidade/README.md`.
- **Critério de saída:**
  - cada visão responde;
  - o inventário tem todo ativo do `information_schema`;
  - as regras de descrição verificam todo ativo e toda coluna que não sejam internos;
  - pendências = achados não conformes = metric view;
  - nenhuma regra "sem dados";
  - histórico do dia com uma linha por regra.
- **Armadilhas:**
  - tabelas internas do Lakeflow contadas como ativos (L80);
  - alerta SQL que roda como job oculto (L79);
  - checagem de cluster clássico que volta vazia no Free Edition (L81);
  - a sonda usa `DESCRIBE QUERY`: pega a view que não resolve, mas não um erro que só aparece ao executar.

### M13 · Sustentação: tempo de execução, linha de base e SLA

- **Quando usar:** quando um job diário vai para produção e alguém depende da hora em que ele termina, ou quando
  precisa responder "por que a carga demorou hoje?".
- **Passos:**
  1. Junte as fatias de hora em hora das tabelas `system.lakeflow.*_timeline` por `run_id`, com o resultado e as
     durações da última fatia (L90). Separe setup de execução (L89).
  2. Ligue jobs e pipelines ao projeto pelas regras que já existem (`finops.config_atribuicao`), sem lista nova.
  3. Defina a linha de base (mediana e p95 das últimas N execuções com sucesso, com um mínimo para valer) e o desvio
     (acima do p95 ou de 1,5 vez a mediana das N anteriores).
  4. Ligue o volume de cada execução pelo momento da gravação, para separar lentidão de volume.
  5. Ponha a hora meta (SLA) e meça só a execução da agenda. Com a agenda pausada, use a folga projetada (L91).
  6. Escreva o sintoma e a ação de cada tarefa, ligados à matriz de resiliência.
  7. Gere o painel e o alerta. O alerta nasce pausado e dispara no máximo 4 vezes por dia (PLT06).
  8. `testar` antes de criar; depois `aplicar` e `conferir`.
- **Modelo:** `sustentacao/gerar_sustentacao.py`, `sustentacao/README.md` e o
  [manual de sustentação](07_SUSTENTACAO.md) (rotina, runbooks, reprocessamento, RACI).
- **Critério de saída:**
  - cada visão responde e toda coluna tem descrição;
  - execuções de job e de tarefa e updates do pipeline batem com as tabelas de sistema;
  - o volume por execução soma o total do bronze e da fato;
  - a mediana de cada tarefa é igual ao cálculo direto;
  - toda tarefa tem linha na matriz;
  - o alerta está implantado e pausado.
- **Armadilhas:**
  - contar fatias de hora como execuções (L90);
  - chamar de lentidão a espera por computação ou o backfill (L89);
  - medir o SLA em execução manual (L91);
  - linha de base com tarefas `SKIPPED`, que têm duração 0;
  - alerta que dispara por segundos acima de um p95 de base curta: ponha um piso no alerta (L92).

---

## Matriz de resiliência

| Falha | Sintoma | Resposta prevista |
|---|---|---|
| Cota diária do Free Edition | "free daily limit" ou warehouse recusa | scripts param com `CotaEsgotada`; esperar a renovação, que não tem hora documentada (L125); depois, conferir se a carga e a sonda criaram execução e refazer o dia por backfill; não rodar cargas no dia de demonstração |
| Token expirado no meio do processo | HTTP 401 | cliente da API renova o token e repete (`carregar_regras.py`) |
| Rede instável | DNS ou timeout | retentativas com espera crescente; processos retomáveis por ciclo |
| A empresa bloqueia a Genie, a lista do catálogo, o CLI ou o login no estúdio | a tela diz o que não abriu e o que usar no lugar | tabela pelo nome, leitura pelo warehouse ou arquivo CSV ([manual](../paineis_html/MANUAL.md#se-algo-estiver-bloqueado-na-sua-empresa)) |
| Conexão cai, fica lenta ou o login vence no estúdio | a tela mostra o motivo, com "Tentar de novo" ou "Entrar" | prazo e até 3 novas tentativas em `governanca/conexao.py`; a consulta é cancelada no Databricks e os números anteriores ficam (L155) |
| Lakebase do DQX Studio desligado | app com `lakebase_connection_unavailable` | `databricks postgres update-endpoint ... spec.disabled=false` e reiniciar o app |
| App do Studio parado | app para após 24 h no Free Edition; agendamento do Studio não dispara | a tarefa `ligar_dqx_studio` no fim do job liga o app; à mão: `databricks apps start dqx-studio` |
| Recriação de view pelo job | tags e Wiki somem | `garantir_view`: só recria se a definição mudou, e devolve a governança |
| Recriação de metric view | tags e Wiki somem | rodar `aplicar_semantica.py` (e republicar as Wikis) |
| Mudança semântica | Genie erra ou benchmark reprova | atualizar gabaritos e exemplos; rodar `genie.py validar` e `avaliar` |
| Modelo indisponível no workspace | ferramenta pede Claude e falha | usar endpoint disponível que suporte saída estruturada (ex.: `llama-4-maverick`) e limitar `max_tokens` |
| Execuções extras no Studio | painel mostra semana que não existe | filtrar a origem das execuções (ex.: `registry_rule_id`) e manter as checagens de consistência |
| Regra do Studio chama função sem permissão | execução manual ou agendada falha ao resolver `pos_venda.regras.*` | `GRANT USE SCHEMA, EXECUTE ON SCHEMA pos_venda.regras` ao service principal do app e ao executor dos agendamentos (o preflight só confere SELECT) |
| Portão das regras reprovado | tarefa `portao_regras` falha e a carga do dia não roda | ler o cenário que falhou no log da tarefa; corrigir a função (ou o cenário, se a regra de negócio mudou) e rodar o job de novo |
| Timeout de leitura na Statement Execution API | `ReadTimeoutError` (60 s) num cenário BDD | espera síncrona de 20 s, consulta do estado e nova tentativa só em erro de transporte (`regras/uc.py`) |
| Dia novo carregado | textos com data fixa ("foto de 24/12") ficam errados; teste que contava 35 dias reprova; painel de qualidade abre uma "Semana 6" | escreva "foto mais recente" em painéis e instruções da Genie; checagens dependentes da data (`count = dias desde o início`); confira roteiro e gabaritos depois da carga |
| App do DQX Studio recém-ligado | as submissões do replay voltam HTTP 502, com o app em RUNNING | esperar "Application startup complete" em `databricks apps logs dqx-studio` (o app reinstala os pacotes ao subir) e rodar de novo (L85) |
| View quebrada por mudança em tabela de sistema ou em outro schema | `DESCRIBE QUERY` falha; a regra USO03 da conformidade cai | `gerar_conformidade.py registrar` lista as quebradas em `sonda_views`; recriar a partir do código ou apagar (L76) |
| Alerta SQL de hora em hora | warehouse acorda o dia todo; custo SQL "sem dono" | `databricks alerts-v2 list-alerts`; espaçar a agenda (regra PLT06, L79) |
| Carga diária atrasada para a meta das 06:15 | `sla_diario` com "atrasada", "falhou" ou "sem execução da agenda"; o alerta de sustentação dispara às 06:20 | ver em `matriz_tarefas` a tarefa que travou, seguir a ação dela e avisar quem usa a foto do dia (o DQX Studio avalia às 06:30) |
| Tarefa acima do normal | linha em `desvios` com a causa provável | espera por computação (setup): nada a corrigir no código; volume maior: conferir `volume_execucao`; lentidão com o mesmo volume: ler o log ou o event log da tarefa (L89) |
| Consulta lenta numa tabela larga | `tuning.py uso` mostra poda baixa nas consultas que filtram coluna depois da 32ª | `recomendar` (T1 a T6) e o pedido ao dono da tabela; depois do ajuste, `uso` de novo e `comparar` (P47) |
| Projeto Power BI não abre no Desktop | erro de TMDL/PBIR com arquivo e linha | corrigir em `gerar_powerbi.py` (não no arquivo gerado), gerar de novo e rodar a conferência contra os esquemas oficiais |

---

## Roteiro de reconstrução do pos_venda

Ordem para recriar tudo do zero num workspace (perfil `dbx-workshop`). Cada passo tem a checagem de saída.

| # | Passo | Comando | Saída esperada |
|---|---|---|---|
| 1 | Dados sintéticos | rodar o notebook `01_gerar_one_table.py` (serverless) | 500.000 linhas na one-table |
| 2 | (opcional, legado) medalhão | `cd medalhao && databricks bundle deploy -t dev` e `bundle run medalhao_sql` | schemas `*_sql` e `*_ldp` |
| 3 | Carga diária: gerar e implantar | `cd carga_diaria && python3 gerar_carga.py && databricks bundle deploy -t dev --var="carga_schedule_status=PAUSED" --var="trilha_dqx=A"` (sem o Studio até o passo 5, L105) | validate OK; `pause_status` PAUSED no `bundle validate -o json` (L106) |
| 4 | Setup e backfill | `databricks bundle run carga_setup -t dev` e `bundle run carga_diaria -t dev --params data_inicio=2026-05-19,data_fim=2026-11-18` | silver e fato preenchidas |
| 5 | DQX Studio | instalar pelo bundle oficial com o patch do warehouse ([dqx_studio/README.md](../dqx_studio/README.md)); depois `cd carga_diaria && databricks bundle deploy -t dev --var="carga_schedule_status=PAUSED"` (trilha B do target) | app RUNNING, setup `ready`; a tarefa `ligar_dqx_studio` liga o app |
| 6 | Ciclos com incidentes e histórico | `cd dqx_studio/regras && python3 definir_regras.py && python3 -u rodar_ciclos.py 2 3 4 5` e depois `rodar_ciclos.py 1 2 3 4 5 --replay`; o catálogo de exemplos: carga de 26/12 a 09/01 e `rodar_ciclos.py 6 7 8 --replay` e `--dims` | 40 execuções completas no histórico (8 semanas) |
| 7 | Registro de Regras | `python3 registro_studio.py aplicar && python3 registro_studio.py executar` (depois do passo 18: uma regra chama `pos_venda.regras`) | 70 modelos, 12 tabelas, execuções SUCCESS com nota |
| 8 | Painel de qualidade | `cd dqx_studio/painel && python3 aplicar_e_testar.py && python3 gerar_painel.py && databricks bundle deploy -t dev` | "RESULTADO: tudo certo" |
| 9 | Ontologia e metric views | `cd governanca && python3 gerar_ontologia_sql.py && python3 aplicar_sql.py ontologia_sql.json` | 21 comandos ok |
| 10 | Descrições | `python3 aplicar_descricoes.py` | colunas descritas |
| 11 | Semântica e LGPD | `python3 aplicar_semantica.py` | domínio, tags, Pages e Wikis |
| 12 | Auditoria | `python3 auditar_metadados.py` | 100% descrito, 0 PII sem tag |
| 13 | Genie | `python3 genie.py gerar && python3 genie.py validar && python3 genie.py criar && python3 genie.py avaliar` | 100% das perguntas |
| 14 | Painéis financeiros | `cd paineis_financeiros && python3 gerar_paineis.py && databricks bundle deploy -t dev` | conferência ok, 2 painéis × 5 páginas (uma por fato) publicados |
| 14b | Opção Power BI (opcional) | `cd paineis_financeiros/powerbi && ../../regras/.venv/bin/python gerar_powerbi.py visoes && python3 gerar_powerbi.py && ../../regras/.venv/bin/python gerar_powerbi.py referencia` | schema `bi` com 8 visões; 102 arquivos válidos; paridade 21/21 |
| 14c | Painéis em texto livre (opcional) | `python3 paineis_html/estudio.py testar`; depois `python3 paineis_html/estudio.py servir`, e `servir --genie` para o dado do Databricks (gasta cota) | todos os casos passam; a tela abre no endereço que o comando mostra |
| 15 | Avaliação independente (opcional) | `governanca/genie/avaliacao_boas_praticas/extrair.py` e `rodar.py` | relatórios + triagem |
| 16 | Agendar o Studio (nasce pausado) | `cd dqx_studio/regras && python3 registro_studio.py agendar` | 12 tabelas agendadas para 06:30, pausadas |
| 17 | Ligar as agendas (quando decidir) | `databricks bundle deploy -t dev` sem `--var` na carga, na sustentação e na conformidade (valem as escolhas do target `dev`, L106) e `python3 registro_studio.py ligar` | jobs e alerta UNPAUSED e 12 agendamentos ativos |
| 18 | Regras de negócio (BDD) | `cd regras && .venv/bin/python funcoes.py && .venv/bin/behave && .venv/bin/python paridade.py` (antes do passo 3 numa reconstrução: o job depende das funções) | 5 funções, 42/42 cenários, paridade 100% |
| 19 | Prontidão com histórico (opcional) | `cd governanca/ontologia_readiness && python3 implantar_app.py && python3 avaliar.py rodar base` | `history_ready`, nota gravada |
| 20 | Sustentação | `python3 sustentacao/gerar_sustentacao.py testar && python3 sustentacao/gerar_sustentacao.py aplicar && python3 sustentacao/gerar_sustentacao.py conferir`; depois `cd sustentacao && databricks bundle deploy -t dev --var="alerta_status=PAUSED"` (sem `--var`, o target liga o alerta) | conferência ok; painel publicado; alerta pausado |

Todos os comandos `databricks` levam `--profile dbx-workshop`.

---

## Como adaptar para outra base

Para uma base bruta de pendências já no Databricks, com ou sem agente de código, siga o
[guia 06](06_GUIA_BASE_BRUTA.md): ele usa estes passos com a ficha, o mapeamento e as duas trilhas do DQX.

1. Preencha o [perfil da base](#passo-0--perfil-da-base) e escolha o perfil pronto mais próximo.
2. Copie as pastas dos módulos escolhidos e troque os parâmetros:

| Onde | O que trocar |
|---|---|
| `carga_diaria/gerar_carga.py` | catálogo, tabelas de origem, colunas de cadastro × colunas que variam, tipos de evento |
| `carga_diaria/src/pipeline/transformations/` | regras de padronização e de erro (barreira) |
| `carga_diaria/janela_avaliacao.py` | views de janela por camada |
| `dqx_studio/regras/definir_regras.py` | regras de erro e aviso por tabela (trilha B, app) |
| `dqx_codigo/checks_pendencias.yml` | regras de erro e aviso em YAML (trilha A, código), com as colunas e os domínios da nova base |
| `governanca/descricoes_colunas.py`, `ontologia.py` | glossário, Pages, Wikis, classificação LGPD, domínio, `DOMINIO_PADRAO` e `RESPONSAVEL` |
| `governanca/gerar_ontologia_sql.py` | entidades, relações, metric views e descrições (`DESCR`) |
| `governanca/genie.py` | públicos, instruções, exemplos, perguntas de avaliação |
| `paineis_financeiros/gerar_paineis.py` | datasets, KPIs e páginas |
| `regras/funcoes.py`, `regras/features/`, `regras/paridade.py` | regras de cálculo do domínio, cenários e tabelas de paridade |

3. Rode o [roteiro](#roteiro-de-reconstrução-do-pos_venda) com os critérios de saída de cada módulo.
4. Registre o que mudou no [CHANGELOG](CHANGELOG.md) e as novas lições em [03_LICOES_APRENDIDAS.md](03_LICOES_APRENDIDAS.md).

# 11 · Funcionalidades: o mapa, cada uma a fundo e as lacunas

> Gerado por `python3 docs/funcionalidades.py gerar` (sem rede), a partir do [quadro de maturidade](../governanca/maturidade/MATURIDADE.md), da tabela por bloco do [09](09_TESTADO_E_PENDENTE.md) e da lista `FUNCIONALIDADES` do script. Não edite: mude as fontes e gere de novo. Mapa visual: [funcionalidades/mapa.html](funcionalidades/mapa.html).

**10 funcionalidades**, **59 lacunas**: 3 barram um nível de maturidade, 5 o agente pode fechar, 32 esperam o dono, 7 esperam pessoas (negócio, time de dados, Windows) e 12 estão sem o que esperam anotado no 09. Demonstração (os testes sem rede do CI de cada funcionalidade): 23/12/2026 00:38 (Brasília).

## 1 · Mapa

| # | Funcionalidade | Nível no quadro | Demonstração | Lacunas |
|---|---|---|---|---|
| 1 | [Dados, medalhão e carga diária](#dados) | fora do quadro | 3 de 3 ok | 1 |
| 2 | [Qualidade de dados](#qualidade) | Qualidade e completude: 3 · gerido | 2 de 2 ok | 6 |
| 3 | [Regras de negócio e de qualidade com vigência](#regras) | Qualidade e completude: 3 · gerido | 3 de 3 ok | 2 |
| 4 | [Modelo de dados e contrato](#modelo) | Modelo de dados e contratos: 3 · gerido | 3 de 3 ok | 1 |
| 5 | [Métricas e KPIs](#metricas) | Métricas e KPIs: 3 · gerido | 1 de 1 ok | 1 |
| 6 | [Ontologia, Genie, painéis e Power BI](#consumo) | Ontologia e semântica: 3 · gerido; Painéis e BI: 3 · gerido; Genie e apps: 2 · medido | 8 de 9 ok | 26 |
| 7 | [Catálogo, metadados e acesso](#catalogo) | Catálogo, metadados e acesso: 2 · medido | 4 de 4 ok | 3 |
| 8 | [Operação: conformidade, custo e sustentação](#operacao) | Operação: conformidade, custo e sustentação: 3 · gerido | 3 de 3 ok | 4 |
| 9 | [Framework para outra base](#framework) | fora do quadro | 11 de 11 ok | 11 |
| 10 | [Automação: loop noturno e CI](#automacao) | fora do quadro | 5 de 5 ok | 4 |

## 2 · Cada funcionalidade, a fundo

### 1. Dados, medalhão e carga diária

<a id="dados"></a>Carga diária às 05:00 do bronze ao gold: fato snapshot de saldo (semiaditivo), fato das baixas (recuperação) e dimensões com histórico (SCD2, tipo 7). O caso integrado responde da gold a pergunta da diretoria (clientes ativos, produtos, parcelas pagas e inadimplentes) e confere que a conta fecha.

- **Nível:** fora do quadro.
- **Onde ver:** [modelo da gold](../docs/modelo_dados/gold.md); [caso integrado](../governanca/caso_integrado/RESPOSTA.md); [gerador da carga](../carga_diaria/gerar_carga.py).
- **Blocos do 09:** Dados, medalhão e carga diária; Caso integrado (07/12, critério da próxima versão).
- **Demonstração sem cota:**
  - `python3 carga_diaria/conferir_dia.py testar`: ok (0.1 s)
  - `python3 carga_diaria/calendario.py testar`: ok (0.0 s)
  - `python3 governanca/caso_integrado.py testar`: ok (0.0 s)
- **Lacunas:** 1 (na seção 3).

### 2. Qualidade de dados

<a id="qualidade"></a>Barreira na carga e DQX em duas trilhas (B: o app DQX Studio às 06:30; A: DQX como código num job). Nota de qualidade com severidade P0 a P3 e veto da regra crítica, completude por coluna crítica e a visão central que junta os 3 domínios (score, falhas, reconciliação e custo da qualidade).

- **Nível:** Qualidade e completude: 3 · gerido (6 de 6 critérios).
- **Onde ver:** [DQX Studio (trilha B)](../dqx_studio/README.md); [DQX como código (trilha A)](../dqx_codigo/README.md); [qualidade central](../governanca/qualidade_central.py).
- **Blocos do 09:** Qualidade: barreira e DQX; Score de qualidade (P51); Qualidade central (N50 a N53); Completude por coluna crítica (07/12, N56); Custo da qualidade (07/12, lacunas 9 e 3); POC de profiling (07/12, T4A.1).
- **Demonstração sem cota:**
  - `python3 governanca/qualidade_central.py testar`: ok (0.0 s)
  - `python3 dqx_studio/regras/anonimizar_amostras.py testar`: ok (0.0 s)
- **Lacunas:** 6 (na seção 3).

### 3. Regras de negócio e de qualidade com vigência

<a id="regras"></a>Regras de cálculo (faixa, multa, juros, total, CPF) como funções com cenários BDD e portão no job; catálogo de regras de qualidade versionado, que julga cada dado pela versão vigente na data dele, com triagem das falhas e retroalimentação do negócio.

- **Nível:** Qualidade e completude: 3 · gerido (6 de 6 critérios).
- **Onde ver:** [regras de cálculo](../regras/README.md); [catálogo com vigência](../regras/catalogo/README.md); [questionário do negócio](../regras/questionario/QUESTIONARIO_NEGOCIO.md).
- **Blocos do 09:** Regras de cálculo (BDD); Catálogo de regras com vigência.
- **Demonstração sem cota:**
  - `python3 regras/catalogo/gerar_catalogo.py testar`: ok (0.1 s)
  - `python3 regras/catalogo/gerar_catalogo.py validar`: ok (0.1 s)
  - `python3 regras/catalogo/eval_vigencia.py testar`: ok (0.5 s)
- **Lacunas:** 2 (na seção 3).

### 4. Modelo de dados e contrato

<a id="modelo"></a>Modelo de dados gerado do Unity Catalog (entidades, chaves, relacionamentos e Wiki de cada ativo) e contrato ODCS da gold, conferido todo dia na sonda, com as checagens do DQX geradas do próprio contrato.

- **Nível:** Modelo de dados e contratos: 3 · gerido (4 de 4 critérios).
- **Onde ver:** [modelo de dados](../docs/modelo_dados/README.md); [contrato da gold](../contratos/README.md).
- **Blocos do 09:** Modelo de dados e Wikis; Contrato de dados da gold.
- **Demonstração sem cota:**
  - `python3 governanca/contratos.py testar`: ok (0.3 s)
  - `python3 governanca/contratos.py validar`: ok (0.4 s)
  - `python3 contratos/dqx_contrato.py testar`: ok (0.4 s)
- **Lacunas:** 1 (na seção 3).

### 5. Métricas e KPIs

<a id="metricas"></a>Cada KPI com ficha (definição, fórmula, dono e versão) e a paridade diária: o mesmo KPI dá o mesmo número na gold, na metric view, no painel e no Power BI.

- **Nível:** Métricas e KPIs: 3 · gerido (5 de 5 critérios).
- **Onde ver:** [fichas dos KPIs](../governanca/kpis/FICHAS.md); [paridade](../governanca/kpis/PARIDADE.md).
- **Blocos do 09:** Mesmo KPI, mesmo número (P52).
- **Demonstração sem cota:**
  - `python3 governanca/kpis.py testar`: ok (0.0 s)
- **Lacunas:** 1 (na seção 3).

### 6. Ontologia, Genie, painéis e Power BI

<a id="consumo"></a>Camada semântica com metric views e ontologia sem identificador pessoal, espaços Genie com avaliação, painéis AI/BI publicados com as boas práticas conferidas, o projeto Power BI com paridade e o painel HTML autocontido gerado de um pedido em texto livre, com quatro modelos para escolher, versão em app React e os números conferidos contra o dado. Do mesmo painel saem seis modelos de apresentação, por público; do relatório migrado do Power BI, também.

- **Nível:** Ontologia e semântica: 3 · gerido; Painéis e BI: 3 · gerido; Genie e apps: 2 · medido (3 de 3 critérios; 5 de 5 critérios; 4 de 5 critérios).
- **Onde ver:** [triagem da Genie](../governanca/genie/scanner/TRIAGEM.md); [painéis](../governanca/paineis/API.md); [Power BI](../paineis_financeiros/powerbi/README.md); [painel HTML](../paineis_html/README.md); [migrar um relatório do Power BI](../powerbi_migracao/README.md); [mudar o Power BI por código](../powerbi_migracao/MUDAR.md).
- **Blocos do 09:** Ontologia, metric views e Genie; Painéis AI/BI; Power BI; Apresentações com os números do painel (22/12); Mapa do modelo do Power BI ligado ao Unity Catalog (28/12); Relatório migrado do Power BI vira apresentação (27/12); Painel HTML a partir de um pedido (15/12, H1, H2, R1 e R2); Galeria de modelos animados (31/12); Migrar um relatório do Power BI (17/12); Classe de cada diferença (23/12); Próximo passo de cada relatório migrado (31/12); Clique num item que filtra os outros visuais (31/12); Estilo moderno e modo escuro no relatório migrado (31/12); Botões do original dentro da página (31/12); Campos extras da dica ao passar o mouse (31/12); Matriz com subtotal que abre e fecha (31/12); Filtros combinados e período no HTML migrado (31/12); Fórmulas valor a valor e relação trocada (31/12); Filtro nos dois sentidos e busca que continua (31/12); Período do original na migração (24/12); Layout do original na migração (24/12); Cascata no AI/BI na versão 3 (25/12); Recortes na homologação (24/12); Converter `.pbix` e `.pbit` em projeto (23/12); Mudar o Power BI por código (22/12).
- **Demonstração sem cota:**
  - `python3 governanca/genie.py testar`: ok (0.0 s)
  - `python3 governanca/acesso_genie.py testar`: ok (0.0 s)
  - `python3 governanca/paineis.py testar`: ok (0.1 s)
  - `python3 governanca/paineis.py checar`: ok (2.5 s)
  - `python3 paineis_html/painel_html.py testar`: ok (0.3 s)
  - `python3 paineis_html/galeria.py testar`: não rodada
  - `python3 paineis_html/apresentacao.py testar`: ok (0.1 s)
  - `python3 powerbi_migracao/migrar.py testar`: ok (3.7 s)
  - `python3 powerbi_migracao/mudar.py testar`: ok (1.2 s)
- **Lacunas:** 26 (na seção 3).

### 7. Catálogo, metadados e acesso

<a id="catalogo"></a>Descrição em todas as tabelas e colunas principais, dado pessoal marcado por tag (sem máscara, por decisão do dono), tags obrigatórias em computação e tabelas e permissões mínimas para quem usa a Genie.

- **Nível:** Catálogo, metadados e acesso: 2 · medido (5 de 7 critérios).
- **Onde ver:** [tags obrigatórias](../governanca/TAGS_OBRIGATORIAS.md); [acesso da Genie](../governanca/acesso_genie.json).
- **Blocos do 09:** Governança e metadados; Tags obrigatórias (P44).
- **Demonstração sem cota:**
  - `python3 governanca/tags_obrigatorias.py testar`: ok (0.1 s)
  - `python3 governanca/tags_obrigatorias.py checar`: ok (0.1 s)
  - `python3 governanca/padroes_pii.py testar`: ok (0.0 s)
  - `python3 governanca/aplicar_semantica.py testar`: ok (0.1 s)
- **Lacunas:** 3 (na seção 3).

### 8. Operação: conformidade, custo e sustentação

<a id="operacao"></a>Sonda diária de conformidade (boas práticas de dados), custo e uso no padrão FOCUS com forecast e anomalia, sustentação com SLA e linha de base, mudança de layout de um dia para o outro e tuning das tabelas largas.

- **Nível:** Operação: conformidade, custo e sustentação: 3 · gerido (5 de 5 critérios).
- **Onde ver:** [conformidade](../conformidade/README.md); [FinOps](../finops/README.md); [sustentação](../sustentacao/README.md); [tuning](../tuning/README.md).
- **Blocos do 09:** Custo e uso (FinOps); Conformidade e observabilidade; Sustentação; Tuning das tabelas largas (P47); Schema drift (07/12).
- **Demonstração sem cota:**
  - `python3 governanca/schema_drift.py testar`: ok (0.0 s)
  - `python3 tuning/tuning.py testar`: ok (0.1 s)
  - `python3 governanca/sql_util.py testar`: ok (0.1 s)
- **Lacunas:** 4 (na seção 3).

### 9. Framework para outra base

<a id="framework"></a>O spec que aplica tudo isso a uma base bruta nova, com a fábrica que dá o próximo passo (NEXT=), os módulos à la carte, o caminho por nível de acesso, a linhagem do que já existe, o antes × depois e a skill /aplicar-base-bruta (Codex, Copilot e Claude Code). Dois pilotos prontos: crédito e sinistros.

- **Nível:** fora do quadro.
- **Onde ver:** [spec](../specs/aplicar-base-bruta/SPEC.md); [antes × depois](../specs/piloto_credito/ANTES_DEPOIS.md); [skill](../.agents/skills/aplicar-base-bruta/SKILL.md).
- **Blocos do 09:** Linhagem da base (P45); Cenário por nível de acesso (P43); Histórico de erros (19/12, P55); Fábrica, o próximo passo de cada base (13/12, P54); Preparar a máquina, `bootstrap.py` (19/12); Travas do harness (19/12); Entrega por público (P48); Antes × depois (P49); Módulos (P50); Módulo de governança e consumo (07/12, P53); Resiliência do framework (08/12, N77 a N84).
- **Demonstração sem cota:**
  - `python3 governanca/fabrica.py testar`: ok (0.4 s)
  - `python3 governanca/guarda.py testar`: ok (0.3 s)
  - `python3 governanca/integracao.py testar`: ok (0.1 s)
  - `python3 governanca/licoes.py testar`: ok (0.1 s)
  - `python3 governanca/modulos.py testar`: ok (0.1 s)
  - `python3 governanca/modulos.py checar`: ok (0.0 s)
  - `python3 governanca/cenario.py testar`: ok (0.1 s)
  - `python3 governanca/linhagem_base.py testar`: ok (0.1 s)
  - `python3 governanca/classes_diferenca.py testar`: ok (0.0 s)
  - `python3 governanca/antes_depois.py testar`: ok (0.1 s)
  - `python3 governanca/descobrir_base.py testar`: ok (0.1 s)
- **Lacunas:** 11 (na seção 3).

### 10. Automação: loop noturno e CI

<a id="automacao"></a>Agente agendado das 00:30 às 04:15 que trabalha o backlog, vigia as fontes e segue a fábrica; CI em todo push com varredura de segredos, checagem dos próprios workflows, compilação, YAML, testes sem rede e links. Modelo de esteira do Azure DevOps até a produção, ainda sem rodar num de verdade.

- **Nível:** fora do quadro.
- **Onde ver:** [loop noturno](../noturno/README.md); [CI](../.github/workflows/ci.yml); [esteira no Azure DevOps](../devops/azure_devops/README.md).
- **Blocos do 09:** Segurança do CI (18/12); Loop noturno; Esteira no Azure DevOps (22/12); CI.
- **Demonstração sem cota:**
  - `python3 noturno/noturno.py testar`: ok (0.1 s)
  - `python3 governanca/workflows.py testar`: ok (0.1 s)
  - `python3 governanca/apelidos.py testar`: ok (0.0 s)
  - `python3 governanca/deriva_deploy.py testar`: ok (0.3 s)
  - `python3 devops/azure_devops/conferir.py testar`: ok (0.2 s)
- **Lacunas:** 4 (na seção 3).

## 3 · Lacunas, por impacto

Ordem: primeiro o que **barra o nível** de um pilar no quadro de maturidade (fechar sobe o pilar); depois quem destrava, do mais perto ao mais longe: o **agente** (cota, tempo, agenda, gerador), o **dono** (decisão, segredos, base real), **pessoas** (negócio, time de dados, Windows) e, por fim, o que o 09 não anotou. Quem destrava vem da coluna "Espera" do 09, pela regra `QUEM` do script.

| # | Impacto | Funcionalidade | O que falta | Espera / evidência | Origem |
|---|---|---|---|---|---|
| 1 | barra o nível | Ontologia, Genie, painéis e Power BI | boas práticas da Genie prontas no scanner | scanner de boas práticas da Genie: 8/12 Not Ready; 8/12 Not Ready | maturidade · Genie e apps |
| 2 | barra o nível | Catálogo, metadados e acesso | tags obrigatórias em todo job e pipeline | 11 de 19 jobs e pipelines com as 4 tags obrigatórias (em 2026-12-18) | maturidade · Catálogo, metadados e acesso |
| 3 | barra o nível | Catálogo, metadados e acesso | descrição na meta no workspace inteiro (DOC01) | DOC01 (tabela descrita) 81.3% no workspace inteiro, meta 100.0% (em 2026-12-08) | maturidade · Catálogo, metadados e acesso |
| 4 | agente | Dados, medalhão e carga diária | o notebook 20 que grava a descrição da coluna nova, no workspace (espera o deploy da carga); a coerência das versões dentro da carga, que começa em 05/12 ; o estorno de mês fechado com dado real (a base não tem estorno que desfaça pagamento); o `_execucao_id` casado com `sustentacao.execucoes_tarefa`; a reabertura de um mês no workspace (cria versão permanente, espera motivo real do dono); as tarefas 36 e 37 pela agenda e o tempo delas no SLA | tempo | 09 · Dados, medalhão e carga diária |
| 5 | agente | Qualidade de dados | a tarefa religando o Lakebase num job real (L130) | cota | 09 · Qualidade: barreira e DQX |
| 6 | agente | Qualidade de dados | a causa de cada lacuna (por exemplo, 73 pendências sem apólice e 21 sem valor na foto de 09/01/2027); a nota na Genie | agente | 09 · Completude por coluna crítica (07/12, N56) |
| 7 | agente | Ontologia, Genie, painéis e Power BI | o `conferir --executar-widgets` dos painéis novos da sustentação, implantados em 16/12 | cota | 09 · Painéis AI/BI |
| 8 | agente | Operação: conformidade, custo e sustentação | o aviso no dia sem cota (L125), que só se prova quando a cota acabar sozinha | tempo (um dia sem cota) | 09 · Sustentação |
| 9 | dono | Qualidade de dados | um dia `vetado` com dado real; as regras P0 e a meta (dono); a cobertura por base; a política de bloqueio com contingência | dono | 09 · Score de qualidade (P51) |
| 10 | dono | Qualidade de dados | o `job_run_id`, que as fontes não gravam; a reconciliação financeira na gold e nas etapas dos pilotos; a leitura dos incidentes `em_acao` pelo dono; as Wikis no catálogo do piloto | dono | 09 · Qualidade central (N50 a N53) |
| 11 | dono | Regras de negócio e de qualidade com vigência | os cenários no CI (C06); a multa v2 em linha apta com 0 dia de atraso (a barreira recusa o vencimento no próprio dia) | segredos; o gerador não produz o caso | 09 · Regras de cálculo (BDD) |
| 12 | dono | Regras de negócio e de qualidade com vigência | a reabertura de uma pendência que já tinha sido paga (os estornos plantados caem em pendências nunca pagas) | agenda da trilha A; gerador; sim do dono | 09 · Catálogo de regras com vigência |
| 13 | dono | Modelo de dados e contrato | as contagens da rodada agendada (checagens e reprovações em `dqx_contrato_diario`); as 52 regras `sql` e a de texto, que o DQX pula | dono | 09 · Contrato de dados da gold |
| 14 | dono | Ontologia, Genie, painéis e Power BI | dado real; o PDF impresso; o percurso da duplicata no navegador | dono | 09 · Apresentações com os números do painel (22/12) |
| 15 | dono | Ontologia, Genie, painéis e Power BI | relação com chave declarada num relatório real (as 8 são views, que não guardam chave); relatório de outra empresa com o catálogo dela; o Mermaid visto no GitHub | dono | 09 · Mapa do modelo do Power BI ligado ao Unity Catalog (28/12) |
| 16 | dono | Ontologia, Genie, painéis e Power BI | relatório real, com homologação de verdade e filtro salvo; o caminho na tela do estúdio | dono | 09 · Relatório migrado do Power BI vira apresentação (27/12) |
| 17 | dono | Ontologia, Genie, painéis e Power BI | o `tsc` do app React depois da mudança de 31/12 (ordem do tempo), e os painéis já gerados com dado real, que precisam ser desenhados de novo; **a tela guiada usada por uma pessoa que não é técnica**, com um projeto real do Power BI, no Windows, e o passo 5 aprovado depois de uma comparação de verdade; a linha repetida no app React, que consulta na hora e não passa pela H16; o `painel-carteira` no ar aberto por uma pessoa depois do deploy de 19/12; o painel de qualidade em React consultando o Databricks; o painel por tabela com uma fonte de outra empresa ou do `hive_metastore`, e um CSV real de empresa; a barra de progresso e o cancelar durante uma pergunta real à Genie; o login real pelo botão, com uma pessoa na página do Databricks, e com uma segunda conta; o Teams (nada foi ligado), uma marca real, o painel dentro de uma aba do Teams, a recomendação num workspace com outro acesso, a camada React baixada do estúdio com dado real, o estúdio com a cota esgotada e com várias pessoas; a skill rodada no Copilot e no Codex; duas pessoas com acessos diferentes no app (o workspace tem uma só); o modo escuro do app; Safari, Firefox, celular e impressão; a paridade automática com `kpis.py` dentro da `conferir` | dono | 09 · Painel HTML a partir de um pedido (15/12, H1, H2, R1 e R2) |
| 18 | dono | Ontologia, Genie, painéis e Power BI | com dado real; a sugestão feita por um agente (Copilot, Codex) numa conversa; os modelos no app React; Safari, Firefox e um celular de verdade; os outros modelos do plano (sinistralidade, funil por etapa, alertas), que pedem dado que a base não tem | dono | 09 · Galeria de modelos animados (31/12) |
| 19 | dono | Ontologia, Genie, painéis e Power BI | o notebook do dbldatagen e o `dados.sql` rodados no Databricks; a conferência das fórmulas no Power BI Desktop com o dado fictício; o relatório sem modelo na tela do estúdio; as páginas criadas por bookmark e o rótulo do cartão vistos no AI/BI e no React; grupos num relatório real do formato antigo; o SQL de muitos para muitos e da junção do Power Query no Databricks (só no DuckDB); a escolha e o dado fictício nas telas com um relatório real; um `.pbix` real pela biblioteca `pbixray`, também para os modos de armazenamento; os ajustes do guia num modelo real em DirectQuery; o link com um login real, agora pelo navegador; as consultas no warehouse e a conferência e a homologação contra o Power BI real; o `refazer` de ponta a ponta (relê, consulta e homologa) e a sonda das datas pelo warehouse; a leitura das descrições no Unity Catalog pela API; as telas com um link real; a ligação com o Unity Catalog num relatório de outra empresa, com SQL escrito no Power BI ou com permissão parcial; o lote com uma pasta real e um `.pbix` com dados pela `pbixray`; o tempo medido num warehouse e num Power BI reais, e a exportação real do Performance Analyzer; o app React compilado num projeto do AppKit; o painel AI/BI criado no workspace; a skill no Copilot e no Codex | dono | 09 · Migrar um relatório do Power BI (17/12) |
| 20 | dono | Ontologia, Genie, painéis e Power BI | o Copilot seguindo o [passo a passo](../powerbi_migracao/FLUXO_COPILOT.md) do começo ao fim | outra máquina e o dono | 09 · Próximo passo de cada relatório migrado (31/12) |
| 21 | dono | Ontologia, Genie, painéis e Power BI | o clique do React num navegador e a cota que ele gasta; clique em data, em campo que não é filtro da página e em mapa de calor, cascata, barra com meta e gráficos lado a lado, que ainda não filtram; o comportamento lado a lado com o Power BI | outra máquina e o dono | 09 · Clique num item que filtra os outros visuais (31/12) |
| 22 | dono | Ontologia, Genie, painéis e Power BI | o estilo do React num navegador | outra máquina e o dono | 09 · Estilo moderno e modo escuro no relatório migrado (31/12) |
| 23 | dono | Ontologia, Genie, painéis e Power BI | os botões do React num navegador; as consultas no Databricks de verdade; o comportamento lado a lado com o Power BI | outra máquina e o dono | 09 · Botões do original dentro da página (31/12) |
| 24 | dono | Ontologia, Genie, painéis e Power BI | as consultas no Databricks de verdade (rodaram no DuckDB); a dica do React num navegador; os números contra o Power BI | outra máquina e o dono | 09 · Campos extras da dica ao passar o mouse (31/12) |
| 25 | dono | Ontologia, Genie, painéis e Power BI | as consultas dos subtotais no Databricks de verdade (rodaram no DuckDB), o tempo e a cota delas; a matriz do React num navegador; os números contra o Power BI | outra máquina e o dono | 09 · Matriz com subtotal que abre e fecha (31/12) |
| 26 | dono | Ontologia, Genie, painéis e Power BI | o SQL novo no Databricks de verdade (rodou no DuckDB); os números contra o Power BI; o tempo de uma fórmula valor a valor com muito dado; um calendário real com a data de hoje | outra máquina e o dono | 09 · Fórmulas valor a valor e relação trocada (31/12) |
| 27 | dono | Ontologia, Genie, painéis e Power BI | o SQL longo numa máquina Windows; uma busca interrompida no Databricks de verdade; o número de um modelo com filtro nos dois sentidos contra o Power BI | outra máquina e o dono | 09 · Filtro nos dois sentidos e busca que continua (31/12) |
| 28 | dono | Catálogo, metadados e acesso | as tags nos 8 fora do repositório; os 6 jobs da observabilidade sem política; o PLT01 e as tags no billing, que a sonda e o dia seguinte medem | dono | 09 · Tags obrigatórias (P44) |
| 29 | dono | Operação: conformidade, custo e sustentação | um disparo real de cada alerta (pausados até o dono ligar); o forecast subestimou o backtest (US$ 162,66 × US$ 297,20); os limiares, a rever em 2 semanas (D2); a primeira execução pela agenda do job do rateio, em 19/12, às 07:00, já com as colunas novas | dono; tempo | 09 · Custo e uso (FinOps) |
| 30 | dono | Operação: conformidade, custo e sustentação | o `comparar` antes e depois, se o dono aplicar uma recomendação; o `publicar` com `REPLACE WHERE` no warehouse (N43) | dono | 09 · Tuning das tabelas largas (P47) |
| 31 | dono | Framework para outra base | a paridade com um modelo novo e atual (o do C08) | dono (C08) | 09 · Linhagem da base (P45) |
| 32 | dono | Framework para outra base | a semântica N0 e a Genie aplicadas por uma identidade sem privilégio | dono | 09 · Cenário por nível de acesso (P43) |
| 33 | dono | Framework para outra base | se evita erro de verdade; mensagens fora do ajuste; Copilot e Codex | dono | 09 · Histórico de erros (19/12, P55) |
| 34 | dono | Framework para outra base | um agente conduzindo uma base nova só pelo `NEXT=` (C08); a skill no Copilot do VS Code; as 3 provas do [roteiro das duas portas](../specs/aplicar-base-bruta/PROVA_COPILOT.md) no Copilot (modelo Claude e outro), no Codex e no Claude Code | base real, dono | 09 · Fábrica, o próximo passo de cada base (13/12, P54) |
| 35 | dono | Framework para outra base | o [roteiro do teste externo](../specs/harness/ROTEIRO_TRABALHO.md), escrito e não rodado; os scripts de análise noutro workspace, com `POS_VENDA_PERFIL` e `POS_VENDA_WAREHOUSE`; o Windows da empresa, com os bloqueios dela, Linux e rede que bloqueia o PyPI; a instalação das ferramentas pelo Homebrew e pelo winget | dono | 09 · Preparar a máquina, `bootstrap.py` (19/12) |
| 36 | dono | Framework para outra base | o Copilot no VS Code, onde "perguntar" abre a tela (T3.4); o Windows; hooks na conta da empresa (D-102); Codex e Claude Code não usam a guarda; comando que esconde o efeito dentro de um script | dono | 09 · Travas do harness (19/12) |
| 37 | dono | Automação: loop noturno e CI | a validação dos bundles, os cenários BDD e o deploy pelo GitHub, que pedem os segredos (C06) | dono | 09 · Segurança do CI (18/12) |
| 38 | dono | Automação: loop noturno e CI | a tarefa na nuvem: o teste e a troca das tarefas (C23); uma noite real com itens `FAB-`; o preparo da nuvem com a v1.31.0; a primeira noite real com o bloco (16/12) | dono | 09 · Loop noturno |
| 39 | dono | Automação: loop noturno e CI | rodar num Azure DevOps de verdade: conexão de serviço, aprovação, controle de ramo com tag, deploy nos três ambientes, o job `conferencia` e a volta pela tag anterior | dono e a empresa | 09 · Esteira no Azure DevOps (22/12) |
| 40 | dono | Automação: loop noturno e CI | a validação dos bundles e os cenários BDD (C06) | segredos | 09 · CI |
| 41 | pessoas | Ontologia, Genie, painéis e Power BI | perguntas de pessoas reais: as 249 de novembro vieram da API (P33) | pessoas | 09 · Ontologia, metric views e Genie |
| 42 | pessoas | Ontologia, Genie, painéis e Power BI | abrir no Power BI Desktop (C07); o `powerbi-analyzer` depois da primeira atualização (D02) | Windows | 09 · Power BI |
| 43 | pessoas | Framework para outra base | a leitura pelo cliente e pelas diretorias; a revisão das apresentações na tela | pessoas | 09 · Entrega por público (P48) |
| 44 | pessoas | Framework para outra base | a leitura do slide pela diretoria e pelo cliente e a contagem corrigida de registros distintos e tags de coluna (N60 e N61, triados em 07/12) | pessoas e dono | 09 · Antes × depois (P49) |
| 45 | pessoas | Framework para outra base | replanejamento completo e consistente, confirmação da carga usada por sustentação e plano parcial com medalhão; painel de qualidade (T4A.4) da segunda base (o slide da T9.2 entrou em 13/12, numa apresentação privada; falta a leitura do dono); a leitura do `MODULOS.md` pelo dono | cota, pessoas | 09 · Módulos (P50) |
| 46 | pessoas | Framework para outra base | o medidor numa segunda base; a leitura do quadro pela diretoria; as fontes envelhecem com as conferências (a prontidão da ontologia é de 26/11) | time de dados | 09 · Módulo de governança e consumo (07/12, P53) |
| 47 | pessoas | Framework para outra base | a barreira da N78 numa aplicação real da semântica, a cobertura do N79 quando o commit coincide e a execução independente dos cenários históricos do N80. O passo novo já rodou no CI em 08/12 e três ensaios seguem obsoletos. | time de dados | 09 · Resiliência do framework (08/12, N77 a N84) |
| 48 | não anotado | Qualidade de dados | o `job_run_id` nas fontes da `v_falhas` (o DQX Studio já grava); o custo da qualidade sozinha no medalhão do C08 (job com carga) | o 09 não diz o que espera | 09 · Custo da qualidade (07/12, lacunas 9 e 3) |
| 49 | não anotado | Qualidade de dados | a frequência e o custo diário do monitor, o primeiro alerta depois do treino; a revisão das candidatas pelo negócio | o 09 não diz o que espera | 09 · POC de profiling (07/12, T4A.1) |
| 50 | não anotado | Métricas e KPIs | o Power BI Desktop (C07); a resposta da Genie na rotina diária; os KPIs dos pilotos | o 09 não diz o que espera | 09 · Mesmo KPI, mesmo número (P52) |
| 51 | não anotado | Ontologia, Genie, painéis e Power BI | ver a classe num relatório de verdade e numa comparação com dados do warehouse | o 09 não diz o que espera | 09 · Classe de cada diferença (23/12) |
| 52 | não anotado | Ontologia, Genie, painéis e Power BI | a consulta das combinações no Databricks de verdade (rodou no DuckDB), o tempo e a cota dela com muito dado; os números contra o Power BI | o 09 não diz o que espera | 09 · Filtros combinados e período no HTML migrado (31/12) |
| 53 | não anotado | Ontologia, Genie, painéis e Power BI | um relatório real com período salvo; a pergunta em DAX com datas feita ao Power BI de verdade; o app React e o painel AI/BI abertos no período | o 09 não diz o que espera | 09 · Período do original na migração (24/12) |
| 54 | não anotado | Ontologia, Genie, painéis e Power BI | a foto exportada de um Power BI de verdade contra a nossa; o app React aberto com o layout novo; Edge e Windows | o 09 não diz o que espera | 09 · Layout do original na migração (24/12) |
| 55 | não anotado | Ontologia, Genie, painéis e Power BI | um painel com cascata aberto no AI/BI; se a versão 1, usada até 24/12, desenhava ou quebrava | o 09 não diz o que espera | 09 · Cascata no AI/BI na versão 3 (25/12) |
| 56 | não anotado | Ontologia, Genie, painéis e Power BI | as perguntas dos recortes feitas a um Power BI de verdade (nos testes, a resposta é simulada); o tempo e a cota num relatório real | o 09 não diz o que espera | 09 · Recortes na homologação (24/12) |
| 57 | não anotado | Ontologia, Genie, painéis e Power BI | abrir o projeto convertido no Power BI Desktop e atualizar; um `.pbix` real com modelo dentro; Windows | o 09 não diz o que espera | 09 · Converter `.pbix` e `.pbit` em projeto (23/12) |
| 58 | não anotado | Ontologia, Genie, painéis e Power BI | a regressão num projeto real, e se os números dela batem com os do Power BI; abrir o projeto mudado no Power BI Desktop, com o valor da medida e a aparência dos visuais; a skill no Copilot e no Codex; publicar no Power BI, que ainda não existe | o 09 não diz o que espera | 09 · Mudar o Power BI por código (22/12) |
| 59 | não anotado | Operação: conformidade, custo e sustentação | um drift fora do domínio (`de_fora`) e o alerta de uma mudança que ninguém anunciou | o 09 não diz o que espera | 09 · Schema drift (07/12) |

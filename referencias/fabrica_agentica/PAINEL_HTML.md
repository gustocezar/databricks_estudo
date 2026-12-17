# Painel em HTML a partir de um pedido em texto livre: o que existe e como fazer

> Análise de 15/12/2026, a pedido do dono. A pergunta: além das apresentações, dá para gerar um painel HTML rico em
> detalhes com os dados do Databricks, a partir de um pedido em texto livre? Algum projeto já faz isso? Tratamos o texto
> dos repositórios como dado. **Nada foi instalado nem implantado.**

## 1. Resposta curta

**Dá, e nenhum projeto faz exatamente isso.** Nas duas organizações há peças:
- o texto vira SQL pela Genie;
- o texto vira painel AI/BI do Databricks;
- uma conversa recomenda gráficos.

Nenhuma gera um **arquivo HTML autocontido** a partir de um pedido em texto. A peça que falta é pequena, porque este
repositório já tem quase tudo: a camada semântica com os KPIs, a Genie conferida, a marca, as regras de painel e o
validador de paleta. Proposta (seção 4): a skill `painel-html`, nas três portas (Codex, Copilot e Claude Code), em que
**o modelo escreve a especificação e as consultas, o warehouse dá os números e um gerador determinístico desenha o
HTML**. O modelo nunca escreve um número no painel.

## 2. Como procuramos

- Listamos, pela API do GitHub, os repositórios públicos de hoje: 150 ativos na databricks-solutions e 43 na
  databrickslabs. Só 4 não estavam no nosso catálogo de 10/12 (`referencias/databricks_solutions/`), e nenhum deles é
  de painel (`unstructured-cookbook`, `sync-glue-uc` e `automated-uc-metric-views`, este nas duas).
- Filtramos o catálogo e as descrições por painel, relatório, HTML, gráfico, linguagem natural e Genie, e lemos o
  README dos candidatos.
- Buscamos no código das duas organizações:
  - `"serialized_dashboard"` (o formato do painel AI/BI) achou 7 repositórios na databricks-solutions e 2 na
    databrickslabs;
  - `"self-contained HTML"`, `"html report"` e `"generate_html"` **não acharam nada** em nenhuma das duas.

## 3. O que existe, e o que cada um ensina

| Repositório | O que faz | Do texto ao painel? | Gera HTML? | Free Edition | O que aproveitar |
|---|---|---|---|---|---|
| [databricks-aibi-design-first-accelerator](https://github.com/databricks-solutions/databricks-aibi-design-first-accelerator) | do catálogo de KPIs (e ERD ou schema) para tabelas, metric views, painéis AI/BI e Genie, por uma sequência de prompts rodada pela Genie | sim, a partir de um `kpi_spec`, não de uma frase solta | não, gera painel AI/BI | com ressalvas (catálogo `Candidato`) | a ideia de uma **especificação intermediária** versionada e a fonte única `MEASURE()` |
| [databricks-forge](https://github.com/databricks-solutions/databricks-forge) | descobre casos de uso nos metadados e os ativa como Genie, painéis validados, metric views e SQL | em parte (casos sugeridos) | não | com ressalvas | **validar o painel gerado antes de entregar** |
| [genie-visualization-interface](https://github.com/databricks-solutions/genie-visualization-interface) | chat com a Genie (Angular e Node) que pede a um modelo o tipo de gráfico | sim, por pergunta | não, é um app | com ressalvas (ocuparia a última vaga de app) | **o tipo de gráfico decidido pela forma do resultado** |
| [dbx-unifiedchat](https://github.com/databricks-solutions/dbx-unifiedchat) | vários agentes (LangGraph) consultam vários espaços Genie e juntam as respostas | sim, só texto e tabela | não | com ressalvas (app, Lakebase, modelos Claude) | perguntas que cruzam domínios |
| [solution-builder](https://github.com/databricks-solutions/solution-builder) | um agente constrói soluções inteiras a partir de blueprints; gera diagrama e deck | sim, da solução | gera deck, não painel de dados | com ressalvas | **revisar o produto gerado antes de mostrar** |
| [databrickslabs/kasal](https://github.com/databrickslabs/kasal) | desenho visual de fluxos de agentes; pode montar painel AI/BI | por fluxo de agentes | não | com ressalvas (app) | só a ideia |
| [ai-dev-kit](https://github.com/databricks-solutions/ai-dev-kit) | origem das skills Databricks, entre elas a de painel AI/BI | o agente monta o painel AI/BI a partir do pedido | não | sim (`Candidato`) | é o que este projeto já usa para os painéis |

Dos 8 projetos da [análise da fábrica](ANALISE.md), só o **archflow** gera HTML autocontido, mas de arquitetura e não
de dados. Ele também não tem arquivo de licença, então serve só como ideia.

**Duas rotas que o Databricks já oferece, sem projeto:**
- **Painel AI/BI (Lakeview) gerado pelo agente:** é o que fazemos hoje, com `governanca/paineis.py` (`checar`, `api`,
  `conferir`). Fica no workspace, com permissão e credencial embutida (C32). Não é um arquivo para mandar por e-mail.
- **Genie:** a pergunta em texto vira SQL sobre os espaços e as metric views. É a melhor tradutora de texto para
  consulta que temos, e no pos_venda ela já é conferida (N28, selo [Genie conferida]).

## 4. O desenho proposto: skill `painel-html`

```text
pedido em texto livre ("quero ver a carteira em aberto por safra e faixa de atraso, com o que mudou no mês")
   │
   ▼ 1 entender (agente, sem rede)
   │    lê a ontologia e as fichas dos KPIs (governanca/kpis/FICHAS.md); pergunta ao dono só o que muda o resultado
   │    (período, recorte, comparação); o resto ele decide (fronteira de decisão, intentwise)
   ▼ 2 especificar (agente) → specs/paineis/<nome>/painel.yml
   │    páginas, KPIs no topo, gráficos, filtros; cada widget aponta para um dataset com SQL sobre as metric views
   │    (MEASURE) ou sobre a gold; cada KPI cita a ficha (P52)
   ▼ 3 checar a especificação (script, sem rede)
   │    as regras do governanca/paineis.py (C01 a C08) valendo para o HTML; KPI sem ficha; saldo somado entre dias
   │    (semiaditivo); coluna com dado pessoal ou cliente_id (só agregados, R11); mais de 8 categorias
   ▼ 4 consultar (warehouse, com o sim do dono para a cota) → dados.json
   │    roda cada dataset pelo governanca/sql_util.py; grava só agregados, com a consulta, a hora e o hash
   ▼ 5 desenhar (gerador determinístico, sem modelo) → painel.html autocontido
   │    cores do docs/marca/marca.json, regras da skill dataviz (validador de paleta), dica ao passar o mouse,
   │    tabela por trás de cada gráfico, modo escuro, notas de rodapé com a fonte de cada número
   ▼ 6 conferir (script) → todo número do HTML existe no dados.json; KPI igual ao da v_kpi_paridade
   ▼ 7 fechar (skill fechar-entrega) → Outcome Brief: o que foi provado (consultas, conferência) e o que não foi
```

**Por que o modelo não desenha o HTML direto:** um modelo que escreve HTML com números inventa números e muda o
layout a cada pedido. Aqui ele faz o que faz bem: entender o pedido, escolher KPIs e gráficos e escrever SQL. O que
precisa ser exato fica com o código: os números vêm do warehouse e o desenho vem de um gerador com testes. É a mesma
separação da fábrica: o agente propõe, o motor prova.

**Bônus da especificação intermediária:** o mesmo `painel.yml` pode gerar também um painel AI/BI (`.lvdash.json`) para
o workspace. Assim o dono escolhe a saída sem refazer o pedido: o HTML para mandar a quem não tem acesso ao Databricks,
e o AI/BI para quem tem.

**Onde a Genie entra:** como tradutora opcional no passo 2. O agente pergunta à Genie e usa o SQL dela só quando o
resultado bate com o agregado de referência, como no selo [Genie conferida] (N28). Sem a Genie, o agente escreve o
SQL sobre as metric views.

**Riscos e cuidados:**
- **Cota:** cada painel roda consultas no warehouse. Os dados ficam em `dados.json`, então redesenhar o painel não gasta
  cota de novo.
- **Dado pessoal:** só agregados saem do Databricks (R11). A checagem do passo 3 barra `cliente_id`, CPF e as colunas
  com a tag `dado_pessoal`.
- **Repositório público:** o HTML tem números de negócio. Mesmo com dados sintéticos, a pasta de saída dos painéis
  reais fica fora do Git (como `specs/.local/`), e só os exemplos vão para o repositório.
- **Painel bonito e errado:** a conferência do passo 6 é o portão, e não o olho.

## 5. Proposta de fases

| Fase | Entrega | Prova de saída | Workspace |
|---|---|---|---|
| H1 (feita em 15/12) | formato do `painel.yml`, o checador (passo 3) e o gerador HTML (passo 5) com dados de exemplo | `painel_html.py testar` sem rede; um HTML de exemplo aberto no navegador e conferido na tela | não |
| H2 (feita em 15/12) | a skill `painel-html` nas três portas, os passos 1, 2, 4, 6 e 7 | um pedido real no pos_venda vira um HTML com a conferência dos números OK | sim, só leitura, com o seu sim |
| H3 | saída também em AI/BI a partir do mesmo `painel.yml` | `paineis.py checar` passa no `.lvdash.json` gerado | só se publicar |
| H5, fase 1 (protótipo, 16/12) | a tela em que a pessoa escreve o pedido, escolhe o layout e troca os gráficos: [`paineis_html/estudio.py`](../../paineis_html/README.md), com dados fictícios e texto entendido por palavras | `estudio.py testar` sem rede e a tela usada no navegador | não |
| H5, fase 2 (16/12, com o sim do dono) | o texto vira perguntas à Genie, e os números vêm do warehouse: `estudio.py servir --genie` (entrega também a H4) | sete perguntas reais conferidas contra a gold e a silver; `estudio.py testar` com a Genie simulada | sim; a fase 3 (publicar no `painel-carteira`) espera o sim do dono |
| H4 | Genie como tradutora opcional | pergunta conferida contra o agregado de referência | sim, com o seu sim |

## 6. Decisões do dono

1. **Saída principal:** HTML autocontido (recomendado, pelo pedido) ou painel AI/BI no workspace.
2. **Quem usa:** só o time, pelo agente (skill), ou pessoas de negócio sozinhas (exigiria um app e a última vaga, e
   um modelo no Model Serving; o Free Edition não tem Claude).
3. **Onde ficam os painéis gerados:** decidido em 15/12: fora do Git, em `specs/.local/paineis/`; só o exemplo fictício fica no repositório.
4. **Front interativo próprio (seção 8):** decidido em 15/12: a última vaga de app vai para o app React com AppKit e
   consulta como a pessoa (opção A), o `painel-carteira`.

## 7. Não verificado

- O código dos candidatos além do README e da busca no código (a busca indexa só o ramo principal).
- Se a Genie do Free Edition entrega o SQL de cada resposta pela API sem custo extra relevante de cota.
- A H1 está feita (15/12): [`paineis_html/`](../../paineis_html/README.md), com o exemplo fictício conferido na tela.
  A H2 também (15/12): skill `/painel-html`, `consultar` só de leitura e um pedido real em
  `specs/.local/paineis/carteira_diretoria/` (fora do Git), conferido. A skill ainda não foi rodada no Copilot nem no
  Codex, e o painel só foi aberto no Chrome.
- Seção 8: nenhuma das opções A, B, C e E foi implantada nem testada aqui; os limites (token de uma hora, 20
  carregamentos por segundo, 24 horas de app no Free Edition) vêm da documentação e de posts da Databricks de 15/12;
  a incorporação de painel no Free Edition não foi confirmada. A R1 (gerador AppKit) compila, mas a página não foi
  aberta com dado: isso precisa do app rodando (local contra o warehouse, ou implantado na R2). A R2 abriu o app
  implantado com dado; falta a prova com duas pessoas de acessos diferentes, porque o workspace só tem uma.

## 8. Front próprio, interativo e governado (React)

Pedido do dono em 15/12: painéis interativos com governança, em que o usuário lê os dados do Databricks por um front
que não é o do Databricks, com opções além do HTML, inclusive em React. Pesquisa feita em 15/12 no catálogo local
(`referencias/databricks_solutions/catalogo.json` e `labs.json`) e na documentação da Databricks (fontes em 8.6).

### 8.1 A pergunta que decide: quem executa a consulta

A governança de um front próprio depende de uma coisa: **a consulta roda como quem está vendo ou como uma conta
técnica?**

- **Como quem vê (on-behalf-of-user, OBO):** o Unity Catalog aplica as permissões, os filtros de linha e as máscaras
  daquela pessoa, e a auditoria registra a pessoa. É a governança mais forte.
- **Como uma conta técnica (service principal):** a aplicação decide quem vê o quê, por uma tabela de direitos
  (entitlements) que o SQL filtra. A auditoria registra a conta técnica e o identificador que a aplicação mandou.

### 8.2 As cinco opções

| # | Opção | Front | Quem executa | Governança | Quem usa | Free Edition |
|---|---|---|---|---|---|---|
| A | **Databricks App com AppKit** (Node.js + React) | React, hospedado no Databricks | a pessoa (`.obo.sql`) ou a conta técnica (`.sql`) | Unity Catalog por pessoa: permissões, filtros de linha e máscaras; auditoria por pessoa | quem tem login no workspace | cabe, mas ocupa a **última vaga de app** (3 por conta, 2 em uso) e o app para a cada 24 horas |
| B | **App React fora do Databricks** (Next.js, por exemplo na Vercel) chamando o warehouse | React, hospedado fora | a pessoa (OAuth U2M) ou a conta técnica (OAuth M2M) | U2M: igual à A; M2M: tabela de direitos na aplicação | U2M: quem tem login no workspace; M2M: quem a aplicação autenticar | não usa vaga de app; o Free Edition não tem SSO nem SCIM e é só para uso não comercial |
| C | **Painel AI/BI embutido** num front React externo | o painel dentro do React | a conta técnica, com um token assinado por visitante | filtro por `__aibi_external_value` contra uma tabela de direitos; o visitante não altera o valor | clientes sem conta no Databricks | não confirmado: falta saber se o Free Edition deixa ligar a incorporação (não há console de conta) |
| D | **HTML autocontido** (H1 e H2, já feito) | arquivo estático | quem gerou, no momento da geração | quem gera precisa da permissão; o arquivo leva só agregados, sem acesso vivo | quem receber o arquivo | cabe, sem vaga de app |
| E | **Conversa com a Genie** num front próprio | React ou Angular | a pessoa ou a conta técnica | as permissões das fontes da Genie (grupo `genie_pos_venda_leitores`, C01) | quem pergunta em linguagem natural | ocupa vaga de app se hospedado no Databricks (H4) |

O que cada uma tem de bom e de ruim:

- **A, AppKit:** é o caminho oficial de React no Databricks. O plugin Analytics lê os SQL de `config/queries/`. Um
  arquivo `nome.obo.sql` roda como a pessoa, e `nome.sql` roda como a conta técnica, com cache compartilhado. No React,
  o gancho `useAnalyticsQuery` devolve o dado, o estado de carga e o do warehouse. Há gerador de tipos TypeScript a
  partir das consultas. A documentação está na v0 e pode mudar.
- **B, React externo:** dá liberdade total de front e de hospedagem. Em troca, você cuida do OAuth (redirect, renovação
  do token, escopos), da rede e da segurança da aplicação. O driver SQL para Node.js aceita OAuth U2M e M2M.
- **C, AI/BI embutido:** dá interação pronta (filtros, gráficos, exportação) com pouco código e serve a cliente
  externo. Mas o visual é o do AI/BI, a consulta roda como conta técnica, o token vale uma hora e o limite é de 20
  carregamentos de painel por segundo por workspace. A exportação de dado vem ligada, salvo se o administrador
  desligar.
- **D, HTML:** é o mais simples de distribuir e de auditar (hash e conferência). Mas é uma foto: não consulta de novo
  nem filtra além do que veio no arquivo.
- **E, Genie:** a pergunta é livre, mas a resposta pode não ser a pergunta conferida. A Genie entra como tradutora
  opcional (H4), sempre conferida contra o agregado de referência.

### 8.3 Repositórios que servem de ponto de partida

| Repositório | Opção | O que aproveitar |
|---|---|---|
| [databricks/appkit](https://github.com/databricks/appkit) | A | o SDK oficial de Node.js + React, com a consulta como a pessoa (`.obo.sql`) |
| [apx](https://github.com/databricks-solutions/apx) | A | CLI para criar, desenvolver e implantar apps FastAPI + React |
| [claude-databricks-app-template](https://github.com/databricks-solutions/claude-databricks-app-template) | A | template FastAPI + React com um fluxo de agente da ideia ao deploy |
| [brickhouse-brands-demo](https://github.com/databricks-solutions/brickhouse-brands-demo) | A | exemplo completo de React + FastAPI (com Lakebase) |
| [databricks-apps-cookbook](https://github.com/databricks-solutions/databricks-apps-cookbook) | A | receitas em Python (Dash, Streamlit, Reflex, FastAPI), se o front não precisar ser React |
| [firefly-mini-auth](https://github.com/databricks-solutions/firefly-mini-auth) e [firefly](https://github.com/databrickslabs/firefly) | B | Next.js fora do Databricks, com login de parceiros (Okta) e o app chamando o Databricks sem segredo de longa duração |
| [aibi-dashboards-external-embedding](https://github.com/databricks-solutions/aibi-dashboards-external-embedding) | C | backend Flask que gera o token por visitante e front React que embute o painel com segurança por linha |
| [genie-visualization-interface](https://github.com/databricks-solutions/genie-visualization-interface) | E | conversa com a Genie que recomenda o gráfico (Angular + Node) |

Nenhum deles gera o front a partir de um pedido em texto livre. Essa é a parte que a fábrica acrescenta.

### 8.4 Como a fábrica aproveita o que já existe

O `painel.yml` da H2 já separa o que vira front. A proposta é um segundo gerador, sem modelo, com o mesmo contrato:

| Peça do `painel.yml` | Vira, na opção A (AppKit) |
|---|---|
| cada `dataset` | `config/queries/<dataset>.obo.sql`, com o mesmo SQL; o checador continua barrando escrita, dado pessoal e excesso de linhas |
| cada `widget` | um componente React com `useAnalyticsQuery`, com as mesmas regras de gráfico, de cor (`marca.json`) e de formato brasileiro |
| filtros (campo novo) | parâmetros `:nome` no SQL, que o AppKit passa ao warehouse |
| a conferência | um teste que roda as consultas e compara com o `dados.json` de referência, mais a paridade com a ficha do KPI |

Assim, o mesmo pedido pode sair como HTML (foto para a diretoria) ou como app React (consulta viva, por pessoa, com a
governança do Unity Catalog), sem o modelo escrever número em nenhum dos dois.

### 8.5 Recomendação e fases

- **Usuário interno, com login no workspace:** opção A (AppKit + `.obo.sql`). É a governança mais forte com menos
  código de segurança próprio. No Free Edition, ela usa a última vaga de app, hoje reservada (o Genie Workbench foi
  adiado por isso). A decisão é sua (decisão 4).
- **Cliente externo, sem conta no Databricks:** opção C, ou B com M2M e tabela de direitos. Antes de investir, confira
  se o Free Edition deixa ligar a incorporação de painéis.
- **Foto para enviar ou imprimir:** opção D, que já existe.

| Fase | Entrega | Prova de saída | Workspace |
|---|---|---|---|
| R1 (feita em 15/12) | gerador do projeto AppKit a partir do `painel.yml`, testado sem rede (arquivos gerados, SQL igual ao da H2) | `testar` no CI; a camada compila sobre um projeto do `apps init` (AppKit 0.84) | não |
| R2 (feita em 15/12) | o app implantado com `.obo.sql`, lendo como a pessoa | o workspace tem uma pessoa só: a prova compara a pessoa com a conta do app (`current_user()` de cada lado; o mesmo dado, lido pela pessoa e negado à conta do app); duas pessoas ficam para quando houver a segunda | sim: a última vaga, `painel-carteira` |
| R3 | filtros interativos (período, produto) como parâmetros | o filtro muda o número e a conferência continua passando | sim |

### 8.6 Fontes da seção 8

- [Databricks: on-behalf-of-user authorization em GA](https://www.databricks.com/blog/now-ga-building-permission-aware-databricks-apps-behalf-user-authorization)
- [Configure authorization in a Databricks app](https://docs.databricks.com/aws/en/dev-tools/databricks-apps/auth)
- [AppKit: Analytics plugin](https://developers.databricks.com/docs/appkit/v0/plugins/analytics) e [repositório do AppKit](https://github.com/databricks/appkit)
- [Embedding for external users](https://docs.databricks.com/aws/en/dashboards/share/embedding/external-embed) e [Beyond embedding: secure AI/BI dashboards](https://www.databricks.com/blog/beyond-embedding-how-secure-aibi-dashboards-every-viewer)
- [Free Edition limitations](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations)
- [Databricks SQL Driver for Node.js](https://docs.databricks.com/aws/en/dev-tools/nodejs-sql-driver)

## 9. Pedir e receber pelo Microsoft Teams

Pedido do dono em 16/12: pedir o painel por texto no Teams e receber HTML, React ou app, dentro do Teams ou por link.
Pesquisa de 16/12 nos dois repositórios (52 e 152 projetos, pela API do GitHub) e na documentação. Nada foi ligado.

### 9.1 O que já existe

| Solução | De quem | O que devolve no Teams | Situação |
|---|---|---|---|
| [App Databricks Genie para o Teams](https://docs.databricks.com/aws/en/integrations/msft-teams) | Databricks, oficial | texto com fontes, gráfico como imagem e, em conversa direta, documento em PDF | pronto: o admin do Teams instala pela loja da Microsoft |
| [chatx](https://github.com/databrickslabs/chatx) | databrickslabs | cartão com tabela, a partir da Genie | experimental, "não use em produção"; último envio em 09/2025 |
| [databricks-bot-service](https://github.com/databricks-solutions/databricks-bot-service) | databricks-solutions | texto e cartões, a partir de um agente em Model Serving | exemplo; último envio em 11/2025; consulta como a pessoa |
| [Copilot Studio com a Genie](https://docs.databricks.com/aws/en/integrations/msft-genie) | Microsoft e Databricks | resposta de um agente do Copilot | a Databricks recomenda o app oficial antes dele |

**Nenhuma delas devolve painel HTML, React, app ou AI/BI.** Todas respondem perguntas. Montar o painel e devolver o link é
a parte que a fábrica acrescenta.

**Outros projetos que servem**, lidos em 16/12 (README; nenhum foi instalado). A tela "Como entregar" os mostra na opção
em que cabem:

| Projeto | Para quê | O que pede |
|---|---|---|
| [genie-visualization-interface](https://github.com/databricks-solutions/genie-visualization-interface) | conversa com a Genie e gráfico automático, em Angular | vaga de app e Model Serving |
| [dbx-unifiedchat](https://github.com/databricks-solutions/dbx-unifiedchat) | uma conversa para vários espaços da Genie | vaga de app, Lakebase e Model Serving |
| [genie-api-cache-queue](https://github.com/databricks-solutions/genie-api-cache-queue) | guarda a consulta de perguntas parecidas e enfileira as demais, para gastar menos | vaga de app e Lakebase |
| [genie-a2a-agent](https://github.com/databricks-solutions/genie-a2a-agent) | deixa outro agente perguntar à Genie | vaga de app |
| [databricks-aibi-design-first-accelerator](https://github.com/databricks-solutions/databricks-aibi-design-first-accelerator) | metric views, painel AI/BI e Genie a partir de KPIs | deploy por bundle |
| [apx](https://github.com/databricks-solutions/apx) | cria e publica apps em React e FastAPI | vaga de app |

A Genie também pode entrar como quadro num site da empresa
([incorporação da Genie](https://docs.databricks.com/aws/en/genie-agents/embed)): o admin libera o endereço, e cada pessoa
entra com o próprio login.

### 9.2 O que o Teams aceita

- **HTML na mensagem:** não. O bot responde com texto, imagem ou cartão (Adaptive Card).
- **Gráfico na mensagem:** sim. [O cartão tem gráficos nativos](https://learn.microsoft.com/en-us/microsoftteams/platform/task-modules-and-cards/cards/charts-in-adaptive-cards)
  de linha, barra, pizza, rosca e medidor.
- **Site dentro de uma aba:** sim, com HTTPS, permissão para ser incorporado e login que não use redirecionamento
  ([requisitos da aba](https://learn.microsoft.com/en-us/microsoftteams/platform/tabs/how-to/tab-requirements)). Um site
  próprio (React + BFF) pode cumprir os três.
- **Databricks App dentro de uma aba:** em dúvida. O login do Databricks usa redirecionamento, e o Teams avisa que
  página de login não abre em quadro incorporado. O link sempre serve.
- **Painel AI/BI dentro de uma aba:** o admin precisa
  [liberar o domínio](https://docs.databricks.com/aws/en/ai-bi/admin/embed) e o navegador, aceitar cookies de terceiros.

### 9.3 Proposta

```mermaid
flowchart LR
    P["Pessoa no Teams<br/>escreve o pedido"] --> B["Bot da fábrica"]
    B --> G["Genie escreve a consulta<br/>com a conta do servidor"]
    G --> C["Checagens do estúdio"]
    C --> D["Cartão na conversa<br/>indicadores e um gráfico"]
    C --> L["Link do painel completo"]
    L --> X["Databricks App<br/>quem tem acesso"]
    L --> Y["Site React + BFF<br/>aba do Teams ou fora dele"]
```

| Fase | Entrega | O que pede |
|---|---|---|
| T1 | app oficial da Genie instalado e o espaço do analista fixado num canal | admin do Teams; e-mail igual no Teams e no Databricks; sem código |
| T2 | bot da fábrica: pedido em texto, cartão com indicadores e link do painel. **Código pronto em 16/12**, testado com o Teams simulado ([passo a passo](../../paineis_html/teams/README.md)) | registro no Microsoft Entra ID, Azure Bot, um servidor e a instalação pelo admin do Teams |
| T3 | o painel dentro de uma aba do Teams | o site React + BFF (opção B da seção 8) com o login do Teams |

**Recomendação:** T1 primeiro, porque mostra em pouco tempo se as pessoas querem pedir pelo Teams. T2 só se elas
pedirem o painel, e não só a resposta.

**Como o T2 ficou:** o painel abre por link no servidor do bot, com o login da Microsoft na frente, e só para quem pediu. A
consulta usa a conta do servidor, e não a da pessoa; por isso o bot só atende uma lista de pessoas. Consultar como cada
pessoa pediria o login do Databricks dentro do Teams e fica para depois. O Bot Framework em Python, usado pelo `chatx` e pelo
`databricks-bot-service`, foi arquivado pela Microsoft; o bot usa o [SDK atual](https://github.com/microsoft/teams.py).

### 9.4 Não verificado

- O bot da fábrica num Teams, num Azure Bot e num App Service de verdade, e o desenho do cartão no Teams.
- O app oficial neste workspace: a documentação não diz se o Free Edition o aceita, e o app não deixa escolher o
  warehouse, então cada pergunta gasta a cota do projeto.
- Databricks App e AI/BI dentro de uma aba do Teams. O `painel-carteira` estava parado em 16/12, e o cabeçalho de
  incorporação não pôde ser lido.
- As licenças dos dois bots: o GitHub não as reconhece; a do `chatx` é a Databricks License. Leia antes de copiar código.
- O custo do Azure Bot e da hospedagem.

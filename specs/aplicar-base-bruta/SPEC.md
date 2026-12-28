# SPEC · Aplicar o framework do pos_venda a uma base bruta de pendências

> Versão 2.13 · 27/12/2026: o painel HTML e o relatório migrado contam como entrega da T6.3, e os números deles viram apresentação na T9.2
> (`apresentacao.py`; no relatório migrado, antes `migrar.py apresentar`). T8.1, T8.4, T9.1 e T9.2 têm comando que `fabrica.py evidencia` roda.
> Os gates não mudam. A 2.12, de 18/12/2026: a migração do Power BI no consumo (E6) vale também sem acesso à origem: dá para escolher o que
> migrar, pedir indicadores novos e ver o relatório com dados fictícios, que nunca homologam. As tarefas e os gates não
> mudam. A 2.11, de 17/12/2026: a migração do Power BI no consumo (E6) ganha o assessment com a baseline e as melhorias
> propostas, a leitura de uma pasta com vários relatórios, a homologação com a matriz de validação e o refazer, o tempo
> Power BI × Databricks e a observabilidade. As tarefas e os gates não mudam. A 2.10, de 17/12/2026: o consumo (E6) ganha, como opção, refazer no Databricks um relatório do Power BI que já existe,
> pelo link ou pelo arquivo (skill `/migrar-powerbi`). As tarefas e os gates não mudam. A 2.9, de 16/12/2026: o consumo (E6) ganha, como opção, o painel a partir de um pedido em texto livre, pelo estúdio ou
> pela skill `/painel-html`. As tarefas e os gates não mudam. A 2.8, de 06/12/2026: o framework se aplica por módulos (§ 15, P50). Depois do núcleo, um assessment por módulo
> (`governanca/modulos.py avaliar`) diz o que a base precisa e o que já existe; o dono escolhe um, alguns ou todos os
> módulos (G11), e o plano traz as dependências e só as tarefas deles. A 2.7, do mesmo dia: o fechamento ganha a E9, o antes × depois (P49): `governanca/antes_depois.py` compara a
> base bruta como chegou com o que o framework entregou, só com números das evidências já gravadas, e o resultado vai
> para as entregas por público. A 2.6, de 03/12/2026: a análise física das origens (§ 12) ganha o tuning das tabelas largas (P47, T0.6): o uso
> das colunas fora da janela de estatística é medido antes do pedido ao dono. A 2.5, do mesmo dia, exige os painéis
> validados em três portões (P46): estrutura e boas práticas, publicação, dado e consulta. A 2.4, de 02/12, trouxe a linhagem da base e o que já existe a partir dela (§ 14), com
> a escolha do dono entre avaliar, gerar novo e comparar, ou seguir do zero (D-007). A 2.3, do mesmo dia, trouxe a descoberta guiada pelos
> dados (§ 13): ótica financeira; metadados e linhagem das origens; relações testadas por SQL; motor híbrido Genie e
> LLM, com selos de confiança. A 2.2,
> do mesmo dia, trouxe o G0 (bases e desenho), o apelido genérico no Git e a análise física das origens (§ 10 a 12). A 2.1, de 28/11, pôs o detector de cenário na etapa 0 (P43); a 2 é de 26/11, e
> a 1, de 24/11. Este é o **contrato** que um agente de código (o Copilot no VS
> Code, ou outro) executa.
> Para entender o porquê de cada passo, leia o [guia 06](../../docs/06_GUIA_BASE_BRUTA.md). Para executar, siga
> [TAREFAS.md](modelos/TAREFAS.md) na pasta da sua base. Os comandos de cada tarefa, em ordem e com o que esperar, estão
> no [passo a passo](PASSO_A_PASSO.md).

## Como começar

1. **Antes de tudo, o G0 (§ 10):** você diz quais bases entram e qual desenho vale. O agente nunca escolhe a base
   sozinho. Logo depois, ele segue a linhagem da base e mostra o que já foi construído a partir dela (§ 14). Se já
   existe fato ou dimensão, você escolhe entre avaliar o que existe, gerar novo e comparar, ou seguir do zero.
2. Dê a cada base um apelido genérico (§ 11) e grave o nome real só no mapa local, fora do Git
   (`specs/.local/origens.yml`).
3. Crie a pasta com o apelido do conjunto, copiando os modelos:
   `mkdir -p specs/<apelido> && cp specs/aplicar-base-bruta/modelos/*.md specs/<apelido>/`. Os links dos modelos valem a
   partir dessa pasta.
4. **Depois do núcleo (E0 e E1), escolha os módulos (§ 15, G11).** Rode
   `python3 governanca/modulos.py avaliar --pasta specs/<apelido>`, leia o `MODULOS.md` e escolha um, alguns ou todos
   os módulos: `planejar --pasta specs/<apelido> --modulos regras,qualidade` (ou `--recomendados`, ou `--todos`) com
   `--gravar-tarefas`. O `TAREFAS.md` fica só com as tarefas do plano, com o progresso do núcleo. Sem escolha, vale
   `--todos`, o spec inteiro.
5. Siga `specs/<apelido>/TAREFAS.md` de cima para baixo. Para saber onde parou, rode
   `python3 governanca/fabrica.py status --pasta specs/<apelido>`: ele lê as evidências e dá um só próximo passo, com
   a vez de quem age (agente ou dono); tarefa [x] sem prova bloqueia (P54). Cada tarefa tem verificação e saída, e as marcadas com **G** param
   para aprovação. O comando de cada tarefa está no [passo a passo](PASSO_A_PASSO.md).
6. A skill `/aplicar-base-bruta` faz isso por você, no Copilot (VS Code, CLI ou agente da nuvem), no Codex e no Claude Code
   (a prova das portas, Copilot, Codex e Claude Code, está em [PROVA_COPILOT.md](PROVA_COPILOT.md); a skill `/fechar-entrega` fecha cada mudança). Para
   retomar, rode a skill de novo: o agente segue o `NEXT=` da fábrica.

## 1 · Objetivo

Levar para uma base bruta de pendências de pagamento que já está no Databricks tudo o que o pos_venda tem:
- medalhão com histórico;
- barreira de qualidade e DQX;
- governança;
- camada semântica;
- Genie e painéis;
- custo e conformidade.

Cada passo tem critério de pronto conferível e aprovação humana nos pontos que mudam o workspace.

## 2 · Escopo

**Dentro:**
- as etapas 0 a 8 do guia 06 e o fechamento com o antes × depois (E9);
- a qualidade por uma de duas trilhas: **A**, DQX como código, ou **B**, DQX Studio como app;
- os registros da base: ficha, mapeamento, decisões e tarefas.

**Fora:**
- mudar a base bruta ou o schema dela;
- conceder privilégio a terceiros;
- abrir a Genie a usuários sem a decisão sobre dado pessoal (G7);
- alterar objetos de outros times;
- ligar agendas sem aprovação.

## 3 · Entradas

| Entrada | Exemplo | Quem fornece |
|---|---|---|
| bases de origem (uma ou várias), com o papel de cada uma | ver § 10 | você, no G0 (T0.0) |
| apelido genérico de cada base | `origem_a`, `origem_b` | você; o nome real vai só para `specs/.local/origens.yml` (§ 11) |
| perfil do Databricks CLI | `meu-workspace` | você |
| catálogo e prefixo de destino | `analytics` + `pend_` | decidido em T0.3 (G1) |
| pasta do código novo | `dominios/<nome>/` (padrão) ou outro repositório | decidido em T0.3 (G1) |

## 4 · Saídas

| Saída | Onde |
|---|---|
| ficha, mapeamento, decisões e progresso | `specs/<apelido>/` (cópia de [modelos/](modelos/)) |
| bases, papéis, desenho e matriz de fatos × dimensões | `specs/<apelido>/ORIGENS.md` (G0, T0.0) |
| análise física das origens (tamanho, arquivos, clustering, data skipping, broadcast) | `specs/<apelido>/ANALISE_ORIGENS.md`, gravada por `governanca/analisar_origens.py` (T0.5) |
| tuning das tabelas largas: colunas fora da janela de estatística, uso medido e recomendação | `specs/<apelido>/TUNING.md`, gravado por `tuning/tuning.py` (T0.6); o SQL com nomes reais fica em `specs/.local/tuning/<apelido>/` |
| cenário: o caminho de cada bloco e o que falta para o completo | `specs/<apelido>/CENARIO.md` e `cenario.json`, gravados por `governanca/cenario.py detectar` (T0.2) |
| código da base (geradores, notebooks, bundles, checagens) | a pasta do código novo |
| objetos no Databricks | só no catálogo e nos schemas de destino |
| antes × depois: a base como chegou e o que o framework entregou, número a número com a fonte | `specs/<apelido>/ANTES_DEPOIS.md` e `antes_depois.json`, gravados por `governanca/antes_depois.py` (E9) |
| assessment por módulo e plano (módulos escolhidos, dependências, o que ficou de fora) | `specs/<apelido>/MODULOS.md`, `modulos.json`, `PLANO.md` e `plano.json`, gravados por `governanca/modulos.py` (§ 15, G11) |
| CHANGELOG e lições novas | `specs/<apelido>/DECISOES.md` (e o CHANGELOG do projeto novo, se houver) |

## 5 · Restrições (valem em todas as tarefas)

- **R1.** Nunca escreva na base bruta nem no schema dela. Sobre ela, só `SELECT`, `DESCRIBE` e `SHOW`.
- **R2.** Pare e peça aprovação em todo ponto marcado **G** (seção 7). Aprovação vale para aquela tarefa, não para as
  seguintes.
- **R3.** Não marque uma tarefa como feita sem rodar a verificação dela e anotar o resultado em `TAREFAS.md`.
- **R4.** Cite a origem de cada decisão: prática `P##`, módulo `M#`, lição `L##` ou arquivo. Se o repositório não
  responde, diga isso e registre em `DECISOES.md`; não invente.
- **R5.** Não edite os módulos do pos_venda: copie para a pasta do código novo e troque os parâmetros (catálogo, tabelas,
  colunas, domínios).
- **R6.** Repositório público: nunca grave token, senha, e-mail ou caminho local. Varra antes de cada commit (L70).
- **R7.** Agendas nascem pausadas (P02). Ligar é a aprovação G9. Antes do primeiro deploy, confira o valor resolvido com
  `bundle validate -o json`: o target `dev` copiado do pos_venda liga as agendas daquele workspace (L106).
- **R8.** Se a cota ou a permissão acabar, pare e registre; não tente contornar (L01).
- **R9.** Nunca escolha a base sozinho. Mesmo que ache tabelas candidatas no catálogo, liste-as só se pedirem e espere
  a escolha e o desenho (G0, § 10).
- **R10.** Nome real de base de trabalho nunca vai para o Git: pasta, documentos, código, commits e relatórios usam o
  apelido (§ 11). `python3 governanca/apelidos.py verificar` (no `noturno.py checar`) barra o envio.
- **R11.** Nenhuma linha crua nem dado pessoal sai do Databricks para a LLM do agente: ele lê só agregados e metadados
  (`governanca/descobrir_base.py`, contagens das verificações). Se a Genie for o motor da análise, a leitura fica dentro do
  Databricks (§ 13).

## 6 · Critérios de aceite por etapa

| Etapa | Pronto quando | Prática |
|---|---|---|
| **E0 · Acesso** | bases, papéis e desenho decididos, com a matriz de fatos × dimensões em `ORIGENS.md` (G0); linhagem da base verificada em `LINHAGEM.md`, e, se já existe modelo a partir dela, a opção A, B ou C escolhida (D-007, § 14); nome real só no mapa local, e `apelidos.py verificar` sem achado; análise física das origens gravada, com as recomendações para o dono de cada base; perfil e usuário confirmados; `CENARIO.md` gravado pelo detector, com o caminho de cada bloco; grants da base e do destino anotados na ficha; destino e trilha do DQX decididos (G1, G2) | P01, P02, P05, P38, P43, P45 |
| **E1 · Ficha** | `DESCOBERTA.md` gravado pelos dados: grão e chave propostos com a evidência, ótica financeira (monetárias, sinal, centavos, moeda, saldo ou fluxo, identidades entre valores, datas incoerentes) e domínios; as perguntas da descoberta e da ficha respondidas pelo dono; motor da análise decidido (D-005); perfil pronto (A a E) escolhido (G3) | Passo 0, P05 |
| **E2 · Mapeamento** | relações entre as bases testadas por SQL (órfãos e cardinalidade) e confirmadas pelo dono na matriz de barramento; todo conceito do modelo com coluna, derivação ou "não se aplica"; questionário do negócio respondido; regras de erro e aviso no catálogo, com nome estável, versão, vigência e dono, e `gerar_catalogo.py validar` e `eval_vigencia.py avaliar` ok (G4) | P05, P09, P41 |
| **E3 · Medalhão** | layout das tabelas novas conferido por `analisar_origens.py` (fato grande com liquid clustering; dimensões pequenas no broadcast; sem partição abaixo de 1 TB); cenários de regra 100%; aptos + quarentena = bronze na janela; fato = silver na foto do dia; job SUCCESS com agenda pausada (G5, G6) | P05 a P10, P20 |
| **E4A · DQX código** | job SUCCESS numa janela conhecida; erros do DQX = quarentena da barreira na mesma janela; toda regra em `dq_metricas_regras`, mesmo com zero | P11, P12, P38 |
| **E4B · DQX Studio** | pré-requisitos confirmados (G8); `registro_studio.py executar` SUCCESS com nota; reprovados = quarentena da barreira | P11, P12 |
| **E4 · Plano de ação e triagem** | cada regra com reprovação tem dono, ação e critério de pronto; `triagem_regras` e as visões de triagem criadas; rito semanal combinado com o dono | 05 · plano de ação, P41 |
| **E5 · Governança e semântica** | 100% das colunas descritas e com tags; `dado_pessoal` marcado; ontologia sem identificadores e com membro explícito para chave órfã (L87); metric views com início e fechamento no total (L86); **modelo de entidade e relacionamento de cada base** (`modelo_dados.py conferir` sem falha: chave única nos dados, toda FK no modelo, linhagem de entrada); **Wiki em todo ativo**, com chave, relacionamentos e linhagem | P13 a P19, P42 |
| **E6 · Consumo** | marca da empresa procurada em `docs/marca/` antes de qualquer painel, e cores tiradas de `marca.json` (paleta de séries validada); Genie com perguntas de avaliação e gabarito em SQL, acerto igual ou acima da meta (G7); painéis com 0 erros em `governanca/paineis.py checar`, `api` e `conferir` (cada dataset com dado, a consulta de cada widget compilando); painel e BI batendo indicador a indicador; dimensões do BI com chave única; se houver painel em texto livre (opcional), `painel_html.py checar` e `conferir` sem erro, e o dado real só em `specs/.local/paineis/`; se houver relatório migrado (opcional), parecer do `migrar.py homologar` HOMOLOGADO ou, com o aceite do dono, HOMOLOGADO COM RESSALVAS | P21 a P26, P46, L97, L101, L126 |
| **E7 · Operação** | matriz de resiliência preenchida; tags obrigatórias decididas pelo dono em `tags_obrigatorias.yml` e `tags_obrigatorias.py checar` sem falha; custo com tag de projeto e time; conformidade rodando com histórico; **unicidade das chaves testada todo dia** (job da sonda, tarefa `chaves`), com falha se uma PK do Unity Catalog repetir; CHANGELOG com as conferências; `docs/validar_docs.py` sem falha | P28 a P37, P42, P44, L100 |
| **E8 · Sustentação** (antes de ligar as agendas, T7.4) | execuções por job, tarefa e pipeline batem com as tabelas de sistema; linha de base com mínimo de execuções ou metas marcadas como provisórias; SLA com hora meta e consumidor; alerta pausado com até 4 disparos por dia; manual com runbook por tarefa | P28, P40 |
| **E9 · Antes × depois** (fechamento) | `ANTES_DEPOIS.md` gerado e `antes_depois.py checar` sem falha: cada dimensão (base e camadas, chaves, relações, descrição, dado pessoal, qualidade, semântica, consumo, operação) com o antes e o depois medidos e a fonte citada, ou "não medido" com o motivo; a qualidade só conta como medida com a prova de execução (`qualidade_conferencia.json`, com toda regra do YAML na última execução), nunca só com as regras configuradas (L145); o slide de antes × depois das apresentações (P48) usa só esses números; a apresentação feita dos números do painel passa no `apresentacao.py conferir` | P49, P48 |

## 7 · Pontos de aprovação humana (gates)

| Gate | Antes de |
|---|---|
| **G0** | começar: quais bases entram, o papel de cada uma e o desenho de fatos e dimensões (§ 10); se já existe modelo a partir da base, avaliar, gerar novo e comparar, ou seguir do zero (§ 14, D-007) |
| **G1** | definir catálogo, schemas e pasta do código novo |
| **G2** | escolher a trilha do DQX (A ou B) |
| **G3** | aceitar a ficha e o perfil pronto |
| **G4** | aceitar o mapeamento e a lista de regras de erro e aviso |
| **G5** | criar o primeiro objeto no Databricks (schema, tabela, função, pipeline) |
| **G6** | qualquer `databricks bundle deploy`, `bundle run` ou execução de job |
| **G7** | criar ou abrir espaço Genie (e decidir máscara para dado pessoal real) |
| **G8** | instalar app, criar service principal ou projeto Lakebase (trilha B) |
| **G9** | ligar agendas ou fazer commit e push |
| **G10** | fixar as tags obrigatórias de computação e de tabela e os perfis de custo (P44), antes do primeiro deploy |
| **G11** | escolher os módulos que entram (§ 15), depois do assessment por módulo; a escolha fica em DECISOES.md |

## 8 · Regra de escolha da trilha do DQX (G2)

O detector (T0.2) aplica esta regra e a dos outros blocos (P43). A decisão continua sua: registre em D-002 o caminho que
ele escolheu, ou o motivo para escolher outro.

- **Trilha B:** só se você puder conceder ao service principal do app `USE CATALOG` e `CREATE SCHEMA` no catálogo
  (dono ou `MANAGE`), e houver vaga de app, Lakebase e service principal.
- **Trilha A:** em qualquer outro caso.
- **Em comum:** as regras têm os mesmos nomes da barreira nas duas, e a migração de A para B pode vir depois.

## 9 · Riscos conhecidos

| Risco | Lição |
|---|---|
| cota esgotada no meio da tarefa | L01 |
| recriar view apaga tags e Wiki | L31 |
| mudar regra de cálculo sem paridade | L56 |
| deploy de bundle ignora arquivos do `.gitignore` | L74 |
| regra em zero confundida com falta de dado | L84 |
| soma de início ou fechamento por grupo | L86 |
| filtro de nulo esconde chave órfã na Genie | L87 |
| `is_in_list` do DQX lê valores de texto como colunas | L88 |
| PK com RELY que fica falsa depois de uma carga (número errado, sem erro) | L100 |
| dimensão do BI com chave repetida (a relação quebra na primeira atualização) | L101 |
| paleta escolhida no olho, ilegível para daltônicos | L97 |
| contagens e referências da documentação que envelhecem | L99 |
| regra nova julgando o dado antigo (salto sem explicação no painel) | P41, L95 |
| tabela fora da carga diária marcada com `atualizacao=diaria` | L96 |
| o agente pega a base errada, ou só uma de várias | G0, R9 |
| o framework reconstrói um modelo que já existe, e a empresa fica com dois números para a mesma pergunta | § 14, D-007, P45 |
| dimensão de outra fonte (calendário, tabela de referência) fora da linhagem da base parece não existir | § 14, L123 |
| nome real de base de trabalho no repositório público | R10, § 11 |
| base de origem com layout ruim (arquivos pequenos, sem clustering) deixa a carga lenta | § 12 |
| recomendação de layout que a otimização preditiva já cumpre | § 12 |
| backfill fora de ordem muda o início de uma versão (SCD2) e deixa fotos antigas com a chave que saiu da dimensão | L120 (C19) |

## 10 · Bases de origem e desenho de fatos e dimensões (G0)

O framework vale para uma base ou para várias. Antes de qualquer tarefa, o agente pergunta e espera a resposta. Ele
nunca escolhe a base sozinho, nem pela que parece maior ou mais completa no catálogo (R9).

**Pergunte:**
1. Quais bases entram no processo? Para cada uma: o que ela registra, de onde vem, com que frequência e quem é o dono.
2. Qual é o papel de cada base: fonte de **fato** (um processo que gera eventos ou fotos), fonte de **dimensão**
   (cadastro: cliente, apólice, produto) ou as duas?
3. Qual desenho vale?

| Desenho | Quando | O que muda no modelo |
|---|---|---|
| **1 · Uma base** | uma base traz o processo e os cadastros juntos (o pos_venda: os eventos de pendência trazem cliente, apólice e produto) | fatos e dimensões saem da mesma base; é o caminho do guia 06 |
| **2 · Várias bases, um modelo integrado** | várias bases descrevem o mesmo processo ou se completam (ex.: pendências de dois sistemas) | dimensões **conformadas** (uma dimensão para todas as bases), com regra de chave e de prioridade quando duas bases trazem o mesmo cadastro; o fato junta as bases com a origem numa coluna |
| **3 · Dimensões compartilhadas, fatos por base** | cada base é um processo diferente (pendências, baixas, endossos), e os cadastros vêm de uma ou mais bases | um fato por base, no grão dela; as dimensões são conformadas entre os fatos, e as perguntas que cruzam processos passam pelas dimensões em comum (matriz de barramento de Kimball) |

**Registre em `ORIGENS.md` (só com apelidos):**
- a lista das bases, com o papel, o grão, a chave natural, a frequência e o dono;
- o desenho escolhido, com o motivo (D-000);
- a matriz de barramento: uma linha por fato, uma coluna por dimensão, X onde o fato usa a dimensão;
- para cada dimensão conformada, de que base ela vem, a chave e a regra quando duas bases discordam.

**Muitas bases com o mesmo formato:** se a bronze e a silver de dezenas de bases seguem o mesmo padrão, um framework
dirigido por metadados (o `sdp-meta` da databrickslabs: cadastro de cada base em YAML, regras de qualidade, quarentena e
CDC automático) evita um pipeline escrito por base. Ele não cobre a gold e não tem suporte formal da Databricks (projeto
Labs, sem SLA); com uma ou duas bases, o caminho do guia 06 é mais simples. Registre a escolha em D-000.

**Pronto quando:** você aprovou a lista, o desenho e a matriz (G0). Mudar o desenho depois é decisão nova (D-0xx), com
o que precisa ser refeito.

## 11 · Nome genérico no Git

O repositório é público, e o framework roda em bases de trabalho. O nome real de uma base (catálogo, schema, tabela,
sistema) nunca entra no Git (R10).

- **Apelido:** cada base ganha um apelido genérico que não revela a empresa nem o sistema: `origem_a`, `origem_b`… O
  conjunto ganha um também, usado na pasta `specs/<apelido>/`.
- **Mapa local:** o nome real fica só em `specs/.local/origens.yml`, que está no `.gitignore`:

  ```yaml
  origem_a:
    tabela: <catalogo_real>.<schema_real>.<tabela_real>
    outros_nomes: [<catalogo_real>.<schema_real>, <nome_do_sistema>]   # opcional
  ```
- **No código:** o nome real entra em tempo de execução, por variável do bundle (`--var` ou
  `.databricks/bundle/<target>/variable-overrides.json`, também fora do Git). Nunca no `databricks.yml` versionado.
- **Nos relatórios:** as ferramentas que escrevem em `specs/<apelido>/` (o detector de cenário, a análise física)
  passam por `python3 governanca/apelidos.py aplicar specs/<apelido>/`, que troca o nome real pelo apelido.
- **Trava:** `python3 governanca/apelidos.py verificar` procura cada nome real do mapa em todos os arquivos do Git e
  falha se achar. Ele roda no `noturno.py checar`, antes de cada envio.
- **Destino também:** se o catálogo ou os schemas de destino revelarem a empresa, eles ganham apelido do mesmo jeito.

## 12 · Análise física das origens

As bases de origem vêm de outros times e podem ter layout ruim para leitura: arquivos pequenos, nenhuma organização
física, estatística nas colunas erradas. Isso deixa a bronze e a carga lentas. A análise é só leitura (R1). As
recomendações vão para o dono da base. Nas tabelas que o framework cria, elas entram no gerador.

```bash
python3 governanca/analisar_origens.py analisar <catalogo.schema.tabela>... --saida specs/<apelido>
python3 governanca/apelidos.py aplicar specs/<apelido>/
```

| Código | Quando aparece | O que fazer |
|---|---|---|
| CLUSTER | tabela de 1 GB ou mais sem liquid clustering | `CLUSTER BY AUTO` (com a otimização preditiva) ou `CLUSTER BY` nas colunas de filtro, em geral a data e a chave |
| PARTICAO | partição numa tabela abaixo de 1 TB | trocar a partição por liquid clustering |
| ARQUIVOS | média abaixo de 32 MB por arquivo numa tabela de 64 MB ou mais | `OPTIMIZE` ou auto compaction |
| SKIPPING | coluna de data ou de chave depois da 32ª, sem estatística | medir o uso com `tuning/tuning.py` (T0.6) e pedir `delta.dataSkippingStatsColumns` com a lista conservadora, salvo quando a otimização preditiva já escolhe as colunas |
| BROADCAST | dimensão de até 10 MB (automático) ou até 200 MB (com hint) | no join com a fato, `/*+ BROADCAST(dim) */`; acima disso, clustering na chave do join |
| OTIMIZACAO | tabela de 64 MB ou mais sem operação da otimização preditiva em 30 dias | conferir se ela está ligada no schema |

**Tabela com mais de 32 colunas (P47, T0.6).** O SKIPPING acima olha o nome e o tipo da coluna. O `tuning/tuning.py`
mede o uso de fato: em quantas consultas cada coluna fora da janela aparece em filtro, junção e agrupamento, e a poda
dessas consultas. O SQL roda dentro do Databricks e devolve só agregados (R11).

```bash
python3 tuning/tuning.py inventario --base <apelido>             # só API (N0)
python3 tuning/tuning.py uso --base <apelido> --executar         # warehouse: peça ao dono (gasta cota)
python3 tuning/tuning.py recomendar --base <apelido>
```

A lista de estatística sugerida é conservadora: o que já tinha estatística, mais as colunas usadas fora da janela, mais
as chaves de clustering (L127). Depois do ajuste do dono, `uso` de novo e `comparar`.

**Pronto quando:** `ANALISE_ORIGENS.md` está gravado com apelidos. Cada recomendação de base de origem virou um pedido
ao dono, em `DECISOES.md` § Plano de ação. As das tabelas novas entram na T3.x. Numa origem com mais de 32 colunas,
`TUNING.md` está gravado com o uso medido, ou com o motivo de não medir.

## 13 · Descoberta guiada pelos dados e ótica financeira

O framework não presume o grão nem a chave de uma base: ele lê os dados e propõe, com a evidência ao lado. O que os
dados não decidem sozinhos vira pergunta para o dono, e o agente espera a resposta (G3).

```bash
python3 governanca/descobrir_base.py descobrir <catalogo.schema.tabela>... --saida specs/<apelido> [--sem-faixas]
```

**O que ele propõe, por base:**
- **Grão e chave.**
  - Testa colunas e combinações candidatas (ids, documentos, datas, tipo do evento) com contagem exata de distintos.
  - A menor combinação única vira a chave proposta, e o grão sai dela ("uma linha por pendência em cada dia").
  - Se nenhuma for única, ele mostra quantas linhas repetem em cada combinação: é duplicata ou é evento legítimo, e
    isso o dono decide.
- **Ótica financeira** (a base é financeira):
  - colunas monetárias, com tipo, sinal, zeros e centavos quebrados;
  - `DOUBLE` usado para dinheiro, que pede `DECIMAL`;
  - coluna de moeda, ou moeda implícita;
  - **saldo** (posição, semiaditivo: não se soma entre datas) ou **fluxo** (aditivo);
  - identidades entre valores (total = parcela + multa + juros), com a fração de linhas em que valem;
  - datas incoerentes, como emissão depois do vencimento ou data no futuro.
- **Domínios** das colunas de baixa cardinalidade, que alimentam as regras de qualidade (T2.3).
- **Como a base foi criada (metadados e linhagem).** O script lê, por tabela:
  - a descrição da tabela e das colunas, as tags e as chaves declaradas no Unity Catalog;
  - a definição, se for view;
  - quem escreve e quem lê (`system.access.table_lineage`);
  - de que coluna de origem veio cada coluna (`system.access.column_lineage`).

  É o que ajuda a modelar: as colunas derivadas mostram as regras de quem criou a origem, as descrições viram as
  descrições das colunas novas (P13), e os consumidores mostram quem será afetado.
- **Relações entre as bases da mesma rodada.**
  - Candidatas: a FK declarada, ou a coluna com o nome da chave de outra base.
  - Cada relação é testada por SQL, pela tupla inteira quando a FK é composta: valores, **órfãos** e o máximo de linhas
    pelo mesmo valor em cada lado, que dá a **cardinalidade** exata (1:1, N:1, 1:N ou N:N). A média de linhas por valor
    só informa: 101 pagamentos de 100 clientes é N:1. Sem nenhum valor comparável (a chave vem vazia na origem), a
    cardinalidade fica **indeterminada** e vira pergunta na G3, com a contagem das linhas sem chave (N39).
  - Elas alimentam a matriz de barramento (`ORIGENS.md`), os joins da silver e da gold e o membro "não identificado"
    para chave órfã (L87).
- **Perguntas para o dono:** a chave representa o negócio? Os negativos são estorno? A moeda é o real? O saldo não se
  soma entre datas?

**Interação:** o agente mostra a proposta e as perguntas e para (G3). As respostas vão para a FICHA e para DECISOES. Se
os dados contradizem uma resposta, como uma chave que o dono disse ser única e que repete, ele pergunta de novo,
mostrando a contagem.

**Motor da análise (D-005).** Cada um faz o que faz melhor, e o que estiver disponível decide a combinação:

| Pergunta | Quem responde | Por quê |
|---|---|---|
| contagens, unicidade, chave, somas, identidades, órfãos, cardinalidade | **o script, por SQL** | determinístico e reproduzível: é a fonte da verdade |
| descrição, tags, chaves declaradas, quem escreve e quem lê, origem das colunas | **o script, pelo Unity Catalog e pelas tabelas de sistema** | é o que a plataforma registra |
| exploração que pede olhar o dado de perto (por que há negativos, que combinações de status aparecem) | **a Genie, dentro do Databricks** | o dado não sai do Databricks (R11) |
| juntar tudo e propor grão, chave, fatos, dimensões e joins; escrever as perguntas | **a LLM do agente** | lê agregados, metadados e as respostas já conferidas |

| Disponível | Motor (registre em D-005) |
|---|---|
| Genie ligada no detector (T0.2), com cota, tokens e o espaço aprovado (G7) | **híbrido**: script, Genie e LLM do agente |
| sem Genie, ou sem cota ou tokens para ela | **script e LLM do agente** (o padrão) |
| política da empresa sem IA sobre os dados | **só o script**: o dono lê o `DESCOBERTA.md` |

**Confiança (o que conta mais que a velocidade):**
1. **Número só entra com selo [SQL] ou [Genie conferida].** O relatório marca cada achado: [SQL], [UC], [linhagem],
   [hipótese] e [Genie conferida].
2. **A resposta da Genie é conferida.**
   - O SQL que ela gerou é rodado de novo e comparado com o resultado inteiro, como na avaliação da Genie (P24).
   - Só o agregado entra no relatório.
   - Se não bater, a resposta é descartada e vira pergunta.
   - Automático desde 12/12 (N28): `descobrir_base.py descobrir ... --genie <espaco_id>`, no espaço `descoberta` do
     `governanca/genie.py`, que lê a bronze e o cadastro e fica fora do grupo de leitores da Genie (C29, opção A).
3. **Hipótese não vira modelo.** O que sai de nome ou de descrição é marcado e vai ao dono; nunca vira regra, chave ou
   relação sem confirmação.
4. **Divergência para o trabalho.** O agente para e pergunta, mostrando as duas evidências, quando:
   - o Unity Catalog declara uma chave e os dados apontam outra;
   - a Genie diz uma coisa e o SQL, outra;
   - a linhagem contradiz o que o dono disse.

**Segurança:** o script só devolve agregados e metadados.
- Coluna com tag `dado_pessoal`, ou com nome de dado pessoal, não tem domínio nem faixa no relatório.
- Com `--sem-faixas`, nem mínimo e máximo saem.
- O relatório passa pelos apelidos (§ 11).

## 14 · Linhagem da base e o que já existe (G0, D-007)

Quando você aponta uma base, o agente não presume terreno vazio. Antes do desenho, ele segue a linhagem da base para
baixo e mostra o que a empresa já construiu a partir dela. Reconstruir sem olhar deixa dois modelos, dois custos e duas
respostas para a mesma pergunta.

```bash
python3 governanca/linhagem_base.py verificar <catalogo.schema.tabela>... --saida specs/<apelido>
```

**O que ele mostra.** Só usa a API do Unity Catalog e a da Genie: sem warehouse e sem linha de dado, então serve no N0
e com a cota esgotada.
- os ativos a jusante, nível a nível (até 6), sem repetir nó: tabelas, views, metric views, jobs, pipelines,
  notebooks, painéis e apps;
- o papel de cada tabela: fato, dimensão ou ponte, com selo [UC] quando vem das chaves declaradas e [hipótese] quando
  vem só do nome (`fact_`, `dim_`, `bridge_`);
- os espaços Genie que usam algum desses ativos, com o número de perguntas de avaliação e de exemplos de SQL;
- as 3 opções, quando há fato ou dimensão.

**Se já existe modelo, você escolhe (D-007).** O agente para e espera (G0).

| Opção | O que faz | Custo | Comando |
|---|---|---|---|
| **A · Avaliar o que existe** | compara cada fato, dimensão e ponte com as práticas do framework e lista o que melhorar; não constrói nada | só API | `linhagem_base.py avaliar --saida specs/<apelido> [--schema <cat.schema>]` |
| **B · Gerar tudo novo e comparar** | o framework constrói o modelo dele em schemas próprios (E1 a E6) e compara com o existente: estrutura, chaves, totais, métricas e Genie | o caminho do spec, mais a paridade no warehouse | depois do E3, e de novo no E6: `linhagem_base.py comparar --saida specs/<apelido> --novo <cat.schema> --existente <cat.schema> --executar` |
| **C · Seguir do zero** | constrói sem comparar; registre em D-007 por que o existente não serve de régua | o caminho do spec | segue o spec |

**O assessment (A)** confere, por ativo, com a prática ao lado:
- descrição da tabela e das colunas (P13);
- PK declarada (P05) e com RELY (P08);
- as tags obrigatórias de tabela, lidas de `tags_obrigatorias.yml` (P14, P44);
- coluna com nome de dado pessoal marcada (P15; hipótese pelo nome);
- certificação (P35) e processo agendado que produz o ativo (P02);
- no fato, as FKs para as dimensões (P08) e uma metric view a jusante (P18); na ponte, as FKs;
- na dimensão, a história das mudanças (P06, P07): coluna técnica de versão (`vigente_de`, `__START_AT`,
  `is_current`) ou dimensão irmã `_versao` (tipo 7). A vigência de negócio, como o início de vigência da apólice, não
  conta.

O que metadado não mostra vira pergunta ao dono, nunca falha:
- barreira de qualidade (P09) e monitoramento contínuo (P11);
- regras com vigência (P41) e regras de cálculo testadas (P20);
- Genie por público, com avaliação (P21);
- linha de base e SLA (P40);
- unicidade das chaves testada todo dia (P42).

**A comparação (B)** pareia existente e novo pelo papel e pelas colunas (Jaccard ≥ 0,2) e mostra:
- colunas só de um lado, tipo diferente, PK e FKs (pela API);
- o SQL de paridade de cada par: linhas, chaves distintas e somas das colunas monetárias, só agregados; ele roda no
  warehouse com `--executar`. A fato snapshot (data na chave ou medida de saldo) agrega por dia, porque saldo não se
  soma entre datas (P07); dimensão e ponte seguem com uma linha só. Se o dia da foto não tem o mesmo nome nos dois
  lados, ou há mais de uma data candidata, o par fica **pendente**, sem SQL: você diz as colunas com
  `--dia <coluna do existente>:<coluna do novo>`;
- com `--existente`, o schema inteiro entra: dimensões de outra fonte (calendário, tabelas de referência) não estão na
  linhagem de uma base só e ficam marcadas como fora dela (L123);
- na Genie, as perguntas de avaliação do espaço existente são a régua comum: rode as mesmas no espaço novo
  (`governanca/genie.py avaliar`) e compare o acerto. Sem perguntas no existente, escreva-as com o dono antes (P21,
  P24).

Diferença não é erro por si: você decide, par a par, qual lado está certo, e registra em D-007.

**Nome genérico (R10).** A base precisa estar em `specs/.local/origens.yml`. Os ativos achados ganham apelido
(`<apelido>_fato_1`, `<apelido>_genie_1`) num mapa local próprio, `specs/.local/ativos_<apelido>.yml`, que o
`apelidos.py verificar` também lê. Só o domínio sintético deste projeto usa `--ensaio`, que mantém os nomes.

**Limites.**
- A linhagem só mostra o que o Unity Catalog registrou. Não aparecem a cópia feita por fora do Databricks nem o ativo
  que ninguém leu nem escreveu no período que ele guarda.
- Papel pelo nome é hipótese. Uma tabela sem prefixo e sem FK fica como "tabela": pergunte.
- A API de linhagem limita as chamadas (L110). O script usa 3 em paralelo e espera quando ela recusa.

**Prova no pos_venda (02/12/2026, [`specs/ensaio_pos_venda_linhagem/`](../ensaio_pos_venda_linhagem/LINHAGEM.md)).**
- `verificar` a partir de `pos_venda.bronze.pagamentos_pendentes_eventos`, em 51 s: 66 ativos a jusante (2 fatos, 7
  dimensões, 1 ponte, 4 metric views, 39 views e 13 outras tabelas), 3 espaços Genie, 6 jobs, 7 notebooks, 2 painéis
  e 1 pipeline.
- `avaliar`: 10 ativos, 88 de 92 checagens atendem. Faltam a FK da ponte `bridge_apolice_cobertura` (P08) e o
  histórico de 3 dimensões (P06), que é hipótese.
- `comparar` com a gold da primeira versão (`gold_sql`, no papel de "novo"): 14 pares; 3 existentes sem par (as 2
  dimensões de versão e `fact_baixa`, que a primeira versão não tem) e 0 novos sem par; a fato com 73% das colunas em
  comum, e as 17 FKs só no existente. A paridade dos números espera a cota (`--executar`). Regerada em 04/12 (N41),
  a fato fica pendente: o dia da foto (`data_referencia_sk`) só existe no existente, e o novo precisa dizer o seu.

**Pronto quando:** `LINHAGEM.md` está gravado e, se há modelo, você escolheu A, B ou C em D-007, com o
`ASSESSMENT.md` (A) ou a comparação marcada para o E3 e o E6 (B).

## 15 · Módulos: aplicar um, alguns ou todos depois do assessment (P50)

O spec se divide em 13 módulos, num catálogo só: [`modulos.yml`](modulos.yml). Cada tarefa do
[modelo](modelos/TAREFAS.md) pertence a um módulo, e `governanca/modulos.py checar` confere isso no CI (toda tarefa em
um módulo só, dependências que existem e sem ciclo, práticas que existem).

| Módulo | Tarefas | Requer |
|---|---|---|
| `nucleo` (sempre) | T0.0 a T0.3, T1.1 a T1.3 | — |
| `layout` | T0.5, T0.6 | núcleo |
| `regras` | T2.3, T4.8, T4.9 | núcleo |
| `medalhao` | T2.1, T2.2, T3.1 a T3.7 | núcleo, regras |
| `qualidade` | T0.4, trilha A (T4A) ou B (T4B) | regras |
| `governanca` | T5.1, T5.2 | núcleo e tabelas |
| `modelo_dados` | T5.5, T7.5 | núcleo e tabelas |
| `semantica` | T5.3, T5.4, T5.6 | governança, modelo de dados |
| `genie` | T6.1, T6.2 | semântica |
| `paineis` | T6.0, T6.3 | núcleo e tabelas |
| `operacao` | T7.1 a T7.3 | núcleo e tabelas |
| `sustentacao` | T8.1 a T8.4, T7.4 | núcleo e carga |
| `antes_depois` (sempre) | T9.1, T9.2 | núcleo |

`tabelas` (camada de consumo com chave) e `carga` (job que atualiza o dado) vêm do medalhão **ou** de um modelo que já
existe a partir da base (§ 14). Por isso dá para aplicar só a governança ou só a sustentação sobre o que já existe, sem
refazer o medalhão.

**Assessment por módulo (`avaliar`).** Sem rede e sem cota: lê o que o núcleo gravou (descoberta, linhagem, assessment
do existente, cenário) e o progresso de `TAREFAS.md`. Cada módulo recebe um estado, com a evidência:

| Estado | Quando | O que fazer |
|---|---|---|
| `feito` | as tarefas do módulo estão `[x]` (na qualidade, basta uma trilha inteira) | nada |
| `em_andamento` | parte das tarefas `[x]` | terminar as que faltam, listadas |
| `existente` | o modelo que já existe atende às checagens do módulo | reaproveitar |
| `existente_parcial` | existe, com falta listada | aplicar só o que falta |
| `aplicar` | a evidência pede (defeito, coluna sem descrição, sem chave, sem camada de consumo) | aplicar |
| `opcional` | nada na evidência pede | escolha do dono |
| `nao_avaliado` | falta a evidência | gravar a evidência que o detalhe aponta e avaliar de novo |

**Plano (`planejar`, G11).** O dono escolhe `--modulos a,b`, `--recomendados` (os de estado `aplicar`,
`existente_parcial` e `em_andamento`) ou `--todos`. O plano junta o núcleo e o antes × depois, puxa as dependências (um
módulo `feito` ou `existente` satisfaz a dependência sem entrar no plano) e ordena pela ordem das tarefas. Grava
`PLANO.md` e `plano.json`, com o motivo de cada módulo (escolhido, obrigatório ou dependência de outro) e o que ficou de
fora. Com `--gravar-tarefas`, o `TAREFAS.md` fica só com as tarefas do plano e guarda o progresso; tirar uma tarefa já
`[x]` só com `--sobrescrever`.

**Efeito no fechamento.** O antes × depois (E9) lê o `plano.json`: a dimensão de um módulo deixado de fora aparece como
"fora do plano", e não como falta nem como ganho.

**O que não muda.** O G0 e o G3 continuam no núcleo; cada tarefa mantém a verificação e o gate; regras de erro vêm antes
da barreira; agendas só depois da sustentação (R7). O assessment recomenda, e quem escolhe é o dono.

**Prova (06/12/2026).**
- Piloto C08 hoje ([`MODULOS.md`](../piloto_credito/MODULOS.md)): 11 módulos feitos; qualidade em andamento (falta a
  T4A.1, que o piloto não rodou por decisão registrada) e sustentação em andamento (falta a T7.4, que fecha com a primeira
  manhã).
- Piloto como estava depois do núcleo (`avaliar --so-nucleo`, [`MODULOS_NUCLEO.md`](../piloto_credito/MODULOS_NUCLEO.md)):
  regras, medalhão, qualidade, governança (0 de 34 colunas descritas, 3 com dado pessoal), modelo de dados (0 de 4 bases
  com chave declarada), semântica, operação e sustentação para aplicar; Genie e painéis opcionais (o dono os quis).
- Modelo que já existe (ensaio do pós-venda, [`MODULOS.md`](../ensaio_pos_venda_linhagem/MODULOS.md) e
  [`PLANO.md`](../ensaio_pos_venda_linhagem/PLANO.md)): governança atendida (40 de 40 checagens), medalhão e modelo de
  dados parciais; só Genie e sustentação, o plano traz modelo de dados e semântica e **não** refaz o medalhão, porque a
  carga e as tabelas vêm do que existe.
- Segunda base, de ponta a ponta ([`specs/piloto_sinistros/`](../piloto_sinistros/README.md)): base fictícia de
  sinistros; só regras e qualidade (G11). O plano ficou núcleo → regras → qualidade → antes × depois; 12 regras no
  G4, catálogo com vigência e o DQX num job próprio, sem medalhão e sem agenda. 8 dos 10 defeitos plantados medidos com
  o número exato; o antes × depois mede a Qualidade e marca as outras 8 dimensões como "fora do plano".
- `modulos.py testar`: 21 de 21, sem rede.

**Sem medalhão.** A trilha A do DQX roda direto sobre a base bruta, num job só dela (T4A.5 adaptada), e a
`v_falhas_regras` lê só o DQX: sem barreira, a regra de erro manda a linha para a quarentena do DQX, mas não a tira de
nenhuma camada. O modelo é `dominios/piloto_sinistros/gerar_qualidade.py`.

**Limites.** O estado vem de arquivos: um módulo feito à mão, sem `[x]` nem evidência, aparece como `aplicar`. O
assessment do existente cobre as práticas P05 a P08, P13 a P16 e P42; para regras, Genie e painéis existentes ele só
diz que existem, e a qualidade deles se mede nas tarefas do módulo (gabarito da Genie, três portões dos painéis).

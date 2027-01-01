# Framework · práticas aplicadas no pos_venda, de onde vieram e por quê

> Documento incremental. Última atualização: **27/12/2026**. Cada prática tem um código (`P##`) que não muda.
> Fontes conferidas em 22 e 23/11/2026 (todos os links responderam).

Este framework reúne as **55 práticas** aplicadas no domínio pós-venda de seguro de vida (fases 0 a 40 da
[trilha](01_TRILHA_DE_APRENDIZAGEM.md)), cada uma com:

- **Origem:** de onde veio. Pode ser documentação oficial, acelerador da Databricks, Databricks Labs, Microsoft,
  legislação ou uma lição do próprio projeto (`L##`).
- **Como aplicamos:** o que foi feito e onde está no repositório.
- **Por quê:** o problema que a prática resolve.
- **Reaplique quando:** o sinal, num case parecido, de que a prática vale.
- **Prova:** o número ou a checagem que mostra que funcionou e, no fim, o que ficou **Não verificado**. O
  [quadro testado × falta testar](09_TESTADO_E_PENDENTE.md) junta as pendências de todas as práticas.

Os outros documentos complementam este:

| Documento | O que dá |
|---|---|
| [Playbook](02_PLAYBOOK.md) | o **passo a passo**: perfil da base, módulos M1 a M13 com critério de saída, matriz de resiliência, roteiro de reconstrução |
| [Lições aprendidas](03_LICOES_APRENDIDAS.md) | as **armadilhas**, com o código `L##` |
| Este framework | o **porquê de cada escolha** e a fonte de cada uma |
| [Skills e ganhos](05_SKILLS_E_GANHOS.md) | a **linhagem**: que skill foi consultada em cada prática e o ganho medido |
| [Guia para outra base](06_GUIA_BASE_BRUTA.md) | o **caminho para reaplicar** numa base bruta, com um agente de código e as duas trilhas do DQX |
| [Manual de sustentação](07_SUSTENTACAO.md) | o **dia a dia em produção**: o que roda, SLAs, onde olhar, rotina, runbooks, reprocessamento, deploy, RACI e indicadores |

```
 Fundação ─► Dados ─► Qualidade ─► Governança ─► Semântica ─► Consumo ─► Avaliação
 (P01–P03)  (P04–P08) (P09–P12)    (P13–P16)     (P17–P20)    (P21–P23)  (P24–P27)
                                Operação contínua (P28–P29)
                    Custo e uso · FinOps (P30–P34), sobre o workspace inteiro
              Conformidade e observabilidade (P35–P37), sobre o workspace inteiro
         Reaplicação em outra base (P38–P39): DQX em duas trilhas e guia para agente
       Sustentação em produção (P40): tempo de execução, linha de base, desvio, SLA e volume
    Cenário por nível de acesso (P43): só código, plataforma ou apps, escolhido por um detector
      Painéis em três portões (P46): estrutura e boas práticas, publicação, dado e consulta
   Tuning das tabelas largas (P47): coluna fora da janela de estatística, com o uso medido
     Entrega por público (P48): manual e playbook do cliente e uma apresentação por público
       Antes × depois (P49): o ganho de cada base, medido só com as evidências das etapas
     Módulos (P50): um, alguns ou todos, escolhidos depois de um assessment por módulo
  Score de qualidade (P51): dimensões, severidade P0 a P3, veto da regra crítica e cobertura
  Mesmo KPI, mesmo número (P52): ficha do KPI e paridade diária entre todo consumidor
  Governança e consumo (P53): 8 pilares num módulo só, com a maturidade medida pelas evidências gravadas
  Um só próximo passo (P54): a fábrica lê as evidências da base e diz o que vem agora, e de quem é a vez
  Histórico de erros (P55): antes de consertar, o que já foi tentado; erro que voltou precisa de trava
```

---

## Como usar num case parecido

1. **Perfil da base.** Responda às perguntas do [Passo 0 do playbook](02_PLAYBOOK.md#passo-0--perfil-da-base): como
   os dados chegam, o que muda no tempo, a natureza das medidas, dado pessoal, quem consome, regulação e onde roda.
2. **Veja o acesso e o que já existe.** O detector de cenário diz se o acesso é só código, plataforma ou apps (P43).
   A linhagem da base mostra o modelo que já existe, e o dono escolhe avaliar, comparar ou recomeçar (P45).
3. **Escolha os módulos e as práticas.** O assessment por módulo diz o que a base precisa, e o plano respeita as
   dependências (P50). O [mapa de gatilhos](#mapa-de-gatilhos) abaixo aponta as práticas que valem para cada resposta
   do perfil.
4. **Construa na ordem das camadas**, usando os módulos do playbook (M1 a M13). Não avance sem o critério de saída do
   módulo. Para governança, completude, métricas, ontologia, painéis e apps, o [guia 10](10_GOVERNANCA_E_CONSUMO.md)
   junta tudo por pilar.
5. **Avalie com réguas de fora** (P24 a P26) e faça a triagem de cada achado antes de mudar qualquer coisa.
6. **Feche a base com números gravados:**
   - o antes × depois (P49);
   - a maturidade de cada pilar (P53);
   - a versão, com os critérios de aceite ([VERSOES](VERSOES.md)).
7. **Registre:** CHANGELOG, trilha, lições e a situação de cada acelerador (P27, P29).

## Mapa de gatilhos

| Se o seu case tem... | Comece por |
|---|---|
| Free Edition ou outro plano com limites | P01, P02 |
| Dados que não podem sair do ambiente, ou falta de dado de teste | P04 |
| Eventos diários com mudança de status | P06, P07 |
| Medida de **posição** (saldo, estoque, carteira) | P07, P19 |
| Medida de **fluxo** (pagamentos, vendas) | P19 (MoM, MTD, YTD) |
| Problemas que tornam o dado inutilizável | P09, P10 |
| Necessidade de histórico de qualidade e evidência para auditoria | P11, P12 |
| Dado pessoal (CPF, nome, contato) | P15, P17 |
| Regra de cálculo com impacto financeiro ou regulatório (multa, juros, faixa) | P20 |
| Perguntas em linguagem natural (Genie) | P13, P18, P21, P24 a P26 |
| Mais de uma ferramenta de BI | P18, P23 |
| Star schema consultado por metric views ou BI | P08 |
| Recriações que apagam metadados | P16 |
| Repositório público | P03 |
| Saber quanto custa cada funcionalidade e de quem é o custo | P30, P31 |
| Time de plataforma e squads dividindo o mesmo workspace | P31, P32 |
| Medir a adoção de Genie e painéis | P33 |
| Revisar custo com uma régua conhecida | P34 |
| Regras de governança que precisam continuar valendo depois da primeira aplicação | P35, P37 |
| Observabilidade herdada (jobs, alertas, visões) que ninguém revisou | P36 |
| Views sobre tabelas de sistema ou sobre schemas de outro time | P37 |
| Sem permissão para conceder privilégio no catálogo a um app, ou sem vaga de app | P38 |
| Sem privilégio elevado no workspace, ou começar tudo em código e subir para app depois | P43, P38 |
| Aplicar o framework a outra base com um agente de código (Copilot, Claude Code, Codex) | P39, P38 |
| Job diário com consumidor em hora marcada, ou "por que a carga demorou hoje?" | P40, P28 |
| Regra de qualidade que muda com o tempo, ou o negócio precisa dizer o que é dado certo e triar as falhas | P41, P09, P20 |
| Tags de custo obrigatórias, centro de custo ou custo serverless sem dono (notebook, app) | P44, P31 |
| Base que outro time já usa, ou proposta de refazer um modelo que já existe | P45, P42 |
| Dados em várias camadas que precisam de chave, relacionamento e histórico claros | P05, P07 |
| Ativos que precisam ser achados e entendidos no Discover (domínio, Pages, Wikis) | P14, P13, P42 |
| Base nova, ou alguém precisa do modelo de dados, das chaves e da linhagem de uma tabela | P42, P05 |
| Públicos diferentes (diretoria e analista) lendo os mesmos números | P22, P23 |
| Painel AI/BI novo ou mudado, view que um painel lê mudou, ou painéis que outro time já publicou | P46, P22 |
| Tabela de origem com mais de 32 colunas, ou consulta lenta que filtra uma coluna do fim da tabela | P47 |
| Produtos de dados entregues a uma área de negócio, ou públicos diferentes (técnico, quem usa, diretoria) lendo o mesmo projeto | P48, P22 |
| Fechar a aplicação numa base e mostrar o ganho a quem decide, ou "o que mudou depois do framework?" | P49, P48 |
| Aplicar só parte do framework (só regras, só governança, só sustentação sobre o que já existe) ou "o que esta base precisa?" | P50, P45, P43 |
| Uma nota de qualidade por dia para a diretoria; regra que não cabe nas 5 dimensões; regra crítica que deve impedir a certificação | P51, P41 |
| O mesmo KPI aparece na Genie, num painel e no Power BI, e alguém pergunta por que os números não batem; KPI sem definição, dono ou versão | P52, P17, P23 |
| "Onde estamos em governança?"; módulo único de governança, completude, métricas, ontologia, painéis e apps; maturidade por pilar | P53, P50, P49 |
| "Qual é o próximo passo nesta base?"; retomar uma base parada; agente conduzindo a aplicação do framework sem pular etapa | P54, P50, P49 |
| Um erro apareceu; o mesmo problema voltou; alguém vai tentar um conserto sem saber se já foi tentado | P55, P29 |
| Escolher um acelerador databricks-solutions para a próxima fase | P27 |
| Projeto longo, com várias pessoas ou agentes mexendo | P29, P03 |

---

## Fundação

### P01 · Conhecer os limites da plataforma antes de desenhar
- **Origem:** [Free Edition limitations](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations)
  (Databricks); lições L01 a L06.
- **Como aplicamos:**
  - Um warehouse 2X-Small, cota diária, até 3 apps, 1 projeto Lakebase, sem modelos Claude no Model Serving.
  - Todo script que usa o warehouse detecta a cota esgotada (`governanca/sql_util.py`, `CotaEsgotada`).
  - O bundle do DQX Studio ganhou um patch para usar o warehouse existente.
- **Por quê:** os limites decidiram quais aceleradores cabem. O Genie Workbench ficou de fora para não gastar a última vaga
  de app. Um script que falha sem explicar quando a cota acaba parece defeito.
- **Reaplique quando:** sempre. Em workspace pago, os limites são outros (cotas, custos, permissões), mas a pergunta é a
  mesma.
- **Prova:** decisões de "não agora" registradas com motivo em `referencias/databricks_solutions/REVISAO_2026-11-22.md`.
  **Não verificado:** a hora em que a cota do Free Edition volta: a documentação não diz, e a meia-noite UTC era suposição nossa (L125).

### P02 · Tudo é código, idempotente, implantado por bundles, com agendas pausadas
- **Origem:** [Declarative Automation Bundles](https://docs.databricks.com/aws/en/dev-tools/bundles/) (Databricks);
  princípios 1 e 3 do playbook; lição L06.
- **Como aplicamos:** bundles `carga_diaria`, `paineis_financeiros` e `dqx_studio/painel`; geradores (`gerar_carga.py`,
  `gerar_ontologia_sql.py`, `gerar_paineis.py`, `gerar_powerbi.py`) seguem o ciclo *gerar → aplicar → conferir*; toda
  agenda nasce `PAUSED` no bundle (variáveis `*_status`). A escolha de um workspace fica no bloco `variables` do target,
  e o `docs/validar_docs.py` reprova bundle com agenda ligada por padrão (L106).
- **Por quê:** rodar de novo não duplica nem quebra; o projeto pode ser reconstruído do zero; uma agenda ligada por engano
  gasta a cota.
- **Reaplique quando:** sempre.
- **Prova:** `databricks bundle validate -t dev` sem erro; o mesmo dia carregado duas vezes não duplica linhas (fase 3).
  As agendas ficaram pausadas até 24/11, quando o dono pediu para ligar: carga às 05:00 com timeout de 33 min (2 × p95,
  P40), Studio às 06:30 e alerta de sustentação às 06:20. Ligar mudando o padrão do bundle fez a documentação prometer
  uma agenda pausada que nascia ligada; desde 28/11, o padrão volta a ser `PAUSED` e a agenda ligada fica no target
  `dev` (L106).
  deploy de 04/12 (v1.1), com o sim do dono: os bundles da conformidade, do medalhão, do DQX como código e do tuning, cada um conferido antes com `bundle validate -o json` (agendas resolvidas iguais às de antes).
  **Não verificado:** no CI, o `bundle validate` só roda com os segredos do Databricks no GitHub (C06).

### P03 · Versionar no Git e varrer antes de publicar
- **Origem:** prática do projeto (L70, L74).
- **Como aplicamos:**
  - Repositório `gustocezar/databricks_estudo`.
  - O `.gitignore` deixa fora só o que se recria: `.venv`, caches, `.databricks/` e esquemas baixados.
  - Antes de cada envio, varremos tokens, e-mails e caminhos locais nos arquivos.
- **Por quê:**
  - Um repositório público é uma publicação.
  - O deploy do bundle segue o `.gitignore`: depois que ele entrou, o deploy apagou dois `.pyc` do workspace.
- **Reaplique quando:** sempre. É pré-requisito para CI/CD (`databricks-dab-examples`).
- **Prova:** nenhum token nos arquivos enviados; o GitHub tem os mesmos arquivos que o commit local. Desde 24/11, o
  CI (`.github/workflows/ci.yml`) repete a varredura, compila os scripts, lê os YAML e confere os links em todo push;
  com os segredos do Databricks, valida todos os bundles do repositório e roda os 42 cenários BDD. Desde 18/12,
  `governanca/workflows.py checar` barra action sem commit fixo, segredo fora do passo que o usa, bundle fora da lista do
  deploy e token em qualquer arquivo do Git.
  **Não verificado:** no CI, a validação dos bundles e os cenários BDD, que só rodam com os segredos do Databricks no GitHub (C06). A varredura, a compilação, os YAML, os testes sem rede e os links rodam em todo push.

---

## Dados

### P04 · Dados sintéticos com defeitos injetados de propósito
- **Origem:** [dbldatagen](https://github.com/databrickslabs/dbldatagen) (Databricks Labs); lição L07.
- **Como aplicamos:**
  - `01_gerar_one_table.py` gera 500.000 parcelas pendentes, com 91 colunas e semente fixa.
  - Com `injetar_defeitos = true`, entram duplicatas, CPF inválido, e-mail e telefone nulos e UF em minúsculas.
- **Por quê:** dá para construir e demonstrar sem dado real. Os defeitos tornam a qualidade visível.
- **Reaplique quando:** o dado real não pode ser usado no ambiente de construção, ou a demonstração precisa de incidentes
  controlados.
- **Prova:** os 5 ciclos da demonstração mostram os incidentes aparecendo, sendo barrados e se recuperando (fases 4 e 6).
  **Não verificado:** nada em aberto no backlog nem na Situação (03/12/2026).
- **Cuidado:** CPF sintético com dígito válido pode coincidir com um documento real, e o e-mail usa domínios reais.

### P05 · Medalhão com star schema e chaves substitutas estáveis
- **Origem:** [Medallion architecture](https://docs.databricks.com/aws/en/lakehouse/medallion) (Databricks); Kimball,
  [Transaction fact table](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/transaction-fact-table/),
  [Type 2](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/type-2/)
  e [Type 7](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/type-7/)
  e [Conformed dimensions](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/conformed-dimension/).
- **Como aplicamos:**
  - Bronze, silver e gold, com duas fatos, 12 dimensões atuais, 2 versionadas e a ponte `bridge_apolice_cobertura`.
  - Chave substituta = `xxhash64(chave de negócio)`; na versão, `xxhash64(chave de negócio, início da vigência)`.
  - Membro `NAO_INFORMADO` nas dimensões.
  - **Duas fatos com as mesmas dimensões:** a snapshot diária (P07) para saldo e a transacional `fact_baixa` (1 linha por
    pendência paga) para o valor recuperado, que é aditivo no tempo. As duas calculam as chaves pela mesma regra: faixa
    pela função `regras.faixa_atraso`, forma e motivo fora do cadastro como FK órfã.
  - **Tipo 7 em apólice e cliente:** `dim_apolice` e `dim_cliente` continuam com o estado atual (SCD1), e
    `dim_apolice_versao` e `dim_cliente_versao` guardam cada versão com a vigência `[vigente_de, vigente_ate)`. A versão
    nasce dos eventos da silver: um retrato por chave e dia, e uma versão nova quando o retrato muda. As fatos gravam as
    duas chaves, a atual (`apolice_sk`) e a da versão vigente no dia (`apolice_versao_sk`).
- **Por quê:** a chave por hash é a mesma a cada execução. A fato histórica continua válida quando a dimensão é reescrita,
  coisa que uma chave sequencial quebraria. Com o tipo 7, a mesma foto responde "pelo status de hoje" e "pelo status
  daquele dia", sem copiar atributo na fato. Com as dimensões conformadas, saldo e recuperação usam os mesmos rótulos:
  antes, a recuperação lia os eventos da silver direto e mostrava a forma, o motivo, a faixa, o produto e o canal crus do
  evento (L111).
- **Reaplique quando:** há dimensões reescritas por carga e uma fato que guarda história; um atributo da dimensão muda no
  tempo e o negócio pergunta pelo valor da época; há um processo de evento (pagamento, sinistro, endosso) ao lado de uma
  posição.
- **Prova:**
  - 17/17 chaves primárias únicas, inclusive os 34 milhões de linhas da fato snapshot (`governanca/aplicar_rely.py verificar`).
  - A versão atual bate com a dimensão atual em todos os atributos: 0 diferença em apólice e em cliente.
  - A fato das baixas soma o mesmo que os eventos BAIXA da silver: 384.241 baixas e R$ 47.321.709,37.
  - As fotos que já existiam ganharam as chaves das versões sem mudar nenhum outro valor (assinatura das 28 colunas
    antigas igual antes e depois).
  - **Backfill fora de ordem (C19, 04/12):** o ensaio num schema temporário reproduziu o caso: o MERGE corrigiu 2 linhas em 8,8 s, e o portão reprovou o caso quebrado. Na fato real, 34.026.469 linhas e 0 incoerentes, em 15,9 s no warehouse. A coerência entrou na carga com o deploy de 04/12, antes dessa medição.
  - **Dentro da carga (05/12):** a carga agendada das 05:00 conferiu 34.026.469 de 34.026.469 linhas, com 0
    incoerentes antes e depois (`carga_diaria/conferir_dia.py ler 2026-12-05`).
  - **Não verificado:** um backfill fora de ordem de verdade na carga agendada (só o ensaio de 04/12). A presença da
    parcela depois de um evento fora de ordem não tem conferência automática: por decisão do dono (C26, 05/12), a
    proteção é o passo do runbook (`docs/07_SUSTENTACAO.md`), que repõe do dia afetado até o último carregado.

### P06 · Carga incremental: bronze só acrescenta, Auto CDC monta a história
- **Origem:** [Lakeflow Declarative Pipelines](https://docs.databricks.com/aws/en/ldp/) e
  [AUTO CDC](https://docs.databricks.com/aws/en/ldp/cdc) (Databricks).
- **Como aplicamos:**
  - O job `pos_venda_carga_diaria` gera eventos `NOVA`, `ATUALIZACAO` e `BAIXA` no bronze, que só acrescenta.
  - A silver mantém `pendencia_hist` em SCD2 (a história) e `pendencia_atual` em SCD1 (o estado atual).
- **Por quê:** guarda a história sem reprocessar tudo. Evento repetido é absorvido, e o dia carregado de novo não duplica.
- **Reaplique quando:** a origem manda eventos ou mudanças de status, e o negócio pergunta tanto "como está" quanto "como
  estava em tal dia".
- **Prova:** dia novo pelo caminho todo, com 16 minutos de execução, 8.559 eventos e 0 divergência na silver e na gold
  (fase 19).
  **Não verificado:** nada em aberto: em 04/12, o dono decidiu não reprocessar 03/12 (C22). No dia que ficou sem carga, o bronze (7.767 eventos) e a foto do dia na fato snapshot (225.918 linhas) já estavam carregados, porque o histórico sintético vai até 09/01/2027. Faltam só os registros de operação daquele dia (a execução da carga, a avaliação do Studio e a sonda), que são do momento e não se refazem.

### P07 · Fato snapshot diária e saldo semiaditivo
- **Origem:** Kimball,
  [Periodic snapshot fact table](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/periodic-snapshot-fact-table/)
  e [Additive, semi-additive, non-additive facts](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/additive-semi-additive-non-additive-fact/);
  liquid clustering em [Delta clustering](https://docs.databricks.com/aws/en/delta/clustering) (Databricks).
- **Como aplicamos:**
  - `fact_pagamento_pendente_snapshot` guarda uma linha por pendência em aberto por dia, com valores recalculados na data
    da foto.
  - A tabela é agrupada por `data_referencia_sk`.
  - Todas as medidas de saldo pegam o último dia do contexto.
- **Por quê:** saldo é uma posição. Somar dias diferentes infla o número, e essa regra atravessa Pages, metric views, Genie,
  painéis e o DAX.
- **Reaplique quando:** a medida é posição (saldo, estoque, carteira, reserva).
- **Prova:** paridade 21/21 entre o painel do Databricks e as medidas DAX, que repetem a regra semiaditiva (foto de
  25/12). Na reconferência de 24/11 (foto de 09/01/2027), deu 20/21: o painel somava o início do mês de cada grupo, e
  grupos novos no meio do mês distorcem essa soma (L86). Corrigido o painel, voltou a 21/21.
  **Não verificado:** nada em aberto no backlog nem na Situação (03/12/2026).

### P08 · Chaves informativas, com `RELY` só nas primárias
- **Origem:** [Constraints](https://docs.databricks.com/aws/en/tables/constraints) e
  [Query optimization with RELY](https://docs.databricks.com/aws/en/sql/user/queries/query-optimization-constraints)
  (Databricks); regra DP-004 do [powerbi-analyzer](https://github.com/databricks-solutions/powerbi-analyzer); lição L72.
- **Como aplicamos:**
  - `governanca/aplicar_rely.py` prova a unicidade das chaves, declara `RELY` nas 17 chaves primárias e recria as
    estrangeiras das duas fatos (17 na snapshot, 13 na das baixas) sem `RELY`.
  - A carga diária já cria as chaves com `RELY`.
- **Por quê:** com `RELY`, o otimizador elimina a junção com uma dimensão que a consulta não usa. A chave estrangeira de
  forma de pagamento tem órfãs de propósito: com `RELY`, o LEFT JOIN poderia virar INNER JOIN e mudar os totais.
- **Reaplique quando:** metric views ou ferramentas de BI consultam um star schema por visões que juntam muitas dimensões.
- **Prova:** saldo por dia na metric view passou de 9 junções para 0, e a fonte do Power BI de 9 para 6, com resultado
  idêntico.
  **Não verificado:** nada em aberto no backlog nem na Situação (03/12/2026).
- **Cuidado:**
  - O Databricks não valida as chaves: prove a unicidade antes de declarar.
  - Não existe `ALTER CONSTRAINT`. A chave é removida e declarada de novo, e o `CASCADE` apaga as chaves estrangeiras.

---

## Qualidade

### P09 · Barreira no pipeline: erro barra, aviso entra com ressalva
- **Origem:** [Expectations](https://docs.databricks.com/aws/en/ldp/expectations) (Databricks); princípio 5 do
  playbook.
- **Como aplicamos:**
  - 10 regras de erro no pipeline. O que não passa vai para `silver.pendencia_evento_quarentena`, com o motivo.
  - Os avisos entram e são contados.
  - As métricas diárias ficam em `gold.dq_qualidade_diaria`, `dq_barrados_por_motivo_dia` e `dq_fato_orfas_diarias`.
- **Por quê:** o que não é barrado no começo **vaza** e aparece depois como chave órfã na fato. Separar erro de aviso
  evita perder dado bom.
- **Reaplique quando:** existe uma lista de problemas que tornam o dado inutilizável (vira regra de erro); o resto vira
  aviso.
- **Prova:** na semana do vazamento, as formas de pagamento novas aparecem como `NAO_CADASTRADA` e como órfãs na fato
  (fase 4).
  **Não verificado:** nada em aberto no backlog nem na Situação (03/12/2026).

### P10 · Incidentes programados para provar a barreira
- **Origem:** prática do projeto (L07, L64).
- **Como aplicamos:** 7 ciclos semanais com roteiro, nesta ordem:
  1. semana limpa;
  2. pico de avisos;
  3. erros barrados;
  4. erros que vazam;
  5. recuperação;
  6. catálogo de erros e avisos: voltam os incidentes e entram os que faltavam para cada regra de origem;
  7. catálogo de vazamentos: cadastro ruim, código novo e chave corrigida depois chegam às dimensões e à fato.

  Os 39 incidentes (I01 a I39) vivem no gerador de eventos (`carga_diaria/gerar_carga.py`) e entram pelo fluxo normal:
  bronze, barreira, silver, dimensões e fato.
- **Por quê:** um dia sem incidente prova que a regra não reprova evento bom, não que ela pega erro.
- **Reaplique quando:** a qualidade precisa ser demonstrada ou homologada.
- **Prova:**
  - roteiro em [dqx_studio/demo/ROTEIRO.md](../dqx_studio/demo/ROTEIRO.md);
  - com as semanas 6 e 7 e o dia 09/01, 138 das 224 regras do DQX Studio (13 tabelas) têm exemplo; antes eram
    cerca de 32;
  - as 86 em zero são todas garantias da arquitetura (L84): chave por hash, chave única, valores recalculados pelas
    funções e o que a barreira já tira.
  - **Não verificado:** nada em aberto no backlog nem na Situação (03/12/2026).

### P11 · Monitoramento contínuo com DQX Studio, em janelas com todas as linhas
- **Origem:** [DQX](https://github.com/databrickslabs/dqx) ([documentação](https://databrickslabs.github.io/dqx/))
  (Databricks Labs).
- **Como aplicamos:**
  - Studio instalado como app, com estado no Lakebase.
  - Registro de Regras com 70 modelos, 12 tabelas monitoradas e 197 checagens aprovadas (lido em 04/12/2026; eram 69
    e 194 em 19/11).
  - Views de janela (`dq.v_*_janela`) e replay das 8 semanas.
  - Agendamento às 06:30, depois da carga; a tarefa `ligar_dqx_studio` liga o app e, se a cota desligou o Lakebase,
    religa o endpoint e reinicia o app (L130).
  - A regra de cálculo foi espelhada no Studio (P20).
- **Por quê:**
  - O dry run usa as primeiras N linhas, e com amostra os incidentes de alguns dias somem.
  - O histórico de execuções serve de evidência para auditoria.
- **Reaplique quando:** é preciso histórico de qualidade, aprovação de regras e linhas reprovadas visíveis para o negócio.
- **Prova:** a janela 19–25/12 deu 44 violações da regra espelhada no bronze (incidente I03) e 0 na silver e na fato.
  A tarefa `ligar_dqx_studio` passa em 11 casos sem rede, com 5 defeitos plantados pegos, em todo push
  (`carga_diaria/ensaios/ligar_dqx_studio.py`, desde 04/12/2026).
  **Não verificado:** a tarefa religando o Lakebase num job real, que espera um dia com o endpoint desligado pela
  cota (L130). O deploy foi feito em 04/12.

### P12 · Painel de qualidade gerado e testado por código
- **Origem:** [AI/BI dashboards](https://docs.databricks.com/aws/en/dashboards/) (Databricks).
- **Como aplicamos:**
  - 6 views `dq.v_painel_*`.
  - `gerar_painel.py` gera o JSON do painel.
  - `aplicar_e_testar.py` roda cada consulta como o AI/BI executa, mais 5 checagens de consistência.
- **Por quê:** o JSON gerado e conferido evita painel quebrado. As checagens pegam regressões que ninguém veria, como uma
  "semana 6" que não existia.
- **Reaplique quando:** há um painel que precisa sobreviver às mudanças do pipeline.
- **Prova:** `aplicar_e_testar.py` com todas as consultas respondendo e as 5 checagens de consistência passando (fase 6).
  **Não verificado:** nada em aberto: o `conferir` do P46 rodou em 04/12 no warehouse, com os 8 datasets com dado e os 24 widgets compilados, 0 erros (C21).

---

## Governança

### P13 · Toda coluna descrita, com auditoria
- **Origem:** [Comments](https://docs.databricks.com/aws/en/comments/) (Databricks); lições L32 e L53.
- **Como aplicamos:**
  - `governanca/descricoes_colunas.py` guarda uma descrição por nome de coluna, com exceções por tabela.
  - `aplicar_descricoes.py` grava as descrições.
  - `auditar_metadados.py` mede a cobertura por schema, em 28 s.
- **Por quê:** a Genie e as pessoas leem as descrições. Campo sem descrição confunde a IA: "CPF inválido" foi lido como
  dado pessoal, mas é uma contagem.
- **Reaplique quando:** sempre que houver IA ou autoatendimento sobre os dados.
- **Prova:** 1.977 de 1.977 colunas principais e 682 de 682 legadas descritas.
  **Não verificado:** nada em aberto no backlog nem na Situação (03/12/2026).

### P14 · Governed tags, domínio, Pages e Wikis
- **Origem:** [Governed tags](https://docs.databricks.com/aws/en/admin/governed-tags/) e
  [Discover](https://docs.databricks.com/aws/en/discover/) (Databricks).
- **Como aplicamos:**
  - `aplicar_semantica.py`, que é idempotente, grava:
    - o domínio Pós-venda, com 3 subdomínios;
    - as tags por camada, tipo e entidade;
    - a certificação;
    - 18 Pages de conceitos de negócio, cada uma com a seção "Como validar";
    - 51 Wikis de tabela.
  - Também grava as tags padrão `domain`, `subject_area` e `data_owner`.
- **Por quê:**
  - Contexto de negócio para pessoas e IA.
  - As Pages com "Como validar" viraram as perguntas de avaliação da Genie.
  - As tags padrão são as que as ferramentas de prontidão reconhecem.
- **Reaplique quando:** o domínio vai ser descoberto por outras pessoas ou avaliado por ferramentas.
- **Prova:** prontidão da ontologia foi de 81,3 para 90,5 só com as tags de domínio e responsável (fase 18).
  **Não verificado:** nada em aberto no backlog nem na Situação (03/12/2026).

### P15 · Dado pessoal marcado por tag (LGPD), sem máscara por decisão
- **Origem:** [Lei 13.709/2018 (LGPD)](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm);
  [Data classification](https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-classification)
  (Databricks); decisão do usuário (fase 17).
- **Como aplicamos:**
  - Na coluna, a tag `dado_pessoal`, com a categoria (identificação, contato, endereço, perfil ou sensível).
  - Na tabela, as tags `contem_dado_pessoal` e `contem_dado_sensivel`.
  - A marcação vale também para os schemas legados.
- **Por quê:**
  - As regras de qualidade (CPF válido, e-mail, CEP) precisam dos valores reais.
  - Marcar é sempre possível; mascarar depende do uso.
  - Quando mais gente tiver acesso, a proteção vem por grants ou por máscara com exceção para quem valida.
- **Reaplique quando:** sempre que houver dado pessoal. Avalie máscara (ABAC) antes de abrir a Genie a mais pessoas.
- **Prova:** 380 colunas principais e 152 legadas marcadas; 0 dado pessoal sem tag nos 13 schemas.
  Em 05/12, o dono escolheu permissões sem máscara para abrir a Genie (C01): `governanca/acesso_genie.py conferir` leu
  as tags das 6 fontes dos espaços pela API (118 colunas, nenhuma com `dado_pessoal` ou `class.*`; o controle
  `gold.dim_cliente.cliente_cpf` aparece com as duas).
  As permissões do grupo `genie_pos_venda_leitores` foram aplicadas e lidas de volta (`CAN_USE` no warehouse e
  `CAN_RUN` nos 2 espaços); no Unity Catalog, o `aplicar` repassa as permissões a cada membro (L133).
  **Não verificado:** com o grupo ainda vazio (o workspace só tem o dono), o repasse no Unity Catalog e uma pessoa do
  grupo usando a Genie sem ler as tabelas da gold; se as funções rodam com os direitos do dono delas.

### P16 · Governança que sobrevive à recriação
- **Origem:** prática do projeto (L31, fase 14).
- **Como aplicamos:**
  - `carga_diaria/views_preservadas.py` (`garantir_view`) só recria a view quando a definição mudou.
  - Quando recria, devolve as descrições, as tags, as tags de coluna e a Wiki.
  - Depois de recriar uma metric view, rodamos `aplicar_semantica.py`.
- **Por quê:**
  - `CREATE OR REPLACE VIEW` apaga as tags e a Wiki.
  - Uma carga diária que desfaz a governança anula todo o resto.
- **Reaplique quando:** o job recria views ou metric views.
- **Prova:** `auditar_metadados.py` com 100% das colunas principais descritas (1.977/1.977) e 0 dado pessoal sem tag.
  **Não verificado:** nada em aberto no backlog nem na Situação (03/12/2026).

---

## Semântica

### P17 · Ontologia sem identificadores pessoais
- **Origem:** LGPD (P15); prática do projeto (fase 15).
- **Como aplicamos:**
  - O schema `pos_venda.ontologia` tem 10 entidades, as relações em triplas (sujeito, predicado, objeto) e o glossário.
  - As entidades se ligam por `cliente_sk`, nunca por `cliente_id`.
- **Por quê:** um código técnico também é dado pessoal quando leva à pessoa. A camada de negócio é a que mais circula.
- **Reaplique quando:** há uma camada semântica ou uma Genie sobre dado pessoal.
- **Prova:** nenhuma coluna `cliente_id` no schema `ontologia`; Genie 27/27 depois da troca.
  **Não verificado:** nada em aberto no backlog nem na Situação (03/12/2026).

### P18 · Metric views como fonte única das métricas
- **Origem:** [Metric views](https://docs.databricks.com/aws/en/metric-views/) (Databricks); princípio 2 do playbook.
- **Como aplicamos:**
  - 4 metric views: carteira em aberto, recuperação, safras e qualidade dos dados, geradas por `gerar_ontologia_sql.py`.
  - Os 87 campos estão descritos.
  - Os painéis, a Genie e o Power BI (pelo schema `bi`) leem as mesmas medidas.
- **Por quê:** a regra vive num lugar só, e o número bate entre as ferramentas.
- **Reaplique quando:** mais de um consumidor (painel, Genie, BI externo) usa a mesma métrica.
- **Prova:** painéis 14/14, Genie 29/29 e paridade Power BI 21/21, com os mesmos números (22/11). Na reconferência
  de 24/11, com os dados até 09/01/2027, a Genie deu 28/29 e a paridade 20/21. As duas diferenças vêm dos vazamentos
  da semana 7 (L86, L87); corrigidas no mesmo dia, voltaram a 29/29 e 21/21.
  **Não verificado:** nada em aberto no backlog nem na Situação (03/12/2026).

### P19 · Padrões semânticos: fechamento semiaditivo, mês anterior, acumulados e ranking
- **Origem:** [uc-semantics-patterns](https://github.com/databricks-solutions/uc-semantics-patterns)
  (databricks-solutions); [Window measures](https://docs.databricks.com/aws/en/metric-views/data-modeling/window-measures)
  (Databricks).
- **Como aplicamos:**
  - As medidas de janela "Saldo de fechamento", "mês anterior", "variação mensal", "acumulado no mês e no ano" e
    "ranking" foram levadas aos painéis.
  - **Médias móveis (30/11):** a `mv_recuperacao` ganhou 4 medidas de janela sobre a `gold.fact_baixa`:
    - "Valor recuperado nos 7 dias anteriores" e o mesmo para 30 dias, com
      `window: order Data da baixa, range: trailing N day`;
    - "Média diária dos 7 dias anteriores" e a de 30 dias, que dividem o valor da janela por 7 ou por 30.
  - **Curva ABC de corretores (01/12):** a classe muda com a seleção (foto, regional, produto), então é a função governada
    `pos_venda.ontologia.curva_abc_corretores`, não uma medida. Ela está registrada nos 2 espaços Genie (L118).
- **Por quê:** é o jeito nativo de fazer MoM, MTD, YTD e média móvel sem SQL manual em cada consulta.
- **Reaplique quando:** o negócio pede comparação de períodos, tendência sem o ruído do dia a dia, ou a medida é
  semiaditiva.
- **Prova:**
  - O saldo de fechamento no grão produto × canal bate com o total. A diferença de R$ 240,33 em dezembro
    (produto × canal × forma) vem de fatias que somem antes do fim do mês, e está explicada (fase 12).
  - As médias móveis deram o mesmo que o SQL direto em 15/07, 01/10 e 09/01. As medidas antigas da `mv_recuperacao`
    ficaram iguais antes e depois de recriar a metric view (CHANGELOG de 30/11).
  - **Não verificado:** nada em aberto no backlog nem na Situação (03/12/2026).
- **Cuidado:**
  - O "último dia" é por fatia.
  - O ranking não vai na mesma consulta que as medidas de janela.
  - O `offset` exige o filtro na dimensão de mês.
  - O `trailing N day` não conta a própria data: a média de 7 dias de 10/10 usa as baixas de 03/10 a 09/10.
  - A média é por dia de calendário: dia sem baixa entra como zero.
  - Recriar a metric view apaga as tags, por isso o `aplicar_semantica.py` roda logo depois (L31).

### P20 · Regras de negócio como funções testadas por cenários (BDD)
- **Origem:** [agentic-bdd-uc-functions](https://github.com/databricks-solutions/agentic-bdd-uc-functions)
  (databricks-solutions); [funções do Unity Catalog](https://docs.databricks.com/aws/en/udf/unity-catalog) (Databricks);
  [Gherkin](https://cucumber.io/docs/gherkin/reference/) (Cucumber).
- **Como aplicamos:**
  - Schema `pos_venda.regras`, com 5 funções: faixa de atraso, multa, juros, total pendente e CPF válido.
  - 42 cenários em português (36 até 09/12) e uma paridade linha a linha contra os dados gravados.
  - O portão `05_portao_regras` roda os cenários antes da carga.
  - A silver, a barreira, a gold, a Genie e o DQX Studio usam as mesmas funções.
- **Por quê:**
  - Escrever o cenário obriga a decidir o que o SQL deixava implícito: a parcela que vence hoje já paga multa?
  - A paridade prova que a função calcula igual antes de substituir o SQL antigo.
- **Reaplique quando:** a regra de cálculo tem impacto financeiro ou regulatório, ou aparece em mais de um lugar.
- **Prova:** 42/42 cenários (36/36 até 09/12) e paridade 100% (29,9 milhões de linhas da gold, 0 divergência).
  **Não verificado:** no CI, os 42 cenários só rodam com os segredos do Databricks (C06); no workspace, rodam todo dia no portão da carga.

---

## Consumo

### P21 · Um espaço Genie por público, com instruções curtas, exemplos e benchmarks
- **Origem:** [Genie](https://docs.databricks.com/aws/en/genie/),
  [boas práticas](https://docs.databricks.com/aws/en/genie/best-practices) e
  [benchmarks](https://docs.databricks.com/aws/en/genie/benchmarks) (Databricks).
- **Como aplicamos:**
  - `governanca/genie.py` monta os espaços Analista e Diretor sobre as metric views.
  - Cada espaço tem instruções curtas sobre desambiguação, período e saldo semiaditivo, exemplos de SQL e perguntas de
    avaliação.
  - Antes de publicar, o script valida todo SQL no warehouse.
  - As funções de regra entram como ativos confiáveis.
- **Por quê:** instruções curtas e específicas resolvem mais que instruções longas. Comparar o resultado inteiro evita
  falso negativo; conferir também o nome das medidas evita o falso positivo das colunas trocadas (L119).
- **Reaplique quando:** há públicos com perguntas diferentes sobre os mesmos dados.
- **Prova:** 29/29 perguntas de avaliação certas (21/11). Em 24/11, com os dados até 09/01/2027, 28/29: a que errou
  deixou de fora o saldo de produto órfão (L87). Com o membro "não identificado" na ontologia, voltou a 29/29. Em 01/12, com a pergunta de média móvel (P19), 30/30.
  Em 04/12 (N40), com o comparador que confere o nome das medidas, a reavaliação continua 30/30, e duas medidas trocadas
  na mesma linha reprovam.
  **Não verificado:** perguntas de pessoas reais: as 249 perguntas de novembro aos espaços do pós-venda vieram da API (P33).

### P22 · Painéis AI/BI por público, com uma página por fato
- **Origem:** [AI/BI dashboards](https://docs.databricks.com/aws/en/dashboards/) (Databricks); lição L66.
- **Como aplicamos:** `paineis_financeiros/gerar_paineis.py` gera os painéis Diretoria e Analista, com as páginas
  carteira, recuperação, safras e qualidade dos dados, e um link para a Genie de cada público.
- **Por quê:** uma página por fato atende cada público sem multiplicar painéis nem trocar de link.
- **Reaplique quando:** há mais de um fato e mais de um público.
- **Prova:** 14/14 datasets respondem; os dois painéis estão publicados. Em 03/12, o validador do P46 deu 0 erros
  nos 4 painéis do projeto, na estrutura e na publicação.
  **Não verificado:** nada em aberto: o `conferir` do P46 rodou em 04/12 no warehouse nos 2 painéis financeiros, com os 16 datasets com dado e os 75 widgets compilados, 0 erros (C21).

### P23 · Segunda ferramenta de BI lendo extratos das metric views
- **Origem:**
  - [Power BI com Databricks](https://docs.databricks.com/aws/en/partners/bi/power-bi) (Databricks);
  - [projetos PBIP](https://learn.microsoft.com/power-bi/developer/projects/projects-overview) e
    [TMDL](https://learn.microsoft.com/analysis-services/tmdl/tmdl-overview) (Microsoft);
  - [power-bi-on-databricks-quickstarts](https://github.com/databricks-solutions/power-bi-on-databricks-quickstarts)
    (databricks-solutions).
- **Como aplicamos:**
  - O schema `pos_venda.bi` tem 8 visões agregadas a partir das metric views.
  - `gerar_powerbi.py` gera o projeto PBIP: o modelo TMDL, com 51 medidas e 12 relações, e os 2 relatórios PBIR.
  - Os arquivos são conferidos contra os esquemas oficiais.
- **Por quê:**
  - A regra continua no Databricks.
  - O DAX só cuida do que é do motor dele, como o saldo semiaditivo.
  - A comparação entre as ferramentas usa os mesmos números.
- **Reaplique quando:** a empresa tem outra ferramenta de BI, ou está avaliando uma.
- **Prova:** 102 arquivos válidos nos esquemas e paridade 21/21 (foto de 25/12). Na foto de 09/01/2027, deu 20/21 e
  voltou a 21/21 depois da correção do painel (L86). Em 01/12, com as médias móveis da recuperação, 23/23.
  **Não verificado:** abrir no Power BI Desktop.

---

## Avaliação

### P24 · Avaliação independente com triagem por achado
- **Origem:** [genie-best-practices-agent](https://github.com/databricks-solutions/genie-best-practices-agent)
  (databricks-solutions); lição L41.
- **Como aplicamos:** rodamos em modo offline, com extrator próprio e `llama-4-maverick`. Cada achado recebeu um veredito
  em `governanca/genie/avaliacao_boas_praticas/TRIAGEM.md`.
- **Por quê:** relatório de IA traz achados genéricos e falsos positivos. Aplicar tudo sem triagem piora o espaço.
- **Reaplique quando:** sempre que usar uma ferramenta de avaliação por IA.
- **Prova:** o que procedia foi aplicado (descrição dos 87 campos, meses como `date`), e os falsos positivos ficaram
  registrados com o motivo.
  **Não verificado:** nada em aberto no backlog nem na Situação (03/12/2026).

### P25 · Prontidão da ontologia, com histórico das notas
- **Origem:** [genie-ontology-readiness](https://github.com/databricks-solutions/genie-ontology-readiness)
  (databricks-solutions), versão v1.5.2 desde 05/12 (antes, v1.5.0).
- **Como aplicamos:**
  - App instalado com a identidade do usuário.
  - Cada avaliação fica gravada no Lakebase (`avaliar.py`), para comparar antes e depois.
- **Por quê:** dá uma nota de fora para a camada semântica, por pilar, com as lacunas explicadas.
- **Reaplique quando:** a camada semântica vai servir à Genie.
- **Prova:** a nota foi de 81,3 para **92,7 (Optimized)**.
  Com a v1.5.2 (05/12, C17), a nota foi de 95,5 para 84,3 (Established), e a queda é toda de régua: Domínios saiu
  da nota (pede `MANAGE DISCOVER` para o service principal), Métricas passou a medir 7 metric views contra 62 tabelas
  gold (63,2) e Genie passou a vir do uso real em 30 dias (66). Os outros 4 pilares ficaram iguais.
  **Não verificado:** a nota de Domínios pela Discover, que pede `MANAGE DISCOVER` na conta.

### P26 · Réguas externas sem instalar app
- **Origem:**
  - [genie-agent-scanner](https://github.com/databricks-solutions/technical-services-solutions/tree/main/genie/genie-agent-scanner),
    a régua de 12 itens do Genie Workbench;
  - [powerbi-analyzer](https://github.com/databricks-solutions/powerbi-analyzer) (`pba`), as 42 regras da cheat sheet
    Power BI on Databricks;
  - lições L71 e L73.
- **Como aplicamos:** as duas ferramentas só leem. A triagem de cada uma está em
  `governanca/genie/scanner/TRIAGEM.md` e `paineis_financeiros/powerbi/auditoria/README.md`.
- **Por quê:**
  - Dão uma nota sem gastar uma vaga de app.
  - Aprovação sem dado de entrada é "não avaliado": as regras do `pba` que dependem de visuais e de histórico do Power BI
    passaram em branco.
- **Reaplique quando:** há Genie ou Power BI sobre Databricks.
- **Prova:**
  - Genie: 8/12; o teto sem o Workbench é 10/12.
  - `pba`: modelo 80/100 e lado Databricks 75/100, com a triagem por regra.
  - Itens 4, 7 e 8 do scanner aplicados em 04/12: `validar` 43/43 e `criar` aceito pela API (`usage_guidance` e
    `sql_snippets`). O gabarito deu 28/30. Depois da correção do comparador, deu 29/30, com uma regressão
    reproduzível no acumulado do ano. Nas duas vezes, os espaços voltaram à configuração anterior. Com a orientação de
    uso do exemplo de acumulado reescrita, deu 30/30, e a v1.2 ficou nos espaços (L132).
  - Scanner de novo em 05/12 (commit `88e6746`): 8/12 nos 2 espaços, com os avisos caindo de 3 para 1. Os itens 4 e 7
    passaram sem aviso (1.984 caracteres; 10 exemplos com `usage_guidance`); o 8 ainda sugere medidas, que vêm das
    metric views.
  - **Não verificado:** os itens 11 e 12, que só o Workbench mede (ocuparia a última vaga de app).

### P27 · Catálogo de aceleradores revisto a cada fase
- **Origem:** organização [databricks-solutions](https://github.com/databricks-solutions); prática do projeto (L69).
- **Como aplicamos:**
  - Os 152 repositórios estão catalogados em `referencias/databricks_solutions/` (em dia em 15/12/2026).
  - Com os 43 ativos da databrickslabs, o [mapa por problema](../referencias/databricks_solutions/REPOSITORIOS.md) diz o que cada
    um faz, que problema resolve e o impacto aqui; `repositorios.py testar` confere no CI.
  - Cada um tem a situação no projeto: aplicado, proposto ou adiado, com o motivo.
  - A revisão de 22/11 gerou 7 propostas, das quais 3 já foram aplicadas.
  - Desde 23/11, um guia escrito para LLM transforma o catálogo em opções ranqueadas (seção
    [Opções databricks-solutions](#opções-databricks-solutions-qual-acelerador-usar-a-seguir)).
- **Por quê:** o catálogo envelhece pelo lado do projeto. A opção Power BI levou o `powerbi-analyzer` de relevância baixa
  para alta.
- **Reaplique quando:** a cada fase nova do projeto.
- **Prova:** catálogo com 7 aplicados, 2 propostos e 6 adiados.
  **Não verificado:** nada em aberto no backlog nem na Situação (03/12/2026).

---

## Operação contínua

### P28 · Matriz de resiliência
- **Origem:** prática do projeto (princípio 7 do playbook).
- **Como aplicamos:** a [matriz de resiliência](02_PLAYBOOK.md#matriz-de-resiliência) tem 20 falhas, cada uma com o
  sintoma e a resposta. Exemplos: cota esgotada, token expirado, Lakebase desligado, app parado, recriação de view, dia
  novo carregado.
- **Por quê:** no Free Edition, as falhas são rotina. Ter a resposta escrita encurta a recuperação.
- **Reaplique quando:** sempre.
- **Prova:** as respostas foram usadas de verdade ao longo do projeto: cota esgotada, Lakebase desligado, app parado,
  dia novo carregado.
  **Não verificado:** o aviso no dia sem cota: nem a carga nem os alertas rodam, e nada registra falha (L125). Quem percebe é a rotina diária do [manual de sustentação](07_SUSTENTACAO.md).

### P29 · Documentação incremental, junto com o código
- **Origem:** prática do projeto (princípio 8 do playbook).
- **Como aplicamos:** a cada mudança atualizamos o CHANGELOG (com a conferência), a trilha, o playbook, as lições, o
  inventário (gerado por script), este framework e o README.
- **Por quê:** quem chega depois entende o porquê de cada escolha. Uma mudança só está pronta quando a conferência está
  registrada.
- **Reaplique quando:** sempre.
- **Prova:** 31 fases (0 a 30), 176 lições e o inventário regenerado a cada mudança; `docs/validar_docs.py` confere essas contagens, as referências e os links em todo push.
  **Não verificado:** nada em aberto no backlog nem na Situação (03/12/2026).

---

## Custo e uso (FinOps)

### P30 · Base de custo no padrão FOCUS, a partir das tabelas de sistema
- **Origem:** [FinOps FOCUS 1.5](https://focus.finops.org/what-is-focus/) (1.4 até 08/12/2026) ([especificação](https://github.com/FinOps-Open-Cost-and-Usage-Spec/FOCUS_Spec));
  [cloud-infra-costs](https://github.com/databricks-solutions/cloud-infra-costs) (databricks-solutions, `focus_query_1_4.sql`);
  [tabelas de sistema de billing](https://docs.databricks.com/aws/en/admin/system-tables/billing) (Databricks).
- **Como aplicamos:**
  - `pos_venda.finops.focus_custo_uso` tem as 69 colunas da FOCUS 1.5 (as 4 novas, condicionais, ficam NULL), mais colunas `x_` para projeto, time,
    funcionalidade e custo em BRL.
  - `custo_por_funcionalidade` agrega por mês e funcionalidade do Databricks.
  - Tudo é gerado por `finops/gerar_finops.py`.
- **Por quê:** a FOCUS é uma linguagem comum de custo, comparável entre nuvens e ferramentas. A base escolhe os campos
  um a um, porque o framework anterior quebrou quando a tabela de sistema ganhou campos (L76).
- **Reaplique quando:** alguém precisa saber quanto custa o quê. No Free Edition, a medida é o custo a preço de lista; o
  `BilledCost` é 0, porque não há fatura.
- **Prova:** 27.613 linhas = billing; US$ 1.217,11 = uso × preço de lista; 0 linha com `ServiceCategory` fora da
  especificação.
  **Não verificado:** nada em aberto no backlog nem na Situação (03/12/2026).

### P31 · Todo custo com dono: tag, regra, rateio por consulta
- **Origem:**
  - prática CO-03-01 (tags) do pilar de custo do Well-Architected da Databricks
    ([databricks-waf](https://github.com/databricks-solutions/databricks-waf));
  - rateio do warehouse pelo tempo de cada consulta, do
    [dbx-adoption-monitor](https://github.com/databricks-solutions/dbx-adoption-monitor);
  - lição L77.
- **Como aplicamos:**
  - A ordem de atribuição é: tag `project` do recurso, depois as regras pelo nome (`REGRAS` em `gerar_finops.py`).
  - O warehouse é rateado por consulta. Cada consulta vai para o dono da sua origem: espaço Genie, painel, job ou o
    catálogo que cita.
  - Sobra o "não atribuído".
- **Por quê:** sem dono, o custo não entra em nenhum showback. Num workspace compartilhado, o warehouse é o grosso da
  conta.
- **Reaplique quando:** mais de um time usa o mesmo workspace.
- **Prova:** o não atribuído caiu de 80% para 10,3% depois que a consulta sem origem nomeada passou a ser classificada
  pelo texto. O que sobrou são US$ 92 de projetos Lakebase removidos.
  **Não verificado:** nada em aberto de teste. As tags e as políticas que zeram o custo sem dono estão em andamento (C02, P44).

### P32 · Uma visão por público: plataforma e squad
- **Origem:** prática CO-03-03 e CO-03-04 do Well-Architected da Databricks (monitorar e gerir custo); prática do projeto.
- **Como aplicamos:**
  - `plataforma_*` para o time de plataforma: custo diário com anomalia, cobertura de atribuição, top recursos e
    warehouses.
  - `squad_*` para o squad: custo mensal, custo unitário e uso.
  - `mv_finops_custo` para a Genie e os painéis.
- **Por quê:** a plataforma pergunta "onde está o desperdício"; o squad pergunta "quanto custa o meu produto por
  unidade entregue".
- **Reaplique quando:** há um time de plataforma e squads produto.
- **Prova:** a plataforma leva 77,1% do custo (jobs de monitoramento); o pós-venda leva 5,3%, a US$ 0,0063 por consulta
  e US$ 0,09 por execução de job em novembro.
  **Não verificado:** nada em aberto no backlog nem na Situação (03/12/2026).

### P33 · Uso medido separando pessoas de automação
- **Origem:** [dbx-adoption-monitor](https://github.com/databricks-solutions/dbx-adoption-monitor) (alcance e
  profundidade da Genie, painel publicado × rascunho); [audit logs](https://docs.databricks.com/aws/en/admin/system-tables/audit-logs)
  (Databricks); lição L78.
- **Como aplicamos:**
  - `uso_genie_diario` separa a UI (pessoas) da API (automação e avaliações).
  - `uso_paineis_diario` separa a versão publicada do rascunho.
  - `uso_consultas_diario` mostra a origem de cada consulta.
  - `uso_jobs_diario` mostra o custo das execuções com falha.
- **Por quê:** avaliações automáticas e edição inflam o uso. A adoção real é a UI e o painel publicado.
- **Reaplique quando:** alguém vai medir a adoção de Genie ou de painéis.
- **Prova:** das 249 perguntas de novembro aos espaços do pós-venda, todas vieram da API; a adoção por pessoas foi zero.
  **Não verificado:** nada em aberto no backlog nem na Situação (03/12/2026).

### P34 · Boas práticas de custo medidas, com meta
- **Origem:**
  - pilar de custo do Well-Architected da Databricks, práticas CO-01 a CO-04
    ([databricks-waf](https://github.com/databricks-solutions/databricks-waf),
    [boas práticas](https://docs.databricks.com/aws/en/lakehouse-architecture/cost-optimization/best-practices));
  - SS-005 do [powerbi-analyzer](https://github.com/databricks-solutions/powerbi-analyzer);
  - dbx-adoption-monitor;
  - FOCUS.
- **Como aplicamos:** `boas_praticas_custo` mede 15 práticas nos últimos 30 dias, cada uma com métrica, meta, situação,
  leitura e recomendação.
- **Por quê:** a régua vira número que se acompanha, em vez de lista de conselhos.
- **Reaplique quando:** há uma revisão de custo periódica.
- **Prova:** 11 práticas atendem e 4 pedem atenção:
  - tags cobrem 22,4% do custo;
  - nenhum consumo serverless tem budget policy;
  - o armazenamento cresceu 506% em 30 dias;
  - 64,5% das aberturas de painel foram no rascunho.
  - **Não verificado:** nada em aberto no backlog nem na Situação (03/12/2026).

---

## Conformidade e observabilidade

### P35 · Conformidade medida por regra, com meta, origem e correção
- **Origem:**
  - documentação Databricks: [comentários](https://docs.databricks.com/aws/en/comments/),
    [governed tags](https://docs.databricks.com/aws/en/admin/governed-tags/),
    [data classification](https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-classification),
    [constraints](https://docs.databricks.com/aws/en/tables/constraints),
    [boas práticas do Unity Catalog](https://docs.databricks.com/aws/en/data-governance/unity-catalog/best-practices),
    [lineage](https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-lineage) e
    [Predictive Optimization](https://docs.databricks.com/aws/en/optimizations/predictive-optimization);
  - Well-Architected da Databricks
    ([governança](https://docs.databricks.com/aws/en/lakehouse-architecture/data-governance/best-practices) e custo);
  - LGPD;
  - as checagens do bundle `observabilidade-framework` (`policy_compliance_monitoring`, `materializa_dados_observabilidade`);
  - as práticas P08 e P13 a P16 deste framework.
- **Como aplicamos:** o schema `pos_venda.conformidade`, gerado por `conformidade/gerar_conformidade.py`, tem:
  - 27 regras no Free Edition (28 num workspace pago; a PLT05 fica fora, L116) em 7 dimensões (documentação, tags
    governadas, LGPD, confiança e estrutura, atualização e uso, otimização, plataforma), cada uma com meta,
    severidade, origem, link e como corrigir (`config_regras`);
  - uma linha por verificação (`achados`), a lista de correções (`pendencias`) e a situação de cada regra
    (`boas_praticas_dados`);
  - uma visão por público (`squad_por_schema`, `plataforma_por_catalogo`) e a metric view `mv_conformidade`.

  As tabelas internas do Lakeflow (`__materialization_*`, `event_log_*`) ficam fora das regras (L80).
- **Por quê:** a governança aplicada uma vez (P13 a P16) se desfaz sem aviso. A view recriada perde as tags, a tabela
  nova chega sem descrição e o job novo sobe sem tag.
- **Reaplique quando:** as regras de governança precisam continuar valendo depois da primeira aplicação, ou mais de
  um time publica no mesmo catálogo.
- **Prova:** 8.992 verificações em 23/11/2026; 13 regras atendem, 12 pedem atenção e 3 são críticas.
  - Dado pessoal (5 regras), colunas descritas e valores de tag governada estão em 100%.
  - Pendências reais:
    - 17 ativos principais sem `subject_area`;
    - 56 ativos sem descrição fora do `pos_venda`;
    - 10 de 11 jobs sem timeout;
    - 5 jobs sem as tags `project` e `team`.
  - **Não verificado:** nada em aberto no backlog nem na Situação (03/12/2026).

### P36 · Observabilidade herdada avaliada antes de copiar
- **Origem:** o bundle `observabilidade-framework` e o framework FinOps anterior (`finops.observability`), que já
  rodavam no workspace; a revisão de catálogo da P27.
- **Como aplicamos:**
  - inventário de jobs, alertas SQL e visões;
  - para cada ação: o que faz, o que encontramos, execuções e custo em 30 dias e um veredito (internalizar, manter,
    consertar, aposentar ou só leitura).

  Está em `acoes_observabilidade` e em
  [AVALIACAO_OBSERVABILIDADE.md](../conformidade/AVALIACAO_OBSERVABILIDADE.md). Nada do bundle foi alterado: as
  recomendações ficam com o dono.
- **Por quê:**
  - checagem escrita para clusters clássicos volta vazia no Free Edition e parece "tudo certo" (L81);
  - o alerta mais simples de escrever pode ser o mais caro de rodar (L79).
- **Reaplique quando:** o workspace já tem monitoramento de outra pessoa ou de outro projeto.
- **Prova:** 8 ações:
  - 3 internalizadas;
  - 2 mantidas;
  - 1 a consertar: os alertas. Custaram US$ 816,20 desde julho; só o alerta horário, US$ 29,73 em 7 dias;
  - 1 a aposentar: o rightsizing, que falha em toda execução;
  - 1 só leitura.
  - **Não verificado:** nada em aberto no backlog nem na Situação (03/12/2026).

### P37 · Sonda diária das views e histórico; regra sem dado é "sem dados"
- **Origem:** L71 (auditoria sem dado de entrada aprova em branco), L76 (views quebradas por mudança na tabela de
  sistema) e P28.
- **Como aplicamos:**
  - `gerar_conformidade.py registrar` testa cada view, metric view e materialized view do workspace com
    `DESCRIBE QUERY`, que analisa a view sem executá-la, e grava `sonda_views`;
  - depois, grava em `historico` a situação de cada regra no dia;
  - `conferir` reprova se alguma regra não verificou nenhum objeto, e confere que as contagens fecham (inventário =
    `information_schema`; pendências = não conformes = metric view);
  - desde 26/11, o job `pos_venda_conformidade_sonda` faz o `registrar` todo dia às 06:45, num notebook com
    `spark.sql` (`conformidade/src/sonda_diaria.py`); falha de rede não vira view quebrada (L94).
- **Por quê:** a view quebrada não avisa ninguém, e sem histórico não se vê a conformidade cair.
- **Reaplique quando:** há views sobre tabelas de sistema ou sobre schemas de outro time.
- **Prova:**
  - em 23/11, 140 views sondadas; 22 não respondem, todas pela mesma causa (L76): 19 em `finops.observability` e 3
    cópias em `workspace.default`;
  - em 26/11, a primeira execução do job (SUCCESS, 7,6 min) sondou 170 views, com as mesmas 22 quebradas, e gravou as
    28 regras no histórico.
  - **Não verificado:** nada em aberto no backlog nem na Situação (03/12/2026).

---

## Reaplicação em outra base

### P38 · DQX em duas trilhas: biblioteca num job ou Studio como app, escolhidas pela permissão
- **Origem:**
  - a [instalação do DQX](https://databrickslabs.github.io/dqx/docs/installation/): a biblioteca dispensa instalação
    no workspace;
  - os requisitos do Studio: um service principal com `USE CATALOG` e `CREATE SCHEMA` no catálogo, Lakebase e
    warehouse;
  - a instalação no pos_venda (`dqx_studio/README.md`, L02);
  - o pedido de reaplicar numa base cujo catálogo não é seu.
- **Como aplicamos:**
  - **Trilha B, o Studio como app:** é a que roda no pos_venda (P11, P12).
  - **Trilha A, o DQX como código:** fica em [`dqx_codigo/`](../dqx_codigo/README.md). Lá estão:
    - as 11 regras de erro da barreira em YAML, com os mesmos nomes, e 3 avisos;
    - um notebook que separa válidos e quarentena e grava as métricas por regra;
    - um bundle com o job sob demanda.
  - **Escolha:** o [guia 06](06_GUIA_BASE_BRUTA.md) escolhe a trilha na etapa 0, pelas permissões.
  - **Carga compartilhada:** a variável `trilha_dqx` do bundle da carga diz se a última tarefa liga o Studio (B) ou só
    registra que não há app (A). O padrão é A, que roda em qualquer workspace; o target `dev` do pos_venda usa B (L105).
- **Por quê:** o app pede privilégios no catálogo que nem todo time pode conceder. Sem uma trilha alternativa, a
  segunda linha de defesa da qualidade simplesmente não existe.
- **Reaplique quando:**
  - você não é dono do catálogo nem tem `MANAGE` nele;
  - não há vaga de app;
  - o time quer as regras versionadas em Git.
- **Prova:**
  - `databricks bundle validate` passa;
  - as 11 regras de erro têm o mesmo nome do motivo da barreira;
  - executado em 24/11 na janela de 26/12 a 01/01 (49.972 eventos): 3.229 linhas em quarentena, o mesmo número da
    barreira; 46.743 válidas; as 14 regras em `dq_metricas_regras`, inclusive as que deram zero;
  - as 3 tabelas novas saem com 100% das colunas descritas e a tag `dado_pessoal` copiada da bronze (25 colunas);
  - a primeira execução falhou no `is_in_list` (L88).
  - **Não verificado:** nada em aberto no backlog nem na Situação (03/12/2026).

---

### P39 · Guia executável por agente de código para aplicar em outra base
- **Origem:**
  - as [instruções de repositório do GitHub Copilot](https://docs.github.com/en/copilot/customizing-copilot/adding-repository-custom-instructions-for-github-copilot);
  - os [arquivos de prompt do VS Code](https://code.visualstudio.com/docs/copilot/customization/prompt-files);
  - a convenção `AGENTS.md`;
  - P29 (documentação junto com o código).
- **Como aplicamos:**
  - **Guia:** [`06_GUIA_BASE_BRUTA.md`](06_GUIA_BASE_BRUTA.md) tem as etapas 0 a 8. Cada etapa tem módulo, práticas,
    skill e critério de saída. O guia traz também a ficha da base, o mapeamento para o modelo e a tabela "o que muda
    quando o cenário é diferente".
  - **Instruções do Copilot:** `.github/copilot-instructions.md` aponta para o AGENTS.md e para o guia.
  - **Spec:** [`specs/aplicar-base-bruta/SPEC.md`](../specs/aplicar-base-bruta/SPEC.md) é o contrato que o agente
    executa. Traz objetivo, escopo, entradas e saídas, as restrições R1 a R8, os critérios de aceite por etapa e os
    gates G1 a G10. Os modelos de tarefas, ficha, mapeamento e decisões são copiados para `specs/<nome-da-base>/`, que
    guarda o progresso e permite retomar.
  - **Prompt:** `.github/prompts/aplicar-base-bruta.prompt.md` segue o spec tarefa por tarefa. Até cada aprovação, só
    roda leitura.
- **Por quê:** o que o projeto aprendeu precisa sair do histórico e virar passos que outro agente siga. Assim ele não
  reinventa o que já foi resolvido e não gasta cota sem pedir. O guia explica, e o spec torna verificável: cada tarefa
  tem um comando que prova que terminou, e o agente não decide sozinho que acabou.
- **Reaplique quando:** o framework vai ser aplicado por outra pessoa ou por um agente, em outra base ou workspace.
- **Prova:**
  - os links do guia resolvem;
  - o guia cobre os 12 módulos e as duas trilhas de qualidade;
  - o spec tem 47 tarefas (com a etapa E8, de sustentação, e as duas trilhas da qualidade), cada uma com verificação, e 9 gates
    de aprovação.
  - a descoberta guiada (T1.2, N27) rodou na bronze e no cadastro em 05/12 e bateu com o modelo: nenhuma combinação
    única (a do modelo, `pendencia_id + data_extracao + tipo_evento`, repete em 10.681 linhas, os incidentes de
    duplicata), `valor_total_pendente = parcela + multa + juros` em 99,95%, o total como saldo, a chave
    `numero_apolice` no cadastro e a relação N:1 com 45 órfãs (0,03%), com os selos [UC], [linhagem] e [SQL]. A rodada
    achou 4 defeitos, corrigidos com teste (41 de 41): a candidata à chave saía com um nulo só, a contagem aproximada
    tirava a coluna única, o limite parava nos pares (agora a quase-chave ganha uma coluna) e a data pessoal saía com
    faixa. Saída em `specs/ensaio_pos_venda_bronze/DESCOBERTA.md`.
  - piloto C08 (06/12), numa base fictícia de crédito com 16 defeitos plantados e gabarito: G0 (desenho 3), E0 só
    com leitura e T1.2. A descoberta achou 10 de 16 na primeira rodada e 16 de 16 depois das regras novas, sem o ruído
    (um 17º, que faltava no gabarito, só apareceu numa regra do G4; as 15 regras do G4 rodaram nos dados e batem com
    o gabarito)
    da primeira (L135, `specs/piloto_credito/CONFERENCIA_T12.md`).
  - **Não verificado:** o spec do G1 em diante no piloto (C08), e com o Copilot; a descoberta pela Genie (N28). A
    análise física das camadas (T0.5, N26) rodou em 05/12: 27 tabelas, 21 recomendações.

---

## Sustentação em produção

### P40 · Tempo de execução com linha de base, desvio, SLA e volume, a partir das tabelas de sistema
- **Origem:**
  - as tabelas de sistema de jobs e pipelines ([jobs](https://docs.databricks.com/aws/en/admin/system-tables/jobs):
    `job_run_timeline`, `job_task_run_timeline`, `pipeline_update_timeline`);
  - os [alertas SQL](https://docs.databricks.com/aws/en/sql/user/alerts/);
  - a pergunta do dono sobre a sustentação em produção. Até então, só havia a duração média por job e dia, as falhas
    e o custo, em `pos_venda.finops.uso_jobs_diario`;
  - P28 (matriz de resiliência), P02 (agendas pausadas) e a regra PLT06 (até 4 disparos por dia).
- **Como aplicamos:** o schema `pos_venda.sustentacao`, gerado por
  [`sustentacao/gerar_sustentacao.py`](../sustentacao/README.md), tem 14 visões:
  - **Execuções.** Por job, por tarefa e por update do pipeline. As fatias de hora em hora são juntadas por `run_id`
    (L90), com o setup separado da execução (L89).
  - **Linha de base.** Mediana e p95 das últimas 20 execuções com sucesso, com o mínimo de 5 para valer.
  - **Desvios.** Execução acima do p95 ou de 1,5 vez a mediana das 20 anteriores, com o excesso e a causa provável:
    espera por computação, volume maior ou lentidão com o mesmo volume.
  - **SLA.** Só a execução da agenda conta, e a meta é 06:15, antes do DQX Studio às 06:30. Com a agenda pausada, a
    página mostra a folga projetada (L91).
  - **Volume.** Eventos do bronze e linhas da fato por execução, ligados pelo momento da gravação.
  - **Matriz por tarefa.** Sintoma e ação na falha e na lentidão, ligados à matriz do playbook (P28).

  Junto vão um painel AI/BI gerado por código (página "Sustentação") e um alerta SQL diário, às 06:20 e pausado. A
  atribuição dos jobs ao projeto vem da FinOps; o custo continua em `uso_jobs_diario`; frescor e timeout continuam na
  conformidade (USO01, PLT03). O [manual de sustentação](07_SUSTENTACAO.md) usa essas visões na rotina diária,
  semanal e mensal, nos runbooks, no RACI e nos indicadores.
- **Por quê:** a média diária esconde a tarefa que ficou lenta e mistura backfill com carga de um dia. Sem linha de
  base, não há como dizer o que é "lento". Sem SLA, ninguém sabe se a foto do dia chega antes de quem a usa.
- **Reaplique quando:** um job diário tem consumidores com hora marcada (avaliação de qualidade, painel, extrato), ou
  quando alguém precisa responder "por que a carga demorou hoje?".
- **Prova:**
  - **`conferir`:** 13 checagens ok. As execuções e os updates batem com as tabelas de sistema (186, 249 e 13); o
    volume por execução soma o bronze (1.718.895) e a fato (34.026.469); as medianas são iguais ao cálculo direto.
  - **Carga:** mediana de 14,53 min, p95 de 16,05 min e folga projetada de 59,0 min até 06:15. São provisórios: 12
    execuções manuais com as agendas pausadas.
  - **Volume:** a duração não acompanha o volume. 184 dias levaram 14,5 min, e 1 dia, cerca de 14 (L89).
  - **Implantação:** o painel está publicado e o alerta está pausado.
  - **Alerta:** com o piso (L92), avisaria 2 casos reais em 30 dias, em vez de ruído.
  - **Matriz (04/12, N34):** o `conferir` passou com 307 execuções de job, 443 de tarefa e 23 updates iguais às tabelas de sistema, e 8 de 8 tarefas da carga com sintoma e ação. A linha da `gold_fato_snapshot` traz a conferência das versões (C19).
  - **Não verificado:** as metas definitivas, que pedem 20 execuções da agenda (9 em 04/12); o aviso no dia sem cota (L125).

---

## Regras com vigência e retroalimentação

### P41 · Regra de qualidade com versão e vigência pela data do dado, questionário do negócio e triagem
- **Origem:**
  - o pedido do dono: questionários para o negócio criar regras e uma retroalimentação de qualidade, lembrando que
    regras mudam com o tempo e só valem para certo período;
  - a [definição de checagens do DQX](https://databrickslabs.github.io/dqx/docs/guide/quality_checks_definition/),
    que aceita `filter` e `user_metadata` por checagem;
  - SCD tipo 2, a mesma ideia de vigência da `silver.pendencia_hist`;
  - P09 (nome estável da regra), P20 (regras em BDD) e L84 (zero também aparece).
- **Como aplicamos:**
  - **Catálogo.** [`regras/catalogo/catalogo_regras.yml`](../regras/catalogo/README.md) tem as 14 regras em vigor
    (11 da barreira e 3 avisos) e, desde 02/12, 1 aviso de unicidade proposto, que só vale com a aprovação do dono.
    Cada regra tem versões com `vigente_de` (inclusive) e `vigente_ate` (exclusive) pela data
    do dado, além de dono, limite de taxa aceita, motivo, origem e aprovação.
  - **DQX.** O YAML do DQX como código passou a ser gerado do catálogo. Cada versão vira uma checagem com o mesmo nome,
    um `filter` pela data do dado e a versão no `user_metadata`. As métricas do DQX ganharam a coluna `versao`.
  - **Objetos em `pos_venda.regras`:**
    - `catalogo_regras` e `triagem_regras`, esta com `CHECK` nas 4 classificações;
    - a função `versao_vigente(regra, dia)`;
    - as visões `v_falhas_regras`, `v_triagem_pendente`, `v_mudancas_regras` e `v_retroalimentacao`.
  - **Questionário.** [`regras/questionario/QUESTIONARIO_NEGOCIO.md`](../regras/questionario/QUESTIONARIO_NEGOCIO.md) tem
    5 blocos: dado certo, quanto erro é aceitável, perguntas aos números, vigência e retroalimentação. Cada pergunta diz
    o campo do catálogo que preenche.
  - **Rito.** Triagem semanal, revisão mensal do falso positivo e questionário a cada trimestre.
  - **Garantias.** O `validar` recusa buraco ou sobreposição de versões, versão nova sem motivo e regra de erro
    diferente da barreira. Os 8 cenários BDD do catálogo rodam fora do portão da carga.
- **Por quê:**
  - Sem vigência, a regra nova julga o dado antigo: o passado "falha" e o painel dá um salto que ninguém explica.
  - Sem triagem, a falha vira número e não volta para a regra. Ninguém separa "dado ruim" de "regra errada", e o
    falso positivo nunca cai.
- **Reaplique quando:** o negócio muda um domínio aceito, um cálculo ou um limite; ou quando as falhas de qualidade
  se acumulam sem dono nem decisão.
- **Prova (26/11/2026):**
  - **Testes do gerador:** os 17 testes sem rede passam. O YAML de produção tem as mesmas 14 checagens de antes, só
    com o `user_metadata` a mais.
  - **`conferir`:** as 11 checagens passam.
    - A tabela é igual ao YAML (14 versões).
    - Cada regra tem uma versão em cada um dos 236 dias da base.
    - As falhas da barreira na visão são as linhas da quarentena (6.712).
    - As linhas do DQX são válidos mais quarentena (49.972).
  - **BDD do catálogo:** 8 de 8 cenários.
  - **Ensaio fictício de vigência:** `QUINZENAL` aceita a partir de 05/01/2027.
    - Na janela de 14 dias, o DQX bateu com o SQL nas 15 checagens.
    - A versão 1 reprovou 105 eventos (`QUINZENAL` + `BIMESTRAL` até 04/01).
    - A versão 2 reprovou 68 (só `BIMESTRAL`, a partir de 05/01).
    - Os eventos com erro foram 3.388, igual à quarentena da barreira (L95).
  - **Triagem:** a primeira leitura achou 69 semanas × regra para triar e 7 perguntas em aberto para o dono.
  - **Workspace (04/12):** a regra `evento_repetido` (unicidade, aviso) aplicada e o `conferir` 13 de 13, com o catálogo do Unity Catalog igual ao YAML (15 versões) (N32).
  - **Eval da vigência (06/12):** `regras/catalogo/eval_vigencia.py` roda sem rede, em todo push. Ela confere o
    catálogo (V1), o DQX (V2), a barreira (V3) e a visão de falhas (V4), com uma linha sintética em cada fronteira de
    versão. O pós-venda, o ensaio e as 4 bases do piloto passam. O `testar` dá 17 de 17 e pega os 11 defeitos
    plantados, entre eles a versão 2 de uma regra de erro com outra checagem, que a barreira, sem vigência, aplicaria
    a todos os dias.
  - Em 06/12 o ensaio independente retirou o filtro de vigência só do ramo DQX. V4 aprovou o SQL alterado, que retornou duas versões para o mesmo dia. [Ensaio](../analise_independente/rodada_2026-12-06/README.md)
  - **Não verificado:** a detecção automática de regressão isolada em cada ramo de V4. Continuam pendentes as 7 perguntas do questionário e quem tria as falhas, com o negócio (C05).

---

### P42 · Toda base com modelo de entidade e relacionamento e Wiki, gerados do Unity Catalog
- **Origem:**
  - o pedido do dono (26/11): toda base precisa de modelo de entidade e relacionamento, de Wiki e de tudo o que for
    necessário para ser entendida;
  - as [constraints informativas](https://docs.databricks.com/aws/en/tables/constraints) (PK e FK) e a
    [linhagem](https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-lineage) do Unity Catalog;
  - P05 (star schema), P13 e P14 (descrições, Pages e Wikis) e P17 (relacionamentos da ontologia).
- **Como aplicamos:**
  - **Modelo de dados.** [`governanca/modelo_dados.py`](../governanca/modelo_dados.py) lê do Unity Catalog as colunas, as
    PK e FK declaradas e a linhagem de tabela para tabela (`system.access.table_lineage`, 90 dias).
    - Para as bases sem constraint, junta as chaves lógicas (`CHAVES`), os relacionamentos lógicos (`RELACOES`) e os
      relacionamentos de negócio da ontologia (`ontologia.relacoes`).
    - Escreve [`docs/modelo_dados/`](modelo_dados/README.md): um documento por base, com o diagrama ER em Mermaid, as
      entidades e chaves, os relacionamentos e a linhagem, mais o mapa de linhagem entre as bases.
    - Nome de coluna errado em `CHAVES` ou `RELACOES` para o gerador.
  - **Wiki para todo ativo.** `aplicar_semantica.py` publica:
    - a Wiki escrita à mão onde existe (`W` em `ontologia.py`);
    - nos outros ativos, uma Wiki gerada pelo modelo do schema (`WIKI_BASE`), com a descrição do Unity Catalog e o grão
      tirado da chave.
    Toda Wiki ganha as seções "Chave e relacionamentos" e "Linhagem".
  - **Teste diário.** A tarefa `chaves` do job `pos_venda_conformidade_sonda`, às 06:45, testa nos dados as chaves
    publicadas em `conformidade.chaves_declaradas` e grava `conformidade.chaves_unicas`. Ela falha quando uma PK do
    Unity Catalog repete (L100).
  - **Conferência.** `modelo_dados.py conferir` cobra que:
    - toda tabela esteja numa base, toda FK do UC esteja no modelo e toda tabela do fluxo tenha chave;
    - toda tabela do fluxo tenha linhagem de entrada ou o script que a gera;
    - toda chave lógica seja única nos dados.
- **Por quê:** sem modelo e sem Wiki, quem chega não sabe o grão de uma tabela, com o que ela se liga nem de onde vem.
  Um diagrama desenhado à mão envelhece no primeiro `ALTER TABLE`; gerado do catálogo, ele acompanha o dado.
- **Reaplique quando:** uma base nova entra no catálogo, ou quando alguém precisa entender uma tabela sem perguntar ao
  time.
- **Prova (26/11/2026):**
  - **Modelo:** 155 entidades em 13 bases e 107 relacionamentos.
    - 15 relacionamentos são FKs do UC (o star schema da gold); os outros são lógicos ou espelhos da gold no legado.
    - 125 entidades têm chave. As 30 sem chave são metric views e visões agregadas sem grão único.
  - **Linhagem:** 200 ligações de tabela para tabela. As 10 tabelas sem origem (7 dimensões de catálogo fixo e 3
    tabelas da ontologia) estão marcadas com o script que as gera.
  - **Wikis:** 155 de 155 publicadas. Antes eram 51, com 104 ativos sem Wiki: `bi`, `regras`, `conformidade`, `finops`,
    `sustentacao`, `dqx_codigo`, as visões do painel de qualidade e o legado.
  - **Teste diário:** a primeira execução da tarefa `chaves` (26/11, job com 11,1 min, dos quais 4,3 na tarefa) testou 115 de
    115 chaves únicas, entre elas as 15 PKs do Unity Catalog e a fato de 34 milhões de linhas. Com as 2 tabelas da própria
    rotina, o modelo tem 157 entidades, 127 chaves (117 testadas por dia) e 157 de 157 Wikis.
  - **Chave lógica nos dados:** as 115 chaves testadas (15 PKs do Unity Catalog e 100 lógicas) são únicas, depois de corrigir a PK da ponte (L100), a dimensão `bi.produto` (L101) e o grão de 3 chaves lógicas; as 10 tabelas de eventos e janelas que repetem por desenho (duplicata da origem é aviso) estão marcadas como não únicas.
  - **Não verificado:** nada em aberto no backlog nem na Situação (03/12/2026).

---

## Cenário por nível de acesso

### P43 · Cada bloco com um caminho só por código, escolhido por um detector de acesso
- **Origem:**
  - o pedido do dono (28/11): um cenário sem instalar app e sem privilégio elevado no workspace, com a implementação
    dando as opções, escolhendo a mais adequada naquele momento e dizendo o que falta para a mais completa;
  - a documentação da Databricks sobre quem pode o quê:
    [apps](https://docs.databricks.com/aws/en/dev-tools/databricks-apps/permissions),
    [tabelas de sistema](https://docs.databricks.com/aws/en/admin/system-tables/),
    [tags governadas](https://docs.databricks.com/aws/en/admin/governed-tags/manage-permissions),
    [pipelines serverless](https://docs.databricks.com/aws/en/ldp/serverless),
    [jobs serverless](https://docs.databricks.com/aws/en/jobs/run-serverless-jobs) e
    [metric views](https://docs.databricks.com/aws/en/uc-semantics/metric-views/create);
  - P38 (DQX em duas trilhas) e P26 (réguas externas sem instalar app), que já faziam isso em dois blocos; lição L108.
- **Como aplicamos:**
  - **Três níveis, um em cima do outro.**
    - **N0, só código:** `SELECT` na base e um schema seu.
    - **N1, plataforma:** o N0 mais as tabelas de sistema, as tags governadas e um service principal para os jobs.
    - **N2, apps:** o N1 mais uma vaga de app, um Lakebase e o privilégio de conceder no catálogo.
  - **Caminhos por bloco.** [`governanca/cenario.py`](../governanca/cenario.py) descreve 13 blocos (medalhão, regras,
    qualidade, semântica, modelo de dados, Genie, avaliação, prontidão, painéis, sustentação, FinOps, conformidade e a
    identidade dos jobs). Cada bloco lista os caminhos do mais completo para o mais simples, com os requisitos e o modelo
    no repositório. Todo caminho que grava pede um schema próprio; todo caminho de app pede quem conceda ao app o acesso
    aos dados (L109).
  - **Detector.** `cenario.py detectar` testa 20 capacidades só com leitura, pela API REST:
    - consultas com `LIMIT 0` na base e nas tabelas de sistema que o código de cada bloco cita;
    - privilégios e dono no `information_schema` do catálogo de destino, completados pelas permissões efetivas da API do
      Unity Catalog, porque quem não é dono não vê os próprios grants no `information_schema` (L109);
    - jobs, pipelines, painéis, Genie, apps, Lakebase e tags governadas;
    - o papel `servicePrincipal.user` lido nas regras de acesso de cada service principal.
  - **Prova criando.** `cenario.py provar` faz o mesmo e ainda cria e apaga uma tabela (a partir da base), uma função,
    uma metric view, um job, um pipeline e um painel. O que era "provável" passa a "sim" ou "não".
  - **Prova com outra identidade.** [`governanca/cenario_prova.py`](../governanca/cenario_prova.py) cria um service
    principal de teste sem grants e roda o detector num job com `run_as`. Assim ninguém cria nem guarda segredo dele.
    No fim, `limpar` revoga os grants e apaga o schema de teste, o job, a pasta e o service principal.
  - **Os caminhos N0 dos blocos que dependiam de tabela de sistema:**
    - **Modelo de dados:** `modelo_dados.py --linhagem api` lê a linhagem pela API do Unity Catalog, uma chamada por
      tabela, com nova tentativa quando a taxa é limitada. O padrão `auto` cai para a API quando a tabela de sistema é
      negada. As duas fontes só contam as tabelas que existem (L110).
    - **Sustentação:** `gerar_sustentacao.py coletar_api --nivel N0` lê jobs, execuções, tarefas e updates de pipeline
      pela API e grava tabelas `api_*` com as colunas e o vocabulário de `system.lakeflow`. As visões base leem delas, e
      as outras ficam iguais. A atribuição ao projeto vem de `ATRIBUICAO_N0`, sem a FinOps.
    - **Conformidade:** `gerar_conformidade.py --nivel N0` usa só o `system.information_schema`. Jobs e warehouses vêm
      de `recursos.json`, pela API, como os alertas. USO02 (leitura) e OTM01 (Predictive Optimization) ficam "sem
      dados": só a tabela de sistema responde.
    - **Semântica:** `aplicar_semantica.py --nivel N0` não cria tags governadas, domínio nem Pages; aplica as chaves como
      tags e publica as Wikis. `--simular` mostra o plano sem gravar.
    - **FinOps:** sem `system.billing` não há caminho. O bloco fica de fora do N0.
  - **Escolha.** Por bloco, vale o primeiro caminho que cabe. O detector diz o que falta para o caminho completo e a quem
    pedir, e grava `CENARIO.md` e `cenario.json` (sem usuário, e-mail nem host, L70).
    - **Vagas de app:** um app já instalado não ocupa vaga; os outros disputam as vagas livres na ordem dos blocos
      (L108).
    - **`--nivel-max N0`:** simula tudo em código mesmo com mais acesso, para subir depois.
    - **`--sem-app`:** registra a decisão do dono de não usar app num bloco.
  - **Na etapa 0.** O [guia 06](06_GUIA_BASE_BRUTA.md) e o [spec](../specs/aplicar-base-bruta/SPEC.md) rodam o detector
    na tarefa T0.2, e a saída vai para `specs/<nome>/CENARIO.md`. O CI roda os testes sem rede (`cenario.py testar`).
- **Por quê:**
  - Criar app não pede admin. O que trava é o que o app precisa: privilégio no catálogo para o service principal dele,
    uma vaga e um Lakebase (L108). As tabelas de sistema e as tags governadas também dependem do admin.
  - Sem um caminho só por código, o bloco simplesmente não existe para quem não tem esse acesso. Sem um detector, cada
    pessoa descobre o que falta errando no meio da implantação.
  - Subir de nível não refaz nada: as regras nascem no catálogo de regras, e os schemas e os nomes das regras são os
    mesmos nos três níveis.
- **Reaplique quando:** o framework vai para um workspace em que você não é admin; quando o time quer começar tudo em
  código e instalar apps depois; ou a cada acesso novo, para ver o que dá para subir.
- **Prova (28/11/2026):**
  - **`cenario.py testar`:** 38 testes sem rede, entre eles:
    - os acessos de exemplo N0, N1 e N2, a disputa de vagas, a decisão do dono e a simulação do N0;
    - o que a prova com o service principal mostrou;
    - o SQL N0 da conformidade e da sustentação sem nenhuma tabela de sistema nem a FinOps.
  - **Neste workspace** ([`governanca/cenario/CENARIO.md`](../governanca/cenario/CENARIO.md)): nível N2, com 12
    capacidades provadas por leitura e 8 prováveis (só se provam criando). A Genie Workbench ficou no scanner, por
    decisão do dono (`--sem-app avaliacao_genie`).
  - **Prova do N0 com um service principal de teste** ([`prova_n0/`](../governanca/cenario/prova_n0/com_grants_n0/CENARIO.md)):
    - **sem grants:** abaixo do N0. Ele já cria job e painel, roda em serverless e lê o `system.information_schema`, mas
      não lê a base, não cria tabela nem pipeline e não lê nenhuma das 20 tabelas de sistema;
    - **só com `SELECT` na base e um schema próprio:** nível N0, com 10 das 11 capacidades do N0 provadas criando e
      apagando (a Genie ficou "provável"), e 12 dos 13 blocos com caminho;
    - **depois:** service principal, job, pasta, grants e schema de teste apagados; nada ficou no workspace.
  - **Paridade dos caminhos N0 com o N1, neste workspace:**
    - **sustentação** (`comparar`): execuções de job (256), tarefas (352), updates de pipeline (18), linha de base (23) e
      SLA (30) iguais, execução por execução. O fim do update de pipeline difere em até 4,6 s, porque vem do evento
      `COMPLETED`;
    - **conformidade:** 25 das 28 regras com as mesmas verificações, linha a linha. USO02 e OTM01 ficam "sem dados" por
      desenho, e a USO03 depende da sonda das views (164 de 186 respondem, como no N1);
    - **linhagem:** a comparação completa deu 194 ligações nas duas fontes e nenhuma só na API. As 6 que só a tabela de
      sistema tinha são de tabelas apagadas (nenhuma das 5 existe), e o filtro de tabelas existentes as tira. A segunda
      comparação, já com o filtro, parou no limite de taxa da API, sem resposta numa tabela depois de 7 tentativas;
    - **semântica:** simulada, não aplicada. Das 1.556 tags do plano N0, 1.391 usam chave governada neste workspace (as
      `class.*` e `system.certification_status` existem em todo workspace). Para quem não é admin, atribuir pede `ASSIGN`.
    - em todos, a versão N1 gerada é idêntica, byte a byte, à de antes.
  - **Não verificado:** a semântica N0 e a Genie aplicadas por uma identidade sem privilégio.

---

## Tags obrigatórias e política de uso

### P44 · Tags obrigatórias decididas pelo dono, num arquivo só, travadas no CI e medidas na conformidade
- **Origem:**
  - o pedido do dono (02/12): tornar obrigatórias as tags de custo e criar políticas para zerar o custo sem dono,
    perguntando no início quais tags seriam obrigatórias e mostrando como alterar;
  - prática CO-03-01 (tags) do Well-Architected da Databricks, já usada na P31;
  - a documentação das [políticas de uso serverless](https://docs.databricks.com/aws/en/admin/usage/budget-policies) e
    das [tags governadas](https://docs.databricks.com/aws/en/admin/governed-tags/); lição L122.
- **Como aplicamos:**
  - **Pergunta antes de decidir.** O agente lista as tags que já existem nas tabelas e na computação e pergunta ao dono
    quais são obrigatórias. Aqui: `project`, `team`, `environment` e `cost_center` na computação; `domain`,
    `data_owner` e `subject_area` nas tabelas.
  - **Um arquivo.** [`governanca/tags_obrigatorias.yml`](../governanca/tags_obrigatorias.yml) guarda a lista e os
    perfis (um dono de custo, os valores das tags e a política de uso). `environment` segue o target do bundle
    (`${bundle.target}`), e o valor provisório fica marcado.
  - **Três travas, uma fonte.**
    - o CI roda `tags_obrigatorias.py checar`: job ou pipeline de bundle sem as tags, ou com valores de perfis
      misturados, reprova o push;
    - a conformidade lê o arquivo: PLT01 (jobs) e PLT05 (warehouse) exigem as 4 tags, e TAG01 as 3 de tabela;
    - a política de uso grava as tags no uso serverless (notebook, job, pipeline e app). Quando o ID da política entra
      no arquivo, o CI passa a exigir o vínculo em todo job e pipeline do perfil.
  - **Como alterar** está em [`governanca/TAGS_OBRIGATORIAS.md`](../governanca/TAGS_OBRIGATORIAS.md), e o passo a
    passo da tela sai de `tags_obrigatorias.py politicas`, com os valores do arquivo.
- **Por quê:**
  - Tag repetida à mão em cada YAML diverge, e a regra da conformidade e o CI acabam medindo listas diferentes.
  - A tag do recurso não alcança tudo: app não tem tag, e o uso de notebook serverless é da pessoa. A política de uso
    é o que põe dono nesse custo.
  - Decidir a lista é do dono. O agente mostra o que existe e as opções, e não escolhe por ele.
- **Reaplique quando:** o framework vai para outra base ou outro squad (T7.2 do
  [passo a passo do spec](../specs/aplicar-base-bruta/PASSO_A_PASSO.md)); quando o showback precisa de centro de custo
  ou ambiente; quando um recurso novo nasce fora do bundle.
- **Prova (02/12/2026):**
  - `tags_obrigatorias.py testar`: 12 de 12, entre eles tag faltando, ambiente fora da lista, perfis misturados,
    projeto sem perfil e política exigida sem vínculo;
  - `checar`: os 8 jobs e pipelines dos 4 bundles com as 4 tags; `bundle validate` resolve `environment = dev`;
  - `inventario` (API, antes do deploy): 0 de 16 jobs e pipelines do workspace com as 4 tags. O que falta é o deploy
    dos bundles, a API para os recursos fora do repositório e as políticas, que o dono cria pela tela.
  - `inventario` (04/12, depois do deploy da carga): **3 de 16** com as 4 tags, os 2 jobs e o pipeline da carga diária.
  - `inventario` (04/12, depois dos deploys da v1.1): **8 de 16**. Entraram a sonda da conformidade, o job do DQX como
    código e os 2 jobs e o pipeline do medalhão.
  - **Não verificado:** as 4 tags nos 8 jobs e pipelines fora do repositório (o observabilidade-framework, que só se lê, o task runner do DQX Studio e um pipeline criado pela tela) e as políticas de uso, que o dono cria pela tela.

## Linhagem da base e o que já existe

### P45 · Antes de construir, ver o que já existe a partir da base; o dono escolhe avaliar, comparar ou recomeçar
- **Origem:**
  - o pedido do dono (02/12): ao apontar uma base, verificar a linhagem e os fatos e dimensões já criados a partir
    dela, e oferecer um assessment do que pode melhorar ou gerar tudo novo e comparar fatos, dimensões e Genie;
  - a [linhagem do Unity Catalog](https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-lineage) pela
    API REST e a API da Genie, já usadas no caminho N0 (P43, L110);
  - a matriz de barramento de Kimball (SPEC § 10) e a avaliação da Genie com gabarito (P24); lição L123.
- **Como aplicamos:**
  - **Verificar** (`governanca/linhagem_base.py verificar`):
    - segue a linhagem a jusante em níveis, sem repetir nó;
    - classifica cada tabela como fato, dimensão ou ponte, com selo [UC] (chaves declaradas) ou [hipótese] (nome);
    - liga os espaços Genie que usam esses ativos.

    Só usa API: serve sem warehouse e no N0.
  - **O dono escolhe** (D-007, G0): A, avaliar; B, gerar novo e comparar; C, seguir do zero. O agente não escolhe.
  - **Avaliar** (`avaliar`): confere cada ativo contra P02, P05, P06, P08, P13, P14, P15, P18 e P35, com o "como" de
    cada falta. O que metadado não mostra (P09, P11, P20, P21, P40, P41, P42) vira pergunta ao dono.
  - **Comparar** (`comparar`):
    - forma os pares pelo papel e pelas colunas;
    - mostra as diferenças de coluna, tipo, PK e FK;
    - roda a paridade de linhas, chaves e somas, só com agregados. A fato snapshot compara dia a dia, porque saldo não
      se soma entre datas (P07). Se o dia da foto não tem o mesmo nome nos dois lados, o par fica pendente até o dono
      dizer as colunas (`--dia`);
    - mede a Genie nas mesmas perguntas de avaliação.
  - **Nome genérico:** os ativos achados ganham apelido num mapa local, que o `apelidos.py verificar` também lê (R10).
- **Por quê:**
  - Quem aponta uma base de trabalho quase nunca tem terreno vazio. Reconstruir sem olhar deixa dois modelos, dois
    custos e duas respostas para a mesma pergunta.
  - O assessment é a entrada mais barata: só API, nenhum objeto novo, e o dono vê onde o existente já segue o
    framework.
  - Comparar pelas mesmas perguntas da Genie mede o que importa para quem consome, não só a estrutura.
- **Reaplique quando:** o framework começa numa base que outro time já usa (T0.0b do
  [passo a passo do spec](../specs/aplicar-base-bruta/PASSO_A_PASSO.md)); alguém propõe refazer um modelo; dois
  modelos respondem à mesma pergunta com números diferentes.
- **Prova (02/12/2026, [`specs/ensaio_pos_venda_linhagem/`](../specs/ensaio_pos_venda_linhagem/LINHAGEM.md)):**
  - `linhagem_base.py testar`: 22 de 22, entre eles:
    - linhagem com ciclo;
    - parada sem o mapa local (R10);
    - assessment que reprova e que aprova;
    - vigência de negócio que não prova SCD2, e tipo 7 que prova;
    - ponte sem cobrança de metric view;
    - comparação com dimensão de outra fonte;
  - `verificar` a partir do bronze do pos_venda, em 51 s e sem warehouse: 66 ativos a jusante, 2 fatos, 7 dimensões,
    1 ponte, 4 metric views e 3 espaços Genie;
  - `avaliar`: 88 de 92 checagens. A falta real é a FK da ponte `bridge_apolice_cobertura`; o histórico de 3
    dimensões é hipótese;
  - `comparar` com a gold da primeira versão: 14 pares. A paridade dos números espera a cota.
  - Em 04/12 (N41): `testar` 34 de 34, com o contraexemplo da revisão (saldos 100/50 contra 50/100 empatavam na soma).
    A comparação regerada deixa a fato pendente: `data_referencia_sk`, o dia da foto, só existe no existente.
  - **Não verificado:** a paridade dos números da comparação (`comparar --executar`), que espera a cota e, no
    pos_venda, a coluna do dia da foto no modelo novo (`--dia`).

## Validação dos painéis

### P46 · Painel só está pronto depois de três portões: estrutura e boas práticas, publicação, dado e consulta
- **Origem:**
  - o pedido do dono (03/12): o framework tem que validar que os painéis seguem as boas práticas, têm dado e não têm
    erro na consulta;
  - a skill `databricks-aibi-dashboards` (versão de cada widget, contrato campo × encoding, nomes simples nas
    consultas, grade de 12 colunas, lista de qualidade) e a skill `dataviz` (um eixo só, estado com rótulo);
  - a [API de painéis Lakeview](https://docs.databricks.com/api/workspace/lakeview) e as lições L39, L40, L97 e L126.
- **Como aplicamos:** `governanca/paineis.py`, um validador para todos os painéis, achados pelos bundles
  (`resources.dashboards`, com catálogo, schema, warehouse e credenciais):
  - **`checar`**, sem rede, no CI:
    - 10 erros de estrutura (E01 a E10): versão do widget, campo sem par, dataset inexistente, linhas de `queryLines`
      que se juntam, sobreposição, nome de 3 partes, mais de um comando;
    - 12 avisos e 2 dicas de boa prática: tema e cores de `marca.json`, título, cabeçalho, KPI no topo, eixo único,
      dataset sem uso, lacuna na grade, camada bruta, Genie ligada, `SELECT *`.
  - **`api`**, sem warehouse: o painel do bundle existe, não está na lixeira, está publicado com credenciais
    embutidas; cada dataset tem o catálogo e o schema do bundle; o workspace é igual ao repositório (deriva). Roda o
    `checar` no JSON implantado. `--todos` olha todos os painéis do workspace.
  - **`conferir`**, no warehouse e com o sim do dono:
    - cada dataset roda e tem dado (`count(*)`);
    - devolve as colunas que os widgets usam (`DESCRIBE QUERY`);
    - a consulta de cada widget compila (`EXPLAIN`, sem executar).

    `--executar-widgets` acrescenta widget vazio, percentual fora de 0 a 1 e mais de 8 categorias na cor. Para na
    cota (L125).
  - Erro quebra; aviso é boa prática; dica é sugestão. No painel de fora do repositório, o que só a tela confirma
    (versão, campo sem par, nome de 3 partes) vira aviso "confirmar na tela" (L126).
- **Por quê:**
  - Cada gerador tinha a sua conferência (L39), com regras diferentes, e nada olhava o painel publicado nem o dado. Um
    painel pode passar na estrutura e abrir com widget em branco, com consulta quebrada depois de mudar uma view, ou
    com uma versão velha no workspace.
  - Os três portões vão do mais barato ao que gasta cota: o CI barra o JSON quebrado antes do deploy, a API mostra o
    que está publicado sem warehouse, e o warehouse fica para o que só ele prova.
- **Reaplique quando:** o case tem painel AI/BI (T6.3 do
  [passo a passo do spec](../specs/aplicar-base-bruta/PASSO_A_PASSO.md)); depois de mudar uma view ou metric view que
  um painel lê; depois de cada deploy; para avaliar painéis que outro time já publicou (`api --todos`).
- **Prova (03/12/2026, [`governanca/paineis/`](../governanca/paineis/API.md)):**
  - `paineis.py testar`: 51 de 51 sem rede (53 depois da grade de 6 colunas dos painéis antigos, L128). Cada regra pega um painel ruim, o painel bom não tem achado, e o
    `conferir` roda com warehouse simulado (coluna inexistente, dataset vazio, widget que não compila, cota);
  - `checar` nos 4 painéis do repositório: 0 erros, 0 avisos e 10 dicas (`SELECT *` em 8 datasets do painel de
    qualidade; sem Genie na qualidade e na sustentação). Uma cópia estragada da diretoria deu 8 erros;
  - `api`: os 4 publicados, com credenciais embutidas, catálogo e schema do bundle e iguais ao repositório;
  - `api --todos`: 44 painéis, 0 erros. Em 22 dos 28 painéis `[Observabilidade]`, 214 widgets têm a consulta sem
    `fields`, o que o contrato da skill não aceita. É achado para o dono do bundle, que só se lê;
  - `conferir` (04/12, warehouse, 5 min): 5 painéis, 39 datasets (38 com dado; o `ds_alerta` da sustentação vazio é o dia bom) e 122 widgets compilados, 0 erros (C21, L131). A primeira rodada deu 2 erros, e os 2 eram do verificador:
    `COUNT(\`*\`)` lido como coluna e um alerta vazio no dia bom. O conserto foi no verificador, com um caso de teste
    para cada achado.
  - **Não verificado:** nada em aberto nos 3 portões. O `--executar-widgets` (widget vazio, percentual e cores com o dado de verdade) ainda não rodou: é opcional e gasta mais cota.

## Tuning das tabelas largas

### P47 · Coluna fora da janela de estatística só ganha estatística com o uso medido e com o sim do dono
- **Origem:**
  - o pedido do dono (03/12): usar a análise de uso de colunas nas tabelas de origem com mais de 32 colunas, porque as
    colunas depois da 32ª não têm estatística e podem deixar a consulta lenta; um módulo de tuning e performance;
  - o notebook e o painel de ranking de uso de colunas que o dono trouxe, triados achado por achado (L41, L127);
  - a documentação do Delta: [data skipping](https://docs.databricks.com/aws/en/delta/data-skipping) (32 colunas,
    `delta.dataSkippingNumIndexedCols`, `delta.dataSkippingStatsColumns` e `ANALYZE ... COMPUTE DELTA STATISTICS`),
    [liquid clustering](https://docs.databricks.com/aws/en/delta/clustering) (até 4 chaves, todas com estatística) e
    [otimização preditiva](https://docs.databricks.com/aws/en/optimizations/predictive-optimization)
    (`DATA_SKIPPING_COLUMN_SELECTION`);
  - a tabela de sistema do [histórico de consultas](https://docs.databricks.com/aws/en/admin/system-tables/query-history).
- **Como aplicamos:** `tuning/tuning.py`, um ciclo de comandos ([`tuning/README.md`](../tuning/README.md)):
  - **`inventario`**, só API (N0): por tabela, o regime da janela (fixa, otimização preditiva, lista própria ou todas),
    as colunas fora dela, as chaves de clustering sem estatística e o struct antes da janela (a confirmar);
  - **`uso`**, no warehouse e com o sim do dono: o SQL roda dentro do Databricks sobre `system.query.history`, tira
    comentários e literais do texto e devolve só agregados (R11). Por coluna, em quantas consultas ela aparece em
    filtro (`WHERE`, `HAVING`, `QUALIFY`), junção (`ON`, `USING`) e agrupamento. Por tabela, a poda e o p95 das
    consultas que filtram coluna fora da janela, ao lado das demais;
  - **`recomendar`**, sem rede: regras T0 a T7. A lista de estatística é a conservadora, com `ANALYZE`. Com otimização
    preditiva, confere o histórico antes. Também sugere liquid clustering e, como alternativa, reordenar as colunas;
    numa tabela de pipeline, a mudança vai no código. O SQL fica para o dono (a origem é só leitura, R1);
  - **`comparar`** antes e depois do ajuste; **`publicar`** grava `pos_venda.tuning` por data de coleta, com as tags
    obrigatórias, numa escrita por tabela (`INSERT ... REPLACE WHERE`, L102); **`painel`** gera "pos_venda · Tuning e performance", validado pelo P46;
  - numa base real, o relatório sai com apelidos em `specs/<apelido>/` e o que tem nome real fica em
    `specs/.local/tuning/<apelido>/` (R10).
- **Por quê:**
  - Numa tabela de origem larga, a data ou a chave mais filtrada pode estar depois da 32ª coluna. Sem estatística,
    nenhuma consulta poda arquivo nela, e todas leem a tabela inteira.
  - Estatística em todas as colunas encarece a escrita. Uma lista só com as colunas de fora tira a estatística das
    outras e das chaves de clustering (L127). A decisão precisa do uso medido e do dono da tabela.
- **Reaplique quando:** tabela de origem ou bronze com mais de 32 colunas (T0.6 do
  [passo a passo do spec](../specs/aplicar-base-bruta/PASSO_A_PASSO.md)); consulta lenta que filtra uma coluna do fim
  da tabela; antes de pedir liquid clustering (a chave precisa de estatística); depois do ajuste, para provar o ganho.
- **Prova (03/12/2026, [`tuning/pos_venda/`](../tuning/pos_venda/TUNING.md)):**
  - `tuning.py testar`: 37 de 37 sem rede. Cobre os regimes, a posição contada de 0 ou de 1, a limpeza do texto, o
    papel da coluna, o nome da tabela com limite de palavra, o SQL só com agregados, as regras T0 a T7, a comparação,
    a publicação idempotente e o painel sem erro nem aviso no P46;
  - `inventario --ensaio`, pela API: as 3 origens (`fonte.apolices`, `landing.pagamentos_pendentes_one_table` e
    `bronze.pagamentos_pendentes_eventos`) têm 74, 91 e 97 colunas e 166 colunas fora da janela. As 3 são gerenciadas,
    com otimização preditiva e `CLUSTER BY AUTO`. Sem uso medido, o `recomendar` dá 3 recomendações "a medir" (T0);
  - **Uso medido (04/12, N36):** o `uso --ensaio --executar` rodou em 9 s sobre 30 dias de `system.query.history`, só
    com agregados, e achou consulta nas 3 tabelas. O `recomendar` deu 3 recomendações, 2 altas e 1 média, todas T2
    (conferir a otimização preditiva). A posição em `pos_venda.information_schema.columns` começa em 0 (L127).
  - **Republicação (04/12, N43):** `testar` 39 de 39. A falha em qualquer das 10 instruções da republicação deixa a
    coleta como estava; com o `DELETE` antes do `INSERT`, uma falha no `INSERT` das colunas deixava 0 de 240.
  - **Republicação no Delta (05/12):** `publicar --ensaio` com o `REPLACE WHERE` sobre a coleta de 04/12, que já
    estava gravada: continuam 3 tabelas, 240 colunas e 3 recomendações, sem duplicar.
  - Em 08/12, a publicação parcial de outra base no mesmo dia alterou o resumo do painel no ensaio local ([rodada de 08/12](../analise_independente/rodada_2026-12-08/README.md)). Corrigido no mesmo dia (N75): o painel filtra o par coleta e base, cada base na sua última coleta inteira; o `ensaio_multibase.py` passa, o `tuning.py testar` ganhou o caso de várias bases e o `paineis.py conferir` deu 0 erros no warehouse (L143).
  - **Não verificado:** o `comparar` antes e depois, que só roda se o dono aplicar uma recomendação.


## Entrega por público

### P48 · Cada público recebe a sua entrega: documentação e Wiki para todos, manual e playbook para quem usa, e uma apresentação por público
- **Origem:**
  - o pedido do dono (03/12): o framework precisa entregar documentação e Wiki, uma apresentação para o time técnico,
    apresentação e playbook para o cliente que terá os produtos de dados, uma apresentação para a diretoria de dados,
    outra para a diretoria do cliente e um manual de uso para o cliente;
  - a auditoria dessas entregas no repositório, no mesmo dia: a documentação técnica, a Wiki dos ativos e o glossário
    estavam completos (P14, P42), e a diretoria de dados já tinha a apresentação "Pós-venda: entrega final". Faltavam
    o manual do cliente e as apresentações do cliente, da diretoria do cliente e do time técnico;
  - práticas do próprio projeto que já separavam público e promessa: um painel por público (P22) e o contrato de dados
    da gold, que diz o que ela promete a quem consome.
- **Como aplicamos:** uma matriz de público × entrega, com o cliente assumido como a área dona do dado, o financeiro
  do pós-venda:

  | Público | Entrega |
  |---|---|
  | Time técnico (engenharia, analytics, sustentação) | [AGENTS.md](../AGENTS.md), os documentos 01 a 07 e o [guia 10](10_GOVERNANCA_E_CONSUMO.md) (desde 07/12), a Wiki dos ativos e a apresentação "Pós-venda: apresentação para o time técnico" (11 slides) |
  | Cliente: quem usa os produtos de dados | o [manual e playbook do cliente](08_MANUAL_DO_CLIENTE.md), o glossário (18 Pages do domínio Pós-venda) e a apresentação "Pós-venda: seus produtos de dados" (11 slides) |
  | Diretoria do cliente | a apresentação "Pós-venda: visão para a diretoria" (9 slides): o que a área ganha, por que confiar, quanto custa e três decisões |
  | Diretoria de dados | a apresentação "Pós-venda: visão para o diretor de dados" (10 slides, desde 15/12): a pergunta da diretoria conferida, a maturidade, o custo, a operação, o piloto e seis pedidos de decisão; a "Pós-venda: entrega final" (24 slides, números de 04/12) fica como histórico |

  - O manual tem duas partes. O **manual de uso** traz os produtos, os quatro fatos, como ler os números, por que
    confiar e até onde, quando o dado chega e o dado pessoal. O **playbook** traz os papéis, os ritos, como classificar
    uma falha, como pedir uma mudança e reportar um problema, e o que espera a resposta do cliente.
  - Cada número das apresentações sai de um documento do repositório, citado no rodapé do slide. As cores vêm de
    `docs/marca/marca.json`; como não há marca da empresa, a paleta é a do projeto.
  - As apresentações ficam no Claude, privadas do dono, que decide com quem compartilhar. O repositório é público,
    então elas são citadas pelo título, sem link.
- **Por quê:**
  - Cada leitor tem a sua pergunta. O técnico quer mudar sem quebrar. Quem usa quer ler o número sem erro e saber a quem
    recorrer. A diretoria quer saber o que ganha, quanto custa e o que precisa decidir.
  - Uma documentação só técnica deixa o cliente sem manual e a diretoria sem as decisões que dependem dela. Sem o
    playbook, os ritos do negócio (triagem semanal e questionário, P41) não têm dono do lado do cliente (C05).
- **Reaplique quando:** o case entrega produtos de dados a uma área de negócio; há mais de um público lendo o mesmo
  projeto; antes de passar o projeto para a sustentação ou para outro time; quando o dono do dado precisa decidir algo,
  como acesso, regra ou prazo.
- **Prova (03/12/2026):**
  - matriz completa: os 4 públicos têm documento ou apresentação. O manual tem 13 seções em 2 partes, e a seção 13
    lista as apresentações por público;
  - 3 apresentações novas, com 31 slides no total: nenhum texto abaixo de 24 px, no máximo 50 elementos por slide,
    notas do apresentador em todos os slides e a fonte no rodapé de cada slide de conteúdo;
  - `docs/validar_docs.py` sem erro, com a P48 no mapa de gatilhos;
  - **Não verificado:** a leitura pelo cliente e pelas diretorias; a revisão das apresentações na tela. Os números são
    dos dados sintéticos e dos documentos de 01 a 03/12.

### P49 · O fechamento de cada base mostra o antes × depois, só com números que as etapas já gravaram
- **Origem:**
  - o pedido do dono (06/12), ao rever a apresentação do piloto C08: no fim, mostrar a comparação do antes e do
    depois, com os ganhos do framework aplicado, e que essa comparação fique no fluxo do framework, não só no slide;
  - a P48, que pede uma apresentação por público, e a regra das apresentações: cada número sai de um documento do
    repositório;
  - a P45, que já compara o modelo novo com o que existia a partir da base (opção B); a P49 compara com a base bruta.
- **Como aplicamos:**
  - etapa E9 do [spec](../specs/aplicar-base-bruta/SPEC.md), depois da sustentação: T9.1 gera o antes × depois e
    T9.2 o leva às apresentações;
  - `governanca/antes_depois.py gerar --dominio <nome>` monta `specs/<apelido>/ANTES_DEPOIS.md` e
    `antes_depois.json` sem rede e sem cota. O antes sai da descoberta (E1) e da linhagem (E0); o depois, do modelo de
    dados e da auditoria de metadados (E5), dos catálogos de regras (E2), da avaliação da Genie e dos painéis (E6) e
    da conferência da sustentação (E8);
  - 9 dimensões: base e camadas, chaves, relações, descrição, dado pessoal, qualidade, semântica, consumo e
    operação. Cada linha cita o arquivo de cada lado; sem o arquivo, a linha diz "não medido";
  - `checar` refaz a conta e falha se o gravado não bate com as evidências de hoje ou se uma fonte citada sumiu;
    `testar` roda no CI.
- **Por quê:**
  - Quem decide pergunta o que mudou. Sem uma etapa própria, a resposta vira um slide escrito à mão, com número
    arredondado ou estimado.
  - Tirar os números das evidências que as etapas já gravam deixa a comparação reproduzível e barata: não gasta cota e
    pode ser refeita a cada nova base.
  - Ganho de negócio (tempo poupado, perda evitada) não sai do dado técnico. Fica de fora até o negócio dar o número.
- **Reaplique quando:** terminar a E8 numa base nova; antes de apresentar a aplicação à diretoria ou ao cliente
  (P48); quando alguém perguntar o que o framework trouxe para uma base.
- **Prova (06/12/2026):**
  - `testar` 6/6 sem rede, inclusive o caso sem nenhuma evidência, em que toda linha diz "não medido";
  - no piloto C08, 9 de 9 dimensões medidas dos dois lados, por exemplo: 0 de 34 colunas descritas → 392 de 392; 0 de
    4 bases com chave declarada → 20 tabelas com chave; 0 regras → 15 versionadas; nenhum espaço Genie → 27 de 28
    perguntas certas. `checar` sem falha, e nenhum nome real no resultado;
  - Em 06/12, o quadro da segunda base, sinistros, mediu qualidade e identificou oito dimensões fora do plano. A revisão reconciliou 59 violações em 34 linhas das duas tabelas e reproduziu a subcontagem de tags no E9. [Ensaio](../analise_independente/rodada_2026-12-06/README.md)
  - Em 07/12, `checar` detectou no crédito três dimensões desatualizadas. O mesmo comando aprovou o quadro de sinistros. Ver [rodada de 07/12](../analise_independente/rodada_2026-12-07/README.md).
  - Em 08/12, um projeto sintético vazio gerou E9 e recebeu código 0 em `checar` com 0 de 9 dimensões medidas. Falta comprovar o aceite de entrega com as dimensões previstas no escopo. [avaliação de adoção](../analise_independente/rodada_2026-12-08_fluxo_e_valor/README.md).
  - Em 10/12, o E9 recusou a pasta vazia. Um plano parcial com descoberta, linhagem e YAML vazio de regras ainda registrou Qualidade como medida sem execução. A cobertura da execução segue pendente. [reavaliação de 10/12](../analise_independente/rodada_2026-12-10/README.md).
  - Em 14/12, o catálogo vazio foi recusado. Um ensaio com o mesmo identificador numa base e versão diferentes e zero linhas avaliadas passou no E9. Corrigido no mesmo dia: cada regra de cada base precisa de um resultado com a mesma base, uma versão aprovada do catálogo e linhas avaliadas (`regras_sem_medida`); a contraprova da rodada passou a dar saída 1, `antes_depois.py testar` 23/23 (3 casos novos) e os dois pilotos continuam medidos. [rodada de 14/12](../analise_independente/rodada_2026-12-14/README.md).
  - Em 20/12, o E9 rejeitou a medição de 14/12 com base e versão incompatíveis. Em outro ensaio, aceitou duas reprovações para uma linha avaliada na base e versão corretas. Desde 22/12, contagem fora de `0 ≤ reprovadas ≤ avaliadas` não mede qualidade e reprova o `checar`. [rodada de 20/12](../analise_independente/rodada_2026-12-20/README.md).
  - **Não verificado:** a contagem corrigida de registros distintos e tags de coluna. A leitura do slide pela diretoria e pelo cliente segue pendente. O quadro dispensa a medição de custo.

### P50 · O framework se aplica por módulos, escolhidos depois de um assessment por módulo
- **Origem:**
  - o pedido do dono (06/12): modularizar o framework para aplicar só um módulo, alguns ou todos, depois de passar
    por um assessment;
  - a P45, que já avalia o que existe a partir da base, e a P43, que escolhe o caminho de cada bloco pelo acesso: as
    duas dizem o que a base tem, mas o spec só se aplicava inteiro.
- **Como aplicamos:**
  - o spec se divide em 13 módulos num catálogo só, `specs/aplicar-base-bruta/modulos.yml`: tarefas, práticas,
    dependências entre módulos, capacidades (`tabelas` e `carga`, que vêm do medalhão ou do que já existe) e as
    dimensões do antes × depois que medem cada módulo. O núcleo (E0 e E1) e o antes × depois são obrigatórios;
  - `governanca/modulos.py checar` (no CI) confere que cada tarefa do modelo está em um módulo só, que as dependências
    existem sem ciclo e que as práticas existem;
  - `avaliar --pasta specs/<apelido>`, sem rede: lê as evidências do núcleo e o progresso de `TAREFAS.md` e dá a cada
    módulo um estado (`feito`, `em_andamento`, `existente`, `existente_parcial`, `aplicar`, `opcional` ou
    `nao_avaliado`), com a evidência. Grava `MODULOS.md`; com `--so-nucleo`, mostra o que teria recomendado no começo;
  - `planejar` (G11, escolha do dono): `--modulos a,b`, `--recomendados` ou `--todos`. Puxa as dependências, pula as que
    já estão feitas ou atendidas pelo que existe e grava `PLANO.md`; com `--gravar-tarefas`, o `TAREFAS.md` da base fica
    só com as tarefas do plano, com o progresso guardado;
  - o antes × depois (P49) lê o `plano.json` e mostra a dimensão de um módulo deixado de fora como "fora do plano".
- **Por quê:**
  - Nem toda base precisa de tudo: uma que já tem medalhão e Genie pode precisar só de regras versionadas e
    sustentação. Aplicar o spec inteiro refaz o que existe e gasta cota.
  - Com dependências declaradas, escolher só a Genie não esquece a semântica nem as chaves que ela pede; e uma
    dependência já atendida pelo existente não se refaz.
  - O assessment sai das evidências que o núcleo já grava: não gasta cota e se refaz a cada etapa.
- **Reaplique quando:** terminar o núcleo numa base nova; quando o dono pedir só uma parte do framework; quando já
  existir modelo a partir da base (P45, opção A); ao retomar uma base pela metade (os módulos `em_andamento` dizem o
  que falta).
- **Prova (06/12/2026):**
  - `modulos.py checar`: 13 módulos cobrem as 54 tarefas do modelo, cada uma uma vez; `testar` 21/21 sem rede, com
    tarefa repetida, tarefa sem módulo, ciclo e prática inexistente recusados;
  - segunda base, de ponta a ponta (06/12, [`specs/piloto_sinistros/`](../specs/piloto_sinistros/README.md)): base
    fictícia de sinistros com 10 defeitos plantados; o dono escolheu só regras e qualidade (G11). Núcleo, assessment,
    plano (núcleo → regras → qualidade → antes × depois), 12 regras aprovadas no G4, catálogo com vigência, job do DQX
    sem medalhão e sem agenda (SUCCESS) e triagem. 8 dos 10 defeitos medidos com o número exato do gabarito; os 2 de
    fora comparam duas tabelas por linha. O antes × depois mede a Qualidade e mostra as outras 8 dimensões "fora do
    plano". A rodada achou duas falhas do próprio `modulos.py` (núcleo dado como feito só pelos arquivos; tarefas do
    núcleo tiradas do plano), corrigidas e com teste;
  - piloto C08 hoje: 11 módulos feitos e 2 em andamento (falta a T4A.1, não rodada por decisão, e a T7.4, que fecha
    com a primeira manhã); no começo (`--so-nucleo`), regras, medalhão, qualidade, governança, modelo de dados,
    semântica, operação e sustentação para aplicar, e Genie e painéis opcionais;
  - modelo que já existe (ensaio do pós-venda): governança atendida (40 de 40 checagens); com só Genie e sustentação, o
    plano traz modelo de dados e semântica e não refaz o medalhão;
  - `antes_depois.py testar` 7/7, com o caso de plano que deixa módulos de fora;
  - Em 06/12 o ensaio de ampliação de sinistros gravou 24 das 54 tarefas dos 13 módulos. A redução recusada também alterou os dois arquivos do plano. [Ensaio](../analise_independente/rodada_2026-12-06/README.md)
  - Em 07/12, duas pastas sintéticas iniciaram com 24 e 54 tarefas. A redução permitida preservou o progresso. A expansão voltou a omitir 30 tarefas. A repetição do plano acrescentou uma linha em branco. Ver [rodada de 07/12](../analise_independente/rodada_2026-12-07/README.md).
  - Em 08/12, passaram os seis testes de planos sobre os módulos do catálogo. Uma tarefa própria de locação desapareceu ao ampliar o plano ([rodada de 08/12](../analise_independente/rodada_2026-12-08/README.md)). Corrigido no mesmo dia (N76): tarefa fora do modelo do spec fica sempre, com o gabarito; o `ensaio_multibase.py` passa e o `modulos.py testar` ganhou o caso (25/25).
  - Em 16/12, 21 mutantes tiraram uma trava por vez do `modulos.py`, e os 21 são pegos (`modulos.py testar` 35/35). Um
    deles achou um defeito: capacidade sem fornecedor derrubava o `checar` em vez de aparecer na lista de falhas.
  - **Não verificado:** a repetição sem alteração de arquivo, o replanejamento completo e consistente depois de iniciar um plano parcial, e a confirmação de carga existente para sustentação. Também falta um plano parcial com medalhão (que puxa dependências) aplicado numa base; o painel de qualidade
    (T4A.4) e o slide (T9.2) da segunda base; a leitura do `MODULOS.md` pelo dono; o estado de um módulo feito à mão
    sem `[x]` nem evidência, que aparece como `aplicar`.

---

### P51 · Uma nota de qualidade por dia, com severidade, veto da regra crítica e cobertura das dimensões
- **Origem:**
  - o direcionamento da diretoria de dados (estratégia de observabilidade e qualidade, recebida em 06/12/2026), que
    pede mais dimensões de qualidade, severidade em 4 níveis, um Data Quality Score ponderado, o veto da regra crítica
    e o ativo não monitorado contado como desconhecido, não como saudável;
  - o piloto de sinistros (P50), em que a regra de integridade (indenização sem sinistro avisado) teve de entrar como
    consistência, porque o validador só aceitava 5 dimensões;
  - P41 (catálogo com versão e vigência), sobre o qual a nota é calculada.
- **Como aplicamos:**
  - `regras/catalogo/gerar_catalogo.py` aceita 12 dimensões: as 5 originais e integridade, volume, reconciliação,
    estabilidade, acurácia, conformidade e consistência semântica. Nenhuma regra aprovada foi reclassificada;
  - cada regra pode declarar `severidade` (P0 crítica, P1 alta, P2 média, P3 baixa). P0 só em regra de erro. Sem
    declaração, vale a derivada do tipo (erro = P1, aviso = P2), e a coluna `severidade_origem` diz isso;
  - o `padrao` do catálogo pode ter `dimensoes_esperadas` (o denominador da cobertura; padrão, as 5 originais) e
    `meta_score` (nula enquanto o dono não aprova uma);
  - duas visões novas no schema de regras de cada domínio, geradas pelo mesmo `ddl()` (pos_venda e os dois pilotos):
    `v_score_dimensao` (nota por dia, fonte e dimensão; dimensão esperada sem regra = `desconhecido`) e
    `v_score_qualidade` (nota do dia, cobertura, dimensões sem regra, regras críticas violadas e status);
  - nota = 100 × Σ peso × (1 − taxa) ÷ Σ peso, com peso 4, 3, 2 e 1 de P0 a P3. Status, nessa ordem: `vetado` (P0 acima
    do limite aceito), `parcial` (cobertura abaixo de 1), `sem_meta`, `certificavel` ou `abaixo_da_meta`;
  - `calcular_score()` faz a mesma conta em Python, para testar sem rede.
- **Por quê:**
  - Quem decide quer um número por dia, mas uma média esconde a falha que importa: a regra crítica veta, mesmo com nota
    alta.
  - Uma dimensão sem regra não pode parecer saudável. A cobertura mostra o que ninguém mede.
  - A meta da diretoria (98% e outras) é uma proposta. Enquanto o dono não aprova, o status diz `sem_meta` em vez de
    julgar com um número que ninguém aprovou.
- **Reaplique quando:** o catálogo de regras de uma base estiver aprovado (G4); quando a diretoria pedir uma nota;
  quando uma regra nova não couber nas 5 dimensões.
- **Prova (07/12/2026):**
  - `gerar_catalogo.py testar`, sem rede (no CI): 16 casos novos, com a nota ponderada (10,7 ÷ 13 = 82,31), o veto com
    nota acima de 80, P0 dentro do limite sem veto, dimensão sem regra como `desconhecido` e status `parcial`, meta
    nula como `sem_meta`, P0 em aviso e severidade fora da lista recusados, e o SQL multibase juntando pela base;
  - `validar`, `eval_vigencia.py testar` 17/17, `gerar_medalhao.py testar` 26/26 e `gerar_qualidade.py testar` 8/8
    continuam passando, com o SQL dos três domínios gerado de novo;
  - aplicado em 07/12, com o sim do dono, nos três domínios, sem erro. No pos_venda, a barreira tem 236 dias com nota
    entre 99,08 e 100 (média 99,97) e cobertura 0,6 (sem unicidade nem tempestividade). O DQX como código tem 7 dias,
    entre 98,46 e 99,50, com cobertura 0,8. Todos os dias estão `parcial`. Em 29/12, a conta em SQL bateu com a de
    `calcular_score()`: 98,46, cobertura 0,8, `parcial`. `conferir` ok, e as duas visões com as 5 tags do schema;
  - no piloto C08, as 8 combinações de base e fonte estão `parcial` (cobertura de 0,2 a 0,8). No de sinistros, a
    origem_e chegou à cobertura 1 e ficou `sem_meta` (605 dias, média 98,80): é o primeiro caso que passa da
    cobertura e para na falta de meta, como foi desenhado;
  - visão central (07/12, N50): `governanca/qualidade_central.py` junta o score e as falhas dos 3 domínios em
    `pos_venda.qualidade_central`, com domínio, produto de dados, ambiente e severidade. `conferir`: a visão central
    é igual à soma das fontes nos 3 domínios (falhas 2.701, 18.007 e 7.368; score 243, 8.222 e 1.237). A `v_resumo`
    traz 12 produtos e fontes, nenhum certificável e nenhum vetado. As chaves das visões do score estão no modelo de
    dados (N49). A `v_custo` (07/12, lacunas 9 e 3) dá o custo de cada job de qualidade em 30 dias e o custo por mil
    linhas medidas; a soma bate com o FinOps (US$ 32,10 em 310 execuções);
  - Em 07/12, locação e energia acertaram os 24 julgamentos e as seis notas em ensaio local. Na reconciliação central, um dia só no destino ficou fora do resultado. Ver [rodada de 07/12](../analise_independente/rodada_2026-12-07/README.md).
  - **Não verificado:** a reconciliação corrigida para datas exclusivas do destino. Seguem pendentes o `job_run_id` na visão central, que as fontes ainda não gravam; um dia `vetado` com dado real, porque nenhuma regra é P0 ainda; a escolha das regras P0 e da
    meta, que é do dono; a cobertura medida por base (hoje a lista de dimensões esperadas vale para o domínio
    inteiro, e uma base sem data de entrega nunca terá tempestividade); a política de bloqueio com contingência para
    carga regulatória; as chaves das visões novas no modelo de dados (P42).

### P52 · Mesmo KPI, mesmo número: a ficha do KPI e a paridade diária entre todo consumidor
- **Origem:**
  - o direcionamento da diretoria de dados (06/12/2026), lacuna 5: observabilidade semântica, para que o mesmo
    indicador dê o mesmo número em todo lugar onde é consumido, com definição, fórmula, dono, versão e testes;
  - a paridade do Power BI com o painel (`gerar_powerbi.py referencia`, P23), que já comparava 23 indicadores, mas à mão
    e sem histórico;
  - o gabarito da Genie (P19), que julga a resposta da Genie mas não confere se o próprio gabarito bate com a gold.
- **Como aplicamos:**
  - `governanca/kpis.py` tem a ficha de 9 KPIs (saldo, pendências, % acima de 60 dias, ticket, multa e juros,
    clientes, recuperado, taxa de recuperação e taxa de barrados): definição, fórmula, unidade, aditividade, contexto,
    medida governada, dono (`RESPONSAVEL` da ontologia), versão e consumidores. `gerar` escreve
    `governanca/kpis/FICHAS.md`, `kpis.json` e `governanca/kpis.sql`;
  - cada KPI tem uma consulta por consumidor, no mesmo contexto (a foto mais recente para o saldo semiaditivo): a
    **gold** (a referência), a **metric view**, o **painel AI/BI** (o dataset publicado, tirado do `gerar_paineis.py`),
    o **Power BI** (a lógica DAX sobre `pos_venda.bi`) e a **Genie** (o gabarito da pergunta, tirado do `genie.py`).
    Sem gold simples, a referência é a metric view. São 38 consultas;
  - a tolerância é por unidade: meio centavo em R$, nenhuma em contagem e 1e-6 em percentual (as visões `bi` guardam a
    razão com 6 casas), mais 1e-9 relativo;
  - em `pos_venda.ontologia`: `kpi_fichas`, `kpi_consultas`, o histórico `kpi_paridade` e as visões `v_kpi_paridade`
    (última conferência; KPI sem conferência é `sem_conferencia`, não saudável) e `v_kpi_divergencias`;
  - a sonda diária (06:45) ganhou a tarefa `kpis` (`conformidade/src/kpis_diarios.py`), que lê as consultas
    publicadas, grava o histórico e falha se um consumidor divergir ou der erro.
- **Por quê:**
  - Cada consumidor tem o seu cálculo: a medida da metric view, o SQL do dataset, o DAX, o SQL do gabarito. Um ajuste
    num deles muda o número só ali, e ninguém percebe até a diretoria ver dois valores na mesma reunião.
  - Comparar todo dia com a gold pega a divergência no dia em que ela nasce, com o consumidor e a diferença.
  - A ficha dá a cada KPI uma definição e um dono, e a versão permite mudar a definição sem perder o histórico.
- **Reaplique quando:** um KPI for consumido em mais de um lugar (Genie, painel, Power BI, planilha); quando uma
  definição mudar; quando alguém perguntar por que os números não batem.
- **Prova (07/12/2026):**
  - `kpis.py testar`, sem rede (no CI e no `noturno.py checar`): 19 casos, com as fichas completas, o dataset do
    painel e o gabarito da Genie encontrados nos geradores, a medida existente na metric view, a foto filtrada em todo
    consumidor do saldo, nenhuma coluna pessoal, a tolerância por unidade (o percentual com 6 casas passa e meio ponto
    percentual não) e a DDL sem `DROP`;
  - aplicado com o sim do dono: as 4 visões e a tabela criadas; `conferir --gravar` deu **38 de 38 iguais** à
    referência (saldo de R$ 33.213.719,68 e 265.252 pendências nos 5 consumidores; taxa de barrados de 0,39% nos 4);
    `v_kpi_divergencias` vazia; Wiki das 5 publicadas (180 de 180);
  - deploy da sonda: a tarefa `kpis` está no job, com a agenda das 06:45 `UNPAUSED`. Execução só da tarefa (`run-now`
    com `only`, a pedido do dono): SUCCESS em 5,6 min, 38 de 38 iguais gravadas no histórico, sem erro;
  - Em 07/12, a visão executada localmente aceitou a medição da v1 para uma ficha v2 sem medição própria. Ver [rodada de 07/12](../analise_independente/rodada_2026-12-07/README.md).
  - **Não verificado:** a separação das medições por versão depois da correção. Seguem pendentes a primeira execução da tarefa `kpis` pela agenda (08/12, 06:45); o Power BI Desktop em si (a
    consulta usa a lógica DAX sobre `pos_venda.bi`, e o desktop continua na C07); a resposta da Genie, que continua
    julgada contra o gabarito pelo `genie.py avaliar`, fora da rotina diária; os KPIs dos pilotos; as chaves de
    `kpi_paridade` no modelo de dados (P42).

### P53 · Governança e consumo num módulo só, com a maturidade medida por pilar a partir das evidências gravadas
- **Origem:**
  - o pedido do dono em 07/12/2026: um módulo profundo e detalhado com governança, completude dos dados, métricas,
    ontologia, painéis e apps;
  - o antes × depois (P49), que já usava só números gravados pelas etapas, sem escrever estado à mão (L99).
- **Como aplicamos:**
  - [docs/10_GOVERNANCA_E_CONSUMO.md](10_GOVERNANCA_E_CONSUMO.md) junta 8 pilares: catálogo, modelo de dados, qualidade
    e completude, métricas, ontologia, painéis, Genie e apps, e operação. Cada pilar tem pergunta, o que existe, como
    funciona, como aplicar e conferir, as armadilhas (`L##`) e os critérios;
  - `governanca/maturidade.py avaliar`, sem rede, mede cada pilar em 4 níveis (0 ausente, 1 existe, 2 medido, 3
    gerido). Cada critério lê uma fonte que uma etapa já gravou (auditoria, conferências, paridade, avaliação da
    Genie, relatórios dos painéis, backlog) e cita a fonte com a data. Critério sem fonte não conta como atendido;
  - o pilar fica no maior nível com todos os critérios dele e dos de baixo atendidos, e o quadro
    `governanca/maturidade/MATURIDADE.md` diz o que falta para subir.
- **Por quê:**
  - Governança espalhada em 25 práticas não responde "onde estamos?" sem uma leitura de horas.
  - Um quadro escrito à mão envelhece no dia seguinte. Um medidor que lê as evidências envelhece só quando a
    conferência envelhece, e a data da fonte mostra isso.
  - O nível que só sobe com o de baixo inteiro evita maquiar a média: painel bonito sem catálogo descrito continua no
    nível do catálogo.
- **Reaplique quando:** a diretoria perguntar o estado da governança; antes de fechar uma versão; ao aplicar o
  framework em outra base, depois do assessment dos módulos (P50).
- **Prova (07/12/2026):**
  - `maturidade.py testar`, sem rede (no CI): 10 casos, com a regra do nível, os 8 pilares com critério nos níveis
    1 a 3, todo critério medido sem erro de código e o quadro sem e-mail nem caminho local;
  - `avaliar`: modelo de dados, métricas, ontologia, painéis e operação no nível 3; catálogo e Genie e apps no 2;
    qualidade e completude no 1, porque falta regra de tempestividade;
  - o primeiro `avaliar` achou 3 falsos positivos de dado pessoal (a coluna `nome` das visões de KPI). A heurística
    da auditoria deixou de marcar `nome` sozinho, e a auditoria refeita passou;
  - em 16/12, 41 mutantes nos critérios, todos pegos: cada critério é testado com uma fonte boa e com fontes estragadas.
    Dois defeitos corrigidos: conferência com 0 painéis contava como sem erro, e o medidor não achava os painéis quando
    rodava num worktree. O quadro foi refeito no mesmo dia: 6 pilares no nível 3; catálogo e Genie e apps no 2 (L152);
  - Em 07/12, uma comparação aprovada bastou para atender ao critério de paridade de 38 pares. O critério de regra crítica também informou zero para um catálogo válido com P0. Ver [rodada de 07/12](../analise_independente/rodada_2026-12-07/README.md).
  - **Não verificado:** a cobertura integral dos pares de KPI e a contagem de P0 depois da correção. Seguem pendentes o medidor numa segunda base (os critérios leem as fontes do pós-venda); a leitura do quadro
    pela diretoria.

### P54 · Um só próximo passo por base, lido das evidências gravadas, com a vez de quem age
- **Origem:**
  - o pedido do dono em 13/12/2026: usar a Fábrica Agêntica (RodrigoLima82) e o Converge para tornar o projeto uma
    fábrica agêntica;
  - do Converge (MIT), a regra de `cvg compose status` e `evidence-to-next-pass`: a ordem vem das evidências da pasta,
    não da memória, o comando devolve exatamente um próximo passo e falha fechado; e a tabela de autoridade (cada
    decisão tem um só dono, o relato do agente nunca é prova). Só a ideia: nenhum código foi copiado.
- **Como aplicamos:**
  - `governanca/fabrica.py status --pasta specs/<apelido>` (ou `--todas`), sem rede e sem cota, lê o `TAREFAS.md` e o
    `DECISOES.md` da base e devolve um estado (`INICIAR`, `BLOQUEADO`, `ESPERA_DONO`, `SEGUIR`, `PRONTO` ou `ARQUIVADA`, quando o dono encerra a base com um `ARQUIVADA.md`), a tarefa,
    quem age e um `NEXT=`;
  - o gate é do dono (SPEC § 7); a tarefa sem gate é do agente; a trilha do DQX que a D-002 não escolheu é ignorada; a
    tarefa aberta fica de lado sem parar a fábrica só com uma dispensa explícita no começo do Resultado ("não rodado",
    "não feito", "não se aplica", "fora do plano", "de lado"), e a de gate, só com a decisão do dono registrada;
  - falha fechado: `TAREFAS.md` sem nenhuma tarefa, ou tarefa [x] sem "Resultado", ou com a decisão pedida pela verificação ausente de `DECISOES.md`,
    bloqueia (saída 2) até o registro ser corrigido. Arquivo citado na "Saída" e ausente vira aviso.
- **Por quê:**
  - Com muitas bases e um agente conduzindo, o risco é pular etapa ou dar por feita uma tarefa sem prova. A pasta já
    guarda a prova de cada tarefa; ler dela é mais confiável que lembrar.
  - Um só próximo passo tira a dúvida de "por onde continuo" e diz quando é a vez do dono.
- **Reaplique quando:** retomar uma base parada; um agente (o loop noturno, a skill `/aplicar-base-bruta`) for conduzir
  a aplicação; antes de fechar o antes × depois (P49).
- **Prova (13/12/2026):**
  - `fabrica.py testar`, sem rede (no CI): 12 casos (INICIAR, SEGUIR, a trilha ignorada, o gate do dono, os dois
    bloqueios, PRONTO, de lado com motivo, o aviso de ordem e um NEXT por pasta);
  - `status --todas` nas 3 pastas com tarefas achou registros reais faltando: no piloto de crédito, a T0.0 (G0) marcada
    sem "Resultado"; no de sinistros, a T1.2 pedindo a D-005, que não está em `DECISOES.md`; e, como aviso, a `FICHA.md`
    e o `MAPEAMENTO.md` do piloto de sinistros e o `TUNING.md` do de crédito citados e ausentes.
  - os registros foram corrigidos no mesmo dia (crédito PRONTO, sinistros SEGUIR), e o leitor passou a aceitar
    "Resultado (data):" e o Resultado em lista; o `testar` chegou a 19 casos, com os da skill `/aplicar-base-bruta`
    (fonte única para o Copilot e o Claude Code, que a carregou);
  - o loop noturno traz o `NEXT=` de cada base como item `FAB-<base>-<tarefa>` (`noturno.py testar`, 4 casos; sem
    rede, o coletor deu `FAB-ensaio_pos_venda_bronze-T3.1` e `FAB-piloto_sinistros-T9.2`, ambos B).
  - Em 14/12, a CLI retornou PRONTO para um checklist vazio e para G0 ainda aberto com o texto “aguardando escolha do dono”. Corrigido no mesmo dia: checklist sem tarefa dá `BLOQUEADO` (saída 2); só uma dispensa explícita no começo do Resultado (`DE_LADO`: "não rodado", "não feito", "não se aplica", "fora do plano", "de lado") põe tarefa de lado, e a de gate só com a D-### do dono registrada. A contraprova da rodada deu `BLOQUEADO` e `ESPERA_DONO`; `fabrica.py testar` 26/26. [rodada de 14/12](../analise_independente/rodada_2026-12-14/README.md).
  - Em 16/12, `governanca/mutantes.py checar` tirou uma trava por vez dos portões (fábrica, E9 e qualidade): 6 de 20
    mutantes passavam pelos testes; com os casos novos, 20 de 20 são pegos (`fabrica.py testar` 27/27, L151).
  - Em 20/12, a fábrica bloqueou checklist vazio e reconheceu a espera no G0. Uma tarefa com comando alterado continuou exibindo o PASS da execução anterior. Desde 22/12, mudar o comando da verificação bloqueia a tarefa até rodar a prova nova. [rodada de 20/12](../analise_independente/rodada_2026-12-20/README.md).
  - **Não verificado:** um agente conduzindo uma base nova só pelo `NEXT=`; uma noite real com itens `FAB-`; a skill
    carregada no Copilot.

### P55 · Histórico de erros em duplo diamante: procurar antes de consertar, e travar o que voltou
- **Origem:**
  - pedido do dono em 19/12/2026: não errar duas vezes a mesma coisa nem procurar a mesma solução de novo;
  - o duplo diamante do Design Council: descobrir, definir, desenvolver e entregar;
  - no mesmo dia, o deploy do `painel-carteira` falhou por um envio de arquivos que a L74 e a L150 já rodeavam.
- **Como aplicamos:**
  - a lição continua sendo a fonte do que aconteceu; `governanca/licoes/casos.yml` acrescenta só o que faltava: os sinais para
    achar o caso, o que já foi tentado e descartado, e a trava;
  - `python3 governanca/licoes.py buscar "<mensagem de erro>"` mostra primeiro o que **não** repetir;
  - o ciclo completo só vale para erro que voltou ou custou caro; os outros seguem com a lição curta;
  - erro que voltou não fecha só com a regra escrita: precisa de teste ou portão, ou do que falta e de quem decide;
  - lição nova, depois da L160, diz o que a busca achou de parecido e o que impede de novo.
- **Por quê:** com 176 lições, ler todas antes de cada conserto não acontece. O que segura é a busca na hora do erro e a trava no
  código, não a memória.
- **Reaplique quando:** o projeto passar de algumas dezenas de lições, ou um erro aparecer pela segunda vez.
- **Prova (19/12/2026):** `licoes.py testar`, sem rede, no CI, com 15 sintomas achando o caso certo em primeiro lugar; `mutantes.py checar --portao licoes` com 11 de 11 pegos; a primeira busca mostrou que a L153 repetia a L27, o que
  ninguém tinha notado; [10 casos](../governanca/licoes/HISTORICO.md), 9 com teste ou portão.
  **Não verificado:** se a busca evita erro de verdade, porque só o uso mostra: conte as voltas daqui a um mês; a busca em
  pergunta vaga (de 5 testes fora do ajuste, 2 acertaram de primeira e 2 depois de corrigidos; "a Genie deu outro valor que o painel" ainda
  traz casos genéricos); o uso pelo Copilot e pelo Codex.

---

## Opções databricks-solutions: qual acelerador usar a seguir

Os 152 repositórios públicos da organização [databricks-solutions](https://github.com/databricks-solutions) estão
num guia escrito para que uma LLM, ou uma pessoa, escolha a melhor opção para o projeto:
[OPCOES_PARA_LLM.md](../referencias/databricks_solutions/OPCOES_PARA_LLM.md) e a versão estruturada
[opcoes.json](../referencias/databricks_solutions/opcoes.json). Desde 10/12/2026 o guia lista também os 43
repositórios ativos da [databrickslabs](https://github.com/databrickslabs) (`labs.py`), como `databrickslabs/<nome>`:
as mesmas regras de escolha valem para as duas organizações, e de um projeto Labs, sem suporte formal, o projeto
aproveita a ideia e só instala o que já é dependência (DQX e dbldatagen).

Para cada repositório, o guia diz:
- o que é;
- como ajudaria no pos_venda;
- quando escolher e como usar;
- a relevância para o projeto;
- se cabe no Free Edition, e com qual ressalva;
- a camada e as práticas deste framework que ele reforça;
- a situação no projeto, com o motivo;
- uma recomendação e uma prioridade.

O guia também traz o contexto do projeto (vagas de app, Lakebase, modelos disponíveis) e 9 regras de escolha.
`gerar_opcoes.py` gera os dois arquivos a partir de `catalogo.py`, que segue como a fonte única.

| Recomendação | Opções | Camada |
|---|---|---|
| Aplicar a seguir (2) | `regulatory_data_governance` (só os padrões: dimensão de qualidade nas regras e linhagem externa), `dbx-adoption-monitor` (metric views de uso dos painéis e da Genie) | Qualidade e Governança; Avaliação |
| Candidato (5) | `ai-dev-kit`, `aibi-dashboard-wanderbricks`, `caspers`, `databricks-aibi-design-first-accelerator`, `databricks-forge` | Fundação; Consumo; Dados e Qualidade; Semântica; Governança |
| Já aplicado (7) | `powerbi-analyzer`, `uc-semantics-patterns`, `genie-best-practices-agent`, `genie-ontology-readiness`, `technical-services-solutions` (genie-agent-scanner), `agentic-bdd-uc-functions`, `power-bi-on-databricks-quickstarts` | P08, P19, P20, P23 a P26 |
| Adiado, com motivo (10) | `databricks-dab-examples`, `databricks-genie-workbench`, `uc-declarative-abac`, `genierails`, `data-classification-review-app`, `databricks-waf`, `lakeflow_framework`, `ingestion-workbench`, `mlops-quickstart`, `advance-document-processing` | várias |
| Só se a necessidade mudar (69) · fora do escopo (37) · não roda no Free Edition (17) | listadas no guia, com o motivo | — |

**Como pedir a uma LLM:** entregue o guia e descreva a necessidade, por exemplo: "quero medir o uso da Genie e dos
painéis; qual opção databricks-solutions usar no pos_venda?". As regras levam à resposta. Neste exemplo, a escolha é
`dbx-adoption-monitor`: está em *Aplicar a seguir*, cabe no Free Edition e não ocupa vaga de app. O
`databricks-genie-workbench` fica de fora, porque gastaria a última vaga de app.

---

## Fontes

**Databricks (documentação oficial)**
- [Free Edition limitations](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations) (P01)
- [Declarative Automation Bundles](https://docs.databricks.com/aws/en/dev-tools/bundles/) (P02)
- [Medallion architecture](https://docs.databricks.com/aws/en/lakehouse/medallion) (P05)
- [Lakeflow Declarative Pipelines](https://docs.databricks.com/aws/en/ldp/) (P06)
- [AUTO CDC](https://docs.databricks.com/aws/en/ldp/cdc) (P06)
- [Expectations](https://docs.databricks.com/aws/en/ldp/expectations) (P09)
- [Liquid clustering](https://docs.databricks.com/aws/en/delta/clustering) (P07)
- [Constraints](https://docs.databricks.com/aws/en/tables/constraints) (P08)
- [Query optimization with RELY](https://docs.databricks.com/aws/en/sql/user/queries/query-optimization-constraints) (P08)
- [Comments](https://docs.databricks.com/aws/en/comments/) (P13)
- [Governed tags](https://docs.databricks.com/aws/en/admin/governed-tags/) (P14)
- [Discover](https://docs.databricks.com/aws/en/discover/) (P14)
- [Data classification](https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-classification) (P15)
- [Metric views](https://docs.databricks.com/aws/en/metric-views/) (P18)
- [Window measures](https://docs.databricks.com/aws/en/metric-views/data-modeling/window-measures) (P19)
- [Funções do Unity Catalog](https://docs.databricks.com/aws/en/udf/unity-catalog) (P20)
- [Genie](https://docs.databricks.com/aws/en/genie/) (P21)
- [Genie: boas práticas](https://docs.databricks.com/aws/en/genie/best-practices) (P21)
- [Genie: benchmarks](https://docs.databricks.com/aws/en/genie/benchmarks) (P21)
- [AI/BI dashboards](https://docs.databricks.com/aws/en/dashboards/) (P12, P22)
- [Power BI](https://docs.databricks.com/aws/en/partners/bi/power-bi) (P23)
- [Databricks Apps](https://docs.databricks.com/aws/en/dev-tools/databricks-apps/) (P11, P25)
- [Lakebase](https://docs.databricks.com/aws/en/oltp/) (P11, P25)
- [System tables](https://docs.databricks.com/aws/en/admin/system-tables/) (P25, P26)

**databricks-solutions (aceleradores)**
- [uc-semantics-patterns](https://github.com/databricks-solutions/uc-semantics-patterns) (P19)
- [agentic-bdd-uc-functions](https://github.com/databricks-solutions/agentic-bdd-uc-functions) (P20)
- [genie-best-practices-agent](https://github.com/databricks-solutions/genie-best-practices-agent) (P24)
- [genie-ontology-readiness](https://github.com/databricks-solutions/genie-ontology-readiness) (P25)
- [genie-agent-scanner](https://github.com/databricks-solutions/technical-services-solutions/tree/main/genie/genie-agent-scanner) (P26)
- [powerbi-analyzer](https://github.com/databricks-solutions/powerbi-analyzer) (P08, P26)
- [power-bi-on-databricks-quickstarts](https://github.com/databricks-solutions/power-bi-on-databricks-quickstarts) (P23)

**Databricks Labs**
- [dbldatagen](https://github.com/databrickslabs/dbldatagen) (P04)
- [DQX](https://github.com/databrickslabs/dqx), com a [documentação](https://databrickslabs.github.io/dqx/) (P11)

**Microsoft**
- [Projetos do Power BI Desktop (PBIP)](https://learn.microsoft.com/power-bi/developer/projects/projects-overview) (P23)
- [TMDL](https://learn.microsoft.com/analysis-services/tmdl/tmdl-overview) (P23)

**Modelagem, testes e legislação**
- Kimball: [Periodic snapshot fact table](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/periodic-snapshot-fact-table/) (P07)
- Kimball: [Additive, semi-additive, non-additive facts](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/additive-semi-additive-non-additive-fact/) (P07)
- Kimball: [Transaction fact table](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/transaction-fact-table/), [Type 2](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/type-2/), [Type 7](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/type-7/) e [Conformed dimensions](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/conformed-dimension/) (P05)
- [Gherkin](https://cucumber.io/docs/gherkin/reference/) (P20)
- [Lei 13.709/2018 (LGPD)](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm) (P15, P17)

**FinOps e custo**
- [FOCUS](https://focus.finops.org/what-is-focus/) e a [especificação FOCUS 1.5](https://github.com/FinOps-Open-Cost-and-Usage-Spec/FOCUS_Spec) (P30)
- [cloud-infra-costs](https://github.com/databricks-solutions/cloud-infra-costs) (P30)
- [dbx-adoption-monitor](https://github.com/databricks-solutions/dbx-adoption-monitor) (P31, P33)
- [databricks-waf](https://github.com/databricks-solutions/databricks-waf) e as [boas práticas de custo](https://docs.databricks.com/aws/en/lakehouse-architecture/cost-optimization/best-practices) (P31, P32, P34)
- [Billing system tables](https://docs.databricks.com/aws/en/admin/system-tables/billing), [query history](https://docs.databricks.com/aws/en/admin/system-tables/query-history), [audit logs](https://docs.databricks.com/aws/en/admin/system-tables/audit-logs) e [budget policies](https://docs.databricks.com/aws/en/admin/usage/budget-policies) (P30 a P34)

**Conformidade e observabilidade**
- [Boas práticas do Unity Catalog](https://docs.databricks.com/aws/en/data-governance/unity-catalog/best-practices) e [boas práticas de governança do Well-Architected](https://docs.databricks.com/aws/en/lakehouse-architecture/data-governance/best-practices) (P35)
- [Data lineage](https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-lineage) e a [tabela de sistema de lineage](https://docs.databricks.com/aws/en/admin/system-tables/lineage) (P35)
- [Predictive Optimization](https://docs.databricks.com/aws/en/optimizations/predictive-optimization) (P35)
- [Configurações de job](https://docs.databricks.com/aws/en/jobs/settings) e a [tabela de sistema de jobs](https://docs.databricks.com/aws/en/admin/system-tables/jobs) (P35)
- [SQL warehouses](https://docs.databricks.com/aws/en/compute/sql-warehouse/create) e [alertas SQL](https://docs.databricks.com/aws/en/sql/user/alerts/) (P35, P36)
- [Query history](https://docs.databricks.com/aws/en/admin/system-tables/query-history) (`query_source.alert_id`) (P36)

**Reaplicação em outra base**
- DQX: [instalação](https://databrickslabs.github.io/dqx/docs/installation/), [definição de checagens](https://databrickslabs.github.io/dqx/docs/guide/quality_checks_definition/), [aplicação](https://databrickslabs.github.io/dqx/docs/guide/quality_checks_apply/) e o [pacote no PyPI](https://pypi.org/project/databricks-labs-dqx/) (P38)
- GitHub Copilot: [instruções de repositório](https://docs.github.com/en/copilot/customizing-copilot/adding-repository-custom-instructions-for-github-copilot) e [arquivos de prompt do VS Code](https://code.visualstudio.com/docs/copilot/customization/prompt-files) (P39)

**Sustentação em produção**
- [Tabelas de sistema de jobs](https://docs.databricks.com/aws/en/admin/system-tables/jobs) (`job_run_timeline`, `job_task_run_timeline`, `pipeline_update_timeline`) e [alertas SQL](https://docs.databricks.com/aws/en/sql/user/alerts/) (P40)

**Do próprio projeto:** [trilha](01_TRILHA_DE_APRENDIZAGEM.md), [playbook](02_PLAYBOOK.md),
[lições](03_LICOES_APRENDIDAS.md), [CHANGELOG](CHANGELOG.md) e
[catálogo databricks-solutions](../referencias/databricks_solutions/CATALOGO.md).

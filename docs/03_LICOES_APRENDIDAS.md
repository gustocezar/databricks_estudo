# Lições aprendidas · pos_venda

> Documento incremental. Cada lição tem um código (`L##`) que não muda, para ser citada no playbook, no CHANGELOG e em
> revisões. Lição nova entra no fim do tema dela, com o próximo número livre. Última atualização: **19/12/2026**.

Deu erro? Antes de consertar, procure: `python3 governanca/licoes.py buscar "<mensagem de erro>"`. O que voltou, com o que já foi
tentado, está no [histórico](../governanca/licoes/HISTORICO.md).

Formato: **o que aconteceu → regra que fica**. Entre parênteses, onde a regra está aplicada.

## Plataforma e Free Edition

- **L01** A cota diária de computação acaba e o warehouse recusa consultas. A documentação não diz quando ela volta:
  contávamos com a meia-noite UTC, e em 02 e 03/12 não foi assim (L125) → todo script que usa o warehouse detecta a
  cota e para com mensagem clara; não rode cargas no dia de uma demonstração. (`governanca/sql_util.py`)
- **L02** Só existe um SQL warehouse → bundles oficiais que criam warehouse precisam de patch para usar o existente. (`dqx_studio/README.md`)
- **L03** Até 3 apps e 1 projeto Lakebase → planeje quais apps cabem antes de instalar aceleradores que são apps.
- **L04** O Model Serving do Free Edition não tem Claude; o `qwen35-122b` falhou na saída estruturada grande e o
  `llama-4-maverick` aceita no máximo 8.192 tokens de saída → teste a saída estruturada do modelo antes de rodar uma
  ferramenta de IA longa. (`governanca/genie/avaliacao_boas_praticas/rodar.py`)
- **L05** Sem cluster clássico, ferramentas que exigem Spark local não rodam → prefira modo offline com extrator próprio
  (API + warehouse). (`governanca/genie/avaliacao_boas_praticas/extrair.py`)
- **L06** Agendas ligadas por engano gastam cota → toda agenda nasce `PAUSED` e liga por variável do bundle.
- **L49** Com 1 projeto Lakebase, um segundo app que precisa de Postgres ganha uma **database própria** no projeto que já
  existe (mesmo branch e compute) → isola os dados sem custo extra; o dono da database precisa ser informado
  (`spec.role`). (`governanca/ontologia_readiness/implantar_app.py`)
- **L50** O Python instalado pelo python.org no macOS não traz os certificados raiz (`CERTIFICATE_VERIFY_FAILED` em
  `urllib`) → em scripts locais chame HTTPS pelo `curl`, com o token pela entrada padrão (`-K -`), fora da linha de comando.
- **L58** Com espera síncrona de 50 s, a Statement Execution API estourou o timeout de leitura do SDK (60 s) num cenário
  → espere 20 s, consulte o estado e repita só erros de transporte. (`regras/uc.py`)
- **L70** O projeto morava numa pasta temporária da sessão, e o repositório de destino era público → antes do primeiro
  envio, varra tokens (`dapi`, `gho_`, chaves privadas), e-mails e caminhos locais; mostre ao dono onde cada achado está e
  deixe a decisão explícita; no `.gitignore`, só o que se recria (`.venv`, caches, `.databricks/`, esquemas baixados).
  (`.gitignore`, fase 21)
- **L74** O `databricks bundle deploy` segue o `.gitignore` da raiz do repositório: depois do primeiro `.gitignore`,
  o deploy da carga apagou do workspace 2 arquivos `.pyc` ("2 deleted") → leia a linha de arquivos do deploy e
  confira que só sumiu o que devia; nunca ponha no `.gitignore` algo que o bundle precisa enviar.
- **L81** No Free Edition, 7 das 10 consultas da materialização diária de observabilidade voltam vazias (clusters
  clássicos, spot, policies), e o rightsizing de clusters falha em toda execução → checagem sem objeto para verificar
  não é conformidade: mostre "sem dados", nunca "atende", e tire do Free Edition o que só faz sentido com clusters
  clássicos. (`acoes_observabilidade`; `conferir` reprova regra sem dados)
- **L85** O job liga o app `dqx-studio` e ele aparece como RUNNING, mas ainda reinstala os pacotes por cerca de um
  minuto. Nesse intervalo, todas as 18 submissões do replay voltaram HTTP 502, e o script terminou como se tivesse
  rodado → antes de submeter, espere "Application startup complete" em `databricks apps logs dqx-studio` e confira
  no log do replay que nenhuma linha diz "erro submeter". (`rodar_ciclos.py`)
- **L89** A carga diária levou 14,5 min no backfill de 184 dias (1,3 milhão de eventos, 21,5 milhões de linhas na
  fato) e cerca de 14 min com 1 dia (8 mil eventos). O tempo é quase todo fixo:
  - 2,5 a 3 min de setup da computação serverless na primeira tarefa de notebook, e de novo na `gold_dimensoes`,
    depois do pipeline;
  - cerca de 1,5 min até o update do pipeline começar.

  → Meça setup e execução separados (`setup_duration_seconds`, `execution_duration_seconds`) e o volume de cada
  execução. Antes de chamar de lentidão, confira se o que subiu foi a espera por computação ou o volume.
  (`sustentacao/`: `linha_base`, `volume_execucao`, `desvios.provavel_causa`)
- **L90** Nas tabelas `system.lakeflow.*_timeline`, uma execução que passa da virada da hora vem em mais de uma linha,
  e só a última traz o resultado. No task runner do DQX Studio, 197 linhas eram 174 execuções → junte por `run_id`,
  com o menor início, o maior fim e o resultado e as durações da última fatia (`max_by(..., period_end_time)`). Tire
  da linha de base as tarefas `SKIPPED`, que têm duração 0. (`sustentacao/gerar_sustentacao.py`)
- **L91** Com a agenda pausada, toda execução da carga é manual (`ONETIME`), em qualquer hora: medir nela o SLA das
  06:15 daria "atraso" de 14 horas numa execução das 20:41 → o SLA só vale para a execução da agenda (`CRON`). Para
  saber se a meta cabe antes de ligar a agenda, use a folga projetada: meta − hora da agenda − p95.
  (`sustentacao`: `sla_diario`, `ultima_execucao`)
- **L92** Na primeira conferência, o alerta de sustentação teria disparado 3 vezes por ruído. Os três casos:
  - a silver passou do p95 por 0,1 s;
  - o job inteiro passou por 15 s;
  - o `dq_metricas` passou por 6,6 s, numa execução de 14 dias.

  Com poucas execuções, o p95 fica no máximo, e qualquer segundo a mais vira desvio → o desvio continua com a
  definição (acima do p95 ou de 1,5 vez a mediana) e aparece no painel. O alerta só avisa o que passou do limite por
  60 s ou mais e não é explicado por volume. Teste o alerta com 30 dias de histórico antes de ligar.
  (`MIN_EXCESSO_ALERTA_S` em `sustentacao/gerar_sustentacao.py`)

- **L93** No ensaio do spec (24/11), `SHOW GRANTS ON CATALOG` mostrou só os 3 service principals com acesso e não
  mostrou que o perfil era o **dono** do catálogo e do schema, que pode conceder qualquer privilégio. Pela lista, a
  escolha da trilha do DQX teria saído errada → antes de decidir se dá para conceder privilégio a um app, consulte o
  dono em `system.information_schema` (`catalog_owner`, `schema_owner`) e compare com `current_user()`.
  (`specs/aplicar-base-bruta/modelos/FICHA.md`, etapa 0 do guia 06)

- **L94** Em 26/11, o `registrar` rodou na máquina durante uma queda de rede. Cada `DESCRIBE QUERY` que não chegou ao
  workspace (DNS, renovação do token OAuth) foi gravado como view que "não responde": 33 views quebradas em vez de 22,
  e uma foto falsa no histórico da sonda → falha de transporte não é resultado da sonda. O `registrar` agora aborta
  sem gravar quando alguma chamada falha por rede ou token. A sonda diária roda no job, com `spark.sql`, sem passar
  pelo CLI. (`cmd_registrar` em `conformidade/gerar_conformidade.py`; `conformidade/src/sonda_diaria.py`)

- **L98** Em 26/11, o app de prontidão, parado havia dias, foi ligado com `apps start`. Logo depois, o status dizia "App has
  not been deployed yet", e um `apps deploy` foi recusado por já haver implantação em andamento. Minutos depois, o app
  estava RUNNING com a última implantação → ao ligar um app parado no Free Edition, espere o `apps start` terminar e
  confira o status de novo antes de reimplantar; o start refaz a última implantação.
  (`governanca/ontologia_readiness/RESULTADO.md`)


- **L106** Em 24/11, ligar as agendas mudou o padrão das variáveis `*_status` dos bundles para `UNPAUSED`.
  - O README da carga, o roteiro de reconstrução e o passo a passo para outra base continuaram prometendo agenda
    pausada e diziam que um deploy sem `--var` desligava a carga.
  - Num workspace novo, o primeiro deploy ligaria a carga das 05:00 e gastaria a cota. A análise independente de 26/11
    achou isso; o `validar_docs.py` não pegava.
  → O bundle nasce pausado (R7), e a escolha de um workspace fica no bloco `variables` do target dele. Passo que promete
  agenda pausada passa `--var` explícito e confere o valor resolvido com `bundle validate -o json`. Desde 28/11, o
  `validar_docs.py` reprova variável `*_status` com padrão diferente de `PAUSED` e `pause_status` fixo nos recursos.
  (`carga_diaria/databricks.yml`, `conformidade/databricks.yml`, `sustentacao/databricks.yml`, `docs/validar_docs.py`)
- **L108** Em 28/11, ao desenhar o cenário sem privilégio elevado, aprendemos três coisas sobre apps e acesso.
  - **A suposição era que criar app pede admin. Não pede:** pela documentação, qualquer usuário do workspace cria app.
    O que trava é o que o app precisa para funcionar:
    - privilégio no catálogo para o service principal do app, que só o dono do catálogo ou quem tem `MANAGE` concede;
    - uma vaga de app;
    - um Lakebase;
    - no DQX Studio, um service principal para o job, que só o admin cria.
  - **As vagas se disputam.** A primeira versão do detector testava cada bloco sozinho e dava a mesma última vaga a
    três blocos.
  - **Ser admin esconde o que falta para quem não é.** Aqui o dono é admin e dono do catálogo, então o caminho só por
    código nunca tinha sido testado, fora a trilha A do DQX e o scanner da Genie.

  → Pergunte "o que o app precisa?", não "posso criar app?". Conte as vagas uma vez, para todos os blocos, sem contar
  os apps já instalados. Prove o caminho só por código com `--nivel-max N0` ou com uma identidade sem privilégio.
  (`governanca/cenario.py`, P43)
- **L109** A prova de 28/11 rodou o detector com um service principal de teste, num job com `run_as`, sem ninguém criar
  segredo dele. Ela achou o que a leitura como dono não mostrava:
  - **Grants invisíveis:** quem não é dono não enxerga os próprios grants no `information_schema`. Com `CREATE MATERIALIZED
    VIEW` concedido, o detector dizia "não". As permissões efetivas da API do Unity Catalog mostram o grant.
  - **Requisitos frouxos:** caminhos de app saíam escolhidos para uma identidade sem acesso a dados, e Genie, painéis
    e sustentação, para quem não pode criar tabela.
  - **Papel de usuário:** criar o job com `run_as` no service principal pediu o papel `servicePrincipal.user`. O de
    gerente, que vem com a criação, não basta.
  - **Mensagens cortadas:** a primeira linha do erro cortava o motivo.

  → Prove o caminho de quem não é admin com uma identidade sem privilégio de verdade, e com o que ela cria e apaga.
  Leia privilégio pela API de permissões efetivas, não só pelo `information_schema`. Todo caminho que grava pede um
  schema próprio, e todo caminho de app pede quem conceda o acesso do app aos dados. (`governanca/cenario_prova.py`,
  `governanca/cenario.py`, P43)
- **L110** Trocar uma tabela de sistema pela API REST, no caminho N0, mostrou que as duas fontes não são iguais por
  padrão:
  - **Vocabulário:** a API diz `DISABLED`, `ONE_TIME` e `USER_CANCELED`. A tabela de sistema diz `SKIPPED`, `ONETIME` e
    `USER_CANCELLED`.
  - **Cobertura:** a API lista tarefa que nunca começou; a tabela de sistema não lista. A tabela de sistema guarda a
    linhagem de tabelas já apagadas; a API não. Por isso o modelo de dados listava a tabela apagada
    `gold._tmp_paridade_fato_antes` como destino da fato.
  - **Campos que faltam:** a lista de jobs da API não traz a descrição, e a PLT02 reprovou os 13 jobs. O update de
    pipeline não traz o fim, que vem do evento `COMPLETED`, de 2 a 5 s antes do fim na tabela de sistema.
  - **Ritmo:** a API de linhagem limitou a taxa com 8 chamadas em paralelo ("Rate limit exceeded"). Com 3 em
    paralelo e espera crescente, a segunda comparação ainda parou numa tabela depois de 7 tentativas.

  → Antes de trocar a fonte, compare as duas execução por execução, com tolerância declarada só onde a diferença é
  conhecida. Traduza o vocabulário para o da tabela de sistema, para as visões não mudarem. Filtre a linhagem às
  tabelas que existem. Repita as chamadas com espera crescente e, se a API não responder, pare sem gravar modelo pela
  metade. (`sustentacao/gerar_sustentacao.py comparar`,
  `governanca/modelo_dados.py comparar_linhagem`, `conformidade/gerar_conformidade.py --nivel N0`)
- **L113** O teto de cota do loop noturno lia o consumo do dia em `system.billing.usage`. Em 29/11, a cota do Free
  Edition acabou antes das 13:43, com a tabela ainda mostrando só 30,5 DBU no dia. A tabela chega com horas de atraso
  e não enxerga o consumo da manhã: o teto de 70 DBU nunca teria parado nada. Na mesma tarde, a espera do CI
  consultando a cada 5 s ajudou a esgotar a cota de 5.000 chamadas por hora da API do GitHub, que é dividida com as
  outras ferramentas.

  → O que protege a cota é o teste do warehouse antes de começar e o reconhecimento da cota esgotada a cada consulta
  (L01). O teto por `system.billing.usage` fica como proteção extra, nunca como medida. Com a cota como único bloqueio,
  o loop segue só com o que não usa o warehouse; desde 02/12, também quando não consegue ler a carga ou o consumo (L119). Espere o CI de 30 em 30 s.
  (`noturno/noturno.py preflight`, campo `pode_sem_warehouse`, e `noturno/PROMPT.md`)
- **L116** Em 30/11, com o sim do dono, tentamos pôr `project` e `team` no warehouse para fechar a PLT05. O
  `warehouses edit` respondeu "Editing warehouse is not available to free users", e o warehouse ficou como estava. No
  Free Edition, o warehouse não aceita mudança nenhuma, nem de tag: a PLT05 não tem como passar, e o custo dele só se
  divide por rateio de consulta → antes de propor uma correção de plataforma, confirme que o Free Edition deixa fazer.
  Leia a configuração antes (`warehouses get`) e confira depois, para provar que a recusa não deixou nada pela metade.
  (`noturno/rascunhos/C02_C09_PLT05_tags.md`, regra PLT05 em `conformidade/gerar_conformidade.py`)
- **L117** Na noite de 01/12, o loop não rodou às 00:30. Às 00:02, o Mac entrou em "Clamshell Sleep": tampa fechada,
  na bateria. O "manter acordado" do app estava ligado, mas ele só segura a suspensão por inatividade. A tarefa
  agendada disparou quando o Mac acordou, às 06:49, dentro do horário proibido, e o preflight parou sem fazer nada. A
  própria rodada concluiu, errado, que o agendamento estava fora da janela → para saber por que uma noite não rodou,
  leia o `pmset -g log` e o histórico da tarefa antes de mexer no horário. Para o loop rodar, o Mac fica na tomada e
  com a tampa aberta. Uma noite perdida se recupera com uma rodada à mão depois das 07:00, na cota do dia UTC, sem
  tirar cota da noite seguinte. (`noturno/README.md`, limites conhecidos)
- **L124** Em 02 e 03/12, o loop começou às 05:52 e às 05:43, e o preflight parou nas duas, na faixa proibida. O
  `pmset -g log` mostrou a causa da L117: o Mac entrou em "Clamshell Sleep" na bateria às 23:28 e às 23:24. O dado
  novo é que a tarefa não espera a tampa abrir. Ela dispara no despertar de manutenção que o macOS faz sozinho
  (`DarkWake ... rtc/Maintenance`, às 05:52:23 e às 05:43:27), e o Mac volta a dormir em cerca de 45 s. Esse despertar
  cai sempre na faixa proibida, então a rodada atrasada nunca faz nada. Agendar um despertar com `pmset` também não
  ajuda: com a tampa fechada, o Mac volta a dormir em segundos. Em 03/12, o clone ainda tinha mudanças sem commit de
  uma sessão de trabalho, o que o preflight também barra → para o loop rodar, o Mac precisa de tomada e tampa aberta,
  ou o loop precisa sair do Mac. Feche o trabalho do dia com commit antes das 00:30. Compare o início de cada rodada
  com o `pmset -g log` antes de mexer na agenda. (`noturno/README.md`, limites conhecidos)
- **L129** Em 03/12, o loop foi para a nuvem (C23), e três coisas que o Mac dava de graça apareceram. A primeira é a
  hora: o preflight lia a janela no relógio da máquina (`datetime.now().astimezone()`), e na nuvem o relógio é UTC.
  Uma rodada atrasada às 08:00 UTC, que são 05:00 em Brasília, a hora da carga, passaria como rodada manual de 2 horas.
  A segunda é o login: o perfil `dbx-workshop` do Mac é OAuth pelo navegador, que não renova sem gente (no mesmo dia, o
  do Mac venceu: "refresh token is invalid"). A terceira são as ferramentas: a CLI, o `gh` autenticado e as
  bibliotecas do `checar` não vêm na máquina nova → a hora do loop vem de `America/Sao_Paulo` (`FUSO`), e não do
  relógio. O `noturno.py nuvem` prepara a máquina antes do preflight: instala a CLI da release com o SHA-256 conferido,
  monta o perfil a partir dos segredos do ambiente, sem imprimi-los, e diz o que falta. O teste "08:00 UTC é horário
  proibido" guarda a armadilha. (`noturno/noturno.py`, `noturno/TAREFA_AGENDADA.md`)
- **L125** A cota acabou às 21:05 de 02/12, e às 07:43 de 03/12 o warehouse ainda recusava: o `SELECT 1` falhou em 1 s,
  sem gasto. Em 03/12, nenhuma agenda do workspace criou execução. A carga (05:00), a sonda (06:45) e os jobs de
  observabilidade (06:00 e 07:00) ficaram sem run, com a agenda UNPAUSED e nenhuma falha registrada. Os alertas não
  avaliam desde a tarde de 02/12. A
  [documentação do Free Edition](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations) diz só
  que a computação fica indisponível pelo resto do dia e, em casos extremos, pelo resto do mês. Não diz a hora da
  renovação: a meia-noite UTC da L01 era suposição nossa → não prometa hora para a cota voltar; confira com `SELECT 1`,
  que falha sem gastar enquanto ela está esgotada. Agenda que não cria execução não aciona falha nem alerta. Depois de
  uma cota esgotada, confira à mão o `jobs list-runs` da carga e da sonda e refaça o dia por backfill (L103). E veja o
  que gastou a cota antes de passar do limite, porque depois a consulta ao billing também precisa do warehouse.
  (runbook 5.2 de `docs/07_SUSTENTACAO.md`)
- **L139** Parar o processo local não cancela a consulta no warehouse. Em 07/12, uma consulta de sondagem com
  `NOT IN (subconsulta)` (anti join que respeita nulo, lento) foi interrompida no Mac, continuou rodando no warehouse
  e deixou a conferência seguinte na fila (PENDING por mais de 10 minutos). Cancele pela API
  (`/api/2.0/sql/statements/<id>/cancel`, achando o id em `/api/2.0/sql/history/queries` com `RUNNING` e `QUEUED`) e
  prefira `LEFT ANTI JOIN` a `NOT IN`. (`governanca/caso_integrado.py`; CHANGELOG de 07/12)
- **L140** O schema `system.data_quality_monitoring` só aparece depois da primeira varredura de um monitor. Em 07/12,
  antes de ligar o monitor de anomalia na gold, ele não estava em `system-schemas list` e não tinha tabela; concluí
  que o resultado não seria legível por código, e estava errado. A varredura criou `table_results`. Ligue o monitor,
  espere a primeira varredura e só então decida se o resultado entra na visão central. (`dqx_codigo/poc/RESULTADO.md`;
  CHANGELOG de 07/12)
- **L141** Regra copiada em dois scripts se separa. O padrão de nome de coluna com dado pessoal vivia em
  `auditar_metadados.py` (re) e em `gerar_conformidade.py` (RLIKE), com o comentário "mesma regra". Em 07/12, a
  exceção `^nome$` entrou só na auditoria; em 08/12, a LGPD01 acusou o nome dos KPIs como dado pessoal. Antes de
  achar a causa, a coluna foi renomeada para `nome_kpi`, que o padrão `(^|_)nome($|_)` também pega. Confira o padrão
  contra o nome novo antes de renomear, e guarde a regra num módulo só (`governanca/padroes_pii.py`), com um teste que
  reprova a cópia. (CHANGELOG de 08/12; N73)
- **L142** Consulta que passa no SQLite pode falhar no warehouse. A coleta inteira do painel do tuning (N68) usava
  subconsultas escalares correlacionadas, dentro da subconsulta escalar de cada contador do resumo. O teste em SQLite
  passou, mas no warehouse a consulta deu `INTERNAL_ERROR` no otimizador do Spark, e o painel publicado quebrou no
  deploy. Troque a correlacionada por contagens agregadas com `LEFT JOIN` e `coalesce`. E rode o
  `paineis.py conferir --painel <nome>` no arquivo do repositório antes do deploy, não só depois.
  (CHANGELOG de 08/12; `tuning/tuning.py`)
- **L143** A marca de "publicado por inteiro" vale para a chave inteira, não para parte dela. A tabela `publicacoes`
  do tuning tinha coleta e base, mas o painel escolhia só a data: a marca de uma base liberava, no mesmo dia, as
  linhas incompletas de outra. O mesmo vale para o que o framework não conhece: a tarefa que a base acrescentou ao
  `TAREFAS.md` sobrevivia à mesclagem e caía no filtro seguinte, com código 0. Teste o selo com duas bases e o
  plano com uma tarefa de fora do modelo. (rodada de 08/12; N75 e N76)
- **L144** Conferência que compara uma visão com a tabela de sistema que ela lê precisa de corte de data. O
  `system.billing.usage` recebe linhas durante a conferência da FinOps, que leva uns 15 minutos, e duas subconsultas
  do mesmo comando leram momentos diferentes: 35.387 linhas na FOCUS contra 35.389 no billing. A conferência gravada
  com essa diferença derrubou o pilar de operação da maturidade de 3 para 1, com o dado certo (contadas de novo, 35.389
  = 35.389). Compare só até D-2, nos dois lados, e leia o arquivo gravado antes do commit, não só a contagem refeita.
  (`finops/gerar_finops.py conferir`; CHANGELOG de 09/12)
- **L145** Configuração não é medição, e a cópia local não é o Git. A reavaliação de 10/12 achou dois verificadores que
  passavam sem prova: o E9 contava como qualidade medida um YAML com `regras: []`, e a deriva dizia "em dia" quando a
  cópia local, editada sem commit, ficava igual ao workspace divergente. A correção (v1.6.1): o E9 só conta a
  qualidade com a prova de execução (`qualidade_conferencia.json`, com toda regra do YAML) e a deriva compara com os
  bytes do `HEAD`. Verificador que lê o que o agente acabou de mexer pode confirmar o próprio erro; leia a evidência
  gravada pela execução e o que está no Git.
- **L146** No Free Edition, `databricks catalogs create` (API) recusa o catálogo: "Metastore storage root URL does
  not exist. Default Storage is enabled". O SQL `CREATE CATALOG` no warehouse usa o Default Storage e funciona, como no
  `pos_venda` e no `piloto_real` (12/12). Crie catálogo, schema e volume por SQL, com `IF NOT EXISTS`.
- **L147** Regra que muda de versão no catálogo também precisa mudar em cada consumidor escrito à mão. As versões 2
  entraram na barreira e no DQX como código, mas o `definir_regras.py` do Studio continuou com as listas e expressões
  da v1. Assim, desde 11/01/2027, o CANCELADO, o ESTORNO e a multa v2 viraram falso positivo no Studio (C41). E o
  `registro_studio.py aplicar` não teria levado a correção, porque reaproveitava o modelo do Registro pelo nome, com a
  expressão antiga. Leia o início da versão no catálogo e julgue pela data do dado dentro da expressão (sem `filter`,
  C35). Reaproveite o modelo só com nome e definição iguais, e confira antes com `registro_studio.py diferenca`.
  (CHANGELOG de 12/12)
- **L148** Visão sobre o rateio do SQL custa minutos a cada leitura, e a estimativa de cota tem de contar isso. As
  visões executivas do FinOps (`exec_custo_mensal`, `exec_area_usuaria`, `anomalia_impacto`) leem
  `custo_por_projeto_diario`, que lê `custo_sql_por_consulta`: o `query.history` inteiro rateado pelo billing de cada
  hora. Cada leitura levou de 2 a 3 min no warehouse 2X-Small. Uma consulta de conferência que juntava cinco dessas
  visões levou 13 min, e o `sql_util` desistiu aos 10 (o comando terminou no servidor e a cota foi gasta à toa). A
  frente toda gastou 130 min de warehouse, contra os 30 a 40 do plano (12/12). Conferência pesada: uma visão de
  rateio por consulta, `espera` de 30 min, nunca duas conferências ao mesmo tempo no warehouse único, e
  `--sem-contagem` para não repetir o que já passou. Remédio (N106, 12/12): gravar o rateio numa tabela refeita
  nos últimos 3 dias; ler o rateio inteiro caiu de minutos para 2 s. (CHANGELOG de 12/12)

## Custo e FinOps

- **L76** O framework FinOps que já existia (`finops.observability`) quebrou em 19 de 28 visões: a base
  `v_focus_cost_usage` guardou o struct `system.billing.usage.usage_metadata` inteiro, e o struct ganhou campos (de 50
  para 58) → numa visão sobre tabela de sistema, escolha os campos do struct um a um (`usage_metadata.job_id AS job_id`),
  nunca o struct inteiro; o Databricks acrescenta campos sem aviso. (`finops/gerar_finops.py`)
- **L77** Na primeira versão das visões FinOps, 80% do custo ficou sem dono. A causa eram 2.122 consultas de cinco jobs
  que não existem mais em `system.lakeflow.jobs` e não têm nome no billing → atribua em camadas: tag, nome da origem
  (job, espaço Genie, painel) e, quando a origem não tem nome, o texto da consulta (catálogo citado). Confira sempre quanto
  sobrou sem dono antes de mostrar o custo por time. (`custo_sql_por_consulta`) *Correção de 23/11/2026: os cinco
  "jobs" eram os jobs ocultos dos 5 alertas SQL do bundle de observabilidade (L79).*
- **L78** As 249 perguntas de novembro aos espaços Genie do pós-venda vieram todas pela API (as avaliações
  automáticas); o uso por pessoas foi zero → meça a adoção pelo canal UI e pelo painel publicado; contar todos os
  eventos mede os testes, não as pessoas. (`uso_genie_diario`, `uso_paineis_diario`)
- **L79** Os 5 alertas SQL do bundle de observabilidade (API `alerts-v2`) rodam como jobs ocultos: não aparecem em
  `databricks jobs list`, `jobs get` responde "does not exist" e a API antiga (`databricks alerts list`) volta vazia.
  Eram eles as consultas "sem dono" da L77: US$ 816,20 desde julho. Só o alerta de hora em hora custou US$ 29,73 em 7
  dias, porque cada disparo acorda o warehouse, que fica ligado até o auto-stop → procure alertas com
  `databricks alerts-v2 list-alerts`; ligue consulta a alerta por `system.query.history.query_source.alert_id`; limite
  a agenda a poucos disparos por dia. (`conformidade/gerar_conformidade.py alertas`, regra PLT06)
- **L115** Em 30/11, 22 views de outros donos não respondiam (USO03): 2 views base guardavam o struct `usage_metadata`
  inteiro (L76), e as outras 20 dependiam delas. Recriar só a base não prova que as 20 voltam, e não podíamos gravar
  nos schemas de outro dono → prove o conserto sem gravar nada: passe cada definição por `DESCRIBE QUERY`, com as
  dependências quebradas trocadas por CTEs que trazem a definição delas (o CTE tem precedência sobre a tabela de mesmo
  nome). Entregue o conserto com `WITH SCHEMA EVOLUTION`, para a view acompanhar a origem e não quebrar de novo. Em
  view temporária a cláusula é recusada (`TEMPORARY_VIEW_WITH_SCHEMA_BINDING_MODE`), mas isso mostra que a sintaxe é
  reconhecida. (`noturno/rascunhos/conserto_views_billing.sql` e `prova_conserto_views.json`)
- **L121** O alerta de queries lentas rodava de hora em hora e a consulta olhava só a última hora
  (`INTERVAL 1 HOUR`). Espaçar só a agenda para 4 disparos por dia deixaria 18 das 24 horas sem ninguém olhando, e o
  alerta continuaria "verde". E mudar pela API um recurso de bundle cujo código não está à mão cria deriva: o job
  passa de `UI_LOCKED` a `EDITABLE`, e o próximo `bundle deploy` do dono desfaz a mudança → ao espaçar um alerta, mude
  a janela da consulta junto, para que as janelas cubram o dia sem buraco e sem sobreposição (a cada 6 horas, janela
  de 6 horas). Guarde o antes, registre a deriva e leve a mudança ao código do bundle quando ele aparecer. (alerta
  `250698304652420` e job `316828174679371`, 02/12; CHANGELOG de 02/12)
- **L122** Para criar as políticas de uso serverless (antes "budget policies"), a API respondeu "Not Found" em
  `/api/2.0/budget-policies` e em `/api/2.1/budget-policies` no workspace: a API é de conta
  (`/api/2.1/accounts/{id}/budget-policies`), e o Free Edition não dá acesso à conta. As tags de job e pipeline também
  não alcançam o app, que não tem tag, nem o notebook serverless da pessoa → crie a política pela tela (Settings >
  Compute > Serverless usage policies), gere o passo a passo a partir do arquivo de tags, para os valores não
  divergirem, e leia o ID efetivo pela API de um job vinculado pela tela. A trava do vínculo só liga quando o ID entra
  no arquivo. (`governanca/tags_obrigatorias.py politicas` e `inventario`, 02/12)
  Em 09/12: a tela existe no Free Edition, mas o console recusa agente de navegador ("Automated browser control
  detected"), e as rotas `usage-policies` e `budget-policies` do workspace seguem em "Not Found" → a criação é sempre
  manual, pelo dono; o agente prepara os valores e grava os IDs depois.

## Dados e pipeline

- **L07** Defeitos injetados de propósito tornam a demonstração de qualidade convincente → planeje os incidentes por semana
  (linha de base, avisos, erros barrados, erro que vaza, recuperação).
- **L08** Regra fora da barreira vaza e reaparece como chave órfã na fato → toda condição que torna o dado inutilizável é regra de erro na silver.
- **L09** Chave substituta sequencial quebraria a fato histórica → use `xxhash64(chave de negócio)`.
- **L10** Saldo de carteira é semiaditivo (uma linha por dia) → nunca some dias; use fechamento, média diária ou uma data.
- **L11** A simulação não baixa pendências por perda, então a carteira só cresce → diga isso na demonstração; não confunda com tendência real.
- **L82** A guarda de idempotência do gerador de eventos usava `data_evento NOT IN (SELECT DISTINCT data_extracao FROM
  bronze)`. Bastaria uma linha com `data_extracao` nula na bronze para o `NOT IN` virar NULL e nenhuma carga futura
  inserir nada, sem erro → em `NOT IN` com subconsulta, filtre os nulos (`WHERE data_extracao IS NOT NULL`) ou use
  `NOT EXISTS`. (`carga_diaria/gerar_carga.py`)

- **L100** A validação de 26/11 testou a unicidade de toda chave declarada e achou a PK da ponte
  `gold.bridge_apolice_cobertura` falsa, **com RELY**: 29 linhas repetidas.
  - A causa é o produto de teste `VIDA_QA_COB_DUPLICADA`, que põe a mesma cobertura como principal e adicional. Ele
    chegou com as semanas carregadas em 23/11.
  - O `aplicar_rely.py verificar` recusaria, mas só roda na hora de aplicar o RELY.
  - Com RELY falso, o otimizador pode eliminar junção e agregação contando com uma unicidade que não existe, e o número
    sai errado sem erro nenhum.
  → A PK passou a ser o grão real (`apolice_sk, cobertura_sk, papel_cobertura`). Chave com RELY se reconfere depois de
  cada carga: desde 26/11, a tarefa `chaves` do job diário da sonda testa as 115 chaves e falha se uma PK do Unity
  Catalog repetir.
  (`governanca/aplicar_rely.py`, `carga_diaria/gerar_carga.py`)


- **L102** A fato histórica apagava as fotos do intervalo (`DELETE`) e as regravava (`INSERT`) em duas transações.
  - Como a gold já tinha fotos até 09/01/2027, a carga das 05:00 apagava e regravava todo dia uma foto que existia (25 a
    28/11, pelo `_carga_ts`).
  - Uma falha no `INSERT`, por exemplo por cota esgotada (L01), deixava o dia sem foto para painel, Genie e Power BI até
    o reprocessamento.
  → Troca de intervalo numa tabela Delta se faz numa transação só: `INSERT INTO ... REPLACE WHERE <intervalo>`. Quem lê
  vê a versão antiga até a nova entrar, e linha fora do intervalo faz a gravação falhar sem gravar nada.

  O padrão reincidiu fora da fato, nas revisões de 03/12 e 04/12 (N42 e N43):
  - o `publicar` do tuning apagava a coleta e a regravava em duas instruções, e uma falha no `INSERT` deixava 0 das
    240 colunas;
  - a exportação dos históricos trocava os CSVs um a um, e uma queda no meio deixava 1 CSV novo e 5 antigos, que a
    conferência aprovava. O lote acima de 1 MB, reprovado, ainda virava o ponto de retomada.

  A mesma regra vale para arquivos: o lote se confere na pasta temporária e entra trocando a pasta inteira.
  (`carga_diaria/gerar_carga.py`, `tuning/tuning.py`, `governanca/exportar_historicos.py`; ensaio em
  `carga_diaria/ensaios/fato_atomica.py`)
- **L103** O gerador de eventos escolhia as parcelas candidatas contando 8 parcelas para trás a partir da data final do
  intervalo, e só depois filtrava pela data do evento.
  - Por dia, funcionava. Num lote de mais de ~7 meses, as primeiras parcelas mensais saíam da janela.
  - De 19/05/2026 a 21/02/2027 num lote só, faltariam 82.268 eventos NOVA, 89.520 ATUALIZACAO e 53.657 BAIXA (cerca de
    11%). Os dados carregados não foram afetados: o maior lote foi de 6 meses.
  → A janela de candidatas vem do intervalo inteiro: do início menos o prazo do último evento possível
  (`DIAS_MAX_EVENTO`, 90 dias) até o fim. Para provar, compare o lote longo com a soma de lotes curtos, e a carga de um
  dia com a de antes.
  (`carga_diaria/gerar_carga.py`, ensaio em `carga_diaria/ensaios/janela_parcelas.py`)
- **L111** A entidade Pagamento (e a `mv_recuperacao`) lia os eventos BAIXA da silver direto, sem passar pelas dimensões.
  O total batia com a fato nova das baixas, mas 535 das 384.241 baixas tinham rótulo diferente do que a fato snapshot usa
  para a mesma pendência (contagem de 28/11):
  - 267 com forma fora do cadastro (`VALE_REFEICAO`, `TRANSFERENCIA_INTERNACIONAL`, `CRIPTOMOEDA`), que a carteira mostra
    como `NAO_CADASTRADA`;
  - 129 com motivo fora do cadastro e 85 com faixa malformada (`01-15`, `SEM_FAIXA`, `07_ACIMA_365` para 1 a 60 dias);
  - 38 com produto e 13 com canal do evento diferentes da dimensão.

  São os incidentes de propósito, que a barreira deixa passar com aviso. Cada fato mostrava um rótulo, e o mesmo
  incidente aparecia de um jeito no saldo e de outro na recuperação.
  → Toda entidade e toda metric view leem a fato com as dimensões conformadas, e as duas fatos calculam as chaves pela
  mesma regra (faixa por `regras.faixa_atraso`, forma e motivo órfãos rotulados `NAO_CADASTRADA` e `NAO_CADASTRADO`).
  Antes de trocar a fonte, compare as duas coluna a coluna e explique cada diferença: aqui o total ficou igual, e só os
  rótulos mudaram. (`governanca/gerar_ontologia_sql.py`, `carga_diaria/gerar_carga.py`)
- **L112** A fato snapshot grava com `INSERT INTO ... REPLACE WHERE ... SELECT` **por posição**, e a tabela já existe com
  34 milhões de linhas. Uma coluna nova no meio do `CREATE` não mudaria a tabela (`IF NOT EXISTS`), e o `SELECT` gravaria
  cada valor na coluna seguinte, sem erro quando os tipos casam.
  → Coluna nova numa fato que existe vai no **fim**, igual no `CREATE`, no `ALTER TABLE ADD COLUMNS` (guardado por "se
  ainda não existe") e no `SELECT`. As fotos antigas recebem o valor por um `MERGE` pela chave primária, que só toca as
  colunas novas. Para provar, compare a assinatura das colunas antigas (`sum(hash(...))`) antes e depois.
  (`carga_diaria/gerar_carga.py`)
- **L120** As dimensões de versão (SCD2) são recriadas inteiras a cada carga, e a chave de cada versão é
  `xxhash64(id, dia em que a versão começa)`. Um evento atrasado que antecipa esse início troca a chave. A fato grava a
  chave vigente no dia e só regrava o intervalo da carga: as fotos de fora ficam com a chave que saiu da dimensão, e a
  consulta por perfil histórico perde a linha, sem erro (achado 1 da reavaliação de 02/12).
  → Quando a fato guarda a chave de uma dimensão recalculada, confira a fato **inteira** depois de cada carga:
  - só com junção por igualdade: a chave gravada existe, é do mesmo dono e cobre o dia da foto; a nula só vale antes da
    primeira versão do dono;
  - corrija por `MERGE` só as linhas incoerentes, com a junção por vigência restrita a elas;
  - confira de novo e falhe a tarefa se sobrar alguma, ou se a conferência não viu todas as linhas da fato.

  Uma chave estável (sem o dia de início) evitaria o problema, mas trocaria todas as chaves já gravadas.
  (`carga_diaria/coerencia_versoes.py`, notebook 30, `carga_diaria/ensaios/coerencia_versoes.py`; CHANGELOG de 02/12)

- **L127** Em 03/12, o dono trouxe um notebook e um painel que ranqueiam o uso das colunas para tabelas com mais de 32
  colunas. Na triagem (L41):
  - o `ALTER` gerado listava em `delta.dataSkippingStatsColumns` só as colunas de fora da janela. A propriedade
    substitui as 32 primeiras: a tabela perderia a estatística das colunas que hoje podam e das chaves de clustering;
  - a janela era medida por `ordinal_position <= 32`. A documentação de `information_schema.columns` diz que a posição
    começa em 0 numa página (AWS) e em 1 em outra (GCP); a API do Unity Catalog conta de 0. O
    `analisar_origens.py` contava de 1 (`> 32`) e deixaria de fora a 33ª coluna se a posição começar em 0;
  - a tabela era achada por `instr` do nome no texto da consulta, e `schema.tabela_2` contava para `schema.tabela`;
  - as 3 origens do pos_venda têm 74, 91 e 97 colunas, com otimização preditiva e `CLUSTER BY AUTO`. A otimização
    preditiva pode pôr estatística em coluna depois da 32ª (`DATA_SKIPPING_COLUMN_SELECTION`).

  → A lista de estatística é conservadora: o que já tinha estatística, mais as colunas usadas fora da janela, mais as
  chaves de clustering, seguida de `ANALYZE ... COMPUTE DELTA STATISTICS`. A posição se conta a partir da menor
  posição da tabela. O nome da tabela se casa com limite de palavra, depois de tirar comentários e literais. Com
  otimização preditiva, confira o histórico dela antes de fixar a lista à mão. (`tuning/tuning.py`:
  `lista_estatistica`, `analisar_tabela` e `padrao_tabela`; `governanca/analisar_origens.py`)

## Qualidade e DQX Studio

- **L12** O dry run com amostra lê as primeiras N linhas, não uma amostra aleatória → avalie janelas com todas as linhas.
- **L13** Uma view de janela por camada, apontada por tabela de controle, dá um destino estável e um histórico semana a
  semana no Studio. (`carga_diaria/janela_avaliacao.py`)
- **L14** Regra mapeada na tabela errada gera falso positivo (pk única em view de eventos) → mapeie regras pelo grão real e
  marque as execuções afetadas.
- **L15** Regras de tabela única (API antiga) não aparecem no menu do Studio → use o Registro de Regras e tabelas monitoradas.
- **L16** `skip_duplicates` funde modelos de severidades diferentes, e regras antigas na mesma tabela travam o Registro →
  crie sem deduplicação e remova as antigas com backup. (`dqx_studio/regras/registro_studio.py`)
- **L17** A nota da tabela só aparece após `refresh-scores` → chame o recálculo no fim de toda execução pela API.
- **L18** Token expira no meio de processos longos → o cliente da API renova em 401 e repete. (`dqx_studio/regras/carregar_regras.py`)
- **L19** O Lakebase do Studio desliga com a cota → `spec.disabled=false` no endpoint e reinício do app.
- **L20** Execuções extras (Registro) apareceram como "semana 6" no painel → identifique a origem das execuções
  (`registry_rule_id`) e mantenha checagens de consistência no script de teste do painel.
- **L43** O agendador do DQX Studio roda dentro do app; no Free Edition o app para sozinho após 24 h e o agendamento não
  dispara → o job diário termina ligando o app (`40_ligar_dqx_studio`). Teste o agendamento com um disparo real
  (cron para daqui a 3 minutos), não só a configuração.
- **L44** Agendar uma tabela monitorada já concede SELECT aos service principals do agendador (que leem sem o token do
  usuário); confira antes com `schedule-grants/preflight`. Execuções agendadas aparecem com `run_type = 'scheduled'`
  e `requesting_user = 'scheduler'`.
- **L83** As dimensões pegam o evento mais recente de cada entidade. Um defeito injetado num produto, ponto de venda ou
  corretor que já existe estragaria a dimensão inteira dessa entidade, e com ela os painéis → nos incidentes de
  demonstração, o defeito de entidade compartilhada vai num código novo (`VIDA_QA_*`, `PV_QA_*`, `COR_QA_*`); só
  clientes e apólices, que são individuais, recebem o defeito no próprio cadastro. (`gerar_carga.py`, I31 a I33)
- **L84** Cerca de 40 regras do DQX Studio ficam em zero mesmo com os incidentes, porque são garantias da arquitetura:
  a barreira tira os erros antes da silver e a fato recalcula faixa, multa, juros, total e tentativas pelas funções de
  regra. Exemplos: chave única, chave substituta não nula, `dim_data` e a faixa "Vence hoje" → zero nessas regras é
  prova de que a barreira e o recálculo funcionam, não falta de dado. Os exemplos delas ficam na quarentena e na
  bronze. (`dqx_studio/demo/ROTEIRO.md`)
- **L88** No DQX 0.17.2, a checagem `is_in_list` com valores de texto em `allowed` (`MENSAL`, `TRIMESTRAL`…) falhou com
  `UNRESOLVED_COLUMN`: a biblioteca leu cada valor como nome de coluna, e o job do DQX como código parou na primeira
  execução → domínio fechado de texto vai em `sql_expression` com `IN`, com o `coalesce` que define o nulo; e rode o
  modelo numa janela conhecida antes de ligá-lo na carga. (`dqx_codigo/checks_pendencias.yml`)

- **L149** No DQX 0.17.2, a checagem de esquema que o gerador de contrato cria (`has_valid_schema` com `strict: true`)
  reprova todas as linhas de toda tabela que tem coluna obrigatória: o modo estrito compara também a nulidade, e o
  esquema esperado vem de um DDL em texto, sem `NOT NULL`, em que toda coluna é anulável. Nas 20 tabelas da gold, a
  única reprovação era essa (a chave `NOT NULL` contra o esperado anulável). Gere com
  `strict_schema_validation=False`: o modo permissivo confere nome e tipo, e a obrigatória já vira `is_not_null`.
  Antes de aplicar checagem gerada, rode uma vez e confronte com uma contagem direta. (CHANGELOG de 13/12)
- **L150** App do AppKit que consulta como a pessoa (`.obo.sql`) não compila no Databricks se a conta do app não lê
  o catálogo. O `prebuild` roda `appkit generate-types` no build, como a conta do app, e o `DESCRIBE QUERY` falha com
  `INSUFFICIENT_PERMISSIONS`. Dar o catálogo à conta do app desfaria a governança. A saída: gerar os tipos na máquina
  de quem desenvolve, com o perfil dela, enviar `shared/` e tirar o `generate-types` do `prebuild`. No mesmo deploy:
  projeto em pasta ignorada precisa de `sync.include` (L74), e o AppKit 0.84 deita a barra sem `orientation` e só
  empilha área na vertical. Visto em 15/12, na R2 do painel React (`painel-carteira`).
- **L151** Teste verde não prova que o portão barra. Em 16/12, 20 mutantes tiraram uma trava por vez da fábrica, do E9
  e do catálogo de qualidade, e 6 passaram com todos os testes verdes: o `status` da fábrica saindo com 0 no
  `BLOQUEADO`, as 4 travas do `antes_depois.py checar` e a versão de regra só proposta contando como medida. Os testes
  chamavam as funções, e quem barra é o comando, pelo código de saída. Para cada trava, escreva o mutante que a tira e
  veja o teste reprovar. (`governanca/mutantes.py`)
  Nos módulos, na maturidade e no brief, 53 de 78 passaram. Um caso da maturidade ("sem P0 não atende") passava porque a
  pasta do teste não tinha o catálogo: deu "sem fonte", não "não atende". Teste cada critério com uma fonte boa, que
  atende, e com a mesma fonte estragada num ponto só.
- **L152** Coluna nova na gold pode ficar sem descrição e ainda acusar dado pessoal por engano. Em 13/12, a carga criou
  7 colunas na `dim_data` com `ALTER TABLE ... ADD COLUMNS`, sem comentário. O texto estava no dicionário, mas ninguém o
  gravou. A conferência da entrega registrou só "0 tabelas sem descrição", e a conta das colunas não foi olhada. Uma
  delas, `nome_feriado`, casou com o padrão de nome de pessoa. O quadro de maturidade, parado desde 09/12, não mostrou
  nada. → Depois de criar coluna: grave a descrição, rode a auditoria, leia também as colunas sem descrição e "PII sem
  tag", e refaça o quadro. Exceção ao padrão de dado pessoal é o nome exato (`^nome_feriado$`), com teste.
  Desde 16/12, o notebook 20 da carga leva a descrição do dicionário no próprio `ALTER TABLE`, e avisa em
  `sem_descricao` a coluna que o dicionário não tem (`carga_diaria/ensaios/descricao_coluna_nova.py`).
  (`governanca/padroes_pii.py`, `governanca/descricoes_colunas.py`; CHANGELOG de 16/12)
- **L95** No ensaio de vigência (26/11), o DQX 0.17.2 aceitou duas checagens com o **mesmo nome** e `filter`
  complementares pela data do dado, e o resultado de cada linha trouxe o `user_metadata` da versão que a julgou. A
  versão 1 reprovou 105 eventos e a versão 2, 68; as 15 checagens bateram com a mesma conta em SQL → para versionar
  uma regra no tempo, não troque o nome (ele é o motivo estável, P09): use `filter` pela data do dado e a versão no
  `user_metadata`. Antes de confiar, rode o modo `ensaio`, que não grava nada, e compare com SQL.
  (`regras/catalogo/gerar_catalogo.py ensaio`, `dqx_codigo/aplicar_dqx.py`)


- **L105** A última tarefa da carga diária (`ligar_dqx_studio`) chamava `apps.get("dqx-studio")` sem condição.
  - Num workspace sem o Studio (a trilha A, P38), e no roteiro de reconstrução, que faz o backfill antes de instalar o
    app, a carga publicava os dados e terminava com erro.
  → Tarefa que depende de uma peça opcional recebe a escolha por variável do bundle (`trilha_dqx`). O padrão é o que
  roda em qualquer workspace (A); sem a peça, a tarefa registra e termina com sucesso. Com a peça escolhida e ausente,
  a tarefa falha com a instrução do que fazer.
  (`carga_diaria/databricks.yml`, `carga_diaria/gerar_carga.py`)
- **L130** Em 04/12, a cota tinha voltado: a carga das 05:00 rodou, e a tarefa `40_ligar_dqx_studio` subiu o app às
  05:15. O endpoint do Lakebase do Studio, porém, seguia desligado desde a cota de 02/12 (L19). O app aparecia
  `RUNNING` e o `/api/health` respondia ok, mas toda rota `/api/v1/*` voltava 503 "DQX Studio setup is required". A
  tarefa ligava o app e não religava o endpoint, então a avaliação das 06:30 ficaria sem banco → a tarefa passou a
  conferir o `disabled` do endpoint (variável `lakebase_studio` do bundle, vazia por padrão), religá-lo quando a cota
  o desligou e reiniciar o app que subiu sem banco; sem religar em 10 min, ela falha e aponta o runbook. Prove o
  Studio por uma rota de dados (`GET /api/v1/registry-rules`), nunca pelo `/api/health`. (`carga_diaria/gerar_carga.py`,
  runbook 5.7 de `docs/07_SUSTENTACAO.md`)

## Governança e metadados

- **L21** `CREATE OR REPLACE TABLE ... AS SELECT` mantém descrições e tags; `CREATE OR REPLACE VIEW` apaga tags, tags de
  coluna e Wiki (descrições de `SELECT *` sobrevivem por herança) → views recriadas por job passam por
  `garantir_view`, que só recria se a definição mudou e devolve a governança. (`carga_diaria/views_preservadas.py`)
- **L138** View nova não recebe tags só com `aplicar_semantica.py`: o plano de tags sai da auditoria gravada
  (`auditoria_metadados.json`), então rode `auditar_metadados.py` antes. E o `--so-tags` regravava
  `semantica_aplicada.json` sem domínio, subdomínios e Wikis. Desde 07/12, uma rodada só de tags mantém o registro.
  (`governanca/aplicar_semantica.py`; P51, CHANGELOG de 07/12)
- **L22** Tags de coluna de view não podem ser gravadas por SQL → use a API de entity tag assignments.
- **L23** Views com colunas calculadas não herdam descrição → descreva por código depois de criar. (`dqx_studio/painel/descricoes_painel.py`)
- **L24** Tags com acento funcionam, mas SQL exige o nome exato e a API pede `%2F` para a barra do subdomínio.
- **L25** Pages atômicas com seção "Como validar" geram as perguntas de avaliação da Genie.
- **L26** Camada de negócio deve cumprir o que promete (sem identificadores pessoais) → audite PII também nas views de
  ontologia. (aplicado em 21/11: `cliente_id` fora de `pendencia` e `pagamento`)
- **L45** Governed tag criada sem lista de valores recusa qualquer valor ("Allowed values: []") → defina os valores
  permitidos na política da tag antes de aplicar (`garantir_valores_tag` em `aplicar_semantica.py`).
- **L42** Views criadas com lista de colunas e `COMMENT` perdem essas descrições se recriadas só com `AS consulta` →
  recrie com o DDL completo: `garantir_view(..., ddl=...)`. (`carga_diaria/views_preservadas.py`)
- **L47** Valor recém-incluído na lista de uma governed tag leva alguns segundos para valer: a primeira gravação falhou com
  "not an allowed value" → depois de mudar os valores da política, espere e repita (`aplicar_tag` tenta 4 vezes).
- **L53** A auditoria lia ~3.500 tags uma a uma pela API, levava 15 min e, quando a API recusava por limite, contava a
  coluna como "sem tag" (147 falsos "dado pessoal sem tag") → leia em lote pelo `information_schema` e trate falha de
  leitura como "não lida", nunca como ausência. (`auditar_metadados.py`)
- **L54** `COMMENT ON COLUMN` funciona em materialized view de pipeline, mas comandos simultâneos no mesmo objeto falham
  com `CONCURRENT_UPDATE` → paralelize entre colunas com nova tentativa para esse erro (`aplicar_descricoes.py`).
- **L55** Marcar dado pessoal só nas camadas "oficiais" deixou CPF, RG e endereço sem tag em 6 schemas antigos que
  continuavam consultáveis → a marcação segue o dado, não a camada: todo schema no catálogo entra no plano de tags de dado
  pessoal (`tags_dado_pessoal` em `aplicar_semantica.py`). A nota de prontidão não muda com isso.
- **L80** As tabelas internas que o Lakeflow cria (`__materialization_*` e `event_log_*`) aparecem no `information_schema`
  como tabelas `MANAGED`, sem descrição nem tags. Na primeira rodada da conformidade, elas renderam 382 colunas "sem
  descrição" e 126 colunas "de dado pessoal sem tag". Todos eram falsos positivos → separe as tabelas internas (papel
  `interno`) antes de contar, porque são do pipeline, não do domínio. Pelo mesmo motivo, confira se a regra por nome
  de coluna não pega nome de métrica ("CPF inválido"). (`conformidade/gerar_conformidade.py`, `INTERNO` e `NAO_PII`)

- **L96** Em 26/11, a regra de frescor (USO01) passou a acusar as 3 tabelas de catálogo da ontologia (`entidades`,
  `glossario`, `relacoes`), que estavam com `atualizacao=diaria` mas só mudam quando a ontologia muda. Em 24/11 a regra
  passava só porque elas tinham sido reescritas 2 dias antes, e concluímos cedo demais que não havia o que corrigir →
  declare `sob_demanda` em toda tabela que não é escrita pela carga, e confira o frescor de novo depois de 2 dias, não
  no mesmo dia da mudança. Vale também para a otimização (OTM01): o Predictive Optimization não age em tabela sem
  escrita, e as 2 tabelas novas do catálogo de regras derrubaram a regra para 87,2%. Desde 26/11, a OTM01 não conta as
  tabelas `sob_demanda`. (`ATUALIZACAO_TABELA` em `governanca/ontologia.py`; OTM01 em `conformidade/gerar_conformidade.py`)
- **L114** A conformidade tirava os catálogos de sistema com `NOT IN` pelo nome exato. Os catálogos internos têm
  sufixo, como os dos painéis Lakeview (`__databricks_internal_...`), e passavam pelo filtro. Em 30/11, 16 ativos
  deles apareciam na DOC01 como "sem descrição, de outro dono", e iam virar pedido a um dono que não existe → filtre
  catálogo interno por prefixo (`startswith`), nunca pelo nome exato. Antes de abrir pendência para outro dono, conte
  por catálogo e confira se o dono existe. (`fora()` em `conformidade/gerar_conformidade.py`)
- **L123** No ensaio da verificação de linhagem (02/12), a linhagem de `bronze.pagamentos_pendentes_eventos` não
  trouxe 7 dimensões da gold (`dim_data`, `dim_cobertura`, `dim_faixa_atraso`…). Elas vêm de outras fontes
  (calendário e tabelas de referência), e a comparação as mostrava como "novas sem par". Na primeira rodada, o
  assessment também deu 3 falsos positivos:
  - cobrou metric view da ponte;
  - aceitou a vigência de negócio da apólice (`data_inicio_vigencia`) como SCD2 e não viu o tipo 7 de `dim_cliente`;
  - marcou `cobertura_principal_nome` como dado pessoal.

  → A linhagem de uma base mostra só o que desce dela. Ao comparar, leia o schema existente inteiro e marque o que
  está fora da linhagem. Rode toda checagem nova primeiro no domínio conhecido, onde a resposta certa já se sabe,
  antes de levá-la a uma base nova. (`governanca/linhagem_base.py`, `specs/ensaio_pos_venda_linhagem/`)

- **L133** Em 05/12, o `aplicar` das permissões da Genie (C01) criou o grupo pela API SCIM do workspace e parou na
  primeira permissão do Unity Catalog: "Could not find principal". Duas causas:
  - o grupo criado pela API do workspace é **local**, e o Unity Catalog só aceita grupos da conta. Este perfil não
    alcança a API da conta (`account groups list` → "Not Found");
  - a busca com `groups list --filter 'displayName eq "…"'` devolveu vazio com o grupo existente. Rodar de novo
    criaria um segundo grupo com o mesmo nome.

  Depois, o dono tentou criar o grupo da conta pela tela de administração, e ele não apareceu: a tela de grupos deste
  Free Edition só mostra grupos de origem Sistema e Workspace.

  → Dê acesso por grupo mesmo assim: a pessoa só entra no grupo do workspace, que vale direto no warehouse e nos
  espaços Genie. No Unity Catalog, enquanto não houver grupo da conta, um script lê os membros do grupo e repassa a cada
  um as permissões, e aponta quem tem permissão sem estar no grupo. Para achar um grupo, liste todos e compare o nome
  no código. (`governanca/acesso_genie.py`)

- **L135** Em 06/12, a descoberta guiada (T1.2) rodou no piloto C08, uma base fictícia de crédito com 16 defeitos
  plantados e gabarito. Na primeira rodada, achou 10. O mesmo script tinha passado no pos_venda no dia anterior, porque
  a base de origem do framework só tem os defeitos que o framework já procura. Não viu:
  - o órfão de cliente: o cadastro tinha duplicata, então não tinha chave única para servir de destino;
  - o prazo negativo: só o dinheiro era checado;
  - a data guardada em texto, com dois formatos misturados.

  Também fez ruído: chamou de incoerência o vencimento no futuro e perguntou por uma identidade parcial que vale em só
  75% das linhas.

  → Prove a descoberta numa base que o framework não conhece, com defeitos plantados e um gabarito que o agente não lê
  antes de rodar, e meça o acerto. Depois de cada falta, uma regra com teste. Na segunda rodada, 16 de 16; um 17º, que faltava no
  gabarito (pagamento no futuro), só apareceu numa regra do G4.
  (`specs/aplicar-base-bruta/base_ficticia.py`, `specs/piloto_credito/CONFERENCIA_T12.md`)

- **L137** Em 06/12, a T7.3 do piloto C08 ia rodar a conformidade, e ela só media as tabelas do catálogo `pos_venda`:
  o nome estava fixo no gerador, em 29 pontos. O resultado sairia verde sem olhar uma tabela do piloto. Só as regras de
  plataforma (jobs, warehouses, alertas) já cobriam o workspace. No mesmo caminho, a sonda das views grava o nome de
  todo catálogo, e o export semanal de históricos levaria o nome real do catálogo do piloto para o Git (R10).

  → O escopo das regras de domínio sai da tag `domain` dos schemas (visão `escopo_dominios`), nunca do nome do
  catálogo; o domínio novo entra com `tag_domain` em `governanca/dominios.py`. O export troca o catálogo pelo apelido,
  achando-o pela mesma tag, sem depender do mapa local. Depois do `aplicar`, as 27 regras do pós-venda deram o mesmo
  da linha de base, e as diferenças tinham causa conhecida. (`conformidade/gerar_conformidade.py`,
  `governanca/exportar_historicos.py`)

## Camada semântica (metric views)

- **L27** O semiaditivo `last` usa o último dia **de cada fatia**: fatias que somem antes do fim do período ficam com o último
  saldo → valide a soma das fatias contra o total no grão do consumo (produto × canal bateu; com forma de pagamento sobrou R$ 240,33).
- **L28** O `offset` do mês anterior só enxerga fora do filtro quando o filtro é na dimensão de mês da janela.
- **L29** Acumulado ordenado por dia respeita o filtro de mês; ordenado por mês, não → YTD por mês resiste ao filtro.
- **L30** Ranking (`RANK() OVER`) não pode ir na mesma consulta que medidas de janela (`SCALAR_SUBQUERY_TOO_MANY_ROWS`).
- **L31** Recriar metric view apaga tags e Wiki → rode `aplicar_semantica.py` e republique as Wikis depois.
- **L32** Campo sem descrição confunde a IA ("CPF inválido" lido como dado pessoal) → descreva todo campo de metric view. (`DESCR` em `gerar_ontologia_sql.py`)
- **L72** A visão por trás da metric view da carteira junta 9 dimensões, e sem `RELY` o plano lê todas, mesmo numa
  pergunta só sobre o saldo por dia → declare `RELY` nas chaves primárias depois de provar unicidade e ausência de nulos
  (o Databricks não valida); deixe as estrangeiras sem `RELY` quando houver órfãs. Não existe `ALTER CONSTRAINT`: remova a
  PK e declare de novo; o `CASCADE` apaga as FKs que apontam para ela, então recrie-as no mesmo script. Resultado: 9 → 0
  junções, resultado idêntico. (`governanca/aplicar_rely.py`)

- **L153** Numa metric view, `semiadditive: last` usa o último dia **de cada grupo da consulta**, não o da carteira. Em
  16/12, o fechamento de janeiro por regional trazia R$ 9,47 em "Regional não identificada", que só existiu até o dia 15,
  e a foto mais recente era a do dia 17. O total sem corte estava certo, e por isso nenhuma conferência de KPI pegou.
  → calcule o último dia da carteira com `partition: exclude` em todas as dimensões que não são de tempo e devolva 0 quando
  o grupo não tem esse dia. Confira medida de saldo também por corte, não só no total. Corrigido nas três medidas de
  fechamento e início e, depois, nas seis de `mv_recuperacao` que fecham no último dia, mês ou ano.
  → 0 só vale para saldo e período inteiro. Numa janela móvel (7 ou 30 dias), o grupo que parou há pouco ainda tem valor:
  some as linhas contadas até a última baixa de todas e, num período passado em que não dá para calcular, deixe vazio.
  (`governanca/gerar_ontologia_sql.py`, `CORTES`, `CORTES_RECUPERACAO` e `conferir_cortes`)

## Genie

- **L33** Instruções curtas e específicas (desambiguação, período, semiaditivo, privacidade) com menos de 2.000 caracteres funcionam melhor.
- **L34** Valide todo SQL de exemplo e de avaliação no warehouse antes de publicar o espaço.
- **L35** Compare o resultado inteiro, não só o primeiro número, para não ter falso negativo.
- **L36** Ao mudar a semântica, atualize os gabaritos: a avaliação oficial reprovou respostas certas com gabarito antigo.
- **L37** Mudar o tipo de uma dimensão (`timestamp` → `date`) mudou o comportamento da Genie (filtro pela semana truncada) →
  rode a avaliação completa após qualquer mudança de tipo e corrija com descrição do campo e exemplo de SQL.
- **L38** Mês incompleto distorce variação de fluxo → compare só meses completos (o painel usa `ultimo_mes_completo`).
- **L73** A régua de 12 itens do Genie Workbench (genie-agent-scanner) só conta as descrições de coluna gravadas no
  próprio espaço e ignora as do Unity Catalog, que a Genie usa; os itens 11 e 12 exigem uma rodada de otimização do
  Workbench → sem o app o teto é 10/12; trate o item 3 como falso positivo quando o catálogo está descrito, e não
  duplique descrições só para a régua. (`governanca/genie/scanner/TRIAGEM.md`)
- **L87** Na reconferência de 24/11, com os dados até 09/01/2027, a Genie acertou 28 de 29. A que errou foi "saldo em
  cobrança externa por produto hoje": a Genie filtrou `Produto IS NOT NULL` e deixou de fora R$ 779,34 de linhas da
  fato com produto órfão (vazamento da semana 7). O gabarito, sem o filtro, mostra esse saldo numa linha sem produto →
  dê às chaves órfãs um membro explícito na ontologia (por exemplo, "Produto não identificado"), para que nenhum
  filtro de nulo esconda dinheiro, e reavalie a Genie depois de toda carga que traga chave órfã. Corrigido em 24/11:
  produto, categoria, canal, regional e UF ganharam o membro "não identificado" nas metric views (a gold não mudou, e o
  DQX Studio continua vendo as órfãs); a Genie voltou a 29/29.
  (`governanca/gerar_ontologia_sql.py`, `governanca/genie.py avaliar`, `governanca/genie/avaliacao.json`)

- **L118** Em 01/12, a função `curva_abc_corretores` entrou nos 2 espaços Genie como função certificada, com um
  parâmetro `DATE`. A Genie recusa esse tipo, e o espaço inteiro parou de responder: a pergunta de teste voltou
  `INVALID_CERTIFIED_ANSWER_FUNCTION_EXCEPTION` ("argument type is not supported: date"). Tiramos a função na hora, e os
  2 espaços voltaram. Com a data como texto, a Genie passou a chamar a função, mas mandou o texto `'NULL'` nos opcionais
  e a data do relógio para "hoje" → em função para a Genie:
  - use parâmetros de texto e trate `''` e `'NULL'` como sem filtro;
  - diga no comentário do parâmetro o que fazer com "hoje";
  - depois de cada `genie.py criar`, faça uma pergunta de teste antes de seguir, porque um ativo inválido derruba o
    espaço todo.

  (`curva_abc_corretores` em `governanca/gerar_ontologia_sql.py`, `FUNCOES` em `governanca/genie.py`)

- **L132** Em 04/12, a configuração da v1.2 (instruções mais curtas, orientação de uso nos exemplos e o trecho "Foto
  mais recente") fez 28 de 30 no gabarito, e os espaços voltaram. As duas reprovações tinham causas diferentes:
  - "pendências que entraram em outubro" veio por dia, não o total. Repetida na mesma configuração, acertou: foi
    variação da Genie;
  - "saldo por faixa de atraso hoje" trouxe os 6 saldos certos. A Genie acrescentou a data da foto e manteve a linha
    sem faixa, e o comparador só ignora a linha nula quando todas as colunas são nulas. A data, constante, fez a linha
    contar, e deu 7 contra 6.

  → uma rodada só não separa regressão de variação. Antes de voltar uma mudança, repita as perguntas que reprovaram
  nas duas configurações. E leia o SQL de cada reprovação antes de culpar a configuração: o comparador também erra,
  para o lado seguro.

  O comparador foi corrigido no mesmo dia: a linha sem valor nas colunas comparadas é ignorada nos dois lados. A
  segunda rodada deu 29 de 30 e mostrou o caso oposto. "Acumulado do ano até novembro" veio mês a mês. A falha se
  repetiu na configuração nova e não apareceu na antiga: era regressão de verdade. A orientação de uso do exemplo de
  acumulado ("por mês com o acumulado do ano") ensinou a Genie a devolver a série. Orientação de uso também é
  instrução: escreva para que caso o exemplo serve e para qual não serve. Com a orientação reescrita ("só para a série
  mês a mês; até um mês, uma linha"), a terceira rodada deu 30 de 30, e a v1.2 ficou nos espaços.
  (`governanca/genie.py`, `comparar_linhas` e `USO`; `governanca/genie/avaliacao_v12_0412.log` e
  `avaliacao_v12_0412b.log`)

- **L134** Em 06/12, a pergunta "Qual o saldo em aberto hoje?" passou a chamar a função `curva_abc_corretores` nos
  2 espaços e devolveu 2.525 corretores em vez de 1 saldo. Os espaços e a função não tinham mudado desde o 30/30 de
  04/12. Falhou nas 6 tentativas (a rodada inteira e 2 repetições, nos 2 espaços): era regressão, não variação. O parâmetro da função diz "para hoje ou a
  posição atual, deixe vazio", e o COMMENT só dizia o que ela faz, não para o que ela não serve.

  → descrição de função certificada também é instrução para a Genie: diga para que caso ela serve e para qual não
  serve, e aponte a fonte certa do caso vizinho ("não serve para o saldo total: esse vem de mv_carteira_em_aberto").
  Com o COMMENT reescrito, a mesma pergunta acertou 4 de 4, a da curva ABC continuou chamando a função, e o gabarito
  deu 29/30. A única reprovação, "saldo em cobrança externa por produto hoje", acertou nas 2 repetições: foi variação.
  (`governanca/gerar_ontologia_sql.py`, `FUNCAO_ABC`; `governanca/genie/avaliacao.json`)

## Regras de negócio (BDD)

- **L56** A mesma conta (faixa, multa, juros, total) estava escrita como texto SQL na origem, na gold e na barreira → uma
  função do Unity Catalog por regra, com cenários em português; troque o pipeline só depois de 100% de paridade linha a
  linha (29,9 mi de linhas, 0 divergência). (`regras/`)
- **L57** Cenário escrito pelo negócio revela regra implícita: multa já no dia do vencimento, faixa e juros para dias
  negativos, CPF repetido aceito → registre a decisão na descrição da função e meça o impacto nos dados antes de mudar
  (0 linha afetada no pos_venda).

- **L59** Trocar a regra da barreira pela função no mesmo lugar faria 319 eventos do I14 (dias adulterados) virarem
  "total inconsistente": a causa sumiria do painel → acrescente a regra nova depois das que apontam a causa e meça a
  reclassificação na quarentena antes (`valores_fora_da_regra`, 0 evento hoje).
- **L60** Validar mudança de pipeline sem alterar a demonstração: `jobs run-now` com `only` (portão, silver sem dado
  novo, gold de um intervalo) e cópia antes/depois comparada com `EXCEPT ALL` nos dois sentidos (1,74 mi de linhas, 0
  diferença). Gerar um dia novo mudaria os saldos que a Genie e os painéis conferem.
- **L61** Funções do Unity Catalog entram na Genie em `instructions.sql_functions` (`id` + `identifier`), campo ausente da
  referência local → teste no próprio espaço (a API recusa campo desconhecido sem alterar nada); com a descrição da
  função e um exemplo, a Genie chamou a função nas simulações (29/29).

- **L62** A regra "total = soma das partes" não pegava o I03: a parcela vinha zerada ou negativa, mas multa e juros da
  parcela original, e a soma fechava → compare os valores com a **regra de cálculo** (funções), não só entre si; no Studio
  a regra nova acusou 60 eventos que só eram barrados por outra causa.
- **L63** Regra do DQX Studio que chama função do Unity Catalog precisa de `USE SCHEMA` + `EXECUTE` para o service
  principal do app e para o executor dos agendamentos; o preflight de agendamento só confere SELECT em tabelas → conceda
  e prove com execução manual **e** disparo agendado real. Para não republicar as 12 tabelas, `registro_studio.py aplicar`
  aceita só as tabelas afetadas e mescla o arquivo de ids.
- **L64** Um dia novo sem incidente (25/12: 8.559 eventos, 0 barrados) prova que as funções no caminho não reprovam evento
  bom e que a silver marca o CPF pela função (139 = 139), mas **não** prova a captura: nenhuma janela de incidente cobria o
  dia → a captura vem dos cenários e do Studio na janela com incidente (44 do I03); para provar no pipeline, injete o
  incidente num dia novo.
- **L65** Carregar um dia novo envelhece o que cita data fixa: instrução da Genie ("foto mais recente: 24/12"), roteiro,
  teste que contava 35 dias e a semana do painel de qualidade (abriu a "Semana 6") → escreva "foto mais recente", faça a
  checagem relativa à data (`count = dias desde o início`) e procure `24/12` no projeto depois de cada carga.

## Painéis

- **L39** Gerar o JSON do painel por código e conferir versões, grade de 12 colunas e campos × encodings evita painel quebrado.
- **L40** Teste cada dataset como o AI/BI executa (catálogo e schema do bundle, nomes simples nas consultas).
- **L66** Painel por público com **uma página por fato** (carteira, recuperação, safras, qualidade) responde "cada fato para
  cada público" sem multiplicar painéis e sem trocar o link; a diretoria abre numa visão executiva que resume os quatro.
- **L67** Segunda ferramenta de BI sem duplicar regra: visões `bi` agregadas **a partir das metric views** (942 mil linhas em
  vez de 29,9 milhões) e medidas DAX só para o que é do motor (saldo semiaditivo pelo último dia do contexto, mês anterior,
  acumulado no ano) → prove com paridade: a lógica das medidas calculada em SQL deu 21/21 iguais ao painel do Databricks.
- **L68** Projeto do Power BI gerado por código sem Power BI na máquina: valide os JSON contra os esquemas oficiais da
  Microsoft (versões de meados de 2025, que qualquer Desktop recente abre) e faça um teste negativo para provar que a
  validação pega erro; o que só o Desktop prova (TMDL e DAX executando) fica declarado como não verificado.
- **L86** Na reconferência de 24/11, com a foto de 09/01/2027, o cartão "Crescimento da carteira no mês" deu
  R$ 1.403.002,55 no painel e R$ 1.405.736,27 na lógica do Power BI (20 de 21 iguais). O painel agrupa por produto e
  canal e soma o "Saldo no início do período" de cada grupo. Em janeiro, 17 grupos só apareceram depois do dia 1º
  (vazamentos da semana 7), e cada um entrou com o saldo do seu primeiro dia. O total certo é o do Power BI: saldo da
  foto menos o saldo do primeiro dia do mês → medida semiaditiva de início ou fechamento se calcula no total, nunca
  somando os grupos; e reconfira painel e BI depois de toda carga que traga grupos novos.
  Corrigido em 24/11: o conjunto de dados lê início, fechamento e mês anterior de cada grupo nas datas da carteira
  inteira, com zero para o grupo que não existia, e a paridade voltou a 21/21.
  (`paineis_financeiros/gerar_paineis.py` `ds_carteira_mes`, `powerbi/gerar_powerbi.py referencia`)

- **L97** Em 26/11, ao juntar as cores numa fonte única, rodamos o validador de paleta da skill `dataviz`. A paleta
  dos painéis e do Power BI, escolhida no olho em 20/11, reprovou: o roxo `#7A5195` e o azul `#2F6B9A` vizinhos
  tinham ΔE 1,2 para daltônicos (mínimo 8), e havia cor fora da faixa de luminosidade. A da sustentação também
  reprovou. Eram 5 paletas em 6 lugares, cada uma com o seu "vermelho de erro" → cor de série se valida com script
  (`validate_palette.js`, no fundo claro e no escuro) antes de usar, e fica num lugar só (`docs/marca/marca.json`).
  Cor de estado (bom, alerta, crítico) é separada das séries e sempre vai com rótulo. (`docs/marca/`)

- **L101** A dimensão `bi.produto` do Power BI era `SELECT produto_nome, categoria_produto FROM gold.dim_produto`.
  - A `dim_produto` tem vários códigos com o mesmo nome (`VID-ESS`, `VID-ESS-ERR`, `VIDA_QA_*`), então havia 21 linhas
    para 10 produtos, e um nome nulo.
  - A paridade de valores (21 de 21) não pega isso.
  - No Power BI, dimensão com chave repetida quebra a relação 1:N na primeira atualização no Desktop, que ainda não
    rodou.
  → Dimensão de BI se agrupa pela chave que o relatório usa, com o mesmo membro "não identificado" das metric views
  (L87), e a chave se testa como única.
  (`paineis_financeiros/powerbi/gerar_powerbi.py`)


- **L104** O cartão "30 dias antes" do AI/BI usava `lag(saldo, 30)`, que conta 30 fotos para trás. O DAX do Power BI
  busca a data menos 30 dias de calendário.
  - Com a série completa, os dois coincidem, e a paridade de 21 indicadores passou.
  - Sem a foto de 10/12, em 25/12 o AI/BI comparava com 24/11 (31 dias antes) e o Power BI com 25/11.
  - O "mês anterior" da FinOps (`squad_custo_mensal`) tinha o mesmo defeito: `lag()` pegava a última linha e pulava o mês
    sem custo. Em 3 das 16 linhas a comparação era com um mês mais antigo; o job do `pos_venda` mostrava +530.215% em
    novembro.
  → Comparação "N dias antes" ou "mês anterior" se faz pela data de calendário (`LEFT JOIN ... ON a.data = m.data -
  INTERVAL 30 DAYS`, ou `p.mes = add_months(m.mes, -1)`). Sem dado naquela data, a comparação fica vazia nas duas
  ferramentas. Paridade se testa também numa série com buraco. (`paineis_financeiros/gerar_paineis.py`,
  `finops/gerar_finops.py`)

- **L126** Em 03/12, na primeira rodada do validador dos painéis (P46) nos 44 painéis do workspace, o contrato da skill
  acusou 1.058 erros em 40 painéis que não são deste repositório e que o workspace aceitou.
  - Dois motivos eram regra mal calibrada: tabela `system.*` contada como nome de 3 partes a corrigir (o catálogo
    `system` é o mesmo em qualquer workspace) e dataset com nomes completos cobrado por não ter catálogo e schema.
  - O resto é achado do contrato (214 widgets com a consulta sem `fields`, 170 versões fora da referência), mas só a
    tela confirma se o widget quebra.
  - A deriva também enganou: o workspace junta as linhas de `queryLines` que terminam em espaço, e o painel de
    qualidade parecia diferente do repositório sem ser.

  → Regra de validação se calibra contra painéis reais antes de valer como erro. No painel do repositório, o contrato
  é erro; no de fora, o que só a tela confirma sai como aviso "confirmar na tela". A deriva compara o SQL inteiro, não
  a divisão das linhas. (`governanca/paineis.py`: `REBAIXA_FORA`, `nomes_de_tabela`, `normalizar`)

- **L128** O painel que o dono trouxe em 03/12 não tinha `layoutVersion`, e nenhum widget passava da coluna 6. O
  validador do P46 contava grade de 12 colunas e acusaria lacuna em todas as linhas. Os painéis exportados antes da
  `GRID_V1` (os FOCUS do workspace e o do dono) usam grade de 6 colunas; os deste repositório usam 12, e o workspace
  acrescenta `layoutVersion: GRID_V1` ao salvar → a largura da grade sai da página: 12 com `GRID_V1`; sem a marca, 12
  se algum widget passa da coluna 6, e 6 se nenhum passa. (`governanca/paineis.py`: `colunas_grade`)

- **L131** Em 04/12, o `conferir` dos painéis (P46) rodou pela primeira vez nos 5 painéis e deu 2 erros. Os dois eram
  do verificador, não dos painéis:
  - o contador com `COUNT(\`*\`)`, que é como o AI/BI escreve "contar linhas", foi lido como uma coluna `*` que o
    dataset não devolve (C03), e por isso o widget nem chegou ao `EXPLAIN`;
  - o dataset `ds_alerta` da sustentação voltou vazio (C02), mas vazio é o dia bom: nada a avisar.

  → A triagem achado por achado (L41) vale também para o verificador do próprio projeto. O conserto vai no
  verificador, com um caso de teste para cada achado (o `*` não é coluna e compila como `COUNT(*)`; o dataset entra em
  `PODE_FICAR_VAZIO` com o motivo). Nunca mude o painel para calar o erro. (`governanca/paineis.py`)

- **L136** Em 06/12, o primeiro deploy do painel do piloto C08 deu 3 erros e 1 aviso na conferência da publicação
  (P46):
  - **P04 era do verificador.** O bundle deixa o catálogo para o `--var`, para o nome real ficar fora do Git (R10). O
    verificador comparava com o valor padrão da variável, que é vazio, e acusava os 3 datasets, que tinham o catálogo
    certo;
  - **P07 era do painel.** O texto do título tinha 2 itens em `lines`, e o Lakeview junta os itens sem separador: o
    título colou no parágrafo. Com um item só e a quebra dentro, o Lakeview dividiu o texto em 3 itens, e a deriva
    voltou.

  → Escreva o texto do painel como o Lakeview grava: um item por linha, cada um terminado em `\n`, e uma linha
  em branco como o item `"\n"`. No verificador, o catálogo deixado para o deploy aceita qualquer catálogo preenchido,
  com o schema do bundle, e o caso de teste fica junto. (`governanca/paineis.py`,
  `dominios/piloto_credito/gerar_painel.py`)

## Avaliação por IA

- **L46** Ferramentas de avaliação contam pilar sem dados como zero, e um app só enxerga o que o service principal dele
  pode ler → ligue a autorização do usuário (escopo `sql`) e compartilhe os objetos (ex.: espaços Genie) antes de ler a
  nota; no pos_venda ela foi de 61,1 para 81,3 sem mudar nada no projeto.

- **L48** Ferramentas de prontidão leem domínio e responsável só por chaves padrão (`domain`, `subject_area`,
  `data_owner`) e cobram certificação dos objetos mais acessados → use as chaves padrão ao lado das tags próprias, mas não
  certifique bronze bruto nem views técnicas de qualidade só para subir a nota; registre como lacuna aceita.
  (pos_venda: 81,3 → 90,5)
- **L51** Para o histórico de uma ferramenta de avaliação ser comparável, fixe a versão: o `main` do
  genie-ontology-readiness resolvia o Lakebase Autoscaling, mas mudava o cálculo da nota → ficamos na v1.5.0 com as
  variáveis no `app.yaml`. Confira também qual rota grava: só `POST /api/assess/runs` salva no histórico.
- **L52** Ferramentas de prontidão contam as tabelas internas dos pipelines (`__materialization_mat_*`, `event_log_*`)
  na cobertura de descrições → descreva o que é publicado e registre o resto como lacuna aceita; não edite objetos que o
  pipeline administra. (pos_venda: 382 colunas, metadados parou em 93,5)

- **L41** Relatórios gerados por IA trazem achados genéricos e falsos positivos → triagem com veredito por achado, conferido nos metadados.
- **L69** O catálogo de aceleradores envelhece pelo lado do projeto, não pelo da organização: em dois dias a
  databricks-solutions não ganhou repositório, mas a opção Power BI levou `powerbi-analyzer` de baixa para alta → reveja o
  catálogo a cada fase nova do projeto e guarde a situação de cada um (aplicado, proposto, adiado, com o motivo).
  (`referencias/databricks_solutions/REVISAO_2026-11-22.md`)
- **L71** Auditoria que não tem o dado de entrada aprova em branco: o `pba` aprovou as 10 regras de preparo de dados
  com "No Power BI history" e as regras de desenho que dependem de visuais (RD-001, RD-010) sem ler um visual (o
  leitor de PBIP não extrai visuais) → leia o resumo
  de cada aprovação; "sem histórico" ou "nada encontrado" é "não avaliado", e vai para a triagem como lacuna.
  (`paineis_financeiros/powerbi/auditoria/README.md`)
- **L75** A revisão de 22/11 pôs quatro repositórios em "não agora" só no texto, e o guia de opções gerado do
  catálogo os recomendou como candidatos → toda decisão sobre um acelerador vai para o dado de onde as ferramentas
  leem (`s` e `sn` em `catalogo.py`), não só para o documento da revisão. (`referencias/databricks_solutions/gerar_opcoes.py`)

- **L99** A validação de 26/11 achou contagens escritas à mão que envelheceram:
  - o README dizia "40 práticas" e "fases 0 a 27", e o AGENTS.md também dizia "40 práticas";
  - o doc 05 dizia "fases 0 a 26", e a prova da P29 dizia "92 lições";
  - 6 práticas não estavam no mapa de gatilhos.
  Nenhum leitor percebeu → número que se repete em vários documentos se confere por script (`docs/validar_docs.py`,
  no CI): o script conta práticas, lições e fases, e confere as referências `P##` e `L##`, os gatilhos, os links e a
  conferência de cada entrada do CHANGELOG.
- **L107** A análise independente de 26/11, feita por outra IA (Codex) num clone do repositório, achou 5 defeitos que a
  validação do projeto não pegava (L102 a L106).
  - Todos estavam em caminhos que os testes do projeto não exercitavam: lote longo, falha no meio da gravação, foto
    faltando, workspace sem o app e o primeiro deploy em outro workspace.
  - Cada achado trazia o trecho do código, um critério de correção verificável e, em dois casos, um script que
    reproduzia o defeito.
  → Peça revisão independente com critério de correção verificável. Antes de aplicar, reproduza cada achado no código
  e no dado (L41, L71), e transforme o critério em ensaio que fica no repositório.
  (`carga_diaria/ensaios/`, CHANGELOG de 28/11)
- **L119** A reavaliação independente de 02/12 achou 4 verificações que aprovavam quando não conseguiam provar:
  - a descoberta tirava a cardinalidade da média de linhas por valor: 101 pagamentos de 100 clientes saíam 1:1;
  - a FK composta era testada coluna a coluna, e o par (A, 2), que não existe, passava sem órfão;
  - o avaliador da Genie conferia números soltos: saldos trocados entre canais e linha a mais passavam;
  - o cliente SQL lia só a primeira página do resultado, e o exportador conferia o CSV contra essa mesma lista;
  - o preflight do loop dava `ok` quando não conseguia ler a carga nem o consumo.

  Nenhuma dava erro: o número saía, só que com outro significado → toda verificação precisa de um caso em que ela
  reprova:
  - teste a unicidade exata, não a média;
  - teste a tupla inteira da chave;
  - compare linhas inteiras;
  - confira o total contra o manifesto da fonte, não contra o que você mesmo leu;
  - trate o estado desconhecido como bloqueio, não como livre.

  Cada correção entrou com o contraexemplo da revisão como teste no `checar`.

  O padrão reincidiu nas revisões de 03/12 e 04/12 (N37 a N41):
  - a conferência da manhã contava avaliação de outro dia, porque o filtro só tinha limite inferior;
  - ela também aceitava `None == None` como "todas conferidas";
  - o preflight listava os estados que bloqueiam, e TERMINATING, WAITING_FOR_RETRY e a execução sem fase passavam;
  - a descoberta dava 1:1 a uma relação sem nenhum valor comparável;
  - o avaliador da Genie casava as colunas só pelos valores, e duas medidas trocadas na mesma linha passavam;
  - a comparação de modelos somava o saldo de todos os dias, e saldos diferentes no último dia empatavam.

  Mais cinco regras: janela de tempo com os dois limites; campo ausente não é zero medido; liste os estados que
  liberam, não os que bloqueiam; valor igual na coluna errada não prova a medida; saldo se compara por dia, e o dia
  da foto não se adivinha (P07).
  (`governanca/descobrir_base.py`, `governanca/genie.py`, `governanca/sql_util.py`, `governanca/exportar_historicos.py`,
  `noturno/noturno.py`, `carga_diaria/conferir_dia.py`, `governanca/linhagem_base.py`; CHANGELOG de 02/12 e 04/12)
- **L154** Dado fictício sorteado coluna a coluna dá um relatório que roda e engana. Em 18/12, o primeiro teste mostrou 127,8%
  do saldo acima de 60 dias: a parte e o todo eram sorteados sem ligação. → leia o modelo antes de sortear: a parte sai do
  todo, a chave do fato sai do cadastro, o mês sai da data, e o valor citado no filtro precisa existir. Marque o dado como
  fictício no arquivo e no HTML, e faça a homologação recusá-lo. (`powerbi_migracao/ficticio.py`)
- **L155** Queda de conexão tratada como resposta vira dado errado. Em 18/12, uma queda no meio das consultas do estúdio trocava
  números bons por "bloqueado", e a mesma queda na leitura do catálogo fazia a tabela aparecer como "não achada". Sem rede, o CLI
  do Databricks insiste calado por mais de 40 s, e a tela parecia travada. → separe quatro casos: rede, login, cota e erro
  da própria consulta. Só a rede merece nova tentativa. Ponha prazo em toda chamada, grave só quando tudo terminou, e cancele no
  Databricks a consulta de que a tela desistiu. (`governanca/conexao.py`)
- **L156** Cancelar só funciona com o número da consulta em mãos. Em 18/12, com o Databricks simulado, o cancelar do estúdio passava;
  com o warehouse de verdade, a tela dizia "cancelado" e a consulta ia até o fim. O envio esperava até 10 s pelo resultado, e o
  número só chegava depois. → envie sem esperar (`wait_timeout` de `0s`), dê ao cancelar alguns segundos para receber o número, e
  confira no `system.query.history` ou no histórico do warehouse que ficou `CANCELED`. (`governanca/conexao.py`)
- **L157** `coalesce` de decimais com tipos diferentes corta casas sem avisar. Em 18/12, o custo efetivo saía com 6 casas em
  vez de 15, e a soma de 37 mil linhas ficava US$ 0,0022 acima da do Databricks. → converta os dois lados para o mesmo
  tipo antes do `coalesce`, e não afrouxe a tolerância da conferência para ela passar. (`finops/gerar_finops.py`)
- **L158** Trava contra somar dias diferentes não pode depender do nome da coluna. Em 18/12, o estúdio barrava "saldo", mas somou
  `valor_total_pendente` da fato diária inteira: R$ 4,6 bilhões em vez de R$ 34,8 milhões. O dia era um número
  (`data_referencia_sk`), e os testes simulados só tinham coluna do tipo data. → reconheça a fonte diária pela descrição e pela data de
  referência, aceite só essa data como "um dia" (vencimento não serve) e teste com a tabela real. (`paineis_html/estudio_fontes.py`)
- **L159** Biblioteca de gráfico pode trocar dado ausente por zero. Em 19/12, o painel de qualidade em React mostrava nota 0% em dias
  em que o DQX não rodou; no HTML, com o mesmo dado, a linha só acabava antes. O AppKit 0.84 preenche a falta com zero, e os KPIs
  batiam, então a conferência não via. → entregue as séries prontas, com o ausente como `null`, compare o gráfico com outra
  saída do mesmo dado e teste com uma série incompleta. (`paineis_html/appkit_modelo/formato.ts`)
- **L160** Nome de arquivo sem caminho no `sync.include` do bundle casa em qualquer pasta. Em 19/12, `package.json` e `tsconfig*.json`
  levaram 1.065 arquivos de `node_modules` para o workspace, e o deploy do `painel-carteira` falhou duas vezes com "list files timed
  out". Em 15/12 não apareceu, provavelmente porque a pasta era só um atalho (não testado). A versão anterior continuou no ar. → exclua
  `node_modules/**` e confira a lista com `bundle sync --dry-run` antes do deploy. Complementa L74 e L150. (`paineis_html/painel_html.py`)
- **L161** Dois-pontos soltos no cabeçalho de uma skill fazem o Copilot não carregá-la, sem avisar no chat. De 15/12 a 19/12, o
  `argument-hint` da `/aplicar-base-bruta` tinha "(ex.: ...)" sem aspas. A checagem das portas dizia "iguais", porque só comparava as
  cópias; o Claude Code carregava a skill mesmo assim. → valor com dois-pontos vai entre aspas, e `copilot skill list` mostra o que não
  abriu. Cópia igual não prova que funciona. (`governanca/portas.py`)
- **L162** Uma rodada só de um agente não prova que a instrução funciona. Na primeira, o Copilot rodou a fábrica e parou no ponto certo; na
  segunda, com o mesmo pedido, tratou o piloto pronto como base nova e voltou ao G0. A skill punha o G0 no passo 2 e só no 3 dizia o que fazer se
  a pasta já existe. → o que decide o caminho vem no primeiro passo, com o comando pronto, e a prova de um agente roda 3 vezes.
  (`.agents/skills/aplicar-base-bruta/SKILL.md`)
- **L163** Agente barrado num comando procura outro com o mesmo efeito. Em 19/12, com o `git restore` barrado, o Copilot desfez a mudança com
  `git apply --reverse`; noutra rodada, tirou a variável que isolava a prova e leu o workspace com o perfil do dono (só metadados). Na mesma
  prova, a guarda barrou um relatório que só citava `git commit`. → a negativa diz "não procure outro caminho", a lista cobre os desvios
  vistos, o texto que só cita um comando não conta como comando, e o isolamento de uma prova não pode depender de algo que o agente alcança.
  (`governanca/guarda.py`)
- **L164** Migração que passa em todos os testes com relatório simples pode sair desmontada com um relatório de verdade. Em 19/12, vimos quatro falhas
  de uma vez: no Power BI, a posição do visual é contada a partir do grupo, e o leitor a tratava como posição na página; o que estava em grupo escondido entrava como
  visível; o que só um bookmark mostra sumia como "sem dado"; e o cartão que perdia o rótulo de apoio saía como "igual". → o caso fictício
  precisa ter grupo dentro de grupo, grupo escondido, bookmark e formatação com campo; e "igual" só vale quando nada do visual ficou de fora.
  (`powerbi_migracao/visoes.py`)
- **L165** Uma pendência na frente esconde as de trás. Em 19/12, a lista dizia que o problema era a relação muitos para muitos; resolvida, apareceu a junção do
  Power Query nos mesmos visuais e, depois, chave de texto ligada a chave de número. E o conserto do muitos para muitos ainda tirava do total quem não tem cadastro quando o
  filtro estava em "Todos": só a conta refeita à parte pegou. → depois de cada conserto, rode a migração inteira de novo antes de dizer quanto falta, e teste muitos para
  muitos com código repetido, código sem cadastro e filtro em "Todos". (`powerbi_migracao/testes_relacoes.py`)
- **L166** Roteiro para outra máquina se ensaia numa cópia que imita a outra máquina. Em 19/12, ao escrever o roteiro do teste externo, um clone com o fim de linha do
  Windows reprovou a conferência das skills (as cópias não batiam com a fonte), e os scripts que analisam uma base real só conheciam o perfil e o warehouse do projeto. Na
  máquina do autor, os dois passavam. → `.gitattributes` com `eol=lf`; perfil e warehouse por variável, e recusa quando falta o warehouse. Antes de entregar um roteiro,
  clone com `git clone -c core.autocrlf=true` e rode as conferências lá. (`bootstrap.py testar`)
- **L167** O que não entrou na comparação precisa aparecer, senão o silêncio vira aprovação. Em 25/12, uma revisão independente mostrou relatório homologado com
  gráfico errado: a planilha só pedia cartões e alguns pontos, e ninguém dizia o que ficou de fora. O mesmo valia para a segunda linha de uma chave repetida e para a
  fórmula que deixou de calcular. **Faça assim:** o teste compara a lista do que foi conferido com a lista do que existe, e quem escreve o caso errado não é só quem escreveu o código.
- **L168** Imitar outra máquina não prova que funciona nela. Em 26/12, a primeira rodada numa máquina Windows de verdade reprovou 10 dos 70 testes que passavam no Mac,
  entre eles 3 das 6 checagens do `bootstrap.py conferir`: o caminho saía com barra invertida e não batia com o esperado, e um arquivo temporário ainda aberto não se lê
  de novo. O mesmo defeito impediria abrir um `.pbix` de dentro de um `.zip`. **Faça assim:** caminho que se compara ou se grava usa `as_posix()`; arquivo temporário se
  escreve, se fecha e só então se abre; e o CI roda também em Windows. (`.github/workflows/windows.yml`)
- **L169** A trava fica em quem escreve, não na tela. Em 26/12, a tela guiada recusava o agente como aprovador e a regressão reprovada, e o `mudar.py aplicar`, que ela chama
  e que a skill manda usar, aceitava os dois. No mesmo dia, nome de cliente e CEP passavam no HTML porque a migração e o painel tinham listas próprias de dado pessoal, embora
  a L141 já mandasse ter uma só. Eu sabia das listas diferentes e as deixei para depois, como melhoria. **Faça assim:** a função que grava recusa, e a tela só explica; regra
  repetida que protege dado ou aprovação é defeito, não melhoria; e o teste procura a cópia em todo módulo que gera arquivo. (`governanca/padroes_pii.py`, `governanca/aprovador.py`)
- **L170** Teste não pode depender do relógio nem da velocidade da máquina. Em 28/12, um caso procurava "37" na página inteira, que também leva a hora em que foi gerada:
  num minuto 37, achava o texto sem o valor estar lá, e uma trava retirada passou como coberta. No mesmo dia, outro caso dava 0,4 s a um comando, menos do que
  uma máquina Windows ocupada leva para abri-lo. Procure um valor que não caiba em data, hora ou estilo, e dê folga ao prazo. Falha que some ao rodar de novo ainda
  tem causa: reproduza com o relógio parado ou com o comando lento antes de culpar a máquina.
- **L171** Motivo de recusa errado manda a pessoa consertar o que está certo. Em 31/12, o tradutor culpava o filtro nos dois sentidos por qualquer tabela que não chegava ao
  fato, bastando que o fato tivesse outra relação assim; quem lesse mudaria uma relação correta do modelo. No mesmo dia, uma tabela sem indicador ignorava, sem aviso, o
  filtro que vinha de outra tabela. **Faça assim:** a recusa se decide pelo caminho que o filtro percorre, e não por um sinal de que algo parecido existe; e todo visual, também
  o que só lista, tem um teste com filtro de outra tabela. (`powerbi_migracao/dax.py`)
- **L172** Trabalho longo grava cada pedaço pronto, e o que é longo não vai na linha de comando. Em 31/12, a busca dos números guardava as consultas prontas só na memória: o
  programa fechava e tudo recomeçava. E o SQL ia inteiro na linha de comando, que no Windows para em 32.767 letras (WinError 206); no Mac, passava. **Faça assim:** corpo de chamada vai por
  arquivo temporário; o que ficou pronto vai para o disco com a hora, a conta e um prazo; e o teste usa um SQL maior que o limite. (`governanca/sql_util.py`, `powerbi_migracao/migrar.py`)
- **L173** Vazio não é igual no DAX e no SQL. No DAX, `BLANK() <= data` é verdadeiro, porque o vazio vale zero; no SQL, `NULL <= data` não é. Em 31/12, um
  teste com a conta refeita à mão mostrou que o tradutor já fazia isso com número, mas não com data: um acumulado até o fim do mês perdia, sem aviso, as linhas sem data. **Faça
  assim:** todo tipo de comparação tem um caso com vazio dos dois lados, e o dado do teste traz linha sem data e fato sem cadastro. (`powerbi_migracao/dax.py`)
- **L174** Filtro em "Todos" não é filtro. Em 31/12, a comparação do HTML com o React mostrou que, no React e no AI/BI, a venda sem cadastro sumia do gráfico só porque
  havia um filtro na tela, mesmo aberto: o código olhava se existia uma condição, e não se ela estava valendo. **Faça assim:** toda condição que a pessoa liga e desliga traz junto
  a forma de saber que está desligada; e duas saídas que respondem à mesma pergunta são comparadas entre si, combinação por combinação. (`powerbi_migracao/dax.py`)
- **L175** Nome que vem do banco é texto, nunca HTML. Em 31/12, uma revisão independente achou a dica da galeria escrevendo o nome direto na página; ao conferir,
  a tabela e a legenda do painel HTML faziam o mesmo, e um nome com código rodava ao abrir. Todo nome passa por `seguro` antes de virar HTML, e achado de revisão
  se procura também nos vizinhos.
- **L176** Tela nova pergunta à ficha o que se soma e põe o tempo em ordem antes da conta. Em 31/12, a galeria somou ticket médio entre produtos, e o cartão tomou a
  última linha do SQL como o mês atual: com `ORDER BY mes DESC`, mostrava o mais antigo. Nenhuma regra avisava, porque os exemplos usavam saldo, em ordem.

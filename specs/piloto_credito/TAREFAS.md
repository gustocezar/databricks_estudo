# Tarefas · piloto_credito

> Copiado de `specs/aplicar-base-bruta/modelos/TAREFAS.md`. Contrato: [SPEC](../aplicar-base-bruta/SPEC.md). Comandos de
> cada tarefa, em ordem: [passo a passo](../aplicar-base-bruta/PASSO_A_PASSO.md).
> Marque `[x]` só depois de rodar a **verificação** e anotar o resultado na linha "Resultado". Tarefa com **G#** para e
> pede aprovação antes de executar (R2).

**Bases (só apelidos):** `origem_a` a `origem_d` · **Desenho:** 3 · **Perfil:** `dbx-workshop` · **Destino:** `catalogo_piloto`.`silver`, `gold`, `dq` ·
**Código:** `dominios/piloto_credito/` · **Trilha DQX:** A

## E0 · Acesso e permissões

- [x] **T0.0 · G0** Perguntar quais bases entram, o papel de cada uma e o desenho (SPEC § 10). Não escolher sozinho (R9).
  - Dar um apelido genérico a cada base e gravar o nome real só em `specs/.local/origens.yml` (SPEC § 11, R10).
  - Verificação: `ORIGENS.md` com a lista, o desenho e a matriz de fatos × dimensões aprovados; D-000 registrada;
    `python3 governanca/apelidos.py verificar` sem achado.
  - Saída: ORIGENS e DECISOES. Resultado: 06/12: 4 bases (`origem_a` a `origem_d`), desenho 3 e matriz em `ORIGENS.md` § Aprovação (dono, no chat); D-000 em DECISOES; `apelidos.py verificar` sem achado. Anotado em 13/12, pela fábrica (P54).
- [x] **T0.0b · G0** Verificar a linhagem da base e o que já existe a partir dela (SPEC § 14).
  - Verificação: `python3 governanca/linhagem_base.py verificar <base>... --saida specs/<apelido>` gravou
    `LINHAGEM.md`, com apelidos. Se há fato ou dimensão, o dono escolheu A, B ou C (D-007). Na A, `ASSESSMENT.md` está
    gravado e cada item que falta virou ação no plano. Na B, a comparação fica marcada para o fim do T3.7 e do T6.2.
  - Saída: LINHAGEM, ASSESSMENT (A) e DECISOES. Resultado: 06/12: `LINHAGEM.md` gravado pela `linhagem_base.py verificar`, sem ativo a jusante nem espaço Genie; D-007 (não se aplica A nem B). Anotado em 13/12.
- [x] **T0.1** Confirmar perfil e usuário.
  - Verificação: `databricks current-user me --profile <perfil>` retorna o seu usuário.
  - Saída: FICHA § Ambiente. Resultado: 06/12: `current-user me` válido no perfil `dbx-workshop` (FICHA § Ambiente; o e-mail não vai para o Git). Anotado em 13/12.
- [x] **T0.2** Detectar o cenário e anotar os grants da base e do destino.
  - Verificação: `python3 governanca/cenario.py detectar … --saida specs/<apelido>` gravou `CENARIO.md`, com o nível que
    cabe e o caminho de cada bloco (P43). Os grants (`SHOW GRANTS ON CATALOG …`, `SHOW GRANTS ON SCHEMA …` e a
    consulta do dono, FICHA § Consultas do perfil) estão na ficha: `SHOW GRANTS` não lista o dono, e o dono pode
    conceder (L93).
  - Saída: `CENARIO.md` e FICHA § Permissões. Resultado: 06/12: `CENARIO.md` gravado, nível N2 inteiro; FICHA § Permissões com a consulta do dono (dono do catálogo e do schema: true, true; L93). Anotado em 13/12.
- [x] **T0.3 · G1** Decidir catálogo, schemas de destino e pasta do código; nunca o schema da base (R1).
  - Verificação: decisão D-001 registrada.
  - Saída: DECISOES. Resultado: 06/12: D-001 (`catalogo_piloto`, schemas `silver`, `gold` e `dq`; a origem só é lida). Anotado em 13/12.
- [x] **T0.4 · G2** Decidir a trilha do DQX pela regra do SPEC § 8 e o caminho dos outros blocos.
  - Verificação: decisão D-002 com o caminho que o `CENARIO.md` escolheu para cada bloco, ou o motivo para outro.
  - Saída: DECISOES. Resultado: 06/12: D-002 (trilha A, DQX como código num job), com o caminho dos blocos no `CENARIO.md`. Anotado em 13/12.
- [x] **T0.5** Analisar o layout físico de cada base de origem, só com leitura (SPEC § 12).
  - Verificação: `ANALISE_ORIGENS.md` gravado com apelidos; cada recomendação (CLUSTER, PARTICAO, ARQUIVOS,
    SKIPPING, BROADCAST, OTIMIZACAO) virou um pedido ao dono da base no plano de ação.
  - Saída: ANALISE_ORIGENS e DECISOES § Plano de ação. Resultado: 06/12: `ANALISE_ORIGENS.md` gravado com apelidos, 4 tabelas, nenhuma recomendação de layout: nada a pedir ao dono da base. Anotado em 13/12.
- [x] **T0.6** Nas origens com mais de 32 colunas, medir o uso das colunas fora da janela de estatística (SPEC § 12,
  P47).
  - Verificação: `TUNING.md` gravado com apelidos; o `uso` rodou com o sim do dono (ou o motivo de não rodar está em
    DECISOES); cada recomendação T1 a T6 virou um pedido ao dono da base, com a lista conservadora (L127).
  - Saída: TUNING e DECISOES § Plano de ação. Resultado: não se aplica: nenhuma origem passa de 32 colunas (8, 10, 10 e 6 em `analise_origens.json`), então não há `TUNING.md` a gravar. Anotado em 13/12.

## E1 · Ficha da base

- [x] **T1.1** Ler a estrutura da base.
  - Verificação: `databricks experimental aitools tools discover-schema <tabela> --profile <perfil>` com colunas e
    tipos copiados para a ficha.
  - Saída: FICHA § Colunas. Resultado: 06/12: colunas e tipos das 4 bases em FICHA § Colunas. Anotado em 13/12.
- [x] **T1.2** Descobrir a base pelos dados (SPEC § 13): `governanca/descobrir_base.py descobrir`, só leitura e só agregados
  (R1, R11). Mostrar ao dono o grão e a chave propostos, a ótica financeira e as perguntas, e esperar as respostas.
  - Verificação: `DESCOBERTA.md` gravado com apelidos; motor da análise decidido (D-005); respostas do dono na FICHA.
  - Saída: DESCOBERTA, FICHA e DECISOES. Resultado: 06/12: `DESCOBERTA.md` gravado com apelidos; D-005 (script e LLM do agente); as 19 respostas do dono em FICHA § Descoberta. Anotado em 13/12.
- [x] **T1.2b** Completar o perfil, só com `SELECT` (R1), no que a descoberta não cobriu:
  - linhas por dia de extração;
  - nulos por coluna;
  - chaves duplicadas;
  - domínios de status, forma de pagamento e periodicidade;
  - faixas de datas e valores.
  - Verificação: os números estão na ficha, com a consulta usada.
  - Saída: FICHA § Perfil. Resultado: 06/12: FICHA § Perfil com linhas, fotos por dia, duplicatas, nulos, domínios e faixas, cada um com a consulta. Anotado em 13/12.
- [x] **T1.3 · G3** Responder às perguntas da ficha e escolher o perfil pronto (A a E do playbook).
  - Verificação: nenhuma pergunta em branco.
  - Saída: FICHA. Resultado: 06/12: FICHA § Perguntas sem lacuna; perfil pronto D + C + E, trilha A (D-002). Anotado em 13/12.

## E2 · Mapeamento

- [x] **T2.1** Fazer o de-para de cada conceito do modelo (P05).
  - Verificação: toda linha do MAPEAMENTO tem coluna, derivação ou "não se aplica".
  - Saída: MAPEAMENTO. Resultado: 06/12: MAPEAMENTO § Conceitos e § De-para de domínios, cada linha com coluna, derivação ou "não se aplica". Anotado em 13/12.
- [x] **T2.2** Definir a chegada dos dados: eventos ou foto completa. Se for foto, usar Auto CDC a partir de snapshot.
  - Verificação: decisão D-003.
  - Saída: DECISOES. Resultado: 06/12: D-003 (`origem_c` foto diária com Auto CDC a partir de snapshot; `origem_a` e `origem_b` carga completa; `origem_d` eventos). Anotado em 13/12.
- [x] **T2.3 · G4** Listar as regras de erro e de aviso, com nome estável (P09), a partir do
  [questionário do negócio](../../regras/questionario/QUESTIONARIO_NEGOCIO.md) respondido pela área dona.
  - Use como base as 14 regras de `regras/catalogo/catalogo_regras.yml`.
  - Considere também um aviso de chave repetida (pendência + dia + tipo); o ensaio achou 10.277 na bronze.
  - Regra que já mudou no passado entra com duas versões e vigência pela data do dado (P41).
  - Verificação: lista no MAPEAMENTO § Regras e catálogo copiado para a pasta do código, com
    `gerar_catalogo.py validar` ok.
  - Saída: MAPEAMENTO e catálogo. Resultado: 06/12: 15 regras em MAPEAMENTO § Regras e em `regras/*.yml`, os 4 catálogos válidos por `validar_catalogo()`; cada regra rodou nos dados (MAPEAMENTO § Prova das regras). Anotado em 13/12.

## E3 · Medalhão, barreira e regras de negócio

- [x] **T3.1** Copiar os modelos para a pasta do código (R5) e parametrizar catálogo, tabela de origem e colunas:
  `carga_diaria/`, `medalhao/` e `regras/`.
  - Verificação: `grep -r "pos_venda" <pasta>` só acha comentários ou nada.
  - Saída: código. Resultado: código novo em `dominios/piloto_credito/`, gerado por `gerar_medalhao.py` a partir dos catálogos de `regras/`; só apelidos no SQL (`testar` 12/12, com "nenhum nome real no SQL gerado"). Os modelos do pos_venda não foram copiados: o desenho 3 e as 4 bases pediram um gerador próprio (D-009).
- [x] **T3.2** Escrever as funções de regra e os cenários BDD (M10, P20).
  - Verificação: os cenários passam localmente; a paridade com o cálculo atual dá 100% (L56).
  - Saída: código. Resultado: não se aplica cálculo (MAPEAMENTO: multa e saldo vêm prontos); os cenários são os 12 casos do `testar` e as conferências da E3.
- [x] **T3.3 · G5** Criar os schemas e a bronze append-only (P06).
  - Verificação: linhas da bronze = linhas da base na janela de teste.
  - Saída: objetos. Resultado: 06/12: schemas `silver`, `gold` e `dq` criados. A bronze é a própria origem, só lida (D-001, D-009); o balanço origem = silver + quarentena + duplicatas fecha nas 4 bases (CONFERENCIA_E3).
- [x] **T3.4** Silver com a barreira (motivo de rejeição) e a quarentena (P09).
  - Verificação: aptos + quarentena = bronze na janela.
  - Saída: objetos. Resultado: 06/12: aptos + quarentena + duplicatas = origem nas 4 bases; duplicatas descartadas = esperadas (92, 0, 1.228, 195); quarentena por regra igual à prova da T2.3 (19, 94, 48, 302, 642, 1.758, 100).
- [x] **T3.5** Gold com star schema e fato snapshot diária (P05, P07). Chave órfã ganha membro explícito (L87).
  - Verificação: fato = silver na foto do dia; saldo nunca somado entre dias.
  - Saída: objetos. Resultado: 06/12: fato posição = silver em linhas e saldo em todas as 31 fotos; fato pagamento = silver (199.901 linhas, mesmo valor); membro -1 nas duas dimensões; SCD2 do cliente idempotente (rodou 2 vezes, 29.982 versões, 0 fechadas).
- [x] **T3.6 · G6** Fazer o deploy do bundle do job diário (portão → bronze → silver → gold), com a agenda pausada (R7)
  conferida no `bundle validate -o json` e a trilha A até o Studio existir (L105, L106).
  - Verificação: run SUCCESS e portão com 100% dos cenários.
  - Saída: job. Resultado: 06/12: bundle `dominios/piloto_credito/` validado (5 tarefas, sem agenda, tags do perfil `piloto-credito`) e implantado com os nomes por `--var`; run TERMINATED SUCCESS em 4,5 min; a conferência deu os mesmos números da execução pelo warehouse, e a SCD2 seguiu com 29.982 versões. Não há portão de cenários: o piloto não tem regra de cálculo (T3.2).

- [x] **T3.7** Conferir e declarar as chaves da gold com RELY (`aplicar_rely.py verificar`, depois `aplicar` e `conferir`).
  - Verificação: toda PK única e sem nulo; "PK com RELY: N/N". Chave repetida não leva RELY (L100).
  - Só na opção B (D-007): `linhagem_base.py comparar --novo <cat.schema> --existente <cat.schema> --executar`, e cada
    diferença de estrutura ou de total decidida com o dono.
  - Resultado: 06/12: 5 PK com RELY (uma por tabela da gold) e 7 FK sem RELY, por `40_chaves.sql`; toda PK única e sem nulo antes (CONFERENCIA_E3); recriar 2 vezes deu o mesmo. A opção B não se aplica (D-007).

## E4 · Qualidade: siga só a trilha escolhida em T0.4

### Trilha A · DQX como código

- [ ] **T4A.1** Gerar regras candidatas com `DQProfiler` e `DQGenerator` numa amostra e revisar
  ([dqx_codigo/README.md](../../dqx_codigo/README.md)).
  - Verificação: candidatas aceitas ou recusadas no MAPEAMENTO § Regras.
  - Resultado: não rodado: as candidatas vieram da descoberta guiada da T1.2 (7 regras novas, L135) e o gabarito ficou em 16 de 17; o `DQProfiler` fica como passo opcional, com cota e o sim do dono.
- [x] **T4A.2** Copiar `dqx_codigo/` e adaptar o YAML: colunas, domínios, catálogo das funções; mesmos nomes da barreira.
  - Verificação: `python3 -c "import yaml; yaml.safe_load(open('checks_<nome>.yml'))"` e
    `databricks bundle validate`.
  - Resultado: 06/12: `gerar_medalhao.py` traduz os 4 catálogos para `src/dqx/checks_origem_*.yml` (DQX 0.17.2): relação vira `foreign_key` com apelido, expressão ganha `coalesce(..., false)` para o nulo reprovar como na barreira; o notebook é uma cópia adaptada de `dqx_codigo/aplicar_dqx.py` (4 bases, nomes reais pelos parâmetros, sem a tabela de válidos); `testar` 19/19 e `bundle validate` ok.
- [x] **T4A.3 · G6** Fazer o deploy e rodar numa janela conhecida (`filtro`).
  - Verificação: run SUCCESS; erros do DQX = quarentena da barreira na janela; toda regra em `dq_metricas_regras`.
  - Resultado: 06/12: run SUCCESS (job inteiro, ~6 min); linhas com erro do DQX = quarentena da barreira nas 4 bases (19, 142, 2.702, 100) e regra a regra; as 15 regras em `dq_metricas_regras`, inclusive as 2 com zero (CONFERENCIA_E3 § E4A).
- [x] **T4A.4** Montar o painel de qualidade sobre `dq_metricas_regras` (P12). No piloto, decidido em D-008:
  - topo: % de linhas que atendem e que não atendem no total, e quantas regras reprovam algo;
  - tabela por regra: base, tipo (erro ou aviso), dimensão, versão, linhas avaliadas, reprovadas, % que atende e % que
    não atende, e o defeito do gabarito que ela pega;
  - série diária do % que não atende por regra, para ver o efeito do plano de ação (T4.9);
  - corte por base (`origem_a` a `origem_d`) e por dimensão;
  - cores de `marca.json` (T6.0); o deploy é G6.
  - Verificação: todas as consultas testadas no warehouse antes do deploy; o % de cada regra bate com a contagem da
    prova da T2.3 (MAPEAMENTO § Prova das regras) dividida pelas linhas da base; `paineis.py checar`, `api` e
    `conferir` com 0 erros (P46).
  - Resultado: 06/12, montado e conferido, sem deploy: `gerar_painel.py` (3 datasets, 11 widgets, cores de `marca.json`, que ainda não é a marca da empresa); `paineis.py checar` 0 erros e 0 avisos (dica D01: sem Genie, que é a T6.1); `conferir --executar-widgets` 0 erros (todo dataset com dado e toda consulta compilando); `bundle validate` ok. Topo: 99,80% das checagens atendem, 99,66% das linhas sem erro, 13 de 15 regras reprovam algo, 2.963 linhas na quarentena (19 + 142 + 2.702 + 100). Deploy com o sim do dono: `paineis.py api` deu 0 erros e 0 avisos, depois de 2 correções (L136: o falso P04 do verificador com o catálogo por `--var`, e o texto do título em `lines`, que colava e depois derivava).
- [x] **T4A.5 · G6** Pôr o DQX como tarefa no fim do job diário.
  - Verificação: run do job inteiro SUCCESS.
  - Resultado: 06/12: o DQX é a tarefa `dqx`, depois de `chaves`; run do job inteiro SUCCESS.

### Trilha B · DQX Studio como app

- [ ] **T4B.1 · G8** Confirmar os pré-requisitos:
  - vaga de app, Lakebase, warehouse e service principal;
  - `USE CATALOG` e `CREATE SCHEMA` concedidos ao service principal do app.
  - Verificação: grants conferidos com `SHOW GRANTS`.
  - Resultado:
- [ ] **T4B.2 · G8** Instalar o Studio conforme [dqx_studio/README.md](../../dqx_studio/README.md).
  - Verificação: o app RUNNING e o log com "Application startup complete" (L85).
  - Resultado:
- [ ] **T4B.3** Criar as views de janela, as regras e o Registro com as tabelas monitoradas (M5, trilha B).
  - Verificação: as tabelas aparecem no menu do Studio.
  - Resultado:
- [ ] **T4B.4 · G6** Rodar o `registro_studio.py executar`.
  - Verificação: todas as execuções SUCCESS com nota; reprovados = quarentena da barreira.
  - Resultado:

### Comum às duas trilhas

- [x] **T4.8 · G5** Criar o catálogo, a triagem e as visões de retroalimentação (`gerar_catalogo.py aplicar`) e rodar
  `conferir` e os cenários do catálogo (P41).
  - Verificação: `conferir` sem falha; cada regra com uma versão por dia da base; falhas da barreira na visão = linhas
    da quarentena.
  - Resultado (06/12/2026): o `gerar_catalogo.py` passou a aceitar um destino (`ddl(cat, destino)`) e várias bases
    (`multibase()`), com o do pos_venda igual byte a byte. No piloto, `gerar_medalhao.py aplicar regras` criou em
    `{catalogo_piloto}.regras` o catálogo (15 versões aprovadas, com a base de cada regra), a triagem, a função
    `versao_vigente` e as 4 visões, além de `dq.dqx_falhas_dia`. `conferir` (CONFERENCIA_E3 § T4.8): 0 dia × regra
    sem versão, 0 motivo fora do catálogo, falhas da barreira na visão = quarentena nas 4 bases (19, 142, 2.702 e 100)
    e linhas avaliadas = origem; `versao_vigente('cpf_nulo', hoje)` = 1; 141 semanas × regra à espera de triagem
    (insumo da T4.9). Depois do deploy e da execução do job (SUCCESS em 6,2 min), a fonte `dqx` da visão = as métricas da
    última execução nas 15 regras, e a triagem passou a 561 semanas × fonte × regra (as duas fontes, erros e avisos).

- [x] **T4.9** Montar o plano de ação: cada regra com reprovação ganha dono, ação e critério de pronto
  ([05](../../docs/05_SKILLS_E_GANHOS.md)). Combinar com o dono o rito semanal de triagem sobre `v_triagem_pendente`.
  - Verificação: tabela em DECISOES § Plano de ação; dono e dia do rito registrados.
  - Resultado (06/12/2026): plano em DECISOES § Plano de ação, aprovado pelo dono (D-010), com 13 regras com
    reprovação e 2 em zero. Cada regra tem quem age, ação e critério de pronto. O rito é na segunda de manhã.
    Os 6 avisos ganharam a versão 2 com limite de 1% (vigência a partir de 06/12/2026). As falhas até 06/12 foram
    triadas como `esperado` (12 triagens), e a pauta caiu de 561 para 3 linhas. `conferir`: 0 consulta com erro e
    nenhuma linha `false`; `versao_vigente('cpf_nulo')` = 2 hoje e 1 em 01/01/2026. Depois do deploy e da execução do job
    (SUCCESS em 6,5 min), o DQX mede 21 versões: as versões 2 dos avisos julgam só o dado a partir de 06/12/2026 (zero
    linhas nas bases a, b e c; em `pagamento_duplicado`, 2 de 100 linhas). A fonte dqx da visão, somando as versões, é
    igual às métricas nas 15 regras, e o painel publicado tem 0 erros na `api`.

## E5 · Governança e semântica

- [x] **T5.1** Descrever todas as colunas (P13).
  - Verificação: a auditoria de metadados dá 100%.
  - Resultado (06/12/2026): `auditar_metadados.py --dominio piloto_credito` (D-011) grava
    `specs/piloto_credito/auditoria_metadados.json` com apelidos, só com as camadas do piloto (a origem só se lê,
    R1). Retrato inicial: 194 de 236 colunas descritas; as 42 sem descrição eram das 4 `dq.dqx_quarentena_<base>`,
    que o notebook do DQX recria a cada execução. O gerador passou a pôr no notebook as descrições dessas colunas;
    depois do deploy e do job (SUCCESS em 6,7 min), 22 de 22 tabelas e visões e 236 de 236 colunas descritas (100%).
- [x] **T5.2** Aplicar as tags de domínio, dono e área de negócio, e a tag `dado_pessoal` (P14, P15).
  - Verificação: 0 coluna pessoal sem tag.
  - Resultado (06/12/2026): `aplicar_semantica.py --dominio piloto_credito`, com o conteúdo em
    `dominios/piloto_credito/semantica.py`: domínio "Crédito piloto" e 3 subdomínios no Discover, tags em 12 schemas
    e nas 22 tabelas e visões principais, 6 Pages e 22 Wikis (`specs/piloto_credito/semantica_aplicada.json`).
    `dado_pessoal` em `cpf`, `nome`, `data_nascimento` e `renda_mensal` (silver, gold e quarentenas do DQX) e em
    `dq.quarentena.registro`. Auditoria: 13 colunas com tag e 0 coluna pessoal sem tag.
- [x] **T5.3** Montar a ontologia sem identificadores pessoais (P17).
  - Verificação: nenhum CPF, nome ou contato nas entidades.
  - Resultado (06/12/2026): `gerar_ontologia_sql.py --dominio piloto_credito` (conteúdo em
    `dominios/piloto_credito/ontologia_sql.py`) e `gerar_medalhao.py aplicar ontologia`, 13 de 13 comandos.
    `{catalogo_piloto}.ontologia` tem 6 entidades (cliente, contrato, posição da parcela, pagamento, regra de qualidade,
    linha barrada), mais `entidades`, `relacoes` (5) e `glossario` (6). Ligação só por `cliente_sk`; idade e renda
    só como faixa. No warehouse: 79 colunas, todas descritas, nenhuma em `PROIBIDAS`; nenhum valor de texto igual a um
    CPF ou nome da gold; mesmas linhas da origem em cada entidade. Depois da semântica: 31 de 31 Wikis, 315 de 315
    colunas descritas, 0 coluna pessoal sem tag.
- [x] **T5.4** Criar as metric views, inclusive a de qualidade (P18, P19). Início e fechamento são calculados no total
  (L86).
  - Verificação: cada métrica bate com um SQL de referência.
  - Resultado (06/12/2026): `mv_carteira_em_aberto`, `mv_atraso`, `mv_recebimentos` e `mv_qualidade` em
    `{catalogo_piloto}.ontologia` (D-011). Abertura e fechamento vêm de marcas calculadas na carteira inteira, não de
    janela por grupo (L86). `gerar_ontologia_sql.py --dominio piloto_credito --conferir`: 9 de 9 conferências iguais
    ao SQL de referência, linha a linha (`specs/piloto_credito/CONFERENCIA_METRICAS.md`). Depois da semântica: 36 de
    36 Wikis, 392 de 392 colunas descritas. Não verificado: um grupo que surge no meio do mês, porque a foto tem só
    nov/2026.

- [x] **T5.5** Gerar o modelo de entidade e relacionamento da base (`modelo_dados.py gerar` e `conferir`, P42).
  - Declare em `CHAVES` e `RELACOES` as chaves e os relacionamentos das tabelas sem constraint. Nome de coluna errado
    para o gerador.
  - Verificação: `conferir` sem falha:
    - toda tabela numa base e toda FK no modelo;
    - chave única nos dados;
    - linhagem de entrada, ou o script que gera a tabela.
  - Resultado (06/12/2026): `modelo_dados.py --dominio piloto_credito gerar` e `conferir`, com o conteúdo em
    `dominios/piloto_credito/modelo.py`. Saída em `specs/piloto_credito/modelo_dados/` (um documento e um diagrama
    por base) e `modelo_dados.json`, com apelidos: 36 entidades em 5 bases, 20 relacionamentos, 20 com chave; a
    origem aparece na linhagem como `origem.origem_a` a `origem_d`. `conferir`: 11 de 11 ok. A chave da
    `dq.quarentena` não é única de propósito (contrato nulo da `origem_c` e pagamento repetido da `origem_d`).
- [x] **T5.6** Publicar a Wiki de todo ativo (`aplicar_semantica.py`).
  - Wiki escrita à mão nas tabelas principais; nas outras, gerada pelo modelo do schema (`WIKI_BASE`).
  - Verificação: "Wikis publicadas: N/N" com N = todos os ativos; uma Wiki lida pela API traz chave, relacionamentos e
    linhagem.
  - Resultado (06/12/2026): auditoria e depois `aplicar_semantica.py --dominio piloto_credito`, "publicadas: 36/36"
    (os 36 ativos da auditoria). As 36 Wikis lidas pela API trazem "Chave e relacionamentos", "Linhagem" e o caminho
    `specs/piloto_credito/modelo_dados/`. Nas camadas do fluxo, todas dizem de onde vêm (ex.: `silver.posicao` vem de
    `origem.origem_c`, pelo apelido). E5 fechada.

## E6 · Consumo

- [x] **T6.0** Procurar a marca da empresa antes de qualquer painel ou relatório (`docs/marca/`).
  - Sem marca, use a paleta do projeto (`marca.json`) e diga isso.
  - Verificação: as cores dos geradores saem de `marca.json`; paleta nova de séries passa no validador (L97).
  - Resultado (06/12/2026): ainda não há marca da empresa. `docs/marca/marca.json` não muda desde 26/11 e diz
    `eh_marca_da_empresa: false`; não há sistema de design da conta nem arquivo do dono. O painel do piloto
    (`gerar_painel.py`) tira tema, estado e dimensões de `marca.json`. A única cor escrita no código é a do ícone do
    domínio no Discover (`semantica.py`), a mesma exceção do pos_venda. Nenhuma paleta nova de séries, então o
    validador não precisou rodar. Os painéis e a apresentação da E6 usam a paleta do projeto, sem chamá-la de marca.

- [x] **T6.1 · G7** Criar os espaços Genie por público, com instruções, exemplos e perguntas de avaliação com gabarito
  (P21). Antes, decidir sobre máscara para dado pessoal real.
  - Verificação: todo SQL validado no warehouse.
  - Resultado (06/12/2026): máscara decidida em D-012 (sem máscara; as fontes são só a ontologia, sem coluna pessoal).
    `governanca/genie.py --dominio piloto_credito` monta os 2 espaços a partir de `dominios/piloto_credito/genie_conteudo.py`,
    com os arquivos em `specs/piloto_credito/genie/` (apelidos, R10):
    - negócio: 3 metric views (carteira, atraso, recebimentos) e as entidades contrato e cliente; 13 SQL de exemplo,
      15 perguntas de avaliação, filtro "foto mais recente";
    - qualidade: a metric view de qualidade e a entidade regra_qualidade; 11 SQL de exemplo, 13 perguntas de
      avaliação, filtro "versão atual da regra".
    `validar`: 54 de 54 consultas válidas. `criar`: os 2 espaços criados; lidos de volta pela API, com 5 e 2 fontes,
    todas na ontologia do piloto, e o catálogo real no lugar do apelido. `testar` passa nos 2 domínios, e o pos_venda
    gera os mesmos arquivos. A `linha_barrada` ficou de fora (a chave da origem_a é o identificador do cliente). Falta o
    acesso do grupo da Genie (C01) aos espaços.
- [x] **T6.2** Avaliar a Genie e fazer a triagem (P24).
  - Verificação: acerto ≥ meta (anotar a meta em DECISOES).
  - Só na opção B (D-007): as perguntas de avaliação do espaço existente rodadas no novo, com o acerto dos dois lado a
    lado em COMPARACAO.
  - Resultado (06/12/2026): meta de 90% por espaço (D-004) atingida nos dois. `genie.py avaliar --dominio
    piloto_credito` (Conversation API, resultado inteiro comparado linha a linha com o gabarito): negócio 15 de 15
    (100%), qualidade 12 de 13 (92,3%), 27 de 28 no total; respostas em `specs/piloto_credito/genie/avaliacao.json`,
    com apelidos. Triagem da única diferença, "Quais regras têm mais de uma versão no catálogo?": a Genie seguiu o
    exemplo `versoes_e_vigencia` e listou as 2 versões de cada regra (12 linhas) em vez de uma linha por regra com a
    contagem (6). As regras são as mesmas 6 do gabarito: resposta certa em outro formato, causada pela proximidade
    entre o exemplo e a pergunta. Nada mudou no espaço para não ajustar o conteúdo à avaliação; fica anotado para a
    rodada com pessoas. A opção B não se aplica (D-007).
- [x] **T6.3 · G6** Fazer o deploy dos painéis por público, com uma página por fato (P22). O Power BI é opcional, com
  paridade (P23).
  - Verificação: `governanca/paineis.py checar`, `api` e `conferir` com 0 erros (P46): boas práticas, publicado, cada
    dataset com dado e a consulta de cada widget compilando; painel = BI indicador a indicador.
  - Resultado (06/12/2026): 2 painéis, um por público, os mesmos das Genies (D-012):
    - negócio, novo: "Piloto C08 · Crédito" (`gerar_painel_credito.py`), com as páginas Carteira e atraso (fato
      snapshot da posição) e Recebimentos (fato dos pagamentos), mais a de filtros (produto, canal, forma); 4
      datasets sobre as metric views da ontologia, 23 widgets, ligado ao espaço Genie de negócio. Saldo por dia ou na
      foto mais recente; abertura e fechamento do mês no total da carteira (L86), sem os filtros;
    - qualidade: o painel por regra da T4A.4, agora ligado ao espaço Genie de qualidade (a dica D01 sumiu).
    Conferência: `checar` 0 erros, 0 avisos e 0 dicas; os 4 datasets novos rodaram no warehouse antes do deploy
    (510, 99, 1 e 12.483 linhas); `bundle deploy` com o sim do dono (1 painel criado, 1 atualizado); `api` 0 erros
    (publicados, sem deriva) e `conferir --api --executar-widgets` 0 erros. O primeiro `api` logo depois do deploy deu
    P01 no painel novo, que ainda não aparecia na listagem do Lakeview; rodado de novo, 0. O `conferir` sem `--api` lê
    o catálogo do bundle, que fica vazio no Git (R10, L136): no piloto, use `--api`. O Power BI ficou de fora (opcional);
    "painel = BI" não se aplica. A leitura visual dos painéis fica com o dono.

- [x] **T6.4** Montar a apresentação do piloto, no fechamento (P48, D-008), com os números lidos do painel e das
  conferências, nunca digitados:
  - o problema e o desenho 3 (ORIGENS);
  - a descoberta contra o gabarito: 16 de 17, e o D6 que o gabarito não listava (CONFERENCIA_T12);
  - as 15 regras com o % que atende e o que não atende de cada uma (painel da T4A.4);
  - o medalhão, a Genie e os painéis, com as conferências;
  - o que o framework precisou mudar (L135, gerador do catálogo parametrizado) e o que ficou pendente.
  - Público: o dono do piloto. Uma por público, como no pos_venda, só se o dono pedir.
  - Verificação: cada número da apresentação tem a fonte citada; cores de `marca.json`; nasce privada, e só o dono
    compartilha.
  - Resultado (06/12): "Piloto C08: crédito de ponta a ponta", 11 slides, privada, aprovada pelo dono. Números lidos
    nesta data: o `ds_regras` e o `ds_resumo` do painel de qualidade (15 regras; 99,80% das checagens atendem, 99,66% das
    linhas sem erro, 2.963 linhas na quarentena), os datasets do painel de crédito sobre as metric views (saldo de
    R$ 31,19 mi em 30/11, 25,0% em atraso, 15,0% acima de 90 dias; recebimento líquido de R$ 301,49 mi),
    `CONFERENCIA_E3`, `CONFERENCIA_T12`, `CONFERENCIA_METRICAS`, a avaliação da Genie e as L135 e L136. Cada slide
    cita a fonte no rodapé; cores do molde, iguais às de `marca.json`. Ao conferir, uma frase foi corrigida: o
    "9 de 9" são conferências das 4 metric views, não 9 medidas. Não verificado: a leitura por outro público.

## E7 · Operação, custo e conformidade

- [x] **T7.1** Preencher a matriz de resiliência (P28).
  - Verificação: cada falha conhecida tem sinal e ação.
  - Resultado (06/12): [RESILIENCIA.md](RESILIENCIA.md), com 19 falhas próprias do piloto (job do medalhão, dados da
    origem, governança, Genie e painéis), cada uma com sinal, ação e o código ou a conferência que mostra o sinal; o que
    é comum continua na matriz do playbook. Cada comando citado foi conferido no código (`vars`, `testar`, `descobrir`,
    `--dominio`, `jobs repair-run`). Não verificado: as falhas não foram provocadas de propósito; a 16 (a tarefa `dqx`
    regrava as `dqx_quarentena_<base>` com `overwriteSchema` e pode apagar as descrições de coluna) espera a próxima
    execução do job, com auditoria depois. Sem alerta, quem percebe a falha é quem roda o job, até a E8.
- [x] **T7.2 · G10** Tags obrigatórias e políticas de uso (P31, P44).
  - Mostre ao dono as tags que já existem nas tabelas e na computação e pergunte quais são obrigatórias (D-006).
  - Grave a resposta e os perfis em `governanca/tags_obrigatorias.yml`; ponha as tags nos `resources/*.yml`, com
    `environment: ${bundle.target}`.
  - Entregue ao dono o passo a passo de `tags_obrigatorias.py politicas`; ele cria as políticas pela tela (L122).
  - Verificação: `tags_obrigatorias.py checar` sem falha; depois do deploy, `inventario` sem falta nos jobs e pipelines
    da base; PLT01 e TAG01 sem falha; nenhum custo da base sem dono.
  - Resultado (06/12, parcial): as tags já estavam decididas na D-006 (perfil `piloto-credito`), e o job do
    medalhão já tem as 4 (project, team, environment pelo target, cost_center). `tags_obrigatorias.py checar`: 9
    recursos de bundle, 0 falha (só avisos: cost_center provisório e política sem ID, em todos os perfis);
    `inventario` (API): `piloto_credito_medalhao` no perfil `piloto-credito`, sem falta. Tabelas: 36 de 36 nos 5
    schemas do piloto com `domain`, `data_owner` e `subject_area` (consulta ao `information_schema.table_tags`). O
    passo a passo da política `piloto-credito` foi entregue ao dono, que a cria pela tela (L122). Falta: PLT01, TAG01
    e o custo sem dono, que saem da conformidade (T7.3); o ID da política, quando o dono criar.
  - Fechamento (06/12, pela T7.3): PLT01 conforme no job do piloto; TAG01 36 de 36; custo do piloto com dono no
    FinOps (`piloto_credito`, US$ 0,45 a preço de lista em 06/12) e CO-03-01b (custo sem dono) em 0,0%. Fica com o
    dono: criar a política `piloto-credito` pela tela e passar o ID.
- [x] **T7.3** Rodar a conformidade com histórico (P35, P37).
  - Verificação: regras com meta e sonda das views gravando histórico.
  - Resultado (06/12): a conformidade só media o catálogo `pos_venda` (L137). Com o sim do dono, o escopo passou a
    vir da tag `domain` dos schemas (`escopo_dominios`): os 5 schemas do piloto entram, e o de origem fica fora (R1).
    `politicas`, `alertas`, `aplicar`, `registrar` e `conferir`: conferência ok, 27 regras com histórico de hoje; a
    sonda gravou 176 views (as 22 que não respondem são as de sempre, `finops.observability` e `workspace.default`).
    Piloto, por regra (verificados/conformes): DOC01 36/36 no domínio, DOC03 392/392, TAG01 36/36, TAG03 135/135,
    LGPD01 9/9, LGPD03 4/4, EST01 2/2, USO02 36/36, USO03 15/15; pendências: DOC04 (28 colunas com descrição
    abaixo de 15 caracteres), EST02 (14 de 19 ativos da gold e da ontologia sem certificação) e EST04 (36 com dono
    pessoa, como no pós-venda). Pós-venda: as 27 regras iguais à linha de base, fora as diferenças com causa
    conhecida (a visão nova, `alertas.json` atualizado e o `achados` que estava atrás da decisão das 4 tags no PLT01).
    O export de históricos troca o catálogo do piloto pelo apelido (2 testes novos).
- [x] **T7.5 · G6** (antes do T7.4) Publicar as chaves e ligar o teste diário de unicidade: `modelo_dados.py aplicar` e o
  deploy do job da sonda, com as tarefas `sonda` e `chaves` (P42, L100).
  - Verificação: job SUCCESS; `chaves_unicas` com todas as chaves únicas e nenhum erro.
  - Resultado (06/12/2026):
    - `modelo_dados.py --dominio piloto_credito aplicar` publicou 20 chaves (19 testadas; a `dq.quarentena` não é
      única de propósito) na mesma `pos_venda.conformidade.chaves_declaradas`;
    - o `aplicar` passou a trocar só as linhas do catálogo do domínio; as 134 do pós-venda ficaram;
    - o job da sonda não mudou, porque a tarefa `chaves` testa toda linha da tabela, de qualquer catálogo;
    - execução só da tarefa `chaves` (`run-now` com `only`): SUCCESS; no piloto, 19 de 19 únicas (6 PK do Unity
      Catalog e 13 lógicas), sem erro. Com as agendas, o piloto entra no teste das 06:45 sem deploy;
    - achado no pós-venda: `conformidade.colunas` deu 114 repetidas, porque a T7.3 pôs o catálogo do piloto na
      visão e a chave declarada não tinha `catalogo`. Com a chave corrigida e publicada de novo (sim do dono), a
      segunda execução deu 125 de 125 no pós-venda e 19 de 19 no piloto, sem erro.
- [x] **T7.4 · G9** Ligar as agendas e fazer commit e push, com varredura (R6).
  - Verificação:
    - varredura limpa;
    - `gerar_catalogo.py testar` e `validar` ok;
    - `docs/validar_docs.py` com "documentação ok";
    - CHANGELOG com as conferências.
  - Resultado (06/12/2026, com o sim do dono, depois da E8): a agenda do job às 07:00 (D-014) entrou no gerador
    (`gerar_medalhao.py`), com `pause_status` pela variável `carga_schedule_status`, que nasce `PAUSED` (R7); o target
    `dev` liga a agenda e o alerta de sustentação juntos (L106). `bundle validate` mostrou os dois `UNPAUSED`; o deploy
    atualizou o job e o alerta, e a API confirma `UNPAUSED` (job `0 0 7 * * ?`, alerta `0 35 7 * * ?`, America/Sao_Paulo).
    `gerar_medalhao.py testar`: 26 de 26 (o caso "job sem agenda" virou "agenda pela variável, pausada no bundle");
    `gerar_catalogo.py testar` e `validar` ok; `validar_docs.py`: 7 variáveis `*_status`, todas pausadas no bundle. A
    primeira execução da agenda é a de 07/12, às 07:00.
  - Conferência da manhã (07/12/2026, 07:42, só leitura, loop da madrugada): a execução da agenda (`PERIODIC`) começou
    às 07:00:06 e terminou em SUCCESS em 6,4 min; `sustentacao.sla_diario` do dia: 1 execução da agenda, fim às 07:06,
    atraso 0, "no prazo"; o alerta das 07:35 avaliou e ficou `OK` (nenhuma ocorrência, sem disparo); a sonda das 06:45
    (SUCCESS, 11,7 min) testou 21 de 21 chaves únicas do piloto, com as 2 do score (N49), e 127 de 127 no pós-venda, sem
    erro; as 4 `dqx_quarentena_<base>` e a `dq.quarentena` têm descrição.

## E8 · Sustentação (faça antes do T7.4, que liga as agendas)

- [x] **T8.1** Adaptar `sustentacao/gerar_sustentacao.py` (job da carga, pipeline, `SLA`, `TAREFAS`, tabelas de volume) e rodar `testar` (P40).
  - Verificação: `testar` passa sem criar objeto.
  - Resultado (06/12/2026): o gerador aceita `--dominio piloto_credito` (D-011, D-014); o conteúdo do piloto (job,
    meta, as 6 tarefas da matriz, volume e textos do painel) está em `dominios/piloto_credito/sustentacao.py`. A
    atribuição do job vem de uma `config_atribuicao` própria, porque a FinOps reconhece o piloto pela tag; o volume por
    execução são as linhas das 4 origens lidas pelo DQX (`dq.dqx_falhas_dia`); sem pipeline, `atualizacoes_pipeline`
    fica vazia e o painel não tem o gráfico dele. `testar`: 15 visões e 9 conjuntos do painel ok, sem criar objeto. A
    saída do pós-venda continuou idêntica.
- [x] **T8.2 · G5** Aplicar as visões de sustentação e rodar `conferir`.
  - Verificação: execuções e updates = tabelas de sistema; volume por execução = tabelas; toda coluna descrita.
  - Resultado (06/12/2026, com o sim do dono): `aplicar` criou o schema `sustentacao` com as tags do `silver` (inclusive
    `domain`) e `camada = sustentacao`, e as 15 visões. `conferir`: ok em todas as checagens. Execuções 5 = 5 e
    tarefas 29 = 29 contra `system.lakeflow`; updates 0 = 0; fato de posição 597.298 = 597.298; origens lidas na
    última execução 881.516 = soma das 4 origens; medianas iguais ao cálculo direto nas 6 tarefas; 6 de 6 tarefas na
    matriz; 0 colunas sem descrição. Conferência em `specs/piloto_credito/sustentacao_conferencia.json`.
- [x] **T8.3 · G6** Implantar o painel e o alerta de sustentação, com o alerta pausado.
  - Verificação: `bundle validate` ok; alerta PAUSED; até 4 disparos por dia (PLT06).
  - Resultado (06/12/2026, com o sim do dono): `bundle validate` ok; o deploy criou o painel "Piloto C08 ·
    Sustentação" (9 conjuntos) e o alerta, `PAUSED` pela API, 1 disparo por dia às 07:35 (variável `alerta_status`,
    padrão `PAUSED`, R7).
- [x] **T8.4** Escrever o manual de sustentação da base a partir de `docs/07_SUSTENTACAO.md`: catálogo, SLAs, rotina, runbooks, RACI e indicadores.
  - Verificação: cada tarefa do job com runbook; metas da base curta marcadas como provisórias; links resolvem.
  - Resultado (06/12/2026): [SUSTENTACAO.md](SUSTENTACAO.md), com um runbook por tarefa (5.1 a 5.6), mais o do SLA e o
    da chave repetida; as metas vêm de 5 execuções manuais e estão marcadas como provisórias; `validar_docs.py`
    confere os links.

## E9 · Antes × depois (fechamento, P49)

- [x] **T9.1** Registrar a base em `DOMINIOS` de `governanca/antes_depois.py` e gerar o antes × depois
  (`gerar --dominio <nome>`), sem rede e sem cota.
  - Verificação: `antes_depois.py checar` sem falha; as 9 dimensões medidas dos dois lados, ou o motivo de cada
    "não medido" anotado aqui; nenhum número fora do que os arquivos citados dão.
  - Resultado (06/12/2026, a pedido do dono): [ANTES_DEPOIS.md](ANTES_DEPOIS.md) com 9 de 9 dimensões medidas;
    `checar` sem falha; só apelidos. Por exemplo: 0 de 34 colunas descritas → 392 de 392; 0 de 4 bases com chave
    declarada → 20 tabelas com chave, 19 no teste diário; nenhuma regra → 15 versionadas (9 de erro, 6 de aviso);
    nenhum espaço Genie → 2 espaços com 27 de 28 perguntas certas e 3 painéis.
- [x] **T9.2** Levar o antes × depois às entregas por público (P48): o slide de antes × depois cita
  `ANTES_DEPOIS.md`, e o que ficou pendente com o dono aparece ao lado.
  - Verificação: cada número do slide está na tabela gerada; nada de ganho de negócio sem o número do negócio.
  - Resultado (06/12/2026, a pedido do dono): a apresentação "Piloto C08: crédito de ponta a ponta" ganhou o slide
    "Das 4 bases brutas a um domínio governado", com as 9 dimensões e os números de `ANTES_DEPOIS.md`, que ele cita no
    rodapé. O slide seguinte, do que falta, foi refeito: E0 a E9 feitas, a conferência da primeira manhã (07/12) e as
    3 decisões do dono. São 12 slides, e a apresentação continua privada. A tela foi conferida numa cópia local com o
    CSS da apresentação: nada sobrepõe o rodapé e não há texto abaixo de 24 px.

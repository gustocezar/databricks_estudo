# Testado × falta testar · o que já foi provado e o que ainda não

> Para quem precisa saber até onde confiar em cada bloco antes de usar, demonstrar ou reaplicar.
> **Última atualização:** 10/12/2026 (reavaliação das barreiras da v1.5.1 e critérios para o primeiro piloto real).
>
> Fontes: o campo **Não verificado** de cada prova do [framework](04_FRAMEWORK.md), a tabela "Situação" de
> [docs/README.md](README.md), o [backlog](../noturno/BACKLOG.md) e o [CHANGELOG](CHANGELOG.md).
>
> `docs/validar_docs.py` barra o push se faltar o campo **Não verificado** numa prova, ou se uma prática com pendência
> não aparecer na [seção 3](#3--práticas-do-framework-com-algo-não-verificado).

## Como ler

- **Testado:** rodou de verdade, no workspace ou no CI, e o resultado está registrado, com a data e o número.
- **Só sem rede ou simulado:** teste sem rede, ensaio com dado fictício ou warehouse simulado. Prova a lógica, não o
  workspace.
- **Falta testar:** nunca rodou de verdade. A coluna "Espera" diz o motivo:

| Motivo | Quer dizer |
|---|---|
| cota | precisa do warehouse, e a cota diária do Free Edition acabou (L125) |
| dono | gasta cota ou muda o workspace, e espera o sim do dono (AGENTS.md) |
| negócio | espera uma resposta da área dona do dado |
| segredos | o CI só faz essa parte com `DATABRICKS_HOST` e `DATABRICKS_TOKEN` no GitHub (C06) |
| Windows | o Power BI Desktop só roda no Windows |
| base real | só se prova numa base que não seja o pos_venda |
| pessoas | depende de alguém usar ou ler |

## Em uma página

Os cinco buracos que mais importam hoje:

1. **Dia sem cota.** Nem a carga, nem a sonda, nem os alertas rodam, e nada registra falha (L125). Foi o que
   aconteceu em 03/12. Quem percebe é a rotina diária do [manual de sustentação](07_SUSTENTACAO.md). O dono decidiu
   não reprocessar 03/12, porque o dado do dia já estava carregado (C22). Depois de um dia assim, a tarefa
   `ligar_dqx_studio` religa o Lakebase do Studio, mas isso ainda não rodou de verdade (L130).
2. **CI sem os segredos do Databricks.** Em todo push rodam a varredura, a compilação, os YAML, os testes sem rede e
   os links. A validação dos bundles e os 36 cenários BDD não rodam no GitHub (C06). Os cenários rodam todo dia no
   portão da carga.
3. **O que só o warehouse prova** espera a cota: a paridade da linhagem (P45), que precisa de uma base real.
4. **O que espera decisão do dono:**
   - as tags dos 8 recursos fora do repositório e o vínculo dos 6 jobs da observabilidade à política (4ª exceção) (P44);
   - quem entra no grupo `genie_pos_venda_leitores` (C01): as permissões do grupo estão aplicadas desde 05/12, e o
     workspace só tem 1 usuário, o dono. Depois de pôr alguém no grupo, rode `governanca/acesso_genie.py aplicar`
     (L133).
   - a C26 (evento fora de ordem na gold) foi decidida em 05/12: só o runbook, sem conferência automática. Os outros
     7 achados das revisões de 03/12 e 04/12 foram aplicados em 04/12: N37 a N41, em que uma verificação aprovava sem prova (L119), e N42 e N43, em que uma
     troca em dois passos deixava o dado pela metade (L102).
   - os 11 achados das rodadas de 05/12 e 06/12 foram triados em 07/12. Os 4 de prioridade 1 (L119) foram
     corrigidos no mesmo dia, com o sim do dono, e os ensaios das rodadas deixaram de reproduzi-los:
     - N58 e N59, no planejador modular;
     - N65, na conferência da manhã;
     - N66, no preflight do loop.
     Na mesma tarde, com o sim do dono, N60 a N64 também foram corrigidos (contagem de violações × linhas, tags de
     coluna no antes × depois, V4 por ramo, fração com 4 algarismos na Genie e `--dia` com duas datas na chave), e o
     N57 se mostrou sem defeito (o score é por base e fonte). N67 e N68 (prioridade 3) foram corrigidos no mesmo dia, com o sim do dono, só no código: a exportação de históricos tem trava, pasta parcial única e lote assinado (`exportar_historicos.py testar` 14/14; o caso das duas exportações juntas falha no código antigo), e o painel do tuning só mostra coleta publicada por inteiro (`tuning.py testar` 41/41). O `publicar` do tuning e o deploy do painel saíram em 08/12, com o sim do dono (L142). Falta a próxima exportação semanal real. A revisão de 07/12 (locação e energia) foi triada no mesmo dia: dos
     6 achados, os 2 do planejador já não se reproduzem (`testar_planos.py` 6/6 depois do N58 e do N59) e 4 viraram
     N69 a N72 (versão do KPI e reconciliação com prioridade 1; paridade e P0 na maturidade com prioridade 2), corrigidos no
     mesmo dia com o sim do dono e aplicados (`v_kpi_paridade` 38 de 38 iguais; `v_reconciliacao` 236 de 236 dias
     fechando). Em 08/12, `testar_observabilidade.py` passou 4/4 em DuckDB. O teste de planejamento passou 6/6. A [rodada de 08/12](../analise_independente/rodada_2026-12-08/README.md) reproduziu dois casos adicionais: perda de uma tarefa própria e inclusão de uma coleta incompleta de outra base na mesma data. Triados no mesmo dia como N76 e N75 e corrigidos com o sim do dono: o `ensaio_multibase.py` passa 2/2, `modulos.py testar` 25/25, `tuning.py testar` 43/43 e `paineis.py conferir --painel tuning` 0 erros no warehouse; o deploy do painel saiu com o sim do dono (`5237d58`; `api` e `conferir --api` com 0 erros). A C30 (host fixo, do parecer externo
     de 07/12; eram 7 bundles, não 3) foi feita em 12/12 com a opção A: os 7 validam com o mesmo host, pelo perfil, e
     as mesmas agendas, e o `noturno.py testar` barra host fixo. Os 7 foram implantados em 12/12, com o sim do dono:
     0 recursos alterados, agendas iguais no workspace e 0 deriva. A conferência da manhã e o preflight corrigidos ainda não rodaram
     contra o workspace: o `ler` e o `preflight` reais ficam para a próxima manhã e a próxima rodada.
5. **O que esta máquina não alcança:**
   - o Power BI Desktop (C07);
   - o spec numa base real (C08);
   - perguntas de pessoas reais à Genie (P33);
   - a leitura do manual e das apresentações pelo cliente (P48).

## 1 · Por bloco

| Bloco | Testado | Falta testar | Espera |
|---|---|---|---|
| Dados, medalhão e carga diária | job ligado às 05:00 desde 24/11; no prazo de 25 a 29/11 (5 de 5); o mesmo dia carregado duas vezes não duplica; fato das baixas = eventos BAIXA da silver (384.241 baixas, R$ 47.321.709,37); 17/17 chaves primárias únicas; coerência das versões na fato real em 04/12: 34.026.469 linhas, 0 incoerentes, 15,9 s; ensaio do backfill fora de ordem num schema temporário em 04/12 (o MERGE corrigiu 2 linhas e o portão reprovou o caso quebrado) | a coerência das versões dentro da carga, que começa em 05/12 | tempo |
| Qualidade: barreira e DQX | trilha A num job real em 24/11 (3.229 em quarentena, igual à barreira) e de novo em 28/11; Studio (trilha B) às 06:30 desde 24/11, com 8 semanas de histórico; 138 de 224 regras com exemplo, e as 86 em zero explicadas; a tarefa `ligar_dqx_studio` religando o Lakebase, só sem rede: 11 casos e 5 defeitos plantados, no CI desde 04/12 | a tarefa religando o Lakebase num job real (L130) | cota |
| Regras de cálculo (BDD) | 36/36 cenários no portão da carga, todo dia; paridade 100% em 29,9 milhões de linhas da gold; multa v2 (10/12, N87): 42/42 cenários contra o Unity Catalog e, na gold, 34.293.070 linhas sem divergência em multa e total, com 132 que mudam pela versão 2; 42/42 no portão da carga e multa v2 no SQL (10/12, N93): fato de 11/01/2027 com 267.813 linhas e 0 fora da v2, de 10/01 com 0 fora da v1 | os cenários no CI (C06); a multa v2 em linha apta com 0 dia de atraso (a barreira recusa o vencimento no próprio dia) | segredos; o gerador não produz o caso |
| Catálogo de regras com vigência | `conferir` 11/11; BDD do catálogo 8/8; 17 testes sem rede; ensaio fictício de vigência: DQX = SQL nas 15 checagens; primeira triagem em 30/11; a regra `evento_repetido` aplicada e conferida no workspace em 04/12 (`conferir` 13/13); eval da vigência sem rede em 06/12 (V1 a V4 ok no pós-venda, no ensaio e nas 4 bases do piloto; `testar` 17/17, no CI); a regra `ponto_venda_sem_codigo` (aviso do I38, C33) aprovada em 08/12 e conferida sem rede (`validar` 16 regras, `testar` sem falha) ; aplicada no workspace em 08/12 (`conferir` 13/13, 16 versões = YAML; deploy do `dqx_codigo` com o YAML igual ao do repositório); falhas medidas em 08/12 pelo job do DQX como código (17 regras, 1.718.895 linhas): `ponto_venda_sem_codigo` 29 = contagem direta na bronze (todas do I38, em 09/01/2027) e `baixa_informada_no_prazo` 0 = contagem direta (as 388.083 baixas com data têm `data_baixa` = `data_extracao`); depois do incidente I39 (10/01/2027), em 08/12: **36 no DQX = 36 na contagem direta**, todas do I39; a barreira lendo a vigência com 3 regras de erro na versão 2, no dia 11/01/2027 (10/12, run 877955421426099): versão 2 em 11/01 e 1 em 10/01 na `v_falhas_regras`, `CANCELADO` apto (26), grafia normalizada (27), `PAGO` barrado (17), `ESTORNO` apto (33) com a pendência reaberta, `conferir` ok (21 versões = YAML); **no fechamento da v1.6.0 (11/12, run 463750584147280), o DQX como código com as versões 2**: elas julgaram só as 8.414 linhas de 11/01 (`email_ausente` v2 199, `tipo_evento_invalido` v2 49 = barreira, `valores_fora_da_regra` v2 50), DQX = válidos + quarentena (1.735.404) ; **carga com o padrão `proximo` (v1.6.1, 11/12, run 271568890057881)**: 2027-01-12 carregado sozinho, 8.214 = silver 8.214 + quarentena 0 ; **as regras do DQX Studio com as versões 2 (C41, 12/12)**: vigência pela data do dado na expressão, 7 modelos novos nas 5 tabelas afetadas; na quarentena do Studio, desde 11/01, só falhas reais (status 18 = PAGO, cálculo 50 = incidentes no bronze; 0 na silver e na fato), e antes de 11/01 os mesmos 23, 113 e 4 ; **a trilha A com a grafia normalizada e as métricas do DQX (N100 e N95, 12/12, run 936485520750259)**: `status_cobranca_invalido` v2 em 11/01 18 no DQX × 17 na barreira (a diferença é 1 linha PAGO com tipo de evento nulo, que a barreira barra pelo tipo); `eval_vigencia.py metricas`: 21 impressões = 21 do DQX, cada versão checando só o seu período (v1 1.726.990, v2 25.115) | a reabertura de uma pendência que já tinha sido paga (os estornos plantados caem em pendências nunca pagas) | agenda da trilha A; gerador; sim do dono |
| Governança e metadados | 2.120 de 2.120 colunas principais e 682 de 682 legadas descritas; `dado_pessoal` em 387 colunas principais e 152 legadas, 0 sem tag (28/11) | nada em aberto | — |
| Modelo de dados e Wikis | Wiki em 160 de 160 ativos; unicidade das chaves testada todo dia na tarefa `chaves` da sonda | nada em aberto | — |
| Contrato de dados da gold | ODCS v3.1.0 válido no esquema oficial; 17 tabelas, 213 colunas e 87 regras lidas pela API (02/12); a leitura pelo warehouse igual à da API em 04/12, depois de acertar o nome do tipo (N33); a tarefa `contrato` implantada na sonda e rodada em 04/12: 17 tabelas prometidas, 0 quebras e 0 avisos | nada em aberto | — |
| Ontologia, metric views e Genie | Genie 30/30 no gabarito (01/12); `reavaliar` 30/30 em 04/12, com o comparador que confere o nome das medidas (N40); configuração da v1.2 aplicada duas vezes em 04/12: `validar` 43/43, `criar` aceito, gabarito 28/30 e, com o comparador corrigido, 29/30 (regressão no acumulado do ano), com volta à anterior nas duas; com a orientação do acumulado reescrita, 30/30, e a v1.2 ficou (L132); em 06/12, 28/30 (o saldo de hoje foi para a função da curva ABC nos 2 espaços); com o COMMENT da função reescrito, 4/4 nas repetições e 29/30, com a reprovação restante acertando nas 2 repetições (L134); nenhum `cliente_id` na ontologia; médias móveis iguais ao SQL direto | perguntas de pessoas reais: as 249 de novembro vieram da API (P33) | pessoas |
| Painéis AI/BI | `checar` e `api`: 0 erros e 0 avisos nos 5 painéis do projeto, publicados e iguais ao repositório (04/12, com o do tuning); `conferir` em 04/12: 5 painéis, 39 datasets (38 com dado; o `ds_alerta` da sustentação vazio é o dia bom) e 122 widgets compilados, 0 erros (C21, L131); em 08/12, `api` com 8 painéis, 0 erros e 0 avisos, sem as cópias de `.claude/worktrees/` que antes entravam na conta (N44) | o `--executar-widgets`, opcional | cota |
| Power BI | 104 arquivos válidos nos esquemas oficiais; paridade 23/23 com o painel (01/12) | abrir no Power BI Desktop (C07); o `powerbi-analyzer` depois da primeira atualização (D02) | Windows |
| Custo e uso (FinOps) | `conferir` ok em 30/11: base FOCUS = billing e o mesmo custo por funcionalidade, projeto e rateio; **visão executiva e operacional (12/12)**: as 7 visões novas e as 2 de alerta respondem, e as 19 checagens passam (`exec_custo_mensal` = base, US$ 1.656,98; consumo SQL = rateio; deltas da anomalia = delta do dia em 17 dias; forecast em 9 séries sem linha fora da faixa; regressão sem coluna de texto; erros = `query.history`, 3.203); painel `checar` e `conferir` com 0 erros (19 datasets com dado); **deploy em 12/12 (sim do dono)**: painel publicado com `embed_credentials`, 2 alertas `PAUSED`, `paineis.py api` com 0 erros e 0 avisos depois da correção dos textos; **N106 (12/12)**: rateio gravado em `rateio_sql_consulta`, igual ao cálculo completo até D-2 (US$ 1.206,49; 30.734 linhas), job manual `SUCCESS` em 40 s, leitura do rateio em 2 s | um disparo real de cada alerta (pausados até o dono ligar); o forecast subestimou o backtest (US$ 162,66 × US$ 297,20); os limiares, a rever em 2 semanas (D2); a agenda diária do job do rateio (pausada até o dono ligar) | dono; tempo |
| Conformidade e observabilidade | sonda diária às 06:45 desde 26/11; 10.525 verificações em 259 ativos (02/12); a versão nova da sonda, com a tarefa `contrato` e as 4 tags, implantada em 04/12 | nada em aberto | — |
| Sustentação | `conferir` ok em 04/12, com a matriz por tarefa e a linha da `gold_fato_snapshot` (N34); alerta das 06:20 ligado desde 24/11; SLA no prazo de 25 a 29/11 | o aviso no dia sem cota (L125); as metas definitivas, que pedem 20 execuções da agenda (9 em 04/12) | cota |
| Tags obrigatórias (P44) | `testar` 12/12; `checar` com 8 de 8 recursos no CI; no workspace, 8 de 16 jobs e pipelines com as 4 tags depois dos deploys de 04/12 (carga, conformidade, medalhão e DQX como código); em 12/12, as 3 políticas de uso criadas e 12 recursos vinculados (`inventario`), com `checar` exigindo o `budget_policy_id` | as tags nos 8 fora do repositório; os 6 jobs da observabilidade sem política; o PLT01 e as tags no billing, que a sonda e o dia seguinte medem | dono |
| Tuning das tabelas largas (P47) | `testar` 39/39 sem rede, com a republicação que falha em cada instrução (N43, 04/12); `inventario` pela API nas 3 origens; painel sem erro nem aviso no P46; `uso --executar` em 04/12: 3 tabelas, 3 recomendações (N36); `publicar` e deploy do painel em 04/12 (C20); em 08/12, o `publicar` com a `publicacoes` (coleta de 04/12: 3, 240 e 3 linhas, iguais às 3 tabelas), o deploy do N68 e o `conferir` do painel publicado, 0 erros, depois de corrigir o `INTERNAL_ERROR` da subconsulta correlacionada (L142; `testar` 42/42) | o `comparar` antes e depois, se o dono aplicar uma recomendação; o `publicar` com `REPLACE WHERE` no warehouse (N43) | dono |
| Linhagem da base (P45) | `testar` 34/34 (04/12, com a paridade por dia da fato, N41); `verificar` em 51 s, sem warehouse; `avaliar` com 88 de 92 checagens | a paridade dos números (`comparar --executar`), que no pos_venda espera também o `--dia` do modelo novo | cota |
| Cenário por nível de acesso (P43) | 38 testes sem rede; N0 provado com um service principal de teste, depois apagado | a semântica N0 e a Genie aplicadas por uma identidade sem privilégio | dono |
| Loop noturno | rodada de 30/11 no Mac; preparo para a nuvem pronto | a tarefa na nuvem: o teste e a troca das tarefas (C23) | dono |
| Entrega por público (P48) | 31 slides conferidos por script; `validar_docs.py` sem erro | a leitura pelo cliente e pelas diretorias; a revisão das apresentações na tela | pessoas |
| Antes × depois (P49) | `antes_depois.py testar` 11/11 sem rede (07/12, no CI; violações × linhas distintas e tags de coluna, N60 e N61), com plano que deixa módulos de fora; no piloto C08, `gerar` e `checar` com 9 de 9 dimensões medidas. Em 06/12, sinistros mediu uma dimensão das nove e excluiu oito pelo plano. [Auditoria das contagens](../analise_independente/rodada_2026-12-06/README.md) | a leitura do slide pela diretoria e pelo cliente e a contagem corrigida de registros distintos e tags de coluna (N60 e N61, triados em 07/12) | pessoas e dono |
| Módulos (P50) | `modulos.py checar` (54 tarefas em 13 módulos) e `testar` 21/21 sem rede (06/12, no CI); `avaliar` no piloto C08 e no ensaio do existente; segunda base de ponta a ponta (piloto de sinistros, só regras e qualidade): deploy e execução do DQX com SUCCESS, 8 de 10 defeitos medidos com o número exato (`gerar_qualidade.py testar` 8/8 no CI) | replanejamento completo e consistente, confirmação da carga usada por sustentação e plano parcial com medalhão; painel de qualidade (T4A.4) e slide (T9.2) da segunda base; a leitura do `MODULOS.md` pelo dono | cota, pessoas |
| Score de qualidade (P51) | `gerar_catalogo.py testar` sem rede (07/12, no CI): nota ponderada, veto, cobertura, `sem_meta` e SQL multibase; os 3 domínios gerados de novo, com os testes deles passando; | aplicado em 07/12 nos 3 domínios, com tags; SQL = Python em 29/12 (98,46, `parcial`); pos_venda todo `parcial`, a origem_e dos sinistros chega a `sem_meta` | um dia `vetado` com dado real; as regras P0 e a meta (dono); a cobertura por base; a política de bloqueio com contingência | dono |
| Qualidade central (N50 a N53) | `qualidade_central.py testar` no CI; `conferir` em 07/12: central = soma das fontes nos 3 domínios, reconciliação 236/236 dias, negócio 1.180/1.180 dia×atributo, incidentes nos 3 domínios | o `job_run_id`, que as fontes não gravam; a reconciliação financeira na gold e nas etapas dos pilotos; a leitura dos incidentes `em_acao` pelo dono; as Wikis no catálogo do piloto | dono |
| Módulo de governança e consumo (07/12, P53) | `maturidade.py testar` sem rede (10 casos, no CI); `avaliar`: 8 pilares medidos a partir das evidências gravadas, cada critério com a fonte e a data | o medidor numa segunda base; a leitura do quadro pela diretoria; as fontes envelhecem com as conferências (a prontidão da ontologia é de 26/11) | time de dados |
| Resiliência do framework (08/12, N77 a N84) | `validar_docs.py` confere as 4 frases com o tamanho do catálogo de regras (falhou com 16, como devia); `aplicar_semantica.py testar` 3/3, `deriva_deploy.py testar` 10/10 e `regressao_ensaios.py testar` 9/9 no CI; `regressao_ensaios.py rodar` 15/15 arquivos e 76 cenários com o desfecho esperado (N83), em duas rodadas; `deriva_deploy.py verificar` em 08/12: 2 pilotos com o catálogo de regras de antes da P51; depois do deploy (sim do dono), 0 de 10 com deriva; desde a N82, lendo sempre os 98 arquivos que rodam; as duas tabelas `catalogo_regras` dos pilotos já tinham as 21 colunas da P51 (`information_schema`) ; **N98 (12/12): cada asserção de função composta é um cenário próprio** (`fn():linha N`): `regressao_ensaios.py testar` 18/18, com 2 casos novos (a segunda asserção roda com a primeira falhando; asserção em laço com a primeira falha); `rodar` 15/15 arquivos e 124 cenários (eram 76): 48 asserções que antes nem rodavam, 17 falham (estado corrigido) e 31 passam, todas triadas com motivo | a barreira da N78 numa aplicação real da semântica, a cobertura do N79 quando o commit coincide e a execução independente dos cenários históricos do N80. O passo novo já rodou no CI em 08/12 e três ensaios seguem obsoletos. | time de dados |
| Completude por coluna crítica (07/12, N56) | `qualidade_central.py testar` (4 casos novos); `conferir` 12/12: `canal_ultimo_contato` na última foto 265.252/265.252 = contagem direta; 6 tabelas e 55 pares tabela-coluna (53 colunas e 2 condicionais, explicados em 07/12); a Wiki e as 6 tags da `v_completude` conferidas pela API em 07/12 (`aplicar_semantica.py`, 44 tags novas no schema `qualidade_central`); **triagem das 68 candidatas do DQProfiler em 08/12** ([TRIAGEM_COMPLETUDE](../dqx_codigo/poc/TRIAGEM_COMPLETUDE.md): 12 já críticas na bronze, 13 medidas na gold, 7 a propor, 24 descritivas ou derivadas, 12 de cadastro pessoal; vazios medidos na bronze) ; as 7 propostas no `COMPLETUDE` em 08/12: 62 pares, `ponto_venda_codigo` com 29 vazios no último dia = contagem direta, `conferir` 12/12; no fechamento da v1.4.0 (08/12), a Wiki da visão corrigida para os 62 pares (dizia 55), com o teste `qualidade_central.py testar` que barra a Wiki atrasada; **nota de preenchimento em 08/12** (`v_nota_preenchimento`, média das colunas, conta escolhida pelo dono): `testar` com uma coluna vazia e uma cheia dando 50 e a visão igual ao Python em SQLite, `conferir` com a nota do último dia = média das taxas da `v_completude` nos 6 produtos (de 96,43 em `cadastro_produto` a 100 na carteira e na recuperação), Wiki `PUBLISHED` | a nota lida por quem decide (painel ou Genie ainda não a mostram); a causa de cada lacuna (por exemplo, 73 pendências sem apólice e 21 sem valor na foto de 09/01/2027) | cota (08/12) |
| Custo da qualidade (07/12, lacunas 9 e 3) | `qualidade_central.py testar` (4 casos novos); `conferir`: `v_custo` = FinOps nos 4 jobs (US$ 32,1046 em 310 execuções em 30 dias); desde 07/12, também as linhas do DQX Studio pelas validações do app (282.872 por execução, US$ 0,000371 por mil) | o `job_run_id` nas fontes da `v_falhas` (o DQX Studio já grava); o custo da qualidade sozinha no medalhão do C08 (job com carga) |
| Schema drift (07/12) | `schema_drift.py testar` (10/10); primeira foto = `conformidade.colunas` (5.335 colunas); prova sintética: os 5 tipos de mudança; tarefa `drift` da sonda SUCCESS (run 181842953897570); **primeira comparação real em 08/12** (sonda pela agenda): fotos de 07/12 e 08/12 (5.335 e 5.345 colunas), 3 mudanças, todas explicadas pelo CHANGELOG de 07/12 (`v_custo` com 2 colunas de tipo novo e a `v_completude` nova) | um drift fora do domínio (`de_fora`) e o alerta de uma mudança que ninguém anunciou |
| Caso integrado (07/12, critério da próxima versão) | `caso_integrado.py testar` (10/10); `conferir`: 12/12 na foto de 09/01/2027, com os 4 números iguais às fichas dos KPIs; 350 das 372 baixas sem foto explicadas pela quarentena | nada: desde 07/12, todos os achados têm a causa medida (372 baixas sem foto = 350 + 22 da quarentena; órfãs pelo I34 e 1 apólice pelo I19) |
| POC de profiling (07/12, T4A.1) | `DQProfiler` numa amostra de 2% da bronze (run 253204401942045): 137 candidatas, triadas em `dqx_codigo/poc/RESULTADO.md`; a API do Data Quality Monitoring responde ; desde 07/12, o monitor de anomalia ligado na gold, com a primeira varredura SUCCESS e 20 tabelas em `table_results` | a frequência e o custo diário do monitor, o primeiro alerta depois do treino; a revisão das candidatas pelo negócio |
| Mesmo KPI, mesmo número (P52) | `kpis.py testar` sem rede (07/12, no CI): 19 casos; `conferir --gravar` em 07/12: 38 de 38 consultas iguais à referência em 9 KPIs e 5 consumidores (gold, metric view, painel, Power BI pela lógica DAX, gabarito da Genie); `v_kpi_divergencias` vazia; Wiki das 5 novas; tarefa `kpis` na sonda pelo deploy e rodada sozinha em 07/12 (SUCCESS, 38 de 38); **pela agenda em 08/12** (run 1117741561476186, `PERIODIC` às 06:45, as 5 tarefas SUCCESS): 38 de 38 iguais em `kpi_paridade` | o Power BI Desktop (C07); a resposta da Genie na rotina diária; os KPIs dos pilotos |
| CI | varredura, compilação, YAML, testes sem rede e links em todo push; desde 07/12 (C31), a varredura cobre as amostras do DQX, procura 10 provedores de e-mail e roda `anonimizar_amostras.py` (testar 9/9, checar 0 achados) | a validação dos bundles e os cenários BDD (C06) | segredos |

Em 07/12, dois projetos sintéticos passaram nos 24 julgamentos de regras e nas seis notas diárias. O planejador passou em três de seis casos. A reconciliação omitiu um dia só no destino, a paridade de KPI reutilizou a medição da versão anterior e dois critérios de maturidade divergiram dos gabaritos. O E9 do crédito sinalizou três dimensões desatualizadas. Evidências na [rodada de 07/12](../analise_independente/rodada_2026-12-07/README.md).

Em 08/12, a [avaliação de adoção](../analise_independente/rodada_2026-12-08_fluxo_e_valor/README.md) confirmou as correções de multibase e o passo N80 no CI. Reproduziu o aceite de E9 com zero dimensões medidas, a ausência de leitura do artefato remoto quando o commit coincide no N79 e o cenário posterior pulado após uma asserção no N80. Seguem pendentes a prova com dado real e a medição do benefício pelo dono do projeto. **Triagem de 08/12:** os três procedem e viraram N81 a N83, com um quarto achado da triagem (N84: a N79 não via os arquivos citados nos YAML fora de `src/`); os quatro foram corrigidos no mesmo dia, com a contraprova da rodada como teste sem rede.

A [reavaliação de 10/12](../analise_independente/rodada_2026-12-10/README.md) confirmou o bloqueio do E9 vazio, a detecção de deriva com o mesmo commit em cópia limpa e a execução de comandos consecutivos do ensaio. Seguem pendentes comprovar execução na dimensão de qualidade do E9, comparar a deriva com o commit quando a cópia local difere e isolar os cenários dentro de funções compostas.

## 2 · Passo a passo do spec (outra base)

O [spec](../specs/aplicar-base-bruta/SPEC.md) e o [passo a passo](../specs/aplicar-base-bruta/PASSO_A_PASSO.md) saíram
do pos_venda, onde cada bloco roda (seção 1). O spec **nunca foi executado de ponta a ponta numa base real** (C08). Por
etapa, o que já foi ensaiado no pos_venda pelo caminho do spec:

| Etapa | Ensaiado no pos_venda | Falta |
|---|---|---|
| E0 · Acesso e permissões | T0.0b, linhagem (P45): 66 ativos a jusante; T0.2, cenário (P43): N2 neste workspace e N0 com o service principal; T0.6, tuning: o `inventario` e o `uso` (04/12) | nada; T0.5, a análise física das camadas (N26), rodou em 05/12 |
| E1 · Ficha da base | T1.2, descoberta guiada na bronze e no cadastro (N27, 05/12): bateu com o modelo; no piloto C08 (06/12), 16 dos 16 listados (o 17º, fora do gabarito, saiu numa regra do G4) defeitos plantados depois de 7 regras novas (L135); a descoberta pela Genie (N28, 12/12): 12 casos sem rede e, no workspace, o espaço `descoberta` (C29, opção A, fora do grupo da C01) com 5 de 5 respostas [Genie conferida] na bronze | a descoberta pela Genie numa base real (C08) |
| E2 · Mapeamento e regras | o questionário do negócio (P41) | as respostas do negócio (C05) |
| E3 · Medalhão, barreira e cálculo | construído e rodando todo dia; no piloto C08 (06/12), pelo warehouse: balanço origem = silver + quarentena + duplicatas nas 4 bases, fatos = silver, 5 PK com RELY e 7 FK (CONFERENCIA_E3) | T3.7 no pos_venda, `comparar --executar` (cota); no piloto, o job (T3.6) rodou com SUCCESS; falta a agenda, que só liga no G9 |
| E4 · Qualidade | trilha A num job real (24/11 e 28/11); trilha B é a do pos_venda; no piloto C08 (06/12), trilha A no fim do job, com erros do DQX = quarentena da barreira regra a regra; catálogo de regras no workspace (T4.8), com as falhas da barreira na visão = quarentena nas 4 bases e a fonte dqx = métricas do DQX nas 15 regras; plano de ação (T4.9) aprovado, com versão 2 dos avisos (limite de 1%) e triagem inicial (a pauta caiu de 561 para 3 linhas); depois do job, o DQX mede as 21 versões e a fonte dqx = métricas nas 15 regras | no piloto: T4A.1 (`DQProfiler`) e o primeiro rito de triagem (segunda, 07/12) |
| E5 · Governança, semântica e modelo | rodando no pos_venda; no piloto C08 (06/12), T5.1 a T5.4: 392 de 392 colunas descritas, 0 coluna pessoal sem tag, a ontologia sem coluna nem valor pessoal as 4 metric views iguais ao SQL de referência (9 de 9) o modelo de dados com 11 de 11 ok no `conferir` e as 36 Wikis com chave, relacionamentos e linhagem lidas pela API (E5 fechada), pelo `--dominio` | nada em aberto |
| E6 · Consumo | painéis no `checar`, na `api` e no `conferir` (04/12); no piloto C08 (06/12), o painel por regra com 0 erros nos três, depois da L136, e os 2 espaços Genie criados com 54 de 54 SQL válidos (T6.1) e avaliados com 27 de 28 (negócio 100%, qualidade 92,3%; meta de 90%, T6.2); o painel de negócio (2 páginas por fato) e o de qualidade, cada um ligado à Genie do seu público, com 0 erros no `checar`, na `api` e no `conferir` (T6.3); a apresentação para o dono, com a fonte de cada número, aprovada (T6.4) | no piloto: a leitura visual dos painéis, o acesso do grupo da Genie (C01), o uso por pessoas e a leitura da apresentação por outro público |
| E7 · Operação, custo e conformidade | rodando no pos_venda; a sonda nova, com a tarefa `contrato`, desde 04/12; no piloto C08 (06/12), a matriz de resiliência com 19 falhas, cada sinal e comando conferido no código (T7.1); tags no job e nas 36 tabelas (T7.2); a conformidade pela tag `domain`, com o pós-venda igual à linha de base e o piloto medido (T7.3, L137); as 20 chaves do piloto em `chaves_declaradas`, 19 de 19 únicas na tarefa `chaves`, e o pós-venda 125 de 125 com a chave de `conformidade.colunas` corrigida (T7.5); a agenda das 07:00 e o alerta das 07:35 ligados, `UNPAUSED` pela API (T7.4); em 07/12, a primeira execução da agenda (SUCCESS, 6,4 min), 21 de 21 chaves únicas na sonda das 06:45 e as descrições das `dqx_quarentena_<base>` | no piloto: as falhas não foram provocadas; a política de uso `piloto-credito` no billing (criada e vinculada em 12/12; o uso com as tags aparece no dia seguinte); o primeiro export semanal com o catálogo do piloto trocado pelo apelido |
| E8 · Sustentação | rodando desde 24/11; no piloto C08 (06/12), o mesmo gerador com `--dominio`: `testar` e `conferir` ok (execuções, tarefas e volume iguais às tabelas, 0 coluna sem descrição), painel e alerta implantados com o alerta pausado, e o manual com runbook por tarefa (T8.1 a T8.4, D-014); em 07/12, o SLA do primeiro dia da agenda no prazo (fim às 07:06, meta 07:30) | o aviso no dia sem cota (L125); no piloto, a linha de base de só 5 execuções manuais (metas provisórias) e o primeiro disparo real do alerta (em 07/12 ele avaliou e ficou `OK`, sem ocorrência) |
| Fechamento · agendas | ligadas desde 24/11, com o sim do dono | nada em aberto |

## 3 · Práticas do framework com algo não verificado

Cada prova do [framework](04_FRAMEWORK.md) termina com o campo **Não verificado**. Estas têm pendência:

| Prática | Não verificado |
|---|---|
| P01 | a hora em que a cota volta (L125) |
| P02 | o `bundle validate` no CI (C06; fora da v1.2 por decisão do dono, 05/12) |
| P03 | a validação dos bundles e os cenários BDD no CI (C06; fora da v1.2 por decisão do dono, 05/12) |
| P05 | um backfill fora de ordem de verdade na carga agendada (a coerência dentro da carga passou em 05/12, 0 incoerentes) (a presença depois de um evento fora de ordem fica no runbook, decisão C26 de 05/12) |
| P11 | a tarefa `ligar_dqx_studio` religando o Lakebase num job real (L130) |
| P15 | uma pessoa do grupo usando a Genie sem ler a gold, e as funções rodando com os direitos do dono delas (C01, 05/12; o workspace só tem o dono) |
| P20 | os cenários no CI (C06; fora da v1.2 por decisão do dono, 05/12) |
| P21 | perguntas de pessoas reais à Genie (P33) |
| P23 | abrir no Power BI Desktop (C07) |
| P25 | a nota de Domínios pela Discover, que pede `MANAGE DISCOVER` na conta para o service principal (v1.5.2 implantada em 05/12: 95,5 → 84,3, queda de régua) |
| P26 | os itens 11 e 12 do scanner, que só o Genie Workbench mede (scanner de 05/12: 8/12, avisos de 3 para 1) |
| P28 | o aviso no dia sem cota (L125) |
| P39 | o spec do G1 em diante no piloto (C08) e com o Copilot; a descoberta pela Genie numa base real (no pos_venda, N28 em 12/12: 5 de 5 respostas [Genie conferida]). Já rodaram: a análise física (N26) e a descoberta guiada (N27) em 05/12, e o piloto até a E3 em 06/12 (descoberta com 16 de 17 defeitos; as 15 regras batem com o gabarito; medalhão conferido e job com SUCCESS; DQX como código igual à barreira regra a regra) |
| P40 | as metas definitivas; o aviso no dia sem cota (L125) |
| P41 | as respostas do negócio (C05) e a detecção automática de uma regressão isolada em cada ramo da visão de falhas |
| P43 | a semântica N0 e a Genie aplicadas por uma identidade sem privilégio |
| P44 | as tags nos 8 jobs e pipelines fora do repositório; os 6 jobs da observabilidade sem política; as tags da política no billing |
| P45 | a paridade dos números (`comparar --executar`); no pos_venda, também o `--dia` do modelo novo |
| P47 | o `comparar` antes e depois, se o dono aplicar uma recomendação (o `publicar` com `REPLACE WHERE` passou em 05/12); o painel com várias bases publicadas de verdade no workspace (N75 provado em SQLite e com a consulta no warehouse de uma base só) |
| P48 | a leitura pelo cliente e pelas diretorias; a revisão das apresentações na tela |
| P49 | a leitura do slide pela diretoria e pelo cliente, a contagem corrigida de registros distintos e tags de coluna e a atualização do quadro do crédito |
| P50 | repetição sem mudança de arquivo, replanejamento completo e consistente, confirmação da carga usada por sustentação e plano parcial com medalhão; painel (T4A.4) e slide (T9.2) do piloto de sinistros; a leitura do `MODULOS.md` pelo dono; módulo feito à mão sem `[x]` nem evidência aparece como `aplicar` |
| P51 | a reconciliação corrigida para datas exclusivas do destino, um dia `vetado` com dado real (a primeira P0, `baixa_sem_data_ou_valor_pago`, foi declarada em 09/12 e espera a cota para entrar no Unity Catalog e no score); a meta pelo dono; a cobertura por base; a política de bloqueio com contingência |
| P52 | a separação por versão depois da correção; o Power BI Desktop (C07); a resposta da Genie na rotina diária; os KPIs dos pilotos |
| P53 | a cobertura dos pares de KPI, a contagem de regras P0 no workspace (no YAML, 1 desde 09/12; o quadro sobe o pilar de qualidade ao nível 3), o medidor numa segunda base; a leitura do quadro de maturidade pela diretoria |

Das 53 práticas, as que não estão nesta tabela não têm nada em aberto no backlog nem na "Situação" em 04/12/2026.

## 4 · Como manter

- **Prova nova** no framework termina com `**Não verificado:**`. Sem pendência, escreva "nada em aberto". O validador
  exige o campo e cobra a prática nesta seção 3 quando há pendência.
- **Um item foi testado:** passe-o para "Testado" na seção 1, com a data e o número. Tire-o do campo **Não verificado**
  da prática e registre a conferência no CHANGELOG.
- **Toda pendência tem um item no [backlog](../noturno/BACKLOG.md)**, com o código entre parênteses. O loop noturno pega
  só o que cabe na autonomia dele; o resto espera o dono.

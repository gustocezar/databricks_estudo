# Backlog do loop noturno

Gerado por `python3 noturno/noturno.py backlog gerar` a partir de [itens.json](itens.json). Não edite à mão. O plano está no [README](README.md).

| Classe | O que significa |
|---|---|
| A | autônomo: repositório ou leitura no workspace |
| B | autônomo com cota: muda o workspace de forma idempotente, dentro do teto |
| C | decisão ou ação do dono: o loop só lembra no relatório |
| D | espera um gatilho externo |

## Em aberto (37)

| Id | Classe | Prioridade | Estado | Item | Origem |
|---|---|---|---|---|---|
| N56 | A | 2 | em_andamento | Completude como indicador: taxa de preenchimento por coluna crítica da gold e da bronze, além das 4 regras de hoje (pedido do dono, 07/12) | pedido do dono no fechamento da v1.3.0 |
| N57 | A | 2 | aberto | Pilotos com regra de completude no YAML e a dimensão aparece sem regra no score (v_score da visão central) | achado no fechamento da v1.3.0 |
| N60 | A | 2 | aguardando_dono | Piloto de sinistros: o quadro diz 59 linhas, mas são 59 violações em 34 linhas distintas | reavaliação independente de 06/12 (analise_independente/rodada_2026-12-06/README.md) |
| N61 | A | 2 | aguardando_dono | Antes × depois (E9): coluna com a tag dado_pessoal aparece como zero marcadas | reavaliação independente de 06/12 (analise_independente/rodada_2026-12-06/README.md) |
| N62 | A | 2 | aguardando_dono | Eval da vigência: o V4 aprova quando o filtro de vigência sai de um só ramo (DQX) da v_falhas_regras | reavaliação independente de 06/12 (analise_independente/rodada_2026-12-06/README.md) |
| N63 | A | 2 | aguardando_dono | Avaliador da Genie aceita 1,49% no lugar de 0,8177% (arredonda frações para 0,01) | reavaliação independente de 05/12 (analise_independente/rodada_2026-12-05/README.md), reproduzida de novo em 06 e 07/12 |
| N64 | A | 2 | aguardando_dono | Comparação financeira do spec (opção B): com duas datas na chave, a escolha automática pega a errada e diz 0 dias divergentes | reavaliação independente de 05/12 (analise_independente/rodada_2026-12-05/README.md), reproduzida de novo em 06 e 07/12 |
| N67 | A | 3 | aguardando_dono | Exportação de históricos: duas execuções da mesma data no mesmo clone geram lote misto, aprovado | reavaliação independente de 05/12 (analise_independente/rodada_2026-12-05/README.md), reproduzida de novo em 06 e 07/12 |
| N68 | A | 3 | aguardando_dono | Tuning: publicação interrompida de coleta nova deixa resumo, colunas e recomendações em datas diferentes no painel | reavaliação independente de 05/12 (analise_independente/rodada_2026-12-05/README.md), reproduzida de novo em 06 e 07/12 |
| N19 | B | 4 | aguardando_gatilho | Timeout da carga: a sugestão subiu de 33 para 34 min | achado durante a noite |
| N28 | B | 4 | aguardando_dono | Descoberta pela Genie com conferência automática (selo [Genie conferida]) | achado durante a noite |
| C05 | C | 1 | aguardando_dono | Responder às 7 perguntas do questionário do negócio e indicar quem tria as falhas toda semana | deck: decisões |
| C02 | C | 2 | em_andamento | Tags project e team obrigatórias e budget policies, para zerar o custo sem dono | deck: decisões |
| C06 | C | 2 | aguardando_dono | Cadastrar DATABRICKS_HOST e DATABRICKS_TOKEN nos segredos do GitHub | pendências do framework |
| C23 | C | 2 | em_andamento | Loop noturno: decidir como ele roda (tomada e tampa aberta, outra janela ou nuvem) | pendências de 03/12 (CHANGELOG), registradas a pedido do dono |
| C31 | C | 2 | aguardando_dono | Repositório público com dado de aparência pessoal e identificadores fora da varredura do CI (varredura de 07/12) | varredura do repositório público pedida pelo dono em 07/12 |
| CF-DOC01-fora | C | 2 | aberto | Conformidade DOC01 (alta): 62 pendência(s) fora do pos_venda: Ativo com descrição | pos_venda.conformidade.pendencias |
| CF-USO03-fora | C | 2 | aberto | Conformidade USO03 (alta): 22 pendência(s) fora do pos_venda: View responde (sonda diária com DESCRIBE QUERY) | pos_venda.conformidade.pendencias |
| C08 | C | 3 | aguardando_dono | Executar o spec /aplicar-base-bruta numa base real | pendências do framework |
| C30 | C | 3 | aguardando_dono | Host do workspace fixo em 3 bundles (carga_diaria, medalhao, conformidade): reaplicar em outro workspace exige editar arquivos | parecer externo de 07/12 (Kimi), conferido no repositório |
| CF-EST02-fora | C | 3 | aberto | Conformidade EST02 (média): 14 pendência(s) fora do pos_venda: Ativo da gold e da ontologia certificado | pos_venda.conformidade.pendencias |
| CF-PLT03-fora | C | 3 | aberto | Conformidade PLT03 (média): 6 pendência(s) fora do pos_venda: Job com timeout definido | pos_venda.conformidade.pendencias |
| C07 | C | 4 | aguardando_dono | Abrir o projeto PBIP no Power BI Desktop (Windows) | pendências do framework |
| C14 | C | 4 | aguardando_dono | Decidir se o loop noturno vira uma prática nova do framework (a 44ª) | achado durante a noite |
| C24 | C | 4 | aguardando_dono | Painéis [Observabilidade]: 214 widgets com a consulta sem fields, em 22 dos 28 painéis | pendências de 03/12 (CHANGELOG), registradas a pedido do dono |
| C27 | C | 4 | aberto | Atualizar a Databricks CLI de v1.28.0 para v1.30.0 (Mac e CLI_NUVEM juntas) | achado durante a noite |
| C29 | C | 4 | aberto | N28: onde a Genie confere a descoberta (a bronze não é fonte dos espaços) | achado durante a noite |
| C15 | C | 5 | aguardando_dono | Decidir sobre a telemetria da Databricks CLI | achado durante a noite |
| CF-DOC04-fora | C | 5 | aberto | Conformidade DOC04 (baixa): 30 pendência(s) fora do pos_venda: Descrição da coluna com ao menos 15 caracteres | pos_venda.conformidade.pendencias |
| CF-EST04-dono | C | 5 | aberto | Conformidade EST04 (baixa): 169 pendência(s) (decisão do dono: dono do ativo é pessoa por desenho do Free Edition; trocar dono é permissão): Dono do ativo é grupo ou service principal | pos_venda.conformidade.pendencias |
| CF-EST04-fora | C | 5 | aberto | Conformidade EST04 (baixa): 53 pendência(s) fora do pos_venda: Dono do ativo é grupo ou service principal | pos_venda.conformidade.pendencias |
| CF-USO02-fora | C | 5 | aberto | Conformidade USO02 (baixa): 2 pendência(s) fora do pos_venda: Ativo da camada principal lido nos últimos 30 dias | pos_venda.conformidade.pendencias |
| D05 | D | 2 | aberto | C01: pôr uma pessoa no grupo genie_pos_venda_leitores, rodar acesso_genie.py aplicar e conferir que ela usa a Genie sem ler a gold | achado durante a noite |
| D01 | D | 3 | aguardando_gatilho | Levar a vigência do catálogo para a barreira do pipeline quando uma regra de erro ganhar a versão 2 | pendências do framework |
| D02 | D | 4 | aguardando_gatilho | Rodar o powerbi-analyzer de novo depois da primeira atualização do Power BI | pendências do framework |
| D03 | D | 4 | aguardando_gatilho | Ver os decks renderizados (o navegador embutido não abre arquivo local) | CHANGELOG de 29/11 |
| D04 | D | 4 | aguardando_gatilho | Mostrar o loop noturno nos 2 decks e no documento do framework | achado durante a noite |

## Fechados (106)

| Id | Estado | Item | Última nota |
|---|---|---|---|
| N16 | feito | Primeira rodada automática: registrar no relatório o que funcionou e o que não | 2026-11-30: seção 'Primeira rodada automática' no relatório de 30/11: nada recusado |
| N37 | feito | Conferência da manhã aprova evidência de outro dia ou incompleta (reavaliação de 04/12, achado 1) | 2026-12-04: Aplicado com o sim do dono: janela do Studio com os dois limites, intervalo da foto contém o dia, contagens inteiras presentes; conferir_dia.py test |
| N38 | feito | Preflight do loop libera com a carga em TERMINATING, WAITING_FOR_RETRY ou sem fase (reavaliação de 03/12) | 2026-12-04: Aplicado com o sim do dono: só TERMINATED, SKIPPED e INTERNAL_ERROR liberam; execução sem fase vira carga desconhecida (só sem warehouse); noturno.p |
| N39 | feito | Descoberta dá 1:1 [SQL] a uma relação sem nenhum valor comparável (reavaliação de 03/12) | 2026-12-04: Aplicado com o sim do dono: relação sem valor comparável fica indeterminada e vira pergunta na G3; relatório mostra — em vez de None%; descobrir_bas |
| N48 | feito | Genie: 'saldo em aberto hoje' passou a chamar a curva ABC de corretores (28/30) | 2026-12-06: COMMENT da função reescrito; saldo de hoje 4/4 nas repetições, curva ABC ainda pela função, gabarito 29/30 com a reprovação restante acertando nas 2 |
| N58 | feito | Planejador modular: --gravar-tarefas grava 24 de 54 tarefas ao ampliar para 13 módulos, e a recusa já alterou PLANO.md e plano.json | 2026-12-07: 07/12, com o sim do dono: planejar: ampliar parte do modelo do spec com o progresso da base (24/54 → 54/54) e a recusa vem antes de gravar qualquer  |
| N59 | feito | Planejador modular: a dependência de carga da sustentação conta como atendida sem job ou pipeline que atualize o dado | 2026-12-07: 07/12, com o sim do dono: medalhão existente sem job ou pipeline ganha sem_prova=[carga]; o plano lista a carga em a_confirmar e no PLANO.md (Depend |
| N65 | feito | Conferência da manhã aprova 11 de 11 quando uma das 12 tabelas do Studio falta ou está pausada | 2026-12-07: 07/12, com o sim do dono: conferir_dia.py: total pelas 12 do registro do Studio (ausente ou pausada = atenção) e o ler escolhe a execução do dia cuj |
| N66 | feito | Preflight do loop: três tentativas SKIPPED mais recentes escondem uma carga RUNNING e liberam a rodada | 2026-12-07: 07/12, com o sim do dono: preflight: segunda consulta list-runs --active-only; 3 SKIPPED à frente de RUNNING bloqueia; caso novo no noturno.py testa |
| FT-1e0d9fb6 | descartado | Fonte mudou: repo:uc-semantics-patterns (2026-11-06T09:12:55Z → 2026-11-30T10:35:36Z) | 2026-12-02: fonte já triada e aceita em 01/12 (relatório de 01/12, seção Fontes); o item nasceu de novo na coleta de 02/12 porque a coleta não olhava o estado a |
| FT-78fd82fc | descartado | Fonte mudou: plugin:databricks (f17757a709f51d4b6e12aaf80ee3d0db7ca6799c → 73ad0386e00f26085f44b8b9ff1d621a04a267bf) | 2026-12-02: fonte já triada e aceita em 01/12 (relatório de 01/12, seção Fontes); o item nasceu de novo na coleta de 02/12 porque a coleta não olhava o estado a |
| FT-84d74510 | feito | Fonte mudou: plugin:databricks (c1964266c7aa6063d89036691d0594420ffa0129 → f17757a709f51d4b6e12aaf80ee3d0db7ca6799c) | 2026-11-29: registrar: 0.2.28 → 0.2.56; nada muda no código (Genie v2 e um item de instrução; metric views já em 1.1; 116 widgets na tabela); nota em docs/05; a |
| FT-9db02e93 | feito | Fonte mudou: plugin:databricks (6aff81d0d365f186d91582327fd4f91d3d8ce021 → 817dda892c9370475b30545375668fff3be1cf4a) | 2026-12-07: veredito registrar: só tira da skill databricks-pipelines uma regra de terminologia (dry run); não muda comando nem prática do projeto |
| FT-c31d0651 | descartado | Fonte mudou: link:https://github.com/databricks-solutions/genie-ontology-readiness (200:a193cc1a15078596 → 200:aaa358e419c2a247) | 2026-12-02: fonte já triada e aceita em 01/12 (relatório de 01/12, seção Fontes); o item nasceu de novo na coleta de 02/12 porque a coleta não olhava o estado a |
| FT-cda5ac65 | descartado | Fonte mudou: org:databricks-solutions (e3b0c44298fc1c14 → 421d2599644c33d4) | 2026-12-02: fonte já triada e aceita em 01/12 (relatório de 01/12, seção Fontes); o item nasceu de novo na coleta de 02/12 porque a coleta não olhava o estado a |
| FT-e43a904d | descartado | Fonte mudou: link:https://focus.finops.org/what-is-focus/ (200:3f28af025c725cc4 → erro:403) | 2026-12-02: fonte já triada e aceita em 01/12 (relatório de 01/12, seção Fontes); o item nasceu de novo na coleta de 02/12 porque a coleta não olhava o estado a |
| FT-f164a067 | descartado | Fonte mudou: repo:genie-ontology-readiness (2026-11-28T18:34:38Z → 2026-12-01T07:57:42Z) | 2026-12-02: fonte já triada e aceita em 01/12 (relatório de 01/12, seção Fontes); o item nasceu de novo na coleta de 02/12 porque a coleta não olhava o estado a |
| N17 | feito | Avisar quando uma noite não roda (app fechado ou Mac dormindo) | 2026-11-29: feito pelo dono em sessão, 29/11: preflight.noites_sem_relatorio; testado com noite normal, 1 e 2 noites perdidas, rodada no mesmo dia e pasta vazia |
| N29 | feito | Avaliador da Genie compara linhas inteiras, não números soltos (reavaliação de 02/12, achado 3) | 2026-12-02: Aplicado com o sim do dono: comparar_linhas (linhas inteiras, colunas a mais permitidas, repetição conta, linha toda nula ignorada e contada); avali |
| N30 | feito | sql_util.executar lê todas as páginas do resultado (reavaliação de 02/12, achado 4) | 2026-12-02: Aplicado com o sim do dono: sql_util segue next_chunk_internal_link, confere total_row_count e recusa truncated; o exportador grava em pasta temporá |
| N31 | feito | Preflight do loop trata estado desconhecido como bloqueio (reavaliação de 02/12, achado 5) | 2026-12-02: Aplicado com o sim do dono: carga ou consumo ilegíveis viram motivo (ok false) com pode_sem_warehouse true; PROMPT.md ajustado; noturno.py testar 5  |
| N40 | feito | Avaliador da Genie aceita duas medidas trocadas na mesma linha (reavaliação de 03/12) | 2026-12-04: 04/12, com o sim do dono: comparar_linhas casa as colunas pelos valores e escolhe o casamento com mais palavras em comum entre os nomes; se os valor |
| N41 | feito | Comparação financeira do spec (opção B) soma saldo de dias diferentes (reavaliação de 03/12) | 2026-12-04: 04/12, com o sim do dono: a fato snapshot compara por dia em linhagem_base.py comparar; dimensão e ponte seguem com uma linha; dia da foto sem o mes |
| N45 | feito | Rodar o scanner da Genie depois da v1.2 e atualizar a TRIAGEM (P26) | 2026-12-05: 05/12: 8/12 nos 2 espaços, avisos de 3 para 1 (itens 4 e 7 limpos); TRIAGEM e P26 atualizados |
| N46 | feito | Modelo de dados: schema tuning fora de qualquer base | 2026-12-06: base tuning com 3 chaves lógicas; modelo_dados conferir sem falha (166 entidades, chaves únicas); CI success (b5dd892) |
| CL-35d78120 | feito | CHANGELOG de 28/11/2026: a trilha A num job real (só pelo código e pelo `validate`). | 2026-11-29: resolvido: a trilha A foi conferida num run real do notebook 40 (CHANGELOG de 28/11, run 423664914951244) |
| CL-38bf432b | descartado | CHANGELOG de 21/11/2026: decidir tags de domínio/responsável (resolvido na entrada acima) e o destino dos schemas legados. | 2026-11-29: as tags foram resolvidas em 21/11; o destino dos schemas legados é o C04 |
| CL-56ea315f | descartado | CHANGELOG de 03/12/2026: rodar o `uso --executar` quando a cota voltar; depois, `recomendar`, `publicar` e o deploy | 2026-12-03: coberto por N36 e C20, registrados a pedido do dono |
| CL-58c857b2 | descartado | CHANGELOG de 03/12/2026: como o loop deve rodar (tomada e tampa aberta, outra janela ou nuvem) e o backfill de | 2026-12-03: coberto por C23 e C22, registrados a pedido do dono |
| CL-5ff68ec9 | descartado | CHANGELOG de 29/11/2026: os slides renderizados (D03). | 2026-12-01: 01/12: duplica o D03 (ver os slides renderizados), que segue aberto esperando o dono; fica só o D03. |
| CL-7f6c17a9 | feito | CHANGELOG de 28/11/2026: o documento do Claude Docs não detalha a P41, a P42 nem a P43. O diagrama dele mostra 40 práticas, | 2026-11-29: resolvido: a P41, a P42 e a P43 entraram no documento do framework na revisão 73 (CHANGELOG de 28/11) |
| CL-845245b2 | descartado | CHANGELOG de 28/11/2026: o `conferir` da FinOps, que regravaria `conferencia.json` (resultado de 23/11). A visão mudou só | 2026-11-29: duplicado do N04 (conferir a FinOps) |
| CL-9bb27e55 | descartado | CHANGELOG de 28/11/2026: o deck renderizado. O navegador embutido não está logado no claude.ai e não abre arquivo local. A | 2026-11-29: duplicado do D03 (ver os decks renderizados) |
| CL-a6760319 | descartado | CHANGELOG de 03/12/2026: rodar o `conferir` quando a cota voltar. Os 214 widgets sem `fields` dos painéis de | 2026-12-03: coberto por C21 e C24, registrados a pedido do dono |
| CL-af8ceb17 | feito | CHANGELOG de 21/11/2026: decidir se `ontologia.cliente` mantém `cliente_id`. | 2026-11-29: resolvido: a ontologia se liga por cliente_sk e não expõe cliente_id (AGENTS.md, decisões) |
| CL-f580b8a6 | descartado | CHANGELOG de 29/11/2026: o deck renderizado. O navegador embutido não abre arquivo local nem URL de dados. | 2026-11-29: duplicado do D03 (ver os decks renderizados) |
| CLI-v1.28.0 | feito | Databricks CLI local (Databricks CLI v1.13.0) atrás da v1.28.0 | 2026-11-29: dono: recomendo atualizar de v1.13.0 para v1.28.0 (correções de bundle e aitools; v1.27 marca as skills com --skills-invoked); os bundles usam sched |
| CLI-v1.30.0 | feito | Databricks CLI local (Databricks CLI v1.28.0) atrás da v1.30.0 | 2026-12-05: notas da v1.29 e v1.30 lidas; recomendação de atualizar no item C27 (o loop não instala) |
| N05 | feito | Sustentação: ler desvios e SLA da última semana e registrar o que mudou na linha de base | 2026-11-30: linha de base de 30/11 registrada no 07 com a de 24/11; SLA no prazo 25-29/11; conferir ok |
| N06 | feito | Pauta da triagem semanal: proposta de classificação das falhas pendentes para o dono aprovar | 2026-11-30: aprovado pelo dono em 30/11 sem ajuste e gravado: 47 registros dado_ruim em triagem_regras; v_triagem_pendente de 69 para 0 |
| N10 | feito | Propor a dimensão de qualidade de cada regra do catálogo (proposta 4 da revisão de 22/11) | 2026-11-29: proposta no relatório de 29/11: completude 4, validade 6, consistência 4; unicidade e tempestividade sem regra no catálogo |
| N14 | feito | Inventariar os históricos do workspace que o código não recria e propor a exportação | 2026-11-30: inventário de 30/11: 6 históricos pequenos e sem dado pessoal para exportar (chaves_unicas 589, conformidade.historico 224, sonda_views 1.788, triag |
| N18 | feito | Conferir da conformidade acusa histórico do dia vazio antes da sonda das 06:45 | 2026-11-30: conferir da conformidade ok de madrugada: 28 = 28 em 2026-11-29 |
| N20 | feito | Chave da v_painel_dimensao no modelo de dados | 2026-11-30: chave (dia, fonte, dimensao) da dq.v_painel_dimensao declarada: única nos dados (729 = 729, 0 nulos); 161 entidades e 131 chaves publicadas |
| N42 | feito | Exportação de históricos: lote misturado após interrupção e retomada depois de lote reprovado (reavaliação de 03/12) | 2026-12-04: 04/12, com o sim do dono: o lote é conferido na pasta .parcial e entra trocando a pasta inteira (o antigo vai para .anterior e volta se a troca para |
| N43 | feito | Tuning: republicar a mesma coleta apaga as colunas antes de inserir (reavaliação de 04/12, achado 2) | 2026-12-04: 04/12, com o sim do dono: sql_publicar grava cada tabela com INSERT ... REPLACE WHERE a coleta (DELETE só quando não há linhas). testar 39/39, com a |
| N47 | feito | Modelo de dados: ordem dos relacionamentos muda a cada geração | 2026-12-06: FKs ordenadas no montar; gerar duas vezes seguidas deu arquivos idênticos; CI success (b5dd892) |
| N07 | feito | Avaliar o regulatory_data_governance (só os padrões) para P11 e P14 | 2026-11-29: não instalar (pede app, warehouse e catálogo próprios); 2 padrões valem: dimensão de qualidade nas regras (N10) e linhagem externa do Power BI (N13) |
| N08 | feito | Avaliar o dbx-adoption-monitor para P33 (uso da Genie e dos painéis) | 2026-11-29: não instalar; o uso já existe em finops.uso_genie_diario e uso_paineis_diario (P33); falta a metric view de adoção que separe avaliação automática d |
| N25 | feito | P19 no framework: incluir as médias móveis da recuperação | 2026-11-30: P19 com as 4 medidas de média móvel, a prova de 30/11 e 3 cuidados; validar_docs sem falha |
| N44 | feito | validar_docs.py e o laço de links do checar ignoram .claude/ (worktrees locais) | 2026-12-05: commit 5671928, CI success: checar sem falha no clone do Mac com a worktree local presente |
| N55 | feito | Custo da qualidade e proposta de validação incremental (lacuna 9 da diretoria de dados) | 2026-12-07: proposta escrita; Studio 31,47 US$/30d vs carga 3,22 |
| CF-DOC03 | feito | Conformidade DOC03 (alta): 36 pendência(s): Coluna com descrição | 2026-12-05: commit 0a4d97c, CI success: tuning.py descrever gravou as 36 descrições; information_schema do schema tuning com 0 colunas sem descrição; o conferir |
| N35 | feito | C19: medir e ensaiar a coerência das versões; deploy da carga só se couber em 5 min | 2026-12-04: 04/12: medir (34.026.469 linhas, 0 incoerentes, 15,9 s) e rodar (schema temporário: MERGE corrigiu 2 linhas em 8,8 s, portão reprovou o caso quebrad |
| N49 | feito | Chaves e relações das visões do score (v_score_dimensao, v_score_qualidade) no modelo de dados (P42) | 2026-12-07: chaves únicas (conferir); 137 + 22 publicadas |
| CF-DOC02 | feito | Conformidade DOC02 (média): 2 pendência(s): Descrição do ativo com ao menos 30 caracteres | 2026-11-30: DOC02 de 2 para 0 pendências; gerar_sql.py descricoes gravou 2 e é idempotente; CI verde |
| DOM-2026-12-06 | feito | Rotina de domingo: modelo de dados, sustentação e avaliação da Genie | 2026-12-06: modelo_dados gerar e conferir sem falha (N46, N47), sustentação conferir ok, genie avaliar 28/30 → 29/30 (N48); CI success (b5dd892, fee7232) |
| N02 | feito | Reavaliar a Genie depois da entidade Pagamento ler a gold.fact_baixa | 2026-11-30: genie.py avaliar: 29/29, sem ajuste de gabarito; CI verde |
| N03 | feito | Paridade do Power BI depois da mudança da entidade Pagamento | 2026-11-30: paridade 21/21 (100%) na foto de 09/01/2027; VALORES_DE_REFERENCIA.md idêntico |
| N15 | feito | Aplicar no workspace a dimensão de qualidade das regras e mostrar a nota por dimensão no painel de qualidade | 2026-11-30: 14/14 regras com dimensão no UC; v_painel_dimensao e 2 widgets publicados; conferir e aplicar_e_testar ok; CI verde |
| N32 | feito | Aplicar e conferir o catálogo de regras com a evento_repetido aprovada (C13) | 2026-12-04: 04/12, com o sim do dono: gerar_catalogo.py aplicar (20 s) e conferir 13/13; evento_repetido v1 aprovada (unicidade, aviso) no Unity Catalog; coment |
| N33 | feito | Contrato da gold: ler pelo warehouse e comparar com a leitura pela API | 2026-12-04: 04/12, com o sim do dono: contratos.py ler (warehouse, 12 s) difere da leitura pela API só no tipo de 40 colunas (LONG no information_schema, BIGINT |
| N36 | feito | Tuning (P47): medir o uso das colunas fora da janela nas 3 origens e recomendar | 2026-12-04: 04/12, com o sim do dono: uso --ensaio --executar em 9 s (30 dias, 3 tabelas com consulta); recomendar: 3 recomendações (alta 2, média 1), todas T2  |
| N50 | feito | Visão central de observabilidade da qualidade: score e falhas dos 3 domínios com campos padrão (diretoria de dados, lacuna 3) | 2026-12-07: central = soma das fontes nos 3 domínios; v_resumo 12 linhas |
| N04 | feito | Conferir a FinOps, que não roda o conferir desde 23/11 | 2026-11-30: conferir da FinOps ok em 30/11: 19 visões respondem, base FOCUS = billing (31.481 linhas), custo US$ 1.406,92 igual em funcionalidade, projeto e rat |
| N09 | feito | Modelo de dados: gerar e conferir (linhagem das tabelas novas) | 2026-11-30: modelo_dados gerar, aplicar e conferir em 30/11: 161 entidades, 126 relacionamentos, 131 chaves (121 testadas por dia); conferir 19 ok, 0 falha |
| N11 | feito | Médias móveis de 7 e 30 dias da recuperação diária e curva ABC de corretores (proposta 5) | 2026-11-30: médias móveis de 7 e 30 dias na mv_recuperacao (trailing, sem a própria data): iguais ao SQL direto em 3 datas; medidas antigas iguais antes e depoi |
| N21 | feito | Exportar toda semana os históricos que o código não recria | 2026-12-01: primeira exportação em historicos/2026-12-01/ (6 CSVs, 4.047 linhas, 808 kB), conferir ok; o coletor cria HIST-<ano>-<semana> toda semana |
| N23 | feito | Médias móveis da recuperação no painel financeiro e no Power BI | 2026-12-01: gráfico nos 2 painéis (deploy e publicado) e 4 medidas DAX com o gráfico nos 2 relatórios; paridade 23/23 com as médias na última baixa |
| N24 | feito | Pergunta de avaliação da Genie sobre média móvel da recuperação | 2026-12-01: pergunta nova no espaço do diretor; gabarito R$ 202.212,90 igual por 3 caminhos; avaliar 30/30 |
| N26 | feito | Análise física das camadas do pos_venda com o analisar_origens.py | 2026-12-05: 05/12: 27 tabelas, 21 recomendações; triagem no CHANGELOG: BROADCAST e ARQUIVOS sem ação nesta escala; SKIPPING na silver depende do tuning uso |
| N27 | feito | Descoberta guiada pelos dados na bronze do pos_venda (descobrir_base.py) | 2026-12-05: 05/12: rodou na bronze e no cadastro, bateu com o modelo; 4 defeitos corrigidos com teste (41/41) |
| N34 | feito | Sustentação: aplicar a matriz com a linha da gold_fato_snapshot (C19) | 2026-12-04: 04/12, com o sim do dono: gerar_sustentacao.py aplicar (só matriz_tarefas recriada, 30 s) e conferir ok em 811 s: 307 execuções de job, 443 de taref |
| N51 | feito | Reconciliação recorrente no pos_venda: origem = válidos + quarentena por dia, com histórico (lacuna 4) | 2026-12-07: 236/236 dias fecham em linhas e valor |
| CF-DOC04 | feito | Conformidade DOC04 (baixa): 41 pendência(s): Descrição da coluna com ao menos 15 caracteres | 2026-11-30: 41 descrições curtas corrigidas na fonte (finops, descricoes_colunas, gerar_powerbi, descricoes_painel, gerar_ontologia_sql) e gravadas com COMMENT  |
| CF-USO02 | feito | Conformidade USO02 (baixa): 2 pendência(s): Ativo da camada principal lido nos últimos 30 dias | 2026-12-07: a regra USO02 não tem pendência em pos_venda.conformidade.pendencias em 07/12 01:35 |
| N12 | feito | Metric view de uso da Genie e dos painéis, separando avaliação automática de pergunta de pessoa (proposta 6) | 2026-12-01: mv_finops_uso aplicada; perguntas 393 = 393 (pessoas + automação), aberturas 5.497 = 5.497, custo da Genie igual às visões uso_* |
| N13 | descartado | Linhagem externa: sistema de cobrança e os 2 relatórios Power BI no Unity Catalog (proposta 7) | 2026-12-02: 02/12, decisão do dono: descartado enquanto o workspace for Free Edition. O metastore é da Databricks (System user) e ninguém no workspace concede C |
| N22 | feito | Curva ABC de corretores pelo saldo em aberto da última foto | 2026-12-01: função curva_abc_corretores; classes somam o saldo dos corretores (+ sem corretor = saldo da foto); 1.525 de 2.525 corretores fazem 80%; registrada  |
| N52 | feito | Ciclo de incidente sobre a triagem: estado e recorrência, sem gravar em triagem_regras (lacuna 6) | 2026-12-07: v_incidentes nos 3 domínios; pos_venda 60 em ação, 9 encerrados |
| N53 | feito | Qualidade por dimensão de negócio no pos_venda: taxa de falha por atributo de negócio (lacuna 8) | 2026-12-07: 1180/1180 dia×atributo somam; taxas 0,37% a 0,42% |
| N54 | feito | Wiki e tags das visões novas (score, qualidade_central) | 2026-12-07: 175/175 Wikis, 8 novas |
| C01 | feito | Máscara ou grants no dado pessoal antes de abrir a Genie para mais gente | 2026-12-05: 05/12: aplicado pelo grupo genie_pos_venda_leitores (warehouse e espaços); no Unity Catalog, repasse aos membros pelo acesso_genie.py (L133). Falta  |
| C22 | feito | Cota de 02/12: conferir as execuções de 03/12 da carga e da sonda e decidir o backfill do dia (G6) | 2026-12-04: 04/12, decisão do dono: não reprocessar 03/12. O bronze (7.767 eventos) e a foto do dia (225.918 linhas) já estavam carregados; faltam só os registr |
| C25 | feito | Perfil dbx-workshop do Mac sem login: refresh token do OAuth inválido em 03/12 | 2026-12-03: login refeito pelo dono (databricks auth login --profile dbx-workshop); a CLI voltou a ler o workspace (warehouses get, jobs list-runs) |
| C10 | descartado | Atualizar o plugin Databricks do Claude Code quando o vigia achar mudança relevante | 2026-11-29: o vigia do marketplace oficial cria o item PLG na hora em que dá para atualizar; o repositório da Databricks continua só para antecipar a triagem da |
| C16 | feito | dq_quarantine_records do DQX Studio guarda CPF e e-mail (row_data) sem a tag dado_pessoal | 2026-12-02: 02/12, com o sim do dono: dado_pessoal = identificacao na row_data e contem_dado_pessoal = sim na tabela, pelo aplicar_semantica.py (DADO_PESSOAL_FO |
| C19 | feito | Backfill fora de ordem pode deixar foto da gold sem a versão SCD2 (reavaliação de 02/12, achado 1) | 2026-12-05: 05/12: conferir_dia ler 2026-12-05 tudo ok; 34.026.469 linhas, 0 incoerentes antes e depois |
| C21 | feito | Painéis (P46): rodar o conferir (dado e consulta no warehouse) nos 5 painéis do repositório | 2026-12-04: 04/12, com o sim do dono: paineis.py conferir nos 5 painéis (39 datasets, 38 com dado, 122 widgets compilados), 0 erros; a primeira rodada deu 2 fal |
| C26 | feito | Gold: evento fora de ordem muda a presença da parcela nas fotos seguintes, e o portão C19 não vê (reavaliação de 03/12) | 2026-12-05: 05/12: dono escolheu a opção A (só o runbook, 07_SUSTENTACAO); sem B nem C |
| C28 | feito | Alerta [Observabilidade] Queries Lentas quebrado: corrigir ou pausar (bundle observabilidade-framework, só leitura) | 2026-12-05: 05/12: avaliação das 18:20 em OK (antes ERROR) |
| PLG-f17757a7 | descartado | Plugin Databricks instalado (0.2.28) atrás do repositório | 2026-11-29: substituído pelo vigia do marketplace oficial: o item PLG nasce sozinho quando o marketplace publica uma versão diferente da instalada |
| C03 | feito | Pedir ao dono do bundle de observabilidade: espaçar o alerta SQL horário e aposentar o rightsizing | 2026-12-02: 02/12: feito a pedido do dono, pela API: alerta de queries lentas a cada 6 horas (00:20, 06:20, 12:20, 18:20) com janela de 6 horas; rightsizing com |
| C04 | feito | Tabelas legadas: marcar como depreciadas ou apagar | 2026-12-02: 02/12, opção A com o sim do dono: os 32 legados com system.certification_status = deprecated pelo aplicar_semantica.py; EST03 em 100%; nada apagado |
| C11 | feito | Atualizar a Databricks CLI de v1.13.0 para v1.28.0 | 2026-11-29: CLI atualizada pelo dono em 29/11: v1.28.0 oficial com checksum conferido; preflight, cota e os 7 bundles testados; v1.13.0 guardada em ~/.local/bin |
| C12 | feito | Aprovar a dimensão de qualidade de cada regra do catálogo (proposta no relatório de 29/11) | 2026-11-29: aprovado pelo dono em 29/11, sem mudança: completude 4, validade 6, consistência 4; gravado em catalogo_regras.yml, no user_metadata e na coluna dim |
| C20 | feito | Tuning (P47): publicar pos_venda.tuning e fazer o deploy do painel "pos_venda · Tuning e performance" | 2026-12-04: 04/12, com o sim do dono: tuning.py publicar --ensaio (3 tabelas, 240 colunas, 3 recomendações em pos_venda.tuning) e deploy do bundle tuning; o pai |
| CF-EST03-dono | feito | Conformidade EST03 (média): 32 pendência(s) (decisão do dono: C04: destino das tabelas legadas): Ativo legado marcado como deprecated | 2026-12-02: sumiu de conformidade.pendencias |
| CF-PLT01-fora | feito | Conformidade PLT01 (média): 1 pendência(s) fora do pos_venda: Job com as tags project e team | 2026-12-01: sumiu de conformidade.pendencias |
| CF-PLT06-fora | feito | Conformidade PLT06 (média): 1 pendência(s) fora do pos_venda: Alerta SQL com até 4 disparos por dia | 2026-12-07: sumiu de conformidade.pendencias |
| C09 | feito | Tags de custo no job do DQX Studio (PLT01), gerido pelo app | 2026-11-30: aplicado em 30/11 à tarde, com o sim do dono: project=pos_venda, team=squad-pos-venda e descrição no job dqx-studio-task-runner, mantendo as 3 tags  |
| C13 | feito | Decidir se o catálogo ganha regras de unicidade e de tempestividade | 2026-12-04: 04/12: a regra de unicidade evento_repetido está aplicada e conferida no workspace (N32); a tempestividade fica no SLA da sustentação, como decidido |
| C17 | feito | Atualizar o app genie-ontology-readiness para o commit fa5816d (pilar Genie Agents, cobertura da gold na nota de métricas, contagem de views corrigida) | 2026-12-05: 05/12: v1.5.2 implantada; 95,5 -> 84,3, queda toda de régua (Domínios fora sem MANAGE DISCOVER, Métricas #156, Genie #158) |
| C18 | descartado | Privilégio CREATE EXTERNAL METADATA no metastore, para registrar a linhagem externa (N13) | 2026-12-02: 02/12, decisão do dono: sem como conceder no Free Edition (metastore da Databricks); junto com o N13. |
| CF-PLT02-fora | feito | Conformidade PLT02 (baixa): 1 pendência(s) fora do pos_venda: Job com descrição | 2026-12-01: sumiu de conformidade.pendencias |
| CF-PLT05-fora | feito | Conformidade PLT05 (baixa): 1 pendência(s) fora do pos_venda: Warehouse com as tags project e team | 2026-12-02: sumiu de conformidade.pendencias |

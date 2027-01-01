# Inventário · pos_venda

> Gerado por `docs/gerar_inventario.py` em 01/01/2027 01:16. Não edite à mão: rode o script de novo.

## Projeto local

| Pasta | Script | Para quê |
|---|---|---|
| `.` | `01_gerar_one_table.py` | pos_venda · 01 · One Table — pagamentos pendentes (seguro de vida) |
| `analise_independente` | `ensaio_operacao.py` | Reproduz a leitura de históricos e o preflight com respostas sintéticas e sem serviços externos. |
| `analise_independente` | `ensaio_paineis_genie.py` | Reproduz o comportamento dos painéis e do avaliador Genie no commit 78f7ad8. |
| `analise_independente` | `ensaio_relacoes.py` | Reproduz a descoberta de relações e o efeito de uma chegada tardia no modelo da Gold. |
| `analise_independente` | `reproduzir.py` | Reproduz dois exemplos sintéticos das fórmulas do commit 16438c9. |
| `analise_independente/rodada_2026-12-03` | `ensaio_descoberta_genie.py` | Verifica uma relação sem chaves preenchidas e a troca de métricas na mesma resposta da Genie. |
| `analise_independente/rodada_2026-12-03` | `ensaio_financeiro.py` | Reproduz o efeito de uma baixa retroativa e a comparação de saldos entre fotos diárias. |
| `analise_independente/rodada_2026-12-03` | `ensaio_operacao.py` | Verifica a publicação dos históricos e as fases de uma execução com respostas simuladas. |
| `analise_independente/rodada_2026-12-04` | `ensaio_conferencia_dia.py` | Reproduz três aprovações indevidas da conferência diária e um controle positivo. |
| `analise_independente/rodada_2026-12-04` | `ensaio_publicacao_tuning.py` | Reproduz uma republicação interrompida de tuning com os metadados versionados e SQLite em memória. |
| `analise_independente/rodada_2026-12-05` | `ensaio_conferencia_dia.py` | Reavalia os limites de data, a cobertura das tabelas do Studio e a seleção da carga diária. |
| `analise_independente/rodada_2026-12-05` | `ensaio_gabarito_e_saldos.py` | Confere o gabarito da Genie e reproduz casos de precisão, chaves nulas e paridade por dia. |
| `analise_independente/rodada_2026-12-05` | `ensaio_operacao.py` | Reavalia a proteção contra carga ativa, exportações simultâneas e publicação das tabelas de tuning. |
| `analise_independente/rodada_2026-12-06` | `ensaio_pilotos.py` | Reconta os gabaritos e testa a evidência das tags no E9 e a vigência da consulta do crédito, sem rede. |
| `analise_independente/rodada_2026-12-06` | `ensaio_plano_modular.py` | Verifica expansão e redução do plano modular e a dependência de uma carga existente. |
| `analise_independente/rodada_2026-12-06` | `ensaios_anteriores.py` | Repete os ensaios de 05/12 com a nova consulta de tags dos catálogos simulada. |
| `analise_independente/rodada_2026-12-08` | `ensaio_multibase.py` | Testa a preservação de tarefas próprias e o isolamento das coletas de tuning por base. |
| `analise_independente/teste_reaplicacao` | `testar_observabilidade.py` | Exercita o SQL de reconciliação e paridade e os critérios de maturidade com evidência local. |
| `analise_independente/teste_reaplicacao` | `testar_planos.py` | Testa a CLI do P50 em projetos temporários. Uso: python3 -B analise_independente/teste_reaplicacao/testar_planos.py |
| `analise_independente/teste_reaplicacao` | `testar_qualidade.py` | Dois catálogos inéditos, com dados e gabaritos sintéticos. Rode com python3 e PyYAML. |
| `.` | `bootstrap.py` | Prepara a máquina para usar este repositório: mostra o que falta, instala com o seu sim e confere no fim. |
| `carga_diaria` | `calendario.py` | Calendário de feriados nacionais da dim_data (N103). |
| `carga_diaria` | `ciclo.py` | Snapshot acumulado do ciclo da pendência (N102, Kimball accumulating snapshot). |
| `carga_diaria` | `coerencia_versoes.py` | Coerência das versões (SCD2) gravadas na fato histórica (C19, L120; achado 1 da reavaliação de 02/12). |
| `carga_diaria` | `conferir_dia.py` | Conferência da manhã, só leitura: a carga do dia, a coerência das versões (C19) e o DQX Studio (L130). |
| `carga_diaria/ensaios` | `coerencia_versoes.py` | Ensaio da coerência das versões na fato histórica (C19, L120; achado 1 da reavaliação de 02/12). |
| `carga_diaria/ensaios` | `descricao_coluna_nova.py` | Teste sem rede da tarefa 20_gold_dims: coluna nova de dimensão nasce com a descrição do dicionário (L152). |
| `carga_diaria/ensaios` | `descricoes_views.py` | Teste sem rede do `garantir_view` (carga_diaria/views_preservadas.py): que descrição de coluna fica ao recriar a view. |
| `carga_diaria/ensaios` | `fato_atomica.py` | Ensaio da troca atômica do intervalo na fato histórica (achado 1 da análise independente de 26/11, L102). |
| `carga_diaria/ensaios` | `janela_parcelas.py` | Ensaio da janela de parcelas do gerador de eventos (achado 2 da análise independente de 26/11, L103). |
| `carga_diaria/ensaios` | `ligar_dqx_studio.py` | Teste sem rede da tarefa 40_ligar_dqx_studio: o app e o Lakebase do DQX Studio (P38, L105, L130). |
| `carga_diaria` | `fechamento.py` | Fechamento mensal congelado (N104): o número de um mês apresentado não muda sem registro. |
| `carga_diaria` | `gerar_carga.py` | Gera os notebooks e o SQL do pipeline de CARGA DIARIA do dominio pos_venda. |
| `carga_diaria` | `janela_avaliacao.py` | Janela de avaliacao do DQX Studio (dominio pos_venda). |
| `carga_diaria` | `movimentos.py` | Fato de movimentos financeiros da gold (N101, C42 opção B, escolha do dono em 12/12/2026). |
| `carga_diaria` | `views_preservadas.py` | Cria ou atualiza views do Unity Catalog sem perder a governança. |
| `conformidade` | `gerar_conformidade.py` | Monitoramento de conformidade dos dados e do workspace no schema pos_venda.conformidade. |
| `contratos` | `dqx_contrato.py` | Checagens do DQX geradas do contrato ODCS da gold, comparadas com o catálogo de regras (N90). |
| `devops/azure_devops` | `conferir.py` | Confere a esteira do Azure DevOps e o bundle, sem rede. Roda na máquina e no primeiro estágio do pipeline. |
| `dominios/piloto_credito` | `genie_conteudo.py` | Espaços Genie do piloto C08 (T6.1, D-012): negócio (carteira, atraso e recebimentos) e qualidade (regras e donos). |
| `dominios/piloto_credito` | `gerar_medalhao.py` | Medalhão do piloto C08 (carteira de crédito fictícia), etapa E3 do spec /aplicar-base-bruta. |
| `dominios/piloto_credito` | `gerar_painel.py` | Painel AI/BI "Piloto C08 · Qualidade por regra" (T4A.4, D-008), sobre dq.dq_metricas_regras e dq.quarentena. |
| `dominios/piloto_credito` | `gerar_painel_credito.py` | Painel AI/BI "Piloto C08 · Crédito" (T6.3, P22): o público de negócio do piloto, uma página por fato. |
| `dominios/piloto_credito` | `modelo.py` | Modelo de dados do piloto C08 (T5.5, P42): bases, chaves e relacionamentos lógicos das tabelas sem constraint. |
| `dominios/piloto_credito` | `ontologia_sql.py` | Ontologia do piloto C08 (T5.3, P17): entidades de negócio sem identificadores pessoais, relações e glossário. |
| `dominios/piloto_credito` | `semantica.py` | Camada semântica do piloto C08 (crédito, base fictícia): o conteúdo que governanca/aplicar_semantica.py aplica |
| `dominios/piloto_credito` | `sustentacao.py` | Sustentação do piloto C08 (T8.1, P40): o que muda em `sustentacao/gerar_sustentacao.py --dominio piloto_credito`. |
| `dominios/piloto_sinistros` | `gerar_qualidade.py` | Piloto de sinistros: só os módulos regras + qualidade (P50), sobre a base bruta, sem medalhão. |
| `dqx_codigo` | `aplicar_dqx.py` | DQX como código: checagens em tabela, sem app |
| `dqx_codigo/poc` | `perfil_amostra.py` | POC: regras candidatas do DQProfiler numa amostra (T4A.1, item 7 do direcionamento) |
| `dqx_studio/demo` | `resumo_evolucao.py` | Monta a evolucao semana a semana a partir do historico do DQX Studio (execucoes com TODAS as linhas das janelas). |
| `dqx_studio/painel` | `aplicar_e_testar.py` | Cria as views do painel (views_painel.sql) e testa cada consulta do painel como o AI/BI vai executá-la. |
| `dqx_studio/painel` | `descricoes_painel.py` | Descrição das colunas das views do painel de qualidade (pos_venda.dq.v_painel_*). |
| `dqx_studio/painel` | `gerar_painel.py` | Gera o painel AI/BI "pos_venda · Qualidade de dados" (src/pos_venda_qualidade.lvdash.json). |
| `dqx_studio/regras` | `anonimizar_amostras.py` | Anonimiza as amostras de linhas que o DQX Studio devolve no dry-run (C31). |
| `dqx_studio/regras` | `carregar_regras.py` | Carrega as regras de definir_regras.py no DQX Studio pela API e, opcionalmente, roda um dry run em cada tabela. |
| `dqx_studio/regras` | `definir_regras.py` | Regras de qualidade (DQX) do dominio pos_venda: bronze, silver e gold (star schema). |
| `dqx_studio/regras` | `registro_studio.py` | Leva as regras do pos_venda para o Registro de Regras e as Tabelas Monitoradas do DQX Studio (o que o menu do app mostra). |
| `dqx_studio/regras` | `rodar_ciclos.py` | Roda ciclos de carga (1 semana por ciclo) e, depois de cada um, executa as regras no DQX Studio. |
| `finops` | `gerar_finops.py` | Visões de custo e uso (FinOps) no schema pos_venda.finops, com base FOCUS 1.5. |
| `finops` | `gerar_painel.py` | Painel AI/BI "pos_venda · FinOps" e os alertas SQL de custo e de regressão de consulta, sobre pos_venda.finops. |
| `governanca` | `acesso_genie.py` | Acesso mínimo à Genie por permissões, sem máscara (C01, caminho A, decisão do dono em 05/12/2026). |
| `governanca` | `analisar_origens.py` | Análise física das bases de origem e das tabelas do medalhão: o que melhorar no layout (só leitura). |
| `governanca` | `antes_depois.py` | Antes × depois do framework numa base (E9 do spec aplicar-base-bruta, P49). |
| `governanca` | `apelidos.py` | Apelido genérico de cada base de origem: o nome real nunca vai para o Git. |
| `governanca` | `aplicar_descricoes.py` | Grava a descrição de cada coluna das camadas principais do pos_venda (dicionário descricoes_colunas.py). |
| `governanca` | `aplicar_rely.py` | RELY nas 17 chaves primárias da gold, com prova de unicidade e medição antes/depois. |
| `governanca` | `aplicar_semantica.py` | Aplica a camada semântica do domínio Pós-venda no Unity Catalog (Discover), a partir de ontologia.py. |
| `governanca` | `aplicar_sql.py` | Executa uma lista de comandos SQL (arquivo .json com lista de strings) no warehouse do projeto. |
| `governanca` | `aprovador.py` | Quem pode aprovar: uma pessoa. O agente propõe, não assina. Fonte única da regra, usada pela mudança do Power BI, pelas |
| `governanca` | `auditar_metadados.py` | Audita os metadados do catálogo de um domínio (padrão pos_venda) no Unity Catalog: descrições (tabelas e colunas) e tags (catálogo, |
| `governanca` | `caso_integrado.py` | Caso integrado: a pergunta da diretoria respondida da gold, com a conta que fecha entre as partes. |
| `governanca` | `cenario.py` | Detector de cenário: o que o seu acesso permite em cada bloco do framework, testado só com leitura (P43). |
| `governanca` | `cenario_prova.py` | Prova do N0 (P43): roda o detector de cenário com a identidade de um service principal de teste, sem admin. |
| `governanca` | `classes_diferenca.py` | Classe de cada diferença entre o número novo e o antigo (fase 8 do specs/harness; usado pela homologação do Power BI e |
| `governanca` | `conexao.py` | A conexão do estúdio com o Databricks: o que fazer quando ela cai, demora ou a pessoa cancela. |
| `governanca` | `contratos.py` | Contrato de dados ODCS v3.1.0 da gold do pos_venda (estrela: fatos, dimensões e ponte). |
| `governanca` | `deriva_deploy.py` | Deriva do deploy (N79): o que está no workspace é o que está no Git? |
| `governanca` | `descobrir_base.py` | Descoberta guiada pelos dados: grão, chave e ótica financeira de cada base de origem (só leitura). |
| `governanca` | `descricoes_colunas.py` | Descrições de coluna do domínio Pós-venda (uma por nome de coluna, com exceções por tabela). |
| `governanca` | `dominios.py` | Domínios que os scripts de governança da E5 atendem (D-011 do piloto C08): catálogo, camadas e onde gravam. |
| `governanca` | `exportar_historicos.py` | Exporta para o repositório os históricos que o código não recria (item N21 do loop noturno). |
| `governanca` | `fabrica.py` | Fábrica: um só próximo passo de uma base, lido das evidências gravadas (P54). |
| `governanca/genie/avaliacao_boas_praticas` | `extrair.py` | Gera space_config e data_context no formato do genie-best-practices-agent, sem Spark (SDK + warehouse). |
| `governanca/genie/avaliacao_boas_praticas` | `rodar.py` | Uso: rodar.py <repo> <base> <endpoint> <espaco>:<bench 0/1> [...] |
| `governanca` | `genie.py` | Espaços Genie do domínio Pós-venda: analista financeiro, diretor financeiro e, fora do grupo da C01, a descoberta. |
| `governanca` | `gerados.py` | Arquivos gerados: de qual gerador vem cada um. A fonte é `governanca/gerados.yml`, que pessoas, agentes e travas leem. |
| `governanca` | `gerar_ontologia_sql.py` | Gera ontologia.sql: a camada de ontologia (pos_venda.ontologia) e as metric views financeiras. |
| `governanca` | `guarda.py` | Guarda do harness: o que o Copilot pode fazer sem perguntar neste repositório. O modelo propõe, este código decide, e a pessoa |
| `governanca` | `integracao.py` | Teste em cadeia do harness: uma base fictícia atravessa os módulos de verdade, e a saída de um é a entrada do outro. |
| `governanca` | `kpis.py` | Observabilidade semântica (lacuna 5 da diretoria de dados): o mesmo KPI dá o mesmo número em todo consumidor. |
| `governanca` | `licoes.py` | Histórico de erros: acha o que já deu errado, o que já foi tentado e o que impede de acontecer de novo (P55). |
| `governanca` | `linhagem_base.py` | Linhagem da base escolhida e o que já existe a partir dela, antes de construir (G0, SPEC § 14, P45). |
| `governanca` | `maturidade.py` | Medidor de maturidade do módulo de governança e consumo (docs/10_GOVERNANCA_E_CONSUMO.md, P53). |
| `governanca` | `modelo_dados.py` | Modelo de entidade e relacionamento (ER) e linhagem de cada base do pos_venda, gerado do Unity Catalog. |
| `governanca` | `modulos.py` | Aplicar o framework por módulos, depois de um assessment (P50). |
| `governanca` | `mutantes.py` | Mutantes dos portões: prova que o `testar` de cada portão reprova um portão afrouxado (recomendação do piloto do |
| `governanca` | `ontologia.py` | Ontologia do domínio Pós-venda (seguro de vida): fonte única do conhecimento de negócio. |
| `governanca/ontologia_readiness` | `avaliar.py` | Avaliação de prontidão para a Genie Ontology (app genie-ontology-readiness v1.5.2 desde 05/12), gravada no histórico. |
| `governanca/ontologia_readiness` | `implantar_app.py` | Implanta o genie-ontology-readiness v1.5.2 (desde 05/12; antes v1.5.0) com histórico no Lakebase (Autoscaling) do projeto do DQX Studio. |
| `governanca` | `padroes_pii.py` | Fonte única da regra de nome de coluna que indica dado pessoal (LGPD, P15), item N73 do loop noturno. |
| `governanca` | `paineis.py` | Validação dos painéis AI/BI (Lakeview): boas práticas, publicação, dado e consulta (P46). |
| `governanca` | `portas.py` | As três portas das skills: uma fonte, cópias geradas para cada harness. |
| `governanca` | `qualidade_central.py` | Visão central da qualidade (N50): o score e as falhas de todos os domínios num lugar só, com os campos padrão. |
| `governanca` | `regressao_ensaios.py` | Ensaios de regressão (N80): os ensaios da revisão independente rodam no CI com o desfecho esperado de cada um. |
| `governanca` | `schema_drift.py` | Schema drift: o que mudou no layout das tabelas e visões de um dia para o outro (direcionamento da diretoria de dados). |
| `governanca` | `sql_util.py` | Execução de SQL no warehouse do projeto pelo CLI (perfil dbx-workshop), com detecção da cota diária do Free Edition. |
| `governanca` | `tags_obrigatorias.py` | Tags obrigatórias de computação e de tabelas (C02, P44). |
| `governanca` | `testes_sem_rede.py` | Roda, em paralelo, os mesmos testes sem rede do CI (`.github/workflows/ci.yml`), em qualquer sistema. Sem cota. |
| `governanca` | `workflows.py` | Segurança do CI: regras dos workflows do GitHub (`.github/workflows/*.yml`) e tokens em qualquer arquivo do Git. |
| `medalhao` | `gerar_sql.py` | Gera o SQL do medalhão pos_venda (bronze -> silver -> gold/star schema) nas DUAS abordagens: |
| `noturno` | `brief.py` | Outcome Brief do relatório noturno: o fecho que separa o que foi provado do que foi só relatado. |
| `noturno` | `noturno.py` | Loop noturno do pos_venda: preflight, vigia das fontes, backlog de lacunas e as verificações do CI. |
| `paineis_financeiros` | `gerar_paineis.py` | Gera os painéis AI/BI de KPIs financeiros do Pós-venda a partir das metric views (pos_venda.ontologia.mv_*). |
| `paineis_financeiros/powerbi/auditoria` | `pba_oauth.py` | Roda o powerbi-analyzer (pba) com um perfil OAuth do Databricks CLI. |
| `paineis_financeiros/powerbi` | `gerar_powerbi.py` | Opção Power BI dos painéis financeiros do Pós-venda (para comparar com os painéis AI/BI do Databricks). |
| `paineis_html` | `apresentacao.py` | Apresentações com os números de um painel: o mesmo dado contado para públicos e objetivos diferentes. |
| `paineis_html` | `estudio.py` | Estúdio de painéis: a tela em que a pessoa escreve o que quer ver e escolhe o painel (protótipo local). |
| `paineis_html` | `estudio_entrega.py` | Como entregar o painel: lê o que o acesso permite (só leitura, pela API) e recomenda o caminho, com o motivo. |
| `paineis_html` | `estudio_fontes.py` | Origens do estúdio que não passam pela Genie: tabela, visão ou metric view do Databricks, e arquivo CSV. |
| `paineis_html` | `estudio_genie.py` | A parte do estúdio que fala com o Databricks: pergunta em texto -> Genie -> SQL -> checagem -> warehouse -> visões. |
| `paineis_html` | `estudio_guia.py` | Estúdio: mudar um indicador do Power BI e montar a apresentação, pela tela. Quem faz é powerbi_migracao/mudar.py e |
| `paineis_html` | `estudio_login.py` | Entrar no Databricks pelo navegador, a partir do estúdio: cada pessoa lê com o próprio acesso. |
| `paineis_html` | `estudio_marca.py` | Marca da empresa no estúdio: logo, cores, fontes e regras que a pessoa envia para a sessão. |
| `paineis_html` | `estudio_powerbi.py` | Estúdio: trazer um relatório do Power BI (link, arquivo ou pasta com vários). Quem lê, traduz e gera é powerbi_migracao/migrar.py; aqui |
| `paineis_html` | `estudio_teams.py` | Bot do Teams: a pessoa escreve o pedido e recebe um cartão com os números, um gráfico e o link do painel (opção T2). |
| `paineis_html` | `galeria.py` | Galeria de modelos de relatório: o mesmo pedido e os mesmos números em modelos animados, para a pessoa escolher. |
| `paineis_html` | `painel_html.py` | Painel HTML a partir de um pedido em texto livre: o agente especifica, o warehouse dá os números, o código desenha. |
| `paineis_html/teams` | `testes_sdk.py` | O bot pelo SDK da Microsoft, com o serviço do Teams trocado por um servidor desta máquina. Sem rede e sem registro. |
| `paineis_html` | `testes_desenho.py` | O JS do painel HTML numa tela de mentira: nome que vem do banco é texto, e o tempo vai do mais antigo para o mais novo. Sem rede. |
| `paineis_html` | `testes_galeria.py` | A galeria de modelos: contas, sugestão e página. Tudo fictício, sem rede. |
| `powerbi_migracao` | `aparencia.py` | A aparência do relatório original: fonte, cor, rótulo, fundo, borda, eixo, legenda, forma e imagem de cada visual. |
| `powerbi_migracao` | `assessment.py` | Assessment do Power BI na leitura: os big numbers do que existe (tabelas, colunas, joins, regras, indicadores, páginas e |
| `powerbi_migracao` | `catalogo_uc.py` | Liga a origem do Power BI ao Unity Catalog: cada tabela do modelo que lê o Databricks é procurada no catálogo, e a |
| `powerbi_migracao` | `conferir_layout.py` | Confere o layout de dois jeitos independentes, para um pegar o que o outro deixa passar: |
| `powerbi_migracao` | `converter.py` | Converte um .pbix ou .pbit em projeto do Power BI (.pbip), com o modelo em TMDL, para poder mudar por código. |
| `powerbi_migracao` | `dax.py` | Traduz DAX para SQL do Databricks respeitando o contexto de filtro de cada visual. Sem modelo de linguagem: o que o |
| `powerbi_migracao` | `desenho.py` | Do inventário do Power BI ao plano de migração, e do plano às três entregas: HTML, app React (AppKit) e painel AI/BI. |
| `powerbi_migracao` | `escopo.py` | O que migrar e como: o relatório inteiro (as-is) ou só o que a pessoa marcar, num modelo pronto de página, com |
| `powerbi_migracao` | `ficticio.py` | Dados fictícios a partir do modelo do Power BI, para quem tem o arquivo do relatório e não tem acesso à origem. |
| `powerbi_migracao` | `homologar.py` | Homologação do relatório migrado contra o Power BI de origem: valores, indicadores, descrições e estrutura, numa |
| `powerbi_migracao` | `leitor.py` | Lê um relatório do Power BI (.pbip em pasta, .pbix, .pbit ou link) e devolve um inventário único: modelo semântico, |
| `powerbi_migracao` | `lote.py` | Uma pasta com vários relatórios do Power BI: acha os arquivos, junta as versões do mesmo relatório (o .pbix com dados, |
| `powerbi_migracao` | `mapa.py` | Mapa do modelo do Power BI ligado ao Unity Catalog: o desenho de entidade e relacionamento, a lista única de tabelas |
| `powerbi_migracao` | `melhorias.py` | Melhorias do assessment do Power BI: quem aprovou cada uma, em que pé está e se a releitura da origem confirma. |
| `powerbi_migracao` | `migrar.py` | Migra um relatório do Power BI que lê o Databricks: aponte o link ou o arquivo, e saem a linhagem, o modelo semântico, |
| `powerbi_migracao` | `mudar.py` | Muda um projeto do Power BI (.pbip) por código, sem abrir o Power BI: cria, altera ou renomeia medida e a põe na página, |
| `powerbi_migracao` | `pacote.py` | Entrega zipada: abre o .zip com relatórios do Power BI numa pasta própria, fora do Git, para o lote e a leitura seguirem |
| `powerbi_migracao` | `pedido.py` | Relatório que chega sem o modelo semântico: em vez de só dizer "não migrado", diz o que pedir, a quem e por quê. |
| `powerbi_migracao` | `ponte.py` | Do relatório migrado à apresentação: põe os números do HTML da migração no formato que paineis_html/apresentacao.py lê. Não consulta nada. |
| `powerbi_migracao` | `prova.py` | Prova da tradução sem Databricks: dados fictícios do modelo Power BI do projeto, o SQL traduzido rodando no DuckDB e as |
| `powerbi_migracao` | `proximo.py` | Em que etapa está cada relatório migrado, o que falta e qual é o próximo comando. Só lê a pasta: sem rede, sem Databricks e sem cota. |
| `powerbi_migracao` | `recortes.py` | Confere o relatório migrado contra o Power BI em vários recortes, e não só na tela como ela abre. |
| `powerbi_migracao` | `regressao.py` | Regressão de um projeto do Power BI (.pbip): os números de antes e de depois de uma mudança, com o mesmo dado fictício. |
| `powerbi_migracao` | `tela.py` | Filtros combinados e período escolhido no HTML. O arquivo não consulta na hora: aqui se decide que combinações ele leva prontas. |
| `powerbi_migracao` | `testes.py` | Testes sem rede: leitura de cada tipo de arquivo, o link simulado, a tradução contra contas à parte, as três saídas, |
| `powerbi_migracao` | `testes_botoes.py` | Os botões que trocam o que a página mostra (bookmarks), dentro da própria página, no HTML e no React. Tudo fictício, sem rede. |
| `powerbi_migracao` | `testes_busca.py` | Testes da busca dos números pela linha de comando: o que ficou pronto sobrevive ao fim do programa, uma consulta ruim não para |
| `powerbi_migracao` | `testes_clique.py` | O clique num item que filtra os outros visuais, no HTML e no React. Tudo fictício, sem rede. |
| `powerbi_migracao` | `testes_converter.py` | Casos sem rede do converter.py, com um relatório fictício: python3 powerbi_migracao/testes_converter.py testar |
| `powerbi_migracao` | `testes_dicas.py` | Os campos extras da dica ao passar o mouse (Tooltips do Power BI), no HTML e no React. Tudo fictício, sem rede. |
| `powerbi_migracao` | `testes_formas.py` | As formas novas (cascata, mapa de calor, barra com meta, gráficos lado a lado, cartão com tendência), da escolha ao desenho. |
| `powerbi_migracao` | `testes_formulas.py` | Testes das fórmulas que calculam valor a valor ou trocam a relação: TREATAS, USERELATIONSHIP, ADDCOLUMNS, FILTER com medida, |
| `powerbi_migracao` | `testes_layout.py` | Casos fictícios da aparência e da conferência de layout, sem rede: python3 powerbi_migracao/conferir_layout.py |
| `powerbi_migracao` | `testes_matriz.py` | Matriz do Power BI com subtotal por nível, que abre e fecha no HTML e no React. Tudo fictício, sem rede. |
| `powerbi_migracao` | `testes_melhorias.py` | Casos sem rede das melhorias do assessment: python3 powerbi_migracao/testes_melhorias.py testar |
| `powerbi_migracao` | `testes_moderno.py` | O estilo moderno, claro e escuro: muda a roupa e nunca o número. O fiel continua sendo o padrão. Tudo fictício, sem rede. |
| `powerbi_migracao` | `testes_mudar.py` | Casos sem rede do mudar.py: python3 powerbi_migracao/testes_mudar.py testar |
| `powerbi_migracao` | `testes_periodo.py` | Período salvo no filtro de datas do original: a réplica abre nele e a homologação compara nele. Tudo fictício, sem rede. |
| `powerbi_migracao` | `testes_recortes.py` | Casos fictícios do recortes.py, sem rede: python3 powerbi_migracao/recortes.py testar |
| `powerbi_migracao` | `testes_regressao.py` | Casos sem rede da regressão do Power BI: python3 powerbi_migracao/testes_regressao.py testar |
| `powerbi_migracao` | `testes_relacoes.py` | Testes do que um modelo real trouxe: relação muitos para muitos, mês por extenso no FORMAT e seletor que troca o campo. |
| `powerbi_migracao` | `testes_revisao.py` | Casos da revisão independente de 25/12/2026, com dado fictício e sem rede: python3 powerbi_migracao/testes_revisao.py |
| `powerbi_migracao` | `testes_tela.py` | Filtros combinados e período escolhido no HTML, contra a consulta do React com os mesmos filtros. Tudo fictício, sem rede. |
| `powerbi_migracao` | `visoes.py` | Grupos e indicadores (bookmarks) do Power BI: onde cada visual fica de verdade, o que abre escondido e o que só um botão mostra. |
| `regras/catalogo` | `eval_vigencia.py` | Eval da vigência das regras (P41): cada linha é julgada pela versão da regra que vale na data do dado. |
| `regras/catalogo/features` | `environment.py` | Ganchos do behave do catálogo: reaproveita o cliente `uc` de regras/ e confere que o catálogo existe. |
| `regras/catalogo/features/steps` | `catalogo_steps.py` | Passos do catálogo de regras: frase de negócio → um SELECT no warehouse → conferência. |
| `regras/catalogo` | `gerar_catalogo.py` | Catálogo de regras com versão e vigência (P41): valida, gera o YAML do DQX e os objetos de triagem, aplica e confere. |
| `regras/features` | `environment.py` | Ganchos do behave: deixa `uc` importável e confere, antes do primeiro cenário, que as funções existem. |
| `regras/features/steps` | `regras_steps.py` | Passos dos cenários: traduzem a frase de negócio em uma chamada à função do Unity Catalog e conferem a resposta. |
| `regras` | `funcoes.py` | Regras de negócio do pós-venda como funções SQL do Unity Catalog (fonte única da regra). |
| `regras` | `paridade.py` | Paridade: as funções de regra devolvem exatamente o que o pipeline já gravou? |
| `regras` | `uc.py` | Cliente mínimo da Statement Execution API (SDK do Databricks), usado pelas funções, pelos cenários e pela paridade. |
| `specs/aplicar-base-bruta` | `base_ficticia.py` | Base bruta fictícia de carteira de crédito, para ensaiar o spec /aplicar-base-bruta numa base que não é o pos_venda. |
| `specs/aplicar-base-bruta` | `base_ficticia_sinistros.py` | Segunda base bruta fictícia, de sinistros de seguro de vida, para provar a P50 (framework por módulos) numa base que |
| `sustentacao` | `gerar_sustentacao.py` | Sustentação: tempo de execução dos jobs e pipelines diários do pos_venda, no schema pos_venda.sustentacao. |
| `tuning` | `tuning.py` | Tuning e performance das tabelas largas (P47): colunas depois da janela de estatística do Delta. |

| Bundle | Arquivo |
|---|---|
| `pos_venda_carga_diaria` | `carga_diaria/databricks.yml` |
| `pos_venda_conformidade` | `conformidade/databricks.yml` |
| `piloto_credito_medalhao` | `dominios/piloto_credito/databricks.yml` |
| `piloto_sinistros_qualidade` | `dominios/piloto_sinistros/databricks.yml` |
| `dqx_codigo` | `dqx_codigo/databricks.yml` |
| `pos_venda_painel_qualidade` | `dqx_studio/painel/databricks.yml` |
| `pos_venda_finops` | `finops/databricks.yml` |
| `pos_venda_medalhao` | `medalhao/databricks.yml` |
| `pos_venda_paineis_financeiros` | `paineis_financeiros/databricks.yml` |
| `pos_venda_sustentacao` | `sustentacao/databricks.yml` |
| `pos_venda_tuning` | `tuning/databricks.yml` |

## Workspace (Unity Catalog e recursos)

| Schema | Tabelas | Views | Metric views | Outros |
|---|---|---|---|---|
| `bi` | 0 | 8 | 0 | — |
| `bronze` | 1 | 0 | 0 | — |
| `bronze_ldp` | 0 | 0 | 0 | MATERIALIZED_VIEW 1 |
| `bronze_sql` | 1 | 0 | 0 | — |
| `conformidade` | 7 | 15 | 1 | — |
| `default` | 0 | 0 | 0 | — |
| `dq` | 1 | 17 | 0 | — |
| `dqx_codigo` | 4 | 0 | 0 | — |
| `finops` | 1 | 29 | 2 | — |
| `fonte` | 1 | 0 | 0 | — |
| `gold` | 22 | 3 | 0 | — |
| `gold_ldp` | 0 | 0 | 0 | MATERIALIZED_VIEW 14 |
| `gold_sql` | 14 | 0 | 0 | — |
| `landing` | 1 | 0 | 0 | — |
| `ontologia` | 4 | 14 | 4 | — |
| `qualidade_central` | 0 | 9 | 0 | — |
| `regras` | 2 | 6 | 0 | — |
| `silver` | 0 | 0 | 0 | STREAMING_TABLE 4 |
| `silver_ldp` | 0 | 0 | 0 | MATERIALIZED_VIEW 1 |
| `silver_sql` | 1 | 0 | 0 | — |
| `sustentacao` | 0 | 14 | 0 | — |
| `tuning` | 4 | 0 | 0 | — |

### Painéis AI/BI

| Painel | ID |
|---|---|
| pos_venda · FinOps | `01f1f66008611aba8b6f8f5a00d48c55` |
| pos_venda · KPIs financeiros · Analista | `01f1e47bee3a1c5ebd180bfff03034a7` |
| pos_venda · KPIs financeiros · Diretoria | `01f1e47bee241a5da58e8c357f99d8f5` |
| pos_venda · Qualidade de dados | `01f1e410f7f419f19ad6d416805a9bb2` |
| pos_venda · Sustentação | `01f1e83bfd171f2ea51870ef4e8c6899` |
| pos_venda · Tuning e performance | `01f1efdd3da912e9be50ec39f54a66ad` |

### Espaços Genie

| Espaço | ID |
|---|---|
| Pós-venda · Analista financeiro (cobrança e recuperação) | `01f1e4772cf610a8baf0c236595c284b` |
| Pós-venda · Descoberta da base (conferência) | `01f1f63a7646124ba32bd03c152c6671` |
| Pós-venda · Diretor financeiro (visão executiva) | `01f1e477314b1903a4212843cf0dabf1` |

### Jobs

| Job | ID | Agenda |
|---|---|---|
| pos_venda_carga_diaria | `288828593679314` | UNPAUSED |
| pos_venda_carga_setup | `539329578539712` | sem agenda |
| pos_venda_conformidade_sonda | `358374474314446` | UNPAUSED |
| pos_venda_dqx_codigo | `697712606677848` | sem agenda |
| pos_venda_finops_rateio_sql | `1081304582567442` | UNPAUSED |
| pos_venda_medalhao_lakeflow_job | `827822094941996` | PAUSED |
| pos_venda_medalhao_sql | `446390966394300` | PAUSED |

### Apps do projeto (o Free Edition permite 3; o dqx-studio para sozinho após 24 h)

| App | Estado |
|---|---|
| dqx-studio | STOPPED |
| painel-carteira | STOPPED |

## Metadados (última auditoria)

Auditoria de 16/12/2026 15:51: 97 tabelas e views nas camadas principais, 2440 de 2440 colunas descritas (100%). Detalhe em `governanca/auditar_metadados.py`.

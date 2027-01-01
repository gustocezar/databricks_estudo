# CHANGELOG · pos_venda

Registro incremental de mudanças, do mais recente para o mais antigo. Toda mudança no projeto ganha uma entrada aqui.

**Como registrar** (copie o modelo para o topo da seção do dia):

```markdown
### <assunto curto>
- **O que mudou:** ...
- **Por quê:** ...
- **Onde:** arquivos e objetos do workspace
- **Conferência:** comando e resultado
- **Não verificado:** o que ficou sem prova e por quê · nada
- **Docs atualizadas:** trilha (fase N) · playbook (módulo M#) · lições (L##) · nenhuma
```

---

## 01/01/2027

### Modelos de instalação no README e na apresentação
- **O que mudou:** o README ganha a seção "Formas de instalar": os modos na máquina (só olhar, completo, só bibliotecas) e os três níveis no Databricks (N0, N1 e N2). A apresentação única ganha o slide 45 com o mesmo conteúdo, o índice aponta para ele e os números dos slides seguintes foram refeitos. Ela passa a 57 slides.
- **Por quê:** pedido do dono, para a pessoa escolher pelo que pode instalar e pelo acesso que tem.
- **Onde:** `README.md`, `docs/ONDE_ESTA.md`, `docs/apresentacoes/projeto_inteiro/`.
- **Conferência:** textos tirados de `bootstrap.py` e `governanca/cenario.py`; slide e índice vistos numa prévia local, sem texto cortado; os nove links do índice conferidos com a ordem dos slides.
- **Não verificado:** o slide e os links na tela do Claude; a instalação completa num Windows.
- **Docs atualizadas:** README, onde está e apresentações · trilha, playbook e lições: nenhuma

### O loop noturno roda todos os testes do CI, e a contagem de cenários fica certa
- **O que mudou:** o `checar` do loop lia o `ci.yml` com uma expressão própria e pulava 4 testes: `estudio.py testar`, `descricoes_views.py testar`, `eval_vigencia.py avaliar` e `regressao_ensaios.py rodar`. Agora usa a mesma lista do `testes_sem_rede.py`, 73 comandos. Os textos que falam de hoje dizem 42 cenários BDD; os resultados com data ficam como foram. O `validar_docs.py` conta os cenários dos `.feature` e reprova a frase errada em 7 documentos.
- **Por quê:** a revisão independente de 01/01 sobre o commit `d05940c` achou os dois; o loop envia direto ao `main`, e um teste pulado só apareceria depois do envio.
- **Onde:** `noturno/noturno.py`, `governanca/testes_sem_rede.py`, `governanca/mutantes.py`, `docs/validar_docs.py` e os documentos com a contagem.
- **Conferência:** o teste novo falhou com o código antigo, apontando os 4, e passou com o novo; 5 de 5 mutantes do loop pegos; 42 cenários contados nos `.feature`; bateria sem rede completa.
- **Não verificado:** uma noite do loop com a lista nova; os cenários não foram rodados hoje contra o Databricks. Dos outros achados, o aviso de evidência antiga na maturidade fica para depois do teste externo, e os links das apresentações são intencionais.
- **Docs atualizadas:** framework, playbook, fluxos, sustentação, skills, quadro e situação · lições: nenhuma

### v1.20.0: a migração do Power BI que se parece com o original
- **O que mudou:** versão nova, que reúne o que entrou desde a v1.19.1; a página do repositório no GitHub ganha descrição e tópicos.
- **Por quê:** pedido do dono; o teste externo passa a ter uma versão exata para citar.
- **Onde:** `docs/VERSOES.md`, `README.md`, `docs/README.md`; tag, release, descrição e tópicos no GitHub.
- **Conferência:** 73 de 73 testes sem rede e 818 de 818 mutantes pegos, no Mac; painéis do workspace conferidos pela API. A tag só sai com o CI verde no Linux e no Windows.
- **Não verificado:** nenhum número contra um Power BI real; as consultas novas no Databricks; o inventário de tags do workspace, que não foi rodado de novo; as capas das apresentações, que ainda citam a v1.19.1.
- **Docs atualizadas:** versões, README e situação · trilha, playbook e lições: nenhuma

### O Copilot pode ler nomes e fórmulas no teste externo
- **O que mudou:** a D-109 registra que o Copilot pode ler nomes de tabelas, de colunas e fórmulas no ambiente do teste externo; o teste segue com ele.
- **Por quê:** resposta do dono em 01/01, à pergunta 3 da parte 0 do roteiro.
- **Onde:** `specs/harness/DECISOES.md`.
- **Conferência:** testes sem rede, documentação e varredura antes do envio.
- **Não verificado:** se ele pode ver totais e faixas de valores (até lá, as consultas rodam num terminal separado); hooks e rastro em arquivo (D-102).
- **Docs atualizadas:** decisões do harness · trilha, playbook e lições: nenhuma

### Teste externo com e sem hooks e rastro
- **O que mudou:** a parte 2 do roteiro traz os dois modos, o comando para desligar e religar os hooks na cópia do teste, e os cuidados que valem sempre.
- **Por quê:** o dono ainda não sabe se hooks e rastro são permitidos (D-102, aberta) e pediu a opção com e sem.
- **Onde:** `specs/harness/ROTEIRO_TRABALHO.md`.
- **Conferência:** numa cópia temporária, com o arquivo dos hooks renomeado, 71 de 73 testes sem rede passaram, e os 2 que falham são os da própria trava; com ele no lugar, 73 de 73.
- **Não verificado:** os dois modos no VS Code e no Windows; se o Copilot deixa de carregar os hooks logo ou só ao reabrir.
- **Docs atualizadas:** roteiro do teste externo · trilha, playbook e lições: nenhuma

### Skills permitidas no teste externo, e a carga pedida pelo dono
- **O que mudou:** a D-108 registra que as skills do repositório são permitidas no ambiente do teste externo; a D-102 fica aberta só para os hooks e o rastro em arquivo. A carga diária foi rodada a pedido do dono e avançou a simulação em um dia.
- **Por quê:** resposta e pedido do dono em 01/01.
- **Onde:** `specs/harness/DECISOES.md`; job `carga_diaria`, das 13:44 às 13:57.
- **Conferência:** todas as tarefas da carga com sucesso; bronze e gold com 260 de 260 dias seguidos, de 19/05/2026 a 02/02/2027.
- **Não verificado:** as skills rodando de fato no ambiente do teste externo; hooks e rastro em arquivo.
- **Docs atualizadas:** decisões do harness · trilha, playbook e lições: nenhuma

### Fluxo agêntico no README e na apresentação
- **O que mudou:**
  - segundo desenho animado no README: pedido, skill, agente, próximo passo, execução, prova e portão, com os módulos embaixo; `docs/gerar_fluxo.py` gera os dois;
  - tabela das 5 skills (o que faz, melhor momento, o que esperar e o que abre o passo seguinte) e de onde entram engenharia de dados, análise, engenharia de IA e FDE;
  - as 10 etapas e os portões G0 a G11 em `docs/12_FLUXOS.md`;
  - quatro slides na apresentação única (7 a 10), agora com 56, e o índice refeito.
- **Por quê:** pedido do dono em 01/01, para apresentar aos times técnicos.
- **Onde:** `README.md`, `docs/gerar_fluxo.py`, `docs/fluxo_agentico.svg`, `docs/12_FLUXOS.md`, `docs/apresentacoes/projeto_inteiro/`.
- **Conferência:** etapas e portões tirados do SPEC (§ 6 e 7), da skill e do modelo de tarefas; os slides vistos numa prévia local, sem texto cortado; o CI confere os dois desenhos.
- **Não verificado:** os slides na tela do Claude; a divisão de portões por perfil é sugestão, não regra do SPEC; o Copilot seguindo o fluxo do começo ao fim.
- **Docs atualizadas:** README · fluxos 12 · manual 08 · ONDE_ESTA · README das apresentações · trilha, playbook e lições: nenhuma

### Apresentação única: o que o framework entrega
- **O que mudou:** quatro slides novos logo depois do índice: as oito entregas com o estado de cada uma, a entrega que sai de cada passo do fluxo, os módulos por trás de cada entrega e por onde começar (base, relatório ou pedido). O índice passou a nove cartões, e a apresentação, a 52 slides.
- **Por quê:** pedido do dono em 01/01; nenhum slide respondia o que se recebe no final.
- **Onde:** `docs/apresentacoes/projeto_inteiro/` e a mesma apresentação no Claude.
- **Conferência:** os quatro slides e o índice vistos numa prévia local, sem texto cortado; cada cartão do índice leva ao número certo do slide na ordem do `deck.json`; o estado das entregas veio do quadro 09 e do docs/README.
- **Não verificado:** os slides e os links na tela do Claude. Ficaram escritos no slide: o projeto Power BI não foi aberto no Desktop, a Genie não teve uso por pessoas, e diagnóstico e apresentação só rodaram com dado fictício.
- **Docs atualizadas:** manual 08 · ONDE_ESTA · README das apresentações · trilha, playbook e lições: nenhuma

### README com fluxo animado e índice, e uma apresentação só
- **O que mudou:**
  - o README abre com o fluxo animado do projeto, um resumo em cinco linhas, a situação de hoje e um índice para as seções, os documentos e as apresentações; o desenho antigo, com mais detalhe, fica recolhido em "Como funciona";
  - o desenho é um SVG gerado (`docs/gerar_fluxo.py`), com as cores do projeto; quem pede menos movimento no sistema o vê parado;
  - "Pós-venda: o projeto inteiro" junta as duas apresentações em 48 slides, com um índice central no slide 2, um link Índice nos demais e, no fim, as versões por público e os documentos. As duas originais continuam.
- **Por quê:** pedido do dono em 01/01.
- **Onde:** `README.md`, `docs/fluxo_macro.svg`, `docs/gerar_fluxo.py`, `docs/apresentacoes/projeto_inteiro/` e o CI, que confere se o desenho é o do gerador.
- **Conferência:** numa prévia local, os 44 slides trazidos têm a mesma posição, tamanho e cor do original, e o link Índice não cobre nada; o fluxo foi visto no navegador.
- **Não verificado:** os slides e os links do índice na tela do Claude; o fluxo no celular e no Safari.
- **Docs atualizadas:** docs/README · manual 08 · fluxos 12 · ONDE_ESTA · README das apresentações · trilha, playbook e lições: nenhuma

### Apresentações em dia e a carga de 31/12 conferida
- **O que mudou:**
  - as duas apresentações passaram a trazer a galeria de modelos, o relatório migrado com filtros e cliques, o comando `migrar.py proximo` e os totais de hoje (72 testes, 818 travas);
  - o manual de sustentação e o README da carga diziam que, sem parâmetro, a carga usa o dia da execução; desde a v1.6.1 ela carrega o dia seguinte ao último do bronze.
- **Por quê:** pedido do dono em 01/01. Ele também pediu para refazer a carga de 31/12, mas não há dia faltando, e a carga não foi rodada.
- **Onde:** `docs/apresentacoes/`, `docs/07_SUSTENTACAO.md` (5.2 e 6) e `carga_diaria/README.md`.
- **Conferência:** bronze e gold com 259 dias seguidos, de 19/05/2026 a 01/02/2027 na simulação; a carga das 05:00 de 01/01 terminou às 05:12, no prazo; a queda de volume dos três últimos dias é a de toda virada de mês; cinco dos nove slides mudados vistos numa prévia local, sem texto cortado.
- **Não verificado:** os slides na tela do Claude; por que nenhum job do workspace começou em 31/12.
- **Docs atualizadas:** manual 07, README das apresentações e da carga · trilha, playbook e lições: nenhuma

### Loop noturno de 01/01: leitura das fontes e testes em filas, e históricos da semana
- **O que mudou:**
  - `noturno.py fontes verificar` lê as páginas do framework em 4 filas, e o `checar` roda os testes sem rede também em 4; a ordem e o julgamento são os mesmos, e os mutantes seguem sozinhos, no fim;
  - históricos de 23/12 a 31/12 exportados em `historicos/2027-01-01/`;
  - as 5 fontes que mudaram têm veredito e foram aceitas; o item da CLI (C43) passa a propor a v1.34.0;
  - o caso "o loop noturno não trabalha" ganhou as voltas de 30/12, 31/12 e 01/01 e a tentativa do `caffeinate`.
- **Por quê:** as esperas de rede e os testes eram feitos um a um dentro de uma janela de menos de 4 horas. A lentidão grande desta noite teve outra causa: o Mac dormiu no meio da rodada, mesmo na tomada (C45).
- **Onde:** `noturno/noturno.py`, `governanca/mutantes.py`, `governanca/licoes/casos.yml`, `historicos/2027-01-01/` e `noturno/`.
- **Conferência:** as 69 páginas deram o mesmo marcador nas duas formas, com 45 s de leitura somada e 12 s em 4 filas; `noturno.py testar` sem falha, com 3 casos novos; 4 de 4 mutantes do portão `loop` pegos, 3 deles novos; `exportar_historicos.py` conferiu 662,8 kB, ok; `noturno.py checar` sem falha.
- **Não verificado:** as filas na máquina da nuvem; a CLI v1.34.0, que não foi instalada; por que nenhum job do workspace começou em 31/12. Os históricos não têm registro desse dia na conformidade.
- **Docs atualizadas:** quadro 09 · histórico de erros · backlog · relatório da noite · trilha, playbook e lições: nenhuma

## 31/12/2026

### Painéis HTML: nome do banco como texto, mês em ordem e só o que se soma
- **O que mudou:**
  - nome vindo do banco entra como texto nas dicas da galeria e na dica, na legenda e na tabela do painel HTML; antes, um nome com código rodava no navegador;
  - cartão, linha do tempo e frases vão do mês mais antigo ao mais novo, qualquer que seja o `ORDER BY`, no HTML, na galeria, nas apresentações, no cartão do Teams e no app React;
  - a galeria pergunta à ficha o que se soma: média, percentual e contagem distinta não viram total, parte nem ordem; coluna sem ficha só entra com `somavel: true`;
  - a H05 recusa também a barra empilhada de indicador que não se soma;
  - `tela.py` passou a contar na versão do programa da migração: os relatórios já lidos voltam para a primeira etapa.
- **Por quê:** uma revisão independente do commit `1c4d2f8` achou quatro pontos, todos confirmados; a tabela, a legenda e a dica do painel apareceram ao conferir.
- **Onde:** `paineis_html/` (`painel_html.py`, `galeria.py`, `galeria_web/`, `apresentacao.py`, `estudio_teams.py`, `appkit_modelo/`, `testes_desenho.py`, novo), `powerbi_migracao/proximo.py` e `governanca/mutantes.py`.
- **Conferência:** `painel_html.py testar` 91/91, `galeria.py testar` 55/55, `proximo.py` 17/17; 17 mutantes novos pegos; no navegador, o nome malicioso rodou na página sem a trava e não rodou com ela; bateria sem rede sem falha.
- **Não verificado:** o `tsc` e a tela do app React depois da mudança (a conta foi conferida no Node); o `painel-carteira` no ar, que segue com o código antigo até um deploy. Painel HTML já gerado continua com o defeito até ser desenhado de novo.
- **Docs atualizadas:** README de `paineis_html`, quadro 09 · lições (L175, L176) · trilha e playbook: nenhuma

### Galeria de relatórios: mais quatro modelos
- **O que mudou:**
  - entraram na galeria: de onde veio a variação, realizado e meta (serve para previsto × recebido), recuperação por safra e corrida do mês a mês; agora são sete;
  - a vitrine separa o que combina com o pedido do que também cabe nos dados;
  - o desvio somado só aparece quando a ficha diz que o indicador se soma entre meses; saldo fica sem ele;
  - a entrada dos cartões não apaga mais o conteúdo: com a página em segundo plano, a animação parava e a tela ficava em branco;
  - segundo exemplo fictício, `exemplos/recebimento/`, porque a carteira não tem meta.
- **Por quê:** o dono viu os três primeiros e pediu mais.
- **Onde:** `paineis_html/` (`galeria.py`, `galeria_web/`, `testes_galeria.py`, `exemplos/`) e `governanca/mutantes.py`.
- **Conferência:** `galeria.py testar` 50/50; 30 de 30 mutantes pegos (13 novos); no navegador, computador e tela de celular, sem erro no console; bateria sem rede sem falha.
- **Não verificado:** dado real; a sugestão numa conversa com um agente; o app React, que não tem estes modelos; Safari, Firefox e um celular de verdade. Sinistralidade, funil e alertas não foram feitos: a base não tem prêmio, sinistro nem etapas.
- **Docs atualizadas:** README de `paineis_html`, quadro 09, ONDE_ESTA, situação · trilha, playbook e lições: nenhuma

### Painel HTML: galeria de modelos de relatório animados
- **O que mudou:**
  - `galeria.py` monta, do mesmo `painel.yml` e `dados.json`, uma página com três modelos: resumo executivo, inadimplência por atraso (com filme mês a mês) e fila de prioridade; a pessoa escreve o que quer e o que mais combina vem primeiro;
  - modelo sem o dado de que precisa aparece apagado e diz o que falta; se o cartão e a soma das faixas discordam no mês, a página avisa;
  - os gráficos são do Apache ECharts 6.1.0 (Apache 2.0), guardado no projeto e embutido no arquivo, que abre sem internet;
  - no exemplo fictício, o saldo por faixa e por produto passou a somar o saldo do cartão, e o percentual acima de 60 dias sai das faixas; antes, cada tabela tinha um número próprio.
- **Por quê:** o dono pediu relatórios animados, de biblioteca consagrada, para escolher conforme a situação, com os próprios dados.
- **Onde:** `paineis_html/` (`galeria.py`, `galeria_web/` e `testes_galeria.py`, novos; `painel_html.py`, só o gerador do exemplo; exemplos), skill `/painel-html`, `governanca/mutantes.py`, `gerados.yml`, `guarda.py` e o CI.
- **Conferência:** `galeria.py testar` 31/31; 17 mutantes novos pegos; no navegador, claro, escuro e tela de celular, sem erro no console; bateria sem rede sem falha.
- **Não verificado:** dado real; a sugestão numa conversa com um agente; o app React, que não tem estes modelos; Safari, Firefox e um celular de verdade. A sugestão é por palavras do pedido, não por IA.
- **Docs atualizadas:** README de `paineis_html`, skill `/painel-html`, quadro 09, ONDE_ESTA, situação, funcionalidades · trilha, playbook e lições: nenhuma

### Migração do Power BI: clicar num item filtra os outros visuais
- **O que mudou:**
  - no HTML e no React, clicar numa barra, fatia, ponto ou linha de tabela ou matriz filtra os outros visuais da página; clicar de novo, ou no aviso "Clique: …", tira o filtro;
  - vale quando o campo do item também é filtro da página; o visual que no original ignorava o clique continua ignorando;
  - o item escolhido fica aceso e os outros apagam; funciona também com o teclado, menos em lista com mais de 50 linhas ou gráfico com mais de 30 itens;
  - se o visual clicado sai da tela, o filtro dele cai; a foto da conferência de layout não tem clique.
- **Por quê:** é como o Power BI se comporta, e era a parte que faltava do pacote do estilo moderno.
- **Onde:** `powerbi_migracao/` (`desenho.py`, `motor.js`, `motor.css`, `react_modelo/`, `testes_clique.py`, novo) e `governanca/mutantes.py`.
- **Conferência:** `testes_clique.py` 17/17; 10 mutantes novos pegos; `tsc` do React sem erro; no navegador, o clique deu o mesmo número que o filtro da página; bateria sem rede sem falha.
- **Não verificado:** o clique do React num navegador e a cota que ele gasta; o comportamento lado a lado com o Power BI. Data, campo que não é filtro da página, mapa de calor, cascata, barra com meta e gráficos lado a lado ainda não filtram.
- **Docs atualizadas:** README da migração · quadro de testado e pendente · onde está · inventário

### Migração do Power BI: estilo moderno e modo escuro no HTML e no React
- **O que mudou:**
  - o relatório migrado ganha três estilos no alto da tela: **Fiel ao original**, **Moderno** e **Moderno escuro**; o fiel continua sendo o padrão e o que se homologa, e o navegador lembra a última escolha;
  - no moderno, saem as cores, letras e caixas do original e entram cartões, barras com ponta arredondada, área em degradê e animação; posição, tamanho, unidade, casas e as cores das séries continuam as do original;
  - nos gráficos de barra, linha e área, a legenda liga e desliga cada série, e arrastar sobre uma linha ou área aproxima o trecho;
  - o que o original escondia (texto atrás de uma forma, título da cor do cartão) continua escondido;
  - a foto da conferência de layout e as apresentações usam sempre o fiel.
- **Por quê:** pedido do dono: os gráficos do HTML e do React pareciam simples demais.
- **Onde:** `powerbi_migracao/` (`motor.js`, `motor.css`, `desenho.py`, `react_modelo/`, `testes_moderno.py`, novo) e `governanca/mutantes.py`. As cores do escuro saem de `docs/marca/marca.json`, que são do projeto, e não marca de empresa.
- **Conferência:** `testes_moderno.py` 17/17; 11 mutantes novos pegos; `tsc` do React sem erro; página usada no navegador nos três estilos e em largura de celular; bateria sem rede sem falha.
- **Não verificado:** o estilo do React num navegador. O clique num gráfico que filtra os outros ainda não existe. Relatório já lido volta para a leitura no `migrar.py proximo`, porque o programa mudou.
- **Docs atualizadas:** README da migração · quadro de testado e pendente · onde está · inventário

### Migração do Power BI: próximo passo de cada relatório e guia para o Copilot
- **O que mudou:**
  - `migrar.py proximo` mostra, por relatório, as 10 etapas até o aceite, o que falta, de quem é a vez e o próximo comando; sai com 0 só quando tudo está feito;
  - o estado sai dos arquivos de cada etapa, e não do que o agente diz; relatório lido por outra versão do programa volta para a leitura;
  - `FLUXO_COPILOT.md`: o texto para colar no agente, o ciclo, quando parar e o que fazer quando o erro é do projeto.
- **Por quê:** com vários relatórios em andamento, o agente não tinha como saber o que faltava em cada um, nem que a leitura era de uma versão antiga.
- **Onde:** `powerbi_migracao/` (`proximo.py` e `FLUXO_COPILOT.md`, novos; `migrar.py`), a skill `/migrar-powerbi`, o roteiro do teste externo, `governanca/guarda.py` (o comando entra nos livres, porque só lê a pasta) e `governanca/mutantes.py`.
- **Conferência:** `proximo.py testar` 16/16; 6 mutantes novos pegos; bateria sem rede sem falha.
- **Não verificado:** o Copilot seguindo o guia do começo ao fim.
- **Docs atualizadas:** skill · roteiro · quadro de testado e pendente · onde está · inventário

### Migração do Power BI: botões do original dentro da página
- **O que mudou:**
  - no HTML e no React, os botões (bookmarks) trocam o que a página mostra sem sair dela, no lugar em que o original os põe; antes, cada um virava uma aba;
  - o que nenhum botão da página alcança ganha um botão em cima dela, ao lado de "Como a página abre";
  - o filtro guardado no botão é aplicado quando é um valor só ou "Todos"; com vários valores ou período, não é, e o botão leva um `*`;
  - **correção:** a segmentação que mora num painel escondido filtra a página toda, com o painel aberto ou fechado. Antes, só filtrava a aba do painel;
  - com o painel fechado e um filtro valendo, a tela diz qual é.
- **Por quê:** abas repetidas não lembravam o original, e o filtro do painel não chegava aos outros gráficos.
- **Onde:** `powerbi_migracao/` (`testes_botoes.py`, novo; `visoes.py`, `leitor.py`, `desenho.py`, `motor.js`, `react_modelo/`), `governanca/mutantes.py` e os exemplos que embutem o `motor.js`.
- **Alcance:** relatório já migrado precisa ser lido e consultado de novo. No AI/BI, cada botão que mostra algo novo continua sendo uma página. O HTML pode ficar maior, porque há mais combinações de filtro guardadas.
- **Conferência:** `testes_botoes.py` 17/17, com os cliques simulados no Node; 10 mutantes novos pegos; página usada no navegador, também em largura de celular; `tsc` do React sem erro; bateria sem rede sem falha.
- **Não verificado:** os botões do React num navegador; as consultas no Databricks de verdade; o comportamento lado a lado com o Power BI.
- **Docs atualizadas:** README da migração · quadro de testado e pendente · onde está · inventário

### Migração do Power BI: campos extras da dica ao passar o mouse
- **O que mudou:**
  - no HTML e no React, a dica do gráfico mostra também as medidas que o original põe em "Dicas de ferramenta"; com legenda, uma por item;
  - elas vão na mesma consulta do gráfico: não há consulta a mais;
  - a que não traduz fica de fora sem derrubar o gráfico, e a fidelidade diz qual;
  - **correção:** perto da borda direita, a dica espremia o texto; agora mantém a largura;
  - a homologação passa a conferir esses números. Antes, a medida que só aparecia na dica contava como fora do relatório novo.
- **Por quê:** era informação do original que se perdia na migração.
- **Onde:** `powerbi_migracao/` (`testes_dicas.py`, novo; `desenho.py`, `motor.js`, `ponte.py`), `governanca/mutantes.py` e os exemplos que embutem o `motor.js`.
- **Alcance:** relatório já migrado precisa ser lido e consultado de novo. A `CONFERENCIA.csv` ganha linhas: o número da dica se lê no Power BI passando o mouse. No AI/BI, na tabela, na matriz e no cartão, os extras continuam de fora, com aviso. A página inteira usada como dica também.
- **Conferência:** `testes_dicas.py` 12/12, com o mouse simulado no Node e a conta refeita em Python sobre dado fictício; 8 mutantes novos pegos; página usada no navegador; bateria sem rede sem falha.
- **Não verificado:** as consultas no Databricks de verdade (rodaram no DuckDB); a dica do React num navegador; os números contra o Power BI.
- **Docs atualizadas:** README da migração · quadro de testado e pendente · onde está · inventário

### Migração do Power BI: matriz com subtotal que abre e fecha
- **O que mudou:**
  - no HTML e no React, a matriz com mais de um nível de linha mostra o subtotal de cada grupo e abre e fecha com um clique; o botão `±` abre ou fecha tudo, e trocar o filtro não desfaz o que a pessoa abriu;
  - ela abre até o nível que o original mostra, e respeita o subtotal desligado no original;
  - cada nível é calculado por uma consulta própria, nunca somado na tela: percentual, média e contagem de distintos saem certos;
  - o subtotal vai até o 2º nível; do 3º em diante, os níveis aparecem juntos na mesma linha, e a fidelidade diz isso;
  - com campo em colunas, a matriz ganhou a coluna de total;
  - quando o detalhe não pode ir ao HTML (dado pessoal, por exemplo), a matriz mostra os níveis de cima e diz por quê; antes, sumia inteira;
  - **correção:** ano ou código inteiro sem máscara no modelo saía como 2.026; agora sai 2026;
  - **correção:** os tipos do app React não conheciam campos que o plano grava, e o `tsc` reprovava.
- **Por quê:** era a principal diferença entre a matriz migrada e a do Power BI. Os dois defeitos corrigidos são antigos.
- **Onde:** `powerbi_migracao/` (`testes_matriz.py`, novo; `leitor.py`, `desenho.py`, `migrar.py`, `escopo.py`, `ficticio.py`, `homologar.py`, `recortes.py`, `motor.js`, `motor.css`, `react_modelo/`), `governanca/mutantes.py` e os exemplos que embutem o `motor.js` (relatório migrado e apresentações).
- **Alcance:** relatório já migrado precisa ser lido e consultado de novo. Cada matriz faz até 2 consultas a mais, ou até 6 com campo em colunas: gasta mais cota. A conferência por recorte não repete os subtotais; eles são conferidos com os filtros em Todos.
- **Conferência:** `testes_matriz.py` 23/23, com o subtotal refeito em Python sobre dado fictício e a tela rodada no Node; 11 mutantes novos pegos; página aberta no navegador; `tsc` sem erro, na máquina local.
- **Não verificado:** as consultas novas no Databricks de verdade (rodaram no DuckDB), o tempo e a cota delas; a matriz do React num navegador; os números contra o Power BI. O AI/BI continua sem subtotal por nível.
- **Docs atualizadas:** README da migração · quadro de testado e pendente · onde está · inventário

### Migração do Power BI: filtros combinados e período escolhido no HTML
- **O que mudou:**
  - o HTML aplica vários filtros ao mesmo tempo, e o filtro de datas virou uma lista com o período do original, os anos e os 24 últimos meses com dado; antes, valia um filtro por vez e o período era fixo;
  - cada consulta leva até 800 combinações prontas, além da tela sem filtro e de cada opção sozinha. `consultar --combinacoes <n>` muda o limite, e `0` desliga;
  - a combinação que o arquivo não traz aparece como aviso no lugar do visual, nunca com o número de outro filtro;
  - se o Databricks não der conta da consulta maior, ou se passar de 50 mil linhas, o visual volta a um filtro por vez;
  - **correção de privacidade:** o valor de um filtro por dado pessoal, como CPF, não aparecia na lista da tela, mas ia escondido dentro do HTML e do `dados.json`. Não vai mais, nem para o arquivo de consultas prontas;
  - **correção:** no React e no AI/BI, a linha em branco (fato sem cadastro) sumia da categoria filtrada mesmo com o filtro em Todos. No Power BI ela aparece.
- **Por quê:** o pedido era deixar o HTML mais perto do Power BI. Os dois defeitos são antigos e apareceram nos testes desta mudança.
- **Onde:** `powerbi_migracao/` (`tela.py` e `testes_tela.py`, novos; `dax.py`, `desenho.py`, `migrar.py`) e `governanca/mutantes.py`.
- **Alcance:** relatório já migrado precisa ser lido e consultado de novo. **HTML com filtro por dado pessoal, já enviado a alguém, deve ser trocado.** A consulta fica maior e pode demorar mais; há uma consulta curta a mais por filtro de datas.
- **Conferência:** com dado fictício, cada combinação comparada com a consulta do React com os mesmos filtros, com venda sem cadastro e no último dia do mês; `testes_tela.py` 22/22; 14 mutantes novos pegos; página aberta no navegador, com os filtros trocados; bateria sem rede sem falha.
- **Não verificado:** a consulta no Databricks de verdade (rodou no DuckDB), o tempo e a cota dela com muito dado; os números contra o Power BI.
- **Docs atualizadas:** lição L174 · README da migração · skill `/migrar-powerbi` · quadro de testado e pendente · onde está · inventário

### Migração do Power BI: fórmulas que faltavam no tradutor
- **O que mudou:**
  - o tradutor passou a ler `USERELATIONSHIP`, `TREATAS` de uma coluna, `ALLCROSSFILTERED` e a medida calculada em cada valor (`ADDCOLUMNS`, `FILTER`, `SUMX` e as outras sobre `VALUES`, também guardadas em variável);
  - a condição do `CALCULATE` aceita `TRIM`, `INT`, `DATEDIFF` e outras contas sobre a coluna;
  - o filtro que atravessa duas relações em sequência deixou de ficar pendente;
  - a tabela `DATATABLE`, a coluna calculada que agrega o fato e o filtro Top N do próprio visual são lidos; o Top N traz os empatados;
  - no Power Query, o filtro até hoje e a coluna tirada de uma data são lidos; outra conta deixa a tabela pendente;
  - **correção:** a comparação de data vazia (`<`, `<=`, `>`, `>=`) agora segue o DAX, em que o vazio vem antes de qualquer data. Antes, a linha sem data saía do acumulado, sem aviso.
- **Por quê:** o teste externo relatou visuais pendentes por essas fórmulas.
- **Onde:** `powerbi_migracao/` (`dax.py`, `leitor.py`, `desenho.py`, `ficticio.py`, `testes_relacoes.py` e `testes_formulas.py`, novo) e `governanca/mutantes.py`.
- **Alcance:** relatório já migrado precisa ser lido e consultado de novo. Pode mudar o número de quem compara data em coluna com linha vazia.
- **Conferência:** 36 casos com a conta refeita em Python e dado fictício, com venda sem cadastro, sem data e com empate; 19 mutantes novos pegos; bateria sem rede sem falha.
- **Não verificado:** o SQL novo no Databricks de verdade (rodou no DuckDB); os números contra o Power BI; o tempo de uma fórmula valor a valor com muito dado; um calendário real com a data de hoje.
- **Docs atualizadas:** lição L173 · README da migração · quadro de testado e pendente · onde está · inventário

### Migração do Power BI: filtro nos dois sentidos, SQL longo no Windows e busca que continua de onde parou
- **O que mudou:**
  - a relação que filtra nos dois sentidos passou a ser traduzida, também em muitos para muitos; com mais de um caminho, duas em sequência (até a entrada de cima) ou um para um, fica pendente com o motivo certo;
  - a recusa deixou de culpar uma relação que não tinha culpa: filtro de tabela sem relação não muda o número, como no Power BI;
  - a tabela sem indicador passou a obedecer ao filtro que vem de outra tabela e ao filtro da tela no HTML; antes, mostrava linhas a mais, sem aviso;
  - o SQL vai para o CLI por arquivo temporário, e não na linha de comando, em `sql_util.py` e `conexao.py`;
  - `consultar` e `refazer` guardam cada consulta pronta em disco por 12 horas e seguem daí; consulta de mais de dez minutos é cancelada, fica de fora com o motivo, e as outras seguem;
  - o `ASSESSMENT.md` e o `origem.json` trazem o sha256 dos arquivos lidos.
- **Por quê:** um teste externo relatou esses problemas. Cada um foi conferido no código antes do conserto.
- **Onde:** `powerbi_migracao/` (`dax.py`, `leitor.py`, `migrar.py`, `assessment.py`, `testes_relacoes.py` e `testes_busca.py`, novo), `governanca/sql_util.py`, `governanca/conexao.py` e `governanca/mutantes.py`.
- **Alcance:** o `sql_util.py` serve a quase todos os scripts do projeto: a chamada é a mesma, só o corpo vai por arquivo. Relatório já migrado com tabela sem indicador precisa ser lido e consultado de novo.
- **Conferência:** contas refeitas em Python com dado fictício; 18 mutantes novos pegos; o CLI de verdade mandou um SQL de 60 mil letras, inteiro e com acento, a um servidor falso local.
- **Não verificado:** o Windows com SQL longo; o Databricks de verdade com as mudanças; os números contra o Power BI; `TREATAS`, `USERELATIONSHIP` e o calendário com a data de hoje continuam pendentes.
- **Docs atualizadas:** lições (L171 e L172) · README da migração · quadro de testado e pendente · onde está · inventário

### Roteiro do teste externo: o que fazer se o shell do Copilot estiver bloqueado
- **O que mudou:** a parte 2 do roteiro ganhou um plano B. A pessoa roda os comandos no PowerShell, e o Copilot lê a saída, orienta e edita os arquivos.
- **Por quê:** num Windows sem a atualização que o isolamento de comandos exige, o shell do Copilot falha, e o roteiro não dizia como seguir.
- **Onde:** `specs/harness/ROTEIRO_TRABALHO.md` e `docs/ONDE_ESTA.md`.
- **Alcance:** só texto. Nenhum código, gate ou objeto do workspace mudou.
- **Conferência:** `validar_docs.py`, `gerados.py checar`, `apelidos.py verificar` e a bateria sem rede sem falha.
- **Não verificado:** o plano B numa máquina com o bloqueio; as versões do Windows saíram de um resumo de busca das páginas do GitHub, que divergem entre si; as travas do Copilot com o shell bloqueado.
- **Docs atualizadas:** roteiro do teste externo · onde está · inventário

## 29/12/2026

### Testes que dependem do relógio: busca feita, nenhum outro achado (loop noturno)
- **O que mudou:** nenhum código. Os 65 testes sem rede do CI, fora os mutantes, rodaram com a hora real e com 4 relógios simulados: virada do ano, 29/02 às 23:58, 31/03 às 11:11 e 31/12 à noite.
- **Por quê:** a L170 corrigiu dois testes que falhavam de vez em quando e deixou em aberto se havia outros.
- **Onde:** cópia temporária do repositório, fora do Git. O roteiro do relógio simulado não entrou no projeto.
- **Alcance:** só leitura e testes. Nenhum gate, cálculo ou objeto do workspace mudou.
- **Conferência:** 325 execuções. Só uma verificação falhou, a do lote com versões diferentes em `powerbi_migracao/assessment.py`, e nos 4 relógios simulados: ela compara a hora do arquivo no disco, que é a real, com a hora simulada. Com a hora real, passa. A busca por asserção com número de até 3 dígitos procurado num texto não achou outro caso como o do "37". Os testes de `conexao.py`, `estudio.py` e `exportar_historicos.py`, que têm espera curta, passaram em 6 rodadas cada um, com 6 rodadas ao mesmo tempo.
- **Não verificado:** máquina Windows ou Linux lenta; os mutantes com relógio simulado; os testes que o CI não roda.
- **Docs atualizadas:** inventário

## 28/12/2026

### Dois testes que falhavam de vez em quando no GitHub (L170)
- **O que mudou:** o teste da soma de avisos de CPF inválido procura um valor de 5 dígitos, e não "37". O teste do comando que não responde usa prazo de 2 s, e não 0,4 s.
- **Por quê:** o CI reprovou no Windows em `3561687` e no Linux em `19d753f`, sem mudança de código. No Linux, a página gerada no minuto 37 já trazia "37" na hora de geração, e o mutante saiu vivo. No Windows, o comando demorou a abrir, e o prazo acabou antes do aviso.
- **Onde:** `powerbi_migracao/testes_revisao.py` e `governanca/conexao.py` (só o `testar`).
- **Alcance:** só testes. A barreira de dado pessoal e a conexão não mudaram: a barreira passou em 24 execuções com ordens internas diferentes.
- **Conferência:** com o relógio fixo no minuto 37 e a trava retirada, o teste antigo passava e o novo reprova; nos minutos 29, 37 e 48, o novo acerta com e sem a trava. Com o comando 0,2 s mais lento para abrir, o teste antigo ficava sem o aviso e o novo o recebe. Bateria e mutantes completos sem falha.
- **Não verificado:** a causa no Windows foi reproduzida no Mac, com atraso simulado, e não naquela máquina; a busca por outros testes que dependam do relógio foi feita em 29/12 (entrada acima).
- **Docs atualizadas:** lições (L170) · histórico de erros · inventário

### Textos mais neutros, e inventário só com os apps do projeto
- **O que mudou:** os documentos falam de teste externo ou de outro ambiente, sem descrever onde ele acontece. O inventário lista só os apps deste projeto: antes, trazia o nome de um app de fora.
- **Por quê:** o dono pediu uma revisão de dados sensíveis. O repositório é público.
- **Onde:** `docs/`, `specs/harness/`, `powerbi_migracao/`, `analise_independente/`, `referencias/fabrica_agentica/`, `README.md`, `windows.yml` (só comentário) e `docs/gerar_inventario.py`.
- **Alcance:** texto e a lista de apps do inventário. Nenhum cálculo, gate ou objeto do workspace mudou.
- **Conferência:** os nomes proibidos do mapa local e os nomes de tabelas, colunas, medidas e páginas do material de estudo foram procurados nos arquivos do Git e no histórico: nos dois só há termos genéricos. Não há imagem, PDF, planilha nem arquivo do Power BI no Git, nem no histórico. O nome do app de fora entrou no mapa local, e `apelidos.py verificar` passa a barrar o envio dele.
- **Não verificado:** o histórico do Git, as notas das versões já publicadas e os relatórios das rodadas de análise independente guardam os textos antigos; mudar o histórico pede uma decisão do dono.
- **Docs atualizadas:** README · situação · 09 · onde está · trilha · lições · versões · roteiro do teste · inventário

### Licença MIT
- **O que mudou:** o repositório ganhou o arquivo `LICENSE`, com a licença MIT, e o README, a seção "Licença".
- **Por quê:** o dono pediu. O repositório é público e, sem licença, ninguém tinha permissão clara para usar ou copiar o código.
- **Onde:** `LICENSE` e `README.md`.
- **Alcance:** só texto. Nenhum código, gate ou objeto do workspace mudou.
- **Conferência:** busca por avisos de autoria e licença de terceiros nos arquivos do Git: nenhum código copiado de fora; `validar_docs.py`, `gerados.py checar`, `apelidos.py verificar` e a bateria sem rede sem falha.
- **Não verificado:** a busca é por texto e não acha trecho copiado sem aviso; o GitHub reconhecer a licença, até o envio; revisão jurídica.
- **Docs atualizadas:** README · inventário

### Apresentações com o objetivo e o ganho de cada módulo
- **O que mudou:** a executiva passou de 15 para 24 slides. Depois de cada etapa, um slide novo diz, por módulo, o objetivo, por que existe e o que se ganha; há também um para o Power BI, um para os controles, o ganho medido num piloto e o que cada público leva. A de módulos e comandos passou de 16 para 20 slides, com o que cada módulo evita e traz de ganho, o antes × depois do piloto e os comandos `linhagem` e `mapa`; os números de testes e mutantes foram atualizados.
- **Por quê:** o dono pediu os objetivos, a intenção e o ganho de cada módulo, para vender o uso do framework.
- **Onde:** `docs/apresentacoes/` e as duas apresentações no Claude, atualizadas com os mesmos arquivos.
- **Alcance:** só slides e texto. Nenhum código, gate ou objeto do workspace mudou.
- **Conferência:** a cópia do Git era igual à do Claude antes da mudança (sha256 de cada arquivo); os 44 slides medidos numa prévia local, sem texto cortado nem passando do rodapé; os números do ganho saem de `specs/piloto_credito/ANTES_DEPOIS.md`, e o slide diz que a base é fictícia.
- **Não verificado:** os slides novos dentro do Claude, com a fonte final (a prévia usou outra, com folga na largura); a leitura pela diretoria e pelo cliente; economia de tempo e de dinheiro, que ainda não foi medida e por isso não é prometida.
- **Docs atualizadas:** README · situação · 09 · manual do cliente · apresentações · inventário

### Mapa do modelo do Power BI ligado ao Unity Catalog
- **O que mudou:** comando novo, `migrar.py mapa <apelido>`. Ele grava `mapa.html` (desenho das tabelas e relações, com clique, busca e filtro) e `MAPA.md`. Cada tabela recebe uma situação com o motivo: no Unity Catalog, não achada, não conferida, fora do Databricks, criada no Power BI ou origem não reconhecida. Cada relação é conferida com a chave primária e a relação declaradas no catálogo, e a linhagem vai da base bruta aos visuais. O `linhagem` passa a guardar também as relações declaradas (`fks`). O `mapa` entrou na lista de comandos que a guarda deixa rodar sem pedir o sim, porque não usa rede nem cota.
- **Por quê:** o dono pediu o modelo de entidade e relacionamento do Power BI ligado ao Unity Catalog, com todas as tabelas e quais têm ligação com ele. A informação existia espalhada em `MODELO.md` e `LINHAGEM.md`, sem desenho e sem conferir as relações.
- **Onde:** `powerbi_migracao/mapa.py`, `mapa.css` e `mapa.js` (novos); `migrar.py`, `catalogo_uc.py`; `governanca/guarda.py`, `mutantes.py` e `gerados.yml`; `ci.yml`; skill `/migrar-powerbi`.
- **Alcance:** só acrescenta um comando, sem rede e sem cota. Rodar `tudo` de novo apaga o mapa antigo. Nada mudou no workspace.
- **Conferência:** `mapa.py testar` 35/35; 14 de 14 mutantes do portão `mapa` pegos; nos dois relatórios do projeto, 8 de 8 tabelas achadas no catálogo, só pela API; página vista no navegador, com clique, abas e filtro. As cores saem de `docs/marca/marca.json`, que é a paleta do projeto, e não a marca da empresa. Bateria completa: 71 de 71 testes sem rede e 661 de 661 mutantes.
- **Não verificado:** relação com chave declarada num relatório real (as tabelas dos relatórios do projeto são views, que não guardam chave); relatório de outra empresa com o catálogo dela; o desenho Mermaid no GitHub; a página no Windows.
- **Docs atualizadas:** README · situação · 09 · ONDE_ESTA · README da migração · skill `/migrar-powerbi` · roteiro do teste externo · inventário

### Situação em dia com as apresentações novas, o CI e as duas noites do loop
- **O que mudou:** o README, a situação e o quadro testado × falta testar citam as duas apresentações de 27/12 e a cópia delas. A situação registra que o loop noturno não fez nenhum item em 27/12 e 28/12, com a causa. As datas de última atualização da trilha, do playbook, do framework e do manual do cliente passam a dizer 27/12, o dia em que o texto mudou.
- **Por quê:** o dono pediu para atualizar o que fosse necessário; o texto tinha mudado em 27/12 e as datas não.
- **Onde:** `README.md` e `docs/`.
- **Alcance:** só texto. Nenhum código, gate ou objeto do workspace mudou.
- **Conferência:** 70 de 70 testes sem rede; `validar_docs.py`, `gerados.py checar` e `apelidos.py verificar` sem falha; os slides da apresentação executiva no Git conferidos um a um com os do Claude, iguais. O "Windows, até o CI deste commit" das entradas da v1.18.2 à v1.19.1 está resolvido: o CI passou no Windows nesses commits.
- **Não verificado:** o relatório da noite de 28/12 ficou fora do repositório, porque a checagem dela não terminou; as rotinas de domingo de 27/12 continuam sem rodar.
- **Docs atualizadas:** README · situação · 09 · datas da trilha, do playbook, do framework e do manual do cliente · inventário

## 27/12/2026

### Duas apresentações novas, com cópia no Git
- **O que mudou:** nascem "Do dado bruto à decisão" (15 slides animados, sem código, para quem decide) e "Pós-venda: módulos, conexões e comandos" (16 slides, com o resultado esperado de cada comando). As duas são privadas no Claude, e a cópia dos slides fica em `docs/apresentacoes/`.
- **Por quê:** nenhuma apresentação explicava módulo por módulo, e os slides do Claude não tinham histórico no repositório.
- **Onde:** `docs/apresentacoes/` (novo), manual do cliente e onde está.
- **Alcance:** só texto e desenho. Nenhum código, gate ou objeto do workspace mudou.
- **Conferência:** os 31 slides medidos numa prévia local, sem texto fora da página; o movimento foi visto nela.
- **Não verificado:** os slides dentro do Claude, onde aparecem os ícones; os comandos que gastam cota não foram rodados de novo, e os números deles são os últimos registrados; as apresentações antigas continuam sem cópia.
- **Docs atualizadas:** manual do cliente · onde está · inventário

### Trilha, playbook, specs, guias e apresentações em dia até a v1.19.1
- **O que mudou:** a trilha ganha as fases 38 a 40 (harness; mudar o Power BI por código e a migração que compara tudo; do número à apresentação). O playbook M8 ganha dois passos, mudar um indicador por código e montar a apresentação, e a migração cita recortes e layout. O spec da base bruta vai à versão 2.13, o roteiro do teste externo ganha a apresentação como passo opcional, e os fluxos, o guia da base bruta, o manual do cliente, o manual do estúdio e o fluxograma do README mostram os mesmos caminhos. Três apresentações privadas no Claude (framework, diretor de dados e time técnico) foram à v1.19.1, com as contagens novas; as medições de custo e operação continuam as de 18/12.
- **Por quê:** o dono pediu a documentação em dia; a trilha e o playbook tinham parado em 18 e 19/12.
- **Onde:** `README.md`, `AGENTS.md` (só a data), `docs/`, `specs/aplicar-base-bruta/SPEC.md`, `specs/harness/ROTEIRO_TRABALHO.md` e `paineis_html/MANUAL.md`.
- **Alcance:** só texto e desenho. Nenhum código, gate ou objeto do workspace mudou.
- **Conferência:** 70 de 70 testes sem rede; `validar_docs.py`, `gerados.py checar`, `apelidos.py verificar` e `guarda.py checar` sem falha; os slides mudados foram medidos numa prévia local, e nenhum passa do rodapé.
- **Não verificado:** os comandos novos do roteiro na máquina de destino; os desenhos Mermaid não foram vistos na tela do GitHub.
- **Docs atualizadas:** trilha (fases 38 a 40) · playbook (M8) · framework · skills · guia da base bruta · manual do cliente · fluxos · specs · roteiro · README · inventário

### O slide do relatório migrado diz o período e o filtro que o Power BI tinha salvo
- **O que mudou:** o rodapé de todo slide de um relatório migrado diz o período usado, que não há filtro de tela e qual filtro o Power BI aplica ao abrir; se o filtro é um dado pessoal, sai só o nome do campo. A fonte de cada consulta mostra até três tabelas e o período, e a lista de fontes se divide para caber no slide. A numeração da página não quebra mais em duas linhas. As notas da v1.19.1 estão escritas.
- **Por quê:** com um filtro salvo, o HTML abre num número e o slide mostra o total; quatro dos seis modelos não avisavam. A terceira reavaliação independente aprovou a v1.19.0 sem citar o caso; ele apareceu aqui, ao conferir o relatório dela. A lista de fontes que transbordava já vinha da v1.19.0 e apareceu ao olhar os slides na tela.
- **Onde:** `powerbi_migracao/ponte.py`, `paineis_html/apresentacao.py`, `governanca/mutantes.py`, exemplo de apresentações e `analise_independente/rodada_2026-12-26/`.
- **Conferência:** `ponte.py testar` 31/31; 70 de 70 testes sem rede; 647 de 647 mutantes pegos; quatro modelos (técnica, mista, acompanhamento e alerta) medidos no navegador, 105 slides, nenhum transborda.
- **Não verificado:** relatório real com filtro salvo; os modelos executiva e conquista não foram medidos, mas usam os mesmos slides; Windows, até o CI deste commit.
- **Docs atualizadas:** versões · README · situação · 09 · guia da migração · triagem · inventário

### O relatório migrado vira apresentação, e a fábrica chega aos painéis
- **O que mudou:** `migrar.py apresentar` leva os números de um relatório migrado do Power BI ao gerador de apresentações, sem consulta nova. As tarefas T6.3 e T9.2 do modelo de base bruta citam o painel HTML, o relatório migrado e a apresentação; T8.1, T8.4, T9.1 e T9.2 têm comando que `fabrica.py evidencia` roda. A trava do Copilot lê o subcomando também depois de opções (`migrar.py --perfil p consultar x`) e em comando quebrado em linhas. As notas da v1.19.0 estão escritas.
- **Por quê:** o dono pediu para adiantar as ligações (D-107, que troca a D-106); a segunda reavaliação independente achou a brecha das opções.
- **Onde:** `powerbi_migracao/ponte.py` (novo), `migrar.py`, `paineis_html/apresentacao.py`, `paineis_html/painel_html.py`, `governanca/guarda.py`, `governanca/fabrica.py`, `governanca/mutantes.py`, `specs/aplicar-base-bruta/`, skills `/migrar-powerbi` e `/painel-html`, `analise_independente/rodada_2026-12-26/`.
- **Alcance:** só no relatório migrado, título com número e percentual negativo ou acima de 100% são aceitos (H07 e H09), porque vêm do Power BI. No painel HTML as regras não mudaram. As fichas e as direções de indicador deste projeto não valem para o relatório migrado.
- **Conferência:** `ponte.py testar` 26/26; `guarda.py testar` 130/130; `fabrica.py testar` 57/57; 70 de 70 testes sem rede; 645 de 645 mutantes pegos; os dois relatórios do projeto levados, com dado fictício, até a apresentação conferida, e parte dos slides vista no navegador, o que mostrou dois defeitos já corrigidos (nome com número virava "Detalhe"; cartão repetido).
- **Não verificado:** relatório real, com homologação de verdade; a tela do estúdio, que ainda não oferece este caminho; estes comandos no Copilot; Windows, até o CI deste commit.
- **Docs atualizadas:** versões · README · situação · 09 · onde está · skills · decisões · triagem · inventário

## 26/12/2026

### A trava do Copilot pede o sim em todo comando que gasta cota
- **O que mudou:** `recortes`, `homologar`, `detectar`, `genie.py criar`, `--executar` e `mudar.py desfazer` pedem o sim; as conferências de `mudar.py` e `apresentacao.py` deixam de pedir. `guarda.py checar` reprova comando citado num guia e sem classificação, e `portas.py checar` reprova skill que não manda fechar com a `/fechar-entrega` (faltava em `/mudar-powerbi` e `/aplicar-base-bruta`). As notas da v1.18.2 estão escritas.
- **Por quê:** a reavaliação independente da v1.18.1 mostrou que a trava e as skills tinham se separado: comando novo entrava na skill e ninguém o punha na trava.
- **Onde:** `governanca/guarda.py`, `governanca/portas.py`, `governanca/mutantes.py`, `.agents/skills/` e `analise_independente/rodada_2026-12-26/`.
- **Alcance:** só o Copilot usa a trava; `fabrica.py evidencia` também a consulta, e por isso não roda sozinha os comandos acima.
- **Conferência:** `guarda.py testar` 124/124; `portas.py testar` 23/23; 70 de 70 testes sem rede; 630 de 630 mutantes pegos; os dois relatórios do projeto migrados com dado fictício, sem visual de fora.
- **Não verificado:** estes comandos no Copilot de verdade; Windows, até o CI deste commit. A prova automática das tarefas da fábrica e a ponte da migração para a apresentação ficaram para depois do teste externo.
- **Docs atualizadas:** versões · README · situação · 09 · onde está · skills · triagem · inventário

### Travas da migração e da mudança do Power BI valem também fora da tela
- **O que mudou:** nome de cliente ou de corretor, CEP e endereço não vão mais ao HTML da migração nem passam no H06 do painel; a regra é uma só, em `governanca/padroes_pii.py`. O `mudar.py aplicar` refaz a regressão, recusa a reprovada e o nome de agente, pede `--ciente` quando a comparação foi incompleta e devolve o projeto se a gravação falhar no meio. No lote, relatórios de nome parecido não recebem mais o mesmo apelido. `.PBIP` em maiúsculas abre em todos os caminhos. O HTML avisa quando o original limitava o que cada pessoa vê. Contar CEP malformado continua indo ao HTML: o primeiro envio barrava, e o ensaio em Windows acusou. As notas da v1.18.1 estão escritas.
- **Por quê:** a revisão independente de 26/12 reproduziu os defeitos na v1.18.0. As listas diferentes de dado pessoal já eram conhecidas e tinham sido adiadas como melhoria (L169).
- **Onde:** `governanca/` (`padroes_pii.py`, `aprovador.py` novo, `mutantes.py`), `powerbi_migracao/` (`migrar.py`, `desenho.py`, `mudar.py`, `lote.py`, `leitor.py`, `homologar.py`, `melhorias.py`), `paineis_html/` (`painel_html.py`, `estudio_fontes.py`, `estudio_genie.py`, `estudio_guia.py`, `estudio_powerbi.py`) e `analise_independente/rodada_2026-12-26/`.
- **Alcance:** mais visuais podem ficar fora do HTML; no React e no AI/BI nada mudou. A regra que marca coluna no catálogo (`sugere_dado_pessoal`) e o SQL da conformidade não mudaram.
- **Conferência:** 70 de 70 testes sem rede; `padroes_pii.py testar` 79/79, `mudar.py testar` 121/121, `testes_revisao.py` 52/52, `painel_html.py testar` 82/82; 623 de 623 mutantes pegos; as contraprovas da revisão não reproduzem mais os defeitos; propor, aplicar e desfazer pelo comando devolveram o projeto igual.
- **Não verificado:** arquivo preso pelo Power BI Desktop de verdade (só simulado); relatório real; Windows, até o CI deste commit.
- **Docs atualizadas:** versões · README · situação · 09 · lições (L169) · histórico de erros · framework · onde está · roteiro do teste externo · skill · inventário

### v1.18.0 preparada, antes do teste externo
- **O que mudou:** as notas da v1.18.0 estão escritas, com o que entrou de 23 a 26/12. Ela toma o lugar da v1.17.0 no teste externo.
- **Por quê:** o dono decidiu publicar sem esperar o teste. A v1.17.0 ainda aprova migração que ninguém conferiu e pode levar dado pessoal ao HTML. A v2.0.0 continua esperando o teste.
- **Onde:** `docs/VERSOES.md`, `docs/README.md` e `README.md`.
- **Alcance:** só texto. Nenhum código e nada no workspace mudou.
- **Conferência:** 70 de 70 testes sem rede; os 9 painéis publicados, só pela API, sem erro nem aviso.
- **Não verificado:** as tags dos jobs e o commit do último deploy de cada bundle não foram relidos, porque nenhum bundle mudou desde a v1.17.0. Relatório real, Power BI Desktop, Copilot e máquina de destino continuam sem prova.
- **Docs atualizadas:** versões · README · situação · inventário

### O README mostra a situação de 26/12
- **O que mudou:** a situação e os limites conhecidos do README, que paravam em 23/12 e diziam que o Windows não tinha sido provado.
- **Por quê:** é a primeira página que se lê, e as checagens da documentação não percebem frase velha.
- **Onde:** `README.md`.
- **Conferência:** `validar_docs.py` e `gerados.py checar` sem falha.
- **Não verificado:** nada
- **Docs atualizadas:** README · inventário

### O CI roda também numa máquina Windows, e os erros que ela achou foram corrigidos
- **O que mudou:** o CI ganhou uma etapa em Windows, no PowerShell, que ensaia o roteiro do teste externo: prepara a máquina, roda as checagens do `bootstrap.py conferir` e os testes sem rede do CI, migra um relatório e muda, compara, aplica e desfaz uma mudança no Power BI, com dado fictício. Os erros achados foram corrigidos: caminho com barra invertida, arquivo temporário lido ainda aberto e caminho relativo entre dois discos.
- **Por quê:** o projeto só tinha sido testado no Mac e no Linux. Na primeira rodada, 10 de 70 testes falharam. No trabalho, o `bootstrap.py conferir` teria reprovado 3 das 6 checagens, e um `.pbix` de dentro de um `.zip` não abriria.
- **Onde:** `.github/workflows/windows.yml`, `governanca/testes_sem_rede.py` (novo; lê a lista do `ci.yml`), `powerbi_migracao/leitor.py` e `mudar.py`, `noturno/noturno.py`, `paineis_html/estudio_guia.py` e, em `governanca/`, `portas.py`, `regressao_ensaios.py`, `deriva_deploy.py`, `cenario.py`, `antes_depois.py`, `fabrica.py`, `modulos.py`, `paineis.py` e `tags_obrigatorias.py`.
- **Alcance:** a etapa não usa segredo nem Databricks. O `mutantes.py checar` fica só no Linux. No Windows, o teste da permissão 600 do arquivo de perfil do loop não se aplica, porque lá não existe essa permissão.
- **Conferência:** no GitHub Actions, com Windows e Python 3.12, a primeira rodada passou em 60 de 70, e a segunda, em 70 de 70, com as 6 checagens e os passos do Power BI; o `desfazer` devolveu o projeto igual ao original. No Mac, 70 de 70. O mutante do `.pbix` em arquivo aberto é pego.
- **Não verificado:** Power BI Desktop, relatório e `.pbix` reais no Windows; Copilot no Windows; instalação pelo winget; máquina com os bloqueios da empresa.
- **Docs atualizadas:** lições (L168) · 09 · situação · onde está · roteiro do teste externo · inventário

### Mutantes dos portões rodam em paralelo
- **O que mudou:** `mutantes.py checar` divide os mutantes em lotes de 8 e roda até 6 lotes ao mesmo tempo, cada um na sua cópia do repositório. O julgamento e a ordem da saída são os mesmos.
- **Por quê:** com 594 mutantes em fila, o comando levava quase 9 minutos, e era quase todo o tempo do `checar` do loop.
- **Onde:** `governanca/mutantes.py`.
- **Alcance:** o número de cópias depende dos núcleos da máquina (um fica livre). Se o `testar` já falha sem mutante, o portão continua reprovado por inteiro, com uma linha só.
- **Conferência:** no Mac, de 8min49 para 3min05, com a saída das duas versões idêntica nos 594 mutantes; `mutantes.py testar` com 5 casos novos (lote que não perde mutante, ordem, `VIVO` no segundo lote, falha sem mutante e cópia restaurada).
- **Não verificado:** Windows.
- **Docs atualizadas:** inventário

## 25/12/2026

### Dado pessoal renomeado é achado com qualquer escrita na fórmula
- **O que mudou:** a trava do HTML reconhece a coluna que vem de dado pessoal mesmo quando a fórmula a escreve com outras maiúsculas (`lojas[DOC]`) ou sem a tabela na frente (`[Doc]`).
- **Por quê:** achado R6 da segunda reavaliação independente, que aprovou a versão para o teste externo. A forma sem a tabela apareceu ao corrigir.
- **Onde:** `powerbi_migracao/desenho.py`, `powerbi_migracao/testes_revisao.py`, `governanca/mutantes.py` e `analise_independente/rodada_2026-12-25/`.
- **Conferência:** 68 de 68 testes sem rede; `testes_revisao.py` 48/48; mutantes `revisao_*` 38 de 38; os 2 relatórios do projeto com dado fictício, sem nenhum visual barrado.
- **Não verificado:** relatório real, Power BI de verdade e Windows.
- **Docs atualizadas:** segunda reavaliação e triagem da rodada · 09 · inventário

### Contagem de CPF inválido volta a aparecer no HTML da migração
- **O que mudou:** somar uma marca ou quantidade, como `cpf_invalido` ou `qtd_email`, não conta mais como mostrar dado pessoal. Texto e número do tamanho de um documento continuam barrados.
- **Por quê:** a trava fechada mais cedo neste dia ficou larga demais. O ensaio do roteiro do teste externo num clone limpo mostrou um gráfico de avisos de qualidade fora do HTML.
- **Onde:** `powerbi_migracao/desenho.py`, `powerbi_migracao/migrar.py`, `powerbi_migracao/testes_revisao.py` e `governanca/mutantes.py`.
- **Conferência:** no clone, com o relatório do próprio projeto e dado fictício: `tudo`, `ficticio` (25 consultas, 0 fora) e `layout`; `propor`, `regressao` (80 visuais, 0 sem explicação), `aplicar` e `desfazer`, que devolveu os arquivos idênticos. 68 de 68 testes sem rede; `testes_revisao.py` 47/47; mutantes `revisao_*` 36 de 36.
- **Não verificado:** os passos que usam o Databricks (`linhagem`, `consultar`, `recortes`, `homologar`), a instalação no Windows e o Power BI de verdade.
- **Docs atualizadas:** 09 · triagem da rodada · roteiro do teste externo · inventário

### Cinco brechas da reavaliação fechadas na migração do Power BI
- **O que mudou:** linha apagada ou de outra consulta no `CONFERENCIA.csv` impede o `HOMOLOGADO`, e vale o número consultado, não o escrito na planilha; dado pessoal não vai ao HTML por filtro renomeado, valor salvo no filtro, coluna calculada, renome na carga nem código de cliente pequeno; `IFERROR` em volta de `DIVIDE` que esconde outra divisão fica pendente; cartão que perdeu só o número aparece como "olhar"; a tela e o `RECORTES.csv` aceitam `vazio`.
- **Por quê:** o revisor confirmou as correções anteriores e reproduziu 5 brechas novas, que se repetiram aqui.
- **Onde:** `powerbi_migracao/` (`migrar.py`, `desenho.py`, `dax.py`, `conferir_layout.py`, `recortes.py`, `testes_revisao.py`), `paineis_html/estudio_powerbi.py`, `governanca/mutantes.py` e `analise_independente/rodada_2026-12-25/`.
- **Alcance:** coluna calculada a partir de dado pessoal passa a ser barrada no HTML mesmo quando só diz "válido" ou "inválido"; contar pessoas e somar por pessoa continuam indo. No React, só o valor salvo de um filtro de dado pessoal deixa de ir; no AI/BI nada mudou nessa trava.
- **Conferência:** 68 de 68 testes sem rede; `testes_revisao.py` 45/45; mutantes `revisao_*` 34 de 34 e `tela_powerbi` 24 de 24; o script do revisor não reproduz mais nenhuma das 5.
- **Não verificado:** relatório real, Power BI de verdade e Windows. A regra nova do layout só foi testada com imagens desenhadas no teste.
- **Docs atualizadas:** triagem e reavaliação da rodada · 09 · roteiro do teste externo · situação · inventário

### Skills, guarda e chamadas ao CLI ficam prontas para o Windows
- **O que mudou:** as 5 skills avisam que no Windows o comando é `python`; os lembretes da guarda usam o nome certo em cada sistema; as chamadas a programas externos de 13 arquivos leem UTF-8, sem depender da configuração da máquina.
- **Por quê:** resto do achado 8 da revisão independente. No Windows, `python3` pode não existir e a saída com acento pode quebrar a leitura.
- **Onde:** `.agents/skills/` e as cópias geradas, `governanca/guarda.py`, mais 9 scripts de `governanca/`, `governanca/conexao.py`, `paineis_html/estudio_login.py` e 2 de `powerbi_migracao/`.
- **Alcance:** nenhuma trava da guarda mudou, só o texto dos lembretes.
- **Conferência:** 68 de 68 testes sem rede; mutantes `guarda`, `conexao` e `portas` todos pegos.
- **Não verificado:** Windows. Os scripts fora do caminho do Power BI e da fábrica não foram alterados.
- **Docs atualizadas:** roteiro do teste externo · triagem da rodada · situação · inventário

### A migração do Power BI deixa de aprovar o que ninguém conferiu
- **O que mudou:** corrigidos os achados 1 a 7 e parte do 8 da revisão independente. Pelo arquivo, cada valor de cada visual tem ao menos um ponto na planilha, e linha em branco impede o `HOMOLOGADO`; linha repetida e dois horários do mesmo dia reprovam; número abreviado ou mal digitado é recusado com a explicação; a regressão reprova a fórmula trocada sem pedido que deixou de calcular e a linha que some levando número de outra medida; medida que mostra CPF não vai ao HTML, e `recortes.json` sai do pacote; visual em branco não passa no layout; `HASONEVALUE`, `SELECTEDVALUE` e `IFERROR` tratam o vazio como o DAX; `.PBIP` em maiúsculas funciona; a publicação usa um arquivo, e não `$(cat ...)`.
- **Por quê:** outra LLM reproduziu 7 aprovações ou resultados errados. As contraprovas se repetiram aqui.
- **Onde:** `powerbi_migracao/` (com `testes_revisao.py` novo), `paineis_html/estudio_powerbi.py`, `paineis_html/estudio_guia.py`, `governanca/mutantes.py` e `analise_independente/rodada_2026-12-25/`.
- **Alcance:** `IFERROR` em volta de conta que esconde uma divisão agora fica pendente, em vez de sair errado. Planilha já preenchida ganha linhas novas ao rodar `consultar` de novo.
- **Conferência:** 68 de 68 testes sem rede; `testes_revisao.py` 31/31; regressão 31/31; mutantes `revisao_*` 19 de 19, `regressao_powerbi` 22 de 22, `tela_guiada` 12 de 12 e `tela_powerbi` 23 de 23; contraprovas do revisor sem reproduzir.
- **Não verificado:** relatório real, Power BI de verdade e Windows. O `python3` das skills e da guarda e a codificação das chamadas ao CLI continuam como estavam.
- **Docs atualizadas:** lições (L167) · 09 · README da migração · roteiro do teste externo · situação · inventário

### Outra LLM ganha uma orientação para analisar o projeto
- **O que mudou:** novo `analise_independente/ORIENTACAO.md`, com os limites do revisor, a ordem de leitura, 7 perguntas por prioridade, como provar um achado, o formato do relatório e o texto pronto para o dono colar.
- **Por quê:** o dono pediu a análise de uma LLM que roda na máquina dele. Ela trabalha num clone, que não leva o material fora do Git.
- **Onde:** `analise_independente/`, `docs/ONDE_ESTA.md`.
- **Conferência:** os 7 comandos da orientação rodaram num clone limpo, com saída 0; `validar_docs.py` ok.
- **Não verificado:** a orientação seguida por uma LLM de verdade.
- **Docs atualizadas:** onde está · inventário

### A cascata do AI/BI sai na versão 3, como a skill oficial passou a pedir
- **O que mudou:** a cascata que a migração do Power BI gera para o AI/BI usa a versão 3 do widget, e não mais a 1. O portão dos painéis (E03) passa a cobrar a versão 3 em funil, box e cascata. O `paineis.py testar` escreve `FALHA`, e não `ERRO`, no caso que reprova: sem isso os mutantes não o leem.
- **Por quê:** o loop noturno leu a versão 0.2.77 das skills do plugin Databricks, de 24/12, que corrigiu os três tipos. O projeto tinha copiado a versão 1 da 0.2.28, a instalada.
- **Alcance:** nenhum dos 10 painéis do repositório usa esses três tipos. Só muda painel novo, ou refeito pela migração, que tenha cascata.
- **Onde:** `powerbi_migracao/desenho.py`, `governanca/paineis.py`, `powerbi_migracao/testes_formas.py` e `governanca/mutantes.py` (portão novo `paineis_versoes`).
- **Conferência:** `paineis.py testar` 60/60 e `checar` com 0 erros nos 10 painéis; `migrar.py testar` 326/326 e melhorias 37/37; mutantes `paineis_versoes` 3 de 3 e `formas_plano` 4 de 4, com 3 dos 4 novos vivos antes dos casos de teste.
- **Não verificado:** a cascata aberta no AI/BI, na versão 1 ou na 3. A troca segue a documentação da skill; não provamos que a versão 1 quebrava.
- **Docs atualizadas:** 05 · 09 · funcionalidades · inventário

## 24/12/2026

### Os recortes se conferem na tela do estúdio
- **O que mudou:** no passo Conferir, abaixo dos números da tela inicial, a tela mostra "Com outros filtros": cada recorte, o valor do Databricks e o campo para o do Power BI. O botão Comparar grava e compara as duas partes. Um valor recusado diz qual linha é, e nenhuma das duas planilhas é gravada. Leitura nova sem nenhum recorte guarda o que já foi digitado em `RECORTES.anterior.csv`.
- **Por quê:** quem confere pelo arquivo precisava abrir o `RECORTES.csv` numa planilha e voltar à linha de comando.
- **Onde:** `paineis_html/estudio_powerbi.py`, `paineis_html/estudio/tela.html`, `powerbi_migracao/recortes.py` e `governanca/mutantes.py`.
- **Conferência:** `estudio.py testar` 325/325 (6 casos novos); mutantes `tela_powerbi` 22/22 (2 novos) e `recortes` 8/8. No navegador, com relatório fictício: valor inválido recusado sem perder o digitado, recorte errado reprovado com a causa, e a página sem estourar a largura de celular.
- **Não verificado:** um relatório de verdade na tela, e o Windows. Meses e combinações continuam vindo só do comando `migrar.py recortes`; a tela avisa.
- **Docs atualizadas:** quadro 09 · onde está · README da migração · roteiro do teste externo · funcionalidades · inventário

### Correção: as apresentações de exemplo acompanham o motor de desenho novo
- **O que mudou:** as seis apresentações do exemplo fictício foram geradas de novo. No gráfico de barras deitadas com uma série só, o número volta a aparecer mesmo com a barra fina.
- **Por quê:** o CI do commit `367ddf8` reprovou com "exemplo do Git em dia". A mudança do layout mexeu em `powerbi_migracao/motor.js`, que as apresentações também usam, e na hora não rodei o teste delas.
- **Onde:** `paineis_html/exemplos/carteira/apresentacoes/`, `powerbi_migracao/motor.js` e `exemplo/`.
- **Conferência:** `apresentacao.py testar` 50/50; os outros testes sem rede que o CI roda, todos com saída 0 nesta máquina; mutantes dos portões `apresentacao`, `aparencia`, `layout` e `formas` pegos.
- **Não verificado:** nada além do que já estava em aberto na entrada do layout.
- **Docs atualizadas:** inventário

### O roteiro do teste externo cobre período, recortes e layout
- **O que mudou:** a parte 3 manda comparar com os mesmos filtros e o mesmo período (dizia "sem filtro"), inclui os comandos `recortes`, `refazer` e `layout`, e a tabela da parte 5 pergunta por eles.
- **Por quê:** seguido como estava, o teste daria diferença falsa em relatório que abre com período, e deixaria de fora o que falta provar para a `v2.0.0`.
- **Onde:** `specs/harness/ROTEIRO_TRABALHO.md`; em `powerbi_migracao/TESTE_NO_TRABALHO.md`, a ordem das partes 5c e 5d.
- **Conferência:** opções dos comandos conferidas no `migrar.py`; `docs/validar_docs.py` ok.
- **Não verificado:** o roteiro rodado no Windows.
- **Docs atualizadas:** roteiro do teste externo · teste externo da migração · inventário

### O relatório migrado sai com a aparência do original, e o layout passa a ser conferido
- **O que mudou:** o HTML e o React usam fonte, cores, bordas, sombra, fundo, rótulos, legenda e unidade do número que estão no arquivo e no tema do Power BI. O filtro fica no lugar do original, e as imagens e as formas simples aparecem. O comando novo `migrar.py layout <apelido>` confere pelo arquivo (posição, tamanho e o que ficou de fora) e, com `--original`, pela imagem: a foto do Power BI contra a do painel, visual por visual.
- **Por quê:** o dono pediu o layout mais idêntico, com verificação em mais de um jeito.
- **Travas:** o que o arquivo pede e o painel não desenha sai escrito; sem a foto do original, a imagem fica "não conferida"; foto com menus, ou com número de páginas diferente, é recusada; cor por regra não vira cor fixa; fonte e cor do arquivo são limpas antes de entrar na página. O layout não muda o parecer dos números. Página reorganizada por `escopo.yml` não leva as formas do original.
- **Junto:** o eixo de percentual com passo pequeno deixou de repetir o mesmo rótulo.
- **Onde:** `powerbi_migracao/aparencia.py`, `conferir_layout.py` e `testes_layout.py` (novos), `leitor.py`, `desenho.py`, `escopo.py`, `migrar.py`, `motor.js`, `motor.css`, `react_modelo/`, `exemplo/`; skill `migrar-powerbi`; portões `aparencia`, `layout` e `layout_pagina`.
- **Conferência:** `conferir_layout.py` 39/39, com o painel fictício fotografado no Chrome e as cores lidas da foto; `migrar.py testar` 325/325 e melhorias 37/37; `homologar.py testar` 35/35; `mudar.py testar` ok; `estudio.py testar` 319/319; mutantes 6 de 6, 8 de 8 e 1 de 1.
- **Não verificado:** a foto exportada de um Power BI de verdade contra a nossa; o app React compilado e aberto com o layout novo; o Edge e o Windows; relatório lido pelo link, que vem sem as imagens. Os limites da comparação de imagem foram escolhidos com casos fictícios.
- **Docs atualizadas:** README e teste externo da migração · skill migrar-powerbi · ONDE_ESTA · 09 · funcionalidades · inventário

### A homologação do Power BI compara vários recortes, e não só a tela inicial
- **O que mudou:** pelo link, o `homologar` compara também cada opção de cada filtro (até 12 por filtro, as que mais pesam e a menor). O comando novo `migrar.py recortes` consulta o primeiro, o do meio e o último mês com dado e uma combinação de filtros, e o `homologar` compara esses também. O `refazer` já faz tudo. Pelo arquivo, `RECORTES.csv` traz alguns recortes para anotar.
- **Por quê:** o dono pediu mais verificação. Uma medida pode bater no total e errar quando a pessoa escolhe um filtro.
- **Travas:** recorte diferente reprova, mesmo com a tela inicial igual, e o diagnóstico diz que é o filtro; recorte sem número dos dois lados não conta como prova; recorte de outra consulta não vale; o que passou do limite (100 perguntas ao Power BI, 40 consultas no warehouse) ou não foi conferido fica escrito. Filtro com cara de dado pessoal não entra.
- **Junto:** no React e no AI/BI, o último dia do período agora entra inteiro quando a coluna tem hora.
- **Onde:** `powerbi_migracao/recortes.py` e `testes_recortes.py` (novos), `desenho.py`, `dax.py`, `migrar.py`, `homologar.py`; skill `migrar-powerbi`; portões `recortes` e `recortes_parecer`.
- **Conferência:** `recortes.py testar` 24/24; `migrar.py testar` 325/325 e melhorias 37/37; `homologar.py testar` 35/35; `estudio.py testar` 319/319; mutantes 8 de 8 (`recortes`) e 2 de 2 (`recortes_parecer`).
- **Não verificado:** as perguntas feitas a um Power BI de verdade (nos testes, a resposta é simulada); o tempo e a cota num relatório real; anotar os recortes pela tela do estúdio, que ainda não mostra o `RECORTES.csv`.
- **Docs atualizadas:** README da migração · skill migrar-powerbi · ONDE_ESTA · 09 · funcionalidades · inventário

### A migração do Power BI abre e compara no período do original
- **O que mudou:** o período salvo no filtro de datas do original passa a valer no HTML (fixo e escrito na tela), no React e no AI/BI (abre nele e dá para mudar) e na pergunta em DAX da homologação. O `CONFERENCIA.csv` ganhou a coluna `filtros`, que diz como deixar o Power BI antes de ler cada número; o estúdio mostra a mesma coluna.
- **Por quê:** num teste do dono, o original abria com um período escolhido e a réplica somava tudo. A fórmula podia estar certa e a comparação dava diferente. A tela e os roteiros ainda mandavam ler o Power BI sem filtro.
- **Travas:** período relativo a hoje ou de datas soltas fica pendente e não homologa até alguém escrever as datas em `decisoes.yml`; o visual que o original deixa fora do filtro continua fora; filtro de datas escondido também vale; cada página abre no seu período; valor anotado em outro período sai da planilha e fica em `CONFERENCIA.anterior.csv`. A skill proíbe operar o Power BI pela tela.
- **Para quem já migrou:** rode `migrar.py refazer <apelido>`, porque a leitura antiga não guardou o período.
- **Onde:** `powerbi_migracao/` (`leitor.py`, `dax.py`, `desenho.py`, `visoes.py`, `migrar.py`, `homologar.py`, `react_modelo/`, `testes_periodo.py` novo), `paineis_html/estudio_powerbi.py`, `estudio/tela.html`, skill `migrar-powerbi`, portões `periodo` e `periodo_planilha` em `governanca/mutantes.py`.
- **Conferência:** `testes_periodo.py` 21/21, com o total fictício de 400 no período e 560 no todo; `migrar.py testar` 325/325 e melhorias 37/37; `homologar.py testar` 35/35; `estudio.py testar` 319/319; mutantes 8 de 8 (`periodo`) e 1 de 1 (`periodo_planilha`). O HTML fictício foi visto no navegador.
- **Não verificado:** relatório real com período salvo; a pergunta em DAX com datas feita ao Power BI de verdade; o app React e o painel AI/BI abertos; data que o Power BI guarde fora do filtro salvo.
- **Docs atualizadas:** README e teste externo da migração · roteiro do teste externo · skill migrar-powerbi · 09 · funcionalidades · inventário

## 23/12/2026

### O .pbix ou .pbit vira projeto editável, por comando ou pela tela
- **O que mudou:** o `converter.py` tira do arquivo as páginas, as imagens e o modelo e monta um projeto `.pbip`, com o modelo em TMDL. Dali em diante vale o caminho que já existia: propor, comparar, aprovar e desfazer. Na tela, em **Mudar um indicador do Power BI**, a pessoa envia o arquivo e vê o que veio e o que ficou de fora.
- **Por quê:** o dono pediu. Quem não conhece o Power BI não sabe salvar como projeto, e o `mudar.py` só recusava o arquivo.
- **Travas:** o original não é tocado; projeto existente não é sobrescrito; o modelo escrito é lido de volta e, se sair diferente, nada é gravado; regra de acesso ou origem que não sabemos escrever para a conversão; o resto que não couber é listado. Página no formato antigo não aceita troca de nome por código, porque o visual quebraria.
- **Junto:** a regressão passou a comparar também as páginas no formato antigo; o leitor entende formato que começa com aspas, como `"R$" #,0`; o envio pela tela não depende mais de abrir duas vezes o mesmo temporário, o que o Windows recusa.
- **Onde:** `powerbi_migracao/converter.py` e `testes_converter.py` (novos), `leitor.py`, `mudar.py`, `regressao.py`; `paineis_html/estudio_guia.py`, `estudio_powerbi.py`, `estudio.py`, `estudio/tela.html`; portões `converter` e `mudar_antigo` (novos) e `tela_guiada` em `governanca/mutantes.py`.
- **Conferência:** `converter.py testar` 32/32; `mudar.py testar` 108/108 e regressão 27/27; `estudio_guia.py testar` 23/23; `estudio.py testar` e `migrar.py testar` sem falhas; mutantes 16 de 16 (`converter`), 2 de 2 (`mudar_antigo`), 11 de 11 (`tela_guiada`), 36 de 36 (`mudar_powerbi`) e 20 de 20 (`tela_powerbi`). No navegador, com arquivo fictício, do envio à proposta com a comparação. A leitura da base de metadados deu o mesmo resultado pela `pbixray` de verdade.
- **Não verificado:** o projeto convertido aberto no Power BI Desktop; um `.pbix` real com o modelo dentro (o teste usa uma base de metadados fictícia); Windows; as páginas do formato antigo aceitas pelo Desktop dentro do projeto.
- **Docs atualizadas:** MUDAR · skill mudar-powerbi · README · manual do estúdio · ONDE_ESTA · 09 · roteiro do teste externo · inventário

### Sugestão de apresentação passa pela mesma checagem dos slides
- **O que mudou:** com linha repetida no dado, o `sugerir` e as opções da tela guiada não indicam mais nenhum indicador. Param com erro (A06/H16) e dizem qual é a linha. Sugerir e montar usam agora a mesma trava, `sem_erro`.
- **Por quê:** a reavaliação da v1.17.0 mostrou o `sugerir` recomendando como conquista uma alta de 22,3% que era queda de 9,2%. Na tela em uso, o painel já era barrado antes; a função que ela chama, não.
- **Onde:** `paineis_html/apresentacao.py`, `paineis_html/estudio_guia.py`; 3 mutantes novos em `governanca/mutantes.py`.
- **Conferência:** `apresentacao.py testar` 50/50; `estudio_guia.py testar` 19/19; mutantes 23 de 23 (`apresentacao`) e 10 de 10 (`tela_guiada`). As duas contraprovas da reavaliação, sem mudança, agora param na recusa da sugestão; com o dado íntegro, a queda de 9,2% continua aparecendo.
- **Não verificado:** a linha repetida percorrida no navegador e uma base real.
- **Docs atualizadas:** paineis_html · 09 · docs/README · inventário

### Reavaliação independente confirma H16 na geração e acha sugestão indevida na prévia

- **O que mudou.** A análise independente registrou o comportamento da linha duplicada na v1.17.0 e na `main` em `d180ca1`.
- **Por quê.** Confirmar a correção no caso original e verificar os caminhos de escolha do indicador.
- **Onde.** [Reavaliação da v1.17.0](../analise_independente/rodada_2026-12-23/REAVALIACAO_V1.17.0.md).
- **Conferência.** A duplicata aciona H16 e bloqueia geração e conferência nas duas referências. O controle mantém queda de 9,2%. O CLI e o tratador de opções da tela guiada na `main` ainda sugerem alta de 22,3%. As duas contraprovas e a validação da documentação passaram.
- **Não verificado:** percurso da duplicata no navegador, apresentação com base real, PDF impresso e Power BI Desktop.
- **Docs atualizadas.** Análise independente, Situação, quadro testado × falta testar e inventário.

### Tela guiada: qualquer pessoa segue o caminho, com uma explicação em cada decisão
- **O que mudou:** o estúdio começa com seis caminhos em palavras simples. O relatório do Power BI trocou as sete abas por seis passos (entender, decidir, construir, conferir, aprovar e usar), e cada um diz o que é, o que muda, se gasta cota e como voltar. Entraram na tela: aprovar ou recusar melhoria, com uma frase simples para cada tipo; aprovar o relatório; mudar um indicador, com a comparação antes e o desfazer depois; e montar a apresentação. A base nova continua com o agente, e a tela explica como começar.
- **Por quê:** uma pessoa que não é técnica fazia um painel, mas não tinha por onde aprovar melhorias, mudar um indicador ou montar os slides sem usar comandos.
- **Travas:** relatório com número errado não se aprova, e a aprovação deixa de valer se o relatório ou a comparação mudar; indicador só entra no projeto com nome de pessoa e com a comparação refeita na hora; o que não foi comparado nunca aparece como certo.
- **Onde:** `paineis_html/estudio_guia.py` (novo), `estudio_powerbi.py`, `estudio.py`, `estudio/tela.html`; portão `tela_guiada` (novo) e `tela_powerbi` em `governanca/mutantes.py`.
- **Conferência:** `estudio.py testar` sem falhas; mutantes 9 de 9 (`tela_guiada`) e 20 de 20 (`tela_powerbi`); no navegador, com dados fictícios, os seis caminhos, um indicador proposto, aplicado e desfeito, uma melhoria aprovada, os slides montados, e o início no escuro em largura de celular. O percurso achou a lista de indicadores mostrando só a primeira letra de cada nome, já corrigida.
- **Não verificado:** uma pessoa leiga usando a tela; projeto real do Power BI; Windows; o relatório aprovado depois de uma comparação com o Databricks (a tela da aprovação foi vista com um resultado simulado).
- **Docs atualizadas:** manual do estúdio · README · paineis_html · 09 · docs/README · ONDE_ESTA · roteiro do teste externo · inventário

### README novo, com um fluxograma do pedido à entrega
- **O que mudou:** o README passou de 237 para cerca de 160 linhas e começa pelo que a pessoa quer fazer, com a skill e o comando de cada caso. O fluxograma novo mostra os 7 passos e onde quem decide é a pessoa. Os dois desenhos antigos, o caminho do dado e os 7 passos para uma base nova, foram para `docs/12_FLUXOS.md`, sem mudança.
- **Por quê:** o README não citava a mudança do Power BI por código, a regressão, as melhorias aprovadas nem as apresentações.
- **Onde:** `README.md`, `docs/12_FLUXOS.md` (novo).
- **Conferência:** os 3 desenhos vistos no navegador com o Mermaid 11, o novo em fundo claro e escuro; cores de `docs/marca/marca.json`, que ainda não são de uma marca; links conferidos por `validar_docs.py`.
- **Não verificado:** nada. A página foi vista no GitHub depois do envio, com o fluxograma certo.
- **Docs atualizadas:** README · 12 · docs/README · ONDE_ESTA · inventário

### Melhorias do Power BI com aprovação, situação e prova
- **O que mudou:** cada achado do assessment tem id e a lista de itens. `migrar.py melhorias` registra quem aprovou, recusou ou fez cada um, e a releitura da origem diz se o item sumiu. `pedido` transforma em rascunho para o `mudar.py` o que se faz por código: fórmula repetida, formato e descrição de medida. Medida que só lê de outra deixou de contar como fórmula repetida.
- **Por quê:** o assessment já listava as melhorias, mas não havia onde aprovar nem como saber se foram aplicadas.
- **Onde:** `powerbi_migracao/melhorias.py` e `testes_melhorias.py` (novos), `assessment.py`, `catalogo_uc.py`, `migrar.py`, `governanca/mutantes.py`, skill `/migrar-powerbi`.
- **Conferência:** `testes_melhorias.py testar` 37/37; mutantes `melhorias_powerbi` 17 de 17; no projeto fictício, uma fórmula repetida foi aprovada, corrigida pelo `mudar.py` com 0 números mudados na regressão, e fechou sozinha na releitura.
- **Não verificado:** um relatório real; o catálogo de verdade, porque os casos usam um simulado; a skill no Copilot e no Codex. A tela do estúdio ainda não mostra a lista. O nome de quem aprova é um registro, não uma assinatura.
- **Docs atualizadas:** README do powerbi_migracao · skill · ONDE_ESTA · Situação · 09 · gerados · inventário

### v1.17.0 preparada: a versão que vai para o teste externo
- **O que mudou:** as notas da v1.17.0 estão escritas, com a regressão do Power BI, a regra da linha repetida e a classe das diferenças. Ela toma o lugar da v1.16.0 no teste externo.
- **Por quê:** a v1.16.0 ainda tem o defeito da linha repetida e não tem a regressão. O teste precisa de uma versão fixa.
- **Onde:** `docs/VERSOES.md`, `docs/README.md`, `README.md`.
- **Conferência:** `paineis.py api` com 9 painéis, 0 erros e 0 avisos; documentação, gerados, apelidos e loop conferidos sem rede.
- **Não verificado:** as tags de 3 recursos novos de um bundle de fora deste projeto, que o inventário encontrou sem as tags obrigatórias e que não foi gravado aqui; o commit do último deploy de cada bundle, porque nenhum bundle mudou; e tudo o que o teste externo prova.
- **Docs atualizadas:** versões · Situação · README · inventário

### Regressão do Power BI: o que mais mudou quando um indicador muda
- **O que mudou:** `mudar.py regressao <nome>` refaz, com o mesmo dado fictício, os números de todos os relatórios da pasta antes e depois da proposta, e separa o que foi pedido, o que é consequência e o que mudou sem explicação, que reprova. Com duas pastas, compara uma mudança feita no Power BI Desktop. Visual que não deu para calcular aparece no parecer, e nenhum número comparado nunca vira aprovação.
- **Por quê:** o dono quer alterar indicadores pelos arquivos e saber se algo mais mudou. No ensaio, uma medida alterada por um relatório só aparecia no outro relatório da pasta.
- **Onde:** `powerbi_migracao/regressao.py` e `testes_regressao.py` (novos), `mudar.py`, `governanca/mutantes.py`, skill `/mudar-powerbi`, roteiro do teste externo (parte 3B).
- **Conferência:** `mudar.py testar` 108/108 e 27/27; mutantes `regressao_powerbi` 18 de 18; no projeto fictício, sem mudança, 80 visuais iguais; com o ticket médio alterado, só ele e o rótulo dele mudam; com uma medida trocada fora do pedido, reprova.
- **Não verificado:** um projeto real; se os números batem com os que o Power BI calcula; o Windows; a skill com o passo novo no Copilot e no Codex. Página nova por código continua sem existir.
- **Docs atualizadas:** MUDAR · skill · roteiro do teste externo · ONDE_ESTA · Situação · 09 · inventário

### Linha repetida no dado deixa de virar total errado no painel e na apresentação
- **O que mudou:** a regra H16 barra o dataset em que a mesma combinação (mês e forma de pagamento, por exemplo) aparece duas vezes, e diz qual. A chave são as colunas de texto, os eixos e o que a tabela mostra como texto; um dado mais detalhado de propósito declara `chave` no `painel.yml`, sem aceitar o valor medido nela. O painel e os seis modelos de apresentação param antes de desenhar. O `conferir` do painel reprova o HTML já desenhado com repetição, e o da apresentação passou a acusar dado mudado depois da consulta.
- **Por quê:** a revisão independente mostrou uma queda de 9,2% virar conquista de 22,3% com uma linha repetida. O painel tinha o mesmo defeito, com `checar` e `conferir` aprovando.
- **Onde:** `paineis_html/painel_html.py`, `paineis_html/apresentacao.py`, `governanca/mutantes.py`, skill `/painel-html`.
- **Conferência:** `painel_html.py testar` 79/79; `apresentacao.py testar` 48/48; `estudio.py testar` 287/287; mutantes `linha_repetida` 9 de 9 e `apresentacao` 21 de 21; a contraprova da revisão agora termina em recusa, com a queda de 9,2% mantida no controle. Os painéis reais já gravados passam no `checar`: um deles mostrou dois alarmes falsos da primeira versão da regra (a versão da regra de qualidade é número; e o modelo executivo guarda um dataset que não mostra), corrigidos com teste.
- **Não verificado:** o app React, que consulta na hora e não passa pela H16; uma repetição real vinda do warehouse, porque nenhuma consulta foi feita.
- **Docs atualizadas:** README do painel HTML · skill · Situação · 09 · tarefas do harness (T8.3 fechada) · inventário

### Reexecução da contraprova de linha duplicada nas apresentações

- **O que mudou.** A análise independente registrou a reexecução do caso na v1.16.0 e na `main` em `fce2f2c`.
- **Por quê.** Verificar se a última versão publicada corrige o achado.
- **Onde.** [Registro da reexecução](../analise_independente/rodada_2026-12-23/VERIFICACAO.md#reexecução-em-2312).
- **Conferência.** Em ambas as referências, o controle manteve a queda de 9,2%. Uma linha duplicada gerou uma conquista de 22,3%, aprovada pelo `conferir`. Os controles para dados ausentes e índice inválido seguiram rejeitados.
- **Não verificado:** apresentações com dado real e PDF impresso, fora da contraprova.
- **Docs atualizadas.** Rodada de 23/12, Situação, quadro testado × falta testar e inventário.

### Revisão independente confirma correções e reproduz total inflado por duplicidade

- **O que mudou.** A análise independente registra a reavaliação das apresentações na v1.16.0 e o efeito de uma linha duplicada.
- **Por quê.** Verificar os dois achados da rodada anterior e dar ao responsável uma contraprova da inversão do resultado.
- **Onde.** [Rodada de 23/12](../analise_independente/rodada_2026-12-23/README.md) e [contraprovas](../analise_independente/rodada_2026-12-23/VERIFICACAO.md).
- **Conferência.** A07 recusa dado ausente, e a conferência reprova o índice quebrado ou ausente. Uma linha de boleto duplicada transforma queda de 9,2% em alta de 22,3% aceita como conquista. Passaram 46 testes de apresentações, 68 de painel HTML, 108 de edição de Power BI e a validação da documentação.
- **Não verificado:** apresentações com dado real e PDF impresso, fora dos ensaios locais.
- **Docs atualizadas.** Índice da análise independente, Situação, quadro testado × falta testar e inventário.

### Loop noturno de 23/12: fontes triadas, históricos em dia e fechamento certificado
- **O que mudou:** as 17 fontes que mudaram têm veredito e foram aceitas. O `exportar_historicos.py exportar` aceita uma data, que divide em dois um lote acima de 1 MB; os históricos de 08/12 a 22/12 entraram em duas pastas. `v_fechamento_mensal` e `v_fechamento_diferencas` ganharam o selo de certificadas.
- **Por quê:** a rodada de 20/12 parou antes da triagem e as de 21 e 22/12 não rodaram; com 15 dias acumulados, o lote deu 1,2 MB e a trava o reprovou. As duas visões do fechamento eram as 2 pendências da regra EST02 no pos_venda.
- **Onde:** `governanca/exportar_historicos.py`, `historicos/`, `governanca/ontologia.py`, `noturno/`; no workspace, a tag `system.certification_status` das duas visões, por `aplicar_semantica.py --so-tags`.
- **Conferência:** `exportar_historicos.py testar` com 2 casos novos; `conferir` com 658,5 kB, ok; a visão vigente tem as 296 linhas da versão maior da fato, sem chave repetida; saldo e recuperado refeitos da snapshot e dos movimentos dão diferença 0 nos 8 meses; EST02 sem pendência no pos_venda.
- **Não verificado:** a CLI v1.33.0 não foi instalada nem testada (C43); as visões `*_by_principal` das tabelas de sistema não foram consultadas; a OTM01 continua em atenção até a decisão do dono (C44).
- **Docs atualizadas:** README dos históricos · backlog · relatório da noite

### Cada diferença entre o número novo e o antigo ganha uma classe
- **O que mudou:** a homologação do Power BI e o `linhagem_base.py comparar` dizem de quem é cada diferença: defeito nosso, contrato ambíguo ou sem explicação (bloqueiam); defeito na origem, defeito no antigo ou mudança aprovada (só o dono escreve, com motivo e nome). O dono também decidiu (D-105) deixar o leitor do rastro, a avaliação repetida da Genie e a apresentação final para depois da `v2.0.0`; por isso, ligar o rastro no roteiro do teste virou opcional.
- **Por quê:** saber que dois números diferem não diz qual está certo. Sem a classe, uma diferença que ninguém entendeu fica igual a uma já explicada. É a fase 8 do harness.
- **Onde:** `governanca/classes_diferenca.py` (novo), `powerbi_migracao/homologar.py`, `governanca/linhagem_base.py`, `governanca/mutantes.py`, `ci.yml`, `specs/harness/`, a skill `migrar-powerbi`.
- **Conferência:** `classes_diferenca.py testar` 8/8; `migrar.py testar` 325/325; `linhagem_base.py testar` sem falha, com um caso de cada classe; mutantes dos portões `homologacao`, `classes_diferenca` e `comparacao` todos pegos.
- **Não verificado:** a classe não foi vista num relatório de verdade nem numa comparação com dados do warehouse; a sugestão do código é uma hipótese, e quem decide é o dono.
- **Docs atualizadas:** README do powerbi_migracao · TESTE_NO_TRABALHO · skill · onde está · 09 · harness (SPEC, TAREFAS, DECISOES, ROTEIRO)

### v1.16.0 preparada, com a mudança do Power BI no roteiro do teste
- **O que mudou:** o roteiro do teste externo ganhou a parte 3B, que cria por código uma medida igual a outra que já existe e compara as duas no Power BI Desktop. As notas da v1.16.0 estão escritas.
- **Por quê:** a `/mudar-powerbi` nunca foi vista no Power BI Desktop, e o roteiro não a testava. É a última prova que só dá para fazer com o Power BI Desktop.
- **Onde:** `specs/harness/ROTEIRO_TRABALHO.md`, `docs/VERSOES.md`.
- **Conferência:** os comandos da parte 3B rodaram numa cópia do projeto fictício: propor, conferir, aplicar e desfazer, com o projeto igual no fim.
- **Não verificado:** a parte 3B não rodou no Windows, no Power BI Desktop nem no Copilot; a tag e a release dependem do sim do dono.
- **Docs atualizadas:** ROTEIRO_TRABALHO · VERSOES · Situação

### `/mudar-powerbi`: gráficos, tabelas, renomear e mudanças pendentes
- **O que mudou:** a medida agora entra também em gráfico de colunas, barras ou linha, em tabela, ou num visual que já existe. `renomear` troca o nome na medida, nas fórmulas que a usam e em todos os relatórios da pasta, e se recusa quando o nome está onde o código não mexe. Projeto com mudança pendente no Power BI é barrado (M18). As regras vão até M23.
- **Por quê:** pedido do dono: mexer no Power BI só por código. A Microsoft avisa que o Power BI descarta a fórmula editada por fora quando aplica mudanças pendentes, e a primeira versão não via isso.
- **Onde:** `powerbi_migracao/mudar.py`, `testes_mudar.py`, `MUDAR.md`, `exemplo_mudanca/`, a skill `mudar-powerbi` e `governanca/mutantes.py`.
- **Conferência:** `mudar.py testar` 108/108; 36 de 36 mutantes pegos; o projeto fictício com gráficos, tabela, medida incluída e medida renomeada passou nos esquemas oficiais da Microsoft (109 arquivos); renomear e voltar devolve o projeto igual, byte a byte.
- **Não verificado:** nada foi aberto no Power BI Desktop, então nem o valor nem a aparência dos visuais foram vistos; a skill não rodou no Copilot nem no Codex; publicar não existe.
- **Docs atualizadas:** MUDAR · skill · AGENTS · onde está · 09 · 11 · Situação

## 22/12/2026

### Mudar o Power BI por código: skill `/mudar-powerbi`
- **O que mudou:** a partir de um pedido em YAML, `mudar.py` cria ou altera uma medida e põe o cartão na página de um projeto `.pbip`. Ele escreve uma proposta à parte, com a diferença e o impacto; só leva ao projeto com o nome de quem aprovou, e desfaz. São 17 regras (M01 a M17), entre elas uma que relê o projeto e recusa qualquer mudança além do pedido.
- **Por quê:** pedido do dono: acrescentar indicadores ao Power BI por código, com a mudança governada. O projeto só migrava relatórios ou gerava um do zero.
- **Onde:** `powerbi_migracao/mudar.py`, `testes_mudar.py`, `MUDAR.md`, `exemplo_mudanca/`, a skill `mudar-powerbi`, o CI e `governanca/mutantes.py`.
- **Conferência:** `mudar.py testar` 80/80; 21 de 21 mutantes pegos; as medidas do projeto Power BI de dados sintéticos passam sem erro falso; o projeto mudado passou nos esquemas oficiais da Microsoft (105 arquivos).
- **Não verificado:** o projeto mudado não foi aberto no Power BI Desktop, então nem o valor da medida nem a aparência do cartão foram vistos; a skill não rodou no Copilot nem no Codex; a publicação não existe.
- **Docs atualizadas:** MUDAR · README da migração · AGENTS · instruções do Copilot · onde está · 09 · 11 · Situação · gerados · ANALISE_2

### Cartões do painel dizem quando falta dado
- **O que mudou:** com valor nulo, o cartão mostra "Incompleto" e o motivo; na soma por período e categoria, a linha que não veio vira aviso; a comparação que some é explicada. A mesma conta vale no HTML, no app React e no cartão do Teams, e o `conferir` reprova o HTML sem o aviso.
- **Por quê:** o cartão que soma ficava menor sem avisar quando faltava uma linha, o HTML parava com erro no valor nulo, e o app React somava o nulo como zero.
- **Onde:** `paineis_html/painel_html.py`, `estudio_teams.py`, `estudio.py`, `appkit_modelo/` e `governanca/mutantes.py`; o exemplo foi gerado de novo.
- **Conferência:** 17 casos novos falhavam antes e passam depois: `painel_html.py testar` 68/68 e `estudio.py testar` 287/287, com um caso novo do Teams. Os 10 mutantes novos foram pegos. O React foi comparado com o Python no Node, caso a caso. O aviso foi visto no navegador.
- **Não verificado:** com dado real; o app React compilado e o implantado, que continua na versão anterior. Categoria ou mês que falta por inteiro não é percebido, porque nada no dado diz que deveria existir.
- **Docs atualizadas:** README dos painéis · 09 · 11

### Análise: o que o copilot-collection acrescenta ao Power BI
- **O que mudou:** a [segunda análise](../referencias/fabrica_agentica/ANALISE_2.md) ganhou a seção 9, com a parte de Power BI desse repositório e um plano em cinco etapas para mudar o Power BI por código, com controle. Nada foi instalado, executado nem copiado, e nenhuma recomendação foi implementada.
- **Por quê:** pedido do dono.
- **Conferência:** lidos a skill de engenharia reversa, as referências, partes de três scripts e as instruções de DAX e TMDL no commit `87a023e`; duas afirmações foram conferidas na documentação da Microsoft e não procedem.
- **Não verificado:** os scripts dele não foram executados; se a publicação pela API do Fabric pede capacidade no workspace.
- **Docs atualizadas:** ANALISE_2

### Apresentações: total parcial não vira total, e o índice entra na conferência
- **O que mudou:**
  - **total:** se falta o valor de um item, nulo ou linha que não veio, o total do período não é calculado; os slides, os cartões e os gráficos dizem o que falta;
  - **A07:** conquista e alerta são recusados quando a falta está no último período ou no anterior; um buraco mais antigo aparece vazio no gráfico, com aviso;
  - **índice:** o `conferir` reprova o `index.html` ausente ou diferente do que o gerador faz.
- **Por quê:** a revisão da v1.14.1 mostrou uma queda de 9,2% virar 40,7% só porque faltava o boleto do mês. O conserto cobre também o que ela não testou: linha ausente, período anterior incompleto, cartão e gráfico.
- **Onde:** `paineis_html/apresentacao.py`, `governanca/mutantes.py` e a skill `painel-html`.
- **Conferência:** antes do conserto, 16 casos novos falhavam; depois, `apresentacao.py testar` 46/46 e 20 de 20 mutantes, 11 deles novos. A contraprova da revisão agora para na recusa A07. O exemplo do Git não mudou, e segue em 9,2%. Slides com dado faltando vistos no navegador.
- **Não verificado:** com dado real; o PDF impresso. Item que deixou de existir conta como ausente até a consulta trazer 0. O painel HTML de origem não foi mudado: com valor nulo num cartão que soma, ele para com erro; com a linha ausente, o cartão soma o que veio, sem aviso.
- **Docs atualizadas:** README dos painéis · skill `painel-html` · 09 · 11 · Situação · versões (v1.15.1)

### Modelo de esteira para o Azure DevOps, até a produção
- **O que mudou:**
  - **esteira:** conferência, dev, homologação e produção; produção só com tag `v*` saída do `main` e aprovação no portal;
  - **login:** uma conexão de serviço por ambiente, sem token nem senha. O login direto do pipeline foi descartado no Azure, porque a identidade dele não distingue ramo nem ambiente;
  - **bundle modelo:** três ambientes, sem endereço fixo, rodando como service principal, com um job de conferência depois do deploy;
  - **travas:** `conferir.py`, com as regras D01 a D11, roda no primeiro estágio;
  - **roteiro do teste externo:** uma pergunta a mais, sobre ambientes e quem aprova.
- **Por quê:** o dono pediu a esteira no Azure DevOps, e o projeto só tinha CI no GitHub e o ambiente `dev`.
- **Onde:** `devops/azure_devops/`, o CI e `specs/harness/ROTEIRO_TRABALHO.md`.
- **Conferência:** `conferir.py testar` 27/27, com 21 travas tiradas uma a uma; `databricks bundle validate --strict` do modelo ok em dev, hml e prd, sem deploy (em hml e prd, com o executor trocado pelo usuário que validou, como na esteira, onde os dois são a mesma identidade).
- **Não verificado:** nada rodou num Azure DevOps: conexão, aprovação, controle de ramo com tag, deploy, job e volta à versão anterior.
- **Docs atualizadas:** README · Situação · onde está · 09 · 11 · roteiro do teste externo · versões (v1.15.0)

### Revisão independente das apresentações HTML na v1.14.1

- **O que mudou.** A análise independente registrou dois achados reproduzíveis: soma parcial exibida como total do mês e aprovação de índice quebrado ou ausente.
- **Por quê.** Dar ao responsável casos com controle, resultado observado e critério para decidir sobre uma correção.
- **Onde.** [Rodada de 22/12](../analise_independente/rodada_2026-12-22/README.md) e [contraprovas](../analise_independente/rodada_2026-12-22/VERIFICACAO.md).
- **Conferência.** No exemplo fictício, a ausência do valor de boleto mudou a queda anunciada de 9,2% para 40,7%, com conferência aprovada. A conferência também aceitou o índice com link quebrado e depois ausente. A suíte de apresentações passou 28/28 e a documentação foi validada.
- **Não verificado:** apresentações com dado real e PDF impresso, fora do ensaio local.
- **Docs atualizadas.** Índice da análise independente, Situação, quadro testado × falta testar e inventário.

### Dois defeitos do aceite corrigidos: prova de outro comando e contagem impossível
- **O que mudou:**
  - **fábrica:** a prova guarda os comandos que a verificação pedia. Se eles mudam, a tarefa [x] bloqueia até rodar a prova nova; mudar só o texto não derruba;
  - **E9:** contagem fora de `0 ≤ reprovadas ≤ avaliadas`, ou que não é número inteiro, não mede qualidade e reprova o `checar`, mesmo com exceção do dono.
- **Por quê:** a revisão de 20/12 marcou os dois como prioridade alta. As notas da v1.13.0 e da v1.14.0 não os citaram, e o conserto veio depois delas.
- **Onde:** `governanca/fabrica.py`, `governanca/antes_depois.py` e `governanca/mutantes.py`.
- **Conferência:** antes do conserto, 6 casos novos falhavam na fábrica e 8 no E9; depois, `fabrica.py testar` 54/54, `antes_depois.py testar` 37/37, `integracao.py testar` 15/15, `regressao_ensaios.py rodar` 15/15 e 7 mutantes novos, todos pegos. As contraprovas da revisão pararam de passar. As quatro pastas de `fabrica.py status --todas` seguem com o mesmo estado.
- **Não verificado:** em base real. A prova não percebe quando muda só o código do script chamado pelo comando; o commit gravado nela permite conferir.
- **Docs atualizadas:** framework (P49, P54) · 09 · Situação · versões (v1.14.1)

### v1.14.0: as apresentações
- **O que mudou:** as notas da v1.14.0, com os seis modelos de apresentação e as limitações.
- **Por quê:** o dono autorizou o envio e a versão, para as apresentações chegarem ao trabalho.
- **Onde:** `docs/VERSOES.md` e a Situação.
- **Conferência:** `noturno.py checar`, `validar_docs.py`, `apelidos.py verificar` e `apresentacao.py testar` sem falha.
- **Não verificado:** as apresentações com dado real e o PDF impresso.
- **Docs atualizadas:** versões · Situação

### Apresentações com os números do painel, em seis modelos
- **O que mudou:**
  - **modelos:** `apresentacao.py` gera as versões executiva, mista, técnica, conquista, alerta e acompanhamento, do mesmo `dados.json` do painel;
  - **indicador:** o `sugerir` marca os fora do padrão, indica um para defender e um para alertar, e pergunta qual a pessoa quer;
  - **travas:** recusa exaltar o que piorou, meta não batida ou sem fonte e número na fala; o eixo que não começa em zero é avisado no slide.
- **Por quê:** o dono pediu apresentações por público e uma para defender ou alertar sobre um indicador. O motor de gráficos do projeto bastou; nenhuma biblioteca nova.
- **Onde:** `paineis_html/apresentacao.py`, o exemplo em `paineis_html/exemplos/carteira/apresentacoes/`, `governanca/mutantes.py`, o CI e a skill `painel-html`.
- **Conferência:** `apresentacao.py testar` 28/28; 9 mutantes novos, todos pegos; os slides de quatro modelos vistos no navegador.
- **Não verificado:** com dado real; o PDF impresso; não há botão no estúdio nem saída em `.pptx`.
- **Docs atualizadas:** README dos painéis · skill `painel-html` · onde está · gerados · 09 · Situação

### v1.13.0: a versão para o teste externo
- **O que mudou:** as notas da v1.13.0, com o que entrou desde 19/12 e as limitações.
- **Por quê:** o dono pediu uma versão fechada para o teste final em outro ambiente.
- **Onde:** `docs/VERSOES.md` e a Situação.
- **Conferência:** `noturno.py checar`, `validar_docs.py` e `apelidos.py verificar` sem falha; `paineis.py api` com 0 erros e 0 avisos.
- **Não verificado:** o commit do último deploy de cada bundle; o teste externo, que ainda vai acontecer.
- **Docs atualizadas:** versões · Situação

## 20/12/2026

### Loop noturno de 20/12: rotinas de domingo e o `checar` sem painel local
- **O que mudou:**
  - **conserto:** `paineis.py checar` ignora `specs/.local/`, que fica fora do Git;
  - **medições:** modelo de dados (206 entidades), sustentação e avaliação da Genie refeitos;
  - **backlog:** 22 lacunas novas, a maioria de fontes que mudaram.
- **Por quê:** é a rotina de domingo. Os painéis locais da migração do Power BI reprovavam o `checar` e barravam o push do loop.
- **Onde:** `governanca/paineis.py`, `governanca/modelo_dados.json`, `docs/modelo_dados/`, `governanca/genie/avaliacao.json`, `sustentacao/conferencia.json` e `noturno/`.
- **Conferência:** `paineis.py testar` 59/59, com 1 caso novo; `noturno.py checar` sem falha; sustentação 13 de 13; Genie 29/30; `modelo_dados.py conferir` só com as 2 falhas já conhecidas.
- **Não verificado:** as 16 fontes que mudaram não foram lidas, porque a rodada parou por limite de uso; a resposta da Genie que errou não foi repetida.
- **Docs atualizadas:** relatório da noite ([2026-12-20](../noturno/noites/2026-12-20.md)) · modelo de dados · backlog

### Reavaliação independente do aceite após a v1.12.0

- **O que mudou e por quê.** A revisão de `58e496e` confere o fluxo de adoção em outro ambiente e repete as contraprovas da fábrica e do E9.
- **Onde.** [rodada de 20/12](../analise_independente/rodada_2026-12-20/README.md) e [verificações reproduzíveis](../analise_independente/rodada_2026-12-20/VERIFICACAO.md).
- **Conferência.** A fábrica passou 46 casos, o E9 28, a integração 15 e a migração do Power BI 320. O manifesto manteve 15 arquivos e 124 desfechos esperados. As correções de 14/12 passaram. As novas contraprovas observaram PASS antigo associado à tarefa após mudança do comando e duas reprovações aceitas para uma linha avaliada. Inventário regenerado.
- **Não verificado:** o primeiro piloto em base real, a paridade com Power BI real e os dois controles após correção.
- **Docs atualizadas.** Índice de análises, Situação, P49 e P54, quadro testado × falta testar e inventário.

### Cinco formas novas de gráfico, nos dois geradores de painel
- **O que mudou:**
  - **formas:** cartão com tendência e meta, cascata, mapa de calor, barra com meta e gráficos pequenos lado a lado, no HTML e no React, com um desenho só (`motor.js`);
  - **Power BI:** a cascata sai como cascata, e não mais como colunas; o KPI com tendência vira cartão com minigráfico; o medidor ganha a barra com o traço da meta;
  - **AI/BI:** a cascata e o mapa de calor usam o gráfico próprio; as outras três viram linha ou colunas, com aviso;
  - **travas:** a cascata recusa indicador que não se soma (H05), e a forma sem o campo que pede é recusada (H15).
- **Por quê:** o dono pediu mais opções de representar a informação. Nenhuma biblioteca nova foi instalada.
- **Onde:** `powerbi_migracao/` (`motor.js`, `motor.css`, `desenho.py`, `escopo.py`, `testes_formas.py`), `paineis_html/` (`painel_html.py`, `estudio.py`, `estudio_teams.py`, `estudio/tela.html`, `appkit_modelo/Forma.tsx`) e `governanca/mutantes.py`.
- **Conferência:** `migrar.py testar` 320/320; `painel_html.py testar` 50/50; `estudio.py testar` 286/286; 12 mutantes novos, todos pegos; o app React passou na conferência de tipos; as cinco formas abertas no navegador com dado fictício, no claro e no escuro.
- **Não verificado:** as formas no AI/BI publicado no Databricks; o app React rodando; a escolha das formas clicada na tela do estúdio.
- **Docs atualizadas:** README da migração e do painel · manual do estúdio · skill `painel-html` · 09 · Situação

## 19/12/2026

### Login do Power BI: a tela não fica mais presa quando o navegador não abre
- **O que mudou:** no estúdio, enquanto espera o login, a tela mostra o link **Abrir o login da Microsoft** e o botão **Cancelar**.
- **Por quê:** o dono relatou, em uso, o botão desabilitado e nenhuma página de login. O botão esperava até 3 minutos, e o endereço só aparecia no terminal.
- **Onde:** `powerbi_migracao/leitor.py`, `governanca/conexao.py`, `paineis_html/estudio_powerbi.py`, `paineis_html/estudio/tela.html` e `paineis_html/MANUAL.md`.
- **Conferência:** `estudio.py testar` 286/286, com 2 casos novos: navegador que não abre e cancelamento; `migrar.py testar` 304/304;
  na tela, com o navegador impedido de abrir, o link apareceu em 1 s, e o Cancelar soltou o botão.
- **Não verificado:** por que o navegador não abriu na máquina do dono; o login com uma conta real.
- **Docs atualizadas:** manual do estúdio

### Roteiro do teste externo, e dois consertos que ele pediu (L166)
- **O que mudou:**
  - **roteiro** de uma ida só, numa máquina com Windows: o que perguntar antes, a instalação, as provas e as travas do Copilot no VS Code, o Power BI com números de verdade,
    uma base real até o plano e o que trazer de volta. Nada é criado no Databricks;
  - **fim de linha:** `.gitattributes` mantém o mesmo em toda máquina. Sem ele, o clone do Windows reprovava a conferência das skills;
  - **perfil e warehouse:** `POS_VENDA_PERFIL` e `POS_VENDA_WAREHOUSE` apontam os scripts de análise para outro workspace. Sem elas, nada muda. Com outro perfil e sem o
    warehouse, a consulta é recusada.
- **Por quê:** é a etapa 4 da versão madura. Ao conferir cada comando do roteiro, dois não funcionariam fora da máquina do autor.
- **Onde:** `specs/harness/ROTEIRO_TRABALHO.md` (novo), `.gitattributes` (novo), `governanca/sql_util.py`, `governanca/linhagem_base.py`, `bootstrap.py`,
  `powerbi_migracao/TESTE_NO_TRABALHO.md` e `specs/aplicar-base-bruta/PASSO_A_PASSO.md`.
- **Conferência:** num clone com o fim de linha do Windows, as 6 conferências do `bootstrap.py` reprovavam em 2 e passam nas 6 com o conserto; `sql_util.py testar`, com 3 casos novos;
  `linhagem_base.py testar` sem falha.
- **Não verificado:** o roteiro num Windows de verdade (a simulação foi no macOS, só do fim de linha); as variáveis num outro workspace; o `genie.py` e os scripts que publicam, que
  continuam com o perfil fixo.
- **Docs atualizadas:** lições (L166) · framework (contagem) · passo a passo · guia do Power BI · 09 · Situação · ONDE_ESTA · tarefas do harness

### Power BI com modelo de verdade: muitos para muitos, junção do Power Query e mês por extenso (L165)
- **O que mudou:** a tradução passou a fazer o que antes virava pendência:
  - **relação muitos para muitos:** o filtro do cadastro vira uma lista de códigos, cada um uma vez, e o fato não soma dobrado. Com o filtro em "Todos", quem não tem
    cadastro continua no total. `ALL(fato)` não limpa mais o filtro desse cadastro, como no Power BI;
  - **junção do Power Query que só filtra** (`Table.NestedJoin` interno com a coluna removida depois): vira um `EXISTS`, com os filtros da outra consulta. As outras junções continuam pendentes;
  - **mês por extenso no `FORMAT`** (`MMM`, `MMMM`): sai no idioma do modelo, "dez/25". Sem idioma lido, fica pendente;
  - **chave de texto ligada a chave de número:** compara como texto, e um código "N/A" não para a consulta;
  - **seletor que troca o campo do gráfico** (parâmetro de campo): não é migrado. Sai como "trocado", com as opções do original, e o visual que dependia dele avisa que o campo ficou fixo.
  O dado fictício respeita as junções, os tipos trocados e os códigos que as fórmulas citam.
- **Por quê:** os modelos de teste só tinham relação de um para muitos e carga simples. Num modelo com as outras formas, quase nenhum cartão ou gráfico era convertido.
- **Onde:** `powerbi_migracao/dax.py`, `leitor.py`, `desenho.py`, `ficticio.py`, `prova.py`, `testes_relacoes.py` (novo), `testes.py` e `governanca/mutantes.py`.
- **Conferência:** `migrar.py testar` 304/304, com 33 casos novos, todos fictícios: as contas são refeitas à parte, em Python, e comparadas com o SQL rodando no DuckDB; 16 mutantes novos, todos pegos. O primeiro envio (`6774c71`) reprovou
  no CI: a etapa dos mutantes não tinha o DuckDB, e 10 saíram como vivos. Agora ela instala o DuckDB, e avalia também os 6 de `dados_ficticios`, que só davam aviso; numa máquina sem ele, os portões dizem "não avaliado".
- **Não verificado:** o SQL novo no Databricks (só no DuckDB, para não gastar cota); os números contra um Power BI de verdade; como o Power BI trata chave vazia dos dois lados em muitos para muitos (aqui, não liga).
- **Docs atualizadas:** lições (L165) · framework (contagem) · README do módulo · 09 · Situação

### Power BI com grupos e bookmarks: cada visual no lugar certo, e nada some calado (L164)
- **O que mudou:** a posição do visual soma a dos grupos em que ele está. O que está num grupo escondido não aparece mais por cima do resto. O que só um
  botão (bookmark) mostra ganha uma página própria, como "Vendas · Por produto", só quando traz algo novo, sem repetir consulta nem inflar a contagem. O visual
  que perde cor por regra ou limite de eixo sai como "trocado", com o nome do que falta, e não mais como "igual". O rótulo de referência do cartão é migrado para
  o HTML e o React; no AI/BI, uma nota diz que ele ficou de fora. No HTML, página com filtro de data antes dos outros não falha mais.
- **Por quê:** os nossos casos de teste eram simples demais. A consulta do HTML apontava para o filtro errado quando havia um de data antes. Um relatório com grupos sairia desmontado, com a ferramenta dizendo que estava igual.
- **Onde:** `powerbi_migracao/visoes.py` (novo), `leitor.py`, `desenho.py`, `dax.py`, `motor.js`, `assessment.py`, `pedido.py`, `migrar.py`, `testes.py` e `governanca/mutantes.py`.
- **Conferência:** `migrar.py testar` 271/271, com 16 casos novos de grupos, bookmarks, cartões e filtros, todos fictícios; 11 mutantes novos, todos pegos. O
  assessment e a baseline continuam contando só o que existe no Power BI.
- **Não verificado:** as páginas criadas e o rótulo do cartão no AI/BI e no React (no HTML, vistos no navegador com dados inventados); grupos num relatório real do formato antigo. Filtro guardado em bookmark não é
  aplicado: sai um aviso.
- **Docs atualizadas:** lições (L164) · framework (contagem) · README do módulo · 09 · Situação

### Power BI sem o modelo: a ferramenta diz o que pedir, e o que a migração não leva
- **O que mudou:** quando o relatório está ligado a um modelo publicado, o `lote` e o `tudo` gravam o `O_QUE_PEDIR.md`: o modelo e o workspace, as formas de
  pedir, os indicadores e as colunas usados, e o comando para quando ele chegar. Relatórios do mesmo modelo viram um pedido só. Se o modelo que chega
  não tem um campo que o relatório usa, sai um aviso. A leitura passou a ver os campos da formatação (rótulo de referência do cartão, cor por
  regra, limite de eixo), e o `FIDELIDADE.md` diz quais não são migrados.
- **Por quê:** etapa 3 do plano da versão madura. O lote só dizia "não migrado", e a pessoa não sabia o que pedir. Os campos da formatação sumiam da
  migração sem aviso.
- **Onde:** `powerbi_migracao/pedido.py` (novo), `leitor.py`, `lote.py`, `migrar.py`, `testes.py`, `governanca/mutantes.py`, a skill `/migrar-powerbi` e as cópias.
- **Conferência:** `migrar.py testar` 256/256 (14 casos novos, com relatórios fictícios), `estudio.py testar` 286/286 e 7 mutantes novos, todos pegos. Da conexão só
  saem o modelo e o workspace: um caso confere que usuário e senha não vão para a lista.
- **Não verificado:** um relatório migrado de ponta a ponta depois de o modelo chegar; a situação "falta o modelo" vista na tela do estúdio. Campo
  usado só em bookmark fica fora da lista, e o documento diz isso.
- **Docs atualizadas:** README e guia de teste do módulo · 09 · Situação · ONDE_ESTA · tarefas do harness (T3.3 e T5.2 fechadas)

### Travas do harness: a guarda no Copilot, "feito" só com prova e os módulos testados em cadeia (L163)
- **O que mudou:** no Copilot, editar arquivo gerado é negado, e commit, push, deploy e consulta pedem o sim da pessoa. Quando um comando falha, ele é lembrado
  do histórico; quando mudou arquivo, fecha com o Outcome Brief. O `fabrica.py evidencia` roda a verificação da tarefa e grava `PASS`, `FAIL` ou
  `UNPROVEN`. O `integracao.py` leva uma base fictícia por todos os módulos, da linhagem ao fechamento. O inventário não perde mais a parte do
  workspace quando falta acesso, e não lista mais o que está em `.local`, fora do Git.
- **Por quê:** etapa 2 do plano da versão madura (fases 3 e 5 do harness). As regras estavam escritas, mas nada impedia o agente de ignorá-las.
- **Onde:** `governanca/guarda.py`, `governanca/integracao.py` e `.github/hooks/harness.json` (novos), `governanca/fabrica.py`, `mutantes.py`, `gerados.yml`,
  `docs/gerar_inventario.py`, a skill `/aplicar-base-bruta` e as cópias, o CI e `specs/harness/`.
- **Conferência:** `guarda.py testar` 111/111, `integracao.py testar` 15/15, `gerar_inventario.py testar` 4/4; os mutantes da guarda (17), da fábrica (15),
  da cadeia (6) e do inventário (2), todos pegos. No Copilot CLI, em clones descartáveis, a guarda barrou o commit nas 10 rodadas; nas 6 de
  mudar arquivo gerado, barrou 2, e nas outras 4 o agente leu a regra e desistiu antes;
  lembrete do histórico em 3 de 3 e fechamento em 2 de 2. As primeiras rodadas acharam desvios e falsos alarmes, corrigidos (L163). Numa delas, o agente leu
  metadados do workspace com o perfil do dono: só leitura, sem warehouse.
- **Não verificado:** o Copilot no VS Code e no Windows; se a empresa permite hooks (D-102); um modelo Claude no Copilot; a prova por comando numa base real. A
  guarda lê o texto do comando, não o que um script faz por dentro, e só vale no Copilot.
- **Docs atualizadas:** lições (L163) · framework (contagem) · 09 · 11 · Situação · ONDE_ESTA · GERADOS · spec do harness

### `AGENTS.md` que os agentes conseguem ler, e a skill da base que começa pela fábrica (L162)
- **O que mudou:** o `AGENTS.md` caiu de 42.863 para cerca de 14.500 bytes, com a segurança no começo. A tabela de perguntas foi para `docs/ONDE_ESTA.md`, e a
  de arquivos gerados, para `governanca/gerados.yml`, que o `gerados.py` confere. A skill `/aplicar-base-bruta` roda a fábrica antes de perguntar.
- **Por quê:** o Copilot recusava ler o arquivo, por ser grande, e errou a prova 3. É a fase 2 do harness, com a prova no VS Code para depois (D-104).
- **Onde:** `AGENTS.md`, `docs/ONDE_ESTA.md`, `docs/GERADOS.md`, `governanca/gerados.yml`, `gerados.py`, `portas.py`, `mutantes.py`, a skill e as
  cópias, `.github/copilot-instructions.md`, o CI e `specs/harness/`.
- **Conferência:** as 50 linhas da tabela antiga estão na nova, com 4 que ela esquecia e a do próprio `GERADOS.md`; `gerados.py testar` 11/11; `portas.py testar` 22/22; 7 mutantes novos,
  todos pegos. No Copilot CLI, a prova 3 passou 3 de 3, com 26 mil tokens em vez de 43,6 mil. A prova 1 falhou na primeira tentativa e passou 3 de 3
  depois do conserto da skill.
- **Não verificado:** o Copilot no VS Code e o Codex; um modelo Claude no Copilot; a prova 2, que passa com ressalva e rodou 1 vez; o SPEC, o guia 06 e o
  `TAREFAS.md` do piloto continuam grandes demais para o Copilot ler inteiros, e ele os lê por busca.
- **Docs atualizadas:** lições (L162) · framework (contagem) · 09 · Situação · roteiro da prova · spec do harness

### Power BI entregue em .zip e o `bootstrap.py`, que prepara a máquina
- **O que mudou:** o lote, o `tudo` e o estúdio leem relatório do Power BI dentro de `.zip`, solto na pasta ou apontado direto, até um zip dentro de
  outro. O zip com senha, corrompido, que grava fora da pasta ou que não cabe no disco é recusado, com o motivo. O `bootstrap.py` mostra o que falta
  na máquina, instala com o sim da pessoa e confere no fim. Login continua com a pessoa.
- **Por quê:** pedidos do dono. Antes, uma pasta com `.zip` dava 0 relatórios, sem dizer por quê, e não havia um comando único para preparar a máquina.
- **Onde:** `powerbi_migracao/pacote.py` (novo), `lote.py`, `leitor.py`, `paineis_html/estudio_powerbi.py`, `bootstrap.py` e `requirements.txt` (novos),
  `governanca/mutantes.py` e o CI.
- **Conferência:** o Power BI do projeto zipado e aberto dá o mesmo resultado (2 relatórios, 48 e 36 visuais, 0 pendentes); `migrar.py testar` 242/242,
  `estudio.py testar` 286/286, `bootstrap.py testar` 21/21, 9 mutantes novos, todos pegos. Num clone limpo no Mac, `instalar --bibliotecas` e `conferir`
  saíram com 0. A primeira tentativa falhou: o `actionlint-py` baixa um programa durante a instalação; só o CI o usa, e ele saiu da lista.
  O primeiro envio reprovou no CI: a linha nova do 09 não estava no mapa de funcionalidades. Corrigido, e os 60 comandos do CI passaram na máquina antes do segundo.
- **Não verificado:** o `bootstrap.py` no Windows, no Linux e numa rede que bloqueia o PyPI; a instalação das ferramentas (aqui já estavam todas); um
  `.zip` real, com `.pbix` grande; `.7z` e `.rar`, que só são avisados.
- **Docs atualizadas:** README · AGENTS · README, guia de teste e skill da migração · manual do estúdio · 09 · 11 · Situação

### A skill principal não carregava no Copilot (L161), e a primeira prova no Copilot CLI
- **O que mudou:** o cabeçalho da `/aplicar-base-bruta` tinha dois-pontos sem aspas, e o Copilot a ignorava desde 15/12. Agora ela carrega, e o
  `portas.py checar` reprova cabeçalho que não abre. As 3 provas rodaram no Copilot CLI: 2 passaram com ressalva e 1 falhou.
- **Por quê:** o dono pediu os testes no Copilot. A checagem só comparava as cópias entre si, e não via que a skill não abria.
- **Onde:** `.agents/skills/aplicar-base-bruta/` e as cópias, `governanca/portas.py`, `governanca/mutantes.py`, `PROVA_COPILOT.md` e
  `specs/harness/SPEC.md`.
- **Conferência:** `copilot skill list` acusava o erro antes e lista a skill depois; `portas.py testar` 16/16; 3 mutantes novos, todos pegos. Histórico
  consultado antes do conserto: nada parecido.
- **Não verificado:** o Copilot no VS Code, instalado hoje e ainda sem login; um modelo Claude no Copilot, que o plano da conta não libera; cada prova
  rodou uma vez só.
- **Docs atualizadas:** lições (L161) · 09 · roteiro da prova · spec do harness

### Harness aprovado: origem de cada fase, fase 8, trava do loop e roteiro do rastro
- **O que mudou:** o spec diz de qual repositório vem cada fase e ganhou a fase 8 (diferença explicada, ideia do northwind). O loop noturno pula a
  pasta de `specs/` que tem `FORA_DO_LOOP.md`. A prova do Copilot ensina a ligar o rastro em arquivo, sem o texto da conversa.
- **Por quê:** o dono aprovou o spec com o loop fora (D-101) e perguntou como ele se liga aos repositórios; o spec não dizia.
- **Onde:** `specs/harness/`, `specs/aplicar-base-bruta/PROVA_COPILOT.md`, `noturno/noturno.py`, `noturno/README.md` e `governanca/mutantes.py`.
- **Conferência:** o mutante da trava saiu `VIVO` sem o caso e `pego` com ele; `noturno.py testar`, `mutantes.py testar`, `fabrica.py testar`,
  `validar_docs.py` e `apelidos.py verificar` sem falha; `fabrica.py status --pasta specs/harness` dá `ESPERA_DONO` na T1.2 (G21).
- **Não verificado:** o rastro no VS Code, que vem da documentação; as fases 2 a 8, que ainda não existem; a trava numa noite real.
- **Docs atualizadas:** Situação · README do loop · roteiro da prova

### Spec do harness: as 7 fases, com autonomia, paradas e CI
- **O que mudou:** o plano da análise de 17 repositórios virou um spec com 22 tarefas. Cada fase diz o que o agente faz sozinho, onde para no
  dono, como se prova e o que entra no CI. O agente tenta até 3 rodadas e então para. Nenhuma fase foi implementada.
- **Por quê:** pedido do dono: preparar o harness antes de aplicar o framework numa base nova.
- **Onde:** `specs/harness/` (`SPEC.md`, `TAREFAS.md` e `DECISOES.md`), com link na `ANALISE_2.md` e na Situação.
- **Conferência:** `fabrica.py status --pasta specs/harness` lê as 22 tarefas e dá `ESPERA_DONO` na T0.1 (G20), sem mudar o script;
  `fabrica.py testar`, `noturno.py testar`, `validar_docs.py` e `apelidos.py verificar` sem falha.
- **Não verificado:** as fases em si, que ainda não existem; se o Copilot conduz o spec pelo `NEXT=`; o loop noturno não tem trava em código para
  um "não" do dono depois da T0.1.
- **Docs atualizadas:** Situação · análise (link)

### Análise de 17 repositórios para a fábrica agêntica (parte 2)
- **O que mudou:** documento novo com o veredito de cada um dos 17 repositórios, o cruzamento com os objetivos do dono (observabilidade,
  monitoramento, depuração, determinismo e apresentação final) e um plano de 7 itens. Nenhum é para instalar: 7 rendem ideias. Nada foi
  implementado.
- **Por quê:** pedido do dono. A maior lacuna é não haver rastro do que o agente faz.
- **Onde:** `referencias/fabrica_agentica/ANALISE_2.md`, com link na `ANALISE.md` e na Situação.
- **Conferência:** 17 clones rasos lidos, com commit e licença anotados; 9 deles sem commit desde 15/12; as regras de hook, rastro e
  configuração da empresa lidas na documentação do VS Code e do GitHub; `AGENTS.md` com 42.672 bytes, acima dos 32 KiB que o
  Codex lê por padrão. `validar_docs.py` e `apelidos.py verificar` sem falha.
- **Não verificado:** nada foi executado nos repositórios; rastro, hooks e skills no Copilot vêm da documentação; a política da empresa; o
  corte do `AGENTS.md` numa sessão real do Codex; MLflow no Free Edition. A lista completa está na seção 7 do documento.
- **Docs atualizadas:** Situação · análise de 15/12 (link)

### Histórico de erros: procurar antes de consertar, e travar o que voltou (P55)
- **O que mudou:** `licoes.py buscar` acha o erro parecido e mostra o que já foi tentado e não serviu. `casos.yml` guarda, em duplo
  diamante, os 10 erros que voltaram; o `HISTORICO.md` é gerado dele. Erro que voltou só fecha com teste ou portão, ou com o que falta
  e quem decide. Lição nova, depois da L160, precisa dizer o que impede de novo.
- **Por quê:** pedido do dono: não errar duas vezes a mesma coisa. As lições já existiam, mas ninguém era levado a procurar, e a tentativa
  que falhou não ficava registrada.
- **Onde:** `governanca/licoes.py`, `governanca/licoes/`, `governanca/mutantes.py`, `noturno/`, a skill `/fechar-entrega`, o CI e o AGENTS.
- **Conferência:** `licoes.py testar` sem falha e `checar` com 0 falhas; 11 mutantes novos, todos pegos. A busca mostrou que a L153 repetiu
  a L27.
- **Não verificado:** se evita erro de verdade (só o uso mostra); pergunta vaga: de 5 fora do ajuste, 2 acertaram de primeira, 2 depois de
  corrigidas, e uma ainda traz casos genéricos; o uso pelo Copilot e pelo Codex. O
  caso do loop noturno ainda depende de lembrar, até ele rodar na nuvem (C23).
- **Docs atualizadas:** AGENTS · framework (P55) · lições · 09 · Situação · roteiro noturno · skill · funcionalidades

### `painel-carteira` implantado de novo, com o conserto do dado ausente
- **O que mudou:** o app no ar recebeu o código da v1.12.0 (L159). O `LEIA.md` que o gerador escreve agora manda excluir `node_modules`
  do envio e conferir a lista antes do deploy (L160).
- **Por quê:** pedido do dono, depois da v1.12.0. As duas primeiras tentativas falharam, porque subiram mais de mil arquivos de biblioteca.
- **Onde:** `paineis_html/painel_html.py`; o projeto do app fica em `specs/.local/`, fora do Git.
- **Conferência:** terceira tentativa com 49 arquivos, deploy em `SUCCEEDED` e app em `RUNNING`; os 3 arquivos do painel no workspace iguais
  aos locais; o mesmo código compilado, nesta máquina, com o dado gravado em 15/12: 3 abas e 4 KPIs iguais aos do HTML.
  `painel_html.py testar` 45/45.
- **Não verificado:** o app no ar aberto por uma pessoa depois do deploy (pede o login do dono) e as consultas dele ao warehouse.
- **Docs atualizadas:** README do painel · lições (L160) · framework (P29) · 09 · Situação

### Versão v1.12.0 preparada: modelos de painel para escolher, e o mapa dos repositórios
- **O que mudou:** a skill `/painel-html` mostra quatro modelos do mesmo pedido, sem consulta nova, e a pessoa escolhe; o README diz
  quando usar HTML e quando usar React. `eixo_zero` e `ordenar` valem nos dois. O `REPOSITORIOS.md` reúne 195 repositórios por
  problema, com o impacto de cada um. Maturidade em dia (3 apps, 23 conferências do FinOps).
- **Também corrigido:** no React, dia sem medição aparecia como nota 0%, o nome da série saía trocado e a barra em pé não empilhava
  (L159); no HTML, nome longo era cortado na barra deitada; a checagem de links reprovava por causa de `specs/.local`, fora do Git.
- **Por quê:** pedido do dono em 15/12: documento dos repositórios, exemplos para escolher o modelo e um painel de qualidade em cada formato.
- **Onde:** `paineis_html/`, `referencias/databricks_solutions/`, `.agents/skills/painel-html/`, `docs/validar_docs.py`, `noturno/noturno.py`,
  `.github/workflows/ci.yml`.
- **Conferência:** `painel_html.py testar` 44/44, com o `formato.ts` rodado no Node; `estudio.py testar` 282/282; `migrar.py testar` 222/222;
  `mutantes.py checar` 230/230; `repositorios.py testar` 4/4; painel de qualidade em HTML e em React aberto no navegador nas 3 abas, com os
  4 KPIs iguais; `tsc` e `vite build` sem erro. Sem warehouse e sem deploy.
- **Não verificado:** o React de qualidade consultando o Databricks (as respostas foram simuladas com o dado gravado em 15/12); o
  `painel-carteira` no ar, que ainda é o de antes do conserto; o React no escuro e no celular; a skill nova no Copilot e no Codex.
- **Docs atualizadas:** AGENTS · README · VERSOES · framework (P27) · playbook (M8) · lições (L159) · 09 · Situação · funcionalidades · maturidade

### Link do Power BI sem instalar o Azure CLI
- **O que mudou:** para ler um relatório pelo link, a página de login da Microsoft abre no navegador, só com o Python. O acesso fica na
  memória, vale para os dois serviços (Power BI e Fabric) e some ao fechar. Quem já tem o Azure CLI com login continua com ele, agora também
  no Windows, onde o `az` não era achado. O README diz o que usar para cada bloqueio da empresa.
- **Também corrigido:** o Python do site oficial, no Mac, vem sem certificados, e o link falhava com um erro cru. Agora usa os do
  sistema, com a verificação sempre ligada, e a falta do certificado da empresa tem mensagem própria.
- **Por quê:** pedido do dono: se não der para instalar o Azure CLI no computador, precisa funcionar de outras formas.
- **Onde:** `powerbi_migracao/leitor.py`, `migrar.py`, `testes.py`, `paineis_html/estudio/tela.html` e `governanca/mutantes.py`.
- **Conferência:** `migrar.py testar` 222/222, com a volta do navegador de verdade em localhost e a Microsoft simulada; 6 mutantes
  novos, todos pegos. Com a Microsoft de verdade, só a conexão e o
  certificado foram conferidos: a página só acusa aplicativo ou endereço errado depois da conta.
- **Não verificado:** o login até o fim com uma conta de empresa e a leitura de um link real; o bloqueio por regra da empresa; o Windows
- **Docs atualizadas:** README e guia de teste da migração · skill · 09 · funcionalidades

### Migração do Power BI: `.pbix` de qualquer tamanho
- **O que mudou:** o leitor recusava arquivo acima de 2 GB antes de olhar dentro. O limite era nosso e saiu. Modelo com mais de 300 MB
  abre pelo disco, numa pasta temporária que é apagada no fim, e só se houver espaço. Se o modelo não abrir, as páginas e os visuais
  são lidos mesmo assim, e o aviso, no comando e na tela, diz o motivo e pede o `.pbit`. Com `--modelo`, o modelo de dentro do `.pbix`
  nem é aberto. A linha de base feita sem o modelo é refeita quando ele chega, sem acusar mudança.
- **Por quê:** um `.pbix` grande, acima de 2 GB, era recusado.
- **Onde:** `powerbi_migracao/leitor.py`, `migrar.py`, `assessment.py`, `testes.py`, `paineis_html/estudio_powerbi.py` e `governanca/mutantes.py`.
- **Conferência:** um `.pbix` fictício de 2.916.966.353 bytes, com o modelo compactado no formato do Power BI (XPress9) e 5,8 GB
  descompactado, lido pela `pbixray` de verdade em 12 s, sem sobra no disco. O mesmo arquivo com pouco espaço e com o modelo corrompido
  entregou os visuais e o aviso. Num arquivo de 0,7 GB, o pico de memória caiu de 1.184 MB para 121 MB. `migrar.py testar`
  222/222 ao final, `estudio.py testar` 282/282, 6 mutantes novos, todos pegos.
- **Não verificado:** um `.pbix` real grande; a limpeza do temporário no Windows; um modelo real com muitas tabelas
- **Docs atualizadas:** README e guia de teste da migração · manual do estúdio · skill · 09 · funcionalidades

## 18/12/2026

### Estúdio: painel por tabela, visão, metric view ou arquivo CSV, sem depender da Genie
- **O que mudou:** a pergunta "De onde vêm os dados?" passou de duas para quatro opções. "Databricks, por tabela" aceita o nome completo
  ou a escolha numa lista, depois do login. "Arquivo CSV" faz a conta na própria máquina, sem login. A tela e o manual dizem o
  que usar quando a empresa bloqueia um recurso.
- **Por quê:** pedido do dono: nem toda empresa libera a Genie, o CLI ou o catálogo, e a mesma tarefa precisa de mais de um caminho.
- **Onde:** `paineis_html/estudio_fontes.py` (novo), `estudio.py`, `estudio_genie.py`, `estudio/tela.html` e `governanca/mutantes.py`.
- **Travas:** o SQL é montado no servidor, só com colunas da fonte; coluna que parece pessoal não aparece; saldo só soma com a data
  escolhida; resultado com mais de 2.000 linhas é recusado, não cortado.
- **Conferência:** `estudio.py testar` 281/281 (48 casos novos), 16 de 16 mutantes pegos; no navegador, a lista real do catálogo até a
  metric view da carteira, só pela API, e um CSV fictício até o painel, com a recusa do saldo somado entre dias.
- **Com o warehouse de verdade, com o sim do dono:** fato diária, visão das baixas e metric view. O saldo de 19/01/2027 deu
  R$ 34.759.690,02 pela tabela, pela metric view e pela consulta direta; o pago por mês também bateu. O teste achou dois erros, já
  corrigidos (L158): a soma de todos os dias da fato passava calada, e a data em número não servia para filtrar. Agora a
  recusa vem antes de gastar a cota, e a tela já abre a fonte diária no dia mais recente.
- **Não verificado:** tabela de outra empresa, `hive_metastore` e um CSV real de empresa
- **Docs atualizadas:** manual e README do estúdio · AGENTS · VERSOES · 09 · Situação · playbook · README · lições (L158)

### Versão v1.11.0 preparada: migrar sem acesso à origem, e um estúdio que aguenta queda
- **O que mudou:** as notas da v1.11.0, com o que entra, o que mudou no workspace e o que falta provar. README, spec (2.12),
  Situação e manual do cliente apontam para ela. Quatro apresentações foram atualizadas: diretor de dados, framework, time
  técnico e cliente. A da diretoria do cliente não citava nada que mudou.
- **Por quê:** pedido do dono, para fechar a versão.
- **Onde:** `docs/VERSOES.md`, `README.md`, `specs/aplicar-base-bruta/SPEC.md`, `docs/README.md`, `docs/08_MANUAL_DO_CLIENTE.md`,
  `docs/02_PLAYBOOK.md`, `governanca/deriva/` e `governanca/tags_inventario.json`.
- **Conferência:** pela API, 9 painéis com 0 erros e 0 avisos, 0 de 11 bundles com deriva e 11 de 19 jobs e pipelines com as 4 tags;
  os testes sem rede do CI passaram numa cópia limpa; boas práticas de custo relidas: 11 de 15.
- **Não verificado:** a tag e a release, que esperam o sim do dono
- **Docs atualizadas:** VERSOES · README · SPEC · playbook · Situação · manual do cliente · inventário

### FinOps separa o tempo parado do warehouse, e o cancelar do estúdio passa a parar a consulta
- **O que mudou:**
  - **custo efetivo:** a `focus_custo_uso` lê o valor do Databricks (`system.billing.cost`), com as promoções da conta. O Lakebase,
    com 50% de desconto, caiu para a metade; os outros produtos ficaram iguais;
  - **tempo parado:** o rateio do SQL ganhou `custo_ativo_usd` e `custo_parado_usd`, que somam o custo da consulta. O painel
    FinOps mostra os dois por origem, em "Latência e custo por origem";
  - **estúdio:** cancelar logo depois do envio dizia "cancelado", mas a consulta seguia até o fim no Databricks. Agora ela para.
- **Por quê:** sim do dono para as duas correções de custo da comparação com o Databricks. O defeito do cancelar apareceu no
  primeiro teste com o warehouse de verdade; o teste simulado não o via.
- **Onde:** `finops/gerar_finops.py`, `finops/gerar_painel.py`, `governanca/conexao.py`, `governanca/mutantes.py`,
  `paineis_html/estudio.py`; no workspace, 4 visões recriadas, 2 colunas novas na tabela `rateio_sql_consulta`, refeita em 31 dias,
  e o painel e o SQL do job implantados.
- **Conferência:**
  - `conferir --sem-contagem` 23/23: custo efetivo igual ao do Databricks (US$ 1.669,5196 até D-2) e ativo + parado igual ao custo de
    cada consulta, sem negativo. A primeira rodada reprovou por US$ 0,0022, um arredondamento nosso, corrigido (L157);
  - de 18/11 a 18/12: US$ 464,41 de SQL, US$ 45,79 trabalhando e US$ 415,88 parado; 46 linhas ainda sem a informação do Databricks;
  - `paineis.py checar` e `api` com 0 erros; o deploy mudou 1 recurso, o painel, e a agenda das 07:00 continua ligada;
  - estúdio com o Databricks de verdade: 24 de 24 consultas em 38 s, com a barra andando; o cancelar aparece como `CANCELED` no
    histórico do warehouse; uma pergunta à Genie respondida em 20 s;
  - `estudio.py testar` 233/233, `migrar.py testar` 199/199, 202 de 202 mutantes pegos.
- **Não verificado:** a primeira execução do job pela agenda, em 19/12, às 07:00, com as colunas novas; o painel aberto no
  navegador; a barra e o cancelar durante uma pergunta à Genie
- **Docs atualizadas:** FinOps (README e comparação) · estúdio (README e manual) · lições (L156 e L157) · framework · 09 ·
  Situação · inventário · funcionalidades

### Estúdio: aguenta queda e lentidão da conexão, mostra o progresso e ganhou telas novas
- **O que mudou:**
  - **conexão:** toda chamada da tela ao Databricks tem prazo. Queda de rede tenta de novo até três vezes; login vencido e cota
    acabada param na hora, cada um com a sua mensagem. Cancelar ou desistir também cancela a consulta no Databricks;
  - **nada se perde:** uma queda no meio não troca mais os números bons, e a tentativa seguinte só faz as consultas que faltaram;
  - **progresso:** barra com o que está rodando, quanto falta e o tempo, com **Cancelar** e **Tentar de novo**;
  - **telas:** a entrada pergunta o que a pessoa quer fazer (criar um painel ou refazer um relatório do Power BI), com uma faixa no
    alto, o selo da origem dos dados, "Voltar ao início", tema escuro e celular;
  - a prévia do editor às vezes ficava em branco. Agora o quadro é trocado a cada desenho.
- **Por quê:** pedido do dono: resiliência nas conexões, barra de carregar e telas intuitivas e bonitas.
- **Onde:** `governanca/conexao.py` (novo), `governanca/cenario.py`, `governanca/mutantes.py`, `paineis_html/estudio*.py`,
  `paineis_html/estudio/tela.html`, `powerbi_migracao/migrar.py` e `catalogo_uc.py`.
- **Conferência:**
  - `estudio.py testar` 231/231 e `migrar.py testar` 199/199; mutantes dos portões `conexao` 4/4, `tela_powerbi` 14/14 e
    `catalogo_uc` 12/12 pegos;
  - no navegador, com o Databricks simulado: queda na 9ª de 24 consultas, com 8 guardadas e a retomada a partir delas; cancelar em
    menos de 0,1 s; login vencido; estúdio parado e reaberto, com a tela voltando sozinha; sem rolagem lateral no celular;
  - com o login real vencido, a tela diz que venceu e pede para entrar.
- **Não verificado:** o progresso e o cancelar com uma consulta real no warehouse e com uma pergunta real à Genie, porque o login
  está vencido; outros navegadores
- **Docs atualizadas:** manual e README do estúdio · migração (README) · playbook (matriz de resiliência) · lições (L155) ·
  AGENTS · 09 · Situação · inventário · funcionalidades

### Telas do estúdio: escolher o que migrar e ver o relatório com dados fictícios
- **O que mudou:** o relatório do Power BI no estúdio ganhou duas abas:
  - **O que migrar:** tudo ou só uma parte, o modelo de página, indicadores e gráficos novos. Grava o `escopo.yml` e refaz o
    relatório; a escolha que não serve é recusada e não apaga nada;
  - **Dados fictícios**, opcional: o relatório com números inventados, o que pedir a quem tem o dado e a simulação de volume. Com
    acesso à origem, o caminho continua sendo buscar os números reais. Um não se mistura com o outro.
  Sem a origem no Databricks, o próximo passo passou a dizer isso, em vez de mandar resolver pendências.
- **Por quê:** sim do dono ("Sim, as telas"), na sequência da entrada abaixo.
- **Onde:** `paineis_html/estudio_powerbi.py`, `estudio/tela.html`, `estudio.py`; `powerbi_migracao/escopo.py` e `ficticio.py`;
  `governanca/mutantes.py`.
- **Conferência:**
  - `estudio.py testar` 201/201, `migrar.py testar` 198/198 e 12 de 12 mutantes do portão `tela_powerbi` pegos;
  - no navegador, com o relatório da diretoria e a origem fora do Databricks: uma página a menos, um indicador e um gráfico
    novos, o modelo executivo e o dado fictício com simulação até 100 mil linhas; 33 consultas com número. Em tela de celular, sem
    rolagem lateral; fórmula errada mostra o motivo e mantém a escolha.
- **Não verificado:** as telas com um relatório real de outra empresa
- **Docs atualizadas:** manual do estúdio · migração (README, guia de teste) · skill · 09 · inventário · funcionalidades

### Migração do Power BI: só uma parte, indicadores novos e dados fictícios quando falta a origem
- **O que mudou:** duas opções novas em `migrar.py`:
  - `escopo`: o `escopo.yml` de cada relatório diz o que vai (tudo ou só uma parte), o modelo de página (original, organizado,
    executivo ou detalhado) e os indicadores e gráficos novos. A homologação compara só a parte migrada;
  - `ficticio`: cria um dado inventado que segue o modelo do Power BI e mostra o relatório funcionando sem a origem. Com
    `--volumes`, simula o tempo por volume e testa tabelas já somadas. O `homologar` recusa esse dado, e o pacote do
    estúdio não o leva.
- **Por quê:** pedido do dono: migrar com o arquivo do Power BI e sem acesso aos dados de origem.
- **Onde:** `powerbi_migracao/escopo.py` e `ficticio.py` (novos), `migrar.py`, `desenho.py`, `homologar.py`, `catalogo_uc.py`,
  `testes.py`, `paineis_html/estudio_powerbi.py`, `governanca/mutantes.py`, skill `/migrar-powerbi`.
- **Conferência:**
  - `migrar.py testar` 197/197; portões `escopo` 5/5, `dados_ficticios` 6/6, `homologacao` 19/19 e `tela_powerbi` 9/9 mutantes
    pegos;
  - relatório da diretoria com a origem trocada para fora do Databricks: 43 visuais pendentes na entrega e nenhum com o
    dado fictício. Com duas páginas a menos, um indicador e dois gráficos novos, 27 consultas rodaram, e a tela foi vista no
    navegador;
  - com 1 milhão de linhas, as consultas deram o mesmo resultado na tabela inteira e na já somada.
- **Não verificado:** o notebook do dbldatagen e o `dados.sql` no Databricks; a comparação das fórmulas no Power BI Desktop; um
  relatório real de outra empresa
- **Docs atualizadas:** README · migração (README, guia de teste) · skill · playbook · lições (L154) · AGENTS · 09 · inventário ·
  funcionalidades

### FinOps: rateio do SQL em dia e com a agenda ligada
- **O que mudou:** a tabela `rateio_sql_consulta`, parada desde 12/12, foi refeita nos últimos 7 dias, e o job
  `pos_venda_finops_rateio_sql` passou a rodar todo dia às 07:00.
- **Por quê:** sim do dono. Sem isso, o SQL depois de 12/12 ficava sem consulta nem projeto no painel.
- **Onde:** `finops/databricks.yml` (target `dev`).
- **Conferência:** `materializar 7` em 49 s; rateio igual à base em cada dia de 10 a 18/12 e no total (US$ 1.310,125), sem consulta
  repetida; voltaram US$ 66,95, dos quais US$ 23,15 do pos_venda. O deploy mudou só a agenda do job (1 recurso), e a
  API confirma `UNPAUSED`. `gerar_finops.py conferir --sem-contagem`: ok.
- **Não verificado:** a primeira execução pela agenda, em 19/12, às 07:00
- **Docs atualizadas:** FinOps · AGENTS · 09 · inventário · funcionalidades

### Nosso custo comparado com as tabelas novas do Databricks
- **O que mudou:** o estudo [COMPARACAO_DATABRICKS.md](../finops/COMPARACAO_DATABRICKS.md) compara a nossa base com
  `system.billing.cost` e `system.billing.attributed_cost` (Beta). Nenhuma visão mudou.
- **Por quê:** pedido do dono, item 3 da pesquisa de melhorias de 17/12.
- **Onde:** `finops/COMPARACAO_DATABRICKS.md`, `finops/README.md`.
- **Conferência:**
  - custo de lista: 38.024 registros com par e nenhuma diferença (US$ 1.768,15);
  - SQL de 18/11 a 12/12: US$ 388,53 no nosso rateio e US$ 37,10 no do Databricks, que não conta o tempo parado;
  - três achados: o rateio estava parado desde 12/12 (corrigido na entrada acima), o tempo parado se mistura ao custo da consulta
    e o custo efetivo ignora a promoção do Lakebase (US$ 53,46);
  - carga de 18/12, com o `garantir_view` novo: 10 de 10 tarefas, 12 views iguais e nenhuma descrição perdida.
- **Não verificado:** as duas correções que faltam (tempo parado e custo efetivo), que esperam o dono; a recriação de uma view na carga, porque nenhuma
  definição mudou
- **Docs atualizadas:** FinOps · 09 · inventário · funcionalidades

### CI mais seguro: versões fixas, segredo só onde é usado e nenhum bundle esquecido
- **O que mudou:** o `ci.yml` passou a fixar as três actions no commit da versão e a versão do Databricks CLI (1.31.0). Antes, o
  `setup-cli` vinha do `main` num job com o token. Também:
  - os segredos saíram do job e ficaram só nos passos que os usam; a instalação de pacotes não vê mais o token;
  - a validação lê os bundles do Git: eram 9 na lista escrita à mão, são 11. O loop noturno tinha a mesma lista, com 7, e
    também passou a ler do Git;
  - o deploy manual escolhe o bundle numa lista, em vez de texto livre;
  - `checkout` e `setup-python` saíram do Node 20, descontinuado;
  - `governanca/workflows.py` (novo) barra a volta de cada um desses problemas (W1 a W8) e procura 9 tipos de token nos
    arquivos do Git (S1). O `actionlint` roda junto.
- **Por quê:** pedido do dono. O item saiu da pesquisa de melhorias de 17/12.
- **Onde:** `.github/workflows/ci.yml`, `governanca/workflows.py`, `governanca/mutantes.py` (portão `workflows`),
  `noturno/noturno.py`, `regras/requirements.txt`.
- **Conferência:**
  - a checagem acusou 15 achados no `ci.yml` antigo e nenhum no novo; `workflows.py testar` 13/13 e 11 de 11 mutantes pegos.
    Um mutante passou na primeira rodada e ganhou caso;
  - `actionlint` sem achados;
  - os 11 bundles validam (`bundle validate -t dev`) num clone limpo;
  - no GitHub, a varredura de segredos e o bloqueio de push já estavam ligados, e o token do workflow é só de leitura.
- **Não verificado:** a validação dos bundles, os cenários BDD e o deploy dentro do GitHub, que pedem os segredos (C06)
- **Docs atualizadas:** framework (P03) · trilha · 09 · AGENTS · inventário · funcionalidades

## 17/12/2026

### Assessment do Power BI: os ajustes do guia da Microsoft, para quem fica e para quem migra
- **O que mudou:** o `ASSESSMENT.md` e a aba "O que existe hoje" ganharam a seção "Se ficar no Power BI", com modo de
  armazenamento, atualização incremental, integridade referencial, agregações, paralelismo, botões de filtro e endereço fixo na
  consulta. Cada ajuste diz o que muda na migração. Também:
  - tabela calculada em DAX entrou nas melhorias;
  - integridade referencial já marcada virou risco, porque o Power BI esconde as linhas órfãs e o total novo pode sair maior;
  - arquivo que não deixa ler os modos sai como "Não avaliado", e não como aprovado (L41);
  - a matriz e o README dizem o que o `/importBI` oficial passou a aceitar (`.tmdl`, lote de 2 a 100 arquivos, conferência
    ao vivo em prévia) e onde um usuário relatou falha.
- **Por quê:** pedido do dono, depois da pesquisa das fontes oficiais. O leitor já trazia o modo de armazenamento, e nenhuma
  regra o usava.
- **Onde:** `powerbi_migracao/leitor.py`, `assessment.py`, `migrar.py`, `testes.py`, `README.md` e `exemplo/`;
  `paineis_html/estudio_powerbi.py` e `estudio/tela.html`; `governanca/mutantes.py`; a skill `/migrar-powerbi`.
- **Conferência:**
  - `migrar.py testar` 164/164, `estudio.py testar` 187/187 e `mutantes.py checar` 166/166, sem rede;
  - os nomes das propriedades foram conferidos em modelos públicos e no esquema oficial do relatório;
  - no Power BI do projeto, a regra aponta 4 fatos em Import sem atualização incremental. A baseline gravada antes não acusa
    mudança: o campo novo fica fora da assinatura;
  - a seção vista no navegador, no estúdio, com o relatório do projeto.
- **Não verificado:** um modelo real em DirectQuery e um `.pbix` real pela `pbixray` (o caminho foi testado com um banco de
  metadados simulado); o `/importBI` não foi executado
- **Docs atualizadas:** 09 · README da migração · skill migrar-powerbi · inventário · funcionalidades

### Versão v1.10.0: a migração do Power BI que se confere sozinha, com telas
- **O que mudou:** seção da v1.10.0 em `docs/VERSOES.md`, com o que entra, o que mudou no workspace (nada) e as limitações. A tag
  anotada `v1.10.0` vai no commit desta entrada, depois do CI verde, e a release sai com as mesmas notas.
- **Por quê:** pedido do dono ("Sim, fecha").
- **Onde:** `docs/VERSOES.md`, `docs/README.md`, `README.md`, `docs/08_MANUAL_DO_CLIENTE.md`, GitHub e as apresentações do diretor de dados e do framework.
- **Conferência:** só pela API, em 17/12: 9 painéis com 0 erros e 0 avisos; 0 de 11 bundles com deriva; 11 de 19 jobs e pipelines
  com as 4 tags. Os testes do CI rodaram antes numa cópia limpa.
- **Não verificado:** a migração com um relatório real, no warehouse e contra o Power BI de verdade
- **Docs atualizadas:** VERSOES · docs/README · README · 08

### Telas do estúdio para a migração do Power BI: assessment, origem, conferência, tempo e pasta
- **O que mudou:** a caixa "Trazer um relatório do Power BI" passou a aceitar também uma pasta com vários relatórios e a
  listar os já lidos na máquina. Cada relatório abre com uma linha de próximo passo e cinco abas: relatório refeito, o que
  existe hoje, origem (até a base bruta), conferência (os números do Power BI se digitam ali; pelo link, é automático) e
  tempo. Percorrer a tela até o fim achou quatro defeitos que também valiam no comando, corrigidos:
  - pelo arquivo, a medida que só aparece em gráfico ou como texto nunca era conferida, e o relatório não chegava a
    homologado. A planilha passou a trazer até 3 pontos de cada uma;
  - o ganho de tempo comparava 1 página medida no Power BI com 4 do Databricks. Só entra o que foi medido nos dois lados;
  - uma leitura ou consulta nova mantinha o parecer antigo. Agora ele sai, e o histórico fica em `rodadas.json`;
  - numa pasta, o modelo semântico compartilhado aparecia como relatório "não migrado".

  O pacote para baixar deixou de levar o `origem.json`, que tem o caminho do arquivo na máquina da pessoa.
- **Por quê:** pedido do dono. O que a migração ganhou em 17/12 só existia em comandos.
- **Onde:** `paineis_html/estudio_powerbi.py`, `estudio/tela.html` e `estudio.py`; `powerbi_migracao/migrar.py`,
  `assessment.py` e `lote.py`; `governanca/mutantes.py` (portão `tela_powerbi` e dois no `assessment`).
- **Conferência:**
  - `estudio.py testar` 186/186, `migrar.py testar` 146/146 e `mutantes.py checar` 157/157, sem rede;
  - no navegador, com os dois relatórios do projeto e dados fictícios: pasta, abas, teclado, erro de digitação, tela de
    celular sem estouro de largura e tema escuro. A aba Origem leu o Unity Catalog de verdade (8 de 8 tabelas, só API);
  - com todos os valores digitados iguais, os dois relatórios dão HOMOLOGADO COM RESSALVAS, só por descrições.
- **Não verificado:** "Buscar os números" contra o warehouse (usa cota) e a conferência por um link real; a exportação
  real do Analisador de desempenho; leitor de tela.
- **Docs atualizadas:** manual do estúdio, README da migração, guia de teste, skill `/migrar-powerbi`, playbook, trilha,
  quadro de testes, funcionalidades e inventário.

### Migração do Power BI: a origem no Databricks ligada ao Unity Catalog, até a base bruta
- **O que mudou:** a leitura diz quantas tabelas do Power BI leem o Databricks, e o comando novo
  `migrar.py linhagem <apelido>` liga cada uma ao Unity Catalog, só pela API:
  - se o objeto existe, o tipo, a chave, as tags e se há contrato de dados no caminho;
  - de onde ele vem, nível a nível, até a base bruta, no mesmo `LINHAGEM.md` que começa no visual;
  - as colunas que o Power BI lê e não existem no objeto;
  - os indicadores que já têm medida de mesmo nome numa metric view.

  O assessment ganhou a seção "Origem no Databricks" e melhorias que só o catálogo mostra: leitura direta da camada
  bruta, descrição que falta, dado pessoal sem tag, metric view já existente. A homologação refaz a leitura e ganhou o
  grupo "linhagem", que não bloqueia. Contagem como `cpf_invalido` deixou de ser apontada como dado pessoal nas
  melhorias; a trava que tira dado pessoal do HTML não mudou.
- **Por quê:** pergunta do dono: em vários casos o Power BI tem origem no Databricks, e a linhagem precisa ligar as duas
  pontas. Antes, ela parava no nome da tabela.
- **Onde:** `powerbi_migracao/catalogo_uc.py` (novo), `migrar.py`, `assessment.py`, `homologar.py`, `leitor.py` e
  `testes.py`; `governanca/mutantes.py` (portão `catalogo_uc`). A leitura da API é a de `governanca/linhagem_base.py`.
- **Conferência:**
  - no workspace, só leitura e sem warehouse, com o Power BI do projeto: 8 de 8 tabelas achadas, nenhuma coluna
    faltando, 8 rastreadas para cima, 5 com contrato no caminho e 23 indicadores do relatório com medida de mesmo nome
    em metric view. A de formas de pagamento para na gold, porque o Unity Catalog não registra origem acima dela;
  - `migrar.py testar` 143/143 e `mutantes.py checar` 147/147. Dois mutantes da homologação ficaram VIVOS na primeira
    rodada, porque o caso só existia no teste do módulo novo; cada um ganhou o seu.
- **Não verificado:** um relatório de outra empresa; SQL escrito no Power BI e permissão parcial no catálogo (só
  simulados); o aviso de outro workspace com um link real.
- **Docs atualizadas:** README da migração, guia de teste, skill `/migrar-powerbi`, AGENTS, playbook, passo a passo,
  trilha, quadro de testes, funcionalidades e inventário.

### Documentação e apresentações com a migração do Power BI que se confere sozinha
- **O que mudou:**
  - o README ganhou no fluxograma o nó do assessment e da homologação, com a volta "não bate: causa e refazer", e o
    parágrafo da migração com a pasta, o assessment, a homologação, o tempo e a observabilidade;
  - o spec passou à versão 2.11; o passo a passo ganhou a pasta, o assessment e o passo de tempo e acompanhamento;
  - o playbook (E6, item 5) ganhou o assessment, a homologação com o refazer, o tempo e o `observar`;
  - a trilha ganhou a fase 37; o README, o framework e o guia 05 passaram a citar as fases 0 a 37;
  - quatro apresentações foram atualizadas: a do time técnico (linha da migração na semântica), a do cliente (o
    cartão do Power BI), a do framework agêntico (a entrega) e a do diretor de dados (a novidade da v1.9.0). A da
    diretoria ficou igual, porque o slide dela só traz indicadores do negócio.
- **Por quê:** pedido do dono, depois do commit 4120c74.
- **Onde:** `README.md`, `specs/aplicar-base-bruta/SPEC.md`, `PASSO_A_PASSO.md`, `docs/02_PLAYBOOK.md`,
  `docs/01_TRILHA_DE_APRENDIZAGEM.md`, `docs/04_FRAMEWORK.md`, `docs/05_SKILLS_E_GANHOS.md` e as apresentações.
- **Conferência:** cópia limpa do CI com 14 passos ok e as 2 falhas de sempre (segredos e `behave`); `apelidos.py
  verificar` limpo; varredura do diff sem caminho, e-mail nem token. Antes de editar, li a versão atual de cada slide,
  porque duas apresentações tinham mudado depois da última edição.
- **Não verificado:** a aparência dos slides editados no navegador (só o texto mudou, sem mudança de layout).
- **Docs atualizadas:** as listadas em Onde, funcionalidades e inventário.

### Migração do Power BI: assessment com baseline e melhorias, tempo Power BI × Databricks, observabilidade e uma pasta com vários relatórios
- **O que mudou:** toda leitura grava o `ASSESSMENT.md` com os big numbers do Power BI:
  - tabelas e fontes no Databricks;
  - colunas e joins (ativos, inativos, nos dois sentidos, muitos para muitos);
  - regras (filtros de relatório, página e visual; segurança por linha; parâmetros);
  - indicadores: usados, sem uso, com descrição e formato, complexidade e funções DAX por família;
  - páginas e visuais;
  - a cobertura da migração e os riscos;
  - as melhorias propostas em desempenho, governança, ontologia e segurança, cada uma com a prática do framework
    (P05, P07, P08, P13 a P19, P47, P52) e a prioridade. Nenhuma muda o workspace.

  A primeira leitura vira a baseline (`baseline.json`, com a assinatura do modelo e do relatório) e não se reescreve
  sozinha. As leituras seguintes e a homologação comparam com ela: se a origem mudou no meio da migração, a homologação
  dá ressalva (`assessment --nova-baseline` troca a referência).

  O tempo de cada versão é medido: o `consultar` mede cada consulta no Databricks, e a homologação pelo link mede cada
  pergunta DAX ao Power BI. Pelo arquivo, `migrar.py desempenho --analisador` lê a exportação do Performance Analyzer.
  O `DESEMPENHO.md` mostra cada indicador, a abertura de cada página (a consulta mais lenta), o ganho em % e o
  comparativo entre as rodadas. Na matriz de validação, o tempo entra só como informação.

  Cada etapa vai para `eventos.jsonl`, e `migrar.py observar` monta a observabilidade de todos os relatórios
  (`OBSERVABILIDADE.md`, `.json` e `.html`): etapa, parecer, rodadas, big numbers e causas das diferenças.

  `migrar.py lote <pasta>` lê uma pasta com vários relatórios e junta as versões do mesmo relatório pelo nome. Se as
  versões são iguais, usa a fonte mais completa (projeto, `.pbit`, `.pbix`), e o `.pbix` sem modelo pega o modelo de
  outra versão. Se diferem, usa a mais recente, diz o que difere e sai com 1 para o dono confirmar. `.pbids`, `.rdl` e
  `.pbiviz` ficam de fora, com o motivo. O exemplo ganhou o `ASSESSMENT.md`, com 8 tabelas, 12 joins, 51 indicadores
  (17 complexos) e 36 visuais, e 5 melhorias propostas.
- **Por quê:** pedido do dono: um assessment na leitura, com a baseline para a validação posterior, os big numbers e a
  observabilidade da migração; a opção de apontar uma pasta com vários relatórios e versões; e propor melhorias pelas
  boas práticas e comparar o tempo de execução e de abertura dos indicadores entre as versões.
- **Onde:** `powerbi_migracao/assessment.py` e `lote.py` (novos), `migrar.py`, `homologar.py`, `testes.py`, `exemplo/`,
  `governanca/mutantes.py` (portões `assessment` e `lote`, mais 1 na `homologacao`), skill `migrar-powerbi` e as cópias.
- **Conferência:** sem rede, em 17/12:
  - `migrar.py testar` 120/120;
  - `assessment.py testar` 28/28 e `homologar.py testar` 27/27, os dois também sem o DuckDB;
  - `mutantes.py checar` 134/134. Três mutantes ficaram VIVOS na primeira rodada, e cada um ganhou o caso que faltava:
    - "origem mudou e homologa limpo": outra ressalva do caso escondia a falha;
    - "RLS sem a recomendação": a recomendação do join nos dois sentidos com RLS escondia a falha;
    - "tempo barra a homologação": o caso só existia no teste do assessment.
- **Não verificado:**
  - o lote com uma pasta real e um `.pbix` com dados pela `pbixray`;
  - os big numbers e as melhorias conferidos por quem conhece um relatório real;
  - o tempo num warehouse e num Power BI reais;
  - a exportação real do Performance Analyzer, cujo formato foi lido de forma tolerante e simulado no teste;
  - a tela do estúdio, que ainda aceita um arquivo por vez.
- **Docs atualizadas:** powerbi_migracao/README (fluxograma) · TESTE_NO_TRABALHO · skill migrar-powerbi · AGENTS · 09 ·
  INVENTARIO · 11 e mapa das funcionalidades

### Homologação da migração do Power BI: matriz de validação, porquê de cada diferença e refazer
- **O que mudou:** `migrar.py homologar <apelido>` compara o que a migração criou com o Power BI de origem e grava
  `HOMOLOGACAO.md`, `.csv` e `.json`. A matriz de validação tem quatro grupos:
  - valores, chave a chave;
  - indicadores: cada medida usada no Power BI foi migrada, com o formato e com os valores conferidos;
  - descrições: a do Power BI chegou ao HTML e ao AI/BI e bate com o comentário do Unity Catalog, lido só pela API;
  - estrutura: páginas e pendências.

  O parecer é HOMOLOGADO, HOMOLOGADO COM RESSALVAS, NÃO CONCLUSIVO ou REPROVADO. O comando só sai com 0 quando homologa.
  Cada valor que não bate recebe a causa provável, a evidência, de quem é a vez e o que fazer. São 7 causas que se leem
  nos números: dias diferentes, arredondamento, junção que duplica, sinal, escala de percentual, membro em branco e
  linhas a mais ou a menos; o que não se encaixa fica como "tradução da medida". `migrar.py refazer` relê a origem com
  as correções de `decisoes.yml`, consulta e homologa de novo, até 3 rodadas (`--mais` só com o sim do dono), e as
  rodadas ficam em `rodadas.json`. Divergência só é aceita pelo dono, em `decisoes.yml` → `aceites`, com `motivo` e
  `aprovado_por`; o agente não aceita.

  A migração também passou a levar a descrição de cada medida e coluna:
  - ao HTML, ao passar o mouse;
  - ao AI/BI, na descrição do visual (o exemplo ganhou as descrições do Power BI do projeto).

  Os totais das tabelas e o Top N passaram a ser conferidos pelo link (`TOPN` em DAX); antes, ficavam como "não
  conferido". O leitor guarda a descrição das colunas, que antes se perdia. A skill `/migrar-powerbi` ganhou o passo 6,
  em que o agente homologa e refaz sozinho.
- **Por quê:** pedido do dono: validar valores, indicadores e descrições contra o Power BI, de forma agêntica e
  autônoma, com matriz de validação, e, quando não bate, entender por quê e refazer com a informação nova.
- **Onde:** `powerbi_migracao/homologar.py` (novo), `migrar.py`, `desenho.py`, `leitor.py`, `motor.js`, `testes.py`,
  `exemplo/`, `governanca/mutantes.py` (portão `homologacao`), skill `migrar-powerbi` e as cópias.
- **Conferência:** sem rede, em 17/12:
  - `migrar.py testar` 89/89 (eram 62), com a homologação de ponta a ponta no DuckDB;
  - `homologar.py testar` 24/24 também sem o DuckDB, como roda no passo dos mutantes do CI;
  - `mutantes.py checar` 115/115, com os 14 novos pegos. O mutante "sem valor comparado" ficou VIVO na primeira rodada
    e ganhou o caso que faltava.
- **Não verificado:** a homologação contra um Power BI real (link e `.pbix`); o `refazer` de ponta a ponta, que usa o
  warehouse; a sonda das datas; a leitura dos comentários do Unity Catalog pela API num relatório real. O diagnóstico
  aponta a causa provável pelos números, não a prova.
- **Docs atualizadas:** powerbi_migracao/README · TESTE_NO_TRABALHO · skill migrar-powerbi · AGENTS · 02 · 09 ·
  PASSO_A_PASSO · INVENTARIO · 11 e mapa das funcionalidades

### Versão v1.9.0: migração de relatório do Power BI
- **O que mudou:** seção da v1.9.0 em `docs/VERSOES.md`, com o que entra, o que mudou no workspace e as limitações. A tag anotada
  `v1.9.0` vai no commit desta entrada, depois do CI verde, e a release sai com as mesmas notas.
- **Por quê:** pedido do dono ("fecha a versão v1.9.0 com a migração do Power BI").
- **Onde:** `docs/VERSOES.md`, `docs/README.md`, `README.md`, `docs/08_MANUAL_DO_CLIENTE.md`, GitHub e três apresentações.
- **Conferência:** só pela API, em 17/12: 9 painéis com 0 erros e 0 avisos; 0 de 11 bundles com deriva; 11 de 19 jobs e pipelines
  com as 4 tags. Os testes do CI rodaram antes numa cópia limpa.
- **Não verificado:** a migração com um relatório real, no warehouse e contra o Power BI de verdade
- **Docs atualizadas:** VERSOES · docs/README · README · 08

### Teste da migração do Power BI no CI
- **O que mudou:** o `migrar.py testar` roda em todo push, com o DuckDB 2.0.1 fixado. No GitHub Actions, ou com a opção nova `--exigir-contas`, o teste reprova
  quando o DuckDB falta, para o CI não passar sem refazer as contas. O teste entrou também nas demonstrações do mapa.
- **Por quê:** pedido do dono. Sem isso, um erro na tradução do DAX só apareceria para quem rodasse o teste à mão.
- **Onde:** `.github/workflows/ci.yml`, `powerbi_migracao/testes.py`, `powerbi_migracao/migrar.py` e `docs/funcionalidades.py`.
- **Conferência:**
  - 62 de 62 com as contas; sem o DuckDB, sai com erro quando a opção é usada e sem erro quando não é;
  - 6 defeitos plantados: 5 pegos de primeira. O sexto, sem a trava que só deixa passar leitura, passava; com 2 casos novos,
    também é pego.
- **Não verificado:** nada
- **Docs atualizadas:** 09 · 11

### Documentação e apresentações com a migração do Power BI
- **O que mudou:**
  - README: o fluxograma ganhou a caixa da migração, do Power BI para AI/BI, React e HTML;
  - playbook (M8), spec 2.10 e passo a passo (E6): a migração entra como opção, sem tarefa nem gate novo;
  - trilha (fase 36), guia 06, manual do cliente e guia 10;
  - as 5 apresentações: a migração, sempre com o aviso de que falta um relatório real. Duas ainda diziam que a v1.8.0 estava em preparo.
- **Por quê:** pedido do dono.
- **Onde:** `README.md`, `docs/`, `specs/aplicar-base-bruta/` e as apresentações no Claude.
- **Conferência:** fluxograma desenhado sem erro; os 9 slides mudados vistos no Chrome, sem texto cortado; links conferidos.
- **Não verificado:** a leitura das apresentações por cada público (P48)
- **Docs atualizadas:** README · 01 (fase 36) · 02 (M8) · 04 · 05 · 06 · 08 · 10 · spec

### Migrar um relatório do Power BI a partir do link ou do arquivo
- **O que mudou:**
  - módulo novo que lê um relatório do Power BI (link, `.pbix`, `.pbit` ou `.pbip`), levanta a linhagem e o modelo
    semântico, traduz o DAX para SQL do Databricks e refaz o relatório em AI/BI, React (AppKit) e HTML;
  - matriz de prós e contras com cinco opções, incluídas o `/importBI` oficial e manter o Power BI, e uma recomendação;
  - o que não traduz com certeza vira pendência; a resposta do agente entra marcada para conferência;
  - três portas: a skill `/migrar-powerbi`, o comando e uma caixa na tela do estúdio. Há um guia de teste para outra empresa.
- **Por quê:** pedido do dono, para testar com outros relatórios.
- **Onde:** `powerbi_migracao/` (novo), `.agents/skills/migrar-powerbi/` e as cópias, `paineis_html/estudio_powerbi.py`
  (novo), `paineis_html/estudio.py` e `estudio/tela.html`.
- **Conferência:**
  - `migrar.py testar` 60 de 60, sem rede; `estudio.py testar` 170 de 170 (eram 163);
  - as 51 medidas do Power BI do projeto: 11.679 valores com dados fictícios, comparados com uma conta à parte, 0 diferentes;
  - os dois relatórios do projeto (36 e 48 visuais) convertidos sem troca, e os painéis AI/BI sem erro no validador;
  - o HTML aberto no Chrome, nas 4 páginas, com filtro e no celular; o envio de um `.pbit` pela tela do estúdio.
- **Não verificado:**
  - um `.pbix` real e um link real: só foram simulados;
  - as consultas no warehouse e a comparação com um Power BI de verdade;
  - o app React num projeto do AppKit (só a checagem de tipos à parte, que não resolve o import do CSS) e o painel AI/BI criado no workspace;
  - a skill no Copilot e no Codex.
- **Docs atualizadas:** README · AGENTS · manual do estúdio · 09 · 11 · docs/README

### Recriar uma view não traz mais a descrição antiga da coluna
- **O que mudou:** `garantir_view` deixa valer a descrição que vem no DDL. Antes, ao recriar a view, ela devolvia as
  descrições guardadas por cima das novas. Coluna que o DDL não descreve, tags e Wiki continuam voltando como antes.
- **Por quê:** pedido do dono, depois do defeito visto na visão `execucoes_job` do piloto.
- **Onde:** `carga_diaria/views_preservadas.py`, os notebooks 25, 35 e 37 gerados de novo e o teste
  `carga_diaria/ensaios/descricoes_views.py`, que roda em todo push (`.github/workflows/ci.yml`).
- **Conferência:**
  - o teste, sem rede, reprovou a função antiga (7 de 9) e passa com a nova (9 de 9). Ele também confere que os três
    notebooks levam a função de hoje;
  - nos DDLs reais da carga, as 58 colunas descritas foram reconhecidas (24 na `fact_baixa`, 14 e 20 nas visões do fechamento);
  - o workspace comparado com o código pela API, sem warehouse: 69 de 449 descrições diferentes, todas em
    `pos_venda.finops` (67 na `focus_custo_uso`, 1 na `uso_consultas_diario` e 1 na `uso_jobs_diario`). As 58 da gold estão iguais.
  - deploy do `carga_diaria` no mesmo dia, com o sim do dono e sem executar o job: os 3 notebooks no workspace iguais ao
    repositório, agenda e 10 tarefas iguais às de antes (só entrou o número de deploy do CLI), 0 de 11 bundles com deriva.
  - as 69 descrições do FinOps gravadas no mesmo dia, com o sim do dono: 0 de 391 diferentes do código; definição, dono,
    colunas e as 12 tags iguais às de antes. Duas estavam erradas: `PrincipalId` e `RequesterDetails` diziam que a coluna
    era nula, e desde a C34 ela traz quem rodou. O `aplicar` do FinOps não as corrigiria, porque a definição é a mesma.
- **Não verificado:**
  - mudar só a descrição no DDL, sem mudar a consulta, ainda devolve "igual" e não chega à view;
  - a função nova numa execução da carga: a primeira é a de 18/12, às 05:00, e a função só age se alguma view mudar.
- **Docs atualizadas:** nenhuma

### Estúdio de painéis: entrar no Databricks pelo navegador
- **O que mudou:**
  - botão "Entrar no Databricks" na tela. A pessoa cola o endereço do workspace, faz o login na página do Databricks e
    passa a ler com o próprio acesso. A tela mostra a conta, deixa escolher o warehouse, cancelar, trocar de conta e sair;
  - perfil e warehouse deixaram de ser fixos no estúdio. O login fica num perfil só dele, `estudio-paineis`, e os outros
    perfis da máquina não mudam. O bot do Teams segue com a conta do servidor;
  - trocar de conta ou sair apaga da memória o que a conta anterior consultou.
- **Por quê:** ideia do dono, para ser mais simples: antes, o login pedia um comando no terminal.
- **Onde:** `paineis_html/estudio_login.py` (novo), `estudio.py`, `estudio_entrega.py`, `estudio_genie.py` e `estudio/tela.html`.
- **Conferência:**
  - `estudio.py testar` 163 de 163 (eram 147), sem rede;
  - a tela percorrida no Chrome com um CLI simulado: sem conta, endereço recusado, entrando, dentro, outro warehouse,
    cancelado e saída, sem erro de JavaScript nem sobra lateral no celular;
  - com o CLI real: a tela reconheceu a conta do projeto, o warehouse e o espaço da Genie, só pela API; o comando de login
    chegou ao endereço da página sem perguntar nada no terminal.
- **Não verificado:**
  - o login real até o fim pelo botão: falta uma pessoa fazer na página do Databricks;
  - duas contas reais, uma conta sem acesso aos dados, e Windows;
  - sem o Databricks CLI instalado, o botão não funciona: a tela avisa.
- **Docs atualizadas:** manual do estúdio · README de paineis_html · 09 · docs/README

### Visão `execucoes_job` do piloto atualizada no workspace
- **O que mudou:** a visão de sustentação do piloto de crédito passou à forma que já estava no código: com o parâmetro
  `proximo`, a execução conta 1 dia processado. Só ela foi recriada.
- **Por quê:** pedido do dono. Era a pendência registrada na v1.8.0.
- **Onde:** `catalogo_piloto.sustentacao.execucoes_job` (apelido).
- **Conferência:**
  - antes, 14 das 15 visões iguais ao código, e só esta diferente; depois, definição e 22 descrições iguais ao código;
  - as mesmas 16 execuções, com a mesma assinatura das colunas; dono e permissões iguais (ela não tinha tag nem Wiki);
  - as 7 visões conferidas em volta dela respondem.
- **Não verificado:**
  - o ramo novo com dado: nenhuma execução do piloto usa `proximo`, então `dias_processados` continua nulo;
  - `garantir_view`, quando recebia um `ddl` com descrições novas, devolvia as antigas por cima. Aconteceu aqui numa coluna,
    corrigida à mão. A função foi corrigida no mesmo dia, na entrada "Recriar uma view não traz mais a descrição antiga".
- **Docs atualizadas:** VERSOES

### Versão v1.8.0 publicada: tag e release no GitHub
- **O que mudou:** tag anotada `v1.8.0` no commit `05ab88d` e release com as notas da versão. As frases "em preparo" e
  "esperam o sim do dono" saíram dos documentos.
- **Por quê:** pedido do dono ("Sim, cria as duas").
- **Onde:** GitHub, `docs/VERSOES.md`, `docs/README.md` e `README.md`.
- **Conferência:**
  - a tag remota aponta para `05ab88d`, com o CI 49957872499 verde; a release está publicada e marcada como a mais recente; os
    links das notas abrem (200);
  - a carga de 17/12, às 05:00 (run 428297882992417, pela agenda), terminou com as 10 tarefas em sucesso, na primeira
    tentativa. Era a primeira com o notebook novo, pendente na entrada de 16/12.
- **Não verificado:**
  - o log da carga não foi lido: sei que ela terminou bem, e não se a descrição automática chegou a agir numa coluna nova;
  - a página `VERSOES.md` dentro da tag ainda diz "preparada": o acerto veio depois dela. As notas da release estão certas.
- **Docs atualizadas:** VERSOES · docs/README · README

## 16/12/2026

### Três bundles implantados, fluxograma do projeto no README e documentação em dia com a v1.8.0
- **O que mudou:**
  - deploy de `carga_diaria`, `sustentacao` e `dominios/piloto_credito`, que estavam atrasados. Nenhum job foi executado;
  - README: fluxograma do projeto, da origem até quem usa, com o que confere cada trecho; pastas e versões em dia;
  - playbook (M4, M7, M8 e o roteiro), spec 2.9 com o passo a passo, guia 06, guia 10 e trilha (fase 35) com os painéis a
    partir de um pedido. No spec, é opção: tarefas e gates não mudaram;
  - manual do cliente: as 7 perguntas passaram a trazer a resposta em vigor. Um especialista simulado respondeu e o dono
    aprovou em 09/12; falta uma pessoa do financeiro confirmar;
  - cinco apresentações em dia no Claude, ainda privadas do dono. Quatro ganharam um slide sobre o painel a partir de um pedido.
- **Por quê:** pedidos do dono: implantar os três e pôr a documentação em dia.
- **Onde:** `README.md`, `docs/`, `specs/aplicar-base-bruta/` e as apresentações da seção 13 do manual do cliente.
- **Conferência:**
  - agendas iguais às de antes; `deriva_deploy.py verificar`: 0 de 11 bundles com deriva; `paineis.py api`: 9 painéis, 0 erros
    e 0 avisos; o notebook implantado da gold já tem as descrições;
  - fluxograma desenhado no navegador, sem erro; os slides mudados, desenhados e sem texto cortado;
  - números das apresentações tirados dos arquivos gravados. A Genie saiu de 30 de 30 para 29 de 30, a última rodada (06/12).
- **Não verificado:**
  - a carga com o notebook novo: a primeira é a de 17/12, às 05:00;
  - a visão `execucoes_job` do piloto segue na forma antiga no workspace. O `aplicar` usa o warehouse e não foi pedido; hoje
    não muda número;
  - as apresentações ainda não foram vistas por nenhum dos públicos.
- **Docs atualizadas:** README · trilha (fase 35) · playbook (M4, M7, M8) · spec 2.9 · 06 · 08 · 10 · VERSOES · docs/README

### Versão v1.8.0 preparada: painéis a partir de um pedido em texto livre
- **O que mudou:**
  - notas da v1.8.0 em `docs/VERSOES.md`, ainda sem tag, release nem deploy;
  - a camada React baixada do estúdio foi compilada pela primeira vez. O `LEIA.md` que vai nela agora pede o `npm`: sem isso,
    o CLI procura o `pnpm` e para em máquina que não o tem;
  - painéis com a Genie: saldo por mês avisa que o mês mais recente pode não ter fechado, e o topo diz "Consultado em", e não
    "Dados de";
  - `governanca/tags_inventario.json` lido de novo, com o app `painel-carteira`.
- **Por quê:** pedido do dono para fechar a primeira versão do estúdio e do bot.
- **Onde:** `paineis_html/estudio.py`, `estudio_genie.py` e `estudio_marca.py`. No workspace, só leitura pela API.
- **Conferência:**
  - 21 zips do estúdio sobre um projeto do `apps init` (AppKit 0.84): os 4 layouts com todas as formas de gráfico, um com
    marca e quatro no formato da Genie, com acento e espaço nos nomes das colunas. `tsc` com 0 erros nos arquivos do painel em
    todos, e um erro plantado foi acusado;
  - `vite build` ok em dois deles; um foi aberto no navegador com respostas simuladas: as duas abas desenham, sem erro;
  - `estudio.py testar`: 147 de 147, 3 deles novos;
  - `paineis.py api`: 9 painéis, 0 erros e 2 avisos; `deriva_deploy.py verificar`: 3 de 11 bundles com deriva.
- **Não verificado:**
  - a camada baixada do estúdio com dado real. O app do mesmo gerador já roda no workspace (`painel-carteira`);
  - o `npm run build` inteiro, que gera os tipos no warehouse; o `eslint` do AppKit aponta 3 erros de estilo;
  - os três deploys atrasados: `carga_diaria`, `sustentacao` e `dominios/piloto_credito`.
- **Docs atualizadas:** `docs/VERSOES.md` · docs/README (Situação) · 09 · `paineis_html/README.md`

### Bot do Teams testado com a Genie real, e uma nota falsa corrigida nos painéis
- **O que mudou:**
  - painéis do estúdio e cartão: a nota "Registros sem produto não entram" saía mesmo quando a metric view já troca o vazio por
    "Produto não identificado" e nada some. Agora a nota só sai quando o filtro esconde registro de verdade;
  - cartão: mês da Genie aparece como 12/2026, e não 2026-12-01; a data é a da consulta, e diz isso; a nota do gráfico vai junto.
- **Por quê:** pedido do dono para testar o bot com a Genie real. O teste mostrou os três pontos.
- **Onde:** `paineis_html/estudio_genie.py` (`sem_vazio`) e `paineis_html/estudio_teams.py`. No workspace, só leitura.
- **Conferência:**
  - seis pedidos na simulação, com 10 perguntas à Genie: 8 viraram painel; a previsão do tempo e o nome com CPF foram recusados;
  - contra a consulta direta às visões de base: os 9 saldos de fechamento, os 5 valores recuperados, a quantidade de
    pendências (275.367) e os 9 percentuais por produto são iguais;
  - tempo: de 18 a 19 segundos com uma pergunta, 46 com duas e 61 com três;
  - `estudio.py testar`: 144 de 144, 2 deles novos; os casos do bot passaram no GitHub (CI 49949807039).
- **Não verificado:** o bot num Teams, num Azure Bot e num servidor de verdade. O topo do painel ainda diz "Dados de" com a
  data da consulta; a frase é do `painel_html.py`, que outra sessão está mudando.
- **Docs atualizadas:** `paineis_html/teams/README.md` · 09

### Bot do Teams que devolve o link do painel, como opção
- **O que mudou:**
  - `paineis_html/estudio_teams.py` (novo): a pessoa escreve o pedido e recebe um cartão com os números, um gráfico e o link do
    painel. Usa o motor e as checagens do estúdio e o SDK atual da Microsoft para o Teams;
  - `simular` abre a conversa no navegador, sem Teams nem Azure; `pacote` gera o arquivo de instalação, fora do Git;
  - o bot só atende uma lista de pessoas, em conversa individual. O link vale por um dia e só abre para quem pediu;
  - "Como entregar" diz que o bot existe e o que falta. Com o Teams marcado, ele vem logo depois do app oficial.
- **Por quê:** pedido do dono. Nenhuma solução pronta devolve painel. Os dois bots de exemplo usam o Bot Framework em Python,
  que a Microsoft arquivou, e não serviram de base.
- **Onde:** `paineis_html/estudio_teams.py`, `paineis_html/teams/` e `estudio_entrega.py`. No workspace, só leitura pela API.
- **Conferência:**
  - `estudio.py testar`: 142 de 142, 21 deles do bot;
  - `estudio_teams.py testar_sdk`: 13 de 13, com o SDK 2.3.0 e um servidor local no lugar do Teams: mensagem sem assinatura
    recusada, cartão entregue, link fechado para outra pessoa. O teste pegou o link que não lia o login, já corrigido;
  - manifesto do pacote válido no esquema oficial 1.25 da Microsoft;
  - simulação usada no navegador, no tamanho de computador e de celular, com o link aberto.
- **Não verificado:** o bot num Teams, num Azure Bot e num App Service de verdade (pede registro e admin); o desenho do
  cartão no Teams; `testar_sdk` não roda no CI. O bot com a Genie real foi testado depois (entrada acima).
- **Docs atualizadas:** `paineis_html/teams/README.md` (novo) · `MANUAL.md` · `paineis_html/README.md` · `PAINEL_HTML.md` (seção 9) · 09 · AGENTS

### CI: o teste do estúdio de painéis roda em todo push
- **O que mudou:** o job `verificacoes` roda `paineis_html/estudio.py testar` logo depois do `painel_html.py testar`. O
  teste cobre a tela, a Genie, a marca, a entrega e a porta ocupada, com a Genie, o warehouse e a API simulados.
- **Por quê:** pedido do dono. Até aqui, o teste só rodava à mão.
- **Onde:** `.github/workflows/ci.yml`.
- **Conferência:** numa cópia limpa, com Python 3.12, sem o Databricks CLI e só com as bibliotecas do CI: 121 de 121, três
  vezes seguidas. Com um limite do código trocado de propósito, o comando sai com erro. No Linux do GitHub, a primeira
  execução (CI 49945776717) deu 121 de 121, com os quatro casos de porta ocupada.
- **Não verificado:** nada.
- **Docs atualizadas:** 09 (painel HTML)

### Estúdio de painéis: a Genie como opção na tela, e as opções dos repositórios em "Como entregar"
- **O que mudou:**
  - a origem dos dados se escolhe na tela: fictícios ou Databricks, pela Genie. Antes, só reiniciando com `--genie`. Trocar
    a origem recomeça o painel;
  - "Como entregar" pergunta se as pessoas vão ver o painel ou fazer perguntas. Para perguntas, seis opções novas: Genie no
    Databricks, app oficial no Teams, Genie num site, app próprio, bot próprio e conversa com conta técnica;
  - cada opção mostra os projetos de `databrickslabs` e `databricks-solutions` que servem de partida.
- **Por quê:** pedido do dono ("quero a opção com genie e outras que tenha nos links enviados").
- **Onde:** `paineis_html/` e `PAINEL_HTML.md` (seção 9). No workspace, uma pergunta à Genie e leituras pela API.
- **Conferência:** `estudio.py testar` 121 de 121; na tela, uma pergunta real ("saldo de fechamento por mês", 9 linhas),
  as opções de conversa com o acesso real e a volta aos dados fictícios.
- **Não verificado:** nenhum dos projetos foi instalado (só o README foi lido); o app oficial do Teams neste workspace; as
  opções de conversa num site e o bot que devolve painel continuam a construir.
- **Docs atualizadas:** `paineis_html/MANUAL.md` · `paineis_html/README.md` · `PAINEL_HTML.md` (seção 9) · 09 · AGENTS

### Estúdio de painéis: endereço livre, marca da empresa, como entregar e manual; pesquisa do Teams
- **O que mudou:**
  - `servir` confere se o endereço já está em uso, usa o próximo livre e avisa. Porta escolhida e ocupada não é trocada;
  - a tela aceita a marca da empresa (logo, cores, cores proibidas, fontes e regras), só na memória;
  - "Como entregar" lê o acesso da pessoa e recomenda HTML, Databricks App, AI/BI ou React + BFF, com o que falta e a
    quem pedir;
  - manual de uso com o desenho do fluxo (`paineis_html/MANUAL.md`) e a seção 9 do `PAINEL_HTML.md`, sobre o Teams.
- **Por quê:** pedido do dono em 16/12.
- **Onde:** `paineis_html/` (`estudio_marca.py` e `estudio_entrega.py`, novos). No workspace, só leitura pela API, sem
  warehouse. Nenhum objeto mudou.
- **Conferência:**
  - `estudio.py testar`: 112 de 112, 42 deles novos;
  - dois estúdios abertos ao mesmo tempo: o segundo foi para a 8788; `servir 8931` ocupada parou e sugeriu a 8932;
  - a tela usada no navegador, no tamanho de computador e de celular, com marca e logo fictícios;
  - acesso real lido: 3 de 3 apps em uso, então a recomendação para colegas é a página nova no `painel-carteira`;
  - `painel_html.py` não mudou.
- **Não verificado:**
  - nada foi ligado ao Teams, e nenhum painel foi aberto dentro dele;
  - uma marca real e a recomendação num workspace com outro acesso (só simulada nos testes);
  - a camada React com a marca compilando. Ela traz o logo e as regras numa pasta, mas a página ainda não mostra o logo;
  - o teste do estúdio não rodava no CI nesta entrega; passou a rodar no mesmo dia (entrada acima).
- **Docs atualizadas:** `paineis_html/MANUAL.md` (novo) · `paineis_html/README.md` · `PAINEL_HTML.md` (seção 9) · README ·
  docs/README (Situação) · 09 · AGENTS

### Recuperação por corte: mês, acumulado e janelas de 7 e 30 dias fecham no período da carteira
- **O que mudou:** em `mv_recuperacao`, `Valor recuperado no mês`, `no mês anterior`, `acumulado no mês`, `acumulado no ano`
  e `nos 7` e `nos 30 dias anteriores` contam até o último dia da carteira, e não até a última baixa de cada corte. As
  médias diárias e a variação mensal seguem essas medidas. A view ganhou nove medidas de apoio: o último dia de baixa da
  carteira e oito "Auxiliar".
- **Por quê:** mesmo defeito do saldo de fechamento (L153), corrigido a pedido do dono ("Sim, corrige").
- **Onde:** `governanca/gerar_ontologia_sql.py` e, no workspace, só essa metric view, por `ALTER VIEW`: tags, comentário,
  dono e permissões iguais. A view de ensaio foi apagada.
- **Conferência:**
  - 33 consultas antes e depois: total, por dia, por mês e por ano sem nenhuma mudança;
  - conta à parte, em Python, sobre as baixas: com quatro cortes juntos, 1.426 valores errados e 448 vazios antes; depois,
    nenhum errado em 6.372, com 351 vazios (só 7 e 30 dias, numa consulta que para em 02/01);
  - exemplo: "Não cadastrada" tinha R$ 9.064,49 nos 7 dias anteriores; o certo é zero, porque a última baixa foi em 08/01;
  - `kpis.py conferir` 38/38, `genie.py validar` 43/43, painéis Analista e Diretoria sem erro e quatro perguntas reais à
    Genie certas, sem usar as medidas auxiliares;
  - dimensão nova fora da lista de cortes para a geração (testado tirando uma).
- **Não verificado:**
  - 7 e 30 dias ficam vazios quando o corte não teve baixa no último dia de um período passado;
  - já era assim e não mudou: filtrar por Mês da baixa corta os dias do mês anterior na janela de 30 dias (agora está na
    descrição), e as medidas de mês e de ano, abertas por dia, trazem só o dia;
  - a avaliação completa da Genie (29 perguntas) não foi refeita. A bateria de 31 consultas, que pede todas as medidas
    juntas, passou de 125 para 217 segundos no ensaio; o tempo dos painéis não foi medido;
  - `auditoria_metadados.json` ainda não lista as medidas novas.
- **Docs atualizadas:** lições (L153)

### Saldo de fechamento por corte: grupo que já zerou fecha em zero
- **O que mudou:** em `mv_carteira_em_aberto`, `Saldo de fechamento`, `Pendências em aberto no fechamento` e `Saldo no
  início do período` passam a valer 0 no corte que não tem saldo no último (ou no primeiro) dia da carteira. Antes, traziam
  o valor do último dia em que o corte existiu. `Variação do saldo no período` e `Variação mensal do saldo` seguem as três.
  A view ganhou cinco medidas de apoio: o último e o primeiro dia da carteira e três "Auxiliar".
- **Por quê:** achado da conferência do estúdio (L153), corrigido a pedido do dono ("Sim, corrige").
- **Onde:** `governanca/gerar_ontologia_sql.py` e, no workspace, só essa metric view, por `ALTER VIEW`, que manteve tags,
  Wiki, dono e permissões. A view de ensaio foi apagada.
- **Conferência:**
  - 24 consultas antes e depois: total, por dia e por mês sem nenhuma mudança; só mudaram cortes sem saldo no dia;
  - fechamento e início por regional, produto, forma de pagamento e motivo iguais à conta feita à parte sobre a
    `posicao_carteira`, em todos os 500 pontos;
  - `kpis.py conferir` 38/38, `genie.py validar` 43/43, painéis Analista e Diretoria sem erro no `conferir`, e quatro
    perguntas reais à Genie certas, sem usar as medidas auxiliares;
  - dimensão nova fora da lista de cortes para a geração (testado tirando uma).
- **Não verificado:**
  - `mv_recuperacao` tem o mesmo comportamento em "acumulado", "7 dias" e "30 dias anteriores" quando aberta por corte:
    em 16/12, "Não cadastrada" contava os 7 dias a partir de 08/01, e não de 17/01. Corrigida na entrada acima;
  - a avaliação completa da Genie (29 perguntas) não foi refeita, e o tempo de consulta não foi medido;
  - `auditoria_metadados.json` ainda não lista as cinco medidas novas;
  - o Power BI calcula o fechamento em DAX próprio e não foi reaberto.
- **Docs atualizadas:** lições (L153) · `paineis_html/README.md` · 09 (painel HTML)

### Estúdio de painéis com a Genie: o pedido em texto livre traz os dados do Databricks
- **O que mudou:** `estudio.py servir --genie` transforma o pedido em até quatro perguntas, a Genie escreve o SQL, e os
  números vêm do warehouse (`paineis_html/estudio_genie.py`, novo). O SQL só roda se for de leitura, sem dado pessoal e
  com as fontes do espaço do analista. Saldo somado entre dias é recusado. Sem `--genie`, tudo continua fictício.
- **Por quê:** pedido do dono ("Sim, liga a Genie"), com o gasto de cota aprovado.
- **Onde:** `paineis_html/`. No workspace, só leitura: perguntas ao espaço do analista e consultas. Nenhum objeto mudou.
- **Conferência:**
  - `estudio.py testar`: 70 de 70, 35 deles do modo Genie, com a Genie e o warehouse simulados;
  - sete travas tiradas uma a uma: cinco pegas. As outras duas (só leitura e dado pessoal) têm uma segunda barreira no
    `consultar` do `painel_html.py`, que recusou no lugar delas;
  - sete perguntas reais (fechamento por mês e por regional, saldo por faixa e por produto, ticket médio, recuperação
    por mês e forma de pagamento, taxa por safra) comparadas com SQL escrito à parte sobre a gold e a silver: todos os
    pontos batem, menos um, de R$ 9,47, que vem da metric view (L153);
  - a tela usada no navegador com dado real: quatro perguntas num painel, galeria, troca de gráfico e pedido recusado
    com sugestões; os quatro layouts com dado real passaram no checador e no `conferir`.
- **Não verificado:**
  - a camada React baixada compilando; ela mostra os códigos sem o rótulo legível;
  - a resposta da Genie varia: a mesma pergunta de "últimos três meses" trouxe ora três, ora quatro meses, porque às
    vezes ela conta pelo relógio. O painel avisa, não corrige;
  - cota esgotada e limite de perguntas por minuto só foram tratados no código, sem acontecer de verdade;
  - várias pessoas ao mesmo tempo: o estúdio atende uma máquina, com o acesso de quem o abriu;
  - o teste ainda não está no `ci.yml`.
- **Docs atualizadas:** `paineis_html/README.md` · `PAINEL_HTML.md` (H5, fase 2) · lições (L153) · 09 (painel HTML) ·
  docs/README.md (situação) · `AGENTS.md`

### Estúdio de painéis: a tela para pedir em texto livre e escolher o layout (protótipo local)
- **O que mudou:** `paineis_html/estudio.py` (novo) abre uma tela local em que a pessoa escreve o que quer ver, escolhe
  entre quatro layouts, troca a forma, o tamanho e a ordem de cada gráfico e baixa o HTML, a camada do app React ou o
  `painel.yml`. O desenho, o checador e a camada React continuam os do `painel_html.py`, que não mudou.
- **Por quê:** pedido do dono. Nenhum repositório da databricks-solutions nem da databrickslabs entrega a tela completa
  (texto livre, dado do Databricks e escolha de layout); o mais próximo é o `genie-visualization-interface`.
- **Onde:** `paineis_html/estudio.py`, `paineis_html/estudio/biblioteca.yml` e `paineis_html/estudio/tela.html`. Nada
  mudou no workspace e nenhuma cota foi gasta.
- **Conferência:**
  - `estudio.py testar`: 35 de 35, com todas as formas de todos os gráficos nos quatro layouts pelo checador, a
    conferência dos números em cada layout, SQL vindo do navegador ignorado e outro site recusado;
  - a tela usada no navegador do app: pedido, galeria, troca de forma, tamanho, ordem, tirar gráfico, pedido recusado,
    celular (375 px) e modo escuro;
  - um `painel.yml` baixado passou no `checar`, no `desenhar` e no `conferir` do `painel_html.py`.
- **Não verificado:**
  - dado real e Genie: o texto é entendido por palavras, em cinco assuntos, e período ou filtro não é aplicado;
  - a camada React baixada compilando com os gráficos trocados (o zip foi gerado, o app não foi montado);
  - o teste novo ainda não está no `ci.yml`;
  - Safari e Firefox; a tela com leitor de tela.
- **Docs atualizadas:** `paineis_html/README.md` · `PAINEL_HTML.md` (fase H5) · 09 (painel HTML) · docs/README.md
  (situação) · `AGENTS.md`

### Coluna nova de dimensão nasce com a descrição, e o contrato com as 7 da `dim_data`
- **O que mudou:**
  - `carga_diaria/gerar_carga.py`: o notebook `20_gold_dims` leva os textos de `governanca/descricoes_colunas.py` e os
    põe no `ALTER TABLE ... ADD COLUMNS`. A dimensão criada do zero também ganha a descrição de cada coluna;
  - coluna fora do dicionário entra assim mesmo, para a carga não parar, e sai em `sem_descricao` no resultado da tarefa;
  - `carga_diaria/ensaios/descricao_coluna_nova.py` (novo): roda o notebook gerado com um spark falso, sem rede;
  - o contrato da gold foi lido de novo pela API, sem warehouse, e gerado com as 7 descrições de 16/12.
- **Por quê:** as 7 colunas de 13/12 nasceram sem descrição, e nada no código impedia a repetição (L152).
- **Onde:** os arquivos acima, `carga_diaria/src/notebooks/20_gold_dims.py`, `contratos/metadados_gold.json` e
  `contratos/pos_venda_gold.odcs.yaml`. Nada mudou no workspace: só leitura de metadados, sem deploy.
- **Conferência:**
  - `descricao_coluna_nova.py testar`: antes da mudança, 6 dos 7 casos reprovaram; depois, 7 de 7, e os 4 defeitos
    plantados foram pegos;
  - `contratos.py ler --api`: 20 tabelas e 312 colunas, nenhuma sem descrição; a diferença são só as 7 da `dim_data`;
  - `contratos.py gerar`: 123 regras, válido no esquema oficial; a conferência diária (`contrato_diario.py`) não mudou;
  - numa cópia do repositório fora do worktree: os 14 passos sem rede do `ci.yml` sem falha, `validar_docs.py` com
    "documentação ok" e o teste novo aprovado; `mutantes.py checar` com 101 de 101 pegos.
- **Não verificado:**
  - o notebook novo no workspace: falta o `bundle deploy` da carga, que espera o sim do dono. Até lá, a carga das 05:00
    roda a versão antiga;
  - o `ALTER TABLE` com `COMMENT` e `AFTER` juntos num Spark de verdade: o teste confere o texto do comando;
  - o teste novo ainda não está no `ci.yml`;
  - as outras camadas (bronze e silver), que não passam por esse notebook.
- **Docs atualizadas:** lições (L152) · 09 (carga e contrato) · docs/README.md (situação) · `carga_diaria/README.md`

### Quadro de maturidade refeito: um falso positivo de dado pessoal e 7 colunas sem descrição
- **O que mudou:**
  - `governanca/padroes_pii.py`: `nome_feriado` (nome exato) entrou nas exceções, com 2 casos de teste. O SQL da
    conformidade (N1 e N0) foi gerado de novo.
  - No workspace, com o sim do dono ("Sim, corrige tudo"): as 7 colunas do calendário da `pos_venda.gold.dim_data`
    ganharam a descrição do dicionário, e a visão `pos_venda.conformidade.colunas` foi recriada com a regra nova.
  - A auditoria de metadados, o `conferir` dos painéis e o quadro de maturidade foram refeitos.
- **Por quê:** com as evidências gravadas, o catálogo caía de 2 para 0 e os painéis, de 3 para 2. Causas:
  - `nome_feriado`, coluna de 13/12, casava com o padrão de nome de pessoa (falso positivo);
  - as 7 colunas de 13/12 nasceram sem descrição, e o dicionário não foi aplicado (falha real, L152);
  - o C02 do `ds_alerta` vinha de um `conferir` anterior à exceção que entrou no código em 15/12 (relatório velho).
- **Onde:** `governanca/padroes_pii.py`, `conformidade/conformidade.sql` e `conformidade_n0.sql`,
  `governanca/auditoria_metadados.json`, `governanca/paineis/`, `governanca/maturidade/`; `gold.dim_data` (só comentários)
  e `conformidade.colunas`.
- **Conferência:**
  - `padroes_pii.py testar`: o caso novo reprovou antes da correção; depois, 14/14;
  - prévia só de leitura antes de aplicar: só a visão `colunas` mudava, e ela não tinha tags a perder;
  - `conformidade.pendencias`: a LGPD01 de `nome_feriado` e as 7 DOC03 da `dim_data` sumiram;
  - auditoria: 2.440 de 2.440 colunas principais descritas, 0 coluna pessoal sem tag;
  - `paineis.py conferir --api --executar-widgets`: 9 painéis, 0 erros e 4 avisos já conhecidos, em 34 min 48 s;
  - `maturidade.py avaliar`: catálogo no 2 e painéis no 3, os mesmos níveis de 09/12;
  - CI no GitHub, depois do push do `380f2e6`
    ([execução](https://github.com/gustocezar/databricks_estudo/actions/runs/49876995784)): verde, com 101 de 101
    mutantes pegos.
- **Não verificado:**
  - a próxima carga diária com as descrições gravadas. O `INSERT OVERWRITE` da carga já manteve as das outras colunas;
  - a carga continua criando coluna nova sem descrição: corrigido no código na entrada acima, sem deploy;
  - 13 colunas de `conformidade.dqx_contrato_diario` seguem sem descrição (DOC03). Ficam fora dos schemas principais e
    não contam no quadro.
- **Docs atualizadas:** lições (L152) · framework (P53) · 09 (painéis e maturidade) · docs/README.md (situação)

### Mutantes nos módulos, na maturidade e no Outcome Brief: 101 de 101 pegos
- **O que mudou:**
  - `governanca/mutantes.py`: 81 mutantes novos, em `modulos.py` (21), `maturidade.py` (41) e `noturno/brief.py` (19).
  - Casos novos nos três `testar`. Na maturidade, cada critério é medido com uma fonte boa e com fontes estragadas.
  - Defeitos achados e corrigidos:
    - `modulos.py checar` quebrava com `KeyError` numa capacidade sem fornecedor, em vez de listar a falha;
    - `maturidade.py` aceitava como "sem erro" uma conferência com 0 painéis;
    - `maturidade.py` descartava todos os painéis ao rodar num worktree, porque olhava `.claude` no caminho absoluto;
    - o caso "sem P0 não atende" passava sem ler catálogo nenhum.
- **Por quê:** eram os outros portões que a entrega anterior deixou em "Não verificado".
- **Onde:** `governanca/mutantes.py`, `governanca/modulos.py`, `governanca/maturidade.py` e `noturno/brief.py`. Nada mudou
  no workspace.
- **Conferência:**
  - primeira rodada, com 78 mutantes novos e os testes antigos: 25 pegos e 53 vivos;
  - depois: `mutantes.py checar` com 101 de 101 pegos, em cerca de 15 s, e `mutantes.py testar` com 0 falhas;
  - `modulos.py testar` 35/35, `brief.py testar` 23/23 e `maturidade.py testar` sem falha;
  - os passos sem rede do `ci.yml` em Python, rodados numa cópia do repositório: 0 falhas;
  - CI no GitHub, depois do push do `fff580e`
    ([execução](https://github.com/gustocezar/databricks_estudo/actions/runs/49861901333)): verde, com 101 de 101
    mutantes pegos.
- **Não verificado:**
  - as travas sem mutante na lista, e os scripts fora dela (`paineis.py`, `contratos.py`, `kpis.py`, entre outros);
  - uma noite do loop seguindo a regra nova.
- **Docs atualizadas:** lições (L151) · framework (P50 e P53) · 09 (módulos, maturidade e loop) · `AGENTS.md` ·
  `noturno/TASKSPEC.md`

### Mutantes dos portões: os testes agora reprovam um portão afrouxado
- **O que mudou:**
  - `governanca/mutantes.py` (novo) tira uma trava por vez da fábrica, do E9 e do catálogo de qualidade, numa cópia do
    repositório, e exige que o `testar` do script reprove. São 20 mutantes. Mutante que quebra o script, trecho que
    sumiu e teste que já falhava não contam como pegos.
  - 7 casos novos nos testes que deixavam mutante vivo:
    - `fabrica.py`: o código de saída do `status`;
    - `antes_depois.py`: a versão só proposta e o `checar`, inteiro e trava por trava;
    - `gerar_catalogo.py`: o código de saída do `validar`.
  - Regra nova no `AGENTS.md`: quem muda um portão escreve o mutante antes do código.
  - O CI roda `mutantes.py testar` e `checar`, com o sim do dono. O `noturno.py checar` lê os testes do `ci.yml` e
    roda os dois também.
  - `docs/validar_docs.py`: a checagem do "Não verificado" reprovava toda entrada desde 16/12, porque o `(.+)` do
    título, com `re.S`, engolia a entrada. Passou a `([^\n]+)`.
- **Por quê:** é a parte do piloto do Task-Spec recomendada para já (`noturno/TASKSPEC.md`, § 7). As revisões de 14/12
  acharam "pronto sem prova" com os testes passando. O comportamento dos portões não mudou: faltava o teste.
- **Onde:** `governanca/mutantes.py`, `governanca/fabrica.py`, `governanca/antes_depois.py`,
  `regras/catalogo/gerar_catalogo.py`, `docs/validar_docs.py`, `.github/workflows/ci.yml` e `AGENTS.md`. Nada mudou no
  workspace.
- **Conferência:**
  - `mutantes.py checar` antes dos casos novos: 13 de 20 pegos, 6 vivos e 1 com trecho ambíguo, corrigido;
  - depois: 20 de 20 pegos, em cerca de 3 s;
  - `mutantes.py testar`: 0 falhas em 9 casos; `fabrica.py testar` 27/27; `antes_depois.py testar` 28/28;
    `gerar_catalogo.py testar` e `validar` ok; `antes_depois.py checar` com 9 de 9 dimensões.
  - `validar_docs.py`: "documentação ok"; com uma segunda entrada plantada sem o campo, numa cópia, reprova só ela;
  - os passos sem rede do `ci.yml` em Python, rodados numa cópia do repositório: 0 falhas;
  - CI no GitHub, depois do push do `2cb9135`
    ([execução](https://github.com/gustocezar/databricks_estudo/actions/runs/49814765528)): verde, com 20 de 20 mutantes
    pegos e "documentação ok".
- **Não verificado:**
  - no CI, a validação dos bundles e os cenários BDD: pulados, por falta dos segredos do Databricks;
  - as travas sem mutante na lista;
  - uma noite do loop seguindo a regra nova.
- **Docs atualizadas:** lições (L151) · framework (P54) · 09 (fábrica) · `AGENTS.md` · `noturno/TASKSPEC.md`

## 15/12/2026

### Painel interativo em React: R2 (o app implantado, consultando como a pessoa)
- **O que mudou:**
  - O app `painel-carteira` foi implantado com o pedido real. Ocupa a terceira e última vaga de app, com o sim do dono
    nesta data (decisão 4), e usa a política de uso `pos-venda`.
  - O projeto fica fora do Git, em `specs/.local/paineis/carteira_diretoria/app/`, com uma página `/prova` que mostra
    quem executa cada consulta.
  - O gerador ganhou duas correções do que a abertura mostrou:
    - a barra vai com `orientation="vertical"`: no AppKit 0.84, sem ela, a barra de eixo de categoria deita;
    - a barra empilhada recebe as séries prontas: a vertical do 0.84 só empilha área.
  - Mais um teste: 33/33.
  - O `LEIA.md` gerado ganhou "Como implantar".
  - O app novo entrou no perfil `pos-venda` de `governanca/tags_obrigatorias.yml`, e o `AGENTS.md` registra as 3 vagas
    em uso.
  - Lição nova L150.
- **Por quê:** a R2 da seção 8 de `PAINEL_HTML.md`: provar que o front React lê o dado com o acesso de quem abre, e
  não com o de quem publicou.
- **Onde:**
  - `paineis_html/appkit_modelo/PainelPage.tsx` e `paineis_html/painel_html.py`;
  - o exemplo em `paineis_html/exemplos/carteira/appkit/`;
  - `paineis_html/README.md` e `PAINEL_HTML.md`;
  - `governanca/tags_obrigatorias.yml` e `AGENTS.md`;
  - L150 e o quadro 09.
- **Conferência:**
  - Três deploys:
    - o 1º subiu 0 arquivos, porque a pasta é ignorada (L74); a correção foi o `sync.include`;
    - o 2º falhou no build: o `generate-types` rodou como a conta do app, sem `USE CATALOG` em `pos_venda`;
    - o 3º passou, com os tipos gerados na máquina. O app ficou `ACTIVE` e `RUNNING`, com o escopo `sql` e a política
      `pos-venda`.
  - O consentimento OAuth foi dado pelo dono. O warehouse levou cerca de 1 minuto para ligar.
  - A página `/prova`:
    - `current_user()` dá o e-mail da pessoa no `.obo.sql` e o id da conta do app no `.sql`;
    - o quadro por produto dá 10 linhas como a pessoa, e erro como a conta do app.
  - O painel, nas 3 abas: os 4 KPIs (R$ 31,96 mi; 255.378; 63,6%; R$ 40,63 mi) são iguais aos `data-valor` do HTML.
  - `system.query.history` desde 02:00 UTC: 5 consultas do painel `FINISHED` com o usuário da pessoa; com a conta do
    app, `current_user()` `FINISHED` e as 2 leituras do dado `FAILED`.
  - `painel_html.py testar` → 33/33; `tags_obrigatorias.py checar` → 0 falhas.
- **Não verificado:**
  - duas pessoas com acessos diferentes: o workspace só tem uma, então a prova compara a pessoa com a conta do app;
  - o modo escuro do app;
  - os rótulos do eixo de valor da barra deitada (safra) se encostam num cartão estreito;
  - o app para sozinho em 24 horas no Free Edition e não foi religado;
  - os filtros (R3).
- **Docs atualizadas:** `paineis_html/README.md`, `PAINEL_HTML.md` (decisão 4 e R2), `AGENTS.md` (vagas),
  `tags_obrigatorias.yml`, L150 e quadro 09.

### Painel interativo em React: R1 (gerador do app AppKit a partir do `painel.yml`)
- **O que mudou:**
  - `painel_html.py appkit <pasta>` (novo) gera `<pasta>/appkit/`, o mesmo painel como app React do AppKit:
    - um `config/queries/<dataset>.obo.sql` por dataset, com o mesmo SQL e o mesmo checador; o `.obo` faz a consulta
      rodar como a pessoa que abriu o app, com as permissões dela no Unity Catalog;
    - a página `PainelPage.tsx`: abas, KPIs com a ficha, `LineChart` e `BarChart` do AppKit, "ver tabela" e o rodapé
      com o SQL;
    - `formato.ts`, com as mesmas regras de formato, de KPI e de pivô das séries do HTML;
    - `spec.ts`, com as páginas, os widgets e as cores de `marca.json`;
    - `LEIA.md`, com o passo a passo.
  - O modelo da página fica em `paineis_html/appkit_modelo/`.
  - O exemplo ganhou `appkit/`. O pedido real também, em `specs/.local/`, fora do Git.
  - A skill `/painel-html` aponta o comando, e o deploy continua com o sim do dono.
  - O AppKit 0.84 não tem `seriesKey`, então o pivô das séries é feito no React.
- **Por quê:** a R1 da seção 8 de `PAINEL_HTML.md`. O dono quer painéis interativos e governados num front React, e
  a opção A (AppKit, consultando como a pessoa) é a de governança mais forte.
- **Onde:**
  - `paineis_html/painel_html.py` e `paineis_html/appkit_modelo/`;
  - `paineis_html/exemplos/carteira/appkit/`;
  - `paineis_html/README.md`;
  - `.agents/skills/painel-html/SKILL.md` e as cópias;
  - `AGENTS.md`;
  - `PAINEL_HTML.md`;
  - o quadro 09.
- **Conferência:**
  - `painel_html.py testar` → 32/32, incluindo:
    - um `.obo.sql` por dataset com o SQL do `painel.yml`;
    - nenhum número do dado no código React;
    - as cores da marca e a ficha no `spec.ts`;
    - o gerador determinístico;
    - a especificação com erro barrada;
  - `databricks apps init --features=analytics --auth-mode obo --run none` num diretório temporário (AppKit 0.84, local,
    sem deploy), com a camada copiada e a rota `/painel`:
    - `tsc -b tsconfig.client.json` → 0 erros nos arquivos do painel; os 5 erros do `typecheck` são da página de
      exemplo do próprio AppKit, que espera os tipos gerados com o warehouse;
    - `vite build` → ok.
- **Não verificado:**
  - a página aberta com dado, porque precisa do app rodando contra o warehouse (local ou implantado);
  - a governança por pessoa (duas pessoas com acessos diferentes), que é a R2 e ocupa uma vaga de app;
  - o `appkit generate-types` com o warehouse;
  - o modo escuro do AppKit com as cores da marca.
- **Docs atualizadas:** `paineis_html/README.md`, `PAINEL_HTML.md` (R1 feita), `AGENTS.md`, skill `/painel-html` e
  quadro 09.

### Painel interativo com governança num front próprio (React): pesquisa e opções
- **O que mudou:**
  - Seção 8 nova em `referencias/fabrica_agentica/PAINEL_HTML.md`, com cinco opções para o usuário ler os dados do
    Databricks por um front que não é o do Databricks:
    - A: Databricks App com AppKit (React), consultando como a pessoa;
    - B: app React fora do Databricks, com OAuth;
    - C: painel AI/BI embutido para usuários externos;
    - D: o HTML que já existe;
    - E: conversa com a Genie.
  - Para cada opção, a seção diz quem executa a consulta, como fica a governança e quanto cabe no Free Edition.
  - A seção também lista 8 repositórios de partida, o mapa do `painel.yml` para um projeto AppKit, as fases R1 a R3 e
    a decisão 4 do dono (usar a última vaga de app ou ficar fora do Databricks).
- **Por quê:** o dono pediu painéis interativos com governança em outro front, com opções além do HTML, inclusive em
  React.
- **Onde:** `referencias/fabrica_agentica/PAINEL_HTML.md` (seções 6, 7 e 8).
- **Conferência:**
  - os repositórios saíram do catálogo local (`catalogo.json` e `labs.json`, por busca por React, front e
    incorporação);
  - os fatos da Databricks saíram da documentação e dos posts citados em 8.6, lidos em 15/12;
  - `validar_docs` → ok.
- **Não verificado:**
  - nenhuma das opções A, B, C e E foi implantada nem testada;
  - a incorporação de painel no Free Edition não foi confirmada;
  - os limites citados (token de uma hora, 20 carregamentos por segundo, app parado a cada 24 horas) vêm da
    documentação e podem mudar;
  - o AppKit está na v0.
- **Docs atualizadas:** `PAINEL_HTML.md`.

### Painel HTML a partir de um pedido em texto livre: H2 (skill `/painel-html` e o primeiro pedido real)
- **O que mudou:**
  - Skill `/painel-html` nova, com a fonte em `.agents/skills/painel-html/` e as cópias geradas para o Copilot e o
    Claude Code. O pedido percorre 7 passos: entender, criar a pasta fora do Git, especificar, checar, consultar,
    olhar o dado e desenhar, e conferir.
  - `painel_html.py consultar` (novo) roda o SQL de cada dataset no warehouse pelo `sql_util`:
    - aceita só leitura (H13: só `SELECT` ou `WITH`, um comando, sem escrita);
    - barra coluna pessoal no resultado (H06) e mais de 2000 linhas (H14);
    - converte os tipos e grava o `dados.json` com a hora e o hash.
  - O desenho mostra os meses como "jul/26".
  - Decisão do dono em 15/12: os painéis com dado real ficam fora do Git, em `specs/.local/paineis/<nome>/`.
  - O exemplo passou a usar o mesmo SQL do pedido real. Isso corrige a dimensão `Safra de entrada`, que estava
    escrita como `Safra`; deixa o mês da recuperação em curso de fora; tira a safra nula; e troca os rótulos em código
    por texto legível.
- **Por quê:** a H2 do [desenho](../referencias/fabrica_agentica/PAINEL_HTML.md): o agente especifica, o warehouse dá
  o número e o código desenha e confere, igual nas três portas.
- **Onde:**
  - `.agents/skills/painel-html/` (fonte) e as cópias em `.github/skills/` e `.claude/skills/`;
  - `paineis_html/`;
  - `.github/copilot-instructions.md`;
  - `AGENTS.md` (Onde está cada resposta e Fonte × gerado);
  - `referencias/fabrica_agentica/PAINEL_HTML.md`.
- **Conferência:**
  - `painel_html.py testar` → 27/27;
  - pedido real "carteira para a diretoria":
    - `consultar` → 5 datasets (8, 33, 25, 9 e 10 linhas) em cerca de 34 s;
    - `checar` → 0 erros e 0 avisos;
    - `conferir` → ok;
    - as 3 abas conferidas na tela;
  - paridade: a soma do saldo por produto na foto mais recente, R$ 34.296.071,04, é igual à consulta da gold da
    ficha `saldo_em_aberto` (`governanca/kpis.py`);
  - `portas.py checar` → as três portas iguais;
  - `fabrica.py testar` → 26 ok;
  - `validar_docs` → ok;
  - `funcionalidades.py testar` → 0 falhas.
- **Não verificado:**
  - a skill rodada pelo Copilot e pelo Codex (só o Claude Code seguiu os passos, nesta sessão);
  - a paridade com a ficha não é automática na `conferir`: foi uma consulta à parte;
  - o `PARIDADE.md` é de 07/12 e não serve de referência para o dado de hoje;
  - Safari, Firefox, celular e impressão.
- **Docs atualizadas:** `paineis_html/README.md`, `PAINEL_HTML.md` (H2 feita e decisão 3), `AGENTS.md`, instruções do
  Copilot e quadro 09.

### Painel HTML a partir de um pedido em texto livre: H1 (gerador, checador e conferência)
- **O que mudou:**
  - `paineis_html/painel_html.py` (novo), com cinco comandos:
    - `checar` aplica as regras H01 a H12 ao `painel.yml` e ao `dados.json`;
    - `desenhar` gera um HTML autocontido;
    - `conferir` prova que o HTML carrega o `dados.json` (hash) e que cada KPI é a conta refeita do dado;
    - `exemplo` gera o exemplo;
    - `testar` tem 20 casos.
  - O HTML tem abas, cartões de KPI com variação e ficha, gráficos de linha, barra (agrupada e empilhada), barra
    horizontal e tabela, dica ao passar o mouse, a tabela por trás de cada gráfico, modo claro e escuro, as cores de
    `docs/marca/marca.json` e o rodapé com a fonte, o SQL e o hash de cada dataset.
  - Exemplo fictício em `paineis_html/exemplos/carteira/`, com o selo "DADOS FICTÍCIOS".
  - Análise e desenho em `referencias/fabrica_agentica/PAINEL_HTML.md`. Nenhum repositório da databricks-solutions
    nem da databrickslabs gera HTML a partir de um pedido; a busca no código por HTML autocontido não achou nada.
  - O CI roda `painel_html.py testar`.
- **Por quê:** o dono pediu painéis HTML ricos em detalhe a partir de um pedido em texto livre. A H1 é a parte sem
  modelo: o modelo especifica, o warehouse dá os números e o código desenha, então o modelo nunca escreve um número.
- **Onde:** `paineis_html/` (novo), `referencias/fabrica_agentica/PAINEL_HTML.md`, `.github/workflows/ci.yml` e
  `docs/funcionalidades.py`, onde o painel HTML entrou na funcionalidade de consumo, com o 11 e o mapa regerados.
  O primeiro push (`95c746d`) falhou no CI porque a linha nova do 09 não tinha funcionalidade; corrigido no commit
  seguinte.
- **Conferência:**
  - `python3 paineis_html/painel_html.py testar` → 20/20;
  - `checar paineis_html/exemplos/carteira` → 0 erros e 0 avisos;
  - `conferir` → ok;
  - `docs/funcionalidades.py testar` → 0 falhas;
  - as três abas abertas no Chrome sem janela, em claro e escuro, conferidas na tela;
  - no navegador embutido, a dica da barra empilhada mostrou as 5 faixas e o total, e o "ver tabela" mostrou 30
    linhas.
- **Não verificado:**
  - o SQL do exemplo não rodou no warehouse, e os nomes das dimensões das metric views serão conferidos na H2;
  - nenhum pedido real foi conduzido por um agente: a skill `painel-html` é a H2;
  - o HTML não foi aberto no Safari, no Firefox nem no celular;
  - a impressão não foi testada.
- **Docs atualizadas:** `paineis_html/README.md` (novo), `PAINEL_HTML.md` (H1 feita), quadro 09 (linha nova).

### F0 da fábrica agêntica: a porta do Codex, com uma fonte só para as três portas
- **O que mudou:**
  - A fonte das skills passou de `.github/skills/` para `.agents/skills/`, a porta aberta que o Codex lê.
  - O Copilot (`.github/skills/`) e o Claude Code (`.claude/skills/`) recebem **cópias completas geradas**, com a
    marca GERADO. Antes, o Claude Code recebia um ponteiro. As três pastas têm a mesma profundidade, então os links
    relativos valem nas cópias, e nenhum agente precisa seguir um ponteiro.
  - `governanca/portas.py` (novo) tem três comandos:
    - `gerar` escreve as cópias e apaga a cópia de skill que saiu da fonte;
    - `checar` falha se uma cópia difere da fonte ou se existe skill só numa cópia;
    - `testar` tem 11 casos numa pasta temporária.
  - O `validar_docs.py` troca a checagem das duas portas pela das três: usa o `portas.checar` e confere as regras no
    `copilot-instructions.md` e o nome de cada skill no `AGENTS.md`, que é o que o Codex lê.
  - O `fabrica.py testar` passou a conferir a fonte nova e as cópias.
  - O roteiro de prova ganhou a linha do Codex.
- **Por quê:** é a F0 da [análise da fábrica agêntica](../referencias/fabrica_agentica/ANALISE.md) (seção 4.1). O dono
  vai usar o Copilot e o Codex, e o Codex não via nenhuma skill do repositório.
- **Onde:**
  - `.agents/skills/` (fonte);
  - `.github/skills/` e `.claude/skills/` (gerados);
  - `governanca/portas.py`;
  - `docs/validar_docs.py`;
  - `governanca/fabrica.py`;
  - `.github/workflows/ci.yml` (`portas.py testar` e `checar`);
  - `AGENTS.md` (incluindo a tabela Fonte × gerado);
  - `.github/copilot-instructions.md`;
  - guia 06;
  - `docs/funcionalidades.py`;
  - SPEC e `PROVA_COPILOT.md`;
  - `referencias/fabrica_agentica/ANALISE.md` (novo, a análise dos 8 projetos).
- **Conferência:**
  - `python3 governanca/portas.py testar`: 11/11.
  - `portas.py checar`: portas ok.
  - `fabrica.py testar`: 26 ok.
  - `validar_docs.py`: documentação ok, com 2 skills nas três portas.
  - `funcionalidades.py testar`: 0 falhas.
- **Não verificado:**
  - Se o Codex e o Copilot carregam de fato as skills dessas pastas. Os caminhos vêm dos instaladores do whyloom, do
    delivery-graph e do converge, e não de teste nosso. A prova é o roteiro, que espera o dono.
  - Se o Copilot também lê `.agents/skills/` direto. Se ler, ele verá a skill duas vezes, com o mesmo conteúdo.
- **Docs atualizadas:** 09 (Fábrica) · AGENTS.md · guia 06 · SPEC · `PROVA_COPILOT.md` · `copilot-instructions.md`

### O framework igual no Copilot e no Claude Code: skill `/fechar-entrega`, checagem das portas e roteiro de prova
- **O que mudou:**
  - Skill nova `/fechar-entrega`, com a fonte em `.github/skills/` e um ponteiro em `.claude/skills/`. Ela fecha
    qualquer mudança: a entrada do CHANGELOG com **Não verificado**, o inventário, as checagens sem rede e o Outcome
    Brief, conferido por `noturno/brief.py`. O contrato agora mora no repositório, não só nas skills e hooks do Mac do
    dono.
  - O `copilot-instructions.md` cita a skill, o **Não verificado** e o `brief.py validar`.
  - O `noturno/brief.py validar -` lê o bloco da entrada padrão.
  - Uma checagem nova do `docs/validar_docs.py` (no CI) pede três coisas:
    - toda skill de `.github/skills/` tem o ponteiro do Claude Code com o mesmo name e description;
    - nenhuma skill existe só no Claude Code;
    - as 7 regras obrigatórias (`REGRAS_COPILOT`) e o nome de cada skill aparecem nas instruções do Copilot.
  - Roteiro de prova `specs/aplicar-base-bruta/PROVA_COPILOT.md`: 3 provas sem rede para o dono rodar no Copilot (com
    modelo Claude e com outro) e no Claude Code.
- **Por quê:** o dono pediu que o framework rode no Copilot e no Claude. A skill do framework nunca tinha sido
  carregada no Copilot (P54), e o formato de fechamento dependia de ferramentas instaladas só no Mac.
- **Onde:**
  - `.github/skills/fechar-entrega/`;
  - `.claude/skills/fechar-entrega/`;
  - `.claude/skills/aplicar-base-bruta/SKILL.md` (description igual à da fonte);
  - `.github/copilot-instructions.md`;
  - `docs/validar_docs.py`;
  - `noturno/brief.py`;
  - `specs/aplicar-base-bruta/PROVA_COPILOT.md` e SPEC (passo 6);
  - `AGENTS.md`.
- **Conferência:**
  - `python3 docs/validar_docs.py` → documentação ok, com 2 skills nas duas portas e 7 regras no Copilot.
  - A primeira rodada reprovou a description divergente do ponteiro da `aplicar-base-bruta` (achado real, corrigido).
  - Sem o ponteiro da `fechar-entrega`, a checagem reprova. Com "Não verificado" trocado nas instruções do Copilot,
    também reprova. As duas cópias foram restauradas.
  - `brief.py testar` 15/15, `validar -` → Outcome Brief ok, `fabrica.py testar` 26 ok.
- **Não verificado:** as skills carregadas de fato no Copilot (o agente não abre o VS Code). As 3 provas do roteiro
  esperam o dono. Também não verifiquei se um modelo de outro fornecedor segue a `/fechar-entrega`.
- **Docs atualizadas:** 09 (Fábrica, P54) · AGENTS.md · SPEC · `copilot-instructions.md`

### Outcome Brief no relatório noturno e o campo "Não verificado" no CHANGELOG (piloto A do brief-spec)
- **O que mudou:**
  - O relatório da noite passa a fechar com um Outcome Brief: status, ação do dono, até 5 provas, lacunas, próximos
    passos e decisões. Cada prova diz se o agente a viu na rodada (`direct`), se a inferiu (`derived`) ou se outra
    fonte a relatou (`reported`), e diz onde conferir.
  - `noturno/brief.py` (novo) confere o contrato sem depender do CLI brief-spec.
  - `docs/validar_docs.py` reprova o relatório sem o bloco a partir de 16/12.
  - O modelo do CHANGELOG ganhou o campo **Não verificado**, que o `validar_docs.py` exige nas entradas a partir de
    16/12.
- **Por quê:** os achados altos das revisões independentes foram "pronto sem prova". No relatório, a coluna
  "Conferência" não separava o que o agente rodou do que só leu de outra fonte. No CHANGELOG, só o 09 dizia o que
  ficou sem verificar.
- **Onde:**
  - `noturno/brief.py`;
  - `noturno/noites/README.md` (modelo e regras);
  - `noturno/PROMPT.md` (passo 7);
  - `noturno/README.md`;
  - `docs/validar_docs.py`;
  - `.github/workflows/ci.yml` (`brief.py testar`);
  - o modelo do topo deste arquivo;
  - `docs/README.md`;
  - `AGENTS.md`.
- **Conferência:**
  - `python3 noturno/brief.py testar`: 15/15.
  - O exemplo bom, um DONE e um DECIDE deram o mesmo veredito no `brief-spec validate outcome` (0.5.0) e no
    `brief.py`. A regra de "onde conferir" veio do CLI, que reprovou a primeira versão do exemplo.
  - Com a data de início recuada para 15/12 (só em memória), o `validar_docs.py` reprovou as duas coisas: o
    relatório de 15/12 sem o bloco e a entrada do deck sem **Não verificado**.
  - Com a data de 16/12: `documentação ok`.
- **Não verificado:** uma noite real escrevendo o bloco (a primeira é 16/12); se o agente da nuvem marca a base certa
  em cada prova (o validador confere a forma, não a verdade da base).
- **Docs atualizadas:** 09 (Loop noturno) · AGENTS.md · docs/README.md · noturno/README.md

### Piloto do Task-Spec no loop noturno e a regra QUEM com "agente"
- **O que mudou:**
  - Piloto de ponta a ponta do Task-Spec (CLI `taskspec` 3.9.0) com uma tarefa XS,
    `T-20261215-quem-destrava-agente`. A sequência rodou inteira: plano, assinatura HMAC, handoff, trabalho, aceite e
    `eval-audit`. O relato, o custo, o alcance do HMAC e a recomendação estão em `noturno/TASKSPEC.md`.
  - `docs/funcionalidades.py`: a regra `QUEM` passa a reconhecer "agente" na coluna Espera do 09, e o `testar`
    ganhou o caso. Com o `gerar`, a lacuna de Completude por coluna crítica (N56) sai como "agente", e não mais como
    "não anotado". O 11 passa a contar 4 lacunas do agente (eram 3) e 4 não anotadas (eram 5).
  - O `.gitignore` barra uma cópia exportada da chave HMAC e deixa o handoff de fora, porque ele grava o caminho
    absoluto da máquina (L70).
- **Por quê:** o dono quer separar quem faz de quem aceita no loop noturno. As revisões de 14/12 acharam "pronto sem
  prova" duas vezes, na fábrica e no E9. Nenhum item em aberto do backlog era da classe A, por isso o piloto usou um
  defeito do mapa de funcionalidades, só de código e sem rede.
- **Onde:**
  - `docs/funcionalidades.py` e os gerados dele: `docs/11_FUNCIONALIDADES.md` e `docs/funcionalidades/*`;
  - `tasks/` (plano, spec aceita e estado), `.taskspec/config` e `.taskspec/acceptance/`;
  - `noturno/TASKSPEC.md` e `noturno/taskspec_piloto/` (mutantes e recibo do `eval-audit`);
  - `.gitignore`.

  A chave fica em `.git/info/`, fora da árvore. Nada mudou no workspace.
- **Conferência:**
  - `taskspec gate --stamp`: `TIER=1`. Com o escopo editado à mão depois do stamp, o `validate` acusou "HMAC
    mismatch".
  - `taskspec accept`: `ACCEPTED=1`, Tier 1, na base `f38ca2b`.
  - `taskspec eval-audit` com 3 mutantes e 2 repetições: `result: pass`, sem flake. A base e os 3 esboços falham, e
    o código atual passa.
  - Com os gerados regenerados, o `accept` em dry-run dá `ACCEPTANCE_FAILURE=BLAST_RADIUS`. Por isso o `gerar` roda
    depois do aceite.
  - `funcionalidades.py testar`: 0 falhas, depois do `gerar`.
  - Sem verificar: um executor separado (a mesma sessão fez e aceitou), uma noite real com o Task-Spec, o formato
    v4 e o `taskspec` no CI.
- **Docs atualizadas:** `noturno/TASKSPEC.md` (novo) · mapa de funcionalidades (gerado) · nenhuma lição nova

### Apresentação "Pós-venda: visão para o diretor de dados"
- **O que mudou:** a diretoria de dados ganhou um deck novo, com 10 slides de números atuais. O deck está no Claude,
  privado do dono. Os slides cobrem:
  - a entrega em quatro números;
  - a pergunta da diretoria respondida e conferida;
  - o que a v1.7.0 trouxe;
  - a maturidade por pilar;
  - o custo e a operação diária;
  - o antes e depois do piloto de crédito;
  - seis pedidos de decisão;
  - onde está tudo.

  O "Pós-venda: entrega final" (24 slides, números de 04/12) fica como histórico.
- **Por quê:** o deck da diretoria de dados citava contagens de 04/12 (48 práticas, 130 lições). Também não mostrava
  a v1.7.0, a maturidade medida, o caso integrado nem o que espera decisão.
- **Onde:** no artefato do Claude. Cada número sai de um arquivo citado no rodapé do slide:
  - `governanca/caso_integrado/RESPOSTA.md`;
  - `governanca/maturidade/MATURIDADE.md`;
  - `finops/conferencia.json` (12/12);
  - `sustentacao/conferencia.json` (14/12);
  - `specs/piloto_credito/ANTES_DEPOIS.md`;
  - `docs/11_FUNCIONALIDADES.md`;
  - `docs/VERSOES.md`.

  As cores vêm do bloco `apresentacao` de `docs/marca/marca.json`, que não é a marca da empresa. As fontes são Space
  Grotesk e Inter.
- **Conferência:** prévia local no Chrome sem janela, com o mesmo CSS. O conteúdo de todos os slides fica abaixo de
  920 px; o slide mais cheio, o da operação, vai até 888 px. Um ajuste foi feito: o nome de um pilar quebrava a
  linha, e a coluna foi alargada. O deck não foi visto no claude.ai, porque a página pede o login do dono.
- **Docs atualizadas:** manual 08 (seção 13) · framework (P48) · docs/README.md (Entrega por público)

### Três ajustes pequenos dos achados de 14/12: alerta vazio, cores do gráfico de tarefas e semana aberta
- **O que mudou:**
  - `governanca/paineis.py`: o aviso C06 (widget sem linhas) segue a mesma lista `PODE_FICAR_VAZIO` do erro C02. A
    lista ganhou o `ds_alerta` da sustentação do piloto C08; vazio ali é o dia bom, como no pos_venda.
  - `sustentacao/gerar_sustentacao.py`: o `ds_tarefas` dá cor própria às 7 tarefas mais longas e soma as outras em
    "outras" (`MAX_CORES = 8`, no topo). Os dois painéis da sustentação foram gerados de novo: o do pos_venda e o do
    piloto. O SQL do piloto também trouxe uma mudança de 14/12 que faltava gerar: `dias_processados` = 1 com o padrão
    `proximo`.
  - `dqx_studio/painel/aplicar_e_testar.py`: a checagem "quarentena do Studio = quarentena do painel" deixa de fora a
    última semana avaliada pelo Studio, que pode estar aberta. `current_date()` não serve para isso, porque o dado
    sintético anda à frente do calendário.
- **Por quê:** na execução dos widgets de 14/12, os achados C02/C06 do alerta eram falsos e o C08 (10 cores) era real.
  A checagem da semana 8 falhava porque o Studio viu 109 linhas e o painel já tinha 224.
- **Onde:**
  - `governanca/paineis.py`;
  - `sustentacao/gerar_sustentacao.py` e os painéis gerados dele;
  - `dominios/piloto_credito/src/sustentacao/*`;
  - `dqx_studio/painel/aplicar_e_testar.py`.

  Nada mudou no workspace: os painéis novos da sustentação só chegam lá no próximo `bundle deploy`.
- **Conferência:**
  - `paineis.py testar`: 58/58, com o caso novo do C06.
  - `paineis.py checar`: 9 painéis, 0 erros e 0 avisos.
  - `gerar_sustentacao.py testar` no warehouse: ok; o `ds_tarefas` tem 262 linhas.
  - O agrupamento por tarefa dá 8 categorias: silver_lakeflow, gold_dimensoes, portao_regras, ligar_dqx_studio,
    gerar_eventos, gold_fato_snapshot, dq_metricas e outras.
  - `aplicar_e_testar.py --so-testar`: 6 de 6 checagens ok. As semanas 3 a 7 batem (1349, 1556, 144, 3101 e 453
    linhas) e a semana 8 fica de fora.
- **Docs atualizadas:** 09 (Painéis AI/BI) · nenhuma lição nova

## 14/12/2026

### Itens do agente com cota: metas da sustentação, paridade, completude no painel e widgets executados
- **O que mudou:** com o sim do dono, o agente rodou os 4 itens leves que esperavam cota no 09.
  - **Sustentação:** a linha de base da carga chegou às 20 execuções da agenda. A mediana é 14,6 min e o p95 é 17,5
    min, com a base suficiente. A meta de término (06:15) fica com folga.
  - **Paridade da linhagem (P45):** `comparar --executar --dia data_referencia_sk:data_extracao_sk` rodou no ensaio,
    com o par de colunas aprovado pelo dono. Dos 14 pares, 6 são iguais (as dimensões fixas e a `dim_data`). A fato
    tem 1 dia em comum (18/11, divergente) e 241 dias só no existente: a `gold_sql` é o medalhão da primeira versão,
    pausado desde 24/11. Isso é o esperado, não é defeito. A paridade com um modelo novo e atual fica para o C08.
  - **Completude no painel (N56):** a nota de preenchimento chega a quem decide. São uma visão nova,
    `pos_venda.dq.v_painel_completude` (lê `qualidade_central.v_nota_preenchimento`, só o pos_venda), o dataset
    `ds_completude`, um contador ("Menor nota de preenchimento") e uma linha por produto de dados na página "Visão
    geral". As cores são as 6 primeiras séries da paleta do projeto (`docs/marca/marca.json`), em ordem fixa. O filtro
    de dia também passou a valer para o dataset novo.
  - **Widgets executados (`paineis.py conferir --executar-widgets`)** nos 9 painéis: 1 erro e 6 avisos, triados:
    - C02/C06: o dataset e a tabela do alerta vazios (Piloto C08 e pos_venda · Sustentação) são o esperado sem
      ocorrência, não um defeito. A regra deveria aceitar alerta vazio;
    - C07: a variação mensal acima de 100% (máximo 4,16) é legítima, porque o formato de percentual vale acima de 1;
    - C08: o gráfico de tarefas da sustentação tem 10 cores, acima das 8 da skill dataviz. É um achado real, ainda não
      corrigido.
- **Por quê:** fechar as pendências do 09 que só esperavam cota. A nota de completude estava medida, mas ninguém a via.
- **Onde:** `dqx_studio/painel/views_painel.sql`, `gerar_painel.py`, `descricoes_painel.py`, o painel gerado e o
  README; `sustentacao/conferencia.json`; `specs/ensaio_pos_venda_linhagem/COMPARACAO.md` e `comparacao.json`;
  `governanca/paineis/` (API e CONFERIR); no workspace, a visão nova e o deploy do bundle `pos_venda_painel_qualidade`.
- **Conferência:**
  - `sustentacao conferir`: ok (472 execuções, 795 tarefas e 36 updates iguais à tabela de sistema; linha de base 20 =
    min(39, 20));
  - `aplicar_e_testar.py`: a visão nova foi criada e as outras 7 ficaram iguais (tags e Wiki preservadas, L31);
    `ds_completude` respondeu com 728 linhas;
  - uma checagem antiga falhou: "quarentena 100% reprovada no Studio = quarentena do painel". As semanas 3 a 7 batem
    linha a linha. Na semana 8, ainda aberta, o Studio avaliou 109 linhas e o painel já tem 224, porque a avaliação é
    semanal e os dias seguintes já entraram. Não vem desta mudança;
  - `bundle validate` ok e `deploy` com 1 painel alterado;
  - `paineis.py api`: 0 erros e 0 avisos; `conferir --executar-widgets`: o painel de qualidade, com o dataset novo, 0
    achados.
- **Docs atualizadas:** 09 (Sustentação, Linhagem da base, Completude e Painéis AI/BI), o README do painel e o 11
  gerado de novo.

### Triagem da rodada de 14/12 e do relatório externo (Kimi)
- **O que mudou:** `analise_independente/rodada_2026-12-14/TRIAGEM.md` registra, achado por achado:
  - o que o projeto fez com os 2 achados altos do revisor (Codex);
  - a conferência das afirmações do relatório externo do Kimi (6ª edição), que avaliou o `380b62e`, anterior às
    correções;
  - o ponto de corte para a próxima rodada (`3366bfb`).

  Os READMEs da pasta e da rodada apontam para a triagem.
- **Por quê:** a próxima edição do Kimi e a próxima rodada do Codex devem partir das correções, sem reabrir os limites
  já fechados. O relatório do Kimi é do dono e fica fora do repositório; entra só a triagem.
- **Onde:** `analise_independente/rodada_2026-12-14/TRIAGEM.md`, `analise_independente/README.md`, README da rodada.
- **Conferência:**
  - das 9 afirmações do Kimi conferidas no `main`, 8 estão corretas (os 2 limites, já corrigidos; 12 tags; 788
    arquivos com 47.054 linhas de Python e 37.327 de Markdown; host fora dos bundles; `fact_baixa` como visão; base real
    vazia; maturidade 2,8);
  - 1 está errada: diz "qualidade no nível 2", e o quadro dá 3 · gerido;
  - o ajuste do critério do E9 (vigência pela data do dado, P41) está explicado para os dois revisores.
- **Docs atualizadas:** analise_independente.

### Reavaliação de 14/12: fábrica e E9 corrigidos (os 2 achados altos do revisor)
- **O que mudou:** o revisor independente (Codex) publicou a rodada de 14/12 (`380b62e`) com 2 achados de prioridade
  alta. Os dois foram triados um a um, reproduzidos com a contraprova dele no `main` e corrigidos:
  - **Fábrica (P54):**
    - um `TAREFAS.md` sem nenhuma tarefa agora dá `BLOQUEADO` (saída 2), em vez de `PRONTO` com 0 tarefas;
    - uma tarefa aberta só fica de lado quando o Resultado começa por uma dispensa explícita (`DE_LADO`: "não
      rodado", "não feito", "não se aplica", "fora do plano", "de lado"). Outro texto, como "aguardando escolha do
      dono", não dispensa;
    - a tarefa de gate só fica de lado com a D-### do dono registrada em `DECISOES.md`;
    - são 4 casos novos no `testar`.
  - **E9 (`antes_depois.py`):** a qualidade só conta como medida quando cada regra de cada base (o arquivo
    `regras/<base>.yml`) tem um resultado com:
    - a mesma base;
    - uma versão aprovada declarada no catálogo;
    - linhas avaliadas (`regras_sem_medida`).

    Não se exige a versão "vigente na execução", porque a vigência segue a data do dado (P41). No piloto de crédito,
    as v2 de 06/12 avaliaram 0 linhas da janela antiga, e a v1 da mesma regra mediu. São 3 casos novos no `testar`.
- **Por quê:** os achados procedem:
  - a fábrica dava `PRONTO` sem prova, ou com o G0 esperando o dono, e isso quebra a promessa da P54 de falhar
    fechado;
  - o E9 aceitava a execução de outra regra (outra base, outra versão, 0 linhas) como prova.
- **Onde:** `governanca/fabrica.py`, `governanca/antes_depois.py`, a skill `/aplicar-base-bruta`, a P54 e a prova do
  E9 em `docs/04_FRAMEWORK.md`, o 09 e a nota de triagem no README da rodada (o parecer do revisor ficou sem edição).
- **Conferência:**
  - a contraprova publicada pelo revisor, rodada antes da correção, reproduziu os 3 casos (`PRONTO` 0 0; `PRONTO` com
    o G0 de lado; E9 com saída 0 e "1 de 9");
  - depois da correção, a mesma contraprova, com as asserções invertidas, deu `BLOQUEADO`, `ESPERA_DONO` sem nada de
    lado e E9 com saída 1 e "0 de 9";
  - `fabrica.py testar`: 26 de 26;
  - `antes_depois.py testar`: 23 de 23;
  - `status --todas`: ensaio `ARQUIVADA`, crédito e sinistros `PRONTO` (as dispensas reais dos pilotos começam por
    "não rodado" ou "não feito");
  - `checar --dominio`: crédito 9 de 9 e sinistros 1 de 9 com 8 fora do plano, como antes.
- **Docs atualizadas:** framework (P54 e a prova do E9), 09, skill, README da rodada, e o 11 gerado de novo.

### Reavaliação independente da adoção após a v1.7.0

- **O que mudou e por quê.** A revisão da `main` em `7261447` testa a fábrica P54, as correções do aceite de 10/12 e os resultados que sustentam o primeiro piloto real.
- **Onde.** [rodada de 14/12](../analise_independente/rodada_2026-12-14/README.md) e [contraprovas](../analise_independente/rodada_2026-12-14/VERIFICACAO.md).
- **Conferência.** `noturno.py checar` 49/49. O executor obteve 15 arquivos e 124 desfechos esperados. As duas conferências E9 dos pilotos passaram. Num ensaio local, a fábrica declarou G0 pendente como pronto. O E9 aceitou uma regra registrada em outra base e versão, com zero linhas avaliadas. Inventário regenerado.
- **Docs atualizadas.** Índice de análises, Situação, P49 e P54, quadro testado × falta testar e inventário.

### Funcionalidades: o mapa, cada uma a fundo e as lacunas por impacto (docs/11)
- **O que mudou:**
  - `docs/funcionalidades.py` gera, sem rede, três leituras das funcionalidades num lugar só. Ele lê o quadro de
    maturidade, a tabela por bloco do 09 e a lista `FUNCIONALIDADES`:
    - o mapa das 10 funcionalidades;
    - cada uma a fundo: o que faz, onde ver, o nível no quadro e a demonstração;
    - as 32 lacunas em ordem de impacto.
  - As saídas são `docs/11_FUNCIONALIDADES.md`, `docs/funcionalidades/mapa.html` (página com filtro das lacunas, nas
    cores de `docs/marca/marca.json`, ainda não a marca da empresa), `funcionalidades.json` e `demonstracao.json`.
  - O `rodar` executa as 33 demonstrações (os testes sem rede do CI de cada funcionalidade) e grava o resultado e o
    tempo de cada uma.
  - A ordem das lacunas é explícita:
    - primeiro o critério que barra o próximo nível de um pilar (3);
    - depois quem destrava, pela coluna "Espera" do 09: o agente (6), o dono (12), pessoas (7) e o que o 09 não
      anotou (4).
  - O `testar` (16 casos, no CI) confere:
    - o leitor do 09, inclusive a linha com célula partida;
    - a regra de impacto;
    - que toda demonstração é um teste sem rede do CI;
    - que todo pilar e todo bloco do 09 têm funcionalidade;
    - que a página só usa cores da marca;
    - que o 11 está em dia com as fontes.
  - No 09:
    - a linha do score (P51) tinha a célula "Testado" partida em duas (5 colunas), e as duas foram juntadas;
    - a linha do contrato passa a citar a sonda das 06:45 de hoje (run 178684130271849): as 6 tarefas com SUCCESS,
      a primeira `dqx_contrato` pela agenda e o contrato 1.1.0 em uso. As contagens continuam pendentes, porque pedem
      o warehouse.
- **Por quê:** o dono pediu para analisar as funcionalidades nas três formas (por pilar a fundo, pelas lacunas e
  visual), "pq o projeto fica o mais completo possível". O gerador mantém as três em dia a cada mudança do quadro ou
  do 09, em vez de um documento escrito à mão que envelhece.
- **Onde:** `docs/funcionalidades.py`, `docs/11_FUNCIONALIDADES.md`, `docs/funcionalidades/`,
  `docs/09_TESTADO_E_PENDENTE.md`, `.github/workflows/ci.yml`, `AGENTS.md`, `README.md`, `docs/README.md`.
- **Conferência:**
  - `funcionalidades.py rodar`: 33 demonstrações, 0 falhas;
  - `testar`: 16 de 16;
  - a página aberta no navegador do app: os cartões com o nível escrito e o filtro das lacunas.
  - As 4 lacunas "não anotado" (custo da qualidade, POC de profiling, KPIs e schema drift) mostram linhas do 09 sem a
    coluna "Espera". O que elas esperam fica para o dono anotar, e não foi inventado.
- **Docs atualizadas:** AGENTS (onde está cada resposta e fonte × gerado), README, docs/README, 09, CI.

## 13/12/2026

### Quadro do 09 em dia com o 13/12 (plano da noite, item 3)
- **O que mudou:**
  - o cabeçalho do `docs/09_TESTADO_E_PENDENTE.md` dizia 10/12 e agora diz 13/12, com o que mudou;
  - a linha do loop noturno traz o coletor da fábrica e a CLI v1.31.0;
  - nova linha "Fábrica" (P54): o que foi testado (22 casos, os registros dos pilotos corrigidos, a skill no Claude
    Code) e o que falta (uma base nova só pelo `NEXT=`, a skill no Copilot).
- **Por quê:** item 3 do plano da noite; a lacuna foi apontada no fim do dia ("cabeçalho do 09 desatualizado").
  Nenhuma prova nova foi inventada: cada número vem de uma entrada deste dia no CHANGELOG.
- **Onde:** `docs/09_TESTADO_E_PENDENTE.md`.
- **Conferência:** `validar_docs.py` ok; `noturno.py checar` sem falha.
- **Docs atualizadas:** 09.

### Fábrica: revisão das mudanças do dia (plano da noite, item 2)
- **O que mudou:** a conferência da prova citada (item 1) deixa de fora URL e caminho do workspace (`https://`,
  `/Volumes/…`, `dbfs:/…`, `arquivo:linha`), que antes virariam aviso falso. O `testar` ganhou 1 caso (22 no total).
- **Por quê:** revisão das mudanças de 13/12 (a fábrica, a skill, o coletor do noturno e o ARQUIVADA), atrás de defeito
  real. Esse foi o único achado. O resto foi conferido sem defeito:
  - o Resultado em lista não engole a tarefa seguinte;
  - a Verificação em várias linhas não vira Resultado;
  - nenhuma Verificação das pastas tem "Resultado:" dentro;
  - o coletor só fecha item `FAB-` quando a fábrica rodou sem erro;
  - a base arquivada e a `PRONTO` não geram item.
- **Onde:** `governanca/fabrica.py`.
- **Conferência:** `fabrica.py testar` 22 de 22; `status --todas` sem aviso de prova nas bases ativas.
- **Docs atualizadas:** docstring da fábrica.

### Fábrica: prova citada que não existe vira aviso (plano da noite, item 1)
- **O que mudou:**
  - `governanca/fabrica.py` confere os arquivos que o "Resultado" de uma tarefa [x] cita entre crases:
    - caminho com barra tem de existir a partir da pasta da base ou da raiz;
    - nome solto de arquivo de dado (`.md`, `.json`, `.yml`, `.sql`, `.csv`) tem de existir na pasta ou no repositório;
    - modelo com `<>`, `{}` ou `*` fica de fora, e Resultado "não se aplica" também.

    O que falta vira aviso ("prova que aponta para o vazio"), não bloqueio. O `testar` ganhou 1 caso (21 no total).
  - Novo plano em `noturno/planos/2026-12-14.md`: 6 horas autônomas pedidas pelo dono às 23:00, em três fases. Na
    fase 1, esta sessão trabalha só no repositório até 00:20. Na fase 2, só observa, porque o loop agendado das 00:34
    usa o mesmo clone. Na fase 3, depois da rodada, fecha sem workspace.
- **Por quê:** é a revisão adversarial do Converge. A fábrica já exigia um Resultado anotado; agora também confere
  que a prova citada existe, para um Resultado não citar arquivo que ninguém gravou.
- **Onde:** `governanca/fabrica.py`, `noturno/planos/2026-12-14.md`.
- **Conferência:**
  - antes de fixar a regra, medi nas 3 pastas: a busca por caminho tirou 8 falsos positivos de nome solto
    (`marca.json`, `alertas.json`, `40_chaves.sql`, `origem_f.yml` e outros), e sobrou 1 achado real, o
    `dominios/ensaio/` da T0.3 do ensaio, que nunca foi criado. Ele não aparece, porque o ensaio está arquivado;
  - `fabrica.py testar`: 21 de 21;
  - `status --todas`: nenhum aviso novo nas bases ativas.
- **Docs atualizadas:** docstring da fábrica.

### Ensaio de novembro arquivado; a fábrica ganha o estado ARQUIVADA (P54)
- **O que mudou:**
  - `governanca/fabrica.py`: novo estado `ARQUIVADA`. Uma pasta com `ARQUIVADA.md` é uma base que o dono encerrou de
    propósito. O `NEXT=` traz o motivo do arquivo; ninguém age, e a saída é 0. Há 1 caso novo no `testar` (20 no
    total).
  - `noturno/noturno.py`: o coletor da fábrica não cria item para base `ARQUIVADA`, como já fazia com a `PRONTO`. O
    caso de teste agora cobre as duas.
  - `specs/ensaio_pos_venda_bronze/`: `ARQUIVADA.md` com o motivo; D-005 em `DECISOES.md`; o README cita o
    arquivamento.
  - A skill `/aplicar-base-bruta` e a P54 citam o estado novo.
- **Por quê:** o dono decidiu descartar o ensaio antes do loop das 00:30 ("Descartar o ensaio"). Ele foi desenhado
  em 24/11 só para as etapas E0 a E2, e os pilotos C08 e de sinistros já provaram o spec de ponta a ponta. Marcar só o
  item do backlog deixaria a fábrica e a skill apontando a T3.1; com o arquivo, a decisão fica na pasta, com motivo,
  e o dono reabre apagando o arquivo.
- **Onde:** `governanca/fabrica.py`, `noturno/noturno.py`, `specs/ensaio_pos_venda_bronze/` (ARQUIVADA, DECISOES,
  README), `.github/skills/aplicar-base-bruta/SKILL.md`, `docs/04_FRAMEWORK.md`.
- **Conferência:**
  - `fabrica.py testar`: 20 de 20;
  - `noturno.py testar`: os casos da fábrica ok, com a base arquivada sem item;
  - `status --todas`: ensaio `ARQUIVADA`, crédito e sinistros `PRONTO`, saída 0;
  - coletor sem rede: nenhum item `FAB-`.
- **Docs atualizadas:** framework (P54), skill, README do ensaio.

### Piloto de sinistros: o antes × depois vira slide para o dono (T9.2, P48)
- **O que mudou:** a apresentação "Piloto de sinistros: antes × depois", nova e privada, com 3 slides: a capa, a
  tabela das 9 dimensões de `specs/piloto_sinistros/ANTES_DEPOIS.md` (Qualidade medida dos dois lados, as outras 8
  "fora do plano (P50)") e o que ficou com o dono (o número do negócio, as 2 checagens entre tabelas fora no G4, o
  painel e o DQProfiler, que gastam cota, e mais módulos). A T9.2 ficou com o Resultado e o `[x]`.
- **Por quê:** era o `NEXT=` da fábrica (P54) para o piloto de sinistros; fecha a E9. O piloto não tinha apresentação,
  porque a T6.4 ficou fora do plano (D-008); o molde foi o slide de antes × depois do piloto C08.
- **Onde:** artefato privado de slides do dono (nada no workspace, sem cota); `specs/piloto_sinistros/TAREFAS.md`;
  `docs/09_TESTADO_E_PENDENTE.md`.
- **Conferência:** `fabrica.py status --pasta specs/piloto_sinistros` deu `ESTADO=SEGUIR TAREFA=T9.2` antes; cada
  número do slide está na tabela gerada em 11/12 (nenhum ganho de negócio, que a tabela não mede); cores do `deck.css`
  do molde, iguais ao bloco `apresentacao` de `docs/marca/marca.json`; numa cópia local com o CSS do deck, a tabela
  termina em 888 px (limite 920) e nada fica abaixo de 24 px. Depois: `fabrica.py status` dá `ESTADO=PRONTO` (nada
  aberto no plano; o que ficou de lado vai ao dono); `apelidos.py verificar` sem achado; `noturno.py checar` passa em
  tudo, menos "documentação consistente", porque o `validar_docs.py` pula todo caminho em `.claude/worktrees/` (N44)
  e esta sessão roda numa worktree. Numa cópia do HEAD fora da worktree, com estes 4 arquivos, `validar_docs.py` dá
  "documentação ok".
- **Docs atualizadas:** TAREFAS (T9.2) · 09 (P49, P50).

### Databricks CLI v1.31.0 no Mac e na nuvem (C38)
- **O que mudou:**
  - A CLI local foi de v1.30.0 para v1.31.0: binário da release oficial (`darwin_arm64`), com o SHA-256 conferido
    contra o `SHA256SUMS`, em `~/.local/bin`. A v1.30.0 ficou em `~/.local/bin/databricks.v1.30.0`, para voltar atrás.
  - `CLI_NUVEM` foi para `1.31.0` em `noturno/noturno.py`, para o preparo da nuvem instalar a mesma versão.
  - `noturno/README.md` (vigia) e `noturno/TAREFA_AGENDADA.md` (preparo e volta atrás) foram atualizados.
- **Por quê:** o dono autorizou ("Sim, atualizar a CLI"). As notas da v1.31.0, lidas pelo loop em 11/12 (item
  CLI-v1.31.0), não quebram nada no projeto: ganha nova tentativa em GET e HEAD com HTTP 500 e na leitura do
  `bundle run`, e o `aitools version` mostra a versão do plugin.
- **Onde:** máquina local (`~/.local/bin`), `noturno/noturno.py`, `noturno/README.md`, `noturno/TAREFA_AGENDADA.md`,
  `noturno/itens.json` e `BACKLOG.md` (C38 feito).
- **Conferência:**
  - `databricks --version` → v1.31.0;
  - `current-user me` no `dbx-workshop` com `active = true`;
  - `noturno.py checar --bundles` sem falha (7 bundles validados);
  - agendas resolvidas pelo `bundle validate -o json` iguais na v1.30.0 e na v1.31.0 nos 11 bundles do repositório;
    ligadas só a carga, a sonda e o piloto de crédito.

  Nada foi implantado.
- **Docs atualizadas:** README e TAREFA_AGENDADA do noturno.

### Loop noturno: o `NEXT=` da fábrica vira item do backlog (P54)
- **O que mudou:**
  - `noturno/noturno.py` ganhou o coletor `coletar_fabrica`, sem rede. No `backlog coletar`, cada base em `specs/` vira
    um item `FAB-<base>-<tarefa>` pelo estado da fábrica:
    - BLOQUEADO: classe A, prioridade 1. O `como` manda citar só prova já gravada e nunca inventar Resultado nem
      decisão do dono;
    - SEGUIR: classe B, prioridade 3, só dentro das regras da noite;
    - ESPERA_DONO e INICIAR: classe C, porque o gate é do dono;
    - PRONTO: nenhum item.

    O item cuja tarefa a fábrica já não aponta se fecha sozinho, como os de conformidade.
  - `noturno/PROMPT.md`: o passo 4 cita o coletor; o passo 6.3 diz como tratar um item `FAB-`:
    - o `status` da fábrica antes e depois;
    - o passo a passo do SPEC;
    - nunca passar de gate;
    - `aguardando_dono` com item C quando pedir o dono.
  - `noturno/README.md`: a lista do que se coleta toda noite.
  - P54 (prova) e 09 atualizados.
- **Por quê:** o dono escolheu este passo. Até aqui, o loop noturno escolhia o trabalho só pelo backlog, sem ver em
  que pé estava cada base; agora a ordem vem da fábrica, com as mesmas proibições da noite.
- **Onde:** `noturno/noturno.py`, `noturno/PROMPT.md`, `noturno/README.md`, `docs/04_FRAMEWORK.md`,
  `docs/09_TESTADO_E_PENDENTE.md`.
- **Conferência:** `noturno.py testar` com os 4 casos novos da fábrica ok; o coletor, rodado sem rede, deu
  `FAB-ensaio_pos_venda_bronze-T3.1` e `FAB-piloto_sinistros-T9.2` (B); `noturno.py checar` sem falha; `fabrica.py
  testar` 19 de 19. O `backlog coletar` inteiro não rodou agora, porque consulta o warehouse: a primeira noite traz os
  itens.
- **Docs atualizadas:** framework (P54), 09, README e roteiro do noturno.

### Skill `/aplicar-base-bruta` única para o Copilot e o Claude Code, com o `NEXT=` da fábrica
- **O que mudou:**
  - Nova skill `.github/skills/aplicar-base-bruta/SKILL.md`, fonte única: o conteúdo do prompt antigo, mais o passo 3,
    que agora roda `governanca/fabrica.py status` e segue o `NEXT=` (SEGUIR, ESPERA_DONO, BLOQUEADO, PRONTO).
  - `.claude/skills/aplicar-base-bruta/SKILL.md`: ponteiro para a fonte, para o Claude Code responder pelo mesmo
    `/aplicar-base-bruta`.
  - `.github/prompts/aplicar-base-bruta.prompt.md` virou ponteiro (`agent: agent`), só para o harness Local.
  - `copilot-instructions.md` cita a skill, a fábrica e o `apelidos.py verificar`. AGENTS.md, README, SPEC (passo 6) e
    guia 06 ("Como usar com o Copilot") trocam o prompt pela skill, e o guia explica a escolha do modelo Claude.
  - `fabrica.py testar` ganhou 4 casos (19 no total): nome e descrição da skill, o `NEXT=` na fonte, o ponteiro do Claude
    Code e o do prompt.
- **Por quê:** o dono pediu para verificar a compatibilidade de usar também o Copilot quando houver a opção do Claude.
  Pela documentação do VS Code e do GitHub (lida em 13/12):
  - os prompt files só rodam no harness Local, que sai em fevereiro de 2027, e a migração indicada é para skills;
  - o harness Copilot lê skills de `.github/skills/`, e o harness Claude e o Claude Code, de `.claude/skills/`;
  - escolher um modelo Claude no Copilot troca o modelo, não o harness, então as instruções são as mesmas;
  - o Copilot Chat no VS Code lê `copilot-instructions.md` e `AGENTS.md`, mas não o `CLAUDE.md`; o agente da nuvem e o
    Copilot CLI leem `AGENTS.md` e `CLAUDE.md`.

  Sem a skill, o `/aplicar-base-bruta` sumiria do Copilot em fevereiro e não existia no Claude Code.
- **Onde:** `.github/skills/`, `.claude/skills/`, `.github/prompts/`, `.github/copilot-instructions.md`, `AGENTS.md`,
  `README.md`, `specs/aplicar-base-bruta/SPEC.md`, `docs/06_GUIA_BASE_BRUTA.md`, `governanca/fabrica.py`.
- **Conferência:** `fabrica.py testar` 19 de 19; links relativos das 4 peças resolvem; `validar_docs` ok. Não
  verificado: a skill carregada de fato no Copilot e no Claude Code (quadro do 09, linha P54).
- **Docs atualizadas:** guia 06, SPEC, AGENTS.md, README, 09 (P54).

### Fábrica: registros dos pilotos corrigidos e dois falsos bloqueios do leitor
- **O que mudou:**
  - `piloto_credito`: as 15 tarefas da E0 a E2 marcadas [x] sem "Resultado" ganharam o Resultado, cada um apontando a
    prova que já estava na pasta (ORIGENS § Aprovação e D-000, LINHAGEM e D-007, FICHA § Ambiente, Permissões, Colunas,
    Descoberta e Perfil, CENARIO, D-001 a D-003, ANALISE_ORIGENS, MAPEAMENTO § Regras e § Prova das regras). Na T0.6, o
    Resultado é "não se aplica": nenhuma origem passa de 32 colunas (8, 10, 10 e 6 em `analise_origens.json`).
  - `piloto_sinistros`: D-005 registrada (motor da análise da T1.2: script e LLM do agente, como no C08), aprovada pelo
    dono no chat em 13/12, sobre a análise feita em 06/12.
  - `fabrica.py`: passa a aceitar "Resultado (06/12/2026):" e o Resultado em lista nas linhas de baixo (T4.8 e T7.5 do
    crédito, que tinham prova e eram dados como sem Resultado). Resultado que começa com "não se aplica" dispensa o
    arquivo citado na "Saída". 3 casos novos no `testar`.
- **Por quê:** o dono pediu para corrigir os registros que a primeira rodada da fábrica achou. Nenhum Resultado foi
  inventado: cada um cita o arquivo da pasta onde a verificação já estava gravada.
- **Onde:** `specs/piloto_credito/TAREFAS.md`, `specs/piloto_sinistros/DECISOES.md`, `governanca/fabrica.py`.
- **Conferência:**
  - `fabrica.py testar`: 15 de 15.
  - `status --todas`: `piloto_credito` PRONTO (de lado só a T4A.1, com motivo); `piloto_sinistros` SEGUIR na T9.2;
    `ensaio_pos_venda_bronze` SEGUIR na T3.1. Nenhuma pasta bloqueada (saída 0).
  - Ficam os avisos do `piloto_sinistros`: `FICHA.md` e `MAPEAMENTO.md` citados e ausentes. Pelo plano de módulos
    (D-008), as respostas estão no `DESCOBERTA.md`, na D-009 e em `regras/*.yml`.
- **Docs atualizadas:** nenhuma (a P54 não muda).

### Fábrica: um só próximo passo por base, lido das evidências (P54)
- **O que mudou:**
  - Novo `governanca/fabrica.py`, sem rede e sem cota. `status --pasta specs/<apelido>` (ou `--todas`) lê o
    `TAREFAS.md` e o `DECISOES.md` da base e devolve um estado, a tarefa, quem age e um só `NEXT=`. Os estados são
    `INICIAR`, `BLOQUEADO`, `ESPERA_DONO`, `SEGUIR` e `PRONTO`.
  - O gate é do dono (SPEC § 7) e a tarefa sem gate, do agente. A trilha do DQX que a D-002 não escolheu é ignorada, e
    a tarefa aberta com motivo anotado fica de lado.
  - Falha fechado (saída 2): tarefa [x] sem "Resultado", ou com a decisão que a verificação pede ausente de
    `DECISOES.md`. Arquivo citado na "Saída" e ausente vira aviso.
  - Nova prática P54 no framework; o SPEC ("Como começar", passo 5) e o AGENTS.md citam o comando; o CI roda o `testar`.
- **Por quê:** o dono pediu para tornar o projeto uma fábrica agêntica, a partir da Fábrica Agêntica (RodrigoLima82)
  e do Converge, e escolheu começar pelo "próximo passo único". A ideia vem do Converge (MIT: `cvg compose status` e
  `evidence-to-next-pass`); nenhum código foi copiado. A Fábrica Agêntica não tem licença: dela, só ideias.
- **Conferência:**
  - `fabrica.py testar`: 12 de 12, com os casos de INICIAR, SEGUIR, trilha ignorada, gate do dono, os dois bloqueios,
    PRONTO, de lado com motivo, aviso de ordem e um NEXT por pasta.
  - `status --todas` nas 3 pastas com `TAREFAS.md`:
    - `ensaio_pos_venda_bronze`: SEGUIR na T3.1;
    - `piloto_credito`: BLOQUEADO na T0.0 (G0 marcado sem "Resultado"; a D-000 existe), com o `TUNING.md` da T0.6 como
      aviso;
    - `piloto_sinistros`: BLOQUEADO na T1.2, que pede a D-005 (motor da análise), ausente de `DECISOES.md`; avisos
      para a `FICHA.md` e o `MAPEAMENTO.md`, citados e ausentes.
  - Os registros dos pilotos não foram mexidos: são achados para o dono.
- **Não verificado:** um agente conduzindo uma base nova só pelo `NEXT=`; o comando no prompt `/aplicar-base-bruta` e no
  roteiro do loop noturno.
- **Docs atualizadas:** framework (P54) · AGENTS.md · SPEC · 09 · README · docs/README · opções databricks-solutions ·
  inventário

### As checagens do contrato pelo DQX passam a rodar todo dia na sonda (tarefa `dqx_contrato`, N90)
- **O que mudou:**
  - A sonda das 06:45 (bundle `conformidade`) ganhou a tarefa `dqx_contrato`, que roda depois da `sonda`, em paralelo
    com as outras.
  - O notebook saiu de `contratos/src/` para `conformidade/src/dqx_contrato_diario.py` e grava só contagens em
    `pos_venda.conformidade.dqx_contrato_diario`: uma linha por execução e checagem, com origem `dqx` ou `direta`.
  - **Falha** se uma checagem de erro reprovar linha ou se uma tabela não puder ser avaliada, e o alerta da sustentação
    avisa. Aviso só fica registrado.
  - O pacote `conformidade/src/dqx_contrato_checks.json` é gerado por `dqx_contrato.py comparar`; o `testar` confere se
    está em dia (12 casos). O `executar` avulso continua, com `gravar = nao`.
- **Por quê:** o dono pediu "DQX na sonda diária". A conferência avulsa valia por um dia; a tarefa diária a torna
  contínua.
- **Conferência:**
  - `bundle validate` OK; `bundle deploy -t dev`: 3 arquivos, só o job da sonda alterado.
  - Execução só da tarefa nova (run 565892385290141, `only: dqx_contrato`): SUCCESS em 374 s, com a instalação do DQX.
  - Na tabela, contrato 1.1.0 e 1 execução:
    - 139 checagens de erro em 20 tabelas e 4 de aviso, todas com 0 reprovações e 0 erros;
    - 16 contagens diretas em 9 tabelas. As 3.398 linhas "ruins" são os 3.397 e-mails nulos e o 1 código de ponto de
      venda nulo, dentro dos limites prometidos.
- **Não verificado:** a tarefa pela agenda das 06:45 (primeira em 14/12); o tempo dela na linha de base da sustentação.
- **Docs atualizadas:** README da conformidade · README dos contratos · AGENTS.md · 09 · backlog (N90) · inventário

### As 143 checagens do contrato rodadas pelo DQX na gold: 0 reprovações, confirmadas por contagem direta (N90)
- **O que mudou:**
  - `contratos/dqx_contrato.py executar` sobe o notebook `contratos/src/executar_dqx_contrato.py` e as checagens para
    a pasta do usuário e submete uma execução avulsa no serverless, com a política de uso pos-venda. A execução não
    grava tabela. O comando grava `contratos/dqx/EXECUCAO.md` e `execucao.json`, só com contagens; `--run <id>` relê uma
    execução que já terminou.
  - Antes de rodar, as promessas de aviso passam a `criticality: warn` (4).
  - Junto do DQX, uma contagem direta em SQL das 16 promessas que vêm do catálogo, para confrontar.
  - A fato snapshot é avaliada só na última foto (a promessa vale por foto; a chave na tabela inteira já é testada pela
    sonda).
  - O gerador passou a usar `strict_schema_validation=False` (L149).
- **Por quê:** o dono pediu para rodar as checagens do contrato no DQX ("Rodar checagens no DQX").
- **Conferência:**
  - Primeira execução (run 31616549201237): as 16 promessas do catálogo bateram com a contagem direta, mas a checagem de
    esquema reprovou todas as linhas das 20 tabelas. Reproduzido sem rede na `dim_cobertura`: o modo estrito acusa só
    "incorrect nullability" na chave (`NOT NULL` no Unity Catalog, anulável no esquema esperado); o permissivo, nada.
  - Gerado de novo com o modo permissivo: 143 checagens, 20 `has_valid_schema` com `strict: false`. `testar` 11/11.
  - Segunda execução (run 804883815043787): 143 checagens em 20 tabelas, **0 linhas reprovadas** em todas; 0 erros na
    validação das checagens; confronto com a contagem direta: 16 de 16 batem.
  - L88 não se repete: os 4 `is_in_list` (UF nas duas tabelas, status e periodicidade) reprovaram 0, como a contagem
    direta.
  - O e-mail nulo em 3,1% e o código do ponto de venda nulo em 0,09% ficam dentro dos limites, e o DQX não reprova.
- **Não verificado:** as checagens rodando todo dia (é execução avulsa, sem agenda nem tabela de resultado); as 52
  regras `sql` e a de texto do contrato, que o DQX pula.
- **Docs atualizadas:** lições (L149) · 09 · README dos contratos · inventário

### Contrato da gold 1.1.0: as 10 regras do catálogo viram promessa da gold (N90, decisão do dono)
- **O que mudou:** `governanca/contratos.py` ganhou `PROMESSAS_DO_CATALOGO`: 14 promessas em 10 colunas da gold, cada
  uma ligada à regra do catálogo que julga a mesma coluna na entrada (`customProperties.regra_catalogo`, com a versão
  vigente):
  - mínimo (`logicalTypeOptions.minimum`): `valor_parcela` ≥ 0,01 no snapshot, na `fact_baixa` e no ciclo (é o
    `> 0` em `decimal(14,2)`); `valor_pago` ≥ 0,01 na `fact_baixa` e no ciclo; `dias_atraso` ≥ 0 no snapshot;
    `cliente_idade` ≥ 18;
  - domínio fechado (`invalidValues`, com os valores lidos do `IN (...)` da versão vigente da regra, sem segunda
    lista): `status_cobranca` (7), `cliente_uf` (27, na `dim_cliente` e na `dim_cliente_versao`) e
    `periodicidade_pagamento` (4);
  - sem nulo: `valor_pago` na `fact_baixa`, `status_cobranca` e `forma_pagamento`;
  - nulo até um limite, em percentual: `cliente_email` abaixo de 10% (o `limite_taxa` da regra) e
    `ponto_venda_codigo` até 1%.

  A severidade segue o tipo da regra: erro vira `error` e aviso vira `warning`. O contrato passou para a versão
  **1.1.0** (`VERSAO_CONTRATO`). O `contratos.py testar` lia a versão fixa; agora lê a constante.
- **Fora de propósito:** a `fact_movimento_financeiro`, onde o estorno leva valor 0 ou negativo por desenho (N101);
  `tipo_evento`, `data_extracao`, `data_vencimento` e `data_baixa`, que não chegam à gold com esse nome.
- **Por quê:** o dono decidiu levar as 10 regras sem promessa ao contrato ("Sim, leve ao contrato"). Quem lê a gold
  passa a ver a garantia que a entrada já cobra.
- **Conferência:**
  - Antes de prometer, medido na gold (só leitura):
    - valores: `valor_parcela` mínimo de 3,82 e 0 nulos no snapshot, na `fact_baixa` e no ciclo; `valor_pago` mínimo de
      3,90 e 0 nulos na `fact_baixa`;
    - `dias_atraso` mínimo de 1 (204 nulos);
    - `dim_cliente`: 0 UF fora da lista (também na `dim_cliente_versao`), idade mínima de 18 (30 nulas) e e-mail nulo
      em 3.397 de 108.055 (3,1%);
    - domínios: `status_cobranca`, `forma_pagamento` e `periodicidade_pagamento` iguais às listas do catálogo, sem
      nulo;
    - `ponto_venda_codigo` nulo em 1 de 1.163 (0,09%, o I38).
  - Na movimentos, o estorno tem `valor_parcela` e `valor_pago` iguais a 0,00, por isso ficou de fora.
  - `contratos.py gerar`: 20 tabelas, 312 colunas e 123 regras; esquema oficial aprovado. `contratos.py testar`: 0
    falhas.
  - `dqx_contrato.py gerar` (DQX 0.17.2): 143 checagens (eram 127), com 7 de intervalo, 4 `is_in_list` e 5 de nulo a
    mais. `comparar`: 14 regras do catálogo com promessa na gold e 3 só na entrada. `testar` 11/11.
- **Não verificado:**
  - as 143 checagens rodadas pelo DQX no workspace;
  - o `is_in_list` com os valores entre aspas simples, que na 0.17.2 já leu texto como coluna (L88);
  - o DQX não lê `severity`, então as promessas de aviso saem como `error` até serem rebaixadas ao aplicar;
  - a sonda com o contrato 1.1.0 (espera o deploy do bundle `conformidade`; até lá, ela grava a versão 1.0.0, com as
    mesmas tabelas e colunas).
- **Docs atualizadas:** README dos contratos · 09 · inventário

### Checagens do DQX geradas do contrato da gold, comparadas com o catálogo de regras (N90)
- **O que mudou:** novo `contratos/dqx_contrato.py`:
  - `gerar` roda o `generate_rules_from_contract` do DQX 0.17.2 sobre `contratos/pos_venda_gold.odcs.yaml`, num Python à
    parte (o DQX precisa de pyspark e pandas, que o projeto não instala), com um substituto do cliente do workspace: só
    lê o arquivo, sem rede e sem cota. Saem `contratos/dqx/checks_contrato.yml` e `geracao.json`;
  - `comparar` (sem rede) grava `contratos/dqx/COMPARACAO.md` e `comparacao.json`: o que o contrato promete e o DQX
    gera, o que fica na sonda e, para cada regra do catálogo, se a coluna que ela julga chega à gold e se o contrato
    promete algo sobre ela;
  - `testar` (sem rede, no CI) prova a comparação num contrato de exemplo e que os gerados estão em dia.
- **Achados:**
  - 180 promessas no contrato. O DQX gerou 127 checagens: 20 `has_valid_schema`, 68 `is_not_null` (46 colunas
    obrigatórias e 22 `nullValues` de chave), 19 `is_unique` e 20 `sql_query` (linhas). Ficam na sonda as 52 regras
    `sql` (órfãs das FKs e coerência das versões), que o DQX 0.17.2 ainda não lê, e a regra `text` da órfã de propósito.
  - Catálogo: das 17 regras, 4 julgam uma coluna que chega à gold e que o contrato já promete (sobretudo
    `pendencia_id`); **10 julgam coluna que chega à gold sem promessa no contrato** (`valor_parcela`, `valor_pago`,
    `status_cobranca`, `dias_atraso`, `cliente_uf`, `cliente_idade`, `cliente_email`, `forma_pagamento`,
    `periodicidade_pagamento`, `ponto_venda_codigo`); 3 ficam só na entrada (`tipo_evento`, `data_extracao`, `data_vencimento` e `data_baixa`; na gold, as datas viram
    chaves `*_sk`).
  - O gatilho do item (uma versão depois da 0.17.2) não foi preciso: a geração por ODCS já está na 0.17.2. O intervalo
    (`minimum`, `maximum`) também, o que permite levar regras como `valor_parcela > 0` ao contrato.
- **Por quê:** pedido do dono ("Faça o N90"). Liga o contrato da gold, que cresceu para 20 tabelas, ao catálogo de
  regras, e mostra o que cada lado deixa sem dono.
- **Onde:** `contratos/dqx_contrato.py`, `contratos/dqx/`, `contratos/README.md`, `.github/workflows/ci.yml`,
  `AGENTS.md` (fonte × gerado).
- **Conferência:** `dqx_contrato.py gerar` com o DQX 0.17.2 num ambiente à parte: 127 checagens, 52 `sql` e 1 `text`
  puladas; `comparar`: 4, 10 e 3; `testar` 11/11. Nada aplicado no workspace.
- **Não verificado:** rodar as 127 checagens pelo DQX no workspace (gasta cota e pede o sim do dono); as promessas novas
  para as 10 regras sem promessa (decisão do dono: muda a versão do contrato).
- **Docs atualizadas:** README dos contratos · AGENTS · 09 · backlog · inventário

### Versão v1.7.0 fechada (gold financeira: movimentos, ciclo e mês fechado que não muda)
- **O que mudou:** a seção da v1.7.0 em `docs/VERSOES.md`, com os 21 commits desde a v1.6.1; a tabela "Situação" de
  `docs/README.md` com a gold financeira, o contrato de 20 tabelas e a versão.
- **Por quê:** o dono pediu o fechamento ("Sim, feche a v1.7.0"). Versão menor: só acrescenta.
- **Conferência:** o roteiro de `docs/VERSOES.md`. CI 49134548885 ok; `validar_docs.py` ok; `apelidos.py verificar` sem
  achado; `paineis.py api` 9 painéis, 0 erros e 0 avisos; `deriva_deploy.py verificar` 11 bundles, 0 com deriva;
  `tags_obrigatorias.py inventario` 11 de 19 (os 8 sem tag fora do repositório).
- **Docs atualizadas:** VERSOES · README (Situação) · inventário

### Gold: dim_data com calendário, ciclo da pendência e fechamento mensal congelado (N103, N102, N104)
- **O que mudou:**
  - **`dim_data` com calendário** (N103). Colunas novas, depois de `ultimo_dia_mes`:
    - `feriado_nacional`, `ponto_facultativo` e `nome_feriado`;
    - `dia_util`, `numero_dia_util_mes` e `ultimo_dia_util_mes`;
    - `periodo_contabil` (hoje o mês civil, até o dono definir outra regra).

    Os feriados ficam em `carga_diaria/calendario.py`: os 8 fixos, a Paixão de Cristo (Páscoa pelo algoritmo de Meeus)
    e o 20/11 desde 2024 (Lei 14.759/2023). Carnaval, Cinzas e Corpus Christi entram como ponto facultativo e contam
    como dia útil. O notebook 20 agora acrescenta coluna nova na posição certa (`ADD COLUMNS ... AFTER`) e grava por
    nome (`INSERT OVERWRITE ... BY NAME`). O prazo de cobrança em D+N úteis não foi trocado: ainda não há regra
    validada em `regras/`.
  - **Fato nova `gold.fact_ciclo_pendencia`** (N102, Kimball accumulating snapshot):
    - uma linha por pendência (PK `pendencia_id` com RELY, 16 FKs sem RELY);
    - as datas-marco: entrada, primeira tentativa, cobrança externa, baixa (o pagamento ativo da visão `fact_baixa`)
      e cancelamento;
    - `etapa_ciclo` e os dias entre os marcos;
    - recalculada da silver a cada carga (notebook 36, `INSERT OVERWRITE`), sem varrer a snapshot diária;
    - a tarefa confere a si mesma e falha se a conferência reprovar.
  - **Fato nova `gold.fact_fechamento_mensal`** (N104), por período × versão × produto × faixa (PK `fechamento_sk` com
    RELY, 3 FKs):
    - só acrescenta linhas: congela (versão 1) o mês cujo último dia chegou à snapshot;
    - saldo do último dia (semiaditivo) e recuperado líquido do mês, só com os movimentos registrados até o fechamento
      (`data_registro_sk`, N101);
    - reabrir só com os novos parâmetros do job `reabrir_periodo` e `motivo_reabertura`, que gravam a versão seguinte;
    - visões `v_fechamento_mensal` (versão vigente) e `v_fechamento_diferencas` (cada ajuste retroativo).
  - **Job:** tarefas `gold_fato_ciclo` e `gold_fechamento_mensal`, em paralelo com a `dq_metricas`.
  - **Quem depende da gold:** descrições, Wiki e certificação das 2 fatos (`ontologia.py`); RELY (`FATOS`); modelo de
    dados (`CHAVES` e `RELACOES` das visões); matriz da sustentação (tarefas 7 e 8, e a descrição da tarefa 6, que
    ainda falava da tabela antiga); contrato ODCS regerado com 20 tabelas; `calendario.py testar` no CI.
- **Por quê:** as três lacunas restantes da revisão do star schema financeiro de 12/12, pedidas pelo dono ("Faça o
  N102, N103 e N104").
- **Onde:** `carga_diaria/calendario.py`, `ciclo.py`, `fechamento.py` e `gerar_carga.py` (notebooks 20, 36 e 37),
  `carga_diaria/resources/carga_diaria.job.yml`, `governanca/descricoes_colunas.py`, `ontologia.py`, `aplicar_rely.py`
  e `modelo_dados.py`, `sustentacao/gerar_sustentacao.py`, `.github/workflows/ci.yml`. No workspace: as 2 tabelas, as 2
  visões, as colunas da `dim_data` e o job `carga_diaria` (deploy com o sim do dono, "Sim, deploy e rode").
- **Conferência:**
  - Sem rede: `calendario.py testar` 10/10 (Páscoa de 6 anos, 10 feriados em 2026, só o 15/11 no domingo, 252 dias
    úteis, como na Portaria MGI nº 11.460/2025); `fechamento.py ensaio` 5/5 (só leitura: um ajuste plantado de
    +R$ 100,00 em nov/2026 aparece numa linha só da visão de diferenças; dez/2026 reaberto vale pela versão 2).
  - Antes de gravar, só leitura: a `dim_data` nova tem as 14 colunas de antes idênticas à atual (0 diferenças nas 5.844
    linhas).
  - Run 295816149603665 (`gold_dimensoes`, `gold_fato_ciclo`, `gold_fechamento_mensal`): SUCCESS.
    - `dim_data`: 252 dias úteis e 10 feriados nacionais em 2026.
    - Ciclo: 665.319 linhas = pendências da silver; tempo médio até a baixa 18,451133 dias, igual ao calculado direto
      nos eventos da silver sem a visão; nenhuma tentativa antes da entrada nem baixa antes da tentativa; 16 FKs
      criadas. Etapas: 393.500 pagas, 224.796 em cobrança, 31.514 em cobrança externa, 15.483 sem tentativa e 26
      canceladas.
    - Fechamento: 8 meses congelados (mai a dez/2026, 296 linhas). O saldo de cada mês é igual ao da foto do último dia
      e o recuperado à soma dos movimentos do mês (dez/2026: R$ 31.962.671,36 e R$ 6.826.922,14); 0 ajustes
      retroativos.
  - **Mês congelado não muda** (run 987108301674521): a foto de 31/12/2026 foi regravada (`_execucao_id` e `_carga_ts`
    novos) e o fechamento rodou de novo: "nenhum mes novo", 0 linhas acrescentadas, visões "igual", e dez/2026 com as
    mesmas 48 linhas, a mesma assinatura (hash 4427777421), o mesmo `congelado_em` e a versão 1.
  - `aplicar_rely.py aplicar`: PK com RELY 19/19; FKs 17, 14, 16 e 3, nenhuma com RELY. `aplicar_semantica.py`: 204/204
    Wikis. `auditar_metadados.py`: 0 tabelas principais sem descrição. `modelo_dados.py aplicar`: 142 chaves.
    `contratos.py validar`: 20 tabelas, aprovado no esquema oficial. `sustentacao aplicar`: `matriz_tarefas` recriada.
  - `modelo_dados.py conferir --linhagem api`: as fatos e visões novas passam (chave única nos dados, FKs no modelo e
    linhagem). Ficaram só as 2 falhas antigas, que já estavam lá em 12/12: `ontologia.kpi_*` sem linhagem de entrada
    e 8 chaves repetidas em `dqx_codigo.dq_metricas_regras`.
  - Contrato de 20 tabelas na sonda (com o sim do dono, "Sim, deploy e contrato"): deploy do bundle `conformidade` e
    run 763110858360196 (só a tarefa `contrato`): SUCCESS, "20 tabelas prometidas", 0 quebras e 0 avisos.
- **Não verificado:**
  - a reabertura de um mês no workspace (só no ensaio): reabrir cria uma versão permanente e precisa de um motivo real
    do dono;
  - a primeira execução das tarefas 36 e 37 pela agenda das 05:00 e o tempo delas dentro do SLA das 06:15;
  - 5 pagamentos com a data da baixa anterior à entrada da pendência: ficam na fato como vieram, e o incidente de
    origem não foi identificado.
- **Docs atualizadas:** modelo de dados (gerado) · contrato (gerado) · sustentação (gerado) · backlog (N102, N103 e N104
  feitos) · 09 · inventário

## 12/12/2026

### Gold: fato de movimentos financeiros, fact_baixa como visão e colunas de execução (N101, N107)
- **O que mudou:**
  - **Fato nova `pos_venda.gold.fact_movimento_financeiro`** (N101, opção B da C42):
    - uma linha por evento da silver: pagamento (sinal +1) ou estorno (sinal -1);
    - só acrescenta (`INSERT` com `NOT EXISTS` em `movimento_sk`), sem reescrever o passado;
    - o estorno espelha o pagamento ativo que desfaz, com as mesmas dimensões e medidas negativas, no dia em que chegou;
    - um pagamento parcial vira outra linha;
    - `data_registro_sk` (a data de extração) deixa reproduzir o recuperado de um mês fechado como estava numa data;
    - PK `movimento_sk` com RELY, 14 FKs sem RELY, `CLUSTER BY (data_movimento_sk)`.
  - **A `fact_baixa` virou visão** sobre a fato de movimentos, criada por `garantir_view`. Ela mantém a regra de antes
    (o primeiro pagamento depois do último estorno) e as mesmas colunas, mais `_execucao_id`. A tabela antiga só é
    apagada quando a fato de movimentos já tem linhas.
  - **Colunas de execução** (N107):
    - `_execucao_id` (o `{{job.run_id}}`, novo parâmetro `execucao_id` do job) na
      `fact_pagamento_pendente_snapshot` e na fato de movimentos;
    - `_carga_ts` nas 14 dimensões e na bridge;
    - as colunas entram por `ALTER TABLE ADD COLUMNS` quando faltam, e as fotos antigas do snapshot ficam com
      `_execucao_id` nulo até serem regravadas.
  - **Quem depende da gold:**
    - RELY (`aplicar_rely.py`, as FKs da fato nova em `FKS_MOV`);
    - modelo de dados: `CHAVES` e `RELACOES` da visão, e a base `qualidade_central`, que faltava em `BASES` e
      travava o `gerar`;
    - ontologia: Wiki e certificação;
    - descrições de coluna e contrato ODCS (18 tabelas).
- **Por quê:** pedido do dono (N101 e N107, achados da revisão do star schema financeiro e do N105).
  - Antes, a `fact_baixa` era regravada inteira e o estorno apagava a baixa, então um mês fechado mudava sem rastro.
  - A PK `pendencia_id` não comportava pagamento parcial.
- **Onde:**
  - `carga_diaria/movimentos.py` (novo) e `carga_diaria/gerar_carga.py`;
  - gerados: os notebooks 20, 30 e 35;
  - `carga_diaria/resources/carga_diaria.job.yml`;
  - `governanca/descricoes_colunas.py`, `aplicar_rely.py`, `modelo_dados.py` e `ontologia.py`;
  - gerados: `docs/modelo_dados/*`, `governanca/modelo_dados.json`, `contratos/*`,
    `conformidade/src/contrato_diario.py` e `governanca/auditoria_metadados.json`;
  - no workspace: o job `carga_diaria` (deploy) e os objetos da gold citados.
- **Conferência:**
  - `python3 carga_diaria/movimentos.py ensaio` → 8 de 8:
    - um pagamento de dezembro estornado em janeiro dá -100 em janeiro, e dezembro não muda;
    - o pagamento parcial vira duas linhas;
    - o estorno sem pagamento ativo não move valor.
  - **Paridade só de leitura, antes de mudar o workspace:** a visão calculada da silver é igual à tabela `fact_baixa`
    antiga, com 0 diferenças nas colunas de negócio.
  - **Execução 398637304262512** (só as tarefas `gold_dimensoes` e `gold_fato_baixa`):
    - 391.658 movimentos, com líquido de R$ 48.181.166,78;
    - visão `fact_baixa`: 391.625 linhas e R$ 48.181.166,78, iguais à tabela antiga;
    - 33 estornos, todos do I16 e nenhum com pagamento ativo;
    - 0 versões corrigidas e 14 FKs criadas;
    - 15 tabelas da gold regravadas com `_carga_ts`.
  - **Execução 46134370986316** (só a `gold_fato_snapshot`, dia 13/01/2027): 270.464 linhas e R$ 33.855.632,98,
    iguais às de antes, todas com `_execucao_id` = 46134370986316.
  - `aplicar_rely.py conferir`:
    - PK com RELY: 17 de 17;
    - FK do snapshot: 17, nenhuma com RELY;
    - FK da fato de movimentos: 14, nenhuma com RELY.
  - `aplicar_semantica.py`: 16 tabelas criadas e 200 de 200 Wikis publicadas.
  - `contratos.py ler`, `gerar` e `validar`: 18 tabelas, aprovado no esquema oficial.
  - `modelo_dados.py conferir --linhagem api`: duas falhas que já existiam antes desta mudança:
    - `ontologia.kpi_*` sem linhagem de entrada;
    - 8 chaves repetidas em `dqx_codigo.dq_metricas_regras`.
  - Testes sem rede (kpis, contratos, qualidade_central, aplicar_semantica, genie, coerência, drift, noturno): ok.
- **Não verificado:**
  - o casamento do `_execucao_id` com `pos_venda.sustentacao.execucoes_tarefa` (depois da próxima coleta);
  - o estorno de mês fechado com dado real (a base não tem estorno que desfaça pagamento).
- **Deploy da conformidade (13/12, com o sim do dono, "Sim, faça o deploy"):** `bundle validate -t dev` com a sonda
  `UNPAUSED` às 06:45 e as 5 tarefas (`chaves`, `contrato`, `drift`, `kpis`, `sonda`); `bundle deploy -t dev`: 15
  arquivos enviados, 1 recurso igual. O notebook `src/contrato_diario` exportado do workspace é igual ao local e cita a
  `fact_movimento_financeiro`; o job `358374474314446` segue `UNPAUSED` às 06:45 (America/Sao_Paulo).
  A sonda das 06:45 de 13/12 (run 553190665421248), anterior ao deploy, falhou só na tarefa `contrato`, como previsto:
  14 quebras, as FKs da `fact_baixa` antiga que "sumiram" porque ela virou visão. As tarefas `chaves`, `drift`,
  `kpis` e `sonda` passaram.
  Depois do deploy, com o sim do dono ("Sim, rode o contrato"), rodei só a tarefa `contrato` (run 955442945200202,
  tarefa 238602447767923, as outras 4 desligadas com `only`): SUCCESS. A linha de resumo gravada em
  `pos_venda.conformidade.contrato_conferencia` (13/12, 10:55): 18 tabelas prometidas, 0 quebras e 0 avisos.
- **Docs atualizadas:** modelo de dados (gerado) · contrato (gerado) · backlog (N101 e N107 feitos) · 09

### FinOps: rateio do SQL gravado numa tabela diária (N106, L148)
- **O que mudou:** o rateio do SQL warehouse por consulta passou a ficar gravado na tabela
  `pos_venda.finops.rateio_sql_consulta`, clusterizada por `hora`. A visão `custo_sql_por_consulta`, as visões que
  dependem dela e o painel agora leem a tabela. O cálculo na hora ficou numa visão nova, `custo_sql_por_consulta_calc`,
  que só grava e confere a tabela. O comando novo `gerar_finops.py materializar [dias]` e o job
  `pos_venda_finops_rateio_sql` (sql_task, às 07:00) refazem os últimos 3 dias com `INSERT ... REPLACE WHERE`, numa
  operação atômica, porque o billing chega com atraso. O job nasce pausado: `rateio_status`, R7. As duas colunas
  `executado_por` novas levam a tag `dado_pessoal` (`governanca/ontologia.py`, `DADO_PESSOAL_EXTRA`).
- **Duas checagens do `conferir` mudaram:**
  - "custo por projeto = FOCUS" passou a valer só até D-2, porque entre duas atualizações o SQL das horas novas só
    existe na FOCUS;
  - "exec_custo_mensal = FOCUS" passou a comparar com o custo por projeto, lido na mesma consulta. Na primeira rodada
    deu US$ 1.660,989 contra US$ 1.660,939, porque o billing cresceu durante os 15 min da conferência.
- **Por quê:** pedido do dono. Cada leitura das visões executivas relia o `query.history` inteiro, de 2 a 3 min por
  leitura (L148).
- **Onde:**
  - `finops/gerar_finops.py`;
  - `finops/databricks.yml`, com a variável `rateio_status`;
  - os gerados `finops/finops.sql`, `finops/resources/rateio.yml`, `finops/src/rateio_diario.sql` e
    `finops/conferencia.json`;
  - `finops/README.md`, `governanca/ontologia.py`, `governanca/auditoria_metadados.json` (gerado) e
    `docs/03_LICOES_APRENDIDAS.md` (L148, com o remédio).
  - No workspace: a tabela, as 2 visões e o job `1081304582567442`, pausado e implantado com `bundle deploy -t dev`.
- **Conferência:**
  - Carga completa da tabela: 1 min 38 s. `materializar` dos 3 últimos dias: 40 s. Uma execução manual do job:
    `SUCCESS` em 40 s, e `_atualizado_em` avançou.
  - Leitura do rateio inteiro (33.184 linhas): 2 s. `custo_por_projeto_diario`: 22 s, contra minutos antes.
  - `conferir --sem-contagem`, segunda rodada: **20/20**. Tabela = cálculo completo até D-2, com US$ 1.206,4935 e
    30.734 linhas nos dois; SQL rateado = SQL da FOCUS (US$ 1.239,47); custo por projeto = FOCUS até D-2 (US$ 1.605,85);
    `exec_custo_mensal` = custo por projeto (US$ 1.660,989). Na primeira rodada, 19/20, com a falha de tempo descrita
    acima.
  - Tags `dado_pessoal` nas 3 colunas `executado_por` (`information_schema.column_tags`).
  - `paineis.py checar`: 0 erros. `noturno.py checar`: tudo ok.
- **Docs atualizadas:** `finops/README.md` · lições (L148) · backlog

### C42 decidido (opção B) e N105: colunas de auditoria da gold
- **O que mudou:** o dono escolheu a opção B do C42: uma fato de movimentos financeiros que só acrescenta linhas
  (pagamento, estorno, ajuste), com a `fact_baixa` virando visão sobre ela. O C42 ficou feito e o N101 passou de
  `aguardando_dono` para `aberto`. O N105 foi feito: o relatório `governanca/auditoria_colunas_gold.md` mostra que as
  duas fatos têm `_carga_ts`, mas a `fact_baixa` tem um valor só para a tabela inteira (391.625 linhas, 12/12 08:10),
  porque é regravada a cada carga. Nenhuma tabela da gold tem o id da execução, e as dimensões não têm coluna de carga.
  A versão da regra não precisa de coluna: sai da data da linha × vigência do catálogo (P41). A proposta virou o N107
  (`_execucao_id` nas fatos e `_carga_ts` nas dimensões).
- **Por quê:** pedido do dono ("Faça o N105 e o N106, C42 opção B"), depois da revisão do star schema financeiro.
- **Onde:** `governanca/auditoria_colunas_gold.md` (novo, escrito à mão); `noturno/itens.json` (C42, N101, N105 e
  N107) e `noturno/BACKLOG.md` (gerado). Nenhum objeto do workspace mudou.
- **Conferência:** leitura de `pos_venda.information_schema.columns` das 6 tabelas e agregados de `_carga_ts` nas duas
  fatos (um valor por foto no snapshot; um valor só na `fact_baixa`, 0 nulos).
- **Docs atualizadas:** backlog

### Backlog: materializar o rateio do SQL do FinOps (N106, L148)
- **O que mudou:** o item N106 entrou no backlog, com o "como" e o "conferir". Nenhum código ou objeto do workspace
  mudou.
- **Por quê:** as visões executivas do FinOps leem o rateio do SQL por consulta, que relê o `query.history` inteiro a
  cada leitura (L148). A aplicação e a conferência gastaram 130 min de warehouse, contra os 30 a 40 estimados, e cada
  abertura do painel paga o mesmo custo. O dono pediu o registro.
- **Onde:** `noturno/itens.json` e `noturno/BACKLOG.md` (gerado).
- **Conferência:** `noturno.py backlog gerar`; `noturno.py checar`; `validar_docs.py`.
- **Docs atualizadas:** backlog

### FinOps executivo implantado: painel publicado e 2 alertas pausados
- **O que mudou:** `bundle deploy -t dev` do `finops` (painel `pos_venda · FinOps` e os alertas de custo anômalo e de
  regressão de consulta, pausados). No primeiro deploy, o `paineis.py api` apontou deriva nos textos das 3 primeiras
  páginas: o AI/BI junta as linhas do texto sem separador, e o título e o parágrafo viravam um título só. O
  `texto()` de `finops/gerar_painel.py` passou a terminar cada linha com `\n` e a separar com uma linha em branco,
  como o `paineis_financeiros/gerar_paineis.py`. O painel foi gerado e implantado de novo.
- **Por quê:** o sim do dono para o deploy ("Sim, faça o deploy"); a sessão do FinOps não tinha permissão para o
  `bundle deploy`.
- **Onde:** `finops/gerar_painel.py`, `finops/src/pos_venda_finops.lvdash.json` (gerado); no workspace, o painel
  `01f1f66008611aba8b6f8f5a00d48c55` e os alertas `1176854995734141` e `1176854995734140`.
- **Conferência:**
  - deploy: 3 recursos criados; depois da correção, 1 alterado e 2 iguais;
  - `lakeview get-published`: `embed_credentials` verdadeiro;
  - `alerts-v2 get-alert`: os 2 alertas com `PAUSED`;
  - `paineis.py api`: o painel do FinOps com 0 erros e 0 avisos (1 dica: sem Genie ligada);
  - `paineis.py checar`: 9 painéis, 0 erros.
- **Não verificado:** o disparo real dos alertas, que ficam pausados até o dono ligar.
- **Docs atualizadas:** testado × pendente (FinOps)

### Star schema para base financeira: revisão e 5 lacunas no backlog (C42, N101 a N105)
- **O que mudou:** o backlog ganhou a decisão C42 e os itens N101 a N105. Nenhum código ou objeto do workspace mudou.
- **Por quê:** o dono perguntou se os star schemas seguem as boas práticas de fatos e dimensões para uma base
  financeira. A gold segue Kimball no essencial: grão declarado, chave por hash, membro `NAO_INFORMADO`, tipo 7 em
  apólice e cliente, dimensões conformadas, snapshot periódico com saldo semiaditivo ao lado da fato de transação,
  `DECIMAL(14,2)`, data com papéis, ponte N:N e chaves declaradas (P05, P07, P08, P19). Para uma base financeira
  auditável, faltam:
  1. o estorno entra como movimento, e não apagando a baixa (hoje a `fact_baixa` é regravada e a CTE `est` de
     `carga_diaria/gerar_carga.py` remove a baixa estornada);
  2. o pagamento parcial (a chave `pendencia_id` admite uma baixa só). Os itens 1 e 2 dependem do grão (C42) e viram
     o N101;
  3. o snapshot acumulado do ciclo da pendência (N102);
  4. a `dim_data` com dia útil, feriado nacional e período contábil (N103);
  5. o fechamento mensal congelado (N104).

  Ficou também a conferência das colunas de auditoria nas fatos (N105), que não foi verificada.
- **Onde:** `noturno/itens.json` e `noturno/BACKLOG.md` (gerado).
- **Conferência:** `noturno.py backlog gerar`; `noturno.py checar`; `validar_docs.py`.
- **Docs atualizadas:** backlog

### Host do workspace vem do perfil do CLI, não do databricks.yml (C30, opção A)
- **O que mudou:** os 7 bundles com `workspace.host` fixo no target `dev` (`carga_diaria`, `medalhao`, `conformidade`,
  `tuning`, `paineis_financeiros`, `sustentacao` e `dqx_studio/painel`; o item falava em 3) ficaram sem host: ele vem
  do perfil do CLI (`--profile dbx-workshop` ou `DATABRICKS_CONFIG_PROFILE`), como já era o `warehouse_id` dos
  painéis. `mode`, `variables` e as agendas do `dev` não mudaram (L106). Nenhum gerador escreve `databricks.yml`; os
  bundles de `dqx_codigo` e `dominios/*` já não tinham host. O `noturno.py` ganhou `hosts_fixos()`: o `checar` falha e
  o `testar` (no CI) reprova se algum `databricks.yml` voltar a ter host, no topo ou num target.
- **Por quê:** decisão do dono (opção A): reaplicar o framework em outro workspace sem editar arquivos.
- **Onde:** os 7 `databricks.yml`, `noturno/noturno.py`, `docs/06_GUIA_BASE_BRUTA.md` (etapa 0),
  `specs/aplicar-base-bruta/PASSO_A_PASSO.md` (passo 0 e T3.3) e `carga_diaria/README.md`.
- **Conferência:**
  - `bundle validate -t dev --profile dbx-workshop` nos 7 bundles, antes e depois: OK. Agendas, variáveis resolvidas e
    `root_path` iguais (carga `UNPAUSED` 05:00, sonda `UNPAUSED` 06:45, alerta `UNPAUSED` 06:20, medalhão `PAUSED`);
  - o `validate -o json` deixa de trazer `workspace.host` quando ele vem do perfil. A prova do host foi o `bundle
    summary -t dev` com `DATABRICKS_CONFIG_PROFILE=dbx-workshop`: nos 7, as URLs dos recursos estão no mesmo host de
    antes, e os 13 recursos já implantados aparecem com o id (o estado do deploy é o do mesmo workspace);
  - `noturno.py testar`: 2 casos novos (o exemplo acha o host no target e no topo e deixa passar o bundle sem host; o
    repositório não tem host fixo).
  - deploy dos 7 em 12/12, com o sim do dono (`bundle deploy -t dev --profile dbx-workshop`, um por vez): todos OK,
    com 0 recursos criados, alterados ou apagados (13 inalterados). No workspace, pela API: carga `UNPAUSED` às 05:00,
    sonda `UNPAUSED` às 06:45, alerta de sustentação `UNPAUSED` às 06:20 e os 2 jobs do medalhão `PAUSED`, como
    antes. `deriva_deploy.py verificar`: 0 bundles com deriva (os 7 implantados de `a27dd4b`).
- **Docs atualizadas:** guia 06 (etapa 0) · passo a passo · README da carga · backlog (C30)

### Descoberta conferida pela Genie num espaço próprio, fora do grupo da C01 (C29 opção A, N28)
- **O que mudou:**
  - O dono escolheu a opção A do C29: a descoberta da base é conferida pela Genie num espaço novo, `descoberta`.
  - O espaço está em `governanca/genie.py`. Ele lê a bronze de eventos e o cadastro de apólices, não usa metric
    view nem correspondência de valores, e as instruções pedem só agregados, sem identificador de pessoa.
  - O espaço fica fora do grupo `genie_pos_venda_leitores` (C01). `FORA_DO_GRUPO` lista o espaço, e o
    `acesso_genie.py` continua repassando só as fontes do analista e do diretor.
  - `genie.py criar` aceita os nomes dos espaços (`criar descoberta`) e junta os ids ao `espacos.json`, em vez de
    sobrescrever. `perguntar()` saiu do `avaliar()` para ser usada também pela descoberta.
  - N28: o `descobrir_base.py descobrir ... --genie <espaco_id>` monta até 12 perguntas a partir dos achados:
    negativos, combinações de status e identidades que não fecham. Cada pergunta tem um SQL de referência só de
    agregado.
  - A Genie recebe cada pergunta. O SQL dela roda de novo com teto de 1.000 linhas, e o resultado inteiro é comparado
    pelo `comparar_linhas` do `genie.py`.
  - Quando bate, só o agregado de referência é guardado, com o selo [Genie conferida]. Quando não bate, a pergunta
    vira pergunta ao dono e entra como descartada, sem guardar o que a Genie devolveu.
- **Por quê:** a descoberta roda na bronze e no cadastro, e essas tabelas não são fontes dos espaços da C01. Pôr a
  bronze no espaço analista daria ao grupo leitura de tabela com dado pessoal (opção B).
- **Onde:**
  - `governanca/genie.py` e o `governanca/genie/descoberta.json` gerado (`analista.json` e `diretor.json` não mudaram);
  - `governanca/acesso_genie.py` (docstring, `carregar_plano(ids)` e o teste novo);
  - `governanca/descobrir_base.py` (`perguntas_genie`, `com_teto`, `conferir_genie`, `relatorio_genie` e o
    `--genie`);
  - SPEC § 13, AGENTS.md ("Fonte × gerado"), `docs/09_TESTADO_E_PENDENTE.md`, `noturno/itens.json` (C29 feito,
    N28 com a opção registrada) e o BACKLOG.
- **Conferência (sem rede):**
  - `genie.py testar` passa, com 4 casos novos do espaço da descoberta;
  - `acesso_genie.py testar` passa (13 casos): com o id da descoberta no `espacos.json`, nenhuma fonte dela entra
    no plano. O `acesso_genie.json` gerado de novo é idêntico ao anterior;
  - `descobrir_base.py testar` passa, com 12 casos novos. Uma Genie falsa no SQLite acerta com outros apelidos,
    erra o número, troca a medida, devolve linhas cruas, não gera SQL e gera SQL que falha;
  - na descoberta gravada do pos_venda (`specs/ensaio_pos_venda_bronze/`), saem 5 perguntas.
- **Conferência no workspace (com o sim do dono, 12/12):**
  - `genie.py criar descoberta` criou o espaço `01f1f63a7646124ba32bd03c152c6671`. O `espacos.json` manteve os ids
    do analista e do diretor;
  - `descobrir_base.py descobrir <bronze> <cadastro> --saida specs/ensaio_pos_venda_bronze --genie <id>`: **5 de 5
    perguntas com o selo [Genie conferida], 0 descartadas**. Bateram 527 linhas com `valor_parcela` negativo, 526
    com `valor_total_pendente` negativo, as 51 combinações de `status_cobranca` × `status_apolice` e as identidades
    que não fecham (849 e 1.945 linhas). O SQL de cada resposta está no `descoberta.json`, sem coluna pessoal;
  - a descoberta da bronze rodou de novo: 1.752.105 linhas (eram 1.718.895 em 05/12), com 13 perguntas para o dono
    (eram 8). O cadastro tem 260.482 linhas e 4 perguntas. As duas cifras saem dos dados novos, não do código;
  - acesso conferido pela API: nenhum principal tem permissão direta na bronze nem no cadastro. O grupo
    `genie_pos_venda_leitores` não está no schema bronze nem na ACL do espaço `descoberta`, e o
    `acesso_genie.json` gerado de novo não mudou. A rodada ficou dentro da estimativa: 5 mensagens à Genie e as
    consultas da descoberta.
- **Docs atualizadas:** SPEC § 13 · AGENTS.md · testado × pendente · backlog · inventário.
### Visão executiva e operacional de custo e consumo no FinOps (painel "pos_venda · FinOps")
- **O que mudou (no workspace, com o sim do dono a D1–D4, repassado pela sessão principal):**
  - `gerar_finops.py aplicar`: 7 visões novas em `pos_venda.finops` e 2 visões de alerta.
    - `exec_custo_mensal`: diretor de dados; total, por projeto, variação e previsão de fim de mês.
    - `exec_area_usuaria`: diretor da área; custo, uso e custo unitário por pergunta, abertura, consulta e execução.
    - `forecast_custo`: `ai_forecast` de 30 dias, total e por funcionalidade, com plano B em SQL no gerador (D3).
    - `anomalia_impacto`: o que puxou cada dia anômalo, por funcionalidade, recurso, projeto e consumidor.
    - `consumo_por_pessoa`: e-mail na visão com tag e pseudônimo no painel (D1).
    - `consultas_regressao`: assinatura sha2 do texto sem literais, R11; p50 de 7 dias × linha de base de 8 a 35 dias.
    - `erros_tendencia`: classe do erro, semana × semana, em qualquer computação.
    - `alerta_custo` e `alerta_regressao`: o que cada alerta SQL avisa.
  - `custo_sql_por_consulta` ganhou `executado_por`. A tag `dado_pessoal = contato` foi posta nela e em
    `consumo_por_pessoa.consumidor`, por SQL, e registrada em `DADO_PESSOAL_EXTRA` (`governanca/ontologia.py`).
  - `finops/gerar_painel.py` (novo) gera o painel "pos_venda · FinOps", com 6 páginas, 19 datasets e 52 widgets,
    nas cores de `docs/marca/marca.json` e com `embed_credentials`. Gera também 2 alertas SQL pausados (D4), num
    bundle novo, `finops/databricks.yml`, que entra na validação do CI.
- **Por quê:** faltavam o painel de custo para os diretores e o operacional, o forecast, a explicação das anomalias, o
  custo por consumidor e a regressão de consulta, levantados em 12/12 ([PLANO_EXECUTIVO.md](../finops/PLANO_EXECUTIVO.md)).
- **Onde:**
  - código: `finops/gerar_finops.py`, `finops/gerar_painel.py` e `finops/databricks.yml`;
  - gerados: `finops/finops.sql`, `finops/src/pos_venda_finops.lvdash.json`, `finops/resources/finops.yml` e
    `finops/conferencia.json`;
  - apoio: `governanca/paineis.py` (2 datasets que podem ficar vazios), `governanca/ontologia.py` e
    `.github/workflows/ci.yml`.
- **Conferência:**
  - `gerar_finops.py conferir`:
    - 28/28 visões e 2 metric views responderam (14:58 UTC);
    - a consulta única das checagens novas levou 13 min no warehouse e o cliente desistiu aos 10;
    - separada em quatro, com espera de 30 min, `conferir --sem-contagem` passou nas 19 checagens;
    - totais: base = billing (35.395 linhas, US$ 1.605,85 até D-2), projeto e funcionalidade = base (US$ 1.656,98),
      `exec_custo_mensal` = base, consumo SQL = rateio (US$ 1.233,08);
    - deltas da anomalia = delta do dia (17 dias, diferença máxima de US$ 0,000035) e forecast com 9 séries, 0 fora;
    - backtest de 14 dias: previsto US$ 162,66 × real US$ 297,20, 14 de 14 dias na faixa;
    - regressão sem texto, 509 assinaturas e 2 regressões; erros 3.203 = `query.history`.
  - `paineis.py checar --painel finops`: 0 erros e 0 avisos (1 dica, D01: sem Genie ligada).
  - `paineis.py conferir --painel finops`: 0 erros, com os 19 datasets e os widgets compilados.
  - `bundle validate -t dev`: 2 alertas `PAUSED` e `embed_credentials` verdadeiro.
- **Não verificado:**
  - o `bundle deploy` (painel publicado e alertas pausados): o permissionamento desta sessão recusou o comando e o
    deploy ficou com o dono. Por isso o `paineis.py api` do painel publicado e o disparo real dos alertas também
    ficaram de fora;
  - `noturno.py checar` falha em 2 checagens só porque roda dentro de `.claude/worktrees/` (o filtro `local()` do
    `validar_docs.py` olha o caminho absoluto). Numa cópia fora de `.claude`, o `validar_docs.py` deu "documentação ok"; o
    `deriva_deploy.py testar`, que precisa do `.git`, passou no worktree.
- **Custo de cota:** 130 min de warehouse em 219 comandos, de 3 a 4 vezes a estimativa (L148).
- **Docs atualizadas:** lições (L148) · README do finops (visões, painel, conferência e números) · plano executivo
  (situação e custo real) · situação · testado × pendente · AGENTS (onde está cada resposta e fonte × gerado) · inventário

### Regressão dos ensaios: cada asserção de função composta é um cenário próprio (N98)
- **O que mudou:** o `governanca/regressao_ensaios.py` transforma cada `assert` das funções do ensaio num cenário
  próprio, `fn():linha N`. Quando o `main` chama a função, a asserção que falha é registrada e a função segue para a
  próxima. Asserção num laço vira um cenário por linha, com a primeira falha. Dentro de um teste do unittest ou de
  outra função, a asserção falha como sempre. O cenário `fn()` passou a dizer só se o resto da função rodou, e uma
  função cobre as próprias asserções em `PASSAM_DE_PROPOSITO`.
- **Por quê:** a reavaliação de 10/12 (prioridade média) mostrou que, numa função composta, a primeira asserção que
  falhava impedia as seguintes de rodar. Esses casos de aceite ficavam sem execução própria, e o CI não os vigiava.
- **Onde:** `governanca/regressao_ensaios.py` e a linha de base `governanca/regressao_ensaios.json`, gravada de novo.
- **Conferência:**
  - `regressao_ensaios.py testar`: 18/18, com 2 casos novos (a segunda asserção roda e é registrada com a primeira
    falhando; a asserção num laço dá um cenário por linha) e o caso do N83 atualizado;
  - `rodar`: 15/15 arquivos e **124 cenários (eram 76)**. As 48 asserções novas nunca tinham rodado: 17 falham
    (estado corrigido) e 31 passam. As 31 foram triadas uma a uma, e nenhuma reproduz defeito: são preparação,
    controle ou constatação, com o motivo em `PASSAM_DE_PROPOSITO`. Nenhum desfecho de arquivo mudou;
  - uma cascata ficou registrada: em `ensaio_gabarito_e_saldos.py`, a `conferir_gabarito()` agora passa da linha 50
    (que falha, o estado corrigido) e quebra adiante com `IndexError`.
- **Docs atualizadas:** testado × pendente (resiliência do framework) · backlog (N98)

### Trilha A com a grafia do status normalizada e as métricas do próprio DQX (N100, N95, P41)
- **O que mudou:**
  - N100: o `dqx_codigo/aplicar_dqx.py` normaliza a grafia do status na entrada a partir do parâmetro
    `grafia_status_desde`, com a mesma expressão da barreira (`EM COBRANCA` vira `EM_COBRANCA`, `pendente` vira
    `PENDENTE`; `PAGO` continua reprovado), e guarda o original em `_status_cobranca_origem`. O bundle passa
    `2027-01-11`, e `gerar_catalogo.py testar` ganhou um caso que confere essa data com o início da versão 2 de
    `status_cobranca_invalido` no catálogo. A regra aprovada não mudou (P41).
  - N95: o notebook usa o observador do DQX (`DQMetricsObserver`) e grava as métricas por checagem (`check_metrics`:
    `rule_fingerprint`, `checked_count`, erros e avisos) na tabela nova `pos_venda.dqx_codigo.dq_metricas_checagens`.
    O `regras/catalogo/eval_vigencia.py` ganhou o comando `metricas` (warehouse), que compara as impressões calculadas
    pela V5 com as do DQX e o `checked_count` de cada checagem com a contagem do filtro da vigência dela.
- **Por quê:** a trilha A julgava a grafia de origem e reprovava 45 linhas de 11/01, contra 17 da barreira. A V5 só
  tinha sido conferida sem rede; faltava provar pela métrica que cada versão rodou só no seu período.
- **Onde:** `dqx_codigo/aplicar_dqx.py`, `databricks.yml` e `README.md`; `regras/catalogo/gerar_catalogo.py`,
  `eval_vigencia.py` e `README.md`. No workspace, o deploy do bundle e a run 936485520750259, com o sim do dono ("Sim,
  deploy e rode").
- **Conferência:**
  - `eval_vigencia.py testar`: 31/31, com 4 casos novos da comparação (impressão trocada, contagem fora da vigência,
    métrica a mais e a menos); `avaliar`: ok; `gerar_catalogo.py testar`: todos os testes passaram;
  - a run 936485520750259 terminou com SUCCESS;
  - na `pos_venda.regras.v_falhas_regras`, `status_cobranca_invalido` v2 em 11/01 passou de 45 para **18 no DQX × 17
    na barreira**. A diferença é 1 linha PAGO com tipo de evento nulo, que a barreira barra pelo tipo (um motivo por
    linha), e o DQX conta nas duas regras. De 10/01 a 13/01, os outros dias ficam iguais (0 × 0);
  - `eval_vigencia.py metricas`: as 21 impressões calculadas são iguais às 21 do DQX, e cada checagem checou só as
    linhas da sua vigência: v1 1.726.990 (até 10/01), v2 25.115 (desde 11/01), sem versão 1.752.105.
- **Docs atualizadas:** README do catálogo (V5) · README do `dqx_codigo` · testado × pendente (catálogo de regras com
  vigência) · backlog (N95, N100)

### Regras do DQX Studio com as versões 2 do catálogo (C41, P41, L147)
- **O que mudou:** 4 regras do Studio passaram a julgar cada dia pela versão vigente:
  - `status_cobranca_valido`, com CANCELADO;
  - `tipo_evento_valido`, com ESTORNO;
  - `valores_seguem_regras_de_calculo` e `multa_e_2_por_cento_da_parcela`, com a multa v2;
  - `versao_paga_e_a_corrente`, em que o estorno reabre a pendência.

  O início de cada versão vem do catálogo (`regras/catalogo/catalogo_regras.yml`), e a regra escolhe a versão pela
  data do dado dentro da própria expressão (`CASE`), sem `filter`, porque a 0.1.2 pontua a checagem com filtro contra
  todas as linhas (C35). O nome das regras não mudou. No bronze, o status v2 lê a grafia normalizada, como a barreira:
  PAGO continua barrado.

  O `registro_studio.py aplicar` reaproveitava o modelo do Registro só pelo nome e não teria levado as expressões
  novas. Agora reaproveita só com nome e definição iguais (`_assinatura`). O comando novo `diferenca` mostra, sem
  gravar, o que o `aplicar` mudaria. Os 5 modelos antigos ficam no Registro, sem aplicação, como histórico.
- **Por quê:** desde a carga de 11/01/2027, o Studio acusava como erro o que as versões 2, aprovadas pelo dono,
  aceitam: CANCELADO, ESTORNO e a multa v2. A barreira e o DQX como código já liam o catálogo; o Studio tinha as listas
  escritas à mão.
- **Onde:** `dqx_studio/regras/definir_regras.py`, `registro_studio.py` e `checks/*.json`; no app, 7 modelos novos no
  Registro, aplicados às 5 tabelas monitoradas afetadas (`v_bronze_eventos_janela`, `v_silver_eventos_aptos_janela`,
  `v_fato_snapshot_janela`, `silver.pendencia_atual` e `silver.pendencia_hist`), com o sim do dono ("Sim, aplique e
  rode").
- **Conferência:**
  - antes de aplicar, a contagem antiga × nova no warehouse. Desde 11/01: status 71 → 18 no bronze, 21 e 26 → 0 na
    silver; ESTORNO 33 → 0; cálculo e multa da fato 55 → 0. Antes de 11/01, nada mudou além da versão PAGA que o
    estorno reabriu (5 → 4);
  - `definir_regras.py`: 260 regras, nenhuma coluna inexistente;
  - `aplicar`: 7 modelos criados, as 5 tabelas aplicadas, submetidas e aprovadas (200). `diferenca` depois: 72 = 72,
    nenhum novo;
  - `executar`: as 5 tabelas com SUCCESS e as notas recalculadas. Na quarentena do Studio (`dq_quarantine_records`, a
    última execução de cada tabela), as 5 regras desde 11/01 deixam só falhas reais: status 18 no bronze (o PAGO, que a
    barreira também barra) e cálculo 50 no bronze (incidentes, = barreira). Ficaram 0 na silver e na fato; antes de
    11/01 restaram 23 e 113 no bronze e 4 na `pendencia_hist`, como antes.
- **Limite:** a `versao_paga_e_a_corrente` vê uma linha só. Ela aceita uma versão PAGA encerrada a partir de 11/01 sem
  conferir se a versão seguinte é mesmo um ESTORNO; o resto fica com a barreira.
- **Docs atualizadas:** lições (L147) · testado × pendente (catálogo de regras com vigência) · backlog (C41)

### Políticas de uso serverless criadas e ligadas (C02, P44)
- **O que mudou:** as 3 políticas de uso (`pos-venda`, `observabilidade`, `piloto-credito`) foram criadas pela tela,
  com as 4 tags de cada perfil. Os IDs estão em `politica_id` de `governanca/tags_obrigatorias.yml`, e o
  `budget_policy_id` está nos 9 recursos dos bundles:
  - 8 do perfil pos-venda (carga diária, setup, silver, sonda, DQX como código, medalhão SQL, job e pipeline do
    medalhão);
  - 1 do piloto de crédito, pelo gerador `gerar_medalhao.py`, que lê o ID do arquivo de tags (`politica_uso()`).

  Pela API, os apps `dqx-studio` e `genie-ontology-readiness` e o job `dqx-studio-task-runner` foram vinculados à
  `pos-venda`. Antes disso, o service principal `dqx-task-runner-sp`, que roda o job, recebeu pela aba Permissions
  da política a permissão "Serverless usage policy: User", a mínima. Os testes de tags passaram a isolar a política,
  porque, com os IDs reais, 5 casos achavam a falta do vínculo.
- **Por quê:** o C02 pede o custo serverless com dono. A política carimba as tags no `system.billing.usage` de apps e
  jobs, inclusive de apps, que não aceitam tags próprias. O dono pediu ("tente vc colocar"), porque as políticas que
  tinha criado não foram salvas: a lista estava vazia.
- **Onde:** as políticas em Settings > Compute > Serverless usage policies; `governanca/tags_obrigatorias.yml` e
  `.py`; os YAMLs de `carga_diaria`, `conformidade`, `dqx_codigo` e `medalhao`; `dominios/piloto_credito/gerar_medalhao.py`
  e o job gerado; o deploy dos 5 bundles.
- **Conferência:**
  - `tags_obrigatorias.py checar`: 10 recursos de bundle, 0 falhas;
  - `testar`: 12/12;
  - `bundle validate -t dev`: Validation OK nos 5 bundles, e os 5 deploys passaram;
  - `inventario`: 12 recursos com política (9 jobs e pipelines dos bundles, os 2 apps e o task-runner);
  - `noturno.py checar`: 44/44.

  O PLT01 e o CO-03 serão medidos pela sonda das 06:45. O primeiro uso com as tags da política aparece no billing no
  dia seguinte.
- **De fora, à espera do dono:**
  - os 6 jobs da observabilidade: o bundle deles é só leitura, vinculá-los seria a 4ª exceção, e um deploy daquele
    bundle desfaria o vínculo (L121);
  - o pipeline avulso "New Pipeline 2026-11-18", sem dono;
  - as tags `environment` e `cost_center` do task-runner;
  - o `cost_center` definitivo dos 3 perfis.

  A API de permissões não aceita política de uso (`budget-policies` e `usage-policies` não são tipos), e a permissão
  só se dá pela tela.
- **Docs atualizadas:** testado × pendente (P44, E7) · backlog (C02)

### C08 com base real: destino do arquivo criado (`piloto_real.bruto.entrada`)
- **O que mudou:** no workspace, o catálogo `piloto_real`, o schema `bruto` e o volume gerenciado `entrada`, vazios,
  para o arquivo da base real que o dono vai subir (G0 do C08). Nomes genéricos (R10); o nome real da base fica só no
  mapa local `specs/.local/origens.yml`.
- **Por quê:** o workspace não tinha base real de negócio (só as sintéticas do projeto, o demo do DQX Studio, a
  observabilidade e o `samples`); o dono escolheu subir um arquivo seu e aprovou o destino ("Sim, crie").
- **Onde:** `piloto_real.bruto.entrada`, por SQL no warehouse (`CREATE CATALOG/SCHEMA/VOLUME IF NOT EXISTS`).
- **Conferência:** `databricks volumes read piloto_real.bruto.entrada` → MANAGED; `databricks fs ls` no volume → vazio.
  A criação do catálogo pela API falhou no Free Edition (Default Storage), e o SQL funcionou (L146).
- **Docs atualizadas:** lições (L146) · framework (contagem de lições) · backlog (C08)

## 11/12/2026

### Versão v1.6.1: aceite do framework (N96, N97, N99) e a carga que anda sozinha
- **O que mudou:**
  - E9 (`governanca/antes_depois.py`): a qualidade só conta como medida com a prova de execução
    (`qualidade_conferencia.json`, com toda regra do YAML na última execução); dimensão fora do plano conta uma vez.
  - Piloto de crédito: `gerar_medalhao.py qualidade` grava `specs/piloto_credito/qualidade_conferencia.json` (21
    checagens da última execução do DQX, com apelidos).
  - Deriva (`governanca/deriva_deploy.py`): compara a cópia do workspace com os bytes do `HEAD`, não com a cópia local,
    e avisa a edição sem commit.
  - Carga (`carga_diaria/gerar_carga.py`, `resources/carga_diaria.job.yml`): padrão `proximo` = o dia seguinte ao último
    do bronze; a fato snapshot lê o dia por task value; sustentação conta `proximo` como 1 dia processado.
  - Backlog: N96 a N100; lição L145; SPEC (E9) e AGENTS.md citam a prova de execução.
- **Por quê:** os 2 achados de prioridade alta da reavaliação de 10/12 e a carga agendada que gravava 0 linha (a
  simulação anda à frente do calendário). Pedido do dono: "faça o recomendado".
- **Onde:** os arquivos acima; no workspace, o bundle `carga_diaria` e o dia 2027-01-12.
- **Conferência:**
  - Sem rede: `antes_depois.py testar` 20/20, `deriva_deploy.py testar` 18/18, `gerar_medalhao.py testar` 26/26,
    `conferir_dia.py testar` 24/24, `noturno.py checar` 44/44, `validar_docs.py` ok.
  - E9: crédito 9 de 9, sinistros 1 de 9 com 8 fora do plano, `checar` sem falha nos dois.
  - Carga sem parâmetros (run 271568890057881, SUCCESS nas 8 tarefas): `proximo` virou 2027-01-12, 8.214 linhas no
    bronze = silver 8.214 + quarentena 0; foto de 12/01 na fato snapshot com 269.127 linhas.
- **Docs atualizadas:** versões · situação · lições (L145) · SPEC · AGENTS.md · testado × pendente · backlog

### Versão v1.6.0 fechada: regras que mudam com o tempo
- **O que mudou:** a seção da v1.6.0 em `docs/VERSOES.md` (19 commits desde a v1.5.1). Para fechar, com o sim do dono
  ("Sim, feche a v1.6.0"): `bundle deploy -t dev` do `dqx_codigo`, que estava com deriva desde as versões 2
  (`checks_pendencias.yml`), e uma execução do job `pos_venda_dqx_codigo` (run 463750584147280, SUCCESS).
- **Por quê:** o pedido do dono de fechar uma versão; o deploy zera a deriva e mede o `email_ausente` v2, que estava sem
  medida na trilha A.
- **Onde:** `docs/VERSOES.md`, `docs/README.md` (versionamento), `docs/09_TESTADO_E_PENDENTE.md`,
  `governanca/tags_inventario.json` (regravado pela conferência); no workspace, os arquivos do bundle `dqx_codigo` e
  as tabelas de `pos_venda.dqx_codigo`.
- **Conferência:**
  - Sem rede: `validar_docs.py` ok, `apelidos.py verificar` ok, `noturno.py checar` 44/44.
  - Pela API: `paineis.py api` 8 painéis, 0 erros e 0 avisos; `tags_obrigatorias.py inventario` 10 de 18 jobs e
    pipelines com as 4 tags (igual à v1.5.1, depende do C02); `deriva_deploy.py verificar` 10 bundles, 0 com deriva.
  - DQX como código: as 4 versões 2 julgaram as 8.414 linhas de 11/01 e as versões 1 as 1.726.990 anteriores
    (`email_ausente` v2: 199 reprovadas; `tipo_evento_invalido` v2: 49, igual à barreira; `valores_fora_da_regra` v2:
    50); `gerar_catalogo.py conferir` tudo ok, DQX = válidos + quarentena (1.735.404).
  - **Achado:** `status_cobranca_invalido` v2 reprova 45 linhas na trilha A e 17 na barreira: a trilha A julga o dado
    cru (18 `PAGO` e 27 grafias que a barreira normaliza antes de julgar). Fica nas limitações da versão.
- **Docs atualizadas:** versões · situação · testado × pendente

## 10/12/2026

### Reavaliação independente da adoção após a v1.5.1

- **O que mudou e por quê.** A revisão em `b7d1293` testa as correções de aceite, examina os usos do framework e documenta como medir o valor num primeiro piloto real.
- **Onde.** [reavaliação de 10/12](../analise_independente/rodada_2026-12-10/README.md) e [contraprovas](../analise_independente/rodada_2026-12-10/VERIFICACAO.md).
- **Conferência.** `noturno.py checar` 44/44. Manifesto com 15 arquivos e 76 desfechos de cenário esperados. V1 a V5 aprovaram os três conjuntos e 27/27 casos. O E9 passou nos dois pilotos e rejeitou a pasta vazia. Novas contraprovas reproduziram aceite de qualidade com YAML vazio, deriva mascarada pela cópia local e cenário interno pulado.
- **Docs atualizadas.** Índice de análises, Situação, P49, quadro testado × falta testar e inventário.

### Dia simulado 11/01/2027 carregado: multa v2 no SQL (C37, N93), estorno e grafia do status (N88)
- **O que mudou:**
  - **Catálogo de regras:** a `valores_fora_da_regra` (multa v2: sem multa no dia do vencimento) e a
    `tipo_evento_invalido` (aceita `ESTORNO`) ganharam a versão 2, vigente desde 11/01/2027. O dono aprovou as duas em
    10/12 ("Sim, os três"). São 21 versões.
  - **Barreira:** lê a vigência das três regras com versão 2. Desde 11/01, normaliza a grafia do status (`EM COBRANCA`
    vira `EM_COBRANCA`, `pendente` vira `PENDENTE`). A quarentena guarda o status como chegou, na ordem de colunas do
    bronze.
  - **Silver:** o `ESTORNO` reabre a pendência. `PAGA` volta a `PENDENTE`, sem data nem valor pago.
  - **Fato das baixas:** não conta a baixa estornada depois.
  - **Gerador e fato snapshot:** escolhem a multa pela data do dado.
  - **Dia 11/01:** recebe de novo os casos plantados I04, I16 e I17.
  - **Conferência da manhã:** o `conferir_dia.py` acusa uma carga que grava 0 linhas. O notebook 10 passou a informar
    `gravadas`.
- **Por quê:** a carga agendada carrega a data do calendário (2026-12-10). Esse dia já estava no bronze, então ela
  gravou 0 linhas em 08, 09 e 10/12 e marcou SUCCESS. O dia 11/01, onde começam as versões 2, nunca entraria pela
  agenda. Sem o SQL, o dado desde 11/01 seria julgado pela multa v1.
- **Onde:**
  - código: `regras/catalogo/catalogo_regras.yml`, `gerar_catalogo.py` (testes), `carga_diaria/gerar_carga.py` e os
    gerados (notebooks 10, 30 e 35, a barreira, a silver e a quarentena), `carga_diaria/conferir_dia.py`,
    `dqx_codigo/checks_pendencias.yml`;
  - workspace: `gerar_catalogo.py aplicar` (catálogo e visões de `pos_venda.regras`, com as tags e as Wikis devolvidas
    pelo `aplicar_semantica.py`: 187/187), `bundle deploy -t dev` da carga (agenda mantida) e a carga manual de
    2027-01-11 (run 877955421426099).
- **Conferência** (o run 877955421426099 terminou com SUCCESS nas 8 tarefas):
  - **Carga e portão:** 8.414 linhas novas no bronze; portão 42/42.
  - **Bronze × silver × quarentena:** 8.414 = 8.299 + 115.
  - **Quarentena:**
    - `status_cobranca_invalido`: 17, todos `PAGO` como chegou;
    - `tipo_evento_invalido`: 49, todos de tipo nulo;
    - `valores_fora_da_regra`: 49.
  - **Silver:**
    - 0 status fora do domínio;
    - `CANCELADO`: 26 aptos;
    - `EM COBRANCA` e `pendente`: 27 normalizados;
    - `ESTORNO`: 33 aptos, nenhum com data de baixa, e 8 que chegaram `PAGA` gravados `PENDENTE`.
  - **Histórico (SCD2):** as 33 pendências com estorno têm a versão corrente em aberto.
  - **Fato das baixas:** 0 baixa estornada.
  - **Fato snapshot:**
    - em 11/01: 267.813 linhas, 0 fora da multa e do total v2, 0 sem par de status;
    - em 10/01: 266.601 linhas, 0 fora da v1.
  - **`v_falhas_regras`:** versão 2 das três regras em 11/01 e versão 1 em 10/01.
  - **Nota da barreira em 11/01:** 99,88 (parcial, cobertura 0,6).
  - **Checagens locais:** `gerar_catalogo.py conferir` todo ok (6.827 falhas da barreira = 6.827 linhas da
    quarentena; 21 versões no Unity Catalog = YAML); `gerar_catalogo.py testar` ok; `eval_vigencia.py` ok e 27/27;
    `conferir_dia.py testar` 24/24; `noturno.py checar` 44/44.
  - **Não verificado:**
    - **Reabertura de uma pendência paga:** os estornos plantados caem em pendências que nunca tiveram versão `PAGA`
      (0 de 33).
    - **`email_ausente` v2 em 11/01:** a trilha A (`dqx_codigo`) não tem agenda.
    - **Multa v2 em atraso de 0 dia:** nenhuma linha apta em 11/01 tem 0 dia de atraso. O impacto da multa v2 no dado
      apto é zero, porque a barreira já recusa o vencimento no próprio dia.
    - **Regras do DQX Studio:** as regras escritas à mão ainda não conhecem as versões 2 (C41).
- **Commit:** em 11/12, depois de voltar do stash em que o noturno de 11/12 guardou o trabalho sem commit (C40); o
  item do Studio virou C41, porque o noturno usou o C38 para a CLI v1.31.0.
- **Docs atualizadas:** questionário do negócio, `regras/README.md`, backlog (N88, N93 e C37 feitos; C41 novo),
  `docs/09_TESTADO_E_PENDENTE.md`, inventário.

### Impressão digital do DQX na eval da vigência: V5 (N91, loop noturno)
- **O que mudou:** `regras/catalogo/eval_vigencia.py` ganhou a V5: calcula o `rule_fingerprint` de cada checagem do
  arquivo do DQX, com a mesma conta do DQX 0.17.2, e exige uma impressão por regra e versão aprovada, sem colisão. O
  comando `impressoes` lista a impressão → regra e versão de cada conjunto e base. O `testar` ganhou 4 casos.
- **Por quê:** desde a 0.17.0 o DQX grava, por checagem, `rule_fingerprint` e `checked_count` nas métricas
  (`check_metrics`). Com a impressão ligada à regra e à versão, dá para provar pela métrica que cada versão rodou só no
  seu período (P41). A V5 também pega o arquivo em que duas versões viram a mesma checagem: sem o filtro, a v1 e a v2
  da `email_ausente`, que só mudam o limite, colidem.
- **Onde:** `regras/catalogo/eval_vigencia.py`, `regras/catalogo/README.md`.
- **Conferência:** `eval_vigencia.py avaliar`: V1 a V5 ok nos 3 conjuntos (19 impressões no pós-venda, 20 no ensaio,
  4 a 7 por base no piloto); `testar` 27/27; `noturno.py checar` sem falha. A conta foi lida no código do DQX v0.17.2
  pelo `gh api` (`rule.py` e `rule_fingerprint.py`), sem baixar nem rodar nada.
- **Não verificado:** a réplica contra uma métrica real. As do Studio vêm de regras cadastradas no app (no Lakebase),
  com outros nomes e argumentos; a do DQX como código (`pos_venda.dqx_codigo.dq_metricas_regras`) não grava a
  impressão. Fica no N95 (classe D), com o gatilho do dia simulado 11/01/2027.
- **Docs atualizadas:** README do catálogo (eval da vigência)

### Paridade das regras sem o falso alarme do incidente I22 (N94, loop noturno)
- **O que mudou:** em `regras/paridade.py`, a checagem da silver conta como divergência de faixa só as linhas com a
  faixa no domínio da `dim_faixa_atraso` (ou nula); a faixa fora do domínio vai para a coluna nova
  `impacto_faixa_fora_do_dominio`, como `impacto_cpf_repetido`.
- **Por quê:** na rodada do N87, a paridade saiu com 1 por 322 linhas da silver com `SEM_FAIXA`, `07_ACIMA_365` e
  `01-15`, todas do incidente plantado I22 (faixa fora do domínio no arquivo de origem, de 26/12/2026 a 01/01/2027).
  É aviso, passa a barreira de propósito, e a gold recalcula a faixa pela função (0 divergência na gold).
- **Onde:** `regras/paridade.py`, `regras/README.md`.
- **Conferência:** `paridade.py` sai com 0: gold 34.293.070 linhas e silver 1.720.278 linhas sem divergência;
  `impacto_faixa_fora_do_dominio` = 322; quarentena 839 linhas, nenhum total reprovado aceito pela função.
- **Docs atualizadas:** README das regras

### A databrickslabs no guia de opções para LLM: 42 projetos ativos (N89, loop noturno)
- **O que mudou:** `referencias/databricks_solutions/labs.py` (novo) cataloga os 42 repositórios ativos da
  databrickslabs com os campos do `catalogo.py`, mais camada e práticas: DQX e dbldatagen como aplicados; ontos e
  ontobricks como adiados (a ideia já aplicada ou aproveitável, sem instalar app); sdp-meta e lakemeter-oss como
  candidatos; pytester e lsql como referência (relevância baixa); os outros 34 lidos pelo `gh` (descrição e README) e
  triados. `gerar_opcoes.py` lê `catalogo.json` e `labs.json`: cada opção ganhou o campo `organizacao`, os projetos
  Labs aparecem como `databrickslabs/<nome>` (o `vibescaler` existe nas duas orgs), a regra de desempate prefere a
  databricks-solutions e manda aproveitar a ideia de um projeto Labs sem instalar, e o contexto saiu de "37 práticas"
  e "sem CI/CD" para 53 práticas e CI em todo push. O vigia da org (`fontes_org` no `noturno.py`) filtra só a
  databricks-solutions, porque os Labs têm o vigia próprio.
- **Por quê:** a revisão da databrickslabs de 09/12 achou o guia só com a databricks-solutions; os 6 projetos triados
  ficavam só em `LABS_VIGIADOS`.
- **Onde:** `referencias/databricks_solutions/` (`labs.py`, `labs.json`, `repos_labs.json`, `gerar_opcoes.py`,
  `OPCOES_PARA_LLM.md`, `opcoes.json`), `noturno/noturno.py`, AGENTS.md (tabelas de consulta), README e framework.
- **Conferência:** `labs.py` passa na trava (os 42 ativos, nenhum a mais, sem repetido); `gerar_opcoes.py`: 191 opções
  (149 + 42); a pergunta "que opção usar para contrato de dados" acha o `databrickslabs/dqx` (já aplicado) e o
  `databrickslabs/ontos` (adiado), com o exemplo no guia; `fontes_org` devolve os mesmos 14 aceleradores vigiados de
  antes e nenhum repositório novo; nenhum README lido trazia instrução para o agente; `noturno.py checar` sem falha.
- **Docs atualizadas:** AGENTS.md (consulta e fonte × gerado) · README · framework (guia de opções)

### Catálogo da databricks-solutions em dia: 149 repositórios (N92, loop noturno)
- **O que mudou:** `repos_github.json` lido de novo pelo `gh repo list` (149 públicos, nenhum sumiu). `catalogo.py`
  ganhou `azgov-migration` (migração entre os dois ambientes do Azure Government) e `firefly-mini-auth` (autenticação de
  usuários de um produto de parceiro, com Okta e Vercel), os dois com relevância Nenhuma e fora do Free Edition. As notas
  de situação citam as versões novas: genie-ontology-readiness v1.5.2 (o app implantado só muda com deploy, C17), Genie
  Workbench v0.2.2, Declarative ABAC v0.17.0, lakeflow_framework v0.28.2 e os padrões WTD e QTD do
  uc-semantics-patterns (não usados: o negócio não pediu semana nem trimestre). `gerar_opcoes.py` e a página contam os
  repositórios do catálogo em vez do 147 escrito à mão. Gerados de novo: `CATALOGO.md`, `catalogo.json`,
  `OPCOES_PARA_LLM.md`, `opcoes.json` e a página.
- **Por quê:** a revisão de 09/12 achou 149 repositórios na org e o catálogo de 23/11 com 147.
- **Onde:** `referencias/databricks_solutions/`, README (mapa) e framework (P26 e a seção do guia de opções).
- **Conferência:** `catalogo.py` passa na trava de "nenhum repositório da org fora do catálogo" (149: 7 aplicados,
  2 propostos, 10 adiados); `gerar_opcoes.py`: 149 opções; READMEs dos 2 novos lidos pelo `gh api` (dado, sem
  instrução para o agente); `noturno.py checar` sem falha.
- **Docs atualizadas:** README · framework · nenhuma lição

### Multa versão 2: funções e cenários, antes do SQL (N87, loop noturno)
- **O que mudou:** `regras/funcoes.py` ganhou `valor_multa_v2(valor_parcela, dias_atraso)` (2% só com 1 dia de atraso
  ou mais; zero no dia do vencimento; nulo com dias negativos) e `valor_total_pendente_v2`. As funções da versão 1 não
  mudaram. `valor_pendente.feature` ganhou a regra "Multa versão 2, desde 11/01/2027" (6 cenários, com o passo "pela
  versão 2"); a regra da versão 1 passou a dizer que vale até 10/01/2027. `paridade.py` mede `impacto_multa_v2` na gold.
  A cópia do portão (`carga_diaria/src/portao_regras/`) foi gerada de novo por `gerar_carga.py`.
- **Por quê:** resposta 5 do questionário do negócio, aprovada pelo dono em 09/12 (C05): pagar no vencimento não é
  atraso. Pela L56, primeiro a função e os cenários, depois a paridade, e só então o SQL. A versão nova é uma função
  nova, não um parâmetro de data na antiga: a gold, a barreira, a checagem da versão 1 no catálogo, o DQX Studio e a
  Genie chamam `valor_multa(valor_parcela)`, e o dado de antes de 11/01/2027 continua julgado por ela (P41).
- **Onde:** `regras/funcoes.py`, `regras/features/`, `regras/paridade.py`, `regras/README.md`, o questionário e, no
  workspace, as 2 funções novas em `pos_venda.regras` (por `funcoes.py`, idempotente).
- **Conferência:** `funcoes.py`: 8 funções no schema, todas com descrição. `behave`: 42/42 cenários, 10 regras, 152
  passos. `paridade.py`: gold com 34.293.070 linhas e 0 divergência em faixa, multa, juros e total; `impacto_multa_v2`
  = 132 linhas (dias 0). Na silver, multa, juros, total e CPF com 0 divergência; a faixa diverge em 322 linhas, todas do
  incidente plantado I22 (faixa fora do domínio, aviso que passa a barreira, de 26/12/2026 a 01/01/2027), sem relação
  com a multa: a paridade passa a ignorá-lo no N94.
- **Não verificado:** o SQL (gerador, barreira com a versão 2 de `valores_fora_da_regra` e gold pela data do dado)
  fica para o N93, com deploy, antes do dia simulado 11/01/2027. O portão do job roda os 42 cenários só depois do
  próximo deploy da carga.
- **Docs atualizadas:** README das regras (funções e "regra de cálculo com versão") · questionário · testado e pendente

## 09/12/2026

### Conferência da FinOps com corte de D-2 (a maturidade volta a 2,8)
- **O que mudou:** em `finops/gerar_finops.py conferir`, as checagens "linhas da base FOCUS = linhas do billing" e
  "custo FOCUS = uso × preço de lista" comparam os dois lados só até D-2 (`date_sub(current_date(), 2)`). As de
  rateio (funcionalidade e projeto) seguem com o custo total da FOCUS (`custo_focus_total`).
- **Por quê:** a conferência gravada no commit 82f6188 registrou 35.387 × 35.389, porque o `system.billing.usage`
  recebeu linhas durante os 15 minutos da rodada. O dado estava certo, mas a maturidade lê o arquivo gravado e o
  pilar de operação caiu de 3 para 1 (média de 2,8 para 2,5). Lição L144.
- **Conferência:** `gerar_finops.py conferir`: conferência ok, 11 de 11 nos totais; linhas até D-2 34.439 = 34.439,
  custo até D-2 US$ 1.564,5434 = 1.564,5434, C34 com 3.461 linhas e 0 fora da regra. `maturidade.py avaliar`:
  operação de volta ao nível 3, média 2,8 de 3.
- **Docs atualizadas:** lições (L144) · maturidade (gerada)

### Com a cota de volta: P0 e versões 2 no Unity Catalog, FOCUS com quem rodou (C34), tags e triagem em lote (C05)
- **O que mudou (no workspace, com o sim do dono dado antes):**
  - `gerar_catalogo.py aplicar`: o catálogo de `pos_venda.regras` com a P0 (`baixa_sem_data_ou_valor_pago`) e as
    versões 2 de `status_cobranca_invalido` e `email_ausente` (desde 11/01/2027).
  - `gerar_finops.py aplicar focus_custo_uso`: `PrincipalId` e `RequesterDetails` com o `run_as` (C34).
  - `aplicar_semantica.py --so-tags` (só APIs de metadados): `dado_pessoal = contato` em `PrincipalId`,
    `RequesterDetails` e `x_ExecutadoPor`.
  - Triagem inicial em lote (questionário, resposta 7): 14 pares em `pos_venda.regras.triagem_regras`, 12 `esperado`
    (semanas de incidente: I02, I03, I07, I12, I14, I35, I38, I39) e 2 `dado_ruim` (periodicidade, I27, pela resposta
    1), por `regras/catalogo/triagem/2026-12-09_lote_inicial.sql` (idempotente).
- **Por quê:** os passos esperavam a cota desde a tarde (L01); a cota voltou às 22:17.
- **Conferência:**
  - `gerar_catalogo.py conferir`: tudo ok; 17 de 17 regras com dimensão, uma versão aprovada por regra em cada dia,
    barreira = quarentena (6.712), DQX = válidos + quarentena (1.726.990), `v_mudancas_regras` com 2 linhas.
  - **P0 medida:** 12 dias vetados em cada fonte (barreira e DQX), de 13 a 17/12 e de 26/12 a 01/01, com notas de
    98,32 a 99,96: o veto pega o que a média esconde. 431 falhas no DQX e 420 na barreira, como esperado do I10.
  - `gerar_finops.py conferir`: "FOCUS 1.5: PrincipalId = quem rodou, com RequesterDetails (C34)" ok, 3.461 linhas
    com principal e 0 fora da regra; custo FOCUS = uso × preço de lista (US$ 1.605,85). A linha "linhas da base FOCUS
    = linhas do billing" deu 35.387 × 35.389 na conferência longa (o billing recebeu linhas durante ela); contadas de
    novo na mesma consulta: 35.389 = 35.389.
  - Triagem: pendentes de 57 para 43, todos da linha de base (30 `email_ausente` perto de 2,5%, 13
    `evento_repetido` pouco acima de 1%), que ficam para o rito semanal, um a um (resposta 7).
- **Achado (C02):** as políticas de uso existem no Free Edition (Settings > Compute > Serverless usage policies), mas
  o console recusa automação e a API do workspace não existe (5 rotas, "Not Found"): a criação fica com o dono, pela
  tela (L122 ampliada).
- **Docs atualizadas:** lições (L122) · backlog (C05 e C34 feitos; C02 com a situação)

### Databricks CLI v1.30.0 no Mac e na nuvem (C27)
- **O que mudou:** a CLI do Mac passou de v1.28.0 para v1.30.0 (release oficial, SHA-256 conferido contra o
  `SHA256SUMS`; a anterior ficou em `~/.local/bin/databricks.v1.28.0`), e `CLI_NUVEM` no `noturno.py` passou a
  `1.30.0`, para o preparo da nuvem instalar a mesma.
- **Por quê:** decisão do dono. A v1.29 corrige override de variável de target descartado com aviso (os bundles dependem
  do bloco `variables` do target `dev`, L106) e recupera create que o backend já aplicou; a v1.30 avisa de chave
  duplicada no YAML e refaz a publicação de painel depois de erro transitório.
- **Onde:** `noturno/noturno.py` (`CLI_NUVEM`), `noturno/TAREFA_AGENDADA.md`, `noturno/README.md`.
- **Conferência:** `bundle validate -t dev -o json` nos 10 bundles, antes e depois: os mesmos 20 recursos com as mesmas
  agendas e pausas (diff vazio), nenhum aviso; `deriva_deploy.py verificar`: 0 com deriva; `noturno.py checar` 44/44.
- **Não verificado:** o preparo da nuvem com a v1.30.0 (roda na próxima tarefa agendada) e um `bundle deploy` com a CLI
  nova.
- **Docs atualizadas:** tarefa agendada (preparo e volta atrás) · README do noturno

### Revisão da databricks-solutions: 2 itens no backlog
- **O que mudou:** o dono pediu a revisão da [databricks-solutions](https://github.com/orgs/databricks-solutions/repositories)
  contra o catálogo de 23/11. São 149 repositórios (147 no catálogo): os 2 novos (`firefly-mini-auth`, `azgov-migration`)
  ficam fora do escopo; nenhum sumiu nem foi arquivado; 40 catalogados mudaram. Nenhum acelerador novo a adotar. Entraram
  no backlog: N92 (catálogo em dia, junto com o N89) e C36 (ligar `ASSESS_UC_PAGES` no genie-ontology-readiness, que já
  roda a v1.5.2, a última; o `PROBE_GENIE_MCP` continua desligado).
- **Por quê:** a ontologia escreve UC Pages, e o app de prontidão só as conta com o sinal opcional ligado (PR #179). O
  resto (Genie Workbench v0.2.2, Declarative ABAC v0.17.0, lakeflow_framework v0.28.2, WTD e QTD do
  uc-semantics-patterns) não muda as decisões: vaga de app, sem máscara, opção do spec e P19 já com mês e ano.
- **Onde:** `noturno/itens.json`, `noturno/BACKLOG.md`.
- **Conferência:** `gh repo list databricks-solutions` × `catalogo.json`; releases e commits desde 23/11; `noturno.py
  checar` 44/44.
- **Docs atualizadas:** backlog

### Revisão da databrickslabs: 4 itens no backlog
- **O que mudou:** o dono pediu outra revisão da [databrickslabs](https://github.com/databrickslabs). Nenhum projeto
  novo desde 02/12 (42 ativos); ontos, ontobricks, sdp-meta, lsql, pytester e lakemeter-oss sem release nova. Entraram
  no backlog: N89 (a databrickslabs no guia de opções para LLM, que hoje só lista a databricks-solutions; os 6 projetos
  triados ficam só em `LABS_VIGIADOS`), N90 (checagens do DQX geradas do contrato ODCS da gold e comparadas com o
  catálogo, gatilho: release do DQX com a geração por ODCS, hoje só no `main`), C35 (DQX Studio 0.1.3, que pontua a
  checagem com filtro só nas linhas do filtro; espera a tag final, hoje `studio-v0.1.3-rc9`, e o sim do dono, porque
  muda o app e o Lakebase) e N91 (`rule_fingerprint` do DQX na conferência da vigência, P41). O N88 deixou de citar o
  D01 como pendente.
- **Por quê:** desde o D01, as versões 1 e 2 chegam ao Studio com `filter`, e a 0.1.2 pontua contra todas as linhas
  (pela nota da #1611; não conferido no app); o contrato ODCS da gold já existe e pode virar checagem sem app.
- **Onde:** `noturno/itens.json`, `noturno/BACKLOG.md`.
- **Conferência:** `gh repo list databrickslabs` e `gh api` (releases e commits desde 02/12); `noturno.py checar` 44/44.
- **Docs atualizadas:** backlog

### D01: a barreira do pipeline lê a vigência do catálogo
- **O que mudou:** uma regra de erro com mais de uma versão aprovada tem a condição da barreira gerada do catálogo,
  versão a versão, pela data do dado (`condicao_barreira` e `barreira_com_vigencia` em `gerar_catalogo.py`, chamadas
  pelo `gerar_carga.py` ao montar `MOTIVO_REJEICAO`); com uma versão só, vale a condição escrita à mão, como antes. A
  primeira é a `status_cobranca_invalido`: `CANCELADO` passa a valer desde 11/01/2027 e entrou na
  `dim_status_cobranca` (fase ENCERRADA, fora da carteira em aberto), para a fato não ficar sem par. O eval de
  vigência (V3) lê a barreira gerada e confere, por conta própria, que cada versão aprovada está lá com as suas datas
  e a sua checagem.
- **Por quê:** o gatilho do D01 disparou com a aprovação da v2 do status (questionário, resposta 3). Sem a barreira
  com vigência, a regra de erro julgaria todos os dias pela mesma versão, e o eval recusava a aprovação.
- **Onde:** `regras/catalogo/gerar_catalogo.py`, `carga_diaria/gerar_carga.py` (gerados:
  `src/pipeline/transformations/silver_bronze_avaliado.sql` e `src/notebooks/20_gold_dims.py`),
  `regras/catalogo/eval_vigencia.py`, `regras/catalogo/catalogo_regras.yml`, `regras/catalogo/README.md` (limites e
  eval).
- **Conferência (sem rede):** a cláusula gerada, no duckdb: `CANCELADO` barrado em 10/01 e apto em 11/01/2027, com data
  nula barrado (vale a primeira versão), `PAGO` e `EM COBRANCA` barrados, `PENDENTE` apto nas duas datas, status nulo
  barrado. `eval_vigencia.py testar` 23/23, com 3 casos novos (a barreira real lê a vigência; troca no dia errado e
  volta ao SQL à mão são pegas); `avaliar` ok nos 3 conjuntos; `gerar_catalogo.py validar` e `testar` ok. Antes de
  11/01/2027 a barreira julga igual à de antes: nenhum dado carregado muda.
- **No workspace (com o sim do dono, sem warehouse):** `bundle deploy` da `carga_diaria` (21 arquivos, nenhum recurso
  mudou) e do `dqx_codigo` (19 checagens); `deriva_deploy.py verificar`: 10 bundles, 0 com deriva. A barreira nova roda
  na próxima carga; a dimensão ganha o `CANCELADO` na mesma hora.
- **Não verificado:** a barreira e a dimensão rodando no pipeline (só na próxima carga) e um dia de 11/01/2027 em diante
  com `CANCELADO` de verdade (antes, o N88 normaliza a grafia).
- **Docs atualizadas:** README do catálogo (limites, eval) · questionário · README do DQX como código

### As 7 respostas do questionário aprovadas pelo dono (C05)
- **O que mudou:** o dono aprovou as 7 respostas do especialista simulado ("Aprovar todas"). No catálogo,
  `status_cobranca_invalido` v2 (aceita `CANCELADO`) e `email_ausente` v2 (`limite_taxa: 0.10`) passam a `aprovada`,
  com vigência desde 11/01/2027, e as versões 1 terminam nessa data; o DQX como código passa a 19 checagens, e cada
  versão vale pelo `filter` na `data_extracao`. A v2 do status ficou proposta por um momento: é regra de erro, e o eval
  de vigência (V3) recusou enquanto a barreira não lia a vigência; virou aprovada com o D01 (entrada acima). O resto
  virou trabalho registrado: N87 (multa v2, pela L56) e N88 (estorno e grafia do status no pipeline).
- **Por quê:** a aprovação fecha o ciclo da P41. A vigência começa em 11/01/2027, o primeiro dia de dado ainda não
  carregado, para que nenhum dado já avaliado seja julgado de novo e a barreira, que ainda não lê a vigência (D01),
  continue igual ao catálogo em todo dado carregado.
- **Onde:** `regras/catalogo/catalogo_regras.yml`, `regras/catalogo/gerar_catalogo.py` (testes), gerados
  (`catalogo_regras.sql`, `dqx_codigo/checks_pendencias.yml`, `dqx_codigo/ensaio/checks_ensaio_vigencia.yml`),
  `regras/questionario/QUESTIONARIO_NEGOCIO.md`, `dqx_codigo/README.md`, `noturno/itens.json` e `BACKLOG.md`.
- **Conferência (sem rede):** `gerar_catalogo.py validar` (17 regras, 19 versões) e `testar` ok, com 2 casos novos
  (filtro só nas versionadas; as versões 2 se encaixam em 11/01/2027, sem buraco nem sobreposição); `eval_vigencia.py`
  recusou a v2 do status como aprovada antes do D01 (a barreira do CI funcionou).
- **Não verificado:** nada disso está no workspace. Esperam a cota: `gerar_catalogo.py aplicar` e `conferir`, o
  `bundle deploy` do `dqx_codigo` (19 checagens) e a triagem em lote dos 69 pares. Antes de carregar 11/01/2027: D01 e
  N88.
- **Docs atualizadas:** questionário · README do DQX como código · backlog

### Questionário do negócio respondido por especialista financeiro simulado (C05)
- **O que mudou:** as 7 perguntas em aberto do questionário ganharam respostas propostas, numa seção nova de
  `regras/questionario/QUESTIONARIO_NEGOCIO.md`, marcada como simulação. Duas viram versões propostas no catálogo:
  `status_cobranca_invalido` v2 (aceita `CANCELADO`) e `email_ausente` v2 (`limite_taxa: 0.10`), as duas com
  `status: proposta`, vigência a definir na aprovação e a origem "especialista financeiro simulado (agente)". As outras
  viram triagem (`dado_ruim`), pendência técnica (estorno, grafia do status) ou versão 2 do cálculo da multa, que segue
  o caminho da L56.
- **Por quê:** pedido do dono em 09/12 ("voce nao podemo simular ser um especialista financeiro e criar/responder as
  perguntas?"), para destravar o C05. A simulação não substitui a aprovação: nada passa a valer sem o sim do dono, regra a
  regra (P41).
- **Onde:** `regras/questionario/QUESTIONARIO_NEGOCIO.md`, `regras/catalogo/catalogo_regras.yml` e o gerado
  `catalogo_regras.sql`.
- **Conferência (sem rede):** `gerar_catalogo.py validar` (17 regras, 19 versões) e `testar` ok; o YAML do DQX não
  mudou, porque proposta não entra no DQX.
- **Não verificado:** nada foi aprovado, aplicado nem triado. A aprovação é do dono; aplicar o catálogo e gravar a
  triagem em lote gastam cota.
- **Docs atualizadas:** questionário · catálogo

### FOCUS 1.5: custo atribuído a quem rodou (C34)
- **O que mudou:** na `focus_custo_uso`, `PrincipalId` passa a trazer `identity_metadata.run_as` e `RequesterDetails`
  o array JSON da FOCUS 1.5 com a entrada `Principal` (`Type` User com `Email`, ou Service Principal). `CredentialId`
  continua NULL. O `conferir` ganhou a checagem "PrincipalId = quem rodou, com RequesterDetails" (só contagens). As
  duas colunas e o `x_ExecutadoPor` entram como dado pessoal (`contato`) em `DADO_PESSOAL_EXTRA`.
- **Por quê:** decisão do dono em 09/12 ("sim, um e-mail"), fechando a pergunta que o N86 deixou: a 1.5 tem a
  condição Includes Requester Attribution, e o projeto já tinha quem rodou em `x_ExecutadoPor`.
- **Onde:** `finops/gerar_finops.py` (gerado: `finops/finops.sql`), `governanca/ontologia.py`, `finops/README.md`,
  `finops/FOCUS_1_5.md`, `AGENTS.md` (decisões já tomadas).
- **Conferência (sem rede):** o formato seguiu o `requesterdetails.md` da tag `v1.5` do FOCUS_Spec (lido com `gh api`);
  `gerar_finops.py gerar` (19 visões e 2 metric views); `aplicar_semantica.py testar` ok; a lista de dado pessoal fora
  do domínio lida pelo `aplicar_semantica.py` tem as 3 colunas novas.
- **Não verificado:** a visão no workspace, a checagem nova e as tags. Esperam a cota: `gerar_finops.py aplicar
  focus_custo_uso` e `conferir`, e `aplicar_semantica.py`.
- **Docs atualizadas:** README e FOCUS_1_5 da FinOps · AGENTS (decisões)

### Primeira regra crítica (P0): `baixa_sem_data_ou_valor_pago`
- **O que mudou:** a regra `baixa_sem_data_ou_valor_pago` (erro, completude, limite 0) passa a ter severidade P0
  declarada no catálogo. Com isso, um dia em que ela reprova ao menos uma linha sai vetado no score (P51). A
  severidade é da regra, não da versão: a versão 1 aprovada não muda. O teste do gerador que supunha o catálogo real
  sem severidade declarada passou a olhar só as regras sem declaração, e um caso novo confere que a P0 do catálogo
  real é de erro.
- **Por quê:** era o único critério que faltava para o pilar "Qualidade e completude" chegar ao nível 3. Proposta do
  agente (regra de erro que já dispara, com incidente, e cuja falha tira a baixa da recuperação), aprovada pelo dono
  em 09/12 ("sim").
- **Onde:** `regras/catalogo/catalogo_regras.yml`, `regras/catalogo/gerar_catalogo.py` (teste), o gerado
  `catalogo_regras.sql`, `governanca/maturidade/MATURIDADE.md` e `.json`.
- **Conferência (sem rede):** `gerar_catalogo.py validar` (17 regras, 17 versões) e `testar` ok; `maturidade.py
  avaliar`: qualidade e completude sobe de 2 para 3, média de 2,6 para 2,8 de 3; `maturidade.py testar` ok.
- **Não verificado:** a P0 ainda não está no Unity Catalog nem medida no score. O warehouse está com a cota diária
  esgotada (L01). Falta, quando a cota voltar e com o sim do dono: `gerar_catalogo.py aplicar` e `conferir`, e ver
  quantos dias a `v_score_qualidade` passa a vetar (a regra mede 431 reprovações, as do incidente I10). O nível 3 do
  quadro lê o YAML, não o workspace.
- **Docs atualizadas:** situação · manual do cliente · guia 10 (lacunas) · quadro de maturidade · testado × pendente

### Base FinOps migrada para a FOCUS 1.5 (noturno, N86)
- **O que mudou:** `focus_custo_uso` ganhou as 4 colunas novas da FOCUS 1.5 (`AllocatedServiceName`, `CredentialId`,
  `PrincipalId`, `RequesterDetails`), todas condicionais e NULL, na ordem alfabética das demais; as descrições das
  colunas e da visão passaram a citar a 1.5. A consulta de origem (`focus_query_1_4.sql`) continua citada como 1.4.
- **Por quê:** a 1.5 saiu em 03/12 e só acrescenta colunas condicionais (avaliação logo abaixo, N85). Com as colunas
  NULL nenhum número muda; preencher `PrincipalId` com quem rodou (`x_ExecutadoPor`) é a decisão C34 do dono.
- **Onde:** `finops/gerar_finops.py` (gerados: `finops/finops.sql`, `finops/conferencia.json`), `finops/README.md`,
  `finops/FOCUS_1_5.md`, P30 em `docs/04_FRAMEWORK.md`, Situação em `docs/README.md`,
  `conformidade/AVALIACAO_OBSERVABILIDADE.md`; no workspace, só a visão `pos_venda.finops.focus_custo_uso`
  (`gerar_finops.py aplicar focus_custo_uso`, por `garantir_view`: 65 descrições e a Wiki devolvidas).
- **Conferência:** `gerar_finops.py conferir` ok: 19 visões e 2 metric views respondem; linhas da base FOCUS = billing
  (34.952), custo FOCUS = uso × preço de lista (US$ 1.589,03), funcionalidade, projeto e SQL rateado batem,
  `ServiceCategory` 0 fora, obrigatórias 0 nulos. `tables get` no Unity Catalog: 87 colunas, 69 FOCUS, as 4 novas
  presentes. `noturno.py checar` sem falha. Não refeitos: `docs/modelo_dados/finops.md` e
  `governanca/auditoria_metadados.json`, que leem o catálogo e ainda citam a 1.4 até a próxima geração.
- **Docs atualizadas:** framework (P30) · situação · FinOps

### FOCUS 1.5 avaliada contra a base FOCUS 1.4 da FinOps (noturno, N85)
- **O que mudou:** novo `finops/FOCUS_1_5.md`, com as diferenças entre a FOCUS 1.4 e a 1.5 no dataset Cost and
  Usage e o que a migração de `focus_custo_uso` exigiria; link no `finops/README.md`. Nada mudou no workspace.
- **Por quê:** o vigia das fontes viu a página da FOCUS trocar "FOCUS 1.4 (latest)" por "FOCUS 1.5 (latest)"
  (release `v1.5` de 03/12). A base do projeto segue a 1.4 (P30).
- **Onde:** `finops/FOCUS_1_5.md`, `finops/README.md`; itens N86 (migração, classe B) e C34 (atribuição por quem
  rodou, decisão do dono) no backlog do noturno.
- **Conferência:** listas de colunas das tags `v1.4` (65) e `v1.5` (69) do `FOCUS_Spec` por `gh api`: 4 colunas novas,
  todas condicionais, nenhuma removida ou renomeada; os 19 valores de `ServiceCategory` iguais; `noturno.py checar`
  sem falha.
- **Docs atualizadas:** nenhuma além da FinOps

## 08/12/2026

### Versão v1.5.1 fechada (as regras novas medidas)
- **O que mudou:** a seção da v1.5.1 em `docs/VERSOES.md`, a linha de versionamento em `docs/README.md`, a tag
  anotada `v1.5.1` e a release no GitHub.
- **Por quê:** pedido do dono ("Depois fechar a v1.5.1"): a v1.5.0 deixou sem prova a falha medida das duas regras
  novas, e as duas entradas abaixo a fecham.
- **Onde:** `docs/VERSOES.md`, `docs/README.md`, tag e release.
- **Conferência:** o rito de `VERSOES.md`: `validar_docs.py` ok, `noturno.py checar` 44/44, `apelidos.py verificar`
  ok, `deriva_deploy.py verificar` (10 bundles, 0 com deriva), `paineis.py api` (8 painéis, 0 erros), tags 10 de
  18; a tag só depois do CI verde.
- **Docs atualizadas:** versões · situação

### Incidente I39: baixa informada tarde, para o aviso de tempestividade
- **O que mudou:** o gerador de eventos ganhou o incidente I39 num dia novo, 10/01/2027 (janela `S9`): cerca de 2% das
  baixas do dia chegam com `data_baixa` 2 a 5 dias antes da `data_extracao`. O I39 entrou no fim de `JANELAS`, então
  os sais dos 38 incidentes anteriores não mudam, e a taxa é 0 fora do dia, então os dias já carregados não mudam.
- **Por quê:** a `baixa_informada_no_prazo` mediu 0 porque a data da baixa nascia igual à da extração; uma regra que
  nunca dispara não prova que pega o erro (P10). O dia é novo porque a carga ignora dias que já estão no bronze.
- **Onde:** `carga_diaria/gerar_carga.py` (gerado: `src/notebooks/10_gerar_eventos.py`), `carga_diaria/README.md`,
  comentário da regra em `regras/catalogo/catalogo_regras.yml` (o SQL gerado não muda), `docs/04_FRAMEWORK.md`
  (39 incidentes).
- **Conferência (sem rede):** a expressão gerada de `data_baixa`, com a regra, avaliada no duckdb: baixa com I39 vira
  08/01 (u = 0) ou 05/01 (u = 0,99) e reprova; baixa sem I39 fica 10/01 e passa; NOVA com I39 fica nula e passa;
  baixa com I10 fica nula e passa (é da `baixa_sem_data_ou_valor_pago`). Sal do I38 continua 437; o do I39 é 438;
  a taxa do I39 é 0,02 só em 10/01. `gerar_catalogo.py testar` ok.
- **Conferência (no workspace, com o sim do dono):** deploy do bundle `carga_diaria` (22 arquivos, nenhum recurso
  mudou), carga do dia (`--params data_inicio=2027-01-10,data_fim=2027-01-10`, todas as tarefas ok: 1.847 baixas no
  dia, bronze com 1.726.990 linhas; a tarefa final ligou o app `dqx-studio`, como em toda carga) e uma execução do
  `pos_venda_dqx_codigo` (run 552526142192206, cerca de 7 minutos). `baixa_informada_no_prazo`: **36** reprovadas no
  DQX = **36** na contagem direta da bronze, todas em 10/01/2027 (1,9% das baixas do dia, atraso de 2 a 5 dias);
  09/01 e os dias anteriores continuam com 0. Na mesma execução: `ponto_venda_sem_codigo` 29 (igual),
  `baixa_sem_data_ou_valor_pago` 431 (igual) e `evento_repetido` 20.636.
- **Docs atualizadas:** framework (P10, contagem) · README da carga · quadro testado × pendente · situação

### As duas regras novas medidas pelo DQX como código
- **O que mudou:** uma execução do job `pos_venda_dqx_codigo` (sob demanda, com o sim do dono, cerca de 7 minutos no
  serverless) sobre a bronze inteira: 17 regras, 1.718.895 linhas avaliadas, métricas em
  `pos_venda.dqx_codigo.dq_metricas_regras`.
- **Por quê:** a v1.5.0 declarou sem prova a falha medida da `ponto_venda_sem_codigo` (C33) e da
  `baixa_informada_no_prazo`.
- **Onde:** workspace (uma execução do job; nenhum objeto mudou de definição).
- **Conferência:**
  - `ponto_venda_sem_codigo`: **29** reprovadas = contagem direta de `ponto_venda_codigo IS NULL` na bronze; as 29
    são do incidente I38 (`ponto_venda_nome = 'PONTO SEM CODIGO'`), todas em 09/01/2027, a janela S8 do gerador;
  - `baixa_informada_no_prazo`: **0** reprovadas = contagem direta: as 388.083 baixas com data têm
    `datediff(data_extracao, data_baixa) = 0`, e as 431 sem data passam pela regra (são da `baixa_sem_data_ou_valor_pago`,
    que mede 431). A regra está certa, mas o dado sintético não tem o caso: nenhum incidente planta baixa atrasada;
  - as outras 15 regras na mesma execução, entre elas `evento_repetido` 20.546 e `email_ausente` 48.703.
  - **Não verificado:** a `baixa_informada_no_prazo` disparando num caso real; pede um incidente novo no gerador da
    carga (muda o dado sintético, decisão do dono).
- **Docs atualizadas:** CHANGELOG · quadro 09 · versões (nota depois da v1.5.0)

### Versão v1.5.0 fechada (barreiras que provam) e triagem da 5ª edição do Kimi
- **O que mudou:** seção da v1.5.0 em `docs/VERSOES.md`, com o que entrou desde a v1.4.2 (N56, regra de
  tempestividade, C32, N77 a N84 e as revisões de 08/12). O dono pediu "v1.4.3"; pela regra da página, blocos novos
  pedem versão menor, e o dono escolheu v1.5.0.
- **Triagem da 5ª edição do Kimi** (análise local, fora do repositório; commit avaliado `e942299`): confere em quase
  tudo (218 commits, 40.252 linhas de Python, 7 releases, tags 10 de 18, 38/38 KPIs, maturidade 2,625). Não
  procedem: "852 arquivos" (são 737 versionados; o número conta o disco do clone) e "Catálogo e Genie no nível 2"
  (são 3 pilares no nível 2: Qualidade e completude também). Desatualizados: os 3 limites que ela dá como abertos
  foram corrigidos no `8278aec` (N81 a N84), e a recomendação de travar na `v1.4.2` passa a ser a v1.5.0, que já
  traz os gates corrigidos. Ressalva: o reprocessamento da C26 é passo manual do runbook (opção A), não proteção
  automática.
- **Por quê:** a recomendação de reuso das revisões é travar numa tag; a última tag tinha os gates fracos.
- **Onde:** `docs/VERSOES.md`; tag `v1.5.0` e release no GitHub.
- **Conferência:** `validar_docs.py` ok; `noturno.py checar` 44/44; `apelidos.py verificar` sem nome real;
  `paineis.py api` 8 painéis, 0 erros; `tags_obrigatorias.py inventario` 10 de 18; `deriva_deploy.py verificar`
  0 com deriva em 10 bundles (98 arquivos lidos).
- **Docs atualizadas:** versões · CHANGELOG · Situação

### Triagem da rodada de 08/12 (fluxo e valor): N81 a N84 corrigidos
- **O que mudou:** os três limites da tabela de aceite da [rodada](../analise_independente/rodada_2026-12-08_fluxo_e_valor/README.md)
  procedem e se reproduzem com a contraprova da `VERIFICACAO.md`; a triagem achou um quarto, da própria N79. Os quatro
  foram corrigidos:
  - **N81**, `governanca/antes_depois.py checar`: o E9 só fecha se toda dimensão do plano foi medida ou tem exceção
    aprovada pelo dono em `specs/<base>/excecoes_e9.yml` (dimensão, motivo, quem aprovou e data). Dimensão fora do
    plano (P50) continua aceita;
  - **N82**, `governanca/deriva_deploy.py`: compara sempre a cópia do workspace de cada arquivo que roda, mesmo quando
    o commit do deploy é o de hoje (deploy de árvore suja ou edição à mão mantêm o commit). Falha de leitura sai 2,
    "não verificado"; bundle sem deploy sai 1, salvo se listado em `NAO_IMPLANTADOS` com o motivo (hoje vazio);
  - **N84**, `governanca/deriva_deploy.py`: o que roda inclui os arquivos citados nos YAML do bundle, sem contar os
    comentários; antes, o `dqx_codigo/aplicar_dqx.py` e o `checks_pendencias.yml` ficavam fora da comparação;
  - **N83**, `governanca/regressao_ensaios.py`: além do desfecho do arquivo, cada ensaio roda cenário por cenário
    (cada comando do main, desdobrando with, for e if, e cada chamada do main às funções do ensaio), num processo
    próprio, como `__main__`. A linha de base de 76 cenários fica em `governanca/regressao_ensaios.json`, que só muda
    com `--gravar`. Cenário de reprodução com asserção que passa precisa de motivo (`PASSAM_DE_PROPOSITO`, hoje 8:
    a baixa retroativa da C26, um controle e seis constatações). Os ensaios do revisor não foram editados;
  - observação da rodada sobre locação e energia: o diagnóstico do `modulos.py` não vê regra de negócio. Não é
    defeito (a descoberta só acha defeito de estrutura); o texto da evidência passou a dizer isso e a mandar perguntar
    ao dono.
- **Por quê:** fechamento do E9 sem medição, deploy dado como em dia sem ler o arquivo e regressão escondida atrás da
  primeira asserção deixariam passar exatamente o que essas barreiras existem para barrar.
- **Onde:** `governanca/antes_depois.py`, `governanca/deriva_deploy.py`, `governanca/regressao_ensaios.py` e
  `regressao_ensaios.json`, `governanca/modulos.py`; `governanca/deriva/` regravado; backlog N81 a N84.
- **Conferência:**
  - `antes_depois.py testar` 15/15; `checar`: crédito 9/9 e sinistros 1 + 8 fora do plano saem 0; a pasta vazia da
    contraprova sai 1, com 9 falhas;
  - `deriva_deploy.py testar` 17/17, com a contraprova da rodada sem rede (cópia divergente no mesmo commit sai 1, sem
    deploy sai 1, falha de leitura sai 2); `verificar --gravar` pela API: 10 bundles, 98 arquivos que rodam lidos e
    iguais ao Git, 0 com deriva;
  - `regressao_ensaios.py testar` 15/15 (entre eles, a contraprova: o segundo cenário roda depois da asserção do
    primeiro; e a falha de uma função dentro de um teste do unittest não é engolida); `rodar` 15/15 arquivos e 76
    cenários com o desfecho esperado, em duas rodadas;
  - `modulos.py testar` 25/25 e `checar` ok.
  - **Não verificado:** a exceção do E9 com um caso real (nenhuma base tem dimensão de fora hoje).
- **Docs atualizadas:** CHANGELOG · quadro 09 · Situação · backlog

### Avaliação independente do fluxo de adoção, resiliência e valor

- **O que mudou e por quê.** A revisão da `main` em `a75ccf9` acompanha o caminho da descoberta ao aceite, verifica as correções de multibase e avalia o valor já demonstrado pelos pilotos.
- **Onde.** [avaliação de adoção](../analise_independente/rodada_2026-12-08_fluxo_e_valor/README.md) e [verificações reproduzíveis](../analise_independente/rodada_2026-12-08_fluxo_e_valor/VERIFICACAO.md).
- **Conferência.** `noturno.py checar` 44/44. O manifesto obteve 15/15 desfechos, três obsoletos. Os ensaios de planos, qualidade, observabilidade e multibase passaram. As contraprovas mostraram aceite de E9 com 0 de 9 dimensões medidas, deriva ignorada quando os commits coincidem e encerramento de um ensaio composto na primeira asserção. Inventário regenerado.
- **Docs atualizadas.** Índice de análises, situação, prática P49 e quadro testado × falta testar.

### Deploy dos dois pilotos: a deriva achada pela N79 zerada
- **O que mudou:** `bundle deploy -t dev` de `dominios/piloto_credito` (17 arquivos enviados, 5 recursos sem mudança)
  e de `dominios/piloto_sinistros` (7 arquivos, 1 recurso sem mudança), com os nomes reais passados por `vars` (R10).
  Antes, os geradores rodaram de novo e não mudaram nada no Git; a agenda do piloto de crédito continua `UNPAUSED`
  (D-014).
- **Por quê:** o `deriva_deploy.py verificar` achou os dois pilotos com o `src/regras/catalogo_regras.sql` de antes da
  P51 (sem severidade nem as dimensões novas). Deploy com o sim do dono em 08/12.
- **Onde:** workspace (arquivos dos dois bundles); `governanca/deriva/DERIVA.md` e `deriva.json` regravados.
- **Conferência:** `deriva_deploy.py verificar --gravar`: 10 bundles, **0 com deriva** (os dois pilotos no deploy
  `a0750ff`); `paineis.py api --painel Piloto`: 3 painéis, 0 erros.
  - correção da nota anterior: nenhum job recria o catálogo de regras dos pilotos; ele sai do `aplicar regras` de
    `gerar_medalhao.py` e `gerar_qualidade.py`, no warehouse. Pelo `information_schema`, as duas tabelas
    `catalogo_regras` já têm as 21 colunas da P51, `severidade` incluída. Só a cópia do arquivo no bundle estava
    atrasada, e a tabela nunca esteve. Por isso o job de sinistros não rodou: não mudaria nada e gastaria cota.
- **Docs atualizadas:** CHANGELOG · quadro 09

### Resiliência do framework: as barreiras que aplicamos aos dados, aplicadas ao próprio código (N77 a N80)
- **O que mudou:** quatro barreiras novas, uma por falha que já aconteceu no projeto:
  - **N77**, `docs/validar_docs.py`: toda frase das docs que afirma o tamanho do catálogo de regras ("17 regras",
    "11 erros", "6 avisos") é conferida contra `catalogo_regras.yml` (só versões aprovadas); CHANGELOG, VERSOES,
    históricos e a revisão independente ficam de fora, porque registram o passado;
  - **N78**, `governanca/aplicar_semantica.py`: antes de aplicar, lista pela API as tabelas e visões dos schemas
    auditados e para com "auditoria atrasada (N78)" se alguma não está em `auditoria_metadados.json`. Foi o que deixou
    a `tuning.publicacoes` sem Wiki do N68 até 08/12; `testar` com 3 casos;
  - **N79**, `governanca/deriva_deploy.py` (novo): lê o commit do último deploy de cada bundle
    (`state/metadata.json`), lista o que mudou na pasta desde então e compara a cópia do workspace com o Git. Só conta
    como deriva o que roda (`src/`, `resources/`, `databricks.yml`); README e gerador diferentes aparecem, mas não
    falham. Um deploy feito antes do commit não é deriva. `verificar --gravar` (só API) e `testar` (10 casos);
  - **N80**, `governanca/regressao_ensaios.py` (novo): roda os 15 ensaios de `analise_independente/` com o desfecho
    esperado de cada um num manifesto: "corrigido" (o ensaio de reprodução falha na asserção do defeito), "passa"
    (unittest) ou "obsoleto" (quebra por outra exceção, porque o código que sondava mudou de forma; o motivo fica no
    manifesto). O CI falha se um desfecho muda ou se aparece ensaio fora do manifesto.
- **Por quê:** pergunta do dono em 08/12 ("o framework tem toda a resiliência que estamos aplicando nos dados?"). Os
  dados têm regra versionada, barreira e conferência; o código tinha quatro lacunas que já tinham custado retrabalho.
- **Onde:** `docs/validar_docs.py`, `governanca/aplicar_semantica.py`, `governanca/deriva_deploy.py`,
  `governanca/regressao_ensaios.py`, `.github/workflows/ci.yml` (passo "Resiliência do framework"), gerados
  `governanca/deriva/DERIVA.md` e `deriva.json`; backlog N77 a N80 marcados como feitos.
- **Conferência:**
  - `validar_docs.py`: 4 frases com contagem de regras, todas certas; com o manual dizendo 16, falhou como devia
    (revertido);
  - `aplicar_semantica.py testar` 3/3; `deriva_deploy.py testar` 10/10; `regressao_ensaios.py testar` 9/9 e `rodar`
    15/15 (12 corrigidos ou passando (8 + 4), 3 obsoletos com motivo, igual em duas rodadas seguidas);
  - `deriva_deploy.py verificar --gravar`: 8 de 10 bundles em dia no que roda; **2 com deriva real**: os pilotos
    `dominios/piloto_credito` (deploy `d8e0a64`) e `dominios/piloto_sinistros` (deploy `66636de`) estão com o
    `src/regras/catalogo_regras.sql` de antes da P51 (sem `severidade` nem as dimensões novas). Pede `bundle deploy`
    dos dois, com o sim do dono;
  - o primeiro CI (`fa3fcb2`) caiu no `aplicar_semantica.py testar`: o módulo carregava o certificado `/etc/ssl/cert.pem`,
    que só existe no macOS, ao ser importado. Agora usa o padrão do sistema quando o arquivo não existe;
  - **Não verificado:** a barreira da N78 só roda na próxima aplicação da semântica com rede.
- **Docs atualizadas:** CHANGELOG · quadro 09 · Situação (`docs/README.md`) · backlog

### Regra de tempestividade: baixa informada no prazo (aprovada pelo dono)
- **O que mudou:** regra nova `baixa_informada_no_prazo` no catálogo: aviso, dimensão tempestividade, área cobrança,
  versão 1 desde sempre, `limite_taxa` nulo, aprovada pelo dono em 08/12. A baixa tem de chegar até 1 dia depois de
  acontecer (`datediff(data_extracao, data_baixa)` entre 0 e 1); outros eventos e baixa sem data passam. Testes de
  contagem do catálogo ajustados para 17 checagens e tempestividade 1.
- **Por quê:** a dimensão tempestividade, uma das 5 esperadas do score, não tinha regra, e isso travava o pilar
  "Qualidade e completude" no nível 1 da maturidade. Entre as duas propostas (baixa no prazo e evento no lote do dia),
  o dono aprovou a baixa no prazo, porque baixa informada tarde atrasa a recuperação e infla a carteira em aberto.
- **Onde:** `regras/catalogo/catalogo_regras.yml` e `gerar_catalogo.py` (testes); gerados `dqx_codigo/checks_pendencias.yml`,
  o ensaio e `catalogo_regras.sql`; no workspace, `pos_venda.regras` reaplicado, a semântica reaplicada e o bundle
  `dqx_codigo` implantado (com o sim do dono).
- **Conferência:**
  - `gerar_catalogo.py testar` e `validar` (17 regras, 17 versões); `eval_vigencia.py testar` 20/20; `checar` 41/41;
  - `aplicar`: 12 comandos `SUCCEEDED` (o classificador de permissões do modo automático barrou as duas primeiras
    tentativas; passou na terceira, com o sim do dono, sem mudar permissão nenhuma);
  - `conferir` 13/13: 17 versões no Unity Catalog = YAML; 17 de 17 regras com dimensão; falhas da barreira =
    quarentena (6.712); DQX = válidos + quarentena (49.972);
  - `aplicar_semantica.py` 187/187; a Wiki da `v_falhas_regras` recriada está `PUBLISHED`;
  - deploy do `dqx_codigo`: o `checks_pendencias.yml` no workspace é idêntico ao do repositório e traz a regra nova;
  - `maturidade.py avaliar`: "Qualidade e completude" sobe do nível 1 para o **2 (medido)**; para o 3, falta uma regra
    P0 declarada pelo dono.
  - **Não verificado:** a falha medida da regra (pede uma execução do DQX como código, que gasta cota). Nos dados
    sintéticos, a data da baixa nasce igual à da extração, então a regra deve medir 0 até um incidente atrasar baixas.
- **Docs atualizadas:** Situação · manual do cliente · READMEs do DQX como código e do catálogo · maturidade · inventário

### N56: nota de preenchimento por produto de dados (média das colunas)
- **O que mudou:**
  - visão nova `pos_venda.qualidade_central.v_nota_preenchimento`: por domínio, produto de dados, camada e dia, a média
    simples das taxas de preenchimento das colunas críticas da `v_completude` (0 a 100), com as colunas medidas, a
    menor taxa e a versão da conta (`versao_conta`, P51). Coluna sem linha no dia fica fora da média;
  - a mesma conta em Python (`nota_preenchimento`), com 4 testes sem rede, e uma checagem nova no `conferir`;
  - Wiki da visão em `governanca/ontologia.py`. Com a auditoria refeita, a Wiki da `pos_venda.tuning.publicacoes`
    (criada no N68 e fora da auditoria até hoje) também saiu.
- **Por quê:** pedido do dono (07/12), com a conta que ele escolheu em 08/12 ("Média das colunas"). A nota das regras
  de completude do score não mudou: a nova fica ao lado dela.
- **Onde:** `governanca/qualidade_central.py` e `.sql`, `governanca/ontologia.py`, `governanca/auditoria_metadados.json`,
  `governanca/semantica_aplicada.json`, `governanca/maturidade/`; no workspace, as visões de `qualidade_central`
  recriadas (com o sim do dono) e a semântica reaplicada.
- **Conferência:**
  - `qualidade_central.py testar`: todos os testes, incluindo uma coluna vazia e uma cheia dando 50 e a visão igual
    ao Python em SQLite;
  - `aplicar`: as 9 visões `SUCCEEDED`; `aplicar_semantica.py`: 187/187 Wikis (as 2 novas inclusas); a Wiki da
    `v_nota_preenchimento` está `PUBLISHED` pela API;
  - `conferir`: as checagens de antes seguem ok, e a nota do último dia = a média das taxas lidas na `v_completude`
    nos 6 produtos (`cadastro_apolice` 99,99; `cadastro_cliente` 98,94; `cadastro_produto` 96,43;
    `carteira_em_aberto` 100; `eventos_pendencias` 99,85 com 24 taxas; `recuperacao` 100);
  - `maturidade.py avaliar`: o pilar de qualidade segue no nível 1, porque o critério do nível 2 (as dimensões
    esperadas do score com regra) ainda falha; o critério da N56 no nível 3 passou a contar.
  - **Não verificado:** a nota lida por quem decide (nenhum painel nem espaço da Genie a mostra ainda).
- **Docs atualizadas:** quadro 09 · Situação · versões (nota depois da v1.4.2) · inventário

### C32: painéis continuam com a credencial embutida (decisão do dono)
- **O que mudou:** decisão registrada nas "Decisões já tomadas" do `AGENTS.md` e C32 fechada no backlog. Nenhum painel
  nem regra mudou.
- **Por quê:** o plugin Databricks passou a pedir o sim do usuário antes de publicar com `--embed-credentials`. O dono
  escolheu manter a credencial embutida em todos os painéis do projeto, como a regra P05 de `governanca/paineis.py` já
  exige; o sim vale para as próximas publicações.
- **Onde:** `AGENTS.md`, `noturno/itens.json`, `noturno/BACKLOG.md`.
- **Conferência:** `validar_docs` ok; `paineis.py api` segue com 8 painéis, 0 erros e 0 avisos (a P05 confere a
  credencial embutida pela API).
- **Docs atualizadas:** AGENTS.md (decisões) · inventário

### Versão v1.4.2 fechada (reaplicação com várias bases e regra do ponto de venda)
- **O que mudou:** seção da v1.4.2 em `docs/VERSOES.md` e a linha de versionamento da Situação. A versão reúne a regra
  C33, a rodada de 08/12 e as correções N75 e N76, com o painel do tuning implantado.
- **Por quê:** a v1.4.1 não tinha as correções da reavaliação de 08/12; quem reaplica usa a tag mais recente como
  ponto de corte. Pedido do dono.
- **Onde:** `docs/VERSOES.md`, `docs/README.md`; tag `v1.4.2` e release no GitHub.
- **Conferência:** `validar_docs` ok; `noturno.py checar` 41/41; `apelidos.py verificar` sem nome real;
  `paineis.py api` 8 painéis, 0 erros e 0 avisos; `tags_obrigatorias.py inventario` 10 de 18; o `metadata.json` de
  cada bundle do projeto lido pela API (lista na seção da versão).
- **Docs atualizadas:** versões · Situação · inventário

### Triagem da rodada de 08/12 e do parecer externo: N75 (tuning com várias bases) e N76 (tarefa própria no plano)
- **O que mudou:**
  - **N75:** o painel do tuning passa a filtrar o par coleta e base. `COMPLETAS` lista os pares publicados por
    inteiro, `ULTIMAS` pega a última coleta inteira de cada base e os 5 datasets usam `(coleta, base) IN (...)`, sem
    subconsulta correlacionada (L142). A evolução mostra só os pares inteiros. Painel regerado.
  - **N76:** `governanca/modulos.py` guarda sempre a tarefa que a base acrescentou ao `TAREFAS.md` fora do modelo do
    spec (`tarefas_proprias` e `manter_no_plano`), ao filtrar, ao ampliar e na checagem que recusa tirar tarefa `[x]`.
  - testes novos: `tuning.py testar` (várias bases no mesmo dia, 43/43) e `modulos.py testar` (tarefa própria, 25/25).
- **Por quê:** a [rodada de 08/12](../analise_independente/rodada_2026-12-08/README.md) reproduziu os dois casos no
  `3f6239d`, e o dono mandou triar e corrigir. O parecer externo de 08/12 (outra LLM, colado pelo dono) foi triado
  achado por achado (L41): as suítes que ele cita conferem aqui (ensaios de 06/12 não reproduzem; reaplicação 6/6,
  OK e 4/4; `modulos` 24/24 antes desta mudança; `padroes_pii` 12/12), mas o "zero bugs conhecidos" não cobria estes
  dois casos e 4 contagens estavam erradas (728 arquivos, não 843; 1 commit depois da v1.4.1, não 4; 19 commits de
  `dce93cf` a `3f6239d`, não 17; a v1.4.1 é `9b9ae2c`, não `d61a851`). Lição nova L143.
- **Onde:** `tuning/tuning.py`, `tuning/src/pos_venda_tuning.lvdash.json`, `governanca/modulos.py`,
  `noturno/itens.json` (N75 e N76).
- **Conferência:**
  - `ensaio_multibase.py` 2/2 (antes, 2 falhas);
  - `tuning.py testar` 43/43, `modulos.py testar` 25/25, `paineis.py checar` 8 painéis com 0 erros;
  - `paineis.py conferir --painel tuning` no arquivo do repositório: 0 erros no warehouse (só leitura);
  - suíte de reaplicação: planos 6/6, qualidade OK, observabilidade 4/4.
  - deploy do bundle do tuning com o sim do dono (1 painel alterado; `metadata.json` com `5237d58`; publicado às
    16:43): `paineis.py api --painel tuning` e `conferir --api --painel tuning` com 0 erros, e o rascunho no workspace
    tem o filtro `(coleta, base) IN`.
  - **Não verificado:** o painel com várias bases publicadas de verdade no workspace.
- **Docs atualizadas:** lições (L143) · framework (P47, P50 e a contagem de lições) · quadro 09 · Situação · inventário

### Reavaliação independente após as correções de reaplicação

- **O que mudou e por quê.** Os ensaios de locação e energia foram repetidos na `main` em `3f6239d`. Novos casos exercitam tarefas do domínio e publicações do tuning por base.
- **Onde.** [rodada de 08/12](../analise_independente/rodada_2026-12-08/README.md) e [ensaio multibase](../analise_independente/rodada_2026-12-08/ensaio_multibase.py).
- **Conferência.** `noturno.py checar` 41/41. Planejamento 6/6, observabilidade 4/4 em DuckDB, regras 24/24 e notas 6/6. Os dois E9 e o lote de históricos passaram. Dois casos novos falharam: o plano removeu uma tarefa de locação e o tuning incluiu no resumo uma tabela de coleta ainda incompleta.
- **Docs atualizadas.** Índice de análises, situação, quadro testado × falta testar, práticas P47 e P50 e inventário.

### Regra de aviso para o ponto de venda sem código (C33, incidente I38)
- **O que mudou:**
  - regra nova `ponto_venda_sem_codigo` no catálogo: aviso, completude, versão 1 desde sempre, `limite_taxa` nulo
    como os outros avisos de completude, aprovada pelo dono em 08/12;
  - checagem `is_not_null` em `ponto_venda_codigo`, porque o I38 grava nulo;
  - gerados de novo o YAML do DQX como código, o do ensaio e o `catalogo_regras.sql`;
  - os testes de contagem do catálogo passam a esperar completude 5 e 16 checagens.
- **Por quê:** resposta do dono à C33 ("Aviso"). O I38 não tinha regra, e a gold não enxerga o vazio: a fato guarda
  `xxhash64` do código, e a dimensão mostra "PONTO SEM CODIGO". Como aviso, o evento continua entrando, e a falha vai
  para a triagem.
- **Onde:**
  - `regras/catalogo/catalogo_regras.yml` (fonte), `catalogo_regras.sql` e `gerar_catalogo.py` (testes);
  - `dqx_codigo/checks_pendencias.yml` e `dqx_codigo/ensaio/checks_ensaio_vigencia.yml`;
  - as contagens em `docs/README.md`, no manual do cliente, em `dqx_codigo/README.md` e em `regras/catalogo/README.md`;
  - `governanca/maturidade/`.
- **Conferência:**
  - `gerar_catalogo.py validar`: 16 regras e 16 versões, YAML do DQX em dia;
  - `testar` sem falha;
  - `eval_vigencia.py testar` 20/20;
  - `noturno.py checar` sem falha;
  - `maturidade.py avaliar`: qualidade e completude seguem no nível 1, porque falta regra de tempestividade.
  - aplicado com o sim do dono ("Sim, tudo"):
    - `gerar_catalogo.py aplicar` sem falha;
    - `conferir` 13/13: 16 versões no Unity Catalog = 16 no YAML; falhas da barreira = quarentena (6.712);
      DQX = válidos + quarentena (49.972);
    - semântica reaplicada (L31): 185/185 Wikis publicadas, e a Wiki da `v_falhas_regras` recriada está `PUBLISHED` pela API;
    - deploy do bundle `dqx_codigo`: o YAML implantado é idêntico ao do repositório, com a regra nova; o job não muda.
  - Não verificado: a falha medida da regra. O job do DQX como código roda sob demanda e não foi executado.
- **Docs atualizadas:** Situação, manual do cliente, READMEs do catálogo e do DQX como código, quadro 09, backlog (C33)
  e inventário.

### Versão v1.4.1 fechada (correções do painel do tuning e das varreduras)
- **O que mudou:** a seção da v1.4.1 em `docs/VERSOES.md`, com os 3 commits depois da v1.4.0: o painel do tuning
  publicado e corrigido (L142), as worktrees fora das varreduras (N44) e a conta da nota de completude (N56). Também a
  linha de versionamento da Situação.
- **Por quê:** pedido do dono ("quero fechar a versão"). É uma versão de correção: nenhum desses commits muda o que a
  v1.4.0 prometeu.
- **Onde:** `docs/VERSOES.md`, `docs/README.md`.
- **Conferência:** `noturno.py checar` 41/41, `validar_docs.py` ok, `apelidos.py verificar` sem nome real;
  `paineis.py api` com 8 painéis, 0 erros e 0 avisos; `tags_obrigatorias.py inventario` 10 de 18; o `metadata.json`
  do bundle do tuning com `d61a851` e conteúdo igual ao `d785450`.
- **Docs atualizadas:** VERSOES, Situação e inventário.

### Conta da nota de completude escolhida pelo dono: média das colunas (N56)
- **O que mudou:** o item N56 do backlog registra a escolha do dono para ligar a `v_completude` ao score (P51). A
  nota de preenchimento é a média simples das taxas das colunas críticas do dia, cada coluna com o mesmo peso, por
  produto de dados. A mesma conta vale em Python, com teste sem rede, e na visão, e a nota das regras de completude não
  muda.
- **Por quê:** pergunta do relatório da noite de 08/12; resposta do dono: "Média das colunas". Das 3 opções, é a mais
  suave: uma coluna vazia pesa pouco, ao contrário da menor coluna.
- **Onde:** `noturno/itens.json` (N56: como, conferir e nota).
- **Conferência:** `noturno.py checar` sem falha; nada muda no código nem no workspace até a implementação.
- **Docs atualizadas:** backlog.

### Worktrees de outras sessões fora da varredura dos painéis, das tags e do checar (N44, segunda parte)
- **O que mudou:**
  - `governanca/paineis.py`: `.claude` entrou no `IGNORAR`. O registro dos bundles e os painéis soltos deixam de ler
    as cópias em `.claude/worktrees/`;
  - teste novo em `paineis.py testar`: uma cópia do bundle numa worktree falsa não entra no registro;
  - no `tags_obrigatorias.py`, o caminho sem git também pula `.claude`;
  - no `noturno.py checar`, a compilação e a leitura dos YAML também pulam `.claude`.
- **Por quê:** pedido do dono ("Sim, corrigir o N44"). O N44 de 05/12 tirou as worktrees só da documentação e do laço
  de links. Em 08/12, o `paineis.py api` acusou deriva no painel do tuning a partir de uma cópia antiga em
  `.claude/worktrees/`, fora do Git.
- **Onde:** `governanca/paineis.py`, `governanca/tags_obrigatorias.py`, `noturno/noturno.py`.
- **Conferência:**
  - `paineis.py testar` 57/57; com o `IGNORAR` antigo, o caso novo dá ERRO;
  - `paineis.py api`: 8 painéis, 0 erros e 0 avisos. Os "13 painéis" registrados na conferência da v1.3.0 e da v1.4.0
    contavam 5 cópias da worktree local; o histórico fica como estava;
  - `tags_obrigatorias.py testar` 12/12; `noturno.py checar` 41/41.
- **Docs atualizadas:** quadro 09 (painéis) e backlog (N44).

### Tuning publicado e painel do N68 implantado, com a correção do INTERNAL_ERROR (L142)
- **O que mudou:**
  - `tuning.py publicar --ensaio` gravou a coleta de 04/12 e, pela primeira vez, `pos_venda.tuning.publicacoes`;
  - deploy do bundle `tuning` com o painel do N68;
  - a consulta `ds_resumo` do painel publicado falhou no warehouse com `INTERNAL_ERROR` do otimizador do Spark. A coleta
    inteira (`COMPLETA`) passou a sair de contagens agregadas com `LEFT JOIN` e `coalesce`, sem subconsulta
    correlacionada, e foi implantada de novo;
  - teste novo em `tuning.py testar`, que reprova a subconsulta correlacionada; lição L142.
- **Por quê:** pedido do dono ("Sim, publicar"), a pendência do N68 que ficou fora da v1.4.0. O teste do N68 rodava
  em SQLite, que aceita a consulta que o warehouse não aceita.
- **Onde:** `tuning/tuning.py`, `tuning/src/pos_venda_tuning.lvdash.json`, `tuning/README.md`; no workspace,
  `pos_venda.tuning.*` e o painel "pos_venda · Tuning e performance".
- **Conferência:**
  - `publicacoes` com a coleta de 04/12: 3 tabelas, 240 colunas e 3 recomendações, iguais às contagens das 3 tabelas;
  - `bundle plan`: só o painel muda;
  - depois do primeiro deploy, `paineis.py conferir --api --painel tuning` com 1 erro (C01, `ds_resumo`);
  - depois da correção:
    - `tuning.py testar` 42/42, com a simulação do N68 em SQLite;
    - o teste novo reprova a consulta antiga;
    - `conferir --painel tuning` no arquivo do repositório e, depois do segundo deploy, no painel publicado: 0 erros;
  - `paineis.py api`: o painel do tuning sem deriva. O aviso que sobra é de uma cópia antiga em `.claude/worktrees/`,
    que a varredura ainda lê (N44).
- **Docs atualizadas:** lições (L142), README do tuning, quadro 09 e VERSOES (nota depois da v1.4.0), inventário.

### Versão v1.4.0 fechada (governança e consumo)
- **O que mudou:**
  - a seção da v1.4.0 em `docs/VERSOES.md`, no lugar da "próxima versão": o que entra, o que mudou no workspace, os 5
    critérios de aceite com o resultado, a conferência e as limitações;
  - a Wiki da `v_completude` dizia 55 pares tabela-coluna; desde a terceira parte do N56 são 62 (60 colunas e 2
    condicionais). O texto foi corrigido em `governanca/ontologia.py` e reaplicado;
  - teste novo em `qualidade_central.py testar`: a Wiki da visão tem de dizer o número atual de tabelas, pares e
    colunas da lista `COMPLETUDE`.
- **Por quê:** pedido do dono ("Fechar a v1.4.0"). O primeiro critério pede a `v_completude` com Wiki, e a Wiki
  estava atrasada em relação ao código.
- **Onde:** `docs/VERSOES.md`, `governanca/ontologia.py`, `governanca/qualidade_central.py`,
  `governanca/maturidade/`, `governanca/tags_inventario.json`, `governanca/semantica_aplicada.json`; no workspace, as
  Wikis e tags reaplicadas por `aplicar_semantica.py`.
- **Conferência:**
  - o teste novo falha com o texto antigo da Wiki e passa com o novo;
  - `aplicar_semantica.py` completo: 185/185 Wikis publicadas; a Wiki da `v_completude`, lida pela API, está `PUBLISHED` com "6 tabelas e 62 pares tabela-coluna (60 colunas…";
  - `maturidade.py avaliar`: os mesmos níveis de 07/12 (5 pilares no 3, 2 no 2, qualidade e completude no 1);
  - `paineis.py api`: 13 painéis, 0 erros e 1 aviso, a deriva esperada do painel do tuning até o deploy do N68;
  - `tags_obrigatorias.py inventario`: 10 de 18;
  - o commit do último deploy de cada bundle lido no `metadata.json` do estado;
  - `noturno.py checar` 41/41 e `apelidos.py verificar` sem nome real.
- **Docs atualizadas:** VERSOES, Situação (versionamento), quadro 09 (completude) e inventário.

### Sete colunas críticas novas na completude da bronze (N56, terceira parte, loop noturno)
- **O que mudou:** o evento da bronze ganhou 7 colunas críticas na `v_completude`: `ponto_venda_codigo`,
  `motivo_pendencia`, `periodicidade_pagamento`, `valor_multa`, `valor_juros`, `sistema_origem` e `data_extracao`.
  A visão passa de 55 para 62 pares tabela-coluna.
- **Por quê:** são as 7 propostas da triagem das candidatas do DQProfiler (entrada abaixo). Três delas viram chave da
  fato por `xxhash64`, e o vazio só aparece na bronze; é o caso do I38.
- **Onde:** `governanca/qualidade_central.py` (`COMPLETUDE`), `governanca/qualidade_central.sql`; as 8 visões de
  `pos_venda.qualidade_central`, recriadas pelo `aplicar`.
- **Conferência:** `qualidade_central.py testar` sem falha; `conferir` 12/12 (central = fontes nos 3 domínios,
  reconciliação 236/236, `v_custo` = FinOps); na `v_completude`, 62 pares, e no último dia da bronze (7.756 linhas)
  `ponto_venda_codigo` com 29 vazios, igual à contagem direta da triagem, e as outras 6 com 0; rodada completa de
  `aplicar_semantica.py` depois do `aplicar`, para devolver Wiki e tags (L31).
- **Docs atualizadas:** Situação, `docs/10_GOVERNANCA_E_CONSUMO.md` e quadro 09. Falta do N56: a ligação à nota de
  completude (P51).

### Triagem das 68 candidatas de não nulo do DQProfiler (N56, segunda parte, loop noturno)
- **O que mudou:** [dqx_codigo/poc/TRIAGEM_COMPLETUDE.md](../dqx_codigo/poc/TRIAGEM_COMPLETUDE.md) cruza as 68
  candidatas da POC de 07/12 com as colunas críticas da `v_completude` e mede os vazios das que não estão na bronze:
  12 já são críticas na bronze, 13 já são medidas na gold, 7 são propostas para a bronze, 24 são descritivas ou
  derivadas e 12 são cadastro com dado pessoal (pergunta para o negócio).
- **Por quê:** era a segunda parte do N56; a candidata do perfil não vira regra sem triagem (L41, L71).
- **Achado:** `ponto_venda_codigo` tem 29 vazios no último dia (09/01/2027), todos do incidente sintético I38. A gold
  não enxerga a lacuna, porque a fato guarda `xxhash64` do código (que não é nulo para um nulo) e a dimensão recebe
  "PONTO SEM CODIGO"; não há regra no catálogo para ele. Virou o item C33 (regra nova é aprovação do dono, P41).
- **Onde:** `dqx_codigo/poc/TRIAGEM_COMPLETUDE.md` (novo); nada mudou no workspace.
- **Conferência:** uma consulta de contagens na bronze (último dia, 7.756 linhas; histórico, 1.718.895 linhas), sem
  valor de coluna; as razões das propostas conferidas em `carga_diaria/gerar_carga.py` (as chaves por `xxhash64` da
  fato das baixas; `faixa_atraso_sk` vem de `dias_atraso` pela função de `regras/`, e por isso a `faixa_atraso` da
  bronze ficou em "derivada") e em `governanca/kpis.py` (multa e juros no KPI).
- **Docs atualizadas:** quadro 09 (linha da completude). Falta do N56: as 7 propostas no `COMPLETUDE` e a ligação à
  nota de completude (P51).

### Sonda de 08/12 pela agenda: KPIs e schema drift conferidos (N74, loop noturno)
- **O que mudou:** só documentação. A execução das 06:45 do `pos_venda_conformidade_sonda` (run 1117741561476186,
  `PERIODIC`, 06:45 às 06:56) foi a primeira pela agenda com as tarefas `kpis` e `drift`, e as duas saíram do campo
  **Não verificado** do quadro 09.
- **Por quê:** as duas eram pendências do quadro e critérios de aceite da próxima versão (`docs/VERSOES.md`).
- **Onde:** `docs/09_TESTADO_E_PENDENTE.md` (linhas da P52 e do schema drift) e a Situação em `docs/README.md`.
- **Conferência:** as 5 tarefas da execução em SUCCESS (`jobs get-run`); `ontologia.kpi_paridade` de 08/12: 38 de 38
  iguais à referência, `v_kpi_divergencias` vazia; `conformidade.colunas_foto` com 5.335 colunas em 07/12 e 5.345 em
  08/12; `v_schema_drift` com 3 mudanças, nenhuma de fora do domínio: `qualidade_central.v_custo.linhas_medidas`
  (bigint para double) e `custo_por_mil_linhas_usd` (decimal(35,6) para double), da mudança do custo do DQX Studio
  de 07/12, e a `v_completude` nova (N56).
- **Docs atualizadas:** quadro 09 e Situação. A marcação dos critérios em `docs/VERSOES.md` fica para o rito de
  fechamento, que é do dono.

### Fonte única da regra de nome de dado pessoal (N73, loop noturno)
- **O que mudou:** o padrão de nome de coluna com dado pessoal (`PII`) e as exceções (`NAO_PII`) saíram das duas
  cópias e foram para `governanca/padroes_pii.py`, sem efeito na importação. `auditar_metadados.py` usa as exceções
  base; `gerar_conformidade.py` usa `nao_pii(ontologia=True)`, com as exceções a mais dos nomes de métrica. O
  `padroes_pii.py testar` (12 casos, sem rede) entrou no CI e reprova script que volte a copiar o padrão.
- **Por quê:** as cópias se separaram e geraram o falso positivo da LGPD01 de hoje (L141).
- **Onde:** `governanca/padroes_pii.py` (novo), `governanca/auditar_metadados.py`, `conformidade/gerar_conformidade.py`,
  `.github/workflows/ci.yml`; `governanca/auditoria_metadados.json` gerado de novo.
- **Conferência:** `conformidade.sql` e `conformidade_n0.sql` gerados de novo sem nenhuma diferença (a visão do
  workspace não precisou ser recriada); `auditar_metadados.py`: 418 colunas com nome de dado pessoal, as mesmas de
  antes, e 0 sem tag nas principais; `padroes_pii.py testar` 12/12; `noturno.py checar` sem falha.
- **Docs atualizadas:** lições (L141).

### LGPD01: o nome do KPI deixou de contar como dado pessoal (CF-LGPD01, loop noturno)
- **O que mudou:** a regra de nome de coluna com dado pessoal da conformidade ganhou a exceção `^nome$`, que a
  auditoria de metadados (`governanca/auditar_metadados.py`) já tinha desde 07/12. A `conformidade_n0.sql`, que estava
  atrasada (sem o schema `qualidade_central`), foi gerada de novo junto.
- **Por quê:** a LGPD01 acusou 3 pendências altas na coluna `nome` de `ontologia.kpi_fichas`, `v_kpi_paridade` e
  `v_kpi_divergencias` (P52), que guarda o nome de negócio do KPI, não o de uma pessoa. As duas cópias da regra tinham
  se separado. Antes de achar a causa, a coluna foi renomeada para `nome_kpi` e aplicada, mas o padrão
  `(^|_)nome($|_)` também casa com `nome_kpi`; a renomeação foi desfeita e as visões, reaplicadas com `nome`.
- **Onde:** `conformidade/gerar_conformidade.py` (`NAO_PII`), `conformidade/conformidade.sql` e `conformidade_n0.sql`;
  no workspace, a visão `pos_venda.conformidade.colunas` (recriada) e as 4 visões de KPI de `pos_venda.ontologia`
  (reaplicadas duas vezes por `governanca/kpis.py aplicar`).
- **Conferência:** `conformidade.pendencias` sem nenhuma LGPD (antes, 3 na LGPD01); `conformidade.colunas`: 551
  colunas com nome de dado pessoal, 0 sem a tag nas camadas principal e legado; `v_kpi_divergencias` vazia; duas
  rodadas completas de `aplicar_semantica.py` (185 de 185 Wikis publicadas), para devolver Wiki e tags às visões
  recriadas (L31). A fonte única das duas cópias ficou no item N73.
- **Docs atualizadas:** nenhuma (o número de regras e a Situação não mudam).

### Timeout da carga diária de 33 para 35 min (N19, loop noturno)
- **O que mudou:** `timeout_seconds` do job `pos_venda_carga_diaria` passou de 1.980 para 2.100 s, com deploy do bundle
  `carga_diaria` no target `dev`.
- **Por quê:** o gatilho do N19 venceu: o p95 do job está acima de 16,5 min há mais de uma semana (17,15 min em 20
  execuções, de 19/11 a 08/12; máximo de 17,49 min), e a sustentação sugere 35 min (2 × p95, regra PLT03).
- **Onde:** `carga_diaria/resources/carga_diaria.job.yml`; job `pos_venda_carga_diaria` no workspace.
- **Conferência:** `bundle plan`: 1 recurso alterado, 0 criados e 0 apagados; depois do deploy, `jobs get` mostra
  `timeout_seconds` 2.100, a agenda igual (`0 0 5 * * ?`, America/Sao_Paulo, UNPAUSED) e as 8 tarefas.
- **Docs atualizadas:** Situação (`docs/README.md`) e a tabela de metas de `docs/07_SUSTENTACAO.md`.

### Históricos da semana 50 exportados (HIST-2026-50, loop noturno)
- **O que mudou:** a exportação semanal gravou `historicos/2026-12-08/` (6 CSVs e o manifesto assinado), com os dias
  desde a pasta de 01/12: 1.043 linhas de `chaves_unicas`, 163 de `historico`, 1.474 de `sonda_views`, 0 de
  `triagem_regras`, 240 de `dq_metrics` e 120 de `dq_validation_runs`.
- **Por quê:** essas tabelas não nascem de gerador; a cópia semanal no Git é a evidência que sobrevive ao workspace
  (N21).
- **Onde:** `historicos/2026-12-08/`.
- **Conferência:** `python3 governanca/exportar_historicos.py conferir`: 471,1 kB (abaixo de 1 MB), ok; varredura L70
  e `apelidos.py verificar` no `noturno.py checar`, sem falha.
- **Docs atualizadas:** nenhuma.

## 07/12/2026

### N67 e N68 corrigidos (exportação de históricos e painel do tuning)
- **O que mudou:**
  - **N67, `governanca/exportar_historicos.py`:**
    - uma exportação por vez: a trava `historicos/.exportar.trava` cobre a recuperação, a data de retomada, a gravação
      e a troca;
    - cada execução grava na sua própria pasta `.AAAA-MM-DD.<sufixo>.parcial` (`tempfile.mkdtemp`). Antes, o nome era
      fixo e duas execuções do mesmo dia gravavam e apagavam a mesma pasta;
    - o manifesto leva o id da execução e o sha256 de cada CSV. O `conferir` reprova CSV de outra execução e CSV fora
      do manifesto. As pastas de antes do N67 não têm assinatura e seguem valendo pelas linhas e colunas.
  - **N68, `tuning/tuning.py`:**
    - o `publicar` grava por último `pos_venda.tuning.publicacoes` (coleta, base e as linhas de cada tabela);
    - o painel só mostra a última coleta dali cujas contagens batem com as 3 tabelas. Uma coleta nova que para no
      meio deixa o painel inteiro na anterior. A evolução da poda também para nessa coleta;
    - gerado de novo: `tuning/src/pos_venda_tuning.lvdash.json` (P46 sem erro nem aviso; a dica D01 já existia).
- **Por quê:** o dono aprovou ("N67 e N68"), depois da triagem da reavaliação de 05/12.
- **Onde:** `governanca/exportar_historicos.py`, `historicos/README.md`, `.gitignore`, `tuning/tuning.py`,
  `tuning/README.md`, o painel gerado, backlog.
- **Conferência:**
  - `exportar_historicos.py testar` 14/14, com 4 casos novos:
    - duas exportações simultâneas do mesmo dia (duas threads): as duas terminam, o lote final tem os 6 CSVs de uma
      execução só e o `conferir` aprova;
    - todo lote visível durante as duas era de uma execução só;
    - CSV de outra execução, com as mesmas linhas e colunas, é reprovado;
    - CSV fora do manifesto é reprovado.
  - Contraprova: com a pasta `.parcial` de nome fixo e sem trava (o código antigo), 2 desses casos falham. Sem a trava,
    mas com a pasta única, os 4 passam nesse ensaio: a trava cobre a corrida que ele não força (a recuperação de uma
    execução apagando a pasta parcial da outra).
  - `exportar_historicos.py conferir` na pasta real de 01/12: ok (sem assinatura, como esperado).
  - `tuning.py testar` 41/41. O caso novo, em SQLite, publica a coleta 03/12 inteira e repete a coleta 04/12 parando
    em cada uma das 17 instruções, a da tabela de colunas incluída. Até a marca em `publicacoes`, o painel (resumo,
    tabelas e recomendações) fica igual, na coleta 03/12. Depois da marca, mostra a 04/12 inteira. Contraprova: com a
    consulta antiga (`max(coleta)` de cada tabela), o caso falha.
- **Não aplicado no workspace** (pede o sim do dono): o `publicar` do tuning cria `publicacoes` e precisa rodar
  **antes** do deploy do bundle `tuning`, porque o painel novo lê essa tabela.
- **Não verificado:** a trava no Windows (`msvcrt`) e a próxima exportação semanal real.
- **Docs atualizadas:** `historicos/README.md` · `tuning/README.md` · quadro testado × falta testar · backlog

### N69 a N72 corrigidos (revisão de 07/12)
- **O que mudou:**
  - **N69:** `v_kpi_paridade` (`governanca/kpis.py`) pega a última medição por KPI, consumidor e **versão** e junta
    pela versão da consulta. Uma versão nova sem medição própria aparece como `sem_conferencia`, e por isso também em
    `v_kpi_divergencias`.
  - **N70:** `v_reconciliacao` (`governanca/qualidade_central.py`) parte da união dos dias de origem, aceitos e
    barrados. Um dia que só existe no destino aparece e não fecha.
  - **N71:** o critério de paridade da maturidade compara os 38 pares esperados (fichas × consumidores) com os iguais
    gravados e diz quantos faltam.
  - **N72:** o critério de regra P0 lê a severidade na regra aprovada, pelo mesmo `severidade()` do gerador e do
    score.
  - Gerados de novo: `governanca/kpis.sql`, `governanca/qualidade_central.sql` e o quadro de maturidade (38 de 38
    pares; 0 regras P0, porque o dono ainda não declarou nenhuma; a completude dos pilotos passa a "sim" com o N57
    fechado).
- **Por quê:** o dono aprovou ("Sim, corrigir").
- **Onde:** `governanca/kpis.py`, `qualidade_central.py`, `maturidade.py` e os gerados acima, backlog.
- **Conferência:**
  - `kpis.py testar` 20/20;
  - `qualidade_central.py testar` ok, com o caso novo em SQLite (dia só no destino: -1 linha, -10 de valor, sem
    fechar);
  - `maturidade.py testar` ok, com 4 casos novos (o quadro gravado cobre os pares; com um par só, "faltam 37 de 38";
    o catálogo real sem P0; uma regra P0 aprovada atende);
  - `noturno.py checar` sem falha.
- **Aplicado no workspace** com o sim do dono ("Sim, aplicar"): só as duas visões mudadas (`v_kpi_paridade` e
  `v_reconciliacao`), recriadas pelo SQL gerado; depois, `aplicar_semantica.py` (185/185 Wikis). Conferido:
  - `v_kpi_paridade`: 38 de 38 pares `igual`, porque as medições gravadas são todas da versão 1, a atual;
  - `v_reconciliacao`: 236 de 236 dias fecham, e nenhum dia só no destino;
  - pela API, as duas visões com Wiki `PUBLISHED` e as tags de volta (7 e 5).
- **Não verificado:**
  - o caso de N69 se testa pela forma do SQL, porque o `QUALIFY` não roda em SQLite e o `testar_observabilidade.py`
    da rodada pede `duckdb`.
- **Docs atualizadas:** quadro testado × falta testar · maturidade · backlog

### Revisão independente de 07/12 (locação e energia) triada: 4 itens no backlog
- **O que mudou:** cada achado da [rodada de 07/12](../analise_independente/rodada_2026-12-07/README.md) foi conferido
  no código atual (`ac821df`), antes de qualquer correção (L41, L71):

  | Achado da revisão | Triagem | Backlog |
  |---|---|---|
  | Alta · mudança de escopo perde tarefas e a recusa muda 2 dos 3 arquivos | já corrigido (N58 e N59): `testar_planos.py` 6/6 | — |
  | Baixa · repetir o plano acrescenta linha em branco | já corrigido (N58): o mesmo ensaio passa | — |
  | Alta · KPI em v2 aparece `igual` pela medição da v1 | procede: `v_kpi_paridade` não particiona nem junta pela versão | N69 (prioridade 1) |
  | Alta · dia só no destino some da reconciliação | procede: `sql_reconciliacao` parte das datas da origem com LEFT JOIN | N70 (prioridade 1) |
  | Média · paridade da maturidade aprova com 1 par | procede: `c_paridade` só conta "sim" e "não" | N71 (prioridade 2) |
  | Média · P0 da regra invisível à maturidade | procede: `c_regra_p0` lê a severidade nas versões, e o catálogo a guarda na regra | N72 (prioridade 2) |

  Fora da tabela de achados:
  - o quadro antes × depois do crédito, envelhecido segundo a revisão, já foi regerado hoje (38 ativos, 22 tabelas
    com chave e 413 colunas);
  - os pedidos de `--dominio` com nome novo, recusados no E9 e nos KPIs, são o limite esperado: o guia 10 manda
    cadastrar as fontes do projeto novo no gerador.
- **Por quê:** pedido do dono ("Sim, triar").
- **Onde:** `noturno/itens.json` e `BACKLOG.md` (N69 a N72), `docs/09_TESTADO_E_PENDENTE.md`.
- **Conferência:**
  - `testar_planos.py` 6/6 e `testar_qualidade.py` sem erro no código atual;
  - os 4 achados que procedem foram lidos no SQL e no código gerados;
  - `noturno.py checar` sem falha.
- **Não verificado:** `testar_observabilidade.py`, que reproduz N69 a N72 em DuckDB, não rodou aqui, porque o
  `duckdb` não está instalado. Instalá-lo é baixar um pacote, e isso pede o sim do dono.
- **Docs atualizadas:** quadro testado × falta testar · backlog

### N57 sem defeito e N60 a N64 corrigidos (achados das revisões de 05 e 06/12)
- **O que mudou:**
  - **N57 (sem defeito):** a completude aparece em `dimensoes_sem_regra` só onde a base e a fonte não têm regra
    dela. Na barreira da origem_a, `cpf_nulo` é aviso, e a barreira só mede erro. As origens b, d e f não têm regra de
    completude no YAML. O achado leu o domínio inteiro, e o score é por base e fonte. Dar regra de completude às
    bases b, d e f é pergunta de negócio.
  - **N60:** `descobrir_base.py` mede `linhas_com_incoerencia` (linhas distintas que violam ao menos uma condição),
    à parte das violações. `antes_depois.py` escreve "X violações em Y linhas distintas". Em descoberta antiga, sem o
    campo, escreve que as linhas distintas não foram medidas. O `TAREFAS.md` de sinistros passa a dizer 59 violações
    em 34 linhas.
  - **N61:** a descoberta grava as tags de cada coluna. O antes × depois conta as colunas com a tag `dado_pessoal`
    (antes, procurava tag de tabela com valor `dado_pessoal` e dava sempre 0). Descoberta antiga diz que a marcação
    não foi lida, em vez de 0.
  - **N62:** o V4 do `eval_vigencia.py` exige a vigência em cada ramo da `v_falhas_regras` que lê o catálogo
    (`ramos_falhas`), não uma ocorrência no bloco.
  - **N63:** o comparador da Genie (`genie.py`, `_valor`) compara fração (abaixo de 1) com 4 algarismos
    significativos; de 1 para cima, segue com 2 casas.
  - **N64:** `linhagem_base.py` (`dia_da_foto`) com mais de uma data em comum na chave pede `--dia`, em vez de pegar
    a primeira.
- **Por quê:** o dono aprovou ("N57 e N60 a N64"). Os achados vieram das revisões independentes de 05 e 06/12, já
  triados (L41, L71).
- **Onde:** `governanca/descobrir_base.py`, `antes_depois.py`, `genie.py`, `linhagem_base.py`,
  `regras/catalogo/eval_vigencia.py`, `specs/piloto_sinistros/TAREFAS.md`, `ANTES_DEPOIS.md` e `antes_depois.json`
  dos 2 pilotos (regerados sem rede), backlog.
- **Conferência:**
  - N57: uma consulta só de leitura na `qualidade_central` (última data por domínio, base e fonte): a lista de
    dimensões medidas e a de sem regra fecham com o YAML de cada base;
  - testes sem rede: `antes_depois.py` 11/11, `descobrir_base.py` ok, `eval_vigencia.py` 20/20 (o pós-venda,
    o crédito e sinistros aprovam o V4; a mutação só no ramo DQX reprova e aponta o ramo 2), `genie.py` ok,
    `linhagem_base.py` ok, com 2 casos novos;
  - as respostas gravadas da Genie mantêm o veredito: 29 de 30 no pós-venda e 27 de 28 no crédito;
  - os ensaios das rodadas deixam de reproduzir:
    - `ensaio_pilotos.py` de 06/12 falha no assert do defeito das tags;
    - o `verificar_taxa` de 05/12 dá `aprovada: False`;
    - o `verificar_grao` não acha mais 0 dias divergentes no automático;
  - `noturno.py checar` sem falha.
- **Não verificado:**
  - o "34 linhas distintas" do `ANTES_DEPOIS.md` de sinistros: a descoberta gravada é anterior ao campo novo, e
    regerá-la pede warehouse; por isso ele diz "não medidas";
  - uma Genie que arredonde a taxa na resposta (por exemplo, 0,0082) agora reprova: conferir na próxima avaliação
    com cota.
- **Docs atualizadas:** quadro testado × falta testar · backlog

### `v_completude` com Wiki e tags, e as 55 colunas explicadas (critério da v1.4.0)
- **O que mudou:**
  - **55 × 53 colunas:** não é erro. A lista `COMPLETUDE` tem 53 colunas que valem em todas as linhas e mais 2
    condicionais (`data_baixa` e `valor_pago`, só nos eventos de baixa): 55 pares tabela-coluna distintos, o que a
    visão mostra. A entrada "Completude por coluna crítica" contou só as 53.
  - **Schema `qualidade_central` na semântica:** entrou nos schemas principais do domínio (`governanca/dominios.py`),
    com camada `qualidade` e subdomínio Qualidade de dados (`governanca/ontologia.py`). Antes, as 8 visões dele ficavam
    sem tag e com a Wiki genérica, que nem citava a completude.
  - **Wiki escrita à mão da `v_completude`:** grão (os 55 pares), atualização, qualidade, o que pode, o que não pode e
    a consulta de exemplo; a Wiki base do schema passou a citar reconciliação, incidentes, custo e completude.
- **Por quê:** primeiro critério de aceite da v1.4.0 ([VERSOES](VERSOES.md)); aplicado com o sim do dono ("Sim,
  aplicar").
- **Onde:** `governanca/dominios.py`, `governanca/ontologia.py`, `governanca/semantica_aplicada.json` e as tags e
  Wikis do workspace.
- **Conferência:**
  - plano de tags simulado sem rede antes de aplicar: 44 tags novas no `qualidade_central`;
  - `aplicar_semantica.py` (só API, sem warehouse): schemas 3 criadas, tabelas 41 criadas, o resto existente ou
    atualizado; 185/185 Wikis publicadas;
  - pela API: a `v_completude` com as 6 tags (subdomínio, `domain`, `data_owner`, `subject_area`,
    `tipo_ativo=metrica_qualidade`, `atualizacao=diaria`) e a Wiki `PUBLISHED`, com o grão dos 55 pares;
  - `qualidade_central.py testar`, `maturidade.py testar` e `noturno.py checar` sem falha.
- **Não verificado:** a auditoria completa (`auditar_metadados.py` usa o warehouse; fica para a próxima rodada com
  cota) e o quadro de maturidade refeito, que é do fechamento de 08/12.
- **Docs atualizadas:** quadro testado × falta testar, `docs/README.md` (Situação), guia 10 (lacunas).

### Amostras do DQX sem dado de aparência pessoal e varredura do CI sem exclusão (C31, parte A)
- **O que mudou:**
  - **Novo `dqx_studio/regras/anonimizar_amostras.py`** (`aplicar`, `checar`, `testar`): mascara com `***`, nas
    amostras de linhas inválidas do dry-run, as colunas de nome, CPF, RG, e-mail, celular, telefone, endereço, CEP,
    nascimento e documento do corretor. Contagens, regras, `_errors`, `_warnings` e `error_summary` ficam como vieram.
    Nos logs da pasta, o caminho local vira `<local>`.
  - **Amostras regeradas:** `pos_venda.bronze.pagamentos_pendentes_eventos.json`, `pos_venda.gold.dim_cliente.json`,
    `pos_venda.silver.pendencia_atual.json` e o caminho em `execucao_replay2.log`. Os outros 41 arquivos da pasta não
    mudaram. Os originais ficam fora do Git, em `specs/.local/originais/dqx_resultados/`.
  - **`carregar_regras.py`** grava o resultado do dry-run já mascarado, então a próxima execução não traz de volta.
  - **CI (L70):** a varredura deixou de excluir `dqx_studio/regras/resultados`, procura e-mail em 10 provedores (antes
    só `@gmail.com`) e roda `anonimizar_amostras.py testar` e `checar`.
- **Por quê:** o dono escolheu "tirar e regerar" na C31. O repositório é público, e as amostras sintéticas tinham
  formato real (e-mail de provedor real, CPF com dígito válido). A causa é o gerador `01_gerar_one_table.py`, que
  continua igual: trocá-lo pede regerar os dados no workspace, com cota e o sim do dono.
- **Onde:** `dqx_studio/regras/anonimizar_amostras.py`, `carregar_regras.py`, `resultados/` (4 arquivos),
  `.github/workflows/ci.yml`, `noturno/itens.json` e `BACKLOG.md` (C31).
- **Conferência:**
  - `anonimizar_amostras.py testar`: 9/9 casos;
  - `checar`: 49 achados antes, 0 depois;
  - a nova expressão da varredura do CI rodada à mão com `git grep`: 0 achados;
  - CPF com dígito válido em todo o repositório: só os de teste dos cenários BDD (`12345678909`, `98765432100`) e
    um número de 11 dígitos sem relação com CPF num relatório de rodada.
  - `validar_docs.py` ok, `apelidos.py verificar` ok e `noturno.py checar` com 40 passos ok (a varredura acusou os
    próprios casos de teste do script; agora eles montam o e-mail e o caminho aos pedaços).
- **Não verificado:**
  - as versões antigas continuam no histórico do Git; reescrevê-lo é decisão do dono (C31);
  - o host, o id do warehouse e o prefixo `[dev <usuário>]` de `finops/ativos.json` seguem com a C30.
- **Docs atualizadas:** quadro testado × falta testar (linha do CI) · backlog

### Fluxo do framework desenhado no README e varredura de anonimização do repositório público
- **O que mudou:**
  - **README:** nova seção "Fluxo do framework", com um diagrama mermaid dos 7 passos de
    [Como usar num case parecido](04_FRAMEWORK.md#como-usar-num-case-parecido):
    - a bifurcação "já existe modelo?" (P45);
    - a volta da triagem para a construção;
    - o laço para a próxima base ou versão;
    - o ciclo de toda mudança: mudar a fonte, gerar, aplicar, conferir e testar sem rede.

    O diagrama usa o tema padrão do GitHub, sem cor própria; ainda não há marca (`docs/marca/`).
  - **Backlog:** a varredura que o dono pediu ("está tudo anonimizado e genérico no GitHub?") virou a decisão C31.
- **Por quê:** pedidos do dono. A varredura do CI (L70) exclui `dqx_studio/regras/resultados` e só procura e-mail
  `@gmail.com`, então não via esses casos.
- **Onde:** `README.md`, `noturno/itens.json` e `BACKLOG.md` (C31).
- **Conferência:**
  - `git grep` em todo o repositório:
    - sem token;
    - nenhum nome real de base (`apelidos.py verificar` ok);
    - 23 e-mails distintos em provedores reais, 3 CPFs com dígito verificador válido e nomes de clientes, todos nas
      amostras de `dqx_studio/regras/resultados` (dados sintéticos, mas com formato real);
    - o caminho local com o nome do usuário em `execucao_replay2.log`;
    - o prefixo `[dev <usuário>]` em `finops/ativos.json`;
    - o host do workspace em 14 arquivos e o id do warehouse em 43;
  - `validar_docs.py` ok.
- **Não verificado:** a renderização do diagrama no GitHub, que só aparece depois do push.
- **Docs atualizadas:** README · backlog

### Achados de prioridade 1 das revisões de 05/12 e 06/12 corrigidos (N58, N59, N65 e N66)
- **O que mudou:**
  - **N58, `governanca/modulos.py planejar --gravar-tarefas`:**
    - o `TAREFAS.md` agora parte do modelo do spec, com o cabeçalho e o bloco de cada tarefa que a base já tem
      (progresso e resultados); antes partia do arquivo já filtrado. A nova função é `_mesclar_com_modelo`, e uma
      tarefa da base que o modelo não tem vai para o fim, sem sumir;
    - a recusa (tarefa `[x]` fora do plano) e a checagem "nenhuma tarefa do plano falta" vêm antes de gravar. Ou os
      três arquivos mudam, ou nenhum muda;
    - a nota do plano não deixa mais linhas em branco acumulando a cada rodada.
  - **N59, mesmo script:** medalhão `existente` ou `existente_parcial` sem job nem pipeline ganha
    `sem_prova: [carga]`. O plano põe a carga da sustentação em `a_confirmar`, que aparece no `PLANO.md` como
    "Dependências sem prova (o dono confirma antes de seguir)", e não mais em `satisfeito`.
  - **N65, `carga_diaria/conferir_dia.py`:**
    - o total do Studio são as tabelas do registro (`dqx_studio/regras/resultados/registro_studio.json`), e não as
      que vieram na resposta. Ausente ou pausada pede atenção; tabela fora do registro não conta;
    - no `ler`, entre as execuções que começaram no dia, vale a primeira cujas fotos contêm o dia. Um backfill de
      outro período, começado depois, não encobre mais a carga do dia.
  - **N66, `noturno/noturno.py preflight`:** uma segunda consulta, `list-runs --active-only`, acha a carga ativa
    mesmo com 3 tentativas `SKIPPED` à frente.
- **Por quê:** pedido do dono ("Sim, corrigir os 4"). Nos quatro casos, uma verificação aprovava sem provar (L119):
  - o plano dizia 13 módulos e gravava 24 de 54 tarefas;
  - a carga contava como existente sem job;
  - a manhã fechava "11 de 11";
  - o loop rodava com a carga ativa.
- **Onde:** `governanca/modulos.py`, `carga_diaria/conferir_dia.py`, `noturno/noturno.py`, o backlog (os 4 itens
  `feito`), o quadro 09 e a Situação.
- **Conferência:**
  - `modulos.py testar` 24/24 (3 casos novos: ampliar de 2 para 13 módulos dá todas as tarefas com o `[x]`; a recusa
    não altera os 3 arquivos; carga sem job fica a confirmar). `modulos.py checar` ok;
  - `conferir_dia.py testar` 22/22 (4 casos novos: uma das 12 ausente, uma pausada, tabela fora do registro, e o
    `ler` com backfill posterior, com `_cli` simulado);
  - `noturno.py testar` ok (caso novo: 3 `SKIPPED` à frente de `RUNNING` bloqueia tudo);
  - os ensaios das rodadas deixaram de reproduzir:
    - `ensaio_plano_modular.py` (06/12) dá "13 módulos, 54/54 tarefas, ausentes []" e para no assert do bug, tanto
      na sustentação quanto na ampliação;
    - `ensaio_conferencia_dia.py` e o `ensaiar_preflight` de `ensaio_operacao.py` (05/12) param no assert que
      esperava o bug;
    - `analise_independente/teste_reaplicacao/testar_planos.py`, da rodada de 07/12, que chegou no rebase: 6 de 6 com
      o código novo (no `b0baff1`, a rodada registrou 3 de 6). O `testar_observabilidade.py` pede o `duckdb`, que não
      está instalado aqui, e não rodou;
  - regerar o plano do piloto de sinistros numa cópia, com o código novo, duas vezes seguidas, dá o mesmo
    `TAREFAS.md`. Diferenças para o gravado:
    - a nota do plano sem o `nucleo` (o núcleo está feito e sai da ordem, comportamento anterior);
    - menos linhas em branco.

    Os arquivos dos pilotos não foram regerados;
  - `validar_docs.py` ok; `noturno.py checar` sem falha.
- **Não verificado:** o `conferir_dia.py ler` e o preflight reais contra o workspace. A cota acabou hoje; eles rodam
  na próxima manhã e na próxima rodada do loop.
- **Docs atualizadas:** backlog · testado × pendente · Situação · docstring do `conferir_dia.py`

### Revisões independentes de 05/12 e 06/12 e parecer externo: triagem achado por achado, 11 itens e 1 decisão no backlog
- **O que mudou:**
  - fiz a triagem dos 5 achados novos da [rodada de 06/12](../analise_independente/rodada_2026-12-06/README.md) e
    dos 6 limites da [rodada de 05/12](../analise_independente/rodada_2026-12-05/README.md), que também se
    reproduzem em 06/12 (L41, L71);
  - rodei os 3 ensaios de 06/12 no `b0baff1` e li o código citado. Os 11 procedem e nenhum estava no backlog;
  - nenhuma correção foi aplicada: todos ficaram em `aguardando_dono`, para o loop noturno não pegá-los sozinho.
  - **Prioridade 1** (a verificação aprova sem provar, L119):
    - **N58, planejador modular:** o `--gravar-tarefas` monta o `TAREFAS.md` a partir do arquivo já filtrado, não do
      modelo. Por isso, ao ampliar de 2 para 13 módulos, grava 24 de 54 tarefas. Além disso, a recusa (tarefa `[x]`
      fora do plano) só é checada depois de gravar o `PLANO.md` e o `plano.json` (`governanca/modulos.py`, linhas
      474 a 484).
    - **N59, dependência da sustentação:** a carga conta como existente sem job que atualize o dado.
    - **N65, conferência da manhã:**
      - compara as tabelas que vieram na resposta, não as 12 esperadas: com uma ausente ou pausada, diz 11 de 11;
      - um backfill posterior, de outro período, encobre a execução do dia.
    - **N66, preflight do loop:** três `SKIPPED` mais recentes escondem uma carga `RUNNING`.
  - **Prioridade 2:**
    - **N60:** sinistros diz "59 linhas", mas são 59 violações em 34 linhas.
    - **N61:** o E9 conta só a tag `dado_pessoal` da tabela, não a da coluna (`governanca/antes_depois.py`, linha 154).
    - **N62:** o V4 aceita uma ocorrência da vigência em qualquer ramo da `v_falhas_regras`
      (`regras/catalogo/eval_vigencia.py`, linhas 139 a 146).
    - **N63:** o avaliador da Genie arredonda taxas para 0,01 e aceita 1,49% no lugar de 0,8177%.
    - **N64:** a paridade da opção B escolhe sozinha a data errada quando a chave tem duas.
  - **Prioridade 3:**
    - **N67:** duas exportações de históricos simultâneas geram um lote misto.
    - **N68:** a publicação do tuning interrompida desalinha as datas do painel.
  - **C30 (decisão):** o [parecer externo de 07/12](#parecer-externo-de-0712-conferido) apontou o host fixo em
    `carga_diaria`, `medalhao` e `conformidade/databricks.yml`. Procede. Opções:
    - (A) host por variável ou pelo perfil do CLI;
    - (B) manter e documentar no guia 06.
- **Por quê:** pedido do dono ("Sim, triar agora"). A v1.3.0 fechou em 07/12 com os achados de 06/12 sem triagem, e
  o parecer externo dizia, sem razão, que eles estavam registrados como abertos.
- **Onde:** `noturno/itens.json` e `BACKLOG.md` (N58 a N68 e C30), `docs/09_TESTADO_E_PENDENTE.md` ("Em uma página" e
  a linha do antes × depois) e `docs/README.md` (Situação).
- **Conferência:**
  - os 3 ensaios de 06/12 reproduziram todos os casos no `b0baff1`, entre eles:
    - "13 módulos, 24/54 tarefas" e "Redução recusada: arquivos alterados";
    - versões `[1]` × `[1, 2]` no V4;
    - "11 de 11" com uma tabela ausente ou pausada;
    - a taxa de 1,49% aprovada;
    - 0 dias divergentes com a data automática, contra 2 com `--dia`;
  - `backlog gerar` ok; `validar_docs.py` ok; `noturno.py checar` sem falha.
- **Não verificado:** a correção de cada item, que espera o sim do dono. A árvore ficou limpa depois dos ensaios.
- **Docs atualizadas:** backlog · testado × pendente · Situação

#### Parecer externo de 07/12, conferido
O dono trouxe o parecer de outra LLM sobre o `b0baff1`. Conferi cada afirmação no repositório (L41, L71):
- **Procede:**
  - os bugs de 06/12 abertos;
  - a v1.3.0 fechada sem corrigi-los;
  - o host fixo;
  - 38,6 mil linhas de Python, 31,5 mil de Markdown e 184 commits;
  - a maturidade de 2,5 de 3;
  - 9 KPIs em 5 consumidores.
- **Não procede:** "o CHANGELOG e o quadro 09 registram os achados como abertos". Até esta triagem, não estavam no
  backlog nem no quadro.
- **Exagero:** "137 candidatas do DQProfiler triadas achado por achado". A POC as analisou por tipo, e a triagem das
  68 continua no N56.
- **Contagens desatualizadas:** 826 arquivos (são 711 no Git), 35 testes (são 38), 8 de 16 jobs com as tags (são 10
  de 18 em 07/12) e 7 visões da qualidade central (são 8).

### Reaplicação independente em dois projetos sintéticos

- **O que mudou e por quê.** A avaliação de 07/12 testa o início de um projeto e a mudança de escopo em locação e energia. Registra os limites da reconciliação, da paridade entre versões de KPI e dos critérios de maturidade antes da adoção em outras bases.
- **Onde.** [rodada de 07/12](../analise_independente/rodada_2026-12-07/README.md) e [ensaios reproduzíveis](../analise_independente/teste_reaplicacao/README.md).
- **Conferência.** Na base `b0baff1`, os 39 comandos do CI local passaram. Os dois catálogos acertaram os 24 julgamentos e as seis notas. Dos seis casos independentes do planejador, três passaram. Os quatro casos de observabilidade reproduziram falhas. O E9 de sinistros passou no `checar` e o de crédito apontou três dimensões desatualizadas. O inventário foi regenerado com leitura de metadados.
- **Docs atualizadas.** Índice de análises, situação do projeto, provas das práticas P49 a P53 e quadro testado × falta testar.

### Manual de sustentação (07) e manual do cliente (08) em dia
- **O que mudou:**
  - **07:**
    - a sonda com 5 tarefas (`kpis` e `drift`);
    - no catálogo do que roda: o piloto C08 (07:00, meta 07:30, alerta 07:35), o monitor de anomalia da gold e o loop
      noturno;
    - a linha de base de 06/12 (carga com mediana de 15,37 min e p95 de 17,15 min, 20 execuções; timeout sugerido
      de 35 min), mantida como **(provisório)** porque parte da base ainda é manual;
    - "Onde olhar" com `qualidade_central` (inclusive `v_completude`), `v_kpi_divergencias`, `v_schema_drift`, o
      monitor e a maturidade;
    - na rotina, a leitura da sonda e do piloto na diária e a da completude e da maturidade na semanal;
    - runbooks novos: 5.14 (KPI divergente), 5.15 (schema drift), 5.16 (completude caiu) e 5.17 (monitor de anomalia);
    - na seção 10, o SLA e as falhas deixaram de dizer "agenda pausada".
  - **08:**
    - em "Por que confiar", entraram a nota diária (P51, ainda sem regra P0 aprovada), a completude por coluna, o mesmo
      KPI em todo lugar (38 de 38) e o caso integrado (12 de 12);
    - o glossário passou para 184 Wikis, com toda coluna descrita;
    - a conferência do contrato saiu de "quando o dono autorizar", porque já roda na sonda;
    - a seção 13 ganhou as fichas dos KPIs, o caso integrado e o guia 10.
- **Por quê:** pedido do dono ("Sim, revise"). Os dois documentos estavam com datas de 24/11 e 03/12 e não mostravam as
  peças de 04 a 07/12.
- **Onde:** `docs/07_SUSTENTACAO.md` e `docs/08_MANUAL_DO_CLIENTE.md`.
- **Conferência:** todos os números vêm de arquivos gravados:
  - `sustentacao/conferencia.json` (06/12);
  - `governanca/kpis/PARIDADE.md` e `governanca/caso_integrado/RESPOSTA.md` (07/12);
  - `governanca/auditoria_metadados.json` (185 objetos e 3.927 colunas, todos descritos);
  - as entradas de 07/12 deste CHANGELOG (Wikis 184 de 184, monitor, piloto às 07:06 no prazo).

  `validar_docs.py` ok; `noturno.py checar` sem falha. Nada mudou no workspace.
- **Não verificado:** o % de dias no SLA desde 30/11 (fica para a conferência semanal); a frequência e o custo do
  monitor.
- **Docs atualizadas:** 07, 08 e o inventário.

### Documentação narrativa em dia: trilha, playbook e fluxo do framework
- **O que mudou:**
  - **Trilha:** 4 fases novas (31 a 34), de 28/11 a 07/12:
    - 31: reaplicação (P43, P44, P45, P49, P50 e os pilotos);
    - 32: painéis em três portões, tuning, entrega por público e versões (P46 a P48);
    - 33: observabilidade e qualidade para a diretoria (P51, P52, qualidade central, schema drift, caso integrado);
    - 34: governança e consumo (P53, `v_completude`).

    A tabela de fases, que parava na 23, foi até a 34, e o diagrama do início ganhou as etapas novas.
  - **Playbook:**
    - o Passo 0 pergunta o que já existe (P45), que módulos a base precisa (P50) e como o dono vai ver o ganho (P49);
    - a M5 ganhou a nota diária e a completude (P51, N56);
    - a M6 ganhou as tags obrigatórias (P44), o contrato, o schema drift e o acesso;
    - a M7 ganhou a ficha e a paridade dos KPIs (P52);
    - a M8 ganhou a entrega por público (P48);
    - a M9 ganhou a maturidade (P53) e o fechamento da base;
    - a prontidão citada passou a 94,7 (26/11).
  - **Framework:** o "Como usar num case parecido" passou de 5 para 7 passos: acesso e o que já existe, módulos,
    guia 10 e o fechamento com antes × depois, maturidade e versão.
  - **Índices:**
    - o AGENTS ganhou o guia 10 na ordem de leitura;
    - o docs/README passou a 53 provas e 25 práticas com pendência;
    - a entrega do time técnico (P48) passou a incluir o guia 10;
    - as datas de última atualização de AGENTS, framework, lições, playbook e trilha foram para 07/12.
  - A v1.0.0 em VERSOES diz "a trilha até a fase 30", em vez de "fases 0 a 30". O fato é o mesmo, mas a forma antiga
    o validador cobrava como contagem atual.
- **Por quê:** pergunta do dono, que quis saber se a documentação estava atualizada. A trilha parava em 26/11, e o
  playbook em 03/12, sem as práticas P43 a P53.
- **Onde:** `docs/01_TRILHA_DE_APRENDIZAGEM.md`, `docs/02_PLAYBOOK.md`, `docs/04_FRAMEWORK.md`,
  `docs/03_LICOES_APRENDIDAS.md`, `AGENTS.md`, `README.md`, `docs/README.md`, `docs/05_SKILLS_E_GANHOS.md`,
  `docs/VERSOES.md`.
- **Conferência:** `validar_docs.py` ok, com 35 fases (0 a 34), 53 práticas, 140 lições, links e contagens.
- **Docs atualizadas:** trilha (fases 31 a 34), playbook (Passo 0, M5 a M9), framework (fluxo), índices.

### v1.4.0 planejada, com critérios de aceite
- **O que mudou:** a seção da próxima versão em `docs/VERSOES.md`: v1.4.0 (governança e consumo), com 5 critérios de
  aceite escritos antes do fechamento.
- **Por quê:** o dono escolheu fechar a versão em 08/12, completa, e não hoje com limitações.
- **Onde:** `docs/VERSOES.md`.
- **Conferência:** `validar_docs.py` ok.
- **Docs atualizadas:** `docs/VERSOES.md`.

### Módulo de governança e consumo, com a maturidade medida por pilar (P53)
- **O que mudou:**
  - `docs/10_GOVERNANCA_E_CONSUMO.md`: um guia que junta 8 pilares (catálogo, metadados e acesso; modelo de dados e
    contratos; qualidade e completude; métricas e KPIs; ontologia e semântica; painéis e BI; Genie e apps; operação).
    Cada pilar tem pergunta, o que existe, como funciona, como aplicar e conferir, armadilhas (`L##`) e critérios. O
    guia também traz o diagrama de como os pilares se ligam, a rotina diária, os papéis e as lacunas.
  - `governanca/maturidade.py` (`avaliar` e `testar`, sem rede): mede cada pilar em 4 níveis (0 ausente, 1 existe,
    2 medido, 3 gerido), só com o que as etapas já gravaram. Cada critério cita a fonte e a data. Gera
    `governanca/maturidade/MATURIDADE.md` e `maturidade.json`.
  - P53 no framework, com gatilho no mapa; as contagens passam a 53 práticas.
  - A heurística de dado pessoal da auditoria deixou de marcar a coluna `nome` sozinha. As 5 colunas com esse nome no
    workspace são nomes de recurso ou de KPI; nome de pessoa vem com prefixo (`cliente_nome`, `corretor_nome`).
- **Por quê:** pedido do dono, que quer um módulo profundo e detalhado com governança, completude, métricas,
  ontologia, painéis e apps. O dono escolheu o escopo guia mais medidor.
- **Onde:** `docs/10_GOVERNANCA_E_CONSUMO.md`, `governanca/maturidade.py`, `governanca/maturidade/`,
  `governanca/auditar_metadados.py`, `governanca/auditoria_metadados.json`, `.github/workflows/ci.yml` e
  `docs/04_FRAMEWORK.md`.
- **Conferência:**
  - `maturidade.py testar`: 10 casos.
  - `avaliar` deu modelo de dados, métricas, ontologia, painéis e operação no nível 3; catálogo e Genie e apps no
    nível 2; qualidade e completude no nível 1.
  - O que segura cada pilar:
    - qualidade: nenhuma regra de tempestividade, uma das 5 dimensões esperadas;
    - catálogo: 10 de 18 jobs e pipelines com as tags obrigatórias e DOC01 em 78,7%;
    - Genie e apps: o scanner em 8 de 12.
  - O primeiro `avaliar` deu catálogo no nível 0, por 3 colunas `nome` das visões de KPI marcadas como dado pessoal.
    Eram falsos positivos: depois da correção, a auditoria refeita (só API) passou.
  - `validar_docs.py` ok.
- **Não verificado:** o medidor numa segunda base (os critérios leem as fontes do pós-venda); a leitura do quadro
  pela diretoria.
- **Docs atualizadas:** framework (P53, gatilho e contagens), `README.md`, `docs/README.md` (documentos e Situação),
  `AGENTS.md` (onde está e fonte × gerado), `docs/09_TESTADO_E_PENDENTE.md`.

### Completude por coluna crítica (N56, primeira parte)
- **O que mudou:**
  - `pos_venda.qualidade_central.v_completude`: a taxa de preenchimento por tabela, coluna crítica e dia. Cobre 6
    tabelas e 53 colunas: o evento da bronze e, na gold, as 2 fatos e as dimensões de cliente, apólice e produto.
  - Vazio conta como não preenchido.
  - Coluna que só existe em parte das linhas só conta nessas linhas. Exemplo: `data_baixa` e `valor_pago` só
    contam nos eventos de baixa.
  - A visão só traz nomes e contagens, sem valor de coluna.
  - `auditar_metadados.py` agora repete a chamada quando a resposta da API chega cortada (`IncompleteRead`). Antes,
    o script caía.
- **Por quê:** pedido do dono no fechamento da v1.3.0. Hoje a completude é medida por 4 das 15 regras; a visão mede a
  coluna.
- **Onde:** `governanca/qualidade_central.py` (`COMPLETUDE`, `sql_completude`), `governanca/qualidade_central.sql`,
  `governanca/auditar_metadados.py`, a visão nova no workspace.
- **Conferência:**
  - `qualidade_central.py testar`: 4 casos novos, todos os testes passaram.
  - `conferir`: 12/12. Na última foto, `canal_ultimo_contato` tem 265.252 de 265.252 linhas preenchidas, igual à
    contagem direta.
  - O que falta preencher no último dia de cada tabela:
    - `dim_cliente`: 4.337 celulares e 3.587 e-mails (96% e 97% preenchidos), 46 nascimentos e 31 CPFs;
    - `dim_produto`: 1 produto sem nome, categoria e cobertura (o "SEM CATEGORIA" do caso integrado);
    - `dim_apolice`: 40 sem status, 23 sem data de emissão e 15 sem início de vigência;
    - na foto de 09/01/2027: 73 pendências sem `numero_apolice` e 21 sem vencimento, valor e dias de atraso;
    - no evento da bronze do último dia: 175 sem e-mail, 50 sem nascimento e 22 sem produto.

    A causa de cada lacuna ainda não foi medida e não está escrita aqui.
  - `auditar_metadados.py` com a correção: 82 de 82 tabelas principais com descrição.
- **Não verificado:**
  - A Wiki e as tags da visão. A cota diária do warehouse acabou depois da auditoria; a descrição da visão já está no
    catálogo.
  - A contagem distinta de tabela e coluna lida na visão deu 55, e o código tem 53.
  - Ligar a taxa ao score de completude e triar as 68 candidatas do DQProfiler (o resto do N56).
- **Docs atualizadas:** `docs/09_TESTADO_E_PENDENTE.md`, `docs/README.md` (Situação), `AGENTS.md` (onde está e fonte ×
  gerado), backlog (N56 em andamento).

### Versão v1.3.0 fechada (observabilidade e qualidade de dados)
- **O que mudou:** a seção da v1.3.0 em `docs/VERSOES.md`, no lugar da "próxima versão": os 9 pontos e os extras do
  direcionamento da diretoria de dados, o que mudou no workspace, os critérios de aceite e as limitações. Entraram no
  backlog N56 (completude como taxa de preenchimento por coluna crítica, pedido do dono no fechamento) e N57 (nos
  pilotos, a completude aparece sem regra no score, embora o YAML tenha regra).
- **Por quê:** pedido do dono ("Sim, fechar hoje"), e a pergunta dele sobre completude como indicador de qualidade.
- **Onde:** `docs/VERSOES.md`, `docs/README.md` (versionamento), `noturno/itens.json` e `BACKLOG.md`.
- **Conferência:**
  - `validar_docs.py` ok; `noturno.py checar` 37/37 (os 31 `testar` do CI); `apelidos.py verificar` ok.
  - `paineis.py api`: 13 painéis, 0 erros e 0 avisos.
  - `tags_obrigatorias.py inventario`: 10 de 18 jobs e pipelines com as 4 tags.
  - Commit do último deploy de cada bundle lido no `metadata.json` do workspace.
  - Critérios de aceite: caso integrado 12/12; `v_kpi_divergencias` vazia (76/76); schema drift sem mudança.
  - Completude hoje: 4 das 15 regras do pós-venda; score do último dia 100 (barreira) e 99 (DQX como código).
- **Não verificado:** a primeira comparação real do schema drift (08/12) e o custo e a frequência do monitor de
  anomalia.
- **Docs atualizadas:** VERSOES, Situação (versionamento), backlog.

### Monitor de anomalia na gold e a última apólice órfã explicada (loop do dia)
- **O que mudou:**
  - Monitor de anomalia do Data Quality Monitoring ligado no schema `pos_venda.gold`, com o sim do dono. É a única
    agenda nova do dia, gerenciada pela plataforma.
  - `governanca/caso_integrado.py` mede a causa da última apólice órfã: o I19. A pendência entrou com a apólice certa;
    uma atualização sem número passou pela barreira; o estado atual ficou sem apólice, e a `dim_apolice`, que nasce
    dele, não tem a chave das fotos anteriores.
- **Por quê:** pedido do dono ("Sim, na gold"; "faça o recomendado").
- **Onde:** no workspace, o monitor do schema; `governanca/caso_integrado.py` e `governanca/caso_integrado/`,
  `dqx_codigo/poc/RESULTADO.md`.
- **Conferência:**
  - `create-monitor` ok; a primeira varredura (71652682838733) terminou com SUCCESS em cerca de 9 minutos.
  - `system.data_quality_monitoring.table_results` tem 20 tabelas da gold em `Training`: frescor `Healthy`, completude
    `Unknown` (`RECENTLY_CREATED`).
  - `caso_integrado.py testar` 11/11; `conferir` 12/12; A3 = 19 (I34) + 1 (I19); todos os achados têm causa medida.
- **Não verificado:** a frequência das próximas varreduras, o custo diário do monitor (aparece no FinOps no dia
  seguinte) e o primeiro alerta depois do treino.
- **Docs atualizadas:** lições (L140), 09, Situação, `RESULTADO.md` da POC.

### Achados do caso integrado medidos, linhas do DQX Studio na `v_custo` e rodada de semântica (loop do dia)
- **O que mudou:**
  - `governanca/caso_integrado.py`: a causa de cada achado agora é medida na consulta, não escrita à mão. A órfã do
    I34 é o `xxhash64` de uma chave com sufixo `-ERR` na silver; a NOVA sem id (I05) é achada pela apólice e parcela.
    Saem só contagens.
  - `v_custo`: as linhas do DQX Studio vêm de `main.dqx_studio.dq_validation_runs`, pela média de `total_rows` das
    validações com sucesso em 30 dias.
  - Semântica aplicada (auditoria antes, L138), incluindo `v_custo`, `colunas_foto`, `v_schema_drift` e
    `v_schema_drift_resumo`, e de novo depois de recriar a `v_custo` (L31).
- **Por quê:** fechar o que o caso integrado e a `v_custo` tinham deixado como "não verificado", a pedido do dono ("faça
  o recomendado").
- **Onde:** `governanca/caso_integrado.py`, `governanca/caso_integrado/`, `governanca/qualidade_central.py` e o `.sql`
  gerado; no workspace, só a `v_custo`, as tags e as Wikis.
- **Conferência:**
  - `caso_integrado.py testar` 11/11; `conferir` 12/12.
  - A1: 372 = 350 com a NOVA na quarentena + 22 com a NOVA barrada sem id (`pendencia_id_nulo`).
  - A2: 30 de 30 pelo I34. A3: 19 de 20 pelo I34. A4: 1 de 1 pelo I34.
  - `qualidade_central.py testar` ok.
  - `v_custo`: DQX Studio com 300 execuções, US$ 31,4684, 282.872 linhas por execução, US$ 0,000371 por mil linhas.
    O total segue US$ 32,1046, igual ao FinOps.
  - Fonte de linhas: 290 validações com sucesso no app, cada uma com `job_run_id`.
  - Semântica: 184 de 184 Wikis publicadas.
- **Não verificado:** a causa de 1 apólice órfã (só tem a NOVA, com número de tamanho normal).
- **Docs atualizadas:** 09, Situação, relatório do dia.

### Caso integrado como critério de aceite (pergunta da diretoria respondida da gold, loop do dia)
- **O que mudou:** `governanca/caso_integrado.py` responde da gold, numa só leitura, quantos clientes estão ativos, em
  quais produtos, quantas parcelas foram pagas e quantos clientes estão inadimplentes hoje. Confere a conta em 12
  pontos: as partes somam o todo, a história não se contradiz e os números são os das fichas dos KPIs (P52). O que não
  reprova vira achado, com a explicação medida ou marcada como hipótese. A resposta fica em
  `governanca/caso_integrado/RESPOSTA.md` e `resposta.json`. O critério entrou na próxima versão (`docs/VERSOES.md`).
- **Por quê:** lacuna "caso integrado como critério de aceite" do direcionamento da diretoria, autorizada pelo dono às
  08:30.
- **Onde:** `governanca/caso_integrado.py` (`testar`, `conferir --gravar`), `governanca/caso_integrado/`,
  `docs/VERSOES.md`, `ci.yml`.
- **Conferência:** `testar` 10/10 sem rede; `conferir` 12/12 na foto de 09/01/2027:
  - clientes: 92.884 ativos de 107.878 na carteira;
  - produtos: 22 com parcela (21 cadastrados);
  - parcelas pagas: 384.241, R$ 47.321.709,37;
  - inadimplentes: 91.805 clientes (79.868 com apólice ativa), 265.252 pendências, R$ 33.213.719,68, iguais aos KPIs.
- **Achados:**
  - 372 baixas de pendência que nunca apareceu numa foto. 350 delas têm a entrada barrada na quarentena da silver: a
    pendência não chegou à foto e o pagamento chegou. As outras 22 continuam sem explicação.
  - 30 clientes, 20 apólices e 1 produto das fatos estão fora das dimensões (hipótese: I34 e I31).
  - 1 produto cadastrado não tem categoria.

  A primeira explicação do A1 ("paga antes da primeira foto") estava errada: a consulta mostrou que nenhuma baixa é
  anterior à primeira foto. Foi trocada pela medida.
- **Não verificado:** a origem das 22 baixas restantes e das chaves órfãs.
- **Docs atualizadas:** VERSOES (próxima versão), 09, Situação, AGENTS (fonte × gerado e onde está), lições (L139).

### POC de profiling e anomalia (item 7 do direcionamento, T4A.1, loop do dia)
- **O que mudou:** uma execução avulsa, sem agenda, do `DQProfiler` e do `DQGenerator` (databricks-labs-dqx 0.17.2)
  numa amostra de 2% da bronze de eventos, sem as 14 colunas de dado pessoal; e a leitura, só pela API, do Data
  Quality Monitoring no Free Edition. Nada gravado em tabela; nenhuma regra entrou no catálogo.
- **Por quê:** item 7 do direcionamento da diretoria, com o sim do dono para a cota (08:30).
- **Onde:** `dqx_codigo/poc/` (`perfil_amostra.py`, `candidatas.json`, `RESULTADO.md`); no workspace, o notebook na
  pasta do usuário e o run 253204401942045.
- **Conferência:** run SUCCESS; 34.308 linhas, 83 colunas, 137 perfis e 137 candidatas em 81 colunas, todas `error`,
  em 102 s de perfil. Triagem: 5 colunas viraram lista de um só valor e as faixas de data e valor são o mínimo e o
  máximo da amostra, então nenhuma entra sem o questionário. `data-quality get-monitor` responde;
  `list-monitor` não é atendido no Free Edition.
- **Não verificado:** o monitor de anomalia criado de fato. Ele roda numa agenda da plataforma, e agenda nova fica
  com o dono.
- **Docs atualizadas:** 09, `dqx_codigo/poc/RESULTADO.md`.

### Schema drift: foto diária das colunas e as mudanças de layout na sonda (loop do dia)
- **O que mudou:** `pos_venda.conformidade.colunas_foto` guarda, uma vez por dia, a foto das colunas de
  `conformidade.colunas` (os dois catálogos). `v_schema_drift` compara cada foto com a anterior e lista coluna nova,
  coluna removida, tipo mudado, ativo novo e ativo removido, com `de_fora` para as camadas fonte, landing e bronze
  (mudança que veio de quem entrega o dado). `v_schema_drift_resumo` conta por dia, tipo e camada. A sonda ganhou a
  tarefa `drift` (`conformidade/src/schema_drift.py`), que grava a foto e mostra as mudanças do dia.
- **Por quê:** lacuna "schema drift sem monitoramento" do direcionamento da diretoria, autorizada pelo dono às 08:30.
- **Onde:** `governanca/schema_drift.py` (`gerar`, `testar`, `aplicar`, `conferir`) e o `.sql` gerado;
  `conformidade/databricks.yml` (tarefa `drift`); `ci.yml` (`schema_drift.py testar`).
- **Conferência:** `testar` 10/10 sem rede; `aplicar` criou a tabela, as 2 visões e a primeira foto (07/12: 5.335
  colunas, 259 ativos = `conformidade.colunas`); prova sintética com uma mudança de cada tipo: as 5 encontradas;
  `bundle deploy -t dev` (1 recurso mudou); a tarefa `drift` rodada sozinha (run 181842953897570, SUCCESS, 4,0 min),
  sem foto duplicada no dia.
- **Não verificado:** a primeira comparação real entre duas fotos, que depende da sonda de 08/12; a Wiki dos 3
  objetos (na rodada de semântica do fim do loop).
- **Docs atualizadas:** 09, Situação, AGENTS (fonte × gerado).

### Custo da qualidade na visão central (lacunas 9 e 3, loop do dia)
- **O que mudou:** `pos_venda.qualidade_central.v_custo`: para cada job de qualidade de cada domínio, as execuções e o
  custo a preço de lista em 30 dias, o custo por execução, as linhas que a fonte mede e o custo por mil linhas. O mapa
  dos jobs está em `CUSTO` (`governanca/qualidade_central.py`). Um job que também faz a carga (o medalhão do C08) fica
  marcado como teto (`inclui_carga`).
- **Por quê:** item 1 da proposta de validação incremental (N55) e o custo pedido para a visão central (lacuna 3),
  autorizados pelo dono às 08:30.
- **Onde:** `governanca/qualidade_central.py` e o `.sql` gerado; no workspace, só a visão nova (as outras 6 não foram
  recriadas, para não perder tags e Wiki, L31).
- **Conferência:** `testar` com 4 casos novos; `conferir`: a `v_custo` soma US$ 32,1046 em 310 execuções, igual ao
  `finops.uso_jobs_diario` nos mesmos jobs. Por mil linhas medidas: DQX como código do pós-venda US$ 0,000829
  (49.972 linhas), sinistros US$ 0,000959 (65.081), C08 até US$ 0,000085 (881.516, com a carga).
- **Achado:** o DQX Studio, que é 98% do custo (US$ 31,47 em 300 execuções), não tem linhas medidas na visão central:
  os resultados dele ficam nas tabelas do app, fora da `v_falhas_regras` do pós-venda. O custo dele aparece, o
  benefício não.
- **Não verificado:** o `job_run_id`, que nenhuma fonte grava ainda; as linhas do DQX Studio; a Wiki da `v_custo` (na
  rodada de semântica do fim do loop).
- **Docs atualizadas:** P51 (prova), 09, proposta N55.

### Tarefa `kpis` da sonda rodada sozinha (P52)
- **O que mudou:** nada no código; a tarefa nova da sonda rodou uma vez, a pedido do dono, antes da agenda.
- **Por quê:** conferir o notebook no Databricks antes da primeira execução das 06:45 de 08/12.
- **Onde:** job `pos_venda_conformidade_sonda`, só a tarefa `kpis` (`run-now` com `only`); histórico em
  `pos_venda.ontologia.kpi_paridade`.
- **Conferência:** execução SUCCESS em 5,6 min, as outras 3 tarefas `DISABLED`; o histórico ganhou uma conferência
  com 38 de 38 iguais e 0 erro; `v_kpi_paridade` 38 `igual`; `v_kpi_divergencias` vazia.
- **Não verificado:** a primeira execução pela agenda (08/12, 06:45), junto com as outras tarefas da sonda.
- **Docs atualizadas:** P52 no framework e 09.

### Mesmo KPI, mesmo número: ficha do KPI e paridade diária entre os consumidores (P52, lacuna 5)
- **O que mudou:**
  - `governanca/kpis.py` (novo): ficha de 9 KPIs (definição, fórmula, unidade, aditividade, contexto, medida, dono,
    versão) e uma consulta por consumidor (gold, metric view, painel AI/BI, Power BI pela lógica DAX, gabarito da Genie),
    38 no total, com tolerância por unidade. Gera `governanca/kpis.sql`, `governanca/kpis/FICHAS.md` e `kpis.json`;
  - em `pos_venda.ontologia`: `kpi_fichas`, `kpi_consultas`, o histórico `kpi_paridade`, `v_kpi_paridade` e
    `v_kpi_divergencias`, com Wiki (`governanca/ontologia.py`);
  - a sonda diária ganhou a tarefa `kpis` (`conformidade/src/kpis_diarios.py`, `conformidade/databricks.yml`);
  - `kpis.py testar` no CI (e, pelo `ci.yml`, no `noturno.py checar`); P52 no framework.
- **Por quê:** lacuna 5 do direcionamento da diretoria de dados. A paridade do Power BI com o painel existia, mas à mão
  e sem histórico; o gabarito da Genie nunca era comparado com a gold. Pedido do dono ("Sim, item 5").
- **Onde:** os arquivos acima; no workspace, os 5 objetos em `pos_venda.ontologia` e o job da sonda.
- **Conferência:**
  - `kpis.py testar`: 19 de 19;
  - `aplicar`: 5 de 5 SUCCEEDED;
  - `conferir --gravar`: 38 de 38 iguais à referência (saldo R$ 33.213.719,68, 265.252 pendências, 91.805 clientes,
    recuperado R$ 47.321.709,37, taxa de barrados 0,39%), histórico gravado e `v_kpi_divergencias` vazia. A primeira
    versão usava a tolerância absoluta de 0,005 do `gerar_powerbi.py referencia`, que num percentual aceitaria meio
    ponto; passou a ser por unidade (o Power BI guarda a razão com 6 casas, diferença de 3,4e-7);
  - `bundle validate`: as 4 tarefas, agenda `UNPAUSED`; `bundle deploy`: 1 recurso alterado; a API mostra a tarefa
    `kpis` no job das 06:45;
  - `auditar_metadados.py` e `aplicar_semantica.py`: 180 de 180 Wikis publicadas.
- **Não verificado:** a primeira execução da tarefa `kpis` na sonda (08/12, 06:45); o Power BI Desktop (C07); a
  resposta da Genie fora do `genie.py avaliar`; os KPIs dos pilotos; as chaves de `kpi_paridade` no modelo de dados.
- **Docs atualizadas:** framework (P52 e contagem), 09, Situação, README, AGENTS (onde está a resposta e fonte ×
  gerado).

### O `noturno.py checar` roda os mesmos testes sem rede do CI
- **O que mudou:** o `checar` lê os testes sem rede do `.github/workflows/ci.yml` (linhas `python <script>.py
  testar|validar|checar`) em vez de manter uma lista própria. Agora roda 28 testes; antes rodava 11.
- **Por quê:** a lista própria tinha ficado para trás. O push da T7.4 (7c8516b) passou no `checar` e falhou no CI, no
  `governanca/modulos.py testar`. Pedido do dono depois do relatório da noite.
- **Onde:** `noturno/noturno.py` (`testes_do_ci` e `checar`), `noturno/PROMPT.md`, `noturno/README.md` e o
  relatório da noite.
- **Conferência:**
  - `noturno.py testar`: todos passaram, com 2 casos novos: o leitor do CI (lê `run:` e bloco, sem repetir, e ignora
    `aplicar` e teste com argumento) e o CI real (contém o `modulos.py testar`);
  - `noturno.py checar`: 28 testes do CI e as outras checagens, todos ok, cada teste em até 1 s.
- **Não verificado:** a execução na tarefa agendada da nuvem; ela usa o mesmo `checar`, então roda na próxima noite.
- **Docs atualizadas:** PROMPT e README do noturno.

### noturno: conferência da manhã do piloto C08 e T7.4 fechada
- **O que mudou:** a T7.4 do piloto C08 foi marcada como feita, depois da primeira execução da agenda.
- **Por quê:** o deploy de 06/12 ligou a agenda e o alerta, mas a execução real, o SLA e o alerta ficaram sem
  conferência; o plano da madrugada (fase 3) marcou a leitura para as 07:40.
- **Onde:** `specs/piloto_credito/TAREFAS.md` (T7.4), `SUSTENTACAO.md`, `MODULOS.md` (gerado), quadro 09, o
  relatório da noite e o caso "piloto hoje" de `governanca/modulos.py testar` (agora 12 módulos feitos). Nada mudou
  no workspace.
- **Conferência (07:42, só leitura):**
  - job `piloto_credito_medalhao`: execução `PERIODIC` às 07:00:06, SUCCESS, 6,4 min;
  - `sustentacao.sla_diario` do piloto: 1 execução da agenda, fim às 07:06, atraso 0, "no prazo";
  - alerta das 07:35: `ACTIVE`, `UNPAUSED`, avaliado, estado `OK` (nenhuma ocorrência);
  - sonda das 06:45: SUCCESS em 11,7 min; `conformidade.chaves_unicas` de hoje com 21 de 21 únicas no piloto (as 19 de
    antes e as 2 do score, N49) e 127 de 127 no pós-venda, sem erro;
  - as 4 `dqx_quarentena_<base>` e a `dq.quarentena` com descrição;
  - `modulos.py testar` 21 de 21. O primeiro push falhou no CI nesse caso, que ainda esperava a T7.4 aberta: o
    `noturno.py checar` não roda o `modulos.py testar`.
- **Não verificado:** o primeiro disparo real do alerta (não houve ocorrência); a revisão das metas provisórias espera
  20 execuções da agenda.
- **Docs atualizadas:** TAREFAS, SUSTENTACAO e MODULOS do piloto, 09 e `noturno/noites/2026-12-07.md`.

### noturno: custo da qualidade medido e proposta de validação incremental (N55, lacuna 9 da diretoria de dados)
- **O que mudou:** nova proposta em [docs/propostas/2026-12-07_validacao_incremental.md](propostas/2026-12-07_validacao_incremental.md),
  com o custo dos jobs de qualidade nos últimos 30 dias e 4 caminhos para baixá-lo. Nada mudou no workspace.
- **Por quê:** o material pede validação incremental e o custo da qualidade como indicador.
- **Onde:** `docs/propostas/`.
- **Conferência:** leitura de `pos_venda.finops.uso_jobs_diario` (30 dias):
  - DQX Studio: 31,47 US$ em 288 execuções;
  - sonda: 2,83 US$;
  - DQX como código: 0,12 US$;
  - a carga, para comparar: 3,22 US$.

  A qualidade custa quase 10 vezes a carga.
- **Docs atualizadas:** proposta nova.

### noturno: Wiki e tags das visões novas do score e da qualidade central (N54)
- **O que mudou:** rodada completa de `auditar_metadados.py` e `aplicar_semantica.py` no pos_venda. As 8 visões
  novas (as 2 do score em `regras` e as 6 de `qualidade_central`) ganharam Wiki e tags. Antes, a auditoria tinha
  falhado uma vez por leitura incompleta da API e funcionou na segunda tentativa.
- **Por quê:** fechar o "Não verificado" do N50 (Wiki na próxima rodada completa da semântica).
- **Onde:** Wiki e tags no Unity Catalog; `governanca/auditoria_metadados.json` e `semantica_aplicada.json`
  (gerados).
- **Conferência:**
  - 175 de 175 Wikis publicadas, com as 8 novas;
  - 18 Pages atualizadas;
  - tags: 521 de tabelas e 540 de colunas atualizadas, nenhuma com erro.
  - Ficou sem verificar: as Wikis das visões do score no catálogo do piloto C08 (só as tags foram aplicadas lá).
- **Docs atualizadas:** nenhuma além desta entrada.

### noturno: qualidade por dimensão de negócio no pos_venda (N53, lacuna 8 da diretoria de dados)
- **O que mudou:** `pos_venda.qualidade_central.v_qualidade_negocio` mostra, por dia, a taxa de barrados de cada
  valor de 5 atributos de negócio: produto, canal de venda, regional do ponto de venda, regional do corretor e
  sistema de origem. Mostra também a regra que mais barrou. Nenhum atributo tem dado pessoal: o nome e o documento
  do corretor e os campos `cliente_*` ficaram de fora.
- **Por quê:** a falha só se lia por base, regra e dia; o material pede a leitura por parceiro, corretor e produto,
  para quem não conhece a tabela.
- **Onde:** `governanca/qualidade_central.py` e `.sql` (gerado).
- **Conferência:**
  - `testar`: todos os casos, 2 deles novos;
  - `conferir`: 1.180 de 1.180 combinações de dia e atributo (236 dias × 5) somam a origem e a quarentena da
    reconciliação;
  - a primeira tentativa falhou na sintaxe do `LATERAL VIEW stack`, corrigida antes do commit;
  - leitura: a taxa vai de 0,37% a 0,42% em todos os atributos (pior valor: regional Centro-Oeste, 0,418%). A base
    sintética espalha os defeitos por igual, então ainda não há concentração para mostrar.
- **Docs atualizadas:** nenhuma além desta entrada.

### noturno: ciclo de incidente de qualidade sobre a triagem (N52, lacuna 6 da diretoria de dados)
- **O que mudou:** `pos_venda.qualidade_central.v_incidentes` trata como incidente cada semana em que uma regra
  passou do limite aceito, nos 3 domínios. O estado vem da triagem que já existe (P41), sem gravar nada:
  - `detectado`: sem triagem;
  - `em_acao`: triado como dado ruim ou regra errada, e ainda acima do limite na semana seguinte;
  - `encerrado`: aceito, fora da vigência, ou corrigido (a semana seguinte voltou ao limite).

  A visão também conta a recorrência: incidentes anteriores e reincidência em até 4 semanas. As etapas notificar,
  conter e validar do material ficam com os ritos do manual do cliente (P48).
- **Por quê:** a triagem classificava, mas não acompanhava o estado nem a recorrência.
- **Onde:** `governanca/qualidade_central.py` e `.sql` (gerado).
- **Conferência:**
  - `testar`: todos os casos, 3 deles novos;
  - `conferir`:
    - pos_venda: 60 incidentes em ação (38 reincidentes) e 9 encerrados;
    - piloto C08: 3 detectados e 558 encerrados;
    - sinistros: 20 detectados e 326 encerrados.

    No pos_venda, nenhum detectado sem triagem, o mesmo que a `v_triagem_pendente` vazia.
  - Ficou sem verificar: a leitura do estado `em_acao` pelo dono; as definições de semana com falha são diferentes
    (aqui, qualquer dia acima do limite; na `v_triagem_pendente`, a taxa da semana).
- **Docs atualizadas:** nenhuma além desta entrada.

### noturno: reconciliação recorrente da barreira do pos_venda (N51, lacuna 4 da diretoria de dados)
- **O que mudou:** `pos_venda.qualidade_central.v_reconciliacao` confere, por dia do dado, que as linhas da origem
  são as aceitas mais as barradas, em linhas e em valor (`valor_total_pendente`). A primeira etapa reconciliada é a do
  pos_venda: bronze → silver (`pendencia_evento`) + quarentena. Outras etapas entram como uma linha nova em
  `RECONCILIACOES` de `governanca/qualidade_central.py`.
- **Por quê:** a conta "origem = silver + quarentena" só era feita uma vez, na conferência da E3; o material pede que
  ela seja recorrente e também em valor.
- **Onde:** `governanca/qualidade_central.py` e `.sql` (gerado).
- **Conferência:**
  - `testar`: todos os casos, 2 deles novos;
  - `conferir`: 236 de 236 dias fecham, de 19/05/2026 a 09/01/2027, com diferença zero em linhas e em valor;
  - total: 1.718.895 linhas na bronze = 1.712.183 na silver + 6.712 na quarentena.
  - Ficou sem verificar: a reconciliação financeira na gold (saldo da fato × silver) e as etapas dos pilotos.
- **Docs atualizadas:** nenhuma além desta entrada.

### noturno: visão central da qualidade de todos os domínios (N50, lacuna 3 da diretoria de dados)
- **O que mudou:** `governanca/qualidade_central.py` cria `pos_venda.qualidade_central` com 3 visões, sem copiar dado:
  - `v_falhas`: a união das `v_falhas_regras` dos 3 domínios;
  - `v_score`: a união das `v_score_qualidade`;
  - `v_resumo`: o último dia de cada produto e fonte.

  As visões levam os campos padrão do material: domínio, produto de dados, ambiente, fonte, dia, regra, versão,
  dimensão e severidade. O schema entrou na conformidade como apoio (`CAMADAS`) e na ontologia (modelo da Wiki).
  O `testar` entrou no CI.
- **Por quê:** antes, cada domínio tinha o seu schema de resultados, e não havia onde comparar os produtos de dados.
- **Onde:** `governanca/qualidade_central.py` e `.sql` (gerado), `conformidade/gerar_conformidade.py` e
  `conformidade.sql`, `governanca/ontologia.py`, `.github/workflows/ci.yml` e AGENTS.md.
- **Conferência:**
  - `testar` 10/10 sem rede;
  - `aplicar`: schema e 3 visões criados;
  - `conferir`: a visão central é igual à soma das fontes em cada domínio (falhas 2.701, 18.007 e 7.368; score 243,
    8.222 e 1.237);
  - `v_resumo`: 12 produtos e fontes, nenhum certificável e nenhum vetado;
  - `gerar_conformidade.py aplicar`: só a `config_camadas` foi recriada.
  - Ficou sem verificar: o `job_run_id`, que as fontes não gravam; a Wiki das visões novas, que sai na próxima
    rodada completa do `aplicar_semantica.py`.
- **Docs atualizadas:** framework (prova da P51) e AGENTS.

### noturno: chaves das visões do score no modelo de dados (N49, P42)
- **O que mudou:** `v_score_dimensao` (dia, fonte, dimensão) e `v_score_qualidade` (dia, fonte) entraram em `CHAVES`
  e `RELACOES` do modelo de dados, no pos_venda e no piloto C08 (com a base na chave). Os documentos do modelo foram
  gerados de novo, e as chaves foram publicadas em `pos_venda.conformidade.chaves_declaradas`.
- **Por quê:** item "Não verificado" da P51; sem a chave, o teste diário de unicidade não cobre as visões novas.
- **Onde:** `governanca/modelo_dados.py`, `dominios/piloto_credito/modelo.py`, `docs/modelo_dados/`,
  `specs/piloto_credito/modelo_dados/` e os `modelo_dados.json` (gerados).
- **Conferência:**
  - `modelo_dados.py conferir`: todas as chaves únicas nos dados, inclusive as duas novas;
  - `aplicar`: 137 chaves do pos_venda (127 testadas por dia) e 22 do piloto (21 testadas por dia).
  - O teste diário de chaves do piloto passa de 19 para 21 a partir da próxima sonda.
- **Docs atualizadas:** modelo de dados (gerado).

### P51 aplicada nos três domínios, com tags, e o `--so-tags` que regravava o registro (L138)
- **O que mudou:**
  - com o sim do dono, `gerar_catalogo.py aplicar` no pos_venda e `aplicar regras` nos pilotos C08 e de sinistros.
    Todos os comandos passaram, e as visões `v_score_dimensao` e `v_score_qualidade` existem nos três;
  - tags nas visões novas: no pos_venda e no C08, `auditar_metadados.py` e depois `aplicar_semantica.py --so-tags`.
    O piloto de sinistros não tem o módulo de governança no plano e ficou sem tags;
  - `aplicar_semantica.py --so-tags` não regrava mais `semantica_aplicada.json`. A rodada só de tags apagava do
    registro o domínio, os subdomínios e as Wikis; o arquivo foi restaurado do Git.
- **Por quê:** levar a P51 ao workspace e ler a nota real de um dia.
- **Onde:**
  - `pos_venda.regras`, `regras` e `sinistros_regras` do catálogo do piloto;
  - `governanca/aplicar_semantica.py`;
  - `governanca/auditoria_metadados.json` e `specs/piloto_credito/auditoria_metadados.json` (gerados).
- **Conferência:**
  - pos_venda: a barreira tem 236 dias com nota entre 99,08 e 100 (média 99,97) e cobertura 0,6; o DQX como código
    tem 7 dias, entre 98,46 e 99,50, com cobertura 0,8. Todos estão `parcial`, e nenhuma regra é P0. Em 29/12, a conta
    em SQL bateu com a de `calcular_score()`: 98,46, cobertura 0,8, `parcial`. `conferir` ok. As duas visões têm as 5
    tags do schema;
  - C08: as 8 combinações de base e fonte estão `parcial`, com cobertura de 0,2 a 0,8; as visões têm 5 tags;
  - sinistros: a origem_e tem cobertura 1 e fica `sem_meta` (605 dias, média 98,80); a origem_f tem 0,8 (sem
    completude) e fica `parcial`.
- **Docs atualizadas:** framework (prova da P51), lições (L138), 09, docs/README e README do catálogo.

### P51: dimensões novas, severidade P0 a P3 e Data Quality Score
- **O que mudou:**
  - `regras/catalogo/gerar_catalogo.py` passou a aceitar 12 dimensões (as 5 originais e mais 7) e o campo
    `severidade` (P0 a P3; P0 só em regra de erro). Sem severidade declarada, vale a derivada do tipo (erro = P1,
    aviso = P2).
  - `catalogo_regras` ganhou `severidade` e `severidade_origem`. Foram criadas as visões `v_score_dimensao` e
    `v_score_qualidade`, com nota ponderada, veto da regra crítica, cobertura das dimensões esperadas e status.
  - `calcular_score()` faz a mesma conta em Python, para os testes.
  - O SQL do catálogo foi gerado de novo para o pos_venda e para os pilotos C08 e de sinistros.
- **Por quê:** é o primeiro item das lacunas tiradas do direcionamento da diretoria de dados (dimensões e severidade,
  depois o score). Também resolve a regra de integridade do piloto de sinistros, que teve de entrar como consistência.
- **Onde:**
  - `regras/catalogo/gerar_catalogo.py`, `catalogo_regras.yml` (cabeçalho) e `catalogo_regras.sql`;
  - `dominios/piloto_credito/src/regras/catalogo_regras.sql` e `dominios/piloto_sinistros/src/regras/catalogo_regras.sql`
    (gerados).
- **Conferência:**
  - `gerar_catalogo.py testar`: todos os casos passaram, 16 deles novos;
  - `validar` ok;
  - `eval_vigencia.py testar` 17/17, `gerar_medalhao.py testar` 26/26 e `gerar_qualidade.py testar` 8/8.
  - Nada foi aplicado no workspace: o `aplicar` espera o sim do dono.
- **Docs atualizadas:** framework (P51, diagrama, gatilho, contagem 51), README, AGENTS, docs/README, 09, README do
  catálogo e inventário.

## 06/12/2026

### Reavaliação independente dos pilotos e do planejamento modular

- **O que mudou:** a [rodada de 06/12](../analise_independente/rodada_2026-12-06/README.md) registra o resultado da carga de 05/12, os gabaritos da Genie e novos ensaios para P41, P49 e P50.
- **Por quê:** verificar se a ampliação de escopo leva todas as tarefas ao plano e se as medidas apresentadas ao dono correspondem aos dados coletados.
- **Onde:** relatório, três ensaios e saídas na pasta da rodada. A publicação anterior preserva a avaliação de 05/12.
- **Conferência:** API de Jobs com 34.026.469 fotos e zero versões incoerentes. Avaliações gravadas de 29/30 no pós-venda e 27/28 no crédito. Replanejamento com 24/54 tarefas. No piloto de sinistros, 59 violações correspondem a 34 registros. Os demais resultados constam no [registro](../analise_independente/rodada_2026-12-06/VERIFICACAO.txt).
- **Docs atualizadas:** índice da análise, Situação, quadro testado × pendente, provas de P41, P49 e P50, inventário e CHANGELOG.

### P50 provada numa segunda base: piloto de sinistros, só regras e qualidade
- **O que mudou:** a P50 foi aplicada de ponta a ponta numa segunda base, com um plano parcial.
  - Base: `specs/aplicar-base-bruta/base_ficticia_sinistros.py`, nova base fictícia de sinistros de seguro de vida
    (origem_e avisos, 40.076 linhas; origem_f indenizações, 25.005), com 10 defeitos plantados e gabarito.
  - Núcleo: linhagem (nada existe a partir das bases), cenário e descoberta. Assessment e plano: o dono escolheu só regras
    e qualidade (G11), e o plano ficou núcleo → regras → qualidade → antes × depois.
  - G3 e G4 com o dono: 12 regras (5 de erro, 7 de aviso); ficaram de fora 2 comparações entre tabelas.
  - `dominios/piloto_sinistros/gerar_qualidade.py`: catálogo de regras com vigência em `sinistros_regras` (a
    `v_falhas_regras` só da fonte DQX, sem barreira), checagens do DQX com o filtro da vigência, um job que só roda o
    DQX (sem agenda) e a triagem inicial.
  - `antes_depois.py` ganhou o domínio `piloto_sinistros`, lê a medida do DQX (`qualidade_conferencia.json`) e, no
    `checar`, separa as dimensões fora do plano das medidas.
  - `modulos.py`: o núcleo com arquivos, mas sem `[x]`, fica `em_andamento` (antes ficava `feito`), e as tarefas dos
    módulos obrigatórios ficam sempre no `TAREFAS.md` do plano (antes, o núcleo "feito" saía junto com as tarefas dele).
  - `gerar_medalhao.py` (piloto C08): a relação aceita `origem_e` em diante (o regex era `origem_[a-d]`); os arquivos
    gerados do piloto não mudaram.
- **Por quê:** o "não verificado" da P50 era um plano parcial aplicado de ponta a ponta numa segunda base. A base e os
  módulos foram escolha do dono (G0, G11).
- **Onde:** `specs/aplicar-base-bruta/base_ficticia_sinistros.py`, `specs/piloto_sinistros/`, `dominios/piloto_sinistros/`,
  `governanca/modulos.py`, `governanca/antes_depois.py`, `governanca/tags_obrigatorias.yml` (perfil `piloto-sinistros`,
  G10), CI. No workspace, com o sim do dono: o schema da base e as 2 tabelas, os schemas `sinistros_regras` e
  `sinistros_dq`, o catálogo de regras, o job `piloto_sinistros_qualidade` (deploy e uma execução) e a triagem. Nenhuma
  agenda ligada.
- **Conferência:**
  - `base_ficticia_sinistros.py conferir`: os 10 defeitos dentro da faixa plantada;
  - job do DQX: SUCCESS em cerca de 5,5 min; `conferir --gravar`: 10 das 12 regras reprovaram linhas e 2 ficaram em zero;
  - gabarito × regras: 8 dos 10 defeitos medidos com o número exato (na unicidade, o DQX conta as duas linhas do par);
    F2 e F3 ficaram de fora no G4;
  - `antes_depois.py checar --dominio piloto_sinistros`: 1 de 9 medidas e 8 fora do plano; `checar` no piloto C08
    sem falha (o texto da Qualidade passou a servir às duas bases);
  - `modulos.py testar` 21/21, `gerar_qualidade.py testar` 8/8, `base_ficticia_sinistros.py testar` 10/10,
    `gerar_medalhao.py testar` 26/26, `bundle validate` ok, `tags_obrigatorias.py checar` sem falha.
- **Docs atualizadas:** framework (P50, prova e não verificado) · SPEC § 15 (prova e "sem medalhão") · 09 · docs/README
  (Situação) · AGENTS (fonte × gerado) · `specs/piloto_sinistros/README.md` · inventário.

### Framework por módulos, com assessment e plano (P50)
- **O que mudou:** o spec aplicar-base-bruta passa a se aplicar por módulos.
  - `specs/aplicar-base-bruta/modulos.yml` divide as 54 tarefas do modelo em 13 módulos (núcleo, layout, regras,
    medalhão, qualidade, governança, modelo de dados, semântica, Genie, painéis, operação, sustentação e antes ×
    depois), com práticas, dependências, capacidades (`tabelas` e `carga`, do medalhão ou do que já existe) e as trilhas
    A e B da qualidade como alternativas.
  - `governanca/modulos.py`: `checar` confere o catálogo; `avaliar` dá a cada módulo um estado a partir das evidências
    e do progresso, sem rede; `planejar` monta o plano com um, alguns ou todos os módulos e as dependências, e com
    `--gravar-tarefas` filtra o `TAREFAS.md` da base, guardando o progresso.
  - `antes_depois.py` lê o `plano.json`: a dimensão de módulo deixado de fora aparece como "fora do plano".
  - Spec 2.8: § 15, gate G11 (escolha dos módulos), passo 4 de "Como começar", linha das saídas; passo a passo, modelo
    de tarefas e prompt do agente com a escolha depois da T1.3.
- **Por quê:** pedido do dono, para aplicar só um módulo, alguns ou todos depois de um assessment. Uma base que já tem
  medalhão e Genie não precisa refazer tudo, e escolher só uma parte não pode esquecer o que ela pede.
- **Onde:** `specs/aplicar-base-bruta/` (`modulos.yml`, `SPEC.md`, `PASSO_A_PASSO.md`, `modelos/TAREFAS.md`),
  `governanca/modulos.py`, `governanca/antes_depois.py`, `.github/prompts/aplicar-base-bruta.prompt.md`, CI;
  gerados `specs/piloto_credito/MODULOS.md`, `MODULOS_NUCLEO.md` (e os `.json`) e
  `specs/ensaio_pos_venda_linhagem/MODULOS.md` e `PLANO.md` (e os `.json`). Nada no workspace.
- **Conferência:**
  - `modulos.py checar`: 13 módulos, 54 tarefas, catálogo ok; `testar` 19/19;
  - piloto C08: 11 módulos feitos, qualidade em andamento (falta a T4A.1) e sustentação em andamento (falta a T7.4);
    com `--so-nucleo`, 8 módulos para aplicar e Genie, painéis e layout opcionais;
  - ensaio do existente: governança `existente` (40 de 40 checagens), medalhão e modelo de dados parciais, regras e
    qualidade não avaliados (sem descoberta); o plano só com Genie e sustentação fica núcleo → modelo de dados →
    semântica → Genie → sustentação → antes × depois, sem o medalhão;
  - `antes_depois.py testar` 7/7 e `checar` no piloto com 9 de 9 dimensões (sem `plano.json`, nada muda).
- **Docs atualizadas:** framework (P50, mapa de gatilhos, diagrama, 50 práticas) · README, AGENTS (pergunta e fonte ×
  gerado) · docs/README (Situação, 50 provas) · 09 (bloco e P50) · inventário.

### Eval da vigência das regras (P41)
- **O que mudou:** o script novo `regras/catalogo/eval_vigencia.py` confere, sem rede, que cada linha é julgada pela
  versão da regra que vale na data do dado. Ele testa uma linha sintética em cada fronteira de versão, em quatro
  partes do fluxo:
  - V1, o catálogo: uma versão por regra em cada dia;
  - V2, o arquivo do DQX: só a checagem da versão do dia roda, com o `filter` na coluna de data, o início inclusive e
    o fim exclusive, e a checagem é a daquela versão;
  - V3, a barreira: como não lê a vigência, ela só pode aplicar regras cujas versões julgam igual;
  - V4, `v_falhas_regras`: a versão e o limite vêm da data do dado.

  O `testar` planta 11 defeitos e um caso de controle. As duas checagens rodam no CI, e o spec passa a pedir a eval
  no G4.
- **Por quê:** pergunta do dono: existe eval de que a regra só vale no seu período? Existiam a validação do catálogo,
  os filtros do DQX e um ensaio feito uma vez (26/11). Nenhuma checagem recorrente cobria a barreira: no piloto, ela
  usa só a versão atual (`carregar_regras`), e uma versão 2 com outra checagem passaria sem aviso.
- **Onde:** `regras/catalogo/eval_vigencia.py` e o README; `.github/workflows/ci.yml`; a prova da P41 no framework;
  `AGENTS.md`; o critério da E2 no spec; o documento 09. Nada mudou no workspace.
- **Conferência:**
  - `avaliar`: pós-venda, ensaio fictício e piloto C08 com V1 a V4 ok. No piloto, as 6 regras com 2 versões são
    avisos em que só o limite muda. No ensaio, a periodicidade muda de checagem, mas é aviso, e o DQX aplica a
    versão do dia;
  - `testar`: 17 de 17. A eval pega a versão 2 de uma regra de erro com outra checagem, no pós-venda e no piloto, o
    fim de versão deslocado um dia, o filtro ausente, o filtro na coluna errada, as versões trocadas e a visão sem a
    data do dado.
- **Docs atualizadas:** framework (prova da P41) · README do catálogo (seção "Eval da vigência" e "Limites") ·
  AGENTS · SPEC (critério da E2) · 09.

### Antes × depois no fluxo do framework (E9, P49)
- **O que mudou:** o spec ganhou a etapa de fechamento E9, o antes × depois (versão 2.7). O script novo
  `governanca/antes_depois.py` monta, sem rede e sem cota, a comparação entre a base bruta como chegou e o que o
  framework entregou. São 9 dimensões, e cada número cita o arquivo de evidência de onde saiu. Sem a evidência, a
  linha diz "não medido". `checar` refaz a conta, e `testar` entrou no CI. A prática nova é a P49. O piloto C08 ganhou
  o `ANTES_DEPOIS.md` (T9.1). Pela T9.2, a apresentação do piloto ganhou o slide de antes × depois, e o slide do que
  falta foi refeito: E7 e E8 já estavam feitas.
- **Por quê:** pedido do dono, ao rever o deck do piloto: o antes × depois deve estar no fluxo do framework, não só
  num slide escrito à mão (P48).
- **Onde:** `governanca/antes_depois.py`; `specs/aplicar-base-bruta/SPEC.md`, `PASSO_A_PASSO.md` e
  `modelos/TAREFAS.md`; `specs/piloto_credito/ANTES_DEPOIS.md`, `antes_depois.json` e `TAREFAS.md`;
  `.github/workflows/ci.yml`. Nada mudou no workspace.
- **Conferência:**
  - `antes_depois.py testar`: 6/6;
  - `gerar --dominio piloto_credito`: 9 de 9 dimensões medidas. Exemplos: 0 de 34 colunas descritas → 392 de 392;
    0 de 4 bases com chave declarada → 20 tabelas com chave, 19 no teste diário (o mesmo número da T7.5);
    3 incoerências e 642 chaves nulas sem regra → 15 regras versionadas; nenhum espaço Genie → 27 de 28 perguntas
    certas;
  - `checar` sem falha; `apelidos.py verificar` sem achado.
- **Docs atualizadas:** framework (P49, gatilho e mapa) · AGENTS (pergunta e fonte × gerado) · README e docs/README
  (49 práticas) · VERSOES (a v1.0.0 diz 48 práticas na época) · 09 (bloco e P49).

### Agenda do piloto C08 ligada (T7.4)
- **O que mudou:** o job `piloto_credito_medalhao` ganhou a agenda das 07:00 (D-014) no gerador, com `pause_status`
  pela variável `carga_schedule_status` (padrão `PAUSED`, R7); o target `dev` do bundle do piloto liga a agenda e o
  alerta de sustentação das 07:35 juntos (L106). O teste do gerador que exigia "job sem agenda" passou a exigir a
  agenda pela variável.
- **Por quê:** fecha a E7 depois da E8, como manda o spec; decisão do dono (G9).
- **Onde:** `dominios/piloto_credito/gerar_medalhao.py`, `databricks.yml` e `resources/piloto_credito.job.yml`
  (gerado); no workspace, o job e o alerta atualizados pelo deploy.
- **Conferência:** `bundle validate -t dev`: os dois `UNPAUSED`; deploy: 2 recursos alterados, 0 apagados; API: job
  `0 0 7 * * ?` e alerta `0 35 7 * * ?`, America/Sao_Paulo, `UNPAUSED`; `gerar_medalhao.py testar` 26 de 26;
  `gerar_catalogo.py testar` e `validar` ok; `validar_docs.py` ok (7 variáveis `*_status`, todas pausadas no bundle).
- **Não verificado:** a primeira execução da agenda (07/12, 07:00), o SLA do dia e o primeiro disparo real do alerta.
- **Docs atualizadas:** TAREFAS (T7.4), manual de sustentação e matriz do piloto, 09, AGENTS (decisões).

### Sustentação do piloto C08 (E8: T8.1 a T8.4; D-014)
- **O que mudou:**
  - `sustentacao/gerar_sustentacao.py` aceita `--dominio` (D-011): o conteúdo do domínio vem de
    `dominios/piloto_credito/sustentacao.py` (job, meta das 07:30, as 6 tarefas da matriz, volume e textos); a
    atribuição do job vem de uma `config_atribuicao` própria; as saídas vão para `dominios/piloto_credito/` com
    apelidos (R10); o `aplicar` copia as tags do schema `silver` do domínio, com `camada = sustentacao`;
  - o bundle do piloto ganhou o painel "Piloto C08 · Sustentação" e o alerta das 07:35, com a variável `alerta_status`
    (padrão `PAUSED`, R7);
  - o manual de sustentação do piloto (`specs/piloto_credito/SUSTENTACAO.md`), com runbook por tarefa.
- **Por quê:** a E8 vem antes de ligar a agenda (T7.4). Escolha do dono (D-014): schema próprio no catálogo do piloto
  e agenda às 07:00, com meta provisória às 07:30.
- **Onde:** `sustentacao/`, `governanca/dominios.py`, `dominios/piloto_credito/` (módulo, SQL, painel, bundle),
  `specs/piloto_credito/`; no workspace (com o sim do dono), o schema `sustentacao` do piloto com 15 visões, o painel e
  o alerta pausado.
- **Conferência:**
  - `gerar` do pós-venda: SQL, painel e bundle idênticos aos do Git;
  - `--dominio piloto_credito testar`: 15 visões e 9 conjuntos ok, sem criar objeto;
  - `aplicar` e `conferir`: ok; execuções 5 = 5 e tarefas 29 = 29 contra `system.lakeflow`; fato 597.298 = 597.298;
    origens 881.516 = soma das 4; medianas iguais ao cálculo direto; 6 de 6 tarefas na matriz; 0 colunas sem
    descrição;
  - `bundle validate` e `deploy`: painel e alerta criados; o alerta `PAUSED` pela API.
- **Não verificado:** a linha de base tem só 5 execuções manuais; o SLA e o alerta, só depois do T7.4; o alerta nunca
  disparou de verdade.
- **Docs atualizadas:** D-014, TAREFAS (T8.1 a T8.4), RESILIENCIA, 09 (E8), AGENTS (fonte × gerado), README da
  sustentação, manual novo do piloto.

### Teste diário das chaves também para o piloto C08 (T7.5)
- **O que mudou:**
  - `governanca/modelo_dados.py aplicar` aceita `--dominio`: em vez de `CREATE OR REPLACE`, cria a tabela se faltar e
    troca só as linhas do catálogo do domínio (`DELETE` pelo prefixo e `INSERT`), na mesma
    `pos_venda.conformidade.chaves_declaradas`;
  - a chave de `conformidade.colunas` passou a ter `catalogo`, e a visão `escopo_dominios` ganhou chave
    (`catalogo`, `esquema`); o relacionamento `colunas` → `ativos` vai pelo catálogo; o modelo do pós-venda foi
    gerado de novo.
- **Por quê:** a T7.5 pede o teste diário de unicidade no piloto; o `aplicar` recusava outro domínio e, se aceitasse,
  apagaria as chaves do pós-venda. A chave de `colunas` ficou errada com a T7.3, que pôs o catálogo do piloto na visão.
- **Onde:** `governanca/modelo_dados.py`, `governanca/modelo_dados.json`, `docs/modelo_dados/`; no workspace (com o sim
  do dono), as 20 chaves do piloto em `chaves_declaradas` e uma execução só da tarefa `chaves` do
  `pos_venda_conformidade_sonda`. O job não mudou: a tarefa já testa toda linha da tabela.
- **Conferência:**
  - `--dominio piloto_credito aplicar`: 20 chaves, 19 testadas; o pós-venda continuou com 134 (124 testadas);
  - `run-now` com `only: ["chaves"]`: SUCCESS; piloto com 19 de 19 únicas (6 PK, 13 lógicas), sem erro;
  - primeira execução, no pós-venda: 123 de 124 únicas; a que repetiu (`conformidade.colunas`, 114 linhas) é a chave
    corrigida aqui;
  - `modelo_dados.py conferir` do pós-venda: todas as chaves únicas nos dados, toda tabela do fluxo com chave e
    linhagem;
  - `aplicar` do pós-venda (135 chaves, 125 testadas) e segunda execução da tarefa: SUCCESS, com 125 de 125 no
    pós-venda e 19 de 19 no piloto, sem erro.
- **Docs atualizadas:** TAREFAS (T7.5), RESILIENCIA (linha 13), 09 (E7), modelo de dados do pós-venda.

### Conformidade para todo domínio, pela tag `domain` (T7.3 do piloto C08; L137)
- **O que mudou:**
  - a conformidade escolhe os schemas das regras de domínio pela visão nova `escopo_dominios`: todo o `pos_venda` e,
    nos outros catálogos, os schemas com a tag `domain` de um domínio de `governanca/dominios.py` (`tag_domain`);
    `colunas` ganhou a coluna `catalogo`; as regras de domínio filtram pelo papel, não pelo nome do catálogo;
    `squad_por_schema` continua só no pos_venda;
  - `governanca/exportar_historicos.py` troca o catálogo de outro domínio pelo apelido antes de gravar o CSV (R10),
    achando-o pela tag, sem o mapa local;
  - `politicas_tags.json` e `alertas.json` lidos de novo pela API.
- **Por quê:** a T7.3 rodaria verde sem medir uma tabela do piloto; a sonda já gravava o nome real do catálogo do
  piloto, que o export semanal levaria ao Git. Escolha do dono: generalizar por tag.
- **Onde:** `conformidade/` (gerador, SQL N1 e N0, README, JSONs), `governanca/dominios.py`,
  `governanca/exportar_historicos.py`; no workspace, as visões de `pos_venda.conformidade` recriadas (com o sim do
  dono) e a sonda e o histórico do dia gravados.
- **Conferência:**
  - a consulta do escopo, antes de aplicar: 21 schemas do pos_venda e 5 do piloto, sem o de origem;
  - `exportar_historicos.py testar`: todos os testes passaram, inclusive os 2 do R10;
  - `aplicar`, `registrar` (176 views, 22 que não respondem, as de sempre) e `conferir`: conferência ok;
  - as 27 regras do pós-venda contra a linha de base tirada antes: iguais, fora DOC01 a DOC04 e EST04 (a visão nova
    `escopo_dominios` e a coluna nova de `colunas`), PLT06 (`alertas.json` atualizado), PLT01 (o `achados` aplicado
    estava atrás da decisão das 4 tags; agora dá 7 de 14, como o inventário de tags) e USO03 (sonda nova);
  - piloto: TAG01 36/36, DOC03 392/392, TAG03 135/135, LGPD01 9/9; pendências DOC04 (28), EST02 (14) e EST04 (36);
  - FinOps: o piloto tem custo com dono (`piloto_credito`) e CO-03-01b em 0,0%.
- **Docs atualizadas:** lições (L137), framework (contagem de lições), README da conformidade, TAREFAS (T7.2 e
  T7.3), 09 (E7).

### Piloto C08: tags obrigatórias conferidas (T7.2, parcial)
- **O que mudou:** o inventário de tags (`governanca/tags_inventario.json`) gerado de novo, agora com o job do piloto;
  a T7.2 registrada com o que já passou e o que espera o dono.
- **Por quê:** a T7.2 (P31, P44, G10). As tags do piloto foram decididas na D-006; faltava conferir no código, no
  workspace e nas tabelas.
- **Onde:** `governanca/tags_inventario.json` e `specs/piloto_credito/TAREFAS.md`; nada mudou no workspace.
- **Conferência:**
  - `tags_obrigatorias.py checar`: 9 recursos de bundle, 0 falha;
  - `tags_obrigatorias.py inventario`: `piloto_credito_medalhao` no perfil `piloto-credito`, sem falta;
  - `information_schema.table_tags` do catálogo do piloto: 36 de 36 tabelas e views com `domain`, `data_owner` e
    `subject_area`;
  - `tags_obrigatorias.py politicas`: passo a passo da política `piloto-credito` entregue ao dono (L122).
- **Docs atualizadas:** TAREFAS (T7.2).

### Piloto C08: matriz de resiliência (T7.1)
- **O que mudou:** novo `specs/piloto_credito/RESILIENCIA.md`, com 19 falhas próprias do piloto, cada uma com sinal,
  ação e onde o sinal foi conferido: as 9 do job do medalhão (cota, deploy sem `--var`, execução travada ou
  concorrente, falha no meio da fila, a tarefa `dqx` depois da gold, instalação do DQX, checagem inválida), as 5 dos
  dados da origem e as 5 da governança, da Genie e dos painéis. O que é comum fica na matriz do playbook.
- **Por quê:** a T7.1 (P28), a primeira da E7.
- **Onde:** `specs/piloto_credito/RESILIENCIA.md` e `TAREFAS.md`; nada no workspace.
- **Conferência:** cada sinal e cada comando conferidos no código: a validação dos parâmetros em `rodar_sql.py` e
  `aplicar_dqx.py`, `timeout_seconds` e `max_concurrent_runs` no job, `gerar_medalhao.py vars` e `testar`,
  `descobrir_base.py descobrir`, `--dominio` nos scripts de governança, `databricks jobs repair-run`; os números do
  membro −1 vêm da `CONFERENCIA_E3`. Achado novo, sem prova ainda: a tarefa `dqx` regrava as `dqx_quarentena_<base>`
  com `overwriteSchema`, o que pode apagar as descrições de coluna (linha 16).
- **Docs atualizadas:** TAREFAS (T7.1), 09 (E7).

### Piloto C08: apresentação para o dono do piloto (T6.4)
- **O que mudou:** a apresentação "Piloto C08: crédito de ponta a ponta", com 11 slides: o problema e o desenho 3, a
  descoberta contra o gabarito (10/16, 16/16 e 16/17), o balanço do medalhão, as 15 regras com o que atende e o que
  não atende, a qualidade em uma página, a carteira em 30/11, as conferências da governança, da Genie e dos painéis,
  o que o framework mudou e o que falta (E7, E8 e 3 decisões).
- **Por quê:** a T6.4 (P48, D-008); fecha a E6.
- **Onde:** artefato privado de slides do dono (nada no workspace); `specs/piloto_credito/TAREFAS.md`.
- **Conferência:** cada número lido nesta data, só leitura no warehouse: `ds_regras` e `ds_resumo` do painel de
  qualidade, os datasets do painel de crédito sobre as metric views e as conferências gravadas (`CONFERENCIA_E3`,
  `CONFERENCIA_T12`, `CONFERENCIA_METRICAS`, `genie/avaliacao.json`); a reprovação de cada regra de erro bate com a
  quarentena da E3. Cada slide cita a fonte; o dono aprovou a apresentação.
- **Docs atualizadas:** TAREFAS (T6.4), 09 (E6).

### Piloto C08: painéis por público, negócio e qualidade (T6.3)
- **O que mudou:**
  - novo painel de negócio "Piloto C08 · Crédito" (`dominios/piloto_credito/gerar_painel_credito.py`): páginas
    Carteira e atraso e Recebimentos, uma por fato, e a de filtros; 4 datasets sobre as metric views da ontologia,
    23 widgets, com o botão Ask Genie no espaço de negócio;
  - o painel de qualidade por regra passou a abrir o espaço Genie de qualidade;
  - o recurso `resources/piloto_credito.painel_credito.yml` no bundle do piloto, com o catálogo por `--var` (R10).
- **Por quê:** a T6.3 (P22, P46), com os públicos da D-012.
- **Onde:** `dominios/piloto_credito/`; no workspace, 1 painel criado e 1 atualizado pelo bundle do piloto.
- **Conferência:**
  - `paineis.py checar --painel Piloto`: 2 painéis, 0 erros, 0 avisos e 0 dicas;
  - os 4 datasets rodados no warehouse antes do deploy: 510, 99, 1 e 12.483 linhas;
  - `bundle validate` ok e `bundle deploy -t dev` com o sim do dono;
  - `paineis.py api --painel Piloto`: 0 erros (o primeiro, logo depois do deploy, deu P01 porque o painel novo ainda
    não aparecia na listagem; rodado de novo, 0);
  - `paineis.py conferir --api --executar-widgets --painel Piloto`: 0 erros.
- **Docs atualizadas:** TAREFAS (T6.3), README do piloto (comandos dos painéis), AGENTS (Fonte × gerado), 09 (E6).

### Piloto C08: Genie avaliada, 27 de 28 (T6.2); escopo da versão (D-013)
- **O que mudou:** as 28 perguntas de avaliação dos 2 espaços do piloto rodadas na Genie e comparadas com o gabarito;
  a T6.0 e a T6.1 marcadas como feitas; registrada a D-013 (a versão de entrega fecha com o piloto completo, E6 a E8).
- **Por quê:** a T6.2 e a meta da D-004 (90% por espaço); a D-013 a pedido do dono.
- **Onde:** `specs/piloto_credito/genie/avaliacao.json` (com apelidos), `specs/piloto_credito/TAREFAS.md`,
  `specs/piloto_credito/DECISOES.md`.
- **Conferência:**
  - `genie.py avaliar --dominio piloto_credito`: negócio 15 de 15 (100%), qualidade 12 de 13 (92,3%);
  - triagem da diferença: a Genie seguiu o exemplo de versões e vigência e listou as versões (12 linhas) em vez da
    contagem por regra (6); as 6 regras são as do gabarito. Resposta certa em outro formato; o espaço não mudou;
  - `apelidos.py verificar`: nenhum nome real nos arquivos do Git.
- **Docs atualizadas:** TAREFAS (T6.0, T6.1, T6.2), DECISOES (D-013), 09 (E6).

### Piloto C08: os 2 espaços Genie, negócio e qualidade (T6.1)
- **O que mudou:**
  - `governanca/genie.py` aceita `--dominio` (D-011). O conteúdo do domínio vem de um módulo próprio
    (`dominios/piloto_credito/genie_conteudo.py`, registrado em `governanca/dominios.py`) e os arquivos vão para
    `specs/piloto_credito/genie/` com apelidos: o SQL guarda `{catalogo_piloto}`, o nome real entra só ao rodar e ao
    criar, e o que volta é gravado com apelidos (R10);
  - as colunas com correspondência de valores das tabelas passaram para `COLUNAS_TABELA`, e o filtro pronto pode
    apontar para uma tabela do espaço, não só para uma metric view;
  - `testar` confere também as perguntas de avaliação de cada espaço e, num domínio com apelido, que o conteúdo não
    traz nome real;
  - criados os 2 espaços do piloto: negócio (3 metric views, contrato e cliente; 13 exemplos, 15 perguntas de
    avaliação) e qualidade (metric view de qualidade e regra_qualidade; 11 exemplos, 13 perguntas de avaliação).
- **Por quê:** a T6.1, com as decisões D-012 (2 espaços, só a ontologia, sem máscara) e D-004 (meta de 90%).
- **Onde:** `governanca/genie.py`, `governanca/dominios.py`, `dominios/piloto_credito/genie_conteudo.py`,
  `specs/piloto_credito/genie/`; no workspace, os 2 espaços Genie na pasta `piloto_credito/genie` do usuário.
- **Conferência:**
  - `genie.py gerar` no pos_venda: `governanca/genie/` sem diferença no Git;
  - `genie.py testar`, nos 2 domínios: todos os testes passaram;
  - `genie.py validar --dominio piloto_credito`: 54 de 54 consultas válidas (24 exemplos, 28 perguntas, 2 filtros);
  - `genie.py criar --dominio piloto_credito`: 2 espaços criados, lidos de volta pela API com 5 e 2 fontes, todas em
    `{catalogo_piloto}.ontologia`;
  - `apelidos.py verificar`: nenhum nome real nos arquivos do Git.
- **Fica de fora:** a `linha_barrada`, porque a chave da origem_a é o identificador do cliente (pergunta ao dono).
  O acesso do grupo da Genie (C01) e a avaliação (T6.2) vêm depois.
- **Docs atualizadas:** TAREFAS (T6.1), README do piloto, AGENTS (Fonte × gerado), 09 (E6).

### Piloto C08: E6 começa; a marca conferida (T6.0)
- **O que mudou:** a T6.0 registrada. Não há marca da empresa, e a E6 do piloto segue com a paleta do projeto
  (`docs/marca/marca.json`), sem chamá-la de marca.
- **Por quê:** a regra "marca antes de qualquer coisa visual" (AGENTS) e a T6.0 do spec.
- **Onde:** `specs/piloto_credito/TAREFAS.md`.
- **Conferência:**
  - `marca.json`: último commit em 26/11 e `eh_marca_da_empresa: false`;
  - nenhum código de cor nos geradores do piloto fora o ícone do domínio no Discover, a mesma exceção do pos_venda;
  - nenhuma paleta nova de séries.
- **Decisões do dono para a T6.1 e a T6.2:**
  - D-012: 2 espaços Genie, negócio e qualidade, lendo só a ontologia do piloto, sem máscara (C01);
  - D-004: meta de acerto de 90% em cada espaço.
- **Docs atualizadas:** TAREFAS (T6.0), DECISOES (D-004, D-012).

### Piloto C08: Wikis com chave, relacionamentos e linhagem; E5 fechada (T5.6)
- **O que mudou:**
  - `aplicar_semantica.py` passou a citar no rodapé da Wiki o documento do modelo do próprio domínio. No pos_venda é
    `docs/modelo_dados/`; no piloto, `specs/piloto_credito/modelo_dados/`;
  - no piloto, a auditoria rodou de novo e depois a semântica: as Wikis passaram a trazer a chave, os
    relacionamentos e a linhagem do modelo da T5.5.
- **Por quê:** a T5.6, a última da E5.
- **Onde:** `governanca/aplicar_semantica.py`; no workspace, as Wikis do catálogo do piloto;
  `specs/piloto_credito/semantica_aplicada.json` e `auditoria_metadados.json`.
- **Conferência:**
  - `aplicar_semantica.py --dominio piloto_credito`: "publicadas: 36/36", igual ao número de ativos da auditoria;
  - as 36 Wikis lidas de volta pela API (`/api/2.0/knowledge/tables/<tabela>/page`): todas com "Chave e
    relacionamentos", "Linhagem" e o caminho do modelo do piloto. Nas camadas silver, gold e ontologia, todas dizem de
    onde vêm; a `silver.posicao`, por exemplo, vem de `origem.origem_c`, pelo apelido;
  - auditoria: 36 de 36 tabelas e visões com descrição e tags; 392 de 392 colunas descritas; 0 coluna pessoal sem
    tag;
  - sem `--dominio`, `PASTA_MODELO` continua `docs/modelo_dados`.
  - **Não verificado:** a semântica do pos_venda de novo pelo caminho novo.
- **Docs atualizadas:** TAREFAS (T5.6), 09 (E5), README do piloto.

### Piloto C08: modelo de dados por domínio (T5.5, P42)
- **O que mudou:**
  - `governanca/modelo_dados.py` passou a receber `--dominio`. Sem a opção, o pos_venda fica como antes (mesmo
    catálogo, consultas sem filtro, mesmos caminhos). Com `piloto_credito`, o conteúdo vem do novo
    `dominios/piloto_credito/modelo.py` (`BASES`, `CHAVES`, `GERADA_NO_CODIGO`, `RELACOES`), e só os schemas das 5
    bases do piloto entram;
  - as tabelas da origem (só leitura, R1) aparecem na linhagem pelo apelido, `origem.origem_a` a `origem_d`. Os
    documentos e o JSON passam pelos apelidos antes de gravar (R10);
  - `aplicar` recusa outro domínio, porque a sonda diária das chaves é do pos_venda;
  - a chave `(origem, chave)` da `dq.quarentena` tem nota de não única. A quarentena guarda cada linha de origem: o
    contrato nulo da `origem_c` deixa 642 linhas em 30 chaves, e a `origem_d` repete um pagamento barrado.
- **Por quê:** a T5.5 e as seções "Chave e relacionamentos" e "Linhagem" das Wikis da T5.6.
- **Onde:** `governanca/modelo_dados.py`, `governanca/dominios.py`, `dominios/piloto_credito/modelo.py` (novo),
  `specs/piloto_credito/modelo_dados/*.md` e `specs/piloto_credito/modelo_dados.json` (gerados, novos).
- **Conferência:**
  - `modelo_dados.py --dominio piloto_credito gerar`: 36 entidades em 5 bases, 20 relacionamentos, 20 com chave;
    linhagem pela tabela de sistema, com 64 ligações;
  - `conferir`: 11 de 11 ok. Toda tabela está numa base, o modelo gravado é igual ao Unity Catalog, as 7 FKs da
    gold estão no modelo, toda tabela do fluxo tem chave e linhagem de entrada, e as chaves são únicas nos dados;
  - sem `--dominio`, o módulo carrega o catálogo `pos_venda`, filtro vazio, 14 bases e 90 chaves, como antes;
  - `apelidos.py verificar` sem achado.
  - **Não verificado:** o `gerar` do pos_venda pelo caminho novo. Ele regravaria `docs/modelo_dados/` com o dado
    de hoje.
- **Docs atualizadas:** TAREFAS (T5.5), 09 (E5), AGENTS (Fonte × gerado), README do piloto.

### Piloto C08: as 4 metric views, conferidas contra SQL de referência (T5.4, D-011)
- **O que mudou:**
  - `dominios/piloto_credito/ontologia_sql.py` ganhou as 4 metric views que o dono escolheu na D-011:
    `mv_carteira_em_aberto`, `mv_atraso`, `mv_recebimentos` e `mv_qualidade`. Todo campo tem `comment`, e o
    gerador para se faltar algum;
  - abertura e fechamento do mês vêm de duas marcas novas na `ontologia.posicao_parcela`, `primeira_foto_mes` e
    `ultima_foto_mes`, calculadas na carteira inteira. O pos_venda usa janela `semiadditive` por grupo; aqui as
    medidas filtram as marcas, e o grupo que surge no meio do mês começa em zero (L86);
  - nova view `ontologia.qualidade_regra_dia`: a última execução do DQX por regra e dia do dado, com o tipo, a
    dimensão e o dono de cada regra tirados do catálogo. É a fonte da `mv_qualidade`;
  - `gerar_ontologia_sql.py --dominio <nome> --conferir` roda cada par (metric view, SQL de referência) de
    `CONFERENCIAS`, compara linha a linha e grava `specs/<domínio>/CONFERENCIA_METRICAS.md` com apelidos;
  - aplicado no workspace com o sim do dono; depois, a auditoria e a semântica de novo (L31).
- **Por quê:** a T5.4 (P18, P19) e a base dos espaços Genie da E6.
- **Onde:** `governanca/gerar_ontologia_sql.py`, `dominios/piloto_credito/ontologia_sql.py`,
  `src/ontologia/ontologia.sql` (gerado), `specs/piloto_credito/CONFERENCIA_METRICAS.md` (novo); no workspace, o
  schema `ontologia` do piloto.
- **Conferência:**
  - `aplicar ontologia`: 18 de 18 comandos; o warehouse aceitou o YAML das 4 metric views;
  - `--conferir`: 9 de 9 conferências iguais, linha a linha. Elas cobrem:
    - saldo, parcelas e clientes por produto;
    - abertura, fechamento e variação do mês no total;
    - a soma da abertura por produto e canal igual ao total do primeiro dia (L86);
    - saldo em atraso e acima de 90 dias, por dia (30 dias);
    - recebimentos por mês (6 meses);
    - qualidade por base e por regra, igual a `dq.dq_metricas_regras` nas 15 regras;
  - o pos_venda sai igual (`ontologia.sql` e `ontologia_sql.json` sem diferença);
  - auditoria e semântica: 36 de 36 Wikis; 36 tabelas e visões com descrição e tags; 392 de 392 colunas
    descritas; 0 coluna pessoal sem tag.
  - **Não verificado:**
    - a foto do piloto tem um mês só (nov/2026), então a conferência da L86 não vê um grupo surgir no meio do mês;
    - as perguntas da Genie sobre as metric views (E6).
- **Docs atualizadas:** TAREFAS (T5.4), 09 (E5), AGENTS (Fonte × gerado), README do piloto.

### Piloto C08: ontologia sem identificadores pessoais (T5.3)
- **O que mudou:**
  - `governanca/gerar_ontologia_sql.py` passou a receber `--dominio`. Sem a opção, o pos_venda sai igual. Com
    `piloto_credito`, o conteúdo vem do novo `dominios/piloto_credito/ontologia_sql.py`, o glossário vem das Pages de
    `semantica.py`, e o SQL é gravado em `dominios/piloto_credito/src/ontologia/ontologia.sql` com o catálogo como
    apelido (R10);
  - o gerador para se alguma coluna de saída estiver em `PROIBIDAS` (CPF, nome, nascimento, renda, `cliente_id`,
    `registro`, contato);
  - 6 entidades: cliente, contrato, posição da parcela, pagamento, regra de qualidade e linha barrada; mais as
    tabelas `entidades`, `relacoes` (5 triplas) e `glossario` (6 termos). Idade e renda só como faixa. O contrato
    chega ao cliente pela versão atual (`cliente_sk`). A linha barrada não traz o JSON da linha;
  - `gerar_medalhao.py aplicar ontologia` aplica o arquivo com o nome real;
  - aplicado no workspace, com o sim do dono; depois, a auditoria e a semântica de novo.
- **Por quê:** a T5.3 (P17) e a base das metric views da T5.4.
- **Onde:** `governanca/gerar_ontologia_sql.py`, `governanca/dominios.py`, `dominios/piloto_credito/ontologia_sql.py`
  (novo), `src/ontologia/ontologia.sql` (gerado), `gerar_medalhao.py`; no workspace, o schema `ontologia` do piloto.
- **Conferência:**
  - `cmp` do `ontologia_sql.json` do pos_venda antes e depois: idêntico;
  - `aplicar ontologia`: 13 de 13 comandos;
  - `information_schema.columns`: 79 colunas, todas descritas, nenhuma em `PROIBIDAS`;
  - nenhum valor de texto das entidades é igual a um CPF ou nome da `gold.dim_cliente` (0 linhas), e nenhuma chave
    de linha barrada tem cara de CPF;
  - cada entidade tem as mesmas linhas da origem: cliente 29.982, contrato 49.859, posição 597.298, pagamento
    199.901;
  - `aplicar_semantica.py` e `auditar_metadados.py`: 31 de 31 Wikis; 31 tabelas e visões com descrição e tags; 315
    de 315 colunas descritas; 0 coluna pessoal sem tag.
  - **Achado:** a primeira rodada da semântica não viu o schema novo, porque lê as tabelas da auditoria. Ordem certa:
    auditoria e depois semântica, como já está na T5.6 do passo a passo.
  - **Não verificado:** a Genie e as metric views sobre a ontologia (T5.4 e E6).
- **Docs atualizadas:** TAREFAS (T5.3), 09 (E5), AGENTS (Fonte × gerado), README do piloto.

### Piloto C08: descrições e tags completas (T5.1 e T5.2, D-011)
- **O que mudou:**
  - `governanca/aplicar_semantica.py` passou a receber `--dominio`, como a auditoria. O conteúdo de cada domínio
    (subdomínios, Pages, Wikis, tabelas certificadas, colunas pessoais) vem de um módulo; o do pos_venda continua em
    `governanca/ontologia.py`, e o do piloto está no novo `dominios/piloto_credito/semantica.py`;
  - `garantir_valores_tag` só acrescenta valores a uma tag governada: os do pos_venda continuam lá, e o
    `credito_piloto` entrou em `domain` e `data_owner`;
  - o notebook do DQX do piloto (gerado por `gerar_medalhao.py`) passou a descrever as colunas das 4
    `dq.dqx_quarentena_<base>` e a marcar as pessoais, porque ele recria essas tabelas a cada execução (L31);
  - aplicado no piloto: o domínio "Crédito piloto" e 3 subdomínios no Discover, as tags de domínio, dono e área em
    schemas, tabelas e colunas, 6 Pages e 22 Wikis;
  - deploy do bundle do piloto e uma execução do job.
- **Por quê:** fechar a T5.1 (100% descrito) e a T5.2 (0 coluna pessoal sem tag), com o sim do dono.
- **Onde:** `governanca/aplicar_semantica.py`, `governanca/dominios.py`, `dominios/piloto_credito/semantica.py`
  (novo), `dominios/piloto_credito/gerar_medalhao.py` e o notebook gerado `src/dqx/aplicar_dqx.py`,
  `specs/piloto_credito/semantica_aplicada.json` (novo) e `auditoria_metadados.json`; no workspace, o catálogo do
  piloto, as tags governadas e o Discover.
- **Conferência:**
  - `gerar_medalhao.py testar`: 26 de 26;
  - sem `--dominio`, o plano de tags e as Wikis do pos_venda saem iguais aos de antes;
  - job SUCCESS em 6,7 min;
  - `auditar_metadados.py --dominio piloto_credito`: 22 de 22 tabelas e visões com descrição e tags; 236 de 236
    colunas descritas (100%); 13 colunas com tag; 0 coluna pessoal sem tag;
  - `semantica_aplicada.json`: 3 subdomínios, 6 Pages, 22 Wikis;
  - `apelidos.py verificar` sem achado.
  - **Não verificado:** rodar a semântica do pos_venda de novo pelo caminho novo (o plano foi comparado sem
    aplicar).
- **Docs atualizadas:** TAREFAS (T5.1 e T5.2), 09 (E5), AGENTS (Fonte × gerado), README do piloto.

### Piloto C08: E5 começa; auditoria de metadados por domínio (D-011, T5.1)
- **O que mudou:**
  - o dono decidiu o caminho da E5 (D-011):
    - os scripts de governança passam a receber um domínio;
    - a semântica do piloto vai no nível completo;
    - o piloto terá 4 metric views: carteira em aberto, recebimentos, atraso e qualidade;
  - novo `governanca/dominios.py`, o registro dos domínios: catálogo, camadas e onde cada script grava. O nome real
    do catálogo sai do mapa local só na execução; o que vai para o Git passa pelos apelidos;
  - `auditar_metadados.py --dominio <nome>`. Sem a opção, roda no pos_venda como antes. Num domínio com apelido, só
    entram as camadas dele: a origem fica de fora, porque só se lê (R1) e o nome dela não vai para o Git (R10).
- **Por quê:** a T5.1 pede a auditoria das descrições, e o script tinha o catálogo do pos_venda fixo.
- **Onde:** `governanca/dominios.py`, `governanca/auditar_metadados.py`,
  `specs/piloto_credito/auditoria_metadados.json` (novo, com apelidos).
- **Conferência:**
  - `auditar_metadados.py --dominio piloto_credito`: 22 tabelas e visões, todas descritas; 194 de 236 colunas
    descritas (82%). As 42 sem descrição são das 4 quarentenas do DQX. Nenhuma tag. 9 colunas pessoais sem tag;
  - o JSON sai sem o schema de origem e sem nome real (`apelidos.py verificar`);
  - sem `--dominio`, o registro devolve o catálogo `pos_venda` e as mesmas camadas e caminho de antes.
  - **Não verificado:** rodar a auditoria do pos_venda de novo. Ela regravaria
    `governanca/auditoria_metadados.json` com o dado de hoje.
- **Docs atualizadas:** DECISOES (D-011), TAREFAS (T5.1, parcial).

### Piloto C08: versões 2 dos avisos medidas pelo DQX e painel publicado (T4.9)
- **O que mudou:**
  - deploy do bundle do piloto: o painel passou a somar as versões de cada regra, e as checagens do DQX passaram
    a ter um filtro pela data do dado em cada versão;
  - uma execução do job;
  - a conferência "fonte dqx = métricas" passou a somar as versões de cada regra.
- **Por quê:** fechar o que a T4.9 deixou sem verificar, com o sim do dono.
- **Onde:** job e painel do piloto no workspace; `dominios/piloto_credito/gerar_medalhao.py` (conferência);
  `CONFERENCIA_E3.md`.
- **Conferência:**
  - job SUCCESS em 6,5 min; o DQX mediu 21 versões;
  - as versões 2 julgam só o dado a partir de 06/12/2026: zero linhas nas bases a, b e c, e 2 de 100 linhas em
    `pagamento_duplicado`;
  - `conferir`:
    - 0 consulta com erro e nenhuma linha `false`, depois da correção;
    - fonte dqx = métricas nas 15 regras;
    - erros do DQX = barreira nas 9 regras de erro;
    - pauta com 3 linhas;
  - `paineis.py api`: o painel do piloto com 0 erros e 0 avisos.
  - Na primeira leitura, 7 linhas `false`: a conferência comparava cada versão com o total da regra (390 + 2 = 392).
    Corrigida no gerador.
- **Docs atualizadas:** TAREFAS (T4.9), 09.

### Piloto C08: plano de ação, limite dos avisos e triagem inicial (T4.9)
- **O que mudou:**
  - plano de ação em `specs/piloto_credito/DECISOES.md`, aprovado pelo dono (D-010):
    - quem age por base: cadastro, originação, cobrança e tesouraria;
    - para cada regra, a ação e o critério de pronto;
    - rito semanal de triagem às segundas de manhã;
  - os 6 avisos ganharam a versão 2, com limite de 1% e vigência a partir de 06/12/2026; a versão 1 fecha nessa data
    (P41);
  - triagem inicial `esperado` das falhas plantadas até 06/12/2026 (12 regras), por `gerar_medalhao.py aplicar
    triagem`, um MERGE que só insere;
  - o painel do piloto soma as versões de cada regra (uma linha por regra) e conta as regras sem repetir;
  - testes e conferências do piloto contam versões, não só regras.
- **Por quê:** a T4.9 pede dono, ação e critério de pronto por regra e o rito semanal; sem limite, os avisos punham
  561 linhas na pauta, todas de defeitos plantados.
- **Onde:** os 4 catálogos em `specs/piloto_credito/regras/`, `dominios/piloto_credito/gerar_medalhao.py`,
  `gerar_painel.py` e os gerados (`src/regras/*.sql`, `src/dqx/checks_*.yml`, o JSON do painel); no workspace,
  `{catalogo_piloto}.regras.catalogo_regras` (21 versões) e 12 linhas em `triagem_regras`.
- **Conferência:**
  - piloto: `testar` 24/24; `aplicar regras` com 12 de 12 comandos SUCCEEDED e `aplicar triagem` SUCCEEDED;
  - `conferir` sem consulta com erro e nenhuma linha `false`; 21 versões nas 4 bases; nenhum dia × regra sem versão;
    `versao_vigente('cpf_nulo')` = 2 hoje e 1 em 01/01/2026;
  - a pauta caiu de 561 para 3 linhas, todas da semana de 21/12: `pagamento_no_futuro` nas duas fontes e
    `pagamento_duplicado`, com 2% (acima de 1%);
  - `paineis.py checar`: 0 erros.
  - **Não verificado:** as métricas do DQX e o painel com as versões 2; esperam um deploy e uma execução do job.
- **Docs atualizadas:** DECISOES (D-010 e plano), TAREFAS (T4.9), README do piloto, AGENTS (Fonte × gerado), 09 e
  inventário.

### Piloto C08: fonte dqx da v_falhas_regras conferida (T4.8)
- **O que mudou:** deploy do bundle do piloto (15 arquivos enviados, recursos sem mudança) e uma execução do job do
  medalhão, cuja tarefa dqx passou a gravar `dq.dqx_falhas_dia`.
- **Por quê:** fechar o que a T4.8 deixou sem verificar (a fonte `dqx` da visão), com o sim do dono.
- **Onde:** job `piloto_credito_medalhao` no workspace; `{catalogo_piloto}.dq.dqx_falhas_dia`; `CONFERENCIA_E3.md`.
- **Conferência:** job SUCCESS em 6,2 min; `conferir` sem consulta com erro e nenhuma linha `false`; fonte `dqx` na
  visão = métricas da última execução nas 15 regras (15 de 15 iguais); barreira = quarentena nas 4 bases; a
  `v_triagem_pendente` passou de 141 para 561 linhas (as duas fontes, erros e avisos).
- **Docs atualizadas:** TAREFAS (T4.8), 09.

### Piloto C08: catálogo de regras no workspace (T4.8), com o gerador do framework parametrizado
- **O que mudou:**
  - `regras/catalogo/gerar_catalogo.py`: `ddl(cat, destino)` aceita outro schema, outros textos e outro corpo de
    `v_falhas_regras`; `multibase()` junta os catálogos de várias bases, e cada regra leva a base e a coluna de data
    dela. Sem destino, sai o pos_venda como antes;
  - `dominios/piloto_credito/gerar_medalhao.py`: `sql_regras()` gera `src/regras/catalogo_regras.sql` (fora do job,
    como no pos_venda), aplicado com `aplicar regras`. A `v_falhas_regras` do piloto tem a coluna `base` e duas
    fontes: `barreira` (`dq.quarentena`, todas as regras que a linha reprovou) e `dqx` (nova `dq.dqx_falhas_dia`);
  - a tarefa dqx do job passa a gravar `dq.dqx_falhas_dia` (execução, base, dia do dado, regra, avaliadas e
    reprovadas, com zero), para a versão da regra ser decidida pela data do dado (P41);
  - 6 conferências novas da T4.8 no `conferir` do piloto e 3 casos novos no `testar`.
- **Por quê:** a T4.8 pede o catálogo, a triagem e as visões da retroalimentação no workspace do piloto; o gerador
  tinha os nomes do pos_venda fixos (achado da T2.3, em DECISOES).
- **Onde:** `regras/catalogo/gerar_catalogo.py`, `dominios/piloto_credito/gerar_medalhao.py` e os gerados
  (`src/regras/catalogo_regras.sql`, `src/dqx/aplicar_dqx.py`); no workspace, o schema `{catalogo_piloto}.regras`
  (`catalogo_regras`, `triagem_regras`, `versao_vigente`, `v_falhas_regras`, `v_triagem_pendente`,
  `v_mudancas_regras`, `v_retroalimentacao`) e `{catalogo_piloto}.dq.dqx_falhas_dia` (vazia até a próxima execução).
- **Conferência:**
  - pos_venda: `gerar_catalogo.py gerar` deu `catalogo_regras.sql` idêntico ao anterior (`cmp`); `validar` e
    `testar` passam;
  - piloto: `testar` 22/22; `aplicar regras` com 12 de 12 comandos SUCCEEDED;
  - `conferir` (CONFERENCIA_E3 § T4.8): 15 versões aprovadas nas 4 bases; 0 dia × regra sem versão; 0 motivo da
    quarentena fora do catálogo; falhas da barreira na visão = quarentena (19, 142, 2.702 e 100) e linhas avaliadas
    = origem nas 4 bases; `versao_vigente('cpf_nulo', hoje)` = 1; 141 semanas × regra a triar.
  - **Não verificado:** a fonte `dqx` da visão (espera um deploy do bundle e uma execução do job).
- **Docs atualizadas:** TAREFAS (T4.8), DECISOES (achado da T2.3 resolvido), cabeçalho dos 4 catálogos do piloto,
  `regras/catalogo/README.md`, README do piloto, AGENTS (Fonte × gerado), 09 e inventário.

### Piloto C08: painel de qualidade por regra no workspace (T4A.4), conferido e publicado
- **O que mudou:**
  - `dominios/piloto_credito/gerar_painel.py` gera o painel "Piloto C08 · Qualidade por regra" e o recurso do
    bundle, sobre `dq.dq_metricas_regras` e `dq.quarentena`;
  - no topo, 4 números: % das checagens que atendem, % das linhas sem erro, regras com reprovação e linhas na
    quarentena;
  - % que não atende por regra (cor pelo tipo), mapa de calor por base e dimensão, tabela por regra com o defeito
    plantado do gabarito, e a evolução diária por dimensão;
  - filtros de base e de tipo;
  - os helpers e a conferência de estrutura vêm do gerador do painel do pos_venda, e as cores, de `marca.json`
    (ainda não é a marca da empresa).
- **Por quê:** D-008, a pedido do dono.
- **Conferência:**
  - `paineis.py checar` deu 0 erros e 0 avisos, com a dica D01 (sem Genie, que é a T6.1);
  - `conferir --executar-widgets` deu 0 erros;
  - os 4 números do topo foram recalculados à parte: 99,80%, 99,66%, 13 de 15 e 2.963;
  - `bundle validate` passou.
- **Deploy, com o sim do dono:**
  - o painel está publicado, e o `paineis.py api` deu 0 erros e 0 avisos, só com a dica D01;
  - antes, a publicação acusou 3 P04 e 1 P07 (L136). O P04 era do verificador, que agora aceita o catálogo deixado
    para o `--var`, com um caso de teste novo (`paineis.py testar` 56/56). O P07 era do painel: o texto do título
    agora segue o formato que o Lakeview grava.
- **Não verificado:** a leitura visual do painel no navegador.

### Piloto C08: DQX como código no fim do job (E4A), com o percentual que atende cada regra
- **O que mudou:** com o sim do dono para a E4A:
  - o gerador do piloto traduz os 4 catálogos de regras para checagens do DQX 0.17.2. As 2 regras de relação viram
    `foreign_key` (com apelido na tabela de referência), e as expressões ganham `coalesce(..., false)`, para o nulo
    reprovar como na barreira;
  - a tarefa `dqx` roda no fim do job e grava `dq.dqx_quarentena_<base>` e `dq.dq_metricas_regras` (uma linha por
    execução, base e regra, com dimensão, linhas avaliadas, reprovadas e taxa);
  - o notebook é uma cópia adaptada de `dqx_codigo/aplicar_dqx.py`: avalia as 4 bases, recebe os nomes reais pelos
    parâmetros, guarda a base pelo apelido e não grava a tabela de válidos, porque a silver já é o dado apto.
- **Por quê:** é a trilha A escolhida no G2 (D-002), e as métricas são a base do painel por regra (T4A.4, D-008).
- **Onde:** `dominios/piloto_credito/` (gerador, `src/dqx/`, job) e `specs/piloto_credito/` (TAREFAS e
  CONFERENCIA_E3 § E4A).
- **Conferência:**
  - o run do job inteiro deu SUCCESS, em cerca de 6 min;
  - as linhas com erro do DQX são iguais à quarentena da barreira nas 4 bases (19, 142, 2.702 e 100) e em cada uma
    das 9 regras de erro;
  - as 15 regras estão nas métricas, inclusive as 2 com zero;
  - o % que atende vai de 99,39% (`cliente_duplicado`) a 100% (as 2 regras com zero);
  - `testar` deu 19 de 19.
- **Não verificado:**
  - a T4A.1 (`DQProfiler`), porque as candidatas vieram da descoberta guiada;
  - o painel por regra (T4A.4), que é a próxima tarefa.

### Piloto C08: medalhão no workspace (E3), com barreira, quarentena, estrela do desenho 3 e chaves
- **O que mudou:** com o sim do dono para a E3 (G5):
  - código novo em `dominios/piloto_credito/`, com o gerador `gerar_medalhao.py`, que lê os catálogos de regras do
    piloto e gera o SQL das camadas, só com apelidos (R10);
  - a barreira tira da silver as linhas que reprovam alguma regra de erro e grava cada uma em `dq.quarentena`, com
    todas as regras que ela reprovou;
  - os avisos de unicidade viram a deduplicação da silver;
  - a gold é a estrela do desenho 3, com `dim_cliente` em SCD2, o membro -1 e 5 PKs com RELY e 7 FKs sem RELY.
- **Por quê:** é a etapa E3 do spec (critérios do SPEC § 6). O gerador é próprio porque a `carga_diaria/` supõe uma
  base de eventos gerados (D-009).
- **Onde:**
  - `dominios/piloto_credito/` (gerador, README, `src/sql/` e `src/rodar_sql.py`);
  - `specs/piloto_credito/` (TAREFAS, DECISOES D-009, CONFERENCIA_E3 e `e3_layout/`);
  - o quadro de "Fonte × gerado" do AGENTS.md.
- **Conferência** (`gerar_medalhao.py conferir`, 0 consultas com erro):
  - nas 4 bases, origem = silver + quarentena + duplicatas, e as duplicatas descartadas são as esperadas;
  - a quarentena por regra é igual à prova da T2.3;
  - o fato de posição bate com a silver em linhas e saldo nas 31 fotos;
  - o fato de pagamento bate com a silver em 199.901 linhas e no valor;
  - as 5 chaves são únicas e sem nulo;
  - rodar de novo as dimensões e as chaves não mudou nada;
  - `analisar_origens.py` deu só BROADCAST, informativo, nas 3 dimensões;
  - `testar` deu 12 de 12.
- **Job (T3.6), depois do G10:**
  - o dono aceitou o perfil `piloto-credito` em `governanca/tags_obrigatorias.yml` (D-006);
  - o bundle `dominios/piloto_credito/` foi validado e implantado sem agenda, e os nomes reais só passaram por
    `--var`;
  - o run deu SUCCESS em 4,5 min, e a conferência repetiu os mesmos números;
  - `tags_obrigatorias.py checar` não deu falha.

### Piloto C08: painel de qualidade por regra e apresentação final no plano (D-008)
- **O que mudou:** a pedido do dono, o plano do piloto ganhou:
  - na T4A.4, o que o painel mede: % de linhas que atendem e que não atendem cada regra, por base, dimensão e dia,
    sobre `dq_metricas_regras`;
  - a T6.4, apresentação no fechamento, com os números lidos do painel e das conferências (P48).
- **Por quê:** o SPEC pede o painel da trilha A sem dizer o que medir e não tem tarefa de apresentação. O achado ficou
  em DECISOES, e levar as duas para o modelo de TAREFAS fica para o fechamento.
- **Onde:** `specs/piloto_credito/TAREFAS.md` e `DECISOES.md` (D-008 e achado).
- **Conferência:** só plano, sem objeto no workspace; `docs/validar_docs.py` sem falha.

### Piloto C08: catálogo das 15 regras provado nos dados (T2.3) e o D6 que faltava no gabarito
- **O que mudou:**
  - as 15 regras aprovadas no G4 viraram um catálogo por base, em `specs/piloto_credito/regras/`, no formato P41;
  - cada expressão rodou nos dados, só com leitura, e reprova o que o gabarito plantou (tabela em `MAPEAMENTO.md`);
  - a prova corrigiu duas regras: `try_to_date` no lugar de `to_date`, e o nulo deixou de contar como contrato
    inexistente;
  - a regra candidata `pagamento_no_futuro` achou 100 pagamentos no futuro. O gerador sempre plantou esse defeito,
    mas ele faltava no gabarito, e entrou como D6, com nota. A descoberta fica em 16 de 17 contra o gabarito
    completo; os textos que diziam "16 de 16" foram corrigidos.
- **Achado do framework:** `gerar_catalogo.py` supõe uma tabela só e tem os nomes do pos_venda fixos no código.
  Parametrizar fica para a E3 (DECISOES).
- **Onde:** `specs/piloto_credito/` (regras, MAPEAMENTO, DECISOES, TAREFAS, CONFERENCIA_T12);
  `base_ficticia.py` (D6); L135, P39 e o quadro do testado × pendente.
- **Conferência:** `validar_catalogo()` válido nos 4; contagens nos dados = gabarito; `base_ficticia.py testar`
  9 de 9.
- **Docs atualizadas:** lições (L135) · framework (P39) · testado × pendente.

### Piloto C08: destino (G1), ficha da base, respostas do dono (G3), mapeamento e regras (G4)
- **O que mudou:**
  - D-001: o destino é o catálogo do piloto, com schemas novos (`silver`, `gold` e `dq`); a origem só é lida;
  - T1.1 e T1.2b: a ficha ganhou ambiente, permissões (dono do catálogo e do schema), colunas e o perfil
    complementar. São 30 fotos de cerca de 20 mil linhas, os domínios e as faixas. Um achado fora do gabarito: o estorno
    vem como valor de `forma_pagamento`;
  - G3: o dono aceitou as respostas sugeridas às 17 perguntas da descoberta, mais as relações com órfãos (membro não
    identificado, L87), o estorno como tipo do movimento, o perfil D + C + E e o motor da análise (D-005: script e LLM
    do agente);
  - T2.1 e T2.2: o mapeamento de cada conceito do pos_venda para esta base, o de-para de domínios e o D-003: a
    posição é foto (Auto CDC a partir de snapshot), os cadastros chegam em carga completa e os pagamentos como eventos;
  - 15 regras de erro e aviso em `MAPEAMENTO.md` (13 das respostas do G3 e 2 novas), aprovadas pelo dono no G4.
- **Por quê:** C08, o spec numa base nova, etapa a etapa, com os gates do dono.
- **Onde:** `specs/piloto_credito/` (FICHA, MAPEAMENTO, DECISOES e TAREFAS).
- **Conferência:** as consultas da T1.2b, só agregados; `apelidos.py verificar` sem achado; a validação da
  documentação.
- **Docs atualizadas:** nenhuma fora do piloto.

### Piloto C08: trilha A do DQX (G2) e descoberta guiada (T1.2) contra o gabarito, de 10 para 16 de 16
- **O que mudou:**
  - G2: o dono escolheu a trilha A do DQX, como código (D-002);
  - T1.2: `descobrir_base.py` rodou nas 4 bases fictícias. A primeira rodada achou 10 dos 16 defeitos plantados e
    fez 2 ruídos. Viraram 7 regras novas, cada uma com teste:
    - renda e salário são dinheiro;
    - a data guardada em texto é contada por formato;
    - contagem e prazo negativos são incoerência;
    - a data futura por natureza (vencimento) não é incoerência;
    - a identidade contida numa melhor sai;
    - a moeda com mais de um valor e o identificador nulo viram pergunta;
    - a quase-chave do destino, com até 5% de duplicata, liga as bases.

    A segunda rodada achou 16 de 16, sem os ruídos.
- **Por quê:** o C08 é a prova do spec numa base que o framework não conhece. O gabarito só foi aberto depois da
  primeira rodada (L135).
- **Onde:** `governanca/descobrir_base.py`; `specs/piloto_credito/` (DESCOBERTA, descoberta.json, CONFERENCIA_T12,
  ORIGENS com as relações, DECISOES com o D-002, TAREFAS); L135; P39; quadro do testado × pendente.
- **Conferência:**
  - `descobrir_base.py testar`: 47 de 47 (eram 41);
  - `CONFERENCIA_T12.md`, defeito a defeito: 10 de 16 na primeira rodada, 16 de 16 na segunda;
  - nenhuma coluna pessoal com domínio ou faixa;
  - `apelidos.py verificar` sem achado.
- **Docs atualizadas:** lições (L135) · framework (P39) · testado × pendente (P39 e E1).

### Piloto C08: G0 aprovado (desenho 3) e etapa E0 só com leitura
- **O que mudou:**
  - G0: o dono aprovou as 4 bases fictícias e o desenho 3. São dois fatos, a posição diária (`origem_c`) e os
    pagamentos (`origem_d`), com clientes (`origem_a`) e contratos (`origem_b`) conformados (D-000, matriz em
    `ORIGENS.md`). O grão e a chave ficam para a descoberta (T1.2), sem ler o gabarito;
  - T0.0b: a linhagem não acha nenhum ativo a jusante nem espaço Genie, então o D-007 não se aplica e o modelo nasce do
    zero;
  - T0.2: o detector diz que o nível N2 cabe inteiro neste workspace;
  - T0.5: 4 tabelas pequenas (0,5 a 2,7 MB), nenhuma recomendação de layout;
  - T0.6: não se aplica (nenhuma tabela com mais de 32 colunas).
- **Achados do piloto** (em `DECISOES.md`):
  - o catálogo no mapa local como "outro nome" de uma base fazia o CENARIO dizer que o destino era a `origem_a`;
  - a análise física escreve o nome curto (`schema.tabela`), que o mapa só com o nome completo não troca.

  Os dois foram resolvidos no mapa local (apelido próprio para o catálogo e o schema, e o nome curto em `outros_nomes`).
  Fica como regra para o próximo agente.
- **Por quê:** C08, o spec numa base que não é o pos_venda.
- **Onde:** `specs/piloto_credito/` (ORIGENS, DECISOES, TAREFAS, FICHA, MAPEAMENTO, LINHAGEM, CENARIO e
  ANALISE_ORIGENS, só com apelidos); backlog (C08).
- **Conferência:** `apelidos.py verificar` sem achado, e nenhum nome real na pasta; `current-user me` com o perfil
  válido.
- **Docs atualizadas:** nenhuma lição nova ainda (os achados ficam no piloto até o fim do C08).

### Genie: o saldo de hoje voltou a responder pela metric view (N48, L134)
- **O que mudou:** o COMMENT da função `pos_venda.ontologia.curva_abc_corretores` passou a dizer para que ela serve
  (ranking, participação ou classe A/B/C por corretor) e para que não serve (saldo total ou por outra dimensão, que
  vêm de `mv_carteira_em_aberto`). Só a função foi recriada; os espaços Genie não mudaram.
- **Por quê:** na avaliação da rotina de domingo, o gabarito caiu de 30/30 (04/12) para 28/30. Nos 2 espaços,
  "Qual o saldo em aberto hoje?" chamou a função da curva ABC e devolveu 2.525 corretores em vez de 1 saldo. Falhou
  nas 6 tentativas, então era regressão (critério da L132). Os espaços e a função não tinham mudado desde 04/12.
- **Onde:** `governanca/gerar_ontologia_sql.py` (`FUNCAO_ABC`), com `ontologia.sql` e `ontologia_sql.json` gerados de
  novo; no workspace, só o comando da função, aplicado por `governanca/aplicar_sql.py`.
- **Conferência:**
  - "Qual o saldo em aberto hoje?": 4 de 4 nas repetições (2 por espaço), pela metric view;
  - "Quantos corretores fazem 80% do saldo em aberto hoje?" continua chamando a função nos 2 espaços;
  - `genie.py avaliar`: 29/30. A reprovação, "saldo em cobrança externa por produto hoje" no diretor, veio sem a
    linha de produto nulo (a Genie filtrou `Produto IS NOT NULL`) e acertou nas 2 repetições: variação;
  - `governanca/genie/avaliacao.json` guarda a rodada de 29/30.
- **Docs atualizadas:** lições (L134) · framework (P29: 134 lições) · testado × falta testar (Genie).

### Rotina de domingo do loop noturno: modelo de dados com a base tuning e ordem fixa (DOM-2026-12-06, N46, N47)
- **O que mudou:**
  - **N46:** o schema `pos_venda.tuning` (P47) estava fora de qualquer base do modelo de dados, e o `gerar` avisava
    "tabelas fora de qualquer base". Ele virou a base `tuning` (apoio), com as chaves lógicas `(coleta, base, tabela)`
    em `tabelas`, `(coleta, base, tabela, coluna)` em `colunas` e `(coleta, base, tabela, regra)` em `recomendacoes`.
    A coleta entra na chave porque a publicação troca as linhas da mesma coleta e base (`REPLACE WHERE`).
  - **N47:** a consulta das FKs ao `information_schema` não tem `ORDER BY`, e os relacionamentos saíam em outra ordem
    a cada geração (o diagrama da gold e do legado mudava sem mudar nada). O `montar` ordena as FKs antes de agrupar.
  - Os documentos gerados também trouxeram o que o Unity Catalog ganhou desde a última geração:
    `conformidade.contrato_conferencia`, `finops.mv_finops_uso` e a linhagem das visões de janela do `dq`.
- **Por quê:** rotina de domingo do roteiro noturno (`modelo_dados.py gerar` e `conferir`).
- **Onde:** `governanca/modelo_dados.py` (`BASES`, `CHAVES` e `montar`); `docs/modelo_dados/` (novo `tuning.md`) e
  `governanca/modelo_dados.json` gerados de novo; no workspace, `pos_venda.conformidade.chaves_declaradas`
  (`modelo_dados.py aplicar`).
- **Conferência:**
  - `modelo_dados.py conferir`: 166 entidades em 14 bases, todas numa base, 30 FKs, chaves únicas nos dados
    (inclusive as 3 do `tuning`), nenhuma falha;
  - `gerar` duas vezes seguidas: `docs/modelo_dados/` e `modelo_dados.json` idênticos;
  - `aplicar`: 134 chaves publicadas, 124 testadas por dia (antes 130 e 120).
- **Docs atualizadas:** modelo de dados (gerado) · Situação (números do modelo) · nenhuma lição nova.

### Rotina de domingo: sustentação conferida
- **O que mudou:** nada no código. `sustentacao/gerar_sustentacao.py conferir` rodou na rotina de domingo e gravou
  de novo `sustentacao/conferencia.json`.
- **Conferência:** `conferência: ok`, com todas as colunas e visões descritas e o alerta respondendo (0 ocorrências
  agora, 21 com a janela de 30 dias). Levou 12 min, pela lentidão da rede com o workspace.
- **Docs atualizadas:** nenhuma.

## 05/12/2026

### Reavaliação independente das correções N37 a N43

- **O que mudou:** a [rodada de 05/12](../analise_independente/rodada_2026-12-05/README.md) verifica os oito casos da revisão anterior no commit `eb0d649`. N37 a N43 resolvem os contraexemplos originais. A baixa retroativa continua reproduzível e registrada em C26.
- **Por quê:** conferir de forma independente o gabarito dos dois espaços Genie e o comportamento das correções quando variam datas, precisão numérica, cobertura dos agendamentos e simultaneidade de publicação.
- **Onde:** relatório, três ensaios e saídas na pasta da rodada.
- **Conferência:** os três ensaios passaram. As 30 respostas gravadas coincidiram com o esperado nas colunas correspondentes. Entre os casos novos, o avaliador aceitou uma taxa de 1,49% para 0,8177% esperado e duas exportações simultâneas produziram um lote misto aprovado. A API de Jobs confirmou a agenda da carga antes das 05:00. [Registro](../analise_independente/rodada_2026-12-05/VERIFICACAO.txt)
- **Docs atualizadas:** índice da análise independente, Situação, inventário e CHANGELOG.

### Base bruta fictícia de crédito para o piloto C08
- **O que mudou:** a pedido do dono, uma base nova com dados financeiros inventados, para rodar o spec
  `/aplicar-base-bruta` numa base que não é o pos_venda. São 4 tabelas de um "sistema de origem" de carteira de
  crédito, sem descrição, sem tag e sem chave declarada:
  - `origem_a`, cadastro de clientes (30.092 linhas);
  - `origem_b`, contratos (50.000);
  - `origem_c`, posição diária das parcelas em aberto, 30 dias (601.228);
  - `origem_d`, pagamentos (200.196).

  São 16 defeitos plantados, com gabarito: duplicatas (A1, C1, D3), CPF nulo, nascimento no futuro, órfãos (B1, C3),
  valor negativo, moeda USD, contrato nulo, saldo que não fecha com principal + juros + multa, atraso negativo, data
  em texto com dois formatos e valor em DOUBLE.
- **Por quê:** o C08 pede uma base real e nova. Os dados são inventados (hash determinístico sobre `range()`), e o
  gabarito permite medir o que o framework acha sozinho.
- **Onde:** `specs/aplicar-base-bruta/base_ficticia.py` (`gerar`, `conferir`, `gabarito`, `testar`); um catálogo novo
  no workspace. O nome real fica só no mapa local `specs/.local/origens.yml` (R10), e os documentos usam os apelidos.
- **Conferência:** `base_ficticia.py testar` 9 de 9; `gerar` com as 5 etapas em SUCCEEDED; `conferir` com os 16
  defeitos dentro do dobro da proporção plantada; `apelidos.py verificar` sem achado.
- **Docs atualizadas:** backlog (C08: a base existe, falta o G0) · nenhuma lição nova.

### Descoberta guiada na bronze (N27): rodou, bateu com o modelo e corrigiu 4 defeitos
- **O que mudou:** `governanca/descobrir_base.py` rodou em `pos_venda.bronze.pagamentos_pendentes_eventos` e
  `pos_venda.fonte.apolices`. A rodada real achou 4 defeitos, cada um corrigido com teste:
  - a coluna com um nulo só deixava de ser candidata à chave. Na bronze, `pendencia_id` tem 290 nulos (incidente de
    propósito), e a chave de verdade nem era testada. Agora entra com até 1% de nulos (`NULOS_CHAVE`), e os nulos
    viram pergunta ao dono;
  - `approx_count_distinct` contou 245.906 de 260.482 em `numero_apolice`, abaixo do corte de 95%, e a coluna única
    saiu do teste. O corte desconta o erro da contagem aproximada (`ERRO_APROX`);
  - o limite de 12 combinações parava nos pares. Sem nada único, a quase-chave ganha mais uma coluna (`refinar`),
    com o tipo do evento primeiro;
  - coluna de data pessoal (nascimento) saía com mínimo e máximo. Agora sai sem faixa, como as outras pessoais;
  - de quebra, um consumidor da linhagem sem tabela nem entidade quebrava o relatório; fica fora.
- **Por quê:** item N27 do backlog, a prova da T1.2 do spec (P39) antes do piloto C08.
- **Onde:** `governanca/descobrir_base.py`; `specs/ensaio_pos_venda_bronze/DESCOBERTA.md` e `descoberta.json` (novos,
  gerados); P39 no framework; quadro do testado × pendente; backlog (N27 feito).
- **Conferência:**
  - `descobrir_base.py testar`: 41 de 41 (eram 34);
  - a saída bate com `docs/modelo_dados/bronze.md`: nenhuma combinação única na bronze. A do modelo
    (`pendencia_id`, `data_extracao`, `tipo_evento`) repete em 10.681 linhas; o par sem o tipo, em 10.567. A
    diferença são linhas com `tipo_evento` nulo, porque `count(DISTINCT)` ignora a linha com nulo: o tipo não desempata
    nada, e as repetidas são duplicatas;
  - `valor_total_pendente = parcela + multa + juros` em 99,95% (849 fora), e o total como saldo;
  - no cadastro, a chave `numero_apolice` (0 repetidas); a relação N:1 pela apólice, com 45 valores órfãos (0,03%) [SQL];
  - os selos [UC] (descrição e tags, nenhuma chave declarada) e [linhagem] (quem escreve e quem lê);
  - nenhuma coluna pessoal com domínio ou faixa no JSON. A varredura não achou token, e-mail nem caminho local.
- **Docs atualizadas:** framework (P39) · testado × pendente (P39 e E1) · nenhuma lição nova (os defeitos são da
  ferramenta, com teste).

### Alerta de queries lentas corrigido pela API (C28)
- **O que mudou** (a pedido do dono, que responde pelo bundle `observabilidade-framework`): a consulta do alerta
  "[Observabilidade] Alerta - Queries Lentas (> 5 min)" (`250698304652420`) trocou `duration_ms` por
  `total_duration_ms` e `status` por `execution_status`. Agenda (a cada 6 horas), janela, limite (`> 0`) e destino
  ficaram iguais. A definição anterior foi guardada fora do repositório (tem o e-mail do destino), para voltar se
  preciso.
- **Por quê:** o alerta estava em erro: as 2 colunas não existem em `system.query.history`, então ele nunca avisava.
- **Onde:** o alerta no workspace (só pela API, `PATCH` com `update_mask=query_text`); AGENTS.md (a terceira exceção
  ao "só leitura" do bundle); backlog (C28).
- **Conferência:** a consulta nova rodou no warehouse antes da troca (0 queries lentas nas últimas 6 horas; os
  valores de `execution_status` em 1 dia são `FINISHED` e `FAILED`); lida de volta depois do `PATCH`, com a agenda
  `0 20 0,6,12,18 * * ?` ligada. Na avaliação das 18:20 (lida às 18:44), o estado passou de ERROR para **OK**, sem
  disparo (nenhuma query lenta na janela). Um `bundle deploy` do bundle de observabilidade desfaz a correção (L121).
- **Docs atualizadas:** AGENTS.md (decisões já tomadas)

### C26 decidido: o evento fora de ordem fica no runbook (opção A)
- **O que mudou:** o dono escolheu a opção A da C26. A presença da parcela depois de um evento fora de ordem não ganha
  conferência automática; a proteção é o passo do runbook (`docs/07_SUSTENTACAO.md`, "Presença fora do intervalo"),
  que repõe do dia afetado até o último dia carregado. As opções B (o notebook 30 estende o intervalo sozinho) e C
  (conferência de presença fato × silver que falha a tarefa) não entram.
- **Por quê:** a carga diária, com uma extração por dia, não produz o caso, porque a silver é sequenciada por
  `data_extracao`; ele só aparece num reprocessamento manual de um dia antigo, que já passa pelo runbook. B e C gastam
  cota em toda carga.
- **Onde:** runbook (07), framework (P05), quadro (P05 e item 4), Situação (`docs/README.md`), backlog (C26 feito).
- **Conferência:** o passo do runbook existe desde 04/12; nada muda no código nem no workspace.
- **Docs atualizadas:** sustentação (runbook) · framework (P05) · quadro · situação

### Deploy da carga diária e da sustentação, que estavam atrás do código
- **O que mudou** (com o sim do dono): `bundle deploy -t dev` em `carga_diaria/` e `sustentacao/`. Os 2 subiram os
  arquivos do commit `52c9625` (23 e 8 arquivos); os recursos (jobs, painel e alerta) já estavam iguais e ficaram
  como estavam. Entre os arquivos está o notebook 40 com a religação do Lakebase do Studio (L130).
- **Por quê:** a conferência dos bundles de 05/12 mostrou os 2 atrás do código; sem o deploy, a tarefa da L130 nunca
  rodaria num job real (P11).
- **Onde:** os bundles `pos_venda_carga_diaria` e `pos_venda_sustentacao` no workspace.
- **Conferência:**
  - `metadata.json` dos 2 bundles → commit `52c9625`, igual ao `main`;
  - carga diária: agenda `0 0 5 * * ?` ligada; a tarefa `ligar_dqx_studio` com `lakebase_endpoint` e `trilha_dqx=B`;
  - alerta da sustentação: `0 20 6 * * ?` ligado, estado OK;
  - `paineis.py api`: a primeira leitura, logo depois do deploy, deu erro em todos os painéis; a segunda, minutos
    depois, deu 0 erros nos 5. A primeira pegou a publicação no meio.
- **Docs atualizadas:** nenhuma além desta entrada; a prova da P11 fica para a carga de 06/12 às 05:00.

### Rodada do plano de ação: scanner da Genie, deriva dos bundles, alerta de queries lentas e C26
- **O que mudou** (a pedido do dono, "faça tudo em um loop"):
  - backlog: 3 itens novos para gaps que não tinham registro: N45 (scanner da Genie), C28 (alerta de queries lentas)
    e D05 (teste do C01 com uma pessoa no grupo);
  - scanner da Genie de novo (commit `88e6746`, só leitura): 8/12 nos 2 espaços, com os avisos caindo de 3 para 1
    (itens 4 e 7 limpos; o 8 ainda sugere medidas). N45 feito; P26 e TRIAGEM atualizados;
  - deriva dos bundles (passo 3 do roteiro de versão), pelo `metadata.json` de cada bundle no workspace: conformidade,
    DQX como código, medalhão e tuning iguais ao código; o painel de qualidade e os painéis financeiros têm mudança
    depois do deploy, mas o `paineis.py api` não acha deriva (foram publicados pelos scripts); **a carga diária**
    (tarefa `ligar_dqx_studio` religando o Lakebase, L130, commit `5431337`) e **a sustentação** (painel e
    `databricks.yml`) estão atrás do código. O deploy das duas foi negado pelo controle de permissões desta sessão e
    fica com o dono;
  - alerta "[Observabilidade] Queries Lentas (> 5 min)": está em ERROR porque a consulta usa `duration_ms` e
    `status`, que não existem em `system.query.history` (as colunas são `total_duration_ms` e `execution_status`).
    O bundle é só leitura; a decisão ficou no C28.
  - análise física das camadas (N26, só leitura, com cota): 27 tabelas e 21 recomendações em
    `governanca/analise_origens/`. Triagem (L41): os 15 BROADCAST são dimensões de até 8 MB, que o otimizador já
    difunde sozinho (sem ação); os 2 ARQUIVOS são tabelas da silver de até 143 MB em 5 e 8 arquivos (sem ação nesta
    escala); os 4 SKIPPING apontam `corretor_id` e `cliente_id` depois da 32ª coluna nas tabelas da silver. Elas só
    mudam pelo gerador, e só se o `tuning uso` mostrar essas colunas em filtro ou junção (P47). N26 feito;
  - `tuning publicar --ensaio` com o `REPLACE WHERE` (N43) sobre a coleta de 04/12: continuam 3 tabelas, 240 colunas
    e 3 recomendações, sem duplicar. Fecha a prova da P47 no Delta.
- **Por quê:** fechar os gaps da v1.2 e os próximos passos já analisados sem esperar a noite.
- **Onde:** `noturno/itens.json`, `governanca/genie/scanner/` (relatórios `*_0512`), `governanca/analise_origens/`,
  `pos_venda.tuning`, framework (P26, P39 e P47), quadro (P26, P39, P47 e E0).
- **Conferência:** o scanner só faz GET (o `patch_space` só é usado pelo `optimize.py`, que não rodou); o `metadata.json`
  de 8 bundles lido pela API; a definição do alerta e as colunas de `system.query.history` lidas pela API.
- **Docs atualizadas:** framework (P26, P39 e P47) · quadro · triagem do scanner · backlog

### C01 aplicado: acesso à Genie pelo grupo, com repasse no Unity Catalog
- **O que mudou** (com o sim do dono): o grupo da conta não pôde ser criado. A tela de grupos deste Free Edition só
  mostra grupos de origem Sistema e Workspace, e o grupo criado pelo dono não apareceu (L133). Seguindo a boa prática
  pedida pelo dono (acesso por grupo, e a pessoa só entra no grupo), o acesso ficou no grupo do workspace
  `genie_pos_venda_leitores`: ele recebeu `CAN_USE` no warehouse e `CAN_RUN` nos 2 espaços. No Unity Catalog, que
  não aceita esse grupo, `acesso_genie.py aplicar` lê os membros do grupo e repassa a cada um as 15 permissões, e o
  `conferir` aponta quem tem permissão nas fontes sem estar no grupo. O nome `pos_venda_genie_leitores` saiu.
- **Por quê:** o grupo continua sendo a única fonte de quem tem acesso; o repasse é a ponte enquanto não houver grupo
  da conta, e sai quando houver.
- **Onde:** `governanca/acesso_genie.py`, o grupo e as permissões do warehouse e dos 2 espaços no workspace, AGENTS.md,
  lições (L133), framework (P15), quadro, manual do cliente.
- **Conferência:** `testar` 12/12; `aplicar` → warehouse `CAN_USE` e espaços `CAN_RUN`, lidos de volta por
  `permissions get` (o grupo `admins` manteve `CAN_MANAGE` e `users`, `CAN_USE` no warehouse); `conferir` → fontes
  sem dado pessoal, 0 membros e 0 principais com permissão nas fontes fora do grupo. O workspace só tem 1 usuário (o
  dono), então o repasse no Unity Catalog ainda não rodou para ninguém.
- **Docs atualizadas:** lições (L133) · framework (P15) · quadro · manual do cliente · AGENTS.md

### C01 decidido: permissões, sem máscara, para abrir a Genie (plano pronto; o aplicar espera o grupo da conta)
- **O que mudou:** o dono escolheu o caminho A do C01: quem passar a usar a Genie entra no grupo
  `pos_venda_genie_leitores` e recebe só o que os 2 espaços leem (`USE CATALOG`, `USE SCHEMA` nos 3 schemas das
  fontes, `SELECT` nas 6 fontes, `EXECUTE` nas 5 funções, `CAN_USE` no warehouse e `CAN_RUN` nos espaços), sem
  máscara. O script novo `governanca/acesso_genie.py` lê as fontes dos espaços gerados por `genie.py`, confere as
  tags pela API e só aplica se nenhuma fonte tiver dado pessoal. Tudo pela API, sem warehouse.
- **Por quê:** as fontes da Genie já não têm dado pessoal (a ontologia liga por `cliente_sk`); a proteção pelo caminho
  de acesso basta para o primeiro uso real (P21, P33) e não muda a validação de qualidade, que precisa dos valores
  reais (P15). A máscara volta à mesa se houver acesso amplo à gold.
- **Onde:** `governanca/acesso_genie.py` e `acesso_genie.json`, `.github/workflows/ci.yml` (o `testar`), AGENTS.md
  (decisão e fonte × gerado), framework (P15), quadro (P15 e item 4), manual do cliente, backlog (C01).
- **Conferência:** `acesso_genie.py testar` 9/9; `conferir` → 6 fontes, 118 colunas, nenhuma com `dado_pessoal`,
  `class.*` ou `contem_dado_pessoal`; controle positivo: `gold.dim_cliente.cliente_cpf` tem `dado_pessoal` e
  `class.br_cpf` pela mesma API.
- **Aplicar, com o sim do dono:** parou na primeira permissão do Unity Catalog ("Could not find principal"). O grupo
  criado pela API do workspace é local, e o Unity Catalog só aceita grupos da conta, que este perfil não alcança
  (L133). Nenhuma permissão foi dada. O grupo local `genie_pos_venda_leitores` ficou vazio, e o dono escolheu outro
  nome para o grupo da conta, `pos_venda_genie_leitores`, que ele cria pela tela de administração. O `aplicar` deixou
  de criar grupo e recusa enquanto o grupo não existir; a busca do grupo passou a listar todos e comparar o nome.
- **Docs atualizadas:** lições (L133) · framework (P15 e contagem) · quadro · manual do cliente · AGENTS.md

### Versão v1.2.0 fechada sem os segredos do CI (C06 fora, por decisão do dono)
- **O que mudou:** o dono decidiu não cadastrar `DATABRICKS_HOST` e `DATABRICKS_TOKEN` no GitHub e tirar da v1.2 o
  critério do job `bundles` do CI. O plano da v1.2 em `docs/VERSOES.md` virou a seção "v1.2.0 · 05/12/2026 · Genie
  pronta para pessoas", no modelo da v1.1.0, com os itens 1, 2, 3 e 7 feitos, o item 4 fora, os itens 5 e 6 com o
  dono e os opcionais 8 e 9 para depois.
- **Por quê:** escolha do dono (caminho C), para a v1.2 fechar em 05/12 sem depender dos segredos. Os bundles e os
  36 cenários BDD continuam conferidos na máquina local e no portão diário da carga; só não rodam no GitHub.
- **Onde:** `docs/VERSOES.md`, `docs/README.md` (Situação e versionamento), `docs/09_TESTADO_E_PENDENTE.md` (P02,
  P03 e P20) e o backlog (C06 continua `aguardando_dono`, com a nota).
- **Conferência:** `docs/validar_docs.py` numa cópia limpa, os testes sem rede do CI, `governanca/apelidos.py
  verificar`, `governanca/paineis.py api` e `governanca/tags_obrigatorias.py inventario` (ver o resultado na seção da
  versão). Tag e release só depois do CI verde no commit, com o sim do dono.
- **Docs atualizadas:** versões · situação · quadro testado × falta testar

### App de prontidão na v1.5.2: 95,5 → 84,3, queda toda de régua (C17, item 3 da v1.2)
- **O que mudou** (com o sim do dono): `TAG = "v1.5.2"` em `governanca/ontologia_readiness/implantar_app.py`; o app foi
  ligado, avaliado (`antes_v152`, histórico id 6), implantado na v1.5.2, avaliado de novo (`depois_v152`, id 7) e
  parado de novo, como estava. As 2 opções novas (`ASSESS_UC_PAGES` e `PROBE_GENIE_MCP`) ficaram desligadas, como na
  triagem.
- **Por quê:** item 3 da v1.2; o critério é nota igual ou maior, ou a queda explicada.
- **Onde:** o app `genie-ontology-readiness`, `implantar_app.py`, `avaliacao_antes_v152.json` e
  `avaliacao_depois_v152.json`, backlog (C17).
- **Conferência:** `avaliar.py comparar 6 7`:
  - Fundação UC 100, Metadados 95,2, Relacionamentos 100 e Adoção 95 iguais;
  - Domínios 92 → 0, fora da nota (`score_excluded`): a v1.5.1 não deduz domínios das tags e pede `MANAGE DISCOVER`
    para o service principal;
  - Métricas 88 → 63,2: a régua do #156 mede 7 metric views contra 62 tabelas gold (11,3%);
  - Genie 100 → 66: a régua do #158 usa o uso real em 30 dias (15 espaços no workspace, 2 ativos, 1 usuário);
  - geral 95,5 (Optimized) → 84,3 (Established). A implantação terminou `SUCCEEDED`, e o app respondeu `RUNNING`.
- **Não verificado:** Domínios pela Discover, que pede `MANAGE DISCOVER` na conta.
- **Docs atualizadas:** plano da v1.2 · framework (P25) · testado × pendente · situação


### O `checar` ignora worktrees locais em `.claude/worktrees/` (noturno, N44)
- **O que mudou:** `docs/validar_docs.py` (função `local`) e o laço de links do `noturno.py checar` pulam os arquivos
  em `.claude/worktrees/`, como já pulavam `.venv` e `node_modules`. Os outros arquivos de `.claude/` continuam
  validados.
- **Por quê:** as worktrees de outras sessões ficam no clone do Mac, fora do Git (`.git/info/exclude`). O validador
  lia o CHANGELOG antigo de uma delas ("131 lições") e o `checar` falhava sem nenhum problema no que vai para o Git.
- **Onde:** `docs/validar_docs.py`, `noturno/noturno.py` (função `checar`; as constantes do topo não mudaram).
- **Conferência:** `noturno.py checar` sem falha no clone do Mac com a worktree `elastic-cartwright-526f8b`
  presente; antes, 1 falha ("contagens afirmadas = contagens reais").
- **Docs atualizadas:** inventário

### Descrição nas 36 colunas de `pos_venda.tuning` (noturno, CF-DOC03)
- **O que mudou:**
  - `tuning/tuning.py` ganhou `DESCRICOES_UC`, a descrição de cada coluna de `tabelas`, `colunas` e `recomendacoes`,
    e `sql_descricoes()`, um `ALTER TABLE ... ALTER COLUMN ... COMMENT` por tabela;
  - o `publicar` passou a gravar as descrições depois das tags, e o comando novo `descrever` grava só as descrições,
    sem tocar nos dados (para tabelas publicadas antes);
  - teste novo no `testar`: toda coluna de `TABELAS_UC` tem descrição, e o `publicar` emite os 3 comandos.
- **Por quê:** a regra DOC03 (alta) da conformidade apontava 36 colunas sem descrição, todas do schema
  `pos_venda.tuning`, criado em 03/12 pelo `publicar` só com a descrição das tabelas.
- **Onde:** `tuning/tuning.py`; no workspace, as descrições das colunas de `pos_venda.tuning.tabelas`, `colunas` e
  `recomendacoes` (só metadados).
- **Conferência:** `tuning.py testar` 40/40; `tuning.py descrever` gravou as 36; `information_schema.columns` do
  schema `tuning`: 16, 12 e 8 colunas, 0 sem descrição.
- **Docs atualizadas:** tuning/README.md (comando `descrever`) · inventário

## 05/12/2026

### Conferência da manhã de 05/12: tudo ok, e o C19 fecha (item 7 da v1.2)
- **O que mudou:** nada no código; a primeira carga agendada com a coerência das versões dentro dela foi conferida, com
  o sim do dono. O C19 passou a `feito`.
- **Por quê:** é o item 7 da v1.2 e um critério para fechá-la.
- **Onde:** backlog (C19), `docs/VERSOES.md`, `docs/04_FRAMEWORK.md` (P05) e `docs/09_TESTADO_E_PENDENTE.md`.
- **Conferência:** `python3 carga_diaria/conferir_dia.py ler 2026-12-05` (run 1963054118883):
  - carga SUCCESS, início 05:00, 17 min, fotos de 05/12;
  - versões: 34.026.469 de 34.026.469 conferidas, 0 incoerentes antes, 0 corrigidas, 0 depois;
  - Studio: Lakebase já ligado, app de STOPPED para ACTIVE; 12 de 12 tabelas avaliadas depois das 06:30.
- **Docs atualizadas:** plano da v1.2 · framework (P05) · testado × pendente

## 04/12/2026

### Genie da v1.2 nos espaços: 30 de 30 com a orientação do acumulado ajustada (itens 1 e 2 da v1.2, L132)
- **O que mudou** (com o sim do dono, "ajustar e avaliar"):
  - **`USO["recuperado_acumulado_ano"]` em `governanca/genie.py`:** "Use só para a série mês a mês do recuperado com o
    acumulado do ano (YTD). Para o acumulado até um mês, devolva uma linha: filtre esse mês em Mês da baixa." Antes,
    a orientação dizia "por mês" sem o caso de uma linha só, e a Genie devolvia a série para "acumulado até novembro";
  - `gerar` mudou só essa orientação, no `diretor.json`; `criar` aplicou a v1.2 nos 2 espaços, conferidos iguais ao
    gerado; `avaliar` → **30 de 30**. Os espaços ficam com a v1.2, e `governanca/genie/avaliacao.json` é o gabarito
    dela.
- **Por quê:** era a regressão da segunda rodada; o critério da v1.2 pede 30/30.
- **Onde:** `governanca/genie.py`, `governanca/genie/diretor.json`, `governanca/genie/avaliacao.json`, os 2 espaços
  Genie e a evidência `governanca/genie/avaliacao_v12_0412c.log`.
- **Conferência:** `genie.py testar` passa; `get-space` igual ao gerado nos 2 espaços; `avaliar` 30/30;
  `reavaliar` 30/30. O "acumulado do ano até novembro" filtra `= DATE'2026-11-01'`, e as 2 que reprovaram na
  primeira rodada acertaram. A de faixas trouxe de novo a data da foto e passa por causa do comparador corrigido.
- **Não verificado:** uma segunda rodada de 30 com a mesma configuração, para medir a variação; perguntas de pessoas
  reais (P33).
- **Docs atualizadas:** lições (L132) · framework (P26) · plano da v1.2 · triagem do scanner · testado × pendente ·
  situação

### Comparador da Genie corrigido e segunda rodada da v1.2: 29 de 30, e os espaços voltaram de novo (L132)
- **O que mudou** (com o sim do dono, "corrigir e avaliar"):
  - **`comparar_linhas` em `governanca/genie.py`:** a linha que não tem valor em nenhuma das colunas comparadas é
    ignorada nos dois lados. As colunas comparadas são as esperadas e, na resposta, as que se alinham a elas. Antes, a
    linha só era ignorada quando todas as colunas eram nulas. Por isso, a data da foto ou uma contagem que a Genie
    acrescentava faziam a linha sem faixa e sem saldo contar como linha a mais. Uma linha com valor numa coluna
    comparada continua contando. Os candidatos de cada coluna agora se comparam pelos valores não nulos; a
    conferência final continua sendo linha a linha. Entraram 5 testes. Os 2 de coluna acrescentada reprovavam no
    comparador antigo; os 3 de linha sem faixa e com saldo, ou de duas datas, reprovam nos dois;
  - **`genie.py reavaliar [arquivo]`:** passa a comparar de novo qualquer rodada gravada, não só `avaliacao.json`;
  - **segunda rodada da v1.2:** `criar`, com os espaços conferidos iguais ao gerado, e `avaliar` → **29 de 30**. As 2
    que reprovaram na primeira rodada passaram. Reprovou "acumulado do ano até novembro" (diretor): a Genie devolveu
    o acumulado mês a mês, de maio a novembro, em vez de só novembro (`` `Mês da baixa` <= DATE'2026-11-01' `` contra
    `= DATE'2026-11-01'` antes). Repetida na configuração da v1.2, reprovou com o mesmo SQL. Repetida na antiga,
    depois da volta, acertou. É regressão da configuração, não variação. A causa provável é a orientação de uso do
    exemplo `recuperado_acumulado_ano` ("o valor recuperado por mês com o acumulado do ano");
  - pelo critério da v1.2, os 2 espaços voltaram de novo à cópia de antes, e foram conferidos iguais a ela.
- **Por quê:** o primeiro "revisar" da rodada anterior era falso (L132), e o plano pedia a v1.2 com 30/30.
- **Onde:** `governanca/genie.py` (`comparar_linhas`, `reavaliar`, `testar`); os 2 espaços Genie, que estão como
  antes; evidência em `governanca/genie/avaliacao_v12_0412b.log` e `.json`.
- **Conferência:**
  - `genie.py testar` → todos passam, 30 casos;
  - `reavaliar` → 30/30 no gabarito que está nos espaços, 29/30 na primeira rodada da v1.2 (só a variação de outubro
    reprova) e 29/30 na segunda;
  - `avaliar` 29/30; a repetição da que reprovou deu 0 de 1 na v1.2 e 1 de 1 na antiga;
  - `get-space` igual ao gerado depois do `criar` e igual à cópia depois da volta.
  - O ensaio `analise_independente/rodada_2026-12-03/ensaio_descoberta_genie.py` continua reprovando a troca de
    medidas, como deve. Ele falha antes, na parte da linhagem, porque reproduz o defeito de 03/12, já corrigido.
- **Não verificado:** a v1.2 com a orientação do exemplo de acumulado ajustada para o caso "até um mês". É mudança
  nova, pede o sim do dono e mais uma rodada com cota.
- **Docs atualizadas:** lições (L132) · framework (P26) · plano da v1.2 · triagem do scanner · testado × pendente ·
  situação

### Genie da v1.2 aplicada e avaliada: 28 de 30, e os espaços voltaram (item 1 e item 2 da v1.2)
- **O que mudou** (com o sim do dono, "Genie: validar e avaliar"):
  - `genie.py validar` → 43/43 consultas válidas: 13 exemplos, as 30 perguntas e o trecho `sn:foto_mais_recente`;
  - `genie.py criar` → os 2 espaços atualizados com a configuração do item 1 (instruções com 1.984 e 1.988
    caracteres, 10 exemplos com `usage_guidance` em cada um, o trecho "Foto mais recente"). A API aceitou
    `usage_guidance` e `sql_snippets`, e o espaço lido de volta é igual ao gerado: só divide o texto em linhas;
  - `genie.py avaliar` → **28 de 30**. As duas que reprovaram são do analista:
    - "saldo por faixa de atraso na posição atual": os 6 saldos são iguais aos esperados. A Genie acrescentou a coluna
      `Data de referência` e deixou a linha sem faixa (saldo nulo). Como a data não é nula, o comparador não trata essa
      linha como nula e conta 7 linhas contra 6. Na configuração antiga, a Genie filtrava `Faixa de atraso IS NOT NULL`
      e não trazia a data. Reprovou de novo na repetição;
    - "pendências que entraram em outubro": a Genie agrupou por dia (28 linhas) em vez de dar o total. Na repetição,
      ainda com a configuração da v1.2, acertou: variação da Genie, não defeito da configuração;
  - pelo critério da v1.2 ("se cair, a mudança volta"), os 2 espaços voltaram à cópia guardada antes do `criar`. O
    `serialized_space` lido de volta é igual ao guardado: 8 e 9 exemplos, sem trecho, instruções com 2.086 e 2.090
    caracteres. As 2 perguntas, repetidas na configuração antiga, acertaram.
- **Por quê:** era o item 1 da v1.2 (itens 4, 7 e 8 do scanner), com o gabarito obrigatório depois dele (item 2).
- **Onde:** os 2 espaços Genie, que estão como antes; `governanca/genie/validacao.json` (43 consultas, já com o
  trecho e os 3 exemplos novos); evidência em `governanca/genie/avaliacao_v12_0412.log` e
  `governanca/genie/avaliacao_v12_0412.json` (as 30 respostas, para o `reavaliar` de uma correção do comparador).
  `governanca/genie/avaliacao.json` continua o gabarito 30/30 da configuração que está nos espaços.
- **Conferência:** `validar` 43/43; `get-space` depois do `criar` igual ao gerado; `avaliar` 28/30; a repetição das 2
  perguntas (v1.2: 1 de 2; antiga: 2 de 2); `get-space` depois da volta igual à cópia; `genie.py reavaliar` 30/30 no
  gabarito que ficou; `genie.py testar` passa.
- **Não verificado:** se a configuração da v1.2 chega a 30/30 com o comparador corrigido; a linha nula com uma coluna
  constante a mais (a data) é um falso "revisar" do comparador, e a correção pede o sim do dono. Uma rodada só de 30
  perguntas não separa regressão de variação (L132).
- **Docs atualizadas:** lições (L132) · framework (P26) · plano da v1.2 · triagem do scanner · testado × pendente ·
  situação

### v1.2 sem cota: Genie no código (itens 4, 7 e 8 do scanner), triagem da v1.5.2 do app (C17) e estado do C19
- **O que mudou** (o que dava para fazer sem cota e sem mudar o workspace, a pedido do dono):
  - **Genie, item 1 da v1.2, `governanca/genie.py`** (no código, sem aplicar nos espaços):
    - item 4: instruções com 1.984 (analista) e 1.988 (diretor) caracteres, abaixo dos 2.000. Saíram só frases
      repetidas ("diga a data" no primeiro item e na nota de dados, "é dado que"). A regra de dizer a data continua nas
      instruções de resumo;
    - item 7: 10 exemplos de SQL em cada espaço, todos com `usage_guidance` (dicionário `USO`). Entraram 3 exemplos
      que já existiam e já tinham passado no `validar`: `evolucao_fim_de_mes` e `qualidade_semanal` no analista,
      `ranking_top_n` no diretor;
    - item 8: o trecho de filtro "Foto mais recente" (`TRECHOS`), com sinônimos. O `validar` passa a rodar o trecho
      (`sn:foto_mais_recente`), e o `criar` só o põe no espaço depois que ele passa, como já fazia com os exemplos;
    - `analista.json` e `diretor.json` regerados pelo `gerar`.
  - **C17, triagem da v1.5.2 do `genie-ontology-readiness`** (L41): a release de 03/12 traz os PRs #155 a #158, que o
    item esperava. Os cerca de 30 PRs foram triados no rascunho do C17:
    - 4 mudam a nota e serão registrados como mudança de régua;
    - 2 opcionais ficam `false`: as Pages, que pedem `MANAGE DISCOVER` na conta, e a sonda MCP, que gastaria cota;
    - o escopo do #183 é o workspace da Databricks, não o catálogo `workspace`;
    - o Lakebase do #157 não é usado aqui.

    Os 3 trechos do `app.yaml` que o `implantar_app.py` troca estão iguais na v1.5.2. A `TAG` só muda junto com o
    redeploy.
  - **C19 no backlog:** de `aguardando_dono` para `aguardando_gatilho`. O portão já está na carga desde 04/12, e o
    gatilho é a conferência de 05/12 (item 7 da v1.2).
- **Por quê:** era o que o plano da v1.2 permitia fazer hoje, com a cota provavelmente esgotada. Pela API, os dois apps
  estão `STOPPED` por "workspace or account status". O resto do item 1, o item 2 (gabarito) e o item 3 (redeploy)
  pedem cota e o sim do dono.
- **Onde:** `governanca/genie.py`, `governanca/genie/analista.json`, `governanca/genie/diretor.json`,
  `governanca/genie/scanner/TRIAGEM.md`, `noturno/rascunhos/C17_C18_app_e_linhagem.md`, `docs/VERSOES.md` (andamento
  do plano da v1.2), `docs/04_FRAMEWORK.md` (P26), `docs/09_TESTADO_E_PENDENTE.md` (P25 e P26) e o backlog (C17 e
  C19).
- **Conferência:**
  - `genie.py testar` → todos passam, com 11 casos novos, por espaço: instruções abaixo de 2.000; de 10 a 15
    exemplos, todos com orientação de uso; o trecho só depois de validado; a coluna do trecho qualificada por uma
    fonte do espaço; ids de 32 hex sem repetição e listas ordenadas por id. Mais um caso geral: todo exemplo tem
    orientação;
  - `genie.py gerar` → 10 exemplos, 1 trecho e as instruções acima em cada espaço; `genie.py reavaliar` → 30 de 30
    respostas gravadas iguais (só recompara o que já foi gravado, não avalia a configuração nova);
  - `gh api compare v1.5.2...<commit>` → os commits dos PRs #155 a #158 estão atrás da tag; o `app.yaml` da v1.5.0
    e o da v1.5.2 diferem só no comentário do topo e nas 2 variáveis opcionais;
  - os 20 comandos de teste do `ci.yml` e o `compileall` passam.
- **Não verificado:** a configuração nova nos espaços (`validar`, `criar`) e o gabarito de 30 perguntas depois dela;
  a nota de prontidão antes e depois da v1.5.2. Tudo pede cota e o sim do dono. A API da Genie ainda não recebeu os
  campos `usage_guidance` e `sql_snippets`: o formato segue a referência do `serialized_space`, e só o `criar` prova.
- **Docs atualizadas:** framework (P26) · plano da v1.2 · triagem do scanner · rascunho do C17 · testado × pendente

### Triagem aplicada: exportação dos históricos e republicação do tuning (N42, N43)
- **O que mudou** (com o sim do dono):
  - **N42, `governanca/exportar_historicos.py`:** a exportação publica o lote inteiro ou nada.
    - O lote é conferido ainda na pasta `.parcial`: tamanho, as 6 tabelas, linhas e colunas contra o manifesto, e-mail
      e CPF. Lote reprovado, por exemplo acima de 1 MB, devolve 1, não vira pasta datada, e a próxima exportação
      continua do mesmo ponto. Antes, ele era publicado, devolvia 1 e mesmo assim adiantava a retomada.
    - A publicação troca a pasta inteira: o lote antigo do mesmo dia vai para `.anterior`, o novo entra e o antigo
      sai. Se a troca para, o lote antigo volta; se nem isso der, o `conferir` reprova a publicação interrompida, e o
      próximo `exportar` devolve o lote antigo antes de tudo. Antes, os CSVs eram trocados um a um, e uma queda no meio
      deixava 1 CSV novo e 5 antigos, que o `conferir` aprovava.
  - **N43, `tuning/tuning.py` (`sql_publicar`):** cada tabela de `pos_venda.tuning` é gravada numa instrução só,
    `INSERT INTO ... REPLACE WHERE coleta = ... AND base = ...`, um commit do Delta. O `DELETE` só aparece quando a
    coleta não tem linhas naquela tabela. Antes, `DELETE` e `INSERT` separados: uma falha no `INSERT` das colunas
    deixava a coleta com 0 de 240 colunas até a próxima publicação.
  - **L102** ganhou a reincidência fora da fato e a regra para arquivos: o lote se confere na pasta temporária e entra
    trocando a pasta inteira.
- **Por quê:** nos dois casos, uma troca em dois passos deixava o dado pela metade (L102), e a exportação ainda
  aprovava o lote misturado (L119). Os históricos são a única cópia do que o código não recria, e o tuning alimenta o
  painel do P47.
- **Onde:** `governanca/exportar_historicos.py`, `tuning/tuning.py`, `historicos/README.md`, `tuning/README.md`,
  `docs/04_FRAMEWORK.md` (P47), `docs/03_LICOES_APRENDIDAS.md` (L102), `docs/09_TESTADO_E_PENDENTE.md`,
  `docs/README.md` e o backlog (N42 e N43 feitos). Nada mudou no workspace: o `publicar` só roda à mão, com o sim do
  dono, e as tabelas de `pos_venda.tuning` continuam com a coleta de 04/12.
- **Conferência:**
  - `exportar_historicos.py testar` → 8 de 8, com 5 casos novos: troca interrompida (o lote antigo volta inteiro),
    queda no meio da troca (o `conferir` reprova e o próximo `exportar` devolve o lote), lote acima de 1 MB (devolve 1,
    sem pasta datada) e a retomada do último lote aprovado;
  - o `ensaio_operacao.py` da rodada de 03/12 agora falha no assert da exportação: depois da queda, não há lote
    misturado e o `conferir` devolve 1. A metade do lote acima de 1 MB, rodada à parte: `exportar` = 1, a última pasta
    continua 03/12 e o lote seguinte começa em 03/12 (antes, 04/12);
  - `tuning.py testar` → 39 de 39. O caso novo republica a mesma coleta e falha em cada uma das 10 instruções, com o
    SQLite no papel do Delta (cada instrução, um commit): a coleta fica intacta em todas. A mesma bateria com os
    metadados versionados (3 tabelas, 240 colunas e 3 recomendações): o publicador anterior esvaziava a coleta em 3
    dos 10 pontos (0 de 240 colunas no `INSERT` das colunas), o novo em nenhum;
  - o `ensaio_publicacao_tuning.py` da rodada de 04/12 não roda mais: o SQLite dele não conhece `REPLACE WHERE` e
    para no primeiro `INSERT`, antes do assert. A sintaxe com `VALUES` está no exemplo da documentação oficial do
    `INSERT` (Delta Lake);
  - os 20 comandos de teste do `ci.yml` e o `compileall` passam.
- **Não verificado:** o `publicar` com `REPLACE WHERE` no warehouse, que espera a próxima publicação (cota, sim do
  dono); a exportação real dos históricos com a troca da pasta, que roda na semana que vem (`HIST-<ano>-<semana>`).
- **Docs atualizadas:** lições (L102) · framework (P47) · READMEs de `historicos/` e `tuning/` · testado × pendente ·
  Situação

### Triagem aplicada: avaliador da Genie e paridade da linhagem (N40, N41)
- **O que mudou** (com o sim do dono):
  - **N40, `governanca/genie.py` (`comparar_linhas`):** o avaliador continua casando as colunas pelos valores, porque
    a Genie dá outros nomes às colunas. Entre os casamentos que fecham pelos valores, ele agora escolhe o que tem mais
    palavras em comum entre os nomes esperado e obtido (sem acento, plural e preposições). Se os valores só fecham
    com colunas que os nomes apontam para outra medida, a resposta reprova com o motivo. Medidas com o mesmo valor
    não contam como troca. Nomes sem nenhuma palavra em comum continuam aprovados pelos valores: é o limite conhecido.
  - **N41, `governanca/linhagem_base.py` (`comparar`):** a paridade da opção B não soma mais o saldo de todos os dias.
    - A fato snapshot (data na chave ou medida de saldo) agrega por dia, e o relatório mostra os dias de cada lado,
      os dias divergentes e o último dia.
    - Dimensão e ponte seguem com uma linha só de agregados.
    - O dia da foto vem da data em comum que está na chave ou, sem ela, da única data em comum quando há saldo. A data
      da chave tem precedência: se ela falta num lado, outra data em comum não a substitui.
    - Sem dia resolvido, o par fica **pendente**, sem SQL, porque a soma do período rodada à mão pareceria prova. O
      dono diz as colunas com `--dia <coluna do existente>:<coluna do novo>`.
    - Consulta que falha nos dois lados vira erro; antes, o mesmo texto de erro dos dois lados saía como "iguais".
  - **L119** ganhou os dois casos e mais duas regras: valor igual na coluna errada não prova a medida; saldo se
    compara por dia, e o dia da foto não se adivinha. P21 e P45 contam a prova nova.
- **Por quê:** as duas verificações aprovavam sem prova (L119). A troca de medidas passava no gabarito da Genie, e a
  soma do período empatava modelos com saldos diferentes no último dia (P07), exatamente a decisão que a opção B
  apoia.
- **Onde:** `governanca/genie.py`, `governanca/linhagem_base.py`, `specs/ensaio_pos_venda_linhagem/COMPARACAO.md` e
  `comparacao.json` (regerados só pela API, sem warehouse), `specs/aplicar-base-bruta/SPEC.md` (§ 14),
  `specs/aplicar-base-bruta/PASSO_A_PASSO.md` (T3.7), `docs/04_FRAMEWORK.md` (P21 e P45),
  `docs/03_LICOES_APRENDIDAS.md` (L119), `docs/09_TESTADO_E_PENDENTE.md`, `docs/README.md` e o backlog (N40 e N41
  feitos).
- **Conferência:**
  - `genie.py testar` → todos passam, com 5 casos novos: apelidos com as medidas no lugar (passa), medidas trocadas
    (reprova), valores iguais (passa), nomes sem palavra em comum (passa, limite conhecido) e medida de outra linha
    (reprova);
  - `genie.py reavaliar` → 30 de 30 respostas gravadas iguais, 4 delas cortadas; `avaliacao.json` não mudou;
  - `linhagem_base.py testar` → 34 de 34. Os casos novos incluem o contraexemplo da revisão (saldos 100/50 contra
    50/100, que empatavam em 150), dimensão de datas sem agrupar por dia, dia só num lado (pendente, sem SQL), `--dia`
    com coluna diferente em cada lado e consulta que falha nos dois lados;
  - `linhagem_base.py comparar` no ensaio do pos_venda, só pela API → 14 pares, 13 dimensões e a ponte sem agrupar por
    dia, e a fato pendente: o dia da foto (`data_referencia_sk`) só existe no existente;
  - os ensaios de 03/12 deixaram de reproduzir os três defeitos: no `ensaio_financeiro.py`, o assert da paridade
    falha, porque os agregados agora diferem (a parte da baixa ainda reproduz, e espera C26); no
    `ensaio_descoberta_genie.py`, a troca de medidas reprova e a relação sem valor sai `indeterminada` (N39);
  - os 20 comandos de teste do `ci.yml` e o `compileall` passam.
- **Não verificado:** a paridade por dia no warehouse (`comparar --executar`), que espera a cota e, no pos_venda, o
  `--dia` do modelo novo.
- **Docs atualizadas:** lições (L119) · framework (P21, P45) · spec (§ 14 e T3.7) · testado × pendente · Situação

### Triagem aplicada: conferência da manhã, preflight do loop e descoberta (N37, N38, N39)
- **O que mudou** (com o sim do dono, depois da triagem logo abaixo):
  - **N37, `carga_diaria/conferir_dia.py`:** a conferência só aprova o que é do dia pedido.
    - Studio: só conta a avaliação entre as 06:30 e a meia-noite de Brasília. Se a tabela já tem avaliação de depois,
      o texto avisa que a visão só guarda a última e que o dia pedido precisa de outra prova.
    - Carga: o intervalo das fotos que a `gold_fato_snapshot` gravou tem de conter o dia. Execução que só reprocessou
      outro período, ou saída sem intervalo, vira atenção.
    - Versões: `conferidas`, `total_da_fato` e `linhas_incoerentes_depois` têm de vir inteiros. Campo ausente vira
      atenção; antes, `None == None` passava como "todas conferidas".
  - **N38, `noturno/noturno.py` preflight:** a lista agora é dos estados que liberam (TERMINATED, SKIPPED e
    INTERNAL_ERROR), não dos que bloqueiam. TERMINATING, WAITING_FOR_RETRY e qualquer estado novo da API bloqueiam
    tudo. Execução sem fase vira "estado da carga desconhecido": só segue o trabalho sem warehouse. O preflight lê
    também `status.state` quando a execução não traz `state.life_cycle_state`.
  - **N39, `governanca/descobrir_base.py`:** relação sem nenhum valor comparável fica com a cardinalidade
    `indeterminada` e gera a pergunta da G3, com as linhas sem chave. O relatório mostra `—` no lugar de `None%`.
  - **L119** ganhou a reincidência e mais três regras: janela de tempo com os dois limites; campo ausente não é zero
    medido; liste os estados que liberam, não os que bloqueiam.
- **Por quê:** as três verificações aprovavam quando não conseguiam provar (L119). A conferência da manhã e o preflight
  rodam todo dia, e a descoberta é a etapa G3 do piloto do spec.
- **Onde:** `carga_diaria/conferir_dia.py`, `noturno/noturno.py`, `governanca/descobrir_base.py`,
  `specs/aplicar-base-bruta/SPEC.md` (§ 13), `docs/07_SUSTENTACAO.md` (rotina diária), `docs/03_LICOES_APRENDIDAS.md`
  (L119), `docs/09_TESTADO_E_PENDENTE.md`, `docs/README.md` e o backlog (N37, N38 e N39 feitos).
- **Conferência:**
  - `conferir_dia.py testar` → 18 de 18. Os 6 casos novos: Studio só no dia seguinte, avaliação às 23:59 de Brasília
    (conta), reprocessamento de outro período, backfill que contém o dia (passa), saída sem intervalo e saída sem
    contagens;
  - `conferir_dia.py ler 2026-12-04`, no workspace, sem warehouse → carga ok com "fotos de 04/12". As duas atenções
    são as mesmas de hoje cedo: a carga de 04/12 rodou antes dos deploys do C19 e da L130;
  - `noturno.py` → preflight com 4 casos novos (TERMINATING, WAITING_FOR_RETRY e `status.state` RUNNING bloqueiam
    tudo; sem fase, só sem warehouse). O preflight real leu a carga sem motivo novo; o único motivo foi o clone com
    mudanças sem commit;
  - `descobrir_base.py testar` → 35 de 35, com o caso de duas chaves nulas e um pai;
  - `noturno.py checar` → 15 de 15, e os 17 comandos de teste do `ci.yml` passam;
  - os ensaios das rodadas agora falham no assert do defeito, como pedem os critérios: `ensaio_conferencia_dia.py` em
    "Studio só avaliou em 05/12" (e os outros 2 casos dão atenção, um por um), `ensaio_operacao.py` em TERMINATING e
    `ensaio_descoberta_genie.py` no `1:1 [SQL]`. A parte da exportação ainda reproduz (N42, não aplicado);
  - `docs/validar_docs.py` ok.
- **Docs atualizadas:** lições (L119) · manual de sustentação (rotina diária) · SPEC § 13 · testado × pendente ·
  Situação · backlog

### Revisões independentes de 03/12 e 04/12: triagem achado por achado, 7 itens e 1 decisão no backlog
- **O que mudou:** fiz a triagem dos 8 achados das rodadas de
  [03/12](../analise_independente/rodada_2026-12-03/README.md) e
  [04/12](../analise_independente/rodada_2026-12-04/README.md) (L41, L71). Rodei os 5 ensaios das rodadas no
  `d085108` e li o código citado. Os 8 procedem. Nenhuma correção foi aplicada: todos esperam o sim do dono, em
  `aguardando_dono`, para o loop noturno não pegá-los sozinho.
  - **N37 (prioridade 1), conferência da manhã:** `conferir_dia.py` aprova evidência de outro dia ou incompleta. O
    filtro do Studio só tem limite inferior (linha 74), o intervalo da foto não entra na decisão e `None == None`
    passa como "todas conferidas" (linha 47). Rodar `ler` no próprio dia, para o próprio dia, não cai no primeiro
    caso.
  - **N38 (prioridade 1), preflight do loop:** só PENDING, RUNNING, QUEUED e BLOCKED bloqueiam. TERMINATING,
    WAITING_FOR_RETRY e a execução sem fase liberam o warehouse.
  - **N39 (prioridade 1), descoberta do spec:** uma relação sem nenhum valor comparável sai `1:1 [SQL]` e não gera
    pergunta na G3. O piloto do spec passa por essa etapa.
  - **N40 (prioridade 2), Genie:** o comparador ignora o nome das colunas, então duas medidas trocadas na mesma linha
    passam. Entra com o item 2 da v1.2.
  - **N41 (prioridade 2), comparação financeira do spec (opção B):** `sql_paridade` soma o saldo de todos os dias, o
    que fere a decisão "saldo é semiaditivo" (P07). O SQL do ensaio está gravado e nunca rodou, então nenhum
    resultado errado foi publicado.
  - **N42 (prioridade 3), exportação de históricos:** os arquivos vão para a pasta datada um por um, e o lote
    reprovado pelo tamanho fica como ponto de retomada.
  - **N43 (prioridade 3), tuning:** a republicação faz `DELETE` e depois `INSERT`, em chamadas separadas (L102).
  - **C26 (decisão), presença na Gold:** o portão do C19 confere a versão, não a presença da parcela. Uma extração
    antiga que chega depois e é reposta sozinha deixa a parcela em aberto nas fotos seguintes. O aviso "repor até o
    último dia carregado" tinha saído da seção 6 do manual quando o portão entrou. Voltou, com o código C26.
  - **De passagem, no inventário:** `docs/gerar_inventario.py` não pulava `.claude/`. Com a worktree do piloto do spec
    aberta, ele listava 76 scripts e 8 bundles da cópia. Agora pula `.claude/` nas duas listas.
- **Por quê:** três achados (N37, N38 e N39) repetem a L119: a verificação aprova quando não consegue provar. Os outros
  mudam um número sem dar erro. Pela L41, a correção espera o dono.
- **Onde:** `noturno/itens.json` e `BACKLOG.md` (N37 a N43 e C26), `docs/07_SUSTENTACAO.md` (§ 6),
  `docs/gerar_inventario.py`, `docs/09_TESTADO_E_PENDENTE.md` ("Em uma página") e `docs/README.md` (Situação).
- **Conferência:**
  - os 5 ensaios saíram com código 0 no `d085108`, ou seja, reproduziram os 8 casos;
  - a árvore ficou limpa depois dos ensaios;
  - `docs/validar_docs.py` ok;
  - o `backlog proximo` não lista os 8 itens;
  - o inventário gerado de novo, sem a worktree, só mudou a hora e a data da auditoria (que vem do mtime do arquivo),
    então ficou como estava, porque a triagem não criou arquivo;
  - `noturno.py testar` e `conferir_dia.py testar` (12 de 12) passam.
- **Docs atualizadas:** backlog · manual de sustentação § 6 · testado × pendente · Situação

### Plano da v1.2 registrado nas notas de versão
- **O que mudou:** [docs/VERSOES.md](VERSOES.md) ganhou a parte "Próxima versão: v1.2 · Genie pronta para pessoas e
  CI completo (planejada)". Ela traz os 9 itens, quem faz cada um e a prática que cada um fecha, o que fica fora e os
  critérios para fechar. Está marcada como planejada: nada foi feito ainda.
- **Por quê:** o dono pediu ("Sim, registre"). As notas da v1.0.0 e da v1.1.0 não previam a v1.2, e o escopo só
  existia na conversa.
- **Onde:** `docs/VERSOES.md`, `docs/README.md` e `AGENTS.md` (descrição da página).
- **Conferência:** `docs/validar_docs.py` ok. O plano usa os números do quadro de 04/12: 18 práticas com pendência
  depois da v1.1 e do C22.
- **Docs atualizadas:** versões · mapas

### Revisão independente da entrega v1.1.0 e da conferência diária

- **O que mudou:** a [rodada de 04/12](../analise_independente/rodada_2026-12-04/README.md) registra as melhorias da Gold, do contrato, dos painéis e do tuning até o commit `c7fb4ec`. Retoma os seis casos de 03/12 e acrescenta ensaios da conferência diária e da republicação do tuning.
- **Por quê:** verificar o que passou a ter evidência no workspace e testar se uma aprovação está vinculada ao dia conferido e a uma coleta completa.
- **Onde:** pasta da rodada com relatório, saídas e dois ensaios independentes.
- **Conferência:** os três ensaios históricos repetiram os seis casos. No ensaio da conferência diária, o controle e as três entradas com evidência insuficiente receberam quatro `ok` cada. No tuning, a simulação fez a contagem de colunas passar de 240 a zero e voltar a 240 na nova tentativa. A validação documental e os testes de painéis (55), tuning (37) e conferência diária (12) passaram. [Saídas](../analise_independente/rodada_2026-12-04/VERIFICACAO.txt)
- **Docs atualizadas:** índice da análise, Situação da revisão e do tuning, inventário e CHANGELOG.

### Dia 03/12 registrado sem reprocessar (C22, decisão do dono)
- **O que mudou:** o dono decidiu não reprocessar 03/12, o dia em que a carga e a sonda não rodaram por falta de cota
  (L125): "Registrar sem reprocessar". Antes da decisão, conferi o que o dia tinha deixado de fora: nenhum dado. O
  bronze (7.767 eventos com extração de 03/12) e a foto de 03/12 na fato snapshot (225.918 linhas) já estavam
  carregados, porque o histórico sintético vai até 09/01/2027. Faltam só os registros de operação daquele dia (a
  execução da carga, a avaliação do Studio às 06:30 e a sonda às 06:45). Eles são do momento e não se refazem: na
  sustentação, 03/12 continua como dia sem execução, e a conformidade não tem ponto de 03/12.
- **Por quê:** decisão do dono. A conferência mostrou que o dado do dia já estava carregado, então o backfill rodaria
  uma carga inteira (cerca de 16 min de computação) para gravar de novo o mesmo dado.
- **Onde:** `noturno/` (C22 feito), `docs/04_FRAMEWORK.md` (P06), `docs/09_TESTADO_E_PENDENTE.md` ("Em uma página",
  dados, seção 3) e `docs/README.md` (Situação).
- **Conferência:** no warehouse, só leitura:
  - eventos por dia de extração no bronze: 7.772, 7.767 e 7.790 de 02/12 a 04/12;
  - fotos por dia na fato snapshot: 224.474, 225.918 e 227.247 linhas de 02/12 a 04/12;
  - `docs/validar_docs.py` ok.
- **Docs atualizadas:** framework (P06) · quadro · Situação

### Versão v1.1.0: deploys pendentes, tarefa contrato, tuning publicado e conferir dos painéis
- **O que mudou:** o dono autorizou a v1.1 ("Sim, siga"):
  - **deploys:** os bundles da conformidade (sonda com a tarefa `contrato` e as 4 tags), do medalhão (tags e descrição
    da dimensão de forma de pagamento; agendas pausadas) e do DQX como código (checks do catálogo P41 e tags; sem
    agenda). Antes de cada um, o `bundle validate -o json` mostrou as agendas resolvidas iguais às de antes;
  - **tarefa `contrato`:** rodada uma vez só ela (`run-now` com `only`): 46 s, 17 tabelas prometidas, 0 quebras e 0
    avisos em `pos_venda.conformidade.contrato_conferencia`;
  - **tuning (C20):** `tuning.py publicar --ensaio` gravou `pos_venda.tuning` (3 tabelas, 240 colunas, 3
    recomendações) em 27 s, e o bundle `tuning` criou o painel "pos_venda · Tuning e performance";
  - **painéis (C21):** `paineis.py conferir` nos 5 painéis. A primeira rodada deu 2 erros, e os 2 eram do verificador
    (L131): o contador com `COUNT(\`*\`)` foi lido como coluna `*` (C03), e o `ds_alerta` da sustentação vazio é o dia
    bom (C02). O conserto foi no `governanca/paineis.py`: o `*` não conta como coluna e o SQL do `EXPLAIN` o compila
    como `COUNT(*)`; o `ds_alerta` entrou em `PODE_FICAR_VAZIO` com o motivo. Ganhou um caso de teste para cada achado.
    A segunda rodada deu 0 erros: 39 datasets (38 com dado) e 122 widgets compilados;
  - nasce a seção da **v1.1.0** em [docs/VERSOES.md](VERSOES.md).
- **Por quê:** as notas da v1.0.0 previam uma versão menor com os deploys pendentes e as conferências que pediam cota.
- **Onde:**
  - no workspace: os jobs `pos_venda_conformidade_sonda`, `pos_venda_medalhao_lakeflow_job`, `pos_venda_medalhao_sql`
    e `pos_venda_dqx_codigo`, o pipeline `pos_venda_medalhao_lakeflow`, o schema `pos_venda.tuning` e o painel do
    tuning;
  - no repositório: `governanca/paineis.py` (L131), `docs/03_LICOES_APRENDIDAS.md` (L131), `docs/VERSOES.md`,
    `docs/09_TESTADO_E_PENDENTE.md`, `docs/04_FRAMEWORK.md` (P02, P12, P22, P44,
    P46, P47), `docs/README.md`, `tuning/README.md`, `conformidade/README.md`, `noturno/` (C20 e C21 feitos) e os
    gerados (`governanca/tags_inventario.json`, `governanca/paineis/`, `docs/INVENTARIO.md`).
- **Conferência:**
  - `tags_obrigatorias.py inventario`: 8 de 16 jobs e pipelines com as 4 tags (eram 3);
  - `paineis.py api --gravar`: 5 painéis publicados, 0 erros, 0 avisos, sem deriva;
  - `paineis.py conferir --gravar`: 5 painéis, 0 erros, 0 avisos (`governanca/paineis/CONFERIR.md`);
  - `paineis.py testar`: 55 de 55;
  - `docs/validar_docs.py` e os testes sem rede do CI passaram antes do commit.
- **Docs atualizadas:** quadro (contrato, conformidade, tags, tuning, painéis, "Em uma página", E6, E7, seção 3) ·
  framework (P02, P12, P22, P44, P46, P47 e a contagem de lições) · lições (L131) · Situação · versões

### Versão v1.0.0: notas, processo de versão e quadro das tags em dia
- **O que mudou:**
  - nasce [docs/VERSOES.md](VERSOES.md): o que é uma versão (tag anotada e release no GitHub), como fechar uma e a
    seção da **v1.0.0**, o caso de referência pos_venda. A seção traz o que entra, o que estava implantado no
    workspace, como foi conferida e as limitações conhecidas;
  - a linha das tags obrigatórias (P44) estava velha ("0 de 16 até o deploy"). Ela mudou no quadro, na Situação e na
    prova da P44 do framework.
- **Por quê:** o dono pediu para fechar uma versão o mais rápido possível ("Sim, prepare a v1.0.0"). Até hoje o
  repositório não tinha tag nem release.
- **Onde:** `docs/VERSOES.md`, `docs/09_TESTADO_E_PENDENTE.md`, `docs/04_FRAMEWORK.md` (P44), `docs/README.md`,
  `README.md`, `AGENTS.md` e `governanca/tags_inventario.json` (gerado).
- **Conferência:**
  - `tags_obrigatorias.py inventario`: 3 de 16 jobs e pipelines com as 4 tags. São os 2 jobs e o pipeline da carga,
    implantados em 04/12;
  - `paineis.py api`: os 4 painéis implantados sem erro e sem deriva. O do tuning nunca foi implantado (C20);
  - commit do último deploy de cada bundle (`metadata.json` do estado no workspace), comparado com o repositório:
    - a carga está igual;
    - a conformidade, o medalhão e o DQX como código têm mudanças só no código;
    - a sonda implantada roda `chaves` e `sonda`, sem a tarefa `contrato`;
  - `docs/validar_docs.py` e os testes sem rede do CI passaram antes do commit.
- **Docs atualizadas:** quadro (P44) · framework (P44) · Situação · mapas (README, docs/README, AGENTS)

### Cinco itens de cota do loop rodados com o sim do dono (N32 a N36)
- **O que mudou:** a cota de 04/12 estava livre, e o dono pediu para rodar os itens B que esperavam o warehouse ("Rode
  os cinco"):
  - **N33, contrato da gold pelo warehouse:**
    - `contratos.py ler` (12 s) diferiu da leitura pela API de 02/12 só no tipo de 40 colunas. O `information_schema`
      dá `LONG`, e a leitura pela API traduzia para `BIGINT`;
    - a tradução saiu de `ler_metadados_api`, porque a API e o `information_schema` usam o mesmo nome. Agora as duas
      leituras dão o mesmo arquivo;
    - o contrato ODCS e o notebook da conferência diária não mudaram, porque comparam `tipo_completo` (`bigint`).
  - **N36, uso do tuning:**
    - `tuning.py uso --ensaio --executar` levou 9 s sobre 30 dias de `system.query.history`, só com agregados, e
      achou consulta nas 3 tabelas;
    - o `recomendar` deu 3 recomendações, 2 altas e 1 média, todas T2: conferir se a otimização preditiva já escolheu
      as colunas;
    - a posição em `pos_venda.information_schema.columns` começa em 0 (L127).
  - **N35, ensaio do backfill fora de ordem (C19):**
    - `coerencia_versoes.py rodar` levou 42 s num schema temporário. O MERGE corrigiu as 2 linhas incoerentes em 8,8 s,
      e o portão reprovou o caso quebrado;
    - o schema foi apagado, e não sobrou nenhum `zz_` em `pos_venda`.
  - **N32, catálogo com a `evento_repetido`:**
    - `gerar_catalogo.py aplicar` levou 20 s, e o `conferir` deu 13 de 13;
    - a regra está no Unity Catalog como versão 1 aprovada, de unicidade, tipo aviso;
    - as 4 visões recriadas e a tabela mantiveram o comentário e as tags (L31). O C13 foi fechado junto.
  - **N34, matriz da sustentação:**
    - `gerar_sustentacao.py aplicar` recriou só a `matriz_tarefas`;
    - o `conferir` passou em 811 s: 307 execuções de job, 443 de tarefa e 23 updates iguais às tabelas de sistema, e
      8 de 8 tarefas da carga com sintoma e ação;
    - a linha da `gold_fato_snapshot` traz a conferência das versões.
- **Por quê:** os cinco itens só esperavam a cota (classe B do loop). O loop noturno não grava relatório desde 01/12.
- **Onde:**
  - workspace: `pos_venda.regras` (tabela, função e 4 visões), `pos_venda.sustentacao.matriz_tarefas` e um schema
    temporário, já apagado;
  - repositório: `governanca/contratos.py`, `contratos/metadados_gold.json`, `tuning/pos_venda/*` (com o `uso.json`
    novo), `tuning/README.md`, `sustentacao/conferencia.json`, `noturno/itens.json` e `BACKLOG.md` (N32 a N36 e C13
    feitos), `docs/04_FRAMEWORK.md` (P05, P40, P41 e P47) e `docs/09_TESTADO_E_PENDENTE.md`.
- **Conferência:**
  - `contratos.py ler` e depois `ler --api`: os dois arquivos são iguais byte a byte (`cmp`);
  - `contratos.py testar`, `gerar` e `validar`: 0 falhas, contrato válido no esquema oficial e sem diferença no YAML;
  - `tuning.py testar` deu 37/37, e `gerar_catalogo.py testar` passou;
  - `uso.json` sem e-mail nem usuário, só com agregados (R11);
  - os números de cada item estão acima. O `docs/validar_docs.py` passou.
  - **Não verificado:**
    - a coerência das versões dentro da carga, a partir de 05/12;
    - as Wikis das 4 visões recriadas do catálogo. Conferi o comentário e as tags, não a Wiki;
    - o custo em DBU desta rodada, que aparece no billing com atraso.
- **Docs atualizadas:** framework (P05, P40, P41 e P47) · quadro testado × falta testar · `tuning/README.md` ·
  backlog noturno · lições, trilha e playbook: nenhuma

### Conferência da manhã num comando: `carga_diaria/conferir_dia.py`
- **O que mudou:**
  - comando novo, só de leitura: `python3 carga_diaria/conferir_dia.py ler [AAAA-MM-DD]`. Ele lê:
    - a execução de `pos_venda_carga_diaria` do dia;
    - o campo `versoes` da saída da `gold_fato_snapshot` (C19);
    - o campo `lakebase` da saída da `ligar_dqx_studio` (L130);
    - a visão de agendamentos do DQX Studio: quantas tabelas avaliaram com sucesso depois das 06:30.
  - O comando dá um veredito por linha (ok, atenção ou falha), com o runbook ao lado. Termina com saída 0 só quando
    está tudo certo. O modo `testar` cobre 12 situações sem rede.
  - A rotina diária de `docs/07_SUSTENTACAO.md` ganhou o passo 0, que roda esse comando. O passo 4 deixou de aceitar o
    app `RUNNING` como prova, porque é o falso positivo da L130.
  - O passo do CI passou a se chamar "Tarefa 40 e conferência da manhã" e roda também o `conferir_dia.py testar`.
- **Por quê:** o próximo passo recomendado era ler, na carga de 05/12, os campos `versoes` e `lakebase`. O dono pediu
  para fazer o recomendado. Faltava um jeito de ler os dois campos sem abrir as saídas tarefa por tarefa.
- **Onde:** `carga_diaria/conferir_dia.py` (novo), `.github/workflows/ci.yml`, `docs/07_SUSTENTACAO.md` (seção 4),
  `carga_diaria/README.md` e `docs/INVENTARIO.md`.
- **Conferência:**
  - `python3 carga_diaria/conferir_dia.py testar`: 12 de 12 casos, entre eles:
    - Lakebase religado;
    - notebook 30 anterior ao C19 e notebook 40 anterior à L130;
    - versões incoerentes depois, carga falhada e dia sem carga;
    - Studio com 11 de 12, Studio respondendo 503, agendamentos pausados e trilha A;
  - `python3 carga_diaria/conferir_dia.py ler 2026-12-04`, no workspace e em 7,5 s, sem warehouse:
    - carga SUCCESS, início às 05:00, 16 min;
    - atenção: sem o campo `versoes`, porque às 05:00 ainda rodava o notebook 30 anterior ao C19;
    - atenção: sem o campo `lakebase`, porque ainda rodava o notebook 40 anterior à L130;
    - Studio com 12 de 12 tabelas avaliadas depois das 06:30;
    - saída 1. As duas atenções são as esperadas para a carga feita antes do deploy de 04/12;
  - **Não verificado:**
    - a leitura da carga de 05/12. Tentei agendar uma tarefa única para as 06:45 de 05/12, e o classificador de
      permissões do modo automático negou. A leitura fica para o dono ou para uma tarefa que ele crie;
    - o passo do CI no GitHub, que espera o push.
- **Docs atualizadas:** sustentação (rotina diária) · `carga_diaria/README.md` · lições, trilha, playbook e
  framework: nenhuma

### Coerência das versões medida na fato real: 0 incoerentes em 15,9 s (N35)
- **O que mudou:** nada no código nem no workspace. Foi rodada a medição do N35, que só lê, sobre o código da
  coerência das versões (C19). Esse código entrou na carga com o deploy de 04/12 sem ter sido medido antes (entrada
  abaixo).
- **Por quê:** o N35 só aceitava o deploy se a conferência e o MERGE coubessem em 5 min, e a carga de 05/12 é a
  primeira com a coerência. O dono pediu a medição ("Medir, commit e push").
- **Onde:** `pos_venda.gold.fact_pagamento_pendente_snapshot`, só leitura, no warehouse; `noturno/itens.json` (nota
  no N35); `docs/09_TESTADO_E_PENDENTE.md` e `docs/04_FRAMEWORK.md` (P05).
- **Conferência:**
  - `python3 carga_diaria/ensaios/coerencia_versoes.py medir`, às 07:10 de 04/12, conferiu as 34.026.469 linhas da
    fato. Nenhuma estava incoerente: 0 em `cliente_versao_sk` e 0 em `apolice_versao_sk`. A consulta levou 15,9 s;
  - em `carga_diaria/coerencia_versoes.py`, `garantir_coerencia` só roda o MERGE e a segunda conferência quando há
    linha incoerente. Com 0, a tarefa faz uma conferência só, dentro dos 5 min do N35;
  - **Não verificado:**
    - o tempo dentro da carga, que roda no compute serverless e não no warehouse. Começa em 05/12 e aparece no campo
      `versoes` da saída da `gold_fato_snapshot`;
    - o passo 2 do N35 (`rodar`, ensaio num schema temporário), que não foi pedido. O item continua aberto.
- **Docs atualizadas:** quadro testado × falta testar · framework (P05) · backlog noturno (N35) · lições, trilha e
  playbook: nenhuma

### Teste sem rede da tarefa 40 no CI; o deploy de 04/12 também levou o C19 à carga
- **O que mudou:**
  - **Teste no repositório e no CI:** `carga_diaria/ensaios/ligar_dqx_studio.py testar` roda o notebook 40 gerado com
    um cliente falso:
    - confere primeiro que o notebook é igual ao `NB_STUDIO` de `gerar_carga.py`, lido pela árvore sintática. O
      gerador não roda no CI, porque lê as colunas no Unity Catalog pela CLI;
    - roda 11 casos: os 8 do teste local de antes, mais o app subindo, a trilha inválida e a trilha B sem o app;
    - planta 5 defeitos no notebook, e cada um tem de reprovar algum caso: sem religar, máscara errada, sem
      reiniciar o app, sem esperar e endpoint ignorado.
  - O CI ganhou o passo "Tarefa 40, liga o DQX Studio e religa o Lakebase (L130, sem rede)" no job `verificacoes`.
  - **Achado sobre o deploy de 04/12:** a saída da tarefa `gold_fato_snapshot` da carga das 05:00 de 04/12 não tem o
    campo `versoes`, então ela rodou o notebook 30 antigo. O deploy feito para a tarefa 40 levou junto o que estava no
    código desde 02/12 (commit `1e2733f`): a coerência das versões no notebook 30 (C19) e as tags obrigatórias no job
    da carga, no `carga_setup` e no pipeline da silver. O N35 pedia medir e ensaiar antes e só fazer o deploy se a
    conferência e o MERGE coubessem em 5 min. Eu não conferi isso antes do deploy nem avisei o dono. A carga de 05/12
    é a primeira com a coerência das versões. O item N35 ganhou a nota e continua aberto.
- **Por quê:** o dono pediu o teste no CI ("Coloque o teste sem rede da tarefa 40 no CI e faça o recomendado"). O
  achado saiu da conferência dos 3 recursos atualizados no deploy.
- **Onde:** `carga_diaria/ensaios/ligar_dqx_studio.py` (novo), `.github/workflows/ci.yml`, `carga_diaria/README.md`,
  `noturno/itens.json` (nota no N35), `docs/04_FRAMEWORK.md` (P05 e P11), `docs/09_TESTADO_E_PENDENTE.md` e
  `docs/INVENTARIO.md`.
- **Conferência:**
  - `python3 carga_diaria/ensaios/ligar_dqx_studio.py testar`: gerado em dia, 11 de 11 casos e as 5 mutações pegas
    (por 4, 3, 2, 1 e 7 casos), com saída 0;
  - **o teste reprova o que deve**, em cópias numa pasta temporária, com saída 1:
    - fonte mudada sem gerar de novo: "o notebook 40 difere do NB_STUDIO";
    - o reinício do app tirado da fonte e do gerado: 2 casos reprovam;
  - as verificações do CI, aqui: varredura sem achado, compilação ok, o passo novo lido no YAML e
    `docs/validar_docs.py` ok;
  - `databricks bundle plan -t dev` da carga: 0 a criar, 0 a mudar, 0 a apagar. O workspace está igual ao código;
  - a carga das 05:00 de 04/12 (run `494305738265465`): a saída da `gold_fato_snapshot` tem `dias`, `fks`, `intervalo`
    e `linhas_no_intervalo`, sem `versoes`. Os jobs `pos_venda_carga_diaria` e `pos_venda_carga_setup` e o pipeline
    da silver têm agora as tags `cost_center`, `team`, `project` e `environment`;
  - **Não verificado:**
    - o passo novo rodando no GitHub, que espera o push;
    - a coerência das versões dentro da carga, a partir de 05/12. A medição foi feita depois, com o sim do dono
      (entrada acima).
- **Docs atualizadas:** framework (P05 e P11) · quadro testado × falta testar · `carga_diaria/README.md` · backlog
  noturno (N35) · lições, trilha e playbook: nenhuma

### Tarefa `ligar_dqx_studio` religa o Lakebase do Studio (L130)
- **O que mudou:**
  - na trilha B, a tarefa `40_ligar_dqx_studio` passou a ler o endpoint do Lakebase do Studio antes de ligar o app.
    Se a cota o desligou (`spec.disabled` ou `status.disabled`), ela o religa pela API REST
    (`PATCH /api/2.0/postgres/<endpoint>?update_mask=spec.disabled`) e espera até 10 minutos;
  - se o app já estava ativo, ela o reinicia (`stop` e `start`), porque o app que subiu sem banco fica em
    "setup is required";
  - sem religar em 10 minutos, ou com um endpoint que não existe, a tarefa falha e diz o que fazer;
  - a saída da tarefa ganhou o campo `lakebase`: `já ligado`, `religado` ou `não conferido`;
  - variável nova `lakebase_studio` no bundle da carga, vazia por padrão (não confere, R7). O target `dev` aponta
    para o endpoint `primary` do projeto `dqx-studio-db` (L106). A tarefa recebe o parâmetro `lakebase_endpoint`.
- **Por quê:** em 04/12 a tarefa subiu o app com o endpoint desligado desde a cota de 02/12, e a avaliação das 06:30
  ficaria sem banco (L130). O dono pediu a correção ("Sim, corrija").
- **Onde:** `carga_diaria/gerar_carga.py` (fonte do notebook), `carga_diaria/src/notebooks/40_ligar_dqx_studio.py`
  (gerado), `carga_diaria/databricks.yml` e `carga_diaria/resources/carga_diaria.job.yml`. No workspace, o job
  `pos_venda_carga_diaria`, com o `bundle deploy -t dev` feito em 04/12 com o sim do dono ("Deploy, commit e push").
- **Conferência:**
  - `python3 carga_diaria/gerar_carga.py`: só o notebook 40 mudou entre os gerados;
  - teste sem rede do notebook gerado, com um cliente falso, 8 de 8 casos. O script ficou fora do repositório:
    - Lakebase desligado e app ativo: religa, para e liga o app;
    - Lakebase desligado e app parado: religa e liga;
    - Lakebase ligado e app parado: só liga;
    - Lakebase ligado e app ativo: nada muda;
    - `lakebase_endpoint` vazio: nenhuma chamada ao Lakebase;
    - endpoint inexistente: falha citando a variável `lakebase_studio`;
    - endpoint que não religa: falha em 10 minutos citando o runbook 5.7, sem parar o app;
    - trilha A: não toca em nada;
  - o formato do `PATCH` foi conferido com uma chamada sem efeito no endpoint já ligado, em 04/12: a operação voltou
    concluída, e o endpoint seguiu `disabled: false` e `ACTIVE`;
  - `databricks bundle validate -t dev`: Validation OK. A tarefa `ligar_dqx_studio` resolve `trilha_dqx` = `B` e
    `lakebase_endpoint` = `projects/dqx-studio-db/branches/dqx/endpoints/primary`;
  - **deploy de 04/12:**
    - `bundle deploy -t dev`: 32 arquivos enviados e 3 recursos atualizados (o job da carga, o `carga_setup` e o
      pipeline da silver), nenhum criado nem apagado. O deploy também levou o que estava no código desde 02/12 e
      ainda não tinha ido ao workspace: a coerência das versões no notebook 30 (C19) e as tags obrigatórias (veja a
      entrada acima);
    - `jobs get` mostra a agenda das 05:00 `UNPAUSED` e a tarefa `ligar_dqx_studio` com os dois parâmetros acima;
    - o notebook 40 exportado do workspace é igual ao gerado;
  - **Não verificado:**
    - a tarefa religando o endpoint num job real. Espera um dia com o endpoint desligado pela cota. Até lá, a carga
      diária só prova o caso "já ligado";
    - se a identidade do job, que é quem faz o deploy e é dona do projeto Lakebase, tem permissão para o `PATCH`
      dentro do job.
- **Docs atualizadas:** lições (L130) · sustentação (runbook 5.7) · framework (P11) · quadro testado × falta testar
  (bloco de qualidade, seção 3 e "Em uma página") · Situação (avaliação contínua do Studio) · trilha e playbook:
  nenhuma

### DQX Studio religado e o registro lido: 70 modelos e 197 checagens (L130)
- **O que mudou:**
  - **Workspace, com o sim do dono:** o endpoint `primary` do Lakebase `dqx-studio-db` foi religado
    (`spec.disabled=false`) e o app `dqx-studio` foi reiniciado (runbook 5.7). Ele estava desligado desde que a cota
    acabou em 02/12 (L19).
  - **Registro lido, só com `GET`:**
    - 70 modelos aprovados, todos do domínio `pos_venda`;
    - 12 tabelas monitoradas e 197 checagens aplicadas;
    - em `/api/v1/rules`, 257 checagens aprovadas em 14 tabelas: as 197 do registro e 60 importadas pela API antiga.
  - **Deck "Pós-venda: entrega final":**
    - versão 52: de 194 para 197 checagens nos slides do fluxo de qualidade, de reaplicar e das skills. O rodapé do
      fluxo passou a "Registro de Regras em 04/12/2026: 70 modelos, 12 tabelas". As notas do fluxo diziam que as
      agendas ficam pausadas e ligam a pedido e passaram a dizer que nascem pausadas no bundle e estão ligadas desde
      24/11;
    - versão 53: o fechamento passou para 130 lições, com as contagens de 04/12.
  - **Deck "Pós-venda: apresentação para o time técnico":** o slide de números passou para 130 lições.
  - **Documentos:**
    - a P11 e `docs/05_SKILLS_E_GANHOS.md` passaram a 70 modelos e 197 checagens, com a data da leitura. A trilha
      (fase 7) guarda os números de 19/11 e não mudou;
    - lição nova L130;
    - novo sintoma no runbook 5.7;
    - a prova da P29 passou a 130 lições.
- **Por quê:** o dono pediu para ler o registro e acertar o número do DQX nos slides ("Leia o registro do Studio e
  acerte o número do DQX"). A leitura voltou 503 "DQX Studio setup is required" porque o Lakebase estava desligado, e
  o dono autorizou religar ("Sim, religue").
- **Onde:**
  - workspace: endpoint `projects/dqx-studio-db/branches/dqx/endpoints/primary` e app `dqx-studio`;
  - decks: `fluxo_qualidade.html`, `reaplicar.html`, `skills.html` e `fechamento.html` da entrega final, e
    `numeros.html` da apresentação técnica;
  - repositório: `docs/03_LICOES_APRENDIDAS.md`, `docs/04_FRAMEWORK.md`, `docs/05_SKILLS_E_GANHOS.md`,
    `docs/07_SUSTENTACAO.md` e `docs/INVENTARIO.md`.
- **Conferência:**
  - **antes:**
    - `postgres list-endpoints` mostrava `disabled: true`;
    - `apps get` mostrava o app `RUNNING`, com deploy das 05:15, feito pela tarefa `40_ligar_dqx_studio` da carga
      de 04/12 (SUCCESS às 05:00);
  - **depois:**
    - `get-endpoint` mostra `disabled: false`;
    - `GET /api/v1/registry-rules` responde 200;
    - `registro_studio.py agenda` mostra as 12 tabelas com `pausado=False` e a próxima execução às 06:30 de 04/12;
    - **avaliação das 06:30 de 04/12:** a visão de agendamentos do Studio (`/api/v1/schedules/overview`) mostra as 12
      tabelas com execução entre 06:30 e 06:33 e `run_status` `success`;
  - **decks:** as versões publicadas foram lidas de volta e são iguais, byte a byte, às cópias locais;
  - `python3 docs/validar_docs.py`: documentação ok, com 130 lições;
  - **Não verificado:**
    - a renderização dos decks;
    - o resumo da entrega final ainda cita "138 das 224 regras". É a medida de cobertura de 23/11, que pede um replay
      novo para ser refeita.
- **Docs atualizadas:** lições (L130) · sustentação (runbook 5.7) · framework (P11 e a prova da P29) ·
  `docs/05_SKILLS_E_GANHOS.md` · trilha e playbook: nenhuma

## 03/12/2026

### Terceira rodada da análise independente sobre o commit c2b62f6

- **O que mudou:** a revisão das melhorias retoma os cinco casos de 02/12 e acrescenta seis casos para triagem, com ensaios reproduzíveis e resultados locais.
- **Por quê:** distinguir a correção das chaves de versão da reconstrução de uma posição financeira e registrar os limites da descoberta, do avaliador e das verificações operacionais.
- **Onde:** [relatório de 03/12](../analise_independente/rodada_2026-12-03/README.md), três ensaios e suas saídas na mesma pasta.
- **Conferência:** os três ensaios reproduziram os casos descritos. Passaram 14 casos de coerência, 34 de descoberta, nove da Genie, 53 de painéis e 47 do contrato. As demais verificações constam no [registro de execução](../analise_independente/rodada_2026-12-03/VERIFICACAO.txt).
- **Docs atualizadas:** índice da análise independente, Situação e CHANGELOG.

### Deck da entrega final: contagens de regras de 02/12 (conformidade 27, catálogo 15)
- **O que mudou** no deck "Pós-venda: entrega final" (artefato do Claude, versão 51), em quatro slides:
  - **Governança:** o slide passou da sonda de 26/11 (28 regras) para a de 02/12 (27 regras no Free Edition).
    - 22 regras atendem, 3 estão em atenção e 2 são críticas (antes: 16, 10 e 2).
    - Notas por dimensão: LGPD, Tags e Otimização 100; Documentação 99,3; Atualização e uso 91,6; Plataforma 84,8;
      Confiança e estrutura 34,7. O título "Cinco de sete dimensões passam de 85%" continua valendo.
    - A nota de rodapé de Confiança e estrutura perdeu "o legado não foi depreciado": os 32 legados estão marcados
      como `deprecated` desde 02/12. As notas do apresentador contam a PLT05, os legados e o alerta da PLT06.
  - **Retroalimentação:**
    - o catálogo passou de 14 para 15 regras (a `evento_repetido`, de 02/12);
    - o cartão da triagem dizia "69 semanas × regra esperando a primeira triagem" e passou a "triadas na primeira
      fila, em 30/11", como já dizia o slide de decisões;
    - rodapé e notas acompanharam.
  - **Fluxo de observabilidade** e **skills:** de 28 para 27 regras de conformidade. O rodapé do fluxo ganhou
    "regras de 02/12/2026".
- **Por quê:** a entrada logo abaixo deixou registrados os slides com contagens de regras antigas, e o dono pediu a
  correção ("Atualize as contagens de regras nos outros slides").
- **Onde:** só os arquivos `governanca.html`, `retroalimentacao.html`, `fluxo_observabilidade.html` e `skills.html`
  do deck. O repositório só registra.
- **Conferência:**
  - **publicação:** aceita como versão 51, em modo patch, sobre a 1796349562-eca1. Os quatro arquivos lidos de volta
    são iguais, byte a byte, às cópias locais;
  - **regras do formato**, por script nos 24 slides publicados: id igual ao nome do arquivo, nota do apresentador
    como último elemento e nenhum texto abaixo de 24 px. O slide mais cheio tem 80 elementos;
  - **fontes dos números:**
    - situação por regra da sonda de 02/12: `conformidade/conferencia.json` (27 regras, 10.525 verificações), a
      mesma da Situação de `docs/README.md`;
    - dimensão de cada regra: `historicos/2026-12-01/historico.csv`;
    - nota por dimensão: 100 × conformes ÷ verificações, a conta de `gerar_conformidade.py`. A mesma conta sobre o
      histórico de 26/11 reproduz quatro das sete notas do slide antigo (LGPD, Tags, Documentação 98,5 e Plataforma
      78,7). As outras três diferem (Otimização, Atualização e uso, Confiança e estrutura), provavelmente porque o
      slide usou outra sonda do mesmo dia, "depois de tags, certificação e frescor", que não ficou no histórico;
    - catálogo com 15 regras: `regras/catalogo/README.md`;
    - triagem: entrada de 30/11 (`v_triagem_pendente` de 69 linhas para 0) e as 47 triagens de 30/11 em
      `historicos/2026-12-01/triagem_regras.csv`;
  - **Não verificado:**
    - a renderização: o dono vê o deck no app;
    - o total de regras do DQX Studio. Três slides dizem "194 checagens" (fluxo de qualidade, reaplicar e skills) e o
      resumo diz "224 regras". O repositório tem três números: 194 checagens aprovadas em 19/11, 224 regras na
      cobertura de 23/11 (`dqx_studio/demo/ROTEIRO.md`) e 260 entradas nos 14 arquivos de
      `dqx_studio/regras/checks/`. O número de hoje está no registro do Studio, que não foi lido.
- **Docs atualizadas:** nenhuma

### Deck da entrega final: fechamento com 48 práticas e 129 lições
- **O que mudou:**
  - No deck "Pós-venda: entrega final" (artefato do Claude, versão 50), o slide de fechamento passou de 43 para 48
    práticas e de 113 para 129 lições, no número e nas notas do apresentador. As 31 fases não mudaram.
  - O rodapé do slide passou de "24/11/2026" para "contagens de 03/12/2026".
- **Por quê:** a entrada da P48, logo abaixo, deixou registrado que o deck ainda citava as contagens antigas. O dono
  pediu a correção ("Sim, atualize").
- **Onde:** só o arquivo `project/slides/fechamento.html` do deck. O repositório só registra.
- **Conferência:**
  - **publicação:** aceita como versão 50, em modo patch, sobre a 1796234249-d554;
  - **arquivo publicado:** lido de volta, com 48, 31 e 129 nos números e nas notas;
  - **números:** `python3 docs/validar_docs.py` dá 48 práticas, 129 lições e 31 fases;
  - **Não verificado:**
    - a renderização: o dono vê o deck no app;
    - os outros slides. São fotos datadas no rodapé e não mudaram, e dois números já ficaram para trás:
      - o catálogo de regras tem 15 regras desde a `evento_repetido` (C13); o slide da retroalimentação, foto de
        26/11, diz 14;
      - a conformidade tem 27 regras no Free Edition (a PLT05 só entra fora dele); os slides de governança (foto de
        26/11), do fluxo de observabilidade (foto de 23/11) e das skills (sem data) dizem 28.
- **Docs atualizadas:** nenhuma

### Quadro testado × falta testar e o campo "Não verificado" em toda prática
- **O que mudou:**
  - Novo [quadro testado × falta testar](09_TESTADO_E_PENDENTE.md). Ele junta num só lugar o que já foi testado e o
    que falta, com o motivo de cada pendência: cota, sim do dono, negócio, segredos do CI, Windows, base real ou
    pessoas. Tem quatro partes:
    1. por bloco (20 blocos);
    2. por etapa do spec de outra base (E0 a E8 e o fechamento); o spec nunca rodou inteiro numa base real (C08);
    3. por prática (22 práticas com algo em aberto);
    4. como manter.
  - Toda prática do framework ganhou o campo **Não verificado** na prova. Nas 48 práticas, 22 têm pendência e 26
    dizem "nada em aberto". O "Não provado" da P43 e a frase solta da P39 passaram para o campo.
  - O validador da documentação ganhou duas checagens:
    - toda prova tem o campo **Não verificado**;
    - toda prática com pendência está na seção 3 do quadro, e só ela.
  - O quadro foi ligado no README, no AGENTS.md (nova linha em "Onde está cada resposta" e novo passo 5 em "A cada
    mudança"), no `docs/README.md` (O que ler, Como manter e Situação), no playbook (Módulos), no passo a passo do
    spec e no manual do cliente.
  - Duas correções que a montagem do quadro achou, feitas no manual do cliente e nas três apresentações do cliente,
    da diretoria do cliente e do time técnico:
    - a conferência diária do contrato está pronta no código, mas a tarefa `contrato` da sonda ainda não foi para o
      workspace e espera o sim do dono para o deploy; o texto dizia que a sonda já conferia o contrato;
    - num dia sem cota, nem o alerta das 06:20 roda (L125, 03/12); o texto dizia que o time é sempre avisado. Quem
      pega esse dia é a conferência diária do time (`docs/07_SUSTENTACAO.md`).
- **Por quê:** o dono perguntou se os passos, o framework e o README explicavam o que já foi testado e o que falta
  testar. A resposta era não: as pendências estavam espalhadas pelo backlog, pela Situação e por algumas provas, sem
  um lugar que juntasse tudo. O dono pediu o quadro ("Sim, monte o quadro testado × falta testar").
- **Onde:** `docs/09_TESTADO_E_PENDENTE.md` (novo), `docs/04_FRAMEWORK.md`, `docs/validar_docs.py`, `README.md`,
  `AGENTS.md`, `docs/README.md`, `docs/02_PLAYBOOK.md`, `specs/aplicar-base-bruta/PASSO_A_PASSO.md`,
  `docs/08_MANUAL_DO_CLIENTE.md` e `docs/INVENTARIO.md`. As apresentações foram republicadas no Claude, ainda privadas
  do dono. Nada mudou no workspace.
- **Conferência:**
  - `python3 docs/validar_docs.py`: documentação ok, com as checagens "toda prova diz o que não foi verificado" e
    "toda prática com pendência no quadro testado × falta testar, e só ela: 22 com pendência";
  - teste negativo numa cópia do repositório:
    - tirar o campo da P01 fez falhar a primeira checagem (`sem o campo: ['P01']`);
    - trocar a P01 pela P04 no quadro fez falhar a segunda (`fora do quadro: ['P04']; sem pendência no framework:
      ['P01']`);
    - a cópia foi apagada depois;
  - as pendências do quadro saíram do backlog do loop (`noturno/itens.json`, estados `aberto`, `aguardando_dono` e
    `aguardando_gatilho`), da Situação de `docs/README.md` e das provas do framework;
  - **não verificado:**
    - a leitura do quadro pelo dono;
    - se cada "nada em aberto" está certo: o critério foi não haver item aberto no backlog nem na Situação em
      03/12/2026, e uma prática pode ter um teste nunca registrado;
    - a revisão das apresentações republicadas na tela.
- **Docs atualizadas:** framework (campo Não verificado nas 48 práticas) · playbook (Módulos) · `docs/README.md` (O que
  ler, Como manter, Situação) · README · AGENTS.md · passo a passo do spec · manual do cliente · trilha e lições:
  nenhuma

### Entrega por público: manual e playbook do cliente e três apresentações (P48)
- **O que mudou:**
  - Novo [manual e playbook do cliente](08_MANUAL_DO_CLIENTE.md), para a área dona do dado (assumida como o financeiro
    do pós-venda). Parte 1, manual de uso: produtos, os quatro fatos, como ler os números, por que confiar e até onde,
    quando o dado chega, dado pessoal. Parte 2, playbook: papéis, ritos, classificação das falhas, como pedir mudança e
    reportar problema, o que espera a resposta do cliente e onde aprender mais.
  - Três apresentações novas no Claude, privadas do dono: "Pós-venda: seus produtos de dados" (cliente, 11 slides),
    "Pós-venda: visão para a diretoria" (diretoria do cliente, 9 slides) e "Pós-venda: apresentação para o time
    técnico" (11 slides). A diretoria de dados segue com "Pós-venda: entrega final".
  - Prática nova P48 (entrega por público), com linha no mapa de gatilhos e no diagrama do framework; as contagens
    passaram para 48 práticas no README, no AGENTS.md e em `docs/README.md`.
  - Correção de passagem: `docs/README.md` dizia 12 runbooks; o manual de sustentação tem 13 (5.1 a 5.13).
- **Por quê:** o dono perguntou se o framework entrega documentação e Wiki, apresentações para o time técnico, para o
  cliente, para a diretoria de dados e para a diretoria do cliente, e um manual de uso para o cliente. A auditoria
  mostrou que só a documentação técnica, a Wiki e a apresentação da diretoria de dados existiam; o dono pediu as que
  faltavam ("Sim, crie todas").
- **Onde:** `docs/08_MANUAL_DO_CLIENTE.md`, `docs/04_FRAMEWORK.md` (P48), `docs/README.md` (O que ler e Situação),
  `README.md`, `AGENTS.md` ("Ordem de leitura" e "Onde está cada resposta") e `docs/INVENTARIO.md`. Nada mudou no
  workspace. As apresentações são citadas pelo título, sem link, porque o repositório é público.
- **Conferência:**
  - `python3 docs/validar_docs.py`: documentação ok, com 48 práticas sem buraco, a P48 no mapa de gatilhos, 129
    lições, 31 fases, contagens afirmadas iguais às reais e links relativos resolvendo;
  - apresentações conferidas por script nos arquivos publicados: nenhum texto abaixo de 24 px, no máximo 50 elementos
    por slide, a nota do apresentador como último elemento de cada slide e o id do slide igual ao nome do arquivo;
  - os números dos slides e do manual saíram dos documentos do repositório (Situação de `docs/README.md`, FinOps,
    sustentação, catálogo de regras, contrato e a entrada de C22, logo abaixo), citados no rodapé de cada slide;
  - **não verificado:** a revisão das apresentações na tela e a leitura pelo cliente e pelas diretorias. A
    apresentação "Pós-venda: entrega final" ainda cita as contagens antigas (43 práticas e 113 lições) e não foi
    mudada.
- **Docs atualizadas:** framework (P48) · `docs/README.md` (O que ler, Situação) · README · AGENTS.md · trilha,
  playbook e lições: nenhuma

### Cota de 02/12: o dia 03/12 ficou sem carga e sem sonda (C22, C25)
- **O que mudou:**
  - C25 fechado. O dono refez o login do perfil `dbx-workshop` no Mac, e a CLI voltou a ler o workspace.
  - C22 com o diagnóstico, ainda com o dono. Nenhum job do workspace rodou depois de 02/12 07:30: nem a carga das
    05:00 nem a sonda das 06:45 de 03/12. As duas agendas seguem `UNPAUSED` em `America/Sao_Paulo`. É o efeito da
    cota esgotada desde 02/12 21:05 (L125): a agenda não cria execução, nem com falha.
  - Inventário gerado de novo, com a seção do workspace. Na entrada de baixo ele tinha ficado para depois do login.
- **Por quê:** fechar a pendência do login e deixar registrado o que falta para o dia 03/12. Falta a cota voltar e o
  dono decidir o backfill (runbook 6 de `docs/07_SUSTENTACAO.md`, L103).
- **Onde:** `noturno/itens.json`, `noturno/BACKLOG.md` e `docs/INVENTARIO.md`. Nada mudou no workspace.
- **Conferência** (só API, sem warehouse):
  - `databricks warehouses get`: warehouse `STOPPED`, com o login aceito.
  - `databricks jobs list-runs` da carga: a última execução foi em 02/12 05:00, `SUCCESS`, 17,1 min. Antes dela,
    01/12 (13,9 min), 30/11 (14,5) e 29/11 (14,6). Nenhuma em 03/12.
  - `databricks jobs list-runs` da sonda: a última execução foi em 02/12 06:45, `SUCCESS`, 11,1 min. Nenhuma em 03/12.
  - `jobs get` das duas: agenda `UNPAUSED`.
  - `docs/gerar_inventario.py`: 146 linhas, com a seção "Workspace". A diferença para a versão das 08:42 é só a hora.
  - Não rodei o `SELECT 1` do runbook 5.2. Ele não gasta nada com a cota esgotada, mas, se a cota tiver voltado, liga
    o warehouse (auto-stop de 10 min). Fica para o sim do dono, junto com o backfill.
- **Docs atualizadas:** nenhuma (só o backlog e o inventário).

### Loop noturno vai para a nuvem: preparo da máquina e hora de Brasília (C23, L129)
- **O que mudou** (decisão do dono no C23: o loop roda na nuvem):
  - **`noturno.py nuvem`**, comando novo. Deixa a máquina da tarefa da nuvem como o Mac e diz o que falta, em JSON,
    sem imprimir segredo nem o usuário do workspace:
    - instala a CLI v1.28.0 da release oficial, com o SHA-256 conferido no `SHA256SUMS`;
    - monta o perfil `dbx-workshop` a partir de `DATABRICKS_HOST` e `DATABRICKS_TOKEN`, num arquivo 600;
    - instala `pyyaml` e `jsonschema`;
    - testa o workspace, o `gh`, o ensaio do push no `main` e o PyPI.

    `bloqueia_noite` lista o que impede a noite de chegar ao `main` conferida (`gh`, push, bibliotecas). No Mac, o
    comando não troca nada do que já existe.
  - **Hora de Brasília:** `agora()` usa `America/Sao_Paulo` (`FUSO`), e não o relógio da máquina. Na nuvem o relógio
    é UTC: uma rodada atrasada às 08:00 UTC (05:00 em Brasília, a hora da carga) passaria como rodada manual (L129).
  - **Roteiro:** o PROMPT aceita o clone da nuvem, roda o `nuvem` no preparo e diz o que fazer se o push no `main` for
    recusado (branch `noturno/AAAA-MM-DD`, e o merge espera o dono).
  - **Tarefa:** a [TAREFA_AGENDADA](../noturno/TAREFA_AGENDADA.md) traz a tarefa da nuvem, com os segredos, a rede, o
    teste, a ligação e o prompt. A do Mac fica de reserva até a da nuvem passar no teste.
  - **Autonomia:** a exceção do AGENTS.md passa a citar a tarefa da nuvem. A janela, o teto e as proibições não mudaram.
  - **Backlog:** C23 em andamento; C25 novo (p1). O login OAuth do perfil `dbx-workshop` no Mac venceu ("refresh token
    is invalid"), e só o dono refaz: `databricks auth login --profile dbx-workshop`.
- **Por quê:** das 4 rodadas no Mac, só a de 30/11 trabalhou. Pelo `pmset -g log`, de 30/11 a 03/12 a tampa fechou
  entre 23:28 e 23:45, na bateria, e o Mac só abriu de novo entre 06:42 e 07:06. A tarefa disparou no despertar de
  manutenção, no horário proibido (L117, L124).
- **Onde:**
  - `noturno/noturno.py`, `noturno/PROMPT.md`, `noturno/TAREFA_AGENDADA.md`, `noturno/README.md`;
  - `noturno/itens.json` e `BACKLOG.md`;
  - `AGENTS.md`, `docs/03_LICOES_APRENDIDAS.md` (L129), `docs/04_FRAMEWORK.md` (129 lições), `docs/README.md`.

  Nada mudou no workspace nem nas tarefas agendadas.
- **Conferência:**
  - `noturno.py testar`: 5 de 5 do preflight e 9 de 9 da nuvem. Entre eles, "08:00 UTC é horário proibido" e "com o
    relógio em UTC, seria rodada manual".
  - `noturno.py checar`: 15 de 15 no Mac. Também 15 de 15 num clone novo do GitHub, com a pasta pessoal vazia e
    `TZ=UTC` (sem `specs/.local`).
  - `nuvem` simulado nesse clone:
    - a CLI v1.28.0 baixada e com o SHA-256 conferido;
    - `agora` às 09:59-03:00 com o relógio às 12:59 UTC;
    - com segredos falsos, perfil criado em 600, sem o token na saída;
    - faltam, como esperado fora da nuvem: o workspace, o `gh` e o push.
  - `nuvem` no Mac: não trocou nada; `gh`, push de ensaio, Python e PyPI ok; o workspace falhou pelo login vencido
    (C25).
  - **Não verificado:** a máquina da nuvem de verdade (rede, `gh`, regra de push no `main`). É o teste da
    TAREFA_AGENDADA, depois dos segredos.
  - **Inventário não regenerado:** sem o login do workspace (C25), o `gerar_inventario.py` perde a seção do workspace.
    A parte local não mudou (só a hora), então ficou a versão das 08:42.
- **Docs atualizadas:** lições (L129) · framework (contagem) · Situação · plano, roteiro e tarefa do loop

### Pendências de 03/12 no backlog do loop noturno
- **O que mudou** (pedido do dono): as pendências do dia entraram em `noturno/itens.json` (e no `BACKLOG.md` gerado):
  - **N36** (B, prioridade 2): rodar o `uso` do tuning nas 3 origens e o `recomendar`, e confirmar se a posição das
    colunas começa em 0 ou em 1 (L127). O dono aprovou o `uso` em 03/12; `publicar` e deploy ficam de fora;
  - **C20**: publicar `pos_venda.tuning` e fazer o deploy do painel do tuning, com o sim do dono;
  - **C21**: rodar o `conferir` dos painéis (P46);
  - **C22**: conferir as execuções de 03/12 da carga e da sonda e decidir o backfill (G6, L125);
  - **C23**: decidir como o loop roda (L124);
  - **C24**: os 214 widgets sem `fields` dos painéis de observabilidade, com o dono do bundle.
  - Os 3 itens que o coletor criaria a partir do "Pendente com o dono" de 03/12 (`CL-56ea315f`, `CL-a6760319` e
    `CL-58c857b2`) entraram como descartados, cobertos pelos de cima, para não duplicar.
- **Por quê:** a cota esgotada (L125) impediu o `uso` hoje; no backlog, o loop roda o N36 na primeira noite com cota.
- **Onde:** `noturno/itens.json` e `noturno/BACKLOG.md`. Nada mudou no workspace.
- **Conferência:** `noturno.py backlog proximo` lista o N36 em 4º lugar entre os 8 da noite; C20 a C24 estão em
  `aguardando_dono`; `noturno.py testar` passou.
- **Docs atualizadas:** backlog do loop · nenhuma outra

### Tuning das tabelas largas: colunas fora da janela de estatística do Delta (P47, L127, L128)
- **O que mudou** (pedido do dono: usar a análise de uso de colunas nas tabelas de origem com mais de 32 colunas, porque
  as colunas depois da 32ª não têm estatística e podem deixar a consulta lenta; um módulo de tuning e performance):
  - **`tuning/tuning.py`**, módulo novo:
    - `inventario` (só API, N0): regime da janela (fixa, otimização preditiva, lista própria ou todas), colunas fora,
      chaves de clustering sem estatística e struct antes da janela;
    - `uso` (warehouse, com o sim do dono): SQL sobre `system.query.history` que tira comentários e literais e devolve
      só agregados (R11): uso de cada coluna em filtro, junção e agrupamento, e poda e p95 por tabela;
    - `recomendar`: regras T0 a T7, com a lista de estatística conservadora e o `ANALYZE`, a conferência da otimização
      preditiva, liquid clustering, reordenação como alternativa e a mudança no código quando a tabela é de pipeline;
    - `comparar` (antes e depois), `publicar` (`pos_venda.tuning`, por coleta, com as tags obrigatórias), `painel`
      ("pos_venda · Tuning e performance", bundle `tuning/`) e `testar` (37 casos);
    - numa base real, relatório com apelidos em `specs/<apelido>/` e nomes reais só em `specs/.local/tuning/<apelido>/`
      (R10).
  - Triagem do notebook e do painel que o dono trouxe (L41, L127). Ficou a ideia: ranking por uso, com pesos. Três
    pontos foram corrigidos:
    - o `ALTER` listava só as colunas de fora e tiraria a estatística das outras e das chaves de clustering;
    - a janela era contada a partir de 1;
    - o nome da tabela era achado por `instr`, sem limite de palavra.
  - **`governanca/paineis.py`** (P46): a largura da grade sai da página. São 12 colunas com `GRID_V1` e 6 nos painéis
    antigos, sem a marca e sem widget depois da coluna 6 (L128). Mais 2 testes.
  - **`governanca/analisar_origens.py`**: a regra SKIPPING conta a posição a partir da menor posição da tabela (0 ou 1).
  - Spec 2.6 (§ 12 e T0.6), passo a passo, guia 06, playbook (M2 e a matriz), prática P47, lições L127 e L128, AGENTS,
    README, Situação e um passo novo no CI (`tuning.py testar`, e o bundle `tuning` na validação).
- **Por quê:** numa origem larga, a data ou a chave mais filtrada pode estar depois da 32ª coluna. Sem estatística,
  nenhuma consulta poda arquivo nela. Pôr estatística em tudo encarece a escrita; a decisão precisa do uso medido e do
  dono da tabela (a origem é só leitura, R1).
- **Onde:** `tuning/` (`tuning.py`, `README.md`, `databricks.yml`, `resources/tuning.yml`, `src/`, `pos_venda/`),
  `governanca/paineis.py`, `governanca/paineis/CHECAR.md` e `checar.json`, `governanca/analisar_origens.py`,
  `.github/workflows/ci.yml`, `specs/aplicar-base-bruta/` (`SPEC.md`, `PASSO_A_PASSO.md`, `modelos/TAREFAS.md`), `docs/`
  (`02_PLAYBOOK.md`, `03_LICOES_APRENDIDAS.md`, `04_FRAMEWORK.md`, `06_GUIA_BASE_BRUTA.md`, `README.md`), `AGENTS.md` e
  `README.md`. Nada mudou no workspace.
- **Conferência:**
  - `python3 tuning/tuning.py testar`: 37 de 37 (regimes, posição de 0 ou de 1, limpeza do texto, papel da coluna, nome
    de tabela com limite, SQL só com agregados, regras T0 a T7, comparação, publicação idempotente e o painel);
  - `inventario --ensaio`, pela API e sem warehouse: as 3 origens do pos_venda (`fonte.apolices`,
    `landing.pagamentos_pendentes_one_table` e `bronze.pagamentos_pendentes_eventos`) têm 74, 91 e 97 colunas, com 166
    colunas fora da janela. As 3 são gerenciadas, com otimização preditiva e `CLUSTER BY AUTO`. `recomendar` deu 3
    recomendações "a medir" (T0); o `uso` escreveu o SQL (3 tabelas, 262 colunas);
  - `tuning.py painel` e `paineis.py checar`: 5 painéis, 0 erros, 0 avisos e 11 dicas (o novo, sem Genie);
    `paineis.py testar`: 53 de 53. O painel do dono deu 12 erros (7 datasets com `catálogo.schema.tabela` e 5 tabelas
    na versão 1), 7 avisos (6 contadores com altura 2 e a paleta) e 1 dica; sem a correção da grade, daria lacuna em
    todas as linhas;
  - `databricks bundle validate -t dev` em `tuning/`: ok;
  - `docs/validar_docs.py`: ok;
  - **não verificado:** o `uso --executar` (o SQL não rodou no warehouse; a heurística foi testada em Python, com os
    mesmos padrões), o `publicar` e o deploy do painel. Os três gastam cota ou mudam o workspace e esperam o sim do dono.
- **Pendente com o dono:** rodar o `uso --executar` quando a cota voltar; depois, `recomendar`, `publicar` e o deploy
  do bundle `tuning`.
- **Docs atualizadas:** framework (P47, P46) · lições (L127, L128) · playbook (M2, matriz) · spec 2.6 (§ 12, T0.6,
  passo a passo) · guia 06 · AGENTS · README · Situação · inventário

### Painéis validados em três portões: boas práticas, publicação, dado e consulta (P46, L126)
- **O que mudou** (pedido do dono: o framework tem que validar que os painéis seguem as boas práticas, têm dado e não
  têm erro na consulta):
  - **`governanca/paineis.py`**, um validador para todos os painéis, achados pelos bundles (`resources.dashboards`):
    - `checar` (sem rede, no CI): 10 erros de estrutura e 14 regras de boa prática. Os erros são versão do widget,
      campo sem par, dataset inexistente, linhas que se juntam, sobreposição, nome de 3 partes e mais de um comando. As
      boas práticas são tema e cores de `marca.json`, título, cabeçalho, KPI no topo, eixo único, dataset sem uso,
      lacuna na grade, camada bruta, Genie ligada e `SELECT *`;
    - `api` (sem warehouse): publicado, fora da lixeira, com credenciais embutidas, catálogo e schema do bundle em cada
      dataset e sem deriva em relação ao repositório. Roda o `checar` no JSON implantado; `--todos` olha o workspace
      inteiro;
    - `conferir` (warehouse, com o sim do dono): `count(*)` de cada dataset (erro se vazio), `DESCRIBE QUERY` para as
      colunas que os widgets usam e `EXPLAIN` da consulta de cada widget; `--executar-widgets` confere widget vazio,
      percentual fora de 0 a 1 e mais de 8 categorias na cor. Para na cota (L125);
    - `testar`: 51 casos sem rede.
  - Relatórios em `governanca/paineis/` (`CHECAR.md`, `API.md`, `API_TODOS.md` e os JSON), só com nomes, códigos e
    contagens; o prefixo "[dev <usuário>]" sai do nome.
  - Spec 2.5: o critério do E6 e a verificação do T6.3 exigem 0 erros nos três portões; passo a passo, playbook (M8),
    prática P46, lição L126, AGENTS (onde está a resposta e fonte × gerado) e um passo novo no CI.
- **Por quê:** cada gerador tinha a sua conferência, com regras diferentes, e nada olhava o painel publicado nem o dado.
  O painel podia passar na estrutura e abrir com widget em branco ou consulta quebrada.
- **Onde:** `governanca/paineis.py`, `governanca/paineis/`, `.github/workflows/ci.yml`, `specs/aplicar-base-bruta/`
  (`SPEC.md`, `PASSO_A_PASSO.md`, `modelos/TAREFAS.md`), `docs/02_PLAYBOOK.md`, `docs/03_LICOES_APRENDIDAS.md`,
  `docs/04_FRAMEWORK.md`, `AGENTS.md`, `README.md` e `docs/README.md`. Nada mudou no workspace.
- **Conferência:**
  - `python3 governanca/paineis.py testar`: 51 de 51;
  - `checar` nos 4 painéis do repositório: 0 erros, 0 avisos e 10 dicas. Uma cópia estragada da diretoria deu 8 erros
    (versão, linha que se junta, sobreposição e 5 campos sem par);
  - `api` (Lakeview, sem warehouse): os 4 publicados, com credenciais embutidas, catálogo e schema do bundle e iguais ao
    repositório;
  - `api --todos`: 44 painéis, 0 erros e 859 avisos. A primeira rodada deu 1.058 erros em 40 painéis de fora e foi
    calibrada (L126): `system.*` deixou de contar como nome a corrigir; dataset com nomes completos não precisa de
    catálogo; versão, campo sem par e nome de 3 partes nos painéis de fora viraram "confirmar na tela"; a deriva
    compara o SQL inteiro. Em 22 dos 28 painéis `[Observabilidade]`, 214 widgets têm a consulta sem `fields`;
  - varredura dos relatórios: nenhum e-mail, caminho de usuário ou token;
  - **não verificado:** `conferir` no warehouse (cota esgotada desde 02/12, L125; e gasta cota, pede o sim do dono).
- **Pendente com o dono:** rodar o `conferir` quando a cota voltar. Os 214 widgets sem `fields` dos painéis de
  observabilidade são do bundle que só se lê.
- **Docs atualizadas:** framework (P46, P22) · lições (L126) · playbook (M8) · spec 2.5 (E6, T6.3, passo a passo) ·
  AGENTS · README · Situação · inventário

### A noite e a manhã sem execução: loop no despertar de manutenção e cota que não voltou (L124, L125)
- **O que mudou:** só documentação e uma mensagem de erro; nada no workspace.
  - **L124:** o loop começou às 05:52 (02/12) e às 05:43 (03/12) e parou no preflight. Nas duas noites, o Mac entrou
    em "Clamshell Sleep" na bateria (23:28 e 23:24). A tarefa dispara no despertar de manutenção que o macOS faz
    sozinho, por volta das 05:45, que cai na faixa proibida. Em 03/12, o clone também tinha mudanças sem commit.
  - **L125:** a cota esgotada às 21:05 de 02/12 não voltou à meia-noite UTC. Em 03/12, nenhuma agenda do workspace
    criou execução (carga, sonda e jobs de observabilidade), sem falha registrada, e os alertas não avaliam desde a
    tarde de 02/12. A documentação do Free Edition não diz a hora da renovação.
  - **Correções:** a L01, o runbook 5.2, a trilha (fase 0), o playbook e o plano do loop deixam de prometer a
    meia-noite UTC. A mensagem do `regras/uc.py` (e da cópia no portão da carga, regenerada) diz para conferir com
    `SELECT 1`.
- **Por quê:** o dono pediu para investigar por que o loop começa às 05:4x. A investigação achou também a carga de
  03/12 sem execução, e a regra da L01 não se confirmou.
- **Onde:** `docs/03_LICOES_APRENDIDAS.md`, `docs/07_SUSTENTACAO.md`, `docs/01_TRILHA_DE_APRENDIZAGEM.md`,
  `docs/02_PLAYBOOK.md`, `noturno/README.md`, `regras/uc.py` e `carga_diaria/src/portao_regras/uc.py`.
- **Conferência:**
  - `pmset -g log`: "Clamshell Sleep" na bateria às 23:28 (01/12) e às 23:24 (02/12); `DarkWake ... rtc/Maintenance`
    às 05:52:23 e às 05:43:27, colados no início de cada rodada da tarefa (`list_task_runs`, 05:52:24 e 05:43:29);
  - `databricks jobs list-runs`: a última execução da carga é de 02/12, 05:00, e a da sonda, de 02/12, 06:45; as duas
    agendas estão UNPAUSED. Os jobs de observabilidade também param em 02/12, e os alertas, na tarde de 02/12;
  - `sql_util.executar("SELECT 1")` às 07:43 de 03/12: `CotaEsgotada` em 1 s; o warehouse continua STOPPED;
  - página de limites do Free Edition (atualizada em 16/11/2026): resto do dia e, em casos extremos, resto do mês;
    nenhuma hora de renovação;
  - `docs/validar_docs.py` sem falha.
- **Pendente com o dono:** como o loop deve rodar (tomada e tampa aberta, outra janela ou nuvem) e o backfill de
  03/12 quando a cota voltar (G6).
- **Docs atualizadas:** lições (L01, L124, L125) · sustentação (runbook 5.2) · trilha (fase 0) · playbook ·
  `noturno/README.md` · inventário

## 02/12/2026

### Linhagem da base e o que já existe a partir dela: assessment, gerar novo e comparar, ou do zero (P45, L123)
- **O que mudou** (pedido do dono: ao apontar uma base, ver a linhagem e os fatos e dimensões já criados a partir dela;
  oferecer um assessment do que melhorar ou gerar tudo novo e comparar fatos, dimensões e Genie):
  - **`governanca/linhagem_base.py`**, só com a API do Unity Catalog e da Genie (sem warehouse, serve no N0):
    - `verificar`: segue a linhagem a jusante em níveis (até 6), sem repetir nó, e classifica cada tabela como fato,
      dimensão ou ponte, com selo [UC] (chaves declaradas) ou [hipótese] (nome); liga os espaços Genie que usam esses
      ativos e, se há modelo, mostra as opções A, B e C;
    - `avaliar` (A): cada fato, dimensão e ponte contra P02, P05, P06, P08, P13, P14, P15, P18 e P35, com o "como" de
      cada falta, e as perguntas ao dono do que metadado não mostra;
    - `comparar` (B): pares pelo papel e pelas colunas, diferenças de coluna, tipo, PK e FK, SQL de paridade só com
      agregados (`--executar` roda no warehouse) e a Genie medida nas mesmas perguntas de avaliação. Com
      `--existente`, o schema inteiro entra, e o que vem de outra fonte fica marcado;
    - nome real fora do Git (R10): a base precisa estar no mapa local, e os ativos achados ganham apelido em
      `specs/.local/ativos_<apelido>.yml`, que `governanca/apelidos.py` passou a juntar ao mapa.
  - **Spec 2.4:** § 14, o G0 com a escolha do dono (D-007), a tarefa T0.0b e a comparação no T3.7 e no T6.2 (só na
    opção B); passo a passo, guia 06 e o prompt `/aplicar-base-bruta` com o novo passo.
  - **Framework:** prática P45 e lição L123; CI roda `linhagem_base.py testar`.
- **Por quê:** quem aponta uma base de trabalho quase nunca tem terreno vazio. Reconstruir sem olhar deixa dois
  modelos, dois custos e duas respostas para a mesma pergunta; o assessment é a entrada mais barata (só API).
- **Onde:** `governanca/linhagem_base.py`, `governanca/apelidos.py`, `specs/aplicar-base-bruta/` (SPEC, PASSO_A_PASSO,
  `modelos/TAREFAS.md` e `modelos/DECISOES.md`), `specs/ensaio_pos_venda_linhagem/`, `.github/prompts/`,
  `.github/workflows/ci.yml`. Nada foi criado nem mudado no workspace.
- **Conferência:**
  - `python3 governanca/linhagem_base.py testar`: 22 de 22, também sem o CLI no PATH; `apelidos.py testar` ok;
  - ensaio no pos_venda (`--ensaio`), pela API, com a cota esgotada:
    - `verificar pos_venda.bronze.pagamentos_pendentes_eventos`: 66 ativos a jusante (2 fatos, 7 dimensões, 1 ponte,
      4 metric views, 39 views e 13 outras tabelas), 3 espaços Genie, 6 jobs, 7 notebooks, 2 painéis e 1 pipeline,
      em 51 s;
    - `avaliar`: 10 ativos, 88 de 92 checagens. A falta real é a FK da ponte `bridge_apolice_cobertura` (P08). O
      histórico de `dim_corretor`, `dim_ponto_venda` e `dim_produto` é hipótese, para o dono;
    - `comparar --novo pos_venda.gold_sql --existente pos_venda.gold`: 14 pares; sem par, só as 2 dimensões de versão
      e `fact_baixa` (a primeira versão não as tem); a fato com 73% das colunas em comum e as 17 FKs só na gold atual.
      A paridade dos números não rodou (sem cota);
  - a primeira rodada do `avaliar` deu 3 falsos positivos e a do `comparar` mostrou 7 dimensões de outra fonte como
    "novas sem par". Foram corrigidos, com teste para cada caso, antes do registro (L123);
  - nenhum e-mail, caminho local ou token nos arquivos do ensaio.
- **Docs atualizadas:** framework (P45, 45 práticas) · lições (L123) · spec 2.4 (§ 14, D-007, T0.0b) · guia 06 ·
  AGENTS.md (onde está e fonte × gerado) · README e docs/README (Situação) · inventário

### Tags obrigatórias de computação e de tabela, com perfis de custo e políticas de uso (C02, P44, L122)
- **O que mudou** (o dono escolheu no início: computação `project`, `team`, `environment` e `cost_center`; tabelas
  `domain`, `data_owner` e `subject_area`; políticas criadas por ele, pela tela):
  - **Fonte única** `governanca/tags_obrigatorias.yml`: as listas e 3 perfis de custo (`pos-venda`, `observabilidade`
    e `plataforma`), cada um com as tags, a política de uso e o ID da política, ainda vazio. `cost_center`
    (`cc-pos-venda`, `cc-plataforma`) fica marcado como provisório até o dono dar os códigos reais.
  - **`governanca/tags_obrigatorias.py`**: `checar` (sem rede, no CI) reprova job ou pipeline de bundle sem as 4 tags,
    com ambiente fora da lista ou com valores de perfis misturados; quando o ID da política entra no arquivo, exige
    também o `budget_policy_id`. `inventario` lê pela API, sem warehouse, jobs, pipelines, apps e warehouse e grava
    `governanca/tags_inventario.json` (sem usuário: o prefixo de dev e o caminho do bundle saem). `politicas` imprime o
    passo a passo da tela com os valores do arquivo.
  - **Bundles:** os 6 jobs (carga, setup, medalhão SQL e Lakeflow, sonda e DQX como código) ganharam `environment:
    ${bundle.target}` e `cost_center`; os 2 pipelines (silver da carga e medalhão Lakeflow) ganharam as 4 tags.
  - **Conformidade:** PLT01 (job) e PLT05 (warehouse) passaram a exigir as 4 tags, e TAG01 lê as 3 de tabela do mesmo
    arquivo. O detalhe diz quais faltam. `conformidade.sql`, `conformidade_n0.sql` e `recursos.json` regenerados.
  - **Framework:** prática P44, lição L122, gate G10, decisão D-006 e a tarefa T7.2 do spec, que pergunta ao dono quais
    tags são obrigatórias antes do primeiro deploy.
- **Por quê:** pedido do dono, para zerar o custo sem dono aprovado e mostrar como alterar. A tag de job e pipeline não
  alcança o app (que não tem tag) nem o notebook serverless; a política de uso alcança. No Free Edition a API das
  políticas é de conta: `/api/2.0/budget-policies` e `/api/2.1/budget-policies` responderam "Not Found" no workspace
  (L122), por isso a política se cria pela tela.
- **Onde:** `governanca/tags_obrigatorias.yml`, `tags_obrigatorias.py`, `TAGS_OBRIGATORIAS.md` (decisão, lista do que
  existia, opções, passo a passo e como alterar) e `tags_inventario.json`; `carga_diaria/resources/*.yml`,
  `medalhao/resources/*.yml`, `conformidade/databricks.yml`, `dqx_codigo/databricks.yml`;
  `conformidade/gerar_conformidade.py`; `.github/workflows/ci.yml`. No workspace, nada mudou ainda.
- **Conferência:**
  - `tags_obrigatorias.py testar`: 12 de 12; `checar`: 8 recursos de bundle, 0 falha, com 5 avisos (3 valores
    provisórios e 2 políticas sem ID).
  - `bundle validate -t dev` na carga: `environment = dev` resolvido no job e no pipeline, agenda `UNPAUSED` como antes;
    medalhão e DQX como código: "Validation OK!". Na conformidade, o validate só reclama de `src/contrato_diario.py`,
    que o `contratos.py gerar` ainda cria.
  - `inventario` (02/12, 21:3x, antes de qualquer deploy): 19 recursos; 0 de 16 jobs e pipelines com as 4 tags (os 13
    jobs têm `project` e `team`; os 3 pipelines, nenhuma); 2 apps e nenhum recurso com política.
  - `gerar_conformidade.py gerar` (N1 e N0): 27 regras; a PLT01 testa `project`, `team`, `environment` e `cost_center`.
    Aplicar no workspace fica para o sim do dono, junto do deploy da sonda.
- **Falta, com o dono:** criar as políticas `pos-venda` e `observabilidade` pela tela; o deploy do medalhão, da
  conformidade e do DQX como código (a carga recebe as tags no deploy do C19); as tags pela API no job do DQX Studio e
  nos 6 de observabilidade (deriva, L121); os códigos reais de `cost_center`; e o destino do pipeline órfão
  `New Pipeline 2026-11-18 21:05`.
- **Docs atualizadas:** framework (P44, 44 práticas, 122 lições, gatilho e G1 a G10) · lições (L122) · SPEC (G10 e E7)
  · passo a passo (T7.2) · modelos `TAREFAS.md` e `DECISOES.md` · guia 06 · AGENTS.md · README · docs/README ·
  `noturno/rascunhos/C02_C09_PLT05_tags.md`; backlog C02 em andamento.

### Alerta de queries lentas a cada 6 horas e rightsizing pausado, a pedido do dono (C03, L121)
- **O que mudou** (o dono do projeto também responde pelo bundle `observabilidade-framework` e pediu as duas mudanças):
  - **Alerta "[Observabilidade] Alerta - Queries Lentas (> 5 min)"** (`250698304652420`): a agenda foi de
    `0 0 * * * ?` (24 disparos por dia) para `0 20 0,6,12,18 * * ?` (4 por dia, America/Sao_Paulo). A consulta foi de
    `INTERVAL 1 HOUR` para `INTERVAL 6 HOURS`: as janelas cobrem o dia sem buraco e sem sobreposição. A condição (`> 0`)
    e o aviso por e-mail ficaram iguais. O disparo das 06:20 cai junto do alerta da sustentação, com o warehouse ligado.
  - **Job "Rightsizing Semanal — Clusters"** (`316828174679371`): agenda pausada (era segunda às 08:00). O job e o
    notebook continuam no workspace, para quando houver cluster clássico.
- **Por quê:** o alerta horário era a maior parte do custo da observabilidade (US$ 29,73 em 7 dias; 43% do warehouse em
  30 dias) e o rightsizing falhava em toda execução, sem cluster clássico para dimensionar
  (`conformidade/AVALIACAO_OBSERVABILIDADE.md`, recomendações 1 e 2).
- **Onde:** no workspace, pela API (`alerts-v2 update-alert` e `jobs update`). O código do bundle não está neste
  repositório nem nesta máquina, então um `bundle deploy` dele desfaz as duas mudanças. O job passou de `UI_LOCKED` a
  `EDITABLE` (deriva do bundle, L121). O antes ficou guardado: agenda `0 0 * * * ?` e `INTERVAL 1 HOUR` no alerta;
  `UNPAUSED` no job.
- **Conferência:** `alerts-v2 get-alert` devolve a agenda nova, `UNPAUSED`, a condição `GREATER_THAN 0`, 1 inscrito e a
  janela de 6 horas; `jobs get` devolve `pause_status: PAUSED`. A regra PLT06 (até 4 disparos por dia) deve sair das
  pendências na sonda das 06:45 de 03/12; não conferido ainda.
- **Docs atualizadas:** lições (L121) · framework (121 lições) · AGENTS.md (decisão do bundle, com as 2 exceções) ·
  `conformidade/AVALIACAO_OBSERVABILIDADE.md` · 07 Sustentação (catálogo do que roda) ·
  `noturno/rascunhos/C03_pedido_observabilidade.md`; backlog C03 feito (os timeouts seguem em CF-PLT03-fora).

### Regra de aviso `evento_repetido` aprovada pelo dono (C13)
- **O que mudou:** a versão 1 da `evento_repetido` (unicidade, `is_unique` em `pendencia_id + tipo_evento +
  data_extracao`, `limite_taxa: 0.01`) passou de `proposta` a `aprovada`, com `aprovado_por: dono do projeto`,
  `aprovado_em: 2026-12-02` e `vigente_de: null` (desde sempre, como as outras versões 1). Ela entra no YAML do DQX como
  código (15 checagens) e não entra na barreira.
- **Por quê:** resposta do dono ao C13 ("Sim, aprovar"). A duplicata existe em toda a história (0,62% no bronze) e a
  regra só avisa, por isso a vigência começa no início. Nenhuma regra do catálogo cobria a unicidade.
- **Onde:** `regras/catalogo/catalogo_regras.yml` (fonte), `dqx_codigo/checks_pendencias.yml`,
  `dqx_codigo/ensaio/checks_ensaio_vigencia.yml` e `regras/catalogo/catalogo_regras.sql` (gerados) e os testes de
  contagem de `gerar_catalogo.py` (15 checagens; unicidade 1).
- **Conferência:**
  - `gerar_catalogo.py validar`: 15 regras, 15 versões, YAML do DQX em dia; `testar`: 23 de 23.
  - **No workspace, não aplicado:** o warehouse recusou toda consulta de 21:05 até pelo menos 21:42 (cota esgotada; `warehouses start` respondeu "Cannot create the resource, please try again later"). `gerar_catalogo.py aplicar` e `conferir` ficaram para o loop noturno (N32) ou para a próxima sessão; até lá `pos_venda.regras` mostra a versão como proposta.
- **Docs atualizadas:** `regras/catalogo/README.md` · `dqx_codigo/README.md` · Situação em `docs/README.md`.

### Versões SCD2 da fato conferidas e corrigidas a cada carga (C19, L120)
- **O que mudou** (com o sim do dono, "a mais segura"):
  - **Conferência da fato inteira** a cada carga, só com junções por igualdade. Uma linha é incoerente quando a versão
    gravada não existe, é de outro dono ou não cobre o dia, ou quando a versão está nula num dia em que o dono já tinha
    versão.
  - **Correção por MERGE** só das linhas incoerentes, com a busca por intervalo restrita a elas.
  - **Portão** (`VersoesIncoerentes`): a tarefa falha se a conferência não viu a fato inteira, se o MERGE não corrigiu
    exatamente as linhas incoerentes ou se sobra alguma depois. O resultado vai no JSON de saída do notebook 30
    (`versoes`).
- **Por quê:** as chaves de versão são `xxhash64(id, data_extracao)` e as dimensões de versão são refeitas a cada carga.
  Um evento atrasado (backfill fora de ordem) troca a chave de uma versão, e as fotos antigas ficavam apontando para uma
  versão que não existe mais (achado 1 da reavaliação de 02/12, L120).
- **Onde:** `carga_diaria/coerencia_versoes.py` (novo, embutido no notebook 30 por `gerar_carga.py`),
  `carga_diaria/src/notebooks/30_fato_snapshot.py` (regenerado), `carga_diaria/ensaios/coerencia_versoes.py` (novo:
  `testar` sem rede, `rodar` num schema temporário, `medir` só leitura), `sustentacao/gerar_sustentacao.py` (linha da
  `gold_fato_snapshot` na matriz) e `sustentacao/sustentacao.sql` (regenerado).
- **Conferência:**
  - `coerencia_versoes.py testar`: 14 casos em SQLite, com 4 mutações plantadas pegas.
  - `bundle validate -t dev` da carga: agenda `UNPAUSED`, timeout de 1980 s e trilha B, sem mudança.
  - **No workspace, nada rodou:** sem warehouse (cota esgotada desde 21:05), o `medir` e o `rodar` do ensaio não rodaram, e o deploy da carga, que dependia deles (conferência e MERGE em até 5 min), não foi feito. A carga das 05:00 de 03/12 roda o código anterior. O pedido ficou para o loop noturno, com a mesma condição (N35).
- **Docs atualizadas:** lições (L120) · framework (120 lições) · 07 Sustentação (§ 6, o que fazer com
  `VersoesIncoerentes`) · spec aplicar-base-bruta (§ 9, risco do backfill fora de ordem).

### Contrato de dados ODCS v3.1.0 da gold, com a ontologia e a conferência diária na sonda
- **O que mudou** (ideia da triagem da databrickslabs: o `ontos` gerencia contratos ODCS num app; aqui o contrato sai do
  código, sem app nem Lakebase):
  - **`governanca/contratos.py`** (`ler`, `gerar`, `validar`, `testar`) monta `contratos/pos_venda_gold.odcs.yaml`, a
    estrela da gold:
    - do Unity Catalog: colunas, tipos, descrições, PK, FK, a tag `dado_pessoal` (classificação) e a tag `data_owner`
      (time);
    - das regras: PK sem nulo e sem repetição, FKs sem órfãs (a de forma de pagamento é regra de texto, porque tem
      órfãs de propósito), `versoes_coerentes` (o mesmo SQL do portão do C19) e `vigencia_continua_*` nas dimensões de
      versão;
    - do prazo: a agenda do bundle da carga e a meta de `gerar_sustentacao.py`;
    - **da ontologia** (`governanca/ontologia.py` e `gerar_ontologia_sql.py`): o nome de negócio da tabela pela
      entidade, o grão, os conceitos com definição e sinônimos, o uso recomendado e o proibido e um exemplo de consulta.
      A coluna citada na Page de um conceito da tabela ganha o conceito. Tabela sem Wiki na ontologia não entra.
  - **Duas validações** no `validar` e no CI: o validador próprio e o esquema JSON oficial, numa cópia datada em
    `contratos/.esquema/` (baixada com o sim do dono; sha256 `4819daa4…`). O esquema oficial pegou uma `description`
    numa relação que o validador próprio deixava passar; o validador passou a pegar também.
  - **Conferência diária na sonda das 06:45:** o `gerar` escreve `conformidade/src/contrato_diario.py`, a tarefa nova
    `contrato` do job `pos_venda_conformidade_sonda`. Ela confere a promessa (tabelas, colunas, tipo, nulo, PK, FK,
    `dado_pessoal` e `data_owner`) contra o Unity Catalog, grava `pos_venda.conformidade.contrato_conferencia` e falha
    quando há quebra. Acréscimo não declarado é aviso. O `validar` reprova o notebook fora de dia com o contrato.
  - **CI:** o passo de testes sem rede ganhou `contratos.py testar` e `validar`, e instala `jsonschema==4.26.0`.
  - **Leitura sem warehouse:** `ler --api` lê os mesmos metadados pela API REST do Unity Catalog (tabelas, colunas,
    PK, FK e tags), no formato do `information_schema` (`LONG` vira `BIGINT`), sem guardar quem mudou cada tag. Nasceu
    porque a cota acabou na noite de 02/12; é também o caminho N0 do contrato (P43).
- **Por quê:** o consumidor da gold não tinha um lugar só que dissesse o que a gold promete e como provar. O contrato
  junta o que já existia (catálogo, regras, prazo, ontologia) num padrão aberto que o DQX também lê.
- **Onde:** `governanca/contratos.py`, `contratos/` (README, YAML, metadados e o esquema oficial),
  `conformidade/src/contrato_diario.py` (gerado), `conformidade/databricks.yml` (tarefa `contrato`),
  `.github/workflows/ci.yml` e `AGENTS.md` (fonte × gerado e onde está cada resposta).
- **Conferência:**
  - `contratos.py testar`: 47 de 47 (2 da leitura pela API, com respostas de exemplo). Mutações plantadas pegas: conceito da coluna, nome de negócio, definição sem url,
    tag `dado_pessoal` perdida e coluna obrigatória que passou a aceitar nulo.
  - `ler --api` (02/12, 21:41, warehouse sem cota): 17 tabelas, 213 colunas, 20 colunas de PK e 30 FKs em 3 min 25 s, sem nenhum e-mail no arquivo; `gerar`: 87 regras, YAML e notebook; `validar`: válido no validador próprio e no esquema oficial. `bundle validate` da sonda: tarefas `sonda`, `chaves` e `contrato`. Não conferido: a paridade com a leitura pelo `information_schema` (N33) e a tarefa `contrato` no workspace, cujo deploy espera o sim do dono.
- **Docs atualizadas:** `contratos/README.md` · `conformidade/README.md` · 07 Sustentação (catálogo do que roda e
  runbook 5.13) · AGENTS.md.

### Vigia dos 6 projetos da databrickslabs no loop noturno
- **O que mudou:** o vigia das fontes passou a comparar a última release (ou o dia do último push) de ontobricks, ontos,
  sdp-meta, pytester, lsql e lakemeter-oss, com o papel de cada um no pos_venda (`LABS_VIGIADOS`), e a lista dos
  repositórios ativos da databrickslabs. As 7 fontes foram aceitas em 02/12 (v0.9.4, v1.1.0.1, v0.1.1, v0.7.5,
  v0.18.0, v0.2.2; 42 ativos). O spec `aplicar-base-bruta` cita o sdp-meta como opção quando houver muitas origens.
- **Por quê:** a triagem de 02/12 achou ideias que valem nos projetos Labs, mas eles não têm suporte formal nem SLA. A
  regra é aproveitar a ideia, não instalar; o vigia avisa quando mudam.
- **Onde:** `noturno/noturno.py` (`LABS_VIGIADOS`, `fontes_labs`), `noturno/fontes/estado.json`, `noturno/README.md` e
  `specs/aplicar-base-bruta/SPEC.md` (§ 10).
- **Conferência:** `noturno.py testar` ok; `fontes verificar` leu as 7 fontes novas.
- **Docs atualizadas:** noturno/README (vigia das fontes) · spec aplicar-base-bruta (§ 10).

### Reavaliação de 02/12 aplicada: comparador da Genie, páginas do SQL e preflight do loop (N29, N30, N31, L119)
- **O que mudou** (com o sim do dono, depois da triagem logo abaixo):
  - **N29, o avaliador da Genie compara linhas inteiras** (`comparar_linhas` no lugar de `_mesmos_numeros`):
    - cada linha esperada casa com uma linha obtida diferente, com os valores juntos;
    - colunas a mais e outros apelidos passam;
    - o número de linhas tem de bater, e repetição conta;
    - a linha toda nula é ignorada e contada, como política explícita.

    O `avaliacao.json` passa a guardar até 200 linhas, o total de cada lado e o motivo. O comando novo `genie.py
    reavaliar` compara de novo, sem cota, as respostas gravadas.
  - **N30, o cliente SQL lê todas as páginas.** `sql_util.executar` segue o `next_chunk_internal_link` até o fim,
    confere o total com o `total_row_count` da API e recusa o resultado cortado (`truncated`). O exportador de
    históricos grava numa pasta temporária e só move no fim: falha no meio não deixa lote misturado nem avança a data
    de retomada. A pasta temporária entrou no `.gitignore`.
  - **N31, estado desconhecido não é livre.** No `preflight`, não conseguir listar o job da carga, as execuções dele ou
    o consumo do dia vira motivo (`ok: false`), com `pode_sem_warehouse: true`: só segue o trabalho sem warehouse,
    sem deploy e sem job. Carga rodando continua bloqueando tudo. O `PROMPT.md` foi ajustado.
  - **Testes novos no `checar` e no CI:** `sql_util.py testar`, `exportar_historicos.py testar`, `genie.py testar` e
    `noturno.py testar`. Cada um traz o contraexemplo da reavaliação. O CI também não rodava os testes dos apelidos e
    da descoberta, só o `checar` local; agora roda os 6, sem rede.
  - **Lição L119:** verificação que aprova quando não consegue provar.
- **Por quê:** as 4 verificações davam número sem erro, mas com outro significado (L119).
- **Onde:** `governanca/genie.py`, `governanca/sql_util.py`, `governanca/exportar_historicos.py`, `.gitignore`,
  `.github/workflows/ci.yml`,
  `noturno/noturno.py`, `noturno/PROMPT.md`, `docs/03_LICOES_APRENDIDAS.md` (L115 e L119), `docs/04_FRAMEWORK.md`
  (contagem) e o backlog (N29, N30 e N31 feitos).
- **Conferência:**
  - `genie.py testar` → 9 de 9 (reordenar passa; saldos trocados, linha a mais e linha a menos reprovam);
  - `genie.py reavaliar` → 30 de 30 iguais pela comparação de linhas. Uma resposta tem 1 linha nula ignorada, e 4 têm
    as linhas gravadas cortadas em 10 (só o `avaliar`, com cota, as confere por inteiro);
  - `sql_util.py testar` → 5 de 5 (2 páginas lidas com 2 chamadas; total diferente, página que não vem e resultado
    cortado reprovam);
  - `exportar_historicos.py testar` → 3 de 3, e `conferir` → lote de 01/12 ok;
  - `noturno.py testar` → 5 de 5;
  - `noturno.py checar` → ok (15 de 15);
  - os 6 testes sem rede também passam no Python 3.12, a versão do CI;
  - `docs/validar_docs.py` → documentação ok (119 lições).
- **Docs atualizadas:** lições (L115 e L119) · framework (contagem) · roteiro do loop (`PROMPT.md`)

### Reavaliação independente de 02/12: triagem achado por achado, relações da descoberta corrigidas e 4 itens no backlog
- **O que mudou:** uma ferramenta de IA externa reavaliou o commit `78f7ad8`. Ela confirmou que os 5 achados da
  primeira revisão estão corrigidos e trouxe 5 achados novos. Fiz a triagem de cada um (L41, L71): rodei os 3 ensaios
  da revisão e li o código citado. Os 5 procedem.
  - **Achado 2, corrigido agora (descoberta do spec 2.3):**
    - a cardinalidade vinha da média de linhas por valor, então 101 pagamentos de 100 clientes saíam 1:1;
    - a FK composta era testada coluna a coluna, então o par (A, 2), que não existe, não aparecia como órfão.

    Agora a cardinalidade vem do máximo de linhas pelo mesmo valor em cada lado (1:1, N:1, 1:N ou N:N), a FK composta
    é testada pela tupla inteira (com o nome da restrição lido do Unity Catalog), e a linha com parte da chave nula é
    contada à parte. Destino que não é único vira pergunta ao dono.
  - **Achado 1 (versão SCD2 numa foto depois de backfill fora de ordem):** virou a decisão **C19**, com 3 opções. O
    runbook da seção 6 do manual de sustentação ganhou o aviso e a forma de contornar: reprocessar até o último dia
    carregado.
  - **Achado 3 (o avaliador da Genie aceita saldos trocados entre canais e linha a mais):** virou o **N29**. A
    reavaliação offline das 30 respostas gravadas, com uma comparação de linhas inteiras, mantém as 30 iguais. Ela só
    reprova a de faixa de atraso se a linha toda nula contar. Das 30 respostas, 4 têm 10 linhas gravadas e não se
    reavaliam por inteiro sem cota.
  - **Achado 4 (o cliente SQL lê só a primeira página do resultado):** virou o **N30**. O lote de 01/12 tem no máximo
    1.802 linhas por arquivo, abaixo de uma página, mas só uma contagem na origem prova que está completo.
  - **Achado 5 (o preflight do loop dá `ok: true` quando não consegue ler a carga nem o consumo):** virou o **N31**.
  - **Nota da primeira revisão:** a seção 6 do manual ainda descrevia `DELETE` + `INSERT`; agora descreve o
    `REPLACE WHERE` (L102).
  - **Correção minha:** no registro do push do spec 2.3, eu disse que o job `bundles` do CI passou. Ele fica verde, mas
    as etapas de validar os bundles e rodar os 36 cenários BDD são puladas, porque faltam os segredos do Databricks
    no GitHub (C06).
- **Por quê:** o achado 2 afetava a descoberta que roda hoje na bronze (N27). Os outros mudam a interpretação dos
  números sem dar erro na execução, então precisam de dono e de conferência antes de mexer.
- **Onde:** `governanca/descobrir_base.py` (`candidatos_relacao`, `cardinalidade`, `sql_relacao`, `testar_relacoes`, a
  leitura das chaves, o relatório e os testes), `specs/aplicar-base-bruta/SPEC.md` (§ 13), `docs/07_SUSTENTACAO.md`
  (§ 6), e `noturno/itens.json` e `BACKLOG.md` (N29, N30, N31, C19 e uma nota no N27).
- **Conferência:**
  - os 3 ensaios da revisão reproduzem os 5 achados no `78f7ad8`;
  - `python3 governanca/descobrir_base.py testar` → 34 de 34. Os 2 contraexemplos da revisão entraram como teste:
    101 pagamentos de 100 clientes dão N:1, e a FK composta acha 1 órfão e 1 linha sem chave;
  - `gh run view 46969263809` → as etapas do job `bundles` aparecem como `skipped`.
- **Docs atualizadas:** SPEC § 13 · manual de sustentação § 6 · backlog

### Reavaliação independente do commit `78f7ad8`

- **O que mudou e por quê:** a pasta de análise passa a distinguir os cinco achados históricos já corrigidos dos cinco pontos atuais para triagem. Os ensaios cobrem situações que podem alterar a interpretação dos relatórios ou permitir uma execução incompleta.
- **Onde:** [relatório da reavaliação](../analise_independente/REAVALIACAO_2026-12-02.md) e três ensaios locais em `analise_independente/`.
- **Conferência:** os ensaios reproduziram a busca D−30 nos dois painéis, os falsos positivos do avaliador da Genie e da descoberta de relações, uma referência SCD2 órfã após chegada tardia, a primeira página isolada de uma exportação e a liberação do loop com verificações indisponíveis. O [registro](../analise_independente/VERIFICACAO_2026-12-02.txt) traz comandos e saídas.
- **Docs atualizadas:** Situação, inventário e índice da análise. O inventário foi regenerado em modo de leitura. A data da última auditoria mostrada pelo gerador vem da data do arquivo no checkout.

### Spec 2.3: descoberta guiada pelos dados, ótica financeira, linhagem e motor híbrido com selos de confiança
- **O que mudou:**
  - **Script novo, `governanca/descobrir_base.py` (só leitura e só agregados).** Por tabela, ele lê:
    - colunas, tipos e tags de dado pessoal;
    - num agregado só: nulos, distintos, sinal, zeros, centavos quebrados, faixas e datas futuras.

    Com isso, ele propõe:
    - **grão e chave:** a menor combinação única de ids, documentos, datas e tipo do evento, confirmada com
      `count(DISTINCT …)` exato. Se nenhuma for única, mostra as linhas que repetem;
    - **ótica financeira:** colunas monetárias, `DOUBLE` para dinheiro, moeda, saldo (semiaditivo) ou fluxo,
      identidades como total = parcela + multa + juros, e datas incoerentes;
    - **domínios** das colunas de baixa cardinalidade;
    - **como a base foi criada:** descrição da tabela e das colunas, tags, chaves declaradas no Unity Catalog,
      definição da view, quem escreve e quem lê (`table_lineage`) e a origem de cada coluna (`column_lineage`);
    - **relações entre as bases da rodada:** FK declarada ou coluna com o nome da chave da outra, testadas por SQL
      (órfãos e linhas por valor, que dão a cardinalidade);
    - **selos de confiança** em cada achado: [SQL], [UC], [linhagem], [hipótese] e [Genie conferida];
    - **perguntas para o dono**, inclusive sobre chave órfã e chave declarada diferente da descoberta.

    A segurança vale para empresa com segurança forte: nenhuma linha crua sai do Databricks; coluna de dado pessoal
    fica sem domínio e sem faixa; e o `--sem-faixas` tira também mínimo e máximo. O relatório passa pelos apelidos.
  - **Spec, seção 13:** a descoberta entra na T1.2, e a T1.2b cobre o perfil manual que faltar.
    - O agente mostra a proposta e espera as respostas (G3). Se os dados contradizem uma resposta, ele pergunta de novo.
    - Motor da análise (D-005), cada um no que faz melhor: o script mede por SQL e lê os metadados; a Genie explora
      dentro do Databricks; a LLM do agente junta e propõe. Fica híbrido quando a Genie está disponível (cota, tokens
      e G7); sem ela, script e LLM do agente; sem IA, só o script.
    - Regras de confiança: número só com selo [SQL] ou [Genie conferida]; o SQL da Genie é rodado de novo e comparado
      (P24); hipótese vai ao dono; divergência entre fontes para o trabalho e vira pergunta.
    - A E2 passou a exigir as relações testadas e confirmadas na matriz de barramento (`ORIGENS.md`).
    - Regra nova R11: nenhuma linha crua nem dado pessoal sai do Databricks para a LLM do agente.
    - Também mudaram a FICHA, o DECISOES, o passo a passo e o prompt.
  - O `checar` passou a rodar `descobrir_base.py testar`.
  - O deck do framework (versão 45) e o documento (revisão 87) citam o spec 2.3, com 50 tarefas e a descoberta pelos
    dados.
- **Por quê:** pedido do dono. O framework tem de ler o dado para propor o grão e a chave, interagir quando for preciso
  e analisar a base com a ótica financeira. A análise pode ser feita pela Genie ou pela LLM do agente, conforme os
  tokens e a política da empresa.
- **Onde:**
  - scripts: `governanca/descobrir_base.py` e `noturno/noturno.py`;
  - spec: `specs/aplicar-base-bruta/` (SPEC, passo a passo, TAREFAS, FICHA e DECISOES) e o prompt do agente;
  - docs: o guia 06, o `AGENTS.md` e a Situação;
  - backlog: item N27;
  - os 2 artefatos do framework.
- **Conferência:**
  - **Teste de ponta a ponta local, no SQLite (sem baixar nada, roda no `checar`):** a cota do warehouse estava
    esgotada.
    - Ele monta 2 tabelas com a resposta conhecida e roda o script inteiro, com o SQL traduzido do dialeto do
      Databricks. São 2.010 eventos e 200 clientes, com estas armadilhas:
      - 10 linhas duplicadas e 4 clientes órfãos;
      - 20 linhas em que o total não fecha;
      - 5 estornos negativos numa coluna DOUBLE;
      - 4 emissões depois do vencimento;
      - CPF com a tag de dado pessoal.
    - Ele achou tudo, e nenhum CPF apareceu no relatório.
    - **Ler o relatório como o dono mostrou 2 defeitos, já corrigidos:**
      - o separador de milhar trocava também as vírgulas entre os nomes das colunas;
      - com duplicata, a chave certa nem era testada, porque o filtro exigia que o produto dos distintos chegasse ao
        total. Agora há uma folga de 5%, e quando nenhuma combinação é única o relatório mostra a **quase chave**
        (`(pendencia_id, data_extracao)`, com 10 linhas repetidas) e pergunta se a repetição é duplicata.
  - **`descobrir_base.py testar`:** 30 de 30, sendo 19 de unidade (com um `sql` falso para os metadados) e 11 de
    ponta a ponta. Entre os de unidade:
    - CPF e e-mail são pessoais, e a tag `dado_pessoal` vale mesmo sem nome;
    - percentual e dias não contam como dinheiro;
    - valor monetário nunca é chave, e o documento pode ser;
    - a combinação com data vem antes da combinação com documento;
    - a identidade do total com as partes é testada;
    - DOUBLE, negativos, falta de moeda e saldo viram perguntas;
    - coluna pessoal não tem faixa no agregado;
    - falha de leitura de metadado vira "não lido";
    - as tabelas citadas numa view, com ou sem crase;
    - a relação pela FK declarada e pelo nome da chave da outra base;
    - a cardinalidade, as perguntas de órfãos e o relatório com selos e linhagem.
  - **O que os testes corrigiram:**
    - o padrão de chave casava `valor_parcela`; valor monetário saiu das candidatas;
    - a ordem das combinações passou a preferir data e a evitar dado pessoal.
  - **Na bronze, não rodou:** a cota do warehouse acabou hoje (L113). O teste ficou no N27, para o loop desta noite,
    com a bronze e a `fonte.apolices` juntas e o resultado esperado escrito no item. A conferência automática da Genie
    na descoberta ficou no N28.
  - **`checar`:** passou.
- **Docs atualizadas:** SPEC 2.3 · passo a passo 2.3 · modelos · prompt · guia 06 (etapa 1) · AGENTS.md · Situação ·
  deck e documento do framework · backlog

### Deck e documento do framework com o spec 2.2
- **O que mudou:**
  - **Deck "Framework pós-venda: apresentação" (versão 43):** 2 slides atualizados.
    - "Como reaplicar num case parecido": o texto de baixo cita o spec 2.2 (49 tarefas e 10 aprovações), a escolha das
      bases e do desenho pelo dono e o apelido no Git.
    - A camada de reaplicação: a linha da P39 cita o G0, o apelido no Git e a análise física das origens.
    - As notas do apresentador dos 2 slides também foram atualizadas.
  - **Documento "Framework pós-venda: o que aplicamos e por quê" (revisão 82):**
    - o parágrafo da reaplicação ganhou uma frase sobre o G0 e os apelidos;
    - a linha da P39 na tabela passou a citar o spec 2.2 (R1 a R10, 49 tarefas, 10 gates), os 3 desenhos, o apelido
      com trava no envio, a análise física e a pasta `specs/<apelido>/`.
- **Por quê:** o deck e o documento descreviam o spec 2.1 (47 tarefas e 9 gates).
- **Onde:** só os 2 artefatos do Claude. O repositório só registra.
- **Conferência:**
  - **deck:** publicação aceita como versão 43;
  - **documento:** gravado na revisão 82, por edição direta, não por sugestão;
  - **números:** 49 tarefas e 10 gates, contados em `modelos/TAREFAS.md` e na tabela de gates do SPEC.
  - **Não verificado:** a renderização dos 2 slides.
- **Docs atualizadas:** nenhuma no repositório, além deste registro

### Spec 2.2: bases e desenho no G0, apelido genérico no Git e análise física das origens
- **O que mudou:**
  - **G0 (SPEC § 10, R9):** antes de tudo, o agente pergunta quais bases entram, o papel de cada uma e o desenho:
    - 1 · uma base gera fatos e dimensões;
    - 2 · várias bases num modelo integrado, com dimensões conformadas;
    - 3 · dimensões compartilhadas e um fato por base.

    Ele nunca escolhe a base sozinho. Modelo novo `modelos/ORIGENS.md`, com a lista, o desenho, a matriz de barramento
    (fatos × dimensões) e as dimensões conformadas. D-000 e T0.0 entram em DECISOES e TAREFAS.
  - **Nome genérico no Git (SPEC § 11, R10):** cada base ganha um apelido (`origem_a`). O nome real fica só em
    `specs/.local/origens.yml`, fora do Git (`.gitignore`).
    - Script novo, `governanca/apelidos.py`: `aplicar` troca o nome real pelo apelido nos relatórios, e `verificar`
      falha se um nome real aparece num arquivo do Git.
    - O `noturno.py checar` passou a rodar `apelidos.py testar` e `verificar`.
    - A pasta dos modelos passou de `specs/<nome>` para `specs/<apelido>`.
  - **Análise física das origens (SPEC § 12, T0.5):** script novo, `governanca/analisar_origens.py`, só leitura. Por
    tabela, ele olha o `DESCRIBE DETAIL`, as colunas, a otimização preditiva em 30 dias e as leituras em 30 dias, e
    recomenda: CLUSTER, PARTICAO, ARQUIVOS, SKIPPING, BROADCAST e OTIMIZACAO. A E3 passa a conferir o layout das
    tabelas novas.
  - **Docs:** SPEC, passo a passo, TAREFAS, DECISOES, o prompt do agente, guia 06 (etapa 0), AGENTS.md (fonte × gerado
    e segurança) e Situação.
- **Por quê:** pedido do dono, que está construindo um framework.
  - **G0:** com várias bases, escolher a errada, ou só uma delas, muda o modelo inteiro.
  - **Apelidos:** o repositório é público, e o nome de uma base de trabalho não pode aparecer nele.
  - **Análise física:** bases de outros times podem ter layout ruim para leitura (arquivos pequenos, sem clustering,
    estatística nas colunas erradas).
- **Onde:**
  - spec: `specs/aplicar-base-bruta/` e `.github/prompts/aplicar-base-bruta.prompt.md`;
  - scripts: `governanca/apelidos.py`, `governanca/analisar_origens.py` e `noturno/noturno.py`;
  - docs: `docs/06_GUIA_BASE_BRUTA.md`, `AGENTS.md`, `docs/README.md` e `.gitignore`;
  - backlog: item N26.
- **Conferência:**
  - **`apelidos.py testar`:** 6 de 6, entre eles a troca do nome completo antes do catálogo, maiúsculas e o achado
    sem mostrar o nome real. O `verificar` sem mapa local não acusa nada.
  - **`analisar_origens.py`, primeira rodada nas 27 tabelas de landing, fonte, bronze, silver e gold:**
    - a fato da gold (1,2 GB) e a `fact_baixa` já têm liquid clustering, e nenhuma tabela é particionada;
    - as dimensões cabem no broadcast automático (até 10 MB);
    - 2 streaming tables da silver têm arquivos pequenos (15 a 18 MB em média), e quem cuida é o pipeline;
    - nas tabelas largas (landing, fonte, bronze e silver), há colunas de data e de chave depois da 32ª.
  - **O que a rodada corrigiu no script:**
    - a otimização preditiva já faz `DATA_SKIPPING_COLUMN_SELECTION` no bronze, na landing e na fonte. A
      recomendação SKIPPING passou a não aparecer nesse caso;
    - o broadcast ficou só para `dim_` e `bridge_`;
    - leitura que falha aparece como "não lida", nunca como zero (L53).
  - **A rodada final não terminou:** a cota diária do warehouse acabou no meio. O relatório incompleto foi apagado, e
    a rodada nas camadas do pos_venda virou o item N26, para o loop desta noite.
  - **`checar`:** passou.
- **Docs atualizadas:** SPEC 2.2 · passo a passo 2.2 · modelos · prompt · guia 06 · AGENTS.md · Situação · backlog

### Regra de unicidade proposta (C13), tag na quarentena (C16) e linhagem externa descartada (N13, C18)
- **O que mudou:**
  - **C13:** a regra de aviso `evento_repetido` (dimensão unicidade) entrou no catálogo como versão 1 `proposta`.
    - Check `is_unique` em `pendencia_id + tipo_evento + data_extracao`, com limite de 1%.
    - O `gerar_catalogo.py` passou a aceitar regra só com versão proposta ou recusada. Ela fica fora do DQX, da
      barreira e da conferência de "uma versão aprovada por dia".
    - O cenário BDD de cobertura foi ajustado da mesma forma.
    - Ganhou um teste novo: a regra só proposta passa no `validar` e não entra no DQX.
  - **C16:** `dado_pessoal = identificacao` na coluna `row_data` e `contem_dado_pessoal = sim` na tabela
    `main.dqx_studio.dq_quarantine_records`.
    - A marcação está em `DADO_PESSOAL_FORA_DO_DOMINIO`, no `aplicar_semantica.py`, que devolve a tag se o app recriar
      a tabela.
    - Sem máscara, pela decisão em vigor.
  - **N13 e C18:** descartados enquanto o workspace for Free Edition, porque ninguém no workspace concede
    `CREATE_EXTERNAL_METADATA`.
- **Por quê:** o dono aprovou as 3 propostas dos rascunhos de 01/12.
- **Onde:**
  - código: `regras/catalogo/` (YAML, gerador, SQL, cenário e step) e `governanca/aplicar_semantica.py`;
  - docs: o README do catálogo, a Situação, o framework (P41) e os rascunhos;
  - no workspace: os objetos de `pos_venda.regras` e as 2 tags da quarentena.
- **Conferência:**
  - **catálogo:**
    - `validar`: 15 regras e 15 versões;
    - `testar`: todos os testes passaram, e o YAML do DQX segue com as mesmas 14 checagens;
    - `aplicar`: sem falha;
    - `conferir`: 13 de 13. O catálogo no Unity Catalog é igual ao YAML (15 versões), há uma versão aprovada por
      regra em vigor em cada dia, e a triagem segue com 47 linhas.
  - **Quarentena:** a `information_schema` mostra as 2 tags.
  - **Tags das visões:** o `aplicar` recriou as 4 visões de `pos_venda.regras` sem tags (L31). O
    `aplicar_semantica.py` rodou em seguida e devolveu tudo, sem erro: 20 tags de tabela criadas (5 em cada visão),
    as outras só confirmadas, e 161 de 161 Wikis publicadas.
- **Docs atualizadas:** catálogo de regras (README) · Situação · framework (P41) · rascunhos · backlog

### Deck da entrega final: slide de decisões com o estado de 02/12
- **O que mudou:** no deck "Pós-venda: entrega final" (artefato do Claude, versão 48), o slide "Cinco decisões suas
  destravam a próxima etapa" passou a refletir o backlog de hoje.
  - **Saíram 2 itens já resolvidos:** as tabelas legadas, depreciadas em 02/12, e a primeira triagem, feita em 30/11.
  - **Entrou:** a tag de dado pessoal na quarentena do DQX Studio (C16).
  - **Mudaram:**
    - as tags e budget policies, sem o "10,2% sem dono" de 26/11;
    - o pedido ao dono do bundle, que já está escrito;
    - a linha de base da carga, com o p95 de 16,9 min e o gatilho de 07/12;
    - a triagem semanal, que agora é seguir o rito.
  - A fonte e a data do rodapé e as notas do apresentador foram atualizadas.
  - Cores, estrutura e os outros slides ficaram iguais.
- **Por quê:** o dono estava vendo o slide, e ele era de 26/11.
- **Onde:** só o arquivo `project/slides/decisoes.html` do deck. O repositório só registra.
- **Conferência:**
  - **publicação:** aceita como versão 48;
  - **números do slide:**
    - o p95 de 16,91 min, da `sustentacao.linha_base` de 01/12;
    - os 43% do warehouse, do pedido C03 de 30/11;
    - a triagem de 30/11, do CHANGELOG daquele dia.
  - **Não verificado:** a renderização. O dono vê o deck no app.
- **Docs atualizadas:** backlog (nota no D03)

### Coleta do backlog sem itens de fonte já aceita
- **O que mudou:** o `coletar_fontes` de `noturno/noturno.py` passou a pular a mudança de fonte cujo marcador novo já
  está no estado aceito (`fontes aceitar`). Os 6 itens `FT-*` que nasceram de novo na coleta de hoje foram descartados.
- **Por quê:** o `mudancas.json` continua listando a mudança depois do `fontes aceitar`. Por isso, a coleta de 02/12
  recriou 6 itens de fontes que já tinham sido triadas e aceitas em 01/12 (relatório de 01/12, seção Fontes). Sem a
  correção, o loop gastaria até 6 itens da noite com o mesmo trabalho.
- **Onde:** `noturno/noturno.py`, `noturno/itens.json` e `noturno/BACKLOG.md`.
- **Conferência:** com o estado atual, o `coletar_fontes` não gera nenhum item `FT-`. Os 6 repetidos estão como
  `descartado`, com o motivo, e o `checar` passou.
- **Docs atualizadas:** backlog

### Legados marcados como deprecated (C04) e PLT05 fora no Free Edition
- **O que mudou:**
  - **C04, opção A:** o `governanca/aplicar_semantica.py` passou a pôr `system.certification_status = deprecated` em
    cada tabela dos 6 schemas legados do medalhão da primeira versão (as tabelas internas do Lakeflow ficam de fora).
    - As 32 tags foram aplicadas no workspace.
    - Nada foi apagado, e o medalhão segue pausado.
  - **PLT05, opção A:** em `conformidade/gerar_conformidade.py`:
    - entraram as constantes `FREE_EDITION = True` e `SO_WORKSPACE_PAGO = {"PLT05"}`;
    - a regra das tags no warehouse sai das regras e das verificações enquanto o workspace for Free Edition;
    - num workspace pago, basta trocar a constante.
  - A conformidade foi aplicada, e o histórico do dia, gravado de novo com 27 regras.
- **Por quê:** decisão do dono a partir dos rascunhos de 01/12.
  - **Legados:** desde 18/11, só a sonda da conformidade lê esses schemas. Depreciar avisa quem consulta e dá para
    desfazer.
  - **PLT05:** não tem como passar no Free Edition (L116).
- **Onde:**
  - código: `governanca/aplicar_semantica.py` e `conformidade/gerar_conformidade.py`, com `conformidade.sql`,
    `conformidade_n0.sql` e `conferencia.json` gerados de novo;
  - docs: o README da conformidade, a Situação, o framework (P35), o guia 06 e os rascunhos;
  - no workspace: as 32 tags e os objetos de `pos_venda.conformidade`.
- **Conferência:**
  - **tags:** 32 tags criadas, sem erro;
  - **`conformidade conferir`:** 9 de 9 checagens ok, com 27 regras, 10.525 verificações e o histórico de hoje com
    27 linhas;
  - **pendências:** caíram de 281 para 247. Ficaram 22 regras que atendem, 3 em atenção e 2 críticas (DOC01 e USO03,
    de outros donos);
  - **EST03:** 32 de 32 (100%);
  - **PLT01 e PLT02:** também em 100%, porque a tabela de sistema registrou as tags e a descrição do job do DQX Studio
    (C09, 30/11);
  - **backlog:** a coleta fechou sozinha CF-EST03, CF-PLT05, CF-PLT01 e CF-PLT02, e o C04 virou feito.
- **Docs atualizadas:** conformidade (README) · Situação · framework (P35) · guia 06 · rascunhos · backlog

---

## 01/12/2026

### Versão pronta das decisões que faltavam (C04, C13, C15, C16, C17, C18 e PLT05)
- **O que mudou:** 2 rascunhos novos em `noturno/rascunhos/`, sem nada aplicado.
  - **C17 e C18:**
    - o efeito provável de cada PR novo do app de prontidão na nota. O pilar de métricas deve cair, porque são 7
      metric views para 20 tabelas gold;
    - a proposta de descartar a linhagem externa no Free Edition. O metastore é da Databricks (`System user`), e
      ninguém no workspace concede `CREATE_EXTERNAL_METADATA`.
  - **C04, C13, C15, C16 e PLT05:**
    - legados: depreciar em vez de apagar;
    - uma regra de aviso de unicidade, e nenhuma de tempestividade por linha;
    - a escolha da telemetria;
    - o SQL da tag da quarentena;
    - tirar a PLT05 no Free Edition.
  - **Backlog:**
    - o CL-5ff68ec9 foi descartado, porque duplica o D03;
    - 8 itens ganharam a nota de onde está a versão pronta.
- **Por quê:** o dono pediu para continuar com as pendências. Não sobrou item que o loop possa fazer sozinho; o que
  falta é decisão do dono ou gatilho.
- **Onde:** `noturno/rascunhos/` (com o README), `noturno/itens.json` e `noturno/BACKLOG.md`.
- **Conferência (o que embasa os rascunhos, tudo só com leitura):**
  - **legados:** desde 18/11, a única leitura dos 6 schemas é a da sonda da conformidade (`system.access.table_lineage`);
  - **bronze:** 10.681 de 1.718.895 eventos (0,62%) repetem a chave, e as 388.083 baixas foram registradas no mesmo
    dia;
  - **quarentena:** a tabela não tem tag de coluna;
  - **metastore:** o dono é `System user`, e o grupo de admins não tem o privilégio;
  - **app de prontidão:** v1.5.1 é a última release; os PRs #155 a #158 estão só no `main`.
- **Docs atualizadas:** README dos rascunhos · backlog

### Curva ABC de corretores como função governada (N22)
- **O que mudou:**
  - Nova função de tabela, `pos_venda.ontologia.curva_abc_corretores(data_foto, regional, produto)`, com os 3
    parâmetros opcionais.
  - **Classes:** pela participação acumulada no saldo em aberto da foto, A até 80%, B até 95% e C o resto. As vendas
    sem corretor (`NAO_INFORMADO`) ficam fora.
  - **Data:** usa a última foto até o dia pedido. Sem data, vale a foto mais recente.
  - Está registrada nos 2 espaços Genie, e a Page "Canal de venda, corretor e ponto de venda" explica como usar.
- **Por quê:** item N22. A classe depende da seleção (foto, regional, produto), então é função e não medida, como
  manda a skill metric-views.
- **Onde:**
  - `governanca/gerar_ontologia_sql.py` (`FUNCAO_ABC`), com `ontologia.sql` e `ontologia_sql.json` gerados de novo;
  - `governanca/ontologia.py` (a Page) e `governanca/genie.py` (`FUNCOES`);
  - no workspace: a função, a Page publicada e os 2 espaços.
- **Conferência:**
  - **Soma:** na foto de 09/01/2027, as classes somam R$ 25.869.469,66, o saldo dos corretores. Com os
    R$ 7.344.250,02 sem corretor, dá R$ 33.213.719,68, o saldo em aberto da `mv_carteira_em_aberto` na foto mais
    recente.
  - **80% do saldo:** 1.525 dos 2.525 corretores (classe A), contra 648 na B e 352 na C. A distribuição é plana,
    porque os dados são sintéticos.
  - **Genie:**
    - "Quantos corretores fazem 80% do saldo em aberto hoje?" chama a função com a foto mais recente;
    - o saldo de hoje responde nos 2 espaços.
- **Incidente (L118):** na primeira versão, com o parâmetro `DATE`, a Genie recusou a função, e os 2 espaços pararam
  de responder por alguns minutos. A função saiu na hora, os espaços voltaram e foram testados. Depois ela voltou com
  a data como texto e tratando `'NULL'`.
- **Docs atualizadas:** lições (L118) · framework (P19, P29: 118 lições) · Page do corretor

### Metric view do uso da Genie e dos painéis (N12)
- **O que mudou:** nova metric view, `pos_venda.finops.mv_finops_uso`, sobre as visões `uso_genie_diario` e
  `uso_paineis_diario`, no padrão do dbx-adoption-monitor.
  - **Genie:** separa a pergunta de pessoa (canal UI) da automação e das avaliações (canal API).
  - **Painéis:** separa a abertura do painel publicado da abertura do rascunho.
  - **Medidas:** perguntas, perguntas de pessoas, percentual de pessoas, dias com pergunta de pessoa, aberturas,
    consultas dos painéis, custo da Genie e custo por pergunta.
  - **Sem usuários:** a metric view não tem medida de usuários, porque usuários distintos não se somam entre dias.
- **Por quê:** item N12 (proposta 6). A adoção real fica clara num lugar só (L78).
- **Onde:** `finops/gerar_finops.py`, `finops/finops.sql` e `finops/README.md`; no workspace, só a metric view nova
  (`aplicar mv_finops_uso`).
- **Conferência:**
  - **`conferir`:** a metric view responde, e as 3 checagens novas passaram:
    - perguntas: 393 = 393, e pessoas + automação = 393;
    - aberturas: 5.497 = 5.497;
    - custo da Genie: US$ 0,0579 = US$ 0,0579.
  - **Retrato:** as 393 perguntas à Genie vieram todas pela API (avaliações); de pessoas, 0. O painel publicado teve
    1.887 aberturas, e o rascunho, 3.600.
  - **Duas checagens antigas:** na mesma rodada, deram US$ 0,50 de diferença no rateio SQL. Refeita por dia logo
    depois, a comparação deu 0: o billing chegou no meio dos 10 minutos da conferência.
  - **Conferência refeita às 09:01:** passou inteira, 10 de 10. O rateio SQL deu US$ 1.088,13 dos dois lados, e o
    custo por projeto, US$ 1.430,06. O `finops/conferencia.json` foi gerado de novo.
- **Docs atualizadas:** `finops/README.md`

### Pergunta de avaliação da Genie sobre média móvel (N24)
- **O que mudou:**
  - Uma pergunta nova de avaliação no espaço do diretor: "Qual foi a média diária de valor recuperado nos 7 dias
    anteriores a 09/01/2027?".
  - O gabarito é a medida de janela da `mv_recuperacao`.
  - Os 2 espaços foram atualizados (`genie.py criar`), e a avaliação passou de 29 para 30 perguntas.
- **Por quê:** item N24. As medidas de média móvel entraram na metric view em 30/11, e nenhuma pergunta de avaliação
  as cobria.
- **Onde:**
  - `governanca/genie.py` e `governanca/genie/*.json`;
  - os 2 espaços Genie no workspace;
  - docs de sustentação, framework, Situação e passo a passo do spec (meta 30/30).
- **Conferência:**
  - **gabarito:** R$ 202.212,90, igual por 3 caminhos: a metric view com o filtro na data, a metric view agrupada por
    dia e o SQL direto na entidade Pagamento (baixas de 02/01 a 08/01/2027 dividido por 7);
  - **validar:** 42 de 42 consultas válidas;
  - **avaliar:** 30 de 30 respostas iguais ao esperado. Na pergunta nova, a Genie usou a medida
    `Média diária dos 7 dias anteriores` com o filtro em `Data da baixa`.
- **Docs atualizadas:** sustentação (meta 30/30) · framework (P21) · Situação · passo a passo do spec

### Médias móveis da recuperação no painel financeiro e no Power BI (N23)
- **O que mudou:**
  - **Painéis AI/BI:** um dataset novo, `ds_recuperacao_dia` (por dia da baixa, sobre a `mv_recuperacao`), e o
    gráfico "Valor recuperado por dia e médias móveis" na página de Recuperação dos 2 painéis. São 3 linhas: o
    recuperado no dia e as médias diárias dos 7 e dos 30 dias anteriores. As cores vêm do tema de `docs/marca/marca.json`.
  - **Power BI:**
    - 4 medidas na tabela Recuperação: o valor dos 7 e dos 30 dias anteriores, com `DATESBETWEEN` de `_d - N` a
      `_d - 1`, e as médias, que dividem por 7 e por 30;
    - o mesmo gráfico nas 2 páginas de Recuperação;
    - 2 indicadores novos na referência.
- **Por quê:** item N23. As medidas de janela entraram na metric view em 30/11 (N11), mas não chegavam ao painel nem ao
  Power BI.
- **Decisão de desenho:** o gráfico do painel mostra a carteira inteira, e os filtros de produto, canal e forma do
  analista não se aplicam a ele. Com essas colunas no `GROUP BY`, o dia sem baixa numa fatia não vira linha, e a soma
  das médias das fatias ficaria abaixo da média da carteira. No Power BI, a medida segue os filtros, porque o
  calendário tem todos os dias.
- **Onde:**
  - `paineis_financeiros/gerar_paineis.py` e `src/*.lvdash.json`;
  - `paineis_financeiros/powerbi/gerar_powerbi.py`, `projeto/**` e `VALORES_DE_REFERENCIA.md`;
  - os READMEs dos painéis e do Power BI, `docs/07_SUSTENTACAO.md` e `docs/04_FRAMEWORK.md`;
  - no workspace, os 2 painéis, com `bundle deploy -t dev`.
- **Conferência:**
  - **painéis:** a conferência da estrutura passou (versões, grade, campos). O deploy mudou os 2 painéis, e o
    publicado tem o widget novo. O dataset devolve 235 dias, de 20/05/2026 a 09/01/2027; o primeiro dia não tem média,
    porque não há dia anterior;
  - **Power BI:** 51 medidas e 84 visuais. Os 104 arquivos são válidos nos esquemas oficiais;
  - **paridade:** 23/23. As médias de 7 e de 30 dias na última baixa (09/01/2027), calculadas em SQL com a lógica do
    DAX, deram R$ 202.212,90 e R$ 215.332,73, iguais ao painel.
  - **Não verificado:** o gráfico renderizado. O navegador embutido pede login no Databricks, e o Power BI precisa do
    Desktop (C07).
- **Docs atualizadas:** READMEs dos painéis e do Power BI · sustentação (meta 23/23) · framework (P23) · Situação

### Exportação semanal dos históricos que o código não recria (N21)
- **O que mudou:**
  - Script novo, `governanca/exportar_historicos.py`, com uma lista fixa de 6 tabelas e das colunas de cada uma.
  - A primeira exportação está em `historicos/2026-12-01/`: 6 CSVs (4.047 linhas) e o manifesto.
  - O `backlog coletar` do loop passou a criar o item `HIST-<ano>-<semana>` quando a última pasta tem 7 dias ou mais.
  - O AGENTS.md registra a pasta como gerada e como evidência.
- **Por quê:** o inventário de 30/11 mostrou que esses históricos só existem no workspace, e o código não os recria.
- **Onde:** `governanca/exportar_historicos.py`, `historicos/` (com README), `noturno/noturno.py` (coletor) e
  `AGENTS.md`.
- **Conferência:**
  - **conferir:** 808 kB, abaixo de 1 MB; o número de linhas e as colunas batem com o manifesto, e nenhuma célula
    parece e-mail ou CPF;
  - **idempotência:** rodar de novo no mesmo dia gerou a mesma pasta;
  - **coletor:** com a pasta de hoje, não cria item; sem pasta, cria o `HIST-2026-49`.
  - **Duas paradas da trava antes de gravar, e o que foi ajustado:**
    - um `rule_fingerprint` (hash) com 11 dígitos seguidos: o padrão de CPF agora ignora dígitos colados a letras;
    - um `job_run_id` com 11 dígitos: os IDs de execução do Databricks ficam fora do teste.
  - **Fora da exportação:**
    - as linhas `check_metrics` do `dq_metrics`, JSON de até 20 kB por linha, pelo tamanho;
    - as colunas de usuário e de amostra do dado.
  - **Nomes de pessoa:** nenhum nome de pessoa nos nomes de execução e de view exportados.
- **Docs atualizadas:** `historicos/README.md` · AGENTS.md (fonte × gerado) · backlog

### A noite de 01/12 se perdeu com a tampa fechada (L117)
- **O que mudou:** a lição L117 e um limite novo no README do loop.
  - O Mac dormiu às 00:02 com a tampa fechada, e a tarefa agendada só disparou às 06:49.
  - O preflight parou, porque 06:49 está dentro do horário proibido.
  - O README agora diz como evitar (tomada e tampa aberta) e como recuperar a noite (rodada à mão depois das 07:00).
- **Por quê:** a rodada atrasada concluiu, errado, que o agendamento estava fora da janela. O `pmset -g log` mostrou
  que a causa foi o sono do Mac.
- **Onde:** `docs/03_LICOES_APRENDIDAS.md`, `docs/04_FRAMEWORK.md` (P29: 117 lições) e `noturno/README.md`.
- **Conferência:**
  - **Mac:** o `pmset -g log` mostra "Clamshell Sleep" às 00:02:59 e depois só acordadas de manutenção;
  - **tarefa agendada:** o histórico mostra a execução às 06:49, parada no preflight;
  - **carga:** a das 05:00 deu SUCCESS, porque roda no Databricks e não depende do Mac.
- **Docs atualizadas:** lições (L117) · framework (P29) · README do loop

---

## 30/11/2026

### P19 com as médias móveis da recuperação (N25)
- **O que mudou:** a P19 do framework ganhou as 4 medidas de média móvel da `mv_recuperacao`:
  - o valor recuperado nos 7 e nos 30 dias anteriores;
  - a média diária de cada janela.

  Entraram também a prova de 30/11 e três cuidados: o `trailing` não conta a própria data, o dia sem baixa entra como
  zero, e as tags voltam com o `aplicar_semantica.py` depois de recriar a metric view.
- **Por quê:** item N25 do backlog. As medidas entraram na metric view de manhã (N11), mas o framework ainda não as
  citava.
- **Onde:** `docs/04_FRAMEWORK.md` (P19), o relatório `noturno/noites/2026-11-30.md` (rodada à mão das 20:30) e o
  backlog.
- **Conferência:** `noturno.py checar` sem falha, com o `validar_docs`. A rodada à mão fez só este item: o dia UTC
  estava em 67,94 do teto de 70 DBU, e depois das 21:00 a cota já é a da rodada das 00:30 e da carga das 05:00 (L113).
  Os 7 itens B ficam para a rodada das 00:30.
- **Docs atualizadas:** framework (P19) · relatório da noite · backlog

### C09 aplicado no job do DQX Studio; a PLT05 é recusada pelo Free Edition
- **O que mudou:**
  - **C09:** o job `dqx-studio-task-runner` ganhou as tags `project: pos_venda` e `team: squad-pos-venda` e uma
    descrição. As 3 tags que o app tinha posto continuam.
  - **PLT05:** o `warehouses edit` com as tags `project: compartilhado` e `team: plataforma` foi recusado com
    "Editing warehouse is not available to free users". O warehouse ficou como estava (L116).
- **Por quê:** o dono autorizou aplicar o C09 e o PLT05 a partir dos rascunhos.
- **Onde:**
  - no workspace, só o job `dqx-studio-task-runner`;
  - no repositório: `noturno/rascunhos/C02_C09_PLT05_tags.md`, o README dos rascunhos, `noturno/itens.json` e
    `noturno/BACKLOG.md`.
  - **Backlog:**
    - C09 feito;
    - CF-PLT05-fora bloqueado;
    - CF-PLT01-fora e CF-PLT02-fora fecham sozinhos quando a tabela de sistema registrar a mudança.
- **Conferência:**
  - **job:** o `jobs get` de depois tem as 5 tags e a descrição, e o job continua com 1 tarefa e o timeout de
    14.400 s, como antes;
  - **tabela de sistema:** a `system.lakeflow.jobs` ainda mostra a versão de 19/11. A PLT01 e a PLT02 sobem quando
    ela registrar a mudança, o mais tardar na sonda das 06:45;
  - **warehouse:** o `warehouses get` de depois é igual ao de antes, sem tags.
- **Docs atualizadas:** lições (L116) · framework (P29: 116 lições) · Situação · backlog

### Pendências de outro dono, de gatilho e do dono: uma versão pronta para cada uma
- **O que mudou:**
  - **Conserto na conformidade (CF-DOC01):** o filtro dos catálogos de sistema passou de `NOT IN` pelo nome exato para
    a função `fora()`, que tira os catálogos internos pelo prefixo. A DOC01 caiu de 72 para 56 pendências: 16 eram
    ativos de catálogos internos dos painéis (L114). Duas variáveis sem uso saíram do gerador.
  - **Rascunhos em [noturno/rascunhos/](../noturno/rascunhos/README.md), nada aplicado:**
    - `conserto_views_billing.sql` (CF-USO03): recria as 22 views quebradas na ordem de dependência, com a definição
      atual, `WITH SCHEMA EVOLUTION` e a descrição de cada uma;
    - `descricoes_outros_donos.sql` (CF-DOC01): `COMMENT ON TABLE` para os outros 34 ativos;
    - `C02_C09_PLT05_tags.md`: os comandos das tags e da descrição no job do DQX Studio e no warehouse, e a proposta
      de budget policies;
    - `C03_pedido_observabilidade.md`: o pedido pronto ao dono do bundle, com custo e timeouts medidos;
    - `C07_D02_power_bi.md`, `D01_vigencia_barreira.md`, `C14_D04_loop_no_framework.md` e `C08_base_real.md`.
  - **D03:** os 2 decks foram abertos no app para o dono. O navegador embutido pede login no claude.ai.
  - **Backlog:** 17 itens com uma nota dizendo onde está a versão pronta.
- **Por quê:** o dono pediu uma versão pronta de cada pendência que depende de outro dono, de um gatilho ou dele, e o
  histórico atualizado depois.
- **Onde:**
  - `conformidade/gerar_conformidade.py`, `conformidade.sql` e `conferencia.json`;
  - no workspace, a view `pos_venda.conformidade.ativos`, recriada pelo `aplicar`. O schema não tem tags, então nada
    se perdeu (L21);
  - `noturno/rascunhos/`, `noturno/itens.json` e `noturno/BACKLOG.md`.
- **Conferência:**
  - **conformidade:** `conferir` com 9 de 9 checagens ok e 281 pendências. A DOC01 verifica 236 ativos, e nenhuma
    pendência ficou em catálogo interno;
  - **views:** `DESCRIBE QUERY` de cada definição, com as dependências trocadas por CTEs. As 22 falham hoje e compilam
    com o conserto, sem gravar nada (L115);
  - **SQL dos rascunhos:** os 56 nomes batem com as pendências DOC01 de 30/11;
  - **números dos rascunhos:**
    - os alertas do bundle de observabilidade custaram US$ 97,99 em 30 dias (338 consultas), 43% do warehouse;
    - a maior duração dos 6 jobs sem timeout, em 60 dias, vai de 1 min 16 s a 17 min.
- **Docs atualizadas:** lições (L114, L115) · framework (P29: 115 lições) · Situação · backlog

### Backlog: os 3 pontos das médias móveis que tinham ficado de fora
- **O que mudou:** 3 itens novos no backlog do loop:
  - **N23 (B):** as médias móveis de 7 e 30 dias da recuperação no painel financeiro e no Power BI, com as cores de
    `docs/marca/marca.json`;
  - **N24 (B):** uma pergunta de avaliação da Genie sobre média móvel, com o gabarito em SQL direto;
  - **N25 (A):** a P19 do framework com as médias móveis. O deck e o documento ficam para a sessão com o dono.
- **Por quê:** pedido do dono. As médias móveis entraram hoje só na `mv_recuperacao`, sem chegar ao painel, ao Power
  BI, à avaliação da Genie nem ao framework.
- **Onde:** `noturno/itens.json` e `noturno/BACKLOG.md`.
- **Conferência:** `backlog proximo` traz N21, N23, N24, N25, N12, N13, N19 e N22, com os 3 novos em prioridade 3 e
  4; `noturno.py checar` sem falha.
- **Docs atualizadas:** nenhuma, fora o backlog

### Rodada à mão das 07:10: modelo de dados, FinOps, 41 descrições, inventário e médias móveis
- **O que mudou:**
  - **N20 e N09:** a chave `(dia, fonte, dimensao)` da `dq.v_painel_dimensao` entrou em `CHAVES`, e o modelo de dados
    foi gerado, aplicado e conferido (161 entidades, 126 relacionamentos, 131 chaves).
  - **N04:** a FinOps conferida pela primeira vez desde 23/11; `finops/conferencia.json` regenerado.
  - **CF-DOC04:** 41 descrições de coluna com menos de 15 caracteres corrigidas na fonte (`gerar_finops.py`,
    `descricoes_colunas.py`, `gerar_powerbi.py`, `descricoes_painel.py` e `gerar_ontologia_sql.py`), com `finops.sql` e
    `ontologia.sql` gerados de novo. O mesmo texto foi gravado no workspace com `COMMENT ON COLUMN`, sem recriar view.
  - **N11:** 4 medidas na `mv_recuperacao`: o valor recuperado nos 7 e nos 30 dias anteriores, e a média diária de
    cada janela. Os dias são de calendário e não contam a própria data (`trailing`).
  - **N14:** inventário dos históricos que o código não recria, no [relatório](../noturno/noites/2026-11-30.md).
  - **Backlog:**
    - N21: exportação semanal dos 6 históricos pequenos;
    - C16: a quarentena do DQX Studio guarda CPF e e-mail sem a tag `dado_pessoal`;
    - N22: curva ABC de corretores, separada do N11.
- **Por quê:** o dono pediu para adiantar a fila de manhã, com a cota do dia, que não é a da rodada das 00:30 nem a
  da carga das 05:00 de amanhã.
- **Onde:** `governanca/` (modelo de dados, descrições, ontologia, semântica), `finops/`, `paineis_financeiros/powerbi/`,
  `dqx_studio/painel/`, `docs/modelo_dados/` e `noturno/`.
- **Conferência:**
  - **modelo de dados:** `conferir` com 19 ok e 0 falha; a chave nova é única (729 = 729, 0 nulos);
  - **FinOps:** as 19 visões respondem, a base FOCUS tem as mesmas 31.481 linhas do billing, e o custo de lista bate
    em US$ 1.406,92 por funcionalidade, por projeto e no rateio SQL;
  - **descrições:** 41 comentários gravados, 0 falha, e 0 coluna abaixo de 15 caracteres na `information_schema`;
  - **médias móveis:**
    - iguais ao SQL direto na entidade Pagamento em 15/07, 01/10 e 09/01;
    - as medidas antigas (valor, quantidade e acumulado do ano por mês) iguais antes e depois de recriar a metric view;
    - `aplicar_semantica` devolveu as 8 tags e a certificação, e as Wikis estão em 161/161;
  - **inventário:** linhas, tamanho e tags de dado pessoal medidos em cada tabela.
- **Docs atualizadas:** modelo de dados · relatório de 30/11 · backlog · inventário

### Primeira triagem das regras gravada: 47 registros dado_ruim, aprovados pelo dono
- **O que mudou:**
  - **Workspace:** 47 registros em `pos_venda.regras.triagem_regras` (`T-2026-11-30-01` a `-47`), um por regra, versão
    e semana, cobrindo as 69 linhas da fila (semana × fonte × regra), de 30/11/2026 a 10/01/2027 no dado.
  - **Classificação:** todos `dado_ruim`. As falhas caem nas janelas dos incidentes injetados de propósito, e a regra
    acertou. No `email_ausente`, a decisão diz que vira `esperado` se a pergunta B3 aceitar uma taxa.
  - **README do catálogo:** a seção "Primeira triagem gravada".
- **Por quê:** o dono aprovou sem ajuste a proposta do item N06, feita pelo loop na rodada de 30/11
  ([relatório](../noturno/noites/2026-11-30.md)). Gravar a triagem é decisão do dono (P41), e o loop não grava.
- **Onde:** `pos_venda.regras.triagem_regras` e `regras/catalogo/README.md`.
- **Conferência:**
  - `INSERT` com 47 linhas inseridas;
  - `v_triagem_pendente`: de 69 linhas para 0;
  - `triagem_regras`: 47 registros, 12 regras, todos `dado_ruim`, um único dono (`financeiro_pos_venda`) e ids de 01 a
    47 sem repetição;
  - `v_retroalimentacao`: as triagens aparecem por regra, com 0 semana pendente e taxa de falso positivo 0.
- **Docs atualizadas:** regras/catalogo/README.md

### Noturno N05 e N18: linha de base da sustentação e o conferir da conformidade de madrugada
- **O que mudou:**
  - **N05:** [07 · Sustentação](07_SUSTENTACAO.md) com a linha de base de 30/11 ao lado da de 24/11:
    - carga com mediana de 14,83 min e p95 de 16,94 min, em 18 execuções;
    - a tarefa nova `gold_fato_baixa`;
    - o `ligar_dqx_studio` passou a levar 2,3 min quase todo dia;
    - SLA no prazo de 25 a 29/11.
    A sugestão de timeout subiu de 33 para 34 min. Ficou no item N19, sem mexer no job de madrugada.
  - **N18:** o `conferir` da conformidade olha o último dia do histórico, que pode ser hoje ou ontem, e diz qual
    conferiu. Antes, rodado antes da sonda das 06:45, acusava "0 = 28".
- **Por quê:** itens N05 e N18 (o N18 apareceu na conferência do CF-DOC02, nesta mesma noite).
- **Onde:** `docs/07_SUSTENTACAO.md` e `conformidade/gerar_conformidade.py`.
- **Conferência:**
  - `sustentacao/gerar_sustentacao.py conferir`: ok, com 275 execuções de job e 379 de tarefa iguais às tabelas de
    sistema;
  - `pos_venda.sustentacao.linha_base`, `sla_diario` e `desvios` de 23 a 29/11: todos os desvios da carga ficaram
    menos de 1 min acima do p95;
  - `conformidade/gerar_conformidade.py conferir` de madrugada: ok, com "28 = 28 em 2026-11-29 (1 dia antes de hoje)".
- **Docs atualizadas:** 07 · Sustentação · inventário

### Noturno N15: a dimensão de qualidade no workspace e a nota por dimensão no painel de qualidade
- **O que mudou:**
  - `pos_venda.regras.catalogo_regras` recriada pelo gerador, agora com a coluna `dimensao` no workspace;
    `v_falhas_regras` e `v_retroalimentacao` passam a trazer a dimensão da regra;
  - view nova `pos_venda.dq.v_painel_dimensao`: por dia, fonte e dimensão, as regras, os eventos avaliados, as
    checagens (avaliados × regras), os reprovados e a nota (1 − reprovados ÷ checagens). Na barreira só entram as
    regras de erro e cada evento barrado conta no primeiro motivo, então a nota da barreira é um teto;
  - painel "pos_venda · Qualidade de dados", página Visão geral: "Nota de qualidade por dimensão" (barras por fonte) e
    "Nota por dimensão e dia (barreira)" (linhas), com o filtro de dia. As cores são as séries da paleta do projeto
    (`docs/marca/marca.json`); ainda não há marca da empresa;
  - `conferir` do catálogo ganhou 2 checagens (dimensão no Unity Catalog igual ao YAML; nenhuma linha da
    `v_falhas_regras` sem dimensão) e `aplicar_e_testar.py` do painel, 1 (reprovados da view = `v_falhas_regras`,
    nota entre 0 e 1, ao menos 3 dimensões).
  - O DQX Studio não foi reaplicado: o `registro_studio.py` usa um mapa de dimensão próprio, por função, e não lê o
    `user_metadata` do catálogo.
- **Por quê:** item N15. A dimensão aprovada em 29/11 só existia no YAML e no repositório.
- **Onde:** `regras/catalogo/gerar_catalogo.py` (e o gerado `catalogo_regras.sql`), `dqx_studio/painel/views_painel.sql`,
  `descricoes_painel.py`, `gerar_painel.py` (e o gerado `src/pos_venda_qualidade.lvdash.json`), `aplicar_e_testar.py`,
  os READMEs de `regras/catalogo/` e `dqx_studio/painel/`; no workspace, os objetos de `pos_venda.regras`, a view nova
  em `pos_venda.dq` e o painel publicado.
- **Conferência:**
  - `gerar_catalogo.py testar`: todos passaram; `aplicar`: 10 comandos com sucesso; `conferir`: 14 de 14 regras com
    dimensão, 0 de 2.694 linhas da `v_falhas_regras` sem dimensão, barreira 6.712 = quarentena 6.712;
  - `auditar_metadados.py` e `aplicar_semantica.py` depois da recriação (L31): Wikis publicadas 160/160;
  - a view nova saiu sem as tags governadas (TAG01 e TAG02 na conformidade), porque a auditoria rodou antes de ela
    existir. `auditar_metadados.py` de novo e `aplicar_semantica.py --so-tags`: 5 tags criadas (`domain`, `data_owner`,
    `subject_area` = qualidade, `atualizacao` = diaria e o subdomínio). As pendências somem na sonda das 06:45;
  - `aplicar_e_testar.py`: 8 datasets com dados (`ds_dimensao` 729 linhas, `ds_dimensao_barreira` 708) e 6 checagens ok;
  - `gerar_painel.py`: conferência ok, 30 widgets; `bundle deploy -t dev`: 1 painel alterado; a versão publicada traz
    os 2 widgets novos. A renderização na tela não foi vista.
- **Docs atualizadas:** regras/catalogo/README.md · dqx_studio/painel/README.md · inventário

### Noturno N02 e N03: Genie e Power BI depois da entidade Pagamento ler a fact_baixa
- **O que mudou:** nada no código. A Genie foi reavaliada e a paridade do Power BI refeita depois da mudança de 28/11.
- **Por quê:** itens N02 e N03, abertos pelo trade-off registrado em 28/11.
- **Onde:** `governanca/genie/avaliacao.json` (resultado novo da avaliação).
- **Conferência:**
  - `governanca/genie.py avaliar`: 29 de 29 respostas iguais ao esperado, sem ajuste de gabarito;
  - `gerar_powerbi.py referencia`: paridade 21 de 21 (100%) na foto de 09/01/2027; `VALORES_DE_REFERENCIA.md`
    regenerado saiu idêntico ao do repositório, porque a carga diária roda com a data real e as fotos já iam até
    09/01/2027 (lição de 28/11 sobre a carga que regravava a foto existente).
- **Docs atualizadas:** nenhuma

### Noturno CF-DOC02: descrição da dim_forma_pagamento do medalhão legado
- **O que mudou:**
  - a descrição da `dim_forma_pagamento` nos schemas `gold_sql` e `gold_ldp` tinha 28 caracteres ("Dimensao forma de
    pagamento.") e não dizia grão nem uso. Agora diz o grão (1 linha por forma), os valores, o grupo e para que serve;
  - o gerador do medalhão ganhou o modo `python3 medalhao/gerar_sql.py descricoes`: lê as descrições atuais numa
    consulta e grava com `COMMENT ON TABLE` só as que mudaram, sem recriar tabela nem rodar o pipeline, que continua
    pausado.
- **Por quê:** pendência DOC02 da conformidade (média). Recriar pelo job ou pelo pipeline gastaria cota e mexeria num
  bloco pausado; o comentário sozinho resolve.
- **Onde:** `medalhao/gerar_sql.py`, os gerados `medalhao/src/notebooks_sql/03_gold_sql.sql` e
  `medalhao/src/ldp/transformations/gold_dim_forma_pagamento.sql`, `medalhao/README.md`; no workspace, o comentário de
  `pos_venda.gold_sql.dim_forma_pagamento` e `pos_venda.gold_ldp.dim_forma_pagamento`.
- **Conferência:**
  - `gerar_sql.py` regenerado: só a linha do `COMMENT` mudou nos 2 arquivos gerados;
  - `gerar_sql.py descricoes`: 2 gravadas, 30 já iguais, 0 falhas; na segunda vez, 0 gravadas e 32 iguais;
  - `pos_venda.conformidade.pendencias` com DOC02: de 2 para 0;
  - `conformidade/gerar_conformidade.py conferir`: tudo ok, menos "histórico do dia com uma linha por regra" (0 = 28),
    porque o dia UTC já é 30/11 e a sonda só grava às 06:45. Não é efeito desta mudança; virou o item N18.
- **Docs atualizadas:** medalhao/README.md · inventário

## 29/11/2026

### Loop noturno: aviso de noite perdida e os 5 pontos que tinham ficado de fora
- **O que mudou:**
  - **Preflight:** o campo novo `noites_sem_relatorio` lista os dias entre o último relatório em `noturno/noites/` e
    hoje que ficaram sem relatório. Com algum dia na lista, vira aviso, e o relatório da noite diz quais faltaram.
    Antes, uma noite perdida (app fechado ou Mac dormindo) passava em silêncio.
  - **Backlog, com os 5 pontos da análise que não estavam em lista nenhuma:**
    - **N16 (A, prioridade 1):** a primeira rodada automática registra no relatório o que correu sem pedir permissão
      e o que o app recusou;
    - **N17:** este aviso, feito;
    - **D04:** mostrar o loop nos 2 decks e no documento do framework, depois de 7 relatórios;
    - **C14:** decidir se o loop vira uma prática nova do framework, depois de umas 2 semanas;
    - **C15:** decidir sobre a telemetria da CLI v1.27 em diante.
  - **Roteiro e modelo do relatório:** a linha das noites sem relatório. O plano do loop cita o aviso nos limites
    conhecidos.
- **Por quê:** pedido do dono, depois de revisar o que ficou de fora da análise de melhorias.
- **Onde:** `noturno/noturno.py`, `noturno/PROMPT.md`, `noturno/README.md`, `noturno/noites/README.md` e o backlog.
- **Conferência:**
  - `noites_sem_relatorio` testado em 5 casos:
    - noite normal: nenhum dia;
    - uma noite perdida: 01/12;
    - duas noites perdidas: 30/11 e 01/12;
    - rodada no mesmo dia: nenhum;
    - pasta sem relatório: nenhum;
  - na pasta real, para a rodada de 30/11, nenhum dia;
  - fila da noite: N16, CF-DOC02, N02, N03, N15, N05, N06 e N14. O N04 passa para a noite seguinte.
- **Docs atualizadas:** noturno/README.md, PROMPT.md e noites/README.md · inventário

### Lição L113: o teto de cota por billing não protege, e as 113 lições nos docs, decks e documento
- **O que mudou:**
  - **[L113](03_LICOES_APRENDIDAS.md):** entra em "Plataforma e Free Edition":
    - em 29/11, a cota acabou antes das 13:43, com a `system.billing.usage` ainda mostrando 30,5 DBU no dia;
    - a espera do CI de 5 em 5 s ajudou a esgotar a cota da API do GitHub;
    - o que protege é o teste do warehouse e o reconhecimento da cota a cada consulta (L01); o teto fica só como
      proteção extra; o loop segue sem o warehouse quando só a cota bloqueia, e espera o CI de 30 em 30 s.
  - **Contagens de 112 para 113 lições:**
    - P29 em [04 · Framework](04_FRAMEWORK.md);
    - "Pós-venda: entrega final", versão 33 (fechamento, no número e nas notas);
    - "Framework pós-venda: apresentação", versão 41 ("O que é" e "Operação");
    - documento do framework no Claude Docs, revisão 81 (P29).
  - **Plano do loop:** o limite conhecido do teto cita a L113.
- **Por quê:** pedido do dono, depois da primeira rodada do loop.
- **Onde:** `docs/03_LICOES_APRENDIDAS.md`, `docs/04_FRAMEWORK.md`, `noturno/README.md` e os 3 artefatos no Claude.
- **Conferência:**
  - `validar_docs.py`: 113 lições, de L01 sem buraco, e as contagens afirmadas iguais às reais;
  - **decks:** os 2 publicados sem conflito;
  - **documento:** a troca achou "lições (112)" na P29 e gravou "lições (113)" na revisão 81, sem outra mudança desde
    a 80;
  - **não conferido:** os slides renderizados (D03).
- **Docs atualizadas:** lições (L113) · framework (P29) · noturno/README.md · inventário

### Vigia do plugin pelo marketplace oficial do Claude
- **O que mudou:**
  - **Fonte nova no `noturno.py`:** `marketplace:databricks`, o commit e a versão que o marketplace oficial do Claude
    (`anthropics/claude-plugins-official`) publica para o plugin Databricks. Só essa versão se instala pela tela de
    plugins do app.
  - **Item de atualizar (`PLG-`):** agora nasce só quando o marketplace publica uma versão diferente da instalada. Antes,
    ele nascia quando o repositório da Databricks andava, e o dono não conseguia atualizar.
  - **Fonte que continua:** o repositório da Databricks (`plugin:databricks`) segue no vigia, para antecipar a triagem
    das skills.
  - **Backlog:** o PLG-f17757a7 e o C10 viraram descartados, com o motivo; o vigia novo cobre os dois.
  - **Docs:** a linha nova na tabela do vigia ([noturno/README.md](../noturno/README.md)), o passo do marketplace no
    roteiro, a nota em [05 · Skills](05_SKILLS_E_GANHOS.md) e a Situação (90 fontes, CLI v1.28.0).
- **Por quê:** pedido do dono. A triagem de hoje mostrou que o marketplace oficial ainda fixa o plugin na 0.2.28, e a
  0.2.56 existe só no repositório da Databricks.
- **Onde:** `noturno/noturno.py`, `noturno/fontes/estado.json`, o backlog e as docs citadas.
- **Conferência:**
  - `fonte_marketplace()` leu o commit `c1964266` e a versão 0.2.28 no marketplace, iguais ao instalado;
  - coletor testado nos dois casos: com o marketplace igual ao instalado, nenhum item; com o marketplace à frente, nasce
    `PLG-<commit>` com a versão publicada e a instalada. Com a CLI em dia, nenhum item de CLI;
  - `fontes verificar` leu 90 fontes, e a única mudança foi a fonte nova, aceita em seguida.
- **Docs atualizadas:** noturno/README.md e PROMPT.md · 05 · Skills · Situação · inventário

### Dimensão de qualidade das 14 regras, aprovada pelo dono (C12)
- **O que mudou:**
  - **Catálogo:** `regras/catalogo/catalogo_regras.yml` ganhou `dimensao` em cada regra, como o dono aprovou, sem
    ajuste. São 4 de completude, 6 de validade e 4 de consistência. A dimensão é da regra, não da versão: nenhuma
    versão nova nasceu e nenhuma versão aprovada mudou (P41).
  - **Gerador (`gerar_catalogo.py`):**
    - a lista `DIMENSOES`;
    - o `validar` reprova regra sem dimensão válida;
    - o `user_metadata` do DQX leva `dimensao`;
    - a tabela `catalogo_regras` ganhou a coluna `dimensao`, com descrição.
  - **Arquivos gerados de novo:** `dqx_codigo/checks_pendencias.yml`, o YAML do ensaio e `catalogo_regras.sql`.
  - **README do catálogo:** uma seção com a tabela das dimensões.
  - **Backlog:** C12 feito. Entrou o N15 (B), que aplica no workspace, leva a dimensão às visões de falhas e mostra a
    nota por dimensão no painel de qualidade, na rodada da noite, porque a cota de hoje acabou.
- **Por quê:** o dono aprovou a proposta da primeira rodada do loop, que vem da proposta 4 da revisão de 22/11 (padrão
  `dimensao_r18` do `regulatory_data_governance`).
- **Onde:** `regras/catalogo/` e `dqx_codigo/`.
- **Conferência:**
  - `gerar_catalogo.py testar`: 22 testes ok, 5 deles novos:
    - o ensaio mantém a dimensão;
    - toda regra tem dimensão válida;
    - o `user_metadata` leva a dimensão;
    - as contagens são 4, 6 e 4;
    - dimensão fora da lista é reprovada;
  - `gerar_catalogo.py validar`: 14 regras e 14 versões, YAML do DQX em dia;
  - os outros leitores do YAML e da tabela continuam funcionando: o `aplicar_dqx.py` só lê a chave `versao` do
    `user_metadata`, e os cenários do catálogo e o modelo de dados usam as colunas pelo nome.
- **Docs atualizadas:** regras/catalogo/README.md · inventário

### Nada se perde: arquivo da sessão, clone limpo, tarefa agendada no repositório e CLI v1.28.0
- **O que mudou:**
  - **Área temporária da sessão** (evidências das conferências, scripts de teste do SCD2 e das paridades, prévias dos
    decks): copiada para `~/Projects/databricks_estudo_arquivo/area_temporaria_2026-11-29/`, fora do repositório. Ela
    sumiria no próximo reinício do Mac.
  - **Clone limpo:**
    - o app tinha copiado para dentro do clone duas cópias antigas do repositório, sem Git, e elas travavam o
      preflight;
    - os 19 arquivos que só existiam nelas, e que o Git ignora, foram para os lugares certos: 6 resultados dos
      cenários e da paridade em `regras/resultados/`, o `model.bim` da auditoria e 12 esquemas do Power BI;
    - as duas cópias foram para `~/Projects/databricks_estudo_arquivo/copias_da_sessao_2026-11-29/`.
  - **[TAREFA_AGENDADA.md](../noturno/TAREFA_AGENDADA.md):** os campos e o prompt da tarefa, que só existiam na
    configuração do app, e onde fica cada coisa fora do repositório.
  - **Prompt da tarefa no app**, atualizado:
    - segue sem o warehouse quando só a cota bloqueia (`pode_sem_warehouse`);
    - espera o CI de 30 em 30 segundos.
    
    Antes ele mandava parar a cada `ok: false` e ganharia do roteiro.
  - **Databricks CLI:** da v1.13.0 para a v1.28.0, pelo `databricks_cli_1.28.0_darwin_arm64.zip` oficial. A v1.13.0
    ficou em `~/.local/bin/databricks.v1.13.0` para voltar atrás.
  - **Backlog:**
    - C11 feito;
    - o item do plugin espera o marketplace oficial do Claude, que ainda fixa a 0.2.28;
    - N14 novo: inventariar os históricos do workspace que o código não recria.
- **Por quê:** pedido do dono, com a lista do que fazer para não perder os dados.
- **Onde:** `noturno/` (`TAREFA_AGENDADA.md`, `README.md`, backlog), a tarefa `loop-noturno-pos-venda` no app,
  `~/.local/bin` e `~/Projects/databricks_estudo_arquivo/`.
- **Conferência:**
  - **área temporária:** 3.247 arquivos, com nomes e tamanhos iguais na origem e no arquivo. `backfill.log`, os
    `antes` e `depois` da fato e das metric views, o `conferir_modelo.log` e o `testar_scd2.py` são iguais byte a byte;
  - **cópias:** 553 e 387 arquivos antes e depois de mover; `git status` vazio no clone;
  - **arquivos ignorados:** os 19 estão no clone, e `git check-ignore` confirma que o Git os ignora;
  - **CLI:**
    - o SHA256 do zip bate com o `SHA256SUMS` do release, e o perfil `dbx-workshop` continua válido;
    - o `sql_util` reconhece a cota esgotada (testado com o warehouse sem cota);
    - o preflight lê o job da carga e a última execução (SUCCESS);
    - os 7 bundles validam, e a carga, o alerta e a sonda continuam UNPAUSED (o medalhão, PAUSED).
- **Docs atualizadas:** noturno/README.md · inventário

### Loop noturno, primeira rodada: fontes triadas, aceleradores avaliados e o loop segue sem cota
- **O que mudou:**
  - **Relatório** em [noites/2026-11-29.md](../noturno/noites/2026-11-29.md): 12 itens fechados (8 feitos e 4
    descartados por duplicidade) e 7 itens novos.
  - **Skills do plugin**, da 0.2.28 para a 0.2.56: nada muda no código, e uma nota em
    [05 · Skills](05_SKILLS_E_GANHOS.md) explica por quê:
    - a Genie continua no `serialized_space` versão 2, com um só item de instrução;
    - as metric views já estão na `version: 1.1`;
    - os 116 widgets já seguem a tabela de versões;
    - as referências da Genie mudaram de nome.
  - **Aceleradores:** o `regulatory_data_governance` e o `dbx-adoption-monitor` ficam sem instalar. As propostas 4 a 7
    da revisão de 22/11, ainda não aplicadas, viraram o N10 (feito: proposta de dimensão de qualidade para as 14
    regras), o N11, o N12 e o N13.
  - **Decisões do dono no backlog:** C11 (CLI v1.13.0 → v1.28.0), C12 (aprovar as dimensões) e C13 (regras de
    unicidade e de tempestividade).
  - **O loop aprendeu com a rodada:**
    - o `preflight` diz `pode_sem_warehouse`, e com a cota como único bloqueio o roteiro segue só com os itens A que
      não consultam (`backlog proximo --so-a`);
    - o CI passa a ser esperado de 30 em 30 segundos;
    - o coletor ignora as linhas do CHANGELOG já marcadas como resolvidas.
- **Por quê:** o dono pediu para continuar a primeira rodada agora. O app recusou o disparo automático da tarefa.
- **Onde:** `noturno/` (relatório, backlog, `noturno.py`, `PROMPT.md`, `README.md`, estado das fontes) e
  `docs/05_SKILLS_E_GANHOS.md`.
- **Conferência:**
  - **cota:** o warehouse estava `STOPPED` e recusava até `SELECT 1`, com a `system.billing.usage` mostrando 30,5 DBU
    no dia. O teto por essa tabela não protege, por causa do atraso; o teste do warehouse protege;
  - **plugin:**
    - a comparação foi direta entre o instalado e o commit atual, porque o compare do GitHub mostra os arquivos do
      plugin como novos depois da mudança de estrutura;
    - 21 arquivos de 11 skills comparados; 3 referências da Genie não existem mais com o nome antigo;
  - **painéis:** 116 widgets em 4 painéis, todos na versão da tabela nova;
  - **metric views:** 6 na `version: 1.1`;
  - **CLI:** notas das versões v1.14 a v1.28. Os bundles usam `schedule`, e nenhum usa `triggers[]`;
  - **flag nova:** o `preflight` só dá `pode_sem_warehouse` quando a cota é o único motivo. Testado com a árvore suja:
    `false`.
- **Docs atualizadas:** 05 · Skills · noturno/README.md e PROMPT.md · inventário

### Loop noturno: backlog de lacunas, vigia das fontes e agente agendado
- **O que mudou:**
  - **`noturno/`, novo:**
    - o [plano](../noturno/README.md): janela, o que o loop pode e o que nunca faz, ciclo, classes e vigia;
    - o [roteiro](../noturno/PROMPT.md) que o agente segue;
    - o `noturno.py`, com `preflight`, `fontes`, `backlog` e `checar`. O `checar` roda as verificações do CI e,
      opcionalmente, o `bundle validate` dos 7 bundles e os cenários BDD;
    - o backlog em `itens.json`, mostrado no `BACKLOG.md`;
    - o estado de partida das fontes em `fontes/estado.json`;
    - o modelo do relatório da manhã em `noites/`.
  - **Tarefa agendada no app Claude**, "Loop noturno pos_venda": todo dia por volta de 00:30, em modo Auto, no clone
    `~/Projects/databricks_estudo`, criado hoje a partir do GitHub (esta sessão rodava numa pasta temporária).
  - **AGENTS.md:** a exceção de autonomia do loop e a pergunta "o que o loop noturno fez".
  - **docs/README.md:** o loop no índice e na Situação.
- **Por quê:** pedido do dono:
  - aplicar o maior número de melhorias e lacunas mapeadas, e as que aparecerem nas execuções, num loop agêntico de
    madrugada;
  - ver sempre se as fontes das skills aplicadas mudaram e se a mudança faz sentido nos cenários.
  
  O dono escolheu commit direto no `main` e, no workspace, só o que é idempotente, com teto de cota.
- **Onde:** `noturno/`, `AGENTS.md`, `docs/README.md` e a tarefa `loop-noturno-pos-venda` do app, que fica fora do
  repositório.
- **Conferência:**
  - **teto de cota:** o consumo diário foi de 30 a 181 DBU nos últimos 11 dias, com uns 4 DBU entre 00h e 05h de
    Brasília. O teto ficou em 70 DBU no dia (UTC), e a cota zera às 21:00 de Brasília (L01);
  - **preflight** às 13:16: modo manual com prazo de 2 horas, CI do `main` success, última carga SUCCESS e 30,5 DBU no
    dia. Bloqueou só pela pasta `noturno/` ainda sem commit, como deve;
  - **fontes, 89 no total:**
    - 14 aceleradores da databricks-solutions, 3 bibliotecas, o plugin, a CLI, a org e 69 páginas, todas com HTTP 200;
    - o `urllib` do Python deste Mac não acha os certificados SSL, então as leituras passaram para o `curl` do sistema;
    - 3 páginas falharam na rajada e passaram na nova tentativa;
    - primeira verificação: as skills do plugin estão 92 commits à frente do instalado (0.2.28), em 9 das 11 skills
      usadas; a CLI local é a v1.13.0, contra a v1.28.0;
  - **backlog:** 21 itens mapeados à mão e 21 coletados (CHANGELOG dos últimos 14 dias, conformidade agrupada por
    regra, fontes, CLI e plugin), 42 no total. As regras de conformidade que são decisão do dono (EST03, EST04, PLT01,
    PLT03, PLT06) entram como classe C;
  - **verificações:** `noturno.py checar --bundles` passou nas verificações do CI e nos 7 bundles.
- **Docs atualizadas:** AGENTS.md · docs/README.md (índice e Situação) · inventário

### Fato de baixas nas 2 apresentações e no documento do framework
- **O que mudou:**
  - **Apresentação "Framework pós-venda: apresentação"**, versão 40:
    - **dados:** a linha da P05 ganhou o Kimball (transaction fact, type 2 e 7), as duas fatos e as 2 dimensões
      versionadas; a da P08 passou a 17 PKs; as notas explicam as duas fatos e o tipo 7;
    - **modelo:** 160 entidades, 126 relacionamentos, 130 com chave e Wiki em 160 de 160, também nas notas;
    - **governança:** 2.120 de 2.120 colunas principais e `dado_pessoal` em 539 colunas (as 7 a mais são os
      atributos de perfil de `dim_cliente_versao`); **resultados:** 2.120 de 2.120;
    - **o que é:** 112 lições e 69 fontes conferidas de 22 a 28/11; **operação:** 112 lições;
    - **fontes:** a linha do Kimball com as 6 páginas (as 4 da P05 entraram), e a data passou a "de 22 a 28/11".
  - **Apresentação "Pós-venda: entrega final"**, versões 31 e 32 (a 32 só passou "Qualidade e Genie" a 2.120 colunas
    descritas):
    - **slide novo da fato de baixas** (6º, depois da evolução da carteira): R$ 47,3 mi em 384 mil baixas, o valor pago
      por mês de maio de 2026 a janeiro de 2027 e 3 números: 760 mudanças de apólice guardadas como versão, 10.497 fotos
      com o status do dia diferente do de hoje e 0 diferença para os eventos de baixa da silver;
    - **fluxo de dados:** a gold passou de "34 mi linhas na fato diária" a "34 mi fotos e 384 mil baixas", também nas
      notas;
    - **sustentação:** uma linha da fato de baixas (0,41 min, 1 execução, em 29/11), e "gold: fato" passou a "gold: fato
      da foto";
    - **fechamento:** 112 lições, no número e nas notas; **governança:** Wiki em 160 de 160 nas notas; **regras:** as
      funções são usadas "pelas duas fatos", nas notas.
  - **Claude Docs**, documento "Framework pós-venda: o que aplicamos e por quê", revisão 80:
    - **Dados:** a abertura ganhou a frase do fluxo, e a linha da P05 ganhou as 4 fontes do Kimball, as duas fatos, as
      versões e o tipo 7;
    - **P08:** 17 PKs e as FKs das duas fatos (17 e 13);
    - **P29:** 112 lições;
    - **fontes:** uma linha do Kimball com as 4 páginas da P05.
- **Por quê:** pedido do dono, depois da fato de baixas e do SCD2.
- **Onde:** os 3 artefatos no Claude.
- **Conferência:**
  - **contagens do deck do framework:** 69 links distintos na seção Fontes de `docs/04_FRAMEWORK.md`; 2.120 colunas e
    `dado_pessoal` em 387 principais e 152 legadas, da auditoria de 28/11 (Situação); 160, 126 e 130 do
    `modelo_dados.py gerar` de 29/11. A releitura dos outros 13 slides não achou "110 lições", "157", "1.977" nem "532";
  - **números do slide novo:** consultas de 29/11 na `gold.fact_baixa`: 384.241 baixas e R$ 47.321.709,37 até 09/01/2027,
    a mesma foto dos outros slides. Os 9 meses somam R$ 47,33 mi por causa do arredondamento;
  - **10.497:** só as fotos com os dois status preenchidos e diferentes. Contando os status nulos (incidente I30), seriam
    21.911 em `ontologia.posicao_carteira`;
  - **760:** versões além da primeira em `dim_apolice_versao` (161.503 − 160.743);
  - **documento:** a releitura da revisão 80 mostra a linha da P05 com os 5 links e o item novo das fontes com os 4;
  - **não conferido:** o deck renderizado. O navegador embutido não abre arquivo local nem URL de dados.
- **Docs atualizadas:** nenhuma no repositório, fora este CHANGELOG

---

## 28/11/2026

### Fato das baixas e SCD2 (tipo 7) em apólice e cliente
- **O que mudou:**
  - **Gold, versões (SCD2):** `dim_apolice_versao` (161.503 versões de 160.743 apólices, até 3 por apólice) e
    `dim_cliente_versao` (112.841 versões de 107.877 clientes, até 4), no notebook `20_gold_dims`. A versão nasce dos
    eventos da silver: um retrato por chave e dia (o menor `pendencia_id`, o mesmo critério das dimensões atuais), e uma
    versão nova quando algum atributo muda. Vigência `[vigente_de, vigente_ate)`, `versao` e `versao_atual`. A do cliente
    guarda só o perfil (faixa etária, sexo, estado civil, profissão, renda, fumante, cidade, UF), sem identificador pessoal.
  - **Gold, tipo 7:** `dim_apolice` e `dim_cliente` continuam com o estado atual. A fato snapshot ganhou, no fim,
    `apolice_versao_sk` e `cliente_versao_sk`, a versão vigente no dia da foto (L112), com 2 FKs sem RELY.
  - **Gold, fato nova:** `fact_baixa`, 1 linha por pendência paga (PK `pendencia_id` RELY, agrupada por `data_baixa_sk`),
    com as mesmas chaves da snapshot, atuais e das versões no dia da baixa, e 13 FKs sem RELY. Notebook `35_fato_baixa`,
    que regrava a tabela inteira numa transação (`INSERT OVERWRITE`). A faixa sai de `regras.faixa_atraso`, como na
    snapshot.
  - **Job:** tarefa `gold_fato_baixa` depois de `gold_dimensoes`, em paralelo com a fato snapshot; `dq_metricas` espera as
    duas. São 8 tarefas.
  - **Ontologia:**
    - `pagamento` passou a ler a `fact_baixa` com as dimensões conformadas (antes lia os eventos BAIXA da silver, L111);
    - `posicao_carteira` ganhou `status_apolice_no_dia` (da versão), e motivo fora do cadastro passou a
      `NAO_CADASTRADO`;
    - `mv_carteira_em_aberto` ganhou a dimensão "Status da apólice no dia";
    - a entidade Pagamento aponta para `gold.fact_baixa`.
  - **Governança:** descrições das colunas novas; Wiki e certificação das 3 tabelas (20 certificadas no star schema e na
    silver); `aplicar_rely.py` com 17 PKs e as FKs das duas fatos; 3 relações lógicas no modelo de dados; a tarefa
    nova na matriz da sustentação.
- **Por quê:** pedido do dono, depois da análise "tabelão → fatos e dimensões". O valor recuperado é um fluxo, aditivo
  no tempo, e não tinha fato própria. A dimensão só guardava o estado de hoje, então uma foto antiga mostrava o status
  atual da apólice, e não o daquele dia.
- **Onde:**
  - código: `carga_diaria/gerar_carga.py` (notebooks 20, 30 e o novo 35), `carga_diaria/resources/carga_diaria.job.yml`,
    `governanca/gerar_ontologia_sql.py`, `ontologia.py`, `descricoes_colunas.py`, `aplicar_rely.py`, `modelo_dados.py`,
    `sustentacao/gerar_sustentacao.py`;
  - workspace: `pos_venda.gold.dim_apolice_versao`, `dim_cliente_versao`, `fact_baixa`, as 2 colunas e 2 FKs da fato
    snapshot, `pos_venda.ontologia.pagamento`, `posicao_carteira`, `mv_carteira_em_aberto`, `entidades`,
    `pos_venda.sustentacao.matriz_tarefas` e o job `pos_venda_carga_diaria` (deploy no `dev`, agenda ligada como antes).
- **Conferência:**
  - **Antes de criar, só leitura:** a versão atual bate com a dimensão atual em todos os atributos (0 diferença em
    apólice e em cliente); toda foto e toda baixa sem versão tem a chave natural nula (427 de 427 fotos e 28 de 28
    baixas na apólice; 376 e 23 no cliente).
  - **Execução avulsa das tarefas 20 e 35 (SUCCESS):** os mesmos números do teste; as dimensões atuais com as contagens
    de antes (160.724 apólices e 107.848 clientes); 13 de 13 FKs criadas.
  - **Fotos antigas:** um `MERGE` pela PK gravou as chaves das versões nas 34.026.469 fotos. A assinatura das 28 colunas
    antigas (`sum(hash(...))`) e o saldo (R$ 4.271.076.333,53) são iguais antes e depois.
  - **Baixas:** 384.241 e R$ 47.321.709,37, iguais aos eventos BAIXA da silver e à `ontologia.pagamento` de antes.
  - **Entidade Pagamento, de antes e de agora:** as mesmas 384.241 linhas e os mesmos valores. Mudou o rótulo de 535
    linhas, todas de incidentes de propósito (L111).
  - **Metric views:**
    - recuperação por mês (valor, baixas, multa e juros, acumulado no ano) idêntica nos 9 meses;
    - por forma, as 3 formas fora do cadastro viraram `NAO_CADASTRADA` (267 baixas, R$ 31.258,48), como painéis e Power
      BI já mostravam;
    - por produto e mês, 8 de 74 células mudaram de produto, com a soma do mês igual;
    - carteira por mês e por status atual idênticas; por motivo, o nulo virou `NAO_CADASTRADO`, com o mesmo saldo;
    - a dimensão nova soma o saldo de fechamento (R$ 33.213.719,68) e, na história toda, 10.497 fotos têm o status do
      dia diferente do atual;
    - "Status não informado" junta a chave nula e o incidente I30 (status nulo em 59 eventos).
  - **Views de qualidade da fato:** `dq.v_fato_snapshot_7d` e `v_fato_snapshot_janela` respondem (1.829.247 linhas cada).
  - **Chaves:** `aplicar_rely.py verificar` 17/17 únicas e sem nulo; `conferir` 17/17 PK com RELY, 17/17 e 13/13 FKs
    sem RELY.
  - **Governança:**
    - `aplicar_descricoes` gravou 41 colunas, 0 falha;
    - `aplicar_semantica` devolveu tags, certificação e Wikis (160/160), inclusive as da metric view recriada;
    - `garantir_view` devolveu tags e Wiki de `pagamento` e `posicao_carteira`.
  - **Modelo de dados:** 160 entidades, 126 relacionamentos e 130 chaves publicadas (120 testadas por dia). Na
    primeira rodada, o `conferir` falhou só na linhagem das 3 tabelas novas: `system.access.table_lineage` chega com
    atraso, e a API de linhagem já mostrava a origem certa. Em 29/11, depois da carga das 05:00 (8 tarefas, SUCCESS),
    a tabela de sistema trouxe a origem das 3: `silver.pendencia_evento` nas duas versões e 3 origens na `fact_baixa`.
    `modelo_dados.py gerar` e `conferir` rodaram de novo: 19 checagens ok, 0 falha, e as 130 chaves únicas nos dados.
- **Docs atualizadas:** framework (P05, com 4 fontes do Kimball; P08; P29 com 112 lições) · lições (L111, L112) · playbook (M4) ·
  sustentação (8 tarefas) · README da governança · AGENTS.md (onde está cada resposta) · Situação · modelo de dados · inventário.

### P41, P42 e P43 no documento do framework e no deck
- **O que mudou:**
  - **Claude Docs**, documento "Framework pós-venda: o que aplicamos e por quê", revisão 73:
    - **diagrama da visão geral:** ganhou a P41 em Qualidade, a P42 em Governança e a P43 na faixa de Reaplicação; a
      legenda passou a "11 camadas · 43 práticas";
    - **tabelas das camadas:** uma linha da P41 em Qualidade, da P42 em Governança e da P43 em Reaplicação, cada uma com
      origem, como aplicamos e por quê;
    - **mapa de gatilhos:** 3 linhas novas (P41, P42 e P43);
    - **fontes:** a página do DQX passou a citar a P41; as de constraints e de linhagem, a P42; a de tabelas de sistema,
      a P43. Entrou uma linha com as 5 páginas da P43 sobre quem pode o quê, e a data da conferência passou a "de 22 a
      28/11".
  - **Apresentação "Framework pós-venda: apresentação"**, versão 39:
    - **slide das camadas:** a P41 em Qualidade, a P42 em Governança e a P43 em Reaplicação, também nas notas;
    - **slide dos gatilhos:** linhas da P41 e da P42; a da P43 se juntou à da P38, e a fonte da tabela passou de 24 para
      21 px, para as 18 linhas caberem na altura que as 16 ocupavam;
    - **slide da reaplicação:** uma linha da P43 e a prova com o service principal nas notas.
- **Por quê:** pedido do dono. O documento detalhava 40 práticas e o deck não tinha a P43.
- **Onde:** os 2 artefatos no Claude.
- **Conferência:**
  - **Documento:** a releitura mostra as 3 linhas novas em cada lugar, com negrito e código, e os 5 links da P43 com
    endereço.
  - **Links:** os 9 endereços novos responderam HTTP 200 em 28/11.
  - **Diagrama:** foi visto renderizado antes de publicar; os nomes cabem nas caixas e a faixa cabe na largura.
  - **Deck:** a releitura da versão 39 mostra a P41, a P42 e a P43 nos 3 slides.
  - **Não conferido:** o deck renderizado. O navegador embutido não está logado no claude.ai e não abre arquivo local. A
    altura da tabela de gatilhos foi estimada pela conta de linhas, não vista.
- **Docs atualizadas:** nenhuma no repositório, fora este CHANGELOG

### Contagens no Claude Docs e nas apresentações: 43 práticas, 110 lições e 47 tarefas
- **O que mudou:**
  - **Claude Docs**, documento "Framework pós-venda: o que aplicamos e por quê", revisão 69:
    - a abertura passou de 42 a 43 práticas;
    - a P29 passou a 110 lições;
    - a P39 passou a "etapas 0 a 8" e 47 tarefas (dizia 0 a 7 e 37).
  - **Apresentação "Framework pós-venda: apresentação"**, versão 37:
    - a capa e a descrição da seção passaram a 43 práticas;
    - o slide "O que é" passou a 43 práticas e 110 lições;
    - o slide de operação passou a 110 lições;
    - os slides de reaplicação passaram a 47 tarefas.
  - **Apresentação "Pós-venda: entrega final"**, versão 30: o fechamento passou a 43 práticas e 110 lições, nos números e
    nas notas; o slide de reaplicação passou a 47 tarefas.
  - **Framework:** a prova da P39 dizia 41 tarefas; o modelo tem 47 desde o spec 2 (26/11).
- **Por quê:** pedido do dono, depois da P43 e das lições L108 a L110.
- **Onde:** os 3 artefatos no Claude e `docs/04_FRAMEWORK.md`.
- **Conferência:**
  - releitura das versões publicadas: nenhum "42 práticas", "107 lições" nem "37 tarefas" sobrou nos arquivos alterados;
  - as contagens batem com `docs/validar_docs.py` (43 práticas, 110 lições, 31 fases);
  - as tarefas, com `specs/aplicar-base-bruta/modelos/TAREFAS.md` (47 tarefas, de T0.1 a T8.4);
  - **não feito:** o documento do Claude Docs não detalha a P41, a P42 nem a P43. O diagrama dele mostra 40 práticas,
    com essa legenda, e o mapa de gatilhos não tem as linhas delas. O deck do framework não tem slide da P43.
- **Docs atualizadas:** framework (prova da P39)

### N0 provado com um service principal sem privilégio e os 4 caminhos que faltavam (P43, L109, L110)
- **O que mudou:**
  - **Detector pela REST.** O `cenario.py` passou a usar só a API REST: pelo CLI na máquina e pelo SDK dentro de um job.
    - Lê privilégio também pelas permissões efetivas do Unity Catalog.
    - Ganhou `provar`, que cria e apaga tabela, função, metric view, job, pipeline e painel de teste.
    - Ganhou `reescrever`, que refaz o `CENARIO.md` a partir do `cenario.json`.
    - Os requisitos dos caminhos ficaram mais estritos: quem grava pede schema próprio, e quem usa app pede quem conceda
      o acesso do app aos dados.
  - **`governanca/cenario_prova.py` (novo).** Cria um service principal de teste sem grants e roda o detector num job
    com `run_as`, sem segredo. Depois `conceder` dá só o que o N0 pede, e `limpar` apaga tudo.
  - **Caminhos N0:**
    - **modelo de dados:** `--linhagem api|sistema|auto`, com nova tentativa quando a taxa é limitada e `comparar_linhagem`.
      A linhagem passou a contar só tabelas que existem: o modelo listava a tabela apagada `gold._tmp_paridade_fato_antes`;
    - **sustentação:** `--nivel N0`, `coletar_api` (tabelas `api_*` com as colunas e o vocabulário de `system.lakeflow`)
      e `comparar`;
    - **conformidade:** `--nivel N0`, a ação `recursos` (jobs e warehouses pela API, em `recursos.json`) e o
      `--schema`;
    - **semântica:** `--nivel N0`, sem tags governadas, domínio nem Pages, e `--simular`.
  - **Testes:** `cenario.py testar` passou de 30 para 38, entre eles a checagem de que o SQL N0 da conformidade e da
    sustentação não lê tabela de sistema nem a FinOps.
- **Por quê:** pedido do dono ("provar o N0 com um service principal de teste sem grants" e "construir ou adaptar os 4
  caminhos que faltam no N0").
- **Onde:**
  - `governanca/cenario.py`, `governanca/cenario_prova.py` e `governanca/cenario/` (o workspace, a simulação e
    `prova_n0/`);
  - `governanca/modelo_dados.py` e `docs/modelo_dados/`;
  - `sustentacao/gerar_sustentacao.py` e `sustentacao_n0.sql`;
  - `conformidade/gerar_conformidade.py`, `conformidade_n0.sql` e `recursos.json`;
  - `governanca/aplicar_semantica.py`.
  - **No workspace:** o service principal `pos-venda-cenario-n0-teste`, o job `pos_venda_cenario_prova`, a pasta
    `/Workspace/Shared/pos_venda_cenario_prova` e os schemas de teste `pos_venda.cenario_n0`, `workspace.conformidade_n0`
    e `workspace.sustentacao_n0`, todos criados e apagados nesta prova. Ficou na lixeira do service principal o painel
    de teste do `provar`.
- **Conferência:**
  - **`cenario.py testar`:** 38 de 38.
  - **Prova com o service principal, sem grants:** abaixo do N0.
    - Cria e apaga job e painel, roda em serverless e lê o `system.information_schema`.
    - Não lê a base, não cria tabela nem pipeline (falta `USE CATALOG`) e não lê nenhuma das 20 tabelas de sistema.
  - **Prova só com `SELECT` na base e um schema próprio:** nível **N0**, com 12 de 13 blocos.
    - Criou a tabela a partir da base, a função (deu 2), a metric view, o job, o pipeline e o painel.
    - A Genie ficou "provável". Para o N1, faltam as tabelas de sistema, as tags governadas e o service principal.
  - **Limpeza:** 0 service principal, 0 job, a pasta e os 3 schemas de teste inexistentes depois do `limpar`.
  - **Sustentação** (`comparar`, N0 contra N1): iguais execução por execução em execuções de job (256), tarefas (352),
    updates de pipeline (18), linha de base (23) e SLA (30). A duração do update difere em até 4,6 s.
  - **Conformidade** (N0 contra N1, linha a linha):
    - 25 de 28 regras iguais;
    - USO02 e OTM01 "sem dados" por desenho;
    - USO03 igual depois da sonda: 164 de 186 views respondem.
  - **Linhagem:** na comparação completa, 200 ligações na tabela de sistema e 194 na API, todas as 194 nas duas e
    nenhuma só na API. As 6 a mais envolvem 5 tabelas apagadas (nenhuma está no `information_schema`), que o filtro de
    tabelas existentes tira. A segunda comparação, já com o filtro, parou no limite de taxa: uma tabela ficou sem
    resposta depois de 7 tentativas. A paridade com o filtro sai da conta, não de um segundo run completo.
  - **Semântica** (`--simular`):
    - plano N1 de 1.636 tags, 157 Wikis e 18 Pages;
    - plano N0 de 1.556 tags (80 de domínio ficam de fora) e 157 Wikis, sem Pages;
    - 1.391 das tags N0 usam chave governada neste workspace.
  - **Sem regressão no N1:** `conformidade.sql`, `sustentacao.sql`, o painel e o bundle da sustentação gerados
    idênticos, byte a byte, aos de antes.
  - **Saídas:** sem e-mail, host nem identificador (varredura L70); `docs/validar_docs.py`: "documentação ok".
  - **Não conferido:**
    - a semântica N0 e a Genie aplicadas por uma identidade sem privilégio;
    - a coleta da sustentação rodando como job agendado;
    - um segundo run completo de `comparar_linhagem` com o filtro: a API limitou a taxa;
    - as Wikis do workspace, que ainda mostram a tabela apagada na linhagem até a próxima `aplicar_semantica.py`.
- **Docs atualizadas:** framework (P43, 110 lições) · lições (L109, L110) · guia 06 (etapa 0) · AGENTS.md (fonte ×
  gerado, onde está cada resposta) · READMEs da conformidade, da sustentação e da governança · docs/README (situação) ·
  modelo de dados · inventário

### Detector de cenário: cada bloco com um caminho só por código, escolhido pelo acesso (P43)
- **O que mudou:**
  - **`governanca/cenario.py` (novo).** Descreve 13 blocos em três níveis: N0 (só código), N1 (plataforma) e N2 (apps).
    Cada bloco lista os caminhos do mais completo para o mais simples, e há 20 capacidades.
    - **`detectar`:** testa as capacidades só com leitura e escolhe, por bloco, o primeiro caminho que cabe. Diz o que
      falta para o completo e a quem pedir, e grava `CENARIO.md` e `cenario.json` sem usuário, e-mail nem host.
    - **Vagas de app:** conta as vagas uma vez para todos os blocos, sem contar o app já instalado.
    - **Opções:** `--nivel-max` simula um nível mais baixo do que o acesso permite (N0: tudo em código), e `--sem-app`
      registra a decisão do dono de não usar app num bloco.
    - **`testar`:** 30 testes sem rede, agora também no CI.
  - **Etapa 0.** O guia 06, o spec (versão 2.1), o passo a passo e o modelo de tarefas rodam o detector na T0.2, com a
    saída em `specs/<nome>/CENARIO.md`. O Passo 0 do playbook aponta para ele.
  - **Prática P43 e lição L108.**
- **Por quê:** pedido do dono. Ele quer um cenário sem app e sem privilégio elevado, em que a implementação dê as
  opções, escolha a mais adequada no momento e diga o que falta para a mais completa.
- **Onde:**
  - `governanca/cenario.py`, `governanca/cenario/` (este workspace) e `governanca/cenario/simulacao_n0/` (simulação só
    por código);
  - `.github/workflows/ci.yml`;
  - `docs/06_GUIA_BASE_BRUTA.md`, `specs/aplicar-base-bruta/` (SPEC, PASSO_A_PASSO e `modelos/TAREFAS.md`) e
    `docs/02_PLAYBOOK.md`;
  - no workspace, nada mudou: o detector só lê.
- **Conferência:**
  - **`cenario.py testar`:** 30 de 30, entre eles:
    - os acessos de exemplo N0, N1 e N2;
    - uma vaga e nenhum app; os dois apps instalados; nenhuma vaga;
    - a decisão do dono e a simulação do N0 com acesso N2;
    - a limpeza de e-mail e host.
  - **`detectar` neste workspace** (destino `pos_venda`, base `landing.pagamentos_pendentes_one_table`, limite de 3
    apps, `--sem-app avaliacao_genie`): nível **N2**, com 12 capacidades provadas por leitura e 8 prováveis.
    - Provadas:
      - a leitura da base e o warehouse;
      - os privilégios de dono do catálogo (criar tabela, função e materialized view; conceder);
      - o `information_schema` e a linhagem;
      - as tabelas de sistema que sustentação (5), FinOps (9) e conformidade (6) citam;
      - 1 de 3 service principals com o dono no papel de usuário.
    - Prováveis: jobs, serverless, pipelines, painéis, Genie, tags governadas, vaga de app (2 de 3 em uso) e Lakebase.
    - A qualidade e a prontidão reconhecem os apps instalados (`dqx-studio`, `genie-ontology-readiness`). A avaliação
      da Genie fica no scanner, pela decisão já tomada no AGENTS.md.
  - **Simulação do N0** (`--nivel-max N0`): 12 de 13 blocos cabem. O FinOps não tem caminho sem `system.billing`.
    Tags simples, modelo sem linhagem, sustentação pela API de jobs e conformidade só pelo `information_schema` ainda
    não estão prontos no repositório.
  - **Destino num schema** (`pos_venda.gold`): CREATE TABLE, CREATE FUNCTION e CREATE MATERIALIZED VIEW lidos do
    schema. Sem `--base`, `ler_base` sai "não testado" e o nível cai para "abaixo do N0", como esperado.
  - **Dois defeitos do primeiro run, corrigidos e cobertos por teste:**
    - a mesma última vaga de app dada a três blocos (L108);
    - a nota de vaga aparecendo em blocos sem app.
  - **Saída:** sem e-mail, usuário nem host (varredura L70); `docs/validar_docs.py`: "documentação ok".
  - **Não conferido:**
    - o N0 com uma identidade sem privilégio de verdade: aqui o dono é admin e dono do catálogo;
    - as capacidades prováveis, que só se provam criando o objeto (gates G5, G6 e G8);
    - as contagens no documento do framework no Claude Docs e nas 2 apresentações, que ainda dizem 42 práticas e 107
      lições.
- **Docs atualizadas:** framework (P43, mapa de gatilhos, diagrama e 43 práticas) · lições (L108) · playbook (Passo 0) ·
  guia 06 (etapa 0) · spec 2.1, passo a passo e TAREFAS · AGENTS.md (onde está cada resposta e fonte × gerado) ·
  README · docs/README (situação) · governanca/README · inventário

### Pendências da revisão: trilha A num run real, "mês anterior" da FinOps e contagens
- **O que mudou:**
  - **trilha A:** conferida num run real do notebook 40 implantado. Foi um run avulso, sem mudar o job agendado.
  - **FinOps:** a visão `squad_custo_mensal` passou a comparar com o mês de calendário anterior
    (`add_months(mes, -1)`), no lugar de `lag()`, que pulava o mês sem custo (mesma classe da L104).
  - **`gerar_finops.py aplicar`:** recria a visão que mudou por `garantir_view`, que devolve descrições, tags e Wiki.
    Aceita nomes de visões; com nomes, só recria a metric view quando ela é nomeada (L31).
  - **contagens:** o documento do framework no Claude Docs e as 2 apresentações passaram a 107 lições.
- **Por quê:** pedido do dono ("fazer as pendências apontadas"), depois da revisão independente.
- **Onde:**
  - `finops/gerar_finops.py`, `finops/finops.sql` e `finops/README.md`; lição L104;
  - no workspace: a visão `pos_venda.finops.squad_custo_mensal` (recriada) e o run avulso `pos_venda_ensaio_trilha_dqx`;
  - no Claude: o documento "Framework pós-venda: o que aplicamos e por quê" e as apresentações "Framework pós-venda:
    apresentação" e "Pós-venda: entrega final".
- **Conferência:**
  - **trilha A:** run avulso 423664914951244, duas tarefas no notebook 40 implantado.
    - `trilha_dqx=A`: SUCCESS em 16 s, saída `{"app": null, "trilha": "A"}`.
    - `trilha_dqx=C`: falhou como esperado, com `ValueError: trilha_dqx deve ser A ou B, veio 'C'`.
  - **FinOps:** comparei as 16 linhas antes e depois. 13 são iguais e 3 mudaram, as 3 em que `lag()` comparava com um
    mês mais antigo, que agora ficam vazias:
    - `pos_venda`, Jobs, 11/2026: era +530.215%;
    - `dbx-community-rj`, Apps, 09/2026: era −82,4%;
    - `dbx-agentic-psp`, Genie, 11/2026: o mês anterior era 0.
  - **governança da visão:** a Wiki voltou e as 9 descrições de coluna continuam. Um segundo `aplicar
    squad_custo_mensal` dá "igual", e um nome desconhecido sai com erro.
  - **varredura:** não há outro `lag(` nem `lead(` no código do repositório.
  - `docs/validar_docs.py` → "documentação ok".
  - **Não conferido:** o `conferir` da FinOps, que regravaria `conferencia.json` (resultado de 23/11). A visão mudou só
    numa coluna de comparação, e o total de custo não depende dela.
- **Docs atualizadas:** lição L104; README da FinOps; Situação.

### Análise independente (Codex): 5 achados conferidos e corrigidos
- **O que mudou:** a análise independente de 26/11 (outra IA, num clone local, commit `16438c9`) trouxe 5 achados com
  critério de correção. Conferi cada um no código e no dado antes de aplicar (L41, L71), e os 5 procedem.
  | # | Achado | Correção |
  |---|---|---|
  | 1 | a fato apagava (`DELETE`) e regravava (`INSERT`) o intervalo em duas transações; a carga das 05:00 regravava todo dia uma foto que já existia | `INSERT INTO ... REPLACE WHERE`, uma transação só (L102) |
  | 2 | o gerador de eventos contava 8 parcelas para trás a partir da data final; um lote de mais de ~7 meses perdia as primeiras | janela de candidatas do início menos 90 dias (`DIAS_MAX_EVENTO`) até o fim (L103) |
  | 3 | o cartão "30 dias antes" do AI/BI usava `lag(…, 30)`, que conta fotos; o DAX usa a data de calendário | junção pela data menos 30 dias; sem foto na data, a comparação fica vazia (L104) |
  | 4 | a tarefa `ligar_dqx_studio` exigia o app, e a carga terminava com erro na trilha A e no roteiro de reconstrução | variável `trilha_dqx` (padrão A); na trilha A a tarefa só registra (L105) |
  | 5 | a documentação prometia agenda pausada, mas o bundle nascia ligado desde 24/11 | bundles da carga, da sonda e da sustentação nascem `PAUSED`; a agenda ligada e a trilha B deste workspace ficam no bloco `variables` do target `dev`; `validar_docs.py` reprova padrão ligado (L106) |
  - A lição de método é a L107: os 5 defeitos estavam em caminhos que os testes do projeto não exercitavam.
- **Por quê:** pedido do dono ("corrija os 5"). Os achados 1 e 3 juntos podiam tirar a foto de um dia e distorcer por
  30 dias a comparação do painel. Os achados 2, 4 e 5 quebravam a reconstrução e a aplicação em outro workspace.
- **Onde:**
  - `carga_diaria/gerar_carga.py` e os notebooks gerados 10, 30 e 40;
  - `carga_diaria/databricks.yml` e `resources/carga_diaria.job.yml`; `conformidade/databricks.yml`;
    `sustentacao/databricks.yml`;
  - `paineis_financeiros/gerar_paineis.py` e os 2 `.lvdash.json`;
  - ensaios novos em `carga_diaria/ensaios/` (`fato_atomica.py`, `janela_parcelas.py`);
  - `docs/validar_docs.py` (checagem nova de agenda);
  - no workspace: o job `pos_venda_carga_diaria` e os 2 painéis financeiros, implantados e republicados.
- **Conferência:**
  - **achado 1:** `python3 carga_diaria/ensaios/fato_atomica.py` → "ensaio ok". Numa tabela temporária, apagada no fim:
    - com `DELETE` + `INSERT` e uma falha simulada, as fotos 2 e 3 somem;
    - com `REPLACE WHERE`, as fotos antigas continuam;
    - sem falha, só o intervalo é trocado;
    - linha fora do intervalo não grava nada.
  - **gold antes da mudança:** 236 dias de 19/05/2026 a 09/01/2027, sem lacuna; as fotos de 25 a 28/11 têm `_carga_ts`
    da manhã do próprio dia.
  - **achado 2:** `python3 carga_diaria/ensaios/janela_parcelas.py` → "ensaio ok", com o SQL do notebook e sem gravar:
    - o lote de 19/05/2026 a 21/02/2027 dá exatamente a soma de 5 lotes de até 61 dias (780.189 NOVA, 813.576
      ATUALIZACAO, 469.142 BAIXA);
    - a janela antiga perdia 82.268 NOVA, 89.520 ATUALIZACAO e 53.657 BAIXA;
    - a carga de um dia é idêntica à de antes em 5 datas.
  - **achado 3:** a consulta nova e a antiga dão as mesmas 236 linhas na série completa. Com a foto de 10/12 tirada só na
    consulta, em 25/12 a antiga compara com 24/11 e a nova com 25/11; em 09/01 a antiga mostra 09/12 e a nova fica vazia.
    Os 2 painéis publicados em 28/11 têm `INTERVAL 30 DAYS` e não têm `lag(saldo, 30)`.
  - **achados 4 e 5:** o `bundle validate` dos 3 bundles resolve os mesmos valores de antes neste workspace (carga,
    sonda e alerta `UNPAUSED`; trilha B). Com `--var="carga_schedule_status=PAUSED" --var="trilha_dqx=A"` resolve
    `PAUSED` e `A`. O job implantado continua `UNPAUSED` às 05:00, com `trilha_dqx = B`.
  - `docs/validar_docs.py` → "documentação ok", com a checagem "toda agenda nasce pausada" (5 variáveis, 5
    `pause_status` por variável). Com o `databricks.yml` antigo da carga, a checagem reprova.
  - **job inteiro com o código novo:** a pedido do dono, rodei de novo a carga de 28/11 às 15:15, por cima da carga das
    05:00, que tinha usado o código antigo. As 7 tarefas terminaram em SUCCESS, em cerca de 17 min.
    - **fato:** a carga das 05:00 fez `DELETE` de 225.456 linhas (versão 38) e só regravou 6 s depois (versão 40), com um
      `OPTIMIZE` no meio. A carga nova fez uma única versão (43): `WRITE` com o predicado do dia, em modo `Overwrite`.
    - **conteúdo:** ficou idêntico, comparando as versões 42 e 44 da fato.
      - A tabela toda, sem `_carga_ts`, tem as mesmas 34.026.469 linhas e a mesma soma de hash.
      - Os outros 235 dias são iguais mesmo com `_carga_ts`.
      - Só o `_carga_ts` de 28/11 mudou.
    - **bronze:** a guarda de dias já carregados manteve os mesmos 8.748 eventos de 28/11, com o mesmo hash.
    - **trilha B:** a tarefa do Studio ligou o app (`STOPPED` → `ACTIVE`).
  - **Não conferido:** a trilha A num job real (só pelo código e pelo `validate`).
- **Docs atualizadas:**
  - lições L102 a L107; framework P02 e P38;
  - playbook, no roteiro de reconstrução (passos 3, 5, 17 e 20);
  - spec (R7, T3.6 em TAREFAS, passo a passo T3.3, T3.4, T4B e T8.3);
  - READMEs da carga e da sustentação, manual de sustentação, AGENTS.md, Situação e inventário.

## 26/11/2026

### Spec versão 2 e passo a passo de implementação
- **O que mudou:**
  - **`specs/aplicar-base-bruta/PASSO_A_PASSO.md` (novo).** Traz os comandos de cada tarefa em ordem (E0 a E8 e o
    fechamento), com o que esperar de cada um e os pontos que pedem aprovação. Os comandos foram tirados das linhas de
    uso de cada script, sem nada inventado.
  - **SPEC versão 2:**
    - critérios de aceite novos em E5 (modelo ER de cada base, Wiki em todo ativo), E6 (marca e dimensões do BI com
      chave única) e E7 (teste diário das chaves e `validar_docs.py`);
    - riscos L97, L99, L100 e L101 na tabela de riscos;
    - o passo a passo citado em "Como começar".
  - **TAREFAS:** 5 tarefas novas (T3.7 chaves com RELY, T5.5 modelo ER, T5.6 Wiki em todo ativo, T6.0 marca, T7.5
    teste diário das chaves), e a T7.4 passa a exigir `validar_docs.py`. Agora são 47 tarefas.
  - **Ligações:** o guia 06 ganhou o passo a passo, o modelo ER e as Wikis (etapa 5), a marca (etapa 6) e as chaves
    diárias (etapa 7). O prompt do Copilot manda usar o passo a passo e não inventar comando. O AGENTS.md aponta o
    passo a passo.
- **Por quê:** pedido do dono. O spec não guiava o Copilot pelas peças desta semana, e os comandos estavam espalhados
  pelo guia, pelo playbook e pelos READMEs.
- **Onde:** `specs/aplicar-base-bruta/` (SPEC.md, PASSO_A_PASSO.md, modelos/TAREFAS.md),
  `docs/06_GUIA_BASE_BRUTA.md`, `.github/prompts/aplicar-base-bruta.prompt.md`, AGENTS.md e a trilha (fase 30).
- **Conferência:**
  - os comandos do passo a passo conferem com as linhas de uso de `genie.py`, `gerar_finops.py`,
    `gerar_sustentacao.py`, `registro_studio.py`, `aplicar_descricoes.py`, `aplicar_sql.py`, `gerar_painel.py`,
    `gerar_catalogo.py`, `modelo_dados.py` e `aplicar_rely.py`, e com os READMEs dos bundles;
  - `docs/validar_docs.py` deu "documentação ok" (os links do passo a passo e do SPEC resolvem);
  - as TAREFAS contam 47 tarefas, contra 42 antes.

### Unicidade das chaves testada todo dia (P42, L100)
- **O que mudou:**
  - `governanca/modelo_dados.py aplicar` publica as chaves do modelo de dados em `pos_venda.conformidade.chaves_declaradas`.
  - A tarefa nova `chaves` (`conformidade/src/chaves_diarias.py`) entra no job `pos_venda_conformidade_sonda`, depois da
    sonda. Ela testa cada chave nos dados e grava `pos_venda.conformidade.chaves_unicas`.
  - A tarefa **falha** quando uma PK do Unity Catalog repete (RELY falso); chave lógica repetida fica como aviso.
  - O timeout do job foi de 20 para 40 min.
- **Por quê:** pedido do dono, depois da validação. A PK falsa da ponte (L100) passou 3 dias sem ser vista porque o
  teste só rodava à mão.
- **Onde:** `governanca/modelo_dados.py`, `conformidade/src/chaves_diarias.py`, `conformidade/databricks.yml`,
  `conformidade/README.md`, docs 01, 02, 03 (L100), 04 (P42), 07 e AGENTS.md.
- **Conferência:**
  - `modelo_dados.py aplicar`: 125 chaves publicadas (115 testadas por dia).
  - `bundle deploy` da conformidade, com 1 recurso alterado (o job agora tem 2 tarefas).
  - `bundle run sonda_conformidade`: SUCCESS em 11,1 min (sonda 6,9 e chaves 4,3).
    - `chaves_unicas`: 115 de 115 chaves únicas (15 PKs do UC, 74 lógicas e 26 espelhos do legado) e 0 erro, com a
      fato de 34.026.469 linhas.
  - Com as 2 tabelas novas no modelo:
    - `modelo_dados.py gerar` deu 157 entidades, 108 relacionamentos e 127 chaves;
    - `aplicar` publicou 127 chaves (117 testadas por dia);
    - `aplicar_semantica.py` publicou 157 de 157 Wikis.
  - `docs/validar_docs.py`: documentação ok.

### Validação do projeto: modelo de dados (P42), Wikis, apps e documentação
- **O que mudou:**
  - **Modelo de dados (P42).**
    - `governanca/modelo_dados.py` gera `docs/modelo_dados/` (um documento e um diagrama ER por base, mais o mapa de
      linhagem entre as bases) e `governanca/modelo_dados.json`.
    - As fontes são as colunas, as PK e FK e a linhagem do Unity Catalog, as chaves e os relacionamentos lógicos
      declarados no gerador e os relacionamentos de negócio da ontologia.
  - **Wikis para todo ativo.** `aplicar_semantica.py` publica a Wiki escrita à mão onde existe e gera as outras pelo
    modelo do schema (`WIKI_BASE` em `ontologia.py`). Toda Wiki ganha as seções "Chave e relacionamentos" e "Linhagem".
  - **App de prontidão.** Estava parado e sem implantação ativa. Foi religado e reavaliado (histórico id 5), e o
    `RESULTADO.md` foi atualizado.
  - **`docs/validar_docs.py`** (novo, no CI) confere:
    - as contagens de práticas, lições e fases;
    - as referências `P##` e `L##`, o mapa de gatilhos, os links e a conferência do CHANGELOG.
    Os problemas que ele achou foram corrigidos:
    - contagens velhas no README, no AGENTS.md, no doc 05 e na prova da P29;
    - 5 práticas fora do mapa de gatilhos.
  - **Playbook.** M5 ganhou o catálogo de regras e a triagem (P41), M6 o modelo ER e as Wikis (P42) e M8 a marca.
  - **Doc 05.** Ganhou a skill `dataviz` e a fase 29 na skill do Unity Catalog.
  - **Defeito 1 (L100).** A PK com RELY de `gold.bridge_apolice_cobertura` estava falsa: o produto de teste
    `VIDA_QA_COB_DUPLICADA` põe a mesma cobertura como principal e adicional, e havia 29 linhas repetidas.
    - A PK passou a ser `(apolice_sk, cobertura_sk, papel_cobertura)`, em `gerar_carga.py` (notebook regerado e bundle
      implantado) e em `aplicar_rely.py`.
    - O `aplicar_rely.py aplicar` agora refaz a PK quando as colunas mudam.
  - **Defeito 2 (L101).** A dimensão `bi.produto` do Power BI repetia produtos (21 linhas para 10 nomes, um deles nulo).
    Passou a agrupar por produto, com o membro "Produto não identificado" das metric views.
  - **Apresentações.** O framework ganhou o slide P42. As contagens agora são 42 práticas, 31 fases e 101 lições, e a
    prontidão está em 94,7 nas 2 apresentações.
- **Por quê:** pedido do dono. Ele queria validar o projeto inteiro, e toda base precisa de modelo de entidade e
  relacionamento, de Wiki e de tudo o que for necessário.
- **Onde:** `governanca/modelo_dados.py`, `docs/modelo_dados/`, `governanca/aplicar_semantica.py`,
  `governanca/ontologia.py`, `docs/validar_docs.py`, `.github/workflows/ci.yml`,
  `governanca/ontologia_readiness/`, docs 01 (fase 30), 02, 03 (L98 a L101), 04 (P42 e mapa), 05, AGENTS.md, README.md e
  `docs/README.md`.
- **Conferência:**
  - **`modelo_dados.py conferir`:**
    - 155 entidades em 13 bases e 107 relacionamentos; o modelo gravado bate com o Unity Catalog;
    - as 15 FKs do UC estão no modelo;
    - toda tabela do fluxo tem chave;
    - toda tabela do fluxo tem linhagem de entrada, ou o script que a gera (7 dimensões e 3 tabelas da ontologia);
    - unicidade das chaves lógicas: as 115 chaves testadas (15 PKs do Unity Catalog e 100 lógicas) são únicas, depois de corrigir a PK da ponte (L100), a dimensão `bi.produto` (L101) e o grão de 3 chaves lógicas; as 10 tabelas de eventos e janelas que repetem por desenho (duplicata da origem é aviso) estão marcadas como não únicas..
  - **`aplicar_semantica.py`:** "Wikis publicadas: 155/155". Lidas de volta pela API, a Wiki de
    `sustentacao.execucoes_tarefa` (gerada) e a de `gold.dim_cliente` (escrita à mão) trazem a chave, os
    relacionamentos e a linhagem.
  - **Prontidão:** `avaliar.py rodar pos_venda_5` deu 94,7 (Optimized). `comparar 4 5` mostra que só os metadados
    mudaram (94,5 → 95,1).
  - **DQX Studio:** 24 de 24 avaliações SUCCESS em 25 e 26/11. Está parado agora, e a carga das 05:00 o religa.
  - **`docs/validar_docs.py`:** 11 de 11 checagens (42 práticas, 101 lições, 31 fases).
  - **Defeito 1:**
    - `aplicar_rely.py verificar` deu 13 de 14 antes (ponte com 425.857 linhas e 425.828 distintas) e 14 de 14 depois;
    - `aplicar` registrou "PK refeita: [apolice_sk, cobertura_sk] -> [apolice_sk, cobertura_sk, papel_cobertura]" e
      "RELY aplicado";
    - `conferir` deu "PK com RELY: 14/14 · FK na fato: 15/15 · FK com RELY: 0".
  - **Defeito 2:**
    - `bi.produto` ficou com 10 linhas, 10 produtos distintos e 0 nulo;
    - `gerar_powerbi.py` deu conferência ok, com 102 arquivos validados nos esquemas oficiais;
    - `gerar_powerbi.py referencia` deu PARIDADE 100%.
  - **Apresentações:** o slide novo e os que mudaram renderizam sem estouro.

### Cores numa fonte única (`docs/marca/marca.json`)
- **O que mudou:**
  - **Fonte única.** As cores do projeto ficaram num lugar só, `docs/marca/marca.json`, lido por `docs/marca/marca.py`.
    O arquivo tem:
    - 8 séries em ordem fixa, no claro e no escuro;
    - 4 cores de estado;
    - a rampa azul de magnitude;
    - o fundo, os cartões, o texto e a seleção dos painéis;
    - os 14 tokens das apresentações e a tipografia.
  - **Geradores.** Os 4 (`gerar_paineis.py`, `gerar_painel.py`, `gerar_powerbi.py`, `gerar_sustentacao.py`) perderam
    a sua `PALETA` e passaram a importar `marca.py`.
  - **Apresentações.** As 2 têm o `:root` do `deck.css` gerado da fonte. A do framework usava outra variação de
    azul-marinho e terracota e foi alinhada.
  - **Status.** Continua "não é a marca da empresa" (`eh_marca_da_empresa: false`), e o README da pasta diz como
    trocar quando a marca chegar.
- **Por quê:** pedido do dono, para que a marca, quando chegar, entre num lugar só. A troca da paleta de séries veio da
  validação (L97): a anterior reprovou para daltônicos.
- **Onde:** `docs/marca/` (marca.json, marca.py, README), os 4 geradores, os 4 `.lvdash.json` e os 2
  `pos_venda_tema.json` gerados, AGENTS.md ("Fonte × gerado" e a regra da marca), lição L97, a fase 29 da trilha e as
  2 apresentações.
- **Conferência:**
  - **Validador** `validate_palette.js` da skill `dataviz`:
    - paleta antiga dos painéis e do Power BI: reprovou (ΔE 1,2 entre roxo e azul vizinhos);
    - paleta antiga da sustentação: reprovou;
    - paleta nova: passa em tudo no fundo `#FFFFFF` (com aviso de contraste em 3 cores, coberto por legenda e
      rótulo) e no `#11171C`.
  - **Geradores:** os 4 rodaram com a conferência ok (diretoria 47 widgets, analista 38, qualidade 28, sustentação 17;
    Power BI com 102 arquivos validados nos esquemas oficiais).
  - **Comparação antes × depois:** nos 4 painéis e no tema do Power BI, ignorando as listas de cor, deu 0 diferença
    de estrutura. Só as cores mudaram.
  - **Busca:** nenhum código de cor nos geradores. A única cor fora da fonte é o ícone do domínio no Discover.
  - **Deploy:** `bundle deploy` de `paineis_financeiros`, `dqx_studio/painel` e `sustentacao`.
    - `lakeview get` mostra os 4 painéis com `visualizationColors` = a fonte única e fundo `#F7F8FA`.
    - Os 4 foram republicados às 13:08–13:09.
  - **Apresentações:** os tokens do `deck.css` são iguais à fonte nas 2, sem cor fora dela. A capa e os slides
    `regras` e `dqx_semanas` renderizaram sem estouro. Framework na versão 31 e diretor na 24.
  - **O que não deu para ver:** os painéis no navegador, porque o painel embutido pediu login no Databricks. O Power
    BI precisa ser aberto no Desktop (Windows).

### Marca antes de qualquer coisa visual
- **O que mudou:** foi criada a regra de procurar a marca da empresa (paleta, regras de uso e logo) antes de criar ou
  mudar painel, tema do Power BI, apresentação, gráfico ou logo. Ela está em AGENTS.md e
  `.github/copilot-instructions.md`, e a pasta `docs/marca/` diz o que pedir e onde pôr.
- **Por quê:** pedido do dono, para respeitar a forma como a empresa demonstra relatórios e a logo.
- **Onde:** `docs/marca/README.md`, AGENTS.md (Como trabalhar), `.github/copilot-instructions.md` e `docs/README.md`.
- **Conferência:**
  - **Repositório:** a busca por marca, brand, logo, paleta, imagens e temas não achou marca da empresa.
  - **Conta do Claude:** a listagem de sistemas de design veio vazia. As 2 apresentações declaram
    `designSystems: []`.
  - **Paletas em uso (são do projeto, não da empresa):** 4 paletas em 5 lugares.
    - `PALETA` em `gerar_paineis.py`, `gerar_painel.py` e `gerar_powerbi.py`, a mesma nos três;
    - outra em `gerar_sustentacao.py`;
    - o `deck.css` das apresentações.
  - **Links:** resolvem.

### Regras com vigência, questionário do negócio e triagem (P41)
- **O que mudou:**
  - **Catálogo** (`regras/catalogo/catalogo_regras.yml`).
    - As 14 regras de qualidade (11 da barreira e 3 avisos) têm versão e vigência pela data do dado, com dono, limite
      de taxa aceita, motivo, origem e aprovação. Todas estão na versão 1, "desde sempre".
    - O YAML do DQX como código passou a ser **gerado** do catálogo. Cada versão vira uma checagem com `filter` pela
      data e a versão no `user_metadata`.
  - **DQX como código.** O notebook ganhou o modo `ensaio`, que não grava nada e devolve as contagens por regra e
    versão, e a coluna `versao` em `dq_metricas_regras`, gravada com `mergeSchema`.
  - **`pos_venda.regras`:**
    - as tabelas `catalogo_regras` e `triagem_regras`, esta com `CHECK` nas 4 classificações;
    - a função `versao_vigente(regra, dia)`;
    - as visões `v_falhas_regras`, `v_triagem_pendente`, `v_mudancas_regras` e `v_retroalimentacao`.
  - **Questionário do negócio** (`regras/questionario/QUESTIONARIO_NEGOCIO.md`).
    - Tem 5 blocos, e cada pergunta aponta o campo do catálogo que preenche.
    - Inclui o rito (semanal, mensal e trimestral) e 7 perguntas em aberto para o dono, tiradas do dado real.
  - **Ensaio fictício** (`regras/catalogo/ensaio/`): `QUINZENAL` aceita a partir de 05/01/2027.
  - **Garantias.** O gerador tem 17 testes sem rede e 11 checagens no `conferir`, e há 8 cenários BDD do catálogo
    fora do portão da carga. O CI roda `testar` e `validar` em todo push e, com segredos, o BDD do catálogo.
  - **Tags.** `atualizacao=sob_demanda` nas tabelas de catálogo da ontologia e nas tabelas do catálogo de regras
    (L96); `subject_area=qualidade` no schema `regras`.
  - **Documentação:** framework P41, lições L95 e L96, fase 29 da trilha, guia 06, spec (E2, T2.3, T4.8 e T4.9),
    AGENTS.md (decisão e "fonte × gerado"), README do DQX como código e das regras, e doc 05 (plano de ação com
    ciclo).
- **Por quê:** pedido do dono. Ele queria questionários para o negócio criar regras de avaliação de qualidade, métricas
  e observabilidade, e uma retroalimentação que verifique sempre o que dá errado, lembrando que uma regra pode valer só
  por um período.
- **Onde:** `regras/catalogo/`, `regras/questionario/`, `dqx_codigo/aplicar_dqx.py`, `dqx_codigo/checks_pendencias.yml`
  (gerado), `dqx_codigo/ensaio/`, `governanca/ontologia.py`, `governanca/aplicar_semantica.py`,
  `conformidade/gerar_conformidade.py` (texto da tag `atualizacao`), `.github/workflows/ci.yml` e os objetos de
  `pos_venda.regras`.
- **Conferência:**
  - **Gerador sem rede.** `gerar_catalogo.py testar`: 17 de 17. `validar`: catálogo válido, YAML em dia, ensaio válido.
    O YAML de produção tem as mesmas 14 checagens de antes, só com o `user_metadata` a mais.
  - **`gerar_catalogo.py aplicar`:** 10 comandos SUCCEEDED.
  - **`conferir`:** 11 de 11.
    - A tabela é igual ao YAML (14 versões).
    - Há uma versão por regra em cada um dos 236 dias.
    - Os motivos da quarentena estão todos no catálogo.
    - As falhas da barreira na visão são as linhas da quarentena (6.712).
    - As linhas do DQX são válidos mais quarentena (49.972).
    - `versao_vigente` responde.
    - As 5 visões e a tabela respondem.
  - **BDD do catálogo:** `behave catalogo/features` deu 8 de 8 cenários (17 passos). A triagem de teste com
    classificação inválida foi recusada pelo `CHECK`, e `triagem_regras` continua com 0 linhas.
  - **Ensaio no DQX:** `bundle run dqx_codigo` com `modo=ensaio`, na janela de 27/12/2026 a 09/01/2027 (101.636
    eventos). `gerar_catalogo.py ensaio 59410578624066` deu DQX = SQL nas 15 checagens.
    - Os eventos com erro foram 3.388, igual à quarentena da barreira na janela.
    - A periodicidade v1 reprovou 105 (`QUINZENAL` 52 + `BIMESTRAL` 53, até 04/01) e a v2 reprovou 68 (só
      `BIMESTRAL`, de 05/01); as 84 `QUINZENAL` de 05/01 em diante passaram.
  - **Tags:** `auditar_metadados.py` e depois `aplicar_semantica.py --so-tags`, com 30 tags criadas. Os 6 objetos de
    `regras` ficaram com `subject_area=qualidade`; as 3 tabelas da ontologia e as 2 do catálogo ficaram com
    `atualizacao=sob_demanda`.
  - **Triagem:** `v_triagem_pendente` mostra 69 semanas × regra acima do limite (semanas de 30/11/2026 a 04/01/2027 no
    dado), em 11 regras da barreira e 12 do DQX. Ainda não há triagem registrada.
  - **Repositório:** varredura sem achado, 0 link quebrado, `compileall` ok e todos os YAML legíveis.
- **Docs atualizadas:** framework (P41) · lições (L95, L96) · trilha (fase 29) · guia 06 · spec · AGENTS.md · doc 05
  · `docs/README.md` · READMEs de `dqx_codigo/`, `regras/` e `regras/catalogo/` · as duas apresentações · o doc do
  framework

### Rodada de conformidade e primeiros dias da operação ligada
- **O que mudou:**
  - **Tags de custo.** Os 4 jobs do pós-venda ganharam as tags `project=pos_venda` e `team=squad-pos-venda` (PLT01,
    P31).
  - **Certificação.** As 3 tabelas `dq_*` da gold foram certificadas depois da conferência (EST02).
  - **Sonda diária.** O job `pos_venda_conformidade_sonda` (bundle novo em `conformidade/`, notebook
    `src/sonda_diaria.py`, timeout de 20 min) faz o `registrar` às 06:45 com `spark.sql`.
  - **`registrar` local.** Agora aborta sem gravar quando uma chamada falha por rede ou token (L94). A foto falsa das
    09:50 (170 linhas, com 11 views boas dadas como quebradas) foi apagada de `sonda_views`.
  - **CI.** Passa a validar 7 bundles.
- **Por quê:** pedido do dono, depois da pergunta "qual o próximo passo?".
- **Onde:** `carga_diaria/resources/*.job.yml`, `medalhao/resources/*.job.yml`, `governanca/ontologia.py`
  (`CERTIFICADAS`), `conformidade/databricks.yml`, `conformidade/src/sonda_diaria.py`,
  `conformidade/gerar_conformidade.py`, `.github/workflows/ci.yml`, AGENTS.md, `docs/07_SUSTENTACAO.md`,
  `docs/04_FRAMEWORK.md` (P37), lição L94 e a fase 28 da trilha.
- **Conferência:**
  - **Primeiros dias da operação.**
    - Carga: 25/11 em 14,9 min e 26/11 em 16,7 min, as duas SUCCESS e dentro do SLA (terminaram às 05:15 e às 05:17).
    - Studio: 24 de 24 execuções SUCCESS.
    - Alerta de sustentação: OK. O Lakebase está ACTIVE e o app, RUNNING.
  - **Jobs.** `databricks jobs list` mostra os 5 jobs do pós-venda com `project` e `team`. O que falta em PLT01 é o
    job do DQX Studio, que é gerido pelo app.
  - **Certificação.** Antes de certificar, conferimos as tabelas `dq_*`:
    - recebidos = bronze (1.718.895);
    - aptos = silver (1.712.183);
    - barrados = quarentena = soma por motivo (6.712);
    - linhas e órfãs da fato na janela = fato (12.280.092 e 8.479).
  - **Job da sonda.** A primeira execução deu SUCCESS em 7,6 min: 170 views, 148 respondem e 22 quebradas (as mesmas,
    fora do domínio). O histórico do dia tem 28 regras.
  - **`conferir` da conformidade, depois das mudanças:** as 9 checagens passaram.
    - São 10.209 verificações em 268 ativos: **16 regras atendem**, 10 estão em atenção e 2 críticas, ambas fora do
      domínio (antes eram 15, 11 e 2).
    - EST02 e USO01 passaram a atender; OTM01 está em 95,2%.
    - PLT01 tem 1 falha, o job do DQX Studio.
    - Os ativos sob demanda saíram da OTM01 (L96), e a descrição curta da coluna `tipo` nas 3 visões de regras foi
      completada (DOC04).

## 24/11/2026

### Operação ligada: agendas, timeouts, área de negócio, CI e ensaio do spec
- **O que mudou:**
  - **Timeouts (PLT03, P40):**
    - carga diária com 33 min, o valor sugerido pela sustentação (2 × p95);
    - setup e medalhão SQL com 30 min, e medalhão Lakeflow com 60 min, porque têm pouco histórico.
  - **Área de negócio (TAG01):** os 17 ativos sem `subject_area` (`bi.*`, `dq.v_painel_*` e metadados da ontologia)
    ganharam a tag. A regra fica em `SUB_SEM_WIKI` (`governanca/ontologia.py`), aplicada por `aplicar_semantica.py`.
  - **Agendas ligadas, a pedido do dono:**
    - carga às 05:00, Studio às 06:30 (12 tabelas) e alerta de sustentação às 06:20;
    - o padrão da carga e do alerta nos bundles passou a ser `UNPAUSED`;
    - o medalhão da primeira versão continua pausado;
    - para ligar o Studio, o endpoint do Lakebase foi reabilitado e o app reiniciado (L19).
  - **CI:** `.github/workflows/ci.yml` roda a varredura (L70), a compilação, os YAML e os links. Com os segredos
    `DATABRICKS_HOST` e `DATABRICKS_TOKEN`, valida os 6 bundles e roda os 36 cenários BDD. O deploy é manual
    (`workflow_dispatch`, ambiente `dev`).
  - **Ensaio do spec:** as etapas 0 a 2, só com leitura, sobre a bronze tratada como base nova
    (`specs/ensaio_pos_venda_bronze/`). O spec ganhou a consulta do dono, as consultas do perfil na ficha, as variantes
    no de-para e a sugestão de aviso de chave repetida. Lição L93.
  - **AGENTS.md:** a decisão "agendas pausadas" virou "agendas ligadas desde 24/11", com o comando de CI.
- **Por quê:** pedido do usuário: executar os próximos passos do time (timeouts e área de negócio, ligar agenda e
  alerta, CI/CD dos bundles, ensaio do spec).
- **Onde:** `carga_diaria/databricks.yml` e `resources/*.job.yml`, `medalhao/resources/*.job.yml`,
  `sustentacao/databricks.yml`, `governanca/ontologia.py`, `governanca/aplicar_semantica.py`,
  `.github/workflows/ci.yml`, `specs/ensaio_pos_venda_bronze/`, os modelos do spec, `docs/06`, `docs/07`, `docs/01`,
  `docs/03`, `docs/04`, `docs/README.md`, AGENTS.md e os gerados da conformidade.
- **Conferência:**
  - **Jobs:** `databricks jobs list` mostra `pos_venda_carga_diaria` com timeout de 1.980 s e agenda `UNPAUSED`; o
    setup e o medalhão SQL com 1.800 s; o medalhão Lakeflow com 3.600 s; os medalhões continuam `PAUSED`.
  - **Studio:** `registro_studio.py ligar` deu "12 tabelas agendadas", com `pausado=False`. O app está RUNNING depois
    de reabilitar o Lakebase.
  - **Conformidade:** `aplicar`, `registrar` e `conferir` ok, com 10.013 verificações. Antes eram 13, 12 e 3; agora:
    - 15 regras atendem, 11 em atenção e 2 críticas;
    - TAG01 em 100%;
    - PLT03 com 6 falhas, todas do bundle de observabilidade.
  - **CI:** a varredura, `compileall`, os YAML e os links rodaram localmente sem achado. Os bundles da carga e da
    sustentação passam em `bundle validate`.
  - **Ensaio:** 10 tarefas de E0 a E2 marcadas com resultado (1.718.895 linhas, 236 dias, 10.277 chaves repetidas).
- **Docs atualizadas:** framework (provas de P02 e P03) · lições (L93) · trilha (fase 28) · guia 06 · spec (modelos)
  · manual de sustentação · `docs/README.md` · AGENTS.md

### Manual de sustentação (docs/07) e etapa E8 do spec
- **O que mudou:**
  - **Manual novo:** [`07_SUSTENTACAO.md`](07_SUSTENTACAO.md) tem 12 partes:
    - o catálogo do que roda, com a cadeia carga 05:00 → Studio 06:30 → painéis e Genie;
    - SLAs e metas, onde olhar e a rotina diária, semanal e mensal;
    - 12 runbooks (sintoma → onde ver → diagnóstico → ação → como confirmar);
    - reprocessamento, mudança e deploy com rollback, e o RACI;
    - capacidade e custo, indicadores e o modelo de incidente sem culpa;
    - o que muda em produção.

    As metas da base curta estão marcadas como provisórias.
  - **Ligações:** a P40 e o M13 apontam para o manual.
  - **Spec:** ganhou a etapa E8 (sustentação, antes de ligar as agendas), com o critério de aceite e as tarefas T8.1 a
    T8.4. São 41 tarefas no total.
  - **Guia 06:** ganhou a etapa 8.
  - **Prompt do Copilot:** passou a ir até a E8.
  - **Onde está cada resposta:** o AGENTS.md ganhou "Algo falhou ou está lento → docs/07_SUSTENTACAO.md".
  - **READMEs:** o `docs/README.md` e o README citam o manual.
- **Por quê:** pedido do usuário. As visões de sustentação dizem o que aconteceu; o manual diz o que fazer, quem faz e
  como confirmar.
- **Onde:** `docs/07_SUSTENTACAO.md`, `docs/04_FRAMEWORK.md`, `docs/02_PLAYBOOK.md`, `docs/06_GUIA_BASE_BRUTA.md`,
  `specs/aplicar-base-bruta/SPEC.md`, `specs/aplicar-base-bruta/modelos/TAREFAS.md`,
  `.github/prompts/aplicar-base-bruta.prompt.md`, `AGENTS.md`, `docs/README.md`, `README.md`.
- **Conferência:**
  - os links relativos e as âncoras dos documentos alterados resolvem (script de conferência, 12 arquivos);
  - o modelo tem 41 tarefas;
  - os números do manual vêm das tabelas de sistema e das visões de 24/11. Os da linha de base estão marcados como
    provisórios.
- **Docs atualizadas:** framework (P40, P39) · playbook (M13) · guia 06 (etapa 8) · spec (E8) · `docs/README.md` ·
  README · AGENTS.md

### Sustentação: tempo de execução dos jobs e do pipeline diários (P40)
- **O que mudou:**
  - **Gerador novo:** `sustentacao/gerar_sustentacao.py` gera o schema `pos_venda.sustentacao`, com 14 visões:
    - execuções por job, tarefa e update do pipeline (`system.lakeflow.*_timeline`);
    - volume por dia e por execução (bronze e fato);
    - linha de base: mediana e p95 das últimas 20 execuções com sucesso, com mínimo de 5;
    - desvios: acima do p95 ou de 1,5 vez a mediana, com o excesso e a causa provável;
    - SLA com meta às 06:15, a última execução de cada job, a matriz de resiliência por tarefa e o que o alerta avisa.
  - **Bundle `sustentacao/`:** o painel AI/BI "pos_venda · Sustentação", com a página "Sustentação", e o alerta SQL
    diário das 06:20, pausado, com 1 disparo por dia (PLT06).
  - **Conformidade:** o schema `sustentacao` entrou em `CAMADAS` como "apoio".
  - **Reaproveitado, sem duplicar:** a atribuição de jobs e pipelines (`finops.config_atribuicao`), o custo
    (`finops.uso_jobs_diario`), o frescor (USO01) e o timeout (PLT03).
- **Por quê:** pedido do usuário. Para a sustentação em produção faltavam a visão por tarefa e por pipeline, a linha
  de base, os desvios, o SLA, o volume, o alerta e o painel.
- **Onde:** `sustentacao/` (gerador, SQL, painel, bundle e README), `conformidade/gerar_conformidade.py` e
  `conformidade.sql`, `conformidade/README.md`, `docs/` (trilha, playbook, lições, framework e README),
  `README.md`, `AGENTS.md`.
- **Conferência:**
  - **`testar`:** antes de criar, rodou sem criar nada as 14 visões e os 10 conjuntos do painel.
  - **`aplicar`:** criou as 14 visões. Rodado de novo depois do piso do alerta, recriou só as 2 que mudaram.
  - **`conferir`:** passou nas 13 checagens:
    - 186 execuções de job, 249 de tarefa e 13 updates, iguais às tabelas de sistema;
    - bronze de 1.718.895 eventos e fato de 34.026.469 linhas, iguais por dia, por execução e nas tabelas;
    - as 7 medianas por tarefa iguais ao cálculo direto;
    - 7 de 7 tarefas na matriz;
    - 0 colunas sem descrição;
    - os 10 conjuntos do painel respondem com o catálogo e o schema do bundle.
  - **Linha de base:** carga com mediana de 14,53 min e p95 de 16,05 min; folga projetada de 59,0 min até 06:15;
    timeout sugerido de 33 min (provisórios, 12 execuções manuais).
  - **Desvios:** 50, dos quais 40 do task runner do DQX Studio e 10 da carga.
  - **Alerta:** na primeira conferência, avisaria 3 vezes por ruído, com segundos acima de um p95 de base curta. Com o
    piso de 60 s e sem desvio explicado por volume (L92), avisa 0 agora e 2 em 30 dias:
    - o job inteiro 67 s acima do limite, com o mesmo volume;
    - a fato em 22/11, 166 s acima, por espera de computação.
  - **Deploy:** `databricks bundle deploy` criou o painel e o alerta (2 criados, 0 apagados). O painel está publicado e
    o alerta está `PAUSED`, às 06:20, America/Sao_Paulo, 1 disparo por dia. O painel não foi aberto no navegador: o
    workspace pediu login. Os conjuntos foram conferidos pela API.
  - **Conformidade:**
    - `alertas` leu 6 alertas e `aplicar` recriou `config_camadas` e `recursos`;
    - as pendências por regra ficaram iguais antes e depois (nenhuma nova);
    - `sustentacao` entrou como "apoio", e as 14 visões só aparecem em EST04 (dono pessoa, como todo ativo do Free
      Edition);
    - `conferir` passou nas 9 checagens, com 9.966 verificações e 370 pendências.
- **Docs atualizadas:** trilha (fase 27) · playbook (módulo M13, 2 linhas na matriz, passo 20 do roteiro) · lições
  (L89 a L92) · framework (P40) · `docs/README.md` · README · AGENTS.md · README da conformidade

### Pendências executadas: DQX como código, correções L86 e L87, Genie 29/29 e Power BI 21/21
- **O que mudou:**
  - **DQX como código (trilha A):** rodou no workspace. O job passou a se chamar `pos_venda_dqx_codigo`, com tags
    `project` e `team` e timeout de 1 hora.
    - O notebook passou a aplicar, a cada execução, as descrições da tabela de entrada e a tag `dado_pessoal` das
      colunas, além das tags de domínio e LGPD da tabela.
    - A periodicidade virou `sql_expression` com `IN` (L88).
    - O schema `pos_venda.dqx_codigo` entrou como "apoio" em `CAMADAS` da conformidade.
  - **L86 (painel):** `ds_carteira_mes` lê início, fechamento e mês anterior de cada produto × canal nas datas da carteira
    inteira, com zero para o grupo que não existia. Os dois painéis foram publicados no mesmo link.
  - **L87 (ontologia):** produto, categoria, canal, regional e UF ganharam o membro "não identificado" nas metric views.
    A gold não mudou, e o DQX Studio continua vendo as órfãs. A semântica foi reaplicada depois (L31).
- **Por quê:** pedido do usuário: executar as pendências sem sobrescrever nada do DQX Studio.
- **Onde:** `dqx_codigo/` (`aplicar_dqx.py`, `checks_pendencias.yml`, `databricks.yml`, `README.md`),
  `paineis_financeiros/gerar_paineis.py` e `src/*.lvdash.json`, `governanca/gerar_ontologia_sql.py`, `ontologia.sql`,
  `ontologia_sql.json`, `conformidade/gerar_conformidade.py` e os gerados, `governanca/genie/avaliacao.json`,
  `governanca/genie/avaliacao_2411b.log`, `paineis_financeiros/powerbi/VALORES_DE_REFERENCIA.md`.
- **Conferência:**
  - **DQX como código:**
    - a primeira execução falhou com `UNRESOLVED_COLUMN` `MENSAL` (L88), e a segunda terminou SUCCESS em cerca de
      7 min;
    - na janela de 26/12 a 01/01 (49.972 eventos da bronze), deu 3.229 em quarentena, o mesmo número da barreira, e
      46.743 válidas;
    - as 14 regras estão em `dq_metricas_regras`;
    - as 3 tabelas têm 0 coluna sem descrição e 25 colunas com `dado_pessoal`.
  - **Power BI:** `gerar_powerbi.py referencia` deu "PARIDADE: 100%". O crescimento de janeiro é R$ 1.405.736,27 nos
    dois lados, e a variação 3,91%.
  - **Genie:** `genie.py avaliar` deu "RESULTADO: 29/29". A pergunta por produto agora traz "Produto não identificado",
    R$ 779,34.
  - **Ontologia:** `aplicar_sql.py ontologia_sql.json` deu 21/21. `aplicar_semantica.py` publicou 51/51 Wikis.
  - **Conformidade:**
    - `aplicar`, `registrar` e `conferir` ok, com 9.494 verificações;
    - situação igual (13 atendem, 12 em atenção, 3 críticas) e nenhuma pendência nova;
    - o job novo atende PLT01 e PLT03.
  - **DQX Studio:** nada mudou no app, no Lakebase `dqx-studio-db` nem em `main.dqx_studio`.
- **Docs atualizadas:** framework (P07, P18, P21, P23, P29, P38) · lições (L86 e L87 corrigidas, L88) · trilha (fase
  26) · guia 06 · spec · skills e ganhos · `docs/README.md` · READMEs do DQX como código e dos painéis

### E-mail do autor fora do repositório (README e evidências do DQX Studio)
- **O que mudou:** o e-mail do autor virou `<seu-usuario>` em `dqx_studio/README.md` (caminho do bundle) e nos 2
  arquivos de evidência do Studio em `dqx_studio/regras/resultados/`.
- **Por quê:** pedido do usuário. O repositório é público, e o e-mail não precisa aparecer na documentação (L70).
- **Onde:** `dqx_studio/README.md`, `dqx_studio/regras/resultados/backup_regras_tabela_unica_12_tabelas.json`,
  `dqx_studio/regras/resultados/agendamento_antigo_pos_venda_janela_diaria.json`.
- **Conferência:**
  - `git grep` confirma que o e-mail saiu da documentação.
  - Nos 2 arquivos de evidência de `dqx_studio/regras/resultados/` (390 ocorrências nos campos `created_by` e
    `updated_by`), a troca foi feita com autorização do usuário, como exceção à regra do AGENTS.md. Nenhum script lê
    esses arquivos, e os dois continuam JSON válido.
  - Ele continua também no histórico do Git.
- **Docs atualizadas:** nenhuma além do README do DQX Studio

### Spec executável para aplicar o framework a outra base
- **O que mudou:**
  - [`specs/aplicar-base-bruta/SPEC.md`](../specs/aplicar-base-bruta/SPEC.md) é o contrato que o agente executa. Traz
    objetivo, escopo e fora de escopo, entradas e saídas, as restrições R1 a R8, os critérios de aceite por etapa
    (E0 a E7, com E4A e E4B separados), os gates G1 a G9, a regra de escolha da trilha do DQX e os riscos conhecidos.
  - Os modelos em `specs/aplicar-base-bruta/modelos/` são copiados para `specs/<nome-da-base>/`:
    - `TAREFAS.md`: 37 tarefas com verificação, saída e linha de resultado;
    - `FICHA.md`, `MAPEAMENTO.md` e `DECISOES.md`, com o plano de ação.
  - O prompt `/aplicar-base-bruta` passou a seguir o spec tarefa por tarefa e a retomar da primeira sem `[x]`.
  - O guia 06, as instruções do Copilot, o framework (P39), o README, o AGENTS.md e `docs/README.md` apontam para o
    spec.
- **Por quê:** pedido do usuário. Além do guia, que explica, o Copilot no VS Code precisa de um contrato verificável:
  cada tarefa com um comando que prova que terminou, pontos de aprovação explícitos e progresso salvo no repositório
  para retomar.
- **Onde:** `specs/aplicar-base-bruta/`, `.github/prompts/aplicar-base-bruta.prompt.md`,
  `.github/copilot-instructions.md`, `docs/06_GUIA_BASE_BRUTA.md`, `docs/04_FRAMEWORK.md`, `README.md`, `AGENTS.md`,
  `docs/README.md`.
- **Conferência:**
  - **Tarefas e gates:** 37 tarefas no modelo e 9 gates no spec.
  - **Links:** os links do spec e dos documentos alterados resolvem. Os dos modelos resolvem a partir de
    `specs/<nome-da-base>/`, conferidos numa cópia de teste.
  - **Uso real:** o spec ainda não foi executado pelo Copilot numa base real.
- **Docs atualizadas:** framework (P39) · guia 06 · `docs/README.md` · README · AGENTS.md

### Reconferência da Genie e do Power BI; guia para outra base com o Copilot; DQX em duas trilhas
- **O que mudou:**
  - **Reconferência com os dados até 09/01/2027:**
    - a Genie deu 28/29 (era 29/29 em 21/11);
    - a paridade do Power BI deu 20/21 (era 21/21 na foto de 25/12);
    - as duas diferenças vêm dos vazamentos da semana 7 e viraram as lições L86 e L87.
  - **Guia novo:** [`06_GUIA_BASE_BRUTA.md`](06_GUIA_BASE_BRUTA.md) aplica o framework a uma base bruta de pendências
    no Databricks, com as etapas 0 a 7, a ficha da base, o mapeamento, o que muda por cenário e o prompt para o
    Copilot.
  - **Copilot:** `.github/copilot-instructions.md` e o prompt `.github/prompts/aplicar-base-bruta.prompt.md`.
  - **Trilha A do DQX (como código):** `dqx_codigo/` com as 11 regras de erro da barreira em YAML e 3 avisos, um
    notebook que separa válidos e quarentena e grava as métricas por regra, e um bundle sob demanda.
  - **Framework:** P38 (DQX em duas trilhas) e P39 (guia executável por agente); as provas de P07, P18, P21 e P23
    ganharam a reconferência.
  - **Outros documentos:**
    - playbook: M5 com as duas trilhas e o Passo 0 com a pergunta sobre conceder privilégio a um app;
    - trilha: fase 26;
    - skills: o plano de ação ganhou dois itens.
- **Por quê:** pedido do usuário:
  - reconferir a Genie e o Power BI com os dados novos;
  - deixar o framework capaz de conduzir o Copilot na aplicação a uma base bruta;
  - separar o DQX como código do DQX como app, porque o app pede privilégio no catálogo que nem todo time pode
    conceder.
- **Onde:** `docs/06_GUIA_BASE_BRUTA.md`, `dqx_codigo/`, `.github/`, `docs/01` a `05`, `README.md`, `AGENTS.md`,
  `paineis_financeiros/README.md`, `paineis_financeiros/powerbi/README.md`, `governanca/genie/avaliacao.json` (gerado),
  `governanca/genie/avaliacao_2411.log`, `paineis_financeiros/powerbi/VALORES_DE_REFERENCIA.md` (gerado).
- **Conferência:**
  - **Genie:** `genie.py avaliar` → "RESULTADO: 28/29". A que errou ("saldo em cobrança externa por produto hoje")
    filtrou `Produto IS NOT NULL` e deixou de fora R$ 779,34 numa linha sem produto (L87).
  - **Power BI:** `gerar_powerbi.py referencia` → 20/21. "Crescimento da carteira no mês" deu R$ 1.403.002,55 no
    painel e R$ 1.405.736,27 na lógica DAX. Uma consulta em `pos_venda.bi.carteira_diaria` mostrou 17 grupos produto ×
    canal que começam depois de 01/01, somando R$ 3.070,71 no primeiro dia (L86).
  - **DQX como código:** `databricks bundle validate` em `dqx_codigo/` → "Validation OK!". O YAML tem 14 checagens (11
    erros). O aviso de periodicidade pega os valores novos da bronze (`QUINZENAL`, 136; `BIMESTRAL`, 121). O job **não
    foi executado**.
  - **Links:** os links relativos dos documentos novos e alterados resolvem. As fontes novas responderam 200 (DQX,
    PyPI, GitHub Copilot, VS Code).
- **Docs atualizadas:** framework (P38, P39, provas) · playbook (Passo 0, M5, como adaptar) · lições (L86, L87) ·
  trilha (fase 26) · `docs/README.md` · README · AGENTS.md · skills e ganhos

### Mapa de skills, plano de ação e qualidade na Genie (documento 05 e apresentação para o diretor)
- **O que mudou:**
  - Documento novo [`05_SKILLS_E_GANHOS.md`](05_SKILLS_E_GANHOS.md):
    - as 11 skills Databricks consultadas, com fase, prática, pasta e ganho medido de cada uma;
    - como ajudam na governança, nas métricas de qualidade, no plano de ação para os dados ruins e na Genie;
    - a ordem das skills para reaplicar em outro domínio e os limites do mapa.
  - Apresentação "Pós-venda: entrega final" para o Diretor de Dados (claude.ai, privada), com 20 slides:
    - os fluxos de dados, de qualidade (DQX) e de observabilidade;
    - o plano de ação, a qualidade na Genie e o slide de skills.
  - `docs/README.md`, `README.md`, `AGENTS.md` e o quadro de documentos do framework apontam para o 05.
- **Por quê:** pedido do usuário: mapear as skills usadas e consultadas para mostrar a linhagem do estudo, a
  aplicação e os ganhos. Explicar também como ajudam na governança, nas métricas de qualidade, no plano de ação
  para os dados ruins e na Genie.
- **Onde:** `docs/05_SKILLS_E_GANHOS.md`, `docs/README.md`, `README.md`, `AGENTS.md`, `docs/04_FRAMEWORK.md`.
- **Conferência:**
  - **Skills:** as chamadas registradas nas conversas do projeto listam 11 skills Databricks. As referências mais lidas
    são as de genie-agents, aibi-dashboards e metric-views.
  - **Conformidade:** consulta em `pos_venda.conformidade.boas_praticas_dados` em 24/11 deu 13 regras que atendem,
    12 em atenção e 3 críticas. Entre as críticas, TAG01 tem 17 ativos sem `subject_area` e USO03 tem 22 views
    quebradas.
  - **Genie:** em `governanca/genie/avaliacao.json`, 3 das 29 perguntas são sobre qualidade, e as 3 acertaram.
  - **Apresentação:** os 20 slides, renderizados no Chrome headless, cabem na área útil. Os links relativos do 05
    resolvem.
- **Docs atualizadas:** framework (quadro de documentos) · `docs/README.md` · README · AGENTS.md · trilha, playbook e
  lições: nenhuma

## 23/11/2026

### Últimos casos do catálogo de qualidade (09/01/2027)
- **O que mudou:**
  - O gerador ganhou 4 incidentes para o dia 09/01/2027:
    - I35: atraso zerado, que a barreira barra;
    - I36: cliente sem data de nascimento;
    - I37: produto sem código, como `PRODUTO SEM CODIGO`;
    - I38: ponto de venda sem código, como `PONTO SEM CODIGO`.
  - O ciclo 8 (08/01 a 14/01) entrou em `rodar_ciclos.py`, e o painel de qualidade fala da semana 8.
- **Por quê:** pedido do usuário: carregar mais um dia para as 5 regras que ainda não tinham exemplo.
- **Onde:** `carga_diaria/gerar_carga.py` (e o notebook gerado), `dqx_studio/regras/rodar_ciclos.py`,
  `dqx_studio/painel/gerar_painel.py`, `dqx_studio/demo/ROTEIRO.md`.
- **Conferência:**
  - **Job:** SUCCESS; portão 36/36; 7.756 eventos em 09/01; 265.252 linhas na fato.
  - **Os 5 casos apareceram:** 77 atrasos zerados na bronze, todos barrados na quarentena; 46 clientes sem nascimento
    na `dim_cliente`; 1 linha sem código na `dim_produto` e 1 na `dim_ponto_venda`.
  - **Studio:** 13 execuções SUCCESS (semana 8 e 8 tabelas inteiras). Cobertura final: 138 das 224 regras com
    exemplo; as 86 em zero são todas garantias da arquitetura (L84).
  - **Painel de qualidade:** 6/6 e 5/5, com 40 execuções (8 semanas); implantado.
- **Docs atualizadas:** framework (P10, P11) · trilha (fase 25) · playbook · `docs/README.md` · roteiro da demo

### Catálogo de exemplos de qualidade: semanas 6 e 7 pelo fluxo normal
- **O que mudou:**
  - **Gerador de eventos** (`carga_diaria/gerar_carga.py`):
    - 19 incidentes novos (I16 a I34) e duas semanas;
    - semana 6 (26/12 a 01/01): erros de origem e avisos;
    - semana 7 (02/01 a 08/01): vazamentos para as dimensões e a fato — cadastro de cliente e apólice com defeito,
      produto, ponto de venda e corretor novos (`VIDA_QA_*`, `PV_QA_*`, `COR_QA_*`), chave digitada errado e
      corrigida depois, motivo e periodicidade fora do catálogo, canal de contato inválido, vencimento nulo;
    - os incidentes antigos voltam com taxa baixa;
    - a guarda de idempotência agora ignora data nula (L82).
  - **Carga:** 14 dias pelo job `pos_venda_carga_diaria` (26/12/2026 a 08/01/2027).
  - **DQX Studio:** replay das semanas 6 e 7 e das 8 tabelas inteiras (`rodar_ciclos.py`, ciclos 6 e 7 alinhados à
    grade do painel).
  - **Painel de qualidade:** texto e anotações das semanas 6 e 7; as checagens de `aplicar_e_testar.py` deixaram de
    usar números fixos (25 execuções, 3.049 na quarentena) e passaram a comparar com o pipeline.
- **Por quê:** pedido do usuário: dados para dar exemplo a todos os indicadores do DQX Studio, das fatos e das regras,
  com o mínimo de dado e pelo fluxo normal. Também atualizar a documentação, o framework e as apresentações, verificar
  os apps e enviar ao Git.
- **Onde:** `carga_diaria/` (gerador e notebooks gerados), `dqx_studio/regras/rodar_ciclos.py`, `dqx_studio/painel/`,
  `dqx_studio/demo/ROTEIRO.md`. No workspace: bronze, silver, gold, `main.dqx_studio` e os painéis.
- **Conferência:**
  - **Job:** SUCCESS em 16 minutos; portão 36/36; 102.612 eventos no intervalo; 3.613.748 linhas novas na fato
    (14 fotos).
  - **Quarentena:** os 11 motivos, com 3.596 eventos nas semanas novas.
  - **Fato:** em 08/01/2027, todas as faixas (menos "Vence hoje", por desenho) e todos os status em aberto. Chaves
    órfãs em cliente (59), apólice (24), produto (5), corretor (27), ponto de venda (31), periodicidade (632), forma
    de pagamento (3.806) e motivo (2.380).
  - **Studio:** 19 execuções com todas as linhas, todas SUCCESS (a primeira tentativa deu HTTP 502, L85). 133 das 224
    regras com exemplo; das 91 em zero, 86 são garantias da arquitetura (L84) e 5 pedem mais um dia.
  - **Painel de qualidade:** 6/6 conjuntos de dados e 5/5 checagens; 35 execuções (7 semanas); implantado.
  - **Painéis financeiros:** foto de 08/01/2027, saldo em aberto R$ 33.079.336,07.
  - **Apps:**
    - `dqx-studio` RUNNING, com as execuções novas no histórico;
    - `genie-ontology-readiness` RUNNING, com a avaliação 4 gravada no Lakebase: 94,5 (era 92,7), com métricas de 76
      para 84 e metadados de 93,5 para 94,5.
- **Docs atualizadas:** trilha (fase 25) · playbook (passo 6 do roteiro e 1 linha na matriz) · lições (L82–L85) ·
  framework (P10, P11, P29) · `docs/README.md` · `README.md` · `AGENTS.md` · README da carga · roteiro da demo ·
  inventário

### Revisão total do projeto
- **O que mudou (correções):**
  - **Fases.** A trilha tem 25 fases (0 a 24), não 24. Corrigido no documento e na apresentação, que nas entradas
    anteriores deste dia diziam "24 fases". A prova da P29 (estava "22 fases, 74 lições") foi corrigida no framework
    e no documento.
  - **Datas.** Corrigidas a "Última atualização" da trilha e do playbook e o título "Situação em 23/11/2026".
  - **Guia de opções para LLM.** O contexto dizia "29 práticas em 8 camadas" e a regra 1 não citava Custo e uso nem
    Conformidade. `gerar_opcoes.py` foi corrigido, e `OPCOES_PARA_LLM.md` e `opcoes.json` foram gerados de novo.
  - **Espaços Genie.** `analista.json` e `diretor.json` estavam atrás do `genie.py`: ainda fixavam a data
    24/12/2026. Foram gerados de novo. Os espaços publicados já tinham o texto novo.
  - **Sonda.** `gerar_conformidade.py registrar` agora para com uma mensagem quando não há view para sondar; antes,
    o INSERT saía vazio.
- **Por quê:** pedido do usuário: revisão total.
- **Onde:** `docs/` (framework, trilha, playbook, README), `referencias/databricks_solutions/` (guia de opções),
  `governanca/genie/*.json`, `conformidade/gerar_conformidade.py`. O documento e a apresentação estão no claude.ai.
- **Conferência:**
  - **Geradores.** Os 12 que rodam sem warehouse foram rodados: 11 sem diferença e 1 (Genie) com o JSON atrasado,
    agora corrigido.
  - **Links e código.**
    - links internos dos `.md`: 0 quebrados;
    - links externos da documentação: 61 de 61 responderam 200;
    - `py_compile` em todos os `.py`: ok;
    - imports e funções sem uso nos geradores de FinOps e conformidade: 0.
  - **Varredura.** 0 token. O e-mail do autor e um caminho local aparecem em 4 arquivos, já publicados por decisão do
    dono (fase 21, L70).
  - **Workspace.**
    - conformidade: 9/9 checagens, 8.992 verificações, 338 pendências;
    - FinOps: 7/7, com US$ 1.228,43 = billing;
    - sonda: 0 view quebrada no `pos_venda`; as 22 quebradas estão fora dele e têm a mesma causa (L76);
    - jobs do pós-venda: última execução com sucesso;
    - apps `dqx-studio` e `genie-ontology-readiness`: parados, o esperado no Free Edition.
  - **Não refeito**, porque gasta cota e não mudou desde a última conferência registrada: cenários BDD, validação e
    avaliação da Genie, paridade do Power BI.
- **Docs atualizadas:** framework (prova da P29) · trilha · playbook · `docs/README.md` · guia de opções

### Origem "Alerta SQL" na FinOps; documento e apresentação com a conformidade
- **O que mudou:**
  - **FinOps.**
    - `ativos.json` traz os nomes dos 5 alertas SQL, sem o prefixo de usuário do bundle.
    - `custo_sql_por_consulta` ganhou a origem "Alerta SQL" (por `query_source.alert_id`) e o tipo de recurso `alerta`.
    - A regra 25 atribui os alertas `[Observabilidade]` ao projeto `observabilidade-framework` pelo nome.
  - **Documento do framework:**
    - 37 práticas e 24 fases;
    - a seção "Conformidade e observabilidade" (P35 a P37);
    - 3 gatilhos e 7 fontes novas;
    - a faixa de Conformidade no diagrama das camadas.
  - **Apresentação:**
    - slide novo de conformidade (19 slides) e 10 camadas;
    - 37 práticas, 24 fases, 81 lições e 56 fontes;
    - 2 pendências novas.
- **Por quê:** pedido do usuário: fazer os próximos passos da entrega de conformidade.
- **Onde:** `finops/` (`gerar_finops.py`, `ativos.json`, `finops.sql`, `README.md`). O documento e a apresentação são
  artefatos privados no claude.ai.
- **Conferência:**
  - FinOps (`python3 finops/gerar_finops.py conferir`): 19/19 visões e a metric view respondem, e as 7 checagens
    passam (27.757 linhas e US$ 1.228,43 = billing; SQL rateado = SQL da base, US$ 949,20);
  - as 2.129 consultas dos alertas têm a origem "Alerta SQL" e o projeto `observabilidade-framework` (US$ 817,22);
  - diagrama do documento conferido pela captura da página;
  - slides alterados renderizados em 1920×1080, sem estouro.
- **Docs atualizadas:** `finops/README.md` (correção do achado da L77)

### Conformidade dos dados e avaliação da observabilidade do workspace
- **O que mudou:**
  - **Avaliação.** Foram avaliadas as 8 ações de observabilidade que já rodam no workspace: os 6 jobs e os 5 alertas
    SQL do bundle `observabilidade-framework`, as visões de `main.observabilidade_dev` e `finops.observability`. Cada
    ação recebeu um veredito: 3 internalizadas, 2 mantidas, 1 a consertar (alertas), 1 a aposentar (rightsizing) e 1
    só leitura. Nada do bundle foi alterado; as recomendações ficam com o dono.
  - **Schema novo `pos_venda.conformidade`.** Gerado por `conformidade/gerar_conformidade.py`, tem:
    - 28 regras em 7 dimensões, com meta, severidade, origem, link e como corrigir;
    - 12 visões, a metric view `mv_conformidade` e as tabelas `sonda_views` e `historico`.

    As regras de warehouse, tags e policies do bundle viraram PLT01 a PLT06.
  - **Alertas.** Os 5 alertas SQL rodam como jobs ocultos e eram as consultas "sem dono" da L77: US$ 816,20 desde
    julho. A L77 recebeu uma nota de correção, e a trilha e o playbook trocaram "job removido" por "job oculto de
    alerta SQL".
- **Por quê:** pedido do usuário: avaliar se as ações de observabilidade do workspace entram no framework e monitorar
  se os dados estão em conformidade, com tags, descrições e boas práticas.
- **Onde:** `conformidade/` (`gerar_conformidade.py`, `README.md`, `AVALIACAO_OBSERVABILIDADE.md`, `conformidade.sql`,
  `politicas_tags.json`, `alertas.json`, `conferencia.json`). No workspace, o schema `pos_venda.conformidade`.
- **Conferência** (`python3 conformidade/gerar_conformidade.py conferir`): 15 de 15 objetos respondem e as 9 checagens
  passam.
  - inventário = `information_schema`: 229 ativos e 3.885 colunas;
  - DOC01 verifica 207 ativos e DOC03 verifica 3.093 colunas, todos os que não são internos;
  - soma por regra = 8.992 achados;
  - pendências = não conformes = metric view = 337;
  - 0 regra sem dados;
  - histórico do dia com 28 linhas;
  - sonda de 140 views: 118 respondem.

  **Triagem.** A primeira rodada acusou 382 colunas sem descrição e 129 colunas de dado pessoal sem tag. Eram
  tabelas internas do Lakeflow (L80) e 3 nomes de métrica da ontologia. Corrigido no gerador. Os links das fontes
  novas responderam 200.
- **Docs atualizadas:** trilha (fase 24) · playbook (M12 e 2 linhas na matriz de resiliência) · lições (L79–L81 e
  correção da L77) · framework (P35–P37) · `AGENTS.md` · `docs/README.md` · `README.md` · inventário

### Documento e apresentação do framework com a camada FinOps
- **O que mudou:**
  - O documento compartilhável e a apresentação (ambos no claude.ai, privados) ganharam a camada Custo e uso
    (FinOps, P30 a P34).
  - **Documento:**
    - abertura com 34 práticas e 23 fases;
    - diagrama com a caixa "Custo e uso" e legenda "9 camadas · 34 práticas";
    - 4 linhas novas no mapa de gatilhos;
    - seção "Custo e uso (FinOps)" com a tabela P30–P34;
    - fontes FinOps;
    - módulos M1 a M11.
  - **Apresentação:**
    - slide novo "Custo e uso: todo custo com dono", agora com 18 slides;
    - camadas "de 9";
    - números atualizados (34 práticas, 23 fases, 78 lições, 49 fontes);
    - linha nova no mapa de gatilhos;
    - pendência de tags e budget policies;
    - fontes FinOps.
- **Por quê:** pedido do usuário: atualizar o documento e a apresentação com a camada FinOps.
- **Onde:** artefatos do claude.ai (fora do repositório). No repositório, só esta entrada.
- **Conferência:**
  - captura do diagrama sem texto cortado;
  - busca no documento sem "29 práticas" restante;
  - na apresentação, 18 slides na ordem, todos com arquivo, e nenhum número antigo;
  - altura do slide do mapa de gatilhos (12 linhas) estimada em ~761 px dos 792 úteis.
  
  A apresentação não foi pré-visualizada, porque o Playwright não está instalado.
- **Docs atualizadas:** nenhuma além desta entrada

### Visões de custo e uso no padrão FOCUS (FinOps)
- **O que mudou:**
  - Schema novo `pos_venda.finops`, com 19 visões e a metric view `mv_finops_custo`, gerados por
    `finops/gerar_finops.py`:
    - base FOCUS 1.4 (`focus_custo_uso`, 65 colunas da especificação + colunas `x_`);
    - custo por funcionalidade do Databricks, custo SQL rateado por consulta e custo por projeto;
    - uso de painéis, Genie (UI × API), consultas e jobs;
    - visões do time de plataforma (custo diário e anomalias, cobertura de atribuição, top recursos, warehouses);
    - visões do time de squad (custo mensal, custo unitário, uso);
    - 15 boas práticas de custo com meta.
  - Todas as colunas são descritas. As regras de atribuição ficam em `REGRAS`, e os nomes dos ativos em `ativos.json`.
  - `finops.observability` não foi alterado.
- **Por quê:** pedido do usuário: visões de uso e de custo, com o framework FOCUS do FinOps, boas práticas dos
  aceleradores da Databricks, custo por funcionalidade e visões do time de plataforma e do time de squad.
- **Onde:** `finops/` (`gerar_finops.py`, `README.md`, `finops.sql`, `ativos.json`, `conferencia.json`). No workspace,
  o schema `pos_venda.finops`.
- **Conferência** (`python3 finops/gerar_finops.py conferir`):
  - 19/19 visões e a metric view respondem;
  - 27.613 linhas na base = billing;
  - US$ 1.217,11 = uso × preço de lista;
  - custo por funcionalidade e por projeto = base;
  - SQL rateado = SQL da base (US$ 938,40);
  - 0 linha com `ServiceCategory` fora da FOCUS e 0 com coluna obrigatória nula.
  
  A primeira versão deixou 80% do custo sem dono. Corrigido para 10,3%, classificando pelo texto da consulta quando a
  origem não tem nome (L77). Os links das fontes foram conferidos e responderam 200.
- **Docs atualizadas:** trilha (fase 23) · playbook (M11) · lições (L76–L78) · framework (P30–P34) · `AGENTS.md` ·
  `docs/README.md` · `README.md` · inventário

### Orientação para LLMs e agentes: AGENTS.md, CLAUDE.md e README
- **O que mudou:**
  - Novo `AGENTS.md` na raiz, com:
    - a ordem de leitura;
    - onde está cada resposta (tabela por tipo de pergunta);
    - as decisões já tomadas (Free Edition, sem máscara, ontologia sem identificador, saldo semiaditivo, `RELY` só nas
      PKs, agendas pausadas, acesso do app de prontidão, escolha de aceleradores);
    - a tabela fonte × gerado (12 linhas);
    - como trabalhar, o que registrar a cada mudança, segurança e limites.
  - Novo `CLAUDE.md`, que importa o `AGENTS.md` (`@AGENTS.md`).
  - O README ganhou a seção "Para LLMs e agentes", com os atalhos.
  - `docs/README.md` passou a citar o `AGENTS.md` em "O que ler" e no passo 7 de "Como manter".
- **Por quê:** o usuário perguntou se o README orienta uma LLM que lê o repositório. Só orientava pessoas: faltavam a
  ordem de leitura, as regras de escolha, as decisões fixas e a lista do que é gerado.
- **Onde:** `AGENTS.md`, `CLAUDE.md`, `README.md`, `docs/README.md`.
- **Conferência:**
  - Os links e caminhos citados nos três arquivos existem: 0 falhas na checagem por script.
  - Os geradores da tabela fonte × gerado foram conferidos no código (`write_text`).
  - As lições citadas (L01, L31, L41, L56, L70, L71, L74) existem e tratam do que o texto diz.
- **Docs atualizadas:** `docs/README.md` (O que ler, Como manter) · `README.md` · inventário

### Guia de opções databricks-solutions para LLM
- **O que mudou:**
  - `referencias/databricks_solutions/gerar_opcoes.py` gera `OPCOES_PARA_LLM.md` e `opcoes.json` a partir do
    catálogo: os 147 repositórios como opções para o pos_venda.
  - Cada opção traz o que é, como ajudaria no projeto, quando escolher, como usar, relevância, Free Edition (com a
    ressalva), camada e práticas do framework, situação com motivo, recomendação e prioridade.
  - O guia abre com o contexto do projeto (vagas de app, Lakebase, modelos) e 9 regras de escolha.
  - O framework, o documento e a apresentação ganharam a seção de opções; a apresentação passou a ter 17 slides.
  - `catalogo.py` registrou como **adiados** os 4 repositórios que a revisão de 22/11 pôs em "não agora" e que o dado
    ainda mostrava sem decisão: `lakeflow_framework`, `ingestion-workbench`, `mlops-quickstart` e
    `advance-document-processing`.
  - Em `regulatory_data_governance`, a situação diz "só os padrões, sem instalar".
- **Por quê:** pedido do usuário: todas as opções da databricks-solutions, com como ajudariam no projeto, de forma que
  uma LLM entenda qual é a melhor opção.
- **Onde:** `referencias/databricks_solutions/` (`gerar_opcoes.py` novo, `OPCOES_PARA_LLM.md`, `opcoes.json`,
  `catalogo.py` e os gerados); `docs/04_FRAMEWORK.md` (seção nova e P27).
- **Conferência:**
  - 147 opções com 147 nomes únicos, e `opcoes.json` válido.
  - Recomendações: aplicar a seguir 2, candidato 5, já aplicado 7, adiado 10, só se a necessidade mudar 69, fora do
    escopo 37, não roda no Free Edition 17.
  - A primeira geração recomendou como candidatos 4 repositórios já adiados; a causa foi corrigida no catálogo (L75).
  - O exemplo do guia (medir o uso da Genie) leva ao `dbx-adoption-monitor`, que está em *Aplicar a seguir*.
- **Docs atualizadas:** framework (seção de opções, P27) · revisão de 22/11 · trilha (fase 12) · lições (L75) ·
  `README.md` · inventário

## 22/11/2026

### Framework das práticas aplicadas, documento e apresentação
- **O que mudou:** `docs/04_FRAMEWORK.md` reúne as 29 práticas (P01 a P29) em 8 camadas. Cada prática traz a origem
  (documentação, acelerador, Databricks Labs, Microsoft, Kimball, LGPD ou lição `L##`), como aplicamos, por quê, quando
  reaplicar e a prova. O documento traz ainda os 5 passos para reaplicar, o mapa de gatilhos e as 39 fontes. Do mesmo
  conteúdo saíram um documento compartilhável e uma apresentação de 16 slides, ambos no claude.ai e privados.
- **Por quê:** pedido do usuário: um framework, um documento e uma apresentação com tudo o que foi aplicado e por quê,
  para reaplicar em cases parecidos, com as fontes e a origem.
- **Onde:** `docs/04_FRAMEWORK.md`; `docs/README.md` e `README.md` (link na tabela "O que ler").
- **Conferência:**
  - As 41 URLs candidatas responderam HTTP 200 em 22/11/2026, e 39 fontes entraram no framework.
  - Cada linha "Prova" foi conferida contra a trilha e o CHANGELOG, e quatro foram reescritas para não dizer mais do que
    o projeto verificou.
  - O diagrama das camadas foi conferido por captura de tela no documento.
  - A apresentação não foi pré-visualizada: o Playwright não está instalado nesta máquina. A altura de cada slide foi
    estimada; a mais cheia, Camadas, dá cerca de 764 px dos 824 px úteis.
- **Docs atualizadas:** framework (novo) · `docs/README.md` · `README.md` · inventário

### Propostas 1 a 3 da revisão: auditoria Power BI, régua da Genie e RELY nas chaves
- **O que mudou:**
  - (1) **Auditoria do Power BI com o `powerbi-analyzer` (`pba`):** o modelo tirou 80/100 e o lado Databricks, 75/100.
    `gerar_powerbi.py` ganhou a ação `bim` (model.bim só para o `pba`, fora de `projeto/`), e `auditoria/pba_oauth.py`
    deixa o `pba` usar o perfil OAuth.
  - (2) **Régua de 12 itens do Genie Workbench com o `genie-agent-scanner`:** os dois espaços tiraram 8/12. Nada foi
    alterado nos espaços.
  - (3) **`RELY` nas 14 chaves primárias da gold** (`governanca/aplicar_rely.py`): as 15 estrangeiras foram recriadas sem
    `RELY`, e `gerar_carga.py` passou a criar as chaves já com `RELY` (notebooks regenerados, bundle da carga implantado,
    job ainda pausado). O catálogo marca os três repositórios como aplicados.
- **Por quê:** pedido do usuário: aplicar as três propostas pequenas da revisão do catálogo.
- **Onde:** `paineis_financeiros/powerbi/auditoria/` (relatórios e triagem), `paineis_financeiros/powerbi/gerar_powerbi.py`,
  `governanca/genie/scanner/` (relatórios e `TRIAGEM.md`), `governanca/aplicar_rely.py` e `governanca/rely/` (medições e
  cópia das definições antes), `carga_diaria/gerar_carga.py` e `src/notebooks/20_gold_dims.py` e `30_fato_snapshot.py`,
  `referencias/databricks_solutions/` (revisão e catálogo), `.gitignore` (`auditoria/modelo_bim/`).
- **Conferência:**
  - `projeto/` regenerado **sem diferença**; `model.bim` com 8 tabelas, 47 medidas e 12 relações.
  - Unicidade: 14/14 chaves únicas e sem nulo, inclusive os 30.147.469 registros da fato.
  - `aplicar_rely.py conferir`: 14/14 PK com `RELY`, 15/15 FK, 0 FK com `RELY`.
  - Medição: junções no plano otimizado de 9 para 0 (saldo por dia), de 9 para 1 (saldo por produto) e de 9 para 6
    (`bi.carteira_diaria`). Linhas e assinatura do resultado iguais; tempo igual (~1,5 s).
  - O deploy apagou 2 `.pyc` do workspace (efeito do `.gitignore`), e os 7 notebooks continuam lá.
  - **Não avaliado de fato:** as regras do `pba` que dependem de visuais (RD-001, RD-010) e as de preparo de dados (o
    Power BI ainda não consultou o warehouse). IN-008 e o item 3 da régua da Genie são falsos positivos (ver as triagens).
- **Docs atualizadas:** trilha (fase 22) · playbook (M4, M9) · lições (L71–L74) · `docs/README.md` (situação) · READMEs de
  `powerbi/` e `governanca/` · revisão de 22/11

### Projeto no GitHub
- **O que mudou:** o projeto inteiro foi para o repositório público `gustocezar/databricks_estudo` (branch `main`). A raiz
  ganhou `.gitignore` (fora: `.venv` de `regras/` com 29 MB, caches Python, `.databricks/` dos bundles, esquemas do Power
  BI baixados, arquivos locais do Desktop) e `README.md` com o mapa do projeto. A tabela de fases da trilha ganhou as
  linhas 19 e 20, que faltavam. Com o Git, o pré-requisito do `databricks-dab-examples` foi cumprido (catálogo e revisão
  atualizados).
- **Por quê:** pedido do usuário: salvar todo o projeto no GitHub. Até aqui ele só existia na pasta que o app criou para
  a sessão.
- **Onde:** `.gitignore`, `README.md`; `referencias/databricks_solutions/` (`catalogo.py`, `REVISAO_2026-11-22.md` e
  arquivos gerados); docs.
- **Conferência:** varredura antes do envio: 0 tokens (`dapi`, `gho_`, `sk-`, `AKIA`, chave privada) e 0 senhas nos 325
  arquivos. Achados mostrados ao usuário, que decidiu publicar tudo: o e-mail do autor (1 linha do README do DQX Studio e
  390 vezes em 2 JSON de backup das regras), amostras de clientes sintéticos (dbldatagen) em 3 JSON de resultados do DQX,
  um caminho local num log e o endereço do workspace em 11 arquivos de configuração. Depois do envio: commit `6c3d766`
  no `main` remoto, 321 arquivos no GitHub (= 321 no commit local), nenhum caminho de `.venv`, cache, `.databricks/` ou
  esquema baixado, `git status` limpo. Autor dos commits com o e-mail `noreply` do GitHub (o Git desta máquina não tinha
  identidade global; a configuração ficou só neste repositório).
- **Docs atualizadas:** trilha (fase 21) · playbook (M1) · lições (L70) · README da raiz (novo) · situação no
  `docs/README.md`

### Revisão do catálogo databricks-solutions
- **O que mudou:** segunda leitura dos 147 repositórios cruzada com o projeto atual (Power BI, funções de regra, painéis
  por fato). Nenhum repositório novo; 13 com commit novo; seis mudaram de relevância (`powerbi-analyzer` e
  `technical-services-solutions` para alta; `power-bi-on-databricks-quickstarts` para média; `databricks-genie-workbench`
  de alta para média). O catálogo ganhou o campo de situação no projeto: 4 aplicados, 5 propostos, 6 adiados, com o
  motivo. Sete propostas priorizadas, das quais três de esforço pequeno: auditar o Power BI com `pba`, pontuar a Genie com
  o `genie-agent-scanner` e declarar `RELY` nas PKs da gold.
- **Por quê:** pedido do usuário: rever o catálogo e ver o que aplicar no projeto.
- **Onde:** `referencias/databricks_solutions/` (`REVISAO_2026-11-22.md` novo; `catalogo.py` com o bloco `REVISAO`;
  `repos_github.json` atualizado, o de 20/11 guardado em `repos_github_2026-11-20.json`; `CATALOGO.md`, `catalogo.json` e
  a página regenerados).
- **Conferência:** `gh repo list` = 147 repositórios; leitura de `system.access.audit` e `system.query.history` com sucesso;
  `databricks apps list` (2 de 3 apps); restrições da gold sem `RELY`; `node --check` no script da página. A página não
  foi aberta no navegador, e nenhuma das propostas foi aplicada.
- **Docs atualizadas:** trilha (fase 12) · lições (L69)

### Painéis por fato (Databricks) e opção Power BI para avaliação
- **O que mudou:** os painéis `KPIs financeiros · Diretoria` e `· Analista` (time de negócio) ganharam **uma página por
  fato** (carteira em aberto, recuperação, safras, qualidade dos dados); a diretoria abre numa visão executiva; textos sem
  data fixa. Novo schema `pos_venda.bi` com 8 visões agregadas **a partir das metric views** (calendário, produto, canal,
  forma, carteira diária, recuperação, safras, qualidade), descritas e com tags. Novo `paineis_financeiros/powerbi/gerar_powerbi.py`:
  projeto PBIP com modelo TMDL (8 tabelas, 47 medidas DAX, 12 relações) e relatórios PBIR do time de negócio e da diretoria
  com as mesmas páginas; validação contra os esquemas oficiais da Microsoft; paridade de números com o painel.
- **Por quê:** pedido do usuário: painéis de cada fato para o time de negócio e para o diretor, no Databricks e no Power BI,
  para avaliar as duas opções.
- **Onde:** `paineis_financeiros/gerar_paineis.py`, `paineis_financeiros/README.md` (novo), `paineis_financeiros/powerbi/`
  (novo: gerador, `projeto/`, `README.md`, `VALORES_DE_REFERENCIA.md`); `governanca/aplicar_semantica.py`,
  `auditar_metadados.py` e `ontologia.py` (schema `bi` como principal, camada `bi`).
- **Conferência:** 14/14 datasets SUCCEEDED; bundle implantado (2 painéis atualizados no mesmo link, publicados);
  `gerar_powerbi.py`: 102 arquivos válidos nos esquemas oficiais e teste negativo detectado; paridade **21/21** (foto
  25/12); 0 chave órfã nas visões; auditoria: 1.977/1.977 colunas principais descritas, 0 PII sem tag. **Não verificado:**
  abrir o projeto no Power BI Desktop (sem Windows aqui) e ver os painéis no navegador (pedia login; conferidos pela API).
- **Correção no caminho:** recriar as visões `bi` apagou as tags (armadilha já conhecida) → tags reaplicadas e
  `gerar_powerbi.py visoes` passou a recriar só a visão cuja definição mudou; `mes_numero` virou `mes_do_ano` (a heurística
  de PII lia `numero$`).
- **Docs atualizadas:** trilha (fase 20) · playbook (M8, matriz, roteiro 14 e 14b) · lições (L66–L68) · README · ROTEIRO (Ato 10).

### Dia novo (25/12) pelo caminho todo, com as funções de regra
- **O que mudou:** job `pos_venda_carga_diaria` completo para 25/12 (execução 570575487309331, 16 min, 7 tarefas SUCCESS);
  DQX Studio executado nas 3 janelas (agora 19–25/12); textos que fixavam 24/12 como foto mais recente corrigidos
  (instrução da Genie, roteiro); checagem do painel de qualidade relativa à data (antes contava 35 dias).
- **Por quê:** decisão do usuário: provar, com evento novo, o caminho que passou a usar as funções (`cpf_valido` na silver,
  `valores_fora_da_regra` na barreira, funções na gold).
- **Onde:** workspace (job, silver, gold, `dq.janela_avaliacao`, espaços Genie); `governanca/genie.py`,
  `dqx_studio/painel/aplicar_e_testar.py`, `dqx_studio/demo/ROTEIRO.md`.
- **Conferência:** portão 36/36; bronze 8.559 = silver 8.559, quarentena 0; 0 evento fora das funções; silver do dia com
  0 divergência (faixa, valores, CPF) e 139 CPFs inválidos marcados = 139 pela função; gold do dia 253.914 linhas, 0
  divergência; Studio: bronze 44 violações da regra espelhada (I03 de 19–20/12, iguais à regra de valor mínimo), silver 0,
  fato 0; Genie **29/29** com a foto nova; painel de qualidade "tudo certo" (36 dias, "Semana 6" parcial).
- **Limite:** nenhum incidente cobre 25/12: o dia prova que as funções não reprovam evento bom, não que pegam erro (L64).
- **Docs atualizadas:** trilha (fase 19) · playbook (matriz) · lições (L64, L65) · README · regras/README · ROTEIRO.

### DQX Studio espelha a regra de cálculo da barreira
- **O que mudou:** regra `valores_seguem_regras_de_calculo` (erro) em `definir_regras.py` para bronze, silver e fato, herdada
  pelas janelas `dq.v_*_janela`; modelo 70 do Registro, aplicado e aprovado só nas 3 janelas (`registro_studio.py aplicar`
  e `executar` aceitam tabelas e mesclam o arquivo de ids); `USE SCHEMA` e `EXECUTE` em `pos_venda.regras` para o service
  principal do app dqx-studio e o executor dos agendamentos.
- **Por quê:** decisão do usuário; manter a barreira (`valores_fora_da_regra`) e o Studio contando a mesma regra.
- **Onde:** `dqx_studio/regras/definir_regras.py`, `dqx_studio/regras/registro_studio.py`; grants no schema `pos_venda.regras`.
- **Conferência:** expressão testada antes no warehouse (60 / 0 / 0); execuções manuais SUCCESS com bronze 60 violações (todas
  do I03, já barradas por `valor_parcela_nao_positivo`), silver 0 e fato 0; disparo agendado real às 12:10 (`scheduled`,
  `scheduler`, SUCCESS, 60) e agenda devolvida para 06:30 **pausada** nas 12 tabelas; notas recalculadas.
- **Docs atualizadas:** trilha (fase 19) · playbook (M10, matriz, roteiro 7) · lições (L62, L63) · README · regras/README · ROTEIRO.

### Regras de negócio em uso: portão, silver, barreira, gold e Genie (etapa 2)
- **O que mudou:** tarefa `portao_regras` (notebook `05_portao_regras`) no início do job diário, rodando os 36 cenários
  copiados de `regras/` por `gerar_carga.py`; silver valida o CPF com `regras.cpf_valido`; barreira com a 11ª regra
  `valores_fora_da_regra` (depois de `atraso_nao_confere_com_as_datas`); gold calcula faixa, multa, juros e total pelas
  funções; Genie com `instructions.sql_functions` (4 funções), 1 SQL de exemplo e 1 pergunta de avaliação por espaço;
  Pages do valor total e da quarentena atualizadas; `uc.py` usa a autenticação do runtime dentro do Databricks.
- **Por quê:** decisão do usuário (etapa 2 do BDD): a regra passa a ser calculada num lugar só e testada antes de cada carga.
- **Decisão:** a barreira **mantém** `valor_total_inconsistente`; substituir no mesmo lugar reclassificaria 319 eventos do
  I14. O simulador da origem continua com a conta própria (imita o sistema externo).
- **Onde:** `carga_diaria/gerar_carga.py`, `carga_diaria/resources/carga_diaria.job.yml`, `carga_diaria/src/portao_regras/`
  (gerado), `regras/uc.py`, `governanca/genie.py`, `governanca/ontologia.py`.
- **Conferência:** bundle validado e implantado; execução 1023717274816452 (só portão, silver e gold de 18 a 24/12):
  portão 36/36, silver sem mudança (1.596.919 eventos, 3.049 na quarentena, 0 `valores_fora_da_regra`), gold 1.743.052
  linhas com 0 diferença (`EXCEPT ALL` nos dois sentidos) e tabela temporária apagada; paridade 100%; Genie 41/41 SQL
  válidos e **29/29** respostas (as simulações chamam as funções); painéis 13/13 datasets; Pages 18 e Wikis 51/51.
- **Em aberto:** espelhar `valores_fora_da_regra` no DQX Studio.
- **Docs atualizadas:** trilha (fase 19) · playbook (M10, matriz, roteiro 18) · lições (L59–L61) · README · carga_diaria/README · regras/README.

## 21/11/2026

### Regras de negócio como funções do Unity Catalog, testadas por BDD (etapa 1)
- **O que mudou:** schema `pos_venda.regras` com `faixa_atraso`, `valor_multa`, `valor_juros`, `valor_total_pendente` e
  `cpf_valido` (descrição na função e nos parâmetros); 36 cenários em português (`behave`, Statement Execution API);
  `paridade.py` contra gold, silver e quarentena; schema na governança (tags `Pós-venda`, `camada = regras`, `domain`).
  Pipeline, barreira e Genie **não** mudaram.
- **Por quê:** decisão do usuário (recomendação do catálogo databricks-solutions: agentic-bdd-uc-functions); as regras
  estavam repetidas como texto SQL e o incidente I07 mostra o custo de um erro de cálculo.
- **Decisões explícitas:** dias negativos → faixa, juros e total nulos; CPF com dígitos todos iguais → inválido; multa já
  no dia do vencimento mantida (regra atual). Impacto nos dados de hoje: 0 linha.
- **Onde:** `regras/` (`funcoes.py`, `uc.py`, `features/`, `paridade.py`, `README.md`); `governanca/aplicar_semantica.py`,
  `auditar_metadados.py`, `ontologia.py` (schema `regras` como principal).
- **Conferência:** `behave` 36/36 (123 passos); paridade 100%: gold 29.893.555 linhas e silver 1.596.919, 0 divergência;
  517/517 totais da quarentena reprovados pela função; auditoria sem pendências.
- **Docs atualizadas:** trilha (fase 19) · playbook (M10, matriz, roteiro 18–19, adaptação) · lições (L56–L58) · README.

### Dado pessoal marcado também nos schemas legados
- **O que mudou:** os schemas `*_sql` e `*_ldp` recebem as tags de dado pessoal (`class.*`, `dado_pessoal`,
  `contem_dado_pessoal`, `contem_dado_sensivel`) pela função `tags_dado_pessoal`, a mesma das camadas principais; nenhuma
  outra tag (domínio, camada, certificação) vai para os legados.
- **Por quê:** decisão do usuário; a auditoria mostrou 108 colunas pessoais sem tag nos legados.
- **Onde:** `governanca/aplicar_semantica.py` (`LEGADO`, `tags_dado_pessoal`, `plano_de_tags`).
- **Conferência:** `aplicar_semantica.py --so-tags` sem erros (310 tags de coluna e 14 de tabela criadas); `information_schema`:
  152 colunas legadas com `dado_pessoal` (identificação 48, endereço 42, perfil 38, contato 18, sensível 6), 8 tabelas com
  `contem_dado_pessoal`, 6 com `contem_dado_sensivel`; auditoria: 0 PII sem tag nos 13 schemas, 0 não lidas; prontidão
  92,7 (id 3, igual à id 2).
- **Docs atualizadas:** trilha (fase 17) · playbook (M6) · lições (L55) · README · RESULTADO.md.

### Schemas legados descritos · prontidão 92,7 · auditoria em lote
- **O que mudou:** 682 colunas dos schemas `*_sql` e `*_ldp` descritas com o mesmo dicionário (6 nomes novos e o mapa
  `LEGADO` em `descricoes_colunas.py`); `aplicar_descricoes.py legado` com caminho coluna a coluna em paralelo e nova
  tentativa em `CONCURRENT_UPDATE`; `auditar_metadados.py` lê as tags em lote pelo `information_schema` e mostra
  "tags não lidas" em vez de contar falha de leitura como "sem tag".
- **Por quê:** decisão do usuário (descrever, não aposentar) para fechar a lacuna de metadados da prontidão; a auditoria
  levava 15 min e acusou 147 falsos "dado pessoal sem tag".
- **Onde:** `governanca/descricoes_colunas.py`, `governanca/aplicar_descricoes.py`, `governanca/auditar_metadados.py`.
- **Conferência:** auditoria em 28 s: principais 1.930/1.930 descritas, 380 com `dado_pessoal`, 0 PII sem tag, 0 não lidas;
  legado 682/682. Prontidão **90,5 → 92,7** (metadados 83,5 → 93,5), histórico id 2 (`avaliacao_legado_descrito.json`).
- **Lacuna aceita:** 382 colunas de objetos internos dos pipelines. **Em aberto:** 108 colunas pessoais dos legados sem tag.
- **Docs atualizadas:** trilha (fase 18) · playbook (M6) · lições (L52–L54) · README · RESULTADO.md.

### Histórico da prontidão no Lakebase
- **O que mudou:** database `ontology_readiness` no projeto Lakebase `dqx-studio-db` (branch `dqx`); recurso `lakebase-db`
  no app; app v1.5.0 reimplantado da pasta do workspace com `LAKEBASE_HOST`, `LAKEBASE_ENDPOINT_NAME` e
  `LAKEBASE_DATABASE` no `app.yaml`; scripts `implantar_app.py` (idempotente) e `avaliar.py` (rodar, historico, comparar).
- **Por quê:** pedido do usuário: sem Lakebase cada avaliação valia só para o momento em que rodava.
- **Onde:** `governanca/ontologia_readiness/`.
- **Conferência:** `/api/config` → `history_ready: true`; log "Lakebase pool ready"; avaliação de base gravada (id 1 = 90,5).
- **Docs atualizadas:** playbook (M9) · lições (L49–L51) · RESULTADO.md.

### Tags padrão de domínio e responsável · prontidão 90,5
- **O que mudou:** governed tags `domain` (`pos_venda`), `subject_area` (`cobranca`, `carteira`, `qualidade`) e `data_owner`
  (`financeiro_pos_venda`), ao lado da tag "Pós-venda" do Discover; `aplicar_tag` espera e repete quando o valor da política
  ainda não propagou.
- **Por quê:** a lacuna de domínios (0) do genie-ontology-readiness, que só lê chaves padrão.
- **Onde:** `governanca/ontologia.py` (`DOMINIO_PADRAO`, `RESPONSAVEL`, `TAG_DOMINIO_PADRAO`, `VALORES_DOMINIO_PADRAO`),
  `governanca/aplicar_semantica.py` (plano de tags, políticas e `aplicar_tag`).
- **Conferência:** `information_schema`: `domain` em 7 schemas e 57 tabelas, `data_owner` em 57, `subject_area` em 48
  (17/16/15); segunda execução sem erros. Prontidão **81,3 → 90,5 (Optimized)**, domínios 0 → 92
  (`avaliacao_pos_venda_3.json`).
- **Lacuna aceita:** 3 dos 10 objetos mais acessados sem certificação (bronze bruto e 2 views de janela do DQX), de propósito.
- **Docs atualizadas:** trilha (fase 18) · playbook (M6, M9, adaptação) · lições (L47, L48) · README · RESULTADO.md.

### Prontidão para a Genie Ontology (genie-ontology-readiness v1.5.0)
- **O que mudou:** app `genie-ontology-readiness` instalado direto do Git (sem Lakebase); leitura no catálogo `pos_venda`
  para o app; escopo de usuário `sql` ligado; espaços Genie compartilhados com o app (CAN_READ). Grants em `system` negados
  (Free Edition); `main` e `workspace` não concedidos de propósito.
- **Resultado:** nota 61,1 só com o app e **81,3 (Established)** com a identidade do usuário. Lacunas: domínios e
  responsáveis (0), métricas (76, cresce com a quantidade de metric views) e metadados (83,5, por causa dos schemas legados).
- **Onde:** `governanca/ontologia_readiness/RESULTADO.md` e as respostas JSON.
- **Pendente:** decidir tags de domínio/responsável (resolvido na entrada acima) e o destino dos schemas legados.
- **Docs atualizadas:** trilha (fase 18) · lições (L46).

### Dados pessoais marcados por tag, sem máscara
- **Decisão:** não mascarar CPF, RG, nome, contato e endereço, porque a validação de qualidade precisa dos valores reais;
  marcar onde estão os dados pessoais.
- **O que mudou:** governed tags `dado_pessoal` (identificacao, contato, endereco, perfil, sensivel), `contem_dado_pessoal`
  e `contem_dado_sensivel` (valor `sim`), derivadas da classificação técnica `class.*`.
- **Onde:** `governanca/ontologia.py` (`TAG_DADO_PESSOAL`, `CATEGORIA_DADO_PESSOAL`), `governanca/aplicar_semantica.py`
  (plano de tags e `garantir_valores_tag`).
- **Conferência:** 380 colunas marcadas (identificação 123, endereço 106, perfil 91, contato 45, sensível 15); 18 tabelas com
  `contem_dado_pessoal`, 15 com `contem_dado_sensivel`; nenhuma coluna classificada sem `dado_pessoal`; reaplicação sem erros.
- **Docs atualizadas:** trilha (fase 17) · playbook (M6) · lições (L45).

### DQX Studio agendado junto com a carga diária
- **O que mudou:** 12 tabelas monitoradas agendadas para 06:30 (America/Sao_Paulo), `dq_only`, todas as linhas, **pausadas**;
  comandos `agendar`, `ligar`, `pausar` e `agenda` em `registro_studio.py`; agendamento antigo `pos_venda_janela_diaria`
  removido (configuração em `dqx_studio/regras/resultados/`); tarefa `ligar_dqx_studio` no fim do job; ROTEIRO
  ("Ligar em produção") atualizado.
- **Por quê:** avaliação de qualidade contínua, sem rodar script; o agendador só dispara com o app ligado, e o app para após 24 h.
- **Onde:** `dqx_studio/regras/registro_studio.py`, `carga_diaria/gerar_carga.py`, `carga_diaria/resources/carga_diaria.job.yml`.
- **Conferência:** preflight de permissões sem pendências; disparo real na `dim_data` às 19:58 UTC (`scheduled`, SUCCESS,
  5.844 linhas, 0 erros), depois devolvida para 06:30 e pausada; tarefa do job testada com o app ligado
  (`ACTIVE -> ACTIVE`) e parado (`STOPPED -> ACTIVE`); job implantado com 6 tarefas e agenda PAUSED.
- **Docs atualizadas:** trilha (fase 16) · playbook (M5, matriz, roteiro 16–17) · lições (L43, L44) · ROTEIRO.

### cliente_id fora também da entidade Cliente
- **O que mudou:** `cliente_id` saiu de `ontologia.cliente`; a relação "Cliente possui Apólice" passou a usar `cliente_sk`.
- **Por quê:** decisão do usuário, pela coerência da camada (sem identificadores pessoais). O `cliente_id` é o código que
  circula fora do Databricks e facilita cruzar bases; dentro da ontologia as ligações usam `cliente_sk`. Nenhuma consulta
  da Genie nem painel usava o campo.
- **Onde:** `governanca/gerar_ontologia_sql.py` (view `cliente` e `RELACOES`).
- **Conferência:** view recriada com `garantir_view(..., ddl=...)`: 5/5 tags e Wiki devolvidas; nenhum `cliente_id` no schema
  `ontologia`; `auditar_metadados.py` 1.930/1.930 e 0 PII sem tag.
- **Docs atualizadas:** trilha (fase 15) · README (situação).

### Ontologia sem identificadores pessoais
- **O que mudou:** `cliente_id` saiu das views `ontologia.pendencia` e `ontologia.pagamento`; `garantir_view` ganhou o
  parâmetro `ddl` (recria com o DDL completo, que traz a descrição das colunas); exclusão da coluna tirada do `genie.py`;
  Page "Cliente" liga pendências pelo `cliente_sk`.
- **Por quê:** a camada de ontologia promete não ter identificadores pessoais (achado da avaliação da Genie).
- **Onde:** `governanca/gerar_ontologia_sql.py`, `governanca/genie.py`, `governanca/ontologia.py`, `carga_diaria/views_preservadas.py`.
- **Conferência:** `cliente_id` só em `ontologia.cliente`; 5 tags e Wiki publicada nas duas views; `genie.py avaliar` 27/27;
  `auditar_metadados.py` 1.931/1.931.
- **Pendente (resolvido na entrada acima):** decidir se `ontologia.cliente` mantém `cliente_id`.
- **Docs atualizadas:** trilha (fase 15) · playbook (M6) · lições (L26, L42).

## 20/11/2026

### Documentação de aprendizagem e playbook
- **O que mudou:** pasta `docs/` com trilha, playbook, lições, este CHANGELOG e inventário gerado por script.
- **Onde:** `pos_venda/docs/`.

### Metadados resilientes e cobertura de 100%
- **O que mudou:** `carga_diaria/views_preservadas.py` (`garantir_view`) usado pelo notebook 25, pelo replay e pelo painel de
  qualidade; 89 descrições nas views `v_painel_*`; filtro das execuções do Registro na view do painel de qualidade.
- **Por quê:** o job recriava 9 views por dia e apagava tags, tags de coluna e Wikis; o painel mostrava uma "semana 6".
- **Conferência:** `auditar_metadados.py` → 1.933/1.933 colunas principais descritas; `aplicar_e_testar.py` → tudo certo;
  9/9 views do job "igual"; job implantado e PAUSED.
- **Docs atualizadas:** trilha (fase 14) · playbook (M6) · lições (L20–L23).

### Avaliação independente da Genie
- **O que mudou:** genie-best-practices-agent em modo offline + avaliação oficial; descrições nos 87 campos das metric views;
  meses, semanas e anos como `date`; gabaritos atualizados; descrição de `Semana` e exemplo filtrando por `Dia`.
- **Conferência:** Genie Eval 13/13 e 14/14; `genie.py avaliar` 27/27.
- **Docs atualizadas:** trilha (fase 13) · lições (L04, L05, L32, L36, L37, L41).

### Painéis financeiros com fechamento, variação mensal e acumulado
- **O que mudou:** datasets `ds_carteira_mes` e `ds_recuperacao_mes`; segunda linha de KPIs da Diretoria; tabelas mensais no
  Analista; Ato 10 no ROTEIRO.
- **Conferência:** 9/9 widgets novos executados; painéis publicados.
- **Docs atualizadas:** trilha (fase 12) · lições (L27, L38).

### Padrões de metric view (uc-semantics-patterns)
- **O que mudou:** saldo de fechamento e de início, mês anterior e variação mensal, acumulado no mês e no ano, ranking.
- **Conferência:** 64/64 combinações produto × mês iguais ao SQL manual; Genie 27/27.
- **Docs atualizadas:** trilha (fase 12) · lições (L27–L31).

### Catálogo databricks-solutions
- **O que mudou:** 147 repositórios avaliados para o projeto; página publicada; `referencias/databricks_solutions/`.

## 19/11/2026

### Registro de Regras e tabelas monitoradas no DQX Studio
- **O que mudou:** 69 modelos, 12 tabelas monitoradas, 194 checagens aprovadas; recálculo das notas.
- **Docs atualizadas:** trilha (fase 7) · lições (L15–L17).

### Painéis de KPIs financeiros (Diretoria e Analista)
- **O que mudou:** bundle `paineis_financeiros` com 2 painéis sobre as metric views e link para a Genie.

### Correção do DQX Studio (Lakebase)
- **O que mudou:** endpoint Lakebase religado (`spec.disabled=false`) e app reiniciado.
- **Docs atualizadas:** lições (L19).

### Genie para o analista e o diretor financeiro
- **O que mudou:** 2 espaços com instruções, exemplos e perguntas de avaliação, validados no warehouse.

### Governança semântica e ontologia
- **O que mudou:** auditoria de metadados; descrições; governed tags; domínio Pós-venda com 3 subdomínios; 18 Pages; 51 Wikis;
  classificação LGPD; certificação; schema `ontologia` com 10 entidades e 4 metric views.

### Painel de qualidade e roteiro de demonstração
- **O que mudou:** 6 views `v_painel_*`, painel "pos_venda · Qualidade de dados", ROTEIRO em atos.

### Ciclos de incidentes, janelas e replay no DQX Studio
- **O que mudou:** regras por código; 5 semanas simuladas com incidentes; views `v_*_janela` e replay com todas as linhas.
- **Docs atualizadas:** lições (L12–L14, L18).

## 18/11/2026

### DQX Studio instalado
- **O que mudou:** app pelo bundle oficial com patch para o warehouse existente; estado no Lakebase.

### Carga diária incremental com histórico
- **O que mudou:** bundle `carga_diaria`: eventos no bronze, silver SCD1/SCD2 com Auto CDC, dimensões e fato snapshot diária com PK/FK.

### Medalhão em duas versões
- **O que mudou:** bundle `medalhao` com notebooks SQL e Lakeflow gerados por `gerar_sql.py` (hoje legado).

### Dados sintéticos
- **O que mudou:** one-table com 500.000 parcelas e defeitos injetados (`01_gerar_one_table.py`).

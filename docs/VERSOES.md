# Versões · pos_venda

Uma versão é uma tag anotada `vX.Y.Z` num commit do `main` e uma release no GitHub com as notas desta página. O
[CHANGELOG](CHANGELOG.md) continua registrando cada mudança. Esta página registra só o que cada versão promete, o que
estava implantado no workspace e o que ficou sem verificar.

- **Maior** (`X`): muda o que quem reaplica usa, como o contrato da gold, o layout dos bundles ou o spec.
- **Menor** (`Y`): prática nova, bloco novo ou deploy que fecha uma pendência.
- **Correção** (`Z`): conserto sem mudar o que já foi prometido.

O loop noturno continua fazendo commit direto no `main`. A tag marca um commit e não muda com ele.

## Como fechar uma versão

1. Pôr em dia o [quadro testado × falta testar](09_TESTADO_E_PENDENTE.md) e a tabela "Situação" de
   [docs/README.md](README.md).
2. Rodar o que o CI roda, sem rede: `python3 docs/validar_docs.py`, os `testar` da etapa de verificações do
   `.github/workflows/ci.yml` e `python3 governanca/apelidos.py verificar`.
3. Conferir o que está implantado, só pela API:
   - `python3 governanca/paineis.py api` (deriva dos painéis);
   - `python3 governanca/tags_obrigatorias.py inventario` (tags dos jobs e pipelines);
   - o commit do último deploy de cada bundle, no `metadata.json` do estado do bundle no workspace.
4. Escrever a seção da versão aqui e a entrada no CHANGELOG. Depois, commit e push, e esperar o CI verde.
5. Criar a tag anotada e a release, com o texto da seção da versão. Commit, push, tag e release pedem o sim do dono.

## v1.20.0 · 01/01/2027 · a migração do Power BI que se parece com o original

Versão menor sobre a v1.19.1. É a versão do [teste externo](../specs/harness/ROTEIRO_TRABALHO.md), que decide se a `v2.0.0` pode sair.

### O que entrou

- **Relatório migrado mais fiel ao Power BI:** mais fórmulas traduzidas, filtro nos dois sentidos, filtros combinados, período escolhido na tela, matriz com subtotal que
  abre e fecha, campos extras na dica, botões do original e clique num item que filtra os outros visuais.
- **Visual novo:** estilo moderno e modo escuro no relatório migrado, e uma galeria de modelos de relatório animados para os painéis.
- **Mapa do modelo:** `migrar.py mapa` desenha as tabelas e relações do Power BI e diz quais existem no Unity Catalog.
- **Vários relatórios:** `migrar.py proximo` diz onde cada um está, e há um [guia para o Copilot](../powerbi_migracao/FLUXO_COPILOT.md).
- **Teste externo:** o roteiro diz o que fazer com o shell do Copilot bloqueado e como rodar com e sem hooks.
- **Documentação:** README com fluxos animados e índice, uma apresentação única do projeto e a licença MIT.

### O que foi corrigido

- SQL longo no Windows, e busca de dados que continua de onde parou.
- Painéis: nome do banco tratado como texto, mês em ordem e total só do que se soma.
- Dois testes que falhavam de vez em quando no GitHub (L170).

### Atenção ao atualizar

- Relatório já lido volta para a etapa de leitura, porque o programa da migração mudou. O `migrar.py proximo` avisa.
- Painel HTML já gerado continua com os defeitos até ser desenhado de novo.

### O que mudou no workspace

- Nenhum deploy faz parte desta versão. O app `painel-carteira` no ar segue com o código anterior.

### Como foi conferida

- Sem rede, em 01/01: 73 de 73 testes e 818 de 818 mutantes pegos, no Mac.
- A tag só é criada depois do CI verde no commit dela, no Linux e no Windows.

### Limitações conhecidas

- Nenhum número foi comparado com um Power BI real nesta versão. As consultas novas rodaram no DuckDB, com dado fictício, e não no Databricks.
- As telas novas do React não foram vistas num navegador.
- O Copilot não foi provado seguindo o fluxo do começo ao fim, nem os modos com e sem hooks no Windows.
- Continuam valendo as da v1.19.0.

## v1.19.1 · 27/12/2026 · o slide diz com que filtro o número foi calculado

Correção sobre a v1.19.0. É a versão do [teste externo](../specs/harness/ROTEIRO_TRABALHO.md), que decide se a `v2.0.0` pode sair.

### O que foi corrigido

- **Filtro e período:** o slide de um relatório migrado mostra o total, sem filtro de tela. Se o Power BI foi salvo com um filtro, a tela dele abre em outro número. O rodapé de
  cada slide agora diz isso, com o filtro salvo e o período usado.
- **Lista de fontes:** com muitas tabelas, ela passava do tamanho do slide. Agora se divide.

### O que mudou no workspace

- Nada.

### Como foi conferida

- Sem rede, em 27/12: 70 de 70 testes e 647 de 647 mutantes pegos, no Mac; 105 slides de quatro modelos medidos no navegador.
- A tag só é criada depois do CI verde no commit dela, no Linux e no Windows.

### Limitações conhecidas

- Continuam valendo as da v1.19.0.

## v1.19.0 · 27/12/2026 · do relatório migrado à apresentação

Versão menor sobre a v1.18.2, pedida pelo dono antes do [teste externo](../specs/harness/ROTEIRO_TRABALHO.md). A v1.19.1 tomou o lugar dela no teste.

### O que entra

| Novidade | O que faz | Onde |
|---|---|---|
| Relatório migrado vira apresentação | `migrar.py apresentar` leva os números já consultados aos slides, sem consulta nova; número reprovado na homologação é recusado, e o não homologado sai com aviso em cada slide | [guia](../powerbi_migracao/README.md#do-relatório-à-apresentação) |
| Fábrica ligada aos painéis | as tarefas de painel e de fechamento citam o painel HTML, o relatório migrado e a apresentação | [passo a passo](../specs/aplicar-base-bruta/PASSO_A_PASSO.md) |
| Prova automática | quatro tarefas do modelo de base bruta passam a ter comando que a fábrica roda e confere | `governanca/fabrica.py` |

### O que foi corrigido

- **Trava do Copilot:** o comando que gasta cota pede o sim também quando as opções vêm antes dele.

### O que mudou no workspace

- Nada.

### Como foi conferida

- Sem rede, em 27/12: 70 de 70 testes e 645 de 645 mutantes pegos, no Mac; os dois relatórios do projeto levados, com dado fictício, até a apresentação conferida.
- A tag só é criada depois do CI verde no commit dela, no Linux e no Windows.

### Limitações conhecidas

- A apresentação de um relatório migrado foi provada só com dado fictício, e só pelo comando: a tela do estúdio ainda não a oferece.
- Dispersão, colunas 100% e gráfico com duas unidades não viram slide; o comando diz quais ficaram de fora.
- As outras tarefas sem gate do modelo de base bruta seguem `UNPROVEN`: dependem do Databricks ou da pessoa.
- Continuam valendo as limitações da v1.18.2, menos as duas resolvidas aqui.

## v1.18.2 · 26/12/2026 · nada gasta cota sem perguntar

Correção sobre a v1.18.1, a partir da [reavaliação independente](../analise_independente/rodada_2026-12-26/TRIAGEM.md#reavaliação-da-v1181). A v1.19.0 tomou
o lugar dela no teste externo.

### O que foi corrigido

- **Trava do Copilot:** `migrar.py recortes`, `migrar.py homologar`, `cenario.py detectar`, `genie.py criar` e `linhagem_base.py comparar --executar` rodavam sem perguntar.
  Agora pedem o sim, assim como `mudar.py desfazer`, que escreve no projeto do Power BI.
- **Pergunta à toa:** as conferências de `mudar.py` e de `apresentacao.py`, que só leem arquivos, não interrompem mais.
- **Comando novo não escapa:** se um guia citar um comando que a trava não conhece, o CI reprova.
- **Fechamento:** todas as skills mandam fechar com o Outcome Brief.

### O que mudou no workspace

- Nada.

### Como foi conferida

- Sem rede, em 26/12: 70 de 70 testes e 630 de 630 mutantes pegos, no Mac; os dois relatórios do projeto migrados com dado fictício, sem visual de fora.
- A tag só é criada depois do CI verde no commit dela, no Linux e no Windows.

### Limitações conhecidas

- A trava foi testada pelo código, não no Copilot com estes comandos. Ela não vale no Codex nem no Claude Code, onde contam as instruções.
- A trava lê o texto do comando. Um script que chama outro por dentro passa.
- `fabrica.py evidencia` responde `UNPROVEN` nas 33 tarefas sem gate do modelo de base bruta: o resultado escrito continua sendo a prova.
- Um relatório migrado ainda não vira apresentação.
- Continuam valendo as limitações da v1.18.1.

## v1.18.1 · 26/12/2026 · as travas valem também fora da tela

**Trocada pela v1.18.2 no mesmo dia.** Correção sobre a v1.18.0, que não deve mais ser usada: uma [revisão independente](../analise_independente/rodada_2026-12-26/TRIAGEM.md) achou, no mesmo dia, três
defeitos que já vinham de versões anteriores.

### O que foi corrigido

- **Dado pessoal no HTML:** colunas como `cliente_nome`, `corretor_nome`, `cep` e `logradouro` iam para o HTML da migração, e a checagem do painel HTML não reclamava. A
  migração, o painel e o estúdio usam agora uma regra só. **Quem distribuiu um HTML gerado até a v1.18.0 deve conferir o arquivo e gerar outro.**
- **Mudar o Power BI pelo comando:** `mudar.py aplicar` aceitava o agente como aprovador e uma mudança com a regressão reprovada. Agora refaz a regressão antes de gravar,
  recusa os dois casos e pede `--ciente` quando nem tudo foi comparado. Se um arquivo estiver preso, o projeto volta ao que era.
- **Vários relatórios de uma vez:** dois arquivos com nomes longos e o mesmo começo recebiam o mesmo apelido, e um apagava o resultado do outro. **Quem usou o lote deve conferir
  se há apelido repetido no `LOTE.md` e rodar de novo.**
- Arquivo `.PBIP` em maiúsculas abre no comando, na migração e no lote.
- O HTML avisa quando, no Power BI, cada pessoa via só a sua parte.

### O que muda para quem usa

- Mais visuais podem sair do HTML por mostrarem nome ou endereço de pessoas. Eles continuam no React e no AI/BI, com a permissão de cada um.
- `mudar.py aplicar` pode pedir `--ciente`.

### O que mudou no workspace

- Nada.

### Como foi conferida

- Sem rede, em 26/12: 70 de 70 testes no Mac; as contraprovas da revisão deixaram de reproduzir os três defeitos.
- Mutantes: 623 de 623 pegos, no Mac.
- A tag só é criada depois do CI verde no commit dela, no Linux e no Windows.

### Limitações conhecidas

- A trava de dado pessoal lê o nome da coluna e o da tabela. Um nome que não avisa, como `campo_1`, passa.
- O arquivo preso pelo Power BI Desktop foi só simulado.
- O nome de quem aprova é um registro, não uma assinatura.
- Continuam valendo as limitações da v1.18.0: nenhum relatório real migrado do começo ao fim, e nada provado no Power BI Desktop, no Copilot ou numa máquina de empresa.

## v1.18.0 · 26/12/2026 · a migração do Power BI que não aprova o que ninguém conferiu

**Trocada pela v1.18.1 no mesmo dia**, por defeitos que não estavam nestas notas. Versão menor sobre a v1.17.0. Junta o que entrou de 23 a 26/12: a migração compara período, filtros e desenho com o original, o projeto funciona numa máquina
Windows do GitHub e as brechas achadas por uma revisão independente foram fechadas. Sai **antes** do [teste externo](../specs/harness/ROTEIRO_TRABALHO.md),
por decisão do dono; é o resultado dele que decide se a `v2.0.0` pode sair.

### O que entra

| Novidade | O que faz | Onde |
|---|---|---|
| Período do original | o relatório migrado abre e é comparado no período salvo no filtro de datas do Power BI | [migração](../powerbi_migracao/README.md) |
| Comparação em vários recortes | além da tela inicial, `migrar.py recortes` e `homologar` comparam filtros, meses e uma combinação; pelo arquivo, os valores se digitam na tela do estúdio | [migração](../powerbi_migracao/README.md) |
| Aparência do original | HTML e React usam as cores, as fontes e as posições do arquivo; `migrar.py layout` confere o desenho pelo arquivo e, com uma foto do original, pela imagem | [migração](../powerbi_migracao/README.md) |
| `.pbix` e `.pbit` viram projeto | `converter.py` monta um projeto `.pbip` com o modelo em TMDL, para mudar por código | [MUDAR](../powerbi_migracao/MUDAR.md) |
| Melhorias com aprovação | cada achado tem situação e quem aprovou; a releitura da origem diz se foi resolvido | [migração](../powerbi_migracao/README.md) |
| Tela guiada | o estúdio começa com seis caminhos em palavras simples e explica cada decisão | [manual do estúdio](../paineis_html/MANUAL.md) |
| Ensaio no Windows | a cada push, o CI ensaia o roteiro do teste numa máquina Windows, com dado fictício | `.github/workflows/windows.yml` |

### O que foi corrigido

- **Aprovação falsa na migração, até a v1.17.0:** pela planilha, um relatório podia sair `HOMOLOGADO` com valor que ninguém preencheu ou com linha apagada. Agora
  falta de conferência impede a aprovação. **Quem aprovou uma migração pela planilha deve atualizar, rodar `consultar` e homologar de novo.**
- **Dado pessoal no HTML da migração:** medida, filtro ou coluna renomeada podia levar CPF, e-mail ou código de cliente ao arquivo. As formas achadas na revisão são
  barradas. **Quem distribuiu um HTML gerado pela migração até a v1.17.0 deve conferir o arquivo e gerar outro.**
- A regressão reprova a fórmula trocada sem pedido que deixou de calcular, e `IFERROR`, `HASONEVALUE` e `SELECTEDVALUE` tratam o vazio como o DAX.
- A sugestão de apresentação também recusa dado com linha repetida.
- No Windows, 10 de 70 testes falhavam, por causa de caminhos e de arquivos temporários (L168).

### O que mudou no workspace

- Nada: nenhum bundle, painel ou tabela mudou, e nenhum deploy foi feito.

### Como foi conferida

- Sem rede, em 26/12: 70 de 70 testes no Mac, no Linux e no Windows do GitHub, e todos os mutantes pegos no Linux.
- No Windows, com dado fictício: preparação da máquina, migração de um relatório e uma mudança de indicador aplicada e desfeita, com os arquivos de volta iguais.
- Só pela API, em 26/12: os 9 painéis publicados, sem erro nem aviso.
- A tag só é criada depois do CI verde no commit dela, no Linux e no Windows.

### Limitações conhecidas

- **Nenhum relatório real foi migrado do começo ao fim com os dados do Databricks.** A comparação com o Power BI pelo link só rodou com respostas simuladas.
- Não foram provados: o projeto mudado ou convertido aberto no Power BI Desktop, um `.pbix` real no Windows, o Copilot, o app React compilado com o layout novo e
  uma máquina com os bloqueios da empresa.
- A comparação de imagem só foi testada com casos fictícios, e o relatório lido pelo link vem sem as imagens.
- Mudar o Power BI por código não cria página, tabela, coluna nem relação, e não publica.
- A regressão usa dado fictício: mostra o que a mudança alcança, não se o valor está certo.

## v1.17.0 · 23/12/2026 · saber o que mais mudou no Power BI

Versão menor sobre a v1.16.0, preparada para o [teste externo](../specs/harness/ROTEIRO_TRABALHO.md); a v1.18.0 tomou o lugar dela. Mudar um indicador por código
agora mostra o que mais mudou, e linha repetida não vira mais total errado. **O resultado do teste decide se a `v2.0.0` pode sair.**

### O que entra

| Novidade | O que faz | Onde |
|---|---|---|
| Regressão do Power BI | `mudar.py regressao` compara, com o mesmo dado fictício, os números de todos os relatórios da pasta antes e depois, e reprova o que mudou sem ninguém pedir; também compara duas pastas, para mudança feita no Power BI Desktop | [MUDAR](../powerbi_migracao/MUDAR.md) |
| Classe de cada diferença | a homologação e a comparação com o que já existe dizem de quem é a diferença; a sem explicação bloqueia, e só o dono classifica um defeito na origem ou no antigo | `governanca/classes_diferenca.py` |
| Históricos em partes | `exportar_historicos.py exportar` aceita uma data e divide o lote acima de 1 MB | [históricos](../historicos/README.md) |

### O que foi corrigido

- Uma linha repetida no dado inflava o total no painel HTML e nas apresentações, a ponto de uma queda virar conquista. A regra H16 recusa o dado e diz qual linha
  se repete. **O defeito existe até a v1.16.0:** quem gera painel ou apresentação deve atualizar.

### O que mudou no workspace

- As visões `v_fechamento_mensal` e `v_fechamento_diferencas` receberam o selo de certificadas, no loop noturno de 23/12. Nenhum bundle foi implantado.

### Como foi conferida

- Sem rede, em 23/12: `mudar.py testar` 108 de 108 e, na regressão, 27 de 27; `painel_html.py testar` 79 de 79; `apresentacao.py testar` 48 de 48.
- Mutantes pegos: 18 de 18 na regressão, 36 de 36 na mudança do Power BI, 9 de 9 na linha repetida e 21 de 21 nas apresentações.
- Só pela API: os 9 painéis publicados, sem erro nem aviso.
- A tag só é criada depois do CI verde no commit dela.

### Limitações conhecidas

- A regressão usa dado fictício: mostra o que a mudança alcança, não se o valor está certo. Não rodou num projeto real.
- O app React consulta na hora e não passa pela H16.
- A classe da diferença não foi vista num relatório de verdade.
- Criar página nova no Power BI por código não existe.
- Continuam valendo as limitações da v1.16.0: nada foi provado no Power BI Desktop, no Windows, no Copilot nem no Codex.

## v1.16.0 · 23/12/2026 · mudar o Power BI por código

Versão menor sobre a v1.15.1, preparada para o [teste externo](../specs/harness/ROTEIRO_TRABALHO.md); a v1.17.0 tomou o lugar dela. Quem continua no Power BI agora muda os
indicadores por código, com regras, aprovação e volta atrás. **O resultado do teste decide se a `v2.0.0` pode sair.**

### O que entra

| Novidade | O que faz | Onde |
|---|---|---|
| Skill `/mudar-powerbi` | cria, altera ou renomeia uma medida num projeto `.pbip` e a põe em cartão, gráfico ou tabela; mostra a diferença, só aplica com o nome de quem aprovou, e desfaz | [MUDAR](../powerbi_migracao/MUDAR.md) |
| Regras M01 a M23 | barram fórmula com erro, nome repetido, divisão sem proteção, indicador sem dono e qualquer mudança além do pedido | `powerbi_migracao/mudar.py` |
| Parte 3B do roteiro | uma medida criada por código, aberta no Power BI Desktop, com o valor certo já conhecido | [roteiro](../specs/harness/ROTEIRO_TRABALHO.md) |

### O que foi corrigido

- No painel HTML e no app React, o cartão que soma avisa quando falta uma linha. Era uma limitação conhecida da v1.15.1.

### O que mudou no workspace

Nada foi implantado.

### Como foi conferida

- Sem rede, em 23/12: `mudar.py testar` 108 de 108, 36 de 36 mutantes pegos e a verificação do loop (`noturno.py checar`) sem falha.
- O projeto fictício, com gráficos, tabela e medida renomeada, passou nos esquemas oficiais da Microsoft (109 arquivos).
- Os comandos da parte 3B rodaram numa cópia do projeto fictício, fora do Windows.
- A tag só é criada depois do CI verde no commit dela.

### Limitações conhecidas

- Nenhum projeto mudado por código foi aberto no Power BI Desktop: é o que a parte 3B prova.
- A skill não rodou no Copilot nem no Codex. O roteiro não rodou no Windows.
- Não publica no Power BI, não cria coluna nem relação, não renomeia coluna e não faz pizza, mapa nem gráfico combinado.
- Relatório ou Excel ligado ao modelo, mas fora da pasta, não é corrigido ao renomear; o código só avisa.
- Continuam valendo as outras limitações da v1.15.1, menos a do cartão que soma.

## v1.15.1 · 22/12/2026 · as apresentações não tratam total parcial como total

Versão de correção sobre a v1.15.0, e a que deve ir para o [teste externo](../specs/harness/ROTEIRO_TRABALHO.md). Corrige os dois defeitos que a
[revisão de 22/12](../analise_independente/rodada_2026-12-22/README.md) achou nas apresentações, presentes desde a v1.14.0.

### O que muda

| Defeito | Correção | Onde |
|---|---|---|
| Sem o valor de uma categoria no mês, a soma parcial saía como total e podia anunciar uma queda que não houve | o total não é calculado, os slides dizem o que falta, e conquista e alerta são recusados (A07) se a falta está no último período ou no anterior | `paineis_html/apresentacao.py` |
| O `conferir` aprovava a pasta com o índice quebrado ou ausente | reprova nos dois casos | `paineis_html/apresentacao.py` |

### O que mudou no workspace

Nada foi implantado.

### Como foi conferida

- Sem rede, em 22/12: `apresentacao.py testar` 46 de 46, 20 de 20 mutantes pegos (11 novos) e a verificação do loop (`noturno.py checar`) sem falha.
- A contraprova da revisão, que anunciava uma queda de 40,7%, agora é recusada; com os dados completos, a queda segue em 9,2%.
- A tag só foi criada depois do CI verde no commit dela.

### Limitações conhecidas

- As apresentações não rodaram com dado real, e o PDF impresso não foi visto.
- No painel HTML, de onde saem as apresentações, o cartão que soma ainda não avisa quando falta uma linha; com valor nulo, o painel para com erro.
- Categoria que deixou de existir conta como ausente até a consulta trazer 0.
- Continuam valendo as outras limitações da v1.15.0, como a esteira que ainda não rodou num Azure DevOps.

## v1.15.0 · 22/12/2026 · modelo de esteira para o Azure DevOps

Versão menor sobre a v1.14.1, com uma novidade: um modelo para levar um projeto do Databricks de dev à produção pelo Azure DevOps. É a versão para o
[teste externo](../specs/harness/ROTEIRO_TRABALHO.md), que ganhou uma pergunta sobre ambientes e aprovação.

### O que entra

| Mudança | Resultado | Onde |
|---|---|---|
| Esteira com quatro estágios | conferência, dev, homologação e produção; produção só com tag `v*` saída do `main` e aprovação no portal | [guia](../devops/azure_devops/README.md) |
| Login sem senha guardada | uma conexão de serviço por ambiente | `devops/azure_devops/implantar.yml` |
| Bundle modelo | três ambientes, sem endereço fixo, com um job de conferência depois do deploy | `devops/azure_devops/modelo/` |
| Travas conferidas | regras D01 a D11, no primeiro estágio da esteira e no CI | `devops/azure_devops/conferir.py` |

### O que mudou no workspace

Nada foi implantado.

### Como foi conferida

- Sem rede, em 22/12: `conferir.py testar` 27 de 27, com 21 travas tiradas uma a uma, e a verificação do loop (`noturno.py checar`) sem falha.
- O bundle modelo passou no `databricks bundle validate --strict` em dev, hml e prd, sem deploy.
- A tag só foi criada depois do CI verde no commit dela.

### Limitações conhecidas

- A esteira ainda não rodou num Azure DevOps: conexão, aprovação, controle de ramo com tag, deploy e volta à versão anterior.
- O modelo supõe o Azure Databricks; em outra nuvem, o login muda, como diz o guia.
- Voltar à versão anterior não volta dado.
- As apresentações têm dois defeitos abertos, achados na [revisão de 22/12](../analise_independente/rodada_2026-12-22/README.md): se falta o valor de uma
  categoria, a soma parcial sai como total do mês e pode anunciar uma queda que não houve (prioridade alta); e o `conferir` aprova índice quebrado ou ausente.
  Até o conserto, confira se nenhum valor do mês está vazio antes de apresentar.
- Continuam valendo as limitações da v1.14.1, da v1.14.0 e da v1.13.0.

## v1.14.1 · 22/12/2026 · dois defeitos do aceite corrigidos

Versão de correção sobre a v1.14.0, e a que deve ir para o [teste externo](../specs/harness/ROTEIRO_TRABALHO.md). A
[revisão de 20/12](../analise_independente/rodada_2026-12-20/README.md) achou dois defeitos de prioridade alta no aceite. Eles existiam na
v1.13.0 e na v1.14.0, e as notas dessas versões não os citaram.

### O que muda

| Defeito | Correção | Onde |
|---|---|---|
| A fábrica mantinha o `PASS` depois que o comando da verificação mudava | a tarefa bloqueia até rodar a prova nova | `governanca/fabrica.py` |
| O fechamento (E9) aceitava contagem impossível, como 2 reprovações em 1 linha avaliada | a contagem não mede qualidade e reprova o `checar` | `governanca/antes_depois.py` |

### O que mudou no workspace

Nada foi implantado.

### Como foi conferida

- Sem rede, em 22/12: `fabrica.py testar` 54 de 54, `antes_depois.py testar` 37 de 37, `integracao.py testar` 15 de 15, 7 mutantes novos, todos
  pegos, e a verificação do loop (`noturno.py checar`) sem falha. As contraprovas da revisão deixaram de passar.
- A tag só foi criada depois do CI verde no commit dela.

### Limitações conhecidas

- A correção não rodou em base real.
- A prova da fábrica não percebe quando muda só o código do script que o comando chama; o commit gravado nela permite conferir.
- Continuam valendo as limitações da v1.14.0 e da v1.13.0.

## v1.14.0 · 22/12/2026 · apresentações com os números do painel

Versão menor sobre a v1.13.0, com uma novidade só: gerar a apresentação a partir de um painel já pronto. O
[roteiro do teste externo](../specs/harness/ROTEIRO_TRABALHO.md) não mudou, e o resultado dele continua decidindo a `v2.0.0`.

### O que entra

| Mudança | Resultado | Onde |
|---|---|---|
| Seis modelos de apresentação | executiva, mista, técnica, conquista, alerta e acompanhamento, sem nova consulta ao Databricks | `paineis_html/apresentacao.py`, [README dos painéis](../paineis_html/README.md) |
| Sugestão de indicador | marca os fora do padrão, indica um para defender e um para alertar, e pergunta qual a pessoa quer | `apresentacao.py sugerir` |
| Travas da mensagem | recusa exaltar o que piorou, meta não batida ou sem fonte, e número escrito na fala | regras A01 a A06 |

### O que mudou no workspace

Nada foi implantado.

### Como foi conferida

- Sem rede, em 22/12: `apresentacao.py testar` 28 de 28, 9 mutantes novos, todos pegos, e a verificação do loop (`noturno.py checar`) sem falha.
- Slides de quatro dos seis modelos vistos no navegador, com dados fictícios.
- A tag só foi criada depois do CI verde no commit dela.

### Limitações conhecidas

- As apresentações não rodaram com dado real, e o PDF impresso não foi visto.
- Não há botão no estúdio nem saída em PowerPoint: o arquivo é HTML.
- A apresentação mostra que o número mudou, não a causa. A causa entra como fala de quem apresenta, marcada assim no slide.
- Continuam valendo as limitações da v1.13.0.

## v1.13.0 · 22/12/2026 · pronta para o teste externo

Versão menor sobre a v1.12.0. É a versão para rodar em outra máquina: a máquina se prepara com um comando, o teste tem um roteiro com
critério de aprovação em cada parte, e a migração do Power BI entende relatórios maiores. Os painéis ganharam cinco formas novas
de gráfico. **O resultado do teste externo decide se a `v2.0.0` pode sair.**

### O que entra

| Mudança | Resultado | Onde |
|---|---|---|
| Roteiro do teste externo | passo a passo, do que perguntar à empresa até a tabela de resultado | [ROTEIRO_TRABALHO.md](../specs/harness/ROTEIRO_TRABALHO.md) |
| Preparo da máquina | um comando instala e confere o que falta | `bootstrap.py` |
| Fábrica guiada | o próximo passo e de quem é a vez; "feito" só com prova | `governanca/fabrica.py`, [spec do harness](../specs/harness/) |
| Histórico de erros | procurar o erro antes de consertar (P55) | `governanca/licoes.py` |
| Power BI maior | arquivo `.zip`, grupos, bookmarks, muitos para muitos e junção do Power Query (L164, L165) | `powerbi_migracao/` |
| Login do Power BI | link e Cancelar na tela quando o navegador não abre | `paineis_html/estudio_powerbi.py` |
| Cinco formas de gráfico | tendência, cascata, mapa de calor, meta e pequenos múltiplos | [README dos painéis](../paineis_html/README.md) |

### O que mudou no workspace

O app `painel-carteira` recebeu o conserto do dia sem medição (L159, L160) em 19/12. Nada mais foi implantado.

### Como foi conferida

- Sem rede: a verificação do loop (`noturno.py checar`), a documentação e a busca por nomes reais de base, sem falha em 22/12. Em 20/12,
  `migrar.py testar` 320 de 320, `painel_html.py testar` 50 de 50, `estudio.py testar` 286 de 286 e `mutantes.py checar` 340 de 340.
- Pela API, em 22/12: 9 painéis AI/BI, 0 erros e 0 avisos; 11 de 19 jobs e pipelines com as 4 tags.
- A tag só foi criada depois do CI verde no commit dela.

### Limitações conhecidas

- O framework ainda não rodou numa base real nem numa máquina de empresa.
- O login do Power BI não foi feito até o fim com uma conta de empresa, e os números de um relatório real não foram comparados com o original.
- As formas novas não foram vistas num painel AI/BI publicado nem no app React rodando.
- A Genie acertou 29 de 30 perguntas em 20/12: numa lista de pendências pagas, faltou o número da apólice.
- O commit do último deploy de cada bundle não foi conferido nesta versão.
- O CI não valida os bundles nem roda os cenários BDD, porque os segredos ficaram fora, por decisão do dono.

## v1.12.0 · 19/12/2026 · modelos de painel para escolher, e o mapa dos repositórios

Versão menor sobre a v1.11.0. Quem pede um painel ao agente recebe quatro modelos com os mesmos números e escolhe um, em HTML
ou como app React. Os 195 repositórios pesquisados ganharam um documento que diz o que cada um faz, que problema resolve e o
impacto aqui. A migração do Power BI lê `.pbix` de qualquer tamanho e aceita o link sem instalar o Azure CLI. **O app
`painel-carteira` que está no ar ainda não tem o conserto do gráfico que mostrava zero em dia sem medição.**

### O que entra

| Mudança | Resultado | Onde |
|---|---|---|
| Quatro modelos por pedido | galeria com o original, o executivo, o de outros gráficos e o relatório, sem consulta nova | `painel_html.py variantes` e `escolher`, [README](../paineis_html/README.md) |
| HTML ou React | quando usar cada um; o mesmo pedido sai nos dois | [README](../paineis_html/README.md), skill `/painel-html` |
| Dia sem medição não é zero | o gráfico em React mostra a falta como falta, o nome certo da série e a barra empilhada (L159) | `paineis_html/appkit_modelo/` |
| Gráficos mais legíveis | eixo próximo do teto quando pedido, e nome longo inteiro na barra deitada | `paineis_html/painel_html.py` |
| Mapa dos repositórios | 152 da databricks-solutions e 43 da databrickslabs, por problema, com a recomendação | [REPOSITORIOS.md](../referencias/databricks_solutions/REPOSITORIOS.md) |
| `.pbix` de qualquer tamanho | o limite de 2 GB saiu; modelo que não abre ainda entrega páginas e visuais | `powerbi_migracao/leitor.py` |
| Link do Power BI sem o Azure CLI | login pela página da Microsoft, só com o Python | `powerbi_migracao/leitor.py` |
| Checagem de links | ignora `specs/.local`, que fica fora do Git e parava o loop noturno | `docs/validar_docs.py`, `noturno/noturno.py` |

### O que mudou no workspace

Nada. Nenhum deploy, job, agenda ou consulta no warehouse.

### Como foi conferida

- Sem rede: `painel_html.py testar` 44 de 44, `estudio.py testar` 282 de 282, `migrar.py testar` 222 de 222,
  `repositorios.py testar` 4 de 4 e `mutantes.py checar` 230 de 230.
- Painel de qualidade em HTML e em React, no navegador, nas três abas, com o dado gravado em 15/12: os 4 KPIs iguais. No
  React, as respostas foram simuladas nesta máquina; o projeto passa no `tsc` e no `vite build`.
- Um `.pbix` fictício de 2,9 GB lido em 12 s.
- Painéis AI/BI, pela API em 19/12: 9 painéis, 0 erros e 0 avisos.

### Limitações conhecidas

- O `painel-carteira` no ar pede novo deploy para receber o conserto da L159.
- O painel de qualidade em React não foi implantado nem consultou o Databricks: as três vagas de app estão em uso.
- O login da Microsoft não foi feito até o fim com uma conta de empresa, e nenhum `.pbix` nem link real foi comparado com o Power BI.
- O loop noturno não trabalhou em 17/12 nem em 19/12, por causa de mudanças sem commit no clone do Mac.
- Continuam as limitações da v1.11.0 que não aparecem acima.

## v1.11.0 · 18/12/2026 · migrar sem acesso à origem, e um estúdio que aguenta queda

Versão menor sobre a v1.10.0. Com o arquivo do Power BI em mãos e sem acesso aos dados, já dá para escolher o que migrar, pedir
indicadores novos e ver o relatório funcionando com dados fictícios. O estúdio ganhou telas novas, barra de progresso e
retomada quando a conexão cai, e aceita tabela, metric view ou arquivo CSV além da Genie. O custo passou a seguir os valores do Databricks. **A migração ainda não foi provada com um
relatório real de outra empresa.**

### O que entra

| Mudança | Resultado | Onde |
|---|---|---|
| Migrar só uma parte | tudo ou só algumas páginas e visuais, com 4 modelos de página, indicadores e gráficos novos | `migrar.py escopo`, aba "O que migrar" |
| Dados fictícios, opcionais | sem a origem, o relatório abre com números inventados que seguem o modelo, com simulação de volume; esse dado nunca homologa | `migrar.py ficticio`, aba "Dados fictícios" |
| Painel sem a Genie | tabela, visão ou metric view, pelo nome ou por uma lista do catálogo, e arquivo CSV sem login; cada opção cobre o bloqueio de outra | `paineis_html/estudio_fontes.py`, [manual](../paineis_html/MANUAL.md) |
| Estúdio que aguenta queda | prazo em toda chamada, nova tentativa quando a rede cai, barra de progresso, cancelar que para a consulta no Databricks e retomada só do que faltou | `governanca/conexao.py` |
| Telas novas do estúdio | a entrada pergunta o que a pessoa quer fazer; tema escuro e celular | [manual](../paineis_html/MANUAL.md) |
| Custo igual ao do Databricks | custo efetivo com as promoções da conta; o SQL separa o tempo trabalhando do parado | [comparação](../finops/COMPARACAO_DATABRICKS.md) |
| Ajustes para quem fica no Power BI | o assessment ganhou as recomendações do guia da Microsoft | `powerbi_migracao/assessment.py` |
| CI mais seguro | versões fixas, segredo só onde é usado e nenhum bundle esquecido | `governanca/workflows.py` |
| Spec 2.12 e documentação | o consumo (E6) diz o que fazer sem acesso à origem; tarefas e gates não mudam | [SPEC](../specs/aplicar-base-bruta/SPEC.md), [playbook](02_PLAYBOOK.md) |

### O que mudou no workspace

- FinOps: 4 visões recriadas, 2 colunas novas na tabela do rateio, refeita em 31 dias, e o painel implantado de novo.
- O job do rateio do SQL roda todo dia às 07:00.
- A migração do Power BI e o estúdio não criaram nada no workspace.

### Como foi conferida

- `migrar.py testar` 199 de 199, `estudio.py testar` 281 de 281 e `mutantes.py checar` 218 de 218, sem rede, no CI.
- Estúdio com o Databricks de verdade: 24 de 24 consultas do relatório do projeto em 38 s, o cancelar registrado no histórico do
  warehouse e uma pergunta respondida pela Genie em 20 s.
- FinOps: 23 de 23 checagens; custo efetivo igual ao do Databricks, US$ 1.669,52 até dois dias antes.
- Implantado, pela API em 18/12: `paineis.py api` com 9 painéis, 0 erros e 0 avisos; 0 de 11 bundles com deriva; 11 de 19 jobs
  e pipelines com as 4 tags (os outros 8 são de fora do repositório).

### Limitações conhecidas

- Nenhum `.pbix` nem link real de outra empresa foi lido, e nada foi comparado com o Power BI de verdade.
- O notebook que gera dado fictício em volume no Databricks (dbldatagen) não foi rodado lá.
- O painel por tabela foi conferido nas fontes deste projeto, não nas de outra empresa; o CSV, só com arquivo fictício.
- A primeira execução do rateio pela agenda é em 19/12, às 07:00.
- A barra e o cancelar não foram vistos durante uma pergunta à Genie. O login pelo botão não foi feito por uma pessoa até o fim.
- As tabelas de custo do Databricks usadas na comparação estão em Beta.
- Continuam as limitações da v1.10.0, como a skill sem teste no Copilot e no Codex e as telas sem leitor de tela.

## v1.10.0 · 17/12/2026 · a migração do Power BI que se confere sozinha, com telas

Versão menor sobre a v1.9.0. Antes de migrar, a pessoa vê o tamanho e os riscos do relatório e de onde vem cada tabela, até a
base bruta. Depois, o agente compara o relatório novo com o Power BI, explica cada diferença e refaz. Tudo isso também
aparece na tela do estúdio. **A migração ainda não foi provada com um relatório real.** Fechada em 17/12 a pedido do dono.

### O que entra

| Mudança | Resultado | Onde |
|---|---|---|
| Assessment e baseline | quantas tabelas, colunas, joins, regras, indicadores, páginas e visuais, com riscos e melhorias em desempenho, governança, ontologia e segurança; avisa se a origem mudar no meio da migração | `powerbi_migracao/assessment.py` |
| Origem ligada ao Unity Catalog | cada tabela do Power BI que lê o Databricks, de onde vem até a base bruta, as colunas que faltam e os indicadores que já têm medida de mesmo nome | `migrar.py linhagem` |
| Homologação | matriz de validação de valores, indicadores, descrições, estrutura e linhagem, com o parecer, a causa provável de cada diferença e até 3 rodadas de correção; só o dono aceita uma diferença | `migrar.py homologar` e `refazer` |
| Tempo | cada visual e a abertura de cada página, Power BI × Databricks, só com o que foi medido nos dois lados | `migrar.py desempenho` |
| Pasta com vários relatórios | junta as versões do mesmo relatório, escolhe a melhor fonte e avisa quando elas diferem; um painel mostra a etapa e o parecer de cada um | `migrar.py lote` e `observar` |
| Telas no estúdio | link, arquivo ou pasta, com cinco abas e uma linha de próximo passo; os números do Power BI se digitam ali | [manual](../paineis_html/MANUAL.md) |
| Spec 2.11 e documentação | a migração que se confere entra no consumo (E6) como opção; tarefas e gates não mudam | [SPEC](../specs/aplicar-base-bruta/SPEC.md), [playbook](02_PLAYBOOK.md) |

### O que mudou no workspace

- Nada. A migração só leu o Unity Catalog, pela API.

### Como foi conferida

- `migrar.py testar` 146 de 146, `estudio.py testar` 186 de 186 e `mutantes.py checar` 157 de 157, sem rede, no CI.
- Com o Power BI do projeto e o catálogo real: 8 de 8 tabelas achadas, nenhuma coluna faltando, 7 rastreadas até a base bruta.
- As telas percorridas no navegador, no computador e em tamanho de celular, com dados fictícios. Com todos os valores iguais, os
  dois relatórios do projeto dão "homologado com ressalvas", só por descrições.
- Implantado, pela API em 17/12: `paineis.py api` com 9 painéis, 0 erros e 0 avisos; 0 de 11 bundles com deriva; 11 de 19 jobs
  e pipelines com as 4 tags (os outros 8 são de fora do repositório).

### Limitações conhecidas

- Nenhum relatório real foi lido, por link ou arquivo, e nada foi comparado com o Power BI de verdade.
- As consultas da migração não rodaram no warehouse, então não há tempo real medido. A exportação real do Analisador de
  desempenho também não foi lida.
- No SQL escrito dentro do Power BI, as tabelas são achadas, mas as colunas não são conferidas. Permissão parcial no catálogo
  só foi simulada.
- As telas não foram testadas com leitor de tela, e aceitar uma diferença continua fora delas, no `decisoes.yml`.
- Continuam as limitações da v1.9.0, como a lista do que não se converte, a skill sem teste no Copilot e no Codex e a função
  corrigida das views, que roda pela primeira vez na carga de 18/12, às 05:00.

## v1.9.0 · 17/12/2026 · um relatório do Power BI refeito a partir do link ou do arquivo

Versão menor sobre a v1.8.0. Aponte o link ou o arquivo de um relatório do Power BI que lê o Databricks e receba a linhagem, o
modelo semântico, o relatório refeito em AI/BI, React e HTML e uma matriz para decidir. Entram também o login no Databricks
pela tela do estúdio e uma correção nas descrições das views. **A migração ainda não foi provada com um relatório real.**
Fechada em 17/12 a pedido do dono ("fecha a versão v1.9.0 com a migração do Power BI").

### O que entra

| Mudança | Resultado | Onde |
|---|---|---|
| Migração do Power BI | lê o link, o `.pbix`, o `.pbit` ou o `.pbip`, traduz o DAX para SQL do Databricks e refaz o relatório em AI/BI, React (AppKit) e HTML; o que não traduz com certeza vira pendência | [`powerbi_migracao/`](../powerbi_migracao/README.md) |
| Matriz para decidir | prós e contras de cinco opções, incluídas o `/importBI` oficial e manter o Power BI, com uma recomendação | [exemplo](../powerbi_migracao/exemplo/MATRIZ.md) |
| Três portas | a skill `/migrar-powerbi` (Codex, Copilot e Claude Code), o comando e uma caixa na tela do estúdio | `.agents/skills/migrar-powerbi/`, `paineis_html/estudio_powerbi.py` |
| Guia para testar em outra empresa | o que instalar, o que pedir e como conferir os números | [guia de teste](../powerbi_migracao/TESTE_NO_TRABALHO.md) |
| Login pela tela do estúdio | a pessoa entra no Databricks pelo navegador e lê com o próprio acesso, sem comando no terminal | `paineis_html/estudio_login.py` |
| Descrição nova da coluna vale | ao recriar uma view, a descrição antiga não volta mais por cima da nova | `carga_diaria/views_preservadas.py` |
| Spec 2.10 e fluxograma | a migração entra no consumo (E6) como opção; tarefas e gates não mudam | [SPEC](../specs/aplicar-base-bruta/SPEC.md), [README](../README.md) |

### O que mudou no workspace

- Bundle `carga_diaria` implantado em 17/12, sem rodar o job: 3 notebooks com a função corrigida, agenda e tarefas iguais.
- 69 descrições de coluna de `pos_venda.finops` gravadas de novo; duas estavam erradas.
- Visão `execucoes_job` do piloto atualizada, sem mudar número.
- A migração do Power BI não criou nada no workspace.

### Como foi conferida

- `migrar.py testar` 62 de 62 e `estudio.py testar` 170 de 170, sem rede, no CI.
- As 51 medidas do relatório do projeto: 11.679 valores com dados fictícios, comparados com uma conta à parte, nenhum diferente.
- Os dois relatórios do projeto (36 e 48 visuais) convertidos sem pendência, e o HTML aberto no Chrome e em tela de celular.
- Seis defeitos plantados no teste: cinco pegos de primeira e o sexto depois de dois casos novos.
- Implantado, pela API em 17/12: `paineis.py api` com 9 painéis, 0 erros e 0 avisos; 0 de 11 bundles com deriva; 11 de 19 jobs
  e pipelines com as 4 tags (os outros 8 são de fora do repositório).

### Limitações conhecidas

- Nenhum `.pbix` real nem link real foi lido: os dois só foram simulados. Falta também comparar com o Power BI de verdade.
- As consultas da migração não rodaram no warehouse, e o painel AI/BI não foi criado no workspace. O app React não foi
  compilado num projeto do AppKit.
- Segurança por linha, indicadores (bookmarks), detalhamento, filtro Top N e parte do DAX não são convertidos. A lista está no
  [README da migração](../powerbi_migracao/README.md).
- A skill `/migrar-powerbi` não foi testada no Copilot nem no Codex, e o login real pela tela do estúdio também não.
- A função corrigida das views roda pela primeira vez na carga de 18/12, às 05:00.
- Continuam as limitações da v1.8.0, como o bot do Teams só em simulação e o CI sem os segredos do Databricks (C06).

## v1.8.0 · 16/12/2026 · painéis a partir de um pedido em texto livre

Versão menor sobre a v1.7.0. A pessoa escreve o que quer ver e recebe um painel com números do Databricks: numa tela, com
layouts e gráficos à escolha, ou num bot do Teams, que por enquanto só roda em simulação. Entram também as skills nas três
ferramentas de código, os portões testados com defeitos plantados e duas correções nas métricas. Fechada em 17/12 a
pedido do dono ("Sim, cria as duas").

### O que entra

| Mudança | Resultado | Onde |
|---|---|---|
| Painel HTML a partir de um pedido | skill `/painel-html`: especificação checada, consulta só de leitura, HTML num arquivo só e conferência dos números | `paineis_html/painel_html.py` |
| Painel como app React | o mesmo painel num Databricks App (AppKit), que consulta com o acesso de quem abre | `painel_html.py appkit`, app `painel-carteira` |
| Estúdio de painéis | tela local: pedido em texto livre, dados fictícios ou a Genie, 4 layouts, troca de gráficos, marca da empresa, downloads e recomendação de como entregar pelo acesso da pessoa | `paineis_html/estudio.py`, [manual](../paineis_html/MANUAL.md) |
| Bot do Teams | devolve um cartão com os números e o link do painel; roda em simulação, sem Teams | `paineis_html/estudio_teams.py`, [passo a passo](../paineis_html/teams/README.md) |
| Métricas por corte (L153) | saldo de fechamento e recuperação (mês, acumulado, 7 e 30 dias) abertos por corte fecham no período da carteira; os totais não mudaram | `governanca/gerar_ontologia_sql.py` |
| Coluna nova já nasce descrita (L152) | a carga põe a descrição ao criar a coluna, e avisa a que faltar | `carga_diaria/gerar_carga.py` |
| Portões que reprovam defeito plantado (L151) | 101 mutantes, todos pegos, em todo push | `governanca/mutantes.py` |
| Três portas com uma fonte só | as skills para Codex, Copilot e Claude Code, e a nova `/fechar-entrega` | `.agents/skills/`, `governanca/portas.py` |
| Mapa das funcionalidades | cada funcionalidade a fundo e as lacunas por impacto | [docs/11](11_FUNCIONALIDADES.md) |
| Registro honesto | campo "Não verificado" obrigatório no CHANGELOG e Outcome Brief no relatório da noite | `docs/validar_docs.py`, `noturno/brief.py` |

### O que mudou no workspace

- App `painel-carteira`, implantado em 15/12. Ocupa a terceira e última vaga de app.
- `mv_carteira_em_aberto` e `mv_recuperacao` corrigidas em 16/12, com tags, dono e permissões iguais.
- `gold.dim_data` com a descrição das 7 colunas do calendário, e a visão `conformidade.colunas` recriada.
- Três bundles atrasados, implantados em 16/12 com as agendas iguais às de antes:
  - `carga_diaria`: a carga que descreve a coluna nova, em uso desde a carga de 17/12, que terminou com sucesso;
  - `sustentacao`: o painel com as cores e a semana aberta;
  - `dominios/piloto_credito`: o mesmo painel. A visão `execucoes_job` do piloto só foi
    atualizada em 17/12, depois da tag. Nenhum número mudou, porque o job do piloto não recebe intervalo de datas.

### Como foi conferida

- `estudio.py testar` 147 de 147, no CI; `estudio_teams.py testar_sdk` 13 de 13, com o Teams simulado, fora do CI.
- Genie real: os números dos painéis e do cartão iguais aos da consulta direta às visões de base.
- App React baixado do estúdio: 21 variações sem erro no `tsc`, e uma aberta no navegador com respostas simuladas.
- Métricas: totais iguais antes e depois; por corte, iguais à conta feita à parte; `kpis.py conferir` 38/38 e
  `genie.py validar` 43/43.
- Implantado, pela API em 16/12: `paineis.py api` com 9 painéis, 0 erros e 0 avisos; 0 de 11 bundles com
  deriva, depois dos três deploys; 11 de 19 jobs e pipelines com as 4 tags (os outros 8 são de fora do repositório).

### Limitações conhecidas

- O bot nunca rodou num Teams, num Azure Bot nem num servidor de verdade. Ele lê com a conta do servidor, e não com a de quem pede.
- O estúdio roda na máquina de quem o abre, com o acesso dessa pessoa. Não foi usado por várias pessoas nem com a cota esgotada.
- Marca real, painel numa aba do Teams, React fora do Databricks e conversa para quem não tem acesso não foram testados.
- A página React não mostra o logo da marca; ele vai numa pasta à parte, com as regras.
- O último mês pode estar incompleto: o painel avisa, e não corrige. A mesma pergunta à Genie pode trazer um período diferente.
- As medidas de recuperação ficaram mais lentas: a bateria de 31 consultas passou de 125 para 217 segundos. A avaliação
  completa da Genie, com 29 perguntas, não foi refeita.
- No CI, os bundles e os cenários BDD continuam sem os segredos do Databricks (C06). Os relatórios do Power BI não foram
  abertos no Desktop.
- As lacunas do projeto inteiro, por impacto, estão em [docs/11](11_FUNCIONALIDADES.md). Continuam também as da v1.7.0.

## v1.7.0 · 13/12/2026 · gold financeira: movimentos, ciclo e mês fechado que não muda

Versão menor sobre a v1.6.1. A gold passa a responder às perguntas de um time financeiro: o que entrou e saiu (com o
estorno), em que etapa está cada pendência e qual era o saldo de um mês fechado, igual hoje e amanhã. Entram também o
FinOps para quem decide, a descoberta conferida pela Genie e o host dos bundles pelo perfil do CLI. Só acrescenta: a
`fact_baixa` virou visão com as mesmas colunas, e o contrato ganhou 3 tabelas sem mudar as que já prometia. Fechada a
pedido do dono ("Sim, feche a v1.7.0").

### O que entra

| Mudança | Resultado | Onde |
|---|---|---|
| Fato de movimentos (N101, C42 opção B) | uma linha por pagamento (+1) ou estorno (-1), só acrescenta, com a data de registro; a `fact_baixa` virou visão sobre ela, com a mesma regra e as mesmas colunas | `carga_diaria/gerar_carga.py` |
| Colunas de execução e auditoria (N105, N107) | `_execucao_id` (o run do job) no snapshot, nos movimentos, no ciclo e no fechamento; `_carga_ts` nas 14 dimensões e na bridge | `carga_diaria/`, `governanca/auditoria_colunas_gold.md` |
| Calendário na `dim_data` (N103) | feriado nacional, ponto facultativo, dia útil, número do dia útil no mês e período contábil; 252 dias úteis em 2026 | `carga_diaria/calendario.py` |
| Ciclo da pendência (N102) | fato `fact_ciclo_pendencia` (accumulating snapshot): os marcos de entrada, tentativa, cobrança externa, baixa e cancelamento, a etapa e os dias entre eles | `carga_diaria/ciclo.py` |
| Fechamento mensal congelado (N104) | fato `fact_fechamento_mensal`, só acrescenta; reabrir só por parâmetro do job, com versão e motivo; visões da versão vigente e das diferenças | `carga_diaria/fechamento.py` |
| Contrato da gold | ODCS com 20 tabelas, 312 colunas e 114 regras, conferido todo dia pela sonda | `contratos/`, `governanca/contratos.py` |
| FinOps executivo (N106) | 7 visões (custo do mês, área usuária, previsão de fim de mês, anomalia explicada, consumo por pessoa com pseudônimo, consulta mais lenta que ela mesma, erros por semana), o painel "pos_venda · FinOps", 2 alertas pausados e o rateio do SQL gravado numa tabela diária (L148) | `finops/` |
| Descoberta conferida pela Genie (C29 opção A, N28) | espaço `descoberta` fora do grupo da C01; `descobrir_base.py --genie` só aceita o agregado que a Genie confirma | `governanca/genie.py`, `governanca/descobrir_base.py` |
| Host pelo perfil do CLI (C30) | os bundles não fixam o host do workspace; os 7 bundles implantados de novo sem mudar recurso | `*/databricks.yml` |
| Políticas de uso serverless (C02) | 3 políticas criadas e ligadas aos recursos dos bundles, aos 2 apps e ao task runner do DQX | `governanca/tags_obrigatorias.yml` |
| Regras com versões 2 no Studio e na trilha A (C41, N100, N95) | o DQX Studio e a trilha A julgam cada dia pela versão vigente; a trilha A normaliza a grafia do status e grava as métricas do DQX | `dqx_studio/`, `dqx_codigo/` |
| Regressão por asserção (N98) | cada asserção de função composta é um cenário próprio: 124 cenários (eram 76) | `governanca/regressao_ensaios.py` |
| Base real do piloto (C08) | catálogo, schema e volume vazios para o arquivo que o dono vai subir (L146) | CHANGELOG de 12/12 |

### O que mudou no workspace

- `carga_diaria`: 10 tarefas, com `gold_fato_ciclo` e `gold_fechamento_mensal`, e os parâmetros `execucao_id`,
  `reabrir_periodo` e `motivo_reabertura`; agenda das 05:00 mantida.
- gold: `fact_movimento_financeiro`, `fact_ciclo_pendencia`, `fact_fechamento_mensal` (8 meses, mai a dez/2026, versão
  1), as visões `fact_baixa`, `v_fechamento_mensal` e `v_fechamento_diferencas`, e as colunas novas da `dim_data`.
- `conformidade`: a sonda confere o contrato de 20 tabelas. `finops`: painel publicado, 2 alertas e o job do rateio,
  pausados. Políticas de uso serverless ligadas. Os 7 bundles implantados sem host fixo.

### Como foi conferida

- CI 49134548885 no commit do N102 a N104: verificações e bundles ok. `validar_docs.py` ok; `apelidos.py verificar` sem
  achado; `calendario.py testar` 10/10; `fechamento.py ensaio` 5/5.
- Gold: movimentos com líquido igual ao da visão `fact_baixa` (run 398637304262512); ciclo com 665.319 linhas, igual às
  pendências da silver, e a média até a baixa de 18,451133 dias igual à silver (run 295816149603665); fechamento de cada
  mês igual à foto do último dia e aos movimentos.
- Mês congelado não muda: a foto de 31/12/2026 foi regravada e o fechamento rodou de novo (run 987108301674521), com a
  mesma assinatura, o mesmo `congelado_em` e a versão 1.
- Contrato de 20 tabelas na sonda (run 763110858360196): 0 quebras e 0 avisos. RELY em 19 de 19 PKs, nenhuma FK.
  Wikis 204 de 204.
- Implantado, pela API: `paineis.py api` com 9 painéis, 0 erros e 0 avisos; `deriva_deploy.py verificar` com 11
  bundles, 0 com deriva; `tags_obrigatorias.py inventario` com 11 de 19 jobs e pipelines com as 4 tags (os 8 sem tag
  são de fora do repositório).
- FinOps: `conferir` 20/20 (somas = FOCUS, rateio gravado = cálculo completo, custos até D-2).

### Limitações conhecidas

- **Reabertura de um mês** só no ensaio: no workspace ela cria uma versão permanente e espera um motivo real do dono.
- **Tarefas 36 e 37 pela agenda:** a primeira execução às 05:00 e o tempo delas no SLA das 06:15 ainda não foram vistos.
- **5 pagamentos com baixa antes da entrada** da pendência ficam no ciclo como vieram; o incidente de origem não foi
  identificado.
- **Estorno de mês fechado com dado real:** a base não tem estorno que desfaça pagamento; só o ensaio prova.
- **Modelo de dados:** as 2 falhas de antes continuam (`ontologia.kpi_*` sem linhagem de entrada e 8 chaves repetidas
  em `dqx_codigo.dq_metricas_regras`).
- Continuam as da v1.6.1: a agenda que avança um dia simulado por execução, a reabertura de pendência paga, a multa v2
  com 0 dia de atraso, o questionário de um especialista simulado, o E9 com um caso real, a adoção por pessoas e o
  ganho financeiro.

## v1.6.1 · 11/12/2026 · aceite do framework: o fechamento só conta o que foi executado, e a carga anda sozinha

Correção sobre a v1.6.0. Fecha os dois achados de prioridade alta da reavaliação independente de 10/12
(`analise_independente/rodada_2026-12-10/`) e a limitação da carga agendada, que gravava 0 linha. Nada do que a v1.6.0
promete muda. É a versão de referência para o primeiro piloto numa base real (C08). Feita a pedido do dono ("faça o
recomendado").

### O que entra

| Mudança | Resultado | Onde |
|---|---|---|
| E9 só com execução (N96, L145) | a qualidade só conta como medida com `qualidade_conferencia.json` e toda regra do YAML na última execução; `regras: []` ou regras sem execução dão "não medido"; dimensão fora do plano conta uma vez (o "-1 de 9" sumiu) | `governanca/antes_depois.py` |
| Prova de execução do piloto de crédito | `gerar_medalhao.py qualidade` grava as 21 checagens da última execução do DQX nas 4 bases; o crédito segue com 9 de 9 dimensões, agora com a execução citada | `dominios/piloto_credito/`, `specs/piloto_credito/` |
| Deriva contra o Git (N97, L145) | a cópia do workspace é comparada com os bytes do `HEAD`, não com a cópia local; edição sem commit aparece na saída | `governanca/deriva_deploy.py` |
| Carga anda sozinha (N99) | o padrão dos parâmetros passa a `proximo`: o dia seguinte ao último do bronze; a fato snapshot lê o dia resolvido por task value; datas explícitas (backfill) continuam valendo; a sustentação conta `proximo` como 1 dia | `carga_diaria/`, `sustentacao/` |

### O que mudou no workspace

- Bundle `carga_diaria` implantado com o padrão `proximo` (agenda das 05:00 mantida) e uma execução sem parâmetros
  (run 271568890057881, SUCCESS nas 8 tarefas).

### Como foi conferida

- Sem rede: `antes_depois.py testar` 20/20 (5 casos novos: `regras: []`, regras sem execução, execução incompleta,
  execução completa e fora do plano contado uma vez); `deriva_deploy.py testar` 18/18 (contraprova nova: cópia local
  editada igual ao remoto divergente sai 1); `gerar_medalhao.py testar` 26/26; `conferir_dia.py testar` 24/24;
  `noturno.py checar` 44/44; `validar_docs.py` ok.
- E9 dos pilotos: crédito 9 de 9 dimensões, sinistros 1 de 9 com 8 fora do plano (`checar` sem falha nos dois).
- Deriva: 10 bundles, 0 com deriva, com a edição local avisada.
- Carga sem parâmetros (run 271568890057881): a `gerar_eventos` resolveu `proximo` para 2027-01-12 (o bronze ia até
  11/01) e gravou 8.214 linhas; silver 8.214 + quarentena 0 = bronze do dia; fato snapshot com a foto de 12/01 (269.127
  linhas), lida pela tarefa por task value.

### Limitações conhecidas

- **Regressão com função composta (N98):** o achado de prioridade média da reavaliação continua aberto.
- **Grafia do status na trilha A (N100)** e as **regras do DQX Studio (C41)**, como na v1.6.0.
- **Agenda e calendário:** com `proximo`, cada execução agendada avança um dia simulado; uma execução extra à mão
  também avança. O dia de dado deixa de ser a data do calendário.
- Continuam as da v1.6.0: a reabertura de pendência paga, a multa v2 com 0 dia de atraso, o questionário de um
  especialista simulado, o E9 com um caso real, a adoção por pessoas e o ganho financeiro.

## v1.6.0 · 11/12/2026 · regras que mudam com o tempo: versões 2 aprovadas pelo negócio, julgadas pela data do dado

Versão menor sobre a v1.5.1. As respostas do questionário do negócio, aprovadas pelo dono, viram versões 2 de 4 regras,
vigentes desde o dia simulado 11/01/2027. A barreira, o DQX como código, o gerador e a gold julgam cada dia pela versão
da sua data, e o dia 11/01 foi carregado e conferido. Entram também a primeira regra crítica (P0), a FOCUS 1.5 com
quem rodou e a triagem inicial em lote. O contrato da gold, o layout dos bundles e o spec não mudam. Fechada a pedido
do dono ("Sim, feche a v1.6.0").

### O que entra

| Mudança | Resultado | Onde |
|---|---|---|
| Primeira regra crítica (P0, P51) | `baixa_sem_data_ou_valor_pago` veta o score do dia: 12 dias vetados em cada fonte, de 13 a 17/12 e de 26/12 a 01/01, com notas de 98,32 a 99,96 | catálogo de regras; CHANGELOG de 09/12 |
| Questionário do negócio (C05) | as 7 respostas, do especialista financeiro simulado, aprovadas pelo dono; triagem inicial em lote: pendentes de 57 para 43 | `regras/questionario/`, `regras/catalogo/triagem/` |
| Barreira com vigência (D01) | regra de erro com mais de uma versão tem a condição gerada do catálogo, versão a versão, pela data do dado | `gerar_catalogo.py`, `gerar_carga.py` |
| Versões 2 das regras | `status_cobranca_invalido` (`CANCELADO` válido), `email_ausente` (limite de 10%), `valores_fora_da_regra` (sem multa no dia do vencimento) e `tipo_evento_invalido` (`ESTORNO` válido), todas desde 11/01/2027: 21 versões | `regras/catalogo/catalogo_regras.yml` |
| Multa v2 (L56) | primeiro as funções e os cenários (42/42) e a paridade, depois o SQL do gerador, da barreira e da gold pela data do dado | `regras/`, `carga_diaria/` |
| Estorno e grafia do status (N88) | o `ESTORNO` reabre a pendência e sai da fato das baixas; `EM COBRANCA` e `pendente` se normalizam na barreira; `PAGO` continua barrado | `carga_diaria/gerar_carga.py` |
| FOCUS 1.5 (N86, C34) | as 4 colunas novas; `PrincipalId` e `RequesterDetails` com quem rodou, marcados como dado pessoal; a conferência da FinOps compara até D-2 (L144) | `finops/` |
| Eval da vigência (N91) | V5: a impressão digital do DQX liga cada checagem à regra e à versão | `regras/catalogo/eval_vigencia.py` |
| Conferência da manhã | acusa a carga que termina com sucesso sem gravar dado novo | `carga_diaria/conferir_dia.py` |
| Loop noturno | paridade sem o falso alarme do I22 (N94); databrickslabs no guia de opções (N89); catálogo da databricks-solutions com 149 repositórios (N92) | `noturno/`, `referencias/` |

### O que mudou no workspace

- `pos_venda.regras`: o catálogo com a P0 e as 21 versões, e as visões recriadas, com tags e Wikis devolvidas
  (187/187).
- `pos_venda.finops.focus_custo_uso` com a FOCUS 1.5 e quem rodou.
- Bundle `carga_diaria` implantado com as versões 2 (agenda mantida) e o dia 2027-01-11 carregado (run
  877955421426099).
- Bundle `dqx_codigo` implantado com as checagens das versões 2 e uma execução (run 463750584147280).
- 14 pares na `pos_venda.regras.triagem_regras` (lote inicial).

### Como foi conferida

- Sem rede: `docs/validar_docs.py`, `governanca/apelidos.py verificar`, `noturno.py checar` (44/44, com os `testar` do
  CI), `gerar_catalogo.py testar`, `eval_vigencia.py testar` (27/27), `conferir_dia.py testar` (24/24).
- Dia 11/01/2027 no workspace: bronze 8.414 = silver 8.299 + quarentena 115; `PAGO` barrado (17), `CANCELADO` apto
  (26), grafia normalizada (27), `ESTORNO` apto (33) com a pendência reaberta; fato snapshot de 11/01 com 0 linha fora
  da multa v2 e de 10/01 com 0 fora da v1; `v_falhas_regras` com a versão 2 em 11/01 e a 1 em 10/01.
- `gerar_catalogo.py conferir`: tudo ok (21 versões no Unity Catalog = YAML; falhas da barreira = quarentena).
- DQX como código depois do deploy: as 4 versões 2 julgaram só as 8.414 linhas de 11/01 e as versões 1 as 1.726.990
  anteriores (`email_ausente` v2: 199 reprovadas, abaixo do limite de 10%); `gerar_catalogo.py conferir`: linhas do DQX
  na visão = válidos + quarentena (1.735.404).
- `governanca/deriva_deploy.py verificar`: 10 bundles, 0 com deriva, 0 não verificados (98 arquivos lidos).
- `governanca/paineis.py api`: 8 painéis, 0 erros e 0 avisos. `governanca/tags_obrigatorias.py inventario`: 10 de
  18, igual à v1.5.1 (depende das políticas do C02).
- Conferência da manhã de 11/12: a carga agendada terminou com sucesso e gravou 0 linhas, e a checagem nova acusou.
- A tag só foi criada depois do CI verde no commit dela.

### Limitações conhecidas

- **A agenda da carga não avança o dia de dado:** ela carrega a data do calendário, que já está no bronze. O dia
  12/01/2027 só entra à mão, até a mudança proposta para a v1.6.1.
- **Regras escritas à mão do DQX Studio:** ainda não conhecem as versões 2 e apontam falsos erros desde 11/01 (C41).
- **Grafia do status no DQX como código:** a trilha A julga o dado cru e reprova 45 linhas de 11/01 em
  `status_cobranca_invalido` v2 (18 `PAGO` e as 27 grafias que a barreira normaliza antes de julgar); a barreira
  barra só 17. Igualar pede normalizar também na trilha A.
- **Reabertura de uma pendência paga:** sem prova com uma pendência que já tinha sido paga; os estornos plantados
  caem em pendências nunca pagas.
- **Multa v2 com 0 dia de atraso:** nenhuma linha apta tem 0 dia de atraso, porque a barreira já recusa o vencimento
  no próprio dia. O impacto da v2 no dado apto é zero.
- **Respostas do questionário:** vieram de um especialista simulado (o agente), aprovadas pelo dono; não de uma área
  de negócio real.
- Continuam as da v1.5.1: a exceção do E9 com um caso real, a adoção por pessoas e o ganho financeiro.

## v1.5.1 · 08/12/2026 · as regras novas medidas: o aviso de tempestividade dispara de verdade

Versão de correção sobre a v1.5.0: fecha as provas que ela deixou em aberto, sem prática nova e sem mudar o contrato
da gold, o layout dos bundles nem o spec. Fechada a pedido do dono ("Depois fechar a v1.5.1").

### O que entra

| Mudança | Resultado | Onde |
|---|---|---|
| As duas regras novas medidas | uma execução do DQX como código: `ponto_venda_sem_codigo` 29 (todas do I38) e `baixa_informada_no_prazo` 0, iguais à contagem direta | CHANGELOG de 08/12 |
| Incidente I39 (P10) | dia novo, 10/01/2027: cerca de 2% das baixas chegam 2 a 5 dias depois de acontecer; os sais e os dias anteriores não mudam; o gerador passa a 39 incidentes | `carga_diaria/gerar_carga.py` e o notebook gerado |
| A regra de tempestividade dispara | `baixa_informada_no_prazo`: 36 reprovadas no DQX = 36 na contagem direta, todas do I39 | workspace, CHANGELOG |

### O que mudou no workspace

- Bundle `carga_diaria` implantado com o I39 e o dia 10/01/2027 carregado (bronze com 1.726.990 linhas; dimensões, as
  duas fatos e as métricas de qualidade em dia). A tarefa final da carga ligou o app `dqx-studio`, como em toda carga.
- Duas execuções do `pos_venda_dqx_codigo` (antes e depois do I39), com as métricas em
  `pos_venda.dqx_codigo.dq_metricas_regras`.

### Como foi conferida

- Sem rede: a expressão gerada da `data_baixa` com a regra, no duckdb (baixa com I39 reprova; sem I39, NOVA e baixa
  com I10 passam); `gerar_catalogo.py testar`; `docs/validar_docs.py`; `noturno.py checar` (44/44) e
  `governanca/apelidos.py verificar`.
- No workspace: contagem direta na bronze (36 baixas com mais de 1 dia de atraso, todas em 10/01; 0 em 09/01) igual
  à do DQX (run 552526142192206).
- `governanca/deriva_deploy.py verificar`: 10 bundles, 98 arquivos que rodam iguais ao Git, 0 com deriva.
- `governanca/paineis.py api`: 8 painéis, 0 erros e 0 avisos. `governanca/tags_obrigatorias.py inventario`: 10 de
  18, igual à v1.5.0.
- O deploy da carga foi feito antes do commit desta versão: o `metadata.json` aponta `4d6fb3c`, mas a deriva compara
  o conteúdo, e a cópia do workspace é igual ao Git.
- A tag só foi criada depois do CI verde no commit dela.

### Limitações conhecidas

As da v1.5.0, menos a falha medida das duas regras novas, que agora tem prova. O I39 é dado sintético: prova que a
regra pega a baixa tardia, não quanto atraso existe numa base real. Continuam sem prova: a exceção do E9 com um caso
real, o nível 3 do pilar de qualidade (regra P0 escolhida pelo dono), a adoção por pessoas e o ganho financeiro.

## v1.5.0 · 08/12/2026 · barreiras que provam: o framework aplica a si a resiliência que aplica aos dados

Versão menor sobre a v1.4.2: entram blocos novos (a nota de preenchimento e dois verificadores no CI). Não muda o
contrato da gold, o layout dos bundles nem o spec. Fechada a pedido do dono ("Sim, fechar a v1.4.3"; o número passou
a v1.5.0 pela regra desta página, com o sim do dono). A pergunta que a motivou: "o framework tem toda a resiliência
que estamos aplicando nos dados?".

### O que entra

| Mudança | Resultado | Onde |
|---|---|---|
| Nota de preenchimento por produto de dados (N56) | `v_nota_preenchimento`: média simples das colunas críticas por tabela e dia, com a versão da conta | `governanca/qualidade_central.py` |
| Regra de tempestividade | aviso `baixa_informada_no_prazo`, versão 1 aprovada pelo dono; o catálogo passa a 17 regras (11 erros e 6 avisos) e o pilar "Qualidade e completude" sobe ao nível 2 | `regras/catalogo/catalogo_regras.yml` e gerados |
| Credencial embutida nos painéis (C32) | decisão do dono registrada: vale para todos os painéis, sem perguntar a cada publicação | `AGENTS.md` |
| Contagens das docs conferidas (N77) | toda frase que afirma o tamanho do catálogo de regras é conferida contra o YAML | `docs/validar_docs.py` |
| Auditoria em dia antes da semântica (N78) | `aplicar_semantica.py` para se uma tabela do catálogo está fora da auditoria (era o caso da `tuning.publicacoes` sem Wiki) | `governanca/aplicar_semantica.py` |
| Deriva do deploy (N79, N82, N84) | compara a cópia do workspace de cada arquivo que roda com o Git, sempre, inclusive os citados nos YAML do bundle; falha de leitura sai "não verificado"; bundle sem deploy falha | `governanca/deriva_deploy.py` |
| Regressão dos ensaios no CI (N80, N83) | os 15 ensaios da revisão independente rodam por arquivo e por cenário (76), com o desfecho esperado de cada um; cenário de reprodução que passa precisa de motivo | `governanca/regressao_ensaios.py` e `.json`, `.github/workflows/ci.yml` |
| E9 só fecha com medição (N81) | dimensão do plano sem medição falha o fechamento, salvo exceção aprovada pelo dono | `governanca/antes_depois.py` |
| Revisões de 08/12 | a rodada "fluxo e valor" (3 limites, triados como N81 a N83, mais o N84 achado na triagem) e a 5ª edição do Kimi (confere, mas avaliou o commit de antes da correção) | `analise_independente/rodada_2026-12-08_fluxo_e_valor/`, CHANGELOG |

### O que mudou no workspace

- `pos_venda.qualidade_central.v_nota_preenchimento` criada, com Wiki e tags (semântica 187/187).
- Catálogo de regras reaplicado com a `baixa_informada_no_prazo` (17 versões no Unity Catalog, iguais ao YAML) e o
  bundle `dqx_codigo` implantado com as 17 checagens (`metadata.json` em `a7191d5`).
- Os dois pilotos implantados de novo (`a0750ff`): a cópia do `catalogo_regras.sql` era de antes da P51; as tabelas
  já estavam na P51.

### Como foi conferida

- `docs/validar_docs.py`, os `testar` do CI (`noturno.py checar`, 44/44 ok) e `governanca/apelidos.py verificar`.
- `governanca/regressao_ensaios.py rodar`: 15/15 arquivos e 76 cenários com o desfecho esperado, também no CI.
- `governanca/deriva_deploy.py verificar`: 10 bundles, 98 arquivos que rodam lidos e iguais ao Git, 0 com deriva.
- `governanca/paineis.py api`: 8 painéis, 0 erros e 0 avisos.
- `governanca/tags_obrigatorias.py inventario`: 10 de 18, igual à v1.4.2.
- `qualidade_central.py conferir` (nota = média das taxas em cada produto) e `gerar_catalogo.py conferir` 13/13.
- O commit do último deploy de cada bundle, no `metadata.json`: carga diária `631618e`, conformidade `9eabd31`,
  piloto de crédito `a0750ff`, piloto de sinistros `a0750ff`, DQX como código `a7191d5`, painel de qualidade
  `d1f925d`, medalhão `5519b76`, painéis financeiros `a5a89ff`, sustentação `52c9625` e tuning `5237d58`; nos que
  ficaram para trás, só mudou o que não roda (docs e geradores).
- A tag só foi criada depois do CI verde no commit dela.

### Limitações conhecidas

As da v1.4.2. Também ficam sem prova: a falha medida da `baixa_informada_no_prazo` e da `ponto_venda_sem_codigo`
(pedem uma execução do job do DQX como código, que gasta cota); a exceção do E9 com um caso real; e o nível 3 do
pilar de qualidade, que pede uma regra P0 escolhida pelo dono. Três ensaios históricos estão obsoletos e não protegem
mais nada (o motivo está no manifesto). A adoção por pessoas e o ganho financeiro continuam sem medição.

*Depois desta versão (08/12): as duas regras foram medidas pelo job do DQX como código: `ponto_venda_sem_codigo` 29 (todas do I38) e `baixa_informada_no_prazo` 0, porque o dado sintético não tem baixa atrasada.*

## v1.4.2 · 08/12/2026 · reaplicação com várias bases e regra do ponto de venda

Versão de correção sobre a v1.4.1. Não muda o que a v1.4.0 prometeu: corrige os 2 defeitos que a reavaliação
independente de 08/12 reproduziu na v1.4.1 e cobre com regra um incidente que não tinha nenhuma. Fechada a pedido do
dono ("Fechar a v1.4.2").

### O que entra

| Mudança | Resultado | Onde |
|---|---|---|
| Tuning com várias bases (N75, L143) | o painel lê só os pares coleta e base publicados por inteiro, cada base na sua última coleta inteira, sem subconsulta correlacionada (L142); a coleta parcial de outra base no mesmo dia não entra no resumo nem na evolução | `tuning/tuning.py` |
| Tarefa própria no plano (N76, L143) | a tarefa que a base acrescenta ao `TAREFAS.md` fora do modelo do spec fica, com o gabarito, ao filtrar e ao ampliar o plano | `governanca/modulos.py` |
| Regra do ponto de venda sem código (C33, incidente I38) | aviso `ponto_venda_sem_codigo` (completude), versão 1 aprovada pelo dono; o catálogo passa a 16 regras | `regras/catalogo/catalogo_regras.yml` e gerados |
| Reavaliação independente de 08/12 | a rodada e o `ensaio_multibase.py`, que reprova a v1.4.1 e aprova esta versão | `analise_independente/rodada_2026-12-08/` |

### O que mudou no workspace

- Catálogo de regras reaplicado com a versão 1 da `ponto_venda_sem_codigo` (16 versões no Unity Catalog, iguais ao
  YAML) e semântica reaplicada (185/185 Wikis).
- Bundle `dqx_codigo` com o YAML novo. O `metadata.json` registra `9b9ae2c`, porque o deploy veio antes do commit
  `3f6239d`; o YAML implantado é idêntico ao desse commit.
- Painel "pos_venda · Tuning e performance" com o filtro por par coleta e base (`metadata.json` em `5237d58`).

### Como foi conferida

- `docs/validar_docs.py`, os `testar` do CI (`noturno.py checar`, 41/41 ok) e `governanca/apelidos.py verificar`.
- `ensaio_multibase.py` 2/2 e a suíte de reaplicação (planos 6/6, qualidade, observabilidade 4/4).
- `governanca/paineis.py api`: 8 painéis, 0 erros e 0 avisos; `conferir --api --painel tuning`: 0 erros.
- `regras/catalogo/gerar_catalogo.py conferir`: 13/13.
- `governanca/tags_obrigatorias.py inventario`: 10 de 18, igual à v1.4.1.
- O commit do último deploy de cada bundle do projeto, no `metadata.json`: tuning `5237d58`, DQX como código
  `9b9ae2c` (conteúdo de `3f6239d`), carga diária `631618e`, conformidade `9eabd31`, sustentação `52c9625`, medalhão
  `5519b76`, painéis financeiros `a5a89ff`, painel de qualidade `d1f925d`, piloto de crédito `d8e0a64` e piloto de
  sinistros `66636de`.
- A tag só foi criada depois do CI verde no commit dela.

### Limitações conhecidas

As da v1.4.1. Também ficam sem prova a falha medida da `ponto_venda_sem_codigo` (pede uma execução do job do DQX
como código, que gasta cota) e o painel do tuning com várias bases publicadas de verdade no workspace (o N75 foi
provado em SQLite e com a consulta no warehouse de uma base só).

*Depois desta versão (08/12): a nota de preenchimento (N56) foi implementada e aplicada (`v_nota_preenchimento`); entrou na v1.5.0.*

## v1.4.1 · 08/12/2026 · correções do painel do tuning e das varreduras

Versão de correção sobre a v1.4.0. Não muda o que a v1.4.0 prometeu: fecha a limitação do painel do tuning e corrige
2 defeitos achados no mesmo dia. Fechada a pedido do dono ("quero fechar a versão").

### O que entra

| Correção | Resultado | Onde |
|---|---|---|
| Painel do tuning (N68, L142) | `publicar` gravou `pos_venda.tuning.publicacoes`; o painel só mostra a coleta publicada por inteiro. A consulta da coleta inteira saiu da subconsulta correlacionada, que dava `INTERNAL_ERROR` no warehouse, para contagens agregadas com `LEFT JOIN` | `tuning/tuning.py`, lição L142 |
| Worktrees fora das varreduras (N44, segunda parte) | `paineis.py`, `tags_obrigatorias.py` e o `checar` não leem as cópias em `.claude/worktrees/`; a deriva falsa do tuning sumiu | `governanca/paineis.py`, `governanca/tags_obrigatorias.py`, `noturno/noturno.py` |
| Conta da nota de completude (N56) | a escolha do dono, "Média das colunas", registrada no backlog para a implementação | `noturno/itens.json` |

### O que mudou no workspace

- `pos_venda.tuning.publicacoes` criada, com a coleta de 04/12 republicada (3 tabelas, 240 colunas e 3 recomendações).
- Painel "pos_venda · Tuning e performance" com a consulta nova. O `metadata.json` do bundle registra `d61a851`,
  porque o deploy veio antes do commit `d785450`; o conteúdo implantado é o desse commit (sem deriva pela API, e nada
  em `tuning/` mudou depois).

### Como foi conferida

- `docs/validar_docs.py`, os `testar` do CI (`noturno.py checar`, 41/41 ok) e `governanca/apelidos.py verificar`.
- `governanca/paineis.py api`: 8 painéis, 0 erros e 0 avisos. A v1.4.0 registrou 13 porque contava 5 cópias da
  worktree local (N44).
- `paineis.py conferir --api --painel tuning`: 0 erros no painel publicado.
- `governanca/tags_obrigatorias.py inventario`: 10 de 18, igual à v1.4.0.
- A tag só foi criada depois do CI verde no commit dela.

### Limitações conhecidas

As da v1.4.0, menos a do painel do tuning. A nota de completude ainda não está implementada (N56): a conta foi
escolhida, e a implementação fica para o loop noturno.

## v1.4.0 · 08/12/2026 · governança e consumo

Versão menor sobre a v1.3.0. Entra o módulo de governança e consumo (P53): o guia de 8 pilares
([10_GOVERNANCA_E_CONSUMO](10_GOVERNANCA_E_CONSUMO.md)) e o medidor de maturidade, que só aprova o que tem evidência
gravada. Entra também a completude por coluna crítica (`v_completude`, N56). Não muda o contrato da gold nem o layout
dos bundles. Fechada a pedido do dono ("Fechar a v1.4.0").

### O que entra

| Bloco | Resultado | Onde |
|---|---|---|
| Governança e consumo (P53) | 8 pilares, cada um com nível de 0 a 4 e o que falta para subir | `docs/10_GOVERNANCA_E_CONSUMO.md`, `governanca/maturidade.py` |
| Completude por coluna crítica (N56) | taxa de preenchimento por tabela, coluna e dia: 6 tabelas e 62 pares (60 colunas e 2 condicionais), 7 delas da triagem das candidatas do DQProfiler | `pos_venda.qualidade_central.v_completude`, `dqx_codigo/poc/TRIAGEM_COMPLETUDE.md` |
| Regra de dado pessoal numa fonte só (N73, L141) | auditoria e conformidade importam a mesma regra; o nome dos KPIs deixou de ser falso positivo | `governanca/padroes_pii.py` |
| Correções das revisões de 05 a 07/12 | N60 a N64, N67 a N72 e os 4 achados de prioridade 1 | entradas de 07/12 do [CHANGELOG](CHANGELOG.md) |
| Exportação de históricos (N67) | trava por clone, pasta parcial única e lote assinado por sha256 | `governanca/exportar_historicos.py` |
| Painel do tuning (N68) | só mostra a coleta inteira, pela tabela `publicacoes` | `tuning/tuning.py` (deploy pendente, veja as limitações) |
| Amostras do DQX | anonimizadas; a varredura do CI ficou sem exclusão | `dqx_studio/regras/anonimizar_amostras.py` |

### O que mudou no workspace

- Schema `pos_venda.qualidade_central`: `v_completude` (8 visões no total), com Wiki e tags.
- Carga diária com timeout de 35 min (era 33, N19).
- Visões de KPI recriadas sem mudar o nome das colunas (CF-LGPD01).
- Wikis e tags reaplicadas no fechamento, com a Wiki da `v_completude` no grão de 62 pares.
- Nenhuma agenda nova; as agendas seguem as da v1.3.0.

### Critérios de aceite (registrados em 07/12, antes do fechamento)

| Critério | Resultado no fechamento |
|---|---|
| A `v_completude` com Wiki e tags, e a diferença entre as 55 colunas lidas na visão e as 53 do código explicada (ou corrigida) | explicada em 07/12: 53 colunas e 2 condicionais = 55 pares. Hoje são 62 pares (60 e 2). A Wiki ainda dizia 55 e foi corrigida no fechamento, com um teste que barra a Wiki atrasada |
| Schema drift: a primeira comparação real entre duas fotos, com cada mudança explicada ou nenhuma | sonda de 08/12: de 5.335 para 5.345 colunas, 3 mudanças, todas explicadas pelo CHANGELOG de 07/12 |
| Mesmo KPI, mesmo número na primeira execução agendada da tarefa `kpis` | 38 de 38 iguais; `v_kpi_divergencias` vazia |
| O quadro de maturidade refeito no dia do fechamento | [MATURIDADE](../governanca/maturidade/MATURIDADE.md) de 08/12: 5 pilares no nível 3 (gerido), 2 no nível 2 (medido) e qualidade e completude no nível 1 (existe) |
| O rito de fechamento completo | os 5 passos abaixo; a tag e a release com o sim do dono |

### Como foi conferida

- `docs/validar_docs.py`, os `testar` do CI (`noturno.py checar`, 41/41 ok) e `governanca/apelidos.py verificar`,
  na máquina local antes do commit.
- `governanca/paineis.py api`: 13 painéis, 0 erros e 1 aviso, a deriva esperada do painel do tuning (N68).
- `governanca/tags_obrigatorias.py inventario`: **10 de 18** jobs e pipelines com as 4 tags, igual à v1.3.0.
- O commit do último deploy de cada bundle, no `metadata.json` do estado do bundle no workspace: carga diária no
  631618e (o deploy do timeout, feito antes do commit 113bec8), conformidade no 9eabd31, sustentação no 52c9625,
  tuning, medalhão e DQX como código no 5519b76.
- A tag só foi criada depois do CI verde no commit dela.

### Limitações conhecidas

Continuam as da v1.3.0, menos as que esta versão fechou: o schema drift já teve a primeira comparação real, e a
completude passou a ter taxa por coluna crítica. O [quadro](09_TESTADO_E_PENDENTE.md) traz o detalhe.

- **Painel do tuning:** o código novo (N68) lê a tabela `pos_venda.tuning.publicacoes`, que ainda não existe. Primeiro
  `tuning.py publicar --ensaio`, depois o deploy do bundle; até lá, o painel publicado segue a versão anterior.
  *Depois desta versão (08/12):* publicado e implantado, com a correção do `INTERNAL_ERROR` (L142) fora da tag.
- **Completude no score:** a taxa por coluna ainda não entra na nota de completude (P51). A regra da conta (média,
  menor coluna ou peso) é escolha do dono (N56).
- **Qualidade e completude no nível 1 da maturidade:** falta regra para as dimensões esperadas do score.
- **Decisões do dono abertas nesta versão:**
  - a credencial embutida nos painéis publicados (C32);
  - a regra para o ponto de venda sem código, o I38 (C33).
- O resto segue como na v1.3.0: CI sem segredos (C06), Genie com pessoas reais (D05), Power BI Desktop (C07) e uma
  base real (C08).

## v1.3.0 · 07/12/2026 · observabilidade e qualidade de dados (direcionamento da diretoria de dados)

Versão menor sobre a v1.2.0. Leva para o framework os 9 pontos e os extras do direcionamento da diretoria de dados
sobre observabilidade e qualidade de dados, com 2 práticas novas (P51 e P52). Não muda o contrato da gold nem o layout
dos bundles. Fechada a pedido do dono ("Sim, fechar hoje").

### O que entra, ponto a ponto do direcionamento

| # | Ponto | Resultado | Onde |
|---|---|---|---|
| 1 | Dimensões de qualidade | 12 dimensões no catálogo de regras (eram 5) | P51, `regras/catalogo/gerar_catalogo.py` |
| 2 | Severidade P0 a P3 | campo opcional no catálogo; sem ele, erro = P1 e aviso = P2 | P51 |
| 3 | Data Quality Score | score por dimensão, com veto da regra crítica e cobertura (dimensão sem regra é desconhecida, não saudável) | P51, `v_score_qualidade`, `v_score_dimensao` |
| 4 | Visão central de observabilidade | score, falhas, resumo e custo dos 3 domínios num schema só, com domínio, produto de dados, ambiente e severidade | `pos_venda.qualidade_central`; central = soma das fontes, domínio a domínio |
| 5 | Reconciliação contínua | origem = válidos + quarentena por dia, com histórico; e a conta do caso integrado na gold | `v_reconciliacao` (236/236 dias), `governanca/caso_integrado.py` |
| 6 | Observabilidade semântica | ficha de 9 KPIs e paridade diária em 5 consumidores (gold, metric view, painel, Power BI e Genie) | P52, tarefa `kpis` da sonda |
| 7 | Ciclo de incidente | estado e recorrência sobre a triagem, sem gravar nela | `v_incidentes` |
| 8 | Qualidade por dimensão de negócio | taxa de barrados por produto, canal, regionais e sistema de origem | `v_qualidade_negocio` |
| 9 | FinOps da qualidade | custo por job e por mil linhas medidas, inclusive do DQX Studio; a validação incremental ficou como proposta | `v_custo`, `docs/propostas/2026-12-07_validacao_incremental.md` |
| extra | Profiling e anomalia | POC do `DQProfiler` (137 candidatas triadas); monitor de anomalia ligado na gold | `dqx_codigo/poc/RESULTADO.md` |
| extra | Schema drift | foto diária das colunas e as mudanças de um dia para o outro, na sonda | `pos_venda.conformidade.v_schema_drift` |
| extra | Caso integrado | a pergunta da diretoria respondida da gold, como critério de aceite | `governanca/caso_integrado/RESPOSTA.md` |
| extra | Matriz RACI | já existia no manual do cliente | `docs/08_MANUAL_DO_CLIENTE.md` |

### O que mudou no workspace

- Schema `pos_venda.qualidade_central` com 7 visões (score, falhas, resumo, reconciliação, incidentes, negócio e
  custo).
- Em `pos_venda.ontologia`: `kpi_fichas`, `kpi_consultas`, `kpi_paridade`, `v_kpi_paridade` e `v_kpi_divergencias`.
- Em `pos_venda.conformidade`: `colunas_foto`, `v_schema_drift` e `v_schema_drift_resumo`.
- A sonda das 06:45 ganhou as tarefas `kpis` e `drift`. O último deploy do bundle da conformidade é do 9eabd31, com
  as mudanças que entraram no d998b89.
- Monitor de anomalia do Data Quality Monitoring no schema `pos_venda.gold`, a única agenda nova, com o sim do dono.
- Wikis e tags de todos os objetos novos (184/184 Wikis).

### Critérios de aceite (registrados em 07/12, antes do fechamento)

| Critério | Resultado no fechamento |
|---|---|
| Caso integrado: a conta fecha nas 12 conferências, e cada achado tem a explicação | 12/12; 92.884 clientes ativos de 107.878, 22 produtos, 384.241 parcelas pagas, 91.805 inadimplentes, iguais às fichas dos KPIs; todos os achados com a causa medida |
| Mesmo KPI, mesmo número: `v_kpi_divergencias` vazia na última sonda | vazia; 76/76 conferências iguais em 07/12 |
| Schema drift: as mudanças desde a versão anterior explicadas, ou nenhuma | nenhuma, porque ainda há uma só foto (veja as limitações) |

### Como foi conferida

- `docs/validar_docs.py`, os 31 `testar` do CI (`noturno.py checar`, 37/37 ok) e `governanca/apelidos.py verificar`,
  na máquina local antes do commit.
- `governanca/paineis.py api`: 13 painéis, 0 erros e 0 avisos.
- `governanca/tags_obrigatorias.py inventario`: **10 de 18** jobs e pipelines com as 4 tags (eram 8 de 16).
- O commit do último deploy de cada bundle do projeto, lido no `metadata.json` do estado do bundle no workspace.
- A tag só foi criada depois do CI verde no commit dela.

### Limitações conhecidas

Continuam as da v1.2.0, menos as que esta versão fechou. O [quadro](09_TESTADO_E_PENDENTE.md) traz o detalhe.

- **Schema drift:** a primeira comparação real entre duas fotos só existe depois da sonda de 08/12. O critério de
  aceite passou sem mudança para explicar.
- **Monitor de anomalia:** a frequência das varreduras, o custo diário e o primeiro alerta depois do treino ainda não
  foram vistos. A completude dele está `Unknown` (`RECENTLY_CREATED`).
- **Completude (pedido do dono no fechamento):** a dimensão é medida, mas estreita. No pós-venda, 4 das 15 regras;
  score do último dia 100 na barreira e 99 no DQX como código. Falta a taxa de preenchimento por coluna crítica
  (N56). Nos pilotos, a completude aparece sem regra no score, embora o YAML tenha regra de completude (N57).
- **`job_run_id`:** o DQX Studio já grava; as fontes da `v_falhas` ainda não.
- **Decisões do dono:**
  - quais regras são P0 e a meta do score;
  - validação incremental, CDF na bronze e frequência do DQX Studio;
  - portal em Apps (última vaga de app);
  - as candidatas do profiler, que vão para o questionário do negócio (C05).
- O resto segue como na v1.2.0: CI sem segredos (C06), Genie com pessoas reais, `MANAGE DISCOVER`, dia sem cota,
  Power BI Desktop (C07) e uma base real (C08).

## v1.2.0 · 05/12/2026 · Genie pronta para pessoas

Versão menor sobre a v1.1.0, planejada em 04/12. Ajusta os 2 espaços Genie pela régua do scanner sem perder acertos,
atualiza o app de prontidão e confere a coerência das versões numa carga real. Tudo foi feito com o sim do dono. Não
muda o que as versões anteriores prometeram.

**Fora desta versão, por decisão do dono (05/12):** os segredos do CI (item 4 do plano, C06). Os bundles e os 36
cenários BDD continuam conferidos aqui e no portão diário da carga, mas não no CI. P02, P03 e P20 seguem com "não
verificado".

### O que mudou no workspace

| Item do plano | Resultado |
|---|---|
| 1 · Genie: itens 4, 7 e 8 do [scanner](../governanca/genie/scanner/TRIAGEM.md) | instruções com 1.984 e 1.988 caracteres; 10 exemplos de SQL em cada espaço, todos com orientação de uso; o trecho de filtro "Foto mais recente". `validar` 43/43 |
| 2 · Gabarito da Genie (30 perguntas) | **30/30** na terceira rodada. A primeira (28/30) teve uma variação e um falso "revisar" do comparador, corrigido com teste; a segunda (29/30), uma regressão da orientação de uso do acumulado do ano, corrigida (L132). Nas duas, os espaços voltaram à cópia anterior, como manda o critério |
| 3 · App de prontidão na v1.5.2 (C17) | PRs triados antes; nota de 95,5 para 84,3, com a queda toda de régua: Domínios fora da nota sem `MANAGE DISCOVER`, e Métricas e Genie medidas de outro jeito. Os outros pilares ficaram iguais. O app continua sem acesso a `main` e `workspace` e foi parado de novo |
| 7 · Coerência das versões dentro da carga (C19) | a conferência da manhã de 05/12 deu tudo ok, com 0 versões incoerentes em 34.026.469 linhas |

Os itens 5 (políticas de uso, P44) e 6 (máscara ou grants, C01) continuam com o dono. Os itens 8 (N0 por uma
identidade sem privilégio) e 9 (metas definitivas da sustentação, perto de 15/12) eram opcionais e ficam para depois.

### Como foi conferida

Os critérios do plano, com o do CI retirado pelo dono:

- Genie com 30/30 no gabarito depois dos ajustes: `governanca/genie/avaliacao_v12_0412c.log`.
- Nota de prontidão igual ou maior, ou a queda explicada: `avaliar.py comparar 6 7`, com
  `avaliacao_antes_v152.json` e `avaliacao_depois_v152.json` em `governanca/ontologia_readiness/`.
- Conferência da manhã de 05/12 toda ok (`carga_diaria/conferir_dia.py`).
- `governanca/paineis.py api`: os 5 painéis publicados, 0 erros e 0 avisos.
- `governanca/tags_obrigatorias.py inventario`: **8 de 16** jobs e pipelines com as 4 tags, como na v1.1.0.
- `docs/validar_docs.py` (numa cópia limpa do repositório), os 16 `testar` do CI e `governanca/apelidos.py verificar`
  rodaram na máquina local antes do commit. A tag só foi criada depois do CI verde no commit dela.

### Limitações conhecidas

Continuam as da v1.1.0, menos as que esta versão fechou. O [quadro](09_TESTADO_E_PENDENTE.md) traz o detalhe.

- **CI sem segredos (C06):** o job `bundles` continua pulado no CI. Os bundles e os cenários BDD só são validados aqui
  e no portão diário da carga.
- **Genie:** falta rodar o scanner de novo para ver a nota depois da v1.2 (P26), e o uso por pessoas reais (P21, P33)
  é o passo seguinte. Antes de abrir para mais gente, a decisão sobre máscara ou grants (C01).
- **Prontidão:** a nota de Domínios pede `MANAGE DISCOVER` na conta para o service principal (P25).
- **Decisões do dono:** o evento fora de ordem (C26), o alerta "Queries Lentas" do bundle `observabilidade-framework`,
  que está quebrado e é só leitura aqui, e as políticas de uso (P44).
- O resto segue como na v1.1.0: dia sem cota (L125, L130), metas definitivas da sustentação, negócio (C05), pessoas
  (P33, P48), Power BI Desktop (C07) e uma base real (C08).


## v1.1.0 · 04/12/2026 · deploys pendentes e conferências com cota

Versão menor sobre a v1.0.0, prevista nas notas dela. Implanta o que estava só no código e roda as conferências que
esperavam a cota, tudo com o sim do dono. Não muda o que a v1.0.0 prometeu.

### O que mudou no workspace

| Item | Resultado |
|---|---|
| Sonda da conformidade (deploy) | tarefas `chaves`, `sonda` e `contrato`, com as 4 tags; a agenda das 06:45 continua ligada |
| Tarefa `contrato`, rodada uma vez só ela | 46 s; 17 tabelas prometidas, 0 quebras e 0 avisos em `pos_venda.conformidade.contrato_conferencia` |
| Medalhão (deploy) | os 2 jobs e o pipeline com as 4 tags e a descrição nova da dimensão de forma de pagamento; as agendas continuam pausadas |
| DQX como código (deploy) | o job com os checks gerados pelo catálogo de regras (P41) e as 4 tags; continua sem agenda |
| Tuning (C20) | `publicar` gravou `pos_venda.tuning` (3 tabelas, 240 colunas, 3 recomendações); o painel foi implantado pelo bundle |
| `conferir` dos painéis (C21) | 5 painéis, 39 datasets (38 com dado; o `ds_alerta` vazio é o dia bom) e 122 widgets compilados no warehouse, 0 erros. A primeira rodada deu 2 erros do próprio verificador, corrigidos com teste (L131) |

Agora todos os bundles do repositório estão implantados e iguais ao código. Antes de cada deploy, rodei `bundle
validate -o json` para conferir as agendas resolvidas.

### Como foi conferida

- `governanca/tags_obrigatorias.py inventario`: **8 de 16** jobs e pipelines com as 4 tags (eram 3). Os outros 8
  estão fora do repositório.
- `governanca/paineis.py api`: os 5 painéis publicados, sem erro e sem deriva.
- `governanca/paineis.py conferir`: 0 erros nos 5 painéis, em 5 minutos de warehouse.
- `governanca/paineis.py testar`: 55 de 55, com os 2 casos novos da L131.
- `docs/validar_docs.py` e os testes sem rede do CI rodaram na máquina local antes do commit. A tag só foi criada
  depois do CI verde no commit dela.

### Limitações conhecidas

Continuam as da v1.0.0, menos as que esta versão fechou: os deploys pendentes, a tarefa `contrato`, o tuning e o
`conferir` dos painéis. O [quadro](09_TESTADO_E_PENDENTE.md) traz o detalhe.

- **Decisão do dono:** reprocessar 03/12 ou registrar que não precisa (C22). Esta versão saiu sem essa decisão.
- **Tags:** as 8 de fora do repositório e as políticas de uso (P44).
- O resto segue como na v1.0.0: dia sem cota (L125, L130), metas definitivas da sustentação, segredos no CI (C06),
  negócio (C05), pessoas (P33, P48), Power BI Desktop (C07) e uma base real (C08).

## v1.0.0 · 04/12/2026 · caso de referência pos_venda

Primeira versão marcada. Fecha o caso de referência: o domínio pós-venda de seguro de vida, construído de ponta a
ponta no Databricks Free Edition com dados sintéticos. Traz o framework com 48 práticas, de P01 a P48, as lições L01 a L130 e a trilha até a
fase 30.

**Veredito:** madura como caso de referência, mas ainda não provada como framework reaplicável. O spec nunca rodou
numa base real (C08). Essa prova fica para uma versão seguinte.

### O que entra

| Bloco | Onde |
|---|---|
| Dados, medalhão e carga diária: agendada às 05:00 desde 24/11, com histórico, fatos snapshot e de baixas e SCD2 | [carga_diaria/](../carga_diaria/README.md), [medalhao/](../medalhao/README.md) |
| Qualidade: portão com os cenários BDD, DQX Studio (trilha B), DQX como código (trilha A) e catálogo de regras com vigência (P41) | [regras/](../regras/README.md), [dqx_studio/](../dqx_studio/README.md), [dqx_codigo/](../dqx_codigo/README.md) |
| Governança: metadados e Wikis, modelo de dados, contrato ODCS da gold e tags obrigatórias (P44) | [governanca/](../governanca/README.md), [modelo_dados/](modelo_dados/README.md), [contratos/](../contratos/README.md) |
| Semântica: ontologia, metric views, Genie, painéis AI/BI e opção Power BI | [paineis_financeiros/](../paineis_financeiros/README.md) |
| Operação: sustentação (meta 06:15, runbooks, conferência da manhã), conformidade, FinOps (FOCUS), tuning e loop noturno | [07 · Sustentação](07_SUSTENTACAO.md), [conformidade/](../conformidade/README.md), [finops/](../finops/README.md), [tuning/](../tuning/README.md), [noturno/](../noturno/README.md) |
| Reaplicação: spec 2.6, guia para outra base, detector de cenário (P43) e linhagem da base (P45) | [SPEC](../specs/aplicar-base-bruta/SPEC.md), [06 · Guia](06_GUIA_BASE_BRUTA.md) |
| Entrega por público: manual do cliente e apresentações (P48) | [08 · Manual do cliente](08_MANUAL_DO_CLIENTE.md) |

### O que estava implantado no workspace

Conferido em 04/12 pela API. A versão fala do repositório. Esta tabela mostra o que já está implantado e o que só
existe no código.

| Bundle | Igual ao repositório? |
|---|---|
| `carga_diaria` | **sim**, deploy de 04/12: tarefa 40 religando o Lakebase (L130), coerência das versões (C19) e as 4 tags |
| `paineis_financeiros`, `dqx_studio/painel`, `sustentacao` | **sim**: os 4 painéis sem deriva (`paineis.py api`). No `databricks.yml` da sustentação, o alerta ligado passou para o target `dev`, com o mesmo valor resolvido |
| `conformidade` | **não**: a sonda roda as tarefas `chaves` e `sonda`. A tarefa `contrato` e as tags `environment` e `cost_center` esperam deploy |
| `medalhao` (primeira versão, pausado) | **não**: as tags e a descrição da dimensão de forma de pagamento esperam deploy |
| `dqx_codigo` (trilha A, modelo) | **não**: os checks gerados pelo catálogo de regras (P41) e as tags esperam deploy |
| `tuning` | **nunca implantado**: o painel e os recursos esperam publicação (C20) |

Agendas ligadas: carga às 05:00, alerta da sustentação às 06:20, DQX Studio às 06:30 e sonda da conformidade às 06:45.

As visões, metric views, espaços Genie e outros objetos do catálogo são aplicados por script e foram conferidos nas
datas do CHANGELOG. Esta versão não os conferiu de novo.

### Como foi conferida

- Conferência da manhã de 04/12 (`carga_diaria/conferir_dia.py ler`): carga com sucesso às 05:00, em 16 minutos, e
  as 12 tabelas avaliadas pelo DQX Studio depois das 06:30.
- Itens de cota de 04/12 (N32 a N36): contrato lido pelo warehouse igual à leitura pela API, uso do tuning medido,
  coerência das versões medida e ensaiada.
- `governanca/paineis.py api`: 4 painéis sem erro e sem deriva.
- `governanca/tags_obrigatorias.py inventario`: 3 de 16 jobs e pipelines com as 4 tags.
- `docs/validar_docs.py` e os testes sem rede do CI rodaram na máquina local antes do commit.
- A tag só foi criada depois do CI verde no commit dela.

### Limitações conhecidas

Nenhuma delas bloqueia a versão. O detalhe de cada uma está no [quadro](09_TESTADO_E_PENDENTE.md): 23 práticas, de 48 na época,
ainda têm algo não verificado.

| Espera | O quê |
|---|---|
| Só o tempo | Primeira coerência das versões dentro da carga e primeiro campo `lakebase` da tarefa 40 (05/12); metas definitivas da sustentação (20 execuções agendadas) |
| Um dia sem cota | O religar real do Lakebase pela tarefa 40 (L130) e o aviso do dia sem cota (L125) |
| Cota e o sim do dono | `conferir` dos painéis (C21), reprocessamento de 03/12 (C22), publicação do tuning (C20) |
| Deploy com o sim do dono | Tarefa `contrato` da sonda; tags dos bundles da conformidade, do medalhão e do DQX como código; políticas de uso (P44) |
| Decisão do dono | C01, C14, C15, C17, C24, a P43 com identidade sem privilégio, o loop noturno na nuvem (C23) e os itens de conformidade fora do pos_venda |
| Fora desta máquina | Segredos do Databricks no CI (C06), respostas do negócio (C05), usuários reais da Genie (P33), leitura das apresentações (P48), Power BI Desktop (C07) |
| Uma base real | O spec de ponta a ponta (C08) e a paridade da linhagem (P45) |

### Depois desta versão

- Se a conferência da manhã de 05/12 achar falha, o conserto sai como `v1.0.1`.
- Os deploys pendentes (conformidade, medalhão, DQX como código e tuning) e as conferências que pedem cota cabem numa
  versão menor.
- O spec rodado numa base real (C08) é o que permite chamar o projeto de framework reaplicado.

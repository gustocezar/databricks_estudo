# Reavaliação independente de 06/12/2026

**A carga de 05/12 confirmou a integridade das chaves de versão nas 34.026.469 fotos da Gold. O principal problema novo está no replanejamento do piloto de sinistros.** Ao ampliar uma cópia do plano para os 13 módulos, o comando terminou com sucesso e gravou apenas 24 das 54 tarefas. Uma equipe que siga essa lista pode deixar 30 tarefas de fora, inclusive verificações de governança, Genie e sustentação. [Ensaio do plano modular](ensaio_plano_modular.py)

Foram 52 commits desde a base da rodada de 05/12. O recorte desta revisão cobre a operação da Gold, as avaliações da Genie e as novas práticas de vigência das regras (P41), comparação antes e depois (P49) e seleção de módulos (P50). [Código avaliado, 684ed4d](https://github.com/gustocezar/databricks_estudo/commit/684ed4d3b41301a08ee992dcd23368da0a0a51d8) · [Rodada de 05/12](https://github.com/gustocezar/databricks_estudo/blob/14c352763f2b9eafc8963d6762f8e0fe42458899/analise_independente/rodada_2026-12-05/README.md)

## O que a entrega já demonstra

| Bloco | Resultado e alcance |
|---|---|
| Carga diária e C19 | A leitura pela API de Jobs confirmou que a execução de 05/12 começou às 05:00 de Brasília, terminou em `SUCCESS` e gravou o intervalo de 05/12. A tarefa da Gold informou 34.026.469 fotos conferidas e zero incoerências antes e depois. O registro do projeto informa 17 minutos de execução e 12/12 tabelas avaliadas no Studio. [Saída da API](VERIFICACAO.txt) · [Registro de encerramento de C19](https://github.com/gustocezar/databricks_estudo/commit/9c8a794) |
| Genie de pós-venda | A última rodada integral gravada caiu de 30/30 em 04/12 para **29/30** em 06/12. Foram 14/14 perguntas do analista e 15/16 do diretor. A consulta por produto omitiu uma linha do gabarito. As duas repetições pontuais acertaram. [Respostas gravadas](../../governanca/genie/avaliacao.json) · [Triagem da rodada](https://github.com/gustocezar/databricks_estudo/commit/fee7232) |
| Piloto de crédito | O quadro cobre nove dimensões da entrega. As quatro bases brutas somavam 881.516 linhas. A Genie acertou **27/28**, com 15/15 em negócio e 12/13 em qualidade. Na pergunta sobre regras versionadas, a resposta trouxe 12 versões para seis regras esperadas. Recontamos as perguntas e conferimos as respostas gravadas nos quatro espaços dos dois domínios. [Antes e depois](../../specs/piloto_credito/ANTES_DEPOIS.md) · [Gabarito do crédito](../../specs/piloto_credito/genie/avaliacao.json) |
| Piloto de sinistros | O plano selecionou regras e qualidade. A base tem 65.081 linhas. O piloto mediu oito dos dez defeitos plantados. Os outros dois dependem de cruzar tabelas e ficaram fora do escopo aprovado. O quadro E9 mede uma das nove dimensões e identifica as oito fora do plano. [Gabarito de sinistros](../../specs/piloto_sinistros/README.md) · [Quadro E9](../../specs/piloto_sinistros/ANTES_DEPOIS.md) |

## Achados para triagem

| Prioridade | Caso reproduzido | Consequência e critério para encerrar |
|---|---|---|
| Alta · plano modular | Partindo do plano de sinistros, `--todos --gravar-tarefas` anunciou 13 módulos, mas gravou 24/54 tarefas. Entre as ausentes estavam T5.1, T6.2 e T7.4. O controle gerado do modelo completo tinha 54/54. Em outra cópia, o comando recusou retirar tarefas concluídas, mas já havia alterado `PLANO.md` e `plano.json`. [Gerador](../../governanca/modulos.py) · [Ensaio](ensaio_plano_modular.py) | O plano e a lista de execução podem descrever escopos diferentes. Ao ampliar, a lista deve conter todas as tarefas selecionadas e preservar o progresso. Ao recusar, os três arquivos devem continuar consistentes com o último plano aceito. |
| Alta · sustentação sem carga comprovada | Mantivemos os fatos e dimensões de um modelo existente e removemos os jobs e pipelines da evidência simulada. O diagnóstico registrou que nenhum job atualiza os dados, mas o plano declarou satisfeita a dependência de carga da sustentação. [Regra de dependências](../../specs/aplicar-base-bruta/SPEC.md) · [Ensaio](ensaio_plano_modular.py) | Um plano de sustentação pode omitir o trabalho necessário para atualizar a base. Para considerar a dependência atendida, o diagnóstico precisa identificar a carga ou pedir sua confirmação. |
| Alta · contagem de qualidade em sinistros | O relatório publicado descreve **59 linhas**. A descoberta e o DQX registram 25 violações de data de ocorrência, 25 de data do aviso e nove de pagamento. O gerador sintético mostra que as primeiras duas condições recaem nos mesmos 25 avisos. São **59 violações em 34 linhas distintas** nas duas tabelas. [Quadro publicado](../../specs/piloto_sinistros/ANTES_DEPOIS.md) · [Reconciliação](ensaio_pilotos.py) | Quem lê o quadro pode superestimar o número de registros afetados. Preservar a unidade da contagem e explicitar quando várias verificações reprovam uma mesma linha. |
| Média · marcação de dado pessoal no E9 | Numa origem simulada com uma coluna marcada com `dado_pessoal` e nenhuma tag da tabela, a descoberta leu a tag de coluna, mas o indicador do E9 informou zero colunas marcadas. [Gerador do relatório](../../governanca/antes_depois.py) · [Ensaio](ensaio_pilotos.py) | A cobertura inicial de tags pode aparecer abaixo da real. O caso deve registrar uma coluna marcada após percorrer a descoberta e o relatório. |
| Média · avaliação da vigência | O SQL publicado filtra pela vigência nos ramos da barreira e do DQX. Retiramos o predicado **apenas do ramo DQX**, numa cópia em memória. O teste V4 continuou aprovando. Para o mesmo dia, a consulta alterada devolveu as versões 1 e 2 quando apenas a versão 1 valia. [Validador](../../regras/catalogo/eval_vigencia.py) · [SQL do piloto](../../dominios/piloto_credito/src/regras/catalogo_regras.sql) · [Ensaio](ensaio_pilotos.py) | Uma regressão em um único ramo pode entrar com o CI verde. A verificação deve reprovar a retirada da condição em qualquer um dos ramos e aprovar o SQL atual. |

## O que permanece da rodada de 05/12

Os seis limites voltaram a ocorrer no código atual. O adaptador do ensaio de históricos simula também a consulta de tags de schema introduzida em 06/12. [Ensaios repetidos](ensaios_anteriores.py) · [Resultados](VERIFICACAO.txt)

| Área | Resultado em 06/12 |
|---|---|
| Históricos | Duas exportações simultâneas da mesma data produziram um lote aprovado com um CSV da primeira e cinco da segunda. |
| Genie | O avaliador continuou aceitando a troca de uma taxa de 0,8177% para 1,49%. |
| Paridade de saldos | Com duas datas na chave, a escolha automática encontrou zero dias divergentes. A data de referência explícita revelou dois, com saldos finais de 50 e 100. |
| Conferência diária | Ausência ou pausa de uma das 12 tabelas permitiu aprovar 11/11. Um backfill posterior de outro período encobriu uma carga válida e levou o comando a pedir atenção. |
| Loop noturno | Três tentativas puladas mais recentes ocultaram uma carga ativa e liberaram a rodada no ensaio. |
| Tuning | A interrupção na publicação de uma nova coleta deixou o resumo em uma data e as colunas e recomendações na anterior. A tentativa seguinte alinhou as datas. |

**C26 está encerrado por decisão do dono.** Para uma baixa retroativa, repor apenas o dia afetado ainda deixa fotos posteriores indevidas no ensaio. Repor até o último dia carregado removeu ambas. Esse segundo procedimento é a opção aprovada para reprocessamentos manuais. [Decisão C26](https://github.com/gustocezar/databricks_estudo/commit/5cc2ddf) · [Manual de sustentação](../../docs/07_SUSTENTACAO.md)

## Reprodução e limites

Da raiz do projeto, os três comandos abaixo usam arquivos públicos, cópias temporárias, respostas simuladas e SQLite. As aprovações dos ensaios significam que os comportamentos descritos se reproduziram na versão avaliada. A verificação da carga real usou a API de Jobs em modo de leitura. Os placares da Genie vieram da reavaliação das respostas gravadas, sem fazer novas perguntas aos espaços.

```sh
python3 -B analise_independente/rodada_2026-12-06/ensaio_plano_modular.py
python3 -B analise_independente/rodada_2026-12-06/ensaio_pilotos.py
python3 -B analise_independente/rodada_2026-12-06/ensaios_anteriores.py
```

Passaram os 21 testes do planejador, sete do antes e depois e 17 da avaliação de vigência. O CI da versão avaliada passou nas verificações locais. As etapas de validação dos bundles e de BDD contra o Unity Catalog foram puladas, conforme o escopo registrado para a v1.2.0. [Verificações](VERIFICACAO.txt) · [CI da base](https://github.com/gustocezar/databricks_estudo/actions/runs/47729066307) · [Notas de versão](../../docs/VERSOES.md)

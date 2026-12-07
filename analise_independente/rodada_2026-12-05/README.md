# Reavaliação independente de 05/12/2026

**Sete dos oito casos de 04/12 passaram no teste que antes reproduzia o problema.** O caso que continua aberto é a baixa retroativa na Gold (C26). Quando a parcela deixa de estar em aberto no dia 2, repor somente a foto desse dia ainda a mantém nas fotos dos dias 3 e 4. Repor até o dia 4 remove as duas fotos indevidas. O manual voltou a orientar a recomposição do intervalo, e a decisão sobre automatizá-la está com o dono. [Manual, seção 6](../../docs/07_SUSTENTACAO.md) · [Decisão C26](../../noturno/BACKLOG.md)

A avaliação cobre os seis commits que entraram na `main` depois da publicação de 04/12. Os testes usam a mesma versão do código para confrontar as correções com os casos anteriores e com variações de data, precisão e concorrência. [Código avaliado, eb0d649](https://github.com/gustocezar/databricks_estudo/commit/eb0d6491a95930d74adef38ff5c92832a9a05c24) · [Rodada anterior](https://github.com/gustocezar/databricks_estudo/blob/0c3c25e5f98bea48d59b598b7a77d9e592718d19/analise_independente/rodada_2026-12-04/README.md)

## Resultado dos sete casos corrigidos

| Item | Resultado reproduzido em 05/12 |
|---|---|
| N37 · Conferência da manhã | Avaliação do Studio no dia seguinte, carga que repõe outro período e contagens ausentes na Gold agora produzem `atenção`. O controle válido recebeu quatro `ok`. [Ensaio da conferência](ensaio_conferencia_dia.py) |
| N38 · Loop noturno | Uma carga visível em `RUNNING`, `TERMINATING` ou `WAITING_FOR_RETRY` bloqueou a rodada. A fase ausente permitiu somente tarefas sem warehouse. [Ensaio de operação](ensaio_operacao.py) |
| N39 · Descoberta de relações | Duas chaves nulas e zero valores comparáveis geraram cardinalidade `indeterminada` e uma pergunta na etapa G3. [Ensaio de chaves e saldos](ensaio_gabarito_e_saldos.py) |
| N40 · Genie | O comparador aprovou a resposta original com 265.252 pendências e 91.805 clientes e rejeitou os mesmos números trocados entre as medidas. [Ensaio do gabarito](ensaio_gabarito_e_saldos.py) |
| N41 · Paridade financeira | No caso original com uma data de referência, o SQL comparou os dias individualmente e identificou os saldos finais de 50 e 100. No exemplo versionado do projeto, a comparação ficou pendente onde faltava uma data comum confirmada. [Teste da paridade](../../governanca/linhagem_base.py) · [Comparação publicada](../../specs/ensaio_pos_venda_linhagem/COMPARACAO.md) |
| N42 · Históricos | Na regravação sequencial, a interrupção preservou os seis CSVs anteriores. O lote acima de 1 MB foi rejeitado antes da publicação e a exportação seguinte retomou a última data aprovada. [Testes do exportador](../../governanca/exportar_historicos.py) |
| N43 · Tuning | A falha simulada na republicação da mesma coleta preservou 3 tabelas, 240 colunas e 3 recomendações. A repetição completa manteve essas contagens. [Ensaio da publicação](ensaio_operacao.py) |

## Limites reproduzidos nesta rodada

| Situação | Efeito observado | Critério para a próxima verificação |
|---|---|---|
| **Duas exportações da mesma data, no mesmo clone** | As execuções compartilharam a pasta temporária. Uma terminou com sucesso e a outra falhou. O lote publicado continha **um CSV da primeira e cinco da segunda**, e a conferência o aprovou. [Exportador](../../governanca/exportar_historicos.py) · [Ensaio concorrente](ensaio_operacao.py) | Iniciar duas exportações juntas. Cada lote visível deve conter os seis arquivos de uma única execução. |
| **Uma taxa muda dentro da resposta da Genie** | Na pergunta sobre eventos barrados por semana, trocamos **0,8177% por 1,49%**. O comparador aprovou a alteração porque arredonda ambas as frações para `0,01`. O valor gravado pelo projeto está correto. [Comparador](../../governanca/genie.py) · [Ensaio da taxa](ensaio_gabarito_e_saldos.py) | Aplicar precisão compatível com a unidade da métrica. A resposta original deve passar e uma diferença de 0,67 ponto percentual deve ser detectada nesta pergunta. |
| **A chave do snapshot contém data de emissão e data de referência** | O agrupamento automático escolheu a emissão e informou zero dias divergentes, com soma de 150 nos dois modelos. Ao indicar `--dia data_referencia`, apareceram dois dias divergentes e saldos finais de **50 e 100**. [Seleção da data](../../governanca/linhagem_base.py) · [Ensaio financeiro](ensaio_gabarito_e_saldos.py) | Havendo mais de uma data candidata na chave, exigir a data da posição ou uma indicação equivalente no modelo. |
| **Uma das 12 tabelas esperadas do Studio falta ou está pausada** | Com as demais bem-sucedidas o resumo disse **11 de 11** e aprovou a manhã. Quando a décima segunda aparece com falha explícita, o mesmo avaliador indica atenção. Um segundo ensaio mostrou o inverso para a carga diária: um backfill mais recente, de outro período, encobriu a execução válida do dia. [Conferência diária](../../carga_diaria/conferir_dia.py) · [Ensaio de cobertura](ensaio_conferencia_dia.py) | Conferir o conjunto de tabelas previsto para o dia e procurar a execução cujo intervalo contém a data solicitada. |
| **Uma execução ativa é mais antiga que três tentativas puladas** | Com três `SKIPPED` à frente de uma `RUNNING`, a consulta limitada às três últimas ocultou a carga ativa e o preflight liberou a rodada. [Preflight](../../noturno/noturno.py) · [Ensaio das fases](ensaio_operacao.py) | Confirmar diretamente a presença de execuções ativas, inclusive quando há tentativas posteriores já encerradas. |
| **A primeira publicação de uma nova coleta de tuning falha na tabela de colunas** | O resumo avançou para 05/12 enquanto colunas e recomendações continuaram em 04/12. O painel seleciona a última data de cada tabela separadamente. Uma nova tentativa alinhou as datas e preservou a coleta anterior. [Publicação e consultas do painel](../../tuning/tuning.py) · [Ensaio entre coletas](ensaio_operacao.py) | Exibir a mesma coleta completa em todo o painel ou sinalizar a coleta incompleta. |

## Gabarito da Genie e carga de 05/12

**As 30 respostas gravadas conferem.** Verificamos os pares de espaço e pergunta na configuração publicada e comparamos os valores das colunas correspondentes sem arredondamento. Foram 14 perguntas do analista e 16 do diretor, todas concluídas, sem corte. Das 110 linhas esperadas, uma só continha nulos nas colunas comparadas. As outras 109 coincidem com as 109 obtidas. O resultado confirma a rodada gravada. A repetibilidade em uma segunda rodada completa da mesma configuração continua em aberto. [Gabarito](../../governanca/genie/avaliacao.json) · [Conferência independente](ensaio_gabarito_e_saldos.py) · [Plano da v1.2](../../docs/VERSOES.md)

**Às 00:34 de Brasília**, a API de Jobs mostrava a carga diária agendada para 05:00, com a agenda ligada e zero execuções iniciadas em 05/12. A prova da coerência das versões dentro dessa carga ainda dependia da execução da manhã. Usamos apenas a leitura dos metadados do job. Os ensaios de falha usaram SQLite, arquivos temporários e respostas simuladas. O CI do commit passou nas verificações locais e pulou as etapas de bundles e BDD contra o Unity Catalog. [Saídas locais e consulta à agenda](VERIFICACAO.txt) · [CI do código avaliado](https://github.com/gustocezar/databricks_estudo/actions/runs/47473698089)

## Reprodução

Na raiz do projeto, execute os comandos abaixo. As asserções registram o comportamento de `eb0d649`, inclusive os defeitos observados. Uma alteração que os corrija pode fazer o ensaio histórico falhar. Os resultados desta rodada estão no [registro de execução](VERIFICACAO.txt).

```sh
python3 -B analise_independente/rodada_2026-12-05/ensaio_conferencia_dia.py
python3 -B analise_independente/rodada_2026-12-05/ensaio_gabarito_e_saldos.py
python3 -B analise_independente/rodada_2026-12-05/ensaio_operacao.py
```

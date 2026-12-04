# Reavaliação independente de 03/12/2026

**Duas situações ainda podem esconder uma divergência de saldo.** Reprocessar apenas o dia de uma baixa retroativa pode manter a parcela em aberto nas fotos seguintes. E duas carteiras com saldos diferentes no último dia podem coincidir na comparação financeira do spec. Reproduzimos ambos os casos em SQLite. A revisão cobre o código da manhã de 03/12. Os exemplos são sintéticos. [Versão avaliada, c2b62f6](https://github.com/gustocezar/databricks_estudo/commit/c2b62f6ff8887709e415758b91e23e588e06de1b) · [Revisão anterior, publicada em f57161d](https://github.com/gustocezar/databricks_estudo/blob/f57161defa3304c11d5c8bdb322c14059bf6cf41/analise_independente/REAVALIACAO_2026-12-02.md)

## O que mudou nos cinco casos de 02/12

| Caso anterior | Resultado desta rodada |
|---|---|
| 1. Chave de versão inválida após evento retroativo | O novo portão da Gold corrigiu as duas fotos posteriores e a segunda execução alterou zero linhas. Passaram 14 testes locais. Na versão avaliada, a medição e a implantação ainda estavam registradas em N35. [Ensaio de versões](../../carga_diaria/ensaios/coerencia_versoes.py) |
| 2. Cardinalidade rara e chave estrangeira composta | Os 101 pagamentos de 100 clientes agora produzem `N:1`. Entre os pares completos, o SQL detecta o órfão `(A, 2)` e conta a chave incompleta à parte. Passaram 34 testes. [Descoberta](../../governanca/descobrir_base.py) |
| 3. Saldos trocados entre canais | O comparador rejeitou a troca entre canais e a linha excedente. Aceitou a resposta correta reordenada. Passaram os nove testes. A atribuição de duas medidas dentro de uma linha ainda tem a falha descrita abaixo. [Comparador](../../governanca/genie.py) |
| 4. Exportação truncada pela paginação | O cliente buscou a segunda página e rejeitou página ausente, total divergente e truncamento. O exportador preservou a data anterior quando a leitura falhou. O lote versionado de 01/12 passou na conferência local, com 808,4 kB. [Cliente SQL](../../governanca/sql_util.py) · [Exportador](../../governanca/exportar_historicos.py) |
| 5. Falha ao consultar a carga ou o consumo | Os testes com erro de consulta restringiram a rodada às tarefas sem warehouse. A proteção ainda depende do estado que o serviço devolve quando a consulta tem sucesso. [Preflight do loop](../../noturno/noturno.py) |

## Casos para triagem

| Prioridade de análise | O que o ensaio mostrou | Critério para encerrar |
|---|---|---|
| Gold · baixa retroativa | Uma parcela figurava em aberto nos dias 1 a 4. Após a chegada de uma baixa do dia 2, a Silver do ensaio só justificava a foto do dia 1. Repor apenas o dia 2 preservou as fotos dos dias 3 e 4. O portão de versões encontrou zero incoerências, pois as chaves dessas linhas ainda eram válidas. [Notebook 30, linhas 63–72](../../carga_diaria/src/notebooks/30_fato_snapshot.py) · [Ensaio financeiro](ensaio_financeiro.py) | Comparar a presença de cada parcela por dia com a Silver após uma baixa tardia. Repor o intervalo do dia 2 ao 4 restabeleceu a foto esperada. |
| Paridade financeira · saldo por dia | Um modelo tinha saldos de 100 e 50. O outro, 50 e 100. O SQL gerado devolveu duas linhas, duas chaves e soma de 150 nos dois. Os saldos no último dia eram 50 e 100. A consulta gerada para a fato do projeto também soma `valor_total_pendente` sem restringir a data. [Comparação publicada, linhas 67–69](../../specs/ensaio_pos_venda_linhagem/COMPARACAO.md) · [Gerador, função sql_paridade](../../governanca/linhagem_base.py) | Conferir saldos no mesmo dia de referência e apontar as datas divergentes. A soma entre dias pode servir como controle adicional. A regra financeira é P07. |
| Históricos · publicação e retomada | Interromper a segunda substituição de arquivo numa regravação da mesma data deixou um CSV novo e cinco antigos. A conferência retornou sucesso. Em outro caso, um lote acima de 1 MB retornou erro, mas seu manifesto adiantou o início do lote seguinte. [Exportador, linhas 118–140 e 179–199](../../governanca/exportar_historicos.py) · [Ensaio de operação](ensaio_operacao.py) | Só tornar o lote visível e elegível para retomada depois de validar o conjunto inteiro. Uma interrupção deve preservar o lote anteriormente aprovado. |
| Loop noturno · fase da carga | Com consumo disponível e repositório limpo, `RUNNING` bloqueou a rodada. Uma execução em `WAITING_FOR_RETRY`, em `TERMINATING` ou sem fase liberou trabalho com warehouse. [Preflight, linhas 204–212](../../noturno/noturno.py) · [Ensaio de operação](ensaio_operacao.py) | Cobrir os estados intermediários. Quando a fase está ausente, restringir a rodada até confirmar que a carga terminou. |
| Genie · duas medidas na mesma linha | O registro publicado traz **265.252 pendências** e **91.805 clientes**. Ao trocar só os dois valores na resposta, mantendo a data e os nomes das colunas, o comparador aprovou a inversão. A resposta original preserva os valores corretos. [Respostas gravadas](../../governanca/genie/avaliacao.json) · [Ensaio da Genie](ensaio_descoberta_genie.py) | Comparar cada medida com a função que ela exerce na pergunta, aceitando os aliases correspondentes. A resposta original deve passar, e a inversão deve falhar. |
| Descoberta · relação sem valores observados | Para duas chaves de origem nulas e um pai cadastrado, o resultado foi `valores=0`, `sem_chave=2` e `1:1 [SQL]`, sem pergunta ao dono na etapa G3. [Descoberta, funções testar_relacoes e perguntas_relacoes](../../governanca/descobrir_base.py) · [Ensaio da relação](ensaio_descoberta_genie.py) | Exibir a cardinalidade como indeterminada quando faltarem chaves comparáveis e mostrar a contagem que motivou essa conclusão. |

## Cobertura e reprodução

A reavaliação offline da Genie informou 30/30 e marcou quatro respostas antigas no limite de dez linhas gravadas. Em uma delas, os dois SQLs limitam o resultado a dez. Para as outras três, o arquivo permite conferir apenas as linhas armazenadas. Nos blocos novos, passaram 22 casos de linhagem, 53 dos painéis, 37 de tuning e 47 do contrato. O contrato passou também no esquema oficial ODCS. A checagem estrutural dos cinco painéis apresentou zero erros, zero avisos e 11 dicas. [Saídas dos comandos](VERIFICACAO.txt) · [CI da versão avaliada](https://github.com/gustocezar/databricks_estudo/actions/runs/47112062105)

Os três comandos abaixo rodam da raiz do repositório, usam dados locais e incluem asserções sobre o comportamento de `c2b62f6`. Um código de saída zero confirma a reprodução do caso nessa versão. A validação dos bundles e os cenários BDD contra o Unity Catalog foram pulados no CI dessa revisão. A rodada não executou cargas, consultas no warehouse ou deploy.

```sh
python3 -B analise_independente/rodada_2026-12-03/ensaio_financeiro.py
python3 -B analise_independente/rodada_2026-12-03/ensaio_descoberta_genie.py
python3 -B analise_independente/rodada_2026-12-03/ensaio_operacao.py
```

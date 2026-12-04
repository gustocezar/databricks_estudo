# Reavaliação independente de 04/12/2026

**A proteção das chaves históricas da Gold foi implantada e medida. A conferência da manhã ainda pode aprovar o dia errado.** Num ensaio sem rede, a função que avalia 04/12 aceitou doze sucessos do Studio ocorridos exclusivamente em 05/12. A checagem do contrato e os painéis também avançaram desde a última rodada. Revimos os 13 commits entre o código avaliado em 03/12 e a versão posterior à entrega v1.1.0. [Código avaliado, c7fb4ec](https://github.com/gustocezar/databricks_estudo/commit/c7fb4ecb6b4f2550060e954a549f80d8d8eff2e1) · [Comparação dos commits](https://github.com/gustocezar/databricks_estudo/compare/c2b62f6ff8887709e415758b91e23e588e06de1b...c7fb4ecb6b4f2550060e954a549f80d8d8eff2e1) · [Rodada anterior publicada](https://github.com/gustocezar/databricks_estudo/blob/c0fbe79c30fdd1db4e5a47c6fe6d784724fa4651/analise_independente/rodada_2026-12-03/README.md)

## Melhorias com evidência publicada

| Bloco | O que a evidência permite afirmar |
|---|---|
| Gold e versões históricas (C19, N35) | O projeto mediu **34.026.469 fotos**, zero chaves de versão incoerentes, em **15,9 s** no warehouse. Em um schema temporário, o `MERGE` corrigiu duas fotos em **8,8 s**. O bundle da carga recebeu a correção. O tempo dentro da carga serverless e sua saída agendada ainda dependiam da primeira execução prevista para 05/12. [Registro das medições](https://github.com/gustocezar/databricks_estudo/blob/c7fb4ecb6b4f2550060e954a549f80d8d8eff2e1/docs/CHANGELOG.md) |
| Contrato da Gold | A tarefa implantada conferiu 17 tabelas em 46 segundos, com zero quebras e zero avisos. Nesta revisão, os 47 testes locais e a validação do contrato pelo esquema oficial ODCS passaram. [Notas da v1.1.0](../../docs/VERSOES.md) · [Verificação local](VERIFICACAO.txt) |
| Painéis | Recontamos os cinco registros publicados. São **39 datasets**, **38 com dados**, **122 consultas de widgets compiladas** e zero achados. O único dataset vazio corresponde ao alerta de sustentação, condição esperada em um dia sem alertas. A execução opcional de cada widget com dados segue pendente. [Resultado por painel](../../governanca/paineis/conferir.json) · [Escopo da verificação](../../docs/09_TESTADO_E_PENDENTE.md) |
| Tuning | O projeto mediu o uso de 30 dias e publicou 3 tabelas, 240 colunas e 3 recomendações para conferir a seleção de estatísticas pela otimização preditiva (T2, duas altas e uma média). O ganho de desempenho dependeria de aplicar uma recomendação e medir novamente. [Recomendações da coleta](../../tuning/pos_venda/recomendacoes.json) · [Uso medido](../../tuning/pos_venda/TUNING.md) |

**Sobre 03/12 (C22).** A decisão do dono foi registrar o dia sem reprocessá-lo. O projeto encontrou 7.767 eventos de extração e 225.918 fotos daquela data. A lacuna registrada foi operacional, na execução da carga, do Studio e da sonda. O exemplo de baixa tardia da análise independente usa dados sintéticos e nenhuma evidência o vincula a esse dia. [Decisão e contagens](https://github.com/gustocezar/databricks_estudo/blob/c7fb4ecb6b4f2550060e954a549f80d8d8eff2e1/docs/CHANGELOG.md)

## 1. A conferência diária aceita evidência de outra data ou incompleta

Passamos quatro cenários à função `avaliar` usada por `conferir_dia.py`. O controle tinha carga, avaliações e contagens válidas para 04/12. Ele recebeu quatro resultados `ok`. Depois alteramos uma única entrada por vez. Todos os cenários abaixo também receberam quatro resultados `ok`. [Código da conferência, linhas 34–82](../../carga_diaria/conferir_dia.py) · [Ensaio e controle](ensaio_conferencia_dia.py)

| Única alteração no controle | Resultado observado | Critério de correção |
|---|---|---|
| As doze avaliações do Studio ocorreram às 06:31 de **05/12**. | A conferência declarou as doze avaliações bem-sucedidas para **04/12**. O filtro só tem limite inferior. | Exigir evidência datada dentro da janela de 04/12, no fuso de Brasília. Quando a última execução disponível for de outro dia, indicar que a data solicitada ainda precisa de comprovação. |
| A carga começou em 04/12 e reprocessou apenas **01/11**. | O início do job bastou para aprovar a carga. O intervalo publicado pelo notebook ficou fora da decisão. | Conferir se o intervalo da foto contém o dia solicitado ou rotular explicitamente a execução como reprocessamento de outro período. |
| A saída da Gold só informou zero incoerências depois da correção. As contagens de linhas conferidas e da fato estavam ausentes. | O texto `None de None conferidas` recebeu `ok`. | Exigir contagens inteiras presentes e coerentes antes de aprovar a cobertura. Diferenciar zero medido de campo ausente. |

## 2. Uma republicação interrompida pode esvaziar as colunas de tuning

Repetimos a publicação da mesma coleta chamando `cmd_publicar` com os JSONs públicos do projeto e um executor SQLite. Na segunda passagem simulamos falha no `INSERT` das colunas, depois do `DELETE` daquele dia. Cada instrução anterior já havia sido confirmada. [Publicação, linhas 705–727](../../tuning/tuning.py) · [Ensaio com nova tentativa](ensaio_publicacao_tuning.py)

| Estado da mesma coleta | Tabelas | Colunas | Recomendações |
|---|---:|---:|---:|
| Publicação completa | 3 | 240 | 3 |
| Após a falha simulada | 3 | **0** | 3 |
| Após nova tentativa completa | 3 | 240 | 3 |

Enquanto a nova tentativa não termina, um leitor pode encontrar recomendações e nenhuma coluna da coleta que as originou. O critério de correção é interromper uma republicação em cada etapa e verificar que os leitores continuam vendo uma coleta completa, inclusive durante a recuperação. A publicação real de 04/12 consta como bem-sucedida. [Registro da versão](../../docs/VERSOES.md)

## Resultado dos seis casos de 03/12

Reexecutamos os três ensaios históricos sobre o código atual. Os seis casos ainda se reproduzem. As correções anteriores da paginação SQL, da troca de saldos **entre** canais e das chaves de versão da Gold continuam passando nos testes do projeto. [Saídas obtidas em 04/12](VERIFICACAO.txt)

| Onde | Resultado nesta versão |
|---|---|
| Saldo da Gold após baixa tardia | Repor só o dia 2 deixou a parcela também nos dias 3 e 4. Repor até o dia 4 restaurou o saldo esperado. |
| Comparação financeira do spec | Os dois modelos empataram na soma de 150, com saldos de **50 e 100** no último dia. |
| Exportação de históricos | Uma interrupção deixou um CSV novo e cinco antigos, e a conferência aprovou. Um lote reprovado pelo tamanho também serviu de ponto de retomada. |
| Loop noturno | `RUNNING` bloqueou. `WAITING_FOR_RETRY`, `TERMINATING` e fase ausente liberaram a rodada no ensaio. |
| Genie | Trocar **265.252 pendências** por **91.805 clientes** dentro da mesma linha continuou passando no comparador. O registro original tem os valores corretos. |
| Descoberta | Duas chaves de origem nulas e zero valores comparáveis ainda produziram `1:1 [SQL]`. |

## Como repetir

Da raiz do repositório, rode os dois ensaios abaixo. Os comandos da rodada anterior também constam no registro de execução. Nos ensaios independentes, o código de saída zero significa que a versão avaliada apresentou o comportamento descrito.

```sh
python3 -B analise_independente/rodada_2026-12-04/ensaio_conferencia_dia.py
python3 -B analise_independente/rodada_2026-12-04/ensaio_publicacao_tuning.py
```

Os ensaios desta rodada usam Python, SQLite e respostas simuladas. As medições no Databricks vieram dos registros publicados pelo projeto. O CI da base passou nas verificações locais, incluindo a tarefa 40 e a conferência da manhã. As etapas de validação dos bundles e de BDD contra o Unity Catalog foram puladas. [CI do commit avaliado](https://github.com/gustocezar/databricks_estudo/actions/runs/47336347385)

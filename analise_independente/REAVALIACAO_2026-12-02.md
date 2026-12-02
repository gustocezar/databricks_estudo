# Reavaliação independente · 2 de dezembro de 2026

**Os cinco achados da primeira revisão têm correção no código publicado.** Para quem usa o projeto como referência, eu priorizaria agora dois pontos: como a Gold recompõe versões depois de uma carga fora de ordem e como o spec 2.3 identifica relações entre tabelas. Ambos podem mudar a interpretação do modelo financeiro sem causar erro na execução. A comparação abrange 48 commits e 150 arquivos alterados entre a primeira revisão e a versão `78f7ad8` da `main`. [Comparação no GitHub](https://github.com/gustocezar/databricks_estudo/compare/16438c9719a4494bffed0729f07645e66d3c1bc6...78f7ad86b7f26172b27e5594872048750a0862f0) · [Revisão original](README.md)

## Resultado dos cinco achados anteriores

| Achado | O que mudou | Evidência e alcance |
|---|---|---|
| 1. Reposição das fotos da Gold | O notebook publica o intervalo com um único `INSERT … REPLACE WHERE`. | Conferi o comando. O projeto relata que injetou uma falha numa tabela de ensaio e que as fotos anteriores permaneceram disponíveis. O manual de sustentação ainda descreve a antiga sequência de duas escritas, na seção 6. [Notebook](../carga_diaria/src/notebooks/30_fato_snapshot.py) · [Ensaio](../carga_diaria/ensaios/fato_atomica.py) · [Manual](../docs/07_SUSTENTACAO.md) |
| 2. Backfill de mais de oito parcelas | A janela de parcelas leva em conta o início do intervalo e até 90 dias entre vencimento e evento. | Conferi a seleção no notebook. O projeto registra equivalência de contagem e soma dos hashes entre um lote de nove meses e cinco lotes menores, além de cinco comparações de dias isolados. [Gerador de eventos](../carga_diaria/src/notebooks/10_gerar_eventos.py) · [Ensaio com o SQL gerado](../carga_diaria/ensaios/janela_parcelas.py) |
| 3. Saldo 30 dias antes | Os dois painéis AI/BI buscam a data exata de calendário, como a medida do Power BI. | Executei a parte de comparação das duas consultas versionadas em SQLite. Em 01/06, ambas buscaram 02/05 mesmo sem a foto de 16/05. Ao retirar também 02/05, ambas devolveram nulo. [Ensaio dos painéis](ensaio_paineis_genie.py) |
| 4. Dependência do DQX Studio | Na trilha A, a tarefa termina antes de criar o cliente do workspace. A trilha B continua consultando o app. | Conferi a ordem das chamadas e a passagem do parâmetro pelo job. O projeto registra uma execução da trilha A concluída em 16 segundos e a rejeição do valor inválido C. [Notebook da tarefa](../carga_diaria/src/notebooks/40_ligar_dqx_studio.py) · [Job](../carga_diaria/resources/carga_diaria.job.yml) |
| 5. Comando para desligar a agenda | O guia usa uma variável explícita para pausar. A configuração geral é `PAUSED` e trilha A. O target `dev` do autor escolhe `UNPAUSED` e trilha B. | Conferi o YAML, o comando de desligamento e o primeiro deploy do roteiro para outro workspace. Copiar o target sem adaptá-lo ainda aplica as escolhas do autor, como documentado. [Bundle](../carga_diaria/databricks.yml) · [Guia da carga](../carga_diaria/README.md) · [Passo de implantação](../specs/aplicar-base-bruta/PASSO_A_PASSO.md) |

Os resultados de execução no Databricks acima são os publicados pelo projeto nas entradas “Análise independente” e “Pendências da revisão”. Os ensaios desta reavaliação usaram dados sintéticos locais. [Changelog no commit avaliado](https://github.com/gustocezar/databricks_estudo/blob/78f7ad86b7f26172b27e5594872048750a0862f0/docs/CHANGELOG.md)

## Achados atuais

### 1. Um backfill fora de ordem pode deixar uma foto sem a versão do cliente

A dimensão histórica é recalculada a partir dos eventos. Sua chave depende do cliente e da data em que a versão começou. No exemplo, o perfil A aparece no dia 1 e o perfil B no dia 3. A foto do dia 3 grava a chave de B iniciada no dia 3. Quando chega um evento atrasado do dia 2 já com B, a dimensão move o início de B para o dia 2. Reprocessar apenas o dia 2 deixa a foto do dia 3 apontando para uma chave que saiu da dimensão. O saldo gravado permanece, mas uma consulta por perfil histórico pode deixar de classificá-lo. [Dimensão de cliente, linhas 156–177](../carga_diaria/src/notebooks/20_gold_dims.py) · [Escrita da foto e associação por vigência, linhas 58–77](../carga_diaria/src/notebooks/30_fato_snapshot.py)

**Prova e critério de correção.** Reproduzi a transição em um modelo mínimo SQLite. Recalcular também a foto do dia 3 recompõe a associação. Um teste de integração deve carregar os dias 1 e 3, inserir o dia 2 depois e verificar se as fotos afetadas ainda encontram a versão correta para sua data. A ocorrência desse caso no workspace permanece sem medição. [Ensaio de relações e versões](ensaio_relacoes.py)

### 2. O detector do spec 2.3 pode atestar cardinalidade e integridade incorretas

Executei a função `testar_relacoes` com o adaptador SQLite do próprio projeto. Com **101 pagamentos de 100 clientes**, incluindo um cliente com dois pagamentos, a relação recebeu o rótulo `1:1`. O código usa a média de linhas por valor e só muda para `N:1` acima de 1,05. Em outro exemplo, os pares válidos eram `(A, 1)` e `(B, 2)`. A origem referenciava `(A, 2)`. A função testou as colunas separadamente e devolveu **zero órfãos em ambas**. A junção pelo par completo encontrou a referência inválida. Esses resultados são apresentados ao dono da base como evidência SQL para decidir o modelo. [Montagem das relações e limiar, linhas 182–208](../governanca/descobrir_base.py) · [Consulta de órfãos, linhas 276–290](../governanca/descobrir_base.py) · [Ensaio com os dois casos](ensaio_relacoes.py)

**Critério de correção.** Para declarar `1:1`, verificar a unicidade exata dos dois lados. Para uma FK composta, preservar a identidade da restrição e verificar a tupla completa. Os dois casos acima devem produzir, respectivamente, `N:1` e um par órfão.

### 3. O avaliador da Genie aceita valores corretos atribuídos ao canal errado

Passei à função usada pelo projeto dois saldos esperados, A = 100 e B = 200. O comparador aprovou A = 200 e B = 100. Também aprovou uma resposta com uma terceira linha inesperada. Ele descarta o texto e verifica a presença de cada número. Há um exemplo no resultado publicado em que sete linhas esperadas e seis obtidas foram aprovadas: a linha ausente tinha faixa e saldo nulos. Isso delimita o significado dos **30/30**. Os contraexemplos demonstram uma falha do avaliador; a atribuição incorreta de saldos reais pela Genie permanece sem evidência. [Comparador, linhas 385–411](../governanca/genie.py) · [Respostas versionadas](../governanca/genie/avaliacao.json) · [Ensaio](ensaio_paineis_genie.py)

**Critério de correção.** Comparar linhas completas, mantendo a associação entre as dimensões e suas medidas, as repetições e uma política explícita para linhas nulas. Reordenar as mesmas linhas deve passar. Trocar saldos entre canais ou adicionar uma linha deve reprovar.

### 4. A exportação pode aprovar um histórico incompleto quando o SQL devolve várias páginas

O cliente lê a primeira lista de linhas retornada pela Statement Execution API. O exportador usa o tamanho dessa mesma lista para preencher o manifesto e, depois, confere o CSV contra ele. Em uma resposta simulada com duas linhas divididas em duas páginas, o cliente fez uma chamada e devolveu apenas a primeira linha. Assim, CSV e manifesto podem concordar entre si mesmo com registros faltando. A pasta publicada de 01/12 passou na conferência local. A comparação com a origem desse lote exigiria acesso aos dados. [Cliente, linhas 30–42](../governanca/sql_util.py) · [Exportação, linhas 130–155](../governanca/exportar_historicos.py) · [Paginação na API da Databricks](https://docs.databricks.com/api/statement-execution/v1/get-statement-result)

**Critério de correção.** Consumir as páginas até o fim e conferir o total com o manifesto da API antes de aceitar a exportação. Uma falha em uma página intermediária deve impedir que o lote avance a data de retomada. [Ensaio com a resposta da API simulada](ensaio_operacao.py)

### 5. O loop noturno pode liberar trabalho sem conhecer o estado da carga nem o consumo

Executei a função de verificação inicial com respostas simuladas. Quando a carga foi informada como ativa, a função bloqueou a rodada. Quando a consulta às execuções e a leitura do billing falharam, devolveu `ok: true`. Pelo roteiro, esse retorno autoriza o ciclo normal. Uma indisponibilidade de consulta pode, portanto, permitir trabalho que disputa recursos com a carga ou depende de cota. [Verificação inicial, linhas 159–201](../noturno/noturno.py) · [Tratamento do resultado pelo agente](../noturno/PROMPT.md) · [Ensaio isolado](ensaio_operacao.py)

**Critério de correção.** Representar explicitamente o estado desconhecido. O ciclo deve impedir tarefas que disputem recursos quando o estado da carga for desconhecido e restringir o trabalho ao que dispensa warehouse quando o consumo não puder ser verificado.

## Verificação e limites

O spec 2.3 acrescentou descoberta de grão, identidade entre valores financeiros, relações e linhagem. **Passaram localmente 30 testes de descoberta, 23 do catálogo de regras e 38 do detector de cenário.** A descoberta acertou os exemplos de duplicatas e órfãos da suíte original. O novo ensaio acrescenta repetição rara e referência composta. Também passaram a validação da documentação e a conferência dos históricos exportados. [Spec 2.3, seção 13](../specs/aplicar-base-bruta/SPEC.md) · [Saídas locais](VERIFICACAO_2026-12-02.txt)

O GitHub Actions concluiu as verificações locais na revisão `78f7ad8`. No job `bundles`, a validação dos bundles e os cenários BDD contra o Unity Catalog aparecem como pulados. Os ensaios abaixo usam Python e SQLite. A execução do pipeline, do motor DAX e da descoberta do spec 2.3 sobre a Bronze real ficou fora desta revisão. O projeto também registra que sua validação da descoberta sobre a Bronze ficou pendente por cota. [Etapas do CI](https://github.com/gustocezar/databricks_estudo/actions/runs/46969263809/job/143779201205) · [Registro desta execução](VERIFICACAO_2026-12-02.txt)

Para repetir os contraexemplos na raiz do checkout:

```sh
python3 -B analise_independente/ensaio_relacoes.py
python3 -B analise_independente/ensaio_paineis_genie.py
python3 -B analise_independente/ensaio_operacao.py
```

Os ensaios documentam o comportamento deste commit. Nos contraexemplos, o sucesso do script indica que foi possível reproduzir o problema. Os critérios de correção acima especificam o resultado esperado depois de um ajuste.

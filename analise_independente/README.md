# Análise independente do projeto de pós-venda

**Vai pedir uma revisão a outra LLM?** Ela começa pela [orientação](ORIENTACAO.md): limites, o que ler, o que responder e como provar.

**Rodada de 26/12/2026.** Revisão da v1.18.0: 3 achados de prioridade 1 (dado pessoal no HTML, travas ausentes no comando de mudança e relatório sobrescrito no lote), repetidos e corrigidos no mesmo dia. [Ler a rodada](rodada_2026-12-26/README.md) · [Triagem do projeto](rodada_2026-12-26/TRIAGEM.md)

**Rodada de 25/12/2026.** Revisão feita por outra LLM antes da v2.0.0: 9 achados, com 7 contraprovas repetidas e corrigidas no mesmo dia. [Ler a rodada](rodada_2026-12-25/README.md) · [Triagem do projeto](rodada_2026-12-25/TRIAGEM.md) · [Reavaliação](rodada_2026-12-25/REAVALIACAO.md), com 5 brechas novas, também corrigidas · [Segunda reavaliação](rodada_2026-12-25/REAVALIACAO_2.md), que aprovou a versão para o teste externo

**Rodada de 23/12/2026.** A revisão da v1.16.0 reproduziu a conquista indevida com uma linha duplicada. A v1.17.0 bloqueia a geração e a conferência, e a prévia ainda sugere a conquista incorreta. [Ler a rodada](rodada_2026-12-23/README.md) · [Reavaliação da v1.17.0](rodada_2026-12-23/REAVALIACAO_V1.17.0.md)

**Rodada de 22/12/2026.** A revisão da v1.14.1 confirma as duas correções de aceite e reproduz dois problemas nas apresentações HTML: um total parcial tratado como completo e a aprovação de um índice quebrado ou ausente. [Ler a rodada](rodada_2026-12-22/README.md)

**Rodada de 20/12/2026.** A revisão confirma as correções anteriores e verifica a adoção após a v1.12.0, incluindo o roteiro do teste externo, o harness e dois limites de aceite reproduzíveis. [Ler a rodada](rodada_2026-12-20/README.md)

**Rodada de 14/12/2026.** A revisão da v1.7.0 e da fábrica P54 confirma as correções anteriores, reavalia o fluxo do primeiro piloto real e reproduz dois limites de aceite. [Ler a rodada](rodada_2026-12-14/README.md) · [Triagem do projeto](rodada_2026-12-14/TRIAGEM.md): os dois limites corrigidos em `3366bfb`, e o relatório externo (Kimi) conferido

**Rodada de 10/12/2026.** As barreiras de 08/12 foram reavaliadas. O parecer mostra o fluxo do primeiro piloto real, o valor técnico medido e os limites ainda reproduzíveis no E9, na deriva e na regressão. [Ler a rodada de 10/12](rodada_2026-12-10/README.md)

**Adoção, fluxo e valor · 08/12/2026.** A revisão confirma as duas correções de multibase e avalia como aplicar o framework, que valor ele já demonstrou e onde os novos controles permitem um falso aceite. [Ler a avaliação de adoção](rodada_2026-12-08_fluxo_e_valor/README.md)

**Rodada de 08/12/2026.** Os testes de locação e energia passaram após as correções de 07/12. A nova rodada reproduz dois problemas de reaplicação com tarefas próprias e coletas de várias bases no mesmo dia. [Ler a rodada de 08/12](rodada_2026-12-08/README.md)

**Rodada de 07/12/2026.** Locação e energia exercitam os módulos fora dos pilotos existentes. A revisão traz os testes de reaplicação e os resultados da reconciliação, do versionamento de KPIs e da maturidade. [Ler a rodada de 07/12](rodada_2026-12-07/README.md)

**Rodada de 06/12/2026.** A revisão confirma a carga de 05/12, reconcilia os gabaritos de pós-venda e crédito e reproduz falhas no planejamento modular e nos indicadores dos pilotos. [Ler a rodada de 06/12](rodada_2026-12-06/README.md)

**Rodada de 05/12/2026.** Sete correções confirmadas nos casos originais, C26 ainda aberto e as 30 respostas da Genie conferidas. A pasta inclui os ensaios sobre precisão de taxas, comparação de saldos por data e publicação simultânea de históricos. [Ler a rodada de 05/12](rodada_2026-12-05/README.md)

**Rodada de 04/12/2026.** A v1.1.0 trouxe medições da Gold, do contrato e dos painéis. A revisão repete os seis casos de 03/12 e testa a conferência diária e a republicação do tuning. [Ler a rodada de 04/12](rodada_2026-12-04/README.md)

**Rodada de 03/12/2026.** Resultado das correções nos cinco casos de 02/12, com ensaios sobre saldos históricos, descoberta de relações, Genie, históricos exportados e operação da carga. [Ler a rodada de 03/12](rodada_2026-12-03/README.md)

**Reavaliação de 02/12/2026.** A revisão do commit `78f7ad8` encerra os cinco achados históricos abaixo e apresenta os novos casos reproduzidos, incluindo os do spec 2.3. [Abrir a reavaliação](REAVALIACAO_2026-12-02.md)

**Base da revisão** — `gustocezar/databricks_estudo`, branch `main`, commit de 26/11/2026. Os links dos achados apontam para essa versão, para que a revisão continue verificável quando a branch avançar. [Commit 16438c9](https://github.com/gustocezar/databricks_estudo/commit/16438c9719a4494bffed0729f07645e66d3c1bc6)

O projeto permite seguir uma parcela de seguro desde a abertura da pendência até a baixa. A Silver guarda o histórico de mudanças. A Gold produz uma foto por dia de cada pendência em aberto, que serve de base aos indicadores financeiros. O grão explícito ajuda a interpretar o saldo, e os cenários de negócio e o catálogo de regras com vigência permitem conferir parte do comportamento separadamente da carga. [Fluxo e grão da carteira, linhas 3–49](https://github.com/gustocezar/databricks_estudo/blob/16438c9719a4494bffed0729f07645e66d3c1bc6/carga_diaria/README.md) · [Ensaio de vigência, linhas 78–100](https://github.com/gustocezar/databricks_estudo/blob/16438c9719a4494bffed0729f07645e66d3c1bc6/regras/catalogo/README.md)

**Prioridade de revisão.** Comece pelos achados 1 e 2 se a intenção for confiar no histórico financeiro. Eles afetam a disponibilidade das fotos já publicadas e a integridade dos eventos que alimentam uma reconstrução. Para implantar em outro workspace, confira também os achados 4 e 5 antes do primeiro deploy.

## 1. Uma falha entre a exclusão e a reposição pode abrir uma lacuna na Gold

O notebook executa um `DELETE` das fotos do intervalo e em seguida um `INSERT` que as reconstrói a partir da Silver. São chamadas separadas. Se a inserção falhar depois da exclusão, os consumidores da Gold perdem acesso àquele período até um reprocessamento bem-sucedido. A sequência está no código. A ocorrência e a duração de uma lacuna no ambiente do autor ficaram fora da medição. [Escrita da fato, linhas 43–55](https://github.com/gustocezar/databricks_estudo/blob/16438c9719a4494bffed0729f07645e66d3c1bc6/carga_diaria/src/notebooks/30_fato_snapshot.py)

**Critério de correção.** Em uma tabela de ensaio, simular uma falha durante a reposição de um intervalo que já contém fotos. A versão anterior deve continuar disponível aos leitores até a publicação completa da nova. Uma substituição atômica do intervalo atende a esse critério.

## 2. Um backfill longo pode excluir parcelas consideradas pela execução diária

O guia admite qualquer intervalo para o backfill. O gerador calcula o índice da última parcela pela **data final** e considera no máximo oito parcelas de cada apólice. Só depois aplica o filtro das datas dos eventos. Para uma apólice mensal com vencimento no dia 20, executar de **21/05/2026 a 21/02/2027** de uma vez exclui os vencimentos de maio e junho. Executar por dia considera os dez vencimentos. O teste demonstra a exclusão de **candidatas**. A geração de um evento de inadimplência ainda depende do hash usado pelo simulador. [Intervalos anunciados, linhas 63–73](https://github.com/gustocezar/databricks_estudo/blob/16438c9719a4494bffed0729f07645e66d3c1bc6/carga_diaria/README.md) · [Seleção de parcelas e eventos, linhas 348–381](https://github.com/gustocezar/databricks_estudo/blob/16438c9719a4494bffed0729f07645e66d3c1bc6/carga_diaria/gerar_carga.py)

**Critério de correção.** A partir de duas bases vazias e da mesma origem, carregar um período superior a oito meses, primeiro em lote e depois por dia. Comparar as chaves, os tipos de evento e suas multiplicidades na Bronze. Usar bases separadas evita que a regra de ignorar dias já carregados esconda a diferença.

## 3. Uma foto ausente muda o significado de “saldo 30 dias antes”

O cartão de saldo do AI/BI usa `LAG(saldo, 30)` sobre as fotos disponíveis. A medida do Power BI procura a data da foto subtraída de 30 dias corridos. O experimento local usa um saldo sintético distinto por dia, com referência em **01/06/2026**. [Consulta do AI/BI, linhas 34–47](https://github.com/gustocezar/databricks_estudo/blob/16438c9719a4494bffed0729f07645e66d3c1bc6/paineis_financeiros/gerar_paineis.py) · [Cartão de saldo, linhas 273–276](https://github.com/gustocezar/databricks_estudo/blob/16438c9719a4494bffed0729f07645e66d3c1bc6/paineis_financeiros/gerar_paineis.py) · [Filtro de data do DAX, linhas 156–159](https://github.com/gustocezar/databricks_estudo/blob/16438c9719a4494bffed0729f07645e66d3c1bc6/paineis_financeiros/powerbi/gerar_powerbi.py) · [Medida de saldo, linhas 212–215](https://github.com/gustocezar/databricks_estudo/blob/16438c9719a4494bffed0729f07645e66d3c1bc6/paineis_financeiros/powerbi/gerar_powerbi.py)

| Fotos disponíveis | Data e saldo pela posição da foto | Data e saldo pelo calendário |
|---|---|---|
| Série completa | 02/05 · 101 | 02/05 · 101 |
| Série sem 16/05 | 01/05 · 100 | 02/05 · 101 |

**Critério de correção.** Para um cartão rotulado “30 dias antes”, buscar a mesma data de calendário nas duas ferramentas e explicitar o resultado esperado quando essa data também estiver ausente. A conferência publicada de 21 indicadores coincidiu para a foto avaliada. O projeto registra que aproximou as medidas DAX em SQL e que a abertura no Power BI Desktop ficou pendente. [Validação publicada, linhas 64–74](https://github.com/gustocezar/databricks_estudo/blob/16438c9719a4494bffed0729f07645e66d3c1bc6/paineis_financeiros/powerbi/README.md)

## 4. A última tarefa da carga compartilhada pressupõe a instalação do DQX Studio

A trilha A oferece qualidade como biblioteca, e seu job dedicado pode operar sem o app. A incompatibilidade aparece quando se reutiliza também o bundle de **carga diária**. Depois da Gold e das métricas, esse job sempre executa o notebook que consulta `apps.get("dqx-studio")`. Em um workspace sem o app, a carga pode publicar os dados e terminar com erro na última tarefa. O roteiro de reconstrução coloca o primeiro backfill antes da instalação do Studio. [Trilhas A e B, linhas 40–44](https://github.com/gustocezar/databricks_estudo/blob/16438c9719a4494bffed0729f07645e66d3c1bc6/README.md) · [Dependências do job, linhas 51–66](https://github.com/gustocezar/databricks_estudo/blob/16438c9719a4494bffed0729f07645e66d3c1bc6/carga_diaria/resources/carga_diaria.job.yml) · [Consulta ao app, linhas 15–21](https://github.com/gustocezar/databricks_estudo/blob/16438c9719a4494bffed0729f07645e66d3c1bc6/carga_diaria/src/notebooks/40_ligar_dqx_studio.py) · [Ordem de instalação, linhas 350–356](https://github.com/gustocezar/databricks_estudo/blob/16438c9719a4494bffed0729f07645e66d3c1bc6/docs/02_PLAYBOOK.md)

**Critério de correção.** A configuração da trilha A deve permitir concluir a carga compartilhada sem consultar o Studio. Na trilha B, a tarefa deve continuar verificando o estado do app antes da avaliação agendada.

## 5. A instrução para desligar a agenda deixa a carga ligada

O README da carga orienta fazer deploy sem a variável para desligar a agenda. O bundle define `carga_schedule_status=UNPAUSED` como padrão e o job usa essa variável no agendamento das 05h, no fuso de São Paulo. O padrão ligado foi uma decisão registrada para o workspace do autor. A divergência está na instrução de desligamento e no passo de implantação em outro workspace que promete uma agenda pausada. [Instrução de desligamento, linhas 76–83](https://github.com/gustocezar/databricks_estudo/blob/16438c9719a4494bffed0729f07645e66d3c1bc6/carga_diaria/README.md) · [Padrão do bundle, linhas 5–8](https://github.com/gustocezar/databricks_estudo/blob/16438c9719a4494bffed0729f07645e66d3c1bc6/carga_diaria/databricks.yml) · [Agenda do job, linhas 23–26](https://github.com/gustocezar/databricks_estudo/blob/16438c9719a4494bffed0729f07645e66d3c1bc6/carga_diaria/resources/carga_diaria.job.yml) · [Passo de implantação, linhas 70–73](https://github.com/gustocezar/databricks_estudo/blob/16438c9719a4494bffed0729f07645e66d3c1bc6/specs/aplicar-base-bruta/PASSO_A_PASSO.md)

**Critério de correção.** Nos passos que prometem pausar a carga, documentar explicitamente `--var="carga_schedule_status=PAUSED"` e conferir que o valor resolvido de `schedule.pause_status` é `PAUSED`.

## Como repetir as verificações

Na raiz do repositório, execute o exemplo abaixo com Python 3. Ele usa a biblioteca padrão e um banco SQLite em memória. O script verifica as fórmulas do commit com dados sintéticos e encerra com erro se o resultado mudar. Para avaliar uma correção futura no projeto, aplique os critérios acima à implementação atualizada.

```sh
python3 -B analise_independente/reproduzir.py
```

Para conferir também o catálogo e a documentação do projeto, use um Python com PyYAML instalado. Os comandos funcionam localmente.

```sh
python3 -B regras/catalogo/gerar_catalogo.py testar
python3 -B regras/catalogo/gerar_catalogo.py validar
python3 -B docs/validar_docs.py
```

**Resultado da revisão.** Passaram os dois experimentos, os 17 testes do catálogo, a validação das 14 regras e o validador da documentação. O registro inclui os comandos, as versões e as respectivas saídas. No GitHub Actions, o primeiro job desse commit foi bloqueado antes de iniciar por um problema de faturamento informado pelo serviço. A execução do pipeline em Databricks e a avaliação do relatório em Power BI permanecem fora do escopo desta reprodução local. [Script dos experimentos](reproduzir.py) · [Registro de execução](verificacao.txt) · [Execução do GitHub Actions](https://github.com/gustocezar/databricks_estudo/actions/runs/45894254088)

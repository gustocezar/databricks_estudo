# Reavaliação independente de 08/12/2026

**As sete falhas dos ensaios de 07/12 deixaram de ocorrer.** O planejador voltou a gerar as 54 tarefas, e as verificações de KPI, reconciliação e maturidade passaram nos casos originais. O framework já serve para um piloto de regras e qualidade. Para usar um mesmo roteiro ou painel em vários projetos, dois casos ainda precisam de correção. O replanejamento apaga tarefas próprias do domínio e o resumo do tuning pode misturar uma coleta completa com outra incompleta do mesmo dia. [Rodada de 07/12](../rodada_2026-12-07/README.md) · [Ensaios de 08/12](ensaio_multibase.py)

A base avaliada foi a `main` em `3f6239d`, 21 commits depois da rodada anterior. A v1.4.0 fechou o módulo de governança e consumo. A v1.4.1 incluiu o painel do tuning publicado e a correção da varredura que contava cópias locais de painéis. O projeto registra 38 de 38 pares de KPI iguais na primeira sonda agendada e três mudanças de schema explicadas. Essas são evidências gravadas no projeto. [Commit avaliado](https://github.com/gustocezar/databricks_estudo/commit/3f6239d5196a7629fd0ef71070b5ebc285442240) · [Release v1.4.1](https://github.com/gustocezar/databricks_estudo/releases/tag/v1.4.1) · [Registro da sonda](../../noturno/noites/2026-12-08.md)

## Correções conferidas

| Caso | Resultado local |
|---|---|
| Planejamento (N58, P50) | **6 de 6.** Ampliar locação de qualidade para o plano completo devolve 54 de 54 tarefas e mantém o progresso. Recusar uma redução conserva os três arquivos, e repetir o comando produz os mesmos arquivos. [Ensaio do planejador](../teste_reaplicacao/testar_planos.py) |
| Regras e nota (P41 e P51) | **24 de 24 julgamentos e 6 de 6 notas** em locação e energia. O ensaio local confirmou a versão de regra no dia da mudança e os vetos do gabarito. O validador de vigência passou nos 20 casos, incluindo a mutação só no ramo DQX. [Ensaio de regras](../teste_reaplicacao/testar_qualidade.py) · [Validador de vigência](../../regras/catalogo/eval_vigencia.py) |
| Observabilidade (N69 a N72) | **4 de 4**, incluindo o SQL em DuckDB. A nova versão do KPI aparece como `sem_conferencia` até ter medição própria. Um dia só no destino aparece como divergência. A maturidade identifica os pares ausentes e reconhece a regra P0 aprovada. [Ensaio de observabilidade](../teste_reaplicacao/testar_observabilidade.py) |
| Antes × depois e históricos | `checar` passou em crédito (9 de 9 dimensões) e sinistros (1 medida e 8 fora do plano). O quadro de crédito já usa 38 ativos, 22 tabelas com chave e 413 colunas descritas. O lote assinado de 08/12 passou em `exportar_historicos.py conferir` (471,1 kB). [E9 de crédito](../../specs/piloto_credito/ANTES_DEPOIS.md) · [E9 de sinistros](../../specs/piloto_sinistros/ANTES_DEPOIS.md) · [Manifesto do lote](../../historicos/2026-12-08/manifesto.json) |

## Novos achados para triagem

| Prioridade | Caso observado | Critério de correção |
|---|---|---|
| Alta · tuning em várias bases (P47, N68) | Publiquei locação no banco de teste e inseri em `tabelas` uma linha da energia do mesmo dia, sem marca em `publicacoes`. A consulta real do resumo mudou de **1 para 2 tabelas** e de **20 para 110 colunas fora da janela**. O selo seleciona uma data com alguma base válida. O resumo filtra apenas essa data e incorpora a base incompleta. A prova registrada de implantação usou uma base. [Consulta do painel](../../tuning/tuning.py) · [Conferência do N68](../../docs/CHANGELOG.md) | Em um mesmo dia, cada dataset deve ler apenas os pares de base e coleta que passaram pelas contagens de publicação. A gravação parcial de uma base deve preservar o resumo da base já publicada. |
| Média · tarefas próprias no plano (P50, N58) | Acrescentei ao projeto de locação a tarefa pendente `T9.9 Conferir devolução por contrato` com seu gabarito. A CLI reconheceu o identificador. Ao ampliar para todos os módulos, o comando saiu com sucesso e apagou a tarefa e o gabarito. A mesclagem recupera a tarefa extra, mas o filtro seguinte a descarta. [Planejador](../../governanca/modulos.py) | Ampliar o plano deve conservar a tarefa própria e seu gabarito, ou explicitar quais itens locais precisam de uma decisão antes de gravar. |

O planejamento e o catálogo de qualidade podem ser reaplicados por projeto. Para o primeiro piloto, vale guardar os critérios do domínio junto às regras e conferir o checklist após cada ampliação. A consolidação do tuning para várias bases exige isolamento da coleta por base. O fechamento E9, os KPIs e a maturidade continuam exigindo cadastro ou configuração das fontes do novo domínio. [Guia de reaplicação](../../docs/10_GOVERNANCA_E_CONSUMO.md) · [Especificação dos módulos](../../specs/aplicar-base-bruta/SPEC.md)

## Reprodução e limites

Da raiz do repositório, rode os três programas da [suíte de reaplicação](../teste_reaplicacao/README.md) e depois os dois casos novos com o comando abaixo. Os dois achados novos retornam código 1 na base avaliada. A execução do resumo em SQLite não cobre o otimizador do Databricks. A reaplicação em locação e energia permanece local, sem execução de jobs ou deploy.

```sh
python3 -B analise_independente/rodada_2026-12-08/ensaio_multibase.py
```

O `noturno.py checar` e o job `verificacoes` passaram. O GitHub pulou a validação de bundles e o BDD no Unity Catalog. A média das taxas das colunas foi escolhida para a próxima etapa de completude no score e ainda está no backlog N56. [Registro local](VERIFICACAO.txt) · [CI da base](https://github.com/gustocezar/databricks_estudo/actions/runs/48077632521) · [Backlog](../../noturno/BACKLOG.md)

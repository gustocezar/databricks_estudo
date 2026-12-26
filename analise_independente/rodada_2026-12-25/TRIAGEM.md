# Triagem da rodada de 25/12/2026

As 7 contraprovas do revisor foram repetidas aqui, no mesmo commit (`4a2cb80`), e todas deram o resultado que ele descreve. O dono autorizou a correção
em 25/12. Os casos estão em `powerbi_migracao/testes_revisao.py`, com dado fictício, e cada trava tem mutante (`revisao_*`, `regressao_powerbi`, `tela_powerbi` e `tela_guiada`).

| # | Achado | Conclusão | Situação |
|---|---|---|---|
| 1 | Pelo arquivo, gráfico não conferido homologa | procede, prioridade 1. Pelo link, os visuais que têm tradução já eram todos comparados | corrigido: cada valor de cada visual tem ao menos um ponto na planilha; em branco, não homologa. O total por coluna da matriz também ficava de fora, e entrou |
| 2 | Linha repetida e dois horários do mesmo dia passam | procede, prioridade 1 | corrigido na homologação pelo link, pelo arquivo e nos recortes |
| 3 | Regressão sai com 0 quando uma medida que ninguém pediu deixa de calcular, e quando some linha com número de outra medida | procede, prioridade 1. "Não consegui calcular" não prova que a fórmula quebrou no Power BI, mas ninguém pediu a troca | corrigido. A medida **pedida** que o tradutor não calcula continua `parcial`, e o visual que filtra pela medida mudada pode perder a linha |
| 4 | CPF chega ao HTML por medida ou como número; `recortes.json` no pacote | procede, prioridade 1; o `recortes.json` é menor, porque o HTML do pacote já leva os números | corrigido. As consultas no rodapé do HTML ficam: são a origem de cada número, e o arquivo é para dentro da empresa |
| 5 | Layout aprova visual em branco e visual pendente | o visual em branco procede. O pendente já reprovava a homologação em outra etapa | os dois corrigidos. As caixas de filtro continuam fora da comparação por imagem: o controle é outro, de propósito |
| 6 | `HASONEVALUE`, `SELECTEDVALUE` e `IFERROR` erram com vazio | procede, prioridade 1 | corrigido. `IFERROR` em volta de conta que esconde uma divisão fica pendente, com a orientação de usar `DIVIDE` |
| 7 | `34,30 Mi` vira 34,3; número mal digitado derruba o comando | procede, prioridade 2: quase sempre reprovava sem explicar | corrigido: recusa com a explicação, nas duas planilhas |
| 8 | Travas no Windows | `.PBIP` e a publicação com `$(cat ...)` procedem | corrigidos, com o `python` nas skills e na guarda e o UTF-8 nas chamadas ao CLI de 13 arquivos. Em 26/12, os testes passaram numa máquina Windows do GitHub; falta o Copilot no Windows |
| 9 | Texto do conversor, listas de dado pessoal diferentes, documentação grande | melhoria, prioridade 3 | depois da v2.0.0; a parte do conversor não foi conferida a fundo |

## Reavaliação do mesmo dia

O revisor confirmou as 8 correções no `b105151` e achou 5 brechas novas ([REAVALIACAO.md](REAVALIACAO.md)). As 5 se repetiram aqui, no `578fd27`. O dono autorizou a correção.

| # | Brecha | Conclusão | Situação |
|---|---|---|---|
| R1 | Apagar linhas do `CONFERENCIA.csv` ainda homologa | procede, prioridade 1 | corrigido: linha que falta, ou que é de outra consulta, conta como não conferida. Também passou a valer o número consultado, e não o escrito na planilha |
| R2 | Dado pessoal no HTML por filtro renomeado, coluna calculada e código pequeno | procede, prioridade 1 | corrigido. Ao corrigir, mais três caminhos foram fechados: coluna renomeada na carga, valor salvo no filtro e soma ou média de um código. No ensaio do roteiro, a trava nova barrou a soma de avisos de "CPF inválido", que é só contagem; ajustado |
| R3 | `IFERROR(DIVIDE(1 / 0, 1), 99)` dá vazio | procede, mas é fórmula rara: prioridade 2 | corrigido: fica pendente, também quando a divisão está numa medida ou variável |
| R4 | Cartão com título e sem o número sai como parecido | procede, prioridade 2: os valores se conferem à parte | corrigido: uma faixa ou coluna de desenho que some, sem reaparecer em outro lugar, vira "olhar" |
| R5 | A tela recusa `vazio` quando o Databricks tem número | procede, prioridade 2 | corrigido, também no `RECORTES.csv` |

O achado 8, citado lá como aberto, já tinha sido corrigido no `578fd27`.

## Segunda reavaliação

O revisor confirmou R1 a R5 e o achado 8 no `0a2a7e0` e aprovou a versão para o teste no trabalho ([REAVALIACAO_2.md](REAVALIACAO_2.md)). Sobrou um achado, repetido aqui e corrigido com o sim do dono.

| # | Achado | Conclusão | Situação |
|---|---|---|---|
| R6 | `lojas[DOC]` não é reconhecida como `Lojas[Doc]`, que vem de CPF | procede, prioridade 1. Valia também para o código de cliente e para a coluna calculada | corrigido. Ao corrigir, apareceu outra forma, a coluna sem a tabela na frente (`MAXX(Lojas, [Doc])`), também fechada |

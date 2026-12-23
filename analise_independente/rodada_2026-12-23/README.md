# Rodada de 23/12/2026 · reavaliação das apresentações HTML

**Base da revisão.** Release v1.16.0 (`50022e3`) e `main` em `7c89315`. O gerador, a validação do painel e o exemplo de carteira são iguais nas duas referências. As contraprovas foram executadas a partir da `main`, com cópias temporárias do exemplo fictício. [Release avaliada](https://github.com/gustocezar/databricks_estudo/releases/tag/v1.16.0) · [Contraprovas](VERIFICACAO.md)

**Atualização da tarde de 23/12.** A v1.17.0 e a `main` em `d180ca1` reprovam a duplicata na geração e na conferência. A prévia ainda sugere a alta de 22,3%, inclusive nas opções da tela guiada na `main` avaliada. Os resultados originais abaixo se referem à v1.16.0. [Reavaliação e contraprovas](REAVALIACAO_V1.17.0.md)

## Correções confirmadas

- **Total incompleto.** Substituir o valor de boleto de dezembro por um nulo ou remover a linha faz o alerta recusar a comparação com A07. A apresentação executiva avisa que falta boleto em dezembro. Com todos os dados, o alerta mantém a queda de **9,2%**.
- **Índice das apresentações.** O comando `conferir` retorna 0 com o índice íntegro e 1 com o índice quebrado ou ausente.

As correções entraram em `8131171` (v1.15.1). O relatório de 22/12 mantém o comportamento observado na v1.14.1. [Correções na v1.15.1](https://github.com/gustocezar/databricks_estudo/releases/tag/v1.15.1) · [Rodada anterior](../rodada_2026-12-22/README.md)

## Uma linha duplicada troca queda por alta

**Status da rechecagem de 23/12.** O achado continua aberto na release v1.16.0 (`50022e3`) e na `main` consultada às 07:28 de Brasília (`fce2f2c`). A contraprova foi executada nas duas referências. A linha duplicada ainda inverte a direção do indicador e o comando `conferir` aprova o resultado. [Registro da reexecução](VERIFICACAO.md#reexecução-em-2312)

**Prioridade alta.** No exemplo de carteira, o conjunto `ds_recuperacao` traz um valor agregado por mês e forma de pagamento. Repeti apenas a linha de boleto de dezembro, no valor de R$ 1.758.988,54. A queda de **9,2%** do controle virou alta de **22,3%** e o gerador aceitou uma apresentação de conquista. O comando `conferir` retornou 0. Uma duplicação na extração pode, nesse caso, inverter a leitura do resultado pela diretoria.

O gerador exclui da análise a série individual com mais de um valor por período. O cálculo do total continua somando todos os valores do grupo, inclusive a duplicata. A conferência reconstitui o HTML com a mesma entrada e aprova a soma. [Cálculo do total, linhas 115 a 127](https://github.com/gustocezar/databricks_estudo/blob/7c89315ac892d112a25d3eb386a21e721b03e75f/paineis_html/apresentacao.py)

**Critério para uma eventual correção.** Validar a unicidade nas chaves correspondentes ao grão declarado. Para uma origem que entrega um total por mês e meio de pagamento, uma chave repetida deve impedir a publicação da comparação ou marcar o período como inválido. Se a origem entregar valores em um grão mais detalhado, validar a chave desse grão e agregar antes da comparação. Manter a queda de 9,2% no caso de controle. A decisão fica com o responsável pelo projeto.

## Piloto real

Em 23/12, a consulta de listagem do volume de entrada retornou zero itens. A aplicação do framework à base real segue no backlog como `aguardando_dono`. [Backlog C08](../../noturno/BACKLOG.md)

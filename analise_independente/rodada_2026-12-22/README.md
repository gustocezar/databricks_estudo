# Rodada de 22/12/2026 · apresentações HTML

**Versão avaliada:** v1.14.1, commit `97203b0`. Os dois achados abaixo foram reproduzidos com o exemplo fictício de carteira. A decisão sobre as correções fica com o responsável pelo projeto. [Release avaliada](https://github.com/gustocezar/databricks_estudo/releases/tag/v1.14.1) · [Contraprovas](VERIFICACAO.md)

## 1. O alerta apresenta uma soma parcial como o total do mês

**Prioridade alta.** No exemplo completo, o valor recuperado caiu de R$ 5.588.747,65 em novembro para R$ 5.073.710,89 em dezembro, uma queda de **9,2%**. Ao simular a indisponibilidade do valor de dezembro apenas para boleto, a apresentação passou a usar R$ 3.314.722,35 como total do mês e anunciou uma queda de **40,7%**. O comando `conferir` aprovou o alerta gerado com a soma parcial. Um leitor pode interpretar a diferença causada pela ausência do dado como piora da recuperação.

O gerador ignora valores nulos ao montar as séries por forma de pagamento e soma os valores restantes para indicadores aditivos. A comparação segue mesmo quando a cobertura das formas de pagamento difere entre os dois meses. [Séries e total do indicador, linhas 113 a 137](https://github.com/gustocezar/databricks_estudo/blob/97203b0fe8fd2f8e4e6bbc5608375b058dbf1412/paineis_html/apresentacao.py)

**Critério para uma eventual correção.** Com o valor de boleto indisponível, a apresentação deve sinalizar a cobertura incompleta e evitar afirmar a queda do total mensal. Com todos os valores presentes, o mesmo exemplo deve continuar indicando queda de 9,2%.

## 2. A conferência aprova apresentações com o índice quebrado ou ausente

**Prioridade baixa.** Com o alerta intacto, substituí o `index.html` por um índice com um link para um arquivo inexistente. Em seguida, removi o índice. Nos dois casos, `conferir` retornou código 0 e imprimiu a mesma mensagem de sucesso do controle com índice íntegro. Quem recebe a pasta pode ficar sem acesso à apresentação pela página de entrada.

A conferência verifica os slides listados em `escolha.json` e procura HTMLs fora da lista, com exceção de `index.html`. O conteúdo e a presença do índice ficam fora dessa verificação. [Conferência das apresentações, linhas 472 a 485](https://github.com/gustocezar/databricks_estudo/blob/97203b0fe8fd2f8e4e6bbc5608375b058dbf1412/paineis_html/apresentacao.py)

**Critério para uma eventual correção.** O comando deve aprovar o índice íntegro e sair com erro quando ele estiver ausente ou o link para uma apresentação gerada estiver quebrado.

## Acompanhamento da rodada anterior

A v1.14.1 invalidou o `PASS` quando mudou o comando da verificação da fábrica. O E9 passou a rejeitar duas reprovações em uma linha avaliada e continuou aceitando uma em uma. O primeiro piloto real segue como `aguardando_dono` no backlog. Na revisão, a listagem do volume de entrada retornou zero itens. [Rodada de 20/12](../rodada_2026-12-20/README.md) · [Backlog do piloto](../../noturno/BACKLOG.md)

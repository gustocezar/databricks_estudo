# paineis_html · painel HTML a partir de um pedido em texto livre

Fase H1 do desenho em [PAINEL_HTML.md](../referencias/fabrica_agentica/PAINEL_HTML.md). Aqui fica a parte que não
depende de modelo: o formato da especificação, o checador, o gerador HTML e a conferência. A skill que leva o pedido
do usuário até a especificação e as consultas no warehouse é a H2 e ainda não existe.

## Como funciona

| Passo | Quem faz | Arquivo |
|---|---|---|
| Entender o pedido, escolher os KPIs das [fichas](../governanca/kpis/FICHAS.md), escrever o SQL sobre as metric views | o agente (H2) | `painel.yml` |
| Checar a especificação (regras H01 a H12) | `painel_html.py checar` | — |
| Rodar as consultas e guardar só agregados, com a hora e o hash | o warehouse (H2); no exemplo, um gerador fictício | `dados.json` |
| Desenhar o HTML | `painel_html.py desenhar` | `painel.html` |
| Conferir que o HTML carrega o `dados.json` e que cada KPI é a conta refeita do dado | `painel_html.py conferir` | — |

**O modelo nunca escreve um número no painel.** O texto livre da especificação não pode ter número (H07): todo número
vem do `dados.json`, e a conferência prova isso.

## O HTML

- Um arquivo só, sem rede nem fonte externa; abre direto no navegador e pode ir por e-mail.
- Abas por página, cartões de KPI com a variação e a ficha, linha, barra (agrupada ou empilhada), barra horizontal e
  tabela.
- Dica ao passar o mouse, botão "ver tabela" em cada gráfico, legenda quando há 2 séries ou mais, modo claro e escuro.
- Cores de [docs/marca/marca.json](../docs/marca/marca.json) (a paleta do projeto, que ainda não é a marca da empresa),
  na ordem fixa: a cor segue a entidade.
- No rodapé, de onde vem cada número: a fonte, o SQL, a hora da consulta, as linhas e o hash.
- Link direto: `painel.html#p1` abre a segunda aba e `#escuro` escolhe o tema (pode juntar: `#p1&escuro`).

## Comandos

```bash
python3 paineis_html/painel_html.py testar
```

```bash
python3 paineis_html/painel_html.py exemplo
```

```bash
python3 paineis_html/painel_html.py checar paineis_html/exemplos/carteira
```

```bash
python3 paineis_html/painel_html.py conferir paineis_html/exemplos/carteira
```

## Regras

| Código | Nível | Regra |
|---|---|---|
| H01 | erro | widget aponta para dataset que não existe |
| H02 | erro | dataset sem linhas |
| H03 | erro | widget usa coluna que o dataset não devolve |
| H04 | erro | KPI sem ficha e sem motivo em `fora_das_fichas` |
| H05 | erro | agregação proibida pela aditividade (saldo é semiaditivo; razão e contagem distinta não somam) |
| H06 | erro | identificador pessoal no dataset ou no SQL |
| H07 | erro | número escrito em texto livre da especificação |
| H08 | aviso | mais de 8 categorias na cor |
| H09 | erro | percentual fora de 0 a 1 |
| H10 | erro | tipo de widget, formato ou agregação desconhecido |
| H11 | erro | dataset sem fonte ou sem SQL |
| H12 | erro | dado embutido no HTML diferente do `dados.json` |

## Exemplo

[exemplos/carteira/](exemplos/carteira/) tem um pedido de carteira em aberto e recuperação. **Os números são
fictícios** (o HTML mostra o selo "DADOS FICTÍCIOS"). O SQL do `painel.yml` foi escrito sobre as metric views de
`pos_venda.ontologia`, mas ainda não rodou no warehouse: os nomes das dimensões e das medidas serão conferidos na H2.

---
name: painel-html
description: Gera um painel HTML autocontido, rico em detalhe, a partir de um pedido em texto livre sobre os dados do Databricks, do mesmo jeito no Copilot, no Codex e no Claude Code. O agente escreve a especificação e o SQL sobre as metric views, o warehouse dá os números (só leitura, com o sim do dono), o código desenha o HTML e a conferência prova que nenhum número veio do modelo. Use quando o pedido for um painel, relatório visual ou dashboard em HTML a partir de uma pergunta de negócio.
argument-hint: o pedido em texto livre e um nome curto para a pasta
---
<!-- GERADO por governanca/portas.py a partir de .agents/skills/painel-html/SKILL.md. Não edite: mude a fonte e rode `python3 governanca/portas.py gerar`. -->
<!-- Fonte única desta skill, na porta aberta que o Codex lê. O Copilot (.github/skills/) e o Claude Code
     (.claude/skills/) recebem cópias geradas por governanca/portas.py. O contrato é o paineis_html/painel_html.py:
     as regras H01 a H16 e a conferência rodam igual em qualquer agente, e o testar roda no CI. -->

**No Windows**, escreva `python` onde os comandos abaixo dizem `python3`, com o ambiente `.venv` ativo.

Você recebeu um pedido de painel em texto livre. Siga os passos nesta ordem. **Você nunca escreve um número no painel:
todo número vem do warehouse, e a conferência prova isso.** Desenho e motivos em
[referencias/fabrica_agentica/PAINEL_HTML.md](../../../referencias/fabrica_agentica/PAINEL_HTML.md); o formato da
especificação e as regras em [paineis_html/README.md](../../../paineis_html/README.md).

## 1. Entender o pedido

- Liste o que o pedido quer ver: medidas, cortes (dimensões), período e público.
- Ache cada medida nas fichas de [governanca/kpis/FICHAS.md](../../../governanca/kpis/FICHAS.md) (nome, unidade e
  **aditividade**) e nas metric views de `governanca/ontologia.sql` (o nome exato de cada dimensão e medida).
- Medida sem ficha: use `fora_das_fichas: <motivo>` no widget e diga isso ao dono; não invente definição.
- Pedido ambíguo (qual período, qual corte): pergunte antes de seguir. Não escolha sozinho.

## 2. Criar a pasta fora do Git

Painel com dado real fica em `specs/.local/paineis/<nome>/` (o `.gitignore` cobre `specs/.local/`; decisão do dono em
15/12). Só o exemplo fictício de `paineis_html/exemplos/` vai para o repositório.

## 3. Escrever o `painel.yml`

Copie a estrutura de [paineis_html/exemplos/carteira/painel.yml](../../../paineis_html/exemplos/carteira/painel.yml):
`titulo`, `descricao`, `pedido` (as palavras do usuário), `datasets` (cada um com `fonte` e `sql`) e `paginas` com os
`widgets` (`kpi`, `linha`, `barra`, `barra_h`, `tabela`, `texto`, e `tendencia`, `cascata`, `calor`, `meta`, `multiplos`).

- **SQL só de leitura** sobre `pos_venda.ontologia.mv_*` com `MEASURE()`, um comando por dataset, sempre agregado (no
  máximo 2000 linhas) e sem coluna de identificador pessoal.
- **Saldo é semiaditivo:** filtre uma foto (`Foto mais recente` ou `Fim de mês`) ou agrupe por data; KPI de saldo usa
  `agregacao: ultimo`, nunca `soma`.
- **Texto sem número:** título, descrição, nota e texto não levam dígito (escreva "seis meses", não o algarismo). O
  número vem do dado.
- Mês em curso incompleto: deixe-o de fora (`mes < max(mes)`) e diga isso numa `nota`.
- **Uma linha por combinação:** a mesma combinação duas vezes dobra o total e é barrada (H16). Corrija o SQL (agrupe, ou conserte o
  join). Só declare `chave: [<colunas>]` no dataset quando o grão for mais fino de propósito, nunca para calar o erro.
- Rótulos legíveis no próprio SQL (por exemplo `initcap(lower(replace(col, '_', ' ')))`).
- Gráfico: linha para tempo, barra para comparar, barra empilhada para composição, `barra_h` para ranking ou safra,
  tabela para detalhe. No máximo 8 séries por gráfico. Um eixo só.
- Linha em que tudo fica perto do teto (nota de 98% a 100%): use `eixo_zero: false` e diga isso na `nota`. Barra sempre
  começa em zero. `ordenar: nao` no `barra_h` mantém a ordem do SQL.
- Outras formas, todas com `x` e um `y`: `tendencia` (último valor com minigráfico; `meta` opcional), `cascata` (o que
  aumentou e reduziu até o total; diga o `kpi`, que precisa ser aditivo), `calor` (cruzamento, com `serie`), `meta`
  (barra e traço, com a coluna em `meta`) e `multiplos` (um gráfico pequeno por item de `serie`).

## 4. Checar a especificação (sem rede)

```bash
python3 paineis_html/painel_html.py checar specs/.local/paineis/<nome>
```

Corrija todo erro antes de seguir. A `checar` roda de novo com o dado no passo 6.

## 5. Consultar o warehouse (só leitura, com o sim do dono)

Peça o sim do dono antes: a consulta gasta cota do warehouse (AGENTS.md).

```bash
python3 paineis_html/painel_html.py consultar specs/.local/paineis/<nome>
```

Ela barra SQL com escrita (H13), coluna pessoal (H06) e resultado grande demais (H14) antes de gravar o `dados.json`.
Com a cota esgotada, pare e diga isso (L01).

## 6. Olhar o dado, checar de novo e desenhar

Abra o `dados.json` e procure: categoria nula, mês incompleto, rótulo em código, valor vazio. Se achar, ajuste o SQL e
volte ao passo 5.

```bash
python3 paineis_html/painel_html.py checar specs/.local/paineis/<nome>
```

```bash
python3 paineis_html/painel_html.py desenhar specs/.local/paineis/<nome>
```

## 7. Oferecer modelos para a pessoa escolher

Se a pessoa quer algo animado, ou ainda não sabe que relatório quer, comece pela galeria. Ela usa o mesmo `dados.json`, sem consulta nova:

```bash
python3 paineis_html/galeria.py sugerir specs/.local/paineis/<nome> "<o pedido da pessoa>"
```

```bash
python3 paineis_html/galeria.py gerar specs/.local/paineis/<nome>
```

Diga qual modelo combina e por quê (campo `por`), o que falta para os outros (`sem_dado`), e abra a `galeria.html`. Não ofereça um modelo
que está em `sem_dado`. Para os quatro arranjos do painel comum, siga abaixo.

Antes de entregar, mostre opções. Todas usam o mesmo `dados.json` e o mesmo SQL, então não gastam cota:

```bash
python3 paineis_html/painel_html.py variantes specs/.local/paineis/<nome>
```

Abra `variantes/index.html` e pergunte qual modelo a pessoa quer:

| Modelo | Para quem |
|---|---|
| `original` | quem pediu: o painel como foi escrito, com abas |
| `executivo` | a diretoria: uma tela, com os indicadores e a tendência principal |
| `graficos` | quem quer comparar formas: os mesmos números em outros gráficos |
| `relatorio` | quem lê de cima a baixo, imprime ou manda em PDF |
| app React | quem precisa de consulta viva, com o acesso de cada pessoa (veja o passo 8) |

```bash
python3 paineis_html/painel_html.py escolher specs/.local/paineis/<nome> executivo
```

Quem prefere montar sozinho, sem agente, usa a tela do estúdio (`python3 paineis_html/estudio.py servir`).

**Apresentação com os números do painel:** rode `python3 paineis_html/apresentacao.py sugerir specs/.local/paineis/<nome>`, mostre à
pessoa os indicadores fora do padrão e as sugestões, e pergunte qual ela quer defender ou alertar e se há meta com fonte. Depois,
`gerar` (seis modelos: `executiva`, `mista`, `tecnica`, `conquista`, `alerta`, `acompanhamento`) e `conferir`, na mesma pasta. Se o
comando recusar (A01 a A07), explique o motivo; não mude o dado nem a direção para passar. Dado incompleto (A07) não se completa à mão. Relatório migrado do Power BI:
rode antes `migrar.py apresentar <apelido>` (skill `/migrar-powerbi`, seção 7). Opções em
[paineis_html/README.md](../../../paineis_html/README.md).

## 8. Conferir e entregar

```bash
python3 paineis_html/painel_html.py conferir specs/.local/paineis/<nome>
```

- A conferência tem de dar ok: o HTML carrega o `dados.json` (hash) e cada KPI é a conta refeita do dado.
- Quando um KPI do painel tem o mesmo contexto da ficha (por exemplo, o saldo da foto mais recente), rode a consulta da
  gold da ficha em `governanca/kpis.py` e compare. Contexto diferente (fechamento do mês × foto de hoje) não se compara:
  diga qual é.
- Abra o HTML no navegador e olhe as abas, em claro e escuro (`painel.html#p1&escuro`).
- Se o pedido for um app interativo (consulta viva, com o acesso de cada pessoa), gere também o app React do AppKit:
  `python3 paineis_html/painel_html.py appkit specs/.local/paineis/<nome>` e siga o `LEIA.md` gerado. O deploy ocupa
  uma vaga de app no Free Edition: só com o sim do dono.
- Entregue o caminho do HTML e feche com o Outcome Brief da skill `/fechar-entrega`, com o que foi provado e o que
  não foi.

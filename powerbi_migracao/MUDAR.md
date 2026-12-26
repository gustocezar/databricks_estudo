# Mudar o Power BI por código

Para o relatório que **continua** no Power BI: cria, altera ou renomeia um indicador e o põe na
página, em cartão, gráfico ou tabela, sem abrir o Power BI. Cada mudança é uma proposta
que uma pessoa lê antes de entrar. Para levar o relatório a HTML, React ou AI/BI, veja o [README](README.md).

```mermaid
flowchart LR
    P["pedido.yml<br/>o que e por quê"] --> R{"Regras<br/>M01 a M23"}
    R -- "barrou" --> P
    R -- "passou" --> D["Proposta<br/>MUDANCA.md e a diferença"]
    D --> A["Uma pessoa aprova"]
    A --> X["O projeto muda"]
    X -- "desfazer" --> D
```

## Como usar

No agente, `/mudar-powerbi`. Pelo comando:

```bash
python3 powerbi_migracao/mudar.py ver paineis_financeiros/powerbi/projeto
```

```bash
python3 powerbi_migracao/mudar.py propor paineis_financeiros/powerbi/projeto powerbi_migracao/exemplo_mudanca/pedido.yml --nome exemplo
```

```bash
python3 powerbi_migracao/mudar.py conferir exemplo
```

```bash
python3 powerbi_migracao/mudar.py regressao exemplo
```

Depois da aprovação, `mudar.py aplicar <nome> --aprovado-por <quem>`. Ele refaz a regressão antes de gravar: reprovada, a mudança não entra; se nem tudo foi comparado,
só entra com `--ciente`, depois que a pessoa leu o que ficou de fora. Nome de agente não aprova. Se um arquivo estiver preso, o projeto volta ao que era. Para voltar, `mudar.py desfazer <nome>`. A proposta fica em
`specs/.local/powerbi/mudancas/<nome>/`, fora do Git. O exemplo, com dados sintéticos: [pedido](exemplo_mudanca/pedido.yml),
[documento](exemplo_mudanca/MUDANCA.md) e [diferença](exemplo_mudanca/mudanca.diff).

## O que precisa

Um projeto do Power BI (`.pbip`), com o modelo em TMDL e o relatório em PBIR. Quem só tem o `.pbix` ou o `.pbit` usa a [conversão](#do-pbix-ou-pbit-ao-projeto).
Relatório ligado a um modelo publicado precisa da pasta do modelo ao lado, e o modelo tem de ser publicado antes do relatório.

## Do .pbix ou .pbit ao projeto

```bash
python3 powerbi_migracao/converter.py "<arquivo>" [--nome <nome>] [--modelo "<arquivo com o modelo>"]
```

Ele tira do arquivo as páginas, as imagens e o modelo, e monta um projeto novo em `specs/.local/powerbi/projetos/<nome>/`, fora do Git. O original não é
tocado, e um projeto que já existe nunca é sobrescrito. O modelo escrito é lido de volta: se tabela, coluna, fórmula, relação, origem ou papel de acesso sair
diferente, nada é gravado. O `CONVERSAO.md`, ao lado, diz o que veio e o que ficou de fora. Pela tela, é o envio em **Mudar um indicador do Power BI**.

| Situação | O que acontece |
|---|---|
| `.pbit` | o caminho mais seguro: o modelo já vem inteiro em texto |
| `.pbix` com dados | precisa da biblioteca `pbixray`; sem ela, a mensagem pede o `.pbit` |
| relatório de um modelo publicado | as fórmulas não estão no arquivo: peça o do modelo e use `--modelo` |
| páginas no formato antigo | dá para criar e mudar medida; pôr na página e renomear só depois de abrir e salvar o projeto uma vez no Power BI Desktop |
| regra de acesso por coluna ou por tabela, pessoas num papel, fonte de dados antiga | a conversão para, porque perder isso muda quem vê o quê ou de onde vem o dado |
| KPI, agregação, perspectiva, tradução e calendário do modelo | ficam de fora, e a lista diz quais |

O resultado é um `.pbip`, não um `.pbix`, e não leva dados: ele abre vazio, e a pessoa clica em Atualizar. Para voltar a `.pbix`, use *Salvar como* no Power BI
Desktop.

## O que dá para pedir

| `acao` | O que faz |
|---|---|
| `criar`, `alterar` | a medida; no mesmo bloco, `cartao`, `grafico` e `incluir` a põem na página |
| `cartao`, `grafico` | visual novo de medida que já existe; o gráfico é de colunas, barras, linha ou tabela, no estilo dos que o relatório já tem |
| `incluir` | a medida no fim de um gráfico, tabela ou cartão novo que já existe |
| `renomear` | o nome na medida, nas fórmulas que a usam, nos visuais, filtros e indicadores salvos de todos os relatórios da pasta |

## Regras

| Código | Nível | O que confere |
|---|---|---|
| M01, M02 | erro | nome repetido; tabela, medida, página ou relatório que não existe |
| M03, M04 | erro | fórmula que não se lê; tabela, coluna ou medida que não existe |
| M05 | erro | divisão com `/`, sem `DIVIDE` (dividir por número fixo pode) |
| M06, M07 | aviso | `FORMAT`, que devolve texto; data fixa na fórmula |
| M08 | erro | medida que depende dela mesma |
| M09, M10 | erro | falta descrição, formato, dono ou motivo; indicador sem ficha e sem justificativa |
| M11 | erro | inteligência de tempo sem tabela de datas marcada |
| M12 | erro | visual em cima de outro visual ou fora da página |
| M13 | erro | qualquer mudança além do pedido, lida de novo no projeto |
| M14, M16, M17 | aviso | saldo sem o último dia; fórmula que o leitor não entendeu inteira; modelo publicado |
| M15 | erro | campo desconhecido, faltando ou com quebra de linha no pedido |
| M18 | erro | mudança pendente no projeto (`unappliedChanges.json`): [o Power BI descarta](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview) a fórmula editada por fora ao aplicá-la |
| M19 | erro | visual que não aceita a medida: tipo sem suporte, com legenda, ou que já a tem |
| M20, M23 | aviso | coluna que não filtra a medida; percentual e valor no mesmo eixo |
| M21 | erro | renomear um nome usado onde o código não mexe: coluna calculada, perspectiva, papel, tradução, medida escrita no relatório |
| M22 | aviso | nome antigo em título, texto ou relatório fora da pasta |

## Regressão: o que mais mudou

`mudar.py regressao <nome>` refaz, nesta máquina, os números de **todos os relatórios da pasta**, antes e depois da proposta, com o mesmo dado fictício, e grava o
`REGRESSAO.md` na proposta. Usa o DuckDB (`bootstrap.py instalar`), sem Databricks nem Power BI. Cada número que muda cai num grupo:

| Grupo | O que é | Reprova? |
|---|---|---|
| pedida | a medida que o pedido altera | não |
| consequência | medida que depende dela | não, mas leia: é o efeito que costuma surpreender |
| sem explicação | número, linha, visual ou relatório que mudou sem ninguém pedir | **sim** |

O parecer é `ok`, `parcial` (algum visual não deu para calcular, e a lista diz qual), `reprovada` ou `não avaliada`. As duas últimas saem com código 1.

Para mudança feita no Power BI Desktop, guarde uma cópia da pasta antes e compare as duas: `mudar.py regressao <pasta antes> <pasta depois>`. Sem pedido, ele lista as
fórmulas diferentes, e a pessoa diz se cada uma foi de propósito. Se as tabelas ou as colunas mudaram, ele não compara, porque o dado não seria o mesmo.

**O que isso prova:** o alcance da mudança. Não prova o valor certo nem a aparência, que se conferem no Power BI, contra a fonte.

## O que ele não faz

- **Não calcula o valor de verdade.** A regressão usa dado fictício; a conferência do número é no Power BI, contra a fonte.
- **Não publica.** Isso depende de permissão da empresa; o plano está na [análise](../referencias/fabrica_agentica/ANALISE_2.md), seção 9.
- Não cria tabela, coluna nem relação, não renomeia coluna, e não apaga medida nem visual.
- Não faz gráfico combinado, pizza nem mapa, e não põe medida em gráfico com legenda.
- A aprovação é um nome registrado, não uma assinatura. Onde isso importa, use o pull request.

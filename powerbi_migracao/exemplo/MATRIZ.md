# Matriz de prós e contras · Pós-venda · negócio (exemplo fictício)

**Recomendação: AI/BI gerado aqui**, porque é a entrega daqui com a maior nota para este relatório e não pede app no ar. Se trocar de ferramenta não é uma meta, manter o Power BI fica com 88 contra 86: compare antes de decidir. O HTML serve de complemento, para mandar uma foto do relatório a alguém.

Notas de 0 (não atende) a 3 (atende bem). As duas primeiras linhas saem deste relatório; as outras são uma avaliação do projeto e podem mudar com os pesos da sua empresa.

| Critério (peso) | AI/BI gerado aqui | React (AppKit) | HTML | Genie Code /importBI (oficial) | Manter o Power BI sobre o Databricks |
|---|---|---|---|---|---|
| Fidelidade a este relatório (3) | 2 | 3 | 3 | 2 | 3 |
| Filtros deste relatório (2) | 3 | 3 | 1 | 2 | 3 |
| Permissão por pessoa (2) | 2 | 3 | 0 | 2 | 3 |
| Dado em dia (2) | 3 | 3 | 1 | 3 | 2 |
| Manutenção pela área (2) | 3 | 1 | 1 | 3 | 3 |
| Abrir para quem não usa o Databricks (1) | 2 | 2 | 3 | 2 | 2 |
| Custo e esforço para pôr no ar (2) | 3 | 1 | 3 | 2 | 2 |
| **Nota final (0 a 100)** | **86** | **79** | **57** | **76** | **88** |

| Opção | A favor | Contra |
|---|---|---|
| AI/BI gerado aqui | Nativo, editável na tela, com agenda e Genie ao lado. | Desenho na grade de 12 colunas. Neste relatório, 9 item(ns) muda(m) (FIDELIDADE.md). |
| React (AppKit) | O mais parecido com o original, com filtros combinados e cada pessoa vendo só o que pode. | É um app: pede computação ligada, deploy e alguém que mexa em código. |
| HTML | Um arquivo que abre em qualquer navegador, até sem rede. | Retrato do dia; filtros combinados até o limite de linhas, e período por mês ou ano; quem tem o arquivo tem os dados. |
| Genie Code /importBI (oficial) | Do próprio Databricks: lê o .pbit (ou só o modelo, em .tmdl), de um a 100 arquivos de um volume, cria o painel e as metric views, e pode conferir com o Power BI ao vivo (prévia). | Precisa do recurso de IA de parceiros ligado; não lê .pbix nem link; usuários relatam falha em grupos de cálculo, parâmetros de campo e medidas entre fatos; não foi testado aqui com este relatório. |
| Manter o Power BI sobre o Databricks | Nada muda para quem usa; segurança por linha e interações continuam. | Continua a licença e a regra fica em DAX, fora do Unity Catalog. |

## Como escolher

- **A área quer continuar mexendo no painel sozinha:** AI/BI.
- **O desenho precisa ficar igual, ou cada pessoa vê só a sua parte:** React.
- **Precisa mandar por e-mail ou Teams para quem não tem acesso:** HTML, só se os números puderem sair.
- **As medidas vão servir a vários painéis e à Genie:** comece pelo `/importBI`, que cria metric views, e use a saída daqui para conferir os números.
- **O relatório depende de detalhamento, indicadores ou visuais personalizados:** mantenha no Power BI, apontado para o Databricks.
- **A maioria só faz perguntas ao dado:** um espaço Genie sobre as mesmas tabelas pode bastar, sem refazer o painel.

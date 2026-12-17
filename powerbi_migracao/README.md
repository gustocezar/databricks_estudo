# powerbi_migracao · do Power BI para AI/BI, React ou HTML

Aponte o link ou o arquivo de um relatório do Power BI que lê o Databricks. Saem a linhagem, o modelo semântico, o
relatório refeito em três formas, a situação de cada visual e uma matriz de prós e contras com recomendação.

**Vai testar no trabalho?** Siga o [guia de teste](TESTE_NO_TRABALHO.md).

```mermaid
flowchart LR
    A["Link, .pbix, .pbit<br/>ou projeto .pbip"] --> B["Leitura<br/>páginas, visuais, filtros,<br/>medidas, relações, origem"]
    B --> C["Tradução<br/>DAX para SQL do Databricks"]
    C -- "não traduz com certeza" --> P["Pendência<br/>o agente propõe, você confere"]
    P --> C
    C --> D["HTML"]
    C --> E["React (AppKit)"]
    C --> F["AI/BI"]
    B --> G["Linhagem, modelo<br/>e matriz"]
    D --> H["Conferência<br/>contra o Power BI"]
```

## Três portas de entrada

| Porta | Como |
|---|---|
| Agente (Copilot, Codex, Claude Code) | skill `/migrar-powerbi <link ou arquivo>`: conduz tudo e resolve as pendências com você |
| Tela | `python3 paineis_html/estudio.py servir` e a caixa "Trazer um relatório do Power BI" |
| Comando | `python3 powerbi_migracao/migrar.py tudo <link ou arquivo> --nome <apelido>` |

Para ver o resultado sem Power BI nem Databricks, abra o [exemplo](exemplo/html/relatorio.html), com dados fictícios, e a
[matriz](exemplo/MATRIZ.md) dele.

## O que cada entrada traz

| Entrada | Relatório | Modelo | Precisa de |
|---|---|---|---|
| `.pbit` | sim | sim | nada; é o mais simples e não leva dado |
| `.pbip` (pasta) | sim | sim | nada |
| `.pbix` | sim | sim | biblioteca `pbixray` (MIT), que lê o modelo compactado |
| `.pbix` ligado a um modelo publicado | sim | não | `--modelo` com o arquivo do modelo, ou o link |
| link `app.powerbi.com/groups/…/reports/…` | sim | sim | `az login` e permissão de Colaborador no workspace do Power BI |

Link público ("Publicar na Web") e link de aplicativo não servem: eles não dão acesso à definição.

## O que sai

Tudo em `specs/.local/powerbi/<apelido>/`, **fora do Git**:

| Arquivo | O que é |
|---|---|
| `LINHAGEM.md` | do visual à medida, à coluna e à tabela do Databricks |
| `MODELO.md` | relações, medidas (usadas ou não), colunas calculadas e segurança por linha |
| `FIDELIDADE.md` | cada visual: igual, trocado, traduzido pelo agente ou pendente |
| `PENDENCIAS.md` e `decisoes.yml` | o que não foi convertido com certeza e a resposta |
| `MATRIZ.md` | prós e contras das 5 opções, com notas e recomendação |
| `html/relatorio.html` | um arquivo só, que abre sem rede |
| `react/` | camada para um app do AppKit; cada consulta roda como a pessoa que abriu |
| `aibi/painel.lvdash.json` | painel AI/BI pronto para criar |
| `sql/` | uma consulta por visual |
| `CONFERENCIA.csv` e `.md` | os números do Databricks ao lado dos do Power BI |

## O que ele não faz

- **Não inventa.** Função que não conhece com certeza vira pendência, e não um número aproximado. `RANKX`,
  `USERELATIONSHIP`, transição de contexto em iteradores, filtro Top N e filtro nos dois sentidos caem aqui.
- Não migra segurança por linha, indicadores (bookmarks), detalhamento, destaque cruzado, dicas personalizadas nem visuais
  de fabricantes. A segurança por linha precisa ser recriada no Unity Catalog **antes** de abrir o relatório novo.
- Não refaz passos complexos do Power Query nem dado que vem de fora do Databricks: ele aponta a tabela e o passo.
- O HTML aplica um filtro por vez e não tem filtro de período. Nele, coluna com nome de dado pessoal fica de fora. A
  trava usa o nome da coluna, então confira antes de enviar o arquivo a alguém.
- Nada é publicado: `publicar` só mostra o comando.

## Outras formas de fazer

| Opção | Quando usar |
|---|---|
| [Genie Code `/importBI`](https://docs.databricks.com/aws/en/dashboards/manage/import-bi) (oficial) | você tem o `.pbit` e o recurso de IA de parceiros ligado; cria também as metric views. Não lê `.pbix` nem link |
| [Acelerador de migração do Power BI](https://github.com/databricks-solutions/powerbi-on-databricks-migration-accelerator) | quer manter o Power BI e só trocar a fonte para o Databricks SQL |
| [automated-uc-metric-views](https://github.com/databrickslabs/automated-uc-metric-views) | quer gerar metric views a partir do que já existe |
| [powerbi-analyzer](https://github.com/databricks-solutions/powerbi-analyzer) | quer auditar o modelo antes de decidir (já usado neste projeto) |
| [aibi-dashboards-external-embedding](https://github.com/databricks-solutions/aibi-dashboards-external-embedding) | quer mostrar o painel AI/BI dentro de outro site |
| Só um espaço Genie | as pessoas usam o relatório para achar um número, não para acompanhar |

Nenhum desses projetos refaz um relatório inteiro a partir do link ou do `.pbix`; por isso este módulo existe. O leitor do
`.pbix` é o [pbixray](https://github.com/Hugoberry/pbixray).

## Técnico

| Arquivo | Papel |
|---|---|
| `leitor.py` | link (APIs do Fabric e do Power BI), `.pbix`, `.pbit` e `.pbip` para um formato só |
| `dax.py` | lê o DAX e traduz para SQL do Databricks, ou recusa com o motivo |
| `desenho.py`, `motor.js`, `motor.css`, `react_modelo/` | o plano de cada página e as três saídas; HTML e React usam o mesmo motor |
| `migrar.py` | os comandos, os documentos, a matriz e a conferência |
| `testes.py`, `prova.py` | `migrar.py testar`: sem rede; com o DuckDB, refaz as 51 medidas do projeto por outra conta e compara |

`exemplo/` é gerado por `python3 powerbi_migracao/migrar.py exemplo` (pede o DuckDB). Não edite.

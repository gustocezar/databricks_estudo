# Validação dos painéis: publicação (API do Lakeview, sem warehouse)

> Gerado por `governanca/paineis.py api` em 2026-12-14 (P46). Só metadados e contagens: nenhuma linha de dado, nenhum usuário. Erro quebra o painel ou a publicação; aviso é boa prática; dica é sugestão.

**9 painel(is): 0 erro(s), 0 aviso(s), 14 dica(s).**

| Painel | Origem | Erros | Avisos | Dicas |
|---|---|---|---|---|
| Piloto C08 · Qualidade por regra | `dominios/piloto_credito/resources/piloto_credito.painel.yml` | 0 | 0 | 0 |
| Piloto C08 · Crédito (carteira, atraso e recebimentos) | `dominios/piloto_credito/resources/piloto_credito.painel_credito.yml` | 0 | 0 | 0 |
| Piloto C08 · Sustentação | `dominios/piloto_credito/resources/piloto_credito.sustentacao.yml` | 0 | 0 | 1 |
| pos_venda · Qualidade de dados | `dqx_studio/painel/resources/painel_qualidade.dashboard.yml` | 0 | 0 | 10 |
| pos_venda · FinOps | `finops/resources/finops.yml` | 0 | 0 | 1 |
| pos_venda · KPIs financeiros · Diretoria | `paineis_financeiros/databricks.yml` | 0 | 0 | 0 |
| pos_venda · KPIs financeiros · Analista | `paineis_financeiros/databricks.yml` | 0 | 0 | 0 |
| pos_venda · Sustentação | `sustentacao/resources/sustentacao.yml` | 0 | 0 | 1 |
| pos_venda · Tuning e performance | `tuning/resources/tuning.yml` | 0 | 0 | 1 |

## Piloto C08 · Sustentação

- **D01** (dica) painel: sem espaço Genie ligado ao painel

## pos_venda · Qualidade de dados

- **D01** (dica) painel: sem espaço Genie ligado ao painel
- **D02** (dica) dataset ds_diario: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset ds_barrados: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset ds_quarentena: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset ds_studio_exec: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset ds_studio_regras: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset ds_dimensao: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset ds_dimensao_barreira: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset ds_completude: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)
- **D02** (dica) dataset ds_studio_reprovadas: SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)

## pos_venda · FinOps

- **D01** (dica) painel: sem espaço Genie ligado ao painel

## pos_venda · Sustentação

- **D01** (dica) painel: sem espaço Genie ligado ao painel

## pos_venda · Tuning e performance

- **D01** (dica) painel: sem espaço Genie ligado ao painel

## Regras

| Código | Nível | O que confere | De onde vem |
|---|---|---|---|
| E01 | erro | página sem pageType válido | skill aibi-dashboards: estrutura |
| E02 | erro | linha de queryLines sem espaço ou quebra no fim (as linhas se juntam) | skill aibi-dashboards |
| E03 | erro | versão do widget diferente da do tipo, ou tipo desconhecido | skill aibi-dashboards: índice |
| E04 | erro | widget sem consulta ou apontando para dataset que não está no painel | skill aibi-dashboards |
| E05 | erro | encoding sem o campo correspondente na consulta do widget | skill aibi-dashboards |
| E06 | erro | filtro sem a consulta ou sem o campo | skill aibi-dashboards: filtros |
| E07 | erro | nome de widget ou de dataset repetido | skill aibi-dashboards |
| E08 | erro | widgets sobrepostos ou fora da grade (12 colunas; 6 nas páginas antigas) | skill aibi-dashboards: grade |
| E09 | erro | catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode) | skill; P22 |
| E10 | erro | mais de um comando SQL no dataset | skill aibi-dashboards |
| A01 | aviso | painel sem tema (uiSettings.theme) | skill; docs/marca |
| A02 | aviso | cor fora da fonte única ou paleta de séries fora de ordem | docs/marca/marca.json; L97 |
| A03 | aviso | widget sem título | skill aibi-dashboards |
| A04 | aviso | página sem cabeçalho de texto no topo | skill aibi-dashboards; P22 |
| A05 | aviso | KPI abaixo dos gráficos ou com altura menor que 3 | skill aibi-dashboards |
| A06 | aviso | contador com cor (estado vai com rótulo, não com cor) | skill dataviz |
| A07 | aviso | eixo duplo (combo) | skill dataviz: um eixo só |
| A08 | aviso | dataset que nenhum widget usa | skill aibi-dashboards |
| A09 | aviso | linha da página com lacuna (não ocupa a largura da grade) | skill aibi-dashboards: grade |
| A10 | aviso | nome de widget com caractere fora de [A-Za-z0-9_-] | skill aibi-dashboards |
| A11 | aviso | consulta ou schema do painel na camada bruta (bronze, silver, landing) | P01, P22 |
| A12 | aviso | formato compacto sem casas decimais | skill aibi-dashboards |
| D01 | dica | sem espaço Genie ligado ao painel | P21, P22 |
| D02 | dica | SELECT * no dataset (coluna nova ou removida muda o painel sem aviso) | P22 |
| C01 | erro | consulta do dataset falha no warehouse | P22; L41 |
| C02 | erro | dataset sem dado (0 linhas) | P22 |
| C03 | erro | widget usa coluna que o dataset não devolve | skill aibi-dashboards |
| C04 | erro | consulta do widget não compila (EXPLAIN) | skill aibi-dashboards |
| C05 | aviso | dataset com parâmetro ou por asset_name: só os widgets foram conferidos | P22 |
| C06 | aviso | widget sem linhas (--executar-widgets) | P22 |
| C07 | aviso | formato de percentual com valor fora de 0 a 1 (--executar-widgets) | skill aibi-dashboards |
| C08 | aviso | mais de 8 categorias na cor (--executar-widgets) | skill dataviz |
| P01 | erro | painel do bundle não está no workspace | R7; P22 |
| P02 | erro | painel na lixeira | P22 |
| P03 | erro | painel não publicado | P22 |
| P04 | erro | dataset sem catálogo ou schema no workspace, ou diferente do bundle | skill aibi-dashboards |
| P05 | aviso | publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas) | P22 |
| P06 | aviso | rascunho mais novo que a versão publicada | P22 |
| P07 | aviso | o painel do workspace difere do arquivo do repositório (deriva) | AGENTS: fonte × gerado |
| P08 | aviso | warehouse do painel diferente do bundle | P22 |

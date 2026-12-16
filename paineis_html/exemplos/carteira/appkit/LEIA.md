# Carteira em aberto e recuperação · app React com AppKit

Gerado por `paineis_html/painel_html.py appkit` a partir do `painel.yml`. É uma camada para pôr sobre um projeto do
AppKit criado pelo CLI. Cada consulta roda **como a pessoa que abriu o app** (on-behalf-of-user): o Unity Catalog aplica
as permissões dela, e a auditoria registra quem consultou. Nenhum número está escrito no código.

## Arquivos

| Arquivo | O que é |
|---|---|
| `client/src/pages/painel/PainelPage.tsx` | a página: abas, KPIs, gráficos do AppKit, "ver tabela" e de onde vem cada número |
| `client/src/pages/painel/formato.ts` | formato pt-BR, valor do KPI e pivô das séries (mesmas regras do HTML) |
| `client/src/pages/painel/spec.ts` | páginas, widgets, cores e o SQL para o rodapé (sem número de dado) |
| `config/queries/ds_evolucao.obo.sql` | a consulta do dataset, igual ao `painel.yml`; roda como a pessoa |
| `config/queries/ds_faixa.obo.sql` | a consulta do dataset, igual ao `painel.yml`; roda como a pessoa |
| `config/queries/ds_produto.obo.sql` | a consulta do dataset, igual ao `painel.yml`; roda como a pessoa |
| `config/queries/ds_recuperacao.obo.sql` | a consulta do dataset, igual ao `painel.yml`; roda como a pessoa |
| `config/queries/ds_safra.obo.sql` | a consulta do dataset, igual ao `painel.yml`; roda como a pessoa |

## Como montar (local, sem deploy)

1. Crie o projeto do AppKit com a consulta como a pessoa:

   ```bash
   databricks apps init --name carteira-em-aberto-e-recuperao --features=analytics --auth-mode obo --set analytics.sql-warehouse.id=<warehouse> --run none --profile <perfil>
   ```

2. Copie esta pasta por cima do projeto (`config/` e `client/`).
3. Em `client/src/App.tsx`, importe `PainelPage` de `./pages/painel/PainelPage` e acrescente a rota
   `{ path: '/painel', element: <PainelPage /> }` e um link para ela.
4. Rode `npm run typecheck` e `npm run build`.

O deploy (`databricks bundle deploy`) cria um app no workspace: no Free Edition, ocupa uma das três vagas. Peça o sim
do dono antes (R2).

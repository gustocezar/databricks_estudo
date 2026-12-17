# {nome} · app React (AppKit)

Gerado por `powerbi_migracao/migrar.py`. É uma camada para pôr sobre um projeto do AppKit criado pelo CLI. Cada consulta
roda **como a pessoa que abriu o app**: o Unity Catalog aplica as permissões dela. Nenhum número está no código.

## Como montar, sem implantar

1. Crie o projeto:

   ```bash
   databricks apps init --name {app} --features=analytics --auth-mode obo --set analytics.sql-warehouse.id=<warehouse> --run none --profile <perfil>
   ```

2. Copie `config/` e `client/` desta pasta por cima do projeto.
3. Em `client/src/App.tsx`, importe `PainelMigrado` de `./pages/migrado/PainelMigrado` e acrescente a rota
   `{ path: '/', element: <PainelMigrado /> }`.
4. Rode `npm run typecheck`, `npm run build` e `npm run dev`.

## Antes de implantar

O deploy cria um app no workspace e usa a computação dele: peça o sim do dono. Na primeira abertura, cada pessoa autoriza
o app a consultar em nome dela. Os cuidados que já custaram tempo estão na lição L150 do projeto.

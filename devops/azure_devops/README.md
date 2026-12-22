# Esteira no Azure DevOps

Modelo para levar um projeto do Databricks do desenvolvimento à produção pelo Azure DevOps. Serve para o repositório da empresa, não para
este, que usa o GitHub Actions. **Ainda não rodou num Azure DevOps de verdade.** Vale para o Azure Databricks; em outra nuvem, o login muda (veja o fim).

```text
pull request ─► conferência
main ─────────► conferência ─► dev ─► homologação
tag v* ───────► conferência ─► dev ─► homologação ─► [aprovação] ─► produção
```

| Estágio | O que faz | Para quando |
|---|---|---|
| Conferência | `conferir.py checar --pronto` e os testes da pasta `testes/`, se houver | falta uma trava ou um teste falha |
| Dev e homologação | valida, mostra o plano, implanta e roda o job `conferencia` | qualquer passo falha |
| Produção | confere se a tag saiu do `main`, espera a aprovação, valida, mostra o plano e implanta | falta a aprovação ou a versão não está no `main` |

Implantar não roda a carga nem liga agenda. O job `conferencia` do modelo só vê se o executor enxerga o catálogo: troque pelas conferências do
projeto (chaves, contagens, regras de qualidade), porque é ele que segura uma versão ruim.

## Preparar, uma vez

Quem administra o Azure DevOps e o Databricks faz estes passos:

1. **Identidades.** Um service principal do Entra ID por ambiente, adicionado ao workspace dele e com acesso só ao catálogo dele.
2. **Conexões de serviço.** Três, do tipo Azure Resource Manager com federação de identidade (sem senha guardada): `databricks-dev`, `databricks-hml` e
   `databricks-prd`, cada uma com o service principal do seu ambiente. Autorize só este pipeline em cada uma.
3. **Grupos de variáveis.** Com os mesmos três nomes, cada um com `DATABRICKS_HOST` (endereço do workspace), `CATALOGO` e `EXECUTOR` (o Application ID do
   service principal da conexão). Nenhum deles é segredo.
4. **Ambientes.** Também com os mesmos três nomes.
5. **Proteção da produção.** Em Approvals and checks, ponha **aprovação** por outra pessoa e **Branch control** com `refs/heads/main` e `refs/tags/v*`, no
   ambiente `databricks-prd` **e** na conexão `databricks-prd`. Sem isso, quem altera o YAML num ramo alcança a produção: a trava que vale é a do portal.
   Deixe desligada a opção de exigir ramo protegido se ela barrar a tag (não testado).
6. **Ramo main.** Política com revisão obrigatória e Build validation apontando para este pipeline. No Azure Repos, é ela que roda a conferência no pull request.
7. **Tags.** Só quem publica versão pode criar tag `v*`.

## Colocar no repositório da empresa

1. Copie `azure-pipelines.yml`, `implantar.yml` e `conferir.py` para a raiz. Copie também, de `modelo/`: `databricks.modelo.yml` como
   `databricks.yml`, `resources_modelo` como `resources` e `src` com o mesmo nome.
2. Preencha os campos `<>` e rode `python conferir.py checar --pronto`. Ele precisa do PyYAML.
3. Crie o pipeline a partir do `azure-pipelines.yml` e leve ao `main` por pull request.
4. Deu certo até a homologação? Crie a tag `v0.1.0` no `main` e peça a aprovação.

Se o agente da empresa não acessa o GitHub, publique o arquivo do CLI num repositório interno e troque só o endereço em `implantar.yml`; a soma continua valendo.

## Voltar à versão anterior

Rode o pipeline à mão escolhendo a **tag anterior** no lugar do ramo. Ela passa pelos mesmos estágios e pela mesma aprovação. Isso volta código, jobs e painéis.
**Não volta dado:** para tabela, use o histórico do Delta (`RESTORE`), com decisão do dono do dado. Se o plano mandar apagar um recurso com dado, o deploy
para e pede uma pessoa, porque a esteira não usa `--auto-approve`.

## Por que uma conexão por ambiente

O Databricks também aceita o login direto do pipeline (`azure-devops-oidc`). Nele, a identidade é organização, projeto e nome do pipeline, sem o ramo nem o
ambiente: um YAML alterado num ramo teria a mesma identidade do deploy de produção. A conexão de serviço aceita aprovação e controle de ramo. Fora do Azure,
onde essa conexão não serve, use o login direto com **um pipeline só para produção** e o acesso a ele restrito.

Fontes: [login do Azure DevOps no Azure Databricks](https://learn.microsoft.com/en-us/azure/databricks/dev-tools/auth/auth-with-azure-devops),
[login direto do pipeline](https://learn.microsoft.com/en-us/azure/databricks/dev-tools/auth/provider-azure-devops) e
[aprovações e controle de ramo](https://learn.microsoft.com/en-us/azure/devops/pipelines/process/approvals), lidas em 22/12/2026.

## Conferir este modelo

`python3 devops/azure_devops/conferir.py testar` tira cada trava, uma por vez, e exige que o `checar` reprove. As regras D01 a D11 estão no topo do script.

# Tags obrigatórias e políticas de uso (C02, P44)

> Decisão do dono em 02/12/2026. A fonte única é [`tags_obrigatorias.yml`](tags_obrigatorias.yml). O CI, a
> conformidade e o passo a passo das políticas leem dali; ninguém repete a lista em outro lugar.

## O que ficou decidido

| Onde | Tags obrigatórias | Quem mede | Quem trava |
|---|---|---|---|
| **Computação**: jobs e pipelines (bundle, app ou tela) | `project`, `team`, `environment`, `cost_center` | PLT01 da conformidade (jobs) e `tags_obrigatorias.py inventario` (jobs, pipelines e apps) | o CI (`tags_obrigatorias.py checar`) reprova bundle sem as 4 tags ou com valores de perfis misturados |
| **Uso serverless** (notebooks, jobs, pipelines e apps) | as mesmas 4, gravadas pela política de uso do perfil | `pos_venda.finops` (CO-03-01 e CO-03-01b: custo sem dono) | a política: quem só tem uma recebe-a sozinho nos recursos novos |
| **Tabelas e views** da camada principal | `domain`, `data_owner`, `subject_area` | TAG01 da conformidade, todo dia na sonda | tags governadas: o Unity Catalog só aceita os valores da política de tag |

Os valores vêm de um **perfil**: um dono de custo, um conjunto de tags e uma política de uso.

| Perfil | project | team | cost_center | Política de uso | Recursos |
|---|---|---|---|---|---|
| `pos-venda` | `pos_venda` | `squad-pos-venda` | `cc-pos-venda` (provisório) | `pos-venda` | jobs e pipelines dos bundles do pos_venda, o job do DQX Studio e os 2 apps |
| `observabilidade` | `observabilidade-framework` | `engenharia-dados` | `cc-plataforma` (provisório) | `observabilidade` | os 6 jobs do bundle de observabilidade |
| `plataforma` | `compartilhado` | `plataforma` | `cc-plataforma` (provisório) | nenhuma | o warehouse, num workspace pago (PLT05) |

`environment` não tem valor fixo: o YAML do bundle escreve `${bundle.target}`, e o deploy grava `dev` ou `prod`.

## O que existia antes (lista pedida pelo dono)

### Tabelas (auditoria de 30/11, `governanca/auditoria_metadados.json`)

161 tabelas e views em 19 schemas do catálogo `pos_venda`; 75 na camada principal.

| Tag | Tabelas | Observação |
|---|---|---|
| `domain`, `data_owner`, `subject_area` | 76 cada (74 das 75 da camada principal) | governadas; são as três obrigatórias de tabela |
| `atualizacao` | 74 | frescor declarado (TAG02) |
| `tipo_ativo` | 54 | |
| `system.certification_status` | 40 | certificação do Unity Catalog |
| `entidade` | 37 | entidade da ontologia |
| `contem_dado_pessoal`, `contem_dado_sensivel` | 29 e 24 | resumo da tag de coluna |
| `Pós-venda/...` (3 tags de domínio do Discover) | 20 a 28 | |
| `dado_pessoal` (coluna) | 589 colunas | sem máscara, por decisão do dono |
| `class.*` (coluna) | 22 a 84 por classe | classificação automática do Unity Catalog |

Nenhuma tabela tem `project` ou `team`: em tabela, o dono do dado é `data_owner` e o assunto é `subject_area`.

### Computação (API, 02/12 às 21:3x, `governanca/tags_inventario.json`)

| Recurso | Tags de custo que tinha | Faltava |
|---|---|---|
| 7 jobs do pos_venda (6 de bundle e o `dqx-studio-task-runner`) | `project`, `team` | `environment`, `cost_center` |
| 6 jobs do bundle de observabilidade | `project`, `team` | `environment`, `cost_center` |
| 3 pipelines (2 de bundle e o órfão `New Pipeline 2026-11-18 21:05`) | nenhuma | as 4 |
| 2 apps (`dqx-studio`, `genie-ontology-readiness`) | app não tem tag | a política |
| warehouse `Serverless Starter Warehouse` | nenhuma | as 4; o Free Edition não deixa editar (L116) |
| clusters clássicos | não existem no Free Edition | — |

Nenhum recurso tinha política de uso.

## Opções que o dono teve, e a sugestão

| Pergunta | Opções | Escolha |
|---|---|---|
| Tags de computação | `project` e `team` (o mínimo da FinOps); mais `environment`; mais `cost_center` | as 4 |
| Tags de tabela | as 3 governadas que já existem; mais `atualizacao`; mais `project` | as 3 governadas |
| Políticas de uso | pela tela, com passo a passo; esperar um workspace pago com API de conta | pela tela |

Sugestões que ficam com o dono:

- **`cost_center`:** troque `cc-pos-venda` e `cc-plataforma` pelos códigos reais da empresa em
  `tags_obrigatorias.yml`, e o CI aponta cada bundle que precisa do valor novo.
- **Pipeline órfão** `New Pipeline 2026-11-18 21:05`: criado pela tela em 18/11, sem bundle e sem tag. Apagar ou adotar
  é decisão do dono.
- **Jobs de observabilidade:** as tags novas pela API fazem drift no bundle (L121); o ideal é pôr no código do bundle
  de observabilidade, que não está neste repositório.

## Passo a passo das políticas de uso (pela tela)

O texto sai de `python3 governanca/tags_obrigatorias.py politicas`, com os valores do arquivo. Resumo:

1. No workspace, clique no seu usuário (canto superior direito) > **Settings**.
2. Em **Workspace admin > Compute**, ache **Serverless usage policies** (pode aparecer como *Serverless budget
   policies*) > **Manage**.
3. **Create policy** com o nome do perfil (`pos-venda`; depois `observabilidade`).
4. Em **Custom tags**, uma linha por tag: `project`, `team`, `environment = dev` e `cost_center`, com os valores do
   perfil.
5. Na aba **Permissions**, dê permissão de uso a você. Salve.
6. Vincule pela tela a política `pos-venda` ao job `dqx-studio-task-runner` (**Jobs** > o job > **Job details** >
   **Usage policy**). Depois, `tags_obrigatorias.py inventario` lê o ID efetivo pela API.
7. Cole cada ID em `politica_id` no arquivo. Daí em diante o CI exige `budget_policy_id: <ID>` em todo job e pipeline
   do perfil. Pipeline disparado por job não herda a política do job.
8. Apps e jobs fora de bundle recebem o vínculo pela API, com o sim do dono.

Por que pela tela: a API das políticas é de conta (`/api/2.1/accounts/{id}/budget-policies`), e o Free Edition não dá
acesso à conta. No workspace, `/api/2.0/budget-policies` e `/api/2.1/budget-policies` respondem "Not Found" (L122).

Fontes: [usage policies](https://docs.databricks.com/aws/en/admin/usage/budget-policies),
[API de budget policy](https://docs.databricks.com/api/budget-policy/v1/budget-policy),
[limites do Free Edition](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations),
[tags governadas](https://docs.databricks.com/aws/en/admin/governed-tags/) e
[tags de uso](https://docs.databricks.com/aws/en/admin/account-settings/usage-detail-tags).

## Como alterar

| Mudança | Onde | Depois |
|---|---|---|
| Acrescentar ou tirar uma tag obrigatória de computação | `computacao.obrigatorias` e o `tags` de cada perfil | `tags_obrigatorias.py checar` aponta cada bundle; ajuste os YAML, rode `conformidade/gerar_conformidade.py gerar` (PLT01 e PLT05 mudam) e acrescente a tag em cada política, na tela |
| Trocar um valor (por exemplo, o `cost_center` real) | o `tags` do perfil; tire a tag de `provisorios` | `checar` aponta cada YAML com o valor antigo; mude a política na tela |
| Novo perfil (outro squad ou projeto) | um bloco em `perfis`, com tags, política e recursos | crie a política na tela e use o `project` novo nos bundles |
| Novo ambiente (`hml`, por exemplo) | `computacao.ambientes` e o target no `databricks.yml` | o bundle grava o nome do target |
| Tags obrigatórias de tabela | `tabelas.obrigatorias` | `conformidade/gerar_conformidade.py gerar`; se a tag for nova, crie a política de tag governada antes |
| Política criada | `politica_id` do perfil, junto com `budget_policy_id: <ID>` nos YAML do perfil, no mesmo commit | o CI passa a exigir o vínculo |

Toda mudança entra no CHANGELOG com a data e o motivo. A conformidade guarda o histórico diário de PLT01 e TAG01. Uma
regra mais dura derruba o percentual no dia da mudança: é o retrato do que falta, não uma piora.

## No framework

- **P44** no [framework](../docs/04_FRAMEWORK.md): tags obrigatórias decididas pelo dono, num arquivo só, com trava no
  CI, medida na conformidade e política de uso para o custo serverless.
- **T7.2** no [passo a passo do spec](../specs/aplicar-base-bruta/PASSO_A_PASSO.md): na etapa de operação, o agente
  pergunta ao dono quais tags são obrigatórias, grava o arquivo e roda `checar` antes do deploy.
- **L122** nas [lições](../docs/03_LICOES_APRENDIDAS.md): no Free Edition, a política de uso só se cria pela tela.

## Comandos

```bash
python3 governanca/tags_obrigatorias.py checar       # sem rede: os bundles seguem o arquivo (o CI roda)
python3 governanca/tags_obrigatorias.py testar       # sem rede: a checagem reprova cada contraexemplo
python3 governanca/tags_obrigatorias.py inventario   # API, sem warehouse: o que falta no workspace
python3 governanca/tags_obrigatorias.py politicas    # sem rede: o passo a passo da tela, com os valores do arquivo
```

# Rascunho · tags `project` e `team` (C02, C09 e PLT05)

> **02/12/2026: o C02 saiu do rascunho.** O dono decidiu as tags obrigatórias e que cria as políticas de uso pela
> tela. A decisão, o passo a passo e o como alterar estão em
> [`governanca/TAGS_OBRIGATORIAS.md`](../../governanca/TAGS_OBRIGATORIAS.md); a lista, em
> `governanca/tags_obrigatorias.yml` (P44). O que segue é o histórico de 30/11.

> 30/11/2026. Os três itens mexem em objetos que o loop e o pos_venda não mudam sozinhos: configuração da conta (C02),
> um job gerido pelo app DQX Studio (C09) e o warehouse compartilhado (PLT05).
>
> **Atualização da tarde de 30/11, com o sim do dono:**
> - **C09 aplicado.** O job do Studio tem `project`, `team` e descrição.
> - **PLT05 recusado pela plataforma.** O Free Edition não deixa editar warehouse (L116), e nada mudou nele.
> - **C02 continua com você.**

## Situação em 30/11

| Regra | Objeto | O que falta | Pendências |
|---|---|---|---|
| PLT01 (média) | job `dqx-studio-task-runner` | `project` e `team` | 1 |
| PLT02 (baixa) | o mesmo job | descrição | 1 |
| PLT05 (baixa) | warehouse `Serverless Starter Warehouse` | `project` e `team` | 1 |

Os jobs dos bundles do repositório já têm as duas tags (`carga_diaria`, `medalhao`), com os valores
`project: pos_venda` e `team: squad-pos-venda`. Os jobs do bundle de observabilidade já têm `project`.

## C09 · tags e descrição no job do DQX Studio

O job é criado pelo app (tag `dqx_studio_managed: true`). Em `jobs update`, o campo `tags` substitui o mapa inteiro, por
isso o comando repete as 3 tags que o app pôs.

```bash
JOB=$(databricks jobs list --profile dbx-workshop -o json | python3 -c "import json,sys; print(next(j['job_id'] for j in json.load(sys.stdin) if j['settings']['name'] == 'dqx-studio-task-runner'))")
databricks jobs update --profile dbx-workshop --json "{\"job_id\": $JOB, \"new_settings\": {
  \"tags\": {\"app\": \"dqx-studio\", \"dqx_component\": \"task_runner\", \"dqx_studio_managed\": \"true\",
           \"project\": \"pos_venda\", \"team\": \"squad-pos-venda\"},
  \"description\": \"Executor das tarefas do app DQX Studio (perfilamento e validação das tabelas monitoradas do pos_venda). Criado e gerido pelo app.\"}}"
```

- **Aplicado em 30/11, à tarde.** O `jobs get` devolve as 5 tags e a descrição, e o job continua com 1 tarefa e o
  timeout de 14.400 s. A `system.lakeflow.jobs` registra a mudança com atraso, e só então a PLT01 e a PLT02 sobem.
- **Risco:** o app pode recriar o job e perder as tags numa atualização do DQX Studio. Confira de novo depois de cada
  deploy do app.
- **Efeito na FinOps:** nenhum. A regra 21 (`job` `dqx-studio%`) já atribui o custo ao pos_venda; a tag só fecha a
  PLT01 e a PLT02.
- **Conferir:** `python3 conformidade/gerar_conformidade.py conferir` e a PLT01 e a PLT02 em 100% em
  `pos_venda.conformidade.boas_praticas_dados`.

## PLT05 · tags no warehouse compartilhado

> **Recusado em 30/11.** O `warehouses edit` respondeu "Editing warehouse is not available to free users", e o
> `warehouses get` de depois mostra o warehouse igual ao de antes, sem tags. No Free Edition, a PLT05 não tem como
> passar (L116). O comando abaixo fica para quando o workspace for pago.

O warehouse é o único do Free Edition e serve todos os projetos. Os valores seguem o `como_corrigir` da regra:
`team = plataforma`.

```bash
databricks warehouses get 5f010b8396e591fb --profile dbx-workshop -o json | python3 -c "
import json, sys
w = json.load(sys.stdin)
campos = ('name', 'cluster_size', 'min_num_clusters', 'max_num_clusters', 'auto_stop_mins', 'enable_photon',
          'enable_serverless_compute', 'warehouse_type', 'spot_instance_policy', 'channel')
corpo = {k: w[k] for k in campos if k in w}
corpo['tags'] = {'custom_tags': [{'key': 'project', 'value': 'compartilhado'}, {'key': 'team', 'value': 'plataforma'}]}
print(json.dumps(corpo))" > /tmp/warehouse_edit.json
databricks warehouses edit 5f010b8396e591fb --profile dbx-workshop --json @/tmp/warehouse_edit.json
```

- **Por que repetir os campos:** o `edit` recebe a configuração do warehouse; mandar só `tags` pode voltar outros campos
  ao padrão. O script copia o que está lá e troca só as tags.
- **Quando:** fora da janela das 05:00 às 07:00 (carga, alerta, DQX e sonda), porque a edição pode reiniciar o
  warehouse.
- **Efeito na FinOps:** nenhum. A atribuição usa a primeira regra que casa, e a regra `tag_projeto` só olha
  `observabilidade-framework`. O custo do warehouse continua rateado por consulta (`custo_sql_por_consulta`). A tag
  só fecha a PLT05.
- **Conferir:** PLT05 em 100% depois da sonda das 06:45.

## C02 · tags obrigatórias e budget policies

O que dá para fazer, do mais simples ao que depende da conta:

1. **No código (já vale):** todo job de bundle do repositório nasce com `project` e `team`. Uma checagem no CI pode
   reprovar um `resources/*.yml` sem as duas tags. Ainda não existe; é um item do loop, se você quiser.
2. **No workspace (já vale):** a PLT01 e a PLT05 da conformidade medem todo job e warehouse, com meta de 100% e
   histórico diário. É o aviso, não a trava.
3. **Na conta (depende de você):** budget policies de serverless põem tags no uso serverless de quem estiver ligado à
   política. Proposta:

   | Política | Tags | Para quem |
   |---|---|---|
   | `pos-venda` | `project: pos_venda`, `team: squad-pos-venda` | quem desenvolve o pos_venda e os jobs dele |
   | `plataforma` | `project: compartilhado`, `team: plataforma` | jobs e consultas de plataforma |

   A confirmar no console da conta: se o Free Edition oferece budget policies. Se não oferecer, o C02 fica com os itens
   1 e 2.

- **Medida de sucesso:** CO-03-01 e CO-03-01b de `pos_venda.finops.boas_praticas_custo` (tags para atribuir custo e
  todo custo com dono) e a PLT01 em 100%.
- **Hoje, em 30 dias:**
  - em `focus_custo_uso`, o custo "não atribuído" é US$ 0,00; o warehouse e a otimização preditiva ficam como
    compartilhado;
  - no rateio do warehouse por consulta (`custo_sql_por_consulta`), US$ 19,96 ainda não têm projeto.

# Matriz de resiliência · piloto_credito

> T7.1 (P28). Parte da [matriz do playbook](../../docs/02_PLAYBOOK.md#matriz-de-resiliência), que continua valendo
> para o que é comum (cota, token, rede, view recriada), e acrescenta as falhas próprias do piloto C08. Só apelidos
> aqui (R10). Escrita em 06/12/2026, com o job `piloto_credito_medalhao` sem agenda (R7): as agendas ligam só no T7.4,
> depois da E8.
>
> Cada linha diz o **sinal** (onde a falha aparece) e a **ação**. A coluna **Conferido em** aponta o código ou a
> conferência que mostra que o sinal existe. "Não verificado" quer dizer que a falha não foi provocada de propósito.

## O job do medalhão

O job tem 6 tarefas em fila: `schemas` → `silver` → `gold_dimensoes` → `gold_fatos` → `chaves` → `dqx`. Cada
execução reprocessa tudo: `INSERT OVERWRITE` nas tabelas e `MERGE` no SCD2 do cliente. Rodar de novo não duplica
nada, e por isso a resposta padrão a uma falha no meio é rodar o job de novo ou reparar só a tarefa que falhou.

| # | Falha | Sinal | Ação | Conferido em |
|---|---|---|---|---|
| 1 | Cota diária do Free Edition esgotada | os scripts locais param com `CotaEsgotada`; no job, a tarefa falha com "free daily limit" | esperar a renovação (sem hora documentada, L125) e rodar o job inteiro de novo, que é idempotente | `governanca/sql_util.py` (`CotaEsgotada`); playbook, linha da cota. Não verificado no piloto |
| 2 | Deploy sem os nomes reais (`--var` esquecido) | a primeira tarefa (`schemas`) falha com "parâmetros vazios ou inválidos" | refazer o deploy com `$(python3 gerar_medalhao.py vars)`, que lê o mapa local `specs/.local/origens.yml` | `src/rodar_sql.py` e `src/dqx/aplicar_dqx.py` (validação dos parâmetros); `databricks.yml` (padrão vazio) |
| 3 | Nome real de base no Git | `governanca/apelidos.py verificar` reprova antes do commit; o CI barra o push | trocar pelo apelido; o nome real fica só em `specs/.local/origens.yml` (R10) | `apelidos.py verificar`, rodado a cada commit do piloto |
| 4 | Execução travada | a execução passa de 1 hora | o job cancela sozinho (`timeout_seconds: 3600`); ler o log da tarefa parada e rodar de novo | `resources/piloto_credito.job.yml` |
| 5 | Duas execuções ao mesmo tempo | a segunda não começa enquanto a primeira roda | nada a fazer: `max_concurrent_runs: 1` evita duas escritas na mesma tabela | `resources/piloto_credito.job.yml` |
| 6 | Falha no meio da fila (`silver` a `chaves`) | a tarefa fica vermelha; as seguintes são puladas | corrigir a causa e reparar a execução a partir da tarefa que falhou (`databricks jobs repair-run`); a fila refaz o resto | dependências em `resources/piloto_credito.job.yml`; reprocesso total no SQL de `src/sql/` |
| 7 | A tarefa `dqx` falha depois da gold pronta | a gold está atualizada, mas `dq_metricas_regras` continua na execução anterior; o painel de qualidade mostra o `executado_em` antigo | reparar só a tarefa `dqx`; até lá, a qualidade mostrada é a da execução anterior | `src/dqx/aplicar_dqx.py` (grava em modo `append`, uma linha por execução) |
| 8 | O `%pip install` do DQX falha (rede ou PyPI) | a tarefa `dqx` falha na primeira célula | reparar a tarefa; a versão está fixa (`databricks-labs-dqx==0.17.2`), então a nova tentativa instala a mesma | `src/dqx/aplicar_dqx.py`. Não verificado |
| 9 | Checagem do DQX inválida depois de mudar uma regra | a tarefa `dqx` falha com "checagens inválidas" | corrigir a regra em `specs/piloto_credito/regras/*.yml`, rodar `gerar_medalhao.py gerar` e `testar` e fazer o deploy; nunca editar `src/dqx/` (gerado) | `DQEngine.validate_checks` em `src/dqx/aplicar_dqx.py` |

## Os dados da origem

| # | Falha | Sinal | Ação | Conferido em |
|---|---|---|---|---|
| 10 | A origem muda de layout (coluna nova, renomeada ou de outro tipo) | a tarefa `silver` falha com coluna não resolvida, ou uma regra de validade dispara em massa | rodar `analisar_origens.py analisar` e `descobrir_base.py descobrir` de novo, comparar com o `MAPEAMENTO.md` e levar a mudança ao dono antes de mexer na silver | `governanca/analisar_origens.py`; `governanca/descobrir_base.py`. Não verificado |
| 11 | Uma regra de erro passa a barrar muito mais | a quarentena cresce; no painel de qualidade, a regra cai no "% que atende"; aparece triagem pendente em `regras.v_triagem_pendente` | fazer a triagem (defeito da origem ou regra errada); se a regra mudar, nasce versão nova com vigência, motivo e aprovação do dono (P41); a versão aprovada nunca se reescreve | catálogo em `src/regras/catalogo_regras.sql`; painel `piloto_credito_qualidade` |
| 12 | Contrato fora do cadastro aumenta | o aviso `contrato_inexistente` ou `contrato_sem_cliente` sobe; mais linhas no membro −1 dos fatos | é aviso: a linha entra no total ligada ao −1; avisar o dono da origem_b, que decide se corrige o cadastro | `CONFERENCIA_E3.md` (membro não identificado: 3.468 e 569 linhas) |
| 13 | Chave repetida na gold ou em outra tabela do piloto | a tarefa `chaves` do job `pos_venda_conformidade_sonda` falha quando uma PK do Unity Catalog repete; uma chave lógica repetida fica como aviso em `pos_venda.conformidade.chaves_unicas` | achar a origem da duplicata na silver; rodar `gerar_medalhao.py conferir`; se o grão mudou de propósito, mudar a chave em `dominios/piloto_credito/modelo.py` e rodar `modelo_dados.py --dominio piloto_credito gerar` e `aplicar` | `src/sql/40_chaves.sql`; T7.5: 19 de 19 únicas em 06/12 |
| 14 | Dia novo na origem_c | o texto com data fixa fica errado | painéis e Genie dizem "foto mais recente", nunca uma data; conferir a avaliação da Genie depois da carga | trecho `foto_mais_recente` em `genie_conteudo.py`; filtro `Foto mais recente` no painel de crédito |

## Governança, Genie e painéis

| # | Falha | Sinal | Ação | Conferido em |
|---|---|---|---|---|
| 15 | Metric view ou view da ontologia recriada | tags, descrições e Wikis somem; `auditar_metadados.py --dominio piloto_credito` cai de 100% | rodar `aplicar_semantica.py --dominio piloto_credito` e auditar de novo (L31) | `governanca/aplicar_semantica.py` e `auditar_metadados.py` aceitam `--dominio` |
| 16 | A tarefa `dqx` regrava as `dqx_quarentena_<base>` com `overwriteSchema` | as descrições de coluna dessas 4 tabelas podem sumir depois de uma execução | auditar depois de cada execução do job; se cair, aplicar a semântica de novo. Corrigir de vez é trocar a escrita por `INSERT OVERWRITE` no gerador | `src/dqx/aplicar_dqx.py`. **Não verificado:** a E5 auditou 392 de 392 colunas, mas não depois de uma nova execução |
| 17 | Mudança semântica (medida, nome ou fonte) | a Genie erra; `genie.py --dominio piloto_credito avaliar` cai abaixo da meta de 90% (D-004) | atualizar exemplos e gabaritos em `genie_conteudo.py`; `genie.py --dominio piloto_credito gerar`, `validar` e `avaliar` | `specs/piloto_credito/genie/avaliacao.json` (27 de 28) |
| 18 | Painel conferido com o catálogo do bundle | `paineis.py conferir` dá TABLE_OR_VIEW_NOT_FOUND | usar `conferir --api`: o catálogo do bundle é vazio no Git por R10 (L136) | README do piloto; CHANGELOG da T6.3 |
| 19 | Painel novo ainda não aparece na listagem | `paineis.py api` dá P01 logo depois do deploy | esperar alguns segundos e rodar de novo | CHANGELOG da T6.3 |

## O que esta matriz não cobre ainda

- **O aviso de falha.** O alerta de sustentação do piloto existe desde a T8.3 (07:35), mas fica pausado até o T7.4.
  Até lá, quem percebe uma falha é quem roda o job. O alerta de qualidade só entra se o dono aprovar. Os runbooks
  estão no [manual de sustentação](SUSTENTACAO.md).
- **O dia sem cota com o job agendado.** No pós-venda, nem a carga nem o alerta rodam, e nada registra falha (L125). Vale o
  mesmo aqui depois do T7.4; a rotina diária do manual de sustentação (T8.4) cobre o caso.

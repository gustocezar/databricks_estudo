# Manual de sustentação · piloto_credito

> T8.4 (P28, P40). Escrito em 06/12/2026 a partir do [manual do pós-venda](../../docs/07_SUSTENTACAO.md), que continua
> valendo para o que é comum: cota, warehouse, incidentes sem culpa e o que muda em produção. Aqui fica só o que é do
> piloto C08. Só apelidos (R10): o catálogo é `catalogo_piloto`, e as origens, `origem_a` a `origem_d`.
>
> Os números vêm de `catalogo_piloto.sustentacao`, gerado por `sustentacao/gerar_sustentacao.py --dominio
> piloto_credito` ([README da sustentação](../../sustentacao/README.md); conteúdo do piloto em
> `dominios/piloto_credito/sustentacao.py`). A matriz de falhas está em [RESILIENCIA.md](RESILIENCIA.md).

**Provisório.** A agenda das 07:00 e o alerta das 07:35 estão ligados desde 06/12/2026 (T7.4); a primeira execução da
agenda, a de 07/12, terminou no prazo (fim às 07:06, meta às 07:30), e o alerta ficou `OK`. A linha de base começou com **5 execuções manuais** de 06/12/2026,
o mínimo para ela valer. Toda meta marcada com **(provisório)** é um ponto de partida: revise depois de 20 execuções da
agenda (D-014).

---

## 1 · Catálogo do que roda

**Cadeia diária** (horário de Brasília; ligada desde 06/12/2026, T7.4):

```
07:00 piloto_credito_medalhao ─► schemas ─► silver ─► gold_dimensoes ─► gold_fatos ─► chaves ─► dqx
07:30 meta: job terminado (SLA, provisório)
07:35 alerta de sustentação do piloto (SLA estourado ou desvio)
08:00 expediente: painéis de crédito e de qualidade e os 2 espaços Genie leem a foto do dia
06:45 do dia seguinte: tarefa chaves da sonda (pos_venda_conformidade_sonda) testa as 19 chaves do piloto (T7.5)
```

| O que | Tipo | Agenda | Dono | Depende de | Se falhar |
|---|---|---|---|---|---|
| `piloto_credito_medalhao` | job (6 tarefas, serverless) | 07:00, **ligada** desde 06/12 (T7.4) | squad crédito piloto | as 4 origens (só leitura, R1); deploy com os nomes reais (`gerar_medalhao.py vars`) | sem foto do dia: painéis e Genie mostram a execução anterior |
| "Piloto C08 · Crédito" e "Piloto C08 · Qualidade por regra" | painéis AI/BI | leem na abertura | squad crédito piloto | gold, ontologia, `dq` e `regras` | números da execução anterior |
| "Piloto C08 · Sustentação" | painel AI/BI | lê na abertura | squad crédito piloto | `catalogo_piloto.sustentacao` | sem visão de tempo e SLA |
| 2 espaços Genie (negócio e qualidade) | Genie | sob demanda | squad crédito piloto | ontologia do piloto e as 4 metric views | respostas com a execução anterior |
| "Piloto C08 · Sustentação: SLA ou desvio do medalhão" | alerta SQL | 07:35, 1 vez por dia; **ligado** desde 06/12 (T7.4) | squad crédito piloto | `alerta_sustentacao` | ninguém é avisado do atraso |
| tarefa `chaves` de `pos_venda_conformidade_sonda` | job do pós-venda | 06:45, ligada | squad pós-venda (a sonda é compartilhada) | `pos_venda.conformidade.chaves_declaradas` | PK do piloto repetida passa sem aviso |

O inventário vivo é `catalogo_piloto.sustentacao.jobs_monitorados`.

## 2 · SLAs e metas

| Meta | Valor | Como medir | Situação em 06/12 |
|---|---|---|---|
| Job terminado | até **07:30** **(provisório)**, com início às 07:00 | `sustentacao.sla_diario` (só a execução da agenda conta) | agenda ligada em 06/12; os dias antes dela aparecem como "sem execução da agenda" |
| Duração do job | mediana de 6,21 min; p95 de 6,68 min **(provisório)** | `sustentacao.linha_base` (tipo job) | 5 execuções manuais com sucesso |
| Folga projetada | 30 − 6,68 ≈ 23 min **(provisório)** | `sustentacao.ultima_execucao.folga_projetada_min` | calculada quando a agenda existir |
| Timeout do job | sugerido 14 min (2 × p95, PLT03) **(provisório)** | `sustentacao.ultima_execucao.timeout_sugerido_min` | o job tem 60 min; revise com 20 execuções da agenda |
| Chaves únicas | 19 de 19 todo dia | `pos_venda.conformidade.chaves_unicas` | 19 de 19 em 06/12 (T7.5) |

| Tarefa | Mediana (min) | p95 (min) | Setup mediano (s) | O que é normal |
|---|---|---|---|---|
| `schemas` | 3,02 | 3,19 | 165 | quase tudo é a subida da computação serverless; o SQL leva 10 s |
| `dqx` | 1,57 | 2,10 | 2 | a mais longa em execução: instala o DQX e lê as 4 origens (4 execuções na base) |
| `silver` | 0,52 | 0,65 | 1 | cresce com as linhas das origens |
| `chaves` | 0,42 | 0,46 | 1 | segundos de SQL |
| `gold_dimensoes` | 0,36 | 0,37 | 1 | estável |
| `gold_fatos` | 0,22 | 0,23 | 1 | cresce com a posição e os pagamentos |

Valores de `sustentacao.linha_base` em 06/12/2026, todos **(provisório)**. O volume ficou igual nas 3 execuções medidas
(881.516 linhas das origens; nas 2 primeiras, a tarefa `dqx` ainda não gravava as falhas por dia), e a duração subiu de
6,2 para 6,7 min. Com o mesmo volume, a variação é de setup e não de dado.

## 3 · Onde olhar

| Pergunta | Onde |
|---|---|
| O job rodou? Quanto demorou? Algo passou do normal? | painel "Piloto C08 · Sustentação"; `sustentacao.execucoes_tarefa`, `desvios`, `sla_diario`, `ultima_execucao` |
| Por que demorou? | `sustentacao.volume_execucao` (linhas das origens lidas) e `execucoes_tarefa` (setup × execução) |
| O que fazer nesta tarefa? | `sustentacao.matriz_tarefas` e a [matriz de resiliência](RESILIENCIA.md) |
| A qualidade do dia está boa? | painel "Piloto C08 · Qualidade por regra"; `regras.v_falhas_regras`, `regras.v_triagem_pendente` |
| Alguma chave repetiu? | `pos_venda.conformidade.chaves_unicas` (filtre pelo catálogo do piloto) |
| Quanto custou? | `pos_venda.finops.focus_custo_uso` com `x_Projeto = 'piloto_credito'` |
| O dado está governado? | `pos_venda.conformidade.pendencias` (o piloto entra pela tag `domain`, T7.3) |

## 4 · Rotina

**Diária (5 min, depois das 07:30, quando a agenda estiver ligada):**
1. Abrir o painel "Piloto C08 · Sustentação": "Ocorrências para o alerta" em 0 e o SLA do dia "no prazo".
2. Em "Última execução", conferir `SUCCEEDED` e a duração perto da mediana.
3. No painel de qualidade, conferir o `executado_em` de hoje. Se for antigo, a tarefa `dqx` falhou (runbook 5.6).
4. Se algo estiver fora, ir ao runbook da seção 5 e registrar no CHANGELOG.

**Semanal (segunda de manhã, junto do rito de triagem da D-010):**
- `python3 sustentacao/gerar_sustentacao.py --dominio piloto_credito conferir`: revisar `desvios` e a linha de base;
  com 20 execuções da agenda, tirar o **(provisório)** das metas e revisar a meta e o timeout.
- `python3 governanca/auditar_metadados.py --dominio piloto_credito`: as descrições das `dqx_quarentena_<base>` depois
  das execuções da semana (linha 16 da matriz).
- Triagem em `regras.v_triagem_pendente` (D-010).

**Mensal:**
- `python3 governanca/genie.py --dominio piloto_credito avaliar` (meta de 90%, D-004; gasta cota).
- Custo do mês do piloto no FinOps.
- Rever esta seção e a matriz. Toda falha nova vira linha da [RESILIENCIA](RESILIENCIA.md) e runbook aqui.

## 5 · Runbooks

Formato: **sintoma → onde ver → ação → como confirmar**. Um por tarefa do job (5.1 a 5.6), mais os comuns.

### 5.1 Tarefa `schemas` falhou
- **Sintoma:** "parâmetros vazios ou inválidos"; nenhuma tarefa seguinte roda.
- **Onde ver:** log da tarefa; `sustentacao.execucoes_tarefa`.
- **Ação:** o deploy foi feito sem os nomes reais. Refaça com
  `databricks bundle deploy -t dev --profile dbx-workshop $(python3 gerar_medalhao.py vars)`, na pasta
  `dominios/piloto_credito`, e rode o job de novo.
- **Confirmar:** a próxima execução passa de `schemas`.

### 5.2 Tarefa `silver` falhou
- **Sintoma:** coluna não resolvida, ou uma regra de validade disparando em massa.
- **Onde ver:** log da tarefa; painel de qualidade.
- **Ação:** se a origem mudou de layout, rode `governanca/analisar_origens.py analisar` e
  `governanca/descobrir_base.py descobrir`, compare com o [MAPEAMENTO](MAPEAMENTO.md) e leve ao dono antes de mudar a
  silver. Se não, corrija pelo gerador e repare a execução a partir desta tarefa.
- **Confirmar:** job `SUCCEEDED`; `gerar_medalhao.py conferir` sem diferença.

### 5.3 Tarefa `gold_dimensoes` falhou
- **Sintoma:** a tarefa fica vermelha, e as fatos não são gravadas.
- **Ação:** leia o erro, confira a silver e repare a partir desta tarefa. O `MERGE` do cliente e o `INSERT OVERWRITE`
  não duplicam.
- **Confirmar:** job `SUCCEEDED`; chaves únicas na sonda do dia seguinte.

### 5.4 Tarefa `gold_fatos` falhou
- **Sintoma:** a gold fica com as fatos da execução anterior.
- **Ação:** repare a partir desta tarefa. Se o contrato fora do cadastro aumentou, é aviso, não falha: avise o dono da
  `origem_b` (linha 12 da matriz).
- **Confirmar:** `volume_diario.linhas_fato` igual à contagem da fato (`conferir`).

### 5.5 Tarefa `chaves` falhou
- **Sintoma:** erro ao declarar PK ou FK (coluna renomeada ou tabela recriada sem a coluna).
- **Ação:** corrija `src/sql/40_chaves.sql` pelo gerador (`gerar_medalhao.py gerar`, `testar`, deploy) e repare a
  partir desta tarefa. Se a chave **repetiu** nos dados, quem avisa é a tarefa `chaves` da sonda (5.8).
- **Confirmar:** job `SUCCEEDED`.

### 5.6 Tarefa `dqx` falhou
- **Sintoma:** falha na primeira célula (pip ou rede) ou "checagens inválidas". A gold está pronta, mas
  `dq_metricas_regras` continua na execução anterior.
- **Ação:** repare só esta tarefa. A versão do DQX é fixa (0.17.2). Com checagem inválida, corrija a regra em
  `specs/piloto_credito/regras/*.yml` com versão nova (P41), rode `gerar` e `testar` e faça o deploy. Nunca edite
  `src/dqx/`.
- **Confirmar:** `executado_em` de hoje no painel de qualidade; descrições das `dqx_quarentena_<base>` em 100% na
  auditoria.

### 5.7 SLA estourado ou desvio (alerta das 07:35)
- **Onde ver:** `sustentacao.alerta_sustentacao`, `desvios` (causa provável) e `execucoes_tarefa` (setup × execução).
- **Ação:** setup alto é espera por computação serverless: nada a fazer, salvo se repetir. Execução alta com o mesmo
  volume é lentidão: veja a tarefa na matriz. Volume maior: confirme em `volume_execucao` e avise quem usa o painel.
  Se o job não rodou, rode-o e avise quem usa a foto do dia.
- **Confirmar:** `alerta_sustentacao` vazio na próxima execução.

### 5.8 Chave repetida na sonda (06:45)
- **Sintoma:** a tarefa `chaves` de `pos_venda_conformidade_sonda` falha (PK do Unity Catalog repetida), ou uma chave
  lógica do piloto aparece com `unica = false` em `chaves_unicas`.
- **Ação:** ache a duplicata na silver e rode `gerar_medalhao.py conferir`. Se o grão mudou de propósito, mude a chave
  em `dominios/piloto_credito/modelo.py` e rode `modelo_dados.py --dominio piloto_credito gerar` e `aplicar`.
- **Confirmar:** 19 de 19 únicas na sonda seguinte.

### Comuns ao pós-venda
Cota esgotada, view recriada sem tags e Wiki (L31), alerta caro (PLT06) e incidentes: veja os runbooks 5.2, 5.8 e 5.12
e a seção 11 do [manual do pós-venda](../../docs/07_SUSTENTACAO.md). A Genie errando depois de mudar uma medida é a
linha 17 da [matriz](RESILIENCIA.md).

## 6 · Reprocessamento

- **Rodar tudo de novo é a resposta padrão.** Cada execução reprocessa as origens inteiras: `INSERT OVERWRITE` nas
  tabelas e `MERGE` no SCD2 do cliente. Não há intervalo de datas.
- **Reparar em vez de rodar tudo:** `databricks jobs repair-run` a partir da tarefa que falhou mantém as que
  terminaram.
- **A origem só se lê (R1).** Corrigir o dado é com o dono de cada origem (D-010). A linha que foi para a quarentena é
  evidência e não se apaga.
- **Conferir depois:** `gerar_medalhao.py conferir`, `sustentacao --dominio piloto_credito conferir` e a sonda das chaves
  no dia seguinte.

## 7 · Mudança e deploy

1. Mude a fonte (`dominios/piloto_credito/*.py` e `specs/piloto_credito/regras/*.yml`), nunca o arquivo gerado.
2. `gerar` e `testar` (só leitura).
3. `databricks bundle validate -t dev --profile dbx-workshop $(python3 gerar_medalhao.py vars)`.
4. Com aprovação (G6), o `deploy` com os mesmos `--var`. Leia a linha de arquivos apagados (L74).
5. `conferir` do que mudou; registre no CHANGELOG.
6. Commit e push com aprovação, depois da varredura e de `governanca/apelidos.py verificar` (R10).

**Agenda e alerta (T7.4, G9):** ligados juntos em 06/12/2026 pelo bloco `variables` do target `dev` (L106). Para pausar,
o deploy com `--var="carga_schedule_status=PAUSED"` e `--var="alerta_status=PAUSED"`, também juntos: o alerta sem a agenda acusa "sem execução da
agenda" todo dia, e a agenda sem o alerta deixa o atraso sem aviso.

**Rollback:** `git revert`, `gerar` e o deploy de novo; as visões com o `aplicar` do commit anterior; os dados, rodando
o job (seção 6); a agenda, com o deploy `PAUSED`.

## 8 · Escalonamento (RACI)

No Free Edition, todos os papéis são a mesma pessoa. A tabela diz quem seria em produção.

| Situação | Donos das origens (cadastro, originação, cobrança, tesouraria) | Dono do catálogo do piloto | Squad crédito piloto | Plataforma |
|---|---|---|---|---|
| Job falhou ou atrasou | I | I | R/A | C (serverless, cota) |
| Quarentena ou aviso acima do normal | R (corrige na origem) | I | A (triagem, D-010) | — |
| Regra de qualidade mudou | C | A (aprova a versão, P41) | R | — |
| Chave repetida | C | I | R/A | — |
| Cota ou warehouse | — | I | C | R/A |
| Ligar a agenda, deploy | — | A | R | C |

## 9 · Capacidade e custo

- **Volume (06/12/2026):** 881.516 linhas nas 4 origens (3.001 dias do dado) e 597.298 linhas na fato de posição.
- **Tempo:** cerca de 3 min dos 6,2 são a subida da computação serverless na tarefa `schemas`. O volume não é o
  gargalo hoje.
- **Custo:** US$ 0,45 a preço de lista em 06/12 (dia de desenvolvimento, com as execuções manuais), no FinOps com dono
  (`piloto_credito`). O alerta acorda o warehouse uma vez por dia (L79).

## 10 · Indicadores

| Indicador | Fonte | Hoje |
|---|---|---|
| % de dias no SLA | `sustentacao.sla_diario` | sem dado (sem agenda) |
| Falhas por semana | `sustentacao.execucoes_job` | 0 em 5 execuções |
| Desvios por semana | `sustentacao.desvios` | 0 |
| Chaves únicas | `pos_venda.conformidade.chaves_unicas` | 19 de 19 |
| Custo | `pos_venda.finops.focus_custo_uso` (`x_Projeto = 'piloto_credito'`) | US$ 0,45 em 06/12 |

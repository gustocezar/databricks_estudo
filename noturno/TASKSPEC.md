# Task-Spec no loop noturno: piloto de 15/12/2026

Piloto de ponta a ponta do Task-Spec (CLI `taskspec` 3.9.0, skill `task-spec`) com um item pequeno, para avaliar
se ele separa **quem faz** de **quem aceita** no loop noturno. Hoje o loop faz o trabalho, escreve a própria
"Conferência" e faz o commit. As revisões de 14/12 acharam "pronto sem prova" duas vezes: a fábrica marcou o G0
pendente como pronto, e o E9 foi aceito sem medição ([triagem](../analise_independente/rodada_2026-12-14/TRIAGEM.md)).
O Task-Spec **complementa** a fábrica (P54), sem substituí-la: a fábrica diz qual é o próximo passo de uma base; o
Task-Spec diz o que conta como prova de um passo de código antes de ele começar.

## 1 · O item e por quê

Nenhum dos 22 itens em aberto no [backlog](BACKLOG.md) é da classe A: todos são C (dono) ou D (gatilho). As 3 lacunas
do agente no [mapa de funcionalidades](../docs/11_FUNCIONALIDADES.md) precisam de cota ou de tempo. Por isso o piloto
usou um defeito pequeno, achado na mesma leitura, só de código e sem rede:

> A regra `QUEM` de `docs/funcionalidades.py` não reconhecia a palavra "agente" na coluna Espera do 09. A lacuna de
> Completude por coluna crítica (N56), que o 09 anota como "agente", saía como "não anotado", no fim da ordem de
> impacto.

Tarefa: `T-20261215-quem-destrava-agente` (XS). Escopo de escrita: só a fonte `docs/funcionalidades.py`. Os gerados
(`docs/11_FUNCIONALIDADES.md` e `docs/funcionalidades/*`) entraram em `do_not_touch`.

## 2 · O que rodou, com o resultado

| Passo | Comando | Resultado |
|---|---|---|
| preparo | `taskspec init` | `INIT=OK`; cria `tasks/` e `.taskspec/config` |
| chave | `taskspec setup signing` | chave em `.git/info/taskspec-signing-key` (chmod 600, keyid `3b57e5e5`), fora da árvore |
| plano | `taskspec plan --manifest tasks/.plans/quem-destrava-agente.yaml` | `TASK_PLAN=OK`, 1 folha XS. A 1ª versão deu `TASK_PLAN=INVALID` (o parser não aceita `>-` do YAML) |
| geração | `taskspec batch --plan …` | `TASK_BATCH=OK` |
| validação | `taskspec validate` e `taskspec dod` | spec v3 válida; `DOD=COMPLETE` (B-1 e B-2 → eval_1; B-3 → eval_2) |
| esboço | `taskspec run` antes do trabalho | eval_1 e eval_2 falham no código de então, como deviam |
| gate | `taskspec gate --stamp` | `VERDICT: DELEGATE`, `TIER=1` (HMAC v3 sobre a TaskRevision/v1) |
| adulteração | escopo editado à mão depois do stamp | `validate` recusa: "signed_off_sig HMAC mismatch"; arquivo restaurado |
| base | commit `f38ca2b` (preparo e spec assinada) | o `accept` exige árvore limpa fora do escopo; sem esse commit, o `.gitignore` e o `.taskspec/config` dariam `BLAST_RADIUS` |
| handoff | `taskspec handoff … --backend claude-code --out .taskspec/handoffs/….json` | `HANDOFF=WRITTEN`, TaskHandoff/v3, base `f38ca2b` |
| trabalho | padrão `agente` na regra de agente e um caso novo no `testar` | `taskspec run`: eval_1 e eval_2 passam |
| aceite | `taskspec accept --handoff … --stamp …` | `VERDICT: ACCEPT`, `ACCEPTED=1`, Tier 1: avaliação, base, escopo e autorização conferem |
| fechamento | `taskspec transition … done` | a spec foi para `tasks/done/`; continua Tier 1 |
| auditoria do eval | `taskspec eval-audit … --baseline f38ca2b --mutations noturno/taskspec_piloto/mutacoes/matriz.json --repeat 2` | `result: pass`, sem flake: o atual passa e falham a base e 3 esboços (`so-teste`, `ordem-trocada`, `sem-caso`). Recibo em [eval_audit.json](taskspec_piloto/eval_audit.json) |
| gerados fora do escopo | `gerar` depois do aceite e `taskspec --dry-run accept` de novo | `ACCEPTANCE_FAILURE=BLAST_RADIUS`, com os 3 gerados em `do_not_touch` |
| gerados | `python3 docs/funcionalidades.py gerar` e `testar` | `testar` 0 falhas; o 11 passa a contar 4 lacunas do agente (eram 3) e 4 não anotadas (eram 5) |

## 3 · Como o loop noturno usaria isso

1. **De dia, quem tem a chave** (o dono ou a sessão principal, com o sim dele) escreve o TaskPlan de cada item A e
   roda `plan`, `batch`, `validate`, `dod`, `gate --stamp`. O plano fixa o escopo e os evals **antes** do trabalho.
   O loop não pode mudar o critério, porque qualquer edição quebra o HMAC.
2. **À noite, o loop** pega o item, roda `handoff` e trabalha numa **branch por tarefa**. Antes do commit, roda
   `taskspec run`, que é a mesma avaliação do aceite. O `gerar` dos arquivos gerados fica num commit separado, depois
   do aceite, porque o `accept` recusa arquivo fora do escopo (§ 2).
3. **De manhã, quem aceita** roda `taskspec accept --stamp` com a chave e só então funde a branch. O relatório da
   noite traz o `NEXT=` de `taskspec status` de cada tarefa.

Três pontos de atrito com o loop de hoje:

- **Commit direto no `main` não combina com o aceite de manhã.** O `accept` compara `base..HEAD` com o escopo. Com
  duas tarefas no mesmo `main`, a segunda entra no diff da primeira, e o aceite da primeira falha. Cada tarefa
  precisa da própria branch, ou de um aceite feito logo depois dela.
- **Gerado × escopo.** O ciclo gerar → aplicar → conferir do projeto muda arquivos gerados que não podem estar no
  escopo de uma fonte. Ou o `gerar` vira um passo depois do aceite (como aqui), ou os gerados entram no escopo com
  um eval que compare "gerado = gerar(fonte)". O `testar` de vários scripts já faz essa comparação.
- **Pasta `tasks/` fixa.** O `init` cria sempre `tasks/` na raiz. A variável `TASKSPEC_BACKLOG_DIR` só é lida por
  parte dos comandos, e o `backlog_dir` do `.taskspec/config` não é lido por nenhum. O piloto ficou com `tasks/`.

## 4 · Custo da cerimônia

- **Tempo de máquina:** nenhum. `plan`, `validate`, `dod`, `gate` e `run` levam 0,1 s cada; o `accept`, 1 s; o
  `eval-audit` com 3 mutantes e 2 repetições, poucos segundos.
- **Autoria:** o custo é o plano. Foram 62 linhas de YAML para uma mudança de 4 linhas, e a spec gerada tem 141
  linhas. O parser aceita só um YAML restrito, e o eval escrito como `python3 -c` em uma linha é difícil de ler.
- **Sequência:** 13 comandos do `taskspec` e 3 commits (preparo, trabalho, docs), contra 1 commit hoje. É preciso fazer o commit
  antes do handoff, senão o próprio preparo cai no `BLAST_RADIUS`.
- **Mutantes:** cada mutante do `eval-audit` é um patch escrito à mão. É o passo que mais prova e o que mais custa.

Para um item XS, a cerimônia custa mais que o trabalho. Ela se paga em itens onde "pronto sem prova" já aconteceu:
mudanças na fábrica, no E9 e nos portões de qualidade.

## 5 · O que o HMAC prova e o que não prova

**Prova:**
- que a spec (escopo, evals, behaviors e o envelope) não mudou depois do `gate --stamp`. Uma edição à mão quebra a
  assinatura, e o `validate` e o `accept` recusam;
- que o aceite está ligado à tentativa autorizada (o `attempt_id` do handoff) e à base `f38ca2b`;
- que quem selou tinha a chave do repositório.

**Não prova:**
- **quem** assinou. `signed_off_by` e `accepted_by` vêm de `$USER`, e aqui foram trocados para `dono` só com
  `USER=dono` no comando. A chave é simétrica: quem pode verificar também pode assinar;
- **separação de papéis.** Se o loop tiver a chave (na nuvem, por `TASKSPEC_SIGNING_KEY`), ele assina o próprio
  plano, faz o trabalho e aceita. Só o critério fixado antes continua valendo. A separação real exige que o loop
  **não** tenha a chave e que o aceite rode em outro lugar: o dono de manhã ou o CI com o segredo (C06 ainda não
  cadastrou os segredos). Sem a chave, o loop cai no Tier 2, e o `accept` recusa sem `--allow-tier2` supervisionado;
- **que o eval é bom.** O HMAC sela o eval que foi escrito, seja ele bom ou ruim. Quem mede se ele distingue trabalho
  de esboço é o `eval-audit`, e só contra os mutantes que alguém pensou em escrever;
- **isolamento.** O executor roda no host, com o mesmo acesso de quem aceita (`sandbox_type: host`).

## 6 · O que ficou sem verificar

- **Executor separado.** Neste piloto, a mesma sessão planejou, assinou, fez e aceitou. O teste mostrou o mecanismo,
  não a separação de papéis.
- **O loop de verdade:** nenhuma noite rodou com o Task-Spec. Faltam a chave na nuvem, a branch por tarefa e o
  relatório com o `NEXT=`.
- **Formato v4** (recibos independentes, holdouts fora do handoff) e o TaskMesh: não testados.
- **O CI** não roda `taskspec` (o `ci.yml` está fora deste piloto, e o CLI não está instalado no runner).
- **Recibos no Git:** o handoff fica fora (`.gitignore`), porque grava o caminho absoluto da máquina (L70). Por isso,
  um clone não consegue refazer o `accept` sozinho. O recibo de aceite (`.taskspec/acceptance/…`) não tem caminho
  local e foi versionado.

## 7 · Recomendação

**Não adotar ainda como portão do loop noturno.** Adotar o que funciona sem a chave na mão do loop:

- **Agora, sem custo de processo:** para itens A que mudam portões (fábrica, E9, qualidade), escrever os evals antes
  do trabalho e rodar um `eval-audit` com 2 ou 3 mutantes. Esse foi o passo que mais provou no piloto, e ataca
  diretamente o "pronto sem prova".
- **Depois, se o dono quiser a separação de papéis:** o dono assina os planos de dia, o loop trabalha numa branch
  por tarefa sem a chave, e o aceite roda de manhã (dono) ou no CI (com o segredo, depois da C06). Isso muda três
  decisões do dono: o commit direto no `main` (29/11), a cerimônia por item e onde a chave fica. Por isso a escolha é
  dele.

**Feito em 16/12:** a primeira parte virou `python3 governanca/mutantes.py checar`, que faz nos três portões o que o
`eval-audit` fez no piloto, sem o CLI `taskspec` e sem patch à mão. Na primeira rodada, 6 de 20 travas podiam sumir com
os testes verdes; com os casos novos, as 20 são pegas (L151). No mesmo dia entraram os módulos, a maturidade e o brief: 101 mutantes ao todo, todos pegos. A regra está no [AGENTS.md](../AGENTS.md), "Como
trabalhar". A segunda parte continua com o dono.

Arquivos do piloto: o plano em `tasks/.plans/`, a spec aceita em `tasks/done/`, o recibo de aceite em
`.taskspec/acceptance/` e os mutantes e o recibo do `eval-audit` em [taskspec_piloto/](taskspec_piloto/).

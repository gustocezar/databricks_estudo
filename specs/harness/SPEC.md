# Spec do harness: as 8 fases que faltam para a fábrica andar com segurança

> Escrito em 19/12/2026, a pedido do dono, a partir da [análise de 17 repositórios](../../referencias/fabrica_agentica/ANALISE_2.md), seção 4.
> O progresso fica em [TAREFAS.md](TAREFAS.md), e as escolhas do dono, em [DECISOES.md](DECISOES.md).

## 1. Para que serve

O harness é o que envolve o modelo: instruções, hooks, rastro, provas e avaliação. Ele prepara o terreno **antes** de o framework ser
criado numa base do trabalho, com o Copilot no VS Code. A base em si continua no [spec da base bruta](../aplicar-base-bruta/SPEC.md).

A regra de todas as fases: **o modelo propõe, o código decide, a pessoa aprova o que é irreversível.**

**De onde vem cada fase.** Nenhum repositório é instalado: entra a ideia, escrita por nós. Os que não têm licença (northwind, ws-5 e archflow)
dão só a ideia, nunca o código.

| Fase | Origem | O que pegamos |
|---|---|---|
| 1 e 2 | documentação do VS Code e do Codex | o rastro em arquivo; o limite de 32 KiB do Codex |
| 3 | hooks do Copilot; **brief-spec** | barrar antes da ação; cobrar o resumo com provas no fim |
| 4 | **ws-5-langfuse**; **ECC** (`skill-comply`) | um rastro por pedido; medir se a skill foi usada |
| 5 | **intentwise**; **gsd-core** | o resultado "não provado"; cada verificação diz quando falha |
| 6 | **ws-5-langfuse** | comparar versões com repetição; falha revisada vira pergunta do gabarito |
| 7 | **archflow** | a arquitetura animada, com gerador e cores nossos |
| 8 | **northwind** (`golden_match.py`); **ECC** (`metric-reconciliation`) | separar "igual ao antigo" de "certo pelo contrato"; o resíduo sem explicação bloqueia |

## 2. Como rodar

```bash
python3 governanca/fabrica.py status --pasta specs/harness
```

O comando é o mesmo das bases (P54): dá um só `NEXT=` e diz de quem é a vez. Com `SEGUIR`, o agente faz a tarefa. Com `ESPERA_DONO`, ele
para e pede. Com `BLOQUEADO`, corrige o registro.

A ordem é a da lista. A fase 1 é do dono e vem primeiro porque dá a medida de antes. Se o Copilot ainda não estiver à mão, o dono pode deixá-la
de lado: registra uma decisão `D-###`, e o "Resultado" da tarefa começa por "não feito", citando a decisão. As fases 2, 3 e 5 seguem sem ela.

## 3. O laço de cada tarefa do agente

1. Ler a tarefa e rodar `python3 governanca/licoes.py buscar "<assunto ou erro>"`.
2. Escrever antes o teste que falha (e o mutante, quando a tarefa cria um portão).
3. Fazer a menor mudança que passa no teste.
4. Rodar a **verificação** da tarefa. Passou: anotar o comando e o resultado em "Resultado" e marcar `[x]`.
5. Falhou: corrigir e voltar ao passo 4, **até 3 rodadas**. Na terceira falha, parar, anotar o que foi tentado e levar ao dono. Também para na
   segunda vez que o mesmo erro aparece igual, porque repetir não vai mudar o resultado.

O agente nunca afrouxa a verificação, apaga teste nem aumenta limite para passar. Se a verificação estiver errada, isso é uma pergunta ao dono.

## 4. As fases

| Fase | Entrada | Saída | Autonomia | Para em |
|---|---|---|---|---|
| **1. Prova do Copilot** | [PROVA_COPILOT.md](../aplicar-base-bruta/PROVA_COPILOT.md) e o rastro ligado | tabela preenchida e o arquivo de rastro, fora do Git | pessoa; o agente só prepara o roteiro | G21 |
| **2. Instruções enxutas** | `AGENTS.md` com 42.672 bytes | `AGENTS.md` abaixo de 32 KiB, com a segurança no começo; tabelas grandes em arquivo próprio | agente | G22 |
| **3. Hooks** | lista de arquivos gerados e de ações que pedem o sim | `.github/hooks/harness.json` e `governanca/guarda.py` | agente | G22 e G23 |
| **4. Leitor do rastro** | o arquivo da fase 1 | `governanca/rastro.py` e um resumo só com números | agente; pessoa grava o segundo rastro | G21 e G22 |
| **5. "Feito" só com prova** | `TAREFAS.md` de uma pasta | `fabrica.py evidencia`, com `PASS`, `FAIL` ou `UNPROVEN` | agente | G22 |
| **6. Avaliação da Genie** | perguntas e gabarito que já existem | acerto, variação, tempo e tipo de falha, em 3 repetições | agente na lógica; pessoa na rodada real | G24 |
| **7. Apresentação final** | Situação, antes × depois, quadro de maturidade | um arquivo que abre sem internet e sem o Claude, e o roteiro da demonstração | agente no rascunho; pessoa no ensaio | G25 |
| **8. Diferença explicada** | comparação do modelo novo com o que já existe, e a homologação do Power BI | cada diferença com uma classe e um dono | agente; o aceite é da pessoa | G22 |

## 5. O que vai para o CI

O CI é o [ci.yml](../../.github/workflows/ci.yml) que já existe: cada fase acrescenta linhas a ele, sem criar outro. Só entra o que roda **sem rede,
sem cota e sem modelo**.

| Fase | No CI | Falha quando |
|---|---|---|
| 1 | nada | — |
| 2 | `portas.py checar`, com a checagem de tamanho | o `AGENTS.md` passa de 20.000 bytes (o Codex corta em 32.768, e o Copilot recusou 42 mil), ou a seção de segurança começa depois da metade |
| 2 a 5 | `integracao.py testar`, com uma base fictícia, mais os mutantes `cadeia_*` | um módulo grava o que o seguinte não lê, ou a fábrica pula um gate |
| 3 | `guarda.py testar` e `checar`, mais os mutantes | uma ação proibida passa, uma permitida é barrada, ou a configuração aponta para um script que não existe |
| 4 | `rastro.py testar`, com rastro fictício | o total não bate, ou texto de conversa ou nome de pessoa aparece na saída |
| 5 | `fabrica.py testar`, mais os mutantes | uma tarefa sem prova sai como feita |
| 6 | `genie.py testar`, com respostas fictícias | a conta do acerto ou da variação erra; a rodada real **nunca** roda no CI |
| 7 | checagem das fontes do arquivo | um número do material não tem fonte, ou difere dela |
| 8 | `linhagem_base.py testar` e `homologar.py testar`, mais os mutantes | uma diferença sem explicação deixa a comparação passar |

CI verde prova que o código do harness funciona. Não prova que o Copilot obedece: isso só a fase 1 e o teste no VS Code (T3.4) mostram.

## 6. Paradas do dono

Os números começam em 20 para não se confundir com os gates G0 a G11 das bases.

| Gate | O que protege |
|---|---|
| **G20** | começar: aprovar este spec e dizer se o loop noturno pode fazer tarefas dele |
| **G21** | o que só a pessoa faz: rodar a prova no VS Code e saber o que a empresa permite |
| **G22** | commit e push de cada fase |
| **G23** | testar os hooks no VS Code de verdade |
| **G24** | gastar a cota do warehouse com a Genie |
| **G25** | a apresentação: público, data, formato, marca e ensaio |

**Cuidado com o loop noturno.** Ele lê o `NEXT=` de toda pasta de `specs/`. Enquanto a T0.1 estiver aberta, só mostra a espera do dono. Depois dela,
as tarefas do agente entrariam no backlog. O dono decidiu que o loop fica fora (D-101): a pasta tem o arquivo [FORA_DO_LOOP.md](FORA_DO_LOOP.md), e o
coletor do `noturno.py` pula toda pasta que o tem. Para liberar, o dono manda apagar o arquivo.

## 7. Regras próprias de cada fase

- **Fase 1.** O rastro não grava o texto da conversa nem a identidade, que é o padrão do VS Code. O arquivo fica em `specs/.local/`, fora do Git.
- **Fase 2.** Nenhuma regra some: ela muda de lugar, e o `AGENTS.md` aponta para o novo. A lista de arquivos gerados vira um arquivo que a
  fase 3 também lê, para não haver duas listas.
- **Fase 3.**
  - Editar arquivo gerado é negado, com o nome do gerador na mensagem.
  - Commit, push, deploy, job e consulta ao warehouse devolvem "perguntar": quem dá o sim é a pessoa, na tela.
  - Depois de uma ferramenta falhar, o hook sugere a busca no histórico (P55).
  - No fim, pede o Outcome Brief uma vez só; na segunda, deixa passar e avisa, para não virar laço.
  - Se o script dá erro, o Copilot nega a ação; se estoura o tempo, **a ação passa**. Por isso o hook responde rápido e soma ao CI, não o substitui.
  - Funciona em macOS, Linux e Windows. Só vale para o Copilot: o loop noturno roda no Claude Code e segue as regras dele.
- **Fase 4.** Saída só com contagem, tempo, tokens, nome de ferramenta e de skill. Campo desconhecido é ignorado e contado, porque o formato é
  experimental.
- **Fase 5.** O agente não declara `PASS`: o comando roda, e o código de saída decide. Sem comando, o resultado é `UNPROVEN`, com o motivo. Tarefa que já
  estava `[x]` continua valendo e aparece como "prova antiga". Cada verificação nova diz **quando falha**.
- **Fase 6.** Compara versões só com o mesmo gabarito e as mesmas repetições. Falha revisada pelo dono pode virar pergunta nova do gabarito.
- **Fase 7.** Cores de `docs/marca/marca.json`; sem marca da empresa, o material diz isso. Nenhum dado real de cliente.
- **Fase 8.** São duas perguntas separadas: o número novo é igual ao antigo? O número novo está certo pelo contrato? Cada diferença recebe uma classe:
  - explicadas: defeito na origem, defeito no sistema antigo ou mudança aprovada pelo dono;
  - bloqueiam: defeito nosso, contrato ambíguo ou sem explicação.

  Só o dono aceita uma diferença. O que a homologação já faz hoje (causas, parecer e aceite) continua; a classe soma, não substitui.

**O que a prova no Copilot CLI já mostrou (19/12).** O Copilot recusou ler o `AGENTS.md` inteiro ("too large") e trocou o comando que confere o CHANGELOG.
A fase 2 encurta o arquivo e separa, nas instruções, "o CHANGELOG é conferido por `validar_docs.py`" de "o Outcome Brief é conferido por `brief.py`".

**O que a prova da guarda mostrou (19/12, Copilot CLI).** Barrado num comando, o agente procurou outro com o mesmo efeito (L163); a guarda passou a
cobrir os desvios vistos. Para o Copilot, um comando que sai com erro é uma ferramenta que funcionou: o lembrete do histórico vem do `postToolUse`, que lê o
código de saída. Sem uma pessoa para responder, "perguntar" vira "negar".

**Os módulos em cadeia.** `governanca/integracao.py testar` leva uma base fictícia da linhagem ao fechamento, pelos módulos de verdade, e os mutantes
`cadeia_*` quebram um módulo para ver a cadeia reprovar.

## 8. Fora deste spec

- Instalar qualquer um dos 17 repositórios.
- Langfuse e MLflow: só depois da fase 4, se o arquivo local não bastar.
- Avisar que o commit mudou depois da prova (ideia do brief-spec): fica para depois da fase 5.
- Agente verificador e grafo de código: adiados na análise.

## 9. Pronto quando

Para a `v2.0.0`, as fases 4, 6 e 7 e o item 4 abaixo não contam: o dono os deixou para depois (D-105).

1. `fabrica.py status --pasta specs/harness` dá `PRONTO`, sem tarefa aberta.
2. O CI está verde com as checagens das fases 2 a 8.
3. A mesma ação proibida foi tentada no Copilot do VS Code e foi barrada, com a data anotada.
4. O rastro de antes e o de depois da fase 2 foram comparados.

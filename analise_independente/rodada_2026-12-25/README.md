# Rodada de 25/12/2026 · revisão independente pré-v2.0.0

- **Commit avaliado:** `4a2cb806a81e82ff826c77fa6950b25e1078407a` · **Data:** 25/12/2026
- **Revisor:** Antigravity (Gemini) · **Escopo:** `powerbi_migracao/`, `paineis_html/`, `bootstrap.py`, `governanca/guarda.py`, `specs/harness/`, `.agents/skills/` e documentação principal.
- **O que não foi olhado ou verificado:** workspace Databricks real, Power BI Desktop no Windows real, blocos fora de `powerbi_migracao/`/`paineis_html/` (`finops/`, `tuning/`, `dqx_*`, `dominios/`), suíte completa de mutantes (`mutantes.py checar` sem `--portao`) e testes que abrem socket local `127.0.0.1` ou Chrome headless (`migrar.py testar` na parte OAuth local, `estudio.py testar` e `conferir_layout.py` por imagem real), bloqueados pelo sandbox de execução.

## Veredito

Dá para levar ao trabalho em ensaio acompanhado, mas ainda não para homologar migrações sozinho nem fechar a v2.0.0. A parte mais nova (`powerbi_migracao/`) tem aprovações falsas reproduzidas: o modo arquivo (`CONFERENCIA.csv`) devolve `HOMOLOGADO` deixando gráficos e agregações implícitas errados de fora, duplicatas passam como iguais, a regressão sai com código 0 quando uma mudança quebra visuais existentes, e `migrar.py consultar` vaza dado pessoal para `html/relatorio.html`. Para quem não programa no Windows, o fluxo ainda trava em `python3` nas skills, `subprocess` sem UTF-8, unidades abreviadas do Power BI (`Mi`/`Mil`) e extensões `.PBIP` em maiúsculas.

## Achados

### 1. Modo arquivo (`CONFERENCIA.csv`) homologa relatório com gráficos errados e agregações implícitas sem compará-los
- **Prioridade:** 1 (aprovação falsa)
- **Situação:** reproduzido
- **Onde:** `powerbi_migracao/migrar.py:354-386`, `449-484`; `powerbi_migracao/homologar.py:171-183`
- **O que acontece:** relatório com 13 datasets, sendo os gráficos e um visual de agregação implícita (`SUM(Vendas[valor])`) adulterados para `-999999` → `CONFERENCIA.csv` pede só 5 linhas (cartão/totais e 1 medida exclusiva de gráfico); ao preenchê-las, `homologar` devolve **`HOMOLOGADO` (código 0)** e `I:V:valor` diz `"2 de 2 visuais com os valores iguais"` × os 8 datasets não comparados deveriam entrar como `não conferido` (bloqueando `HOMOLOGADO`), como promete o `README.md`.
- **Critério de correção:** todo dataset/visual migrado que não entrou em `CONFERENCIA.csv` aparece em `fora` como `não conferido` (bloqueante), impedindo `HOMOLOGADO` limpo quando só cartões/totais foram conferidos.

### 2. Linha duplicada e horários no mesmo dia sobrescrevem valores e passam como iguais na homologação e nos recortes
- **Prioridade:** 1 (aprovação falsa)
- **Situação:** reproduzido
- **Onde:** `powerbi_migracao/migrar.py:431-446`, `362`; `powerbi_migracao/recortes.py:215-227`
- **O que acontece:** Databricks devolve duas linhas na mesma chave (`["SP", 999999.0]` e `["SP", 420.0]`), dois horários no mesmo dia (`2026-01-01T08:00:00` e `T18:00:00`), ou cartão com duas linhas (`[[999999.0], [560.0]]`) contra Power BI `420`/`560` → `lado_a_lado` sobrescreve `nosso[k]` com a última linha e devolve `igual: True`; `RECORTES.csv` pega `ls[0]` e aprova `4 iguais, 0 diferentes` × chave repetida ou cartão com mais de uma linha deve reprovar (equivalente à regra H16 já adotada em `painel_html.py`).
- **Critério de correção:** duplicata de chave (ou >1 linha quando `chaves == 0`) em `lado_a_lado`, `linhas_da_planilha` ou `recortes._pontos` reprova explicitamente com saída 1.

### 3. Regressão (`mudar.py regressao`) sai com código 0 quando uma mudança quebra visuais que funcionavam antes
- **Prioridade:** 1 (aprovação falsa)
- **Situação:** reproduzido
- **Onde:** `powerbi_migracao/regressao.py:139-160`, `197-211`, `280-281`
- **O que acontece:** sobre `paineis_financeiros/powerbi/projeto`, quebrar uma medida **não pedida** (`Saldo em aberto` → `RANKX(...)`) derrubou 21 visuais (13 no diretoria, 8 no negócio) → `ids = pa | pb` remove os quebrados dos dois lados e `regressao` devolve `parcial`, `0 sem explicação` e **código 0**; além disso, num visual com medida pedida `M1` e não relacionada `M2`, sumiço de linhas é classificado como `consequência` (`ok`, código 0) e pula a checagem de `M2` × visual que funcionava em `antes` e quebrou em `depois` deve reprovar (`REPROVADA`, código 1), e perda de linhas deve checar/reprovar medidas fora do pedido.
- **Critério de correção:** visual presente em `va` (sem falha em `pa`) que passa a falhar/ficar pendente em `pb` entra como `sem explicação` (`REPROVADA`, código 1); soma de linhas ausentes em visual com medida fora do pedido reprova.

### 4. `migrar.py consultar` vaza dado pessoal para `html/relatorio.html` e `/api/powerbi/zip` inclui `recortes.json`
- **Prioridade:** 1 (vazamento)
- **Situação:** reproduzido
- **Onde:** `powerbi_migracao/migrar.py:69`, `299-313`; `powerbi_migracao/desenho.py:513-516`, `647-664`; `paineis_html/estudio_powerbi.py:471-476`
- **O que acontece:** (a) medida `Detalhe = SELECTEDVALUE(Lojas[cpf])` e (b) SQL próprio em `decisoes.yml` devolvendo `12345678901 AS cpf` (que `valor()` converte em `float`, fugindo do teste `isinstance(..., str)`) → ambos passam com `bloqueados = {}` e gravam o CPF em texto aberto dentro de `html/relatorio.html`; além disso, `/api/powerbi/zip` remove `dados.json`, mas empacota `recortes.json` (linhas cruas de recortes) e `html/relatorio.html` (que embute o SQL completo com nomes reais de catálogo/tabela no rodapé e não exibe tarja quando há RLS) × `PESSOAL` deve inspecionar também o SQL e as colunas fonte lidas por medidas (como `painel_html.py` faz em H06), bloquear independente de o valor ser numérico, e `recortes.json` deve ficar fora do `.zip`.
- **Critério de correção:** os dois casos reproduzidos ficam bloqueados em `consultar` (CPF ausente do HTML) e `recortes.json` não aparece em `/api/powerbi/zip`.

### 5. `conferir_layout.py` aprova visual `pendente` (não convertido) e aprova visual completamente em branco
- **Prioridade:** 1 (aprovação falsa)
- **Situação:** reproduzido
- **Onde:** `powerbi_migracao/conferir_layout.py:38-61`, `154-174`, `260`
- **O que acontece:** (a) `pelo_arquivo` olha só `(x, y, w, h)`: os dois visuais pendentes (`Ranking` e `Topo`) saem como `parecido` (`nota=""`); (b) `comparar_area` exige >16% de diferença de tinta e saturação `max-min > 40`: um cartão 300×120 com texto escuro `#222222` (9% da área) comparado contra um PNG 100% branco (visual sumiu) sai como `parecido` em `página inteira` e `Cartao KPI` (e `pela_imagem` nem checa caixas de filtros) × visual pendente ou área sem tinta onde o original tem conteúdo deve sair como `olhar` (código 1).
- **Critério de correção:** `pelo_arquivo` marca `b.get("pendente")` como `olhar`; `comparar_area` acusa quando um lado tem tinta e o outro está vazio (mesmo com texto cinza/preto abaixo de 16% da caixa).

### 6. Tradutor DAX (`dax.py`) devolve resultado errado sem lançar `NaoTraduz` em `HASONEVALUE`/`SELECTEDVALUE` com `NULL` e `IFERROR` com `BLANK()`
- **Prioridade:** 1 (número errado)
- **Situação:** reproduzido
- **Onde:** `powerbi_migracao/dax.py:610-611`, `636-642`
- **O que acontece:** tabela com `('SP', NULL)` e `(NULL, NULL)` → SQL gerado no DuckDB devolve `HASONEVALUE(T[uf]) = True`, `SELECTEDVALUE(T[uf], "Multi") = 'SP'` e `IFERROR(SUM(T[v]), 99) = 99.0` × no DAX há 2 valores distintos (`"SP"` e `BLANK()`), então o correto é `False`, `"Multi"` e `BLANK()` (ou recusar com `NaoTraduz` em `IFERROR`).
- **Critério de correção:** `HASONEVALUE`/`SELECTEDVALUE` contam `NULL` como valor distinto (`DISTINCT`), e `IFERROR` vira `NaoTraduz` (ou distingue erro de `BLANK()`).

### 7. `migrar.py:numero()` remove unidades do Power BI (`Mi`/`Mil`), quebra em digitação inválida e `RECORTES.csv` silencia erro
- **Prioridade:** 1 (aprovação falsa / trava de uso)
- **Situação:** reproduzido
- **Onde:** `powerbi_migracao/migrar.py:409-417`; `powerbi_migracao/recortes.py:267`; `powerbi_migracao/homologar.py:369`
- **O que acontece:** cartão padrão do Power BI (`"R$ 34,30 Mi"`) → `numero()` apaga `"Mi"` e lê `34.3`, aprovando contra Databricks `34.3` (`_bate = True`) ou falhando sem explicar; `"100-50"`, `"1,2,3"` ou `"--10"` derrubam o CLI com `ValueError`; em `RECORTES.csv`, `"abc"` é ignorado como vazio e, como `R:fora` tem `bloqueia=False`, o parecer segue `HOMOLOGADO` × unidade abreviada e texto malformado devem ser recusados com mensagem clara ensinando a ler o valor exato no Power BI.
- **Critério de correção:** `numero()` rejeita letras de unidade (`Mi`/`Mil`/`K`/`M`/`Bi`) e caracteres inválidos sem exceção solta; valor inválido em `RECORTES.csv` falha a rodada em vez de ser ignorado.

### 8. Travas concretas para uso sozinho no Windows sem programar
- **Prioridade:** 2 (trava o uso)
- **Situação:** reproduzido (`.PBIP`) e só lido no código (demais)
- **Onde:** `.agents/skills/*/SKILL.md` (38 ocorrências de `python3`), `governanca/guarda.py:213,218`, `governanca/conexao.py:129`, `governanca/sql_util.py:34,48,75`, `powerbi_migracao/migrar.py:528,862`, `paineis_html/estudio_guia.py:71`
- **O que acontece:** skills e lembretes da guarda instruem `python3`; `subprocess` lê saída do Databricks CLI sem `encoding="utf-8"` (quebra em `cp1252` se a pessoa esquecer `$env:PYTHONUTF8="1"`); `migrar.py publicar` gera `$(cat ...)` (quebra JSON no PowerShell); `estudio_guia.py:71` usa `p.suffix == ".pbip"` sensível a maiúsculas (`MEU.PBIP` não resolve a pasta pai).
- **Critério de correção:** `encoding="utf-8"` nos `subprocess`, `.suffix.lower() == ".pbip"`, comando de publicação compatível com PowerShell (ex.: arquivo direto ou `Get-Content -Raw`), e orientação explícita de `python` do `.venv` nas skills.

### 9. Inconsistência entre promessa de `converter.py` e checagem real, além de volume documental e regex duplicada
- **Prioridade:** 3 (melhoria)
- **Situação:** só lido no código
- **Onde:** `powerbi_migracao/converter.py:231-240`, `475`; `powerbi_migracao/migrar.py:69` × `paineis_html/painel_html.py:65`; `docs/CHANGELOG.md` (9.230 linhas)
- **O que acontece:** `CONVERSAO.md` afirma que tudo saiu igual na releitura, mas `converter.conferir()` só compara o subconjunto lido por `ler_tmsl`/`ler_tmdl` (sem `summarizeBy`, `calculationGroup`, `formatStringDefinition`, `modelPermission` nem partições além da primeira). A lista `PESSOAL` diverge entre `migrar.py` (sem `nome`, com `rg`/`segurado`) e `painel_html.py` (com `nome`, sem `rg`/`segurado`). O repositório acumula 255 arquivos `.md` (42.787 linhas) contra 197 `.py` (70.978 linhas).
- **Critério de correção:** centralizar a lista de PII num único módulo, alinhar o texto de `CONVERSAO.md` ao que `conferir()` realmente valida e arquivar/podar `CHANGELOG.md` antigo.

## Perguntas 4 a 7 (resumo objetivo)

- **Promessa × código (Q4):** o `README.md` diz *"O que não foi conferido nunca aparece como aprovado"* e *"Dado pessoal não vai"*, ambos quebrados pelos achados 1, 2, 4 e 5; a varredura de segredos/e-mails/caminhos no Git está limpa (0 achados).
- **Testes e mutantes (Q5):** há uma base sólida (65 portões, 549 mutantes; `mudar` 108/108, `converter` 32/32, `apresentacao` 50/50, `homologar` 35/35, `recortes` 24/24, `painel_html` 79/79, `guarda` 111/111), mas os testes foram escritos junto com o código e não cobriram casos adversariais simples (duplicatas em `lado_a_lado`, gráfico não conferido no modo arquivo, quebra de visual na regressão, visual branco no layout, PII dentro de medida).
- **O que sobra (Q6):** 42,7 mil linhas de Markdown (255 `.md`), com `CHANGELOG.md` de 9.230 linhas e regex de PII duplicada em módulos distintos.
- **Para a v2.0.0 (Q7):** **impede:** fechar os achados 1 a 7 (especialmente 1, 2, 3, 4) e rodar o `ROTEIRO_TRABALHO.md` uma vez no Windows real com Power BI Desktop; **pode esperar:** achado 9, leitor de rastro (D-105), apresentação final e melhorias de escala.

## O que está bom e não deve mudar

- A disciplina de mutantes por portão (`governanca/mutantes.py`, 65 portões / 549 mutantes) e a validação automática de documentação (`docs/validar_docs.py`).
- A transparência do quadro `docs/09_TESTADO_E_PENDENTE.md` e a separação rígida de dados locais em `specs/.local/` (0 vazamentos encontrados no Git).
- O desenho determinístico sem LLM para traduzir DAX, recusando o que não conhece em vez de chutar, e exigindo `motivo` + `aprovado_por` humano nos aceites.
- A correção rápida das rodadas anteriores (H16 em `painel_html.py`/`apresentacao.py` continua firme, 50/50 e 79/79).
- A guarda de hooks (`governanca/guarda.py`, 111/111) e o `bootstrap.py` (22/22) com `--only-binary :all:` e versões travadas.

## Opinião (fora dos achados)

O projeto cresceu muito em amplitude (de medalhão/DQX/FinOps/tuning até estúdio web, bot do Teams, migração e edição de Power BI), o que aumentou o risco de travas ficarem desiguais entre módulos — por exemplo, a regra H16 de duplicatas e a checagem de PII no SQL já existem em `painel_html.py`, mas faltaram em `powerbi_migracao/`. Antes de adicionar qualquer recurso novo, vale congelar o escopo da v2.0.0 em cima dos fluxos de `ROTEIRO_TRABALHO.md` e padronizar as mesmas travas de integridade e privacidade nos dois geradores.

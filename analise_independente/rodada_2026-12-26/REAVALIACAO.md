# Reavaliação · rodada 2026-12-26 (v1.18.1 + harmonia do fluxo agêntico e da fábrica)

- **Commit analisado:** `347a6779418f1ee5581077354a4fb02060a514a2` (`v1.18.1`, após `880dc0d` e `347a677`).
- **Data:** 26/12/2026.
- **Ferramenta / modelo:** Antigravity (Gemini), em clone limpo, sem rede, sem Databricks e sem editar código do projeto.
- **O que não foi verificado:** Databricks real, rede, Power BI Desktop/Windows real, navegador headless e sockets `127.0.0.1` (`migrar.py testar` na etapa OAuth local, `estudio.py testar` no servidor HTTP e `conferir_layout.py`).

## Veredito

**Os 3 bloqueadores de prioridade 1 da rodada anterior (A1, A2 e A3) e o aviso de RLS no HTML (A4) foram sanados em `v1.18.1`** com desenho mais limpo do que o sugerido originalmente (módulos únicos `governanca/aprovador.py` e `governanca/padroes_pii.py`, com testes e mutantes pegos no CI). Já ao avaliar o **fluxo da intenção até a entrega, apresentação e documentação** e a **harmonia entre o fluxo agêntico e a fábrica**, o quadro é: cada peça individual funciona muito bem, mas **existem 4 desalinhamentos concretos nas costuras** — o principal sendo que `fabrica.py evidencia` não consegue dar `PASS` em **nenhuma** das 33 tarefas sem gate do modelo `specs/aplicar-base-bruta/modelos/TAREFAS.md`, e `governanca/guarda.py` deixa passar sem pedir permissão comandos que gastam warehouse (`migrar.py recortes`, `ficticio --destino`, `homologar`) enquanto pede confirmação em conferências 100% offline (`apresentacao.py conferir`, `mudar.py conferir`).

---

## 1 · Reanálise das correções de `v1.18.1` (`3b57c19` → `347a677`)

| Achado | Situação em `347a677` | Prova executada |
|---|---|---|
| **A1** · Colisão de apelido no `lote.py` + `.PBIP` | **Sanado.** `lote.nomear()` adiciona sufixo hash de 6 caracteres quando dois nomes truncam iguais e falha fechado se ainda houver repetição; `lote.descobrir()` usa `suffix.lower() == ".pbip"`. | Reteste A1: `apelidos: ['lote_financeiro_mensal_relatorio_711bb9', 'lote_financeiro_mensal_relatorio_2bdec2']`, `colisao: False`, `SoNorte_present: True`. |
| **A2** · Travas no `mudar.py` CLI + rollback + `.PBIP` | **Sanado.** `governanca/aprovador.py` unificou `eh_pessoa()` (usado por `mudar.py`, `homologar.py`, `melhorias.py`, `estudio_guia.py` e `estudio_powerbi.py`); `mudar.aplicar()` refaz a regressão, barra `REPROVADA`, exige `--ciente` em `PARCIAL`/`SEM_PROVA`, bloqueia nomes de agente e restaura arquivos em `OSError` no `_trocar`; `.PBIP` maiúsculo aceito em `mudar.py` e `leitor.py`. | Reteste A2: `"agente"`, `REPROVADA` e `PARCIAL` sem `--ciente` barrados com `mudar.Erro`; `POS_VENDA.PBIP` aceito; `governanca/aprovador.py testar` passou (`3/3`). |
| **A3** · PII fragmentado (`migrar.py`, `painel_html.py`, `estudio_fontes.py`) | **Sanado (e melhorado).** `governanca/padroes_pii.py` separa `sugere_dado_pessoal` (tag LGPD no catálogo) de `identifica_pessoa` + `so_conta` (saída aberta). `347a677` ainda corrigiu `cep_malformado` para não bloquear contagem agregada. | `padroes_pii.py testar` `79/79`; Reteste A3: `cliente_nome`, `corretor_nome`, `titular_nome`, `beneficiario_id`, `cep`, `logradouro` e `nome_completo` barrados nas 3 saídas (`migrar_leaked: False`, `h06_count: 1`). |
| **A4** · Aviso RLS no `html/relatorio.html` | **Sanado.** `desenho.py:757,778` inclui `POR_PESSOA` no `<header>` do HTML quando `plano['por_pessoa']` está ativo. *(CONVERSAO.md e rotação do CHANGELOG ficaram para após `v2.0.0`, conforme `TRIAGEM.md`.)* | `mutantes.py checar --portao revisao_desenho`: `15 de 15` pegos (incl. `sem-aviso-de-acesso`); `testes_revisao.py` passou sem falha. |

*Observação menor sobre `aprovador.py`:* `"Claude Opus"` ou `"Gemini Pro"` não caem em `AGENTES | JUNTO` (porque `"opus"` e `"pro"` não estão em `JUNTO`). Não é bloqueador, mas vale adicionar nomes comuns de famílias de modelos se quiser cobrir assinaturas acidentais de modelo.

---

## 2 · Como está o fluxo da intenção até entrega, apresentação ou documentação

O repositório oferece **duas trilhas principais** e um **fechamento comum**, com excelente separação entre *intenção/proposta* (humano ou LLM) e *execução/prova* (scripts determinísticos em Python):

1. **Trilha 1 — Fábrica de base de dados (base bruta → medalhão → qualidade → governança → consumo → documentação):**
   - **Entrada:** skill `/aplicar-base-bruta` (sincronizada em `.agents/skills/`, `.github/skills/` e `.claude/skills/` via `governanca/portas.py`).
   - **Orquestração:** `governanca/fabrica.py status` lê `TAREFAS.md` + `DECISOES.md` + `evidencias.json` e devolve exatamente um `NEXT=` (`INICIAR`, `SEGUIR`, `ESPERA_DONO`, `BLOQUEADO`, `PRONTO`, `ARQUIVADA`).
   - **Escopo modular:** `linhagem_base.py` + `cenario.py` + `descobrir_base.py` alimentam `modulos.py avaliar` → gate `G11` → `modulos.py planejar`.
   - **Entrega e documentação:** `antes_depois.py` (`T9.1`) e slides (`T9.2`), além da ponte automática para o loop noturno (`noturno/noturno.py` coleta `FAB-` de cada base em `specs/`).
   - **Prova no CI:** `governanca/integracao.py testar` (`15/15`) e `governanca/portas.py checar` (`ok`).

2. **Trilha 2 — Consumo, migração Power BI e apresentação (pedido de negócio → painel / slides / `.pbip`):**
   - **Via humana (sem agente):** `paineis_html/estudio.py servir` unifica os fluxos na tela guiada (texto livre/Genie/tabela/CSV → painel HTML/React; migrar Power BI; mudar indicador no `.pbip`; montar apresentação em 6 modelos).
   - **Via agêntica:** skills `/painel-html` (com `apresentacao.py` no passo 7), `/migrar-powerbi` e `/mudar-powerbi`, todas respaldadas por conferidores determinísticos (`H01`–`H16`, `A01`–`A07`, `M01`–`M23`, `homologar`, `regressao`).

3. **Fechamento e documentação:**
   - Skill `/fechar-entrega`: exige entrada em `docs/CHANGELOG.md` com **Não verificado**, `docs/gerar_inventario.py`, `docs/validar_docs.py`, varredura L70/R10 e **Outcome Brief** (`noturno/brief.py validar -`), distinguindo prova `direct` vs `reported`.

---

## 3 · O fluxo agêntico e a fábrica funcionam em harmonia? (4 desalinhamentos reproduzidos)

As peças funcionam bem **dentro de cada módulo**, mas existem **4 pontos de atrito nas costuras entre fábrica, guarda de hooks, skills e apresentações**:

### D1 · `fabrica.py evidencia` não gera `PASS` em nenhuma tarefa do modelo de base bruta

- **Prioridade:** 1 (quebra a promessa central da fábrica entre a skill `/aplicar-base-bruta` e `fabrica.py`).
- **Onde:** `governanca/fabrica.py:150-169` (`comandos_da_verificacao`) × `specs/aplicar-base-bruta/modelos/TAREFAS.md`.
- **O que acontece:** `/aplicar-base-bruta` (passo 5) e o rodapé de `fabrica.py status` mandam rodar `fabrica.py evidencia --pasta specs/<apelido> --tarefa T#.#` ao terminar cada tarefa. Porém, no modelo `specs/aplicar-base-bruta/modelos/TAREFAS.md` (**54 tarefas**: 21 gates + 33 tarefas sem gate), **`0` de 33 tarefas sem gate** têm comando executável que leve a `PASS`: `28` não trazem `` `python3 <script>.py ...` `` (ex.: `T9.1` escreve `` `antes_depois.py checar` `` sem `python3 governanca/` e `T6.3` escreve `` `governanca/paineis.py checar` `` sem `python3`), e `5` (`T0.1`, `T0.2`, `T1.1`, `T3.1`, `T4A.2`) têm lacunas `<...>`. Resultado: toda execução em base nova cai em `UNPROVEN` (`RC=3`). Na prática, só `specs/harness/TAREFAS.md` tem provas rodadas (`4`); `piloto_credito` (`32 antigas`) e `piloto_sinistros` (`9 antigas` + `8 avisos` de arquivos ausentes na pasta) têm `0` provas rodadas pela fábrica.
- **O que fazer:** padronizar nas linhas `Verificação:` do `modelos/TAREFAS.md` (ou na geração do `TAREFAS.md` pelo `modulos.py planejar --gravar-tarefas`, substituindo `<apelido>` automaticamente) comandos completos `python3 <caminho>.py ...` para as tarefas com verificação offline, e testar no CI que pelo menos as tarefas offline do modelo produzem comando rodável em `comandos_da_verificacao()`.

### D2 · `governanca/guarda.py` desalinhada das skills (furo de cota + bloqueio em conferência offline)

- **Prioridade:** 1 (furo de segurança de cota no hook do Copilot e na própria `fabrica.py evidencia`, que chama `guarda.pergunta_do_comando()`).
- **Onde:** `governanca/guarda.py:48-52` (`GASTA` e `SEM_COTA`).
- **O que acontece:**
  - **Passa sem perguntar (mas gasta cota ou altera o workspace):** `powerbi_migracao/migrar.py recortes` (até 40+ consultas no warehouse), `powerbi_migracao/migrar.py ficticio ... --destino` (cria tabelas no Databricks) e `powerbi_migracao/migrar.py homologar` (consulta o Power BI ao vivo via Execute Queries API) recebem **`PASSA`** da guarda — embora a skill `migrar-powerbi` mande pedir o sim do dono.
  - **Pede confirmação à toa (mas é 100% offline):** `paineis_html/apresentacao.py conferir` e `powerbi_migracao/mudar.py conferir` leem só arquivos locais, mas não constam em `SEM_COTA`, então a guarda devolve **`ask`** (*"pode gastar a cota do warehouse ou mudar o workspace"*).
- **O que fazer:** incluir `"recortes"`, `"homologar"` (e `"ficticio"` quando tiver `--destino`) em `guarda.py`, adicionar `("apresentacao.py", "conferir")` e `("mudar.py", "conferir")` em `SEM_COTA`, e criar um teste de paridade que confira os subcomandos citados nas 5 skills contra `guarda.decidir()`.

### D3 · Contrato de fechamento (`Outcome Brief`) ausente em 2 das 5 skills

- **Prioridade:** 2 (atrito direto com o hook `agentStop` do Copilot e comportamento desigual entre harnesses).
- **Onde:** `.agents/skills/mudar-powerbi/SKILL.md`, `.agents/skills/aplicar-base-bruta/SKILL.md` e `governanca/guarda.py:213-233` (`fim`).
- **O que acontece:** o hook `agentStop` (`.github/hooks/harness.json` → `guarda.py fim`) bloqueia a resposta final se o agente editou arquivo e não emitiu `<!-- briefspec:outcome:v1 -->`. As skills `fechar-entrega`, `painel-html` e `migrar-powerbi` mandam fechar com o Outcome Brief, mas **`mudar-powerbi` e `aplicar-base-bruta` não mencionam `/fechar-entrega` nem `Outcome Brief`**. No Copilot, o hook barra de surpresa no fim; no Codex e no Claude Code (onde não há hook), o agente encerra sem o bloco.
- **O que fazer:** adicionar a linha padrão de fechamento com Outcome Brief (`/fechar-entrega`) no fim de `mudar-powerbi/SKILL.md` e `aplicar-base-bruta/SKILL.md`, rodar `governanca/portas.py gerar` e checar essa regra em `portas.py checar`.

### D4 · Pontes incompletas entre Fábrica, Power BI migrado e Apresentação

- **Prioridade:** 2 (harmonia do fluxo ponta a ponta da intenção até a apresentação).
- **Onde:** `paineis_html/apresentacao.py`, `specs/aplicar-base-bruta/modulos.yml` (`paineis` / `T9.2`) e `.agents/skills/painel-html/SKILL.md`.
- **O que acontece:**
  1. `apresentacao.py` só lê o formato `painel_html` (`painel.yml` + `dados.json`); **não consegue gerar slides a partir de um relatório migrado do Power BI** (`specs/.local/powerbi/<ap>/plano.json` + `dados.json`).
  2. A fábrica (`modulos.yml` / `modelos/TAREFAS.md`) ainda termina em `T6.3` (painel AI/BI) e `T9.2` (slide manual de antes × depois), sem ligar ao motor novo `painel_html.py` + `apresentacao.py` (regras `H01`–`H16` e `A01`–`A07`).
  3. Na via agêntica, criar uma apresentação não tem entrada explícita própria (está dentro do passo 7 de `/painel-html`), diferente do estúdio web onde é um dos caminhos iniciais.
- **O que fazer:** expor claramente na documentação/skills quando usar `/painel-html` para apresentações (ou criar um atalho/ponte que converta um `plano.json` + `dados.json` da migração para o `apresentacao.py`) e atualizar `T6.3`/`T9.2` da fábrica quando o fluxo de consumo HTML/apresentações entrar no escopo padrão da v2.

---

## 4 · Verificação reproduzível (executada em `347a677`)

### 4.1 · Comandos de teste rodados em `347a677`

| Comando | Resultado real | Código de saída |
|---|---|---:|
| `git rev-parse HEAD` | `347a6779418f1ee5581077354a4fb02060a514a2` | `0` |
| `python3 governanca/padroes_pii.py testar` | `79/79` | `0` |
| `python3 governanca/aprovador.py testar` | `3/3` | `0` |
| `python3 powerbi_migracao/testes_revisao.py` | passou sem falha | `0` |
| `python3 governanca/portas.py checar` | `portas ok: .agents/skills = .github/skills = .claude/skills` | `0` |
| `python3 governanca/integracao.py testar` | `15/15` | `0` |
| `python3 governanca/mutantes.py checar --portao revisao_desenho` | `15 de 15 mutantes pegos` | `0` |
| `python3 docs/validar_docs.py` | `documentação ok` | `0` |

### 4.2 · Contraprova D1, D2 e D3 (harmonia fábrica × guarda × skills)

```bash
python3 - <<'PY'
import pathlib, sys
sys.path.insert(0, "governanca")
import fabrica, guarda

# D1: cobertura real de fabrica.py evidencia no modelo aplicar-base-bruta
tarefas = fabrica.ler_tarefas(pathlib.Path("specs/aplicar-base-bruta/modelos/TAREFAS.md").read_text(encoding="utf-8"))
nao_gates = [t for t in tarefas if not t["gate"]]
pass_possivel = [t["id"] for t in nao_gates if (lambda r, f: bool(r) and not f)(*fabrica.comandos_da_verificacao(t["verificacao"]))]

# D2: guarda.py em comandos com cota vs comandos 100% offline
lista = guarda.padroes()
dec = lambda c: (guarda.decidir("bash", {"command": c}, lista) or ("PASSA",))[0]
d2 = {
    "recortes_gasta_cota": dec("python3 powerbi_migracao/migrar.py recortes rel_a --perfil p --warehouse w"),
    "ficticio_destino_cria_tabelas": dec("python3 powerbi_migracao/migrar.py ficticio rel_a --destino cat.sch"),
    "homologar_api_pbi": dec("python3 powerbi_migracao/migrar.py homologar rel_a --perfil p"),
    "apresentacao_conferir_offline": dec("python3 paineis_html/apresentacao.py conferir specs/.local/paineis/x"),
    "mudar_conferir_offline": dec("python3 powerbi_migracao/mudar.py conferir prop_a"),
}

# D3: skills que citam Outcome Brief
d3 = {sk.parent.name: ("Outcome Brief" in sk.read_text(encoding="utf-8")) for sk in sorted(pathlib.Path(".agents/skills").glob("*/SKILL.md"))}

print({"D1_nao_gates": len(nao_gates), "D1_pass_possivel": pass_possivel, "D2": d2, "D3_outcome_brief": d3})
PY
```

Resultado obtido (`RC=0`):

```text
{'D1_nao_gates': 33, 'D1_pass_possivel': [], 'D2': {'recortes_gasta_cota': 'PASSA', 'ficticio_destino_cria_tabelas': 'PASSA', 'homologar_api_pbi': 'PASSA', 'apresentacao_conferir_offline': 'ask', 'mudar_conferir_offline': 'ask'}, 'D3_outcome_brief': {'aplicar-base-bruta': False, 'fechar-entrega': True, 'migrar-powerbi': True, 'mudar-powerbi': False, 'painel-html': True}}
```

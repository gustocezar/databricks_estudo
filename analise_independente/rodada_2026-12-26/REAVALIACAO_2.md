# Reavaliação 2 · rodada 2026-12-26 (`v1.18.2`)

- **Commit analisado:** `8950a01e594a26db328a5433d051e2d5485dc271` (`v1.18.2`).
- **Data:** 26/12/2026.
- **Ferramenta / modelo:** Antigravity (Gemini), em clone limpo, sem rede, sem Databricks e sem alterar código do projeto.
- **O que não foi verificado:** Databricks real, rede, Windows/Power BI Desktop real, navegador headless e sockets locais (`127.0.0.1`).

## Veredito

**Os bloqueadores de harmonia D2 e D3 foram sanados em `v1.18.2`**, com reforço estrutural no CI: `governanca/guarda.py checar` agora reprova qualquer comando citado nos guias/skills que não esteja classificado (o que inclusive fechou mais 4 comandos sem pergunta: `cenario.py detectar`, `genie.py criar`, `linhagem_base.py comparar --executar` e `mudar.py desfazer`), e `governanca/portas.py checar` agora exige `/fechar-entrega` em todas as skills. **D1** e **D4** foram formalmente adiados pelo dono para depois do teste no trabalho (`D-106` em `specs/harness/DECISOES.md`), decisão coerente: **não há mais bloqueadores técnicos offline impedindo o teste de campo do `specs/harness/ROTEIRO_TRABALHO.md`**.

---

## 1 · Reanálise das correções de `v1.18.2` (`347a677` → `8950a01`)

| Item | Situação em `8950a01` | Prova executada |
|---|---|---|
| **D2** · `guarda.py` desalinhada das skills | **Sanado (e blindado no CI).** `recortes`, `homologar`, `cenario.py detectar`, `genie.py criar`, `comparar --executar` e `mudar.py desfazer` agora devolvem `ask`; `apresentacao.py conferir` e `mudar.py conferir` devolvem `PASSA`; `guarda.py checar` exige classificação de todos os comandos citados nos guias. *(Confirmado também no código que `migrar.py ficticio --destino` só grava arquivos locais, conforme `TRIAGEM.md`.)* | `guarda.py checar` ok; `guarda.py testar` passou; `mutantes.py checar --portao guarda`: `23 de 23` pegos. |
| **D3** · `Outcome Brief` ausente em 2 skills | **Sanado (e blindado no CI).** `aplicar-base-bruta` e `mudar-powerbi` agora encerram exigindo Outcome Brief via `/fechar-entrega`, sincronizadas nas 3 portas; `portas.py checar` reprova qualquer skill sem `/fechar-entrega`. | `portas.py checar` ok; `portas.py testar`: `23/23`; `mutantes.py checar --portao portas`: `7 de 7` pegos (incl. `skill-sem-fechamento`). |
| **D1** · `fabrica.py evidencia` no modelo (`0/33` com `PASS`) | **Em aberto por decisão do dono (`TRIAGEM.md`).** Mantém `0/33` sem gate com `PASS` automático (falha fechado em `UNPROVEN`, não aprova falso). Adiado para depois do teste no trabalho. | Reteste em `8950a01`: `D1_pass_possivel: []`. |
| **D4** · Pontes Power BI migrado → apresentação e fábrica → `painel_html` | **Em aberto por decisão do dono (`D-106`).** Adiado para depois do teste no trabalho. | Registrado em `specs/harness/DECISOES.md` (`D-106`). |

### Detalhe residual encontrado na prova adversarial (Prioridade 3 — não bloqueia o teste no trabalho)

- **Opção antes do subcomando em `governanca/guarda.py:48`:** `SCRIPT = re.compile(r"([\w./\\-]+\.py)\s+([a-z_]+)")` exige que o subcomando venha imediatamente após `.py`. Em `powerbi_migracao/migrar.py:761-766`, opções como `--perfil p --warehouse w` são aceitas antes do subcomando (`python3 powerbi_migracao/migrar.py --perfil p --warehouse w consultar rel_a`); nesse formato, `guarda.decidir()` devolve `PASSA` em vez de `ask` (o mesmo vale para `recortes`). Como os guias sempre trazem o subcomando primeiro, é um risco baixo (Prioridade 3), fácil de fechar depois aceitando opções `--chave valor` entre `.py` e o verbo.

---

## 2 · Estado atual do fluxo (intenção → entrega / apresentação / documentação) e harmonia agêntica

- **Frente de segurança e travas (CLI × Tela × Hooks × Skills):** **em harmonia.** As regras críticas (PII em `padroes_pii.py`, aprovador humano em `aprovador.py`, regressão e rollback em `mudar.py`, classificação de comandos em `guarda.py`, fechamento obrigatório com `/fechar-entrega` em `portas.py`) têm fonte única, testes no CI e mutantes pegos.
- **Frente de ponta a ponta (intenção → entrega / apresentação / documentação):** **pronta para prova de campo**, com duas trilhas bem delimitadas (Fábrica de base bruta via `/aplicar-base-bruta` + `fabrica.py` + loop noturno; Consumo/Power BI/Apresentações via `estudio.py` e skills `/painel-html`, `/migrar-powerbi`, `/mudar-powerbi`, fechando em `/fechar-entrega`). A integração entre as duas trilhas (**D1** e **D4**) ficou conscientemente agendada para após o teste real (`D-106`).
- **Próximo passo de maior valor para a `v2.0.0`:** parar de polir offline e executar uma rodada real completa de `specs/harness/ROTEIRO_TRABALHO.md` em Windows corporativo com Power BI Desktop, Databricks e usuário reais.

---

## 3 · Verificação reproduzível (executada em `8950a01`)

| Comando | Resultado real | Código de saída |
|---|---|---:|
| `git rev-parse HEAD` | `8950a01e594a26db328a5433d051e2d5485dc271` | `0` |
| `python3 governanca/guarda.py checar` | `guarda ok: 4 eventos ligados, no macOS, no Linux e no Windows` | `0` |
| `python3 governanca/guarda.py testar` | passou sem falha | `0` |
| `python3 governanca/portas.py checar` | `portas ok: .agents/skills = .github/skills = .claude/skills` | `0` |
| `python3 governanca/portas.py testar` | `23/23 testes passaram` | `0` |
| `python3 governanca/mutantes.py checar --portao guarda` | `23 de 23 mutantes pegos` | `0` |
| `python3 governanca/mutantes.py checar --portao portas` | `7 de 7 mutantes pegos` | `0` |
| `python3 docs/validar_docs.py` | `documentação ok` | `0` |

Bloco reproduzível (reteste D1–D3 + caso adversarial de `guarda.py`):

```bash
python3 - <<'PY'
import pathlib, sys
sys.path.insert(0, "governanca")
import fabrica, guarda

tarefas = fabrica.ler_tarefas(pathlib.Path("specs/aplicar-base-bruta/modelos/TAREFAS.md").read_text(encoding="utf-8"))
pass_possivel = [t["id"] for t in tarefas if not t["gate"] and (lambda r, f: bool(r) and not f)(*fabrica.comandos_da_verificacao(t["verificacao"]))]

lista = guarda.padroes()
dec = lambda c: (guarda.decidir("bash", {"command": c}, lista) or ("PASSA",))[0]
d2 = {
    "recortes": dec("python3 powerbi_migracao/migrar.py recortes rel_a --perfil p --warehouse w"),
    "homologar": dec("python3 powerbi_migracao/migrar.py homologar rel_a --perfil p"),
    "cenario_detectar": dec("python3 governanca/cenario.py detectar --perfil p"),
    "genie_criar": dec("python3 governanca/genie.py criar"),
    "comparar_executar": dec("python3 governanca/linhagem_base.py comparar --saida x --executar"),
    "mudar_desfazer": dec("python3 powerbi_migracao/mudar.py desfazer prop_a"),
    "apresentacao_conferir": dec("python3 paineis_html/apresentacao.py conferir specs/.local/paineis/x"),
    "mudar_conferir": dec("python3 powerbi_migracao/mudar.py conferir prop_a"),
}
d3 = {sk.parent.name: ("Outcome Brief" in sk.read_text(encoding="utf-8") and "/fechar-entrega" in sk.read_text(encoding="utf-8"))
      for sk in sorted(pathlib.Path(".agents/skills").glob("*/SKILL.md")) if sk.parent.name != "fechar-entrega"}
adv = {
    "flag_antes_consultar": dec("python3 powerbi_migracao/migrar.py --perfil p --warehouse w consultar rel_a"),
    "flag_antes_recortes": dec("python3 powerbi_migracao/migrar.py --perfil p recortes rel_a"),
}
print({"D1_pass_possivel": pass_possivel, "D2": d2, "D3": d3, "P3_flag_antes": adv})
PY
```

Resultado obtido (`RC=0`):

```text
{'D1_pass_possivel': [], 'D2': {'recortes': 'ask', 'homologar': 'ask', 'cenario_detectar': 'ask', 'genie_criar': 'ask', 'comparar_executar': 'ask', 'mudar_desfazer': 'ask', 'apresentacao_conferir': 'PASSA', 'mudar_conferir': 'PASSA'}, 'D3': {'aplicar-base-bruta': True, 'migrar-powerbi': True, 'mudar-powerbi': True, 'painel-html': True}, 'P3_flag_antes': {'flag_antes_consultar': 'PASSA', 'flag_antes_recortes': 'PASSA'}}
```

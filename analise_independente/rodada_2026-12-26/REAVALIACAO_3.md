# Reavaliação 3 · rodada 2026-12-26 (`v1.19.0`)

- **Commit analisado:** `07aebdac53fab8b1352f94630c86b52fa53444b8` (`v1.19.0`).
- **Data:** 27/12/2026.
- **Ferramenta / modelo:** Antigravity (Gemini), em clone limpo, sem rede, sem Databricks e sem editar código do projeto.
- **O que não foi verificado:** Databricks real, rede, Windows/Power BI Desktop real, navegador headless e sockets locais (`127.0.0.1`).

## Veredito

**Todas as correções da `v1.19.0` (D1, D4 e o residual P3 de `guarda.py`) passaram nos testes e nas provas adversariais, sem nenhum achado novo bloqueador.** A ponte nova (`powerbi_migracao/ponte.py`, `migrar.py apresentar`) fechou a última costura entre relatório migrado do Power BI e apresentação conferida (`26/26` casos, `10/10` mutantes pegos), resistindo aos ensaios de séries não aditivas (taxas %, ticket médio e saldo por faixa não são somados), múltiplos KPIs no mesmo dataset e invalidação de `homologacao.json` (`esquecer_parecer`). **No plano offline/código, o ciclo está encerrado:** o único passo restante para a `v2.0.0` madura é executar `specs/harness/ROTEIRO_TRABALHO.md` no ambiente real de trabalho (Windows + Power BI Desktop + Databricks + usuário real).

---

## 1 · Reanálise das correções de `v1.19.0` (`8950a01` → `07aebda`)

| Item | Situação em `07aebda` | Prova executada |
|---|---|---|
| **P3** · Opção antes do subcomando em `guarda.py` | **Sanado.** `guarda.acoes()` lê opções com/sem valor, comando quebrado em linhas (`\`) e valores com espaço entre aspas (`sem_textos` normaliza antes). `migrar.py apresentar` entra como livre e `guarda.py checar` segue exigindo classificação de todos os comandos dos guias. | `guarda.py checar` ok; `guarda.py testar` ok; `mutantes.py checar --portao guarda`: **`25 de 25` pegos**; ensaio adversarial com `--perfil p --warehouse w consultar`, `--perfil "meu perfil" consultar` e quebra de linha: todos **`ask`**. |
| **D1** · `fabrica.py evidencia` no modelo `TAREFAS.md` | **Sanado onde cabe sem rede.** `T8.1`, `T8.4` e `T9.1` passam direto (`PASS`); `T9.2` fica `UNPROVEN` com `<pasta do painel>` e dá `PASS` quando a pasta é preenchida; `T6.3` permanece `UNPROVEN` (gate/decisão do dono). | `fabrica.py testar` ok; `mutantes.py checar --portao fabrica`: **`18 de 18` pegos**. |
| **D4** · Ponte Power BI migrado → apresentação + fábrica → painéis | **Sanado.** `powerbi_migracao/ponte.py` (`migrar.py apresentar`) converte o relatório migrado já consultado para `apresentacao/` (`painel.yml` + `dados.json`) sem gastar warehouse, reaproveitando `apresentacao.py` (`A01`–`A07`), `painel_html.checar` (`H01`–`H16`) e `esquecer_parecer` (`migrar.py:329,687`). `T6.3` e `T9.2` em `modelos/TAREFAS.md` e as skills `/migrar-powerbi` e `/painel-html` (nas 3 portas) agora ligam os fluxos. | `ponte.py testar`: **`26/26`**; `mutantes.py checar --portao ponte`: **`10 de 10` pegos**; `painel_html.py testar`: **`82/82`**; `apresentacao.py testar` ok; `portas.py checar` ok; `docs/validar_docs.py` ok. |

### Provas adversariais adicionais sobre `powerbi_migracao/ponte.py`

1. **Séries não aditivas (taxa %, ticket médio e saldo por faixa):** com `sem_fichas: True`, `ponte.py` + `apresentacao.py` mantêm cada série separada (`taxa@Vida`, `taxa@Auto`, `ticket@Vida`, `ticket@Auto`, `saldo@0-30`, `saldo@31-60`) e **não** somam percentuais, médias nem saldos entre cortes (`taxa_somada_70pct=False`, `ticket_somado_340=False`, `saldo_somado_150=False`).
2. **Múltiplos KPIs distintos no mesmo dataset (`p1_ind`):** 3 cartões de colunas diferentes no mesmo dataset geram `dados.json` com as 3 colunas e passam com `0` erros em `apresentacao.conferir()`.
3. **Alinhamento com homologação:** `migrar.py` chama `esquecer_parecer()` em `consultar` (linha 329) e `limpar_leitura` (linha 687), impedindo carimbo vencido de `"números homologados"`, e `ponte.py` lê exatamente `M._todos(bruto)` como `migrar.comparar()`.

---

## 2 · Verificação reproduzível (executada em `07aebda`)

| Comando | Resultado real | Código de saída |
|---|---|---:|
| `git rev-parse HEAD` | `07aebdac53fab8b1352f94630c86b52fa53444b8` | `0` |
| `python3 powerbi_migracao/ponte.py testar` | `ponte: 26/26` | `0` |
| `python3 governanca/guarda.py checar` | `guarda ok: 4 eventos ligados, no macOS, no Linux e no Windows` | `0` |
| `python3 governanca/guarda.py testar` | passou sem falha | `0` |
| `python3 governanca/fabrica.py testar` | passou sem falha | `0` |
| `python3 paineis_html/apresentacao.py testar` | passou sem falha | `0` |
| `python3 paineis_html/painel_html.py testar` | `82/82 testes passaram` | `0` |
| `python3 governanca/portas.py checar` | `portas ok: .agents/skills = .github/skills = .claude/skills` | `0` |
| `python3 governanca/mutantes.py checar --portao ponte` | `10 de 10 mutantes pegos` | `0` |
| `python3 governanca/mutantes.py checar --portao guarda` | `25 de 25 mutantes pegos` | `0` |
| `python3 governanca/mutantes.py checar --portao fabrica` | `18 de 18 mutantes pegos` | `0` |
| `python3 docs/validar_docs.py` | `documentação ok` | `0` |

Bloco reproduzível (reteste D1 + P3 + ensaio adversarial da ponte com séries não aditivas e múltiplos KPIs):

```bash
python3 - <<'PY'
import json, pathlib, sys, tempfile
sys.path.insert(0, "governanca")
sys.path.insert(0, "powerbi_migracao")
sys.path.insert(0, "paineis_html")
import fabrica, guarda, migrar as M, ponte, apresentacao as A

modelo = {t["id"]: t for t in fabrica.ler_tarefas(pathlib.Path("specs/aplicar-base-bruta/modelos/TAREFAS.md").read_text(encoding="utf-8"))}
d1 = {
    "pass_direto": [tid for tid, t in modelo.items() if not t["gate"] and fabrica.provar(t, lambda c: 0)["estado"] == "PASS"],
    "T9.2_com_pasta": fabrica.provar({**modelo["T9.2"], "verificacao": modelo["T9.2"]["verificacao"].replace("<pasta do painel>", "x")}, lambda c: 0)["estado"],
}

lista = guarda.padroes()
dec = lambda c: (guarda.decidir("bash", {"command": c}, lista) or ("PASSA",))[0]
p3 = {
    "flag_antes_consultar": dec("python3 powerbi_migracao/migrar.py --perfil p --warehouse w consultar rel_a"),
    "quoted_space_val": dec('python3 powerbi_migracao/migrar.py --perfil "meu perfil" consultar rel_a'),
    "multiline_consultar": dec("python3 powerbi_migracao/migrar.py \\\n  --perfil p consultar rel_a"),
    "apresentar_livre": dec("python3 powerbi_migracao/migrar.py apresentar rel_a"),
}

PC, RS, TX = {"t": "percentual", "casas": 1}, {"t": "numero", "casas": 2, "pre": "R$ ", "suf": ""}, {"t": "texto"}
col = lambda n, p, f=TX, med=None, r=None: {"nome": n, "rotulo": r or n, "papel": p, "f": f, "origem": {"t": "med", "tabela": "V", "nome": med} if med else {"t": "col"}}
vis = lambda i, t, d, *c, titulo=None: {"id": i, "tipo": t, "dataset": d, "titulo": titulo, "colunas": list(c)}
meses = [f"2026-{m:02d}-01" for m in range(1, 7)]
inv = {"modelo": {"tabelas": {"V": {"medidas": {"Taxa": {"dax": "DIVIDE(SUM(V[p]),SUM(V[a]))", "descricao": "Taxa"}, "Ticket": {"dax": "AVERAGE(V[v])", "descricao": "Ticket"}}}}}}
plano = {"nome": "Rel", "cores": ["#112233", "#445566"], "datasets": {"d1": {"sql": "SELECT 1", "tabelas": ["V"]}, "d2": {"sql": "SELECT 1", "tabelas": ["V"]}}, "paginas": [{"titulo": "P1", "visuais": [
    vis("v1", "linha", "d1", col("mes", "eixo", {"t": "data"}), col("produto", "serie"), col("taxa", "valor", PC, "Taxa", "Taxa")),
    vis("v2", "linha", "d2", col("mes", "eixo", {"t": "data"}), col("produto", "serie"), col("ticket", "valor", RS, "Ticket", "Ticket")),
]}]}
dados = {"gerado_em": "26/12/2026 09:00", "bloqueados": {}, "datasets": {
    "d1": {"filtros": [], "colunas": ["mes", "produto", "taxa"], "linhas": [[m, p, (0.25 if m == meses[-1] else 0.20) if p == "Vida" else (0.45 if m == meses[-1] else 0.40)] for m in meses for p in ("Vida", "Auto")]},
    "d2": {"filtros": [], "colunas": ["mes", "produto", "ticket"], "linhas": [[m, p, (120.0 if m == meses[-1] else 100.0) if p == "Vida" else (220.0 if m == meses[-1] else 200.0)] for m in meses for p in ("Vida", "Auto")]},
}}
spec, d_out, _ = ponte.montar(inv, plano, dados, "Rel", subir="Taxa, Ticket")
html_ex = A.montar(spec, d_out, "executiva")
html_ac = A.montar(spec, d_out, "acompanhamento")

print({"D1": d1, "P3": p3, "ponte_soma_indevida": ("70,0%" in html_ex + html_ac) or ("340,00" in html_ex + html_ac)})
PY
```

Resultado obtido (`RC=0`):

```text
{'D1': {'pass_direto': ['T8.1', 'T8.4', 'T9.1'], 'T9.2_com_pasta': 'PASS'}, 'P3': {'flag_antes_consultar': 'ask', 'quoted_space_val': 'ask', 'multiline_consultar': 'ask', 'apresentar_livre': 'PASSA'}, 'ponte_soma_indevida': False}
```

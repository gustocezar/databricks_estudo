# Reavaliação 2 de 25/12/2026 · conferência do commit `0a2a7e0`

- **Commit avaliado:** `0a2a7e0f2e301b56e13a328461a188b0919bee41` (inclui `578fd27`, `21a4cf7` e `0a2a7e0`, sobre `b105151`)
- **Revisor:** Antigravity (Gemini) · **Ambiente:** clone limpo separado, sem rede, sem Databricks e sem instalar pacotes. Os registros anteriores (`README.md`, `VERIFICACAO.md`, `TRIAGEM.md` e `REAVALIACAO.md`) foram mantidos intactos.
- **Não verificado:** Databricks real, Windows/Power BI Desktop real, e testes que exigem socket loopback `127.0.0.1` ou Chrome headless no sandbox (`migrar.py testar` na parte OAuth local, `estudio.py testar` e `conferir_layout.py` por foto real).

## Veredito

**Aprovado para seguir ao teste real no trabalho (`specs/harness/ROTEIRO_TRABALHO.md`).** Todas as 5 brechas da primeira reavaliação (`R1` a `R5`) e os dois itens pendentes do Windows do achado 8 (`python` nas skills/guarda e `encoding="utf-8"` nas chamadas ao CLI) foram corrigidos e confirmados em `0a2a7e0`, com 47/47 casos em `testes_revisao.py` e 36/36 mutantes pegos nos 5 portões `revisao_*`. Sobrou apenas **1 caso de borda residual** (referência DAX em outra caixa para coluna pessoal renomeada, ex.: `MAX(lojas[DOC])` apontando para `Lojas[Doc]` → `cpf`), simples de fechar antes da tag `v2.0.0`.

---

## 1 · Correções confirmadas em `0a2a7e0`

| # | Item de `REAVALIACAO.md` / `TRIAGEM.md` | Resultado em `0a2a7e0` |
|---|---|---|
| R1 | Apagar linhas do `CONFERENCIA.csv` ainda devolvia `HOMOLOGADO` (`exit=0`) | **Confirmado:** manter 5 de 16 linhas no CSV devolve `NÃO CONCLUSIVO` (`exit=1`). Adulterar a coluna `databricks` do CSV para bater com um `power_bi` falso (`999 == 999`) também reprova (`REPROVADO`, `exit=1`). |
| R2 | Vazamento de PII por slicer renomeado (`Doc` → `cpf`), coluna calculada (`cod_doc`) e `cliente_id = 48291` | **Confirmado:** os três cenários (e também `MAX(lojas[CLIENTE_ID])` em maiúsculas) ficam bloqueados (`slicer_cpf=False`, `calc_col_cpf=False`, `cliente_id_48291=False`, `bloqueados={'p1_indicadores': ...}`). |
| R3 | `IFERROR(DIVIDE(1 / 0, 1), 99)` traduzia devolvendo `None` | **Confirmado:** levanta `dax.NaoTraduz` (*"IFERROR em volta de uma conta em que não dá para separar erro de vazio"*). |
| R4 | Cartão 300×120 com barra de título onde só o número KPI sumiu passava como `parecido` | **Confirmado:** `pela_imagem` devolve `olhar` em `página inteira` e `Cartao KPI` (*"uma faixa com conteúdo no original está vazia aqui"*). |
| R5 | Estúdio recusava `vazio` quando o Databricks tinha número (`560`) | **Confirmado:** `EP._lidos` aceita `"vazio"` contra `"560"`, e `RECORTES.csv` com `"vazio"` contra `100` registra `diferentes: 1` (`power_bi: None`). |
| #8 (Windows) | `python3` nas skills/guarda e `subprocess` sem `encoding="utf-8"` | **Confirmado no código:** as 5 skills orientam `python` no Windows, `guarda.py` usa `PY = "python" if os.name == "nt" else "python3"` e 13 arquivos passaram a usar `encoding="utf-8", errors="replace"` (falta apenas a execução real no Windows). |

---

## 2 · Único achado residual reproduzido em `0a2a7e0`

### R6. Referência DAX com maiúsculas/minúsculas diferentes não encontra a origem de coluna PII renomeada
- **Prioridade:** 1 (vazamento de borda — exige coluna renomeada + caixa diferente no DAX)
- **Situação:** reproduzido
- **Onde:** `powerbi_migracao/desenho.py:541-557` (`_na_fonte`)
- **O que acontece:** o modelo tem `Lojas[Doc]` com `fonte: "cpf"`, e a medida escreve `MAX(lojas[DOC])` (válido em DAX, que não diferencia caixa) → `_na_fonte` faz busca exata (`self.m["tabelas"].get(tabela, {})` e `t.get("colunas", {}).get(coluna)`), não encontra `Lojas[Doc]`, devolve `[]` e `migrar.consultar` deixa `123.456.789-00` vazar para `html/relatorio.html` (`bloqueados = {}`) × `_na_fonte` deve resolver tabela e coluna sem diferenciar maiúsculas/minúsculas (como `dax.py._certo` já faz).
- **Critério de correção:** `MAX(lojas[DOC])` sobre `Lojas[Doc]` (`fonte: "cpf"`) é bloqueado por `consultar` e o valor não aparece em `html/relatorio.html`.

---

## 3 · Verificações executadas em `0a2a7e0`

| Comando | Resultado | Código (`$?`) |
|---|---|---:|
| `python3 powerbi_migracao/testes_revisao.py` | `revisão: 47/47` | 0 |
| `python3 powerbi_migracao/homologar.py testar` | `35 de 35` | 0 |
| `python3 powerbi_migracao/recortes.py testar` | `24/24` | 0 |
| `python3 powerbi_migracao/mudar.py testar` | `108/108` · `27/27` regressão · `32/32` conversor | 0 |
| `python3 powerbi_migracao/converter.py testar` | `32/32` | 0 |
| `python3 paineis_html/apresentacao.py testar` | `50/50` | 0 |
| `python3 paineis_html/painel_html.py testar` | `79/79` | 0 |
| `python3 paineis_html/estudio_guia.py testar` | `24 de 24` | 0 |
| `python3 governanca/guarda.py testar` | `111/111` | 0 |
| `python3 docs/validar_docs.py` | `documentação ok` | 0 |
| `mutantes.py checar --portao revisao_*` (`conferencia`, `recortes`, `desenho`, `layout`, `dax`) | `13/13`, `3/3`, `10/10`, `5/5`, `5/5` (36/36 pegos) | 0 |

## 4 · Como repetir o achado residual R6 (na raiz do clone em `0a2a7e0`)

```bash
python3 - <<'EOF'
import copy, json, pathlib, sys, tempfile
sys.path[:0] = ["powerbi_migracao", "governanca"]
import migrar as M, testes as T

inv = T.lido(T.arquivo(T.layout(T.visuais_teste()), T.tmsl()))
inv["modelo"]["tabelas"]["Lojas"]["colunas"]["Doc"] = {
    "tipo": "string", "formato": None, "fonte": "cpf", "dax": None,
    "chave": False, "ordenar_por": None, "oculta": False, "descricao": ""}
inv["modelo"]["tabelas"]["Vendas"]["medidas"]["M_case"] = {
    "dax": "MAX(lojas[DOC])", "formato": None, "descricao": "", "oculta": False}
inv["relatorio"]["paginas"][0]["visuais"].append({
    "id": "v_case", "tipo": "card", "x": 10, "y": 500, "w": 200, "h": 100, "z": 9, "titulo": "M_case",
    "subtitulo": None, "oculto": False, "texto": [],
    "papeis": {"Values": [{"t": "med", "tabela": "Vendas", "nome": "M_case"}]},
    "filtros": [], "ordem": [], "rotulos": [], "apoio": [], "estilo": {}})
dec = {"medidas": {"Rk": {"dax": "[V]", "motivo": "t"}}, "visuais": {"Vendas/Topo": {"limite": 1, "motivo": "t"}}}
with tempfile.TemporaryDirectory() as tmp:
    pasta = pathlib.Path(tmp)
    M.gerar(copy.deepcopy(inv), pasta, dec)
    plano = json.loads((pasta / "plano.json").read_text(encoding="utf-8"))
    def ex(sql):
        for d in plano["datasets"].values():
            if d["sql_html"] == sql:
                row = {f"filtro_{i+1}": M.dax.TODOS for i in range(len(d["filtros"]))}
                for j, c in enumerate(d["colunas"]):
                    row[c] = "123.456.789-00" if c == "m_case" else ("SP" if j < d["chaves"] else "560")
                return "SUCCEEDED", "", [row]
        return "SUCCEEDED", "", [{"valor": "SP"}]
    dados = M.consultar(pasta, ex)
    h = (pasta / "html/relatorio.html").read_text(encoding="utf-8")
    print("R6:", {"blocked": list(dados["bloqueados"]), "leaked": "123.456.789-00" in h})
EOF
```

Resultado obtido (`$? = 0`): `R6: {'blocked': [], 'leaked': True}`.

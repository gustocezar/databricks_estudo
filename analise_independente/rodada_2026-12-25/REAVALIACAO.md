# Reavaliação de 25/12/2026 · conferência do commit `b105151`

- **Commit avaliado:** `b105151803d2595c1949e440a15146990d983409` (correções da triagem de [rodada_2026-12-25](README.md), antes em `4a2cb80`)
- **Revisor:** Antigravity (Gemini) · **Ambiente:** clone limpo separado, sem rede, sem Databricks e sem instalar pacotes. Os registros originais (`README.md`, `VERIFICACAO.md` e `TRIAGEM.md`) foram mantidos intactos.
- **Não verificado:** Databricks real, Windows/Power BI Desktop real, suítes que exigem socket `127.0.0.1` ou Chrome headless no sandbox (`migrar.py testar` na parte OAuth local, `estudio.py testar` e `conferir_layout.py` por foto real).

## Veredito da reavaliação

**As 8 contraprovas originais da rodada foram corrigidas e não se reproduzem mais em `b105151`.** A suíte nova (`testes_revisao.py`, 31/31) e os 5 novos portões de mutantes (`revisao_*`, 19/19 mutantes pegos) confirmam que o núcleo das correções está firme. **Porém, novas contraprovas mais duras sobre as correções ainda reproduziram 4 brechas de Prioridade 1** (linhas removidas do `CONFERENCIA.csv`, 3 caminhos de vazamento de PII para o HTML, `IFERROR(DIVIDE(1/0, 1), 99)` e cartão com título onde só o número sumiu) **e 1 regressão de uso (Prioridade 2)** na tela do estúdio, que recusa o novo termo `vazio` instruído pelo roteiro.

---

## 1 · Correções confirmadas (reexecução exata dos achados de `4a2cb80`)

| # | Achado original (`4a2cb80`) | Resultado em `b105151` |
|---|---|---|
| 1 | Modo arquivo (`CONFERENCIA.csv`) homologava com gráficos adulterados e agregação implícita | **Confirmado:** planilha passou de 5 para 16 linhas (cobrindo os 13 datasets); com os gráficos em `-999999` × Power BI `420`, `homologar` devolve `REPROVADO` (`exit=1`). |
| 2 | Linha duplicada, dois horários no mesmo dia e cartão com 2 linhas davam `igual: True` | **Confirmado:** `lado_a_lado` devolve `igual: False` nos três casos (`[False]`, `[False, False, False]`, `[False]`). |
| 3 | Regressão saía com código 0 (`parcial`) ao quebrar medida não pedida e mascarava perda de linha com outra medida | **Confirmado:** quebrar `Saldo em aberto` devolve `reprovada` (`exit=1`); perda de linha com medida alheia devolve `reprovada` (`exit=1`). |
| 4 | CPF via `SELECTEDVALUE` ia para `html/relatorio.html` e `recortes.json` ia no `.zip` | **Confirmado:** `p1_indicadores` bloqueado (`cpf_no_html=False`), `recortes.json` fora de `/api/powerbi/zip` (`False`). |
| 5 | `conferir_layout.py` aprovava visual `pendente` e visual 100% em branco | **Confirmado:** `Ranking` e `Topo` saem como `olhar` em `pelo_arquivo`; cartão 100% branco sai como `olhar` em `página inteira` e `Cartao KPI`. |
| 6 | `HASONEVALUE`/`SELECTEDVALUE` com `NULL` e `IFERROR(SUM(T[v]), 99)` com `BLANK()` davam resultado errado | **Confirmado:** no DuckDB devolve `(False, 'Multi', None)` (antes `(True, 'SP', 99.0)`). |
| 7 | `numero()` transformava `R$ 34,30 Mi` em `34.3` e estourava `ValueError` em `100-50`, `1,2,3`, `--10` | **Confirmado:** todos levantam `leitor.Erro` com orientação clara (`passe o mouse` para abreviados). |
| 8 | `MEU.PBIP` maiúsculo não resolvia a pasta pai e `publicar` usava `$(cat ...)` | **Confirmado:** `MEU.PBIP` resolve a pasta pai (`True`) e `publicar` usa `--json "@...publicar.json"`. Permanecem em aberto (como assumido em `TRIAGEM.md`): `python3` nas skills/guarda e `encoding="utf-8"` em `conexao.py`/`sql_util.py`. |

---

## 2 · Novos achados reproduzidos sobre `b105151`

### R1. Remover linhas do `CONFERENCIA.csv` (ou usar arquivo antigo) ainda devolve `HOMOLOGADO` (código 0)
- **Prioridade:** 1 (aprovação falsa)
- **Situação:** reproduzido
- **Onde:** `powerbi_migracao/migrar.py:520-550`
- **O que acontece:** no mesmo ensaio de 16 linhas esperadas por `linhas_da_planilha`, mantendo no `CONFERENCIA.csv` apenas as 5 linhas de cartão/total/`Parte` (removendo as 11 linhas dos gráficos adulterados e da agregação implícita) → `homologar` devolve **`HOMOLOGADO` (`exit=0`)**, porque `comparar()` só percorre as linhas presentes no CSV e nunca verifica se faltou alguma chave de `linha` × toda linha esperada em `linhas_da_planilha` ausente no CSV deve entrar em `fora` como `não conferido` (bloqueante).
- **Critério de correção:** apagar qualquer linha do `CONFERENCIA.csv` impede `HOMOLOGADO` (retorna `NÃO CONCLUSIVO`, código 1).

### R2. Três caminhos ainda vazam dado pessoal para `html/relatorio.html`
- **Prioridade:** 1 (vazamento)
- **Situação:** reproduzido
- **Onde:** `powerbi_migracao/migrar.py:70`, `287`, `343-345`; `powerbi_migracao/desenho.py:518-531`, `585-605`
- **O que acontece:** (a) filtro (slicer) em coluna renomeada no modelo (`Doc`, com `fonte: "cpf"`): `migrar.py:287` checa só `not pessoal(p)` (`"doc"`), não checa `fonte`, consulta os valores distintos de `cpf` e grava `987.654.321-00` em `dados["escolhas"]["doc"]` e no HTML; (b) coluna calculada `Lojas[cod_doc] = Lojas[cpf]` lida por medida `Detalhe = SELECTEDVALUE(Lojas[cod_doc])`: `dependencias()` não segue `dax` de coluna calculada, deixando `123.456.789-00` ir ao HTML; (c) `cliente_id` numérico abaixo de `DOCUMENTO` (`10_000_000`), ex. `MAX(Lojas[cliente_id]) = 48291`, passa em `_mostra_pessoa` (`48291 < 10_000_000`) e vai ao HTML × os três casos devem ser bloqueados em `consultar`.
- **Critério de correção:** os três cenários ficam bloqueados (ou fora de `escolhas`) e nenhum dos valores aparece em `html/relatorio.html`.

### R3. `dax.py` ainda traduz `IFERROR(DIVIDE(1 / 0, 1), 99)` com resultado errado (`None` × `99`)
- **Prioridade:** 1 (número errado)
- **Situação:** reproduzido
- **Onde:** `powerbi_migracao/dax.py:616-617`
- **O que acontece:** o ramo `elif e[0] == "fn" and (e[1] == "DIVIDE" or ...)` devolve `arg(0)` sem inspecionar se há `/` (`NULLIF`) dentro dos argumentos de `DIVIDE` → `IFERROR(DIVIDE(1 / 0, 1), 99)` traduz sem erro e devolve `None` no DuckDB × no DAX `1 / 0` gera erro/infinito capturado pelo `IFERROR` (ou o tradutor deve recusar com `NaoTraduz`, como faz para `IFERROR(SUM(T[n]) + SUM(T[n]) / 0, 99)`).
- **Critério de correção:** verificar `"NULLIF" not in arg(0).sql` (ou ausência de `/` na subárvore) antes de liberar `IFERROR(DIVIDE(...))`, recusando com `NaoTraduz` quando houver divisão interna.

### R4. `conferir_layout.py`: cartão com título/borda onde só o número KPI sumiu ainda passa como `parecido`
- **Prioridade:** 1 (aprovação falsa)
- **Situação:** reproduzido
- **Onde:** `powerbi_migracao/conferir_layout.py:29`, `172-174`
- **O que acontece:** um cartão 300×120 realista com barra de título (4% de tinta) + número KPI (6% de tinta) comparado contra o mesmo cartão **sem o número KPI** (só a barra de título, 4% de tinta) tem `min/max = 0,40 > VAZIO (0,05)` e `soma/pesa = 0,06 < TINTA_LIMITE (0,16)` → `pela_imagem` devolve `parecido` para `página inteira` e `Cartao KPI` × sumir o conteúdo de um bloco/região (ex.: metade inferior do cartão vazia onde o original tinha texto) deve sinalizar `olhar`.
- **Critério de correção:** aplicar a detecção de desaparecimento também por sub-região (ou verificar queda relevante de tinta concentrada em blocos com conteúdo no original), reprovando o cartão sem número sem quebrar o controle de deslocamento de 4 px.

### R5. Regressão de uso na tela do estúdio: digitar `vazio` (instruído no roteiro) é recusado quando o Databricks tem número
- **Prioridade:** 2 (trava o uso)
- **Situação:** reproduzido
- **Onde:** `paineis_html/estudio_powerbi.py:391-401`
- **O que acontece:** `ROTEIRO_TRABALHO.md` e `migrar.py:528` instruem a pessoa a escrever `vazio` quando o Power BI não mostra número. Mas em `_lidos()`, se `r["databricks"]` é um número (ex.: `"560"`), `texto` vira `False` e `"vazio"` falha em `NUMERO.fullmatch(v)` → a tela recusa com `"Não entendi o valor de Card · V. Escreva como aparece no Power BI..."` × `_lidos()` deve aceitar `v.casefold() in M.VAZIOS` (`vazio`, `em branco`) para que a pessoa consiga registrar a divergência pela tela.
- **Critério de correção:** `EP._lidos([{"pagina": "P1", "visual": "Card", "valor": "V", "databricks": "560"}], ["vazio"])` aceita e grava `"vazio"`, levando `homologar` a reprovar o visual (`560 × None`).

---

## 3 · Comandos de verificação executados em `b105151`

| Comando | Resultado | Código (`$?`) |
|---|---|---:|
| `python3 powerbi_migracao/mudar.py testar` | `108/108` mudar · `27/27` regressão · `32/32` conversor | 0 |
| `python3 powerbi_migracao/converter.py testar` | `32/32` | 0 |
| `python3 powerbi_migracao/homologar.py testar` | `35/35` | 0 |
| `python3 powerbi_migracao/recortes.py testar` | `24/24` | 0 |
| `python3 powerbi_migracao/testes_revisao.py` | `31/31` | 0 |
| `python3 paineis_html/apresentacao.py testar` | `50/50` | 0 |
| `python3 paineis_html/painel_html.py testar` | `79/79` | 0 |
| `python3 paineis_html/estudio_guia.py testar` | `24/24` | 0 |
| `python3 docs/validar_docs.py` | `documentação ok` | 0 |
| `mutantes.py checar --portao revisao_*` (`conferencia`, `recortes`, `desenho`, `layout`, `dax`) | `9/9`, `2/2`, `3/3`, `2/2`, `3/3` (19/19 pegos) | 0 |

## 4 · Como repetir os novos achados (R1 a R5, na raiz do clone em `b105151`)

```bash
python3 - <<'EOF'
import copy, csv, json, pathlib, struct, sys, tempfile, zlib, duckdb
sys.path[:0] = ["powerbi_migracao", "paineis_html", "governanca"]
import migrar as M, homologar as H, conferir_layout as CL, dax as X, testes as T, estudio_powerbi as EP

inv = T.lido(T.arquivo(T.layout(T.visuais_teste()), T.tmsl()))
dec = {"medidas": {"Rk": {"dax": "[V]", "motivo": "t"}}, "visuais": {"Vendas/Topo": {"limite": 1, "motivo": "t"}}}
inv["relatorio"]["paginas"][0]["visuais"].append({
    "id": "v_impl", "tipo": "clusteredColumnChart", "x": 10, "y": 500, "w": 400, "h": 200, "z": 10,
    "titulo": "Soma implicita por UF", "subtitulo": None, "oculto": False, "texto": [],
    "papeis": {"Category": [{"t": "col", "tabela": "Lojas", "nome": "uf"}],
               "Y": [{"t": "agg", "tabela": "Vendas", "nome": "valor", "func": "SUM"}]},
    "filtros": [], "ordem": [], "rotulos": [], "apoio": [], "estilo": {},
})

# R1: apagar linhas de gráficos/agregação implícita no CONFERENCIA.csv
with tempfile.TemporaryDirectory() as tmp:
    pasta = pathlib.Path(tmp)
    M.gerar(copy.deepcopy(inv), pasta, dec)
    (pasta / "inventario.json").write_text(json.dumps(inv, default=str), encoding="utf-8")
    plano = json.loads((pasta / "plano.json").read_text(encoding="utf-8"))
    ds = {n: {"filtros": d["filtros"], "colunas": d["colunas"],
              "linhas": [[X.TODOS]*len(d["filtros"]) + (["SP"]*d["chaves"] + [-999999.0]*(len(d["colunas"])-d["chaves"]) if d["chaves"] else [560.0]*len(d["colunas"]))]}
          for n, d in plano["datasets"].items()}
    dados = {"gerado_em": "25/12/2026 10:00", "datasets": ds, "escolhas": {}, "bloqueados": {}}
    (pasta / "dados.json").write_text(json.dumps(dados), encoding="utf-8")
    M.modelo_csv(pasta, plano, dados)
    with (pasta / "CONFERENCIA.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    kept = [r for r in rows if r["databricks"] == "560" or r["valor"].startswith("Parte")]
    for r in kept: r["power_bi"] = r["databricks"]
    with (pasta / "CONFERENCIA.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, list(kept[0]), delimiter=";"); w.writeheader(); w.writerows(kept)
    p, _ = M.homologar_pasta(pasta, perguntar=None, catalogo=lambda o: {"comentario": "", "colunas": {}})
    print(f"R1 (5/{len(rows)} linhas no CSV): parecer={p}, exit={H.codigo(p)}")

# R2: PII via slicer renomeado, coluna calculada e cliente_id < 10M
base = T.lido(T.arquivo(T.layout(T.visuais_teste()), T.tmsl()))
base["modelo"]["tabelas"]["Lojas"]["colunas"]["cpf"] = {"tipo": "string", "formato": None, "fonte": "cpf", "dax": None, "chave": False, "ordenar_por": None, "oculta": False, "descricao": ""}
base["modelo"]["tabelas"]["Lojas"]["colunas"]["cliente_id"] = {"tipo": "int64", "formato": None, "fonte": "cliente_id", "dax": None, "chave": False, "ordenar_por": None, "oculta": False, "descricao": ""}
base["modelo"]["tabelas"]["Lojas"]["colunas"]["cod_doc"] = {"tipo": "string", "formato": None, "fonte": None, "dax": "Lojas[cpf]", "chave": False, "ordenar_por": None, "oculta": False, "descricao": ""}
base["modelo"]["tabelas"]["Lojas"]["colunas"]["Doc"] = {"tipo": "string", "formato": None, "fonte": "cpf", "dax": None, "chave": False, "ordenar_por": None, "oculta": False, "descricao": ""}
base["modelo"]["tabelas"]["Vendas"]["medidas"]["Detalhe"] = {"dax": "SELECTEDVALUE(Lojas[cod_doc])", "formato": None, "descricao": "", "oculta": False}
base["modelo"]["tabelas"]["Vendas"]["medidas"]["IdCli"] = {"dax": "MAX(Lojas[cliente_id])", "formato": None, "descricao": "", "oculta": False}
base["relatorio"]["paginas"][0]["visuais"] += [
    {"id": "v_c", "tipo": "card", "x": 10, "y": 500, "w": 200, "h": 100, "z": 9, "titulo": "Detalhe", "subtitulo": None, "oculto": False, "texto": [],
     "papeis": {"Values": [{"t": "med", "tabela": "Vendas", "nome": "Detalhe"}]}, "filtros": [], "ordem": [], "rotulos": [], "apoio": [], "estilo": {}},
    {"id": "v_i", "tipo": "card", "x": 220, "y": 500, "w": 200, "h": 100, "z": 10, "titulo": "IdCli", "subtitulo": None, "oculto": False, "texto": [],
     "papeis": {"Values": [{"t": "med", "tabela": "Vendas", "nome": "IdCli"}]}, "filtros": [], "ordem": [], "rotulos": [], "apoio": [], "estilo": {}},
    {"id": "v_s", "tipo": "slicer", "x": 10, "y": 620, "w": 200, "h": 80, "z": 11, "titulo": "Doc", "subtitulo": None, "oculto": False, "texto": [],
     "papeis": {"Values": [{"t": "col", "tabela": "Lojas", "nome": "Doc"}]}, "filtros": [], "ordem": [], "rotulos": [], "apoio": [], "estilo": {}, "selecao": None},
]
with tempfile.TemporaryDirectory() as tmp:
    pasta = pathlib.Path(tmp)
    M.gerar(copy.deepcopy(base), pasta, dec)
    plano = json.loads((pasta / "plano.json").read_text(encoding="utf-8"))
    def exec_r2(sql):
        if "SELECT 'Todos' AS valor" in sql and "cpf" in sql:
            return "SUCCEEDED", "", [{"valor": "Todos"}, {"valor": "987.654.321-00"}]
        for d in plano["datasets"].values():
            if d["sql_html"] == sql:
                row = {f"filtro_{i+1}": M.dax.TODOS for i in range(len(d["filtros"]))}
                for j, c in enumerate(d["colunas"]):
                    row[c] = "123.456.789-00" if c == "detalhe" else "48291" if c == "idcli" else ("SP" if j < d["chaves"] else "560")
                return "SUCCEEDED", "", [row]
        return "SUCCEEDED", "", [{"valor": "SP"}]
    dados = M.consultar(pasta, exec_r2)
    h = (pasta / "html/relatorio.html").read_text(encoding="utf-8")
    print("R2 vazamentos no HTML:", {"slicer_cpf": "987.654.321-00" in h, "calc_col_cpf": "123.456.789-00" in h, "cliente_id_48291": "48291" in h, "bloqueados": dados["bloqueados"]})

# R3: IFERROR(DIVIDE(1/0, 1), 99)
m = {"tabelas": {"T": {"colunas": {"n": {"tipo": "double", "fonte": "n", "dax": None, "chave": False, "ordenar_por": None, "oculta": False, "descricao": ""}},
     "medidas": {"M": {"dax": "IFERROR(DIVIDE(1 / 0, 1), 99)", "formato": None, "descricao": "", "oculta": False}},
     "origem": {"objeto": "t", "conector": "Databricks", "filtros": [], "renomes": {}, "pendencias": []}, "data": False, "hierarquias": {}, "particao": None, "particoes": 0, "oculta": False, "descricao": ""}},
     "relacoes": [], "expressoes": {}, "papeis": [], "cultura": "pt-BR", "ajustes": {}}
con = duckdb.connect(); con.execute("CREATE TABLE t (n DOUBLE); INSERT INTO t VALUES (1);")
print("R3 IFERROR(DIVIDE(1/0, 1), 99):", con.execute(X.traduzir_visual(m, [], [{"t": "med", "tabela": "T", "nome": "M"}])["sql"]).fetchall())

# R4: cartão com título onde o número KPI sumiu
def png(w, h, fn):
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        for x in range(w): raw.extend(fn(x, y))
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(bytes(raw))) + ch(b"IEND", b"")
a = png(300, 120, lambda x, y: (34, 34, 34) if ((10 <= x <= 150 and 10 <= y <= 20) or (40 <= x <= 200 and 55 <= y <= 75)) else (255, 255, 255))
b = png(300, 120, lambda x, y: (34, 34, 34) if (10 <= x <= 150 and 10 <= y <= 20) else (255, 255, 255))
pg = [{"titulo": "P1", "largura": 300, "altura": 120, "visuais": [{"titulo": "Cartao KPI", "tipo": "kpi", "x": 0, "y": 0, "w": 300, "h": 120}]}]
print("R4 cartao sem numero:", [(x["visual"], x["situacao"]) for x in CL.pela_imagem(pg, {"P1": a}, {"P1": b})])

# R5: estúdio recusa 'vazio' quando Databricks tem número
try:
    EP._lidos([{"pagina": "P1", "visual": "Card", "valor": "V", "databricks": "560"}], ["vazio"])
    print("R5 estudo vazio: ACEITO")
except Exception as e:
    print("R5 estudo vazio: RECUSADO ->", e)
EOF
```

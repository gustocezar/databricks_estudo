# Verificação · rodada de 25/12/2026

- **Commit:** `4a2cb806a81e82ff826c77fa6950b25e1078407a`
- **Ambiente:** clone limpo separado, sem rede, sem Databricks e sem instalar pacotes.

## 1 · Comandos de base executados

| Comando | Saída resumida | Código (`$?`) |
|---|---|---:|
| `python3 powerbi_migracao/migrar.py testar` | Falhou no teste de login OAuth local (`PermissionError: [Errno 1] Operation not permitted` ao conectar em `127.0.0.1` no sandbox) | 1 |
| `python3 powerbi_migracao/mudar.py testar` | `108/108 testes passaram`, `27/27 testes da regressão passaram`, `32/32 testes do conversor passaram` | 0 |
| `python3 powerbi_migracao/converter.py testar` | `32/32 testes do conversor passaram` | 0 |
| `python3 paineis_html/estudio.py testar` | Falhou ao abrir conexão loopback em `127.0.0.1` (`Operation not permitted` no sandbox) | 1 |
| `python3 paineis_html/apresentacao.py testar` | `50/50 testes passaram` | 0 |
| `python3 governanca/mutantes.py checar --portao recortes` | `8 de 8 mutantes pegos` | 0 |
| `python3 docs/validar_docs.py` | `documentação ok` | 0 |

### Suítes sem rede adicionais executadas diretamente

| Comando | Saída resumida | Código (`$?`) |
|---|---|---:|
| `python3 powerbi_migracao/homologar.py testar` | `35 de 35 testes da homologação passaram` | 0 |
| `python3 powerbi_migracao/recortes.py testar` | `recortes: 24/24` | 0 |
| `python3 powerbi_migracao/conferir_layout.py` | `conferir_layout.Erro: o navegador não fotografou a página Vendas` (Chrome headless bloqueado no sandbox) | 1 |
| `python3 paineis_html/painel_html.py testar` | `79/79 testes passaram` | 0 |
| `python3 paineis_html/estudio_guia.py testar` | `23 de 23 testes da tela guiada passaram` | 0 |
| `python3 bootstrap.py testar` | `22/22` | 0 |
| `python3 governanca/guarda.py testar` | `111/111` | 0 |
| Varredura `git grep` (segredos, e-mails, caminhos locais; excl. `referencias/` e `ci.yml`) | `0` ocorrências | 0 |

---

## 2 · Reprodução dos achados (colar na raiz do clone)

Todos os blocos abaixo rodam sem rede, escrevem apenas em pasta temporária (`tempfile`) e não alteram arquivos do repositório.

### Achado 1 · Modo arquivo (`CONFERENCIA.csv`) devolve `HOMOLOGADO` (código 0) com gráficos adulterados e agregação implícita

```bash
python3 - <<'EOF'
import copy, csv, json, pathlib, sys, tempfile
sys.path[:0] = ["powerbi_migracao", "governanca"]
import migrar as M, homologar as H, dax as X, testes as T

inv = T.lido(T.arquivo(T.layout(T.visuais_teste()), T.tmsl()))
dec = {"medidas": {"Rk": {"dax": "[V]", "motivo": "t"}}, "visuais": {"Vendas/Topo": {"limite": 1, "motivo": "t"}}}
inv["relatorio"]["paginas"][0]["visuais"].append({
    "id": "v_impl", "tipo": "clusteredColumnChart", "x": 10, "y": 500, "w": 400, "h": 200, "z": 10,
    "titulo": "Soma implicita por UF", "subtitulo": None, "oculto": False, "texto": [],
    "papeis": {"Category": [{"t": "col", "tabela": "Lojas", "nome": "uf"}],
               "Y": [{"t": "agg", "tabela": "Vendas", "nome": "valor", "func": "SUM"}]},
    "filtros": [], "ordem": [], "rotulos": [], "apoio": [], "estilo": {},
})
with tempfile.TemporaryDirectory() as tmp:
    pasta = pathlib.Path(tmp)
    M.gerar(copy.deepcopy(inv), pasta, dec)
    (pasta / "inventario.json").write_text(json.dumps(inv, default=str), encoding="utf-8")
    plano = json.loads((pasta / "plano.json").read_text(encoding="utf-8"))
    ds = {}
    for n, d in plano["datasets"].items():
        if d["chaves"] == 0:
            ds[n] = {"filtros": d["filtros"], "colunas": d["colunas"],
                     "linhas": [[X.TODOS]*len(d["filtros"]) + [560.0 for _ in d["colunas"]]]}
        else:
            ds[n] = {"filtros": d["filtros"], "colunas": d["colunas"],
                     "linhas": [[X.TODOS]*len(d["filtros"]) + ["SP"]*d["chaves"] + [-999999.0]*(len(d["colunas"])-d["chaves"])]}
    dados = {"gerado_em": "25/12/2026 10:00", "datasets": ds, "escolhas": {}, "bloqueados": {}}
    (pasta / "dados.json").write_text(json.dumps(dados), encoding="utf-8")
    M.modelo_csv(pasta, plano, dados)
    with (pasta / "CONFERENCIA.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    for r in rows:
        r["power_bi"] = r["databricks"]
    with (pasta / "CONFERENCIA.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), delimiter=";")
        w.writeheader(); w.writerows(rows)
    p, itens = M.homologar_pasta(pasta, perguntar=None, catalogo=lambda o: {"comentario": "", "colunas": {}})
    print(f"datasets={len(plano['datasets'])}, linhas_csv={len(rows)}, parecer={p}, exit={H.codigo(p)}")
EOF
```

Resultado obtido (código de saída do script: `0`):
```text
datasets=13, linhas_csv=5, parecer=HOMOLOGADO, exit=0
```

### Achado 2 · Linha duplicada e horários no mesmo dia aprovados em `lado_a_lado` e `RECORTES.csv`

```bash
python3 - <<'EOF'
import sys
sys.path[:0] = ["powerbi_migracao", "governanca"]
import migrar as M

print("chave duplicada:", M.lado_a_lado("ds1", {"chaves": 1, "colunas": ["uf", "v"], "rotulos": ["uf", "V"]},
      [["SP", 999999.0], ["SP", 420.0]], [{"Lojas[uf]": "SP", "[v0]": 420.0}]))
print("mesmo dia:", M.lado_a_lado("ds2", {"chaves": 1, "colunas": ["dt", "v"], "rotulos": ["dt", "V"]},
      [["2026-01-01T08:00:00", 100.0], ["2026-01-01T18:00:00", 420.0]], [{"Cal[dt]": "2026-01-01T00:00:00", "[v0]": 420.0}]))
print("cartao 2 linhas:", M.lado_a_lado("ds3", {"chaves": 0, "colunas": ["v"], "rotulos": ["V"]},
      [[999999.0], [560.0]], [{"[v0]": 560.0}]))
EOF
```

Resultado obtido (`$? = 0`): todos os três devolvem `'igual': True`.

### Achado 3 · Regressão sai com código 0 (`parcial`) ao quebrar visuais funcionais e mascara perda de linhas

```bash
python3 - <<'EOF'
import copy, pathlib, re, sys
sys.path[:0] = ["powerbi_migracao", "governanca"]
import mudar as MU, regressao as RG

antes = MU.carregar(pathlib.Path("paineis_financeiros/powerbi/projeto"))
depois = copy.deepcopy(antes)
med_file = next(k for k in depois if k.endswith(".tmdl") and "/tables/" in k and b"\tmeasure " in depois[k])
tab_name = re.search(r"^table ('[^']+'|\w+)", depois[med_file].decode("utf-8-sig"), re.M).group(1).strip("'")
ms = [m.strip("'") for m in re.findall(r"^\tmeasure ('[^']+'|\w+)\s*=", depois[med_file].decode("utf-8-sig"), re.M)]
T_obj = MU.Tabela(depois[med_file], tab_name)
T_obj.alterar(ms[1], {"formula": f"RANKX(ALL('{tab_name}'), [{ms[0]}])"})
depois[med_file] = T_obj.bytes()
r = RG.comparar_pastas(antes, depois, pedido={"motivo": "t", "mudancas": [{"acao": "alterar", "tabela": tab_name, "nome": ms[0], "formula": "1"}]}, linhas=500)
print(f"medida_quebrada={ms[1]!r}, parecer={r['parecer']}, exit={RG.codigo(r)}, fora={[len(x['fora']) for x in r['relatorios']]}")

a = {("p1", "v1", "dataset"): {"titulo": "P1 › G", "filtros": [], "chaves": [("Lojas", "uf")],
     "medidas": {("M1", 1): ("m1", True), ("M2", 1): ("m2", True)},
     "linhas": [(("SP",), {("M1", 1): 10.0, ("M2", 1): 100.0}), (("RJ",), {("M1", 1): 20.0, ("M2", 1): 200.0})]}}
b = {("p1", "v1", "dataset"): {"titulo": "P1 › G", "filtros": [], "chaves": [("Lojas", "uf")],
     "medidas": {("M1", 1): ("m1", True), ("M2", 1): ("m2", True)},
     "linhas": [(("SP",), {("M1", 1): 15.0, ("M2", 1): 100.0})]}}
difs, n = RG.comparar(a, b, {"M1": RG.PEDIDA}, set())
p = RG.parecer([{"erro": None, "difs": difs, "fora": [], "visuais": n["visuais"], "vazios": [], "modelo": []}])
print(f"perda_de_linha: parecer={p}, exit={RG.codigo({'parecer': p})}, grupos={[d['grupo'] for d in difs]}")
EOF
```

Resultado obtido (`$? = 0`):
```text
medida_quebrada='Saldo em aberto', parecer=parcial, exit=0, fora=[13, 8]
perda_de_linha: parecer=ok, exit=0, grupos=['consequência', 'pedida']
```

### Achado 4 · Vazamento de CPF para `html/relatorio.html` e inclusão de `recortes.json` no `.zip`

```bash
python3 - <<'EOF'
import copy, io, json, pathlib, sys, tempfile, zipfile
sys.path[:0] = ["powerbi_migracao", "paineis_html", "governanca"]
import migrar as M, testes as T, estudio_powerbi as EP

inv = T.lido(T.arquivo(T.layout(T.visuais_teste()), T.tmsl()))
inv["modelo"]["tabelas"]["Lojas"]["colunas"]["cpf"] = {
    "tipo": "string", "formato": None, "fonte": "cpf", "dax": None,
    "chave": False, "ordenar_por": None, "oculta": False, "descricao": ""}
inv["modelo"]["tabelas"]["Vendas"]["medidas"]["Detalhe"] = {
    "dax": "SELECTEDVALUE(Lojas[cpf])", "formato": None, "descricao": "", "oculta": False}
inv["relatorio"]["paginas"][0]["visuais"].append({
    "id": "v_pii", "tipo": "card", "x": 10, "y": 500, "w": 200, "h": 100, "z": 9,
    "titulo": "Detalhe", "subtitulo": None, "oculto": False, "texto": [],
    "papeis": {"Values": [{"t": "med", "tabela": "Vendas", "nome": "Detalhe"}]},
    "filtros": [], "ordem": [], "rotulos": [], "apoio": [], "estilo": {}})
dec = {"medidas": {"Rk": {"dax": "[V]", "motivo": "t"}}, "visuais": {"Vendas/Topo": {"limite": 1, "motivo": "t"}}}
with tempfile.TemporaryDirectory() as tmp:
    pasta = pathlib.Path(tmp) / "rel_pii"
    M.gerar(copy.deepcopy(inv), pasta, dec)
    plano = json.loads((pasta / "plano.json").read_text(encoding="utf-8"))
    def exec_pii(sql):
        for d in plano["datasets"].values():
            if d["sql_html"] == sql:
                row = {f"filtro_{i+1}": M.dax.TODOS for i in range(len(d["filtros"]))}
                for j, c in enumerate(d["colunas"]):
                    row[c] = "123.456.789-00" if c == "detalhe" else ("SP" if j < d["chaves"] else "560")
                return "SUCCEEDED", "", [row]
        return "SUCCEEDED", "", [{"valor": "SP"}]
    dados = M.consultar(pasta, exec_pii)
    print("medida_bloqueados:", dados["bloqueados"], "cpf_no_html:", "123.456.789-00" in (pasta / "html/relatorio.html").read_text(encoding="utf-8"))
    (pasta / "recortes.json").write_text('{"recortes":[]}\n', encoding="utf-8")
    old = M.SAIDA; M.SAIDA = pasta.parent
    try:
        z = zipfile.ZipFile(io.BytesIO(EP.responder("/api/powerbi/zip", {"nome": pasta.name}, object()))).namelist()
        print("recortes_no_zip:", "recortes.json" in z)
    finally:
        M.SAIDA = old
EOF
```

Resultado obtido (`$? = 0`):
```text
medida_bloqueados: {} cpf_no_html: True
recortes_no_zip: True
```

### Achado 5 · `conferir_layout.py` aprova visual `pendente` e visual completamente em branco

```bash
python3 - <<'EOF'
import copy, json, pathlib, struct, sys, tempfile, zlib
sys.path[:0] = ["powerbi_migracao", "governanca"]
import migrar as M, conferir_layout as CL, testes as T

inv = T.lido(T.arquivo(T.layout(T.visuais_teste()), T.tmsl()))
with tempfile.TemporaryDirectory() as tmp:
    pasta = pathlib.Path(tmp)
    M.gerar(copy.deepcopy(inv), pasta, {})
    plano = json.loads((pasta / "plano.json").read_text(encoding="utf-8"))
    pends = {v["titulo"] for p in plano["paginas"] for v in p["visuais"] if v.get("pendente")}
    print("pelo_arquivo pendentes:", [x for x in CL.pelo_arquivo(inv, plano) if x["visual"] in pends])

def png(w, h, fn):
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        for x in range(w): raw.extend(fn(x, y))
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(bytes(raw))) + ch(b"IEND", b"")

orig = png(300, 120, lambda x, y: (34, 34, 34) if 40 <= x <= 200 and 45 <= y <= 65 else (255, 255, 255))
vazio = png(300, 120, lambda x, y: (255, 255, 255))
pg = [{"titulo": "P1", "largura": 300, "altura": 120, "visuais": [{"titulo": "Cartao KPI", "tipo": "kpi", "x": 0, "y": 0, "w": 300, "h": 120}]}]
print("pela_imagem visual branco:", CL.pela_imagem(pg, {"P1": orig}, {"P1": vazio}))
EOF
```

Resultado obtido (`$? = 0`):
```text
pelo_arquivo pendentes: [{'pagina': 'Vendas', 'visual': 'Ranking', 'situacao': 'parecido', 'nota': ''}, {'pagina': 'Vendas', 'visual': 'Topo', 'situacao': 'parecido', 'nota': ''}]
pela_imagem visual branco: [{'pagina': 'P1', 'visual': 'página inteira', 'situacao': 'parecido', 'nota': ''}, {'pagina': 'P1', 'visual': 'Cartao KPI', 'situacao': 'parecido', 'nota': ''}]
```

### Achado 6 · `dax.py` em `HASONEVALUE`/`SELECTEDVALUE` com `NULL` e `IFERROR` com `BLANK()`

```bash
python3 - <<'EOF'
import sys, duckdb
sys.path[:0] = ["powerbi_migracao", "governanca"]
import dax as X

m = {"tabelas": {"T": {
    "colunas": {"uf": {"tipo": "string", "fonte": "uf", "dax": None, "chave": False, "ordenar_por": None, "oculta": False, "descricao": ""},
                "v": {"tipo": "double", "fonte": "v", "dax": None, "chave": False, "ordenar_por": None, "oculta": False, "descricao": ""}},
    "medidas": {"M_HOV": {"dax": "HASONEVALUE(T[uf])", "formato": None, "descricao": "", "oculta": False},
                "M_SV": {"dax": 'SELECTEDVALUE(T[uf], "Multi")', "formato": None, "descricao": "", "oculta": False},
                "M_IFE": {"dax": "IFERROR(SUM(T[v]), 99)", "formato": None, "descricao": "", "oculta": False}},
    "origem": {"objeto": "tab_t", "conector": "Databricks", "filtros": [], "renomes": {}, "pendencias": []},
    "data": False, "hierarquias": {}, "particao": None, "particoes": 0, "oculta": False, "descricao": ""}},
    "relacoes": [], "expressoes": {}, "papeis": [], "cultura": "pt-BR", "ajustes": {}}
con = duckdb.connect()
con.execute("CREATE TABLE tab_t (uf VARCHAR, v DOUBLE); INSERT INTO tab_t VALUES ('SP', NULL), (NULL, NULL);")
r = X.traduzir_visual(m, [], [{"t": "med", "tabela": "T", "nome": k} for k in ("M_HOV", "M_SV", "M_IFE")])
print("DuckDB:", con.execute(r["sql"]).fetchall())
EOF
```

Resultado obtido (`$? = 0`): `DuckDB: [(True, 'SP', 99.0)]` (DAX esperado: `False`, `'Multi'`, `None`).

### Achados 7 e 8 · `migrar.numero()` com unidade/malformação e `.PBIP` maiúsculo em `estudio_guia.py`

```bash
python3 - <<'EOF'
import pathlib, sys, tempfile
sys.path[:0] = ["powerbi_migracao", "paineis_html", "governanca"]
import migrar as M, estudio_guia as EG

v, c = M.numero("R$ 34,30 Mi")
print("Mi:", (v, c), "bate_com_34.3:", M._bate(34.3, v, 0.5000001 * 10 ** -c))
for bad in ("100-50", "1,2,3", "--10"):
    try:
        M.numero(bad)
    except ValueError as e:
        print("ValueError:", bad, "->", e)
with tempfile.TemporaryDirectory() as tmp:
    p = pathlib.Path(tmp) / "MEU.PBIP"; p.write_text("{}", encoding="utf-8")
    print("PBIP maiusculo devolveu:", EG._projeto({"projeto": str(p)}).name)
EOF
```

Resultado obtido (`$? = 0`):
```text
Mi: (34.3, 2) bate_com_34.3: True
ValueError: 100-50 -> could not convert string to float: '100-50'
ValueError: 1,2,3 -> could not convert string to float: '1.2.3'
ValueError: --10 -> could not convert string to float: '--10'
PBIP maiusculo devolveu: MEU.PBIP
```

# Verificação · rodada 2026-12-26

- **Commit:** `3b57c19f127d29274970d70daa8135e64f2f8d54` (`v1.18.0`)
- **Ambiente:** clone limpo, sem rede, sem Databricks, sem socket local (`127.0.0.1`) e sem Chrome headless (restrições do ambiente de revisão).

## 1 · Comandos rodados no commit `3b57c19`

| Comando | Resultado real | Código de saída |
|---|---|---:|
| `git rev-parse HEAD` | `3b57c19f127d29274970d70daa8135e64f2f8d54` | `0` |
| `python3 powerbi_migracao/testes_revisao.py` | `48/48` testes passaram | `0` |
| `python3 governanca/workflows.py checar` | `2 workflow(s), 11 bundles e 1006 arquivos conferidos: 0 achado(s)` | `0` |
| `python3 governanca/mutantes.py testar` | `0 falha(s)` | `0` |
| `python3 governanca/mutantes.py checar --portao revisao_desenho` | `12 de 12 mutantes pegos` | `0` |
| `python3 docs/validar_docs.py` | `documentação ok` | `0` |
| `python3 powerbi_migracao/mudar.py testar` | `108/108` + `31/31` regressão + `32/32` conversor | `0` |
| `python3 powerbi_migracao/converter.py testar` | `32/32 testes do conversor passaram` | `0` |
| `python3 powerbi_migracao/homologar.py testar` | passou sem erro | `0` |
| `python3 powerbi_migracao/recortes.py testar` | passou sem erro | `0` |
| `python3 powerbi_migracao/pacote.py testar` | `20/20` | `0` |
| `python3 paineis_html/painel_html.py testar` | `79/79 testes passaram` | `0` |
| `python3 paineis_html/apresentacao.py testar` | `50/50 testes passaram` | `0` |
| `python3 paineis_html/estudio_guia.py testar` | `24 de 24 testes da tela guiada passaram` | `0` |
| `python3 governanca/guarda.py testar` | `111/111` | `0` |
| `python3 bootstrap.py testar` | `22/22` | `0` |
| `python3 powerbi_migracao/migrar.py testar` | **bloqueado pelo sandbox** (`PermissionError: [Errno 1] Operation not permitted` ao abrir socket em `127.0.0.1` no teste de callback OAuth local) | `1` (ambiente) |
| `python3 paineis_html/estudio.py testar` | **bloqueado pelo sandbox** (servidor HTTP local em `127.0.0.1`) | `1` (ambiente) |
| `python3 powerbi_migracao/conferir_layout.py testar` | **bloqueado pelo sandbox** (Chrome headless não abre no sandbox) | `1` (ambiente) |

---

## 2 · Reteste do achado residual R6 (confirmado corrigido)

Comando executado na raiz do clone:

```bash
python3 - <<'PY'
import copy, json, pathlib, sys, tempfile
sys.path.insert(0, "powerbi_migracao")
import dax as X, migrar as M, testes as T

inv = copy.deepcopy(T.lido(T.arquivo(T.layout(T.visuais_teste()), T.tmsl())))
inv["modelo"]["tabelas"]["Lojas"]["colunas"]["Doc"] = {
    **inv["modelo"]["tabelas"]["Lojas"]["colunas"]["uf"], "tipo": "string", "fonte": "cpf", "dax": None
}
inv["modelo"]["tabelas"]["Vendas"]["medidas"]["Valor"] = {
    "dax": "MAX(lojas[DOC])", "formato": None, "descricao": "", "oculta": False
}
inv["relatorio"]["paginas"][0]["visuais"] = [{
    "id": "v1", "tipo": "card", "x": 0, "y": 0, "w": 200, "h": 100, "z": 1,
    "titulo": "Doc", "subtitulo": None, "oculto": False, "texto": [],
    "papeis": {"Values": [{"t": "med", "tabela": "Vendas", "nome": "Valor"}]},
    "filtros": [], "ordem": [], "rotulos": [], "apoio": [], "estilo": {},
}]

with tempfile.TemporaryDirectory() as d:
    p = pathlib.Path(d)
    M.gerar(inv, p, {})
    cs = next(iter(json.loads((p / "plano.json").read_text(encoding="utf-8"))["datasets"].values()))
    r = M.consultar(p, lambda s: ("SUCCEEDED", "", [{
        **{f"filtro_{k + 1}": X.TODOS for k in range(len(cs["filtros"]))},
        **{c: "123.456.789-00" for c in cs["colunas"]},
    }]))
    html = (p / "html/relatorio.html").read_text(encoding="utf-8")
    print({"blocked": sorted(r["bloqueados"]), "leaked": "123.456.789-00" in html})
PY
```

Resultado obtido (`RC=0`):

```text
{'blocked': ['p1_indicadores'], 'leaked': False}
```

---

## 3 · Contraprova A1 — Sobrescrita silenciosa de relatórios no `lote.py`

Comando executado na raiz do clone:

```bash
python3 - <<'PY'
import json, pathlib, sys, tempfile, zipfile
sys.path.insert(0, "powerbi_migracao")
import lote as L, migrar as M

def faz_pbit(destino: pathlib.Path, medida: str):
    schema = {
        "model": {
            "tables": [{
                "name": "Fato",
                "columns": [{"name": "Valor", "dataType": "double"}],
                "measures": [{"name": medida, "expression": "SUM(Fato[Valor])"}],
                "partitions": [{"name": "p", "source": {"type": "m", "expression":
                    'let Fonte = Databricks.Catalogs("h", "p"), c = Fonte{[Name="cat"]}[Data], s = c{[Name="sch"]}[Data], t = s{[Name="fato"]}[Data] in t'}}],
            }]
        }
    }
    layout = {
        "sections": [{
            "name": "p1",
            "displayName": "Resumo",
            "visualContainers": [{
                "x": 0, "y": 0, "width": 200, "height": 100,
                "config": json.dumps({
                    "name": "v1",
                    "singleVisual": {
                        "visualType": "card",
                        "projections": {"Values": [{"queryRef": f"Fato.{medida}"}]},
                        "prototypeQuery": {
                            "From": [{"Name": "f", "Entity": "Fato"}],
                            "Select": [{"Measure": {"Expression": {"SourceRef": {"Source": "f"}}, "Property": medida}, "Name": f"Fato.{medida}"}],
                        },
                    }
                })
            }]
        }]
    }
    with zipfile.ZipFile(destino, "w") as z:
        z.writestr("DataModelSchema", json.dumps(schema).encode("utf-16-le"))
        z.writestr("Report/Layout", json.dumps(layout).encode("utf-16-le"))

with tempfile.TemporaryDirectory() as d:
    base = pathlib.Path(d)
    entrada, saida = base / "in", base / "out"
    entrada.mkdir()
    faz_pbit(entrada / "Relatorio_Carteira_Comercial_Norte.pbit", "SoNorte")
    faz_pbit(entrada / "Relatorio_Carteira_Comercial_Sul.pbit", "SoSul")
    antigo_saida, antiga_raiz = M.SAIDA, M.RAIZ
    M.SAIDA, M.RAIZ = saida, base
    try:
        rc = L.rodar(str(entrada), "lote_financeiro_mensal")
        lote_json = next(saida.rglob("lote.json"))
        meta = json.loads(lote_json.read_text(encoding="utf-8"))
        apelidos = [x["apelido"] for x in meta["relatorios"]]
        plano_final = (saida / apelidos[0] / "plano.json").read_text(encoding="utf-8")
        print({
            "rc": rc,
            "apelidos": apelidos,
            "colisao": len(set(apelidos)) < len(apelidos),
            "SoNorte_present": "SoNorte" in plano_final,
            "SoSul_present": "SoSul" in plano_final,
        })
    finally:
        M.SAIDA, M.RAIZ = antigo_saida, antiga_raiz
PY
```

Resultado obtido (`RC=0`):

```text
2 arquivo(s) em 2 relatório(s): 2 migrado(s), 0 com versões diferentes, 0 fora
- lote_financeiro_mensal_relatorio_carteir: migrado · 1 versão(ões) · uma versão só, em .pbit
- lote_financeiro_mensal_relatorio_carteir: migrado · 1 versão(ões) · uma versão só, em .pbit
LOTE.md e observabilidade em out/lote_lote_financeiro_mensal
NEXT=consultar e homologar cada relatório (usa o warehouse: peça o sim do dono)
{'rc': 0, 'apelidos': ['lote_financeiro_mensal_relatorio_carteir', 'lote_financeiro_mensal_relatorio_carteir'], 'colisao': True, 'SoNorte_present': False, 'SoSul_present': True}
```

---

## 4 · Contraprova A2 — Travas ausentes no CLI `mudar.py`

Comando executado na raiz do clone:

```bash
python3 - <<'PY'
import pathlib, shutil, sys, tempfile
sys.path.insert(0, "powerbi_migracao")
import mudar as M

PEDIDO = """motivo: Verificação independente das travas do CLI
relatorio: pos_venda_negocio
mudancas:
  - acao: criar
    tabela: Safras
    nome: Teste Trava CLI
    formula: "[Valor das parcelas que entraram] - [Valor recuperado da safra]"
    formato: "R$ #,0.00"
    descricao: Medida sintética de verificação
    pasta: Safras
    dono: Equipe Teste
    fora_das_fichas: ensaio sintético
"""

with tempfile.TemporaryDirectory() as d:
    base = pathlib.Path(d)
    ped = base / "pedido.yml"
    ped.write_text(PEDIDO, encoding="utf-8")

    # 1) Autoaprovação pelo nome do agente
    proj1 = base / "proj1"
    shutil.copytree(M.PROJETO_EXEMPLO, proj1)
    prop1 = base / "prop1"
    M.propor(proj1, ped, prop1)
    mudam1 = M.aplicar(prop1, "agente")

    # 2) Aplicação com REGRESSAO.md explicitamente REPROVADA
    proj2 = base / "proj2"
    shutil.copytree(M.PROJETO_EXEMPLO, proj2)
    prop2 = base / "prop2"
    M.propor(proj2, ped, prop2)
    (prop2 / "REGRESSAO.md").write_text("# Regressão\n\n**Parecer: reprovada.**\n", encoding="utf-8")
    mudam2 = M.aplicar(prop2, "Maria")

    # 3) Arquivo .PBIP em maiúsculas no CLI
    proj3 = base / "proj3"
    shutil.copytree(M.PROJETO_EXEMPLO, proj3)
    pbip = next(proj3.glob("*.pbip"))
    pbip_upper = proj3 / "POS_VENDA.PBIP"
    shutil.copyfile(pbip, pbip_upper)
    try:
        M.propor(pbip_upper, ped, base / "prop3")
        erro_upper = None
    except M.Erro as e:
        erro_upper = str(e).split(":")[0]

    print({
        "autoaprovacao_agente_alterou_arquivos": len(mudam1),
        "aplicou_com_regressao_reprovada": len(mudam2),
        "erro_pbip_maiusculo": erro_upper,
    })
PY
```

Resultado obtido (`RC=0`):

```text
{'autoaprovacao_agente_alterou_arquivos': 1, 'aplicou_com_regressao_reprovada': 1, 'erro_pbip_maiusculo': 'não achei a pasta do projeto'}
```

---

## 5 · Contraprova A3 — Fragmentação de PII (`cliente_nome` e `cep` passam em `migrar.py` e `painel_html.py`)

Comando executado na raiz do clone:

```bash
python3 - <<'PY'
import copy, json, pathlib, sys, tempfile
sys.path.insert(0, "governanca")
sys.path.insert(0, "powerbi_migracao")
sys.path.insert(0, "paineis_html")
import dax as X
import padroes_pii as PP
import migrar as M
import painel_html as PH
import estudio_fontes as EF
import testes as T

colunas = ["cliente_nome", "corretor_nome", "titular_nome", "beneficiario_id", "cep", "logradouro", "nome_completo"]
matriz = {
    c: {
        "padroes_pii": PP.sugere_dado_pessoal(c),
        "estudio_fontes": EF.pessoal(c),
        "migrar": M.pessoal(c),
        "painel_html_H06": bool(PH.PESSOAL.search(c)),
    }
    for c in colunas
}

# 1) Vazamento real no HTML gerado por migrar.gerar + migrar.consultar
inv = copy.deepcopy(T.lido(T.arquivo(T.layout(T.visuais_teste()), T.tmsl())))
base_col = inv["modelo"]["tabelas"]["Lojas"]["colunas"]["uf"]
inv["modelo"]["tabelas"]["Lojas"]["colunas"]["cliente_nome"] = {**base_col, "tipo": "string", "fonte": "cliente_nome", "dax": None}
inv["modelo"]["tabelas"]["Lojas"]["colunas"]["cep"] = {**base_col, "tipo": "string", "fonte": "cep", "dax": None}
inv["relatorio"]["paginas"][0]["visuais"] = [{
    "id": "v1", "tipo": "tableEx", "x": 0, "y": 0, "w": 600, "h": 300, "z": 1,
    "titulo": "Lista", "subtitulo": None, "oculto": False, "texto": [],
    "papeis": {"Values": [
        {"t": "col", "tabela": "Lojas", "nome": "cliente_nome"},
        {"t": "col", "tabela": "Lojas", "nome": "cep"},
    ]},
    "filtros": [], "ordem": [], "rotulos": [], "apoio": [], "estilo": {},
}]
with tempfile.TemporaryDirectory() as d:
    p = pathlib.Path(d)
    M.gerar(inv, p, {})
    cs = next(iter(json.loads((p / "plano.json").read_text(encoding="utf-8"))["datasets"].values()))
    r = M.consultar(p, lambda s: ("SUCCEEDED", "", [{
        **{f"filtro_{k + 1}": X.TODOS for k in range(len(cs["filtros"]))},
        cs["colunas"][0]: "Joao da Silva",
        cs["colunas"][1]: "01310-100",
    }]))
    html = (p / "html/relatorio.html").read_text(encoding="utf-8")
    migrar_leaked = ("Joao da Silva" in html) and ("01310-100" in html)
    migrar_blocked = sorted(r["bloqueados"])

# 2) Regra H06 em painel_html.checar com SQL e dados contendo cliente_nome e cep
spec_pii = {
    "titulo": "Teste PII",
    "subtitulo": "Ensaio",
    "origem": "base_sintetica",
    "datasets": {"ds_clientes": {"sql": "SELECT cliente_nome, cep, COUNT(*) AS qtd FROM t GROUP BY 1, 2 LIMIT 10", "descricao": "teste"}},
    "paginas": [{
        "nome": "p1",
        "titulo": "P1",
        "widgets": [{"tipo": "tabela", "titulo": "Clientes", "dataset": "ds_clientes",
                     "colunas": [{"campo": "cliente_nome", "rotulo": "Cliente"}, {"campo": "cep", "rotulo": "CEP"}, {"campo": "qtd", "rotulo": "Qtd", "formato": "inteiro"}]}],
    }],
}
dados_pii = {"ds_clientes": [{"cliente_nome": "Joao da Silva", "cep": "01310-100", "qtd": 1}]}
erros_h06 = [a for a in PH.checar(spec_pii, dados_pii) if a["codigo"] == "H06"]

print({
    "divergencias": {c: v for c, v in matriz.items() if v["padroes_pii"] != v["migrar"] or v["padroes_pii"] != v["painel_html_H06"]},
    "migrar_blocked": migrar_blocked,
    "migrar_leaked_html": migrar_leaked,
    "painel_html_erros_H06": erros_h06,
})
PY
```

Resultado obtido (`RC=0`):

```text
{'divergencias': {'cliente_nome': {'padroes_pii': True, 'estudio_fontes': True, 'migrar': False, 'painel_html_H06': False}, 'corretor_nome': {'padroes_pii': True, 'estudio_fontes': False, 'migrar': False, 'painel_html_H06': False}, 'titular_nome': {'padroes_pii': True, 'estudio_fontes': True, 'migrar': False, 'painel_html_H06': False}, 'cep': {'padroes_pii': True, 'estudio_fontes': True, 'migrar': False, 'painel_html_H06': False}, 'logradouro': {'padroes_pii': True, 'estudio_fontes': False, 'migrar': False, 'painel_html_H06': False}, 'nome_completo': {'padroes_pii': True, 'estudio_fontes': False, 'migrar': False, 'painel_html_H06': False}}, 'migrar_blocked': [], 'migrar_leaked_html': True, 'painel_html_erros_H06': []}
```

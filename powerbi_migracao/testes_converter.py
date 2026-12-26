#!/usr/bin/env python3
"""Casos sem rede do converter.py, com um relatório fictício: python3 powerbi_migracao/testes_converter.py testar"""
from __future__ import annotations

import contextlib
import copy
import io
import json
import pathlib
import sqlite3
import sys
import tempfile
import zipfile

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import converter as C  # noqa: E402
import leitor as L  # noqa: E402
import mudar as M  # noqa: E402

TMSL = {"name": "x", "compatibilityLevel": 1601, "model": {
    "culture": "pt-BR", "defaultPowerBIDataSourceVersion": "powerBI_V3", "dataAccessOptions": {"legacyRedirects": True, "returnErrorValuesAsNull": True},
    "annotations": [{"name": "PBI_QueryOrder", "value": "[\"Vendas\",\"Loja\"]"}], "queryGroups": [{"folder": "Apoio geral", "annotations": [{"name": "PBI_QueryGroupOrder", "value": "0"}]}],
    "expressions": [{"name": "Host", "kind": "m", "expression": "\"exemplo\" meta [IsParameterQuery=true]", "queryGroup": "Apoio geral"}],
    "functions": [{"name": "Dobro", "expression": "(x) => x * 2"}],
    "cultures": [{"name": "pt-BR", "linguisticMetadata": {"content": {"Version": "1.0.0", "Language": "pt-BR"}, "contentType": "json"}}],
    "roles": [{"name": "Sul", "modelPermission": "read", "tablePermissions": [{"name": "Loja", "filterExpression": "[Região] = \"Sul\""}]}],
    "relationships": [{"name": "r1", "fromTable": "Vendas", "fromColumn": "loja_id", "toTable": "Loja", "toColumn": "loja_id"},
                      {"name": "r2", "fromTable": "Vendas", "fromColumn": "dia", "toTable": "Datas do ano", "toColumn": "Dia", "isActive": False, "crossFilteringBehavior": "bothDirections"}],
    "tables": [
        {"name": "Vendas", "lineageTag": "t1", "description": "Vendas de teste.\nUma linha por venda.",
         "columns": [{"name": "loja_id", "dataType": "int64", "sourceColumn": "loja_id", "summarizeBy": "none", "isHidden": True}, {"name": "dia", "dataType": "dateTime", "sourceColumn": "dia"},
                     {"name": "valor", "dataType": "decimal", "sourceColumn": "valor", "formatString": "\"R$\" #,0.00;-\"R$\" #,0.00", "summarizeBy": "sum", "annotations": [{"name": "SummarizationSetBy", "value": "Automatic"}]},
                     {"name": "Faixa d'água", "type": "calculated", "dataType": "string", "isDataTypeInferred": True, "expression": ["IF (", "    Vendas[valor] > 10,", "    \"alto\",", "    \"baixo\"", ")"], "sortByColumn": "valor"}],
         "measures": [{"name": "Total vendido", "expression": "SUM ( Vendas[valor] )", "formatString": "#,0", "displayFolder": "Números", "description": "Soma das vendas."},
                      {"name": "Ticket: médio", "expression": ["", "VAR n = COUNTROWS ( Vendas )  ", "", "RETURN", "    DIVIDE ( [Total vendido], n )", ""], "formatStringDefinition": {"expression": "\"#,0.0\""}}],
         "partitions": [{"name": "Vendas", "mode": "import", "source": {"type": "m", "expression": ["let", "    Fonte = Databricks.Catalogs(Host),", "", "    b = Fonte{[Name=\"a\"]}[Data]", "in", "    b"]}}],
         "refreshPolicy": {"policyType": "basic", "rollingWindowGranularity": "year", "rollingWindowPeriods": 3, "incrementalGranularity": "day", "incrementalPeriods": 5, "sourceExpression": "let\n    a = 1\nin\n    a"}},
        {"name": "Loja", "columns": [{"name": "loja_id", "dataType": "int64", "sourceColumn": "loja_id", "isKey": True}, {"name": "Região", "dataType": "string", "sourceColumn": "regiao"}],
         "hierarchies": [{"name": "Onde", "levels": [{"name": "Região", "ordinal": 0, "column": "Região"}]}],
         "partitions": [{"name": "Loja", "mode": "import", "source": {"type": "m", "expression": "Fonte"}}]},
        {"name": "Datas do ano", "dataCategory": "Time", "columns": [{"name": "Dia", "type": "calculatedTableColumn", "dataType": "dateTime", "isNameInferred": True, "sourceColumn": "[Dia]", "isKey": True}],
         "partitions": [{"name": "Datas do ano", "mode": "import", "source": {"type": "calculated", "expression": "CALENDARAUTO ()"}}]},
        {"name": "Escolha", "columns": [{"name": "Campo", "dataType": "string", "sourceColumn": "[Value1]", "relatedColumnDetails": {"groupByColumns": [{"groupingColumn": "Campo ordem"}]}},
                                        {"name": "Campo ordem", "dataType": "int64", "sourceColumn": "[Value2]", "extendedProperties": [{"type": "json", "name": "ParameterMetadata", "value": {"version": 3, "kind": 2}}]}],
         "partitions": [{"name": "Escolha", "mode": "import", "source": {"type": "calculated", "expression": "{(\"a\", 0)}"}}]},
        {"name": "Tempo", "calculationGroup": {"precedence": 1, "calculationItems": [{"name": "Atual", "expression": "SELECTEDMEASURE ()", "ordinal": 0}]},
         "columns": [{"name": "Name", "dataType": "string", "sourceColumn": "Name"}], "partitions": [{"name": "Tempo", "mode": "import", "source": {"type": "calculationGroup"}}]}]}}

PAGINA = {"$schema": "x", "name": "pg1", "displayName": "Resumo", "width": 1280, "height": 720}
VISUAL = {"$schema": "x", "name": "v1", "position": {"x": 0, "y": 0, "z": 0, "width": 200, "height": 100}, "visual": {"visualType": "card", "query": {"queryState": {"Values": {"projections": [
    {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": "Vendas"}}, "Property": "Total vendido"}}, "queryRef": "Vendas.Total vendido", "nativeQueryRef": "Total vendido"}]}}}}}
LAYOUT = {"id": 0, "config": "{}", "sections": [{"name": "s1", "displayName": "Resumo", "ordinal": 0, "width": 1280, "height": 720, "filters": "[]", "config": "{}", "visualContainers": [
    {"x": 0, "y": 0, "z": 0, "width": 200, "height": 100, "filters": "[]", "config": json.dumps({"name": "v1", "singleVisual": {"visualType": "card", "projections": {"Values": [{"queryRef": "Vendas.Total vendido"}]},
     "prototypeQuery": {"Version": 2, "From": [{"Name": "v", "Entity": "Vendas", "Type": 0}], "Select": [{"Measure": {"Expression": {"SourceRef": {"Source": "v"}}, "Property": "Total vendido"}, "Name": "Vendas.Total vendido"}]}}})}]}]}


def pacote(caminho, modelo=TMSL, antigo=False, extra=None):
    with zipfile.ZipFile(caminho, "w") as z:
        if antigo:
            z.writestr("Report/Layout", json.dumps(LAYOUT).encode("utf-16-le"))
        else:
            for k, v in {"version.json": {"version": "2.0.0"}, "report.json": {"$schema": "x"}, "pages/pages.json": {"pageOrder": ["pg1"], "activePageName": "pg1"}, "pages/pg1/page.json": PAGINA, "pages/pg1/visuals/v1/visual.json": VISUAL}.items():
                z.writestr("Report/definition/" + k, json.dumps(v))
        z.writestr("Report/StaticResources/RegisteredResources/logo%201.png", b"\x89PNG")
        if modelo is not None:
            z.writestr("DataModelSchema", json.dumps(modelo, ensure_ascii=False).encode("utf-16-le"))
        for k, v in (extra or {}).items():
            z.writestr(k, v)
    return caminho


def base_do_pbix(mais=()):
    """Uma base de metadados pequena, com as tabelas e colunas que a biblioteca lê de um .pbix. Devolve a função de consulta."""
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    for t, linhas in {
        "Model": [{"ID": 1, "Culture": "pt-BR", "DiscourageImplicitMeasures": 1}],
        "Table": [{"ID": 10, "Name": "Vendas", "IsHidden": 0, "SystemFlags": 0, "LineageTag": "t1"}, {"ID": 11, "Name": "Loja", "SystemFlags": 0}, {"ID": 12, "Name": "H$interna", "SystemFlags": 1}, {"ID": 13, "Name": "Datas", "SystemFlags": 0, "DataCategory": "Time"}],
        "Column": [{"ID": 20, "TableID": 10, "ExplicitName": "RowNumber-1", "Type": 3}, {"ID": 21, "TableID": 10, "ExplicitName": "loja_id", "Type": 1, "ExplicitDataType": 6, "SourceColumn": "loja_id", "SummarizeBy": 2, "IsHidden": 1},
                   {"ID": 22, "TableID": 10, "ExplicitName": "valor", "Type": 1, "ExplicitDataType": 10, "SourceColumn": "valor", "SummarizeBy": 3, "FormatString": "\"R$\" #,0"},
                   {"ID": 23, "TableID": 10, "ExplicitName": "Faixa", "Type": 2, "ExplicitDataType": 1, "InferredDataType": 2, "Expression": "IF ( Vendas[valor] > 10, \"alto\", \"baixo\" )", "SortByColumnID": 22},
                   {"ID": 24, "TableID": 11, "ExplicitName": "loja_id", "Type": 1, "ExplicitDataType": 6, "SourceColumn": "loja_id", "IsKey": 1}, {"ID": 25, "TableID": 11, "ExplicitName": "Região", "Type": 1, "ExplicitDataType": 2, "SourceColumn": "regiao"},
                   {"ID": 26, "TableID": 13, "InferredName": "Dia", "Type": 4, "InferredDataType": 9, "SourceColumn": "[Dia]"}],
        "Measure": [{"ID": 30, "TableID": 10, "Name": "Total vendido", "Expression": "SUM ( Vendas[valor] )", "FormatString": "#,0", "Description": "Soma."}, {"ID": 31, "TableID": 10, "Name": "Dobro", "Expression": "[Total vendido] * 2"}],
        "FormatStringDefinition": [{"ID": 32, "ObjectID": 31, "Expression": "\"0.0\""}],
        "Partition": [{"ID": 40, "TableID": 10, "Name": "Vendas", "Type": 4, "Mode": 1, "QueryDefinition": "let\n    a = 1\nin\n    a"}, {"ID": 41, "TableID": 11, "Name": "Loja", "Type": 4, "Mode": 0, "QueryDefinition": "Fonte"},
                      {"ID": 42, "TableID": 13, "Name": "Datas", "Type": 2, "Mode": 0, "QueryDefinition": "CALENDARAUTO ()"}],
        "Relationship": [{"ID": 50, "Name": "r1", "FromTableID": 10, "FromColumnID": 21, "ToTableID": 11, "ToColumnID": 24, "IsActive": 1, "FromCardinality": 2, "ToCardinality": 1, "CrossFilteringBehavior": 2}],
        "Hierarchy": [{"ID": 60, "TableID": 11, "Name": "Onde"}], "Level": [{"ID": 61, "HierarchyID": 60, "Name": "Região", "Ordinal": 0, "ColumnID": 25}],
        "Expression": [{"ID": 70, "Name": "Host", "Expression": "\"exemplo\""}], "Role": [{"ID": 80, "Name": "Sul", "ModelPermission": 2}],
        "TablePermission": [{"ID": 81, "RoleID": 80, "TableID": 11, "FilterExpression": "[Região] = \"Sul\"", "MetadataPermission": 0}],
        "Annotation": [{"ID": 90, "ObjectID": 22, "Name": "SummarizationSetBy", "Value": "Automatic"}, {"ID": 91, "ObjectID": 1, "Name": "PBI_QueryOrder", "Value": "[\"Vendas\"]"}],
        **dict(mais)}.items():
        campos = list(dict.fromkeys(k for x in linhas for k in x))
        con.execute(f"CREATE TABLE [{t}] ({', '.join(f'[{c}]' for c in campos)})")
        con.executemany(f"INSERT INTO [{t}] VALUES ({', '.join('?' * len(campos))})", [[x.get(c) for c in campos] for x in linhas])
    return lambda sql: [dict(r) for r in con.execute(sql)]


def testar() -> bool:
    casos = []

    def caso(nome, ok):
        casos.append((nome, bool(ok)))
        print(f"{'ok   ' if ok else 'FALHA'} {nome}")

    def recusa(f, *a, **k):
        try:
            f(*a, **k)
        except C.Erro as e:
            return str(e)
        return ""

    def muda(**troca):
        d = copy.deepcopy(TMSL)
        d["model"].update(troca)
        return d
    tx, perdas = C.tmdl(TMSL)
    v = tx["tables/Vendas.tmdl"]
    caso("modelo: escrito e lido de volta, sai igual ao original", C.conferir(TMSL, tx) == [] and perdas == [])
    m = L.ler_tmdl(tx)
    caso("modelo: fórmula, formato com aspas e ordenação voltam iguais", m["tabelas"]["Vendas"]["medidas"]["Total vendido"]["dax"] == "SUM ( Vendas[valor] )" and m["tabelas"]["Vendas"]["colunas"]["valor"]["formato"] == "\"R$\" #,0.00;-\"R$\" #,0.00"
         and m["tabelas"]["Vendas"]["colunas"]["Faixa d'água"]["ordenar_por"] == "valor" and "\t\tformatString: \"\"\"R$\"\" #,0.00;-\"\"R$\"\" #,0.00\"\n" in v)
    caso("modelo: fórmula com espaço na ponta vai entre crases, para nada se perder", "\tmeasure 'Ticket: médio' = ```\n\t\t\t\n\t\t\tVAR n = COUNTROWS ( Vendas )  \n" in v and "\t\t\t```\n\t\tformatStringDefinition = \"#,0.0\"\n" in v and C._expr("a \nb", 1) == [" ```", "\ta ", "\tb", "\t```"])
    caso("modelo: descrição, aspas no nome e várias linhas no formato do TMDL", v.startswith("/// Vendas de teste.\n/// Uma linha por venda.\ntable Vendas\n") and "\tcolumn 'Faixa d''água' =\n\t\t\tIF (\n\t\t\t    Vendas[valor] > 10,\n" in v)
    caso("modelo: origem dos dados, com o recuo da fórmula e a linha em branco", "\tpartition Vendas = m\n\t\tmode: import\n\t\tsource =\n\t\t\t\tlet\n\t\t\t\t    Fonte = Databricks.Catalogs(Host),\n\n\t\t\t\t    b" in v)
    caso("modelo: atualização incremental, grupo de cálculo e parâmetro de campo", "\trefreshPolicy\n" in v and "\t\tsourceExpression =\n\t\t\t\tlet\n" in v and "\tcalculationGroup\n\t\tprecedence: 1\n\n\t\tcalculationItem Atual = SELECTEDMEASURE ()\n" in tx["tables/Tempo.tmdl"]
         and "\t\trelatedColumnDetails\n\t\t\tgroupByColumn: 'Campo ordem'\n" in tx["tables/Escolha.tmdl"] and "\t\textendedProperty ParameterMetadata =\n\t\t\t\t{\n" in tx["tables/Escolha.tmdl"])
    caso("modelo: papel de acesso, relação inativa, consulta e função", "\ttablePermission Loja = [Região] = \"Sul\"" in tx["roles/Sul.tmdl"] and "\tisActive: false\n" in tx["relationships.tmdl"] and "\ttoColumn: 'Datas do ano'.Dia\n" in tx["relationships.tmdl"]
         and "expression Host = \"exemplo\" meta [IsParameterQuery=true]\n\tqueryGroup: 'Apoio geral'\n" in tx["expressions.tmdl"] and "function Dobro = (x) => x * 2" in tx["functions.tmdl"])
    caso("modelo: lista das tabelas, grupos e idioma no arquivo do modelo", "ref table 'Datas do ano'\n" in tx["model.tmdl"] and "ref cultureInfo pt-BR\n" in tx["model.tmdl"] and "queryGroup 'Apoio geral'\n" in tx["model.tmdl"] and "\tdataAccessOptions\n\t\tlegacyRedirects\n" in tx["model.tmdl"])

    com_kpi = muda(perspectives=[{"name": "p"}])
    com_kpi["model"]["tables"][0]["measures"][0]["kpi"] = {"targetExpression": "1"}
    caso("perda: o que não sabemos escrever é dito, com o lugar", C.tmdl(com_kpi)[1] == ["modelo: perspectiva", "Vendas[Total vendido]: KPI da medida"])
    grave = [muda(dataSources=[{"name": "d"}]), muda(roles=[{"name": "Sul", "tablePermissions": [{"name": "Loja", "metadataPermission": "none"}]}]), muda(roles=[{"name": "Sul", "members": [{"memberName": "x"}]}])]
    antiga = copy.deepcopy(TMSL)
    antiga["model"]["tables"][1]["partitions"][0]["source"] = {"type": "query", "query": "SELECT 1", "dataSource": "d"}
    caso("perda: regra de acesso e origem que não sabemos escrever param a conversão", all("Salvar como" in recusa(C.tmdl, d) for d in (*grave, antiga)))
    caso("modelo vazio e fórmula com três crases são recusados", "nenhuma tabela" in recusa(C.tmdl, {"model": {"tables": []}}) and "crases" in recusa(C._expr, "a ``` b", 2))
    torto = {**tx, "tables/Vendas.tmdl": v.replace("SUM ( Vendas[valor] )", "SUM ( Vendas[loja_id] )")}
    caso("conferência: uma fórmula diferente é apontada pelo nome", C.conferir(TMSL, torto) == ["tabelas > Vendas > medidas > Total vendido > dax"])
    caso("nome de tabela vira nome de arquivo que serve no Windows, sem repetir", C._arquivo("a/b: c?") == "a_b_ c_" and C._arquivo("CON") == "CON_"
         and len(C.tmdl(muda(tables=[{**TMSL["model"]["tables"][1], "name": n} for n in ("a/b", "a:b", "A?B")]))[0]) == len(tx) - 5 + 3)

    guarda = C.PROJETOS, M.PROPOSTAS
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t)
        C.PROJETOS, M.PROPOSTAS = t / "projetos", t / "mudancas"
        try:
            f = pacote(t / "Vendas de teste.pbit")
            original = f.read_bytes()
            r = C.converter(f)
            p = pathlib.Path(r["projeto"])
            arq = M.carregar(p)
            caso(".pbit: vira projeto, com páginas, imagens e modelo, e o original não muda", (r["paginas"], r["tabelas"], r["medidas"], r["relacoes"], r["antigo"], r["fora"]) == (1, 5, 2, 2, False, []) and f.read_bytes() == original
                 and (p / "vendas_de_teste.Report/StaticResources/RegisteredResources/logo 1.png").read_bytes() == b"\x89PNG" and M.relatorios(arq) == ["vendas_de_teste.Report"] and M.usa_o_modelo(arq, M.relatorios(arq)[0], M.modelos(arq)[0]))
            caso(".pbit: o CONVERSAO.md diz o que veio e o que ficou de fora", all(x in (p.parent / "CONVERSAO.md").read_text(encoding="utf-8") for x in ("| Indicadores | 2 |", "o projeto abre vazio", "nada do modelo")))
            caso("de novo, com o mesmo nome, nasce outra pasta", C.converter(f)["projeto"] == str(t / "projetos" / "vendas_de_teste_2" / "projeto") and M.carregar(p) == arq)

            def pedido(**x):
                (t / "p.yml").write_text(yaml.safe_dump({"motivo": "teste", "mudancas": [x]}, allow_unicode=True), encoding="utf-8")
                return t / "p.yml"
            s = t / "mudancas" / "a"
            novo = {"acao": "criar", "tabela": "Vendas", "nome": "Dobro vendido", "formula": "[Total vendido] * 2", "formato": "#,0", "descricao": "Duas vezes.", "dono": "time", "fora_das_fichas": "teste"}
            M.propor(p, pedido(**novo, cartao={"pagina": "Resumo", "titulo": "Dobro"}), s)
            M.aplicar(s, "Ana", ciente=True)
            feito = M.carregar(p)
            com = "Dobro vendido" in M.ler_modelo(feito, M.modelos(feito)[0])["tabelas"]["Vendas"]["medidas"]
            M.desfazer(s)
            caso("do arquivo à mudança: criar indicador com cartão, aplicar e desfazer no projeto convertido", com and len(M.paginas(feito, "vendas_de_teste.Report")["pg1"]["visuais"]) == 2 and M.carregar(p) == arq)
            M.propor(p, pedido(acao="renomear", nome="Total vendido", novo_nome="Vendido"), t / "mudancas" / "b")
            caso("do arquivo à mudança: trocar o nome alcança a página", b'"Property": "Vendido"' in M.carregar(t / "mudancas" / "b" / "depois")["vendas_de_teste.Report/definition/pages/pg1/visuals/v1/visual.json"])

            velho = C.converter(pacote(t / "velho.pbit", antigo=True))
            av = M.carregar(velho["projeto"])
            caso("páginas no formato antigo: convertidas e avisadas", velho["antigo"] and velho["paginas"] == 1 and M.antigos(av) == ["velho.Report"] and "formato antigo" in (pathlib.Path(velho["projeto"]).parent / "CONVERSAO.md").read_text(encoding="utf-8"))
            try:
                M.propor(velho["projeto"], pedido(acao="renomear", nome="Total vendido", novo_nome="Vendido"), t / "mudancas" / "c")
                erro = ""
            except M.Barrado as e:
                erro = str(e)
            caso("páginas no formato antigo: trocar o nome é barrado, para não quebrar o visual", "M21" in erro and "formato antigo" in erro and not (t / "mudancas" / "c").exists())
            r = M.propor(velho["projeto"], pedido(acao="alterar", nome="Total vendido", formula="SUM ( Vendas[valor] ) * 2"), t / "mudancas" / "d")
            caso("páginas no formato antigo: mudar a fórmula funciona e avisa onde ver o efeito", "formato antigo" in " ".join(r["resumo"][0]["visuais"]))
            try:
                import duckdb  # noqa: F401
                g = M.regressao(t / "mudancas" / "d")
                caso("páginas no formato antigo: a regressão compara os visuais", g["relatorios"][0]["visuais"] == 1 and [d["grupo"] for d in g["relatorios"][0]["difs"]] == ["pedida"])
            except ImportError:
                pass

            magro = pacote(t / "magro.pbix", modelo=None)
            caso("relatório de modelo publicado: diz o que pedir, e aceita o modelo à parte", "--modelo" in recusa(C.converter, magro) and C.converter(magro, "junto", modelo=f)["medidas"] == 2)
            px = pacote(t / "com dados.pbix", modelo=None, extra={"DataModel": b"x"})
            r = C.converter(px, abrir_pbix=lambda c: C.tmsl_do_pbix(base_do_pbix()))
            mp = M.ler_modelo(M.carregar(r["projeto"]), "com_dados.SemanticModel")
            tv = mp["tabelas"]["Vendas"]
            caso(".pbix: tabelas, colunas e fórmulas saem da base do modelo, sem as internas", sorted(mp["tabelas"]) == ["Datas", "Loja", "Vendas"] and sorted(tv["colunas"]) == ["Faixa", "loja_id", "valor"] and tv["medidas"]["Total vendido"]["descricao"] == "Soma."
                 and tv["colunas"]["Faixa"]["dax"].startswith("IF") and tv["colunas"]["Faixa"]["ordenar_por"] == "valor" and tv["colunas"]["valor"]["formato"] == "\"R$\" #,0" and tv["colunas"]["Faixa"]["tipo"] == "string")
            caso(".pbix: relação, papel, hierarquia, modo e origem", mp["relacoes"][0]["dois_lados"] and mp["papeis"] == [{"papel": "Sul", "tabela": "Loja", "dax": "[Região] = \"Sul\""}] and mp["tabelas"]["Loja"]["hierarquias"] == {"Onde": {"Região": "Região"}}
                 and tv["particao"]["modo"] == "directQuery" and mp["expressoes"] == {"Host": "\"exemplo\""} and mp["tabelas"]["Datas"]["particao"]["tipo"] == "calculated" and "isNameInferred" in C.tmdl(C.tmsl_do_pbix(base_do_pbix())[0])[0]["tables/Datas.tmdl"])
            caso(".pbix: o que não coube aparece, e regra de acesso por coluna para", C.tmsl_do_pbix(base_do_pbix({"KPI": [{"ID": 1}]}))[1] == ["modelo: KPI (1)"]
                 and "acesso por coluna" in recusa(C.tmsl_do_pbix, base_do_pbix({"ColumnPermission": [{"ID": 1}]})) and "acesso por tabela" in recusa(C.tmsl_do_pbix, base_do_pbix({"TablePermission": [{"RoleID": 80, "TableID": 11, "MetadataPermission": 1}]}))
                 and "de um jeito" in recusa(C.tmsl_do_pbix, base_do_pbix({"Partition": [{"ID": 1, "TableID": 10, "Name": "x", "Type": 5}]})))
            caso(".pbix: código desconhecido não some calado", any("código 99" in x for x in C.tmsl_do_pbix(base_do_pbix({"Partition": [{"ID": 40, "TableID": 10, "Name": "Vendas", "Type": 4, "Mode": 99, "QueryDefinition": "a"}]}))[1]))

            def quebra(c):
                raise RuntimeError("dado secreto")
            e = recusa(C.converter, px, abrir_pbix=quebra)
            caso(".pbix: se a biblioteca falhar, pede o .pbit e não mostra o texto do erro", ".pbit" in e and "secreto" not in e)
            antes = sorted(x.name for x in C.PROJETOS.iterdir())
            real = C.conferir
            C.conferir = lambda *a: ["tabelas > X"]
            try:
                caso("modelo que não volta igual: nada é gravado", "Nada foi gravado" in recusa(C.converter, f, "ruim") and sorted(x.name for x in C.PROJETOS.iterdir()) == antes)
            finally:
                C.conferir = real
            fuga = pacote(t / "fuga.pbit", extra={"Report/StaticResources/..%2F..%2Ffora.txt": b"x"})
            caso("arquivo com caminho que sai da pasta é recusado", "corrompido" in recusa(C.converter, fuga) and not list(t.rglob("fora.txt")))
            (t / "ruim.pbix").write_bytes(b"x")
            caso("arquivo que não abre, de outro tipo ou que não existe é recusado", "não abre" in recusa(C.converter, t / "ruim.pbix") and "Aponte" in recusa(C.converter, t / "p.yml") and "não achei" in recusa(C.converter, t / "nada.pbit"))
            with contextlib.redirect_stdout(io.StringIO()):
                cods = C.main([str(f), "--nome", "Pela linha"]), C.main([str(t / "ruim.pbix")]), C.main([])
            caso("comando: 0 quando converte, 1 no erro e 2 sem arquivo", cods == (0, 1, 2) and (C.PROJETOS / "pela_linha").exists())
        finally:
            C.PROJETOS, M.PROPOSTAS = guarda
    falhas = [n for n, ok in casos if not ok]
    print(f"{len(casos) - len(falhas)}/{len(casos)} testes do conversor passaram")
    return not falhas


if __name__ == "__main__":
    sys.exit(0 if testar() else 1)

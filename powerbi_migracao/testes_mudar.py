#!/usr/bin/env python3
"""Casos sem rede do mudar.py: python3 powerbi_migracao/testes_mudar.py testar"""
from __future__ import annotations

import contextlib
import copy
import io
import json
import pathlib
import sys
import tempfile

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import mudar as M  # noqa: E402

BASE = {"motivo": "caso de teste", "relatorio": "pos_venda_negocio", "mudancas": [
    {"acao": "criar", "tabela": "Safras", "nome": "Medida nova", "formula": "[Valor das parcelas que entraram] - [Valor recuperado da safra]", "formato": "R$ #,0.00",
     "descricao": "Uma descrição.", "dono": "time", "fora_das_fichas": "caso de teste"}]}
MOD = "pos_venda.SemanticModel"
SAFRAS = f"{MOD}/definition/tables/Safras.tmdl"


def testar() -> bool:
    casos, antes = [], M.carregar(M.PROJETO_EXEMPLO)
    modelo = M.ler_modelo(antes, MOD)

    def ped(**x):
        p = copy.deepcopy(BASE)
        p["mudancas"][0].update(x)
        p["mudancas"][0] = {k: v for k, v in p["mudancas"][0].items() if v is not None}
        return p

    def cods(p, arq=antes):
        """Códigos do que barrou, ou dos avisos com ~ na frente."""
        try:
            return {"~" + a["codigo"] for a in M.montar(arq, p)[1]}
        except M.Barrado as e:
            return {a["codigo"] for a in e.achados}
        except Exception as e:  # noqa: BLE001 · o erro inesperado aparece como código diferente
            return {type(e).__name__}

    def caso(nome, ok):
        casos.append((nome, bool(ok)))
        print(f"{'ok   ' if ok else 'FALHA'} {nome}")
    f = lambda s, **k: cods(ped(formula=s, **k))      # noqa: E731

    # ---- fórmula
    caso("pedido completo passa sem aviso", cods(ped()) == set())
    todas = [a for t in modelo["tabelas"].values() for n, x in t["medidas"].items() for a in M.conferir_formula(modelo, n, x["dax"])[0]]
    caso("as medidas que já existem no projeto passam sem erro falso", sum(len(t["medidas"]) for t in modelo["tabelas"].values()) > 40 and {a["codigo"] for a in todas} == {"M06"})
    caso("M03 parêntese sem fechar", f("SUM ( Safras[valor_recuperado]") == {"M03"})
    caso("M03 parêntese trocado por chave", f("SUM ( Safras[valor_recuperado] }") == {"M03"})
    caso("M04 medida que não existe", f("[Medida que não existe]") == {"M04"})
    caso("M04 coluna que não existe", f("SUM ( 'Safras'[nada] )") == {"M04"})
    caso("M04 tabela que não existe", f("COUNTROWS ( 'Nada' )") == {"M04"})
    caso("M04 coluna sem a tabela, com a dica", f("SUM ( [valor_recuperado] )") == {"M04"})
    caso("RETURN antes de colchete não é tabela", f("VAR x = 1 RETURN [Valor recuperado da safra]") == set())
    caso("coluna criada na fórmula não é acusada", f('SUMX ( ADDCOLUMNS ( Safras, "Dobro", 2 * [Valor recuperado da safra] ), [Dobro] )') == set())
    caso("DAX não distingue maiúscula", f("sum ( 'SAFRAS'[VALOR_RECUPERADO] )") == set() and f("[VALOR RECUPERADO DA SAFRA]") == set())
    caso("M05 divisão com barra", f("[Valor recuperado da safra] / [Valor das parcelas que entraram]") == {"M05"})
    caso("dividir por número fixo pode", f("[Valor recuperado da safra] / 100") == set())
    caso("M05 dividir por zero escrito", f("[Valor recuperado da safra] / 0") == {"M05"})
    caso("barra em texto ou comentário não é divisão", f("[Valor recuperado da safra] // a / b") == set())
    caso("M06 FORMAT avisa", f('FORMAT ( [Valor recuperado da safra], "0" )') == {"~M06"})
    caso("M07 data fixa avisa", f("CALCULATE ( [Valor recuperado da safra], 'Calendário'[Data] >= DATE ( 2026, 1, 1 ) )") == {"~M07"})
    caso("M07 data calculada não avisa", f("CALCULATE ( [Valor recuperado da safra], 'Calendário'[Data] >= DATE ( YEAR ( TODAY () ), 1, 1 ) )") == set())
    caso("M08 medida que chama ela mesma", cods({"motivo": "x", "mudancas": [{"acao": "alterar", "nome": "Valor recuperado da safra", "formula": "[Valor recuperado da safra] + 1"}]}) == {"M08"})
    caso("M08 volta por outra medida", cods({"motivo": "x", "mudancas": [{"acao": "alterar", "nome": "Pendências pagas da safra", "formula": "[Taxa de recuperação] * 2"}]}) == {"M08"})
    sem_data = {k: v.replace(b"\tdataCategory: Time\n", b"") for k, v in antes.items()}
    tempo = ped(formula="CALCULATE ( [Valor recuperado da safra], SAMEPERIODLASTYEAR ( 'Calendário'[Data] ) )")
    caso("M11 tempo sem tabela de datas marcada; com ela, passa", cods(tempo, sem_data) == {"M11"} and cods(tempo) == set())
    caso("M14 saldo sem o último dia avisa", f("SUM ( Safras[valor_recuperado] )", kpi="saldo_em_aberto", fora_das_fichas=None) == {"~M14"} and f("[Saldo em aberto]", kpi="valor_recuperado", fora_das_fichas=None) == set())
    caso("M16 nome solto pede revisão", "~M16" in f("CALCULATE ( [Valor recuperado da safra], Coisa )"))

    # ---- pedido
    caso("M01 nome que já existe, com outra maiúscula", cods(ped(nome="taxa de RECUPERAÇÃO")) == {"M01"})
    caso("M01 nome igual ao de medida de outra tabela", cods(ped(nome="Saldo em aberto")) == {"M01"})
    caso("M02 tabela, medida e página que não existem", cods(ped(tabela="Nada")) == {"M02"} and cods(ped(cartao={"pagina": "Nada"})) == {"M02"}
         and cods({"motivo": "x", "mudancas": [{"acao": "alterar", "nome": "Nada", "descricao": "y"}]}) == {"M02"})
    dois = ped(cartao={"pagina": "Safras"})
    dois.pop("relatorio")
    caso("M02 dois relatórios e o pedido não diz qual", cods(dois) == {"M02"})
    caso("M09 sem descrição, formato, dono ou motivo", all(cods(ped(**{k: None})) == {"M09"} for k in ("descricao", "formato", "dono")) and cods({**ped(), "motivo": " "}) == {"M09"})
    caso("M10 sem ficha e sem motivo; com ficha, passa", cods(ped(fora_das_fichas=None)) == {"M10"} and cods(ped(fora_das_fichas=None, kpi="inventado")) == {"M10"}
         and cods(ped(fora_das_fichas=None, kpi="valor_recuperado")) == set())
    caso("M15 campo com erro de digitação", cods(ped(formulaa="x")) == {"M15"} and cods({**ped(), "relatório": "x"}) == {"M15"})
    caso("M15 quebra de linha em descrição, nome, dono, formato ou título não vira código no modelo",
         all(cods(ped(**{k: "a\n\tmeasure Falsa = 1"})) == {"M15"} for k in ("descricao", "nome", "dono", "formato", "pasta")) and cods(ped(cartao={"pagina": "Safras", "titulo": "a\nb"})) == {"M15"})
    caso("M15 cerca de crases na fórmula", f("```\n1\n```") == {"M15"})
    caso("M15 fórmula em cartão é recusada, e não ignorada", cods({"motivo": "x", "relatorio": "pos_venda_negocio", "mudancas": [
        {"acao": "cartao", "nome": "Taxa de recuperação", "formula": "1", "cartao": {"pagina": "Safras"}}]}) == {"M15"})
    caso("M15 pedido vazio ou de outro tipo", cods(None) == {"M15"} and cods({"motivo": "x", "mudancas": []}) == {"M15"} and cods({"motivo": "x", "mudancas": ["x"]}) == {"M15"})

    # ---- escrita do modelo
    dep = M.montar(antes, ped())[0]
    caso("criar só muda o arquivo da tabela", [k for k in dep if dep[k] != antes.get(k)] == [SAFRAS])
    dif = [x for x in M.diferenca(antes, dep).splitlines()[2:] if x[:1] in "+-"]
    caso("criar só acrescenta: nenhuma linha sai", len(dif) == 7 and all(x[0] == "+" for x in dif))
    nova = M.ler_modelo(dep, MOD)["tabelas"]["Safras"]["medidas"]["Medida nova"]
    caso("a medida lida de volta é a do pedido", nova["dax"] == BASE["mudancas"][0]["formula"] and nova["formato"] == "R$ #,0.00" and nova["descricao"] == "Uma descrição.")
    longa = "VAR a = 1\nRETURN\n    a + [Valor recuperado da safra]"
    lida = M.ler_modelo(M.montar(antes, ped(formula=longa))[0], MOD)["tabelas"]["Safras"]["medidas"]["Medida nova"]["dax"]
    caso("fórmula de várias linhas volta igual", " ".join(lida.split()) == " ".join(longa.split()))
    apos = M.ler_modelo(M.montar(antes, ped(nome="Taxa d'água"))[0], MOD)["tabelas"]["Safras"]["medidas"]
    caso("nome com apóstrofo", "Taxa d'água" in apos)
    crlf = {**antes, SAFRAS: b"\xef\xbb\xbf" + antes[SAFRAS].replace(b"\n", b"\r\n")}
    d = M.montar(crlf, ped())[0][SAFRAS]
    caso("arquivo do Windows continua com a quebra e a marca dele", d.startswith(b"\xef\xbb\xbf") and d.count(b"\n") == d.count(b"\r\n") and b"Medida nova" in d)
    esp = {**antes, SAFRAS: antes[SAFRAS].replace(b"\t", b"    ")}
    d = M.montar(esp, ped())[0][SAFRAS]
    caso("arquivo com recuo de espaços continua com espaços", b"\t" not in d and b"\n    measure 'Medida nova'" in d)
    d = M.montar(antes, ped(tabela="Produto"))[0][f"{MOD}/definition/tables/Produto.tmdl"].decode()
    caso("tabela sem medida: entra antes das colunas", 0 < d.index("measure 'Medida nova'") < d.index("\tcolumn "))
    cerca = antes[SAFRAS].decode().replace("measure 'Taxa de recuperação' = DIVIDE ( [Pendências pagas da safra], [Pendências que entraram] )",
                                          "measure 'Taxa de recuperação' = ```\n\t\t\tDIVIDE ( [Pendências pagas da safra],\n\t\t\t[Pendências que entraram] )\n\t\t\t```")
    com_cerca = {**antes, SAFRAS: cerca.encode()}
    alt = {"motivo": "x", "mudancas": [{"acao": "alterar", "nome": "Taxa de recuperação", "formula": "DIVIDE ( [Pendências pagas da safra], [Pendências que entraram], 0 )"}]}
    d = M.montar(com_cerca, alt)[0][SAFRAS].decode()
    caso("alterar troca a fórmula entre crases inteira", "```" not in d and d.count("[Pendências que entraram], 0 )") == 1 and "\t[Pendências que entraram] )" not in d)
    torta = {**antes, SAFRAS: cerca.replace("\n\t\t\t[Pend", "\n[Pend").encode()}
    caso("fórmula entre crases sem recuo, que o leitor não entende, é recusada em vez de estragar o arquivo", cods(alt, torta) == {"M13"})
    dep, _, res = M.montar(antes, alt)
    a, b = (M.ler_modelo(x, MOD)["tabelas"]["Safras"]["medidas"]["Taxa de recuperação"] for x in (antes, dep))
    caso("alterar a fórmula mantém formato, descrição e identificador", a["formato"] == b["formato"] and a["descricao"] == b["descricao"] and a["dax"] != b["dax"]
         and dep[SAFRAS].count(b"350ade6c-086b-5b69-bb47-1aba36dff391") == 1)
    so = M.montar(antes, {"motivo": "x", "mudancas": [{"acao": "alterar", "nome": "Taxa de recuperação", "formato": "0.00%", "dono": "time"}]})[0][SAFRAS].decode()
    caso("alterar formato e dono não toca na fórmula", "formatString: 0.00%" in so and "annotation Dono = time" in so and "DIVIDE ( [Pendências pagas da safra], [Pendências que entraram] )" in so)
    imp = M.montar(antes, {"motivo": "x", "mudancas": [{"acao": "alterar", "nome": "Valor recuperado da safra", "formula": "SUM ( 'Safras'[pendencias_pagas] )"}]})
    caso("alterar diz quem mais muda e onde aparece", "Taxa de recuperação" in M.montar(antes, {"motivo": "x", "mudancas": [
        {"acao": "alterar", "nome": "Pendências pagas da safra", "formula": "SUM ( 'Safras'[pendencias_pagas] ) + 0"}]})[2][0]["usam"] and imp[2][0]["visuais"])

    # ---- cartão
    com = ped(cartao={"pagina": "Safras", "titulo": "Título d'água"})
    dep, _, res = M.montar(antes, com)
    novo = [k for k in dep if k not in antes]
    v = json.loads(dep[novo[0]])
    pg = M.paginas(dep, "pos_venda_negocio.Report")["p03_safras"]
    caso("o cartão entra na página certa, com a medida do pedido", len(novo) == 1 and "/p03_safras/visuals/" in novo[0] and
         v["visual"]["query"]["queryState"]["Values"]["projections"][0]["field"]["Measure"]["Property"] == "Medida nova")
    caso("o título é o do pedido, e o subtítulo do cartão copiado não vem junto", "'Título d''água'" in json.dumps(v, ensure_ascii=False) and "subTitle" not in v["visual"]["visualContainerObjects"])
    p = v["position"]
    outros = [c for c in pg["caixas"] if c[4] != v["name"]]
    caso("sem posição, o cartão fica abaixo de tudo e a página cresce", all(p["y"] >= c[1] + c[3] for c in outros) and pg["altura"] >= p["y"] + p["height"])
    pos = lambda *n: ped(cartao={"pagina": "Safras", "posicao": dict(zip(("x", "y", "largura", "altura"), n))})      # noqa: E731
    caso("M12 em cima de outro visual, fora da página ou com tamanho zero", all(cods(pos(*n)) == {"M12"} for n in ((20, 100, 300, 100), (1200, 10, 300, 100), (-5, 0, 10, 10), (0, 0, 0, 0))))
    k = "pos_venda_negocio.Report/definition/pages/p03_safras/visuals/{}/visual.json"
    grupo = {**antes, k.format("g"): json.dumps({"name": "g", "position": {"x": 0, "y": 5000, "width": 500, "height": 500}, "visualGroup": {}}).encode(),
             k.format("dentro"): json.dumps({"name": "dentro", "parentGroupName": "g", "position": {"x": 10, "y": 10, "width": 100, "height": 100}, "visual": {"visualType": "x"}}).encode()}
    dg = M.montar(grupo, com)[0]
    caso("visual dentro de grupo conta pela posição na página", json.loads(dg[next(k for k in dg if k not in grupo)])["position"]["y"] >= 5110)
    so_cartao = {"motivo": "x", "relatorio": "pos_venda_diretoria", "mudancas": [{"acao": "cartao", "nome": "Valor recuperado da safra", "cartao": {"pagina": "Safras"}}]}
    dep = M.montar(antes, so_cartao)[0]
    caso("cartão de medida que já existe não toca no modelo", dep[SAFRAS] == antes[SAFRAS] and len(dep) == len(antes) + 1)

    largo = json.loads(antes[k.format("v05_card")])
    largo["position"].update(x=-40, width=1400)
    dl = M.montar({**{c: v for c, v in antes.items() if "/p03_safras/visuals/" not in c}, k.format("v05_card"): json.dumps(largo).encode()}, com)[0]
    pl = next(json.loads(v)["position"] for c, v in dl.items() if c not in antes)
    caso("página com visual fora da borda: o cartão novo cabe nela", pl["x"] >= 0 and pl["x"] + pl["width"] <= 1280)
    pbir = "pos_venda_negocio.Report/definition.pbir"
    fino = {**antes, pbir: json.dumps({"version": "4.0", "datasetReference": {"byConnection": {"connectionString": "x"}}}).encode()}
    outro_mod = {**antes, pbir: antes[pbir].replace(b"pos_venda.SemanticModel", b"outro.SemanticModel")}
    caso("M17 relatório de modelo publicado avisa; relatório de outro modelo é recusado", cods(com, fino) == {"~M17"} and cods(com, outro_mod) == {"M02"})

    # ---- nada além do pedido (M13)
    dep, _, res = M.montar(antes, com)
    alem = lambda x: M.alem_do_pedido(antes, x, com, res, MOD, "pos_venda_negocio.Report")      # noqa: E731
    muda = lambda k, a, b: {**dep, k: dep[k].replace(a.encode(), b.encode())}      # noqa: E731
    caso("M13 o resultado certo passa", alem(dep) == [])
    caso("M13 outra medida alterada", alem(muda(SAFRAS, "DIVIDE ( [Pendências pagas da safra]", "DIVIDE ( 2 * [Pendências pagas da safra]")))
    caso("M13 a fórmula escrita não é a pedida", alem(muda(SAFRAS, "- [Valor recuperado da safra]", "+ [Valor recuperado da safra]")))
    caso("M13 relação alterada", alem({**dep, f"{MOD}/definition/relationships.tmdl": dep[f"{MOD}/definition/relationships.tmdl"].replace(b"toColumn: Produto.", b"toColumn: Canal.")
                                      if b"toColumn: Produto." in dep[f"{MOD}/definition/relationships.tmdl"] else b""}))
    caso("M13 propriedade que o leitor não conhece, em outra medida", alem(muda(SAFRAS, "350ade6c-086b", "000de6c0-086b")))
    caso("M13 arquivo a mais e arquivo a menos", alem({**dep, "novo.txt": b"x"}) and alem({k: v for k, v in dep.items() if not k.endswith("version.json")}))
    pj = "pos_venda_negocio.Report/definition/pages/p03_safras/page.json"
    caso("M13 a página muda mais do que a altura", alem(muda(pj, '"width": 1280', '"width": 900')))
    caso("M13 o cartão mostra outra medida", alem({**dep, novo[0]: dep[novo[0]].replace(b"Medida nova", "Taxa de recuperação".encode())}))

    # ---- gráfico, tabela e medida em visual que já existe
    um = lambda acao, nome="Taxa de recuperação", **k: {"motivo": "x", "relatorio": "pos_venda_negocio", "mudancas": [{"acao": acao, "nome": nome, **k}]}      # noqa: E731
    graf = lambda nome="Taxa de recuperação", **k: um("grafico", nome, grafico={"pagina": "Safras", "tipo": "barras", "por": "Produto[Produto]", **k})      # noqa: E731
    inc = lambda visual, nome="Valor das parcelas que entraram", **k: um("incluir", nome, incluir={"pagina": "Safras", "visual": visual, **k})      # noqa: E731
    vis = lambda d, base=antes: [json.loads(d[q]) for q in d if q not in base]      # noqa: E731
    d = M.montar(antes, graf())[0]
    v = vis(d)[0]["visual"]
    caso("gráfico de barras: a coluna no eixo e a medida no valor", v["visualType"] == "clusteredBarChart" and [q["queryRef"] for q in v["query"]["queryState"]["Category"]["projections"]] == ["Produto.Produto"]
         and [q["queryRef"] for q in v["query"]["queryState"]["Y"]["projections"]] == ["Safras.Taxa de recuperação"] and "Taxa de recuperação por Produto" in json.dumps(v, ensure_ascii=False))
    v = vis(M.montar(antes, graf(tipo="linha", por="Safras[Safra de entrada]"))[0])[0]["visual"]
    caso("gráfico de linha sai em ordem do eixo", v["query"]["sortDefinition"]["sort"][0]["direction"] == "Ascending")
    v = vis(M.montar(antes, graf(tipo="tabela", por=["Produto[Produto]", "'Canal de venda'[canal de VENDA]"]))[0])[0]["visual"]
    caso("tabela com duas colunas e a medida, com o nome como está no modelo", [q["queryRef"] for q in v["query"]["queryState"]["Values"]["projections"]] == ["Produto.Produto", "Canal de venda.Canal de venda", "Safras.Taxa de recuperação"])
    d = M.montar(antes, ped(cartao={"pagina": "Safras"}, grafico={"pagina": "Safras", "tipo": "colunas", "por": "Produto[Produto]"}, incluir={"pagina": "Safras", "visual": "Safras por produto"}))[0]
    cx = [c for c in M.paginas(d, "pos_venda_negocio.Report")["p03_safras"]["caixas"]]
    caso("medida nova com cartão, gráfico e tabela no mesmo pedido, sem um cobrir o outro", len(vis(d)) == 2 and not any(
        a[4] < b[4] and a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3] for a in cx for b in cx))
    caso("M02 coluna que não existe no gráfico", cods(graf(por="Produto[Nada]")) == {"M02"} and cods(graf(por="Produto")) == {"M02"})
    caso("M15 tipo desconhecido, sem coluna, ou duas colunas fora da tabela", all(cods(graf(**q)) == {"M15"} for q in ({"tipo": "pizza"}, {"por": None}, {"por": []}, {"por": ["Produto[Produto]", "Canal de venda[Canal de venda]"]}, {"eixo": "x"})))
    caso("M20 coluna que não filtra a medida avisa", cods(graf(por="Qualidade[Data]") if "Data" in modelo["tabelas"]["Qualidade"]["colunas"] else graf(por=f"Qualidade[{list(modelo['tabelas']['Qualidade']['colunas'])[0]}]")) == {"~M20"} and cods(graf()) == set())
    d = M.montar(antes, inc("Safras por produto", rotulo="Entrou"))[0]
    k8 = k.format("v08_tableex")
    pj8 = json.loads(d[k8])["visual"]["query"]["queryState"]["Values"]["projections"]
    caso("incluir põe a medida no fim da tabela e só muda esse arquivo", [q for q in d if d[q] != antes.get(q)] == [k8] and pj8[-1]["displayName"] == "Entrou" and pj8[:-1] == json.loads(antes[k8])["visual"]["query"]["queryState"]["Values"]["projections"])
    win = {**antes, k8: antes[k8].replace(b'"width": 1248.0', b'"width": 1248.50').replace(b"\n", b"\r\n")}
    d = M.montar(win, inc("v08_tableex"))[0][k8]
    caso("o JSON volta com a quebra do Windows e os números como estavam", d.count(b"\n") == d.count(b"\r\n") and b'"width": 1248.50' in d)
    caso("M02 visual que não existe", cods(inc("Nada")) == {"M02"})
    caso("M19 cartão, texto, legenda ou medida repetida", cods(inc("v02_card")) == {"M19"} and cods(inc("v01_textbox")) == {"M19"} and cods(inc("v06_linechart")) == {"M19"}
         and cods(inc("v08_tableex", "Taxa de recuperação")) == {"M19"})
    caso("M23 percentual com valor em reais no mesmo eixo avisa; em tabela, não", cods(um("incluir", "Valor recuperado da safra", incluir={"pagina": "Safras", "visual": "v07_clusteredcolumnchart"})) == {"~M23"} and cods(inc("v08_tableex")) == set())
    pi = inc("v08_tableex")
    d, _, ri = M.montar(antes, pi)
    alem_i = lambda x: M.alem_do_pedido(antes, x, pi, ri, MOD, "pos_venda_negocio.Report")      # noqa: E731
    caso("M13 no visual que já existe, nada além da medida", alem_i(d) == [] and alem_i({**d, k8: d[k8].replace(b"Safras por produto", b"Outro nome")}) and alem_i({**d, k8: antes[k8]}))
    pg8 = graf()
    d, _, rg = M.montar(antes, pg8)
    kg = next(q for q in d if q not in antes)
    caso("M13 gráfico com outra coluna ou de outro tipo", all(M.alem_do_pedido(antes, {**d, kg: d[kg].replace(a, b)}, pg8, rg, MOD, "pos_venda_negocio.Report") for a, b in ((b'"Property": "Produto"', b'"Property": "Outra"'), (b"clusteredBarChart", b"pieChart"))))

    # ---- renomear
    fx = lambda s: M.trocar_no_dax(s, "Safras", "A", "B")      # noqa: E731
    caso("na fórmula, troca só a medida: texto, comentário e coluna de outra tabela ficam", fx("""[A] + 'Safras'[a] + Safras[A] + 'Outra'[A] + "[A]" // [A]\n+ [A b] /* [A] */ RETURN [A]""")
         == """[B] + 'Safras'[B] + Safras[B] + 'Outra'[A] + "[A]" // [A]\n+ [A b] /* [A] */ RETURN [B]""")
    ren = lambda nome, novo, **k: {"motivo": "x", "mudancas": [{"acao": "renomear", "nome": nome, "novo_nome": novo, **k}]}      # noqa: E731
    pr = ren("Pendências pagas da safra", "Pagas d'água")
    d, av, rr = M.montar(antes, pr)
    ms = M.ler_modelo(d, MOD)["tabelas"]["Safras"]["medidas"]
    caso("renomear corrige a medida e quem a usa", "Pagas d'água" in ms and "[Pagas d'água]" in ms["Taxa de recuperação"]["dax"] and rr[0]["usam"] == ["Taxa de recuperação"])
    velho = "Pendências pagas da safra"
    resta = [q for q, x in d.items() if ".Report/" in q and (f'"Property": "{velho}"' in x.decode() or f"Safras.{velho}" in x.decode())]
    caso("renomear corrige todos os relatórios da pasta", not resta and {q.split(".Report")[0] for q in d if ".Report/" in q and d[q] != antes[q]} == {"pos_venda_negocio", "pos_venda_diretoria"})
    caso("renomear avisa do relatório de fora", cods(pr) == {"~M22"} and "fora desta pasta" in av[-1]["detalhe"])
    volta = M.montar(d, ren("Pagas d'água", velho))[0]
    caso("renomear de volta devolve o projeto igual", volta == antes)
    caso("M01 renomear para nome que já existe; mudar só a maiúscula pode", cods(ren(velho, "taxa de recuperação")) == {"M01"} and cods(ren(velho, "PENDÊNCIAS pagas da safra")) == {"~M22"})
    caso("M15 renomear sem o nome novo, igual ou junto de outra mudança", cods(ren(velho, None)) == {"M15"} and cods(ren(velho, velho)) == {"M15"} and cods(ren(velho, "a]b")) == {"M15"} and cods(ren(velho, "Z", formula="1")) == {"M15"}
         and cods({"motivo": "x", "mudancas": [*ren(velho, "Z")["mudancas"], *BASE["mudancas"]]}) == {"M15"})
    cal = f"{MOD}/definition/tables/Produto.tmdl"
    calc = {**antes, cal: antes[cal].replace(b"\n\tcolumn ", "\n\tcolumn Extra = [Pendências pagas da safra] + 1\n\t\tdataType: double\n\n\tcolumn ".encode(), 1)}
    persp = {**antes, f"{MOD}/definition/perspectives/p.tmdl": "perspective P\n\n\tperspectiveTable Safras\n\n\t\tperspectiveMeasure 'Pendências pagas da safra'\n".encode()}
    homo = {**antes, cal: antes[cal].replace(b"\n\tcolumn ", "\n\tcolumn 'Pendências pagas da safra'\n\t\tdataType: double\n\n\tcolumn ".encode(), 1)}
    caso("M21 nome usado em coluna calculada, perspectiva ou coluna homônima", cods(pr, calc) == {"M21"} and cods(pr, persp) == {"M21"} and cods(pr, homo) == {"M21"})
    try:
        M.montar(homo, pr)
    except M.Barrado as e:
        caso("coluna homônima: o motivo dito é esse", "coluna com o mesmo nome" in str(e))
    bk = "pos_venda_negocio.Report/definition/bookmarks/b.bookmark.json"
    campo = lambda ref: {"Measure": {"Expression": {"SourceRef": ref}, "Property": velho}}      # noqa: E731
    marca = lambda ref, de="Safras": {**antes, bk: json.dumps({"filter": {"From": [{"Name": "s", "Entity": de, "Type": 0}], "Where": [campo(ref)]}, "selector": {"metadata": "Safras." + velho}}, ensure_ascii=False, indent=2).encode()}      # noqa: E731
    b1 = json.loads(M.montar(marca({"Source": "s"}), pr)[0][bk])
    caso("indicador salvo: o apelido da tabela no filtro é seguido", b1["filter"]["Where"][0]["Measure"]["Property"] == "Pagas d'água" and b1["selector"]["metadata"] == "Safras.Pagas d'água")
    caso("M21 apelido que não se resolve; referência que já estava quebrada só avisa", cods(pr, marca({"Source": "z"})) == {"M21"} and cods(pr, marca({"Entity": "Produto"})) == {"~M22"})
    ext = {**antes, "pos_venda_negocio.Report/definition/reportExtensions.json": json.dumps({"entities": [{"measures": [{"name": "Z", "expression": f"[{velho}] + 1"}]}]}, ensure_ascii=False).encode()}
    caso("M21 medida escrita dentro do relatório que usa o nome", cods(pr, ext) == {"M21"})
    alem_r = lambda x: M.alem_do_pedido(antes, x, pr, rr, MOD, None)      # noqa: E731
    kv = next(q for q in d if q.endswith("visual.json") and d[q] != antes[q])
    caso("M13 no renomear, nada além do nome", alem_r(d) == [] and alem_r({**d, SAFRAS: d[SAFRAS].replace(b"0.0%", b"0.9%")}) and alem_r({**d, SAFRAS: d[SAFRAS].replace(b"DIVIDE ( [Pagas", b"DIVIDE ( 2 * [Pagas")})
         and alem_r({**d, kv: d[kv].replace(b'"height": ', b'"height": 1')}) and alem_r({**d, "novo.txt": b"x"}))

    # ---- propor, conferir, aplicar e desfazer, pelo comando
    def roda(*a):
        s = io.StringIO()
        with contextlib.redirect_stdout(s):
            c = M.main([str(x) for x in a])
        return c, s.getvalue()
    guarda, regredir, gravar = M.PROPOSTAS, M.regressao, M.gravar
    M.regressao = lambda s: {"parecer": "ok"}                  # as contas têm os casos delas em testes_regressao.py; aqui, só a parada
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t)
        M.PROPOSTAS = t / "mudancas"
        proj, py = t / "proj", t / "pedido.yml"
        M.gravar(proj, antes)
        (proj / ".pbi").mkdir()
        (proj / ".pbi" / "cache.abf").write_bytes(b"dado")
        py.write_text(yaml.safe_dump(com, allow_unicode=True), encoding="utf-8")
        ruim = t / "ruim.yml"
        ruim.write_text(yaml.safe_dump(ped(formula="[Nada]"), allow_unicode=True), encoding="utf-8")
        c, s = roda("propor", proj, ruim, "--nome", "ruim")
        caso("pedido barrado sai com código 1 e não escreve nada", c == 1 and "M04" in s and not (M.PROPOSTAS / "ruim").exists())
        c, s = roda("propor", proj, py, "--nome", "boa")
        b = M.PROPOSTAS / "boa"
        caso("propor escreve a proposta e não toca no projeto", c == 0 and (b / "MUDANCA.md").exists() and M.carregar(proj) == antes)
        caso("a cópia dos dados (.pbi) não entra na proposta", not list(b.rglob("*.abf")))
        caso("o mesmo nome não sobrescreve a proposta", roda("propor", proj, py, "--nome", "boa")[0] == 1)
        caso("nome com caminho é recusado", roda("propor", proj, py, "--nome", "../fora")[0] == 1 and not (t / "fora").exists())
        caso("conferir passa na proposta certa", roda("conferir", "boa")[0] == 0)
        caso("aplicar sem aprovação é recusado", roda("aplicar", "boa")[0] == 1 and roda("aplicar", "boa", "--aprovado-por", " ")[0] == 1 and M.carregar(proj) == antes)
        alvo = b / "depois" / SAFRAS
        certo = alvo.read_bytes()
        alvo.write_bytes(certo.replace(b"0.0%", b"0.9%"))
        caso("proposta mexida à mão não confere nem entra", roda("conferir", "boa")[0] == 1 and roda("aplicar", "boa", "--aprovado-por", "Ana")[0] == 1 and M.carregar(proj) == antes)
        alvo.write_bytes(certo)
        doc = (b / "MUDANCA.md").read_text(encoding="utf-8")
        (b / "MUDANCA.md").write_text(doc.replace("Medida nova", "Outra"), encoding="utf-8")
        caso("documento que conta outra história não confere", roda("conferir", "boa")[0] == 1)
        (b / "MUDANCA.md").write_text(doc, encoding="utf-8")
        pend = proj / MOD / ".pbi" / "unappliedChanges.json"
        pend.parent.mkdir()
        pend.write_text("{}", encoding="utf-8")
        c, s = roda("propor", proj, py, "--nome", "pendente")
        caso("M18 mudança pendente no Power BI barra propor e aplicar", c == 1 and "M18" in s and roda("aplicar", "boa", "--aprovado-por", "Ana")[0] == 1 and M.carregar(proj) == antes)
        pend.unlink()
        outro = proj / f"{MOD}/definition/model.tmdl"
        velho = outro.read_bytes()
        outro.write_bytes(velho + b"\n")
        caso("projeto que mudou depois da proposta não é sobrescrito", roda("aplicar", "boa", "--aprovado-por", "Ana")[0] == 1 and outro.read_bytes() == velho + b"\n")
        outro.write_bytes(velho)
        caso("aplicar leva só a proposta e registra quem aprovou", roda("aplicar", "boa", "--aprovado-por", "Ana")[0] == 0 and M.carregar(proj) == M.carregar(b / "depois")
             and json.loads((b / "aprovacao.json").read_text(encoding="utf-8"))["aprovado_por"] == "Ana" and (proj / ".pbi" / "cache.abf").exists())
        roda("desfazer", "boa")
        caso("nome de agente não aprova", all(roda("aplicar", "boa", "--aprovado-por", x)[0] == 1 for x in ("agente", "Claude", "Claude Code", "GitHub Copilot")) and M.carregar(proj) == antes)
        M.regressao = lambda s: {"parecer": "reprovada"}
        c, s = roda("aplicar", "boa", "--aprovado-por", "Ana", "--ciente")
        caso("regressão reprovada impede aplicar, mesmo com --ciente", c == 1 and "reprovou" in s and M.carregar(proj) == antes)

        def sem_motor(s):
            raise M.Erro("falta o DuckDB, que faz as contas nesta máquina")

        def outro_erro(s):
            raise M.Erro("a proposta não confere")
        for f in (lambda s: {"parecer": "parcial"}, lambda s: {"parecer": "não avaliada"}, sem_motor):
            M.regressao = f
            c, s = roda("aplicar", "boa", "--aprovado-por", "Ana")
            caso("comparação incompleta pede --ciente", c == 1 and "--ciente" in s and M.carregar(proj) == antes)
        caso("com --ciente, entra e fica registrado", roda("aplicar", "boa", "--aprovado-por", "Ana", "--ciente")[0] == 0 and json.loads((b / "aprovacao.json").read_text(encoding="utf-8"))["ciente"] is True)
        roda("desfazer", "boa")
        M.regressao = outro_erro
        caso("outro erro na regressão impede, mesmo com --ciente", roda("aplicar", "boa", "--aprovado-por", "Ana", "--ciente")[0] == 1 and M.carregar(proj) == antes)
        M.regressao = lambda s: {"parecer": "ok"}
        feitos = []

        def trava(raiz, arq):                                  # o Power BI segura o segundo arquivo, já com metade gravada
            for k, v in arq.items():
                feitos.append(k)
                if len(feitos) == 2:
                    (raiz / k).parent.mkdir(parents=True, exist_ok=True)
                    (raiz / k).write_bytes(v[:5])
                    raise PermissionError(13, "arquivo em uso")
                gravar(raiz, {k: v})
        M.gravar = trava
        c, s = roda("aplicar", "boa", "--aprovado-por", "Ana")
        M.gravar = gravar
        caso("arquivo preso no meio: o projeto volta inteiro ao que era", c == 1 and "voltou ao que era" in s and len(feitos) > 2 and M.carregar(proj) == antes and not (b / "aprovacao.json").exists())
        caso("depois de soltar o arquivo, a mesma proposta entra", roda("aplicar", "boa", "--aprovado-por", "Ana")[0] == 0 and M.carregar(proj) == M.carregar(b / "depois"))
        ap = json.loads((b / "aprovacao.json").read_text(encoding="utf-8"))
        caso("a aprovação guarda o parecer da regressão", (ap["regressao"], ap["ciente"]) == ("ok", False))
        depois_id = proj / novo[0]
        caso("desfazer devolve o projeto, sem sobrar a pasta do cartão", depois_id.exists() and roda("desfazer", "boa")[0] == 0 and M.carregar(proj) == antes and not depois_id.parent.exists())
        caso("desfazer duas vezes é recusado", roda("desfazer", "boa")[0] == 1)
        (t / "x.pbix").write_bytes(b"x")
        c, s = roda("ver", t / "x.pbix")
        caso(".pbix diz como virar projeto", c == 1 and "converter.py" in s)
        caso("ver lista medidas e páginas", "Taxa de recuperação" in roda("ver", proj)[1] and "Safras (p03_safras)" in roda("ver", proj)[1] and "Safras por produto (v08_tableex" in roda("ver", proj)[1])
        caso("comando errado sai com código 2", roda("nada")[0] == 2)
        pbip = next(proj.glob("*.pbip"))
        grito = proj / "PROJETO.PBIP"
        grito.write_bytes(pbip.read_bytes())
        caso("o .PBIP em maiúsculas serve para ver, propor e migrar", roda("ver", grito)[0] == 0 and roda("propor", grito, py, "--nome", "maiusculo")[0] == 0 and len(M.L.ler(str(grito))["relatorio"]["paginas"]) == len(M.L.ler(str(pbip))["relatorio"]["paginas"]) > 0)
        caso("a proposta feita pelo .PBIP também se aplica e se desfaz", roda("aplicar", "maiusculo", "--aprovado-por", "Ana")[0] == 0 and roda("desfazer", "maiusculo")[0] == 0)
    M.PROPOSTAS, M.regressao = guarda, regredir
    import aprovador
    caso("quem aprova é uma pessoa", aprovador.testar() == 0)
    caso("o exemplo do Git é o que o código gera", all((M.EXEMPLO / k).exists() and (M.EXEMPLO / k).read_text(encoding="utf-8") == v for k, v in M.saidas_exemplo().items()))
    falhas = [n for n, ok in casos if not ok]
    print(f"{len(casos) - len(falhas)}/{len(casos)} testes passaram")
    return not falhas


if __name__ == "__main__":
    sys.exit(0 if testar() else 1)

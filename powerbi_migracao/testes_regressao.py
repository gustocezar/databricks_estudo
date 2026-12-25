#!/usr/bin/env python3
"""Casos sem rede da regressão do Power BI: python3 powerbi_migracao/testes_regressao.py testar"""
from __future__ import annotations

import contextlib
import datetime as dt
import io
import os
import pathlib
import sys
import tempfile

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import mudar as M  # noqa: E402
import regressao as R  # noqa: E402

HOJE, N = dt.date(2026, 12, 23), 800
MOD, NEG, DIR = "pos_venda.SemanticModel", "pos_venda_negocio.Report", "pos_venda_diretoria.Report"
CARTEIRA = f"{MOD}/definition/tables/Carteira diária.tmdl"
TICKET = {"acao": "alterar", "nome": "Ticket médio da pendência", "formula": "DIVIDE ( [Saldo em aberto] - [Multa e juros em aberto], [Pendências em aberto] )"}


def testar() -> bool:
    try:
        import duckdb  # noqa: F401
    except ImportError:
        print("regressão: sem o DuckDB, nenhum caso rodou (bootstrap.py instalar)")
        return os.environ.get("GITHUB_ACTIONS") != "true"
    casos, antes = [], M.carregar(M.PROJETO_EXEMPLO)
    # só o primeiro caso lê o projeto inteiro; os outros, as páginas de que precisam (os mutantes rodam tudo isto muitas vezes)
    inteiro, visual = antes, lambda k: ".Report/definition/pages/" in k and "/visuals/" in k      # noqa: E731
    antes = {k: v for k, v in inteiro.items() if not visual(k) or "/p01_" in k and any(x in k for x in ("/v04_", "/v05_", "/v06_", "/v10_")) or k.startswith(NEG) and "/p03_safras/" in k}
    neg = {k: v for k, v in antes.items() if not k.startswith(DIR)}

    def caso(nome, f):
        try:
            ok = bool(f())
        except Exception as e:  # noqa: BLE001 · o erro inesperado é falha com nome
            ok, nome = False, f"{nome} ({type(e).__name__}: {e})"
        casos.append((nome, ok))
        print(f"{'ok   ' if ok else 'FALHA'} {nome}")

    def troca(arq, k, a, b):
        t = arq[k].decode("utf-8")
        assert a in t, a
        return {**arq, k: t.replace(a, b, 1).encode("utf-8")}

    def pedido(*xs, **k):
        return {"motivo": "caso", **k, "mudancas": list(xs)}

    def roda(depois, ped=None, base=antes):
        return R.comparar_pastas(base, depois, ped, HOJE, N)
    feito = lambda ped, base=neg: roda(M.montar(base, ped)[0], ped, base)      # noqa: E731
    grupos = lambda r: {(x["relatorio"].split("_")[-1][:3], d["medida"], d["grupo"]) for x in r["relatorios"] for d in x["difs"]}      # noqa: E731

    # ---- nada mudou, e o que foi pedido
    igual = roda(inteiro, base=inteiro)
    caso("sem mudança, tudo igual nos dois relatórios", lambda: igual["parecer"] == R.OK and not grupos(igual) and all(x["visuais"] > 30 for x in igual["relatorios"]) and len(igual["relatorios"]) == 2)
    ped = pedido(TICKET, relatorio="pos_venda_diretoria")
    tk = feito(ped, antes)
    caso("a mudança pedida num relatório aparece no outro, com quem depende dela", lambda: grupos(tk) == {("neg", "Ticket médio da pendência", R.PEDIDA), ("neg", "Rótulo ticket", R.LIGADA)} and tk["parecer"] == R.OK)
    caso("o total da tabela também é comparado", lambda: any(d["visual"].endswith("(total)") for x in tk["relatorios"] for d in x["difs"]))
    nova = {"acao": "criar", "tabela": "Safras", "nome": "Medida nova", "formula": "[Valor das parcelas que entraram] - [Valor recuperado da safra]", "formato": "#,0.00", "descricao": "D.", "dono": "t", "fora_das_fichas": "caso",
            "cartao": {"pagina": "Safras"}, "incluir": {"pagina": "Safras", "visual": "Safras por produto"}}
    nv = feito(pedido(nova, relatorio="pos_venda_negocio"))
    caso("medida e cartão novos não mudam número nenhum e saem como novos", lambda: nv["parecer"] == R.OK and not grupos(nv) and any("Medida nova" in v for x in nv["relatorios"] for v in x["novos"]))
    rn = feito(pedido({"acao": "renomear", "nome": "Ticket médio da pendência", "novo_nome": "Valor médio por pendência"}))
    caso("renomear não muda número, e a medida não consta como sumida", lambda: rn["parecer"] == R.OK and not grupos(rn))

    # ---- o que ninguém pediu
    base = "CALCULATE ( SUM ( 'Carteira diária'[saldo_acima_60_dias] )"
    escondida = troca(M.montar(antes, ped)[0], CARTEIRA, base, "0.5 * " + base)
    ruim = roda(escondida, ped)
    caso("fórmula mudada fora do pedido reprova, nos dois relatórios", lambda: ruim["parecer"] == R.REPROVADA and {g[0] for g in grupos(ruim) if g[2] == R.SOLTA} == {"neg", "dir"})
    caso("o que foi pedido continua separado do que não foi", lambda: ("neg", "Ticket médio da pendência", R.PEDIDA) in grupos(ruim))
    livre = roda({k: v for k, v in escondida.items() if k in neg}, base=neg)
    caso("com duas pastas, sem pedido, as fórmulas diferentes são listadas para a pessoa", lambda: livre["parecer"] == R.OK and livre["pedidas"] == ["Saldo acima de 60 dias", "Ticket médio da pendência"]
         and "Fórmulas diferentes entre as duas pastas:** Saldo acima de 60 dias" in R.documento(livre) and "foi pedido" not in R.documento(livre))
    cartao = next(k for k in antes if "/v05_card/visual.json" in k and k.startswith(NEG))
    outro = roda(troca(neg, cartao, "Multa e juros em aberto", "Pendências em aberto"), base=neg)
    caso("visual que passou a mostrar outra medida reprova", lambda: outro["parecer"] == R.REPROVADA)
    sem = roda({k: v for k, v in neg.items() if "/v05_card/" not in k}, base=neg)
    caso("visual que sumiu reprova", lambda: sem["parecer"] == R.REPROVADA and any(d["depois"] == "sumiu" for x in sem["relatorios"] for d in x["difs"]))
    so_um = roda(neg)
    caso("relatório que sumiu reprova", lambda: so_um["parecer"] == R.REPROVADA)

    # ---- o que não dá para comparar nunca passa como conferido
    tipo = roda(troca(antes, CARTEIRA, "dataType: double", "dataType: string") if b"dataType: double" in antes[CARTEIRA] else troca(antes, CARTEIRA, "dataType: decimal", "dataType: string"))
    caso("coluna com outro tipo não é comparada, e o parecer não aprova", lambda: tipo["parecer"] == R.SEM_PROVA and R.codigo(tipo) == 1 and all("colunas do modelo" in x["erro"] for x in tipo["relatorios"]))
    dificil = pedido({**TICKET, "formula": "RANKX ( ALLSELECTED ( 'Produto' ), [Saldo em aberto] )"}, relatorio="pos_venda_negocio")
    dif = feito(dificil)
    caso("fórmula que o tradutor não faz sai como não comparada, e parcial", lambda: dif["parecer"] == R.PARCIAL and any(f["toca"] for x in dif["relatorios"] for f in x["fora"]) and "Usa a medida que mudou" in R.documento(dif))
    quebra = troca(M.montar(neg, pedido(TICKET, relatorio="pos_venda_negocio"))[0], CARTEIRA, base, "RANKX ( ALLSELECTED ( 'Produto' ), [Saldo em aberto] ) + 0 * " + base)
    qb = roda(quebra, pedido(TICKET, relatorio="pos_venda_negocio"), neg)
    caso("fórmula trocada sem pedido, que não dá mais para calcular, reprova", lambda: qb["parecer"] == R.REPROVADA and R.codigo(qb) == 1 and any(d["antes"] == "calculava" for x in qb["relatorios"] for d in x["difs"]))
    caso("renomear junto com outra mudança não vira fórmula trocada", lambda: not R._intrusas({"tabelas": {"T": {"medidas": {"A": {"dax": "1"}, "B": {"dax": "[A] * 2"}}}}}, {"tabelas": {"T": {"medidas": {"Z": {"dax": "1"}, "B": {"dax": "[Z] * 2"}}}}}, set(), {"A": "Z"}))
    some = feito(pedido({"acao": "alterar", "nome": "Eventos duplicados", "formula": "2 * SUM ( 'Qualidade'[eventos_duplicados] )"}, relatorio="pos_venda_negocio"))
    na_tela = any(b"Eventos duplicados" in v for k, v in antes.items() if ".Report/" in k)
    caso("medida mudada que nenhum visual mostra é avisada", lambda: not na_tela and any("não aparece em nenhum visual" in a for a in some["avisos"]))
    mesma = feito(pedido({**TICKET, "formula": "DIVIDE ( [Saldo em aberto] + 0, [Pendências em aberto] )"}, relatorio="pos_venda_negocio"))
    caso("fórmula mudada sem efeito no número é avisada", lambda: any("nenhum número mudou" in a for a in mesma["avisos"]))

    # ---- a comparação, sozinha
    def lado(*linhas, medidas=("A", "B"), chaves=("P",)):
        return {("p", "v", "dataset"): {"titulo": "V", "filtros": [], "chaves": list(chaves), "medidas": {(m, 1): (m, True) for m in medidas},
                                        "linhas": [((c,), {(m, 1): v for m, v in zip(medidas, vs)}) for c, *vs in linhas]}}
    comp = lambda a, b, g=None, novas=(): R.comparar(a, b, g or {}, set(novas))      # noqa: E731
    um = lado(("x", 1.0, 2.0), ("y", 3.0, 4.0))
    caso("a ordem das linhas não é mudança", lambda: not comp(um, lado(("y", 3.0, 4.0), ("x", 1.0, 2.0)))[0])
    caso("vazio que vira zero é mudança", lambda: comp(lado(("x", None, 2.0)), lado(("x", 0, 2.0)))[0])
    caso("ruído de arredondamento não é mudança; um centavo é", lambda: R.iguais(0.1 + 0.2, 0.3) and not R.iguais(1_000_000.00, 1_000_000.01))
    caso("linha que some sem motivo não tem explicação", lambda: [d["grupo"] for d in comp(um, lado(("x", 1.0, 2.0)))[0]] == [R.SOLTA])
    so_a, corta = lado(("x", 1.0, 2.0), ("y", 3.0, None)), lambda v: {k: {**x, "corta": True} for k, x in v.items()}      # noqa: E731
    caso("linha que some num visual com a medida mudada é consequência", lambda: [d["grupo"] for d in comp(so_a, lado(("x", 1.0, 2.0)), {"A": R.PEDIDA})[0]] == [R.LIGADA])
    caso("linha que some levando o número de quem não mudou não tem explicação", lambda: [d["grupo"] for d in comp(um, lado(("x", 1.0, 2.0)), {"A": R.PEDIDA})[0]] == [R.SOLTA])
    caso("visual que filtra pela medida mudada pode perder a linha inteira", lambda: [d["grupo"] for d in comp(corta(um), corta(lado(("x", 1.0, 2.0))), {"A": R.PEDIDA})[0]] == [R.LIGADA])
    caso("medida que some do visual não tem explicação", lambda: [d["depois"] for d in comp(um, lado(("x", 1.0), ("y", 3.0), medidas=("A",)))[0]] == ["sumiu do visual"])
    caso("eixo trocado não tem explicação", lambda: [d["medida"] for d in comp(um, lado(("x", 1.0, 2.0), ("y", 3.0, 4.0), chaves=("Q",)))[0]] == ["os campos ou os filtros"])
    nada = comp(lado(("x", None, None)), lado(("x", None, None)))[1]
    caso("visual sem nenhum valor não conta como comparado", lambda: nada["visuais"] == 0 and nada["vazios"] == ["V"])

    # ---- o comando
    guarda, hoje = M.PROPOSTAS, R.LINHAS
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t)
        M.PROPOSTAS = t / "m"
        M.gravar(t / "a", antes)
        M.gravar(t / "b", neg)
        (t / "p.yml").write_text(yaml.safe_dump(ped, allow_unicode=True), encoding="utf-8")

        def cmd(*a):
            s = io.StringIO()
            with contextlib.redirect_stdout(s):
                c = M.main([str(x) for x in a])
            return c, s.getvalue()
        cmd("propor", t / "a", t / "p.yml", "--nome", "boa")
        c, s = cmd("regressao", "boa")
        doc = M.PROPOSTAS / "boa" / "REGRESSAO.md"
        caso("o comando grava o documento na proposta e não toca no projeto", lambda: c == 0 and "regressão ok" in s and "dado fictício" in doc.read_text(encoding="utf-8") and M.carregar(t / "a") == antes)
        caso("a proposta continua conferindo depois da regressão", lambda: cmd("conferir", "boa")[0] == 0)
        c2, s2 = cmd("regressao", t / "a", t / "b")
        caso("mudança sem explicação sai com código 1", lambda: c2 == 1 and "reprovada" in s2)
        alvo = M.PROPOSTAS / "boa" / "depois" / CARTEIRA
        alvo.write_bytes(alvo.read_bytes().replace(base.encode(), b"0.5 * " + base.encode()))
        doc.unlink()
        caso("proposta mexida à mão é recusada antes da conta", lambda: cmd("regressao", "boa")[0] == 1 and not doc.exists())
    M.PROPOSTAS, R.LINHAS = guarda, hoje
    falhas = [n for n, ok in casos if not ok]
    print(f"{len(casos) - len(falhas)}/{len(casos)} testes da regressão passaram")
    return not falhas


if __name__ == "__main__":
    sys.exit(0 if testar() else 1)

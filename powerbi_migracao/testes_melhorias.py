#!/usr/bin/env python3
"""Casos sem rede das melhorias do assessment: python3 powerbi_migracao/testes_melhorias.py testar"""
from __future__ import annotations

import contextlib
import copy
import io
import json
import pathlib
import re
import sys
import tempfile

import yaml

AQUI = pathlib.Path(__file__).resolve().parent
for p in (AQUI, AQUI.parent / "governanca"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import assessment as A  # noqa: E402
import leitor as L  # noqa: E402
import melhorias as ME  # noqa: E402
import migrar as M  # noqa: E402
import mudar as MU  # noqa: E402

CARTEIRA = "pos_venda.SemanticModel/definition/tables/Carteira diária.tmdl"


def testar() -> bool:
    casos = []

    def caso(nome, f):
        try:
            ok = bool(f())
        except (Exception, SystemExit) as e:  # noqa: BLE001 · o erro inesperado é falha com nome
            ok, nome = False, f"{nome} ({type(e).__name__}: {e})"
        casos.append((nome, ok))
        print(f"{'ok   ' if ok else 'FALHA'} {nome}")

    def recusa(f, trecho):
        try:
            f()
        except SystemExit as e:
            return trecho in str(e)
        return False
    base = L.ler_pbip(MU.PROJETO_EXEMPLO / "pos_venda_negocio.Report")
    ts = base["modelo"]["tabelas"]
    dona, saldo = next((t, x["medidas"]["Saldo em aberto"]) for t, x in ts.items() if "Saldo em aberto" in x["medidas"])
    for n in ("Saldo B", "Saldo C"):
        ts[dona]["medidas"][n] = {**copy.deepcopy(saldo), "descricao": ""}
    relogio = [0]

    def hora():
        relogio[0] += 1
        return f"2026-12-23T10:{relogio[0] // 60:02d}:{relogio[0] % 60:02d}"
    guarda, ME._agora = ME._agora, hora

    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t)

        def ler(pasta, inv, uc=None, etapa="leitura"):
            """O que `tudo` (ou `linhagem`) faz com a pasta: assessment, evento e a lista."""
            pasta.mkdir(exist_ok=True)
            (pasta / "catalogo_uc.json").unlink(missing_ok=True)
            if uc:
                (pasta / "catalogo_uc.json").write_text(json.dumps(uc), encoding="utf-8")
            A.gravar(pasta, inv, None)
            with (pasta / "eventos.jsonl").open("a", encoding="utf-8") as f:
                f.write(json.dumps({"quando": hora(), "etapa": etapa, "resultado": "ok"}) + "\n")
            return ME.atualizar(pasta)

        def nova(nome, inv=base):
            ler(t / nome, inv)
            return t / nome
        est = lambda p, i: {r["estado"]: r["itens"] for r in ME.situacao(p) if r["id"] == i}      # noqa: E731

        def sem(*nomes):
            inv = copy.deepcopy(base)
            for n in nomes:
                inv["modelo"]["tabelas"][dona]["medidas"].pop(n)
            return inv
        # ---- o que chega do assessment
        p = nova("a")
        a = json.loads((p / "assessment.json").read_text(encoding="utf-8"))
        fontes = (AQUI / "assessment.py").read_text(encoding="utf-8") + (AQUI / "catalogo_uc.py").read_text(encoding="utf-8")
        ids = set(re.findall(r'(?:mel|o\.append\()\(?"([a-z][a-z-]+)", ', fontes))
        caso("todo achado do assessment tem dono e prova definidos, e nenhum sobra", lambda: ids == set(ME.TIPOS) and all(x["itens"] for x in a["melhorias"] + a["se_ficar"]))
        caso("sem decisão, tudo fica a decidir", lambda: {r["estado"] for r in ME.situacao(p)} == {ME.DECIDIR})
        caso("fórmula repetida lista as três medidas", lambda: est(p, "formula-repetida") == {ME.DECIDIR: ["Saldo B", "Saldo C", "Saldo em aberto"]})
        so_repassa = copy.deepcopy(base)
        for n in ("Saldo B", "Saldo C"):
            so_repassa["modelo"]["tabelas"][dona]["medidas"][n]["dax"] = "[Saldo em aberto]"
        caso("medida que só lê de outra não é fórmula repetida", lambda: not any(x["id"] == "formula-repetida" for x in A.melhorias(so_repassa, A.avaliar(so_repassa))))

        # ---- decidir
        caso("agente não aprova", lambda: recusa(lambda: ME.decidir(p, "aprovar", ["sem-descricao"], "Claude"), "nome da pessoa"))
        caso("sem nome, não aprova", lambda: recusa(lambda: ME.decidir(p, "aprovar", ["sem-descricao"], None), "nome da pessoa"))
        caso("recusar pede o motivo", lambda: recusa(lambda: ME.decidir(p, "recusar", ["indicador-sem-uso"], "Ana"), "--motivo"))
        caso("item que não está na leitura não se aprova", lambda: recusa(lambda: ME.decidir(p, "aprovar", ["formula-repetida"], "Ana", ["Outra"]), "não está na leitura"))
        caso("melhoria que não existe é recusada", lambda: recusa(lambda: ME.decidir(p, "aprovar", ["nada"], "Ana"), "não achei"))
        caso("feita sem aprovação é recusada", lambda: recusa(lambda: ME.decidir(p, "feita", ["sem-descricao"], "Ana", evidencia="x"), "aprovado") and not (p / ME.DECISOES).exists())
        ME.decidir(p, "aprovar", ["formula-repetida"], "Ana", ["Saldo B"])
        caso("aprovar parte deixa o resto a decidir", lambda: est(p, "formula-repetida") == {ME.FAZER: ["Saldo B"], ME.DECIDIR: ["Saldo C", "Saldo em aberto"]})
        ME.decidir(p, "recusar", ["formula-repetida"], "Ana", ["Saldo C"], motivo="outra área usa")
        ME.decidir(p, "aprovar", ["formula-repetida"], "Bia")
        caso("aprovar sem dizer os itens não passa por cima do que foi recusado", lambda: est(p, "formula-repetida")[ME.RECUSADA] == ["Saldo C"])
        caso("toda decisão fica escrita, com nome e hora", lambda: [(d["decisao"], d["por"]) for d in ME.ler(p)] == [("aprovada", "Ana"), ("recusada", "Ana"), ("aprovada", "Bia")] and all(d["em"] for d in ME.ler(p)))

        # ---- fazer e reler
        caso("feita pede evidência", lambda: recusa(lambda: ME.decidir(p, "feita", ["formula-repetida"], "Ana"), "--evidencia"))
        ME.decidir(p, "feita", ["formula-repetida"], "Ana", ["Saldo B"], evidencia="commit 1")
        caso("feita não vira resolvida antes da releitura", lambda: est(p, "formula-repetida")[ME.RELER] == ["Saldo B"])
        ler(p, base)
        caso("feita que a releitura ainda mostra volta, com aviso", lambda: est(p, "formula-repetida")[ME.VOLTOU] == ["Saldo B"])
        vazio = {**copy.deepcopy(base), "modelo": {**copy.deepcopy(base["modelo"]), "tabelas": {}, "relacoes": []}}
        ler(p, vazio)
        caso("releitura sem o modelo não resolve nada", lambda: not {ME.RESOLVIDA, ME.SUMIU} & {r["estado"] for r in ME.situacao(p)} and "Saldo B" in est(p, "formula-repetida")[ME.NAO_LIDA])
        ler(p, sem("Saldo B"))
        caso("sumiu da releitura completa: resolvida", lambda: est(p, "formula-repetida")[ME.RESOLVIDA] == ["Saldo B"])
        q = nova("b")
        ler(q, sem("Saldo B"))
        caso("o que some sem ninguém ter decidido aparece", lambda: "Saldo B" in est(q, "formula-repetida")[ME.SUMIU])
        q = nova("c", sem("Saldo C"))
        ME.decidir(q, "aprovar", ["formula-repetida"], "Ana")
        ler(q, base)
        novo = next(r for r in ME.situacao(q) if r["id"] == "formula-repetida" and r["estado"] == ME.DECIDIR)
        caso("item novo depois da aprovação volta a pedir decisão", lambda: novo["itens"] == ["Saldo C"] and novo["itens_novos"] and "novos desde a decisão" in (q / ME.DOC).read_text(encoding="utf-8"))
        ME.decidir(q, "aprovar", ["ficha-de-kpi"], "Ana")
        ME.decidir(q, "feita", ["ficha-de-kpi"], "Ana", evidencia="fichas 1 a 30")
        ler(q, base)
        caso("o que a origem não prova fica como dito, não como resolvido", lambda: set(est(q, "ficha-de-kpi")) == {ME.DECLARADA})
        ME.decidir(q, "aprovar", ["indicador-complexo"], "Ana")
        ME.decidir(q, "feita", ["indicador-complexo"], "Ana", evidencia="view nova", no_novo=True)
        ler(q, base)
        caso("resolvida só no relatório novo não acusa a origem", lambda: set(est(q, "indicador-complexo")) == {ME.DECLARADA})

        # ---- catálogo
        obj = lambda **k: {"achado": True, "tipo": "TABLE", "erro": None, "linhagem_erro": None, "niveis": [["c.gold.x"]], "contrato": None, "descrito": True, "sem_descricao": [], "pessoal_sem_tag": [], **k}      # noqa: E731
        uc = lambda **k: {"objetos": {"c.gold.x": obj(**k)}, "tabelas": {"X": {"objetos": ["c.gold.x"], "ausentes": [], "ausencia_duvidosa": False}}, "outras": {}, "indicadores": []}      # noqa: E731
        q = nova("d")
        ler(q, base, uc(), "catalogo")
        ME.decidir(q, "aprovar", ["uc-sem-contrato"], "Ana")
        ler(q, base)
        caso("catálogo não lido desta vez não resolve", lambda: set(est(q, "uc-sem-contrato")) == {ME.NAO_LIDA})
        ler(q, base, uc(achado=False, erro="sem permissão"), "catalogo")
        caso("objeto que perdeu a permissão não conta como resolvido", lambda: set(est(q, "uc-sem-contrato")) == {ME.NAO_LIDA})
        ler(q, base, uc(contrato="contratos/x.yml"), "catalogo")
        caso("com o contrato no catálogo, resolvida", lambda: set(est(q, "uc-sem-contrato")) == {ME.RESOLVIDA})

        # ---- arquivo mexido à mão
        f = q / ME.DECISOES
        certo = f.read_text(encoding="utf-8")
        f.write_text(certo.replace("por: Ana", "por: agente"), encoding="utf-8")
        caso("decisão assinada pelo agente no arquivo é recusada", lambda: recusa(lambda: ME.situacao(q), "nome da pessoa"))
        f.write_text(certo.replace("decisao: aprovada", "decisao: feita\n  evidencia: x"), encoding="utf-8")
        caso("feita sem aprovação no arquivo é recusada", lambda: recusa(lambda: ME.situacao(q), "sem ter sido aprovada"))

        # ---- do rascunho até a releitura, com o projeto de verdade
        arq = {k: v for k, v in MU.carregar(MU.PROJETO_EXEMPLO).items() if "pos_venda_diretoria" not in k}
        txt = arq[CARTEIRA].decode("utf-8")
        bloco = re.search(r"\tmeasure 'Saldo em aberto' =.*?(?=\n\t(?:///|measure|column|partition))", txt, re.S)[0]
        copia = re.sub(r"\n\t\tlineageTag: \S+", "\n\t\tlineageTag: 00000000-0000-4000-8000-000000000001", bloco.replace("'Saldo em aberto'", "'Saldo repetido'", 1))
        arq[CARTEIRA] = txt.replace(bloco, bloco + "\n\n" + copia, 1).encode("utf-8")
        MU.gravar(t / "proj", arq)
        saida, props, M.SAIDA, MU.PROPOSTAS = M.SAIDA, MU.PROPOSTAS, t / "saida", t / "mudancas"
        raiz, M.RAIZ = M.RAIZ, t

        def cmd(modulo, *args):
            s = io.StringIO()
            with contextlib.redirect_stdout(s):
                try:
                    c = modulo.main([str(x) for x in args])
                except SystemExit as e:
                    c = e.code if isinstance(e.code, int) else 1
                    s.write(str(e))
            return c, s.getvalue()
        try:
            cmd(M, "tudo", t / "proj" / "pos_venda_negocio.pbip", "--nome", "r")
            r = t / "saida" / "r"
            caso("ler o relatório já cria a lista", lambda: (r / ME.DOC).exists())
            caso("sem nada aprovado, não há rascunho", lambda: cmd(M, "melhorias", "r", "pedido")[0] == 1 and not (r / ME.PEDIDO).exists())
            caso("opção sem ação é recusada", lambda: cmd(M, "melhorias", "r", "--por", "Ana")[0] == 1)
            c, s = cmd(M, "melhorias", "r", "aprovar", "formula-repetida", "--por", "Ana")
            caso("o comando aprova e diz o próximo passo", lambda: c == 0 and "aprovada: formula-repetida, 2 item(ns), por Ana" in s and "NEXT=" in s)
            cmd(M, "melhorias", "r", "pedido")
            ped = yaml.safe_load((r / ME.PEDIDO).read_text(encoding="utf-8"))
            caso("o rascunho mantém a medida que o relatório usa e aponta a outra para ela", lambda: ped["mudancas"] == [{"acao": "alterar", "nome": "Saldo repetido", "formula": "[Saldo em aberto]"}])
            caso("o rascunho não apaga o que a pessoa já escreveu", lambda: cmd(M, "melhorias", "r", "pedido")[0] == 1)
            c1, _ = cmd(MU, "propor", t / "proj", r / ME.PEDIDO, "--nome", "m")
            c2, reg = cmd(MU, "regressao", "m")
            c3, _ = cmd(MU, "aplicar", "m", "--aprovado-por", "Ana")
            caso("o mudar.py aceita o rascunho, e a regressão não acha número mudado", lambda: (c1, c2, c3) == (0, 0, 0) and "0 mudança(s) pedida(s), 0 por consequência, 0 sem explicação" in reg)
            cmd(M, "tudo", t / "proj" / "pos_venda_negocio.pbip", "--nome", "r")
            caso("reler a origem fecha a melhoria sozinha", lambda: est(r, "formula-repetida") == {ME.RESOLVIDA: ["Saldo em aberto", "Saldo repetido"]})
            (r / ME.PEDIDO).unlink()
            alvo = next(x for x in est(r, "sem-descricao")[ME.DECIDIR])
            cmd(M, "melhorias", "r", "aprovar", "sem-descricao", "--por", "Ana", "--itens", alvo)
            cmd(M, "melhorias", "r", "feita", "sem-descricao", "--por", "Ana", "--evidencia", "x")
            ev = [json.loads(x) for x in (r / "eventos.jsonl").read_text(encoding="utf-8").splitlines()]
            (r / "eventos.jsonl").write_text("".join(json.dumps({**e, "quando": "2027-01-01T00:00:00"}) + "\n" for e in ev), encoding="utf-8")
            c, s = cmd(M, "melhorias", "r")
            caso("dita feita que a leitura ainda mostra sai com código 1", lambda: c == 1 and "ATENÇÃO" in s)
        finally:
            M.SAIDA, MU.PROPOSTAS, M.RAIZ = saida, props, raiz

        # ---- texto que depende de gente
        inv = copy.deepcopy(base)
        q = nova("e", inv)
        (q / "inventario.json").write_text(json.dumps(inv, default=str), encoding="utf-8")
        ME.decidir(q, "aprovar", ["sem-descricao"], "Ana")
        ped = yaml.safe_load(ME.pedido(q)[0].read_text(encoding="utf-8"))
        caso("descrição que falta sai vazia no rascunho, e o mudar.py recusa vazio", lambda: ped["mudancas"] and all(x["descricao"] == "" for x in ped["mudancas"]) and MU.conferir_pedido(ped))
    ME._agora = guarda
    falhas = [n for n, ok in casos if not ok]
    print(f"{len(casos) - len(falhas)}/{len(casos)} testes das melhorias passaram")
    return not falhas


if __name__ == "__main__":
    sys.exit(0 if testar() else 1)

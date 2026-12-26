"""Estúdio: mudar um indicador do Power BI e montar a apresentação, pela tela. Quem faz é powerbi_migracao/mudar.py e
apresentacao.py; aqui ficam a ponte e as paradas em que a pessoa decide. Nada disto usa o Databricks nem gasta cota.

  python3 paineis_html/estudio_guia.py testar      casos sem rede (CI, pelo estudio.py testar)

A tela nunca escreve no projeto do Power BI sem uma proposta conferida, a regressão refeita na hora e o nome de quem aprovou."""
from __future__ import annotations

import contextlib
import io
import json
import pathlib
import re
import shutil
import sys
import tempfile
import threading
import unicodedata

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import apresentacao as A  # noqa: E402
import estudio_marca as EM  # noqa: E402
import estudio_powerbi as B  # noqa: E402
import converter as C  # noqa: E402
import mudar as M  # noqa: E402
import regressao as R  # noqa: E402

ENSAIO = M.RAIZ / "specs" / ".local" / "powerbi" / "projeto_de_exemplo"      # cópia do projeto fictício, para treinar sem medo
CAMPOS = {"criar": ("tabela", "nome", "formula", "formato", "descricao", "dono", "fora_das_fichas"),
          "alterar": ("nome", "formula", "formato", "descricao"), "renomear": ("nome", "novo_nome")}
MAX_TEXTO, MAX_DIF = 4000, 200
SEM_PROVA = "não avaliada"
TRAVA = threading.Lock()                # dois cliques ao mesmo tempo não escrevem no mesmo projeto
Recusado = B.Recusado


@contextlib.contextmanager
def _claro():
    """A regra que barrou vira uma frase para a pessoa, sem o código dela."""
    try:
        yield
    except M.Barrado as e:
        raise Recusado("Não dá para fazer esta mudança. Nada foi escrito. " + " ".join(f"{a['onde']}: {M.REGRAS[a['codigo']][1]}{' (' + a['detalhe'] + ')' if a['detalhe'] else ''}."
                       for a in e.achados if a["nivel"] == "erro")) from None
    except (M.Erro, C.Erro) as e:
        raise Recusado(str(e)[:400]) from None
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, KeyError) as e:
        raise Recusado(f"Não consegui ler este projeto do Power BI ({type(e).__name__}).") from None


def _texto(corpo, campo, limite=MAX_TEXTO) -> str:
    v = corpo.get(campo)
    if v is None:
        return ""
    if not isinstance(v, str) or len(v) > limite:
        raise Recusado("Um dos textos está longo demais ou não é texto.")
    return v.strip()


def _projeto(corpo) -> pathlib.Path:
    if corpo.get("ensaio") is True:
        if not ENSAIO.exists():
            shutil.copytree(M.PROJETO_EXEMPLO, ENSAIO, ignore=shutil.ignore_patterns(".pbi"))
        return ENSAIO
    p = _texto(corpo, "projeto").strip('"')
    if not p:
        raise Recusado("Escreva a pasta do projeto (.pbip), ou use o projeto de exemplo.")
    p = pathlib.Path(p).expanduser()
    p = p.parent if p.suffix.lower() == ".pbip" else p
    if p.is_dir() and pathlib.Path.home().is_relative_to(p.resolve()):
        raise Recusado("Essa pasta é grande demais. Aponte a pasta onde está só o projeto do Power BI.")
    return p


def ver(corpo) -> dict:
    """O que dá para escolher no projeto: medidas, tabelas, colunas e páginas."""
    p = _projeto(corpo)
    if p.suffix.lower() in (".pbix", ".pbit"):
        return _converter(p, p.name)
    with _claro():
        arq = M.carregar(p)
        if len(M.modelos(arq)) != 1:
            raise Recusado("A pasta tem mais de um modelo. Aponte a pasta de um projeto só, ou peça ao agente: /mudar-powerbi.")
        ts = M.ler_modelo(arq, M.modelos(arq)[0])["tabelas"]
        rel = [{"nome": r.split("/")[-1].removesuffix(".Report"), "paginas": [g["titulo"] for g in M.paginas(arq, r).values()]} for r in M.relatorios(arq)]
    return {"projeto": str(p), "ensaio": p == ENSAIO, "tabelas": sorted(ts), "relatorios": rel,
            "colunas": sorted(f"{t}[{c}]" for t, x in ts.items() for c, d in x["colunas"].items() if not d.get("oculta")),
            "medidas": sorted(({"tabela": t, "nome": n, "formula": d["dax"] or "", "formato": d["formato"] or "", "descricao": d["descricao"] or ""} for t, x in ts.items() for n, d in x["medidas"].items()),
                              key=lambda m: m["nome"].casefold())}


def _converter(caminho, original: str) -> dict:
    """O .pbix ou .pbit vira projeto numa pasta nova, e a tela segue com ele. O original não é tocado."""
    with TRAVA, _claro():
        r = C.converter(caminho, pathlib.Path(original).stem, origem=pathlib.Path(original).name)
    return {**ver({"projeto": r["projeto"]}), "conversao": {k: r[k] for k in ("paginas", "tabelas", "medidas", "relacoes", "fora", "antigo")}}


def enviar(fluxo, tamanho: int, ext: str, nome: str) -> dict:
    with B.recebido(fluxo, tamanho, ext) as f:
        return _converter(f, pathlib.PurePath(nome).name or "relatorio")


def _pedido(corpo) -> dict:
    acao = corpo.get("acao")
    if acao not in CAMPOS:
        raise Recusado("Escolha o que fazer: criar, mudar ou renomear.")
    x = {"acao": acao, **{k: v for k in CAMPOS[acao] if (v := _texto(corpo, k))}}
    ped = {"motivo": _texto(corpo, "motivo", 300), "mudancas": [x]}
    onde = corpo.get("onde") or {}
    if not isinstance(onde, dict):
        raise Recusado("Não entendi onde mostrar o indicador.")
    if acao == "criar" and onde.get("pagina"):
        g = {"pagina": _texto(onde, "pagina"), "titulo": _texto(onde, "titulo") or x.get("nome", "")}
        if onde.get("tipo") == "cartao":
            x["cartao"] = g
        else:
            x["grafico"] = {**g, "tipo": _texto(onde, "tipo"), "por": _texto(onde, "por")}
        ped["relatorio"] = _texto(onde, "relatorio")
    if not ped["motivo"]:
        raise Recusado("Diga por que a mudança é necessária. Quem aprovar vai ler isso.")
    return ped


def _nome_livre(ped) -> str:
    x = ped["mudancas"][0]
    s = unicodedata.normalize("NFKD", f"{x['acao']} {x.get('nome', '')}").encode("ascii", "ignore").decode().lower()
    base = re.sub(r"[^a-z0-9]+", "_", s).strip("_")[:50] or "mudanca"
    nome, k = base, 1
    while (M.PROPOSTAS / nome).exists():
        k += 1
        nome = f"{base}_{k}"
    return nome


def _regredir(saida) -> dict:
    """O que mais muda nos números. Sem o motor de contas, sai como não avaliada, e nunca como aprovada."""
    try:
        r = M.regressao(saida)
    except M.Erro as e:
        if "DuckDB" not in str(e):
            raise
        return {"parecer": SEM_PROVA, "porque": [str(e)], "visuais": 0, "iguais": 0, "difs": [], "avisos": []}
    ds = [{k: R._v(d[k]) if k in ("antes", "depois") else d[k] for k in ("visual", "medida", "grupo", "antes", "depois")} for x in r["relatorios"] for d in x["difs"]]
    porque = [m for x in r["relatorios"] for m in x["modelo"]] + [f"{x['relatorio']}: {x['erro']}" for x in r["relatorios"] if x["erro"]]
    porque += [f"{f['visual']}: {f['motivo']}" for x in r["relatorios"] for f in x["fora"]]
    return {"parecer": r["parecer"], "porque": porque[:MAX_DIF], "visuais": sum(x["visuais"] for x in r["relatorios"]), "iguais": sum(x["iguais"] for x in r["relatorios"]), "difs": ds[:MAX_DIF], "avisos": r["avisos"]}


def _saida(corpo) -> pathlib.Path:
    with _claro():
        n = corpo.get("nome")
        if not isinstance(n, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", n) or not (M.PROPOSTAS / n / "pedido.yml").exists():
            raise Recusado("Não achei esta proposta. Volte à lista e abra de novo.")
        return M.PROPOSTAS / n


def abrir(saida: pathlib.Path) -> dict:
    ped = yaml.safe_load((saida / "pedido.yml").read_text(encoding="utf-8"))
    tela, apr = B._json(saida, "tela.json", {}), B._json(saida, "aprovacao.json")
    return {"nome": saida.name, "motivo": ped["motivo"], "mudancas": ped["mudancas"], "projeto": B._json(saida, "projeto.json", {}).get("projeto", ""), "avisos": tela.get("avisos", []),
            "regressao": tela.get("regressao"), "diferenca": (saida / "mudanca.diff").read_text(encoding="utf-8")[:60_000], "aprovacao": apr and {"por": apr["aprovado_por"], "em": apr["em"]}}


def _anotar(saida, **k):
    (saida / "tela.json").write_text(json.dumps({**B._json(saida, "tela.json", {}), **k}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def propor(corpo) -> dict:
    """Escreve a proposta numa pasta à parte e já compara os números. O projeto não é tocado."""
    p, ped = _projeto(corpo), _pedido(corpo)
    with TRAVA, _claro(), tempfile.TemporaryDirectory() as t:
        f = pathlib.Path(t) / "pedido.yml"
        f.write_text(yaml.safe_dump(ped, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
        saida = M.PROPOSTAS / _nome_livre(ped)
        r = M.propor(p, f, saida)
        _anotar(saida, avisos=[f"{a['onde']}: {M.REGRAS[a['codigo']][1]}{' (' + a['detalhe'] + ')' if a['detalhe'] else ''}" for a in r["avisos"]])
        _anotar(saida, regressao=_regredir(saida))
    return abrir(saida)


def aplicar(corpo) -> dict:
    """A parada: nome de uma pessoa, regressão refeita agora e, se ela não comparou tudo, a ciência de quem aprova."""
    saida, por = _saida(corpo), B.quem(corpo)
    if B._json(saida, "aprovacao.json"):
        raise Recusado("Esta mudança já está no projeto.")
    with TRAVA, _claro():
        r = _regredir(saida)
        _anotar(saida, regressao=r)
        if r["parecer"] == R.REPROVADA:
            raise Recusado("Um número mudou sem ter relação com o pedido. A mudança não pode ser aplicada: refaça o pedido ou chame quem cuida do modelo.")
        if r["parecer"] != R.OK and corpo.get("ciente") is not True:
            raise Recusado("Nem tudo pôde ser comparado. Leia o que ficou de fora e marque que está ciente.")
        M.aplicar(saida, por, corpo.get("ciente") is True, r["parecer"])
    return abrir(saida)


def desfazer(corpo) -> dict:
    saida = _saida(corpo)
    if not B._json(saida, "aprovacao.json"):
        raise Recusado("Esta mudança não está no projeto: não há o que desfazer.")
    with TRAVA, _claro():
        M.desfazer(saida)
    return abrir(saida)


def lista() -> dict:
    ps = sorted((p for p in M.PROPOSTAS.iterdir() if (p / "pedido.yml").exists() and (p / "mudanca.diff").exists()), key=lambda p: (p / "pedido.yml").stat().st_mtime, reverse=True) if M.PROPOSTAS.exists() else []
    out = []
    for p in ps[:50]:
        with contextlib.suppress(OSError, ValueError, KeyError, TypeError, yaml.YAMLError):
            x = abrir(p)
            out.append({"nome": x["nome"], "motivo": x["motivo"], "parecer": (x["regressao"] or {}).get("parecer", SEM_PROVA), "aplicada": x["aprovacao"]})
    return {"mudancas": out}


def responder(caminho: str, corpo: dict) -> dict:
    f = {"/api/mudar/lista": lambda c: lista(), "/api/mudar/ver": ver, "/api/mudar/propor": propor, "/api/mudar/abrir": lambda c: abrir(_saida(c)),
         "/api/mudar/aplicar": aplicar, "/api/mudar/desfazer": desfazer}[caminho]
    return f(corpo)


# ---------- apresentação ----------

def _numero(v: str) -> float:
    """1.234,5 ou 30%: como a pessoa escreve. Percentual vira fração."""
    n = v.replace("R$", "").replace(" ", "")
    if not re.fullmatch(r"-?(\d{1,3}(\.\d{3})+|\d+)(,\d+)?%?", n):
        raise Recusado("Escreva a meta como aparece no painel, por exemplo 1.234,56 ou 30%.")
    x = float(n.rstrip("%").replace(".", "").replace(",", "."))
    return x / 100 if n.endswith("%") else x


def apresentar(caminho: str, corpo: dict, spec: dict, dados: dict) -> dict:
    """opcoes: modelos, indicadores e a sugestão. montar: o HTML do modelo, com os mesmos números do painel."""
    with EM.vestir(None):                       # as cores são as do projeto; a marca enviada ainda não entra na apresentação
        if caminho == "/api/apresentacao/opcoes":
            try:
                inds = A.candidatos(spec, dados)
            except A.Recusa as e:
                raise Recusado(f"Não dá para sugerir uma apresentação com estes números: {e}") from None
            s = {m: A.sugestao(inds, f) for m, f in (("conquista", True), ("alerta", False))}
            return {"modelos": [[k, n, para] for k, (n, para) in A.MODELOS.items()], "indicadores": [{"id": i["id"], "nome": i["nome"], "situacao": f"{A.mov(i)} · {A.juizo(i)}"} for i in inds],
                    "sugestao": {m: x and x["id"] for m, x in s.items()}}
        modelo, op = corpo.get("modelo"), {}
        if modelo not in A.MODELOS:
            raise Recusado("Escolha o tipo de apresentação.")
        if modelo in ("conquista", "alerta"):
            op = {k: v for k in ("indicador", "mensagem", "fonte_meta") if (v := _texto(corpo, k, 300))}
            if m := _texto(corpo, "meta", 30):
                op["meta"] = _numero(m)
                if not op.get("fonte_meta"):
                    raise Recusado("Diga de onde veio a meta. Sem a fonte, ela não entra na apresentação.")
        try:
            return {"nome": A.MODELOS[modelo][0], "html": A.montar(spec, dados, modelo, op)}
        except A.Recusa as e:
            raise Recusado(f"Esta apresentação não se sustenta com estes números: {e}") from None


# ---------- testes ----------

def testar(caso):
    import importlib.util
    global ENSAIO
    antes = ENSAIO, M.PROPOSTAS, C.PROJETOS

    def recusa(f, *a):
        try:
            f(*a)
        except Recusado as e:
            return str(e)
        return ""
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t)
        ENSAIO, M.PROPOSTAS, C.PROJETOS = t / "ensaio", t / "mudancas", t / "projetos"
        try:
            v = responder("/api/mudar/ver", {"ensaio": True})
            caso("mudar: o treino usa uma cópia do projeto fictício, com medidas, tabelas e páginas para escolher", v["ensaio"] and ENSAIO.exists() and v["medidas"] and v["colunas"] and all(r["paginas"] for r in v["relatorios"]))
            caso("mudar: sem projeto, pasta que não existe e pasta pessoal inteira são recusadas", "pasta" in recusa(ver, {}) and "não achei" in recusa(ver, {"projeto": str(t / "nada")}) and "grande demais" in recusa(ver, {"projeto": "~"}))
            (t / "MEU.PBIP").write_text("{}", encoding="utf-8")
            caso("mudar: o arquivo com a extensão em maiúsculas também leva à pasta do projeto", _projeto({"projeto": str(t / "MEU.PBIP")}) == t)
            ped = {"ensaio": True, "acao": "alterar", "nome": "Taxa de recuperação", "descricao": "Pagas divididas pelas que entraram.", "motivo": "Texto mais claro"}
            caso("mudar: sem motivo ou com ação desconhecida, não há proposta", "por que" in recusa(propor, {**ped, "motivo": " "}) and "Escolha" in recusa(propor, {**ped, "acao": "apagar"}) and not M.PROPOSTAS.exists())
            r = recusa(propor, {**ped, "formula": "[Não existe] / 2"})
            caso("mudar: a regra que barra vira frase, sem código, e nada fica escrito", "Nada foi escrito" in r and "não existe" in r and not re.search(r"M\d\d", r) and not M.PROPOSTAS.exists())
            base = M.carregar(ENSAIO)
            x = propor(ped)
            tem = bool(importlib.util.find_spec("duckdb"))
            caso("mudar: a proposta não toca no projeto e já vem com a comparação dos números", M.carregar(ENSAIO) == base and x["aprovacao"] is None and x["diferenca"] and x["regressao"]["parecer"] != R.REPROVADA and (not tem or x["regressao"]["visuais"] > 0 and not x["regressao"]["difs"]))
            n, ok = {"nome": x["nome"]}, {"nome": x["nome"], "por": "Maria", "ciente": True}
            caso("mudar: aplicar sem nome, ou com o nome do agente, é recusado", all("nome" in recusa(aplicar, {**ok, "por": p}) for p in (None, " ", "agente", "Claude")) and M.carregar(ENSAIO) == base)
            shutil.copytree(M.PROPOSTAS / x["nome"], t / "fora")
            caso("mudar: nome de proposta não vira caminho", all("Não achei" in recusa(abrir_por, c) for c in ({"nome": "../fora"}, {"nome": str(t)}, {})))
            real, simular = M.regressao, lambda parecer: lambda s: {"parecer": parecer, "avisos": [], "relatorios": [{"relatorio": "r", "difs": [], "modelo": [], "erro": "ficou fora", "fora": [], "visuais": 1, "iguais": 1}]}
            try:
                M.regressao = simular(R.REPROVADA)
                caso("mudar: número que mudou sem relação com o pedido impede aplicar, mesmo com ciência", "não pode ser aplicada" in recusa(aplicar, ok) and M.carregar(ENSAIO) == base)
                M.regressao = simular(R.PARCIAL)
                caso("mudar: comparação incompleta pede a ciência de quem aprova", "marque que está ciente" in recusa(aplicar, {**ok, "ciente": "sim"}) and M.carregar(ENSAIO) == base)

                def sem_motor(s):
                    raise M.Erro("falta o DuckDB, que faz as contas nesta máquina")
                M.regressao = sem_motor
                caso("mudar: sem o motor de contas, sai como não avaliada e também pede ciência", _regredir(M.PROPOSTAS / x["nome"])["parecer"] == SEM_PROVA and "ciente" in recusa(aplicar, {**ok, "ciente": False}))
            finally:
                M.regressao = real
            a = aplicar(ok)
            caso("mudar: aplicada, mostra quem aprovou e muda o projeto; de novo, é recusada", a["aprovacao"]["por"] == "Maria" and M.carregar(ENSAIO) != base and "já está" in recusa(aplicar, ok) and lista()["mudancas"][0]["aplicada"]["por"] == "Maria")
            d = desfazer(n)
            caso("mudar: desfazer devolve o projeto ao que era; de novo, é recusado", d["aprovacao"] is None and M.carregar(ENSAIO) == base and "não há" in recusa(desfazer, n))
            novo = {"ensaio": True, "acao": "criar", "tabela": "Safras", "nome": "Valor ainda a receber", "formula": "[Valor das parcelas que entraram] - [Valor recuperado da safra]", "formato": "R$ #,0.00",
                    "descricao": "O que falta receber.", "dono": "time de negócio", "fora_das_fichas": "treino", "motivo": "Treino"}
            c = propor({**novo, "onde": {"relatorio": "pos_venda_negocio", "pagina": "Safras", "tipo": "cartao"}})
            g = propor({**novo, "onde": {"relatorio": "pos_venda_negocio", "pagina": "Safras", "tipo": "barras", "por": "Produto[Produto]"}})
            caso("mudar: criar põe o indicador na página, em cartão ou gráfico, e cada proposta tem o seu nome", "cartao" in c["mudancas"][0] and g["mudancas"][0]["grafico"]["por"] == "Produto[Produto]" and c["nome"] != g["nome"] and "visual.json" in c["diferenca"] and M.carregar(ENSAIO) == base)
            import testes_converter as TC
            pbit = TC.pacote(t / "Vendas de teste.pbit")
            bruto = pbit.read_bytes()
            e = enviar(io.BytesIO(bruto), len(bruto), ".pbit", "../Vendas de teste.pbit")
            caso("mudar: o .pbit enviado vira projeto, com a lista do que veio e do que ficou de fora", e["conversao"]["medidas"] == 2 and e["conversao"].get("fora") == [] and e["relatorios"][0]["paginas"] == ["Resumo"] and pathlib.Path(e["projeto"]) == C.PROJETOS / "vendas_de_teste" / "projeto")
            y = propor({"projeto": e["projeto"], "acao": "alterar", "nome": "Total vendido", "formula": "SUM ( Vendas[valor] ) * 2", "motivo": "teste"})
            caso("mudar: o projeto convertido segue o mesmo caminho até o fim", aplicar({"nome": y["nome"], "por": "Maria", "ciente": True})["aprovacao"]["por"] == "Maria" and (not tem or y["regressao"]["visuais"] == 1))
            v2 = ver({"projeto": str(pbit)})
            caso("mudar: o caminho de um .pbit também converte, sem escrever por cima do que já existe", pathlib.Path(v2["projeto"]).parts[-2:] == ("vendas_de_teste_2", "projeto") and pbit.read_bytes() == bruto)
            magro = TC.pacote(t / "magro.pbix", modelo=None).read_bytes()
            caso("mudar: relatório sem modelo, arquivo cortado e tipo errado são recusados com o que fazer", "Peça ao dono" in recusa(enviar, io.BytesIO(magro), len(magro), ".pbix", "magro.pbix") and "interrompido" in recusa(enviar, io.BytesIO(b"x"), 9, ".pbix", "a")
                 and "Envie" in recusa(enviar, io.BytesIO(b"x"), 1, ".zip", "a") and not (C.PROJETOS / "magro").exists())
            caso("mudar: criar sem a justificativa de ficar fora das fichas é barrado", "ficha" in recusa(propor, {**novo, "fora_das_fichas": ""}))
        finally:
            ENSAIO, M.PROPOSTAS, C.PROJETOS = antes
    spec, dados = A.P.ler(A.P.EXEMPLO)
    o = apresentar("/api/apresentacao/opcoes", {}, spec, dados)
    caso("apresentação: a tela recebe os modelos, os indicadores e a sugestão", len(o["modelos"]) == len(A.MODELOS) and o["indicadores"] and all(s in [i["id"] for i in o["indicadores"]] for s in o["sugestao"].values() if s))
    dup = json.loads(json.dumps(dados))
    ls = dup["datasets"]["ds_recuperacao"]["linhas"]
    ls.append(list(next(x for x in ls if x[:2] == ["2026-12", "boleto"])))
    caso("apresentação: com linha repetida, a tela não sugere e diz a linha", "2026-12 · boleto" in recusa(lambda: apresentar("/api/apresentacao/opcoes", {}, spec, dup)))
    m = lambda **k: apresentar("/api/apresentacao/montar", k, spec, dados)      # noqa: E731
    caso("apresentação: o HTML é o mesmo do comando", m(modelo="executiva")["html"] == A.montar(spec, dados, "executiva", {}))
    caso("apresentação: meta sem fonte, meta ilegível e modelo desconhecido são recusados", "de onde veio" in recusa(lambda: m(modelo="conquista", meta="30%")) and "como aparece" in recusa(lambda: m(modelo="conquista", meta="trinta")) and "Escolha" in recusa(lambda: m(modelo="x")))
    caso("apresentação: a meta se escreve como no Brasil", [_numero(x) for x in ("1.234,5", "30%", "R$ 1.000", "12")] == [1234.5, 0.3, 1000.0, 12.0] and "como aparece" in recusa(_numero, "1.5"))


def abrir_por(corpo):
    return responder("/api/mudar/abrir", corpo)


if __name__ == "__main__":
    if sys.argv[1:] != ["testar"]:
        sys.exit("uso: estudio_guia.py testar (a tela abre com `estudio.py servir`)")
    feitos = []

    def _caso(nome, ok):
        feitos.append(bool(ok))
        print(("ok    " if ok else "FALHA ") + nome)
    with contextlib.redirect_stderr(io.StringIO()):
        testar(_caso)
    print(f"{sum(feitos)} de {len(feitos)} testes da tela guiada passaram")
    sys.exit(0 if all(feitos) else 1)

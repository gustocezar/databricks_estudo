"""Estúdio: trazer um relatório do Power BI (link, arquivo ou pasta com vários). Quem lê, traduz e gera é powerbi_migracao/migrar.py; aqui
fica só a ponte com a tela. Analisar não usa o Databricks. Ligar a origem ao Unity Catalog e comparar com o Power BI usam só a API; buscar os
números usa o warehouse. Os três com a conta de quem entrou."""
from __future__ import annotations

import contextlib
import csv
import io
import json
import pathlib
import re
import sys
import tempfile
import time
import zipfile

PBI = pathlib.Path(__file__).resolve().parent.parent / "powerbi_migracao"
sys.path.insert(0, str(PBI))
import assessment as A  # noqa: E402
import catalogo_uc as C  # noqa: E402
import conexao  # noqa: E402
import desenho as Q  # noqa: E402
import escopo as S  # noqa: E402
import ficticio as F  # noqa: E402
import homologar as H  # noqa: E402
import lote  # noqa: E402
import migrar as M  # noqa: E402
import pacote  # noqa: E402

MAX_ARQUIVO = 300_000_000
MAX_TEXTO = 20_000_000          # exportação do Analisador de desempenho
MAX_ESCOPO = 400_000             # a escolha do que migrar, num relatório grande
MAX_LINHAS = 1_000_000          # volume da simulação pela tela; mais que isso, pelo comando
MAX_ITENS = 300                  # linhas da matriz de validação na tela; a inteira está no HOMOLOGACAO.csv
NUMERO = re.compile(r"-?\s*(?:R\$)?\s*-?[\d.,]{1,30}\s*%?")


GUARDA = 1800                    # segundos que as consultas prontas de uma busca interrompida valem para a tentativa seguinte
_guardadas: dict = {}            # {(relatório, conta): (quando, {sql: resultado})}, só na memória


def _esperando_login(url):
    """O navegador pode não abrir (empresa que bloqueia, sem navegador padrão): o endereço vai para a tela, e a espera se cancela."""
    t = conexao.atual()
    t.checar()
    if url is not None:
        t.link, t.agora = url, "Esperando o seu login na página da Microsoft" if url else ""


M.leitor.esperando_login = _esperando_login


class Recusado(ValueError):
    """Mensagem para a pessoa."""


def _nome(corpo) -> str:
    n = corpo.get("nome")
    if not isinstance(n, str) or not re.search(r"[A-Za-zÀ-ÿ]", n) or len(n) > 60:
        raise Recusado("Dê um apelido curto ao relatório, com letras. Não use o nome real da base.")
    return n.strip()


def _pasta(nome) -> pathlib.Path:
    p = M.SAIDA / Q.apelido(nome)
    if not (p / "plano.json").exists():
        raise Recusado("Analise o relatório antes.")
    return p


def _tabela(md: str) -> list[list[str]]:
    """A tabela de notas da MATRIZ.md em linhas, para a tela montar sem receber HTML."""
    ls = [x for x in md.split("\n| Opção |")[0].splitlines() if x.startswith("| ")]
    return [[c.replace("**", "").strip() for c in x.strip("|").split("|")] for x in ls]


def _json(pasta, f, senao=None):
    return json.loads((pasta / f).read_text(encoding="utf-8")) if (pasta / f).exists() else senao


def _planilha(pasta) -> list[dict]:
    f = pasta / "CONFERENCIA.csv"
    if not f.exists() or not (pasta / "dados.json").exists():      # sem consulta, os números da planilha são de outra leitura
        return []
    with f.open(encoding="utf-8-sig", newline="") as a:
        return list(csv.DictReader(a, delimiter=";"))


def _origem(pasta) -> dict | None:
    """Cada tabela do modelo e de onde ela vem, pelo que o Unity Catalog respondeu."""
    r = C.ler(pasta)
    if not r:
        return None
    ls = []
    for n, tb in r["tabelas"].items():
        for o in tb["objetos"] or [None]:
            u = r["objetos"][o] if o else {"achado": False, "erro": "não reconheci a tabela"}
            ls.append({"tabela": n, "objeto": o or "—", "achado": u["achado"],
                       "tipo": u["tipo"] if u["achado"] else f"não achado: {u['erro']}",
                       "vem": "" if not u["achado"] else f"linhagem não lida: {u['linhagem_erro']}" if u["linhagem_erro"] else C._camadas(u["niveis"][1:]) or "sem origem registrada",
                       "niveis": u["niveis"][1:] if u["achado"] else [],
                       "falta": "" if not u["achado"] else "não conferido (SQL próprio)" if tb["ausentes"] is None else ", ".join(tb["ausentes"]) or "nenhuma",
                       "contrato": "" if not u["achado"] else "sim" if u["contrato"] else "não"})
    return {"quando": r["quando"], "completo": C.completo(r), "outro_workspace": r["mesmo_workspace"] is False, "resumo": C.resumo(r), "tabelas": ls,
            "indicadores": [[i["indicador"], i["metric_view"], i["medida"]] for i in r["indicadores"] if i["usado"]]}


def _homologacao(pasta) -> dict | None:
    h = _json(pasta, "homologacao.json")
    if not h:
        return None
    ordem = {H.REPROVADO: 0, H.NAO_CONFERIDO: 1, H.ACEITO: 2, H.APROVADO: 3, H.INFO: 4}
    its = sorted(h["itens"], key=lambda i: (ordem[i["resultado"]], not i["bloqueia"], i["categoria"]))
    return {**h["resumo"], "total": len(its), "impedem": sum(i["bloqueia"] and i["resultado"] == H.REPROVADO for i in its), "porque": [{"item": i["item"], **i["diagnostico"]} for i in its if i.get("diagnostico") and i["resultado"] == H.REPROVADO],
            "itens": [[i["categoria"], str(i["item"]), str(i["power_bi"]), str(i["databricks"]), i["resultado"], "sim" if i["bloqueia"] else "não", str(i["evidencia"])] for i in its[:MAX_ITENS]]}


def _escopo(pasta) -> dict:
    """A escolha gravada, com tudo o que dá para marcar e os campos para montar um gráfico novo."""
    inv = _json(pasta, "inventario.json")
    erro = ""
    try:
        e = S.validar(S.ler(pasta) or {}, inv)
    except SystemExit as x:                  # o arquivo foi editado à mão e não se lê: a tela mostra o motivo e o ponto de partida
        e, erro = {}, str(x)
    tem, nv = S.menu(inv), e.get("novos") or {}
    nao = {g: [n for n, v in (e.get(g) or {}).items() if not S._sim(v, n)] for g in S.GRUPOS}
    visuais = {p: [] for p in tem["paginas"]}
    for pg, n, _ in S._visuais(inv):
        visuais[pg["titulo"]].append(n)
    ts = inv["modelo"]["tabelas"]
    return {"modo": e.get("modo", "as-is"), "modelo": e.get("modelo", "original"), "modelos": [[k, v] for k, v in S.MODELOS.items()], "tipos": list(S.TIPOS), "paginas": [[p, v] for p, v in visuais.items()],
            "indicadores": tem["indicadores"], "nao": nao, "novos": {"indicadores": nv.get("indicadores") or {}, "visuais": nv.get("visuais") or []},
            "colunas": sorted(f"{t}[{c}]" for t, x in ts.items() for c, d in x["colunas"].items() if not d.get("oculta")), "medidas": sorted(n for x in ts.values() for n in x["medidas"]), "erro": erro}


def escolher(pasta, corpo) -> None:
    """Grava a escolha da tela em escopo.yml e refaz o relatório. A escolha que não serve não apaga nada."""
    e, inv = corpo.get("escopo"), _json(pasta, "inventario.json")
    textos = lambda x: isinstance(x, list) and all(isinstance(i, str) for i in x)          # noqa: E731
    if not isinstance(e, dict) or not isinstance(e.get("nao"), dict) or set(e["nao"]) - set(S.GRUPOS) or not all(map(textos, e["nao"].values())):
        raise Recusado("Não entendi a escolha. Abra o relatório de novo.")
    novo = {"modo": e.get("modo"), "modelo": e.get("modelo"), "novos": e.get("novos") or {}, **{g: {n: "nao" for n in e["nao"].get(g, [])} for g in S.GRUPOS}}
    f = pasta / S.ARQUIVO
    antes = f.read_text(encoding="utf-8") if f.exists() else None
    with _claro("Não consegui aplicar a escolha"):
        try:
            S.aplicar(inv, novo)
            M.grava(f, S.modelo_yml(inv, novo))
            M.reescopo(pasta)
        except (Exception, SystemExit) as x:
            if antes is not None:
                M.grava(f, antes)
            if not isinstance(x, SystemExit):
                raise
            raise Recusado(str(x).replace("escopo.yml: ", "")[:400]) from None


def ficticio(pasta, corpo) -> None:
    """Opcional, para quem não tem a origem: o mesmo relatório com dado inventado, em <pasta>/ficticio/. Não mexe nos números reais."""
    v = corpo.get("linhas")
    if type(v) is not int or not 1000 <= v <= MAX_LINHAS:
        raise Recusado("Escolha um dos volumes da lista.")
    vs = [x for x in (10_000, 100_000, MAX_LINHAS) if x <= v] if corpo.get("simular") is True else []
    with _claro("Não consegui criar os dados fictícios"):
        try:
            F.rodar(pasta, _json(pasta, "inventario.json"), M.ler_decisoes(pasta), linhas=min(v, F.LINHAS), volumes=vs)
        except ImportError:
            raise Recusado("Falta a biblioteca duckdb nesta máquina. Instale com pip install duckdb, ou peça à TI, e tente de novo.") from None


def _ficticio(pasta) -> dict | None:
    r = _json(pasta / "ficticio", "resumo.json")
    return r and {**r, "html": (pasta / "ficticio" / "html" / "relatorio.html").read_text(encoding="utf-8")}


def _proximo(pend, dados, databricks, origem, hom, em_branco=True, inv=None) -> str:
    """Uma frase: o que a pessoa faz agora."""
    if inv and not inv["modelo"]["tabelas"]:
        return " ".join(inv["avisos"]) or "o relatório veio sem o modelo de dados. Envie o .pbit."
    if pend and not databricks:
        return "as tabelas deste relatório não estão no Databricks. Peça a origem a quem tem o dado. Enquanto isso, se quiser, veja o relatório com dados fictícios, na aba de mesmo nome."
    if pend:
        return "peça ao agente para resolver as pendências, com a skill /migrar-powerbi."
    if databricks and not origem:
        return "na aba Origem, ligue as tabelas ao Unity Catalog. Não gasta cota."
    if not dados:
        return "busque os números no Databricks. Usa a cota do dia."
    if not hom:
        return "na aba Conferência, compare os números com o Power BI."
    return {H.HOMOLOGADO: "leve a conferência a quem responde pelo relatório, para o aceite final.", H.RESSALVAS: "leve as ressalvas da aba Conferência a quem responde pelo relatório.",
            H.NAO_CONCLUSIVO: "complete os valores do Power BI na aba Conferência e compare de novo." if em_branco else
                              "na aba Conferência, abra a lista do que foi conferido: o que está como não conferido só se compara pelo link do Power BI.",
            H.REPROVADO_P: "veja na aba Conferência por que não bate. O que for da tradução, peça ao agente: /migrar-powerbi."}[hom["parecer"]]


def _tudo(pasta, nome=None) -> dict:
    """O que a tela mostra de um relatório já analisado, lido do que está gravado na pasta dele."""
    plano, a, dados = _json(pasta, "plano.json"), _json(pasta, "assessment.json"), _json(pasta, "dados.json")
    pend = [x[2:].replace("**", "") for x in (pasta / "PENDENCIAS.md").read_text(encoding="utf-8").splitlines() if x.startswith("- ")]
    s = M.contagem(plano)
    tempos = _json(pasta, "desempenho.json") if (pasta / "tempos.json").exists() or (pasta / "analisador.json").exists() else None
    origem, hom, pl = _origem(pasta), _homologacao(pasta), _planilha(pasta)
    databricks = a["fontes no Databricks"]["conectores"].get("Databricks", 0)
    return {"nome": nome or pasta.name, "apelido": pasta.name, "resumo": {k: s[k] for k in ("total", "igual", "trocado", "agente", "pendente", "novo", "fora")},
            "recomendacao": plano["veredito"]["recomendacao"], "porque": plano["veredito"]["porque"],
            "matriz": _tabela((pasta / "MATRIZ.md").read_text(encoding="utf-8")), "pendencias": pend[:30], "html": (pasta / "html" / "relatorio.html").read_text(encoding="utf-8"),
            "pasta": pasta.relative_to(M.RAIZ).as_posix() if pasta.is_relative_to(M.RAIZ) else pasta.name,
            "numeros": dados and {"quando": dados["gerado_em"], "consultas": len(dados["datasets"]), "fora": [f"{k}: {v}" for k, v in dados["bloqueados"].items()]},
            "assessment": {"numeros": [list(x) for x in A.big_numbers(a)], "riscos": a["riscos"], "melhorias": a["melhorias"], "se_ficar": a.get("se_ficar"), "mudou": a["deriva"],
                           "baseline": _json(pasta, "baseline.json", {}).get("criada_em"), "databricks": databricks, "tabelas": a["tabelas"]["total"]},
            "escopo": _escopo(pasta), "ficticio": _ficticio(pasta), "origem": origem, "homologacao": hom, "tempo": tempos and tempos[-1],
            "pelo_link": bool((_json(pasta, "inventario.json", {}).get("api") or {}).get("modelo")), "planilha": [[r["pagina"], r["visual"], r["valor"], r["databricks"], r["power_bi"]] for r in pl],
            "proximo": _proximo(s["pendente"], dados, databricks, origem, hom, any(not r["power_bi"] for r in pl), _json(pasta, "inventario.json"))}


@contextlib.contextmanager
def _claro(oque):
    """Qualquer falha vira uma frase para a pessoa, sem conteúdo do relatório nem endereço."""
    try:
        yield
    except (Recusado, conexao.Falha):      # queda, login e cota têm mensagem e botão próprios na tela
        raise
    except (M.leitor.Erro, M.dax.NaoTraduz, pacote.Recusado, SystemExit) as e:
        raise Recusado(str(e)[:400]) from None
    except Exception as e:                 # noqa: BLE001
        if type(e).__name__ == "CotaEsgotada":
            raise Recusado("O warehouse não está disponível agora (cota do dia).") from e
        raise Recusado(f"{oque} ({type(e).__name__}).") from e


def _varios(origem: str) -> bool:
    """A pasta tem mais de um arquivo de relatório? Um projeto .pbip sozinho é um relatório só."""
    p = pathlib.Path(origem).expanduser()
    if origem.startswith(("http://", "https://")):
        return False
    if p.is_file() and pacote.eh(p):
        p = pacote.abrir(p)
    if not p.is_dir():
        return False
    if pathlib.Path.home().is_relative_to(p.resolve()):
        raise Recusado("Essa pasta é grande demais. Aponte a pasta onde estão só os relatórios.")
    return sum(not a.get("so_modelo") for a in lote.descobrir(p)[0]) > 1


def analisar(origem: str, nome: str) -> dict:
    with _claro("Não consegui ler este relatório. Tente salvar como modelo (.pbit) no Power BI Desktop"):
        if _varios(origem):
            linhas, _, fora, destino = lote.processar(origem, nome)
            return {"lote": {"nome": nome, "fora": [f"{f['arquivo']}: {f['motivo']}" for f in fora],
                             "relatorios": [{k: x.get(k) for k in ("relatorio", "apelido", "situacao", "porque", "diferencas", "visuais", "pendentes")} | {"versoes": len(x["versoes"])} for x in linhas]}}
        return _tudo(M.tudo(origem, nome, titulo=nome)[0], nome)


def arquivo(fluxo, tamanho: int, ext: str, nome: str) -> dict:
    """O arquivo enviado pela tela: fica num temporário só enquanto é lido."""
    if ext not in (".pbix", ".pbit"):
        raise Recusado("Envie um .pbix ou um .pbit. Para um .zip ou um projeto .pbip, escreva o caminho no campo de cima.")
    if not 0 < tamanho <= MAX_ARQUIVO:
        raise Recusado("O arquivo está vazio ou passa de 300 MB. Escreva o caminho dele no campo de cima, ou salve como .pbit, que é bem menor.")
    nome = _nome({"nome": nome})
    with tempfile.NamedTemporaryFile(suffix=ext) as f:
        while tamanho > 0:
            b = fluxo.read(min(1 << 20, tamanho))
            if not b:
                raise Recusado("O envio do arquivo foi interrompido. Tente de novo.")
            f.write(b)
            tamanho -= len(b)
        f.flush()
        r = analisar(f.name, nome)
    M.grava(M.SAIDA / r["apelido"] / "origem.json", json.dumps({"origem": None, "titulo": nome}, ensure_ascii=False) + "\n")     # o temporário já não existe
    return r


def anotar(pasta, valores):
    """Grava na planilha o que a pessoa leu no Power BI. Só a coluna power_bi muda, e só aceita número."""
    ls = _planilha(pasta)
    if not isinstance(valores, list) or len(valores) != len(ls) or not all(isinstance(v, str) for v in valores):
        raise Recusado("Os números mudaram desde que a tela abriu. Abra o relatório de novo.")
    for r, v in zip(ls, valores):
        v = v.strip()
        texto = not NUMERO.fullmatch(r["databricks"])           # medida que mostra palavra, como "Sim"
        if v and ((texto and not re.fullmatch(r"[^=+\-@;\s][^;\r\n]{0,59}", v)) or (not texto and (not NUMERO.fullmatch(v) or M.numero(v)[0] is None))):
            raise Recusado(f"Não entendi o valor de {r['visual'] or r['pagina']} · {r['valor']}. Escreva como aparece no Power BI, por exemplo 1.234,56 ou 12,3%.")
        r["power_bi"] = v
    if ls:
        with (pasta / "CONFERENCIA.csv").open("w", encoding="utf-8-sig", newline="") as a:
            w = csv.DictWriter(a, list(ls[0]), delimiter=";")
            w.writeheader()
            w.writerows(ls)


def buscar_numeros(pasta, login, executar):
    """Interrompida no meio, não grava nada: os números de antes continuam, e a tentativa seguinte só faz o que faltou."""
    agora, chave = time.monotonic(), (pasta.name, login.perfil, getattr(login, "vez", 0))      # vez muda ao trocar de conta
    for k in [k for k, (t, _) in _guardadas.items() if agora - t > GUARDA or k[1:] != chave[1:]]:
        _guardadas.pop(k, None)
    prontas = _guardadas.setdefault(chave, (agora, {}))[1]
    try:
        M.consultar(pasta, executar, guardado=prontas)
    except conexao.Falha as e:
        if prontas and e.tipo in ("conexao", "demora", "cancelado"):
            raise type(e)(f"{e} {len(prontas)} {'consulta pronta fica guardada' if len(prontas) == 1 else 'consultas prontas ficam guardadas'} por meia hora: a próxima busca segue daí.") from None
        raise
    _guardadas.pop(chave, None)


def responder(caminho: str, corpo: dict, login, executar=None) -> dict | bytes:
    if caminho == "/api/powerbi/lista":
        ps = sorted(p for p in M.SAIDA.iterdir() if (p / "plano.json").exists() and (p / "assessment.json").exists()) if M.SAIDA.exists() else []
        return {"relatorios": [{k: s[k] for k in ("apelido", "etapa", "parecer", "visuais", "indicadores", "pendentes", "mudou", "ultimo")} for s in map(A.situacao, ps)]}
    nome = _nome(corpo)
    if caminho == "/api/powerbi":
        origem = corpo.get("origem")
        if not isinstance(origem, str) or not origem.strip():
            raise Recusado("Cole o link do relatório ou escolha o arquivo.")
        return analisar(origem.strip().strip('"'), nome)
    pasta = _pasta(nome)
    if caminho == "/api/powerbi/abrir":
        return _tudo(pasta, nome)
    if caminho == "/api/powerbi/escopo":
        escolher(pasta, corpo)
        return _tudo(pasta, nome)
    if caminho == "/api/powerbi/ficticio":          # roda nesta máquina: não pede conta nem gasta cota
        ficticio(pasta, corpo)
        return _tudo(pasta, nome)
    if caminho == "/api/powerbi/numeros":
        login.exigir()
        with _claro("A consulta falhou"):
            buscar_numeros(pasta, login, executar or conexao.executar)
            A.desempenho(pasta)
        return _tudo(pasta, nome)
    if caminho == "/api/powerbi/origem":
        login.exigir()
        with _claro("Não consegui ler o Unity Catalog"):
            C.ligar_pasta(pasta, login.perfil)
        return _tudo(pasta, nome)
    if caminho == "/api/powerbi/homologar":
        if not (pasta / "dados.json").exists():
            raise Recusado("Busque os números no Databricks antes de comparar.")
        if corpo.get("valores") is not None:
            anotar(pasta, corpo["valores"])        # antes do login: o que a pessoa digitou não se perde
        login.exigir()
        with _claro("A comparação falhou"):
            M.validar(pasta, login.perfil)
        return _tudo(pasta, nome)
    if caminho == "/api/powerbi/tempo":
        with _claro("Não reconheci o arquivo. No Power BI Desktop, use Exibir > Analisador de desempenho > Exportar"):
            an = A.ler_analisador(corpo.get("texto") or "")
            M.grava(pasta / "analisador.json", json.dumps(an, ensure_ascii=False) + "\n")
            A.desempenho(pasta)
        return _tudo(pasta, nome)
    if caminho == "/api/powerbi/ficticio/zip":
        if not (pasta / "ficticio" / "resumo.json").exists():
            raise Recusado("Crie os dados fictícios antes.")
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted((pasta / "ficticio").rglob("*")):
                if f.is_file():
                    z.write(f, "dados_ficticios/" + f.relative_to(pasta / "ficticio").as_posix())
        return b.getvalue()
    if caminho == "/api/powerbi/zip":       # o inventário, o caminho da origem e os dados soltos ficam na máquina; o HTML leva os números que mostra
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(pasta.rglob("*")):
                if f.is_file() and "ficticio" not in f.relative_to(pasta).parts and f.name not in ("dados.json", "inventario.json", "plano.json", "origem.json", "eventos.jsonl"):
                    z.write(f, f.relative_to(pasta).as_posix())
        return b.getvalue()
    raise KeyError(caminho)


def testar(caso):
    """Sem rede: um .pbit montado em memória, pela mesma porta que a tela usa."""
    import testes as T

    class Login:
        dentro, perfil = False, "teste"

        def exigir(self):
            if not self.dentro:
                raise Recusado("entre")
    antes, lg = M.SAIDA, Login()

    def recusa(f, *a, **k):
        try:
            f(*a, **k)
        except Recusado as e:
            return str(e)
        except (conexao.Falha, OSError):        # passou da trava e chegou à rede: não é recusa
            return ""
        return ""
    with tempfile.TemporaryDirectory() as tmp:
        M.SAIDA = pathlib.Path(tmp)
        try:
            b = T.arquivo(T.layout(T.visuais_teste()), T.tmsl())
            r = arquivo(io.BytesIO(b), len(b), ".pbit", "Vendas teste")
            caso("power bi: o arquivo enviado vira relatório, matriz e pendências", r["resumo"]["total"] == 11 and r["resumo"]["pendente"] == 2 and len(r["pendencias"]) == 2 and "Vendas teste" in r["html"])
            caso("power bi: a matriz chega em linhas, com as cinco opções e a nota final", len(r["matriz"][0]) == 6 and r["matriz"][-1][0].startswith("Nota final") and all(len(x) == 6 for x in r["matriz"]))
            caso("power bi: recusa arquivo de outro tipo, vazio, interrompido e sem apelido", all((recusa(arquivo, io.BytesIO(b), len(b), ".exe", "x"), recusa(arquivo, io.BytesIO(b""), 0, ".pbit", "x"),
                 recusa(arquivo, io.BytesIO(b[:9]), len(b), ".pbit", "x"), recusa(arquivo, io.BytesIO(b), len(b), ".pbit", "../"), recusa(arquivo, io.BytesIO(b"nada"), 4, ".pbix", "x"))))
            caso("power bi: buscar os números exige a conta, e antes disso nada é consultado", "entre" in recusa(responder, "/api/powerbi/numeros", {"nome": "Vendas teste"}, lg, lambda s: 1 / 0))
            lg.dentro = True
            n = responder("/api/powerbi/numeros", {"nome": "Vendas teste"}, lg, lambda s: ("FAILED", "sem tabela", []))
            caso("power bi: consulta que falha aparece na tela, e não some", n["numeros"]["consultas"] == 0 and n["numeros"]["fora"] and "a consulta falhou" in n["html"])
            M.grava(_pasta("Vendas teste") / "ficticio" / "html" / "relatorio.html", "inventado")
            z = zipfile.ZipFile(io.BytesIO(responder("/api/powerbi/zip", {"nome": "Vendas teste"}, lg))).namelist()
            caso("power bi: o pacote não leva os dados fictícios", not [x for x in z if x.startswith("ficticio")])
            caso("power bi: o pacote traz as três entregas e os documentos, sem os dados soltos", {"html/relatorio.html", "aibi/painel.lvdash.json", "react/LEIA.md", "MATRIZ.md", "LINHAGEM.md"} <= set(z) and not {"dados.json", "inventario.json", "origem.json"} & set(z))
            casos_da_migracao(caso, T, b, r, lg, recusa, pathlib.Path(tmp))
            caso("power bi: apelido que não foi analisado é recusado", "antes" in recusa(responder, "/api/powerbi/zip", {"nome": "outro"}, lg))
        finally:
            M.SAIDA = antes


def casos_da_migracao(caso, T, b, r, lg, recusa, tmp):
    """Origem, conferência, tempo, pasta e lista, com o catálogo e o warehouse simulados."""
    n, pasta = {"nome": "Vendas teste"}, _pasta("Vendas teste")
    pedir = lambda c, ex=None, **k: responder("/api/powerbi/" + c, {**n, **k}, lg, ex)      # noqa: E731
    caso("power bi: a tela recebe os big numbers, os riscos e as melhorias do assessment", len(r["assessment"]["numeros"]) == 6 and r["assessment"]["melhorias"] and r["assessment"]["databricks"] > 0)
    caso("power bi: a tela recebe os ajustes para ficar no Power BI", isinstance(r["assessment"]["se_ficar"], list) and r["assessment"]["se_ficar"] and "na_migracao" in r["assessment"]["se_ficar"][0])
    caso("power bi: com pendência, o próximo passo é resolver; sem ligar a origem, é ligar", "pendências" in r["proximo"] and "Origem" in _proximo(0, None, 2, None, None)
         and "cota" in _proximo(0, None, 0, None, None) and "Conferência" in _proximo(0, {1: 1}, 2, {1: 1}, None))
    caso("power bi: o arquivo enviado não deixa o caminho do temporário gravado", _json(pasta, "origem.json")["origem"] is None)
    lg.dentro = False
    caso("power bi: ligar a origem e comparar exigem a conta", "entre" in recusa(pedir, "origem") and "entre" in recusa(pedir, "homologar"))
    lg.dentro = True
    casos_da_conexao(caso, pasta, lg)
    caso_do_login(caso)
    casos_da_escolha(caso, pasta, pedir, recusa)
    antes = C.ligar_pasta, M.catalogo_cli
    visto = []

    def ligar(p, perfil=None):
        visto.append(perfil)
        inv = _json(p, "inventario.json")
        rr = C.ligar(inv, lambda o: {}, lambda o: {}, lambda o: {}, set(), False)
        C.aplicar(p, inv, rr)
        return rr
    C.ligar_pasta, M.catalogo_cli = ligar, lambda perfil=None: (lambda o: {"comentario": "", "colunas": {}})
    try:
        o = pedir("origem")["origem"]
        caso("power bi: tabela que o catálogo não devolve aparece como não achada, e o outro workspace é avisado", visto == ["teste"] and not o["completo"] and o["outro_workspace"] and all(not x["achado"] and "não achado" in x["tipo"] for x in o["tabelas"]))

        def banco(sql):
            cols = _json(pasta, "plano.json")["datasets"]
            d = next((d for d in cols.values() if d["sql_html"] == sql), None)
            if not d:
                return "SUCCEEDED", "", [{"valor": "SP"}]
            f = {f"filtro_{i + 1}": M.dax.TODOS for i in range(len(d["filtros"]))}
            return "SUCCEEDED", "", [{**f, **{c: "SP" if j < d["chaves"] else "1234.5" for j, c in enumerate(d["colunas"])}}]
        e = pedir("numeros", banco)
        caso("power bi: os números chegam com a planilha e o tempo de cada página", e["numeros"]["consultas"] > 0 and e["planilha"] and e["planilha"][0][3] == "1234,5" and e["tempo"]["total"]["databricks_ms"] is not None and e["homologacao"] is None)
        certo = ["1.234,50"] * len(e["planilha"])
        caso("power bi: número digitado fora do formato, ou lista de outro tamanho, é recusado", "Não entendi" in recusa(pedir, "homologar", valores=["=1+1"] + certo[1:]) and "Não entendi" in recusa(pedir, "homologar", valores=["abc"] + certo[1:])
             and "mudaram" in recusa(pedir, "homologar", valores=certo + ["1"]))
        h = pedir("homologar", valores=certo)
        caso("power bi: o valor digitado igual é aprovado, e fica gravado na planilha", h["homologacao"]["aprovados"] >= len(certo) and not any(i[0] == "valores" and i[4] == H.REPROVADO for i in h["homologacao"]["itens"]) and h["planilha"][0][4] == "1.234,50")
        h = pedir("homologar", valores=["999"] + certo[1:])["homologacao"]
        caso("power bi: o valor diferente reprova e vem com a causa e o que fazer", h["parecer"] == H.REPROVADO_P and h["impedem"] >= 1 and h["porque"] and h["porque"][0]["causa"] and h["porque"][0]["acao"])
        h = pedir("homologar", valores=[""] * len(certo))
        caso("power bi: valor em branco sai como não conferido, e não homologa", h["homologacao"]["nao_conferidos"] >= 1 and not h["homologacao"]["parecer"].startswith("HOMOLOGADO"))
        caso("power bi: buscar os números de novo tira o parecer anterior", pedir("numeros", banco)["homologacao"] is None)
        v = next(v for pg in _json(pasta, "plano.json")["paginas"] for v in pg["visuais"] if v.get("dataset") and v.get("titulo"))
        an = json.dumps({"events": [{"name": "Visual Container Lifecycle", "start": "2026-12-17T10:00:00Z", "end": "2026-12-17T10:00:02Z", "metrics": {"visualTitle": v["titulo"]}}]})
        caso("power bi: o arquivo do Analisador de desempenho vira tempo do Power BI; outro arquivo é recusado", pedir("tempo", texto=an)["tempo"]["total"]["power_bi_ms"] == 2000 and all("Analisador" in recusa(pedir, "tempo", texto=x) for x in ("nada", "[]", "{}", "")))
        caso("power bi: reabrir mostra o mesmo relatório", pedir("abrir")["numeros"] == pedir("abrir")["numeros"] and pedir("abrir")["tempo"])
    finally:
        C.ligar_pasta, M.catalogo_cli = antes
    ori = tmp / "origem"
    ori.mkdir()
    (ori / "Vendas.pbit").write_bytes(b)
    caso("power bi: pasta com um relatório só abre direto", not _varios(str(ori)) and "grande demais" in recusa(_varios, str(pathlib.Path.home())))
    (ori / "Compras.pbit").write_bytes(b)
    (ori / "x.rdl").write_text("x")
    (ori / "Base.SemanticModel").mkdir()
    l = analisar(str(ori), "pasta")["lote"]
    caso("power bi: a pasta com vários mostra cada relatório e o que ficou fora", [x["situacao"] for x in l["relatorios"]] == ["migrado"] * 2 and len(l["fora"]) == 2 and l["relatorios"][0]["porque"].startswith("uma versão só"))
    caso("power bi: cada relatório da pasta abre, e todos estão na lista", all(responder("/api/powerbi/abrir", {"nome": x["apelido"]}, lg)["apelido"] == x["apelido"] for x in l["relatorios"])
         and {x["apelido"] for x in l["relatorios"]} | {pasta.name} == {x["apelido"] for x in responder("/api/powerbi/lista", {}, lg)["relatorios"]})
    with zipfile.ZipFile(ori / "entrega.zip", "w") as z:
        z.writestr("Vendas.pbit", b)
        z.writestr("Clientes.pbit", b)
    caso("power bi: o caminho de um .zip com dois relatórios vira lote", len(analisar(str(ori / "entrega.zip"), "entrega")["lote"]["relatorios"]) == 2)
    (ori / "quebrado.zip").write_bytes(b"nada")
    caso("power bi: .zip que não abre diz o motivo na tela", "corrompido" in recusa(analisar, str(ori / "quebrado.zip"), "quebrado"))


def caso_do_login(caso):
    """O navegador não abre: a tela recebe o endereço, e cancelar solta o botão sem esperar os 3 minutos."""
    import threading
    from unittest.mock import patch
    L, ts, r = M.leitor, conexao.Tarefas(), {}

    def entrar():
        with ts.abrir("login123"):
            try:
                L.token_navegador("https://a.test")
            except Exception as e:        # noqa: BLE001
                r["erro"] = type(e).__name__
    with patch.object(L.webbrowser, "open", lambda u: False), patch.dict(L._sessao, clear=True), contextlib.redirect_stderr(io.StringIO()):
        f = threading.Thread(target=entrar, daemon=True)
        f.start()
        fim = time.monotonic() + 5
        while not ts.ver("login123").get("link") and time.monotonic() < fim:
            time.sleep(0.02)
        link = ts.ver("login123").get("link") or ""
        ts.cancelar("login123")
        f.join(5)
    caso("power bi: se o navegador não abre, a tela recebe o endereço do login da Microsoft", link.startswith("https://login.microsoftonline.com/"))
    caso("power bi: cancelar a espera do login solta a tela na hora", r.get("erro") == "Cancelada" and not f.is_alive())


def casos_da_conexao(caso, pasta, login):
    """Queda no meio das consultas: o que havia continua, e a tentativa seguinte só faz o que faltou."""
    from unittest.mock import patch
    _guardadas.clear()
    feitas, cair = [], [10**9]

    def executar(sql):
        if len(feitas) >= cair[0]:
            raise conexao.Falha()
        feitas.append(sql)
        return "SUCCEEDED", "", []

    def buscar(quem=login):
        try:
            return responder("/api/powerbi/numeros", {"nome": "Vendas teste"}, quem, executar)
        except conexao.Falha as e:
            return str(e)
    buscar()
    todas, bons = len(set(feitas)), (pasta / "dados.json").read_bytes()
    feitas.clear()
    cair[0] = todas - 1
    r = buscar()
    caso("power bi: a conexão cai no meio, os números de antes continuam e a pessoa sabe o que ficou guardado", todas > 2 and isinstance(r, str) and "guardada" in r and (pasta / "dados.json").read_bytes() == bons)
    cair[0] = 10**9
    caso("power bi: tentar de novo faz só as consultas que faltaram", isinstance(buscar(), dict) and len(feitas) == todas and not _guardadas)
    feitas.clear()
    cair[0] = 1
    buscar()
    outra = type("Outra", (), {"perfil": login.perfil, "vez": 99, "exigir": lambda s: None})()
    cair[0] = 10**9
    feitas.clear()
    buscar(outra)
    caso("power bi: o que uma conta consultou não aparece para outra", len(feitas) == todas)
    cair[0] = 1
    feitas.clear()
    buscar()
    feitas.clear()
    cair[0] = 10**9
    with patch.object(time, "monotonic", lambda real=time.monotonic: real() + GUARDA + 60):
        buscar()
    caso("power bi: consulta guardada há mais de meia hora é refeita", len(feitas) == todas)
    antes = C.ler(pasta)
    import linhagem_base as LB

    def fora(*a):
        raise SystemExit("/api: dial tcp: lookup x: no such host")
    try:
        with patch.object(conexao, "conferir", lambda: None), patch.object(LB, "ler_tabela", fora), patch.object(LB, "ler_linhagem", fora), patch.object(C, "mesmo_host", lambda *a: None):
            responder("/api/powerbi/origem", {"nome": "Vendas teste"}, login)
        r = None
    except conexao.Falha as e:
        r = e.tipo
    caso("power bi: queda na leitura do catálogo não vira tabela que falta", r == "conexao" and C.ler(pasta) == antes)


def casos_da_escolha(caso, pasta, pedir, recusa):
    """O que migrar e os dados fictícios. Com o duckdb, o dado é criado de verdade; sem ele, o motor é simulado."""
    arq, de_fabrica = pasta / S.ARQUIVO, (pasta / S.ARQUIVO).read_text(encoding="utf-8")
    e = pedir("abrir")["escopo"]
    caso("power bi: a tela recebe as páginas, os indicadores, os modelos e os campos para escolher", e["modo"] == "as-is" and e["paginas"] and all(v.startswith(p + "/") for p, vs in e["paginas"] for v in vs)
         and "V" in e["indicadores"] and len(e["modelos"]) == 4 and any(c.startswith("Lojas[") for c in e["colunas"]) and not any(e["nao"].values()))
    sai = e["paginas"][0][1][0]
    nova = {"modo": "parcial", "modelo": "organizado", "nao": {"paginas": [], "visuais": [sai], "indicadores": []},
            "novos": {"indicadores": {"Novo": {"dax": "[V] * 2", "formato": "#,0", "descricao": "o dobro"}}, "visuais": [{"pagina": "Extra", "titulo": "Novo por loja", "tipo": "barra", "eixo": "Lojas[uf]", "valores": ["Novo"]}]}}
    M.grava(pasta / "dados.json", '{"gerado_em": "x", "datasets": {}, "bloqueados": {}}')
    r = pedir("escopo", escopo=nova)
    caso("power bi: aplicar a escolha refaz o relatório, conta o que saiu e o que é novo, e apaga os números de antes", r["resumo"]["fora"] == 1 and r["resumo"]["novo"] == 1 and r["numeros"] is None and "Novo por loja" in r["html"])
    caso("power bi: a escolha reabre como a pessoa deixou", pedir("abrir")["escopo"] == {**r["escopo"], "modo": "parcial", "modelo": "organizado", "nao": nova["nao"], "novos": nova["novos"]})
    gravado = arq.read_text(encoding="utf-8")
    ruins = ({**nova, "nao": {"visuais": ["não existe"]}}, {**nova, "nao": {"outro": []}}, {**nova, "modelo": "x"}, {**nova, "modo": None}, {**nova, "novos": {"indicadores": {"V": {"dax": "1"}}}}, {**nova, "novos": []} | {"novos": [1]}, "x", None)
    motivos = [recusa(pedir, "escopo", escopo=x) for x in ruins]
    caso("power bi: escolha que não serve é recusada com o motivo, sem nome de arquivo, e nada muda", all(motivos) and not any("escopo.yml" in m for m in motivos) and arq.read_text(encoding="utf-8") == gravado and pedir("abrir")["resumo"] == r["resumo"])
    gerar = M.gerar
    M.gerar = lambda *a, **k: 1 / 0
    try:
        quebrou = recusa(pedir, "escopo", escopo={**nova, "modelo": "detalhado"})
    finally:
        M.gerar = gerar
    caso("power bi: se refazer falhar no meio, a escolha anterior continua gravada", "Não consegui aplicar" in quebrou and arq.read_text(encoding="utf-8") == gravado)
    M.grava(arq, "modo: talvez\n")
    caso("power bi: arquivo da escolha escrito errado à mão aparece com o motivo, e a tela abre", "modo é" in pedir("abrir")["escopo"]["erro"])
    M.grava(arq, de_fabrica)
    M.reescopo(pasta)

    def motor(p, inv, dec=None, linhas=0, volumes=()):
        M.grava(p / "ficticio" / "resumo.json", json.dumps({"consultas": 1, "simulacao": {"volumes": list(volumes)} if volumes else None}))
        M.grava(p / "ficticio" / "html" / "relatorio.html", "DADOS FICTÍCIOS")
    rodar = F.rodar
    try:
        F.rodar = motor
        f = pedir("ficticio", linhas=100_000, simular=True)
        caso("power bi: o dado fictício é opcional, não vira número do relatório e traz a simulação pedida", f["ficticio"]["simulacao"]["volumes"] == [10_000, 100_000] and "DADOS FICTÍCIOS" in f["ficticio"]["html"] and f["numeros"] is None and "DADOS FICTÍCIOS" not in f["html"]
             and "Busque os números" in recusa(pedir, "homologar"))
        caso("power bi: sem pedir a simulação, só o relatório; volume fora da lista é recusado", pedir("ficticio", linhas=20_000, simular=False)["ficticio"]["simulacao"] is None and all("volumes da lista" in recusa(pedir, "ficticio", linhas=x) for x in (0, 10**8, "20000", True, None)))
        z = zipfile.ZipFile(io.BytesIO(pedir("ficticio/zip"))).namelist()
        caso("power bi: o pacote fictício sai à parte, numa pasta com esse nome", z and all(x.startswith("dados_ficticios/") for x in z))
        M.reescopo(pasta)
        caso("power bi: outra escolha tira o dado fictício da anterior", pedir("abrir")["ficticio"] is None and "antes" in recusa(pedir, "ficticio/zip"))

        def sem_biblioteca(*a, **k):
            raise ImportError("duckdb")
        F.rodar = sem_biblioteca
        caso("power bi: sem o duckdb, a tela diz o que falta", "duckdb" in recusa(pedir, "ficticio", linhas=20_000))
    finally:
        F.rodar = rodar
    caso("power bi: sem o modelo, o próximo passo é o aviso da leitura, e não dado fictício", _proximo(3, None, 0, None, None, inv={"modelo": {"tabelas": {}}, "avisos": ["Envie o .pbit."]}) == "Envie o .pbit.")
    caso("power bi: sem a origem no Databricks, o próximo passo é pedir a origem, e o dado fictício aparece como opção", "se quiser" in _proximo(3, None, 0, None, None) and "resolver" in _proximo(3, None, 2, None, None))
    import importlib.util
    if importlib.util.find_spec("duckdb"):
        f = pedir("ficticio", linhas=10_000, simular=True)["ficticio"]
        caso("power bi: com o duckdb, o relatório fictício abre com números, o que pedir e o que melhora", f["consultas"] > 5 and "DADOS FICTÍCIOS" in f["html"] and f["pedir"] and f["simulacao"]["melhora"] and all(len(x) == 5 for x in f["pedir"]))
        M.reescopo(pasta)


if __name__ == "__main__":               # python3 paineis_html/estudio_powerbi.py testar (os mutantes deste portão rodam aqui; o CI roda pelo estudio.py)
    if sys.argv[1:] != ["testar"]:
        sys.exit("uso: estudio_powerbi.py testar (a tela abre com `estudio.py servir`)")
    feitos = []

    def _caso(nome, ok):
        feitos.append(bool(ok))
        print(("ok    " if ok else "FALHA ") + nome)
    with contextlib.redirect_stderr(io.StringIO()):
        testar(_caso)
    print(f"{sum(feitos)} de {len(feitos)} testes da tela do Power BI passaram")
    sys.exit(0 if all(feitos) else 1)

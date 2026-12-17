"""Estúdio: trazer um relatório do Power BI (link ou arquivo). Quem lê, traduz e gera é powerbi_migracao/migrar.py; aqui
fica só a ponte com a tela. Analisar não usa o Databricks. Buscar os números usa o warehouse, com a conta de quem entrou."""
from __future__ import annotations

import io
import pathlib
import re
import sys
import tempfile
import zipfile

PBI = pathlib.Path(__file__).resolve().parent.parent / "powerbi_migracao"
sys.path.insert(0, str(PBI))
import desenho as Q  # noqa: E402
import migrar as M  # noqa: E402

MAX_ARQUIVO = 300_000_000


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


def _resposta(nome, pasta, r) -> dict:
    pend = [x[2:].replace("**", "") for x in (pasta / "PENDENCIAS.md").read_text(encoding="utf-8").splitlines() if x.startswith("- ")]
    return {"nome": nome, "resumo": {k: r[k] for k in ("total", "igual", "trocado", "agente", "pendente")}, "recomendacao": r["recomendacao"], "porque": r["porque"],
            "matriz": _tabela((pasta / "MATRIZ.md").read_text(encoding="utf-8")), "pendencias": pend[:30], "html": (pasta / "html" / "relatorio.html").read_text(encoding="utf-8"),
            "pasta": pasta.relative_to(M.RAIZ).as_posix() if pasta.is_relative_to(M.RAIZ) else pasta.name}


def analisar(origem: str, nome: str) -> dict:
    try:
        pasta, r = M.tudo(origem, nome, titulo=nome)
    except (M.leitor.Erro, M.dax.NaoTraduz, SystemExit) as e:
        raise Recusado(str(e)) from None
    except Exception as e:                 # noqa: BLE001  arquivo fora do padrão: diz o tipo do erro, sem conteúdo do relatório
        raise Recusado(f"Não consegui ler este relatório ({type(e).__name__}). Tente salvar como modelo (.pbit) no Power BI Desktop.") from e
    return _resposta(nome, pasta, r)


def arquivo(fluxo, tamanho: int, ext: str, nome: str) -> dict:
    """O arquivo enviado pela tela: fica num temporário só enquanto é lido."""
    if ext not in (".pbix", ".pbit"):
        raise Recusado("Envie um .pbix ou um .pbit. Para um projeto .pbip, escreva o caminho da pasta no campo de cima.")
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
        return analisar(f.name, nome)


def responder(caminho: str, corpo: dict, login, executar=None) -> dict | bytes:
    nome = _nome(corpo)
    if caminho == "/api/powerbi":
        origem = corpo.get("origem")
        if not isinstance(origem, str) or not origem.strip():
            raise Recusado("Cole o link do relatório ou escolha o arquivo.")
        return analisar(origem.strip().strip('"'), nome)
    pasta = _pasta(nome)
    if caminho == "/api/powerbi/numeros":
        login.exigir()
        try:
            d = M.consultar(pasta, executar or M.executor())
        except SystemExit as e:
            raise Recusado(str(e)) from None
        except Exception as e:             # noqa: BLE001
            raise Recusado("O warehouse não está disponível agora (cota do dia)." if type(e).__name__ == "CotaEsgotada" else f"A consulta falhou ({type(e).__name__}).") from e
        return {"html": (pasta / "html" / "relatorio.html").read_text(encoding="utf-8"), "consultas": len(d["datasets"]), "fora": [f"{k}: {v}" for k, v in d["bloqueados"].items()]}
    if caminho == "/api/powerbi/zip":       # o inventário e os dados soltos ficam na máquina; o HTML leva os números que mostra
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(pasta.rglob("*")):
                if f.is_file() and f.name not in ("dados.json", "inventario.json", "plano.json"):
                    z.write(f, f.relative_to(pasta).as_posix())
        return b.getvalue()
    raise KeyError(caminho)


def testar(caso):
    """Sem rede: um .pbit montado em memória, pela mesma porta que a tela usa."""
    import testes as T

    class Login:
        dentro = False

        def exigir(self):
            if not self.dentro:
                raise Recusado("entre")
    antes, lg = M.SAIDA, Login()

    def recusa(f, *a, **k):
        try:
            f(*a, **k)
        except Recusado as e:
            return str(e)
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
            caso("power bi: consulta que falha aparece na tela, e não some", n["consultas"] == 0 and n["fora"] and "a consulta falhou" in n["html"])
            z = zipfile.ZipFile(io.BytesIO(responder("/api/powerbi/zip", {"nome": "Vendas teste"}, lg))).namelist()
            caso("power bi: o pacote traz as três entregas e os documentos, sem os dados soltos", {"html/relatorio.html", "aibi/painel.lvdash.json", "react/LEIA.md", "MATRIZ.md", "LINHAGEM.md"} <= set(z) and not {"dados.json", "inventario.json"} & set(z))
            caso("power bi: apelido que não foi analisado é recusado", "antes" in recusa(responder, "/api/powerbi/zip", {"nome": "outro"}, lg))
        finally:
            M.SAIDA = antes

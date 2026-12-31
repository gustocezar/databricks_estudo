"""Testes da busca dos números pela linha de comando: o que ficou pronto sobrevive ao fim do programa, uma consulta ruim não para
as outras, e o arquivo lido fica identificado. Uso: python3 powerbi_migracao/testes_busca.py testar"""
from __future__ import annotations

import contextlib
import datetime as dt
import io
import json
import pathlib
import tempfile
import time
from unittest.mock import patch

import migrar as M  # noqa: I001  (põe governanca/ no caminho)
import assessment as A
import conexao
import leitor as L
import recortes as R


def testes(ok) -> None:
    with tempfile.TemporaryDirectory() as tmp, patch.object(M, "html"), patch.object(M, "modelo_csv"), patch.object(R, "planilha"):      # aqui só interessa a busca
        _testes(ok, pathlib.Path(tmp))


def _testes(ok, pasta) -> None:
    ds = {f"c{i}": {"sql": f"SELECT {i} AS total", "sql_html": f"SELECT {i} AS total", "campos": [], "colunas": ["total"], "chaves": 0, "filtros": [], "dax": ""} for i in range(4)}
    ds["c3"] = {**ds["c3"], "colunas": ["cpf_x"]}
    (pasta / "plano.json").write_text(json.dumps({"nome": "R", "paginas": [], "escolhas": {}, "datasets": ds, "fidelidade": []}))
    (pasta / "dados.json").unlink(missing_ok=True)
    feitas, arq = [], pasta / M.PRONTAS

    def roda(cai=None):
        def executar(sql):
            if cai is not None and len(feitas) == cai:
                raise conexao.Falha()
            feitas.append(sql)
            return "SUCCEEDED", "", [{"cpf_x": "Fulano"} if "3" in sql else {"total": "7"}]
        with contextlib.redirect_stdout(io.StringIO()):
            return M.buscar(pasta, rodar=executar)
    try:
        txt = str(roda(2))
    except SystemExit as e:
        txt = str(e)
    ok("busca interrompida: diz quantas consultas ficaram prontas, e não grava números pela metade", "2 consulta(s) pronta(s)" in txt and arq.exists() and not (pasta / "dados.json").exists())
    with arq.open("a", encoding="utf-8") as f:
        f.write('{"conta": "cortada no me')
    feitas.clear()
    antes = time.time() - 7200                 # a primeira consulta foi há duas horas
    ls = arq.read_text(encoding="utf-8").split("\n")
    arq.write_text("\n".join([json.dumps({**json.loads(ls[0]), "quando": antes}), *ls[1:]]), encoding="utf-8")
    d = roda()
    ok("busca interrompida: a próxima faz só o que faltou, mesmo com a última linha cortada, e some com o arquivo", feitas == ["SELECT 2 AS total", "SELECT 3 AS total"] and set(d["datasets"]) == {"c0", "c1", "c2"} and not arq.exists())
    ok("busca retomada: a data dos números é a da consulta mais antiga", d["gerado_em"] == dt.datetime.fromtimestamp(antes).strftime("%d/%m/%Y %H:%M"))
    p = M.Prontas(arq, "a|w", lambda: 1000.0)
    p["SELECT 1"] = [{"total": "7"}], 5
    p.gravar("SELECT 1")
    ok("busca interrompida: não vale para outra conta nem depois de 12 horas", M.Prontas(arq, "a|w", lambda: 2000.0).lidas == 1 and not M.Prontas(arq, "b|w", lambda: 2000.0).lidas and not M.Prontas(arq, "a|w", lambda: 1000.0 + 13 * 3600).lidas)
    arq.unlink()
    p = M.Prontas(arq, "a|w")
    M.consultar(pasta, lambda s: ("SUCCEEDED", "", [{"cpf_x": "Fulano"} if "3" in s else {"total": "7"}]), guardado=p)
    ok("busca: resultado que mostra dado pessoal não vai para o disco", "Fulano" not in arq.read_text(encoding="utf-8") and len(p.quando) == 3)
    arq.unlink()

    def com(e):
        import sql_util
        with patch.object(conexao, "executar", side_effect=e), patch.object(sql_util, "PERFIL", "p"), patch.object(sql_util, "WAREHOUSE", "w"):
            try:
                return M.executor()("SELECT 1")
            except conexao.Falha as f:
                return f.tipo
    ok("busca: consulta que passou do prazo ou foi recusada fica de fora com o motivo, e as outras seguem", com(conexao.Demorou())[:2] == ("FAILED", conexao.Demorou.frase) and com(RuntimeError("SQL recusado"))[1] == "SQL recusado")
    ok("busca: sem conexão ou sem cota, para tudo", com(conexao.Falha()) == "conexao" and com(conexao.SemCota()) == "cota")
    a, b = pasta / "a.pbit", pasta / "b" / "a.pbit"
    b.parent.mkdir()
    a.write_bytes(b"versao 1")
    b.write_bytes(b"versao 2")
    x, y = M.impressao(a), M.impressao(b)
    ok("arquivo lido: mesmo nome e mesmo tamanho, com conteúdo diferente, têm sha256 diferentes", x["nome"] == y["nome"] and x["bytes"] == y["bytes"] and x["sha256"] != y["sha256"])
    antes = M.impressao(b.parent)["sha256"]
    b.write_bytes(b"versao 3")
    ok("arquivo lido: na pasta do projeto, mudar um arquivo muda o sha256; link não tem", M.impressao(b.parent)["sha256"] != antes and M.impressao("https://app.powerbi.com/x") is None and M.impressao(None) is None)
    vazio = A.avaliar({"modelo": L.modelo_vazio(), "relatorio": {"paginas": [], "filtros": []}})
    ok("arquivo lido: aparece no ASSESSMENT.md", x["sha256"][:16] in A.documento("R", vazio, {**vazio, "criada_em": "x"}, [], arquivos={"modelo": x}))


def testar() -> int:
    cs = []
    testes(lambda n, c: cs.append(bool(c)) or print(f"{'ok   ' if c else 'FALHA'} {n}"))
    print(f"{sum(cs)} de {len(cs)} testes da busca passaram")
    return 0 if cs and all(cs) else 1


if __name__ == "__main__":
    import sys
    sys.exit(testar() if sys.argv[1:] == ["testar"] else (print(__doc__) or 2))

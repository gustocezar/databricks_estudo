"""Reproduz a descoberta de relações e o efeito de uma chegada tardia no modelo da Gold."""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "governanca"))
from descobrir_base import para_sqlite, testar_relacoes


def perfil(nome, colunas, chave, fks=()):
    return {"tabela": nome, "colunas": [{"coluna": c} for c in colunas],
            "chave": chave, "metadados": {"fks": fks}}


def verificar_descoberta(db):
    # O adaptador de teste do projeto traduz o SQL que o próprio detector emite.
    def consultar(sql):
        linhas = db.execute(para_sqlite(sql, {}))
        return [dict(linha) for linha in linhas]

    db.execute("CREATE TABLE cadastro (cliente INTEGER PRIMARY KEY)")
    db.execute("CREATE TABLE pagamentos (cliente INTEGER)")
    db.executemany("INSERT INTO cadastro VALUES (?)", [(i,) for i in range(100)])
    db.execute("INSERT INTO pagamentos SELECT cliente FROM cadastro")
    perfis = [perfil("pagamentos", ["cliente"], []), perfil("cadastro", ["cliente"], ["cliente"])]
    assert testar_relacoes(perfis, consultar)[0]["cardinalidade"] == "1:1"
    db.execute("INSERT INTO pagamentos VALUES (0)")
    observado = testar_relacoes(perfis, consultar)[0]
    assert observado["linhas_por_valor"] == 1.01 and observado["cardinalidade"] == "1:1"
    print("Descoberta: 101 pagamentos / 100 clientes, um cliente com dois pagamentos; relatório = 1:1.")

    db.executescript("""
        CREATE TABLE produtos (empresa TEXT, produto INTEGER, PRIMARY KEY (empresa, produto));
        INSERT INTO produtos VALUES ('A', 1), ('B', 2);
        CREATE TABLE itens (empresa TEXT, produto INTEGER);
        INSERT INTO itens VALUES ('A', 2);
    """)
    par = ["empresa", "produto"]
    fks = [{"coluna": c, "tabela_ref": "produtos", "coluna_ref": c} for c in par]
    obtido = testar_relacoes([perfil("itens", par, [], fks), perfil("produtos", par, par)], consultar)
    orfas = db.execute("""SELECT count(*) FROM itens i WHERE NOT EXISTS (
        SELECT 1 FROM produtos p WHERE p.empresa=i.empresa AND p.produto=i.produto)""").fetchone()[0]
    assert orfas == 1 and len(obtido) == 2 and all(r["orfaos"] == 0 for r in obtido)
    print("Descoberta: 1 par empresa/produto ausente; as duas verificações por coluna devolvem 0 órfãos.")


def verificar_scd2(db):
    # Modelo mínimo de um cliente. Sua chave de versão é representada pelo início
    # da vigência, que identifica as mesmas versões que o hash de cliente e data.
    db.executescript("""
        CREATE TABLE eventos (dia INTEGER PRIMARY KEY, perfil TEXT);
        CREATE VIEW versoes AS
        WITH anterior AS (SELECT *, lag(perfil) OVER (ORDER BY dia) AS ultimo FROM eventos)
        SELECT dia AS inicio, lead(dia) OVER (ORDER BY dia) AS fim, perfil
        FROM anterior WHERE ultimo IS NULL OR perfil <> ultimo;
        CREATE TABLE fotos (dia INTEGER PRIMARY KEY, versao INTEGER);
        INSERT INTO eventos VALUES (1, 'A'), (3, 'B');
    """)

    def gravar(dia):
        db.execute("""INSERT OR REPLACE INTO fotos SELECT ?, inicio FROM versoes
                      WHERE inicio <= ? AND (fim IS NULL OR ? < fim)""", (dia, dia, dia))

    def ler():
        return tuple(db.execute("""SELECT f.versao, v.perfil FROM fotos f
            LEFT JOIN versoes v ON v.inicio=f.versao WHERE f.dia=3""").fetchone())

    gravar(3)
    assert ler() == (3, "B")
    db.execute("INSERT INTO eventos VALUES (2, 'B')")
    gravar(2)
    assert ler() == (3, None)
    gravar(3)
    assert ler() == (2, "B")
    print("SCD2: recompor só o dia 2 deixa a foto do dia 3 sem versão; recompor o dia 3 recupera o perfil B.")


if __name__ == "__main__":
    with closing(sqlite3.connect(":memory:")) as conexao:
        conexao.row_factory = sqlite3.Row
        verificar_descoberta(conexao)
        verificar_scd2(conexao)

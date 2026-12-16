"""Teste sem rede da tarefa 20_gold_dims: coluna nova de dimensão nasce com a descrição do dicionário (L152).

Em 13/12/2026, 7 colunas entraram na gold.dim_data pelo ALTER TABLE da carga sem descrição, e só o quadro de maturidade
mostrou a falta, dias depois. Aqui o notebook gerado (carga_diaria/src/notebooks/20_gold_dims.py) roda com um spark falso,
que guarda os comandos, e o teste confere:
  - coluna nova em tabela que existe: o ALTER TABLE leva o COMMENT com o texto de governanca/descricoes_colunas.py;
  - dimensão criada do zero: cada coluna ganha a descrição; tabela sem coluna nova: nenhum ALTER;
  - coluna fora do dicionário: entra assim mesmo (a carga não para) e sai na lista sem_descricao do resultado;
  - toda coluna das dimensões no contrato (contratos/metadados_gold.json) tem no notebook o texto do dicionário.
Depois, as mutações: cada defeito plantado no notebook tem de ser pego por algum caso.

Uso: python3 carga_diaria/ensaios/descricao_coluna_nova.py [testar]
"""
import contextlib
import io
import json
import re
import sys
import types
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
NOTEBOOK = RAIZ / "carga_diaria" / "src" / "notebooks" / "20_gold_dims.py"
sys.path.insert(0, str(RAIZ / "governanca"))
import descricoes_colunas as DC  # noqa: E402

TABELAS = json.loads((RAIZ / "contratos" / "metadados_gold.json").read_text(encoding="utf-8"))["tabelas"]


class Saida(Exception):
    pass


def literal(texto):
    return "'" + texto.replace("'", "\\'") + "'"


def rodar(fonte, faltam=(), inexistentes=(), extra=None, troca=None):
    """Executa o notebook; devolve (resultado ou "Erro: ...", comandos SQL). `faltam`: pares (tabela, coluna) que a
    consulta traz e a tabela não tem; `extra`: (tabela, coluna) fora do contrato; `troca`: (tabela, coluna, texto)
    troca a descrição no notebook."""
    comandos, ns = [], {}
    consulta = {}      # SQL da dimensão -> nome
    criadas = set()

    def colunas(nome):
        cols = [c["nome"] for c in TABELAS[nome]["colunas"]]
        return cols + [extra[1]] if extra and extra[0] == nome else cols

    def campos(nomes):
        tipo = types.SimpleNamespace(simpleString=lambda: "string")
        return types.SimpleNamespace(fields=[types.SimpleNamespace(name=n, dataType=tipo) for n in nomes])

    def table(fq):
        nome = fq.split(".")[-1]
        fora = {c for t, c in faltam if t == nome} | ({extra[1]} if extra and extra[0] == nome else set())
        tem = [c for c in colunas(nome) if nome in criadas or c not in fora]
        return types.SimpleNamespace(schema=campos(tem).fields, count=lambda: 1)

    def sql(texto):
        if texto.startswith("SELECT * FROM (") and texto.endswith("LIMIT 0"):
            nome = next(n for s, n in consulta.items() if s in texto)
            return types.SimpleNamespace(schema=campos(colunas(nome)))
        m = re.match(r"CREATE TABLE \w+\.gold\.(\w+)", texto)
        if m:
            criadas.add(m[1])
        comandos.append(texto)

    def sair(valor):
        raise Saida(valor)

    spark = types.SimpleNamespace(sql=sql, table=table, catalog=types.SimpleNamespace(
        tableExists=lambda fq: fq.split(".")[-1] not in inexistentes or fq.split(".")[-1] in criadas))
    ns.update(spark=spark, dbutils=types.SimpleNamespace(notebook=types.SimpleNamespace(exit=sair)), __name__="notebook")
    antes, marca, depois = fonte.partition("\nresultado = {}\n")
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            exec(compile(antes, NOTEBOOK.name, "exec"), ns)
            consulta.update({s: n for n, _, _, s in ns["DIMS"]})
            if troca:
                ns["DESCRICOES"][troca[0]][troca[1]] = troca[2]
            exec(compile(marca + depois, NOTEBOOK.name, "exec"), ns)
        return "sem saída", comandos
    except Saida as s:
        return json.loads(str(s)), comandos
    except Exception as e:  # noqa: BLE001 - o caso decide se o erro era esperado
        return f"{type(e).__name__}: {e}", comandos


def alters(comandos, coluna):
    return [c for c in comandos if c.startswith("ALTER TABLE") and re.search(rf"\b{coluna}\b", c) and "COMMENT" in c]


def caso_coluna_nova(fonte):
    r, c = rodar(fonte, faltam=[("dim_data", "nome_feriado")])
    texto = literal(DC.descricao("gold.dim_data", "nome_feriado"))
    a = alters(c, "nome_feriado")
    return len(a) == 1 and "ADD COLUMNS" in a[0] and f"COMMENT {texto}" in a[0] and " AFTER " in a[0] \
        and r["dim_data"][0] == "atualizada"


def caso_aspa(fonte):
    _, c = rodar(fonte, faltam=[("dim_data", "dia_util")], troca=("dim_data", "dia_util", "dia d'agua"))
    return len(alters(c, "dia_util")) == 1 and "COMMENT 'dia d\\'agua'" in alters(c, "dia_util")[0]


def caso_por_tabela(fonte):
    _, c = rodar(fonte, faltam=[("dim_data", "dia")])
    return any("COMMENT " + literal(DC.POR_TABELA[("gold.dim_data", "dia")]) in x for x in alters(c, "dia"))


def caso_criada(fonte):
    r, c = rodar(fonte, inexistentes=["dim_data"])
    cria = next((i for i, x in enumerate(c) if x.startswith("CREATE TABLE pos_venda.gold.dim_data ")), None)
    return cria is not None and r["dim_data"][0] == "criada" and all(
        any(re.search(rf"ALTER COLUMN {x['nome']} COMMENT ", y) and literal(DC.descricao("gold.dim_data", x["nome"])) in y
            for y in c[cria:]) for x in TABELAS["dim_data"]["colunas"])


def caso_fora_do_dicionario(fonte):
    r, c = rodar(fonte, extra=("dim_data", "coluna_sem_texto"))
    add = [x for x in c if "ADD COLUMNS (coluna_sem_texto" in x]
    return len(add) == 1 and "COMMENT" not in add[0] and r["sem_descricao"] == ["dim_data.coluna_sem_texto"]


def caso_sem_novidade(fonte):
    r, c = rodar(fonte)
    return isinstance(r, dict) and not any(x.startswith("ALTER") for x in c) and "sem_descricao" not in r


def caso_em_dia(fonte):
    ns = {}
    exec(compile(fonte.partition("\nresultado = {}\n")[0], NOTEBOOK.name, "exec"), ns)
    return all(DC.descricao(f"gold.{n}", c["nome"]) and ns["DESCRICOES"][n].get(c["nome"]) == DC.descricao(f"gold.{n}", c["nome"])
               for n, *_ in ns["DIMS"] for c in TABELAS[n]["colunas"])


CASOS = [
    ("coluna nova: o ALTER TABLE leva a descrição do dicionário", caso_coluna_nova),
    ("descrição com aspa simples: escapada no SQL", caso_aspa),
    ("a exceção por tabela vale mais que o texto geral", caso_por_tabela),
    ("dimensão criada do zero: toda coluna com descrição", caso_criada),
    ("coluna fora do dicionário: entra e sai em sem_descricao", caso_fora_do_dicionario),
    ("sem coluna nova: nenhum ALTER", caso_sem_novidade),
    ("toda coluna das dimensões tem no notebook o texto do dicionário", caso_em_dia),
]

# (defeito plantado, trecho do notebook, troca): cada um tem de reprovar algum caso
MUTACOES = [
    ("coluna nova sem COMMENT", "{f.dataType.simpleString()}{comentar(nome, f.name)} AFTER", "{f.dataType.simpleString()} AFTER"),
    ("aspa sem escape", """.replace("'", "\\\\'")""", ""),
    ("dimensão criada sem descrição", "if comentar(nome, f.name):", "if False:"),
    ("falta de descrição não avisada", 'sem_descricao.append(f"{nome}.{f.name}")', "pass"),
]


def avaliar(fonte):
    out = []
    for nome, caso in CASOS:
        try:
            out.append((nome, bool(caso(fonte)), ""))
        except Exception as e:  # noqa: BLE001 - o caso reprova e mostra o erro
            out.append((nome, False, f"{type(e).__name__}: {e}"))
    return out


def testar():
    fonte = NOTEBOOK.read_text(encoding="utf-8")
    falhas = 0
    for nome, passou, detalhe in avaliar(fonte):
        falhas += not passou
        print(f"{'ok   ' if passou else 'FALHA'} {nome}" + (f" ({detalhe})" if detalhe else ""))
    print(f"{len(CASOS) - falhas}/{len(CASOS)} casos")
    for nome, trecho, troca in MUTACOES:
        if fonte.count(trecho) != 1:
            print(f"FALHA mutação '{nome}': o trecho não aparece uma única vez no notebook; atualize MUTACOES")
            falhas += 1
            continue
        pegos = [n for n, passou, _ in avaliar(fonte.replace(trecho, troca)) if not passou]
        falhas += not pegos
        print(f"{'ok   ' if pegos else 'FALHA'} mutação '{nome}': " + (f"pega por {len(pegos)} caso(s)" if pegos else
                                                                       "nenhum caso pegou o defeito"))
    print("descrição de coluna nova ok" if not falhas else f"{falhas} falha(s)")
    return 1 if falhas else 0


if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else "testar"
    sys.exit({"testar": testar}[modo]())

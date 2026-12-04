"""Verifica uma relação sem chaves preenchidas e a troca de métricas na mesma resposta da Genie."""
import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "governanca"))
import descobrir_base
import genie


def verificar_chave_nula():
    """Duas FKs nulas e um pai único. Usa o SQL gerado em SQLite."""
    with sqlite3.connect(":memory:") as banco:
        banco.row_factory = sqlite3.Row
        banco.executescript("""
            CREATE TABLE pagamentos (cliente INTEGER);
            CREATE TABLE cadastro (cliente INTEGER);
            INSERT INTO pagamentos VALUES (NULL), (NULL);
            INSERT INTO cadastro VALUES (1);
        """)
        nomes = {"c.s.pagamentos": "pagamentos", "c.s.cadastro": "cadastro"}

        def sql(consulta):
            return [dict(linha) for linha in banco.execute(descobrir_base.para_sqlite(consulta, nomes))]

        def perfil(tabela, chave):
            return {"tabela": tabela, "colunas": [{"coluna": "cliente"}], "chave": chave, "metadados": {}}

        origem = perfil("c.s.pagamentos", [])
        destino = perfil("c.s.cadastro", ["cliente"])
        relacao, = descobrir_base.testar_relacoes([origem, destino], sql)
        return {campo: relacao[campo] for campo in ("valores", "sem_chave", "max_origem", "max_destino", "cardinalidade", "selo")} | {
            "perguntas_g3": descobrir_base.perguntas_relacoes([relacao], 2)
        }


def verificar_troca_de_medidas():
    """Inverte apenas as duas medidas da resposta gravada e chama o comparador."""
    respostas = json.loads((genie.PASTA / "avaliacao.json").read_text(encoding="utf-8"))
    pergunta = genie.B["pendencias_clientes_hoje"][0]
    resposta = next(item for item in respostas if item["pergunta"] == pergunta)
    original, = resposta["obtido"]
    alterada = original.copy()
    p, c = "pendencias_em_aberto", "clientes_com_pendencia"
    alterada[p], alterada[c] = original[c], original[p]
    return {"pergunta": pergunta, "esperado": resposta["esperado"][0], "alterada": alterada,
            "original_aprovada": genie.comparar_linhas(resposta["esperado"], [original])[0],
            "troca_aprovada": genie.comparar_linhas(resposta["esperado"], [alterada])[0]}


if __name__ == "__main__":
    relacao = verificar_chave_nula()
    medidas = verificar_troca_de_medidas()
    assert (relacao["valores"], relacao["sem_chave"], relacao["cardinalidade"], relacao["selo"]) == (0, 2, "1:1", "[SQL]")
    assert medidas["original_aprovada"] and medidas["troca_aprovada"]
    print(json.dumps({"relacao": relacao, "medidas": medidas}, ensure_ascii=False, indent=2))

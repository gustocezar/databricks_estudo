"""Confere o gabarito da Genie e reproduz casos de precisão, chaves nulas e paridade por dia."""
import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ / "governanca"), str(RAIZ / "analise_independente/rodada_2026-12-03")]
import genie
from ensaio_descoberta_genie import verificar_chave_nula, verificar_troca_de_medidas
from linhagem_base import comparar_paridade, sql_paridade
from ensaio_financeiro import ensaiar_baixa

# Conferência independente: os nomes abaixo foram lidos das consultas e não são escolhidos pelos valores.
APELIDOS = {
    "saldo": ("saldo_em_aberto", "saldo_acima_60", "saldo_cobranca_externa"),
    "ticket": ("ticket_medio_recuperado",), "taxa": ("taxa_recuperacao", "taxa_barrados"),
    "entradas": ("pendencias_entradas",), "atraso": ("atraso_medio_dias",),
    "eventos": ("eventos_barrados", "eventos_nao_cadastrada_dez_2026"), "pct": ("pct_acima_60",),
    "saldo_medio": ("saldo_medio_diario",), "pendencias": ("pendencias_em_aberto",),
    "clientes": ("clientes_com_pendencia",), "fechamento_outubro": ("fechamento_anterior",),
    "fechamento_novembro": ("fechamento",), "variacao": ("variacao_percentual",),
    "acumulado": ("acumulado_ano",), "juros": ("juros_acumulado",), "media": ("media_7d",),
}


def projetar(linhas, colunas):
    valores = (tuple(l[c] for c in colunas) for l in linhas)
    return Counter(v for v in valores if any(x is not None for x in v))


def conferir_gabarito(registros):
    previstos = Counter((nome, genie.B[chave][0]) for nome, espaco in genie.ESPACOS.items()
                        for chave in espaco["avaliacao"])
    publicados = Counter()
    for nome in genie.ESPACOS:
        espaco = json.loads((genie.PASTA / f"{nome}.json").read_text(encoding="utf-8"))
        publicados.update((nome, "".join(q["question"])) for q in espaco["benchmarks"]["questions"])
    assert Counter((r["espaco"], r["pergunta"]) for r in registros) == previstos == publicados
    cortes = sum(len(r["esperado"]) != r["linhas_esperadas"] or len(r["obtido"]) != r["linhas_obtidas"] for r in registros)
    assert cortes == 0
    for r in registros:
        e, o = r["esperado"], r["obtido"]
        assert r["status"] == "COMPLETED" and len(e) == r["linhas_esperadas"] and len(o) == r["linhas_obtidas"]
        ce = list(e[0])
        co = []
        for nome in ce:
            candidatos = [c for c in (nome, *APELIDOS.get(nome, ())) if c in o[0]]
            assert len(candidatos) == 1, (r["pergunta"], nome, candidatos)
            co.append(candidatos[0])
        assert projetar(e, ce) == projetar(o, co), r["pergunta"]
    return {"perguntas": len(registros), "gravacoes_cortadas": cortes, "por_espaco": dict(Counter(r["espaco"] for r in registros)),
            "linhas_esperadas": sum(len(r["esperado"]) for r in registros),
            "linhas_obtidas": sum(len(r["obtido"]) for r in registros)}


def verificar_taxa(registros):
    r = next(r for r in registros if r["pergunta"] == genie.B["barrados_semana_dez"][0])
    alterada = [linha.copy() for linha in r["obtido"]]
    alvo = next(linha for linha in alterada if linha["Semana"] == "2026-11-30")
    original = alvo["taxa_barrados"]
    alvo["taxa_barrados"] = "0.0149"
    return {"semana": alvo["Semana"], "taxa_original": original, "taxa_alterada": alvo["taxa_barrados"],
            "aprovada": genie.comparar_linhas(r["esperado"], alterada)[0]}


def verificar_grao():
    # Uma carteira por data de emissão e data da posição. As duas datas compõem a PK.
    chaves = ["data_emissao", "data_referencia"]
    campos = sorted(chaves + ["saldo"])
    with sqlite3.connect(":memory:") as db:
        db.row_factory = sqlite3.Row
        for t, saldos in (("existente", (100, 50)), ("novo", (50, 100))):
            db.execute(f"CREATE TABLE {t} (data_emissao TEXT, data_referencia TEXT, saldo INT, PRIMARY KEY(data_emissao, data_referencia))")
            db.executemany(f"INSERT INTO {t} VALUES ('2026-11-15', ?, ?)", zip(("2026-12-01", "2026-12-02"), saldos))

        def comparar(dia):
            consultas = sql_paridade("existente", "novo", campos, chaves, chaves, dia=dia)
            # SQLite aceita um argumento em DISTINCT. O par de datas é não nulo e o array preserva a tupla.
            resultados = [[dict(r) for r in db.execute(s.replace("count(DISTINCT data_emissao, data_referencia)",
                                                    "count(DISTINCT json_array(data_emissao, data_referencia))"))] for s in consultas]
            return comparar_paridade(*resultados)

        a, b = comparar(None), comparar("data_referencia")
        return {"automatico": {"dias_divergentes": a["dias_divergentes"], "ultima_posicao": a["ultimo_dia"]},
                "dia_explicito": {"dias_divergentes": b["dias_divergentes"], "ultima_posicao": b["ultimo_dia"]}}


if __name__ == "__main__":
    registros = json.loads((genie.PASTA / "avaliacao.json").read_text(encoding="utf-8"))
    troca = verificar_troca_de_medidas()
    relacao = verificar_chave_nula()
    taxa = verificar_taxa(registros)
    grao = verificar_grao()
    assert troca["original_aprovada"] and not troca["troca_aprovada"]
    assert relacao["cardinalidade"] == "indeterminada" and relacao["perguntas_g3"]
    assert taxa["aprovada"]
    assert grao["automatico"]["dias_divergentes"] == 0
    assert grao["dia_explicito"]["dias_divergentes"] == 2
    print(json.dumps({"gabarito": conferir_gabarito(registros), "troca_de_medidas": troca,
                      "origem_sem_chave": relacao, "taxa": taxa, "grao": grao,
                      "baixa_retroativa": ensaiar_baixa()}, ensure_ascii=False, indent=2))

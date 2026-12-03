"""Coerência das versões (SCD2) gravadas na fato histórica (C19, L120; achado 1 da reavaliação de 02/12).

Cada foto da fato guarda a versão do cliente e a da apólice vigentes no dia (`cliente_versao_sk`, `apolice_versao_sk`).
As dimensões de versão são recalculadas inteiras a cada carga, e a chave de uma versão depende do dia em que ela começa
(`xxhash64(id, data_extracao)`). Um evento atrasado pode mover esse início: a chave muda, e as fotos fora do intervalo
regravado ficam apontando para uma versão que saiu da dimensão. O saldo continua certo, mas a consulta por perfil histórico
perde a linha, sem erro nenhum.

Três passos, logo depois da troca do intervalo no notebook 30:
  1. conferência da fato inteira, só com junções por igualdade (sem junção por intervalo nas 34 milhões de linhas);
     uma linha é incoerente quando
       - tem versão gravada, mas a versão não existe, é de outro dono ou não cobre o dia da foto; ou
       - não tem versão gravada, mas o dono já tinha versão naquele dia (as versões de um dono cobrem, sem buraco,
         do primeiro início em diante: `vigente_ate` de uma é o `vigente_de` da seguinte);
  2. reconciliação: MERGE só nas linhas incoerentes, com a mesma junção por intervalo do notebook 30, restrita a elas;
     se a dimensão tivesse duas versões cobrindo o mesmo dia, o MERGE recusa a fonte duplicada e a tarefa falha;
  3. portão: confere de novo e falha a tarefa se sobrar qualquer linha incoerente. Estado não provado não passa (L119).

Este módulo só monta o SQL. O gerador copia o arquivo para dentro do notebook 30; o mesmo SQL roda em SQLite no teste
sem rede (`carga_diaria/ensaios/coerencia_versoes.py testar`) e numa cópia pequena no workspace (`... rodar`).
"""

import json

# coluna da versão na fato, dimensão de versão, coluna do dono na dimensão, coluna do dono na fato
# (as mesmas junções do notebook 30: cliente por cliente_sk = xxhash64(cliente_id), apólice por numero_apolice)
VERSOES = (
    ("cliente_versao_sk", "dim_cliente_versao", "cliente_sk", "cliente_sk"),
    ("apolice_versao_sk", "dim_apolice_versao", "numero_apolice", "numero_apolice"),
)
CHAVE = ("data_referencia_sk", "pendencia_id")


def _dia(coluna):
    """Dia da foto como data. Em SQLite o teste registra uma função to_date com o mesmo resultado."""
    return f"to_date(CAST({coluna} AS STRING), 'yyyyMMdd')"


def _donos():
    return list(dict.fromkeys(df for _, _, _, df in VERSOES))


def _alguma():
    return "(" + " + ".join(f"m._inc{i}" for i in range(len(VERSOES))) + ") > 0"


def _marcadas(fato, gold):
    """CTE m: uma linha por foto (chave, donos, dia) com _inc0, _inc1... = 1 quando a versão daquela coluna está incoerente."""
    cols = ", ".join(dict.fromkeys([*CHAVE, *(c for c, _, _, _ in VERSOES), *_donos()]))
    ctes = [f"f AS (SELECT {cols}, {_dia('data_referencia_sk')} AS _d FROM {fato})"]
    juncoes, marcas = [], []
    for i, (col, dim, dono_dim, dono_fato) in enumerate(VERSOES):
        ctes.append(f"i{i} AS (SELECT {dono_dim} AS _dono, min(vigente_de) AS _ini FROM {gold}.{dim} GROUP BY {dono_dim})")
        juncoes.append(f"LEFT JOIN {gold}.{dim} d{i} ON d{i}.{col} = f.{col}\n"
                       f"  LEFT JOIN i{i} ON i{i}._dono = f.{dono_fato}")
        marcas.append(
            f"CASE WHEN (f.{col} IS NOT NULL AND (d{i}.{col} IS NULL OR f.{dono_fato} IS NULL OR d{i}.{dono_dim} <> f.{dono_fato}\n"
            f"                 OR f._d < d{i}.vigente_de OR (d{i}.vigente_ate IS NOT NULL AND f._d >= d{i}.vigente_ate)))\n"
            f"         OR (f.{col} IS NULL AND i{i}._ini IS NOT NULL AND f._d >= i{i}._ini) THEN 1 ELSE 0 END AS _inc{i}")
    sel = ", ".join(f"f.{c}" for c in [*CHAVE, *_donos(), "_d"])
    return ("WITH " + ",\n".join(ctes) + ",\nm AS (\n  SELECT " + sel + ",\n  "
            + ",\n  ".join(marcas) + "\n  FROM f\n  " + "\n  ".join(juncoes) + "\n)\n")


def sql_conferencia(fato, gold):
    """Contagem: linhas conferidas, incoerentes por coluna de versão e linhas com alguma incoerência."""
    por_coluna = ", ".join(f"coalesce(sum(m._inc{i}), 0) AS {col}" for i, (col, _, _, _) in enumerate(VERSOES))
    return (_marcadas(fato, gold) + f"SELECT count(*) AS conferidas, (SELECT count(*) FROM {fato}) AS total, {por_coluna},\n"
            f"       coalesce(sum(CASE WHEN {_alguma()} THEN 1 ELSE 0 END), 0) AS incoerentes\nFROM m")


def sql_contagem_incoerentes(fato, gold):
    """Uma coluna só (incoerentes): a forma de regra SQL do contrato de dados (contratos/, mustBe: 0)."""
    return _marcadas(fato, gold) + f"SELECT count(*) AS incoerentes FROM m WHERE {_alguma()}"


def sql_fonte_reconciliacao(fato, gold):
    """Só as linhas incoerentes, com as versões de novo resolvidas pela vigência (a junção do notebook 30)."""
    juncoes = "\n".join(
        f"LEFT JOIN {gold}.{dim} v{i} ON v{i}.{dono_dim} = m.{dono_fato} AND m._d >= v{i}.vigente_de"
        f" AND (v{i}.vigente_ate IS NULL OR m._d < v{i}.vigente_ate)"
        for i, (col, dim, dono_dim, dono_fato) in enumerate(VERSOES))
    novas = ", ".join(f"v{i}.{col} AS _novo_{col}" for i, (col, _, _, _) in enumerate(VERSOES))
    return (_marcadas(fato, gold) + f"SELECT {', '.join(f'm.{c}' for c in CHAVE)}, {novas}\nFROM m\n{juncoes}\n"
            f"WHERE {_alguma()}")


def sql_reconciliar(fato, gold):
    """MERGE (Delta) que troca só as colunas de versão das linhas incoerentes."""
    on = " AND ".join(f"t.{c} = s.{c}" for c in CHAVE)
    sets = ", ".join(f"t.{col} = s._novo_{col}" for col, _, _, _ in VERSOES)
    return (f"MERGE INTO {fato} AS t\nUSING (\n{sql_fonte_reconciliacao(fato, gold)}\n) AS s\nON {on}\n"
            f"WHEN MATCHED THEN UPDATE SET {sets}")


def sql_reconciliar_sqlite(fato, gold):
    """O mesmo passo para o teste em SQLite, que não tem MERGE (UPDATE ... FROM, SQLite 3.33 ou mais novo)."""
    on = " AND ".join(f"{fato}.{c} = s.{c}" for c in CHAVE)
    sets = ", ".join(f"{col} = s._novo_{col}" for col, _, _, _ in VERSOES)
    return f"UPDATE {fato} SET {sets}\nFROM (\n{sql_fonte_reconciliacao(fato, gold)}\n) AS s\nWHERE {on}"


class VersoesIncoerentes(Exception):
    """A fato tem versão que não confere com as dimensões de versão, ou a conferência não conseguiu provar que tem."""


def _numeros(linha):
    return {k: int(v) for k, v in dict(linha).items()}


def garantir_coerencia(fato, gold, consultar, reconciliar, sql_merge=sql_reconciliar):
    """Confere a fato inteira, reconcilia só as linhas incoerentes e reconfere (o portão).

    consultar(sql) devolve a primeira linha como dicionário; reconciliar(sql) executa o MERGE e devolve quantas linhas
    trocou. Falha (VersoesIncoerentes) quando:
      - a conferência não viu todas as linhas da fato (versão duplicada na dimensão multiplicaria linhas);
      - o MERGE trocou um número de linhas diferente do que a conferência apontou;
      - sobrou alguma linha incoerente depois da reconciliação.
    Devolve o relatório que vai para a saída da tarefa.
    """
    cols = [c for c, _, _, _ in VERSOES]
    antes = _numeros(consultar(sql_conferencia(fato, gold)))
    rel = {"conferidas": antes["conferidas"], "total_da_fato": antes["total"],
           "incoerentes_antes": {c: antes[c] for c in cols}, "linhas_incoerentes_antes": antes["incoerentes"],
           "corrigidas": 0}
    if antes["conferidas"] != antes["total"]:
        raise VersoesIncoerentes(f"conferência viu {antes['conferidas']} de {antes['total']} linhas: " + json.dumps(rel))
    depois = antes
    if antes["incoerentes"]:
        rel["corrigidas"] = int(reconciliar(sql_merge(fato, gold)))
        depois = _numeros(consultar(sql_conferencia(fato, gold)))
        if rel["corrigidas"] != antes["incoerentes"]:
            raise VersoesIncoerentes(f"MERGE trocou {rel['corrigidas']} linhas, a conferência apontou {antes['incoerentes']}: "
                                     + json.dumps(rel))
    rel["incoerentes_depois"] = {c: depois[c] for c in cols}
    rel["linhas_incoerentes_depois"] = depois["incoerentes"]
    if depois["incoerentes"] != 0 or depois["conferidas"] != depois["total"]:
        raise VersoesIncoerentes("versões incoerentes depois da reconciliação: " + json.dumps(rel))
    return rel

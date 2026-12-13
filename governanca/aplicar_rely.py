"""RELY nas 17 chaves primárias da gold, com prova de unicidade e medição antes/depois.

Por quê: com `RELY` o otimizador confia que a chave é única e pode eliminar um LEFT JOIN com a dimensão quando a consulta
não usa nenhuma coluna dela (a visão `ontologia.posicao_carteira` junta 9 dimensões; uma pergunta só sobre o saldo por
dia não precisa de nenhuma). O Databricks não valida chaves: declarar RELY numa chave que não é única daria resultado
errado, por isso `verificar` roda antes e `aplicar` recusa se houver duplicata ou nulo.

Só as chaves PRIMÁRIAS ganham RELY. As chaves estrangeiras das duas fatos (17 na snapshot, 13 na das baixas) continuam
sem RELY: a de forma de pagamento tem órfãs de propósito (NAO_CADASTRADA), as das versões ficam nulas na chave natural
nula, e RELY numa estrangeira deixaria o otimizador trocar o LEFT JOIN por INNER JOIN.

Não existe "ALTER CONSTRAINT ... RELY": a chave é removida e declarada de novo. Remover a chave de uma dimensão exige
CASCADE, que apaga as chaves estrangeiras da fato que apontam para ela; `aplicar` as recria no fim, iguais às de antes
(mesmos nomes, sem RELY). O script é idempotente: rodar de novo pula o que já está certo e recria o que faltar.

Uso:
    python3 aplicar_rely.py verificar          # unicidade e nulos das 17 chaves (só leitura)
    python3 aplicar_rely.py medir antes        # plano (junções e dimensões lidas), tempo e resultado das consultas
    python3 aplicar_rely.py aplicar            # RELY nas PKs + recria as FKs
    python3 aplicar_rely.py medir depois
    python3 aplicar_rely.py conferir           # 17 PK com RELY, 17 + 13 FK sem RELY
"""
import json
import pathlib
import re
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from sql_util import CotaEsgotada, executar  # noqa: E402

GOLD = "pos_venda.gold"
FATO = "fact_pagamento_pendente_snapshot"
SAIDA = pathlib.Path(__file__).resolve().parent / "rely"

# tabela -> colunas da chave primária (as mesmas de carga_diaria/gerar_carga.py)
PKS = {
    # papel_cobertura no grão da ponte desde 26/11: VIDA_QA_COB_DUPLICADA põe a mesma cobertura como principal e adicional
    "bridge_apolice_cobertura": ["apolice_sk", "cobertura_sk", "papel_cobertura"], "dim_apolice": ["apolice_sk"], "dim_cliente": ["cliente_sk"],
    "dim_cobertura": ["cobertura_sk"], "dim_corretor": ["corretor_sk"], "dim_data": ["data_sk"],
    "dim_faixa_atraso": ["faixa_atraso_sk"], "dim_forma_pagamento": ["forma_pagamento_sk"],
    "dim_motivo_pendencia": ["motivo_pendencia_sk"], "dim_periodicidade": ["periodicidade_sk"],
    "dim_ponto_venda": ["ponto_venda_sk"], "dim_produto": ["produto_sk"], "dim_status_cobranca": ["status_cobranca_sk"],
    FATO: ["data_referencia_sk", "pendencia_id"],
    # versões (SCD2) e fato das baixas, 28/11/2026: nascem com PK RELY nos notebooks 20 e 35
    "dim_apolice_versao": ["apolice_versao_sk"], "dim_cliente_versao": ["cliente_versao_sk"],
    # 12/12/2026 (N101): a fact_baixa virou visão sobre a fato de movimentos, que nasce com PK RELY no notebook 35
    "fact_movimento_financeiro": ["movimento_sk"],
    # 13/12/2026: ciclo da pendência (N102) e fechamento mensal (N104), com PK RELY nos notebooks 36 e 37
    "fact_ciclo_pendencia": ["pendencia_id"], "fact_fechamento_mensal": ["fechamento_sk"],
}
# chaves estrangeiras da fato (coluna, dimensão, coluna da dimensão): as mesmas de 30_fato_snapshot, SEM RELY
FKS = [("cliente_sk", "dim_cliente", "cliente_sk"), ("apolice_sk", "dim_apolice", "apolice_sk"), ("produto_sk", "dim_produto", "produto_sk"),
       ("corretor_sk", "dim_corretor", "corretor_sk"), ("ponto_venda_sk", "dim_ponto_venda", "ponto_venda_sk"),
       ("periodicidade_sk", "dim_periodicidade", "periodicidade_sk"), ("forma_pagamento_sk", "dim_forma_pagamento", "forma_pagamento_sk"),
       ("status_cobranca_sk", "dim_status_cobranca", "status_cobranca_sk"), ("motivo_pendencia_sk", "dim_motivo_pendencia", "motivo_pendencia_sk"),
       ("faixa_atraso_sk", "dim_faixa_atraso", "faixa_atraso_sk"), ("data_referencia_sk", "dim_data", "data_sk"),
       ("data_vencimento_sk", "dim_data", "data_sk"), ("data_emissao_apolice_sk", "dim_data", "data_sk"),
       ("data_entrada_pendencia_sk", "dim_data", "data_sk"), ("data_ultima_tentativa_sk", "dim_data", "data_sk"),
       ("apolice_versao_sk", "dim_apolice_versao", "apolice_versao_sk"), ("cliente_versao_sk", "dim_cliente_versao", "cliente_versao_sk")]
# chaves estrangeiras da fato de movimentos: as mesmas do notebook 35 (carga_diaria/movimentos.py), SEM RELY
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "carga_diaria"))
import movimentos as _MOVS  # noqa: E402
FKS_MOV = _MOVS.FKS
# até 12/12/2026, as da fact_baixa (tabela); ficam para a leitura do histórico, fora de FATOS
FKS_BAIXA = [("cliente_sk", "dim_cliente", "cliente_sk"), ("cliente_versao_sk", "dim_cliente_versao", "cliente_versao_sk"),
             ("apolice_sk", "dim_apolice", "apolice_sk"), ("apolice_versao_sk", "dim_apolice_versao", "apolice_versao_sk"),
             ("produto_sk", "dim_produto", "produto_sk"), ("corretor_sk", "dim_corretor", "corretor_sk"),
             ("ponto_venda_sk", "dim_ponto_venda", "ponto_venda_sk"), ("periodicidade_sk", "dim_periodicidade", "periodicidade_sk"),
             ("forma_pagamento_sk", "dim_forma_pagamento", "forma_pagamento_sk"), ("motivo_pendencia_sk", "dim_motivo_pendencia", "motivo_pendencia_sk"),
             ("faixa_atraso_sk", "dim_faixa_atraso", "faixa_atraso_sk"), ("data_baixa_sk", "dim_data", "data_sk"),
             ("data_vencimento_sk", "dim_data", "data_sk")]
# (fato, prefixo do nome da FK, lista)
import ciclo as _CICLO  # noqa: E402
import fechamento as _FECH  # noqa: E402
FATOS = [(FATO, "fk_fact_", FKS), ("fact_movimento_financeiro", "fk_mov_", FKS_MOV),
         ("fact_ciclo_pendencia", "fk_ciclo_", _CICLO.FKS), ("fact_fechamento_mensal", "fk_fech_", _FECH.FKS)]

# consultas medidas: perguntas típicas da Genie e dos painéis, e a fonte do Power BI
CONSULTAS = {
    "saldo_por_dia (metric view, sem dimensões)":
        "SELECT `Data de referência`, MEASURE(`Saldo em aberto`) AS saldo FROM pos_venda.ontologia.mv_carteira_em_aberto GROUP BY ALL",
    "saldo_por_produto (metric view, 1 dimensão)":
        "SELECT `Produto`, MEASURE(`Saldo em aberto`) AS saldo FROM pos_venda.ontologia.mv_carteira_em_aberto "
        "WHERE `Foto mais recente` GROUP BY ALL",
    "bi.carteira_diaria (fonte do Power BI)": "SELECT * FROM pos_venda.bi.carteira_diaria",
}


def sql(s):
    estado, erro, linhas = executar(s)
    if estado != "SUCCEEDED":
        raise RuntimeError(f"{s[:90]}... -> {estado}: {erro[:300]}")
    return linhas


def estado_pk(tabela):
    """(tem PK, tem RELY) lidos do SHOW CREATE TABLE (o information_schema não expõe RELY)."""
    return estado_pk_colunas(tabela)[:2]


def estado_pk_colunas(tabela):
    """(tem PK, tem RELY, colunas da PK declarada)."""
    txt = sql(f"SHOW CREATE TABLE {GOLD}.{tabela}")[0]["createtab_stmt"]
    m = re.search(rf"CONSTRAINT `pk_{tabela}` PRIMARY KEY \(([^)]*)\)( RELY)?", txt)
    cols = [c.strip(" `") for c in m.group(1).split(",")] if m else []
    return bool(m), bool(m and m.group(2)), cols


def fks_existentes():
    linhas = sql("SELECT constraint_name FROM pos_venda.information_schema.referential_constraints WHERE constraint_schema = 'gold'")
    return {r["constraint_name"] for r in linhas}


def verificar():
    problemas = 0
    for t, cols in PKS.items():
        chave = cols[0] if len(cols) == 1 else f"struct({', '.join(cols)})"
        nulos = " OR ".join(f"{c} IS NULL" for c in cols)
        r = sql(f"SELECT count(*) AS n, count(DISTINCT {chave}) AS distintos, count_if({nulos}) AS nulos FROM {GOLD}.{t}")[0]
        n, d, z = int(r["n"]), int(r["distintos"]), int(r["nulos"])
        ok = n == d and z == 0
        problemas += not ok
        print(f"{'OK ' if ok else 'ERRO'} {t:36} linhas={n:>9}  distintas={d:>9}  nulos={z}")
    print("chaves únicas e sem nulo:", f"{len(PKS) - problemas}/{len(PKS)}")
    return problemas


def plano(consulta):
    txt = sql(f"EXPLAIN EXTENDED {consulta}")[0]["plan"]
    otimizado = txt.split("== Optimized Logical Plan ==")[1].split("== Physical Plan ==")[0]
    juncoes = len(re.findall(r"\bJoin (LeftOuter|Inner|LeftSemi|LeftAnti|RightOuter|FullOuter|Cross)\b", otimizado))
    dims = sorted(set(re.findall(r"pos_venda\.gold\.(dim_[a-z_]+|bridge_[a-z_]+)", otimizado)))
    return juncoes, dims


def medir(rotulo):
    SAIDA.mkdir(exist_ok=True)
    res = {"rotulo": rotulo, "quando": time.strftime("%Y-%m-%d %H:%M:%S"), "consultas": {}}
    for nome, c in CONSULTAS.items():
        juncoes, dims = plano(c)
        tempos = []
        for i in range(2):     # a 2ª execução é a medida (warehouse acordado); o comentário evita o cache de resultado
            t0 = time.time()
            linhas = sql(f"/* rely {rotulo} {time.time():.0f} {i} */ SELECT count(*) AS linhas, "
                         f"CAST(sum(hash(*)) AS STRING) AS assinatura FROM ({c})")
            tempos.append(round(time.time() - t0, 1))
        res["consultas"][nome] = {"juncoes": juncoes, "dimensoes_lidas": dims, "segundos": tempos[1],
                                  "linhas": int(linhas[0]["linhas"]), "assinatura": linhas[0]["assinatura"]}
        print(f"{nome:46} junções={juncoes}  dimensões={len(dims)}  {tempos[1]:>5}s  linhas={linhas[0]['linhas']}")
    (SAIDA / f"medicao_{rotulo}.json").write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return res


def aplicar():
    if verificar():
        sys.exit("há chave duplicada ou nula: RELY não aplicado")
    for t, cols in PKS.items():
        tem_pk, tem_rely, atuais = estado_pk_colunas(t)
        if tem_rely and atuais == cols:
            print(f"já tinha RELY  {t}")
            continue
        if tem_pk:
            # DROP ... CASCADE remove as FKs que apontam para esta PK; o laço de FKS abaixo as recria
            sql(f"ALTER TABLE {GOLD}.{t} DROP PRIMARY KEY CASCADE")
            print(f"PK refeita     {t}: {atuais} -> {cols}" if atuais != cols else f"PK sem RELY   {t}")
        for c in cols:   # coluna de PK precisa ser NOT NULL
            sql(f"ALTER TABLE {GOLD}.{t} ALTER COLUMN {c} SET NOT NULL")
        sql(f"ALTER TABLE {GOLD}.{t} ADD CONSTRAINT pk_{t} PRIMARY KEY ({', '.join(cols)}) RELY")
        print(f"RELY aplicado  {t}")
    existentes = fks_existentes()
    for fato, prefixo, fks in FATOS:
        for col, dim, dcol in fks:
            nome = f"{prefixo}{col}"
            if nome not in existentes:
                sql(f"ALTER TABLE {GOLD}.{fato} ADD CONSTRAINT {nome} FOREIGN KEY ({col}) REFERENCES {GOLD}.{dim}({dcol})")
                print(f"FK recriada    {nome} (sem RELY)")


def conferir():
    com_rely = sum(estado_pk(t)[1] for t in PKS)
    ok = com_rely == len(PKS)
    partes = [f"PK com RELY: {com_rely}/{len(PKS)}"]
    for fato, prefixo, esperadas in FATOS:
        txt = sql(f"SHOW CREATE TABLE {GOLD}.{fato}")[0]["createtab_stmt"]
        fks = re.findall(rf"CONSTRAINT `({prefixo}[a-z_]+)` FOREIGN KEY \([^)]*\) REFERENCES [^)]*\)( RELY)?", txt)
        fk_rely = [n for n, r in fks if r]
        partes.append(f"FK em {fato}: {len(fks)}/{len(esperadas)}, com RELY: {len(fk_rely)} {fk_rely or ''}".rstrip())
        ok = ok and len(fks) == len(esperadas) and not fk_rely
    print(" · ".join(partes))
    return 0 if ok else 1


if __name__ == "__main__":
    acao = sys.argv[1] if len(sys.argv) > 1 else "verificar"
    try:
        if acao == "verificar":
            sys.exit(1 if verificar() else 0)
        elif acao == "medir":
            medir(sys.argv[2] if len(sys.argv) > 2 else "agora")
        elif acao == "aplicar":
            aplicar()
            sys.exit(conferir())
        elif acao == "conferir":
            sys.exit(conferir())
        else:
            sys.exit(__doc__)
    except CotaEsgotada as e:
        sys.exit(f"warehouse indisponível (cota diária do Free Edition): {e}")

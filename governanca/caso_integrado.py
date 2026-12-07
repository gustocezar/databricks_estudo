"""Caso integrado: a pergunta da diretoria respondida da gold, com a conta que fecha entre as partes.

A pergunta: quantos clientes ativos temos, em quais produtos, quantas parcelas foram pagas e quantos clientes estão
inadimplentes hoje, com evidência. A resposta junta as duas fatos e as dimensões da gold numa só leitura e confere:

- as partes somam o todo (clientes ativos + sem apólice ativa = carteira; a soma por produto = o total);
- os números são os mesmos das fichas dos KPIs (P52): inadimplentes, pendências, saldo e valor pago;
- a história não se contradiz (pendência em aberto que já foi paga, baixa em dobro).

O que não reprova, mas precisa de explicação, vira achado, com o incidente que o explica (chave órfã, I34; produto
novo, I31). É o critério de aceite da próxima versão (docs/VERSOES.md): a resposta sai daqui e a conta fecha.

    python3 governanca/caso_integrado.py testar            # sem rede
    python3 governanca/caso_integrado.py conferir [--gravar]   # warehouse; grava governanca/caso_integrado/

Só chaves substitutas e contagens: nenhum dado pessoal sai daqui (decisão da ontologia).
"""
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

G = "pos_venda.gold"
FATO = f"{G}.fact_pagamento_pendente_snapshot"
BAIXA = f"{G}.fact_baixa"
QUARENTENA = "pos_venda.silver.pendencia_evento_quarentena"
EVENTO = "pos_venda.silver.pendencia_evento"
ATUAL = "pos_venda.silver.pendencia_atual"
# I34: a chave digitada errado na NOVA ganha o sufixo -ERR; a órfã da fato é o xxhash64 dessa chave. Só o hash e o
# teste do sufixo saem da silver: nenhum valor de chave natural sai da consulta.
USO_PERMITIDO = r"xxhash64\(cliente_id\)|cliente_id LIKE '%-ERR'"
SAIDA = os.path.join(AQUI, "caso_integrado")
ATIVA = "ATIVA"
KPIS = {"inadimplentes": "clientes_com_pendencia", "pendencias_em_aberto": "pendencias_em_aberto",
        "saldo_em_aberto": "saldo_em_aberto", "valor_pago": "valor_recuperado"}
PESSOAIS = r"\b(cliente_id|cliente_cpf|cliente_rg|cliente_nome|cliente_email|cliente_celular|cliente_telefone_fixo)\b"

BASE = f"""WITH cart AS (
  SELECT DISTINCT apolice_sk, cliente_sk, produto_sk FROM {FATO}
  UNION SELECT DISTINCT apolice_sk, cliente_sk, produto_sk FROM {BAIXA}),
cli AS (
  SELECT c.cliente_sk, max(CASE WHEN a.status_apolice = '{ATIVA}' THEN 1 ELSE 0 END) AS ativo
  FROM cart c LEFT JOIN {G}.dim_apolice a USING (apolice_sk) GROUP BY c.cliente_sk),
ab AS (SELECT * FROM {FATO} WHERE data_referencia_sk = (SELECT max(data_referencia_sk) FROM {FATO}))"""


def sql_resposta():
    """Uma linha: a resposta e as conferências da história."""
    return BASE + f""",
err AS (
  SELECT DISTINCT 'cliente' AS k, xxhash64(cliente_id) AS sk FROM {EVENTO} WHERE cliente_id LIKE '%-ERR'
  UNION SELECT DISTINCT 'apolice', xxhash64(numero_apolice) FROM {EVENTO} WHERE numero_apolice LIKE '%-ERR'
  UNION SELECT DISTINCT 'produto', xxhash64(produto_codigo) FROM {EVENTO} WHERE produto_codigo LIKE '%-ERR'),
nula AS (
  -- I19: uma atualização chega sem número de apólice e passa a barreira; o estado atual fica sem apólice, a
  -- dim_apolice nasce do estado atual e a chave das fotos anteriores fica órfã
  SELECT DISTINCT xxhash64(e.numero_apolice) AS sk FROM {EVENTO} e
  JOIN {ATUAL} a ON a.pendencia_id = e.pendencia_id AND a.numero_apolice IS NULL
  WHERE e.numero_apolice IS NOT NULL AND e.numero_apolice NOT LIKE '%-ERR')
SELECT
  (SELECT max(data_referencia_sk) FROM ab) AS data_referencia,
  (SELECT count(*) FROM cli) AS clientes_carteira,
  (SELECT sum(ativo) FROM cli) AS clientes_ativos,
  (SELECT count(*) FROM cli WHERE ativo = 0) AS clientes_sem_apolice_ativa,
  (SELECT count(DISTINCT apolice_sk) FROM cart) AS apolices,
  (SELECT count(DISTINCT produto_sk) FROM cart) AS produtos_na_carteira,
  (SELECT count(*) FROM {G}.dim_produto) AS produtos_cadastrados,
  (SELECT count(*) FROM {BAIXA}) AS parcelas_pagas,
  (SELECT sum(valor_pago) FROM {BAIXA}) AS valor_pago,
  (SELECT count(DISTINCT cliente_sk) FROM ab) AS inadimplentes,
  (SELECT count(DISTINCT ab.cliente_sk) FROM ab JOIN cli USING (cliente_sk) WHERE cli.ativo = 1) AS inadimplentes_ativos,
  (SELECT count(*) FROM ab) AS pendencias_em_aberto,
  (SELECT sum(valor_total_pendente) FROM ab) AS saldo_em_aberto,
  (SELECT count(*) FROM ab WHERE EXISTS (SELECT 1 FROM {BAIXA} b
     WHERE b.pendencia_id = ab.pendencia_id AND b.data_baixa_sk <= ab.data_referencia_sk)) AS aberta_ja_paga,
  (SELECT count(*) FROM (SELECT pendencia_id FROM {BAIXA} GROUP BY pendencia_id HAVING count(*) > 1)) AS baixa_em_dobro,
  (SELECT count(*) FROM {BAIXA} b LEFT ANTI JOIN {FATO} f ON f.pendencia_id = b.pendencia_id) AS baixa_sem_foto,
  (SELECT count(*) FROM {BAIXA} b LEFT ANTI JOIN {FATO} f ON f.pendencia_id = b.pendencia_id
     LEFT SEMI JOIN {QUARENTENA} q ON q.pendencia_id = b.pendencia_id) AS baixa_sem_foto_na_quarentena,
  (SELECT count(*) FROM {BAIXA} b LEFT ANTI JOIN {FATO} f ON f.pendencia_id = b.pendencia_id
     LEFT ANTI JOIN {QUARENTENA} q ON q.pendencia_id = b.pendencia_id
     LEFT SEMI JOIN {QUARENTENA} q2 ON q2.pendencia_id IS NULL AND q2.numero_apolice = b.numero_apolice
       AND q2.numero_parcela = b.numero_parcela) AS baixa_sem_foto_nova_sem_id,
  (SELECT count(*) FROM cli LEFT ANTI JOIN {G}.dim_cliente d USING (cliente_sk)) AS cliente_fora_dim,
  (SELECT count(*) FROM cli LEFT ANTI JOIN {G}.dim_cliente d USING (cliente_sk)
     LEFT SEMI JOIN err ON err.sk = cli.cliente_sk AND err.k = 'cliente') AS cliente_fora_dim_i34,
  (SELECT count(DISTINCT apolice_sk) FROM cart LEFT ANTI JOIN {G}.dim_apolice d USING (apolice_sk)) AS apolice_fora_dim,
  (SELECT count(DISTINCT apolice_sk) FROM cart LEFT ANTI JOIN {G}.dim_apolice d USING (apolice_sk)
     LEFT SEMI JOIN err ON err.sk = cart.apolice_sk AND err.k = 'apolice') AS apolice_fora_dim_i34,
  (SELECT count(DISTINCT apolice_sk) FROM cart LEFT ANTI JOIN {G}.dim_apolice d USING (apolice_sk)
     LEFT ANTI JOIN err ON err.sk = cart.apolice_sk AND err.k = 'apolice'
     LEFT SEMI JOIN nula ON nula.sk = cart.apolice_sk) AS apolice_fora_dim_i19,
  (SELECT count(DISTINCT produto_sk) FROM cart LEFT ANTI JOIN {G}.dim_produto d USING (produto_sk)) AS produto_fora_dim,
  (SELECT count(DISTINCT produto_sk) FROM cart LEFT ANTI JOIN {G}.dim_produto d USING (produto_sk)
     LEFT SEMI JOIN err ON err.sk = cart.produto_sk AND err.k = 'produto') AS produto_fora_dim_i34"""


def sql_por_produto():
    """A mesma resposta aberta por categoria de produto: a soma das partes tem de dar o total."""
    return BASE + f""",
pg AS (SELECT produto_sk, count(*) AS parcelas_pagas, sum(valor_pago) AS valor_pago FROM {BAIXA} GROUP BY produto_sk),
pa AS (SELECT produto_sk, count(*) AS pendencias_em_aberto, sum(valor_total_pendente) AS saldo_em_aberto,
              count(DISTINCT cliente_sk) AS inadimplentes FROM ab GROUP BY produto_sk),
pc AS (SELECT c.produto_sk, count(DISTINCT c.cliente_sk) AS clientes_ativos FROM cart c
       JOIN {G}.dim_apolice a USING (apolice_sk) WHERE a.status_apolice = '{ATIVA}' GROUP BY c.produto_sk),
p AS (SELECT produto_sk FROM pg UNION SELECT produto_sk FROM pa UNION SELECT produto_sk FROM pc)
SELECT CASE WHEN d.produto_sk IS NULL THEN 'FORA DA DIMENSÃO' ELSE coalesce(d.categoria_produto, 'SEM CATEGORIA') END AS categoria,
  count(DISTINCT p.produto_sk) AS produtos,
  coalesce(sum(pc.clientes_ativos), 0) AS clientes_ativos_somados,
  coalesce(sum(pg.parcelas_pagas), 0) AS parcelas_pagas, coalesce(sum(pg.valor_pago), 0) AS valor_pago,
  coalesce(sum(pa.pendencias_em_aberto), 0) AS pendencias_em_aberto, coalesce(sum(pa.saldo_em_aberto), 0) AS saldo_em_aberto
FROM p LEFT JOIN {G}.dim_produto d USING (produto_sk)
LEFT JOIN pg USING (produto_sk) LEFT JOIN pa USING (produto_sk) LEFT JOIN pc USING (produto_sk)
GROUP BY 1 ORDER BY saldo_em_aberto DESC"""


def kpi_sql():
    """A consulta de referência (gold) de cada KPI usado, tirada da ficha (governanca/kpis.py)."""
    import kpis as k
    ref = {i: s for i, _, c, r, _, s in k.consultas() if r}
    return {nome: ref[kpi] for nome, kpi in KPIS.items()}


def conferencias(r, por_produto, kpi):
    """(id, o que confere, esperado, obtido, ok). r: a linha da resposta; kpi: o valor de referência de cada KPI."""
    n = lambda v: None if v is None else float(v)  # noqa: E731
    soma = lambda c: round(sum(n(x[c]) for x in por_produto), 2)  # noqa: E731
    lin = [
        ("C1", "clientes ativos + sem apólice ativa = clientes da carteira",
         n(r["clientes_carteira"]), n(r["clientes_ativos"]) + n(r["clientes_sem_apolice_ativa"])),
        ("C2", "inadimplentes ativos cabem nos inadimplentes", n(r["inadimplentes"]),
         max(n(r["inadimplentes"]), n(r["inadimplentes_ativos"]))),
        ("C3", "soma por categoria das parcelas pagas = total", n(r["parcelas_pagas"]), soma("parcelas_pagas")),
        ("C4", "soma por categoria do valor pago = total", round(n(r["valor_pago"]), 2), soma("valor_pago")),
        ("C5", "soma por categoria das pendências em aberto = total", n(r["pendencias_em_aberto"]),
         soma("pendencias_em_aberto")),
        ("C6", "soma por categoria do saldo em aberto = total", round(n(r["saldo_em_aberto"]), 2), soma("saldo_em_aberto")),
        ("C7", "nenhuma pendência em aberto na foto já foi paga", 0.0, n(r["aberta_ja_paga"])),
        ("C8", "nenhuma parcela paga duas vezes", 0.0, n(r["baixa_em_dobro"])),
    ]
    for i, (nome, kpi_id) in enumerate(KPIS.items(), start=9):
        lin.append((f"C{i}", f"{nome} = KPI {kpi_id} (ficha P52)", n(kpi.get(nome)),
                    round(n(r[nome]), 2) if "valor" in nome or "saldo" in nome else n(r[nome])))
    return [(i, d, e, o, e is not None and o is not None and abs(e - o) <= 0.005) for i, d, e, o in lin]


def achados(r):
    """O que não reprova, mas precisa de explicação. Cada explicação é medida na consulta; o resto fica como sem
    explicação, com o número."""
    n = lambda c: int(r[c])  # noqa: E731
    q, z, t = n("baixa_sem_foto_na_quarentena"), n("baixa_sem_foto_nova_sem_id"), n("baixa_sem_foto")
    resto = lambda total, expl: f"; {total - expl} sem explicação" if total > expl else ""  # noqa: E731
    return [
        ("A1", "baixas de pendência que nunca apareceu numa foto", t,
         f"{q} com a entrada NOVA barrada na quarentena da silver, e {z} com a NOVA barrada sem id (`pendencia_id_nulo`, "
         f"I05; achada pela apólice e parcela): a pendência não chegou à foto, o pagamento chegou{resto(t, q + z)}"),
        ("A2", "clientes das fatos fora da dim_cliente", n("cliente_fora_dim"),
         f"{n('cliente_fora_dim_i34')} são a chave digitada errado na NOVA e corrigida depois (I34, sufixo -ERR na silver)"
         + resto(n("cliente_fora_dim"), n("cliente_fora_dim_i34"))),
        ("A3", "apólices das fatos fora da dim_apolice", n("apolice_fora_dim"),
         f"{n('apolice_fora_dim_i34')} pela mesma causa (I34) e {n('apolice_fora_dim_i19')} por uma atualização sem número "
         "de apólice que passou a barreira (I19: o estado atual ficou sem apólice); sem a apólice, o cliente conta como "
         "sem apólice ativa" + resto(n("apolice_fora_dim"), n("apolice_fora_dim_i34") + n("apolice_fora_dim_i19"))),
        ("A4", "produtos das fatos fora da dim_produto", n("produto_fora_dim"),
         f"{n('produto_fora_dim_i34')} pela mesma causa (I34); aparece como FORA DA DIMENSÃO"
         + resto(n("produto_fora_dim"), n("produto_fora_dim_i34"))),
    ]


def markdown(r, por_produto, conf, ach):
    br = lambda v, c=0: f"{float(v):,.{c}f}".replace(",", "X").replace(".", ",").replace("X", ".")  # noqa: E731
    d = str(r["data_referencia"])
    ok = all(c[4] for c in conf)
    L = ["# Caso integrado · a pergunta da diretoria respondida da gold", "",
         "> Gerado por `governanca/caso_integrado.py conferir --gravar`. Não edite: rode de novo.", "",
         "**Pergunta:** quantos clientes ativos temos, em quais produtos, quantas parcelas foram pagas e quantos clientes",
         "estão inadimplentes hoje, com evidência?", "",
         f"**Foto de referência:** {d[6:8]}/{d[4:6]}/{d[:4]} (a mais recente da carteira). **A conta fecha:** "
         f"{'sim' if ok else 'NÃO'} ({sum(c[4] for c in conf)} de {len(conf)} conferências).", "",
         "## Resposta", "",
         "| Pergunta | Resposta | Definição |", "|---|---|---|",
         f"| Clientes ativos | {br(r['clientes_ativos'])} de {br(r['clientes_carteira'])} na carteira | ao menos uma apólice "
         f"com `status_apolice = '{ATIVA}'` (a carteira são os clientes com parcela nas fatos) |",
         f"| Produtos | {br(r['produtos_na_carteira'])} na carteira ({br(r['produtos_cadastrados'])} cadastrados) | "
         "produtos com parcela nas fatos |",
         f"| Parcelas pagas | {br(r['parcelas_pagas'])}, R$ {br(r['valor_pago'], 2)} | baixas em `fact_baixa`, todo o "
         "período |",
         f"| Inadimplentes hoje | {br(r['inadimplentes'])} clientes ({br(r['inadimplentes_ativos'])} com apólice ativa), "
         f"{br(r['pendencias_em_aberto'])} pendências, R$ {br(r['saldo_em_aberto'], 2)} | ao menos uma pendência na foto "
         "mais recente; saldo semiaditivo, só a foto do dia |", "",
         "## Por categoria de produto", "",
         "Clientes ativos somados por categoria passam do total quando o cliente tem apólices em mais de uma categoria.", "",
         "| Categoria | Produtos | Clientes ativos | Parcelas pagas | Valor pago (R$) | Pendências em aberto | Saldo (R$) |",
         "|---|---:|---:|---:|---:|---:|---:|"]
    for x in por_produto:
        L.append(f"| {x['categoria']} | {br(x['produtos'])} | {br(x['clientes_ativos_somados'])} | {br(x['parcelas_pagas'])} "
                 f"| {br(x['valor_pago'], 2)} | {br(x['pendencias_em_aberto'])} | {br(x['saldo_em_aberto'], 2)} |")
    L += ["", "## Conferências (a conta fecha)", "", "| # | O que confere | Esperado | Obtido | |", "|---|---|---:|---:|---|"]
    for i, desc, e, o, k in conf:
        L.append(f"| {i} | {desc} | {br(e, 2)} | {br(o, 2)} | {'ok' if k else 'FALHA'} |")
    L += ["", "## Achados (não reprovam; a explicação é medida)", "", "| # | O quê | Quantos | Explicação |", "|---|---|---:|---|"]
    for i, desc, q, exp in ach:
        L.append(f"| {i} | {desc} | {br(q)} | {exp} |")
    L += ["", "Fontes: `pos_venda.gold` (fatos `fact_pagamento_pendente_snapshot` e `fact_baixa`; dimensões `dim_apolice`, "
          "`dim_cliente`, `dim_produto`), as fichas dos KPIs (`governanca/kpis.py`, P52) e os incidentes de "
          "`carga_diaria/gerar_carga.py`.", ""]
    return "\n".join(L)


def conferir(gravar=False):
    import sql_util as su
    e, err, linhas = su.executar(sql_resposta(), espera=1800)
    if e != "SUCCEEDED":
        sys.exit(f"resposta: {e} {err[:300]}")
    r = linhas[0]
    e, err, por_produto = su.executar(sql_por_produto(), espera=1800)
    if e != "SUCCEEDED":
        sys.exit(f"por produto: {e} {err[:300]}")
    kpi = {}
    for nome, s in kpi_sql().items():
        e, err, l = su.executar(s)
        kpi[nome] = l[0]["v"] if e == "SUCCEEDED" and l else None
    conf, ach = conferencias(r, por_produto, kpi), achados(r)
    for i, d, esp, obt, ok in conf:
        print(f"{'ok   ' if ok else 'FALHA'} {i} {d}: esperado {esp}, obtido {obt}")
    for i, d, q, _ in ach:
        print(f"achado {i} {d}: {q}")
    if gravar:
        os.makedirs(SAIDA, exist_ok=True)
        with open(os.path.join(SAIDA, "RESPOSTA.md"), "w") as f:
            f.write(markdown(r, por_produto, conf, ach))
        with open(os.path.join(SAIDA, "resposta.json"), "w") as f:
            json.dump({"resposta": r, "por_categoria": por_produto, "kpis": kpi,
                       "conferencias": [dict(zip(("id", "descricao", "esperado", "obtido", "ok"), c)) for c in conf],
                       "achados": [dict(zip(("id", "descricao", "quantidade", "explicacao"), a)) for a in ach]},
                      f, ensure_ascii=False, indent=1)
        print("gravado em governanca/caso_integrado/")
    if not all(c[4] for c in conf):
        sys.exit("a conta não fecha")


def testar():
    casos = []
    todo = sql_resposta() + sql_por_produto()
    casos.append(("nenhuma coluna pessoal nas consultas, fora o hash e o sufixo do I34",
                  not re.search(PESSOAIS, re.sub(USO_PERMITIDO, "", todo))))
    casos.append(("saldo só da foto mais recente", "max(data_referencia_sk)" in BASE and "ab AS" in BASE))
    casos.append(("os 4 KPIs têm consulta de referência na ficha", set(kpi_sql()) == set(KPIS)))
    r = {"clientes_carteira": 10, "clientes_ativos": 7, "clientes_sem_apolice_ativa": 3, "inadimplentes": 5,
         "inadimplentes_ativos": 4, "parcelas_pagas": 6, "valor_pago": "60.00", "pendencias_em_aberto": 8,
         "saldo_em_aberto": "80.10", "aberta_ja_paga": 0, "baixa_em_dobro": 0, "baixa_sem_foto": 2, "baixa_sem_foto_na_quarentena": 1, "baixa_sem_foto_nova_sem_id": 0,
         "cliente_fora_dim_i34": 0, "apolice_fora_dim_i34": 0, "apolice_fora_dim_i19": 0, "produto_fora_dim_i34": 0,
         "cliente_fora_dim": 0, "apolice_fora_dim": 0, "produto_fora_dim": 0, "data_referencia": "20270109",
         "produtos_na_carteira": 2, "produtos_cadastrados": 2}
    pp = [{"categoria": "A", "produtos": 1, "clientes_ativos_somados": 4, "parcelas_pagas": 4, "valor_pago": "40",
           "pendencias_em_aberto": 5, "saldo_em_aberto": "50.10"},
          {"categoria": "B", "produtos": 1, "clientes_ativos_somados": 4, "parcelas_pagas": 2, "valor_pago": "20",
           "pendencias_em_aberto": 3, "saldo_em_aberto": "30"}]
    kpi = {"inadimplentes": 5, "pendencias_em_aberto": 8, "saldo_em_aberto": 80.1, "valor_pago": 60}
    c = conferencias(r, pp, kpi)
    casos.append(("conta que fecha passa nas 12 conferências", len(c) == 12 and all(x[4] for x in c)))
    c = conferencias(dict(r, clientes_ativos=8), pp, kpi)
    casos.append(("partes que não somam o todo reprovam (C1)", not c[0][4]))
    c = conferencias(r, pp, dict(kpi, saldo_em_aberto=80.2))
    casos.append(("número diferente da ficha do KPI reprova", not all(x[4] for x in c)))
    c = conferencias(dict(r, aberta_ja_paga=1), pp, kpi)
    casos.append(("pendência em aberto já paga reprova (C7)", not c[6][4]))
    c = conferencias(r, pp, dict(kpi, valor_pago=None))
    casos.append(("KPI sem valor não passa", not all(x[4] for x in c)))
    md = markdown(r, pp, conferencias(r, pp, kpi), achados(r))
    casos.append(("o relatório diz que a conta fecha", "**A conta fecha:** sim" in md and "09/01/2027" in md))
    casos.append(("o relatório não tem dado pessoal", not re.search(PESSOAIS, md)))
    casos.append(("achado sem explicação completa diz quantos faltam", "1 sem explicação" in achados(r)[0][3]))
    falhas = [n for n, ok in casos if not ok]
    for n, ok in casos:
        print(f"{'ok   ' if ok else 'FALHA'} {n}")
    print(f"{len(casos) - len(falhas)}/{len(casos)} casos")
    if falhas:
        sys.exit(1)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "testar"
    if cmd == "testar":
        testar()
    elif cmd == "conferir":
        conferir("--gravar" in sys.argv)
    else:
        sys.exit(__doc__)

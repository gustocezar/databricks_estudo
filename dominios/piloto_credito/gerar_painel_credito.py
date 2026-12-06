#!/usr/bin/env python3
"""Painel AI/BI "Piloto C08 · Crédito" (T6.3, P22): o público de negócio do piloto, uma página por fato.

  python3 dominios/piloto_credito/gerar_painel_credito.py   gera src/piloto_credito_credito.lvdash.json e o recurso do
                                                             bundle, e confere a estrutura

Públicos do piloto (D-012): negócio (este painel, ligado ao espaço Genie de negócio) e qualidade (o painel por regra da
T4A.4, ligado ao espaço Genie de qualidade). Páginas: carteira e atraso (fato snapshot da posição das parcelas) e
recebimentos (fato dos pagamentos), mais a página de filtros globais.

Regras aplicadas nos datasets:
  - todos leem as metric views da ontologia do piloto (definição única das medidas, P18);
  - saldo é SEMIADITIVO: aparece por dia ou na foto mais recente, nunca somado entre dias; abertura e fechamento do mês
    vêm da metric view no total da carteira (L86), por isso o dataset do mês não tem produto nem canal;
  - taxas e tickets são divisões de somas feitas no widget, corretas em qualquer filtro;
  - consultas com nomes simples: o catálogo vem do bundle (`dataset_catalog: ${var.catalogo_piloto}`, nome real só no
    deploy, R10) e o schema é `ontologia`.
Os helpers de widget e a conferência de estrutura são os dos painéis financeiros do pos_venda
(paineis_financeiros/gerar_paineis.py); as cores vêm de docs/marca/marca.json (ainda não é a marca da empresa).
"""
import importlib.util
import json
import pathlib

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
SAIDA = AQUI / "src" / "piloto_credito_credito.lvdash.json"
RECURSO = AQUI / "resources" / "piloto_credito.painel_credito.yml"
ESPACOS = RAIZ / "specs" / "piloto_credito" / "genie" / "espacos.json"   # gravado por governanca/genie.py criar

_spec = importlib.util.spec_from_file_location("paineis_modelo", RAIZ / "paineis_financeiros" / "gerar_paineis.py")
P = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P)
M = P.M   # docs/marca/marca.py
campo, soma, kpi, grafico, tabela, filtro, texto, pos, pagina, rot = (P.campo, P.soma, P.kpi, P.grafico, P.tabela, P.filtro,
                                                                      P.texto, P.pos, P.pagina, P.rot)
BRL, BRL_EXATO, PCT, INT = P.BRL, P.BRL_EXATO, P.PCT, P.INT

# ------------------------------------------------------------------------------------------------ datasets
DS = {
    "ds_carteira_dia": {
        "displayName": "Carteira e atraso por dia, produto e canal",
        "queryLines": [
            "WITH c AS (\n",
            "  SELECT `Data da foto` AS data, `Foto mais recente` AS atual, `Produto` AS produto, `Canal de venda` AS canal,\n",
            "         MEASURE(`Saldo devedor`) AS saldo, MEASURE(`Parcelas em aberto`) AS parcelas\n",
            "  FROM mv_carteira_em_aberto GROUP BY ALL),\n",
            "a AS (\n",
            "  SELECT `Data da foto` AS data, `Produto` AS produto, `Canal de venda` AS canal,\n",
            "         MEASURE(`Saldo em atraso`) AS saldo_atraso, MEASURE(`Saldo acima de 90 dias`) AS saldo_90,\n",
            "         MEASURE(`Parcelas em atraso`) AS parcelas_atraso\n",
            "  FROM mv_atraso GROUP BY ALL)\n",
            "SELECT c.data, c.atual, c.produto, c.canal, c.saldo, c.parcelas,\n",
            "       coalesce(a.saldo_atraso, 0) AS saldo_atraso, coalesce(a.saldo_90, 0) AS saldo_90,\n",
            "       coalesce(a.parcelas_atraso, 0) AS parcelas_atraso\n",
            "FROM c LEFT JOIN a ON a.data = c.data AND a.produto = c.produto AND a.canal = c.canal"]},
    "ds_carteira_atual": {
        "displayName": "Foto mais recente por faixa de atraso, status, produto e canal",
        "queryLines": [
            "SELECT `Data da foto` AS data, `Faixa de atraso` AS faixa_atraso, `Status da parcela` AS status,\n",
            "       `Produto` AS produto, `Canal de venda` AS canal,\n",
            "       MEASURE(`Saldo devedor`) AS saldo, MEASURE(`Parcelas em aberto`) AS parcelas\n",
            "FROM mv_carteira_em_aberto WHERE `Foto mais recente` GROUP BY ALL"]},
    "ds_carteira_mes": {
        "displayName": "Abertura, fechamento e variação de cada mês (total da carteira)",
        "queryLines": [
            "SELECT `Mês da foto` AS mes, MEASURE(`Saldo de abertura do mês`) AS abertura,\n",
            "       MEASURE(`Saldo de fechamento do mês`) AS fechamento, MEASURE(`Variação do saldo no mês`) AS variacao,\n",
            "       MEASURE(`Saldo médio diário`) AS saldo_medio\n",
            "FROM mv_carteira_em_aberto GROUP BY ALL"]},
    "ds_recebimentos": {
        "displayName": "Recebimentos por dia, mês, forma, tipo, produto e canal",
        "queryLines": [
            "SELECT `Data do pagamento` AS dia, `Mês do pagamento` AS mes, `Forma de pagamento` AS forma_pagamento,\n",
            "       `Tipo de movimento` AS tipo, `Produto` AS produto, `Canal de venda` AS canal,\n",
            "       MEASURE(`Recebimento líquido`) AS liquido, coalesce(MEASURE(`Valor pago`), 0) AS pago,\n",
            "       coalesce(MEASURE(`Valor estornado`), 0) AS estornado, MEASURE(`Pagamentos`) AS pagamentos,\n",
            "       MEASURE(`Estornos`) AS estornos\n",
            "FROM mv_recebimentos GROUP BY ALL"]},
}
P.DS.update(DS)   # P.painel() monta os datasets a partir de P.DS

PCT_ATRASO = {"name": "pct_atraso", "expression": "SUM(`saldo_atraso`) / SUM(`saldo`)"}
PCT_90 = {"name": "pct_90", "expression": "SUM(`saldo_90`) / SUM(`saldo`)"}
TAXA_ESTORNO = {"name": "taxa_estorno", "expression": "SUM(`estornado`) / SUM(`pago`)"}
TICKET = {"name": "ticket", "expression": "SUM(`pago`) / SUM(`pagamentos`)"}
DATA = {"name": "data", "expression": "`data`"}
DIA = {"name": "dia", "expression": "`dia`"}
MES = {"name": "mes", "expression": "`mes`"}
ATUAL = ["`atual` = true"]
# uma cor fixa por forma, na ordem da paleta de séries (marca.json): a cor segue a forma, não a posição (dataviz)
FORMAS = {"BOLETO": M.SERIES[0], "DEBITO_AUTOMATICO": M.SERIES[1], "DESCONTO_FOLHA": M.SERIES[2], "PIX": M.SERIES[3],
          "ESTORNO": M.SERIES[4]}

NOTA = ("O saldo é uma posição diária: aparece por dia ou na **foto mais recente** e nunca se soma entre dias. "
        "Base fictícia do piloto C08. Use **Ask Genie** para perguntas fora do painel.")

CARTEIRA = [
    texto("cab_carteira", ["## Piloto C08 · Carteira de crédito e atraso\n", "\n",
                           "Fato snapshot da posição das parcelas em aberto: saldo devedor, atraso por faixa, produto e canal, "
                           "e o fechamento de cada mês. " + NOTA + "\n"], pos(0, 0, 12, 3)),
    kpi("kpi_saldo", "ds_carteira_dia", soma("saldo"), "Saldo devedor", BRL, pos(0, 3, 3, 3), "Foto mais recente", ATUAL),
    kpi("kpi_parcelas", "ds_carteira_dia", soma("parcelas"), "Parcelas em aberto", INT, pos(3, 3, 3, 3), "Foto mais recente", ATUAL),
    kpi("kpi_pct_atraso", "ds_carteira_dia", PCT_ATRASO, "% do saldo em atraso", PCT, pos(6, 3, 3, 3),
        "Saldo com 1 dia ou mais de atraso / saldo devedor, na foto mais recente", ATUAL),
    kpi("kpi_pct_90", "ds_carteira_dia", PCT_90, "% do saldo acima de 90 dias", PCT, pos(9, 3, 3, 3),
        "Risco: atraso longo, na foto mais recente", ATUAL),
    grafico("saldo_dia", "line", "ds_carteira_dia", DATA, [(soma("saldo"), "Saldo devedor"), (soma("saldo_atraso"), "Saldo em atraso")],
            "Saldo devedor e saldo em atraso por dia", pos(0, 6, 8, 6), x_tipo="temporal", x_rot="Data da foto", fmt=BRL,
            descricao="Cada ponto é a carteira de um dia"),
    grafico("aging", "bar", "ds_carteira_atual", campo("faixa_atraso"), [(soma("saldo"), "Saldo devedor")], "Aging hoje",
            pos(8, 6, 4, 6), x_rot="Faixa de atraso", fmt=BRL, descricao="Saldo por faixa de atraso na foto mais recente"),
    grafico("saldo_produto", "bar", "ds_carteira_atual", campo("produto"), [(soma("saldo"), "Saldo devedor")],
            "Saldo devedor por produto hoje", pos(0, 12, 6, 6), x_rot="Produto", fmt=BRL),
    grafico("pct90_canal", "bar", "ds_carteira_dia", campo("canal"), [(PCT_90, "% acima de 90 dias")],
            "% do saldo acima de 90 dias por canal hoje", pos(6, 12, 6, 6), x_rot="Canal de venda", fmt=PCT),
    tabela("tabela_mes", "ds_carteira_mes",
           [(campo("mes"), "Mês da foto", None), (soma("abertura"), "Saldo de abertura", BRL_EXATO),
            (soma("fechamento"), "Saldo de fechamento", BRL_EXATO), (soma("variacao"), "Variação no mês", BRL_EXATO),
            (soma("saldo_medio"), "Saldo médio diário", BRL_EXATO)],
           "Abertura e fechamento de cada mês", pos(0, 18, 12, 5),
           descricao="Total da carteira (L86): os filtros de produto e canal não se aplicam aqui. No mês corrente, o "
                     "fechamento é a foto mais recente"),
    tabela("tabela_produto_canal", "ds_carteira_dia",
           [(campo("produto"), "Produto", None), (campo("canal"), "Canal", None), (soma("saldo"), "Saldo devedor", BRL_EXATO),
            (soma("parcelas"), "Parcelas", None), (soma("saldo_atraso"), "Saldo em atraso", BRL_EXATO),
            (PCT_ATRASO, "% em atraso", PCT), (PCT_90, "% acima de 90 dias", PCT)],
           "Produto e canal hoje", pos(0, 23, 12, 7), descricao="Foto mais recente"),
]
# a tabela de produto e canal é da foto mais recente
CARTEIRA[-1]["widget"]["queries"][0]["query"]["filters"] = [{"expression": f} for f in ATUAL]
CARTEIRA[-3]["widget"]["queries"][0]["query"]["filters"] = [{"expression": f} for f in ATUAL]   # % acima de 90 por canal

RECEBIMENTOS = [
    texto("cab_recebimentos", ["## Piloto C08 · Recebimentos\n", "\n",
                               "Fato dos pagamentos: pagamentos e estornos pela data do pagamento. Recebimento líquido = "
                               "pagamentos menos estornos. Os números do topo somam todo o período; use os filtros para "
                               "recortar. Base fictícia do piloto C08.\n"], pos(0, 0, 12, 3)),
    kpi("kpi_liquido", "ds_recebimentos", soma("liquido"), "Recebimento líquido", BRL, pos(0, 3, 3, 3), "Pagamentos menos estornos"),
    kpi("kpi_pago", "ds_recebimentos", soma("pago"), "Valor pago", BRL, pos(3, 3, 3, 3), "Sem descontar os estornos"),
    kpi("kpi_taxa_estorno", "ds_recebimentos", TAXA_ESTORNO, "Taxa de estorno", PCT, pos(6, 3, 3, 3), "Valor estornado / valor pago"),
    kpi("kpi_ticket", "ds_recebimentos", TICKET, "Ticket médio do pagamento", BRL_EXATO, pos(9, 3, 3, 3), "Valor pago / pagamentos"),
    grafico("pago_mes_forma", "bar", "ds_recebimentos", MES, [(soma("pago"), "Valor pago")], "Valor pago por mês e forma de pagamento",
            pos(0, 6, 12, 6), x_tipo="temporal", x_rot="Mês do pagamento", fmt=BRL, cor=rot(campo("forma_pagamento"), "Forma de pagamento"),
            cor_mapa={k: v for k, v in FORMAS.items() if k != "ESTORNO"}),
    grafico("liquido_dia", "line", "ds_recebimentos", DIA, [(soma("liquido"), "Recebimento líquido")], "Recebimento líquido por dia",
            pos(0, 12, 8, 6), x_tipo="temporal", x_rot="Data do pagamento", fmt=BRL),
    grafico("estorno_mes", "bar", "ds_recebimentos", MES, [(TAXA_ESTORNO, "Taxa de estorno")], "Taxa de estorno por mês",
            pos(8, 12, 4, 6), x_tipo="temporal", x_rot="Mês do pagamento", fmt=PCT),
    tabela("tabela_recebimentos", "ds_recebimentos",
           [(campo("produto"), "Produto", None), (campo("canal"), "Canal", None), (soma("pago"), "Valor pago", BRL_EXATO),
            (soma("estornado"), "Valor estornado", BRL_EXATO), (soma("pagamentos"), "Pagamentos", None),
            (TICKET, "Ticket médio", BRL_EXATO), (TAXA_ESTORNO, "Taxa de estorno", PCT)],
           "Recebimentos por produto e canal", pos(0, 18, 12, 7), descricao="Todo o período, ou o recorte dos filtros"),
]

FILTROS = [
    filtro("f_produto", "produto", ["ds_carteira_dia", "ds_carteira_atual", "ds_recebimentos"], "Produto", pos(0, 0, 4, 2)),
    filtro("f_canal", "canal", ["ds_carteira_dia", "ds_carteira_atual", "ds_recebimentos"], "Canal de venda", pos(4, 0, 4, 2)),
    filtro("f_forma", "forma_pagamento", ["ds_recebimentos"], "Forma de pagamento", pos(8, 0, 4, 2)),
]


def genie(espaco):
    """Id do espaço Genie do piloto, gravado pelo genie.py criar (vazio se o espaço ainda não existe)."""
    return json.loads(ESPACOS.read_text(encoding="utf-8")).get(espaco, "") if ESPACOS.exists() else ""


PAINEL = P.painel([pagina("carteira", "Carteira e atraso", CARTEIRA), pagina("recebimentos", "Recebimentos", RECEBIMENTOS),
                   pagina("filtros", "Filtros", FILTROS, "PAGE_TYPE_GLOBAL_FILTERS")], list(DS), genie("negocio"))

RECURSO_YML = """# GERADO por dominios/piloto_credito/gerar_painel_credito.py: não edite.
resources:
  dashboards:
    piloto_credito_credito:
      display_name: "Piloto C08 · Crédito (carteira, atraso e recebimentos)"
      file_path: ../src/piloto_credito_credito.lvdash.json
      warehouse_id: ${var.warehouse_id}
      # consultas com nomes simples de metric view; o catálogo real só entra no deploy (--var, R10)
      dataset_catalog: ${var.catalogo_piloto}
      dataset_schema: ontologia
      embed_credentials: true
"""

if __name__ == "__main__":
    SAIDA.parent.mkdir(exist_ok=True)
    SAIDA.write_text(json.dumps(PAINEL, indent=2, ensure_ascii=False), encoding="utf-8")
    RECURSO.write_text(RECURSO_YML, encoding="utf-8")
    n_w = sum(len(pg["layout"]) for pg in PAINEL["pages"])
    print(f"{SAIDA.relative_to(RAIZ)} | {len(PAINEL['datasets'])} datasets | {len(PAINEL['pages'])} páginas | {n_w} widgets")
    print("conferência:", P.conferir(PAINEL) or "ok")

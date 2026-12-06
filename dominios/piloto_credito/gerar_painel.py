#!/usr/bin/env python3
"""Painel AI/BI "Piloto C08 · Qualidade por regra" (T4A.4, D-008), sobre dq.dq_metricas_regras e dq.quarentena.

  python3 dominios/piloto_credito/gerar_painel.py     gera src/piloto_credito_qualidade.lvdash.json e o recurso do
                                                       bundle, e confere a estrutura (campos x encodings, versões, grade)

O que o painel responde: quanto do dado atende cada regra do catálogo do piloto (e quanto não atende), em que base e
dimensão de qualidade estão as reprovações e como isso anda dia a dia. As consultas usam nomes simples de tabela: o
catálogo vem do bundle (`dataset_catalog: ${var.catalogo_piloto}`, nome real só no deploy, R10) e o schema é `dq`.
Os helpers de widget e a conferência de estrutura são os do painel de qualidade do pos_venda
(dqx_studio/painel/gerar_painel.py), e as cores vêm de docs/marca/marca.json (ainda não é a marca da empresa).
"""
import importlib.util
import json
import pathlib

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
SAIDA = AQUI / "src" / "piloto_credito_qualidade.lvdash.json"
RECURSO = AQUI / "resources" / "piloto_credito.painel.yml"

_spec = importlib.util.spec_from_file_location("painel_modelo", RAIZ / "dqx_studio" / "painel" / "gerar_painel.py")
P = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P)
M = P.M   # docs/marca/marca.py

# defeito que o gerador da base fictícia plantou e que cada regra pega (MAPEAMENTO § Prova das regras)
GABARITO = {"cliente_duplicado": "A1", "cpf_nulo": "A2", "nascimento_no_futuro": "A3", "contrato_sem_cliente": "B1",
            "valor_contratado_negativo": "B2", "moeda_invalida": "B3", "posicao_duplicada": "C1", "contrato_nulo": "C2",
            "contrato_inexistente": "C3", "saldo_inconsistente": "C4", "atraso_negativo": "C5",
            "data_pagamento_invalida": "D1, D2 (os dois formatos convertem)", "pagamento_duplicado": "D3",
            "pagamento_negativo_sem_estorno": "D4 (todo negativo é estorno)", "pagamento_no_futuro": "D6"}
TIPOS = {"erro": M.CRITICO, "aviso": M.ALERTA}       # estado: sempre com o rótulo ao lado (marca.json, status)
DIMENSOES = P.DIMENSOES                               # mesma cor por dimensão que no painel do pos_venda

ULTIMA = "WITH u AS (SELECT max_by(execucao_id, executado_em) AS id FROM dq_metricas_regras) "
TIPO = "CASE m.criticidade WHEN 'error' THEN 'erro' ELSE 'aviso' END AS tipo, "
gabarito_sql = "CASE m.regra " + " ".join(f"WHEN '{r}' THEN '{g}' " for r, g in GABARITO.items()) + "END AS defeito_plantado, "

DATASETS = [
    {"name": "ds_regras", "displayName": "Última execução, por regra",
     # uma linha por regra: as versões da regra (vigência pela data do dado, P41) somam as linhas que cada uma julgou
     "queryLines": [ULTIMA, "SELECT m.base, m.regra, ", TIPO, "m.dimensao, max(m.versao) AS versao, ",
                    "sum(m.linhas_avaliadas) AS linhas_avaliadas, sum(m.reprovadas) AS reprovadas, ",
                    "1 - sum(m.reprovadas) / sum(m.linhas_avaliadas) AS pct_atende, ",
                    "sum(m.reprovadas) / sum(m.linhas_avaliadas) AS pct_nao_atende, ", gabarito_sql, "max(m.executado_em) AS executado_em ",
                    "FROM dq_metricas_regras m JOIN u ON m.execucao_id = u.id GROUP BY ALL"]},
    {"name": "ds_resumo", "displayName": "Última execução, por base",
     "queryLines": [ULTIMA, ", q AS (SELECT origem AS base, count(*) AS linhas_barradas FROM quarentena GROUP BY 1) ",
                    "SELECT m.base, sum(m.linhas_avaliadas) AS checagens, sum(m.reprovadas) AS reprovacoes, ",
                    "count(DISTINCT m.regra) AS regras, count(DISTINCT CASE WHEN m.reprovadas > 0 THEN m.regra END) AS regras_com_reprovacao, ",
                    "max(m.linhas_avaliadas) AS linhas, max(coalesce(q.linhas_barradas, 0)) AS linhas_barradas ",
                    "FROM dq_metricas_regras m JOIN u ON m.execucao_id = u.id LEFT JOIN q ON q.base = m.base ",
                    "GROUP BY m.base"]},
    {"name": "ds_historico", "displayName": "Última execução de cada dia, por regra",
     "queryLines": ["WITH d AS (SELECT date(executado_em) AS dia, max_by(execucao_id, executado_em) AS id ",
                    "FROM dq_metricas_regras GROUP BY 1) ",
                    "SELECT d.dia, m.base, m.regra, ", TIPO, "m.dimensao, m.linhas_avaliadas, m.reprovadas ",
                    "FROM dq_metricas_regras m JOIN d ON m.execucao_id = d.id"]},
]

PCT, INT = P.PCT, P.INT
ATENDE_CHECAGENS = {"name": "pct_atende_checagens", "expression": "1 - SUM(`reprovacoes`) / SUM(`checagens`)"}
SEM_ERRO = {"name": "pct_linhas_sem_erro", "expression": "1 - SUM(`linhas_barradas`) / SUM(`linhas`)"}
NAO_ATENDE = {"name": "pct_nao_atende_dim", "expression": "SUM(`reprovadas`) / SUM(`linhas_avaliadas`)"}
ATENDE_DIA = {"name": "pct_atende_dia", "expression": "1 - SUM(`reprovadas`) / SUM(`linhas_avaliadas`)"}
DIA = {"name": "daily(dia)", "expression": 'DATE_TRUNC("DAY", `dia`)'}


def barras_regra():
    w = P.barras_horizontais("nao_atende_por_regra", "ds_regras", P.campo("regra"), P.agg("max", "pct_nao_atende"),
                             "% que não atende, por regra", P.pos(0, 8, 6, 8), "% que não atende",
                             descricao="Reprovadas / avaliadas na última execução. Cor = tipo da regra")
    enc = w["widget"]["spec"]["encodings"]
    enc["y"]["displayName"] = "Regra"
    enc["x"]["format"] = PCT
    w["widget"]["queries"][0]["query"]["fields"].append(P.campo("tipo"))
    enc["color"] = {"fieldName": "tipo", "scale": {"type": "categorical",
                                                   "mappings": [{"value": k, "color": v} for k, v in TIPOS.items()]},
                    "displayName": "Tipo"}
    return w


LAYOUT = [
    # cada item de `lines` termina em quebra de linha, como o Lakeview grava: ele junta os itens sem separador (o
    # título colava no texto) e divide o texto em cada quebra (a deriva P07 compara item a item)
    P.texto("titulo", [
        "## Piloto C08 · Qualidade por regra\n", "\n",
        "Quanto do dado das 4 bases de origem (`origem_a` a `origem_d`) atende cada uma das 15 regras do catálogo do piloto, "
        "medido pelo DQX como código no fim do job. **Erro** barra a linha (vai para a quarentena); **aviso** deixa entrar e "
        "marca. Nas regras de unicidade, o DQX conta todas as linhas do grupo repetido (2 linhas por duplicata). Base "
        "fictícia: cada regra aponta o defeito que o gerador plantou."], P.pos(0, 0, 12, 3)),
    P.filtro("filtro_base", "filter-multi-select", "base", ["ds_regras", "ds_resumo", "ds_historico"], "Base", P.pos(0, 3, 6, 2)),
    P.filtro("filtro_tipo", "filter-multi-select", "tipo", ["ds_regras", "ds_historico"], "Tipo da regra", P.pos(6, 3, 6, 2)),
    P.contador("kpi_atende", "ds_resumo", ATENDE_CHECAGENS, "Checagens que atendem", P.pos(0, 5, 3, 3), PCT,
               rotulo="% que atende", descricao="1 − reprovações / checagens, somando todas as regras"),
    P.contador("kpi_sem_erro", "ds_resumo", SEM_ERRO, "Linhas sem erro (aptas)", P.pos(3, 5, 3, 3), PCT,
               rotulo="% sem erro", descricao="Linhas fora da quarentena / linhas da origem"),
    P.contador("kpi_regras", "ds_resumo", P.agg("sum", "regras_com_reprovacao"), "Regras que reprovam algo", P.pos(6, 5, 3, 3), INT,
               rotulo="Regras", descricao="De 15 regras no catálogo (zero também é medido)"),
    P.contador("kpi_quarentena", "ds_resumo", P.agg("sum", "linhas_barradas"), "Linhas na quarentena", P.pos(9, 5, 3, 3), INT,
               rotulo="Linhas", descricao="Barradas por ao menos uma regra de erro"),
    barras_regra(),
    P.mapa_calor("nao_atende_base_dimensao", "ds_regras", P.campo("dimensao"), P.campo("base"), dict(NAO_ATENDE),
                 "% que não atende, por base e dimensão", P.pos(6, 8, 6, 8), "Dimensão", "Base",
                 descricao="Reprovadas / avaliadas, somando as regras de cada célula"),
    P.tabela("tabela_regras", "ds_regras", [
        ("base", "Base", None, None), ("regra", "Regra", None, None), ("tipo", "Tipo", None, None),
        ("dimensao", "Dimensão", None, None), ("versao", "Versão atual", None, None),
        ("linhas_avaliadas", "Avaliadas", None, None), ("reprovadas", "Reprovadas", None, None),
        ("pct_atende", "% que atende", PCT, None), ("pct_nao_atende", "% que não atende", PCT, None),
        ("defeito_plantado", "Defeito plantado (gabarito)", None, None)],
        "Cada regra na última execução", P.pos(0, 16, 12, 9),
        descricao="Fonte: dq.dq_metricas_regras (tarefa dqx do job do piloto)"),
    P.grafico("atende_por_dia", "line", "ds_historico", DIA, dict(ATENDE_DIA), "% que atende, por dia e dimensão",
              P.pos(0, 25, 12, 6), cor=P.rot(P.campo("dimensao"), "Dimensão"), x_rotulo="Dia", y_rotulo="% que atende",
              fmt_y=PCT, cor_mapa=DIMENSOES,
              descricao="Última execução de cada dia; mostra se o plano de ação (T4.9) faz o percentual subir"),
]

PAINEL = {"datasets": DATASETS,
          "pages": [{"name": "qualidade_por_regra", "displayName": "Qualidade por regra", "pageType": "PAGE_TYPE_CANVAS",
                     "layout": LAYOUT}],
          "uiSettings": {"theme": M.tema_aibi()}}
# espaço Genie de qualidade (T6.1, D-012), gravado pelo governanca/genie.py criar: o botão Ask Genie do painel abre nele
_ESPACOS = RAIZ / "specs" / "piloto_credito" / "genie" / "espacos.json"
if _ESPACOS.exists() and json.loads(_ESPACOS.read_text(encoding="utf-8")).get("qualidade"):
    PAINEL["uiSettings"]["genieSpace"] = {"isEnabled": True, "enablementMode": "ENABLED",
                                          "overrideId": json.loads(_ESPACOS.read_text(encoding="utf-8"))["qualidade"]}

RECURSO_YML = """# GERADO por dominios/piloto_credito/gerar_painel.py: não edite.
resources:
  dashboards:
    piloto_credito_qualidade:
      display_name: "Piloto C08 · Qualidade por regra"
      file_path: ../src/piloto_credito_qualidade.lvdash.json
      warehouse_id: ${var.warehouse_id}
      # consultas com nomes simples de tabela; o catálogo real só entra no deploy (--var, R10)
      dataset_catalog: ${var.catalogo_piloto}
      dataset_schema: dq
      embed_credentials: true
"""

if __name__ == "__main__":
    SAIDA.parent.mkdir(exist_ok=True)
    SAIDA.write_text(json.dumps(PAINEL, indent=2, ensure_ascii=False), encoding="utf-8")
    RECURSO.write_text(RECURSO_YML, encoding="utf-8")
    problemas = P.conferir(PAINEL)
    n_w = len(LAYOUT)
    print(f"{SAIDA.relative_to(RAIZ)} | {len(DATASETS)} datasets | {n_w} widgets")
    print("conferência:", problemas or "ok")

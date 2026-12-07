"""Repete os ensaios de 05/12 com a nova consulta de tags dos catálogos simulada."""
import json
import runpy
import tempfile
from pathlib import Path
from unittest.mock import patch

raiz = Path(__file__).resolve().parents[2]
anterior = raiz / "analise_independente" / "rodada_2026-12-05" / "ensaio_operacao.py"
casos = runpy.run_path(str(anterior))
historicos = casos["historicos"]


def verificar_consulta_de_apelidos():
    # Os lotes do ensaio não têm catálogo de outro domínio. O SQL novo retorna zero linhas.
    with patch.object(historicos, "sql", return_value=[]) as chamada:
        mapa = historicos.catalogos_com_apelido()
    assert "system.information_schema.schema_tags" in chamada.call_args.args[0]
    assert mapa == {}
    return mapa


if __name__ == "__main__":
    mapa = verificar_consulta_de_apelidos()
    casos["ensaiar_preflight"]()
    with tempfile.TemporaryDirectory() as temporario:
        with patch.object(historicos, "catalogos_com_apelido", return_value=mapa):
            casos["ensaiar_historicos"](Path(temporario) / "historicos")
        casos["ensaiar_tuning"](Path(temporario) / "tuning")

    pasta_anterior = anterior.parent
    runpy.run_path(str(pasta_anterior / "ensaio_conferencia_dia.py"))["ensaiar"]()
    semantica = runpy.run_path(str(pasta_anterior / "ensaio_gabarito_e_saldos.py"))
    registros = json.loads((semantica["genie"].PASTA / "avaliacao.json").read_text(encoding="utf-8"))
    taxa = semantica["verificar_taxa"](registros)
    comparacao = semantica["verificar_grao"]()
    assert taxa["aprovada"]
    assert comparacao["automatico"]["dias_divergentes"] == 0
    assert comparacao["dia_explicito"]["dias_divergentes"] == 2
    print("Taxa alterada ainda aprovada:", taxa)
    print("Paridade com data automática e com referência explícita:", comparacao)
    print("Baixa retroativa:", semantica["ensaiar_baixa"]())

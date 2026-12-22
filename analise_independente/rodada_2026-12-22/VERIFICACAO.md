# Contraprovas de 22/12/2026

Base `97203b0fe8fd2f8e4e6bbc5608375b058dbf1412` (v1.14.1), com Python 3.14.7 e PyYAML disponível. Os ensaios usam a carteira fictícia do repositório, escrevem em pastas temporárias e funcionam sem rede.

| Cenário | Resultado observado na v1.14.1 |
|---|---|
| Alerta com o exemplo completo | Queda de 9,2% do valor recuperado. `conferir` retorna 0. |
| Mesmo alerta com o valor de boleto de dezembro nulo | Queda de 40,7% anunciada para o total. `conferir` retorna 0. |
| Índice íntegro, no controle | `conferir` retorna 0. |
| Índice trocado por uma página com link para HTML inexistente | `conferir` retorna 0 e repete a mensagem de sucesso. |
| Índice removido na mesma pasta, com o alerta intacto | `conferir` retorna 0 e repete a mensagem de sucesso. |

A suíte existente de apresentações passou **28/28**. Também passaram a fábrica (54/54), o E9 (37/37), a integração (15/15) e `docs/validar_docs.py`. O CI da versão pulou as etapas de validação de bundles, BDD contra o Unity Catalog e deploy. Os testes das duas falhas usam dados fictícios. As apresentações com dado real e o PDF impresso seguem fora da verificação. [CI da v1.14.1](https://github.com/gustocezar/databricks_estudo/actions/runs/51123899063)

## Como repetir

Na raiz de uma cópia da versão avaliada, execute o bloco abaixo. As asserções registram o comportamento observado, inclusive o aceite indevido. Se uma correção mudar esse comportamento, a asserção correspondente falhará.

```bash
python3 -B - <<'PY'
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

raiz = Path.cwd()
exemplo = raiz / "paineis_html/exemplos/carteira"
gerador = raiz / "paineis_html/apresentacao.py"


def executar(*args):
    resultado = subprocess.run(
        [sys.executable, "-B", str(gerador), *map(str, args)],
        capture_output=True,
        text=True,
    )
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr
    return resultado.stdout.strip()


def copiar_exemplo(pasta):
    pasta.mkdir()
    for nome in ("painel.yml", "dados.json"):
        shutil.copyfile(exemplo / nome, pasta / nome)


def gerar_alerta(pasta):
    executar("gerar", pasta, "alerta", "--indicador", "valor_recuperado")
    return pasta / "apresentacoes"


with TemporaryDirectory() as temporario:
    controle = Path(temporario) / "controle"
    incompleto = Path(temporario) / "incompleto"
    copiar_exemplo(controle)
    copiar_exemplo(incompleto)

    pasta_controle = gerar_alerta(controle)
    alerta_controle = pasta_controle / "alerta.html"
    assert "Valor recuperado: piora, com queda de 9,2%" in alerta_controle.read_text(encoding="utf-8")
    conferido = executar("conferir", controle)
    assert conferido.startswith("conferência ok")

    dados_json = incompleto / "dados.json"
    dados = json.loads(dados_json.read_text(encoding="utf-8"))
    linhas = dados["datasets"]["ds_recuperacao"]["linhas"]
    boleto = next(linha for linha in linhas if linha[:2] == ["2026-12", "boleto"])
    assert boleto[2] == 1758988.54
    boleto[2] = None
    dados_json.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
    alerta_incompleto = gerar_alerta(incompleto) / "alerta.html"
    assert "Valor recuperado: piora, com queda de 40,7%" in alerta_incompleto.read_text(encoding="utf-8")
    assert executar("conferir", incompleto) == conferido
    print("Total incompleto: alerta passa de 9,2% para 40,7% de queda e é aprovado.")

    indice = pasta_controle / "index.html"
    assert '<a href="alerta.html">' in indice.read_text(encoding="utf-8")
    indice.write_text('<a href="inexistente.html">Abrir</a>', encoding="utf-8")
    assert executar("conferir", controle) == conferido
    print("Índice com link quebrado: conferência retorna 0.")

    indice.unlink()
    assert executar("conferir", controle) == conferido
    print("Índice ausente: conferência retorna 0.")
PY
```

# Contraprovas de 23/12/2026

Executadas em `7c89315ac892d112a25d3eb386a21e721b03e75f`, com Python 3.14.7. O bloco usa o exemplo fictício de carteira e roda sem rede. As apresentações são geradas em pastas temporárias.

| Caso | Resultado observado |
|---|---|
| Carteira completa | Alerta anuncia queda de 9,2%. O pedido de conquista é rejeitado com A01. A conferência do alerta retorna 0. |
| Valor de boleto nulo em dezembro | Alerta é recusado com A07. A executiva identifica a falta de boleto em dezembro. |
| Linha de boleto ausente em dezembro | Alerta é recusado com A07. A executiva identifica a falta de boleto em dezembro. |
| Índice com link quebrado ou removido | A conferência retorna 1 nos dois casos. |
| Linha de boleto duplicada em dezembro | O gerador aceita uma conquista com alta de 22,3% e a conferência retorna 0. |

Passaram as suítes locais de apresentações (46/46), painel HTML (68/68), edição de Power BI (108/108) e validação da documentação. As apresentações com base real e o PDF impresso continuam sem verificação nesta rodada. [CI da versão avaliada na main](https://github.com/gustocezar/databricks_estudo/actions/runs/51243601795)

## Reexecução em 23/12

Às 07:28 de Brasília, a release mais recente era a v1.16.0 e a ponta da `main` era `fce2f2c`. Executei o mesmo bloco abaixo separadamente nas duas referências, com o exemplo fictício de cada uma.

| Referência | Controle com os dados completos | Linha de boleto repetida em dezembro |
|---|---|---|
| v1.16.0 (`50022e3`) | Queda de 9,2%. Conquista recusada com A01. | Alta de 22,3%. Conquista gerada e `conferir` com saída 0. |
| `main` (`fce2f2c`) | Queda de 9,2%. Conquista recusada com A01. | Alta de 22,3%. Conquista gerada e `conferir` com saída 0. |

Em ambas, A07 recusou os controles com o valor de boleto nulo e com a linha ausente. O índice quebrado e o índice ausente continuaram reprovados com saída 1. O achado da duplicidade segue aberto nas duas referências avaliadas. [Release](https://github.com/gustocezar/databricks_estudo/releases/tag/v1.16.0) · [Ponta da main usada na reexecução](https://github.com/gustocezar/databricks_estudo/commit/fce2f2c194aacbf794598d7272a70686d1e8c0dc)

## Como repetir

Execute a partir da raiz do clone. As asserções documentam o comportamento observado. Após uma correção da duplicidade, a verificação desse caso deverá mudar.

```bash
python3 -B - <<'PY'
import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

exemplo = Path("paineis_html/exemplos/carteira")
gerador = Path("paineis_html/apresentacao.py")


def comando(*args, esperado=0):
    resultado = subprocess.run(
        [sys.executable, "-B", str(gerador), *map(str, args)],
        capture_output=True,
        text=True,
    )
    assert resultado.returncode == esperado, resultado.stdout + resultado.stderr
    return resultado.stdout + resultado.stderr


def copiar_exemplo(raiz, nome):
    pasta = raiz / nome
    pasta.mkdir()
    for arquivo in ("painel.yml", "dados.json"):
        shutil.copyfile(exemplo / arquivo, pasta / arquivo)
    return pasta


def apresentar(pasta, modelo, esperado=0):
    return comando("gerar", pasta, modelo, "--indicador", "valor_recuperado", esperado=esperado)


def abrir_html(pasta, modelo):
    return (pasta / "apresentacoes" / f"{modelo}.html").read_text(encoding="utf-8")


def salvar_dados(pasta, alterar):
    arquivo = pasta / "dados.json"
    dados = json.loads(arquivo.read_text(encoding="utf-8"))
    linhas = dados["datasets"]["ds_recuperacao"]["linhas"]
    boleto = next(linha for linha in linhas if linha[:2] == ["2026-12", "boleto"])
    assert boleto[2] == 1758988.54
    alterar(linhas, boleto)
    arquivo.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")


def marcar_nulo(linhas, boleto):
    boleto[2] = None


def remover(linhas, boleto):
    linhas.remove(boleto)


def duplicar(linhas, boleto):
    linhas.append(boleto.copy())


with TemporaryDirectory() as temporario:
    raiz = Path(temporario)
    controle = copiar_exemplo(raiz, "controle")
    apresentar(controle, "alerta")
    assert "queda de 9,2%" in abrir_html(controle, "alerta")
    assert "A01" in apresentar(controle, "conquista", esperado=1)
    assert "conferência ok" in comando("conferir", controle)

    indice = controle / "apresentacoes" / "index.html"
    indice.write_text('<a href="inexistente.html">Abrir</a>', encoding="utf-8")
    assert "index.html: diferente" in comando("conferir", controle, esperado=1)
    indice.unlink()
    assert "index.html: não existe" in comando("conferir", controle, esperado=1)
    print("Índice quebrado e ausente: conferência rejeita os dois casos.")

    for nome, alterar in (("nulo", marcar_nulo), ("ausente", remover)):
        incompleto = copiar_exemplo(raiz, nome)
        salvar_dados(incompleto, alterar)
        recusa = apresentar(incompleto, "alerta", esperado=1)
        assert "A07" in recusa and "boleto" in recusa
        assert not (incompleto / "apresentacoes" / "alerta.html").exists()
        comando("gerar", incompleto, "executiva")
        assert "falta boleto em dez/2026" in abrir_html(incompleto, "executiva")
        print(f"Boleto {nome}: alerta recusado e falta indicada na executiva.")

    repetido = copiar_exemplo(raiz, "duplicado")
    salvar_dados(repetido, duplicar)
    apresentar(repetido, "conquista")
    html = abrir_html(repetido, "conquista")
    assert "Valor recuperado: melhora, com alta de 22,3%" in html
    assert "conferência ok" in comando("conferir", repetido)
    print("Boleto duplicado: queda de 9,2% vira conquista de 22,3%, aprovada.")
PY
```

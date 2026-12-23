# Reavaliação de 23/12/2026 · duplicidade nas apresentações

**Referências conferidas às 14:33 de Brasília.** Release v1.17.0 (`38285c0`) e `main` em `d180ca1`. A correção H16 entrou em `bd07f7c`. O ensaio usa o exemplo fictício de carteira e mantém o [registro anterior](VERIFICACAO.md) como evidência do comportamento na v1.16.0. [Release](https://github.com/gustocezar/databricks_estudo/releases/tag/v1.17.0) · [Commit da correção](https://github.com/gustocezar/databricks_estudo/commit/bd07f7c)

## Correção confirmada na geração e na conferência

| Caso | v1.17.0 e main em d180ca1 |
|---|---|
| Carteira íntegra | O alerta indica queda de 9,2% e passa no `conferir`. Pedir conquista para o mesmo indicador retorna A01. |
| Uma linha de boleto repetida em dezembro | O `checar` do painel retorna 1 com H16 e identifica `2026-12 · boleto`. A geração de conquista retorna 1 com A06/H16 e deixa a pasta sem `conquista.html`. |
| Conferência de uma apresentação gerada antes de duplicar a linha | `conferir` retorna 1 com A06/H16. |

## A prévia ainda recomenda a conquista incorreta

**Achado aberto.** Com a mesma duplicata, `apresentacao.py sugerir` termina com saída 0, indica alta de **22,3%** e sugere `valor_recuperado` como conquista. Ocorre na v1.17.0 e na `main` avaliada. O teste direto do tratador de opções da tela guiada, disponível na `main` avaliada, devolve a mesma recomendação. O tratador de montagem rejeita os slides com A06/H16. A sugestão pode induzir a pessoa a defender um resultado divergente antes de tentar gerar os slides. [Comando sugerir, linhas 545 a 551](https://github.com/gustocezar/databricks_estudo/blob/d180ca1fd1fdf7fe83e2db7bd6a918b71c393a66/paineis_html/apresentacao.py) · [Tratador da tela guiada, linhas 221 a 241](https://github.com/gustocezar/databricks_estudo/blob/d180ca1fd1fdf7fe83e2db7bd6a918b71c393a66/paineis_html/estudio_guia.py)

**Critério para uma eventual correção.** Com a duplicata, a prévia deve identificar a linha repetida e suprimir a sugestão de conquista. Com o exemplo íntegro, o indicador deve continuar disponível para análise. A decisão cabe ao responsável pelo projeto.

## Outras verificações

Na `main` avaliada, passaram 48 testes de apresentações, 79 de painel HTML, 27 de regressão do Power BI, 37 de melhorias do Power BI, 18 da tela guiada e a validação da documentação. O ensaio da tela guiada chama o tratador local e usa dados fictícios. A rodada não incluiu navegador, Power BI Desktop, PDF impresso ou uma base real. [CI da release](https://github.com/gustocezar/databricks_estudo/actions/runs/51344701105) · [CI da main avaliada](https://github.com/gustocezar/databricks_estudo/actions/runs/51361782737)

## Como repetir

Execute o primeiro bloco na raiz da v1.17.0 ou da `main` em `d180ca1`. Os arquivos alterados pelo bloco ficam em uma pasta temporária. A última asserção de comportamento registra o defeito que segue aberto na prévia.

```bash
python3 -B - <<'PY'
import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

painel = Path("paineis_html")
exemplo = painel / "exemplos/carteira"


def executar(script, *args, esperado=0):
    resultado = subprocess.run(
        [sys.executable, "-B", str(painel / script), *map(str, args)],
        capture_output=True,
        text=True,
    )
    saida = resultado.stdout + resultado.stderr
    assert resultado.returncode == esperado, saida
    return saida


def apresentar(pasta, modelo, esperado=0):
    return executar("apresentacao.py", "gerar", pasta, modelo,
                    "--indicador", "valor_recuperado", esperado=esperado)


with TemporaryDirectory() as temporario:
    pasta = Path(temporario)
    for nome in ("painel.yml", "dados.json"):
        shutil.copyfile(exemplo / nome, pasta / nome)

    apresentar(pasta, "alerta")
    saida = pasta / "apresentacoes"
    assert "queda de 9,2%" in (saida / "alerta.html").read_text(encoding="utf-8")
    assert "A01" in apresentar(pasta, "conquista", esperado=1)
    assert "conferência ok" in executar("apresentacao.py", "conferir", pasta)
    print("Controle íntegro: queda de 9,2%; conquista recusada; alerta aprovado.")

    arquivo = pasta / "dados.json"
    dados = json.loads(arquivo.read_text(encoding="utf-8"))
    linhas = dados["datasets"]["ds_recuperacao"]["linhas"]
    boleto = next(linha for linha in linhas if linha[:2] == ["2026-12", "boleto"])
    assert boleto[2] == 1758988.54
    linhas.append(boleto.copy())
    arquivo.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")

    checagem = executar("painel_html.py", "checar", pasta, esperado=1)
    assert "H16" in checagem and "2026-12 · boleto" in checagem
    recusa = apresentar(pasta, "conquista", esperado=1)
    assert "A06" in recusa and "H16" in recusa and "2026-12 · boleto" in recusa
    assert not (saida / "conquista.html").exists()
    conferencia = executar("apresentacao.py", "conferir", pasta, esperado=1)
    assert "A06" in conferencia and "H16" in conferencia
    print("Duplicata: H16 no painel; A06/H16 na geração e na conferência.")

    previa = executar("apresentacao.py", "sugerir", pasta)
    assert "valor_recuperado: Valor recuperado: alta de 22,3%" in previa
    assert "SUGESTAO conquista: valor_recuperado" in previa
    assert "H16" not in previa
    print("Sugestão: ainda indica alta de 22,3% e sugere conquista, com saída 0.")
PY
```

Na `main` em `d180ca1`, execute também o ensaio do tratador da tela guiada. Ele usa uma cópia do dado em memória.

```bash
python3 -B - <<'PY'
import sys
from pathlib import Path

sys.path.insert(0, str(Path("paineis_html").resolve()))
import estudio_guia as guia
import painel_html as painel

spec, dados = painel.ler(painel.EXEMPLO)
linhas = dados["datasets"]["ds_recuperacao"]["linhas"]
linhas.append(next(linha.copy() for linha in linhas if linha[:2] == ["2026-12", "boleto"]))

opcoes = guia.apresentar("/api/apresentacao/opcoes", {}, spec, dados)
assert opcoes["sugestao"]["conquista"] == "valor_recuperado"
indicador = next(i for i in opcoes["indicadores"] if i["id"] == "valor_recuperado")
assert "alta de 22,3%" in indicador["situacao"]
try:
    guia.apresentar("/api/apresentacao/montar",
                    {"modelo": "conquista", "indicador": "valor_recuperado"}, spec, dados)
except guia.Recusado as erro:
    assert "A06" in str(erro) and "H16" in str(erro)
else:
    raise AssertionError("A apresentação duplicada deveria ser recusada.")
print("Tela guiada: opções exibem alta de 22,3%; montagem recusa com A06/H16.")
PY
```

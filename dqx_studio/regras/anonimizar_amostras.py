"""Anonimiza as amostras de linhas que o DQX Studio devolve no dry-run (C31).

O dry-run (`carregar_regras.py`) grava em `resultados/<tabela>.json` até 10 linhas inválidas com todas as colunas.
Os dados são sintéticos, mas têm cara de dado pessoal (e-mail de provedor real, CPF com dígito válido, nome,
telefone, endereço). O repositório é público, então as colunas pessoais saem mascaradas; a contagem, as regras e o
motivo de cada falha (`_errors`, `_warnings`, `error_summary`) ficam como vieram.

Uso:
  python3 dqx_studio/regras/anonimizar_amostras.py aplicar   # mascara os JSON e o caminho local dos logs da pasta
  python3 dqx_studio/regras/anonimizar_amostras.py checar    # sem rede; sai com 1 se achar dado com cara de pessoal
  python3 dqx_studio/regras/anonimizar_amostras.py testar    # casos sem rede

Os originais ficam fora do Git, em `specs/.local/originais/dqx_resultados/` (a pasta `specs/.local/` é ignorada).
"""
import json
import re
import shutil
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RESULTADOS = AQUI / "resultados"
RAIZ = AQUI.parent.parent
ORIGINAIS = RAIZ / "specs" / ".local" / "originais" / "dqx_resultados"

# Colunas que saem mascaradas (por sufixo do nome). Flags como `cliente_cpf_valido` e `dq_email_ausente` ficam.
PESSOAIS = ("_nome", "_cpf", "_rg", "_rg_orgao_emissor", "_rg_uf_emissor", "_rg_data_emissao", "_email",
            "_celular", "_telefone_fixo", "_logradouro", "_numero", "_complemento", "_cep", "_endereco_completo",
            "_data_nascimento", "_documento")
NAO_PESSOAIS = {"ponto_venda_nome", "produto_nome", "cobertura_principal_nome"}
MASCARA = "***"

PROVEDORES = r"@(gmail|hotmail|outlook|yahoo|uol|bol|terra|icloud|live|msn)\.(com|com\.br)"
CAMINHO_LOCAL = re.compile(r"/(Users|home)/[^/\s\"']+")


def pessoal(coluna):
    return coluna not in NAO_PESSOAIS and coluna.endswith(PESSOAIS)


def mascarar_linha(linha):
    return {k: (MASCARA if pessoal(k) and v is not None else v) for k, v in linha.items()}


def anonimizar(resultado):
    """Devolve uma cópia do JSON do dry-run com as amostras mascaradas (idempotente)."""
    if isinstance(resultado, dict):
        return {k: ([mascarar_linha(x) if isinstance(x, dict) else x for x in v] if k.startswith("sample")
                    and isinstance(v, list) else anonimizar(v)) for k, v in resultado.items()}
    if isinstance(resultado, list):
        return [anonimizar(x) for x in resultado]
    return resultado


def cpf_valido(digitos):
    if len(digitos) != 11 or len(set(digitos)) == 1:
        return False
    for n in (9, 10):
        soma = sum(int(digitos[i]) * (n + 1 - i) for i in range(n))
        if (soma * 10 % 11) % 10 != int(digitos[n]):
            return False
    return True


def achados(texto):
    """Lista o que tem cara de dado pessoal ou de máquina local num texto."""
    a = [f"e-mail de provedor real: {m.group(0)}" for m in re.finditer(PROVEDORES, texto)]
    a += [f"CPF com dígito válido em \"{c}\"" for c in re.findall(r"\"[a-z_]*cpf\": \"(\d{11})\"", texto)
          if cpf_valido(c)]
    a += [f"caminho local: {m.group(0)}" for m in CAMINHO_LOCAL.finditer(texto)]
    return a


def cmd_aplicar():
    ORIGINAIS.mkdir(parents=True, exist_ok=True)
    for arq in sorted(RESULTADOS.iterdir()):
        if arq.suffix not in (".json", ".log"):
            continue
        texto = arq.read_text(encoding="utf-8")
        if arq.suffix == ".json":
            dado = json.loads(texto)
            if anonimizar(dado) == dado:
                continue  # sem amostra pessoal: o arquivo fica como está, byte a byte
            novo = json.dumps(anonimizar(dado), indent=2, ensure_ascii=False) + ("\n" if texto.endswith("\n") else "")
        else:
            novo = CAMINHO_LOCAL.sub("<local>", texto)
        if novo != texto:
            if not (ORIGINAIS / arq.name).exists():
                shutil.copy2(arq, ORIGINAIS / arq.name)
            arq.write_text(novo, encoding="utf-8")
            print(f"  anonimizado {arq.name} (original em specs/.local/originais/dqx_resultados/)")


def cmd_checar():
    falhas = []
    for arq in sorted(RESULTADOS.iterdir()):
        if arq.is_file():
            falhas += [f"{arq.name}: {a}" for a in achados(arq.read_text(encoding="utf-8", errors="ignore"))]
    for f in falhas[:20]:
        print(f"  [FALHA] {f}")
    print(f"checar: {len(falhas)} achado(s) em {RESULTADOS.relative_to(RAIZ)}")
    return 1 if falhas else 0


def cmd_testar():
    casos = 0
    linha = {"cliente_nome": "Fulana de Tal", "cliente_cpf": "30307473287", "cliente_cpf_valido": True,
             "cliente_email": "fulana@" + "gmail.com", "cliente_cidade": "Rio de Janeiro", "produto_nome": "Vida",
             "corretor_documento": "12345678000199", "cliente_complemento": None,
             "_warnings": [{"name": "cpf_valido", "columns": ["cliente_cpf"]}]}
    r = anonimizar({"total_rows": 10, "sample_invalid": [linha], "error_summary": [{"error": "cpf_valido"}]})
    s = r["sample_invalid"][0]
    assert s["cliente_nome"] == s["cliente_cpf"] == s["cliente_email"] == s["corretor_documento"] == MASCARA; casos += 1
    assert s["cliente_cpf_valido"] is True and s["cliente_cidade"] == "Rio de Janeiro"; casos += 1
    assert s["produto_nome"] == "Vida" and s["cliente_complemento"] is None; casos += 1
    assert s["_warnings"] == linha["_warnings"] and r["error_summary"] == [{"error": "cpf_valido"}]; casos += 1
    assert anonimizar(r) == r; casos += 1  # idempotente
    assert cpf_valido("30307473287") and not cpf_valido("30307473288") and not cpf_valido("11111111111"); casos += 1
    assert len(achados(json.dumps(linha))) == 2; casos += 1  # o e-mail e o CPF válido
    assert achados(json.dumps(s, ensure_ascii=False)) == []; casos += 1
    assert achados('File "/' + 'Users/fulano/x.py"') and not achados('File "<local>/x.py"'); casos += 1
    print(f"testar: {casos}/{casos} casos ok")
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "checar"
    sys.exit({"aplicar": lambda: cmd_aplicar() or 0, "checar": cmd_checar, "testar": cmd_testar}[cmd]())

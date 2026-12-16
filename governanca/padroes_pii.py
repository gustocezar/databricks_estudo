"""Fonte única da regra de nome de coluna que indica dado pessoal (LGPD, P15), item N73 do loop noturno.

A regra era copiada em governanca/auditar_metadados.py (re do Python) e em conformidade/gerar_conformidade.py (RLIKE no
SQL), e as cópias se separaram: a exceção `^nome$` estava só na auditoria, e a conformidade acusou como dado pessoal o
nome dos KPIs (CF-LGPD01, 08/12). Os dois scripts importam daqui; este módulo não tem efeito na importação.

O padrão vale igual no `re` do Python e no RLIKE do Databricks SQL (regex Java): só classes simples, âncoras e `|`.

Uso:
  python3 governanca/padroes_pii.py testar     # casos sem rede (no CI)
"""
import pathlib
import re
import sys

# nome de coluna que indica dado pessoal: candidata à tag dado_pessoal
PII = (r"(cpf|(^|_)rg($|_)|email|celular|telefone|(^|_)nome($|_)|logradouro|endereco|bairro|cep|data_nascimento|"
       r"documento|numero$|complemento)")

# exceções: nomes que casam com PII e não são de pessoa. `nome` sozinho é nome de recurso ou de KPI
# (conformidade.recursos, finops.config_ativos, ontologia.kpi_*); nome de pessoa vem sempre com prefixo (cliente_nome,
# corretor_nome). Conferido em 07/12 nas 5 colunas `nome` do workspace.
_EXCECOES = (r"produto_nome|ponto_venda_nome|_valido$|_ausente$|_invalido$|numero_apolice|numero_parcela|"
             r"_malformado$|^pct_|^taxa_|cobertura_|^nome_mes$|^nome_dia_semana$|^nome_feriado$|numero_ultimo_endosso|"
             r"cpf_valido")
_NOME = r"^nome$"

# exceções a mais da conformidade, que também lê as colunas das metric views da ontologia, com nome de negócio
# ("CPF inválido", "CEP malformado", "Taxa de ...")
_EXCECOES_ONTOLOGIA = r"malformado$|inv.lido$|^taxa "


def nao_pii(ontologia=False):
    """Padrão das exceções; com ontologia=True, mais as dos nomes de métrica (a conformidade)."""
    # `^nome$` por último, para o SQL gerado da conformidade ficar igual ao de antes da fonte única
    return "(" + _EXCECOES + ("|" + _EXCECOES_ONTOLOGIA if ontologia else "") + "|" + _NOME + ")"


NAO_PII = nao_pii()


def sugere_dado_pessoal(coluna, ontologia=False):
    c = coluna.lower()
    return bool(re.search(PII, c)) and not re.search(nao_pii(ontologia), c)


def cmd_testar():
    raiz = pathlib.Path(__file__).resolve().parents[1]
    casos = [
        ("cliente_nome é dado pessoal", sugere_dado_pessoal("cliente_nome")),
        ("corretor_nome é dado pessoal", sugere_dado_pessoal("corretor_nome")),
        ("cliente_cpf e email são dado pessoal", sugere_dado_pessoal("cliente_cpf") and sugere_dado_pessoal("email")),
        ("nome sozinho não é (nome do KPI, CF-LGPD01)", not sugere_dado_pessoal("nome")),
        ("nome sozinho também não na conformidade", not sugere_dado_pessoal("nome", ontologia=True)),
        ("produto_nome não é", not sugere_dado_pessoal("produto_nome")),
        ("numero_apolice não é", not sugere_dado_pessoal("numero_apolice")),
        ("cpf_valido não é", not sugere_dado_pessoal("cpf_valido")),
        ("nome_feriado não é, nem na auditoria nem na conformidade",
         not sugere_dado_pessoal("nome_feriado") and not sugere_dado_pessoal("nome_feriado", ontologia=True)),
        ("a exceção do feriado vale só para o nome exato", sugere_dado_pessoal("nome_feriado_cliente")),
        ("métrica 'CPF inválido' só sai na conformidade",
         sugere_dado_pessoal("cpf inválido") and not sugere_dado_pessoal("cpf inválido", ontologia=True)),
        ("as exceções da auditoria estão todas na conformidade",
         set(NAO_PII.strip("()").split("|")) <= set(nao_pii(True).strip("()").split("|"))),
    ]
    # as duas cópias antigas sumiram: os dois scripts importam daqui
    for arq in ("governanca/auditar_metadados.py", "conformidade/gerar_conformidade.py"):
        txt = (raiz / arq).read_text(encoding="utf-8")
        casos.append((f"{arq} importa padroes_pii e não copia o padrão",
                      "padroes_pii" in txt and "logradouro|endereco" not in txt))
    falhas = sum(not ok for _, ok in casos)
    for n, ok in casos:
        print(f"{'ok   ' if ok else 'FALHA'} {n}")
    print(f"{len(casos) - falhas}/{len(casos)}")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    {"testar": cmd_testar}[sys.argv[1] if len(sys.argv) > 1 else "testar"]()

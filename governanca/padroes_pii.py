"""Fonte única da regra de nome de coluna que indica dado pessoal (LGPD, P15), item N73 do loop noturno.

A regra era copiada em governanca/auditar_metadados.py (re do Python) e em conformidade/gerar_conformidade.py (RLIKE no
SQL), e as cópias se separaram: a exceção `^nome$` estava só na auditoria, e a conformidade acusou como dado pessoal o
nome dos KPIs (CF-LGPD01, 08/12). Os dois scripts importam daqui; este módulo não tem efeito na importação.

Há duas perguntas, e as duas moram aqui:
  - `sugere_dado_pessoal`: a coluna do catálogo é candidata à tag dado_pessoal? É a da auditoria e a da conformidade.
  - `identifica_pessoa`: esta coluna pode ir para um arquivo sem controle de acesso (HTML, apresentação)? É a da migração do
    Power BI, do painel HTML e do estúdio. Lê o nome por partes, porque ali ele vem de qualquer empresa: `ClienteNome`,
    `ds_email`, `Nome do cliente`. Ela barra tudo o que a primeira barra, menos nome de coisa (`loja_nome`, `canal_nome`).

O padrão da primeira vale igual no `re` do Python e no RLIKE do Databricks SQL (regex Java): só classes simples, âncoras e `|`.

Uso:
  python3 governanca/padroes_pii.py testar     # casos sem rede (no CI)
"""
import pathlib
import re
import sys
import unicodedata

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


# ---------- o que não pode sair num arquivo sem controle de acesso ----------

# parte do nome que basta: em qualquer lugar do nome, é dado de alguém
PARTE = {"cpf", "cnpj", "rg", "email", "mail", "telefone", "celular", "fone", "phone", "nascimento", "nasc", "birth", "birthday", "endereco", "address",
         "logradouro", "bairro", "cep", "zipcode", "passaporte", "passport", "ssn", "senha", "password", "sobrenome", "surname", "username"}
PESSOA = {"cliente", "segurado", "titular", "beneficiario", "pessoa", "usuario", "funcionario", "corretor", "vendedor", "paciente", "aluno", "dependente", "conjuge",
          "mae", "pai", "responsavel", "customer", "user", "person", "employee"}
IDENTIFICA = {"nome", "nm", "name", "id", "codigo", "cod", "documento", "doc", "complemento"}
LIGA = {"de", "do", "da", "dos", "das", "o", "a", "of", "the", "ds", "tx", "dim", "tb", "tab", "tbl"}
NOME_DE_GENTE = ({"nome", "completo"}, {"nome", "social"}, {"full", "name"}, {"first", "name"}, {"last", "name"})
# o que vem colado, sem separador: NOMECLIENTE, cpfcliente. `cep` e `rg` ficam de fora: "intercept", "cargo"
COLADO = re.compile(r"cpf|cnpj|e_?mail|telefone|celular|logradouro|endereco|nascimento|passaporte|nome_?(do|da|de)?_?(cliente|segurado|titular|beneficiario|corretor|funcionario|usuario|pessoa|completo)(?![a-z])"
                    r"|(cliente|segurado|titular|beneficiario|corretor|funcionario|usuario)_?nome")
# marca ou quantidade sobre o dado, e não o dado: cpf_invalido, pct_email_ausente, qtd_email
CONTA = re.compile(r"^(qtde?|quantidade|total|contagem|pct|percentual|taxa)_|_(in)?valid[oa]s?(_|$)|_(ausente|faltante|duplicad[oa]|vazi[oa]|preenchid[oa]|nul[oa]|malformad[oa])s?(_|$)")


def _simples(nome) -> str:
    s = re.sub(r"([a-zà-ú0-9])([A-ZÀ-Ú])", r"\1_\2", str(nome))
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def _raizes(ps) -> set:
    """Cada parte e o seu singular: emails, titulares."""
    return {y for p in ps for y in ((p,) if p == "pais" else (p, p[:-1] if p.endswith("s") else p, p[:-2] if p.endswith("es") else p))}


def identifica_pessoa(nome, tabela=None, sozinho=True) -> bool:
    """tabela: numa tabela de pessoas, `Nome`, `Id` e `Documento` são da pessoa. sozinho: a coluna que se chama só `Cliente` traz
    o nome dele; num texto de SQL, a mesma palavra é uma tabela, e por isso quem lê SQL passa False."""
    s = _simples(nome)
    ps = [p for p in s.split("_") if p and p not in LIGA]
    r = _raizes(ps)
    if r & PARTE or COLADO.search(s) or any(g <= r for g in NOME_DE_GENTE):
        return True
    if r & PESSOA and (r & IDENTIFICA or ps[-1] == "numero" and ps[0] in PESSOA):       # cliente_numero é do endereço; numero_clientes é quantidade
        return True
    if sozinho and len(ps) == 1 and (ps[0] in PESSOA or ps[0] in ("documento", "doc")):
        return True
    return bool(tabela and ps and set(ps) <= IDENTIFICA and _raizes(_simples(tabela).split("_")) & PESSOA)


def so_conta(nome) -> bool:
    return bool(CONTA.search(_simples(nome)))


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
    pessoais = ("cliente_nome", "corretor_nome", "titular_nome", "beneficiario_id", "cep", "logradouro", "nome_completo", "cliente_id", "id_cliente", "cnpj", "nascimento",
                "segurado", "nome_cliente", "Nome do cliente", "ClienteNome", "NOMECLIENTE", "ds_email", "E-mail", "Endereço", "user_name", "cliente_numero", "cliente_complemento",
                "Cliente", "Corretor", "documento", "dt_nasc", "cliente_bairro", "nome_social", "first_name", "emails", "cpf_segurado")
    coisas = ("loja_nome", "canal_nome", "regional_nome", "produto_nome", "nome", "nome_mes", "nome_feriado", "receptor_id", "intercepto", "cargo", "cliente_sk", "clientes", "numero_clientes",
              "clientes_ativos", "Número de clientes", "capital_segurado_total", "cliente_uf", "corretor_regional", "tipo_pessoa", "tipo_documento", "numero_apolice", "numero_parcela", "margem", "nome_pais", "Nome da Corretora", "corretora_nome")
    casos += [(f"{c}: não pode ir a um arquivo aberto", identifica_pessoa(c)) for c in pessoais] + [(f"{c}: pode ir", not identifica_pessoa(c)) for c in coisas]
    casos += [
        ("Nome numa tabela de clientes é da pessoa; numa de lojas, não", identifica_pessoa("Nome", "Clientes") and identifica_pessoa("Código", "dim_cliente") and not identifica_pessoa("Nome", "Lojas")),
        ("outra coluna da tabela de clientes continua indo", not any(identifica_pessoa(c, "Clientes") for c in ("UF", "Faixa etária", "Nome do produto", "Segmento"))),
        ("num SQL, a palavra cliente é a tabela", not identifica_pessoa("cliente", sozinho=False) and identifica_pessoa("cliente_nome", sozinho=False)),
        ("marca e quantidade se reconhecem; número do documento não é quantidade",
         all(map(so_conta, ("cpf_invalido", "pct_cpf_invalido", "email_ausente", "cep_malformado", "qtd_email", "Taxa de CPF"))) and not any(map(so_conta, ("cpf", "numero_documento", "num_cpf", "cliente_nome")))),
    ]
    # paridade: coluna do projeto que a auditoria chama de pessoal também não sai num arquivo; marcas ficam com `so_conta`
    contratos = {c for f in (raiz / "contratos").rglob("*.y*ml") for c in re.findall(r"^\s*-?\s*name:\s*['\"]?(\w+)", f.read_text(encoding="utf-8"), re.M)}
    fora = sorted(c for c in contratos if sugere_dado_pessoal(c) and not identifica_pessoa(c) and not so_conta(c) and not c.endswith("_nome"))
    casos.append((f"o que a auditoria marca nos contratos ({len(contratos)} nomes) também é barrado na saída {fora or ''}".rstrip(), len(contratos) > 50 and not fora))
    # quem gera arquivo pergunta aqui, e não tem lista própria
    for arq in ("powerbi_migracao/migrar.py", "paineis_html/painel_html.py", "paineis_html/estudio_fontes.py"):
        txt = (raiz / arq).read_text(encoding="utf-8")
        casos.append((f"{arq} usa identifica_pessoa e não tem lista própria", "identifica_pessoa" in txt and not re.search(r"cpf\W{1,6}cnpj", txt)))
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

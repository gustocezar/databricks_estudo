"""Camada semântica do piloto C08 (crédito, base fictícia): o conteúdo que governanca/aplicar_semantica.py aplica
com `--dominio piloto_credito` (D-011). Tem os mesmos nomes de governanca/ontologia.py, o módulo do pos_venda.

Aqui fica só o conteúdo do domínio: domínio e subdomínios do Discover, Pages do glossário, Wikis escritas à mão,
classificação de dado pessoal, certificação e o modelo de Wiki por schema. O nome real do catálogo entra só em tempo
de execução (governanca/dominios.py, R10). Dado pessoal fica marcado por tag, sem máscara (decisão do projeto).
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "governanca"))
import dominios  # noqa: E402
import ontologia as _PV  # noqa: E402  (pos_venda: tags de dado pessoal e chaves padrão são as mesmas do workspace)

try:
    CAT = dominios.escolher(["--dominio", "piloto_credito"])["catalogo"]
except (SystemExit, FileNotFoundError):   # sem o mapa local (CI, ou o gerador do job): só o conteúdo, com o apelido
    CAT = "{catalogo_piloto}"
NOME = "Crédito (piloto)"

DOMINIO = {
    "tag_key": "Crédito piloto",
    "subtitle": "Carteira de crédito, posição diária das parcelas, pagamentos e qualidade dos dados do piloto C08",
    "description": (
        "Domínio do piloto C08 do framework: contratos de crédito, clientes, a posição diária das parcelas em aberto "
        "(saldo devedor e atraso), os pagamentos e estornos, e as regras de qualidade das 4 bases de origem. Base "
        "fictícia, gerada com defeitos plantados para provar as regras."),
    "icon": {"name": "BANK", "color": "#2F6B9A"},
}
SUB = {
    "cobranca": {"nome": "Posição e recebimentos",
                 "subtitle": "Saldo devedor, atraso, pagamentos e estornos",
                 "description": "A foto diária das parcelas em aberto (principal, juros, multa, saldo devedor e dias de "
                                "atraso) e os pagamentos e estornos de cada contrato."},
    "carteira": {"nome": "Clientes e contratos",
                 "subtitle": "Cadastro de clientes e contratos de crédito",
                 "description": "Quem é o cliente (com histórico, SCD2) e o que ele contratou: produto, canal, valor, taxa, "
                                "prazo e parcela."},
    "qualidade": {"nome": "Qualidade de dados",
                  "subtitle": "Barreira, quarentena, DQX como código e catálogo de regras",
                  "description": "As 15 regras do catálogo do piloto, as linhas barradas, as métricas do DQX e a triagem "
                                 "semanal das falhas (P41)."},
}

PAGES = [
    {"sub": "cobranca", "titulo": "Saldo devedor (piloto)",
     "sinonimos": ["saldo devedor", "saldo em aberto", "carteira em aberto", "exposição", "outstanding balance"],
     "descricao": "Quanto o cliente ainda deve numa parcela em aberto, na data da foto: principal + juros + multa.",
     "corpo": """## Definição
O **saldo devedor** é o valor em aberto de uma parcela na data da foto: `valor_principal + valor_juros + valor_multa`.

## Regra de negócio
- É **semiaditivo**: some entre contratos num mesmo dia, nunca entre dias. Num período, vale o último dia.
- A regra `saldo_inconsistente` barra a linha em que o saldo não fecha com as três parcelas (tolerância de R$ 0,01).

## Onde está nos dados
`gold.fact_posicao_parcela.valor_saldo_devedor`, uma linha por dia (`data_base`) e contrato."""},
    {"sub": "cobranca", "titulo": "Dias de atraso (piloto)",
     "sinonimos": ["atraso", "aging", "dias em atraso", "inadimplência", "days past due"],
     "descricao": "Quantos dias a parcela em aberto está vencida na data da foto; zero para a parcela em dia.",
     "corpo": """## Definição
**Dias de atraso** é a diferença entre a data da foto e o vencimento da parcela em aberto; zero quando em dia.

## Regra de negócio
- Nunca é negativo: a regra `atraso_negativo` barra a linha.
- Faixas usadas nas métricas: em dia, 1 a 30, 31 a 60, 61 a 90 e acima de 90 dias.

## Onde está nos dados
`gold.fact_posicao_parcela.dias_atraso` e `status` (EM_DIA, ATRASADO ou RENEGOCIADO)."""},
    {"sub": "cobranca", "titulo": "Pagamento e estorno (piloto)",
     "sinonimos": ["pagamento", "recebimento", "baixa", "estorno", "devolução", "payment", "chargeback"],
     "descricao": "Movimento de dinheiro numa parcela: pagamento (positivo) ou estorno (negativo).",
     "corpo": """## Definição
Um **pagamento** quita total ou parte de uma parcela. Um **estorno** desfaz um pagamento e tem valor negativo.

## Regra de negócio
- A origem marca o estorno na forma de pagamento (`ESTORNO`); a silver separa em `tipo_movimento`.
- Valor negativo só no estorno (`pagamento_negativo_sem_estorno`); data no futuro é barrada (`pagamento_no_futuro`).

## Onde está nos dados
`gold.fact_pagamento`, uma linha por `pagamento_id`; recebimento líquido = soma de `valor_pago`."""},
    {"sub": "carteira", "titulo": "Contrato de crédito (piloto)",
     "sinonimos": ["contrato", "operação", "empréstimo", "financiamento", "loan"],
     "descricao": "Operação de crédito de um cliente: produto, canal, valor contratado, taxa, prazo e parcela.",
     "corpo": """## Definição
O **contrato** é a operação de crédito: o cliente toma `valor_contratado` em BRL, a `taxa_mensal`, em `prazo_meses`
parcelas de `valor_parcela`.

## Regra de negócio
- Só contratos em BRL e com valor positivo entram (`moeda_invalida`, `valor_contratado_negativo`).
- Contrato sem cliente no cadastro entra ligado ao membro `NAO_IDENTIFICADO` (aviso `contrato_sem_cliente`).

## Onde está nos dados
`gold.dim_contrato` (SCD1), ligada aos fatos por `contrato_sk`."""},
    {"sub": "carteira", "titulo": "Cliente (piloto)",
     "sinonimos": ["cliente", "tomador", "devedor", "customer", "borrower"],
     "descricao": "Pessoa que tem contratos de crédito; o histórico do cadastro fica em versões (SCD2).",
     "corpo": """## Definição
O **cliente** é quem contrata o crédito. A dimensão guarda uma versão por mudança de cadastro (UF, segmento, renda).

## Regra de negócio
- Análises ligam fatos e clientes por `cliente_sk`, nunca por CPF ou nome (dado pessoal, marcado por tag).
- O cadastro duplicado vira uma linha só (aviso `cliente_duplicado`).

## Onde está nos dados
`gold.dim_cliente`: `atual = true` é a versão de hoje; `vigente_de` e `vigente_ate` dão a versão de cada dia."""},
    {"sub": "qualidade", "titulo": "Regra de qualidade (piloto)",
     "sinonimos": ["regra", "checagem", "validação", "quarentena", "barreira", "data quality rule"],
     "descricao": "Condição que uma linha da origem precisa cumprir; erro barra a linha, aviso deixa entrar marcado.",
     "corpo": """## Definição
Cada **regra** do catálogo julga uma base de origem. **Erro** manda a linha para a quarentena; **aviso** deixa
entrar e marca. A versão da regra vale pela data do dado (P41).

## Regra de negócio
- 15 regras, uma por defeito do gabarito; zero também é medido.
- Os avisos aceitam até 1% de falha (versão 2, desde 06/12/2026); o que passa disso vai para a triagem semanal.

## Onde está nos dados
`regras.catalogo_regras`, `regras.v_falhas_regras`, `regras.v_triagem_pendente` e `dq.dq_metricas_regras`."""},
]

W = {}


def wiki(tabela, sub, descricao, proposito, grao, atualizacao, qualidade, pode, nao_pode, exemplo, pages, tipo, entidade=None):
    W[f"{CAT}.{tabela}"] = dict(sub=sub, descricao=descricao, proposito=proposito, grao=grao, atualizacao=atualizacao,
                                qualidade=qualidade, pode=pode, nao_pode=nao_pode, exemplo=exemplo, pages=pages,
                                tipo=tipo, entidade=entidade)


_JOB = "Reprocessada inteira a cada execução do job piloto_credito_medalhao (sob demanda, sem agenda, R7)."
wiki("gold.fact_posicao_parcela", "cobranca",
     "Fato snapshot diária da posição das parcelas em aberto: saldo devedor, principal, juros, multa e atraso.",
     "Responde quanto está em aberto e em atraso em cada dia, por contrato, cliente e produto.",
     "1 linha por (data_base, contrato_id): a parcela em aberto do contrato na foto do dia.",
     _JOB, "Igual à silver em todas as 31 fotos (CONFERENCIA_E3); linhas com erro ficam na dq.quarentena.",
     "Somar o saldo entre contratos num mesmo dia; filtrar o último dia de um período.",
     "Somar saldos de dias diferentes (o saldo é semiaditivo).",
     f"SELECT data_base, sum(valor_saldo_devedor) AS saldo FROM {CAT}.gold.fact_posicao_parcela GROUP BY 1 ORDER BY 1",
     ["Saldo devedor (piloto)", "Dias de atraso (piloto)"], "fato_snapshot", "posicao")
wiki("gold.fact_pagamento", "cobranca",
     "Fato transacional dos pagamentos e estornos, um por pagamento.",
     "Responde quanto foi recebido (pagamentos menos estornos) por dia, contrato, cliente e forma de pagamento.",
     "1 linha por pagamento_id.", _JOB, "Igual à silver (199.901 linhas, R$ 301.488.030,94 em 06/12/2026).",
     "Somar valor_pago em qualquer período (é aditivo).", "Tratar estorno como pagamento: filtre tipo_movimento.",
     f"SELECT tipo_movimento, sum(valor_pago) FROM {CAT}.gold.fact_pagamento GROUP BY 1",
     ["Pagamento e estorno (piloto)"], "fato_transacional", "pagamento")
wiki("gold.dim_cliente", "carteira",
     "Dimensão conformada de clientes, com histórico (SCD2) e o membro -1 NAO_IDENTIFICADO.",
     "Dá o atributo do cliente de hoje (atual = true) ou do dia do fato (vigente_de e vigente_ate).",
     "1 linha por versão do cliente; cliente_sk é a chave.", _JOB,
     "Uma versão atual por cliente; idempotente ao reprocessar (CONFERENCIA_E3).",
     "Filtrar e agrupar por UF, segmento e renda.", "Listar CPF, nome ou nascimento em resposta ou relatório.",
     f"SELECT segmento, count(*) FROM {CAT}.gold.dim_cliente WHERE atual GROUP BY 1",
     ["Cliente (piloto)"], "dimensao_scd2", "cliente")
wiki("gold.dim_contrato", "carteira",
     "Dimensão conformada de contratos (SCD1), com produto, canal e condições do crédito.",
     "Dá o produto, o canal e as condições de cada contrato aos dois fatos.",
     "1 linha por contrato_id; contrato_sk é a chave; -1 é o contrato não identificado.", _JOB,
     "Só contratos em BRL e com valor positivo; cliente sem cadastro marcado em cliente_identificado.",
     "Agrupar os fatos por produto e canal.", "Somar valor_contratado com o saldo da posição (grãos diferentes).",
     f"SELECT produto, count(*), sum(valor_contratado) FROM {CAT}.gold.dim_contrato GROUP BY 1",
     ["Contrato de crédito (piloto)"], "dimensao", "contrato")
wiki("gold.dim_data", "cobranca",
     "Dimensão de datas usada pelos dois fatos e pelos contratos.",
     "Dá ano, mês, dia da semana e fim de mês para filtrar e agrupar no tempo.",
     "1 linha por data; data_sk (yyyyMMdd) é a chave.", _JOB, "Toda data dos fatos existe aqui (CONFERENCIA_E3).",
     "Filtrar o fim de mês para ler o saldo do mês.", "Usar para somar saldo entre dias.",
     f"SELECT ano_mes, count(*) FROM {CAT}.gold.dim_data GROUP BY 1 ORDER BY 1",
     [], "dimensao", "data")
wiki("dq.quarentena", "qualidade",
     "Linhas barradas pelas regras de erro, uma por linha de origem, com todos os motivos e a linha inteira em JSON.",
     "Mostra o que não entrou na silver e por quê; é a fonte da triagem e do plano de ação.",
     "1 linha por linha barrada da origem (origem e chave).", _JOB,
     "Falhas da barreira = DQX regra a regra; origem = silver + quarentena + duplicatas nas 4 bases.",
     "Contar barradas por regra e base; corrigir na origem.", "Copiar o registro para fora: ele traz dado pessoal.",
     f"SELECT origem, r AS regra, count(*) FROM {CAT}.dq.quarentena LATERAL VIEW explode(regras) t AS r GROUP BY 1, 2",
     ["Regra de qualidade (piloto)"], "quarentena", None)

CAMADA_SCHEMA = {"silver": "silver", "gold": "gold", "dq": "qualidade", "regras": "regras", "ontologia": "ontologia"}
CERTIFICADAS = [f"{CAT}.gold.{t}" for t in ("fact_posicao_parcela", "fact_pagamento", "dim_cliente", "dim_contrato", "dim_data")]

# classificação técnica por nome de coluna; a categoria LGPD segue a do pos_venda
CLASSIFICACAO = {"cpf": ["class.br_cpf"], "nome": ["class.name"], "data_nascimento": ["class.date_of_birth"],
                 "renda_mensal": ["class.compensation"]}
TAG_DADO_PESSOAL, VALORES_DADO_PESSOAL = _PV.TAG_DADO_PESSOAL, _PV.VALORES_DADO_PESSOAL
# a linha inteira da quarentena (JSON) traz CPF, nome e nascimento das linhas de origem_a: marcada pelo pior caso
DADO_PESSOAL_EXTRA = [(f"{CAT}.dq.quarentena", "registro", "identificacao")]

DOMINIO_PADRAO = "credito_piloto"
RESPONSAVEL = "credito_piloto"       # papel dono das regras do piloto (catálogo, G4)
TAG_DOMINIO_PADRAO = _PV.TAG_DOMINIO_PADRAO
VALORES_DOMINIO_PADRAO = {"domain": [DOMINIO_PADRAO], "subject_area": list(SUB), "data_owner": [RESPONSAVEL]}

SUB_SEM_WIKI = {"silver": "cobranca", "dq": "qualidade", "regras": "qualidade", "ontologia": "cobranca"}
SUB_SEM_WIKI_TABELA = {"silver.cliente": "carteira", "silver.contrato": "carteira"}

WIKI_BASE = {
    "silver": dict(sub=None, proposito="Dado apto da origem: passou pelas regras de erro e foi deduplicado.",
                   atualizacao=_JOB, qualidade="Origem = silver + quarentena + duplicatas descartadas (CONFERENCIA_E3).",
                   pode="Conferir a gold contra a origem.", nao_pode="Usar em painel ou Genie: use a gold."),
    "gold": dict(sub=None, proposito="Estrela do desenho 3 do piloto.", atualizacao=_JOB,
                 qualidade="Chaves primárias com RELY e estrangeiras declaradas.",
                 pode="Consultar para análise.", nao_pode="Expor dados pessoais."),
    "dq": dict(sub="qualidade", proposito="Resultado da barreira e do DQX como código (trilha A, D-002).",
               atualizacao="Gravado pela tarefa dqx no fim do job do piloto.",
               qualidade="Erros do DQX = barreira regra a regra (E4A).",
               pode="Medir o percentual que atende cada regra.", nao_pode="Copiar linhas com dado pessoal para fora."),
    "regras": dict(sub="qualidade", proposito="Catálogo de regras com versão e vigência, triagem e retroalimentação (P41, T4.8).",
                   atualizacao="Catálogo e triagem: sob demanda (gerar_medalhao.py aplicar regras e o rito de segunda). "
                               "Visões: acompanham o job.",
                   qualidade="gerar_medalhao.py conferir, seções T4.8 e T4.9.",
                   pode="Triar falhas e ver quando uma regra mudou.",
                   nao_pode="Editar o catálogo na tabela: a fonte são os YAML em specs/piloto_credito/regras/."),
}
WIKI_BASE_PADRAO = dict(sub=None, proposito="Ativo do piloto C08.", atualizacao="Veja a linhagem abaixo.",
                        qualidade="Descrição e tags conferidas pela auditoria.", pode="Consultar para análise.",
                        nao_pode="Expor dados pessoais.")
ATUALIZACAO_TABELA = {"regras.catalogo_regras": "sob_demanda", "regras.triagem_regras": "sob_demanda",
                      "gold.fact_posicao_parcela": "sob_demanda", "gold.fact_pagamento": "sob_demanda",
                      "gold.dim_cliente": "sob_demanda", "gold.dim_contrato": "sob_demanda", "gold.dim_data": "sob_demanda",
                      "silver.cliente": "sob_demanda", "silver.contrato": "sob_demanda", "silver.posicao": "sob_demanda",
                      "silver.pagamento": "sob_demanda", "dq.quarentena": "sob_demanda"}
ATUALIZACAO_PADRAO = "sob_demanda"   # o job do piloto não tem agenda (R7): nada aqui é diário


def categoria_dado_pessoal(coluna):
    cats = {_PV.CATEGORIA_DADO_PESSOAL[c] for c in CLASSIFICACAO.get(coluna, []) if c in _PV.CATEGORIA_DADO_PESSOAL}
    return next((c for c in _PV.ORDEM_CATEGORIA if c in cats), None)

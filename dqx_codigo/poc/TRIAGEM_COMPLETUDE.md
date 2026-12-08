# Triagem das 68 candidatas de não nulo do DQProfiler · 08/12/2026 (N56, segunda parte)

Feita pelo loop noturno de 08/12. Entrada: as 68 candidatas `is_not_null` (31) e `is_not_null_and_not_empty` (37) de
[candidatas.json](candidatas.json), tiradas pelo perfil da POC de 07/12 ([RESULTADO.md](RESULTADO.md)), uma por
coluna de `pos_venda.bronze.pagamentos_pendentes_eventos`. Referência: as colunas críticas da `v_completude`
(`COMPLETUDE` em `governanca/qualidade_central.py`).

Medida: linhas vazias (nulo ou texto em branco, a mesma regra da `v_completude`) de cada coluna não coberta na bronze,
no último dia (`data_extracao` 09/01/2027, 7.756 linhas) e no histórico inteiro (1.718.895 linhas). Só contagens, sem
valor de coluna. A candidata não vira regra: a triagem diz onde a completude dela é medida, ou se deve ser.

## Resultado

| Grupo | Candidatas | O que fazer |
|---|---|---|
| A · já é coluna crítica da bronze | 12 | nada |
| B · já medida na gold (fato ou dimensão) | 13 | nada; a gold é o lugar da completude do atributo |
| C · propor como coluna crítica da bronze | 7 | entrar no `COMPLETUDE` da bronze (próximo passo do N56) |
| D · atributo descritivo ou derivado | 24 | fora, salvo pedido do negócio |
| E · cadastro com dado pessoal | 12 | pergunta para o questionário do negócio |
| **Total** | **68** | |

### A · já é coluna crítica da bronze (12)
`canal_venda`, `cliente_data_nascimento`, `data_vencimento`, `forma_pagamento`, `numero_apolice`, `numero_parcela`,
`pendencia_id`, `produto_codigo`, `status_cobranca`, `tipo_evento`, `valor_parcela`, `valor_total_pendente`.

### B · já medida na gold (13)
| Coluna | Onde a `v_completude` mede | Vazios na bronze (histórico) |
|---|---|---|
| `canal_ultimo_contato`, `dias_atraso` | `fact_pagamento_pendente_snapshot` | 0 |
| `status_apolice`, `data_emissao`, `data_inicio_vigencia`, `valor_premio_periodico`, `capital_segurado_total` | `dim_apolice` | 60, 34, 21, 0, 0 |
| `produto_nome`, `categoria_produto`, `ramo`, `cobertura_principal_codigo` | `dim_produto` | 36, 40, 0, 47 |
| `cliente_sexo`, `cliente_uf` | `dim_cliente` | 0 |

As lacunas de apólice e de produto da bronze são as mesmas que a `v_completude` já mostra nas dimensões (CHANGELOG de
07/12: 40 apólices sem status, 23 sem emissão, 15 sem início de vigência; 1 produto sem nome e categoria).

### C · propor como coluna crítica da bronze (7)
| Coluna | Por quê | Vazios no último dia / histórico |
|---|---|---|
| `ponto_venda_codigo` | chave da `dim_ponto_venda`. **A gold não enxerga a lacuna:** a fato guarda `xxhash64(ponto_venda_codigo)`, que não é nulo quando o código é nulo, e a dimensão recebe "PONTO SEM CODIGO". É o incidente sintético I38 (`carga_diaria/gerar_carga.py`), que não tem regra no catálogo nem entrada no roteiro do DQX | **29** / 29 |
| `data_extracao` | é o eixo do dia da própria `v_completude` e de toda conferência diária; uma linha sem ela some do agrupamento | 0 / 0 |
| `motivo_pendencia`, `periodicidade_pagamento` | viram chave da fato por `xxhash64`, como o ponto de venda: o vazio só aparece na bronze | 0 / 0 |
| `valor_multa`, `valor_juros` | entram no KPI "Multa e juros em aberto" (P52) | 0 / 0 |
| `sistema_origem` | atributo da `v_qualidade_negocio` (taxa de barrados por sistema) | 0 / 0 |

### D · atributo descritivo ou derivado (24)
`ponto_venda_nome` (39 vazios no histórico, os do I38), `ponto_venda_cidade`, `ponto_venda_uf`, `ponto_venda_regional`,
`ponto_venda_tipo`, `cobertura_principal_nome`, `capital_segurado_principal`, `data_fim_vigencia_atual` (49),
`data_geracao_cobranca`, `dia_vencimento`, `meses_periodicidade`, `qtd_beneficiarios`, `qtd_coberturas`,
`qtd_endossos`, `possui_assistencia_funeral`, `possui_dit`, `possui_doencas_graves`, `possui_ifpd`, `possui_ipta`,
`parcela_afetada_por_endosso`, `tentativas_cobranca`, `data_ultima_tentativa`, e as duas derivadas: `faixa_atraso` (a
`faixa_atraso_sk` da gold sai de `dias_atraso` pela função `faixa_atraso` de `regras/`) e `competencia` (o mês de
`data_vencimento`, que já é crítica). Fora dos 2 citados, 0 vazios no histórico. Ficam fora da lista crítica: não
entram em chave, KPI nem regra de cálculo, ou repetem uma coluna que já é crítica.

### E · cadastro com dado pessoal (12)
`cliente_bairro`, `cliente_cep`, `cliente_cidade`, `cliente_data_cadastro`, `cliente_endereco_completo`,
`cliente_estado_civil`, `cliente_fumante`, `cliente_logradouro`, `cliente_numero`, `cliente_profissao`,
`cliente_renda_faixa`, `parentesco_beneficiario_principal`. Todas com 0 vazios. Medir a completude do cadastro é
pergunta do negócio (o que o cadastro precisa ter), não do perfil; a medida usa só contagens, como as do e-mail e do
celular na `dim_cliente`.

## O que a triagem não decide
- A ligação da taxa de preenchimento à nota de completude (P51) muda a conta do score e fica para o próximo passo do
  N56.
- A regra de qualidade para o I38 (ponto de venda sem código) seria uma versão nova no catálogo, com aprovação do dono
  (P41).

# Databricks notebook source
# MAGIC %md
# MAGIC # Conferência diária do contrato da gold (ODCS v3.1.0)
# MAGIC
# MAGIC Gerado por `governanca/contratos.py gerar`: não edite aqui. Confere a promessa do contrato
# MAGIC (`contratos/pos_venda_gold.odcs.yaml`, versão 1.1.0) contra o Unity Catalog de hoje: tabelas, colunas, tipo,
# MAGIC nulo, PK, FK, tag `dado_pessoal` e `data_owner`. Só metadados, nenhuma linha de dado.
# MAGIC
# MAGIC - **quebra** (sumiu, mudou o tipo, a chave, a relação, a marcação de dado pessoal ou o dono): a tarefa falha.
# MAGIC - **aviso** (coluna, tabela, FK ou tag nova que o contrato não declara): fica registrado; gere o contrato de novo.
# MAGIC
# MAGIC O resultado vai para `pos_venda.conformidade.contrato_conferencia`, uma linha por divergência e uma de resumo por execução.

# COMMAND ----------

import datetime
import json

CAT, SCHEMA = 'pos_venda', 'gold'
PREFIXOS = ('fact_', 'dim_', 'bridge_')
PROMESSA = json.loads(r"""{
 "dono": "financeiro_pos_venda",
 "tabelas": {
  "bridge_apolice_cobertura": {
   "_carga_ts": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "timestamp"
   },
   "apolice_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": 1,
    "tipo": "bigint"
   },
   "capital_segurado_cobertura": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "decimal(14,2)"
   },
   "cobertura_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": 2,
    "tipo": "bigint"
   },
   "papel_cobertura": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": 3,
    "tipo": "string"
   }
  },
  "dim_apolice": {
   "_carga_ts": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "timestamp"
   },
   "apolice_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": 1,
    "tipo": "bigint"
   },
   "capital_segurado_principal": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "decimal(14,2)"
   },
   "capital_segurado_total": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "decimal(14,2)"
   },
   "data_emissao": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "date"
   },
   "data_fim_vigencia_atual": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "date"
   },
   "data_inicio_vigencia": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "date"
   },
   "data_ultimo_endosso": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "date"
   },
   "dia_vencimento": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "numero_apolice": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "numero_ultimo_endosso": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "parentesco_beneficiario_principal": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "possui_assistencia_funeral": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "boolean"
   },
   "possui_dit": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "boolean"
   },
   "possui_doencas_graves": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "boolean"
   },
   "possui_ifpd": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "boolean"
   },
   "possui_ipta": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "boolean"
   },
   "qtd_beneficiarios": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "qtd_coberturas": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "qtd_endossos": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "status_apolice": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "tipo_ultimo_endosso": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "valor_premio_periodico": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "decimal(14,2)"
   }
  },
  "dim_apolice_versao": {
   "_carga_ts": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "timestamp"
   },
   "apolice_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "apolice_versao_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": 1,
    "tipo": "bigint"
   },
   "capital_segurado_principal": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "decimal(14,2)"
   },
   "capital_segurado_total": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "decimal(14,2)"
   },
   "data_emissao": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "date"
   },
   "data_fim_vigencia_atual": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "date"
   },
   "data_inicio_vigencia": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "date"
   },
   "data_ultimo_endosso": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "date"
   },
   "dia_vencimento": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "numero_apolice": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "numero_ultimo_endosso": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "parentesco_beneficiario_principal": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "possui_assistencia_funeral": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "boolean"
   },
   "possui_dit": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "boolean"
   },
   "possui_doencas_graves": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "boolean"
   },
   "possui_ifpd": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "boolean"
   },
   "possui_ipta": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "boolean"
   },
   "qtd_beneficiarios": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "qtd_coberturas": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "qtd_endossos": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "status_apolice": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "tipo_ultimo_endosso": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "valor_premio_periodico": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "decimal(14,2)"
   },
   "versao": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "versao_atual": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "boolean"
   },
   "vigente_ate": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "date"
   },
   "vigente_de": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "date"
   }
  },
  "dim_cliente": {
   "_carga_ts": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "timestamp"
   },
   "cliente_bairro": {
    "dado_pessoal": "endereco",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_celular": {
    "dado_pessoal": "contato",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_cep": {
    "dado_pessoal": "endereco",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_cidade": {
    "dado_pessoal": "endereco",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_complemento": {
    "dado_pessoal": "endereco",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_cpf": {
    "dado_pessoal": "identificacao",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_cpf_valido": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "boolean"
   },
   "cliente_data_cadastro": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "date"
   },
   "cliente_data_nascimento": {
    "dado_pessoal": "perfil",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "date"
   },
   "cliente_email": {
    "dado_pessoal": "contato",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_endereco_completo": {
    "dado_pessoal": "endereco",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_estado_civil": {
    "dado_pessoal": "perfil",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_faixa_etaria": {
    "dado_pessoal": "perfil",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_fumante": {
    "dado_pessoal": "sensivel",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "boolean"
   },
   "cliente_id": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_idade": {
    "dado_pessoal": "perfil",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "cliente_logradouro": {
    "dado_pessoal": "endereco",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_nome": {
    "dado_pessoal": "identificacao",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_numero": {
    "dado_pessoal": "endereco",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_profissao": {
    "dado_pessoal": "perfil",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_renda_faixa": {
    "dado_pessoal": "perfil",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_rg": {
    "dado_pessoal": "identificacao",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_rg_data_emissao": {
    "dado_pessoal": "identificacao",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "date"
   },
   "cliente_rg_orgao_emissor": {
    "dado_pessoal": "identificacao",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_rg_uf_emissor": {
    "dado_pessoal": "identificacao",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_sexo": {
    "dado_pessoal": "perfil",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": 1,
    "tipo": "bigint"
   },
   "cliente_telefone_fixo": {
    "dado_pessoal": "contato",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_uf": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   }
  },
  "dim_cliente_versao": {
   "_carga_ts": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "timestamp"
   },
   "cliente_cidade": {
    "dado_pessoal": "endereco",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_estado_civil": {
    "dado_pessoal": "perfil",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_faixa_etaria": {
    "dado_pessoal": "perfil",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_fumante": {
    "dado_pessoal": "sensivel",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "boolean"
   },
   "cliente_profissao": {
    "dado_pessoal": "perfil",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_renda_faixa": {
    "dado_pessoal": "perfil",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_sexo": {
    "dado_pessoal": "perfil",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "cliente_uf": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_versao_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": 1,
    "tipo": "bigint"
   },
   "versao": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "versao_atual": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "boolean"
   },
   "vigente_ate": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "date"
   },
   "vigente_de": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "date"
   }
  },
  "dim_cobertura": {
   "_carga_ts": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "timestamp"
   },
   "cobertura_codigo": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cobertura_nome": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cobertura_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": 1,
    "tipo": "bigint"
   },
   "grupo_cobertura": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   }
  },
  "dim_corretor": {
   "_carga_ts": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "timestamp"
   },
   "corretor_comissao_pct": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "decimal(5,2)"
   },
   "corretor_data_credenciamento": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "date"
   },
   "corretor_documento": {
    "dado_pessoal": "identificacao",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "corretor_id": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "corretor_nome": {
    "dado_pessoal": "identificacao",
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "corretor_regional": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "corretor_registro_susep": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "corretor_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": 1,
    "tipo": "bigint"
   },
   "corretor_status": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "corretor_tipo_pessoa": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   }
  },
  "dim_data": {
   "_carga_ts": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "timestamp"
   },
   "ano": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "ano_mes": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "data": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "date"
   },
   "data_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": 1,
    "tipo": "int"
   },
   "dia": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "dia_semana": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "dia_util": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "boolean"
   },
   "feriado_nacional": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "boolean"
   },
   "fim_de_semana": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "boolean"
   },
   "mes": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "nome_dia_semana": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "nome_feriado": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "nome_mes": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "numero_dia_util_mes": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "periodo_contabil": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "ponto_facultativo": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "boolean"
   },
   "semana_ano": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "semestre": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "trimestre": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "ultimo_dia_mes": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "boolean"
   },
   "ultimo_dia_util_mes": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "boolean"
   }
  },
  "dim_faixa_atraso": {
   "_carga_ts": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "timestamp"
   },
   "descricao_faixa": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "dias_max": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "dias_min": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "faixa_atraso": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "faixa_atraso_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": 1,
    "tipo": "bigint"
   },
   "ordem_faixa": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   }
  },
  "dim_forma_pagamento": {
   "_carga_ts": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "timestamp"
   },
   "forma_pagamento": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "forma_pagamento_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": 1,
    "tipo": "bigint"
   },
   "grupo_forma_pagamento": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   }
  },
  "dim_motivo_pendencia": {
   "_carga_ts": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "timestamp"
   },
   "grupo_motivo": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "motivo_pendencia": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "motivo_pendencia_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": 1,
    "tipo": "bigint"
   }
  },
  "dim_periodicidade": {
   "_carga_ts": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "timestamp"
   },
   "meses_periodicidade": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "parcelas_por_ano": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "periodicidade_pagamento": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "periodicidade_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": 1,
    "tipo": "bigint"
   }
  },
  "dim_ponto_venda": {
   "_carga_ts": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "timestamp"
   },
   "canal_venda": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "ponto_venda_cidade": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "ponto_venda_codigo": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "ponto_venda_nome": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "ponto_venda_regional": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "ponto_venda_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": 1,
    "tipo": "bigint"
   },
   "ponto_venda_tipo": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "ponto_venda_uf": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   }
  },
  "dim_produto": {
   "_carga_ts": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "timestamp"
   },
   "categoria_produto": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cobertura_principal_codigo": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cobertura_principal_nome": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "produto_codigo": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "produto_nome": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "produto_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": 1,
    "tipo": "bigint"
   },
   "ramo": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   }
  },
  "dim_status_cobranca": {
   "_carga_ts": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "timestamp"
   },
   "em_aberto": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "boolean"
   },
   "fase_cobranca": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "ordem_fase": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "status_cobranca": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "status_cobranca_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": 1,
    "tipo": "bigint"
   }
  },
  "fact_baixa": {
   "_carga_ts": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "timestamp"
   },
   "_execucao_id": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "apolice_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "apolice_versao_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "cliente_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "cliente_versao_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "corretor_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "data_baixa_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": null,
    "tipo": "int"
   },
   "data_vencimento_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "dias_atraso_na_baixa": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "faixa_atraso_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "forma_pagamento_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "motivo_pendencia_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "numero_apolice": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "numero_parcela": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "pendencia_id": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": null,
    "tipo": "string"
   },
   "periodicidade_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "ponto_venda_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "produto_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "qtd_baixas": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "valor_juros": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "decimal(14,2)"
   },
   "valor_multa": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "decimal(14,2)"
   },
   "valor_pago": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "decimal(14,2)"
   },
   "valor_parcela": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "decimal(14,2)"
   }
  },
  "fact_ciclo_pendencia": {
   "_carga_ts": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "timestamp"
   },
   "_execucao_id": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "apolice_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_apolice.apolice_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "cliente_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_cliente.cliente_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "corretor_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_corretor.corretor_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "data_baixa_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_data.data_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "data_cancelamento_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_data.data_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "data_cobranca_externa_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_data.data_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "data_entrada_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_data.data_sk"
    ],
    "obrigatoria": true,
    "pk": null,
    "tipo": "int"
   },
   "data_primeira_tentativa_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_data.data_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "data_ultimo_evento_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_data.data_sk"
    ],
    "obrigatoria": true,
    "pk": null,
    "tipo": "int"
   },
   "data_vencimento_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_data.data_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "dias_ate_baixa": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "dias_ate_cobranca_externa": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "dias_ate_primeira_tentativa": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "dias_atraso_na_baixa": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "dias_em_aberto": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": null,
    "tipo": "int"
   },
   "etapa_ciclo": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": null,
    "tipo": "string"
   },
   "forma_pagamento_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_forma_pagamento.forma_pagamento_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "motivo_pendencia_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_motivo_pendencia.motivo_pendencia_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "numero_apolice": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "numero_parcela": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "pendencia_id": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": 1,
    "tipo": "string"
   },
   "periodicidade_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_periodicidade.periodicidade_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "ponto_venda_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_ponto_venda.ponto_venda_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "produto_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_produto.produto_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "qtd_estornos": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": null,
    "tipo": "int"
   },
   "qtd_eventos": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": null,
    "tipo": "int"
   },
   "qtd_pendencias": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": null,
    "tipo": "int"
   },
   "status_cobranca_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_status_cobranca.status_cobranca_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "valor_pago": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "decimal(14,2)"
   },
   "valor_parcela": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "decimal(14,2)"
   }
  },
  "fact_fechamento_mensal": {
   "_execucao_id": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "congelado_em": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": null,
    "tipo": "timestamp"
   },
   "data_fechamento_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_data.data_sk"
    ],
    "obrigatoria": true,
    "pk": null,
    "tipo": "int"
   },
   "faixa_atraso_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_faixa_atraso.faixa_atraso_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "fechamento_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": 1,
    "tipo": "bigint"
   },
   "motivo": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": null,
    "tipo": "string"
   },
   "periodo_contabil": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": null,
    "tipo": "string"
   },
   "produto_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_produto.produto_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "qtd_baixas_liquidas": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": null,
    "tipo": "int"
   },
   "qtd_pendencias_abertas": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": null,
    "tipo": "int"
   },
   "valor_parcela_aberto": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": null,
    "tipo": "decimal(16,2)"
   },
   "valor_recuperado_liquido": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": null,
    "tipo": "decimal(16,2)"
   },
   "valor_total_pendente": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": null,
    "tipo": "decimal(16,2)"
   },
   "versao_fechamento": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": null,
    "tipo": "int"
   }
  },
  "fact_movimento_financeiro": {
   "_carga_ts": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "timestamp"
   },
   "_execucao_id": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "apolice_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_apolice.apolice_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "apolice_versao_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_apolice_versao.apolice_versao_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "cliente_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_cliente.cliente_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "cliente_versao_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_cliente_versao.cliente_versao_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "corretor_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_corretor.corretor_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "data_movimento_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_data.data_sk"
    ],
    "obrigatoria": true,
    "pk": null,
    "tipo": "int"
   },
   "data_registro_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_data.data_sk"
    ],
    "obrigatoria": true,
    "pk": null,
    "tipo": "int"
   },
   "data_vencimento_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_data.data_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "dias_atraso_na_baixa": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "faixa_atraso_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_faixa_atraso.faixa_atraso_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "forma_pagamento_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_forma_pagamento.forma_pagamento_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "motivo_pendencia_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_motivo_pendencia.motivo_pendencia_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "movimento_estornado_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "movimento_sk": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": 1,
    "tipo": "bigint"
   },
   "numero_apolice": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "numero_parcela": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "pendencia_id": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": null,
    "tipo": "string"
   },
   "periodicidade_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_periodicidade.periodicidade_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "ponto_venda_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_ponto_venda.ponto_venda_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "produto_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_produto.produto_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "qtd_baixas": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "sinal": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": null,
    "tipo": "int"
   },
   "tipo_movimento": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": null,
    "tipo": "string"
   },
   "valor_juros": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "decimal(14,2)"
   },
   "valor_multa": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "decimal(14,2)"
   },
   "valor_pago": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "decimal(14,2)"
   },
   "valor_parcela": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "decimal(14,2)"
   }
  },
  "fact_pagamento_pendente_snapshot": {
   "_carga_ts": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "timestamp"
   },
   "_execucao_id": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "apolice_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_apolice.apolice_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "apolice_versao_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_apolice_versao.apolice_versao_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "canal_ultimo_contato": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "cliente_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_cliente.cliente_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "cliente_versao_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_cliente_versao.cliente_versao_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "corretor_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_corretor.corretor_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "data_emissao_apolice_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_data.data_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "data_entrada_pendencia_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_data.data_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "data_referencia_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_data.data_sk"
    ],
    "obrigatoria": true,
    "pk": 1,
    "tipo": "int"
   },
   "data_ultima_tentativa_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_data.data_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "data_vencimento_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_data.data_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "dias_atraso": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "faixa_atraso_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_faixa_atraso.faixa_atraso_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "forma_pagamento_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_forma_pagamento.forma_pagamento_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "motivo_pendencia_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_motivo_pendencia.motivo_pendencia_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "numero_apolice": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "string"
   },
   "numero_parcela": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "parcela_afetada_por_endosso": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "boolean"
   },
   "pendencia_id": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": true,
    "pk": 2,
    "tipo": "string"
   },
   "periodicidade_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_periodicidade.periodicidade_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "ponto_venda_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_ponto_venda.ponto_venda_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "produto_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_produto.produto_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "qtd_pendencias": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "status_cobranca_sk": {
    "dado_pessoal": null,
    "fk": [
     "dim_status_cobranca.status_cobranca_sk"
    ],
    "obrigatoria": false,
    "pk": null,
    "tipo": "bigint"
   },
   "tentativas_cobranca": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "int"
   },
   "valor_juros": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "decimal(14,2)"
   },
   "valor_multa": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "decimal(14,2)"
   },
   "valor_parcela": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "decimal(14,2)"
   },
   "valor_total_pendente": {
    "dado_pessoal": null,
    "fk": [],
    "obrigatoria": false,
    "pk": null,
    "tipo": "decimal(14,2)"
   }
  }
 },
 "versao": "1.1.0"
}""")


def ler_metadados(q):
    """Metadados da estrela no Unity Catalog. `q(sql)` devolve uma lista de dicts. Só metadados, nenhuma linha de dado.
    O notebook da conferência diária (conformidade/src/contrato_diario.py) embute esta mesma função."""
    filtro = " OR ".join(f"table_name LIKE '{p}%'" for p in PREFIXOS)
    tabelas = q(f"""SELECT table_name t, table_type tipo, coalesce(comment, '') comentario FROM {CAT}.information_schema.tables
WHERE table_schema = '{SCHEMA}' AND ({filtro}) ORDER BY t""")
    colunas = q(f"""SELECT table_name t, column_name c, ordinal_position o, data_type d, full_data_type dc, is_nullable nulo,
  coalesce(comment, '') comentario FROM {CAT}.information_schema.columns
WHERE table_schema = '{SCHEMA}' AND ({filtro}) ORDER BY t, o""")
    pks = q(f"""SELECT k.table_name t, k.column_name c, k.ordinal_position o
FROM {CAT}.information_schema.table_constraints tc JOIN {CAT}.information_schema.key_column_usage k
  ON k.constraint_name = tc.constraint_name AND k.constraint_schema = tc.constraint_schema
WHERE tc.constraint_type = 'PRIMARY KEY' AND tc.table_schema = '{SCHEMA}' ORDER BY t, o""")
    fks = q(f"""SELECT k.table_name t, k.column_name c, pk.table_schema ps, pk.table_name pt, pk.column_name pc
FROM {CAT}.information_schema.referential_constraints rc
JOIN {CAT}.information_schema.key_column_usage k ON k.constraint_name = rc.constraint_name AND k.constraint_schema = rc.constraint_schema
JOIN {CAT}.information_schema.key_column_usage pk ON pk.constraint_name = rc.unique_constraint_name
  AND pk.constraint_schema = rc.unique_constraint_schema AND pk.ordinal_position = k.position_in_unique_constraint
WHERE k.table_schema = '{SCHEMA}' ORDER BY t, c""")
    ttags = q(f"""SELECT table_name t, tag_name n, coalesce(tag_value, '') v FROM system.information_schema.table_tags
WHERE catalog_name = '{CAT}' AND schema_name = '{SCHEMA}' ORDER BY t, n""")
    ctags = q(f"""SELECT table_name t, column_name c, tag_name n, coalesce(tag_value, '') v FROM system.information_schema.column_tags
WHERE catalog_name = '{CAT}' AND schema_name = '{SCHEMA}' ORDER BY t, c, n""")
    nomes = {x["t"] for x in tabelas}
    meta = {"catalogo": CAT, "schema": SCHEMA, "tabelas": {}}
    for x in tabelas:
        meta["tabelas"][x["t"]] = {"tipo": x["tipo"], "comentario": x["comentario"], "colunas": [], "pk": [], "fks": [],
                                  "tags": {}}
    for x in colunas:
        meta["tabelas"][x["t"]]["colunas"].append({"nome": x["c"], "tipo": x["d"], "tipo_completo": x["dc"],
                                                  "nulo": x["nulo"] == "YES", "comentario": x["comentario"], "tags": {}})
    for x in pks:
        if x["t"] in nomes:
            meta["tabelas"][x["t"]]["pk"].append(x["c"])
    for x in fks:
        if x["t"] in nomes:
            meta["tabelas"][x["t"]]["fks"].append({"coluna": x["c"], "schema": x["ps"], "tabela": x["pt"], "coluna_ref": x["pc"]})
    for x in ttags:
        if x["t"] in nomes:
            meta["tabelas"][x["t"]]["tags"][x["n"]] = x["v"]
    for x in ctags:
        if x["t"] in nomes:
            for c in meta["tabelas"][x["t"]]["colunas"]:
                if c["nome"] == x["c"]:
                    c["tags"][x["n"]] = x["v"]
    return meta


def comparar(prom, meta):
    """Divergências entre a promessa e o Unity Catalog: (tabela, coluna, item, prometido, encontrado, classe).
    quebra = quem consome sente (sumiu, mudou o tipo, a chave, a relação, a marcação de dado pessoal ou o dono);
    aviso = acréscimo que o contrato ainda não declara (gere o contrato de novo)."""
    div = []
    achadas = meta["tabelas"]
    for t, cols in sorted(prom["tabelas"].items()):
        if t not in achadas:
            div.append((t, None, "tabela", "existe", "sumiu", "quebra"))
            continue
        a = achadas[t]
        dono = a["tags"].get("data_owner")
        if dono != prom["dono"]:
            div.append((t, None, "data_owner", prom["dono"], str(dono), "quebra"))
        reais = {c["nome"]: c for c in a["colunas"]}
        pk = {c: i + 1 for i, c in enumerate(a["pk"])}
        fks = {}
        for f in a["fks"]:
            fks.setdefault(f["coluna"], []).append(f"{f['tabela']}.{f['coluna_ref']}")
        for nome, p in sorted(cols.items()):
            r = reais.get(nome)
            if r is None:
                div.append((t, nome, "coluna", "existe", "sumiu", "quebra"))
                continue
            tipo = r["tipo_completo"] or r["tipo"]
            if tipo != p["tipo"]:
                div.append((t, nome, "tipo", p["tipo"], tipo, "quebra"))
            if p["obrigatoria"] and r["nulo"]:
                div.append((t, nome, "nulo", "obrigatória", "aceita nulo", "quebra"))
            elif not p["obrigatoria"] and not r["nulo"]:
                div.append((t, nome, "nulo", "aceita nulo", "obrigatória", "aviso"))
            if pk.get(nome) != p["pk"]:
                div.append((t, nome, "pk", str(p["pk"]), str(pk.get(nome)), "quebra"))
            achou = sorted(x for x in fks.get(nome, []) if x.split(".")[0] in prom["tabelas"])
            for x in sorted(set(p["fk"]) - set(achou)):
                div.append((t, nome, "fk", x, "sumiu", "quebra"))
            for x in sorted(set(achou) - set(p["fk"])):
                div.append((t, nome, "fk", "não declarada", x, "aviso"))
            classe = r["tags"].get("dado_pessoal")
            if p["dado_pessoal"] and classe != p["dado_pessoal"]:
                div.append((t, nome, "dado_pessoal", p["dado_pessoal"], str(classe), "quebra"))
            elif classe and not p["dado_pessoal"]:
                div.append((t, nome, "dado_pessoal", "sem tag", classe, "aviso"))
        for nome in sorted(set(reais) - set(cols)):
            div.append((t, nome, "coluna", "não declarada", "nova", "aviso"))
    for t in sorted(set(achadas) - set(prom["tabelas"])):
        div.append((t, None, "tabela", "não declarada", "nova", "aviso"))
    return div


# COMMAND ----------

agora = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None, microsecond=0)
meta = ler_metadados(lambda sql: [r.asDict() for r in spark.sql(sql).collect()])
div = comparar(PROMESSA, meta)
quebras = [d for d in div if d[5] == "quebra"]
linhas = [(agora, PROMESSA["versao"]) + d for d in div]
linhas.append((agora, PROMESSA["versao"], "*", None, "resumo", str(len(PROMESSA["tabelas"])) + " tabelas prometidas",
               str(len(quebras)) + " quebras e " + str(len(div) - len(quebras)) + " avisos",
               "quebra" if quebras else ("aviso" if div else "ok")))

spark.sql("""CREATE TABLE IF NOT EXISTS pos_venda.conformidade.contrato_conferencia (
  verificado_em TIMESTAMP COMMENT 'Momento da conferência (UTC).',
  versao_contrato STRING COMMENT 'Versão do contrato conferida (version do YAML).',
  tabela STRING COMMENT 'Tabela da gold (* na linha de resumo).',
  coluna STRING COMMENT 'Coluna, quando a divergência é de coluna.',
  item STRING COMMENT 'O que divergiu: tabela, coluna, tipo, nulo, pk, fk, dado_pessoal, data_owner ou resumo.',
  prometido STRING COMMENT 'O que o contrato promete.',
  encontrado STRING COMMENT 'O que o Unity Catalog tem hoje.',
  classe STRING COMMENT 'quebra (a tarefa falha), aviso (gere o contrato de novo) ou ok (resumo sem divergência).'
) COMMENT 'Conferência diária do contrato ODCS da gold contra o Unity Catalog. Gravada pela tarefa contrato do job pos_venda_conformidade_sonda.'""")
esquema = ("verificado_em TIMESTAMP, versao_contrato STRING, tabela STRING, coluna STRING, item STRING, prometido STRING, "
           "encontrado STRING, classe STRING")
spark.createDataFrame(linhas, esquema).write.mode("append").saveAsTable("pos_venda.conformidade.contrato_conferencia")

print(linhas[-1][5], "|", linhas[-1][6])
for d in div[:50]:
    print(d)
if quebras:
    raise RuntimeError(str(len(quebras)) + " quebra(s) do contrato da gold: " + str(quebras[:10]))

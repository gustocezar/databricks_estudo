# Base regras · modelo de entidade e relacionamento

> Gerado por `governanca/modelo_dados.py` a partir do Unity Catalog. Não edite: rode `python3 governanca/modelo_dados.py --dominio piloto_credito gerar`.
> Schemas: `catalogo_piloto.regras` · papel: **principal**.

Catálogo das 15 regras do piloto com versão e vigência pela data do dado, triagem e as visões de falhas, mudanças e retroalimentação (P41).

## Diagrama

Chave: `PK` (declarada no Unity Catalog ou lógica, ver a tabela abaixo) e `FK` (coluna que aponta para outra entidade).
Relacionamentos com outras bases aparecem com o nome completo da entidade (`schema__tabela`).

```mermaid
erDiagram
  regras__catalogo_regras {
    string regra_id PK
    int versao PK
    string base
    string titulo
    string tipo
    string area
    string mais_15_colunas "veja a Wiki"
  }
  regras__triagem_regras {
    string triagem_id PK
    string regra_id FK
    int versao FK
    date periodo_de
    date periodo_ate
    string classificacao
    string mais_4_colunas "veja a Wiki"
  }
  regras__v_falhas_regras {
    string base PK
    date dia PK
    string fonte PK
    string regra_id PK
    int versao PK
    string titulo
    string mais_8_colunas "veja a Wiki"
  }
  regras__v_mudancas_regras {
    string regra_id PK
    int versao PK
    date mudou_em
    string titulo
    string motivo
    string origem
    string mais_2_colunas "veja a Wiki"
  }
  regras__v_retroalimentacao {
    string regra_id PK
    string titulo
    string tipo
    string dimensao
    string dono
    long versoes
    string mais_11_colunas "veja a Wiki"
  }
  regras__v_score_dimensao {
    string base PK
    date dia PK
    string fonte PK
    string dimensao PK
    boolean esperada
    double score
    string mais_3_colunas "veja a Wiki"
  }
  regras__v_score_qualidade {
    string base PK
    date dia PK
    string fonte PK
    double score
    long regras_avaliadas
    double cobertura
    string mais_4_colunas "veja a Wiki"
  }
  regras__v_triagem_pendente {
    date semana PK
    string fonte PK
    string regra_id PK
    int versao PK
    string titulo
    string tipo
    string mais_6_colunas "veja a Wiki"
  }
  dq__dq_metricas_regras }o--|| regras__catalogo_regras : "regra"
  dq__dqx_falhas_dia }o--|| regras__catalogo_regras : "regra"
  regras__triagem_regras }o--|| regras__catalogo_regras : "regra_id+versao"
  ontologia__regra_qualidade ||--|| regras__catalogo_regras : "regra_id+versao"
```

## Entidades

| Entidade | Tipo | Chave | Colunas | Descrição |
|---|---|---|---|---|
| `regras.catalogo_regras` | managed | `regra_id`, `versao` (PK no Unity Catalog) | 21 | Catálogo das regras de qualidade do piloto C08 (4 bases, uma regra julga uma base), com versão e vigência pela data do dado (P41). Gerado por dominios/piloto_cr |
| `regras.triagem_regras` | managed | `triagem_id` (lógica) | 10 | Triagem das falhas de regra: cada semana com falha recebe uma classificação e uma ação. Fecha o ciclo de retroalimentação (P41): regra errada vira versão nova;  |
| `regras.v_falhas_regras` | view | `dia`, `fonte`, `base`, `regra_id`, `versao` (lógica) | 14 | Piloto C08: falhas por base, dia do dado, fonte, regra e versão vigente (P41). Na barreira e no DQX, a linha conta em todas as regras que reprovou; na unicidade |
| `regras.v_mudancas_regras` | view | `regra_id`, `versao` (lógica) | 8 | Mudanças de regra no tempo (P41): uma linha por versão com início de vigência. Os painéis marcam essas datas para explicar saltos na taxa de reprovação. |
| `regras.v_retroalimentacao` | view | `regra_id` (lógica) | 17 | Indicadores da retroalimentação por regra (P41): quanto falha, quanto falta triar, o que a triagem concluiu e a taxa de falso positivo. Uma regra com falso posi |
| `regras.v_score_dimensao` | view | `base`, `dia`, `fonte`, `dimensao` (lógica) | 9 | Data Quality Score por dia, fonte e dimensão (P51). Dimensão esperada sem regra aparece como desconhecido, não como saudável. Gerado por dominios/piloto_credito |
| `regras.v_score_qualidade` | view | `base`, `dia`, `fonte` (lógica) | 10 | Data Quality Score por dia e fonte (P51): nota ponderada pela severidade, cobertura das dimensões esperadas e veto da regra crítica. Status certificavel só com  |
| `regras.v_triagem_pendente` | view | `semana`, `fonte`, `regra_id`, `versao` (lógica) | 12 | O que falta triar (P41): semanas em que a regra passou do limite aceito e nenhuma triagem cobre o período. Cada linha pede uma classificação em triagem_regras. |

## Relacionamentos

| De | Para | Colunas | Cardinalidade | Tipo | O que significa |
|---|---|---|---|---|---|
| `dq.dq_metricas_regras` | `regras.catalogo_regras` | regra → regra_id | N:1 | lógico | métrica de uma regra do catálogo |
| `dq.dqx_falhas_dia` | `regras.catalogo_regras` | regra → regra_id | N:1 | lógico | reprovações de uma regra do catálogo |
| `regras.triagem_regras` | `regras.catalogo_regras` | regra_id, versao → regra_id, versao | N:1 | lógico | triagem de uma versão de regra |
| `ontologia.regra_qualidade` | `regras.catalogo_regras` | regra_id, versao → regra_id, versao | 1:1 | lógico | a entidade é o catálogo de regras |

## Linhagem (Unity Catalog, últimos 90 dias)

| Entidade | Vem de | Alimenta |
|---|---|---|
| `regras.catalogo_regras` | gerada no código: dominios/piloto_credito/gerar_medalhao.py (regras de specs/piloto_credito/regras/*.yml) | `ontologia.qualidade_regra_dia`, `ontologia.regra_qualidade`, `regras.v_falhas_regras`, `regras.v_mudancas_regras`, `regras.v_retroalimentacao` |
| `regras.triagem_regras` | `regras.v_falhas_regras` | `regras.v_retroalimentacao`, `regras.v_triagem_pendente` |
| `regras.v_falhas_regras` | `dq.dqx_falhas_dia`, `dq.quarentena`, `origem.origem_a`, `origem.origem_b`, `origem.origem_c`, `origem.origem_d`, `regras.catalogo_regras` | `regras.triagem_regras`, `regras.v_retroalimentacao`, `regras.v_triagem_pendente` |
| `regras.v_mudancas_regras` | `regras.catalogo_regras` | — |
| `regras.v_retroalimentacao` | `regras.catalogo_regras`, `regras.triagem_regras`, `regras.v_falhas_regras`, `regras.v_triagem_pendente` | — |
| `regras.v_score_dimensao` | — | — |
| `regras.v_score_qualidade` | — | — |
| `regras.v_triagem_pendente` | `regras.triagem_regras`, `regras.v_falhas_regras` | `regras.v_retroalimentacao` |

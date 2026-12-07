# POC de profiling e anomalia · 07/12/2026 (item 7 do direcionamento, T4A.1)

Feita no loop do dia, com o sim do dono para a cota. Uma execução avulsa, sem agenda (`jobs submit`, run
253204401942045, serverless), do notebook [perfil_amostra.py](perfil_amostra.py). Nada foi gravado em tabela; as
candidatas estão em [candidatas.json](candidatas.json), sem as colunas de dado pessoal (14 saíram da amostra antes do
perfil).

## DQProfiler e DQGenerator (databricks-labs-dqx 0.17.2): funciona

| Medida | Valor |
|---|---|
| Tabela | `pos_venda.bronze.pagamentos_pendentes_eventos` (amostra de 2%, semente 7) |
| Linhas da amostra | 34.308 |
| Colunas perfiladas | 83 (de 97; 14 de dado pessoal fora) |
| Perfis | 137 |
| Regras candidatas | 137, em 81 colunas, **todas `error`** |
| Tipos | `is_not_null_and_not_empty` 37, `is_in_list` 32, `is_not_null` 31, `is_in_range` 27, `is_not_empty` 10 |
| Tempo do perfil | 102 s, mais a instalação da biblioteca |

## O que as candidatas dizem (triagem, L41 e L71)

- **Servem de ponto de partida para completude e domínio.** Algumas colunas já têm regra no catálogo
  (`pendencia_id`, `valor_parcela`, `dias_atraso`, `periodicidade_pagamento`); outras não têm nenhuma e entram como
  pergunta para o questionário do negócio: os domínios de `canal_ultimo_contato`, `canal_venda` e `status_apolice`.
- **Não servem como regra sem revisão.** O gerador transforma o que viu na amostra em regra de erro:
  - 5 colunas viraram lista de **um só valor** (`sistema_origem`, `faixa_atraso`, `status_cobranca`, `ramo`,
    `tipo_evento`): barrariam toda faixa de atraso e todo status que a amostra não pegou;
  - as faixas de data (`data_extracao`, `data_vencimento`) são o mínimo e o máximo da amostra: barrariam o dado de
    amanhã;
  - as faixas de valor (`valor_parcela` até 671,07) e de `dias_atraso` (2 a 10) também vêm da amostra, não do negócio.
- **Todas saem como `error`.** No catálogo, o que barra são 11 regras da barreira; o resto é aviso. A criticidade é
  decisão do negócio (P41), não do perfil.

Conclusão: o profiler acelera a T4A.1 numa base nova (inventário de colunas, nulos e domínios em 2 minutos), mas cada
candidata passa pela triagem e pelo questionário antes de entrar no catálogo, como versão `proposta`. Nenhuma entrou
hoje.

## Data Quality Monitoring (anomalia gerenciada): ligado na gold em 07/12, com o sim do dono

- **Criado no Free Edition:** `data-quality create-monitor` com `object_type` `schema`, o `schema_id` de
  `pos_venda.gold` e `anomaly_detection_config` vazio, tudo no `--json` (com `--json`, o CLI não aceita argumento
  posicional). Não aparece como job do workspace.
- **Primeira varredura:** começou sozinha (gatilho `MANUAL`, execução 71652682838733) e terminou com `SUCCESS` em cerca
  de 9 minutos. `data-quality list-monitor` continua sem resposta; `get-monitor`, `list-refresh` e `get-refresh`
  respondem.
- **Resultado legível por código:** a varredura criou `system.data_quality_monitoring.table_results`. Antes dela, o
  schema não aparecia em `system-schemas list` nem tinha tabela (L140). Uma linha por tabela, com `status`,
  `freshness`, `completeness`, `downstream_impact` e `root_cause_analysis`.
- **O que disse em 07/12:** as 20 tabelas da gold em `Training`; o frescor está `Healthy` em todas e já prevê o próximo
  commit de cada uma (por exemplo, a fato da carteira em 09/12). A completude está `Unknown` (`RECENTLY_CREATED`): ela
  precisa de histórico de contagem de linhas.
- **Falta ver:** se a varredura se repete sozinha e com que frequência, o custo diário (o FinOps só mostra no dia
  seguinte) e o primeiro alerta real depois do treino.
- **Para desligar:** `databricks data-quality delete-monitor schema <schema_id>`; não apaga dado do pos_venda.

# Decisões e plano de ação · piloto_sinistros

> Segunda base da prova da P50 (framework por módulos). Uma linha por decisão, com a origem e quem aprovou. Contrato:
> [SPEC](../aplicar-base-bruta/SPEC.md), § 15 para os módulos.

## Decisões

| Id | Data | Gate | Decisão | Alternativa descartada | Origem | Aprovado por |
|---|---|---|---|---|---|---|
| D-000 | 06/12/2026 | G0 | base fictícia nova de sinistros de seguro de vida, 2 tabelas (origem_e avisos, origem_f indenizações), gerada por `base_ficticia_sinistros.py`; desenho de fatos e dimensões não se aplica (medalhão fora do plano) | o bronze do pos_venda; uma base real | SPEC § 10, R9 | dono do projeto |
| D-001 | 06/12/2026 | G1 | `catalogo_piloto`, schemas próprios `sinistros_regras` e `sinistros_dq`; código em `dominios/piloto_sinistros/` | dividir os schemas `regras` e `dq` com o piloto C08 | P01, R1 | dono do projeto |
| D-002 | 06/12/2026 | G2 | trilha A (DQX como código) | trilha B (app) | P38, SPEC § 8 | dono do projeto |
| D-005 | 13/12/2026 | G3 | motor da análise da T1.2: script e LLM do agente (`descobrir_base.py` e o agente; não há Claude no Model Serving), como no piloto C08; registra o motor usado em 06/12, que faltava (achado da fábrica, P54) | só o script; híbrido com a Genie | SPEC § 13, R11 | dono, no chat (13/12) |
| D-006 | 06/12/2026 | G10 | perfil `piloto-sinistros`: project piloto_sinistros, team squad-sinistros-piloto, cost_center cc-piloto-sinistros (provisório), sem política de uso | — | P44 | dono do projeto |
| D-007 | 06/12/2026 | G0 | nada existe a partir das bases (`LINHAGEM.md`): C, seguir do zero | — | SPEC § 14, P45 | — |
| D-008 | 06/12/2026 | G11 | módulos: só regras e qualidade (com núcleo e antes × depois); `PLANO.md` | o spec inteiro; governança e modelo de dados | SPEC § 15, P50 | dono do projeto |
| D-009 | 06/12/2026 | G3 | repetição de sinistro_id e indenizacao_id é duplicata; CPF nulo é aviso; valores em reais | — | `DESCOBERTA.md` | dono do projeto |
| D-010 | 06/12/2026 | G4 | as 12 regras como propostas (5 de erro, 7 de aviso); fora: pago acima do reclamado e pagamento antes do aviso, que comparam duas tabelas por linha | — | `regras/*.yml` | dono do projeto |

## Plano de ação (T4.9)

| Regra ou achado | Reprovadas | Quem age | Ação | Pronto quando |
|---|---|---|---|---|
| `aviso_antes_da_ocorrencia` (origem_e) | 172 de 40076 | regulação de sinistros | defeito plantado pela base fictícia; com dado real, corrigir na origem | a regra continua medindo; triagem `esperado` registrada |
| `aviso_duplicado` (origem_e) | 152 de 40076 | regulação de sinistros | defeito plantado pela base fictícia; com dado real, corrigir na origem | a regra continua medindo; triagem `esperado` registrada |
| `aviso_no_futuro` (origem_e) | 25 de 40076 | regulação de sinistros | defeito plantado pela base fictícia; com dado real, corrigir na origem | a regra continua medindo; triagem `esperado` registrada |
| `causa_fora_do_dominio` (origem_e) | 79 de 40076 | regulação de sinistros | defeito plantado pela base fictícia; com dado real, corrigir na origem | a regra continua medindo; triagem `esperado` registrada |
| `cpf_segurado_nulo` (origem_e) | 109 de 40076 | regulação de sinistros | defeito plantado pela base fictícia; com dado real, corrigir na origem | a regra continua medindo; triagem `esperado` registrada |
| `ocorrencia_no_futuro` (origem_e) | 25 de 40076 | regulação de sinistros | defeito plantado pela base fictícia; com dado real, corrigir na origem | a regra continua medindo; triagem `esperado` registrada |
| `valor_reclamado_nao_positivo` (origem_e) | 39 de 40076 | regulação de sinistros | defeito plantado pela base fictícia; com dado real, corrigir na origem | a regra continua medindo; triagem `esperado` registrada |
| `indenizacao_duplicada` (origem_f) | 60 de 25005 | pagamento de indenizações | defeito plantado pela base fictícia; com dado real, corrigir na origem | a regra continua medindo; triagem `esperado` registrada |
| `indenizacao_sem_sinistro` (origem_f) | 68 de 25005 | pagamento de indenizações | defeito plantado pela base fictícia; com dado real, corrigir na origem | a regra continua medindo; triagem `esperado` registrada |
| `pagamento_no_futuro` (origem_f) | 9 de 25005 | pagamento de indenizações | defeito plantado pela base fictícia; com dado real, corrigir na origem | a regra continua medindo; triagem `esperado` registrada |

## Bloqueios e lições novas

| Data | O que aconteceu | Regra que fica | Tarefa |
|---|---|---|---|
| 06/12/2026 | a 1ª versão do gerador pôs datas legítimas de aviso e pagamento depois de hoje, e a descoberta as apontou como incoerência | o gerador de base fictícia termina as datas legítimas antes do dia da execução; só o defeito plantado vai para o futuro | T1.2 |
| 06/12/2026 | com o núcleo só em arquivos, o assessment dava o núcleo como feito, e o plano tirava as tarefas dele do TAREFAS.md | núcleo sem `[x]` fica `em_andamento`, e as tarefas dos módulos obrigatórios ficam sempre no plano | P50 |

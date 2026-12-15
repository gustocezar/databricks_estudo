# Reavaliação do framework · 14/12/2026

**O framework está pronto para um piloto assistido em uma base real.** O fluxo ganhou um ponto de entrada para retomar a execução, critérios de comprovação mais fortes e casos operacionais que sustentam o valor técnico. Antes de usar o estado `PRONTO` para aceite automático ou escalar para vários projetos, é preciso corrigir dois casos reproduzidos nesta rodada e obter o aceite de um primeiro piloto real. A revisão avaliou a `main` em `7261447`, 43 commits depois da publicação de 10/12, incluindo a v1.7.0 e as mudanças posteriores. [Base avaliada](https://github.com/gustocezar/databricks_estudo/commit/726144744a6c1601268cdd12cb0082fbaba2d80f) · [Versões](../../docs/VERSOES.md) · [Rodada anterior](../rodada_2026-12-10/README.md)

> **Triagem do projeto (14/12, depois da publicação):** os dois achados de prioridade alta procedem; a contraprova
> se reproduziu no `main` e os dois foram corrigidos no mesmo dia, com testes. Veja o CHANGELOG de 14/12
> ("Reavaliação de 14/12: fábrica e E9") e a [triagem](TRIAGEM.md). O parecer abaixo é o do revisor, sem edição.

## Como aplicar e onde o fluxo é coerente

| Etapa | Ação no primeiro projeto | Evidência para seguir |
|---|---|---|
| **G0 · base e responsabilidade** | O dono identifica a base, dá sentido ao problema e escolhe quem valida o resultado. Registre seu apelido, cenário de acesso, grão, chaves e linhagem. O registro do C08 confirma que o destino da base real foi criado. A última evidência disponível do volume é de que estava vazio. | G0 aprovado, arquivo disponível e descoberta reproduzível. |
| **G11 · escopo** | Se a dor é qualidade, escolha `regras,qualidade` e DQX como código quando o acesso for N0. Avalie o que já existe. Acrescente medalhão, semântica e consumo quando histórico, reconciliação ou uma decisão do negócio cobrirem o custo de adoção. | Plano por módulos, regras com dono e vigência e gabarito por base. |
| **Execução e retomada** | Use `fabrica.py status --pasta specs/<apelido>` para encontrar o próximo passo. Consulte o spec e os registros de aprovação, execute pelo ambiente autorizado e comece com a agenda pausada. Compare uma execução, a repetição da janela e uma recuperação. | Resultado por regra, versão e base. Reconciliação quando houver transformação e evidência de recuperação. |
| **E9 · aceite** | Compare o antes com o depois no mesmo recorte e mostre ao dono uma decisão apoiada pela entrega. Cadastre as fontes do domínio para o E9 e, se entrarem no escopo, para KPIs e maturidade. | Evidência da execução, validação dos critérios do plano e benefício medido. |

A fábrica P54 dá continuidade ao trabalho usando o checklist e as decisões registradas. No clone avaliado, crédito e sinistros saíram como `PRONTO` com itens de lado explícitos. O ensaio de novembro saiu como `ARQUIVADA`. O spec e a skill orientam o percurso, mas ainda falta uma base nova conduzida de ponta a ponta pelo `NEXT=` e uma execução do spec em dado real documentada no repositório. [Spec](../../specs/aplicar-base-bruta/SPEC.md) · [Guia de aplicação](../../docs/06_GUIA_BASE_BRUTA.md) · [P54 e pendências](../../docs/09_TESTADO_E_PENDENTE.md) · [Registro C08](../../docs/CHANGELOG.md)

## Resiliência e aderência ao que promete

Os problemas de 10/12 avançaram. O E9 barrou catálogo vazio e regras sem resultado de execução. O teste de deriva cobre a comparação com o `HEAD`, mesmo quando a cópia local foi editada. A regressão ganhou identificação da asserção dentro da função composta. Na revisão passaram **49 verificações locais**, **15 arquivos de regressão** e **124 desfechos de cenário esperados**, incluindo os arquivos históricos obsoletos previstos no manifesto. Os E9 dos pilotos passaram. [Verificação reproduzível](VERIFICACAO.md) · [Correções e evidências](../../docs/VERSOES.md)

| Prioridade | Achado local | Critério para confiar no aceite |
|---|---|---|
| **Alta · a fábrica pode declarar o G0 fechado** | Sem checklist, a CLI retornou `INICIAR`. Com um checklist contendo apenas o título, retornou `PRONTO` com 0 tarefas. Com uma tarefa G0 aberta e `Resultado: aguardando escolha do dono`, retornou `PRONTO` e colocou o gate de lado. A presença de qualquer texto no campo de tarefa aberta funciona como dispensa. [Código da fábrica](../../governanca/fabrica.py) | Checklist sem tarefas válidas não fecha. Gate obrigatório continua em espera até decisão registrada. Dispensa de tarefa depende de um estado explícito e, quando exigido, da aprovação correspondente. |
| **Alta · E9 aceita evidência incompatível com a regra prevista** | Um catálogo da `origem_e` com a regra na versão 2 foi considerado medido ao receber a mesma identificação num resultado da `origem_f`, versão 1 e **zero linhas avaliadas**. O comando retornou 0 e declarou a única dimensão do plano medida. A cobertura compara só o identificador da regra. [Código do E9](../../governanca/antes_depois.py) | Cruzar a base, o identificador e a versão vigente na janela avaliada. Condição sem registros deve aparecer como sem cobertura ou como exceção explícita. Só a medição correspondente libera a dimensão. |

A resiliência financeira tem prova operacional no caso de referência. A release registra a regravação da foto mensal seguida de nova execução sem mudar a assinatura, o horário de congelamento ou a versão do fechamento. A reabertura intencional foi ensaiada. Continua pendente a prova com estorno de mês fechado em dado real. Os testes locais desta rodada usaram arquivos ou dados sintéticos e o CI da publicação informa o alcance da validação de plataforma. [Aceite e limitações da v1.7.0](../../docs/VERSOES.md)

## Valor demonstrado e decisão de adoção

| Prova | Valor para o projeto consumidor |
|---|---|
| **Sinistros:** 8 de 10 defeitos plantados medidos com DQX, sem medalhão. Os dois restantes exigiam cruzamento entre tabelas. | O projeto pode detectar falhas e começar a triagem sem reformar sua arquitetura. [Piloto de sinistros](../../specs/piloto_sinistros/README.md) |
| **Crédito:** 881.516 linhas de quatro bases reconciliadas e 9 dimensões registradas no E9. | O time consegue explicar o destino dos registros e verificar o que a entrega acrescentou. [Conferência do crédito](../../specs/piloto_credito/CONFERENCIA_E3.md) · [E9](../../specs/piloto_credito/ANTES_DEPOIS.md) |
| **Gold de pós-venda:** execução registrada de 143 checagens de contrato em 20 tabelas, com zero linhas reprovadas. O projeto registrou também a tarefa do contrato rodando pela agenda, com as contagens dessa execução ainda pendentes. | O contrato tem checagens próprias e um lugar na rotina operacional. A passagem do job e a medição das regras são evidências distintas. [Contrato e sonda](../../docs/CHANGELOG.md) |

**Comece com uma base real, uma trilha de DQX e um problema que já gera retrabalho.** Meça linhas distintas afetadas por mil, tempo até a triagem, esforço de conferência manual e custo de execução. Compare janelas equivalentes e registre qual decisão o dono conseguiu tomar com a entrega. Os pilotos comprovam detecção, rastreabilidade e controle sobre dados sintéticos. Ganho financeiro e adoção por usuários continuam sem medição. [Quadro de funcionalidades e demonstrações](../../docs/11_FUNCIONALIDADES.md) · [Evidências pendentes](../../docs/09_TESTADO_E_PENDENTE.md)

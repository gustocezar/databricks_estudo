# Reavaliação do framework · 20/12/2026

**A v1.12.0 e os avanços posteriores sustentam um primeiro piloto assistido no trabalho.** Há uma sequência executável da descoberta ao plano, testes de integração entre módulos e um roteiro de prova no ambiente da empresa. Para escalar, o primeiro piloto precisa produzir evidência com dado real e dois controles de aceite precisam validar melhor a prova que recebem. A base avaliada foi `58e496e`, 77 commits depois da publicação da revisão de 14/12. [Base avaliada](https://github.com/gustocezar/databricks_estudo/commit/58e496e3309093bd8167ea8b500245e95a7e85d4) · [Versões](../../docs/VERSOES.md) · [Revisão anterior](../rodada_2026-12-14/README.md)

## Fluxo e coerência

| Momento | Como aplicar | Evidência para avançar |
|---|---|---|
| Escolha da base | No G0, o dono informa a base, o problema e o responsável pela decisão. Valide o perfil de acesso, a descoberta e a linhagem. | Autorização e perfil da base por apelido. |
| Diagnóstico e plano | Use a fábrica P54 para a próxima tarefa e o assessment P50 para escolher módulos. Para uma dor de qualidade, comece com regras e qualidade. No cenário N0, use DQX como código. | Plano G11, regras aprovadas e resultados esperados por base. |
| Execução e recuperação | Execute um lote autorizado. Repita a mesma janela e ensaie a recuperação. Confira o estado do job, a cobertura das regras e a reconciliação quando houver transformação. | Evidência vinculada à execução, com a versão da regra e as contagens conciliadas. |
| Aceite E9 | Compare janelas equivalentes. Registre o que mudou e peça ao dono que confirme uma decisão que a entrega passou a sustentar. | Prova atual de cada tarefa obrigatória, métricas comparáveis e aceite documentado. |

A integração reproduziu 15 de 15 verificações, da descoberta e seleção dos módulos até o bloqueio do E9 quando falta medição. Ela usa uma base fictícia e simula as aprovações. O roteiro do trabalho já cobre uma base real até o plano, o Copilot no VS Code e a conferência com Power BI. Sua execução em Windows, com outro workspace e com o dado real, continua pendente nos registros do projeto. As variáveis de perfil e warehouse já alcançam os scripts de análise indicados no roteiro. Os publicadores ainda têm dependências do perfil do projeto. [P54 e spec](../../specs/aplicar-base-bruta/SPEC.md) · [Ensaio de integração](../../governanca/integracao.py) · [Roteiro no trabalho](../../specs/harness/ROTEIRO_TRABALHO.md) · [Quadro de pendências](../../docs/09_TESTADO_E_PENDENTE.md)

## Resiliência e aceite

Confirmei as duas correções de 14/12 em arquivos temporários. Um checklist vazio fica bloqueado e um G0 com anotação de espera continua com o dono. O E9 rejeita a combinação de base incorreta, versão diferente e zero linhas avaliadas. Passaram também 46 casos da fábrica, 28 do E9, 15 arquivos de regressão com 124 desfechos esperados e 320 testes de migração do Power BI. Os desfechos do manifesto incluem ensaios históricos obsoletos. [Verificações e contraprovas](VERIFICACAO.md)

| Prioridade | Achado local | Critério de correção |
|---|---|---|
| Alta · a fábrica conserva uma prova de outro comando | Executei a verificação original e obtive `PASS`. Alterei só o comando do checklist. O status manteve `PASS` e `PRONTO`. Ao rodar a nova verificação, ela retornou `FAIL` e o status passou a `BLOQUEADO`. O leitor associa a prova ao ID da tarefa. [Fábrica](../../governanca/fabrica.py) | Comparar o comando e o contexto verificados com os que a tarefa exige agora. Mudanças relevantes devem pedir prova nova antes do aceite. |
| Alta · o E9 aceita contagem impossível | Com a base, a regra e a versão esperadas, o E9 aceitou **2 reprovações em 1 linha avaliada**. O controle com 1 reprovação em 1 avaliada também passou, como esperado. [E9](../../governanca/antes_depois.py) | Validar as contagens antes de declarar qualidade medida. Cada resultado deve respeitar `0 ≤ reprovadas ≤ avaliadas`. |

Os testes por mutação aumentam a capacidade de detectar regressões nos portões. Eles medem a reação da suíte a alterações conhecidas. A prova de operação continua sendo a execução no ambiente e no dado previstos pelo projeto. [Mutantes dos portões](../../governanca/mutantes.py) · [Registro de 19/12 sobre o harness](../../docs/CHANGELOG.md)

## Valor demonstrado

- **Qualidade e rastreabilidade.** Sinistros mediu 8 de 10 defeitos plantados usando só DQX. Crédito reconciliou 881.516 linhas de quatro bases. São resultados em dados sintéticos que demonstram detecção e explicação do destino dos registros. [Sinistros](../../specs/piloto_sinistros/README.md) · [Crédito](../../specs/piloto_credito/CONFERENCIA_E3.md)
- **Consumo e migração.** Os 320 casos locais do Power BI passaram com modelos de teste, incluindo relações muitos para muitos, filtros e formas de gráfico. O projeto ainda registra como pendente a comparação com números de um relatório real da empresa. O roteiro separa o que foi convertido, as diferenças explicadas e o aceite do consumidor. [Migração](../../powerbi_migracao/README.md) · [Teste no trabalho](../../powerbi_migracao/TESTE_NO_TRABALHO.md)

**Decisão de adoção.** Comece pelo roteiro do trabalho até o plano, com o dono. Para medir valor no piloto, use duas janelas comparáveis e registre defeitos por mil linhas, tempo até a triagem, esforço manual, custo e uma decisão sustentada pela entrega. Para migração, acrescente a paridade dos indicadores com o Power BI real. O aceite e a medição do ganho ainda dependem dessa execução. [Roteiro](../../specs/harness/ROTEIRO_TRABALHO.md)

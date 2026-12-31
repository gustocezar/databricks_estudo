# Levar os relatórios até a entrega com o Copilot

> Para o Copilot CLI, o Copilot no VS Code ou outro agente, com um ou vários relatórios. O agente repete um ciclo curto: pergunta ao projeto o que
> falta, faz uma etapa e pergunta de novo. O detalhe de cada etapa está na skill `/migrar-powerbi`; este guia diz a ordem, quem decide e quando parar.

## Antes de chamar o agente

Rode no terminal, na pasta do projeto. No Windows, use `python`; os comandos deste guia que dizem `python3` mudam do mesmo jeito.

```powershell
git pull
.\.venv\Scripts\Activate.ps1
$env:PYTHONUTF8 = "1"
python powerbi_migracao/migrar.py testar
python powerbi_migracao/migrar.py proximo
```

O `testar` precisa terminar sem `FALHA`. O `proximo` mostra cada relatório já lido, com as 10 etapas, de quem é a vez e o próximo comando.

## O que colar no agente

```text
Leia o AGENTS.md, o powerbi_migracao/FLUXO_COPILOT.md e a skill /migrar-powerbi. Leve todos os relatórios já lidos até a entrega.

Repita, um relatório por vez:
1. Rode `migrar.py proximo` e me mostre a saída. Ela manda, e não a sua memória.
2. Se VEZ=agente, faça só a etapa marcada com [>], pelo comando do NEXT.
3. Se VEZ=a pessoa, ou se o comando usa o warehouse, pare e me peça o sim ou o dado, dizendo quantas consultas são.
4. Rode `proximo` de novo. Se a etapa não avançou em duas tentativas, pare e siga "Quando algo dá errado".

Nunca escreva um número, nem preencha a coluna power_bi. Nunca aprove, aceite diferença, publique, faça commit ou push por mim.
Não edite html/, react/, aibi/ nem plano.json: são gerados. Não diga que terminou enquanto o `proximo` sair com código 1.
```

Se o shell do agente estiver bloqueado, você roda e cola a saída: veja a parte 2 do [roteiro](../specs/harness/ROTEIRO_TRABALHO.md).

## As 10 etapas

| Etapa | De quem é a vez | Warehouse? | Está certa quando |
|---|---|---|---|
| 1. Leitura com a versão atual | agente | não | o relatório foi relido depois do último `git pull` que mudou o programa |
| 2. Modelo semântico | pessoa | não | não existe `O_QUE_PEDIR.md` |
| 3. Unity Catalog | agente | não | `LINHAGEM.md` mostra as tabelas achadas e o que falta |
| 4. Pendências | agente | não | `PENDENCIAS.md` vazio, com o motivo de cada resposta em `decisoes.yml` |
| 5. Números do Databricks | a pessoa dá o sim | **sim** | a consulta terminou; confira também as que ficaram "fora" |
| 6. Recortes | a pessoa dá o sim | **sim** | `recortes.json` existe |
| 7. Números do Power BI | pessoa | não | nenhuma linha em branco no `CONFERENCIA.csv`; pelo link, não é preciso |
| 8. Layout | agente | não | `LAYOUT.md` é da leitura atual; "olhar" se resolve ou se explica |
| 9. Homologação | agente corrige, pessoa decide | não; o `refazer` **usa** | parecer HOMOLOGADO, ou COM RESSALVAS que a pessoa leu |
| 10. Aceite | pessoa | não | aprovado na tela guiada, para o relatório que está na pasta |

Publicar vem depois, e cada publicação pede um sim próprio.

**Relatório lido antes de uma versão nova volta para a etapa 1.** É de propósito: ele não tem as correções. As respostas de `decisoes.yml` e
`escopo.yml` ficam; os números precisam ser consultados de novo, e isso usa o warehouse.

## O que olhar no relatório novo

O `proximo` confere as etapas, não o olho. Com o Power BI aberto ao lado, nos mesmos filtros, a pessoa confere uma vez por relatório:

- um filtro, dois filtros juntos e o período;
- uma matriz: abrir um grupo e comparar o subtotal;
- a dica ao passar o mouse num gráfico com campos extras;
- cada botão: o que aparece, o que some e o filtro que ele aplica;
- a `FIDELIDADE.md`: o que ficou trocado ou de fora, e por quê.

O que não existe na versão nova não é erro do agente: segurança por linha, detalhamento, destaque cruzado e visual personalizado não são migrados.

## Quando algo dá errado

1. Procure a mensagem: `python3 governanca/licoes.py buscar "<mensagem>"`.
2. É do relatório (fórmula, filtro, fonte)? Responda em `decisoes.yml`, com `motivo`, e releia.
3. É do projeto (o programa quebra ou desenha errado)? **Não conserte o gerado, nem o programa, para passar.** Anote num arquivo em `specs/.local/`:
   a etapa, o comando, a mensagem, o que era esperado e um exemplo inventado que repete o erro. Sem nome de tabela, de medida ou de relatório.
4. Passe ao próximo relatório, e entregue essas anotações à pessoa no fim. A correção entra no projeto com teste, e todos recebem no `git pull`.

## O que o agente entrega no fim

A saída do `proximo`, o `OBSERVABILIDADE.md` (`migrar.py observar`), o que foi aprovado e por quem, o que ficou de fora e as anotações de erro.

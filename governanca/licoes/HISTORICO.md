# Histórico dos erros que voltaram

> Gerado por `governanca/licoes.py gerar` a partir de `casos.yml`. Não edite à mão.

São 11 casos, que reúnem 26 das 176 lições e 22 repetições. 10 têm teste ou portão; 1 ainda depende de alguém lembrar.

Antes de tentar um conserto, procure aqui:

```bash
python3 governanca/licoes.py buscar "<mensagem de erro ou sintoma>"
```

| Caso | Voltou | Lições | O que impede de novo |
|---|---:|---|---|
| [O loop noturno não trabalha](#loop-noturno-nao-roda) | 5 | L117, L124 | só leitura; falta rodar o loop na nuvem, num clone próprio (C23, com o dono) |
| [O verificador acusa erro que não existe](#verificador-que-acusa-errado) | 3 | L41, L126, L131, L136 | portão em `governanca/paineis.py` |
| [A cota diária acaba e ninguém avisa](#cota-esgotada) | 2 | L01, L113, L125 | portão em `governanca/sql_util.py` |
| [O deploy envia arquivo a mais ou a menos](#envio-do-bundle) | 2 | L74, L150, L160 | teste em `paineis_html/painel_html.py` |
| [Apagar e regravar em dois passos deixa um buraco](#gravacao-pela-metade) | 2 | L102 | teste em `carga_diaria/ensaios/fato_atomica.py` |
| [A mesma regra vive em dois lugares, e só um é corrigido](#regra-copiada-se-separa) | 2 | L141, L169 | teste em `governanca/padroes_pii.py` |
| [A verificação aprova o que não conseguiu provar](#verificacao-que-aprova-sem-provar) | 2 | L71, L119, L151 | teste em `governanca/mutantes.py` |
| [O app diz que está bem, mas o banco está desligado](#app-no-ar-sem-banco) | 1 | L19, L130 | portão em `carga_diaria/gerar_carga.py` |
| [Linha sem cadastro some da conta](#produto-orfao) | 1 | L87, L101 | portão em `paineis_financeiros/powerbi/gerar_powerbi.py` |
| [Visão sobre tabela de sistema quebra sozinha](#struct-do-billing) | 1 | L76, L115 | portão em `conformidade/gerar_conformidade.py` |
| [Saldo por corte usa o último dia do corte, não o da carteira](#ultimo-dia-de-cada-corte) | 1 | L27, L153 | portão em `governanca/gerar_ontologia_sql.py` |

<a id="loop-noturno-nao-roda"></a>

## O loop noturno não trabalha

- **Descobrir:** não há relatório da noite, ou o relatório diz que a rodada parou no preflight.
- **Definir:** o Mac dorme com a tampa fechada, ou o clone tem trabalho sem commit à meia-noite e meia. Prova: o pmset -g log de 01 a 03/12 e os relatórios de 17 e 19/12.
- **Desenvolver**, o que já foi tentado e não serve:
  - o "manter acordado" do app: o Mac dormiu do mesmo jeito. Descartada: só segura a suspensão por inatividade, não a da tampa fechada.
  - agendar um despertar com pmset: com a tampa fechada, o Mac volta a dormir em segundos. Descartada: a rodada não cabe nesse intervalo.
  - só escrever a regra de fechar o dia com commit: o loop parou de novo em 17 e em 19/12. Descartada: regra que depende de lembrar não segura.
  - o agente rodar caffeinate quando percebe a lentidão: segurou o sono dali em diante, em 24/12, 25/12 e 01/01, mas só depois de perder de 15 a 30 minutos. Descartada: começa tarde; segurar desde o preflight é decisão do dono (C45).
- **Entregar:** tomada e tampa aberta, e nada sem commit antes das 00:30.
- **Também voltou em:** 17/12/2026: parou no preflight, com mudanças sem commit desde 15/12; 19/12/2026: o mesmo motivo; 30 e 31/12/2026: Mac na bateria, dormindo na hora da rodada; 01/01/2027: na tomada, dormiu duas vezes no meio da rodada, cerca de 30 minutos parados.

<a id="verificador-que-acusa-errado"></a>

## O verificador acusa erro que não existe

- **Descobrir:** muitos erros de uma vez, em algo que funciona na tela.
- **Definir:** regra escrita sem ser medida contra casos reais. Prova: em 03/12, 1.058 erros em 40 painéis que o workspace aceita; em 04/12, 2 erros, os dois do verificador.
- **Desenvolver**, o que já foi tentado e não serve:
  - aplicar os achados direto: parte deles era genérica ou falsa. Descartada: cada achado pede um veredito conferido no dado.
- **Entregar:** triagem achado por achado; o conserto vai no verificador, com um caso de teste, nunca no painel para calar o erro.

<a id="cota-esgotada"></a>

## A cota diária acaba e ninguém avisa

- **Descobrir:** o warehouse recusa consulta, e as agendas não criam execução nem falha.
- **Definir:** o Free Edition corta a computação do dia e não informa a hora em que ela volta. Prova: em 03/12, às 07:43, o SELECT 1 ainda era recusado, e nenhuma agenda tinha criado execução.
- **Desenvolver**, o que já foi tentado e não serve:
  - contar com a volta à meia-noite UTC: em 02 e 03/12 não voltou. Descartada: a documentação não promete hora.
  - limitar o gasto por system.billing.usage: a cota acabou com a tabela mostrando só 30,5 DBU. Descartada: a tabela chega com horas de atraso; ficou só como proteção extra.
- **Entregar:** conferir com SELECT 1 antes de começar e parar com mensagem clara quando a cota acabar.

<a id="envio-do-bundle"></a>

## O deploy envia arquivo a mais ou a menos

- **Descobrir:** o deploy apaga arquivo, não sobe nada ou falha por tempo, e a versão anterior do app continua no ar.
- **Definir:** a lista de envio sai do .gitignore somado ao include e ao exclude do bundle, e nome sem caminho casa em qualquer pasta. Prova: o dry-run de 19/12 mostrou 49 arquivos com node_modules excluído; sem isso tinham subido 1.157.
- **Desenvolver**, o que já foi tentado e não serve:
  - só listar os arquivos em sync.include: funcionou em 15/12 e falhou em 19/12. Descartada: sem o exclude, o include entra em node_modules.
  - repetir o deploy com bundle run, sem mudar nada: o mesmo erro, depois de mais alguns minutos. Descartada: o tempo esgota pelo número de arquivos, não por instabilidade.
- **Entregar:** node_modules/** em sync.exclude e a lista conferida com bundle sync --dry-run antes do deploy.

<a id="gravacao-pela-metade"></a>

## Apagar e regravar em dois passos deixa um buraco

- **Descobrir:** uma falha no meio deixa o dia, a tabela ou a pasta vazia ou misturada.
- **Definir:** apagar e gravar são duas transações, e a queda entre elas fica visível para quem lê. Prova: o ensaio carga_diaria/ensaios/fato_atomica.py.
- **Desenvolver**, o que já foi tentado e não serve:
  - apagar o intervalo e inserir de novo, contando com o reprocessamento: painel, Genie e Power BI ficariam sem o dia até reprocessar. Descartada: quem lê no meio vê o buraco.
- **Entregar:** INSERT INTO ... REPLACE WHERE na tabela; em arquivo, conferir na pasta temporária e trocar a pasta inteira.
- **Também voltou em:** 03/12/2026: o publicar do tuning (N42); 04/12/2026: a exportação dos históricos (N43).

<a id="regra-copiada-se-separa"></a>

## A mesma regra vive em dois lugares, e só um é corrigido

- **Descobrir:** um caminho barra e o outro deixa passar a mesma coisa.
- **Definir:** cada módulo ganhou a sua lista ou a sua trava, e a correção entrou só onde o defeito foi visto. Prova: em 26/12 havia quatro listas de dado pessoal; a da migração e a do painel não pegavam cliente_nome nem cep.
- **Desenvolver**, o que já foi tentado e não serve:
  - declarar um módulo como fonte única, com teste só nos dois scripts que tinham a cópia: quem veio depois escreveu a própria lista, e o teste não olhava para ele. Descartada: a declaração não alcança módulo novo.
  - usar em toda parte a regra que marca coluna no catálogo: deixaria passar cliente_id e cnpj, e barraria loja_nome. Descartada: ela responde a outra pergunta.
- **Entregar:** uma função para cada pergunta em governanca/padroes_pii.py e governanca/aprovador.py; a trava fica na função que escreve, e a tela só acrescenta a explicação.
- **Também voltou em:** 26/12/2026: nome de cliente e CEP no HTML da migração, e a trava do agente só na tela.

<a id="verificacao-que-aprova-sem-provar"></a>

## A verificação aprova o que não conseguiu provar

- **Descobrir:** tudo verde, e o defeito aparece numa revisão de fora.
- **Definir:** falta de dado contou como aprovação, ou o teste chamava a função e quem barra é o comando. Prova: em 16/12, 6 de 20 mutantes passaram com os testes verdes.
- **Desenvolver**, o que já foi tentado e não serve:
  - confiar nos casos que passam: 4 verificações aprovavam sem provar (02/12). Descartada: caso que passa não mostra o que a trava barra.
  - testar a função, sem o comando: o BLOQUEADO saía com código 0. Descartada: quem chama o comando lê o código de saída.
- **Entregar:** para cada trava, um mutante que a tira, e o teste precisa reprovar.

<a id="app-no-ar-sem-banco"></a>

## O app diz que está bem, mas o banco está desligado

- **Descobrir:** o app aparece RUNNING e toda tela de dado dá erro.
- **Definir:** a cota desliga o endpoint do Lakebase, e religar o app não religa o banco. Prova: em 04/12, o health respondia ok e as rotas /api/v1 davam 503.
- **Desenvolver**, o que já foi tentado e não serve:
  - ligar só o app: subiu sem banco. Descartada: o endpoint continua desligado.
  - conferir pelo /api/health: respondeu ok com o banco desligado. Descartada: não passa pelo banco; prove por uma rota de dados.
- **Entregar:** a tarefa da carga confere o endpoint, religa e reinicia o app.

<a id="produto-orfao"></a>

## Linha sem cadastro some da conta

- **Descobrir:** o total não fecha por uma diferença pequena, ou a dimensão tem chave repetida ou nula.
- **Definir:** a fato tem produto sem cadastro, e o filtro de nulo ou a dimensão de BI o deixa de fora. Prova: em 24/11, faltavam R$ 779,34 na resposta da Genie.
- **Desenvolver**, o que já foi tentado e não serve:
  - confiar na paridade de valores: 21 de 21 iguais, com a dimensão ainda errada. Descartada: a paridade não olha a chave da dimensão.
- **Entregar:** um membro explícito "não identificado" nas metric views e na dimensão do Power BI, com a chave testada como única.

<a id="struct-do-billing"></a>

## Visão sobre tabela de sistema quebra sozinha

- **Descobrir:** a visão para de responder sem ninguém ter mexido nela.
- **Definir:** a visão guardou o struct inteiro, e o Databricks acrescenta campos sem aviso. Prova: o struct foi de 50 para 58 campos, e 19 de 28 visões quebraram.
- **Desenvolver**, o que já foi tentado e não serve:
  - recriar só a visão de base: não prova que as 20 visões dependentes voltam. Descartada: cada definição precisa passar por DESCRIBE QUERY.
- **Entregar:** escolher os campos do struct um a um, e a sonda diária avisa quando uma visão não responde.

<a id="ultimo-dia-de-cada-corte"></a>

## Saldo por corte usa o último dia do corte, não o da carteira

- **Descobrir:** o total bate, mas a soma por regional, produto ou forma de pagamento não fecha.
- **Definir:** o semiadditive last da metric view olha o último dia de cada grupo da consulta. Prova: em 16/12, sobravam R$ 9,47 numa regional que só existiu até o dia 15; antes, R$ 240,33 por forma de pagamento.
- **Desenvolver**, o que já foi tentado e não serve:
  - validar só as fatias de um corte (produto e canal): bateu ali e sobrou dinheiro por forma de pagamento e, depois, por regional. Descartada: o defeito só aparece no corte em que um grupo para antes do fim.
  - conferir só o total do KPI: o total estava certo, e nenhuma conferência pegou. Descartada: o erro fica nas partes.
- **Entregar:** calcular o último dia da carteira inteira e devolver 0 quando o grupo não tem esse dia.
